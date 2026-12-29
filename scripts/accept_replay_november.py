"""Replay the recorded November GPU outputs through steppe accept (replayed, not a new run).

The configured run is the FP16 eager attention incident (raw/reference/run-0.json, every answer '!!!!');
the safe rerun is the recorded safe-runtime run (raw/reference-stable-eager/run-1.json). Device facts come
from the recorded environment. The matrix-multiply check and the power limits were not recorded, so accept
must not say KEEP. Writes evidence/accept-2/replayed-november-fp16.json.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from steppe import accept  # noqa: E402

BASE = ROOT / 'evidence/milestone3/nvidia-reference/raw'
OUT = ROOT / 'evidence/accept-2/replayed-november-fp16.json'


def outputs(path):
    doc = json.loads((BASE / path).read_text())['payload']['output']
    return [{'id': r['id'], 'raw': r['raw'], 'label': r['label']} for r in doc['results']], doc


class ReplayProbe:
    def __init__(self):
        self.incident, _ = outputs('reference/run-0.json')
        self.safe, doc = outputs('reference-stable-eager/run-1.json')
        self.rps = len(self.safe) / doc['warm_inference_seconds']
        env = json.loads((BASE / 'environment.json').read_text())
        name, memory, driver = [v.strip() for v in env['cuda_smi'].splitlines()[1].split(',')]
        self._facts = {'compute_available': True, 'matmul_finite': None, 'matmul_matches_cpu': None,
                       'model_hashes_ok': json.loads((BASE / 'artifact-verification.json').read_text())['artifact_hash']
                       == doc['runtime']['artifact_hash'],
                       'device': 'cuda', 'device_name': name, 'memory_gb': round(int(re.match(r'\d+', memory).group()) / 1024, 1),
                       'sm_count': None, 'compute_capability': None, 'driver_version': driver,
                       'cuda_version': doc['runtime']['cuda_runtime'], 'torch_version': doc['runtime']['torch'],
                       'power_limit_w': None, 'power_default_limit_w': None}

    def facts(self):
        return dict(self._facts)

    def answers(self, runtime, attempt):
        return (self.incident if runtime == 'fp16-eager' else self.safe), self.rps


def build():
    receipt = accept.run(ReplayProbe(), advertised='RTX 2000 Ada 16GB', runtime='fp16-eager')
    receipt = {k: v for k, v in receipt.items() if k != 'seal'}
    receipt['timing_seconds'] = None  # replay timings mean nothing
    receipt['label'] = ('Replayed: recorded November GPU outputs run through steppe accept. Not a new measurement. '
                        'The matrix-multiply check and power limits were not recorded.')
    return {**receipt, 'seal': accept.seal(receipt)}


if __name__ == '__main__':
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(build(), indent=1, ensure_ascii=False) + '\n')
    r = json.loads(OUT.read_text())
    for name in ('works', 'hardware', 'speed', 'answers'):
        print('%-9s %-10s %s' % (name, r['checks'][name]['status'], r['checks'][name]['reason']))
    print('\n%s. %s' % (r['verdict'], r['sentence']))
