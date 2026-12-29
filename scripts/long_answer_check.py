"""Read each saved long output with the trusted model and score how far each token is from its own choice.

A follow-up to the catch study, pre-registered in docs/catch-study/long-answer-preregistration.md.
The token score is Token-DiFR's greedy margin (Karvonen et al., 2025, arXiv 2511.20621; code at
github.com/adamkarvonen/token-difr, MIT): the reader's top logit minus its logit for the supplied token.

  python3 scripts/long_answer_check.py score --model-dir DIR   # reads every saved long output (CPU, about an hour)
  python3 scripts/long_answer_check.py report                  # threshold, alarms and the results tables

Measured on a CPU, on outputs from faults injected on purpose; not a GPU benchmark.
Output agreement is not model identity, hardware authenticity or correctness.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catch_study as cs  # noqa: E402

ROOT = cs.ROOT
CONFIG = ROOT / 'data/long-answer-check.json'
CONFIG_SHA256 = 'dacb99feab872808e88a56a07a488b0dfe09cb00bd58f0355f07201974803d5e'
OUT = ROOT / 'evidence/long-answer-check'
RESULTS = ROOT / 'docs/catch-study/long-answer-results.md'
START, END = '<!-- generated:start -->', '<!-- generated:end -->'


def load_config():
    config = json.loads(CONFIG.read_text())
    if cs.fingerprint(config) != CONFIG_SHA256:
        raise SystemExit('The long-answer check config differs from its pre-registered hash; refusing to run')
    return config


def sequence_key(request_id, tokens):
    return hashlib.sha256(json.dumps([request_id, list(tokens)]).encode()).hexdigest()


def token_margins(logits, prompt_len, tokens):
    """Greedy Token-DiFR margins: for each supplied token, max logit minus the supplied token's logit.

    logits: [sequence, vocabulary] for prompt + tokens; position p predicts token p + 1."""
    import torch
    rows = logits[prompt_len - 1:prompt_len - 1 + len(tokens)].float()
    supplied = torch.tensor(tokens, dtype=torch.long)
    top = rows.max(dim=-1).values
    chosen = rows.gather(1, supplied.unsqueeze(1)).squeeze(1)
    return [float(x) for x in (top - chosen)]


def saved_runs():
    return {p.stem: json.loads(p.read_text()) for p in sorted((cs.OUT / 'raw').glob('*.json'))}


def score(model_dir):
    import torch
    load_config()
    lock = json.loads(cs.LOCK.read_text())
    if not cs.verify_model(model_dir):
        raise SystemExit('Model files do not match every pinned hash; stopping')
    model, tokenizer = cs.load(model_dir, {'id': 'R'}, lock)
    rows = {r['id']: r for r in cs.request_rows(lock)}
    runs = saved_runs()
    unique = {}
    for run in runs.values():
        for record in run['records']:
            unique.setdefault(sequence_key(record['id'], record['long_tokens']), (record['id'], record['long_tokens']))
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / 'sequences.json'
    done = json.loads(path.read_text()) if path.exists() else {}
    began = time.perf_counter()
    for n, (key, (request_id, tokens)) in enumerate(sorted(unique.items())):
        if key in done:
            continue
        text = cs.prompt_text(tokenizer, {'id': 'R'}, cs.LONG_PROMPT + rows[request_id]['text'])
        prompt = tokenizer(text, return_tensors='pt')['input_ids'][0].tolist()
        t = time.perf_counter()
        with torch.inference_mode():
            logits = model(input_ids=torch.tensor([prompt + list(tokens)])).logits[0]
        margins = token_margins(logits, len(prompt), tokens)
        done[key] = {'id': request_id, 'tokens': len(tokens), 'margins': margins, 'seconds': time.perf_counter() - t}
        if n % 100 == 0:
            path.write_text(json.dumps(done, sort_keys=True) + '\n')
            print('%d of %d sequences, %.0f s' % (len(done), len(unique), time.perf_counter() - began), flush=True)
    path.write_text(json.dumps(done, sort_keys=True) + '\n')
    print('scored %d unique sequences in %.0f s' % (len(done), time.perf_counter() - began))


def summarize(config, runs, sequences):
    per_run = {}
    for name, run in runs.items():
        margins, seconds, worst_request = [], 0.0, None
        for record in run['records']:
            entry = sequences[sequence_key(record['id'], record['long_tokens'])]
            margins += entry['margins']
            seconds += entry['seconds']
            top = max(entry['margins'] or [0.0])
            if worst_request is None or top > worst_request[1]:
                worst_request = (record['id'], top)
        per_run[name] = {'statistic': max(margins or [0.0]), 'tokens': len(margins),
                         'exact_match_rate': sum(1 for m in margins if m == 0.0) / max(1, len(margins)),
                         'mean_score': sum(margins) / max(1, len(margins)), 'read_seconds': seconds,
                         'worst_request': worst_request[0]}
    tau = 2 * max(per_run[name]['statistic'] for name in config['calibration_runs'])
    harmless = [n for n in config['calibration_runs'] + config['test_runs'] if n.startswith('H')]
    faults = [n for n in config['test_runs'] if not n.startswith('H')]
    for name, entry in per_run.items():
        entry['alarm'] = entry['statistic'] > tau
        entry['role'] = 'calibration' if name in config['calibration_runs'] else 'test'
    caught = [n for n in faults if per_run[n]['alarm']]
    false_alarms = [n for n in harmless if per_run[n]['alarm']]
    criteria = {'no alarm on the 6 harmless differences': not false_alarms,
                'F7-int8 and F8-int4 both alarm': per_run['F7-int8']['alarm'] and per_run['F8-int4']['alarm'],
                'more than 26 of 49 faults alarm': len(caught) > 26}
    return {'config_sha256': CONFIG_SHA256, 'tau': tau, 'runs': per_run, 'faults_caught': len(caught), 'faults': len(faults),
            'missed': [n for n in faults if not per_run[n]['alarm']], 'false_alarms': false_alarms,
            'criteria': criteria, 'passed': all(criteria.values()),
            'label': 'measured on CPU on outputs from injected (synthetic) faults; a follow-up to the catch study; not a GPU benchmark',
            'scope': 'Output agreement is not model identity, hardware authenticity or correctness.'}


def render(summary):
    lines = [START, '', '**Threshold:** %.4f (twice the largest calibration statistic). **Result: %s.**' % (
        summary['tau'], 'passed' if summary['passed'] else 'failed'), '',
        '| Pass mark | Met |', '| --- | --- |']
    lines += ['| %s | %s |' % (k, 'yes' if v else 'no') for k, v in summary['criteria'].items()]
    lines += ['', 'Faults caught: %d of %d. False alarms: %d of 6.' % (summary['faults_caught'], summary['faults'], len(summary['false_alarms'])),
              '', '| Run | Role | Largest token score | Alarm | Exact-match rate | Mean token score | Tokens | Read seconds |',
              '| --- | --- | --- | --- | --- | --- | --- | --- |']
    for name in sorted(summary['runs'], key=lambda n: (n != 'R', n[0] != 'H', n)):
        r = summary['runs'][name]
        lines.append('| %s | %s | %.4f | %s | %.4f | %.5f | %d | %.1f |' % (
            name, r['role'], r['statistic'], 'alarm' if r['alarm'] else 'no', r['exact_match_rate'], r['mean_score'], r['tokens'],
            r['read_seconds']))
    lines += ['', 'Config SHA-256 `%s`.' % summary['config_sha256'], '', END]
    return '\n'.join(lines)


def report():
    config = load_config()
    summary = summarize(config, saved_runs(), json.loads((OUT / 'sequences.json').read_text()))
    (OUT / 'summary.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False) + '\n')
    block = render(summary)
    if RESULTS.exists():
        text = RESULTS.read_text()
        if START in text and END in text:
            RESULTS.write_text(text[:text.index(START)] + block + text[text.index(END) + len(END):])
    print(block)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest='command', required=True)
    s = sub.add_parser('score')
    s.add_argument('--model-dir', required=True)
    sub.add_parser('report')
    args = parser.parse_args(argv)
    score(args.model_dir) if args.command == 'score' else report()


if __name__ == '__main__':
    main()
