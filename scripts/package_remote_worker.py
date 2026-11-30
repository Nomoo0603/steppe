"""Build a small allowlisted code/data archive. Never exports weights or uploads."""
import argparse
import hashlib
import io
import json
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    'worker/handler.py', 'worker/batch_cli.py', 'worker/pod_benchmark.py', 'worker/compare_cli.py',
    'worker/safe_attention.py', 'worker/source-tokenizer-config.json',
    'worker/materialize_shared.py', 'worker/requirements-convert.txt', 'worker/requirements-pod.txt',
    'worker/canonical_artifact.py', 'worker/shared-export-layout.json', 'worker/reference-tokenizer-config.json',
    'data/shared-model-lock.json', 'data/banking77-evaluation.json', 'data/llm-lock.json',
    'evidence/milestone3/local-fp16.json', 'LICENSE', 'THIRD_PARTY_NOTICES.md',
)


def package(destination):
    destination = Path(destination)
    if destination.exists():
        raise ValueError('Refusing to overwrite an existing package')
    payloads = {name: (ROOT / name).read_bytes() for name in FILES}
    if sum(map(len, payloads.values())) > 2_000_000:
        raise ValueError('Unexpectedly large code/data bundle; review allowlist')
    payloads['worker/shared-model-lock.json'] = payloads['data/shared-model-lock.json']
    payloads['bundle-manifest.json'] = json.dumps({
        'commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'working_tree_dirty': bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=ROOT).strip()),
        'files': {k: hashlib.sha256(v).hexdigest() for k, v in payloads.items()},
        'status': 'code/data package only; execution requires the separately recorded authorization and run evidence',
    }, sort_keys=True, indent=2).encode()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(destination, 'w', format=tarfile.USTAR_FORMAT) as archive:
        for name, value in sorted(payloads.items()):
            info = tarfile.TarInfo(name)
            info.size = len(value)
            info.mode = 0o644
            archive.addfile(info, io.BytesIO(value))
    return {'path': str(destination.resolve()), 'bytes': destination.stat().st_size,
            'sha256': hashlib.sha256(destination.read_bytes()).hexdigest(), 'uploaded': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', default='artifacts/remote-worker.tar')
    print(json.dumps(package(parser.parse_args().out), indent=2))
