"""Restore the pinned MLX safetensors byte layout without changing tensor values.

MLX0.32.5 writes tensor payloads in C++ unordered_map iteration order, which
differs between macOS/libc++ and Linux/libstdc++. The recorded layout fixes that
serialization difference. The original full-file SHA-256 is still mandatory.
"""
import hashlib
import json
import struct
from pathlib import Path


def sha256_file(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def canonicalize_weights(path, order, expected_hash):
    path = Path(path)
    if sha256_file(path) == expected_hash:
        return {'changed': False, 'sha256': expected_hash}
    temporary = path.with_suffix('.canonical.partial')
    created = False
    try:
        with path.open('rb') as source:
            length = struct.unpack('<Q', source.read(8))[0]
            if not 0 < length <= 2_000_000:
                raise ValueError('Invalid bounded safetensors header')
            old = json.loads(source.read(length))
            if len(order) != len(set(order)) or set(order) != set(old) - {'__metadata__'}:
                raise ValueError('Tensor inventory differs from recorded layout')
            header = {'__metadata__': old['__metadata__']}
            offset = 0
            for name in order:
                item = old[name]
                start, end = item['data_offsets']
                if not 0 <= start <= end <= path.stat().st_size - 8 - length:
                    raise ValueError('Tensor range outside source file')
                header[name] = {**item, 'data_offsets': [offset, offset + end - start]}
                offset += end - start
            encoded = json.dumps(header, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
            with temporary.open('xb') as target:
                created = True
                target.write(struct.pack('<Q', len(encoded)))
                target.write(encoded)
                for name in order:
                    start, end = old[name]['data_offsets']
                    source.seek(8 + length + start)
                    remaining = end - start
                    while remaining:
                        block = source.read(min(1024 * 1024, remaining))
                        if not block:
                            raise ValueError('Truncated tensor')
                        target.write(block)
                        remaining -= len(block)
        actual = sha256_file(temporary)
        if actual != expected_hash:
            raise ValueError('Canonicalized tensor bytes still differ from original pinned file')
        temporary.replace(path)
        return {'changed': True, 'sha256': actual, 'tensor_values_changed': False}
    finally:
        # Only the temporary file created by this operation; preserve source on failure.
        if created and temporary.exists():
            temporary.unlink()
