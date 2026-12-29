"""Summarize the catch study's saved runs and render the tables in docs/catch-study/results.md.

  python3 scripts/catch_study_report.py            # writes evidence/catch-study/summary.json and the tables

The tables sit between the markers below in results.md; the prose around them is written by hand.
tests/test_catch_study.py checks that the committed tables match the saved runs.
Measured on a CPU with injected (synthetic) faults; not a GPU benchmark.
Output agreement is not model identity, hardware authenticity or correctness.
"""
import json
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import catch_study as cs  # noqa: E402

RESULTS = cs.ROOT / 'docs/catch-study/results.md'
START, END = '<!-- generated:start -->', '<!-- generated:end -->'
NAMES = {'C1-labels': 'C1 labels', 'C2-logprobs': 'C2 first-token logprobs', 'C3-long-output': 'C3 long output',
         'C4-hashes': 'C4 intermediate hashes'}
CHECK_FUNCS = {'C1-labels': cs.check_labels, 'C2-logprobs': cs.check_logprobs, 'C3-long-output': cs.check_long,
               'C4-hashes': cs.check_hashes}


def load_saved(raw):
    return {p.stem: json.loads(p.read_text()) for p in sorted(Path(raw).glob('*.json'))}


def comparison_ms(saved, repeats=20):
    """Median milliseconds to compare one 100-request run with R, per check."""
    ref = {r['id']: r for r in saved['R']['records']}
    runs = [{r['id']: r for r in p['records']} for k, p in saved.items() if k != 'R' and len(p['records']) == len(ref)]
    out = {}
    for check, func in CHECK_FUNCS.items():
        samples = []
        for _ in range(repeats):
            began = time.perf_counter()
            for run in runs:
                func(ref, run, sorted(run))
            samples.append((time.perf_counter() - began) / max(1, len(runs)) * 1000)
        out[check] = statistics.median(samples)
    return out


def frac(entry):
    return '%d of %d' % (entry['alarms'], entry['trials'])


def yes(flag):
    return 'alarm' if flag else 'no'


def render(summary):
    checks = summary['checks']
    t = summary['timing']
    lines = [START, '', '### Catch rate and false alarms', '',
             '| Check | Faults caught | False alarms on harmless differences | Faults that changed no label, caught |',
             '| --- | --- | --- | --- |']
    for c in cs.CHECKS:
        e = checks[c]
        lines.append('| %s | %s | %s | %s |' % (NAMES[c], frac(e['catch']), frac(e['false_alarm']), frac(e['catch_when_labels_unchanged'])))
    fine = checks['C2-logprobs']
    lines += ['', 'C2 at the secondary 0.01-nat threshold: %s faults caught, %s false alarms.' % (frac(fine['catch_fine']), frac(fine['false_alarm_fine'])), '']
    classes = sorted(checks['C1-labels']['catch_by_class'])
    lines += ['### By fault class', '', '| Fault class | ' + ' | '.join(NAMES[c] for c in cs.CHECKS) + ' |',
              '| --- |' + ' --- |' * len(cs.CHECKS)]
    for k in classes:
        lines.append('| %s | %s |' % (k, ' | '.join(frac(checks[c]['catch_by_class'][k]) for c in cs.CHECKS)))
    lines += ['', '### Every fixed fault and harmless difference', '',
              '| Condition | Labels changed | ' + ' | '.join(NAMES[c] for c in cs.CHECKS) + ' | Largest logprob difference (nats) | Long outputs changed |',
              '| --- | --- |' + ' --- |' * len(cs.CHECKS) + ' --- | --- |']
    for r in summary['runs']:
        if r['seeded']:
            continue
        v = r['checks']
        diff = v['C2-logprobs']['max_abs_diff']
        nonfinite = v['C2-logprobs']['nonfinite']
        lines.append('| %s | %d of %d | %s | %s | %d of %d |' % (
            r['id'], r['labels_changed'], r['compared'], ' | '.join(yes(v[c]['alarm']) for c in cs.CHECKS),
            ('%.4f' % diff) + (' (%d non-finite)' % nonfinite if nonfinite else ''), v['C3-long-output']['differing'], r['compared']))
    lines += ['', '### Single bit flips, 10 trials each', '',
              '| Kind | Trials that changed a label | ' + ' | '.join(NAMES[c] for c in cs.CHECKS) + ' |',
              '| --- | --- |' + ' --- |' * len(cs.CHECKS)]
    kinds = sorted({r['seeded'] for r in summary['runs'] if r['seeded']})
    for k in kinds:
        group = [r for r in summary['runs'] if r['seeded'] == k]
        lines.append('| %s | %d of %d | %s |' % (k, sum(1 for r in group if r['labels_changed']), len(group),
                                                 ' | '.join('%d of %d' % (sum(1 for r in group if r['checks'][c]['alarm']), len(group)) for c in cs.CHECKS)))
    ms = summary['comparison_ms']
    extra_c2 = t['answers_with_logits'] - t['answers']
    extra_c4 = t['answers_with_logits_and_hidden'] + t['hashing'] - t['answers_with_logits']
    lines += ['', '### Time, measured on R (100 requests, 4 CPU threads)', '',
              '| Step | Seconds |', '| --- | --- |',
              '| Answers alone | %.1f |' % t['answers'],
              '| Answers with first-token logits (C2) | %.1f (%+.1f) |' % (t['answers_with_logits'], extra_c2),
              '| Answers with logits, hidden states and hashing (C4) | %.1f (%+.1f) |' % (t['answers_with_logits_and_hidden'] + t['hashing'], extra_c4),
              '| Long output, a second generation (C3) | %.1f |' % t['long'], '',
              'Comparing one run with R takes %s.' % ', '.join('%.3f ms for %s' % (ms[c], NAMES[c]) for c in cs.CHECKS), '',
              'Config SHA-256 `%s`. Missing runs: %s.' % (summary['config_sha256'], ', '.join(summary['missing_runs']) or 'none'),
              '', END]
    return '\n'.join(lines)


def main():
    config = cs.load_config()
    saved = load_saved(cs.OUT / 'raw')
    summary = cs.summarize(config, saved)
    summary['comparison_ms'] = comparison_ms(saved)
    (cs.OUT / 'summary.json').write_text(json.dumps(summary, indent=1, ensure_ascii=False) + '\n')
    block = render(summary)
    if RESULTS.exists():
        text = RESULTS.read_text()
        if START in text and END in text:
            text = text[:text.index(START)] + block + text[text.index(END) + len(END):]
            RESULTS.write_text(text)
    print(block)


if __name__ == '__main__':
    main()
