"""Run the commit-then-audit protocol on STEPPE's saved real evidence.

No model, GPU, network or key. Provider outputs are the recorded NVIDIA RTX 2000
Ada runs; the trusted reference is the recorded Apple M2 MLX FP16 control. The
reference is replayed from saved measurements, not re-executed live. Fault
injection cases are synthetic and labelled as such. Demonstration nonces are
derived from fixed strings so results reproduce; a real buyer must use a secret
random nonce (for example secrets.token_hex(32)).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from steppe import audit  # noqa: E402
from steppe.engine import canonical, digest  # noqa: E402

NVIDIA = ROOT / 'evidence/milestone3/nvidia-reference'
OUT = ROOT / 'evidence/milestone5/audit-demo.json'


def load(path):
    data = json.loads(path.read_text())
    return data.get('payload', data)


def inputs():
    rows = json.loads((ROOT / 'data/banking77-evaluation.json').read_text())
    return rows, [hashlib.sha256(r['text'].encode()).hexdigest() for r in rows]


def records(rows, hashes, results):
    by_id = {r['id']: r['label'] for r in results}
    if set(by_id) != {r['id'] for r in rows} or len(results) != len(rows):
        raise ValueError('Result IDs do not reconcile with the frozen inputs')
    return [{'id': r['id'], 'input_sha256': h, 'output': by_id[r['id']]} for r, h in zip(rows, hashes)]


def contract(hashes, nonce, k, allowance):
    lock = json.loads((ROOT / 'data/shared-model-lock.json').read_text())
    receipt_contract = load(NVIDIA / 'contract.json')
    return {'version': 1, 'kind': 'steppe-commit-audit-v1', 'items': len(hashes), 'input_hashes': hashes,
            'artifact_hash': receipt_contract['artifact_hash'], 'runtime': receipt_contract['runtime'],
            'valid_outputs': lock['labels'], 'sample_size': k, 'max_mismatches': allowance,
            'nonce_commitment': audit.nonce_commitment(nonce)}


def run_case(name, evidence, provider_records, reference, k, allowance, nonce, swap_sampled_answer=False):
    c = contract([r['input_sha256'] for r in provider_records], nonce, k, allowance)
    commitment = audit.commit(provider_records)
    sample = audit.sample_indices(digest(c), commitment['root'], nonce, len(provider_records), k)
    openings = audit.open_sample(provider_records, sample)
    if swap_sampled_answer:
        # After seeing the sample, the provider presents a different answer for one sampled item.
        record = dict(openings[0]['record'])
        record['output'] = 'card_arrival' if record['output'] != 'card_arrival' else 'cash_withdrawal_charge'
        openings[0] = {**openings[0], 'record': record}
    result = audit.audit(c, commitment, nonce, openings, reference)
    return {'case': name, 'evidence': evidence, 'sample_size': k, 'allowance': allowance, **result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', default=str(OUT))
    parser.add_argument('--trials', type=int, default=2000)
    args = parser.parse_args()
    rows, hashes = inputs()
    reference_run = load(ROOT / 'evidence/milestone3/local-fp16.json')
    reference = {r['id']: r['label'] for r in reference_run['results']}
    accepted_runs = sorted((NVIDIA / 'raw/reference-stable-eager').glob('run-*.json'))
    nvidia = [records(rows, hashes, load(p)['output']['results']) for p in accepted_runs]
    rejected = records(rows, hashes, load(NVIDIA / 'raw/reference/run-0.json')['output']['results'])

    disagreements = [sum(r['output'] != reference[r['id']] for r in run) for run in nvidia]
    honest = nvidia[1]
    cases = [
        run_case('measured: corrected NVIDIA run audited against Apple M2 reference', 'real saved outputs', honest, reference, 10, 0, 'demo-nonce-honest'),
        run_case('measured: original native-FP16 NVIDIA run (silent numerical fault)', 'real saved outputs; rejected in Milestone 3', rejected, reference, 10, 0, 'demo-nonce-fp16'),
        run_case('synthetic: provider changes a sampled answer after commitment', 'fault injection on real outputs', honest, reference, 10, 0, 'demo-nonce-tamper', swap_sampled_answer=True),
    ]

    # Synthetic fault injection: a lazy provider answers m items with one constant label
    # instead of running the model, commits honestly to those answers, and hopes they
    # are not sampled. Empirical detection over independent nonces vs hypergeometric theory.
    lazy = []
    for m in (1, 5, 10, 20):
        cheat = [dict(r) for r in honest]
        changed = 0
        for r in cheat:
            if changed == m:
                break
            if r['output'] != 'lost_or_stolen_card':
                r['output'] = 'lost_or_stolen_card'
                changed += 1
        c = contract(hashes, 'x', 10, 0)
        root = audit.merkle_root(cheat)
        caught = 0
        for t in range(args.trials):
            nonce = 'lazy-%d-%d' % (m, t)
            c['nonce_commitment'] = audit.nonce_commitment(nonce)
            sample = audit.sample_indices(digest(c), root, nonce, len(cheat), 10)
            caught += any(cheat[i]['output'] != reference[cheat[i]['id']] for i in sample)
        lazy.append({'bad_items': m, 'sample_size': 10, 'trials': args.trials, 'empirical_detection': caught / args.trials,
                     'theoretical_detection': audit.detection_probability(100, m, 10)})

    q_bound = audit.zero_failure_upper_bound(len(honest))
    scale = []
    for n in (10_000, 1_000_000):
        for fault in (0.01, 0.005, 0.001):
            for target in (0.95, 0.99):
                k = audit.required_sample(n, fault, target)
                scale.append({'items': n, 'fault_rate': fault, 'target_detection': target, 'sample_size': k,
                              'reference_compute_fraction': k / n})
    tolerance = [{'sample_size': k, 'allowance': t, 'assumed_honest_disagreement': q,
                  'false_rejection_probability': audit.binomial_tail(k, q, t)}
                 for k, t in ((1000, 0), (1000, 2), (1000, 5)) for q in (0.0005, 0.001)]
    report = {
        'kind': 'steppe-audit-demonstration',
        'labels': {'measured': 'recorded real outputs from Milestone 3 evidence; reference replayed from saved measurements',
                   'synthetic': 'fault injection or arithmetic; not an observation of any provider'},
        'cross_hardware_agreement': {
            'provider': 'NVIDIA RTX 2000 Ada, Transformers FP16 with FP32 attention scores, batch 8',
            'reference': 'Apple M2, MLX dense FP16, batch 1',
            'unique_items': len(honest), 'accepted_runs': len(nvidia), 'disagreements_per_run': disagreements,
            'honest_disagreement_95pct_upper_bound': q_bound,
            'note': 'Repeated runs share the same 100 inputs, so the bound uses 100 unique observations. Tight audit allowances need a larger agreement study.'},
        'cases': cases, 'lazy_provider_detection': lazy, 'scaling_arithmetic': scale, 'allowance_tradeoff': tolerance,
        'deterrence_example': {'items': 1_000_000, 'sample_size': 1000, 'unit_price_usd': 0.0001, 'unit_cost_saved_usd': 0.00005,
                               'penalty': 'forfeit full batch payment', **audit.deterrence(1_000_000, 1000, 0.00005, 100.0)},
    }
    report['sha256'] = digest({k: v for k, v in report.items() if k != 'sha256'})
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    for case in cases:
        print(('ACCEPT' if case['accepted'] else 'REJECT'), '|', case['case'], '|', '; '.join(case['reasons']) or 'all sampled outputs verified')
    for row in lazy:
        print('lazy provider, %2d/100 bad, k=10: detected %.3f (theory %.3f)' % (row['bad_items'], row['empirical_detection'], row['theoretical_detection']))
    print('honest cross-hardware disagreement: %s per run; 95%% upper bound %.4f' % (disagreements, q_bound))
    for row in scale:
        if row['target_detection'] == 0.99:
            print('n=%9d fault %.3f -> audit %5d items (%.3f%% of batch)' % (row['items'], row['fault_rate'], row['sample_size'], 100 * row['reference_compute_fraction']))
    print('wrote', out)


if __name__ == '__main__':
    main()
