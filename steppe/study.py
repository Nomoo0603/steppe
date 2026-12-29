"""Agreement analysis for runs of one frozen workload. Standard library only.

    python3 -m steppe agreement --truth banking77-4 --reference m2-fp16 \\
        m2-fp16=evidence/milestone3/local-fp16.json  rtx-0=...run-0.json  rtx-1=...run-1.json

Each NAME=PATH is a saved run (a check report, a STEPPE receipt or outputs file, or a
raw results file). Names that share a prefix before '#', such as rtx#0 and rtx#1, are
treated as repeats of one configuration, and their per-item stability is reported.

Reports, for every run: valid answers, accuracy against the dataset labels with a
Wilson 95% interval, and agreement with the reference with a Wilson 95% interval.
For every pair: disagreements, and an exact McNemar test on correctness, which asks
whether two runs differ in accuracy beyond what their discordant items allow.

What it does not do: it does not say why two runs disagree. See docs/study/protocol.md.
"""
import argparse
import json
import math
from pathlib import Path

from .check import load_outputs, workload

Z95 = 1.959963984540054


def wilson(successes, n, z=Z95):
    """Wilson score interval for a proportion; (low, high), or (None, None) when n is 0."""
    if n == 0:
        return None, None
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    low = 0.0 if successes == 0 else max(0.0, centre - half)
    high = 1.0 if successes == n else min(1.0, centre + half)
    return low, high


def mcnemar_exact(b, c):
    """Two-sided exact McNemar p-value for b and c discordant pairs."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def analyse(runs, truth, reference=None):
    """runs: {name: {id: label or None}}; truth: {id: label}. Only ids in truth are used."""
    ids = sorted(truth)
    rows, pairs, groups = [], [], {}
    ref = runs.get(reference) if reference else None
    for name, labels in runs.items():
        got = [i for i in ids if i in labels]
        valid = sum(labels[i] is not None for i in got)
        correct = sum(labels[i] == truth[i] for i in got)
        row = {'run': name, 'n': len(got), 'valid': valid, 'correct': correct, 'accuracy_ci95': wilson(correct, len(got))}
        if ref is not None:
            common = [i for i in got if i in ref]
            agree = sum(labels[i] is not None and labels[i] == ref[i] for i in common)
            row.update(agree=agree, compared=len(common), agreement_ci95=wilson(agree, len(common)))
        rows.append(row)
        groups.setdefault(name.split('#')[0], []).append(name)
    names = list(runs)
    for a_i, a in enumerate(names):
        for b in names[a_i + 1:]:
            common = [i for i in ids if i in runs[a] and i in runs[b]]
            differ = [i for i in common if runs[a][i] != runs[b][i]]
            only_a = sum(runs[a][i] == truth[i] and runs[b][i] != truth[i] for i in common)
            only_b = sum(runs[b][i] == truth[i] and runs[a][i] != truth[i] for i in common)
            pairs.append({'a': a, 'b': b, 'compared': len(common), 'disagree': len(differ),
                          'disagreement_ci95': wilson(len(differ), len(common)),
                          'mcnemar_p': mcnemar_exact(only_a, only_b), 'differing_ids': differ[:20]})
    stability = []
    for group, members in groups.items():
        if len(members) < 2:
            continue
        common = [i for i in ids if all(i in runs[m] for m in members)]
        unstable = [i for i in common if len({runs[m][i] for m in members}) > 1]
        stability.append({'configuration': group, 'repeats': len(members), 'items': len(common),
                          'items_that_changed': len(unstable), 'changed_ci95': wilson(len(unstable), len(common)),
                          'changed_ids': unstable[:20]})
    return {'runs': rows, 'pairs': pairs, 'stability': stability, 'reference': reference, 'items': len(ids)}


def pct(x):
    return 'n/a' if x is None else '%.1f%%' % (100 * x)


def ci(interval):
    low, high = interval
    return 'n/a' if low is None else '%s–%s' % (pct(low), pct(high))


def markdown(result):
    lines = ['| Run | Valid | Accuracy (95% CI) |' + (' Agreement with %s (95%% CI) |' % result['reference'] if result['reference'] else ''),
             '| --- | ---: | ---: |' + (' ---: |' if result['reference'] else '')]
    for r in result['runs']:
        line = '| %s | %d/%d | %d/%d (%s) |' % (r['run'], r['valid'], r['n'], r['correct'], r['n'], ci(r['accuracy_ci95']))
        if result['reference']:
            line += ' %d/%d (%s) |' % (r['agree'], r['compared'], ci(r['agreement_ci95']))
        lines.append(line)
    if result['stability']:
        lines += ['', '| Configuration | Repeats | Items that changed between repeats (95% CI) |', '| --- | ---: | ---: |']
        lines += ['| %s | %d | %d/%d (%s) |' % (s['configuration'], s['repeats'], s['items_that_changed'], s['items'], ci(s['changed_ci95']))
                  for s in result['stability']]
    differing = [p for p in result['pairs'] if p['disagree']]
    lines += ['', 'Pairs that disagree on at least one item: %d of %d.' % (len(differing), len(result['pairs']))]
    if differing:
        lines += ['', '| Run A | Run B | Disagree (95% CI) | McNemar p (accuracy) |', '| --- | --- | ---: | ---: |']
        lines += ['| %s | %s | %d/%d (%s) | %.3g |' % (p['a'], p['b'], p['disagree'], p['compared'], ci(p['disagreement_ci95']), p['mcnemar_p'])
                  for p in differing]
    return '\n'.join(lines)


def add_arguments(parser):
    parser.add_argument('runs', nargs='+', help='NAME=PATH for each saved run; NAME#k marks repeats of one configuration')
    parser.add_argument('--truth', default='banking77-4', choices=['banking77-4', 'banking77-77'], help='workload whose dataset labels count as truth')
    parser.add_argument('--reference', help='NAME of the run to measure agreement against')
    parser.add_argument('--json', help='also write the full result to this JSON file (read by scripts/study_plan.py)')


def main(args):
    runs = {}
    for spec in args.runs:
        name, sep, path = spec.partition('=')
        if not sep or not name or not path:
            raise SystemExit('Give each run as NAME=PATH, not %r' % spec)
        if name in runs:
            raise SystemExit('Duplicate run name %r' % name)
        runs[name] = load_outputs(Path(path))
    if args.reference and args.reference not in runs:
        raise SystemExit('--reference must name one of the runs')
    truth = {r['id']: r['label'] for r in workload(args.truth)['rows']}
    result = analyse(runs, truth, args.reference)
    print(markdown(result))
    if getattr(args, 'json', None):
        Path(args.json).write_text(json.dumps(result, indent=1) + '\n')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_arguments(parser)
    main(parser.parse_args())
