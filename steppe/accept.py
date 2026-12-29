"""steppe accept: should you keep the GPU you just rented?

    python3 -m steppe accept --model-dir DIR --advertised "RTX 4090 24GB" --receipt receipt.json
    python3 -m steppe accept-verify receipt.json

Four checks, reported separately: does it work, is it the advertised hardware, does it run at the
expected speed, and are its answers right against a trusted reference. The verdict is KEEP,
RETURN or CAN'T TELL with one plain sentence. KEEP is only given when all four ran and passed.

Wrong answers are run again under Steppe's pinned safe runtime (FP32 attention scores). Wrong as
configured but right under the safe runtime is a software setting, not the machine: the November
FP16 incident is that case. Wrong under the safe runtime, repeatably, is RETURN.

The receipt is a sealed JSON file anyone can re-check. It holds no hostnames, IP addresses,
serial numbers, UUIDs, user names, paths, keys, or a buyer's own prompts and answers.
Output agreement is not model identity, hardware authenticity or correctness.
"""
import argparse
import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

from . import audit
from .engine import canonical

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / 'data/accept-reference.json'
SPEEDS = ROOT / 'data/accept-speeds.json'
TOOL_VERSION = 'accept-1'
PASS, FAIL, CANT = 'pass', 'fail', 'cant_tell'
KEEP, RETURN, CANT_TELL = 'KEEP', 'RETURN', "CAN'T TELL"
PLANTS = ('none', 'weight-int4', 'weight-bitflip', 'intermittent', 'slow', 'no-gpu')


def result(status, reason, cause=None, **details):
    return {'status': status, 'reason': reason, 'cause': cause, **details}


# ---------- the four checks (pure functions over measured facts) ----------

def check_works(facts):
    if not facts.get('compute_available'):
        return result(CANT, facts.get('compute_error') or 'The GPU could not be used, so nothing else could be tested.', 'unknown')
    if facts.get('matmul_finite') is None or facts.get('matmul_matches_cpu') is None:
        return result(CANT, 'The matrix-multiply check did not run.', 'unknown')
    if not facts['matmul_finite']:
        return result(FAIL, 'A matrix multiply on the GPU returned non-finite numbers.', 'machine')
    if not facts['matmul_matches_cpu']:
        return result(FAIL, 'A matrix multiply on the GPU gave a different result from the same multiply on the CPU.', 'machine')
    if not facts.get('model_hashes_ok'):
        return result(CANT, 'The model files did not match their pinned hashes, so the answers were not tested.', 'software')
    return result(PASS, 'It computes, and the pinned model loaded with every file hash matching.')


def _norm(name):
    name = (name or '').lower().replace('nvidia', '').replace('geforce', '')
    return ' '.join(re.findall(r'[a-z]+|\d+', name))


def parse_advertised(text):
    """'RTX 4090 24GB' -> name 'rtx 4090', memory 24.0 GB."""
    if not text:
        return None
    memory = re.search(r'(\d+(?:\.\d+)?)\s*(?:gb|gib)\b', text, re.I)
    name = re.sub(r'(\d+(?:\.\d+)?)\s*(?:gb|gib)\b', '', text, flags=re.I)
    return {'name': _norm(name), 'memory_gb': float(memory.group(1)) if memory else None}


def check_hardware(facts, advertised):
    wanted = parse_advertised(advertised)
    seen = facts.get('device_name')
    if not seen:
        return result(CANT, 'The device could not be read.', 'unknown')
    if not wanted:
        return result(CANT, 'No advertised hardware was given (--advertised), so it could not be compared.', None, seen=seen)
    got = _norm(seen)
    if not all(word in got.split() for word in wanted['name'].split()):
        return result(FAIL, 'It was advertised as %s but reports %s.' % (advertised, seen), 'machine', seen=seen)
    memory = facts.get('memory_gb')
    if wanted['memory_gb'] and memory and abs(memory - wanted['memory_gb']) > 0.1 * wanted['memory_gb']:
        return result(FAIL, 'It was advertised with %g GB but reports %.1f GB.' % (wanted['memory_gb'], memory), 'machine', seen=seen)
    return result(PASS, 'It reports the advertised %s.' % seen, seen=seen)


def expected_speed(device_name, given=None):
    if given:
        return {'requests_per_second': float(given), 'source': 'given with --expected-rps'}
    table = json.loads(SPEEDS.read_text())['measured']
    got = _norm(device_name)
    for row in table:
        if _norm(row['device']) == got:
            return {'requests_per_second': row['requests_per_second'], 'source': row['source']}
    return None


def check_speed(facts, expected):
    measured = facts.get('requests_per_second')
    if not measured:
        return result(CANT, 'Speed was not measured.', 'unknown')
    limit, default = facts.get('power_limit_w'), facts.get('power_default_limit_w')
    if limit and default and limit < 0.9 * default:
        return result(FAIL, 'Its power limit is set to %.0f W, below the %.0f W default, so it runs slower than this GPU should.' % (limit, default),
                      'machine', measured_rps=measured)
    if not expected:
        return result(CANT, 'Steppe has no measured speed for this device yet, and none was given (--expected-rps).', None, measured_rps=measured)
    if measured < 0.5 * expected['requests_per_second']:
        return result(FAIL, 'It ran at %.2f requests a second, under half the expected %.2f.' % (measured, expected['requests_per_second']),
                      'machine', measured_rps=measured, expected=expected)
    return result(PASS, 'It ran at %.2f requests a second, against %.2f expected.' % (measured, expected['requests_per_second']),
                  measured_rps=measured, expected=expected)


def compare_answers(records, reference, logprob_tau=None):
    """Labels decide. Logprobs are compared only if a threshold is set (chosen from the catch study)."""
    ref = {r['id']: r for r in reference['records']}
    ids = [r['id'] for r in records if r['id'] in ref]
    wrong = [r['id'] for r in records if r['id'] in ref and r['label'] != ref[r['id']]['label']]
    invalid = sum(1 for r in records if r['label'] is None)
    worst = 0.0
    if logprob_tau is not None:
        for r in records:
            for a, b in zip(ref[r['id']]['logprobs'], r.get('logprobs') or []):
                worst = max(worst, abs(a - b) if b is not None and math.isfinite(b) else math.inf)
    ok = not wrong and (logprob_tau is None or worst <= logprob_tau)
    return {'ok': ok, 'compared': len(ids), 'differing': len(wrong), 'invalid': invalid,
            'max_logprob_diff': worst if logprob_tau is not None else None, 'differing_ids': wrong[:20]}


def diagnose(configured, safe, repeat, runtime):
    """Separate a software setting from the machine.

    configured: answers under the runtime the buyer asked for. safe and repeat: the pinned safe runtime,
    run only when needed (None if not run)."""
    if configured['ok']:
        return result(PASS, 'Its answers match the reference on %d of %d requests.' % (configured['compared'], configured['compared']))
    if safe is None:
        return result(CANT, 'The answers differed and the safe rerun did not run.', 'unknown')
    if runtime != 'safe' and safe['ok']:
        return result(PASS, ('With the %s setting, %d of %d answers were wrong (%d invalid), but under the pinned safe runtime every answer '
                             'matches. That is a software setting, not this machine.') % (runtime, configured['differing'], configured['compared'],
                                                                                         configured['invalid']),
                      None, software_setting=runtime)
    if repeat is None:
        return result(CANT, 'The answers differed under the safe runtime and could not be repeated.', 'unknown')
    if safe['differing_ids'] != repeat['differing_ids'] or safe['ok'] != repeat['ok']:
        return result(FAIL, 'Its answers changed from one run to the next under the same settings: an intermittent fault.', 'machine')
    if safe['ok']:
        return result(PASS, 'Its answers match the reference under the safe runtime.')
    return result(FAIL, ('Under the pinned safe runtime, %d of %d answers differ from the reference, the same on a repeat run. '
                         'It computes differently, which can come from the machine or its driver.') % (safe['differing'], safe['compared']), 'machine')


def _clause(reason):
    first = reason.split()[0]
    return reason if first in ('PyTorch', 'GPU', 'CUDA') or first[1:2].isupper() else reason[0].lower() + reason[1:]


def decide(checks):
    order = ('works', 'hardware', 'speed', 'answers')
    for name in order:
        if checks[name]['status'] == FAIL and checks[name].get('cause') == 'machine':
            return RETURN, 'Return it: ' + _clause(checks[name]['reason'])
    for name in order:
        if checks[name]['status'] != PASS:
            return CANT_TELL, "Can't tell: " + _clause(checks[name]['reason'])
    note = checks['answers'].get('software_setting')
    sentence = 'Keep it: it works, is the advertised hardware, runs at the expected speed and its answers match the reference.'
    if note:
        sentence += ' Your %s setting gave wrong answers here; use the pinned safe runtime instead.' % note
    return KEEP, sentence


# ---------- receipt ----------

PRIVATE = re.compile(r'(\b\d{1,3}(?:\.\d{1,3}){3}\b|GPU-[0-9a-f]{8}-|/home/|/root/|/Users/|[A-Za-z]:\\\\)')


def leaves(answers):
    """The same Merkle leaves as steppe check: id, hash of the public request text, label or INVALID."""
    texts = {r['id']: r['text'] for r in json.loads((ROOT / 'data/banking77-evaluation.json').read_text())}
    return [{'id': r['id'], 'input_sha256': hashlib.sha256(texts[r['id']].encode()).hexdigest(), 'output': r['label'] or 'INVALID'}
            for r in answers]


def seal(body):
    return hashlib.sha256(canonical(body).encode()).hexdigest()


def build_receipt(checks, verdict, sentence, facts, answers, workload_hash, reference_hash, artifact_hash, timing, plant, runtime,
                  buyer=None):
    hardware = {k: facts.get(k) for k in ('device', 'device_name', 'memory_gb', 'sm_count', 'compute_capability', 'driver_version',
                                         'cuda_version', 'torch_version', 'power_limit_w', 'power_default_limit_w')}
    body = {'tool': TOOL_VERSION, 'verdict': verdict, 'sentence': sentence, 'checks': checks, 'hardware': hardware,
            'runtime': runtime, 'planted_fault': plant if plant != 'none' else None,
            'artifact_hash': artifact_hash, 'workload_hash': workload_hash, 'reference_hash': reference_hash,
            'answers': [{'id': r['id'], 'raw': r['raw'], 'label': r['label']} for r in answers],
            'answers_root': audit.merkle_root(leaves(answers)) if answers else None,
            'buyer_prompts': buyer, 'timing_seconds': timing,
            'scope': 'Output agreement is not model identity, hardware authenticity or correctness.'}
    if hardware['device'] == 'cpu':
        body['device_note'] = 'Run on a CPU, not a GPU. Its speed is not a GPU benchmark.'
    if body['planted_fault']:
        body['label'] = 'Planted (synthetic) fault for testing; not an observation of a real machine.'
    text = canonical(body)
    if PRIVATE.search(text):
        raise ValueError('Receipt would contain an address, device UUID or path; refusing to write it')
    return {**body, 'seal': seal(body)}


def verify_receipt(receipt, reference=None):
    body = {k: v for k, v in receipt.items() if k != 'seal'}
    problems = []
    if seal(body) != receipt.get('seal'):
        problems.append('seal does not match the contents')
    if (audit.merkle_root(leaves(receipt['answers'])) if receipt['answers'] else None) != receipt['answers_root']:
        problems.append('answers do not match their Merkle root')
    reference = reference or json.loads(REFERENCE.read_text())
    if receipt['reference_hash'] == reference_hash(reference) and receipt['answers']:
        again = compare_answers(receipt['answers'], reference)
        if receipt['checks']['answers']['status'] == PASS and not again['ok'] and not receipt['checks']['answers'].get('software_setting'):
            problems.append('the receipt says the answers passed but they differ from the reference')
    return {'ok': not problems, 'problems': problems, 'verdict': receipt['verdict']}


def reference_hash(reference):
    return hashlib.sha256(canonical(reference).encode()).hexdigest()


# ---------- buyers' own prompts (answers stay on the machine) ----------

def compare_buyer(prompts, answers, reference_answers):
    """Exact text comparison after trimming. Only hashes and counts leave this function."""
    if len(prompts) != len(answers) or len(prompts) != len(reference_answers):
        raise ValueError('Prompts, answers and reference must have the same length')
    same = sum(1 for a, b in zip(answers, reference_answers) if a.strip() == b.strip())
    return {'prompts_sha256': hashlib.sha256(canonical(prompts).encode()).hexdigest(),
            'reference_sha256': hashlib.sha256(canonical(reference_answers).encode()).hexdigest(),
            'answers_sha256': hashlib.sha256(canonical(answers).encode()).hexdigest(),
            'compared': len(prompts), 'matching': same, 'ok': same == len(prompts)}


# ---------- orchestration ----------

def run(probe, *, advertised=None, expected_rps=None, runtime='safe', logprob_tau=None, plant='none', buyer=None):
    """probe: an object with facts(), answers(runtime, attempt) and buyer_answers(prompts).
    The real one is steppe.accept_runtime.TorchProbe; tests use a fake."""
    began = time.perf_counter()
    reference = json.loads(REFERENCE.read_text())
    facts = probe.facts()
    checks = {'works': check_works(facts)}
    checks['hardware'] = check_hardware(facts, advertised)
    answers_run, timing = [], {'facts': time.perf_counter() - began}
    can_run = facts.get('compute_available') and facts.get('model_hashes_ok')
    if can_run:
        t = time.perf_counter()
        answers_run, rps = probe.answers(runtime, 0)
        timing['answers'] = time.perf_counter() - t
        facts['requests_per_second'] = rps
        configured = compare_answers(answers_run, reference, logprob_tau)
        safe = repeat = None
        if not configured['ok']:
            t = time.perf_counter()
            safe_run, _ = probe.answers('safe', 1) if runtime != 'safe' else (answers_run, rps)
            safe = compare_answers(safe_run, reference, logprob_tau)
            if not (runtime != 'safe' and safe['ok']):
                repeat = compare_answers(probe.answers('safe', 2)[0], reference, logprob_tau)
            timing['rerun'] = time.perf_counter() - t
        checks['answers'] = diagnose(configured, safe, repeat, runtime)
        checks['speed'] = check_speed(facts, expected_speed(facts.get('device_name'), expected_rps))
    else:
        checks['answers'] = result(CANT, 'Answers were not tested because the model could not run.', 'unknown')
        checks['speed'] = result(CANT, 'Speed was not measured because the model could not run.', 'unknown')
    buyer_result = None
    if buyer and can_run:
        buyer_result = compare_buyer(buyer['prompts'], probe.buyer_answers(buyer['prompts']), buyer['reference'])
        if not buyer_result['ok']:
            checks['answers'] = result(FAIL if checks['answers']['status'] == PASS else checks['answers']['status'],
                                       '%d of %d of your own prompts gave different answers from your reference.' % (
                                           buyer_result['compared'] - buyer_result['matching'], buyer_result['compared']), 'unknown')
    verdict, sentence = decide(checks)
    timing['total'] = time.perf_counter() - began
    return build_receipt(checks, verdict, sentence, facts, answers_run, reference['workload_hash'], reference_hash(reference),
                         reference['artifact_hash'], timing, plant, runtime, buyer_result)


def add_arguments(parser):
    parser.add_argument('--model-dir', default='/models/steppe-fp16', help='the pinned FP16 model; every file hash is checked')
    parser.add_argument('--advertised', help='what you rented, e.g. "RTX 4090 24GB"')
    parser.add_argument('--expected-rps', type=float, help='expected requests a second on this workload, if Steppe has none')
    parser.add_argument('--runtime', choices=('safe', 'fp16-eager'), default='safe',
                        help='safe: FP32 attention scores (default). fp16-eager: the setting behind the November incident')
    parser.add_argument('--device', choices=('auto', 'cuda', 'cpu'), default='auto')
    parser.add_argument('--limit', type=int, help='use only the first N requests (faster, weaker)')
    parser.add_argument('--prompts', help='your own prompts: a JSON list of strings; they stay on this machine')
    parser.add_argument('--prompt-reference', help='your trusted answers to --prompts: a JSON list of strings')
    parser.add_argument('--plant', choices=PLANTS, default='none', help='testing only: plant a synthetic fault')
    parser.add_argument('--receipt', default='steppe-receipt.json')


def main(args):
    from .accept_runtime import TorchProbe
    buyer = None
    if args.prompts:
        if not args.prompt_reference:
            raise SystemExit('--prompts needs --prompt-reference')
        buyer = {'prompts': json.loads(Path(args.prompts).read_text()), 'reference': json.loads(Path(args.prompt_reference).read_text())}
    probe = TorchProbe(args.model_dir, device=args.device, limit=args.limit, plant=args.plant)
    receipt = run(probe, advertised=args.advertised, expected_rps=args.expected_rps, runtime=args.runtime, plant=args.plant,
                  buyer=buyer, logprob_tau=json.loads(REFERENCE.read_text()).get('logprob_tau'))
    Path(args.receipt).write_text(json.dumps(receipt, indent=1, ensure_ascii=False) + '\n')
    for name in ('works', 'hardware', 'speed', 'answers'):
        print('%-9s %-10s %s' % (name, receipt['checks'][name]['status'], receipt['checks'][name]['reason']))
    print('\n%s. %s\nReceipt: %s (seal %s)' % (receipt['verdict'], receipt['sentence'], args.receipt, receipt['seal'][:16]))
    return 0 if receipt['verdict'] == KEEP else 2 if receipt['verdict'] == RETURN else 3


def verify_main(path):
    report = verify_receipt(json.loads(Path(path).read_text()))
    print('receipt %s: %s' % ('verified' if report['ok'] else 'NOT verified', '; '.join(report['problems']) or report['verdict']))
    return 0 if report['ok'] else 1
