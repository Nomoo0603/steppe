"""The multi-GPU, multi-provider study: its priced budget and the page that would show its results.

    python3 scripts/study_plan.py budget                      # the budget table in docs/study/plan.md
    python3 scripts/study_plan.py page --out artifacts/study/index.html
    python3 scripts/study_plan.py page --agreement evidence/study/agreement.json --out ...

The plan is data/study-plan.json. Nothing in it has run and nothing in it is authorized.

The page fills every result cell from the JSON that `python3 -m steppe agreement --json` writes.
Without that file every result cell reads "Not run": the page never shows an estimate as a result.
It is written outside site/ on purpose, so it is not published with the website.
"""
import argparse
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_proof_page as site  # noqa: E402

PLAN = ROOT / 'data/study-plan.json'
TEMPLATE = ROOT / 'scripts/templates/study.html'
NOT_RUN = 'Not run'


def load_plan(path=PLAN):
    return json.loads(Path(path).read_text())


def money(x):
    return '$%.2f' % x


def budget(plan):
    """Every line and total of the budget, computed from the plan's hours, rates and token counts."""
    tokens = plan['tokens']
    requests = plan['items'] * plan['repeats']['provider'] + plan['calibration_items']
    tokens_in, tokens_out = requests * tokens['input_per_request'], requests * tokens['output_per_request']
    gpu = [dict(line, cost=round(line['hours'] * line['rate'], 4)) for line in plan['gpu_budget']]
    gpu_total = sum(line['cost'] for line in gpu) + sum(f['amount'] for f in plan['gpu_flat'])
    rate = plan['provider_budget_rate']
    providers = []
    for price in plan['provider_prices']:
        listed = tokens_in / 1e6 * price['input'] + tokens_out / 1e6 * price['output']
        providers.append(dict(price, listed=listed, budgeted=(tokens_in + tokens_out) / 1e6 * rate))
    provider_total = sum(p['budgeted'] for p in providers)
    listed_total = gpu_total + sum(p['listed'] for p in providers)
    total = gpu_total + provider_total
    return {'requests_per_provider': requests, 'tokens_in': tokens_in, 'tokens_out': tokens_out,
            'gpu': gpu, 'gpu_total': gpu_total, 'providers': providers, 'provider_total': provider_total,
            'total': total, 'with_margin': total * (1 + plan['margin']), 'cap': plan['proposed_cap'],
            'listed_total': listed_total, 'gpu_hours': sum(line['hours'] for line in gpu)}


def budget_markdown(plan):
    b = budget(plan)
    lines = ['| GPU time (Runpod) | Hours | Rate per hour | Cost |', '| --- | ---: | ---: | ---: |']
    for line in b['gpu']:
        lines.append('| %s | %.1f | %s | %s |' % (line['item'], line['hours'], money(line['rate']), money(line['cost'])))
    for flat in plan['gpu_flat']:
        lines.append('| %s | | | %s |' % (flat['item'], money(flat['amount'])))
    lines.append('| **GPU subtotal** | **%.1f** | | **%s** |' % (b['gpu_hours'], money(b['gpu_total'])))
    lines += ['', '| Inference provider | Listed price per million tokens, in / out | At listed price | Budgeted at %s per million |' % money(plan['provider_budget_rate']),
              '| --- | ---: | ---: | ---: |']
    for p in b['providers']:
        lines.append('| %s | %s / %s | %s | %s |' % (p['provider'], money(p['input']), money(p['output']), money(p['listed']), money(p['budgeted'])))
    lines.append('| **Provider subtotal** | | | **%s** |' % money(b['provider_total']))
    lines += ['', '| Total | Amount |', '| --- | ---: |',
              '| Budgeted: GPU time plus providers at %s per million | %s |' % (money(plan['provider_budget_rate']), money(b['total'])),
              '| With a %d%% margin for reruns and price changes | %s |' % (round(plan['margin'] * 100), money(b['with_margin'])),
              '| **Proposed hard cap** | **%s** |' % money(b['cap']),
              '| For comparison, at the listed prices | %s |' % money(b['listed_total'])]
    return '\n'.join(lines)


# ---- results page -----------------------------------------------------------------------------

def fmt_int(n):
    return format(n, ',')


def fmt_pct(x, places=2):
    return ('%.' + str(places) + 'f%%') % (100 * x)


def fmt_ci(ci):
    if not ci or ci[0] is None:
        return ''
    return '<span class="ci">95%%: %s to %s</span>' % (fmt_pct(ci[0]), fmt_pct(ci[1]))


class Results:
    """Lookups into the JSON written by `steppe agreement --json`. Every getter returns None when absent."""

    def __init__(self, data):
        self.data = data or {}
        self.runs = {r['run']: r for r in self.data.get('runs', [])}
        self.pairs = {}
        for p in self.data.get('pairs', []):
            self.pairs[(p['a'], p['b'])] = self.pairs[(p['b'], p['a'])] = p
        self.stability = {s['configuration']: s for s in self.data.get('stability', [])}

    def first(self, prefix):
        return self.runs.get(prefix + '#0') or self.runs.get(prefix)

    def name_of_first(self, prefix):
        return prefix + '#0' if prefix + '#0' in self.runs else prefix


COLUMNS = ('Valid answers', 'Agreement with reference', 'Accuracy vs labels', 'Answers that changed across repeats', 'Batch 8 vs batch 1')


def cell(value, label='Result'):
    shown = value if value is not None else '<span class="none">%s</span>' % NOT_RUN
    return '<td class="result" data-label="%s">%s</td>' % (label, shown)


def result_cells(results, prefix, reference, batch8=None):
    run = results.first(prefix)
    valid = agree = acc = changed = batch = None
    if run:
        valid = '%s of %s' % (fmt_int(run['valid']), fmt_int(run['n']))
        acc = fmt_pct(run['correct'] / run['n'], 1) if run['n'] else None
        if results.name_of_first(prefix) == reference:
            agree = 'Reference'
        elif run.get('compared'):
            agree = fmt_pct(run['agree'] / run['compared']) + fmt_ci(run.get('agreement_ci95'))
    stab = results.stability.get(prefix)
    if stab:
        changed = '%s of %s <span class="ci">over %d passes</span>' % (fmt_int(stab['items_that_changed']), fmt_int(stab['items']), stab['repeats'])
    cells = [cell(v, label) for v, label in zip((valid, agree, acc, changed), COLUMNS)]
    if batch8 is not None:
        pair = results.pairs.get((results.name_of_first(prefix), batch8))
        if pair:
            batch = '%s of %s differ' % (fmt_int(pair['disagree']), fmt_int(pair['compared']))
        cells.append(cell(batch, COLUMNS[4]))
    return ''.join(cells)


def floor_cell(results, floor):
    if floor['kind'] == 'pair':
        pair = results.pairs.get((floor['a'], floor['b']))
        if not pair:
            return cell(None)
        upper = pair['disagreement_ci95'][1] if pair.get('disagreement_ci95') else None
        bound = '<span class="ci">95%% upper bound %s</span>' % fmt_pct(upper) if upper is not None else ''
        return cell('%s of %s differ%s' % (fmt_int(pair['disagree']), fmt_int(pair['compared']), bound))
    stab = results.stability.get(floor['prefix'])
    if not stab:
        return cell(None)
    return cell('%s of %s changed <span class="ci">over %d passes</span>' % (fmt_int(stab['items_that_changed']), fmt_int(stab['items']), stab['repeats']))


def render_page(plan, agreement=None, source=None):
    results = Results(agreement)
    measured = bool(results.runs)
    ref = plan['reference_run']
    e = html.escape
    gpu_rows = ''.join('<tr><th scope="row">%s<span class="sub">%s</span></th>%s</tr>' % (
        e(r['label']), e(r['memory']), result_cells(results, r['prefix'], ref, r['batch8'])) for r in plan['gpu_rows'])
    provider_rows = ''.join('<tr><th scope="row">%s<span class="sub">%s</span></th>%s</tr>' % (
        e(r['label']), e(r['route']), result_cells(results, r['prefix'], ref)) for r in plan['provider_rows'])
    floor_rows = ''.join('<tr><th scope="row">%s</th>%s</tr>' % (e(f['label']), floor_cell(results, f)) for f in plan['floors'])
    if measured:
        status = 'Measured'
        status_text = 'Every result below is read from %s.' % ('<code>%s</code>' % e(source) if source else 'the saved agreement file')
    else:
        status = 'Planned. Not run.'
        status_text = 'No runs exist yet. Each result cell fills from saved evidence when they do; until then it reads %s.' % NOT_RUN
    page = site.shared(TEMPLATE.read_text(), current=None)
    return site.fill(page, {
        '{{STATUS}}': status, '{{STATUS_TEXT}}': status_text,
        '{{MODEL}}': e(plan['model']), '{{ITEMS}}': fmt_int(plan['items']),
        '{{GPU_REPEATS}}': str(plan['repeats']['gpu']), '{{PROVIDER_REPEATS}}': str(plan['repeats']['provider']),
        '{{RUNTIME}}': e(plan['runtime']), '{{REFERENCE}}': e(ref),
        '<!--GPU_ROWS-->': gpu_rows, '<!--PROVIDER_ROWS-->': provider_rows, '<!--FLOOR_ROWS-->': floor_rows,
    })


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('budget', help='print the budget tables')
    page = sub.add_parser('page', help='render the results page outside site/')
    page.add_argument('--agreement', help='JSON written by `python3 -m steppe agreement --json`; without it every result cell reads Not run')
    page.add_argument('--out', default=str(ROOT / 'artifacts/study/index.html'))
    args = parser.parse_args(argv)
    plan = load_plan()
    if args.command == 'budget':
        print(budget_markdown(plan))
        return
    out = Path(args.out).resolve()
    if out.is_relative_to((ROOT / 'site').resolve()):
        raise SystemExit('The study page is not published with the website; write it outside site/.')
    agreement = json.loads(Path(args.agreement).read_text()) if args.agreement else None
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_page(plan, agreement, source=args.agreement))
    print('wrote %s (%s)' % (out, 'measured' if agreement else 'planned, every result cell reads Not run'))


if __name__ == '__main__':
    main()
