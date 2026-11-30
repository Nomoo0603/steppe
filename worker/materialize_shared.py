"""REMOTE LINUX NVIDIA ONLY. Standard pinned MLX CUDA conversion and exact hashes.

No inference, training, publication, credentials, or custom dequantization math.
CUDA dequantization, the original serialization layout and offline tokenizer
configuration reproduce the original Metal export. CPU export is not equivalent.
"""
import argparse
import hashlib
import json
import os
import platform
import shutil
from pathlib import Path
from canonical_artifact import canonicalize_weights


def sha256_file(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def verify(directory, files):
    root = Path(directory).resolve()
    for name, expected in files.items():
        path = (root / name).resolve()
        if path.parent != root or not path.is_file() or sha256_file(path) != expected:
            raise ValueError('Pinned file mismatch: ' + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, help='Dedicated remote temporary asset directory')
    args = parser.parse_args()
    if platform.system() != 'Linux' or os.environ.get('STEPPE_REMOTE_PREPARE') != '1':
        raise SystemExit('Refusing local export. Requires authorized Linux host and STEPPE_REMOTE_PREPARE=1')
    root = Path(args.root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    available = int(next(line.split()[1] for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemAvailable:'))) * 1024
    ceiling=Path('/sys/fs/cgroup/memory.max');current=Path('/sys/fs/cgroup/memory.current')
    if ceiling.exists() and current.exists() and ceiling.read_text().strip()!='max':
        available=min(available,int(ceiling.read_text())-int(current.read_text()))
    if available < 12 * 1024**3 or shutil.disk_usage(root).free < 12 * 1024**3:
        raise SystemExit('Remote preparation requires >=12 GiB available RAM and >=12 GiB free disk; no download started')
    lock_path = Path(__file__).with_name('shared-model-lock.json')
    manifest = json.loads(lock_path.read_text())
    unsigned = {k: v for k, v in manifest.items() if k != 'artifact_hash'}
    canonical = json.dumps(unsigned, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    if hashlib.sha256(canonical.encode()).hexdigest() != manifest['artifact_hash']:
        raise ValueError('Trusted manifest hash mismatch')
    target = root / 'steppe-fp16'
    if target.exists():
        verify(target, manifest['files'])
        print('Existing exact artifact verified; no duplicate created')
        return
    # Isolated conversion environment, with the original serialization/tokenizer pins.
    from importlib.metadata import version
    for package, pinned in {'mlx': '0.32.5', 'mlx-lm': '0.32.2', 'transformers': '5.24.1', 'tokenizers': '0.23.3'}.items():
        if version(package) != pinned:
            raise ValueError('Conversion dependency differs: ' + package)
    from huggingface_hub import hf_hub_download
    source = root / 'source-4bit'
    # local_dir avoids maintaining a second complete snapshot; one file at a time.
    for name in manifest['source_files']:
        hf_hub_download(repo_id=manifest['source_model'], revision=manifest['source_revision'],
                        filename=name, local_dir=source, token=False)
    verify(source, manifest['source_files'])
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    import mlx.core as mx
    mx.set_default_device(mx.gpu)
    mx.eval(mx.ones((1,),dtype=mx.float16))
    from mlx_lm.convert import convert
    convert(str(source), mlx_path=str(target), dequantize=True, dtype='float16', trust_remote_code=False)
    config = json.loads((target / 'config.json').read_text())
    if 'quantization' in config or 'quantization_config' in config:
        raise ValueError('Artifact still quantized')
    config['torch_dtype'] = 'float16'
    config['dtype'] = 'float16'
    (target / 'config.json').write_text(json.dumps(config, indent=2) + '\n')
    layout=json.loads(Path(__file__).with_name('shared-export-layout.json').read_text())
    if layout['artifact_hash']!=manifest['artifact_hash']:raise ValueError('Export layout belongs to another artifact')
    recovery=canonicalize_weights(target/'model.safetensors',layout['tensor_order'],manifest['files']['model.safetensors'])
    tokenizer=Path(__file__).with_name('reference-tokenizer-config.json').read_bytes()
    if hashlib.sha256(tokenizer).hexdigest()!=manifest['files']['tokenizer_config.json']:raise ValueError('Reference tokenizer config differs')
    (target/'tokenizer_config.json').write_bytes(tokenizer)
    # No rewriting the lock, accepting "equivalent" weights or replacing checkpoint.
    verify(target, manifest['files'])
    (target / 'steppe-manifest.json').write_text(lock_path.read_text())
    (root / 'artifact-verification.json').write_text(json.dumps({
        'artifact_hash': manifest['artifact_hash'], 'source_revision': manifest['source_revision'],
        'files_verified': manifest['files'], 'conversion_device': 'Linux MLX CUDA',
        'canonical_serialization':recovery,
        'inference_performed': False,
    }, indent=2) + '\n')
    print('Exact shared artifact verified: ' + manifest['artifact_hash'])


if __name__ == '__main__':
    main()
