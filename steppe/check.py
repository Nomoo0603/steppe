"""One-command correctness check of a GPU or inference provider.

    python3 -m steppe check --provider openrouter --model qwen/qwen-2.5-7b-instruct --reference my-trusted-run.json --yes

Sends a frozen, public classification workload to an OpenAI-compatible
chat-completions endpoint at temperature 0, commits to every answer with a
Merkle root before a secret sample is drawn, audits that sample against a
trusted reference, and compares every answer with the reference. Writes a JSON
report and prints a short agreement summary.

What it establishes: how often this provider's answers for this model agree
with a reference you trust, on public data, at the time of the run. What it
does not: it does not prove which model ran, does not inspect activations and
fits short, repeatable outputs only. A reference only means something for the
same model and prompt; use a run on hardware you control, or a provider you
trust, as the reference.

Network providers cost money. The command refuses to send requests unless
--yes is given, and it reads the API key from an environment variable only.
Standard library only.
"""
import argparse
import hashlib
import json
import os
import secrets
import statistics
from collections import Counter
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from . import audit
from .engine import canonical, digest

ROOT = Path(__file__).resolve().parents[1]

# Public OpenAI-compatible endpoints. Any other one works with --provider custom --base-url.
PRESETS = {
    'openrouter': 'https://openrouter.ai/api/v1',
    'together': 'https://api.together.xyz/v1',
    'fireworks': 'https://api.fireworks.ai/inference/v1',
    'deepinfra': 'https://api.deepinfra.com/v1/openai',
    'groq': 'https://api.groq.com/openai/v1',
}


def _labels_prompt(labels):
    lines = ' '.join('%d = %s.' % (i + 1, label) for i, label in enumerate(labels))
    return ('Classify the banking customer request into exactly one intent. ' + lines +
            ' Reply with ONLY the number of the intent. Request: ')


def workload(name):
    """Frozen public workloads. Returns rows, labels, prompt and a description."""
    if name == 'banking77-4':
        from .llm import LABELS, PROMPT
        rows = json.loads((ROOT / 'data/banking77-evaluation.json').read_text())
        return {'name': name, 'rows': rows, 'labels': list(LABELS), 'prompt': PROMPT,
                'max_tokens': 4, 'description': '100 Banking77 test requests, 4 intents (the NVIDIA reference workload)'}
    if name == 'banking77-77':
        lock = json.loads((ROOT / 'data/expanded-workload-lock.json').read_text())
        rows = json.loads((ROOT / 'data/banking77-full-test.json').read_text())
        labels = list(lock['labels'])
        return {'name': name, 'rows': rows, 'labels': labels, 'prompt': _labels_prompt(labels),
                'max_tokens': 6, 'description': '3,080 Banking77 test requests, 77 intents (prompt not yet calibrated)'}
    raise ValueError('Unknown workload %r' % name)


def parse_label(raw, labels):
    """The first whole number in the reply, mapped to a label; None if invalid."""
    text = (raw or '').strip()
    digits = ''
    for ch in text:
        if ch.isdigit():
            digits += ch
        elif digits:
            break
    if not digits:
        return None
    number = int(digits)
    return labels[number - 1] if 1 <= number <= len(labels) else None


def http_post(url, payload, headers, timeout):
    request = urllib.request.Request(url, data=json.dumps(payload).encode(), method='POST',
                                     headers={'Content-Type': 'application/json', **headers})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode())


EMPTY_CALL = {'prompt_tokens': None, 'completion_tokens': None, 'finish_reason': None, 'top_logprobs': None}


def first_token_logprobs(choice):
    """Top alternatives for the first generated token, if the endpoint returned logprobs."""
    try:
        first = choice['logprobs']['content'][0]
        return [[alt['token'], alt['logprob']] for alt in first.get('top_logprobs') or [first]]
    except (KeyError, IndexError, TypeError):
        return None


class ChatProvider:
    """An OpenAI-compatible /chat/completions endpoint, called at temperature 0 and top_p 1.

    system: an explicit system message. Without one, some chat templates insert their own
    default (Qwen2.5's does), which may differ between a provider and your reference.
    logprobs: request this many top alternatives for each generated token, where supported.
    route: OpenRouter only; pin one upstream provider and disable fallbacks so a run does
    not silently mix endpoints."""

    network = True

    def __init__(self, base_url, model, api_key, timeout=60, retries=2, post=http_post, system=None, logprobs=0, route=None):
        self.url = base_url.rstrip('/') + '/chat/completions'
        self.model, self.api_key, self.timeout, self.retries, self.post = model, api_key, timeout, retries, post
        self.system, self.logprobs, self.route = system, logprobs, route

    def payload(self, row, task):
        messages = ([{'role': 'system', 'content': self.system}] if self.system else []) + \
                   [{'role': 'user', 'content': task['prompt'] + row['text']}]
        payload = {'model': self.model, 'temperature': 0, 'top_p': 1, 'max_tokens': task['max_tokens'], 'messages': messages}
        if self.logprobs:
            payload.update(logprobs=True, top_logprobs=self.logprobs)
        if self.route:
            payload['provider'] = {'order': [self.route], 'allow_fallbacks': False}
        return payload

    def predict(self, row, task):
        payload = self.payload(row, task)
        headers = {'Authorization': 'Bearer ' + self.api_key} if self.api_key else {}
        error = None
        for attempt in range(self.retries + 1):
            started = time.perf_counter()
            try:
                data = self.post(self.url, payload, headers, self.timeout)
                choice = data['choices'][0]
                usage = data.get('usage') or {}
                return {'raw': choice['message'].get('content') or '', 'seconds': time.perf_counter() - started, 'error': None,
                        'served_model': data.get('model'), 'provider_note': data.get('provider'),
                        'prompt_tokens': usage.get('prompt_tokens'), 'completion_tokens': usage.get('completion_tokens'),
                        'finish_reason': choice.get('finish_reason'), 'top_logprobs': first_token_logprobs(choice)}
            except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError, TypeError) as exc:
                error = type(exc).__name__
                if attempt < self.retries:
                    time.sleep(min(2 ** attempt, 8))
        return {'raw': '', 'seconds': None, 'error': error, 'served_model': None, 'provider_note': None, **EMPTY_CALL}


def load_outputs(path):
    """id -> label from a saved run: a check report, a STEPPE outputs or receipt
    file, or a raw results file such as the NVIDIA reference runs."""
    data = json.loads(Path(path).read_text())
    if isinstance(data, dict) and data.get('kind') == 'steppe-provider-check':
        return {r['id']: r['label'] for r in data['records']}
    payload = data.get('payload', data) if isinstance(data, dict) else data
    if isinstance(payload, dict):
        for key in ('outputs', 'results'):
            if key in payload:
                payload = payload[key]
                break
        else:
            if 'output' in payload and 'results' in payload['output']:
                payload = payload['output']['results']
    if not isinstance(payload, list) or not all(isinstance(r, dict) and 'id' in r for r in payload):
        raise ValueError('Unrecognised outputs file: %s' % path)
    return {r['id']: r.get('label') for r in payload}


class ReplayProvider:
    """Replays saved outputs, for offline demonstration and tests. No network."""

    network = False

    def __init__(self, path):
        self.outputs = load_outputs(path)

    def predict(self, row, task):
        label = self.outputs.get(row['id'])
        number = task['labels'].index(label) + 1 if label in task['labels'] else None
        return {'raw': str(number) if number else '', 'seconds': 0.0, 'error': None if row['id'] in self.outputs else 'missing',
                'served_model': None, 'provider_note': 'replay', **EMPTY_CALL}


DEFAULT_REFERENCE = 'evidence/milestone3/local-fp16.json'


def run_check(provider, task, reference, *, provider_name, model, limit=None, sample_size=20,
              max_mismatches=0, nonce=None, progress=None, honest_rate=None):
    """max_mismatches: audited answers allowed to differ. 'honest' chooses it from the stated honest rate
    (honest_rate, or the borrowed rate in data/honest-differences.json); the report states both errors either way."""
    rows = task['rows'][:limit] if limit else task['rows']
    if not rows:
        raise ValueError('No requests to send')
    k = max(1, min(sample_size, len(rows)))
    if max_mismatches == 'honest':
        max_mismatches = audit.choose_allowance(k, honest_rate or audit.honest_differences()['honest_rate'],
                                                audit.honest_differences()['false_reject_target'])
    allowance = audit.allowance_terms(k, honest_rate, allowed=max_mismatches)
    nonce = nonce or secrets.token_hex(16)
    input_hashes = [hashlib.sha256(r['text'].encode()).hexdigest() for r in rows]
    contract = {'kind': 'steppe-provider-check-contract', 'workload': task['name'], 'model': model,
                'dataset_hash': digest(rows), 'prompt_sha256': hashlib.sha256(task['prompt'].encode()).hexdigest(),
                'system_sha256': hashlib.sha256(getattr(provider, 'system', None).encode()).hexdigest() if getattr(provider, 'system', None) else None,
                'decoding': {'temperature': 0, 'top_p': 1, 'max_tokens': task['max_tokens']},
                'items': len(rows), 'sample_size': k, 'max_mismatches': max_mismatches,
                'valid_outputs': task['labels'] + ['INVALID'], 'input_hashes': input_hashes,
                'nonce_commitment': audit.nonce_commitment(nonce)}
    started = datetime.now(timezone.utc).isoformat()
    calls = []
    for i, row in enumerate(rows):
        result = provider.predict(row, task)
        calls.append({'id': row['id'], 'label': parse_label(result['raw'], task['labels']), **result})
        if progress and (i + 1) % 25 == 0:
            progress(i + 1, len(rows))
    # The commitment is fixed over every answer before the sample is derived from the nonce.
    records = [{'id': c['id'], 'input_sha256': h, 'output': c['label'] or 'INVALID'} for c, h in zip(calls, input_hashes)]
    commitment = audit.commit(records)
    sample = audit.sample_indices(digest(contract), commitment['root'], nonce, len(rows), k)
    verdict = audit.audit(contract, commitment, nonce, audit.open_sample(records, sample), reference)
    compared = [c for c in calls if c['id'] in reference]
    agree = [c for c in compared if c['label'] is not None and c['label'] == reference[c['id']]]
    disagreements = [{'id': c['id'], 'provider': c['label'], 'reference': reference[c['id']], 'raw': c['raw'][:40]}
                     for c in compared if c['label'] != reference[c['id']]]
    truth = {r['id']: r['label'] for r in rows}
    valid = [c for c in calls if c['label'] is not None]
    seconds = [c['seconds'] for c in calls if c['seconds'] is not None]
    n = len(compared)
    report = {
        'kind': 'steppe-provider-check', 'version': 1, 'provider': provider_name, 'model': model,
        'endpoint_host': urlparse(getattr(provider, 'url', '')).hostname, 'workload': task['description'],
        'started': started, 'finished': datetime.now(timezone.utc).isoformat(),
        'requests': len(rows), 'compared_with_reference': n,
        'agreement': len(agree) / n if n else None,
        'disagreement_upper_bound_95': audit.zero_failure_upper_bound(n) if n and not disagreements else None,
        'valid_fraction': len(valid) / len(calls), 'accuracy': sum(c['label'] == truth[c['id']] for c in calls) / len(calls),
        'errors': sum(c['error'] is not None for c in calls),
        'median_seconds': statistics.median(seconds) if seconds else None,
        'served_models': sorted({c['served_model'] for c in calls if c['served_model']}),
        'prompt_token_counts': sorted({c['prompt_tokens'] for c in calls if c.get('prompt_tokens') is not None}),
        'finish_reasons': dict(sorted(Counter(c['finish_reason'] for c in calls if c.get('finish_reason')).items())),
        'route': getattr(provider, 'route', None), 'system_message': getattr(provider, 'system', None),
        'allowance': allowance,
        'commitment': commitment, 'nonce': nonce, 'contract_sha256': digest(contract),
        'audit': verdict, 'disagreements': disagreements[:50],
        'records': [{'id': c['id'], 'label': c['label'], 'raw': c['raw'][:40], 'error': c['error'],
                     'prompt_tokens': c.get('prompt_tokens'), 'finish_reason': c.get('finish_reason'),
                     'top_logprobs': c.get('top_logprobs')} for c in calls],
        'limitations': [
            'Agreement is measured against the reference you supplied; it means something only for the same model, prompt and decoding.',
            'Output-level check: it does not prove which model or precision ran and does not inspect activations.',
            'Temperature 0 does not guarantee determinism on every provider; small honest disagreement is possible.',
            'Public data only. Results describe this provider at the time of the run.'],
    }
    report['report_sha256'] = digest({k: v for k, v in report.items() if k != 'report_sha256'})
    return report


def summary(report):
    pct = lambda v: 'n/a' if v is None else '%.1f%%' % (100 * v)
    lines = ['Steppe provider check: %s / %s' % (report['provider'], report['model']),
             '  requests %d, compared with reference %d, errors %d' % (report['requests'], report['compared_with_reference'], report['errors']),
             '  agreement with reference %s, valid answers %s, accuracy vs labels %s' % (
                 pct(report['agreement']), pct(report['valid_fraction']), pct(report['accuracy']))]
    if report['disagreement_upper_bound_95'] is not None:
        lines.append('  no disagreements; 95%% upper bound on disagreement %s' % pct(report['disagreement_upper_bound_95']))
    a = report['audit']
    lines.append('  sealed-sample audit: %s (%d sampled, %d mismatched)' % (
        'ACCEPT' if a['accepted'] else 'REJECT', a['sampled'], len(a['mismatches'])))
    allowance = report.get('allowance')
    if allowance:
        lines.append('  allowance %d of %d sampled may differ (honest rate %.2f%%, %s): honest rejected %.2f%%, 3.5%% bad missed %.0f%%' % (
            allowance['differences_allowed'], allowance['compared'], 100 * allowance['honest_rate'], allowance['honest_rate_source'],
            100 * allowance['honest_rejected'], 100 * allowance['bad_missed']['3.50%']))
    lines.append('  commitment root %s' % report['commitment']['root'][:16])
    return '\n'.join(lines)


def leaderboard(paths):
    reports = [json.loads(Path(p).read_text()) for p in paths]
    reports = [r for r in reports if r.get('kind') == 'steppe-provider-check']
    reports.sort(key=lambda r: (-(r['agreement'] or 0), r['provider']))
    pct = lambda v: 'n/a' if v is None else '%.1f%%' % (100 * v)
    out = ['| Provider | Model | Requests | Agreement | Valid | Audit | Date |', '| --- | --- | --- | --- | --- | --- | --- |']
    for r in reports:
        out.append('| %s | %s | %d | %s | %s | %s | %s |' % (r['provider'], r['model'], r['requests'], pct(r['agreement']),
                                                         pct(r['valid_fraction']), 'ACCEPT' if r['audit']['accepted'] else 'REJECT', r['started'][:10]))
    return '\n'.join(out)


def add_arguments(parser):
    parser.add_argument('--provider', required=True, choices=sorted(PRESETS) + ['custom', 'replay'])
    parser.add_argument('--model', required=True, help='model id as the provider names it')
    parser.add_argument('--base-url', help='OpenAI-compatible base URL (required for --provider custom)')
    parser.add_argument('--api-key-env', default='STEPPE_API_KEY', help='environment variable that holds the API key')
    parser.add_argument('--replay', help='saved outputs to replay (for --provider replay)')
    parser.add_argument('--reference', default=DEFAULT_REFERENCE, help='trusted outputs for the same model and prompt')
    parser.add_argument('--workload', default='banking77-4', choices=['banking77-4', 'banking77-77'])
    parser.add_argument('--limit', type=int, help='send only the first N requests')
    parser.add_argument('--sample', type=int, default=20, help='items in the sealed audit sample')
    parser.add_argument('--honest-rate', type=float, help='honest differing-answer rate the audit allows for '
                        '(default: the borrowed rate in data/honest-differences.json)')
    parser.add_argument('--exact', action='store_true', help='allow no differing answers in the audit sample')
    parser.add_argument('--out', default='artifacts/checks', help='directory for the JSON report')
    parser.add_argument('--label', help='name for this run in reports and the leaderboard (default: the provider)')
    parser.add_argument('--yes', action='store_true', help='confirm sending paid requests to a network provider')
    parser.add_argument('--system', help='explicit system message; recommended, so no chat template inserts its own default')
    parser.add_argument('--logprobs', type=int, default=0, help='request this many top logprobs per token, where the endpoint supports it')
    parser.add_argument('--route-provider', help='OpenRouter only: pin this upstream provider and disable fallbacks')


def main(args):
    task = workload(args.workload)
    if args.provider == 'replay':
        if not args.replay:
            raise SystemExit('--provider replay needs --replay FILE')
        provider = ReplayProvider(args.replay)
    else:
        base = args.base_url or PRESETS.get(args.provider)
        if not base:
            raise SystemExit('--provider custom needs --base-url')
        if urlparse(base).scheme != 'https' and urlparse(base).hostname not in ('127.0.0.1', 'localhost'):
            raise SystemExit('Use an https base URL')
        count = min(args.limit or len(task['rows']), len(task['rows']))
        if not args.yes:
            raise SystemExit('This sends %d requests to %s and may cost money. Re-run with --yes to confirm.' % (count, urlparse(base).hostname))
        key = os.environ.get(args.api_key_env, '')
        if not key and urlparse(base).hostname not in ('127.0.0.1', 'localhost'):
            raise SystemExit('Set the API key in the %s environment variable.' % args.api_key_env)
        route = getattr(args, 'route_provider', None)
        if route and args.provider != 'openrouter':
            raise SystemExit('--route-provider applies to --provider openrouter only')
        provider = ChatProvider(base, args.model, key, system=getattr(args, 'system', None),
                                logprobs=getattr(args, 'logprobs', 0) or 0, route=route)
    ref_path = Path(args.reference)
    reference = load_outputs(ref_path if ref_path.exists() else ROOT / args.reference)
    report = run_check(provider, task, reference, provider_name=args.label or args.provider, model=args.model, limit=args.limit,
                       sample_size=args.sample, progress=lambda i, n: print('  %d/%d answered' % (i, n), flush=True),
                       max_mismatches=0 if getattr(args, 'exact', False) else 'honest', honest_rate=getattr(args, 'honest_rate', None))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stamp = report['started'][:19].replace(':', '').replace('-', '')
    safe = lambda s: ''.join(ch if ch.isalnum() or ch in '.-' else '_' for ch in s)
    base = '%s-%s-%s' % (safe(report['provider']), safe(args.model), stamp)
    path, n = out / (base + '.json'), 2
    while path.exists():
        path, n = out / ('%s-%d.json' % (base, n)), n + 1
    path.write_text(json.dumps(report, indent=1) + '\n')
    print(summary(report))
    print('  report %s' % path)
    return report
