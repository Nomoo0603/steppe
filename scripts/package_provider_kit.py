"""Create a reviewed offline provider kit; no keys, account records or upload."""
import argparse
import hashlib
import io
import json
import tarfile
from pathlib import Path
from package_remote_worker import ROOT, FILES

EXTRA = ('pilot/preflight.py', 'pilot/run.py', 'pilot/verify.py', 'pilot/authorization.example.json',
         'scripts/verify_pod_reference.py', 'docs/milestone4/TECHNICAL-APPENDIX.md',
         'docs/milestone4/COMPARATIVE-PROTOCOL.md', 'docs/milestone4/LEGAL-AND-PERMISSIONS.md',
         'evidence/milestone3/nvidia-reference/raw/conversion-packages.txt',
         'evidence/milestone3/nvidia-reference/raw/runtime-packages.txt')


def package(path):
    path = Path(path)
    values = {name: (ROOT / name).read_bytes() for name in FILES + EXTRA}
    values['worker/shared-model-lock.json'] = values['data/shared-model-lock.json']
    hashes = {name: hashlib.sha256(data).hexdigest() for name, data in sorted(values.items())}
    values['MANIFEST.json'] = (json.dumps({'version': 1, 'files': hashes,
        'reference_commit': 'cd0eb0e36cb9c931522d6b35f2c248b48b4930b7',
        'status': 'offline preparation; partner execution not performed; operator authorization required'},
        sort_keys=True, indent=2) + '\n').encode()
    if sum(map(len, values.values())) > 2_000_000:
        raise ValueError('Unexpected kit size')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as output, tarfile.open(fileobj=output, mode='w', format=tarfile.USTAR_FORMAT) as archive:
        for name, data in sorted(values.items()):
            info = tarfile.TarInfo(name)
            info.mode = 0o644
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    return {'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
            'members': len(values), 'uploaded': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    print(json.dumps(package(parser.parse_args().out), indent=2))
