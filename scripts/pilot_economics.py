"""Reproducible assumption-driven commercial analysis; no execution or optimizer.

Throughput is measured on100-input repeated reference runs. Extrapolated volumes
and all business costs are scenarios, not customer demand or a FIBO quotation.
"""
import json
from decimal import Decimal as D
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def economics(*, units, seconds_per_100, supplier_hour, revenue, utilization,
              retry_fraction, setup_seconds, operations_hours, support_hours,
              labor_hour, transfer_cost, storage_cost, payment_fraction, target_margin):
    values = locals().copy()
    x = {k: D(str(v)) for k, v in values.items()}
    if (x['units'] <= 0 or x['seconds_per_100'] <= 0 or not 0 < x['utilization'] <= 1
            or not 0 <= x['target_margin'] < 1 or not 0 <= x['payment_fraction'] < 1
            or any(v < 0 for v in x.values()) or x['retry_fraction'] > 1):
        raise ValueError('Invalid economics assumptions; zero throughput infeasible')
    hours = (x['units'] / 100 * x['seconds_per_100'] * (1 + x['retry_fraction']) / x['utilization'] + x['setup_seconds']) / 3600
    other = (x['operations_hours'] + x['support_hours']) * x['labor_hour'] + x['transfer_cost'] + x['storage_cost']
    infrastructure = hours * x['supplier_hour']
    payments = x['revenue'] * x['payment_fraction']
    total = infrastructure + other + payments
    headroom = x['revenue'] * (1 - x['target_margin'] - x['payment_fraction']) - other
    return {k: float(v) if isinstance(v, D) else v for k, v in {
        'billable_gpu_hours_scenario': hours, 'infrastructure_usd': infrastructure,
        'operations_and_support_usd': (x['operations_hours'] + x['support_hours']) * x['labor_hour'],
        'transfer_usd': x['transfer_cost'], 'storage_usd': x['storage_cost'], 'payment_usd': payments,
        'total_attributable_usd': total, 'revenue_usd': x['revenue'], 'contribution_usd': x['revenue'] - total,
        'contribution_margin': (x['revenue'] - total) / x['revenue'] if x['revenue'] else None,
        'supplier_price_ceiling_usd_hour': headroom / hours if headroom >= 0 else None,
        'viable_even_at_free_compute': headroom >= 0,
        'cost_per_format_accepted_unit_usd': total / x['units'],
        'assumed_format_acceptance_fraction': 1,
    }.items()}


def report():
    receipt = json.loads((ROOT / 'evidence/milestone3/nvidia-reference/compute-receipt.json').read_text())['payload']
    measured = receipt['measurements']['methods']['durable_cli']
    seconds = max(measured['warm_wrapper_seconds'])
    def scenario(n, revenue, rate, hours=2, support=.5):
        assumptions = dict(units=n, seconds_per_100=seconds, supplier_hour=rate, revenue=revenue,
                           utilization=.5, retry_fraction=.05, setup_seconds=600,
                           operations_hours=hours, support_hours=support, labor_hour=30,
                           transfer_cost=.2, storage_cost=.2, payment_fraction=.03, target_margin=.30)
        return {'assumptions': assumptions, 'result': economics(**assumptions)}
    # Published Fireworks Standard token prices; different model/tokenizer/quality.
    proxy_per_million_units = (D('144.96') * D('.05') + D('2') * D('.20'))
    return {'version': 1, 'as_of': '2026-11-30',
            'measured_source': 'NVIDIA durable CLI warm maximum of three100-input repeats',
            'measured_seconds_per_100': seconds,
            'proxy': {'provider': 'Fireworks Standard', 'model': 'NVIDIA Nemotron3.5 Lightning30B A3B',
                      'source': 'https://fireworks.ai/pricing', 'input_usd_million_tokens': .05,
                      'output_usd_million_tokens': .20, 'input_tokens_per_item_reference': 144.96,
                      'output_tokens_per_item_reference': 2, 'cost_per_million_items_scenario': float(proxy_per_million_units),
                      'limitations': 'Different model, tokenizer, reasoning/output lengths and quality; no managed API called. Advertised Batch discount excluded because current bulletin says self-serve dataset upload/download disabled.'},
            'scenarios': {
                '10000_item_managed_validation_offer': scenario(10000,150,5),
                'million_item_token_price_competition': scenario(1000000,float(proxy_per_million_units * D('.8')),5),
                'million_item_unattended_lower_bound': scenario(1000000,float(proxy_per_million_units * D('.8')),5,0,0),
            },
            'limitations': ['All supplier price/labor/utilization/retry/setup/fee/volume inputs are labeled assumptions',
                            '$5/hour is a FIBO public advertisement, not a verified quote or bill',
                            'Maximum observed100-item duration is conservative within three samples, not a validated throughput bound',
                            'Scaling to10k or1M unique inputs, same quality and50% utilization is unmeasured',
                            'No demand, sale, booked slot, supplier margin or electricity advantage demonstrated',
                            'Format acceptance is distinct from91% accuracy; lower yield requires recosting and may fail the contract']}


if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
