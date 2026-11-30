"""Reconcile saved NVIDIA evidence without a model, credentials or network.

Hashes check recorded artifact integrity, not remote attestation. This command
does not claim that a pending invoice has settled or that timing generalizes.
"""
import argparse
import hashlib
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'worker'))
from pod_benchmark import assess, fingerprint
from verify_pod_reference import verify as verify_reference

DEFAULT = ROOT / 'evidence/milestone3/nvidia-reference'


def read(path):
    return json.loads(Path(path).read_text(), parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def signed(path):
    bundle = read(path)
    if fingerprint(bundle['payload']) != bundle['sha256']:
        raise ValueError('Receipt digest mismatch: ' + str(path))
    return bundle['payload']


def reconcile(directory=DEFAULT):
    directory = Path(directory)
    manifest = read(ROOT / 'data/shared-model-lock.json')
    rows = read(ROOT / 'data/banking77-evaluation.json')
    local = signed(ROOT / 'evidence/milestone3/local-fp16.json')
    contract = signed(directory / 'contract.json')
    if contract['artifact_hash'] != manifest['artifact_hash'] or contract['dataset_hash'] != fingerprint(rows):
        raise ValueError('Contract pins differ')
    if contract['runtime']['attention'] != 'eager_fp32_scores_v1':
        raise ValueError('Explicit numerical correction required')
    expected_acceptance = {'accuracy_min': .65, 'valid_fraction_min': .95,
                           'max_accuracy_change_from_local': .03, 'max_prediction_disagreement_from_local': .05,
                           'all_ids_unique_and_complete': True, 'input_tokens_match_reference': True}
    if contract['acceptance'] != expected_acceptance:
        raise ValueError('Frozen acceptance requirements differ')
    evidence = directory / 'raw'
    verify_reference(evidence / 'reference-stable-eager')
    direct = signed(evidence / 'reference-stable-eager/receipt.json')
    durable = signed(evidence / 'durable-cli/comparison.json')
    if durable['artifact_hash'] != contract['artifact_hash'] or durable['dataset_hash'] != contract['dataset_hash']:
        raise ValueError('Comparison pins differ')
    if durable['observations'] != read(evidence / 'durable-cli/observations.json') or len(durable['observations']) != 4:
        raise ValueError('Incomplete comparison')
    methods = {}
    for name, observations in [('direct', direct['observations']), ('durable_cli', durable['observations'])]:
        for index, observation in enumerate(observations):
            quality = assess(observation['output'], rows, local, manifest)
            if quality != observation['quality'] or not quality['accepted']:
                raise ValueError('Quality rejected')
            for key, value in contract['runtime'].items():
                if observation['output']['runtime'].get(key) != value:
                    raise ValueError('Runtime differs from corrected contract: ' + key)
            if observation['repetition'] != index or observation['phase'] != ('process_cold' if index == 0 else 'process_warm'):
                raise ValueError('Phase/repetition differs')
            if name == 'durable_cli':
                run = signed(evidence / f'durable-cli/run-{index}/receipt.json')
                if (fingerprint(run) != observation['receipt_sha256'] or run['results'] != observation['output']['results']
                        or run['resumed_completed_items'] != 0 or run['result_count'] != len(rows)):
                    raise ValueError('CLI checkpoint receipt differs')
                batches = run['batch_measurements']
                if (len(batches) != 4 or sum(b['warm_inference_seconds'] for b in batches) != observation['inference_seconds']
                        or sum(b['input_tokens'] for b in batches) != observation['output']['input_tokens']
                        or sum(b['output_tokens'] for b in batches) != observation['output']['output_tokens']):
                    raise ValueError('CLI batch totals differ')
        methods[name] = {
            'repetitions': 4, 'unique_inputs': len(rows), 'accepted_outputs': sum(len(o['output']['results']) for o in observations),
            'accuracy_each_run': [o['quality']['accuracy'] for o in observations],
            'valid_fraction_each_run': [o['quality']['valid_fraction'] for o in observations],
            'prediction_disagreement_each_run': [o['quality']['disagreement_vs_local_fp16'] for o in observations],
            'cold_wrapper_seconds': observations[0]['wrapper_seconds'],
            'warm_wrapper_seconds': [o['wrapper_seconds'] for o in observations[1:]],
            'warm_wrapper_median_seconds': statistics.median(o['wrapper_seconds'] for o in observations[1:]),
        }
    replay = signed(evidence / 'completed-replay/receipt.json')
    first = signed(evidence / 'durable-cli/run-0/receipt.json')
    if (replay['resumed_completed_items'] != len(rows) or replay['results'] != first['results']
            or replay['batch_measurements'] or replay['input_hash'] != first['input_hash']):
        raise ValueError('Completed checkpoint replay differs')
    proof = read(evidence / 'artifact-verification.json')
    if proof['files_verified'] != manifest['files'] or not proof['original_file_hashes_all_matched']:
        raise ValueError('Original artifact proof differs')
    correction = read(directory / 'control/runtime-correction.json')
    for name, expected in correction['files'].items():
        if hashlib.sha256((ROOT / 'worker' / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Benchmarked worker source differs: ' + name)
    cleanup = read(directory / 'control/pod-cleanup.json')
    created = read(directory / 'control/pod-created.json')
    if (not cleanup['verified_absent'] or cleanup['pod_id'] != created['id']
            or read(directory / 'control/post-cleanup-pods.json')['pods'] or created['mounts']):
        raise ValueError('Cleanup/identity evidence differs')
    if created['cost'] > .60 or created['disk'] != 50 or created['gpu']['count'] != 1:
        raise ValueError('Authorized resource limits differ')
    failed = signed(evidence / 'reference/run-0.json')
    rejected = assess(failed['output'], rows, local, manifest)
    if rejected['accepted']:
        raise ValueError('Historical rejected run unexpectedly accepted')
    return {'technical_accepted': True, 'unique_inputs': len(rows), 'methods': methods,
            'accepted_benchmark_outputs': sum(m['accepted_outputs'] for m in methods.values()),
            'rejected_historical_outputs': len(failed['output']['results']),
            'completed_checkpoint_replay': {'resumed_items': len(rows), 'new_model_calls': 0},
            'warm_cli_overhead_fraction': methods['durable_cli']['warm_wrapper_median_seconds'] / methods['direct']['warm_wrapper_median_seconds'] - 1,
            'cleanup_verified_absent': True}


def verify(directory=DEFAULT):
    directory = Path(directory)
    receipt = signed(directory / 'compute-receipt.json')
    if receipt['measurements'] != reconcile(directory):
        raise ValueError('Aggregate measurements differ')
    if receipt['contract_sha256'] != fingerprint(signed(directory / 'contract.json')):
        raise ValueError('Contract hash differs')
    for name, expected in receipt['evidence_artifacts'].items():
        path = (directory / name).resolve()
        if not path.is_relative_to(directory.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError('Evidence integrity differs: ' + name)
    billing = receipt['cost']
    usage = read(directory / 'control/provider-usage-latest.json')
    if not usage['records'] and (billing['actual_attributable_usd'] is not None or billing['actual_billed_duration_seconds'] is not None):
        raise ValueError('Empty usage records cannot support actual billed cost/duration')
    if billing['actual_attributable_usd'] is None and receipt['commercial_acceptance'] is not None:
        raise ValueError('Unsettled billing cannot be commercially accepted')
    return {'receipt_integrity_and_outputs_verified': True, 'technical_accepted': True,
            'actual_attributable_usd': billing['actual_attributable_usd'],
            'commercial_acceptance': receipt['commercial_acceptance'],
            'limitations': 'Recorded evidence integrity; no independent remote attestation or buyer validation'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', nargs='?', type=Path, default=DEFAULT)
    print(json.dumps(verify(parser.parse_args().directory), indent=2))
