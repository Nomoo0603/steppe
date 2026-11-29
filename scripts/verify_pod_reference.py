"""Independently reconcile a downloaded Pod bundle, without loading a model."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'worker'))
from pod_benchmark import assess, fingerprint


def verify(directory):
    directory = Path(directory)
    receipt = json.loads((directory / 'receipt.json').read_text())
    payload = receipt['payload']
    manifest = json.loads((ROOT / 'data/shared-model-lock.json').read_text())
    rows = json.loads((ROOT / 'data/banking77-evaluation.json').read_text())
    reference = json.loads((ROOT / 'evidence/milestone3/local-fp16.json').read_text())['payload']
    if (fingerprint(payload) != receipt['sha256'] or payload['kind'] != 'pod_independent_reference' or
            payload['artifact_hash'] != manifest['artifact_hash'] or payload['dataset_hash'] != fingerprint(rows) or
            len(payload['observations']) != 4):
        raise ValueError('Receipt integrity, pins or count differ')
    phases = []
    for index, observation in enumerate(payload['observations']):
        phase = json.loads((directory / f'run-{index}.json').read_text())
        expected = {k: v for k, v in observation.items() if k != 'quality'}
        quality = assess(observation['output'], rows, reference, manifest)
        if (phase['payload'] != expected or fingerprint(expected) != phase['sha256'] or
                observation['repetition'] != index or quality != observation['quality'] or not quality['accepted']):
            raise ValueError('Phase artifacts/metrics disagree')
        actual_phase = 'process_cold' if observation['output']['cold_start_in_handler'] else 'process_warm'
        if actual_phase != observation['phase']:
            raise ValueError('Warm/cold phase mislabeled')
        phases.append(actual_phase)
    return {'technical_outputs_reconciled': True, 'clean_cold_plus_three_warm': phases == ['process_cold'] + ['process_warm'] * 3,
            'actual_cost_usd': payload['actual_provider_cost_usd'], 'cleanup_and_billing_verified_by_this_command': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    print(json.dumps(verify(parser.parse_args().directory), indent=2))
