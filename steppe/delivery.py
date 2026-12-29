"""One verified, grid-interactive delivery, end to end, through the real STEPPE engine.

1. The buyer seals an audit secret. The contract fixes the inputs, model, acceptance
   floor, deadline, peak-window terms and audit terms; its hash binds them all.
2. The engine plans with the authoritative planner (peak windows included), then
   executes. When the grid operator signals a peak, it stops at a durable checkpoint.
   The process ends, and a new process resumes later without repeating finished work.
3. The receipt carries a Merkle commitment to every accepted output.
4. The buyer reveals the secret, derives the sample, checks each opened answer against
   the commitment and re-executes the sampled inputs independently.
5. A Verified Compute Certificate summarizes delivery, grid behaviour and the audit.

Executor: the pinned Naive Bayes regression classifier on the real 100-item Banking77
evaluation set. It was trained on 8 examples and calibrated on 4 different held-out
examples. This is real local computation, but not the language model. The LLM engine
shares the same grid gate, commitment, planner and audit, so the identical flow runs
with the MLX adapter on a Mac or the worker on a GPU.
"""
import argparse
import json
import secrets
from datetime import datetime
from pathlib import Path

from . import audit
from .engine import Engine, calibrate, canonical, digest, grid_events_consistent, now, predict, train, verify_receipt
from .planner import Contract, Provider, solve

ROOT = Path(__file__).resolve().parents[1]
LABELS = ['card_arrival', 'cash_withdrawal_charge', 'lost_or_stolen_card', 'card_payment_wrong_exchange_rate']
CONFIG = {'precision': 'python-float64', 'tokenizer': 'ascii-lower-words-v1', 'decoding': 'argmax'}
PROVIDER = {'id': 'local', 'jurisdiction': 'local-device-unattested', 'hardware': 'cpu', 'software': 'python-stdlib', 'authorized': True,
            'verified': True, 'price_usd_hour': 0, 'interface': 'in-process', 'evidence': 'Direct execution on this machine only'}
NB_REFERENCE = 'independent re-execution of the pinned model by the buyer'
NB_LIMITATIONS = ['Executor is the pinned Naive Bayes regression classifier, not the language model',
                  'The grid signal is simulated; no grid operator or Mongolian site participated',
                  'Local execution: physical location and hardware are not attested',
                  'Hashes and Merkle proofs establish consistency, not a cryptographic proof that a specific model ran']
LLM_PROVIDER = {'id': 'local', 'jurisdiction': 'local-device-unattested', 'hardware': 'apple-metal', 'software': 'mlx', 'authorized': True,
                'verified': True, 'price_usd_hour': 0, 'interface': 'in-process', 'evidence': 'direct calibration on this device'}
LLM_REFERENCE = ('buyer-side re-run of sampled items with the same pinned 4-bit MLX model; '
                 'same machine and same loaded weights, not independent hardware')
LLM_LIMITATIONS = ['Executor is the pinned local Apple M2 MLX 4-bit language model, not an NVIDIA GPU benchmark',
                   'The audit reference re-runs the same loaded weights on the same machine; it is not independent hardware',
                   'The grid signal is simulated; no grid operator or Mongolian site participated',
                   'Local execution: physical location and hardware are not attested',
                   'Hashes and Merkle proofs establish consistency, not a cryptographic proof that a specific model ran']


def assets():
    train_rows = [r for r in json.loads((ROOT / 'data/banking77-full-train.json').read_text()) if r['label'] in LABELS]
    seen = {r['id'] for r in train_rows}
    held_out = [r for r in json.loads((ROOT / 'data/banking77-calibration.json').read_text()) if r['id'] not in seen]
    rows = json.loads((ROOT / 'data/banking77-evaluation.json').read_text())
    return train_rows, held_out, rows


def build_contract(run_id, rows, model, cal, nonce, sample_size=20, deadline_seconds=3600, peak_windows=(), start=None):
    import time
    start = time.time() if start is None else start
    return {'id': run_id, 'version': 1, 'workload': 'text-classification', 'dataset_hash': digest(rows), 'model_hash': digest(model),
            'config': CONFIG, 'output_format': 'json-label-v1',
            'min_accuracy': min(cal['accuracy'], 0.65),  # floor from held-out calibration only; never from the test set
            'completion_fraction': 1.0, 'budget_usd': 0, 'deadline_epoch': start + deadline_seconds, 'providers': ['local'],
            'jurisdictions': ['local-device-unattested'], 'hardware': ['cpu'], 'software': ['python-stdlib'], 'sensitivity': 'public',
            'retry_limit': 2, 'exceptions': [], 'pricing': 'zero external charge; local electricity and hardware excluded',
            'grid': {'peak_windows': [list(w) for w in peak_windows], 'resume_seconds': 120},
            # the stdlib classifier is re-executed by the same deterministic code, so no honest difference is expected
            'audit': {'scheme': 'steppe-commit-audit-v1', 'nonce_commitment': audit.nonce_commitment(nonce), 'sample_size': sample_size, 'max_mismatches': 0}}


def llm_calibration(adapter, model, calrows):
    """Run the adapter on the held-out calibration rows, as llm.run_benchmark does."""
    results = [adapter.predict(row['text']) for row in calrows]
    warm = max(sum(r['seconds'] for r in results), 1e-9)
    return {'timestamp': now(), 'model_hash': digest(model), 'dataset_hash': digest(calrows), 'config': model['config'], 'sample_count': len(results),
            'startup_seconds': getattr(adapter, 'cold_seconds', 0.0), 'warm_seconds': warm, 'items_per_second': len(results) / warm,
            'accuracy': sum(r['label'] == row['label'] for r, row in zip(results, calrows)) / len(results), 'raw': results}


def build_llm_contract(run_id, lock, rows, model, nonce, sample_size=20, deadline_seconds=3600, peak_windows=(), start=None):
    """llm.run_benchmark's contract plus the same grid and audit terms as build_contract, with an honest-difference allowance."""
    import time
    allowance = audit.allowance_terms(sample_size)
    start = time.time() if start is None else start
    return {'id': run_id, 'version': 1, 'workload': 'text-classification', 'dataset_hash': digest(rows), 'model_hash': digest(model),
            'config': model['config'], 'output_format': 'json-label-v1', 'min_accuracy': lock['acceptance']['accuracy'],
            'completion_fraction': lock['acceptance']['valid_fraction'], 'budget_usd': 0, 'deadline_epoch': start + deadline_seconds,
            'providers': ['local'], 'jurisdictions': ['local-device-unattested'], 'hardware': ['apple-metal'], 'software': ['mlx'],
            'sensitivity': 'public', 'retry_limit': 0, 'exceptions': [], 'pricing': 'zero external invoice; electricity/hardware unknown',
            'grid': {'peak_windows': [list(w) for w in peak_windows], 'resume_seconds': 120},
            'audit': {'scheme': 'steppe-commit-audit-v1', 'nonce_commitment': audit.nonce_commitment(nonce), 'sample_size': sample_size,
                      # a language model may differ honestly between machines: allow for the stated (borrowed) honest rate
                      'max_mismatches': allowance['differences_allowed'], 'allowance': allowance}}


class OperatorSignal:
    """Stand-in for the grid operator's signal: the grid needs the power after `allow` work items."""
    def __init__(self, allow):
        self.allow = allow

    def __call__(self):
        self.allow -= 1
        return self.allow >= 0


def audit_receipt(receipt, nonce, texts, reexecute, reference_label=NB_REFERENCE):
    """Buyer side: check the commitment, derive the sample, verify proofs and re-execute the sampled inputs."""
    p = receipt['payload']
    terms = p['contract']['audit']
    reasons = []
    if not verify_receipt(receipt):
        reasons.append('receipt fails integrity, commitment or grid-event checks')
    if audit.nonce_commitment(nonce) != terms['nonce_commitment']:
        reasons.append('revealed secret does not match the pre-execution commitment')
    oc = p['output_commitment']
    records = [{'id': o['id'], 'input_sha256': h, 'output': o['label']} for o, h in zip(p['outputs'], oc['input_sha256'])]
    k = min(terms['sample_size'], len(records))
    sample = audit.sample_indices(p['contract_hash'], oc['root'], nonce, len(records), k)
    openings = audit.open_sample(records, sample)  # sent by the provider in practice
    checked = []
    for o in openings:
        r = o['record']
        proof_ok = audit.verify_proof(r, o['proof'], oc['root'])
        text = texts[r['id']]
        input_ok = r['input_sha256'] == __import__('hashlib').sha256(text.encode()).hexdigest()
        reference = reexecute(text)
        checked.append({'index': o['index'], 'id': r['id'], 'proof_valid': proof_ok, 'input_hash_valid': input_ok,
                        'provider_output': r['output'], 'reference_output': reference, 'match': reference == r['output']})
    mismatches = sum(not c['match'] for c in checked)
    if any(not c['proof_valid'] or not c['input_hash_valid'] for c in checked):
        reasons.append('an opened answer is not covered by the commitment')
    if mismatches > terms['max_mismatches']:
        reasons.append('%d re-executed answers differ (allowance %d)' % (mismatches, terms['max_mismatches']))
    return {'accepted': not reasons, 'reasons': reasons, 'sample_size': k, 'mismatches': mismatches, 'checked': checked,
            'root': oc['root'], 'nonce_commitment': terms['nonce_commitment'], 'reference': reference_label}


def certificate(receipt, audit_report, production_plan=None, limitations=NB_LIMITATIONS):
    p = receipt['payload']
    attempts, accepted = p['attempts'], p['accepted_count']
    cert = {'kind': 'steppe-verified-compute-certificate-v1', 'issued': now(),
            'subject': {'provider': p['provider']['id'], 'hardware': p['provider']['hardware'], 'jurisdiction': p['provider']['jurisdiction']},
            'workload': {'contract_sha256': p['contract_hash'], 'dataset_sha256': p['dataset_hash'], 'model_sha256': p['model_hash'], 'items': accepted + p['rejected_count']},
            'delivery': {'state': p['state'], 'accepted': p['accepted'], 'accepted_count': accepted, 'accuracy': p['accuracy'],
                         'acceptance_floor': p['contract']['min_accuracy'],
                         'deadline_met': p['finished'] is not None and datetime.fromisoformat(p['finished']).timestamp() <= p['contract']['deadline_epoch'],
                         'receipt_sha256': receipt['sha256'], 'output_root': p['output_commitment']['root']},
            'grid': {'pauses': p['grid']['pauses'], 'resumes': p['grid']['resumes'], 'work_during_pause': 0 if grid_events_consistent(p['events']) else None,
                     'items_repeated_after_resume': attempts - (accepted + p['rejected_count'])},
            'audit': {k: audit_report[k] for k in ('accepted', 'sample_size', 'mismatches', 'nonce_commitment', 'reference')},
            'verdict': 'VERIFIED' if p['accepted'] and audit_report['accepted'] and grid_events_consistent(p['events']) else 'NOT VERIFIED',
            'limitations': list(limitations)}
    if production_plan is not None:
        cert['production_plan'] = production_plan
    cert['sha256'] = digest({k: v for k, v in cert.items() if k != 'sha256'})
    return cert


def verify_certificate(cert, receipt, audit_report):
    try:
        p = receipt['payload']
        return (cert['sha256'] == digest({k: v for k, v in cert.items() if k != 'sha256'}) and verify_receipt(receipt)
                and cert['delivery']['receipt_sha256'] == receipt['sha256'] and cert['delivery']['output_root'] == p['output_commitment']['root']
                and cert['workload']['contract_sha256'] == p['contract_hash'] and cert['audit']['accepted'] == audit_report['accepted']
                and cert['audit']['mismatches'] == audit_report['mismatches'] and cert['grid']['pauses'] == p['grid']['pauses']
                and (cert['verdict'] == 'VERIFIED') == (p['accepted'] and audit_report['accepted'] and grid_events_consistent(p['events'])))
    except (KeyError, TypeError):
        return False


def production_plan(deadline_hours):
    """Grid-aware plan at production scale with the authoritative planner: 1,000 units of 1,000
    requests each at the measured RTX 2000 Ada rate (100 requests in 2.2446 s warm), submitted
    16:00 with peak windows 17:00-22:00. Extrapolated, not executed."""
    windows = tuple((3600 + d * 86400, 6 * 3600 + d * 86400) for d in range(3))
    rate_units = 100 / 2.2446 / 1000
    gpu = Provider('rtx2000', rate_units, 240_000, startup=8.5, quantum=1, capacity=1, quality=0.91, jurisdiction='reference',
                   hardware='nvidia', software='transformers', model='frozen', evidence='measured')
    c = Contract(1000, 10_000_000, deadline_hours * 3600, min_quality=0.65, max_workers=1, jurisdictions=('reference',), hardware='nvidia',
                 software='transformers', model='frozen', chunk_sizes=(1000,), blackouts=windows, resume_seconds=120)
    plain = Contract(1000, 10_000_000, deadline_hours * 3600, min_quality=0.65, max_workers=1, jurisdictions=('reference',), hardware='nvidia',
                     software='transformers', model='frozen', chunk_sizes=(1000,))
    with_peak, without = solve(c, [gpu]), solve(plain, [gpu])
    return {'requests': 1_000_000, 'deadline_hours': deadline_hours, 'peak_window': '17:00-22:00, job submitted 16:00',
            'feasible': with_peak['feasible'], 'finish_hours_after_submit': with_peak.get('seconds', None) and with_peak['seconds'] / 3600,
            'finish_without_peak_hours': without.get('seconds', None) and without['seconds'] / 3600,
            'label': 'Planner output at measured RTX 2000 Ada throughput, extrapolated linearly; not executed'}


def deliver(out, nonce=None, shed_after=40, sample_size=20, llm=False, adapter=None, reference=None):
    """Default: Naive Bayes executor. llm=True (or an injected adapter): the same flow through
    LLMEngine with the pinned MLX adapter; `reference` is the buyer's re-run adapter (defaults to it)."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if (out / 'engine.sqlite3').exists():
        raise SystemExit('Use a new directory; existing evidence preserved.')
    nonce = nonce or secrets.token_hex(32)
    llm = llm or adapter is not None
    if llm:
        from . import llm as llm_module  # lazy: the default path never imports steppe.llm or mlx
        lock, rows, calrows, model = llm_module.assets()
        if adapter is None:
            llm_module.check_weights(model)  # real weights only; injected test adapters load no model
            adapter = llm_module.MLXAdapter()
        cal = llm_calibration(adapter, model, calrows)
        contract = build_llm_contract('steppe-grid-delivery-llm-' + out.name, lock, rows, model, nonce, sample_size)
        provider, make_engine = LLM_PROVIDER, lambda: llm_module.LLMEngine(out / 'engine.sqlite3', adapter)
        ref = reference or adapter
        reexecute, reference_label, limitations = (lambda text: ref.predict(text)['label']), LLM_REFERENCE, LLM_LIMITATIONS
    else:
        train_rows, held_out, rows = assets()
        model = train(train_rows)
        cal = calibrate(model, held_out, CONFIG)
        contract = build_contract('steppe-grid-delivery-' + out.name, rows, model, cal, nonce, sample_size)
        provider, make_engine = PROVIDER, lambda: Engine(out / 'engine.sqlite3')
        reexecute, reference_label, limitations = (lambda text: predict(json.loads(canonical(model)), text)), NB_REFERENCE, NB_LIMITATIONS
    for name, value in (('contract', contract), ('dataset', rows), ('model', model), ('calibration', cal)):
        (out / (name + '.json')).write_text(canonical(value) + '\n')

    engine = make_engine()
    run = engine.submit(contract, rows, model, provider, cal)
    engine.approve(run)
    engine.execute(run, grid_signal=OperatorSignal(shed_after))   # stops when the operator signals a peak
    paused_state = engine.get(run)['state']
    engine.db.close()                                              # the process ends during the peak
    engine = make_engine()                                         # a new process, after the peak
    engine.execute(run, grid_signal=lambda: True)
    receipt = engine.receipt(run)
    engine.db.close()

    texts = {r['id']: r['text'] for r in rows}
    report = audit_receipt(receipt, nonce, texts, reexecute, reference_label)
    plans = [production_plan(24), production_plan(10)]
    cert = certificate(receipt, report, plans, limitations)
    for name, value in (('receipt', receipt), ('audit', report), ('certificate', cert)):
        (out / (name + '.json')).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')
    return {'state_during_peak': paused_state, 'receipt': receipt, 'audit': report, 'certificate': cert,
            'verified': verify_certificate(cert, receipt, report)}


def main(argv=None):
    parser = argparse.ArgumentParser(description='Run one verified, grid-interactive delivery end to end')
    parser.add_argument('--out', default='artifacts/delivery')
    parser.add_argument('--nonce', help='buyer secret; random if omitted')
    parser.add_argument('--shed-after', type=int, default=40)
    parser.add_argument('--llm', action='store_true', help='execute with the pinned local MLX language model instead of Naive Bayes')
    args = parser.parse_args(argv)
    result = deliver(args.out, args.nonce, args.shed_after, llm=args.llm)
    c = result['certificate']
    print(json.dumps({'verdict': c['verdict'], 'certificate_verifies': result['verified'], 'state_during_peak': result['state_during_peak'],
                      'delivery': c['delivery'], 'grid': c['grid'], 'audit': c['audit'], 'production_plan': c['production_plan']}, indent=2))


if __name__ == '__main__':
    main()
