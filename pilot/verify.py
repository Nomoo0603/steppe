"""Offline result reconciliation for an operator-exported pilot directory."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'worker'))
sys.path.insert(0, str(ROOT / 'scripts'))
from pod_benchmark import assess, fingerprint
from verify_pod_reference import verify as direct_verify


def signed(path):
    bundle = json.loads(Path(path).read_text())
    if fingerprint(bundle['payload']) != bundle['sha256']:
        raise ValueError('Result digest differs')
    return bundle['payload']


def verify(folder):
    folder = Path(folder)
    direct_verify(folder / 'reference')
    manifest = json.loads((ROOT / 'data/shared-model-lock.json').read_text())
    rows = json.loads((ROOT / 'data/banking77-evaluation.json').read_text())
    local = signed(ROOT / 'evidence/milestone3/local-fp16.json')
    comparisons = signed(folder / 'durable-cli/comparison.json')
    if comparisons['artifact_hash'] != manifest['artifact_hash'] or comparisons['dataset_hash'] != manifest['dataset_hash']:
        raise ValueError('Comparison revision differs')
    if len(comparisons['observations']) != 4:
        raise ValueError('Four runs required')
    for index, record in enumerate(comparisons['observations']):
        p = signed(folder / f'durable-cli/run-{index}/receipt.json')
        if (p['resumed_completed_items'] or p['results'] != record['output']['results']
                or fingerprint(p) != record['receipt_sha256'] or record['repetition'] != index
                or record['phase'] != ('process_cold' if index == 0 else 'process_warm')
                or assess(record['output'], rows, local, manifest) != record['quality'] or not record['quality']['accepted']):
            raise ValueError('Durable CLI results/quality/phase differ')
    for record in signed(folder / 'reference/receipt.json')['observations'] + comparisons['observations']:
        runtime = record['output']['runtime']
        if runtime.get('attention') != 'eager_fp32_scores_v1' or runtime.get('attention_score_dtype') != 'float32':
            raise ValueError('Corrected numerical runtime required')
    replay = signed(folder / 'completed-replay/receipt.json')
    first = signed(folder / 'durable-cli/run-0/receipt.json')
    if (replay['resumed_completed_items'] != len(rows) or replay['batch_measurements']
            or replay['input_hash'] != first['input_hash'] or replay['results'] != first['results']):
        raise ValueError('Completed replay differs')
    return {'technical_accepted': True, 'unique_inputs': len(rows), 'accepted_repeated_outputs': len(rows) * 8,
            'replayed_items': len(rows), 'new_model_calls_on_replay': 0,
            'actual_provider_cost_usd': None, 'commercial_acceptance': None,
            'limitations': 'Output integrity and quality only; operator authorization, billing, teardown and geographic attribution require separate evidence'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder')
    print(json.dumps(verify(parser.parse_args().folder), indent=2))
