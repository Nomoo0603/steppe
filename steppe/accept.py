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
TOOL_VERSION = 'accept-2'
PASS, FAIL, CANT, NOT_JUDGED = 'pass', 'fail', 'cant_tell', 'not_judged'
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


MEMORY = re.compile(r'(\d+(?:\.\d+)?)\s*(?:gb|gib)\b', re.I)
MEMORY_TYPE = re.compile(r'\b(?:hbm\d*e?|gddr\d*x?)\b', re.I)
FORM_FACTOR = re.compile(r'\b(pcie|sxm\d*|nvl)\b', re.I)
FILLER = {'nvidia', 'geforce', 'tesla', 'quadro', 'generation', 'gpu', 'graphics'}


def _model_words(name):
    """The model and its variant, without vendor words, memory size, memory type or form factor.

    'NVIDIA GeForce RTX 4090 Laptop GPU' -> 'rtx 4090 laptop'; 'NVIDIA H100 80GB HBM3' -> 'h 100'."""
    text = FORM_FACTOR.sub(' ', MEMORY_TYPE.sub(' ', MEMORY.sub(' ', (name or '').lower())))
    words = [w for w in re.split(r'[^a-z0-9]+', text) if w and w not in FILLER]
    return ' '.join(re.findall(r'[a-z]+|\d+', ' '.join(words)))


def _form_factor(name):
    found = FORM_FACTOR.search(name or '')
    return re.sub(r'\d+', '', found.group(1).lower()) if found else None


def parse_advertised(text):
    """'RTX 4090 24GB' -> name 'rtx 4090', memory 24.0 GB."""
    if not text:
        return None
    memory = MEMORY.search(text)
    name = MEMORY.sub('', text)
    return {'name': _norm(name), 'model': _model_words(text), 'form_factor': _form_factor(text),
            'memory_gb': float(memory.group(1)) if memory else None}


def name_matches(seen, advertised, device='cuda'):
    """GPUs: the model and variant must match exactly, so an RTX 4090 D, a 4090 Laptop GPU or a 4070 Ti does not pass for an
    RTX 4090 or 4070. A form factor (PCIe, SXM, NVL) is compared only when the listing names one, and a GPU that does not
    report one counts as SXM. CPUs, used only to test the tool: every advertised word must appear."""
    wanted = parse_advertised(advertised)
    if device != 'cuda':
        return all(word in _norm(seen).split() for word in wanted['name'].split())
    if _model_words(seen) != wanted['model']:
        return False
    return wanted['form_factor'] is None or wanted['form_factor'] == (_form_factor(seen) or 'sxm')


def check_hardware(facts, advertised):
    wanted = parse_advertised(advertised)
    seen = facts.get('device_name')
    if not seen:
        return result(CANT, 'The device could not be read.', 'unknown')
    if not wanted:
        return result(CANT, 'No advertised hardware was given (--advertised), so it could not be compared.', None, seen=seen)
    if not name_matches(seen, advertised, facts.get('device', 'cuda')):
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
        return result(NOT_JUDGED, ('Speed was not judged: Steppe has no measured speed for this device and none was given (--expected-rps). '
                                   'It ran at %.2f requests a second.') % measured, None, measured_rps=measured)
    if measured < 0.5 * expected['requests_per_second']:
        return result(FAIL, 'It ran at %.2f requests a second, under half the expected %.2f.' % (measured, expected['requests_per_second']),
                      'machine', measured_rps=measured, expected=expected)
    return result(PASS, 'It ran at %.2f requests a second, against %.2f expected.' % (measured, expected['requests_per_second']),
                  measured_rps=measured, expected=expected)


def compare_answers(records, reference, logprob_tau=None, allowance=0):
    """Labels decide: up to `allowance` labels may differ. Logprobs are compared only if a threshold is set."""
    ref = {r['id']: r for r in reference['records']}
    ids = [r['id'] for r in records if r['id'] in ref]
    wrong = [r['id'] for r in records if r['id'] in ref and r['label'] != ref[r['id']]['label']]
    invalid = sum(1 for r in records if r['label'] is None)
    worst = 0.0
    if logprob_tau is not None:
        for r in records:
            for a, b in zip(ref[r['id']]['logprobs'], r.get('logprobs') or []):
                worst = max(worst, abs(a - b) if b is not None and math.isfinite(b) else math.inf)
    ok = len(wrong) <= allowance and (logprob_tau is None or worst <= logprob_tau)
    return {'ok': ok, 'compared': len(ids), 'differing': len(wrong), 'invalid': invalid,
            'max_logprob_diff': worst if logprob_tau is not None else None, 'differing_ids': wrong[:20]}


def _within(run, allowed):
    n = run['compared']
    if not run['differing']:
        return 'Its answers match the reference on %d of %d requests.' % (n, n)
    return ('%d of %d answers differ from the reference, within the allowance of %d for honest differences.'
            % (run['differing'], n, allowed))


def diagnose(configured, safe, repeat, runtime, allowed=0):
    """Separate a software setting from the machine.

    configured: answers under the runtime the buyer asked for. safe and repeat: the pinned safe runtime,
    run only when needed (None if not run). Up to `allowed` differing answers count as honest differences."""
    if configured['ok']:
        return result(PASS, _within(configured, allowed))
    if safe is None:
        return result(CANT, 'The answers differed and the safe rerun did not run.', 'unknown')
    if runtime != 'safe' and safe['ok']:
        return result(PASS, ('With the %s setting, %d of %d answers were wrong (%d invalid), but under the pinned safe runtime %s '
                             'That is a software setting, not this machine.') % (
                                 runtime, configured['differing'], configured['compared'], configured['invalid'],
                                 'every answer matches.' if not safe['differing'] else
                                 'they are within the allowance of %d for honest differences.' % allowed),
                      None, software_setting=runtime)
    if repeat is None:
        return result(CANT, 'The answers differed under the safe runtime and could not be repeated.', 'unknown')
    if safe['ok'] != repeat['ok']:
        return result(FAIL, ('Its answers changed from one run to the next under the same settings (%d, then %d of %d differ, '
                             'against %d allowed): an intermittent fault.') % (safe['differing'], repeat['differing'], safe['compared'],
                                                                               allowed), 'machine')
    if safe['ok']:
        return result(PASS, _within(safe, allowed))
    return result(FAIL, ('Under the pinned safe runtime, %d of %d answers differ from the reference, and %d on a repeat run, '
                         'more than the %d allowed for honest differences. It computes differently, which can come from the machine '
                         'or its driver.') % (safe['differing'], safe['compared'], repeat['differing'], allowed), 'machine')


def _clause(reason):
    first = reason.split()[0]
    return reason if first in ('PyTorch', 'GPU', 'CUDA') or first[1:2].isupper() else reason[0].lower() + reason[1:]


def decide(checks):
    order = ('works', 'hardware', 'speed', 'answers')
    for name in order:
        if checks[name]['status'] == FAIL and checks[name].get('cause') == 'machine':
            return RETURN, 'Return it: ' + _clause(checks[name]['reason'])
    for name in order:
        allowed = (PASS, NOT_JUDGED) if name == 'speed' else (PASS,)
        if checks[name]['status'] not in allowed:
            return CANT_TELL, "Can't tell: " + _clause(checks[name]['reason'])
    note = checks['answers'].get('software_setting')
    if checks['speed']['status'] == NOT_JUDGED:
        sentence = ('Keep it: it works, is the advertised hardware and its answers match the reference. '
                    'Speed was not judged, because Steppe has no measured speed for this device.')
    else:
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


WORKS_FACTS = ('compute_available', 'matmul_finite', 'matmul_matches_cpu', 'model_hashes_ok')


def build_receipt(checks, verdict, sentence, facts, answers, workload_hash, reference_hash, artifact_hash, timing, plant, runtime,
                  buyer=None, advertised=None, expected_rps=None, allowance=None, safe_answers=None):
    hardware = {k: facts.get(k) for k in ('device', 'device_name', 'memory_gb', 'sm_count', 'compute_capability', 'driver_version',
                                         'cuda_version', 'torch_version', 'power_limit_w', 'power_default_limit_w')}
    body = {'tool': TOOL_VERSION, 'verdict': verdict, 'sentence': sentence, 'checks': checks, 'hardware': hardware,
            'advertised': advertised, 'expected_rps_given': expected_rps, 'allowance': allowance, 'works_facts': {k: facts.get(k) for k in WORKS_FACTS},
            'runtime': runtime, 'planted_fault': plant if plant != 'none' else None,
            'artifact_hash': artifact_hash, 'workload_hash': workload_hash, 'reference_hash': reference_hash,
            'answers': [{'id': r['id'], 'raw': r['raw'], 'label': r['label']} for r in answers],
            'answers_root': audit.merkle_root(leaves(answers)) if answers else None,
            # the safe-runtime rerun, kept when a setting other than the safe runtime gave wrong answers, so that
            # blaming the setting instead of the machine can be recomputed
            'safe_answers': [{'id': r['id'], 'raw': r['raw'], 'label': r['label']} for r in safe_answers] if safe_answers else None,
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


CLAIMED = (
    'that these answers were produced on this machine, by this tool, at the time shown',
    "the device name, memory, SM count, driver and CUDA versions, which the machine's driver reports and its owner controls",
    'the matrix-multiply result and the model file hashes, as the tool reported them on that machine',
    'the speed, power limits and timings',
    'whether the run was on a CPU or used a planted fault, beyond what the receipt says',
)


def _same(a, b, keys=('status', 'reason')):
    return all(a.get(k) == b.get(k) for k in keys)


def verify_receipt(receipt, reference=None):
    """Re-check everything that can be recomputed from the receipt and the public reference, and list what cannot.

    The seal is a plain SHA-256, not a signature: anyone who edits a receipt can reseal it. So every check that the
    receipt's own records determine is recomputed, and the verdict must follow from the checks."""
    body = {k: v for k, v in receipt.items() if k != 'seal'}
    reference = reference or json.loads(REFERENCE.read_text())
    checks, hardware = receipt['checks'], receipt['hardware']
    problems, rechecked, not_rechecked = [], [], []

    if seal(body) != receipt.get('seal'):
        problems.append('seal does not match the contents')
    rechecked.append('seal: the file is unchanged since it was sealed (a plain hash: whoever edits a receipt can reseal it)')
    if (audit.merkle_root(leaves(receipt['answers'])) if receipt['answers'] else None) != receipt['answers_root']:
        problems.append('answers do not match their Merkle root')
    rechecked.append('answers: they match their Merkle root')

    allowed = 0
    if receipt.get('allowance'):
        stated = receipt['allowance']
        borrowed = stated['honest_rate_source'].startswith('borrowed')
        expected = audit.allowance_terms(len(reference['records']), None if borrowed else stated['honest_rate'])
        if stated['differences_allowed'] != expected['differences_allowed'] or stated['honest_rate'] != expected['honest_rate']:
            problems.append('the allowance does not follow from the stated honest rate')
        allowed = expected['differences_allowed']
        rechecked.append('allowance: %d differing answers, recomputed from the stated honest rate of %.2f%% (%s)' % (
            allowed, 100 * stated['honest_rate'], expected['honest_rate_source']))
    if receipt['reference_hash'] == reference_hash(reference) and receipt['answers']:
        again = compare_answers(receipt['answers'], reference, allowance=allowed)
        if checks['answers']['status'] == PASS and not again['ok'] and not checks['answers'].get('software_setting'):
            problems.append('the receipt says the answers passed but they differ from the reference')
        if checks['answers']['status'] == PASS and again['compared'] < len(reference['records']):
            problems.append('the receipt says the answers passed but only part of the workload was run')
        rechecked.append('answers: compared again with the public reference (%d of %d differ)' % (again['differing'], again['compared']))
        if checks['answers'].get('software_setting'):
            if receipt.get('safe_answers') is not None:
                rerun = compare_answers(receipt['safe_answers'], reference, allowance=allowed)
                if not rerun['ok'] or rerun['compared'] < len(reference['records']):
                    problems.append('the safe-runtime rerun does not support blaming the setting')
                rechecked.append('the safe-runtime rerun: compared with the public reference (%d of %d differ), so the setting, not the '
                                 'machine, gave the wrong answers' % (rerun['differing'], rerun['compared']))
            elif 'safe_answers' in receipt:
                problems.append('the safe-runtime rerun does not support blaming the setting')
            else:
                not_rechecked.append('the safe-runtime rerun behind blaming the setting: this receipt is older than accept-2 and '
                                     'does not record its answers')
    else:
        not_rechecked.append('answers against the reference: the receipt has no answers or names another reference')

    if decide(checks) != (receipt['verdict'], receipt['sentence']):
        problems.append('the verdict does not follow from the recorded checks')
    rechecked.append('verdict and sentence: recomputed from the recorded checks')

    measured = checks['speed'].get('measured_rps')
    if measured is None:
        expected_speed_check = result(CANT, checks['speed']['reason'], 'unknown')
    else:
        given = receipt.get('expected_rps_given')
        if 'expected_rps_given' not in receipt and str((checks['speed'].get('expected') or {}).get('source', '')).startswith('given'):
            given = checks['speed']['expected']['requests_per_second']
        expected_speed_check = check_speed(dict(hardware, requests_per_second=measured), expected_speed(hardware.get('device_name'), given))
    if not _same(expected_speed_check, checks['speed']):
        problems.append('the speed check does not follow from the recorded speed')
    rechecked.append("speed: recomputed from the recorded speed, power limits and Steppe's table of measured speeds")

    if 'advertised' in receipt:
        if not _same(check_hardware(hardware, receipt['advertised']), checks['hardware']):
            problems.append('the hardware check does not follow from the recorded device and listing')
        rechecked.append('hardware: recomputed from the recorded device and the advertised listing')
    else:
        not_rechecked.append('hardware against the listing: this receipt is older than accept-2 and does not record the listing')

    if 'works_facts' in receipt:
        if not _same(check_works(dict(receipt['works_facts'])), checks['works'], ('status', 'cause')):
            problems.append('the works check does not follow from the recorded matrix-multiply and model-hash results')
        rechecked.append('works: recomputed from the recorded matrix-multiply and model-hash results')
    else:
        not_rechecked.append('works: this receipt is older than accept-2 and does not record the matrix-multiply results')

    if (hardware.get('device') == 'cpu') != ('device_note' in receipt):
        problems.append('the CPU note does not match the recorded device')
    return {'ok': not problems, 'problems': problems, 'verdict': receipt['verdict'], 'rechecked': rechecked,
            'not_rechecked': not_rechecked, 'claimed': list(CLAIMED)}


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

def run(probe, *, advertised=None, expected_rps=None, runtime='safe', logprob_tau=None, plant='none', buyer=None, honest_rate=None):
    """probe: an object with facts(), answers(runtime, attempt) and buyer_answers(prompts).
    The real one is steppe.accept_runtime.TorchProbe; tests use a fake."""
    began = time.perf_counter()
    reference = json.loads(REFERENCE.read_text())
    allowance = audit.allowance_terms(len(reference['records']), honest_rate)
    allowed = allowance['differences_allowed']
    facts = probe.facts()
    checks = {'works': check_works(facts)}
    checks['hardware'] = check_hardware(facts, advertised)
    answers_run, safe_run, timing = [], None, {'facts': time.perf_counter() - began}
    can_run = facts.get('compute_available') and facts.get('model_hashes_ok')
    if can_run:
        t = time.perf_counter()
        answers_run, rps = probe.answers(runtime, 0)
        timing['answers'] = time.perf_counter() - t
        facts['requests_per_second'] = rps
        configured = compare_answers(answers_run, reference, logprob_tau, allowed)
        safe = repeat = None
        if not configured['ok']:
            t = time.perf_counter()
            safe_run, _ = probe.answers('safe', 1) if runtime != 'safe' else (None, rps)
            safe_run = answers_run if safe_run is None else safe_run
            safe = compare_answers(safe_run, reference, logprob_tau, allowed)
            if not (runtime != 'safe' and safe['ok']):
                repeat = compare_answers(probe.answers('safe', 2)[0], reference, logprob_tau, allowed)
            timing['rerun'] = time.perf_counter() - t
        checks['answers'] = diagnose(configured, safe, repeat, runtime, allowed)
        workload = len(reference['records'])
        if checks['answers']['status'] == PASS and configured['compared'] < workload:
            checks['answers'] = result(CANT, ('Only %d of %d requests were run (--limit), so the answers were not fully checked.'
                                              % (configured['compared'], workload)), 'unknown', **{k: v for k, v in checks['answers'].items()
                                                                                                  if k not in ('status', 'reason', 'cause')})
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
                         reference['artifact_hash'], timing, plant, runtime, buyer_result, advertised=advertised,
                         expected_rps=expected_rps, allowance=allowance,
                         safe_answers=safe_run if runtime != 'safe' and safe_run is not None else None)


def add_arguments(parser):
    parser.add_argument('--model-dir', default='/models/steppe-fp16', help='the pinned FP16 model; every file hash is checked')
    parser.add_argument('--advertised', help='what you rented, e.g. "RTX 4090 24GB"')
    parser.add_argument('--expected-rps', type=float, help='expected requests a second on this workload, if Steppe has none')
    parser.add_argument('--runtime', choices=('safe', 'fp16-eager'), default='safe',
                        help='safe: FP32 attention scores (default). fp16-eager: the setting behind the November incident')
    parser.add_argument('--device', choices=('auto', 'cuda', 'cpu'), default='auto')
    parser.add_argument('--limit', type=int, help='use only the first N requests (testing only: a partial run never gives KEEP)')
    parser.add_argument('--honest-rate', type=float,
                        help='the rate of honest differing answers to allow for (default: the borrowed rate in data/honest-differences.json)')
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
                  buyer=buyer, logprob_tau=json.loads(REFERENCE.read_text()).get('logprob_tau'), honest_rate=args.honest_rate)
    Path(args.receipt).write_text(json.dumps(receipt, indent=1, ensure_ascii=False) + '\n')
    for name in ('works', 'hardware', 'speed', 'answers'):
        print('%-9s %-10s %s' % (name, receipt['checks'][name]['status'], receipt['checks'][name]['reason']))
    a = receipt['allowance']
    print('\nAllowance: %d of %d answers may differ, for an honest rate of %.2f%% (%s). An honest supplier is rejected %.2f%% of the time; '
          'one at 3.5%% is missed %.0f%% of the time.' % (a['differences_allowed'], a['compared'], 100 * a['honest_rate'],
                                                         a['honest_rate_source'], 100 * a['honest_rejected'], 100 * a['bad_missed']['3.50%']))
    print('\n%s. %s\nReceipt: %s (seal %s)' % (receipt['verdict'], receipt['sentence'], args.receipt, receipt['seal'][:16]))
    return 0 if receipt['verdict'] == KEEP else 2 if receipt['verdict'] == RETURN else 3


def verify_main(path):
    report = verify_receipt(json.loads(Path(path).read_text()))
    if report['ok']:
        print('Receipt consistent. Its verdict, %s, follows from what it records.' % report['verdict'])
    else:
        print('Receipt INCONSISTENT: %s.' % '; '.join(report['problems']))
    print('\nRe-checked from the file and the public reference:')
    print('\n'.join('  - ' + line for line in report['rechecked']))
    if report['not_rechecked']:
        print('\nNot re-checked:')
        print('\n'.join('  - ' + line for line in report['not_rechecked']))
    print('\nOnly claimed, which no file can prove:')
    print('\n'.join('  - ' + line for line in report['claimed']))
    print('\nOutput agreement is not model identity, hardware authenticity or correctness.')
    return 0 if report['ok'] else 1
