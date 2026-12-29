"""Rebuild the pinned FP16 model on any CPU from the pinned 4-bit source, or stop.

The November artifact was made with MLX on a GPU. An MLX CPU export does not reproduce its
weights (evidence/milestone3/nvidia-reference/raw/artifact-mismatch.json). This script does,
with numpy: each weight is scale * q + bias, computed exactly and rounded once to FP16, then
written in the recorded tensor order (worker/shared-export-layout.json). The other files follow
the conversion recorded in worker/materialize_shared.py.

Every one of the 10 source hashes and the 5 pinned hashes in data/shared-model-lock.json must
match. If any differs, nothing is accepted: no other checkpoint, no "close enough".

  python3 scripts/rebuild_pinned_model.py --source DIR_WITH_4BIT_FILES --out DIR

The source files are downloaded separately from the pinned revision on Hugging Face.
Needs numpy, transformers==5.24.1 and tokenizers==0.23.3 (for tokenizer.json). Peak memory is about 3 GB.
"""
import argparse
import hashlib
import itertools
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / 'data/shared-model-lock.json'
LAYOUT = ROOT / 'worker/shared-export-layout.json'
TOKENIZER_CONFIG = ROOT / 'worker/reference-tokenizer-config.json'


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            value.update(block)
    return value.hexdigest()


def verify(directory, files, what):
    for name, expected in files.items():
        path = Path(directory) / name
        if not path.is_file() or sha256_file(path) != expected:
            raise SystemExit('%s file mismatch: %s. Stopping; no other checkpoint is used.' % (what, name))


def unpack4(words):
    import numpy as np
    shifts = np.arange(0, 32, 4, dtype=np.uint32)
    return ((words[..., None] >> shifts) & 0xF).reshape(words.shape[0], -1)


def dequantize(q, scales, biases, group):
    """scale * q + bias, exact in float64 (every term is exact there), rounded once to FP16."""
    import numpy as np
    rows, cols = q.shape
    q = q.reshape(rows, cols // group, group).astype(np.float64)
    out = q * scales[..., None].astype(np.float64) + biases[..., None].astype(np.float64)
    return out.astype(np.float16).reshape(rows, cols)


def weights(source, order, group, bits):
    """Yield (name, shape, FP16 bytes) in the recorded order, plus the safetensors header first."""
    import numpy as np
    raw = np.memmap(Path(source) / 'model.safetensors', dtype=np.uint8, mode='r')
    length = struct.unpack('<Q', raw[:8].tobytes())[0]
    header = json.loads(raw[8:8 + length].tobytes())
    base = 8 + length

    def tensor(name):
        item = header[name]
        start, end = item['data_offsets']
        dtype = {'F16': np.float16, 'U32': np.uint32}[item['dtype']]
        return np.frombuffer(raw[base + start:base + end], dtype=dtype).reshape(item['shape'])

    quantized = {k[:-len('.scales')] for k in header if k.endswith('.scales')}
    inventory = {k for k in header if k != '__metadata__' and not any(k == p + s for p in quantized for s in ('.scales', '.biases'))}
    if len(order) != len(set(order)) or set(order) != inventory:
        raise SystemExit('Source tensor inventory differs from the recorded layout')
    if bits != 4:
        raise SystemExit('Only the pinned 4-bit source is supported')
    meta, offset = {'__metadata__': header['__metadata__']}, 0
    plan = []
    for name in order:
        prefix = name[:-len('.weight')] if name.endswith('.weight') else None
        if prefix in quantized:
            rows, words = header[name]['shape']
            shape = [rows, words * 32 // bits]
        elif header[name]['dtype'] == 'F16':
            shape = header[name]['shape']
        else:
            raise SystemExit('Unexpected tensor type: ' + name)
        size = shape[0] * (shape[1] if len(shape) > 1 else 1) * 2
        meta[name] = {'dtype': 'F16', 'shape': shape, 'data_offsets': [offset, offset + size]}
        offset += size
        plan.append((name, prefix if prefix in quantized else None))
    encoded = json.dumps(meta, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
    yield struct.pack('<Q', len(encoded)) + encoded
    for name, prefix in plan:
        if prefix:
            data = dequantize(unpack4(tensor(prefix + '.weight')), tensor(prefix + '.scales'), tensor(prefix + '.biases'), group)
        else:
            data = tensor(name)
        yield np.ascontiguousarray(data).tobytes()


def index_json(order, layout_header):
    total = sum(v['data_offsets'][1] - v['data_offsets'][0] for k, v in layout_header.items() if k != '__metadata__')
    params = total // 2
    index = {'metadata': {'total_size': total, 'total_parameters': params},
             'weight_map': {name: 'model.safetensors' for name in sorted(order)}}
    return json.dumps(index, indent=4).encode()


def config_json(source):
    config = json.loads((Path(source) / 'config.json').read_text())
    config.pop('quantization', None)
    config.pop('quantization_config', None)
    config['torch_dtype'] = 'float16'
    config['dtype'] = 'float16'
    return (json.dumps(config, indent=2) + '\n').encode()


def tokenizer_json(source):
    """tokenizer.json as the recorded conversion wrote it: loaded and re-saved by Transformers."""
    from importlib.metadata import version
    for package, pinned in {'transformers': '5.24.1', 'tokenizers': '0.23.3'}.items():
        if version(package) != pinned:
            raise SystemExit('tokenizer.json is reproduced with %s==%s only' % (package, pinned))
    import tempfile
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(str(source), local_files_only=True, trust_remote_code=False)
    with tempfile.TemporaryDirectory() as directory:
        tokenizer.save_pretrained(directory)
        return (Path(directory) / 'tokenizer.json').read_bytes()


def rebuild(source, out):
    lock = json.loads(LOCK.read_text())
    layout = json.loads(LAYOUT.read_text())
    if layout['artifact_hash'] != lock['artifact_hash']:
        raise SystemExit('Recorded layout belongs to another artifact')
    verify(source, lock['source_files'], 'Source')
    config = json.loads((Path(source) / 'config.json').read_text())
    group, bits = config['quantization']['group_size'], config['quantization']['bits']
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    expected = lock['files']
    small = {'config.json': config_json(source), 'tokenizer_config.json': TOKENIZER_CONFIG.read_bytes(),
             'tokenizer.json': tokenizer_json(source)}
    for name, data in small.items():
        if sha256_bytes(data) != expected[name]:
            raise SystemExit('Rebuilt %s differs from the pinned hash. Stopping.' % name)
    partial = out / 'model.safetensors.partial'
    digest = hashlib.sha256()
    parts = weights(source, layout['tensor_order'], group, bits)
    first = next(parts)
    length = struct.unpack('<Q', first[:8])[0]
    header = json.loads(first[8:8 + length])
    small['model.safetensors.index.json'] = index_json(layout['tensor_order'], header)
    if sha256_bytes(small['model.safetensors.index.json']) != expected['model.safetensors.index.json']:
        raise SystemExit('Rebuilt model.safetensors.index.json differs from the pinned hash. Stopping.')
    try:
        with partial.open('wb') as stream:
            for block in itertools.chain([first], parts):
                stream.write(block)
                digest.update(block)
        if digest.hexdigest() != expected['model.safetensors']:
            raise SystemExit('Rebuilt model.safetensors differs from the pinned hash. Stopping.')
        partial.replace(out / 'model.safetensors')
    finally:
        if partial.exists():
            partial.unlink()
    for name, data in small.items():
        (out / name).write_bytes(data)
    verify(out, expected, 'Pinned')
    return {'artifact_hash': lock['artifact_hash'], 'files_verified': expected,
            'method': 'numpy: float64 scale*q+bias rounded once to FP16, recorded tensor order'}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--source', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    print(json.dumps(rebuild(args.source, args.out), indent=1))


if __name__ == '__main__':
    main()
