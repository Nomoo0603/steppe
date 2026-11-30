"""Audit immutable technical reference plus append-only billing observation."""
import hashlib
import json
from decimal import Decimal as D
from pathlib import Path
from verify_nvidia_experiment import verify, reconcile

ROOT = Path(__file__).resolve().parents[1]


def audit():
    verification = verify()
    m = reconcile()
    raw = json.loads((ROOT / 'evidence/milestone4/itemized-usage.json').read_text())
    old = json.loads((ROOT / 'evidence/milestone3/nvidia-reference/control/pod-created.json').read_text())
    totals = {key: D(0) for key in ('gpuAmount', 'cpuAmount', 'diskAmount', 'totalAmount')}
    for record in raw['records']:
        if record['podId'] != old['id']:
            raise ValueError('Unrelated resource billing must not be attributed')
        for key in totals:
            totals[key] += D(str(record[key]))
        if abs(sum(D(str(record[k])) for k in ('gpuAmount', 'cpuAmount', 'diskAmount')) - D(str(record['totalAmount']))) > D('0.000000001'):
            raise ValueError('Itemized components do not reconcile')
    for key, amount in totals.items():
        if abs(amount - D(str(raw['metadata']['totals'][key]))) > D('0.000000001'):
            raise ValueError('Itemized metadata totals do not reconcile')
    return {'reference_commit': 'cd0eb0e36cb9c931522d6b35f2c248b48b4930b7',
            'original_receipt_file_sha256': hashlib.sha256((ROOT / 'evidence/milestone3/nvidia-reference/compute-receipt.json').read_bytes()).hexdigest(),
            'original_model_lock_sha256': hashlib.sha256((ROOT / 'data/shared-model-lock.json').read_bytes()).hexdigest(),
            'verification': verification, 'unique_inputs': m['unique_inputs'],
            'accepted_repeated_outputs': m['accepted_benchmark_outputs'],
            'historical_rejected_outputs': m['rejected_historical_outputs'],
            'median_warm_wrapper_overhead_fraction': m['warm_cli_overhead_fraction'],
            'completed_replay': m['completed_checkpoint_replay'],
            'latest_billing_record_count': len(raw['records']),
            'posted_itemized_subtotal_usd': float(totals['totalAmount']),
            'billing_status': 'partial posted usage; not reconciled as final invoice or duration',
            'account_credit_consumption_usd': .1516159926,
            'final_actual_attributable_cost_usd': None, 'final_billed_duration_seconds': None,
            'commercially_complete': False,
            'limitations': ['Small repeated public task, no production reliability or significance claim',
                            'M3 receipt remains immutable; latest billing is a separate observation',
                            'No new model execution, resource deployment or supplier/customer participation']}


if __name__ == '__main__':
    print(json.dumps(audit(), indent=2))
