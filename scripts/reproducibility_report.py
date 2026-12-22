"""Write a Workload Reproducibility Report (Markdown) from saved runs of the frozen workload.

    python3 scripts/reproducibility_report.py --site "Operator X, one GPU" \\
        --run run-0=path/run-0.json --run run-1=path/run-1.json \\
        --environment path/environment.json --out report.md

Each run is judged with the acceptance rule fixed before the November 2026 GPU run
(worker/pod_benchmark.py): at least 95% valid answers, at most 5% disagreement with the
reference, accuracy at least 65% and within 3 points of the reference's. The report states
what was compared and what the comparison cannot show. Standard library only.
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from steppe import study  # noqa: E402
from steppe.check import load_outputs, workload  # noqa: E402

REFERENCE = ROOT / 'evidence/milestone3/local-fp16.json'
RULE = {'valid_min': 0.95, 'disagreement_max': 0.05, 'accuracy_min': 0.65, 'accuracy_delta_max': 0.03}


def runtime_of(path):
    """Runtime metadata recorded by the worker, if the file has it."""
    data = json.loads(Path(path).read_text())
    payload = data.get('payload', data)
    for candidate in (payload.get('output', {}).get('runtime') if isinstance(payload.get('output'), dict) else None,
                      (payload.get('batch_measurements') or [{}])[0].get('runtime')):
        if candidate:
            return candidate
    return {}


def judge(row, reference_accuracy):
    n = row['n'] or 1
    checks = {'valid answers ≥ 95%': row['valid'] / n >= RULE['valid_min'],
              'disagreement with reference ≤ 5%': 1 - row['agree'] / max(row['compared'], 1) <= RULE['disagreement_max'],
              'accuracy ≥ 65%': row['correct'] / n >= RULE['accuracy_min'],
              'accuracy within 3 points of reference': abs(row['correct'] / n - reference_accuracy) <= RULE['accuracy_delta_max'] + 1e-12}
    return all(checks.values()), [name for name, ok in checks.items() if not ok]


def build(site, runs, environment=None, reference=REFERENCE, status='Operator evaluation', when=None):
    truth = {r['id']: r['label'] for r in workload('banking77-4')['rows']}
    labels = {'reference': load_outputs(reference)}
    labels.update({name: load_outputs(path) for name, path in runs.items()})
    result = study.analyse(labels, truth, 'reference')
    ref_row = next(r for r in result['runs'] if r['run'] == 'reference')
    ref_accuracy = ref_row['correct'] / ref_row['n']
    env = json.loads(Path(environment).read_text()) if environment else {}
    runtimes = {name: runtime_of(path) for name, path in runs.items()}
    lock = json.loads((ROOT / 'data/shared-model-lock.json').read_text())
    lines = ['# Workload Reproducibility Report', '',
             '| | |', '| --- | --- |',
             '| Site | %s |' % site, '| Status | %s |' % status, '| Date | %s |' % (when or date.today().isoformat()),
             '| Workload | 100 public Banking77 test requests, 4 intents, greedy decoding, at most 4 new tokens |',
             '| Model | Qwen2.5-1.5B-Instruct, FP16 derivative of `%s` at revision `%s` |' % (lock['source_model'], lock['source_revision'][:8]),
             '| Reference | Apple M2, MLX, the same FP16 files, batch size 1 (%d/100 accurate) |' % ref_row['correct']]
    if env:
        gpu = (env.get('cuda_smi') or '').strip().splitlines()[-1] if env.get('cuda_smi') else 'not recorded'
        lines.append('| Hardware | %s |' % gpu)
    lines += ['', '## Verdict per run', '',
              'Acceptance rule, fixed before any run: ≥95% valid answers, ≤5% disagreement with the reference, accuracy ≥65% and within 3 points of the reference.', '',
              '| Run | Runtime | Valid | Agreement with reference | Accuracy | Verdict |', '| --- | --- | ---: | ---: | ---: | --- |']
    verdicts = {}
    for row in result['runs']:
        if row['run'] == 'reference':
            continue
        ok, failed = judge(row, ref_accuracy)
        verdicts[row['run']] = ok
        rt = runtimes.get(row['run']) or {}
        runtime = ', '.join(str(v) for v in (rt.get('gpu'), rt.get('precision'), rt.get('attention') or 'native attention', 'torch ' + rt['torch'] if rt.get('torch') else None) if v)
        lines.append('| %s | %s | %d/%d | %d/%d | %d%% | %s |' % (row['run'], runtime or 'not recorded', row['valid'], row['n'], row['agree'], row['compared'],
                                                         round(100 * row['correct'] / row['n']), 'ACCEPT' if ok else 'REJECT: ' + '; '.join(failed)))
    if result['stability']:
        lines += ['', '## Repeat stability', '']
        lines += ['- %s: %d repeats; %d of %d items changed label between repeats (95%% CI %s).' % (
            s['configuration'], s['repeats'], s['items_that_changed'], s['items'], study.ci(s['changed_ci95'])) for s in result['stability']]
    lines += ['', '## How to read this', '',
              '- **Agreement** says whether this hardware and software reproduced the reference answers. **Accuracy** says how often the model is right. They are different: the reference itself is wrong on some requests.',
              '- **ACCEPT** means the run met the fixed rule on these 100 requests. Zero disagreements in 100 bounds the true disagreement rate only at about 3% (95%).',
              '- A **REJECT** says the output differed; it does not say why. Precision, attention kernel, batching, drivers or a damaged model file can each cause it. The runtime column and the package list help narrow it down.',
              '- This report does not establish which model or hardware ran, and says nothing about other workloads, long-form generation or security.', '',
              '## Re-check it', '',
              '```sh', 'python3 -m steppe agreement --truth banking77-4 --reference reference \\',
              '  reference=%s \\' % Path(reference).relative_to(ROOT) if Path(reference).is_absolute() and ROOT in Path(reference).parents else '  reference=%s \\' % reference]
    lines += ['  %s=%s \\' % (name, Path(path).relative_to(ROOT) if Path(path).is_absolute() and ROOT in Path(path).parents else path) for name, path in runs.items()]
    lines[-1] = lines[-1].rstrip(' \\')
    lines += ['```', '']
    return '\n'.join(lines), verdicts


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--site', required=True, help='who ran it, as the operator wants it named')
    parser.add_argument('--run', action='append', required=True, help='NAME=PATH of a saved run; repeat for each run')
    parser.add_argument('--environment', help='environment.json written by the worker')
    parser.add_argument('--reference', default=str(REFERENCE))
    parser.add_argument('--status', default='Operator evaluation')
    parser.add_argument('--date')
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    runs = {}
    for spec in args.run:
        name, sep, path = spec.partition('=')
        if not sep:
            raise SystemExit('Give each run as NAME=PATH')
        runs[name] = Path(path)
    text, verdicts = build(args.site, runs, args.environment, Path(args.reference), args.status, args.date)
    Path(args.out).write_text(text)
    print('wrote %s: %s' % (args.out, ', '.join('%s %s' % (k, 'ACCEPT' if v else 'REJECT') for k, v in verdicts.items())))


if __name__ == '__main__':
    main()
