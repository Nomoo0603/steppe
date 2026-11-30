"""What decides the cost of an AI GPU-hour at a Mongolian site? Scenario arithmetic only.

Every input below is a labelled scenario assumption or a reported official claim,
not a measurement or a quote. Replace them with supplier quotes, metered power
and financing terms before using any number commercially. The point of the model
is the structure of the result (which variables dominate), checked across a
sensitivity grid, not any single dollar value.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from steppe.engine import digest  # noqa: E402

OUT = ROOT / 'evidence/milestone5/site-economics.json'
HOURS = 8760

ASSUMPTIONS = {
    'gpu_it_kw': {'value': 1.75, 'label': 'assumption: B300-class 8-GPU server at roughly 14 kW including host, divided by 8; replace with the SKU spec'},
    'capex_per_gpu_usd': {'value': 50_000, 'label': 'assumption: accelerator, server, network and facility fit-out share; not a quote'},
    'life_years': {'value': 4, 'label': 'assumption: depreciation life'},
    'other_opex_fraction': {'value': 0.04, 'label': 'assumption: staff, maintenance, connectivity per year as a fraction of capex'},
    'reference_pue': {'value': 1.35, 'label': 'assumption: temperate-climate facility'},
    'mongolia_pue': {'value': 1.15, 'label': 'assumption: cold-climate free cooling; not measured at any Mongolian site'},
    'reference_power_usd_kwh': {'value': [0.08, 0.15], 'label': 'scenario range for an established market'},
    'mongolia_power_usd_kwh': {'value': 0.04, 'label': 'official claim reported at COP17 (below 4 cents/kWh); unverified; applies to the existing grid, not new dedicated generation'},
    'reference_wacc': {'value': 0.08, 'label': 'scenario'},
    'mongolia_wacc': {'value': [0.08, 0.12, 0.16], 'label': 'scenario: equal financing, then country/project risk premia; not a measured yield'},
    'reference_utilization': {'value': 0.70, 'label': 'scenario: contracted, busy cluster'},
    'announced_mw': {'value': 863, 'label': 'reported: ten non-binding MoUs signed 25 August 2026'},
    'installed_gw': {'value': 1.836, 'label': 'reported national installed capacity, September 2026 (data/mongolia-grid-facts.json)'},
    'financing_headline_usd': {'value': 2_000_000_000, 'label': 'reported: up to $2B presented as available for eligible green projects'},
}


def crf(rate, years):
    """Capital recovery factor: annual payment per dollar of capex."""
    return rate / (1 - (1 + rate) ** -years) if rate else 1 / years


def gpu_hour(capex, kw, pue, power, wacc, utilization, years=4, other_opex=0.04):
    """Cost per *utilized* GPU-hour, split into capital, other operating cost and electricity.
    Electricity is charged on utilized hours only, which flatters idle sites."""
    if not 0 < utilization <= 1:
        raise ValueError('Utilization must be in (0, 1]')
    capital = capex * crf(wacc, years) / (HOURS * utilization)
    other = capex * other_opex / (HOURS * utilization)
    energy = kw * pue * power
    return {'capital': capital, 'other_opex': other, 'electricity': energy, 'total': capital + other + energy}


def solve(f, lo, hi, target, steps=200):
    """Bisection for an increasing or decreasing monotone f with f(x)=target."""
    flo = f(lo) - target
    for _ in range(steps):
        mid = (lo + hi) / 2
        if (f(mid) - target) * flo > 0:
            lo, flo = mid, f(mid) - target
        else:
            hi = mid
    return (lo + hi) / 2


def analyse(capex, kw, years=4, other_opex=0.04):
    a = {k: v['value'] for k, v in ASSUMPTIONS.items()}
    rows = []
    for ref_power in a['reference_power_usd_kwh']:
        ref = gpu_hour(capex, kw, a['reference_pue'], ref_power, a['reference_wacc'], a['reference_utilization'], years, other_opex)
        same = gpu_hour(capex, kw, a['mongolia_pue'], a['mongolia_power_usd_kwh'], a['reference_wacc'], a['reference_utilization'], years, other_opex)
        advantage = ref['total'] - same['total']
        breakeven = {}
        for wacc in a['mongolia_wacc']:
            def cost_at(u, wacc=wacc):
                return gpu_hour(capex, kw, a['mongolia_pue'], a['mongolia_power_usd_kwh'], wacc, u, years, other_opex)['total']
            u = solve(cost_at, 0.05, 1.0, ref['total'])
            breakeven['%.0f%%' % (wacc * 100)] = u if cost_at(1.0) <= ref['total'] else None
        def premium_cost(r):
            return gpu_hour(capex, kw, a['mongolia_pue'], a['mongolia_power_usd_kwh'], r, a['reference_utilization'], years, other_opex)['total']
        erasing_wacc = solve(premium_cost, a['reference_wacc'], 0.6, ref['total'])
        ten_points = (gpu_hour(capex, kw, a['mongolia_pue'], a['mongolia_power_usd_kwh'], a['reference_wacc'], a['reference_utilization'] - 0.10, years, other_opex)['total'] - same['total'])
        rows.append({'reference_power_usd_kwh': ref_power, 'reference': ref, 'mongolia_equal_finance_and_use': same,
                     'power_and_cooling_advantage_usd_per_gpu_hour': advantage,
                     'advantage_share_of_reference_cost': advantage / ref['total'],
                     'utilization_points_that_erase_advantage': 100 * (a['reference_utilization'] - breakeven['8%']),
                     'mongolia_breakeven_utilization_by_wacc': breakeven,
                     'wacc_that_erases_advantage': erasing_wacc,
                     'cost_of_10_point_lower_utilization_usd_per_gpu_hour': ten_points,
                     'ten_utilization_points_vs_power_advantage_ratio': ten_points / advantage})
    return rows


def scale_check(kw, capex):
    a = {k: v['value'] for k, v in ASSUMPTIONS.items()}
    gpus = a['announced_mw'] * 1000 / (kw * a['mongolia_pue'])
    return {'announced_mw': a['announced_mw'], 'share_of_installed_capacity': a['announced_mw'] / (a['installed_gw'] * 1000),
            'b300_class_gpus_if_all_ai': gpus, 'implied_capex_usd': gpus * capex,
            'implied_capex_to_financing_headline': gpus * capex / a['financing_headline_usd'],
            'label': 'Upper-bound illustration if every announced MW hosted B300-class accelerators at the assumed kW and PUE. MoUs are non-binding and may include other loads.'}


def transfer_check():
    rows = json.loads((ROOT / 'data/banking77-evaluation.json').read_text())
    lock = json.loads((ROOT / 'data/shared-model-lock.json').read_text())
    prompt = len(lock['prompt'].encode())
    request = sum(len(r['text'].encode()) for r in rows) / len(rows)
    response = max(len(label.encode()) for label in lock['labels']) + 64
    per_item = request + response
    measured_items_per_second = 100 / 2.2446  # slowest-median durable CLI warm run, RTX 2000 Ada, saved evidence
    return {'measured_mean_request_bytes': request, 'shared_prompt_bytes_sent_once': prompt,
            'assumed_response_bytes_with_id': response,
            'million_item_payload_megabytes': per_item * 1e6 / 1e6,
            'seconds_at_100_mbps': per_item * 1e6 * 8 / 100e6,
            'measured_rtx2000_seconds_for_million_items': 1e6 / measured_items_per_second,
            'label': 'Payload from the saved Banking77 inputs; GPU time from the saved RTX 2000 Ada measurement extrapolated linearly (not measured at this scale). Batch classification is compute-bound, not link-bound; interactive or long-context work is different.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', default=str(OUT))
    args = parser.parse_args()
    base_capex, base_kw = ASSUMPTIONS['capex_per_gpu_usd']['value'], ASSUMPTIONS['gpu_it_kw']['value']
    base = analyse(base_capex, base_kw)
    grid = []
    for capex in (35_000, 50_000, 65_000):
        for kw in (1.2, 1.75, 2.2):
            for years in (3, 5):
                for row in analyse(capex, kw, years):
                    grid.append({'capex': capex, 'kw': kw, 'life_years': years, 'reference_power': row['reference_power_usd_kwh'],
                                 'advantage_share': row['advantage_share_of_reference_cost'],
                                 'utilization_points_that_erase_advantage': row['utilization_points_that_erase_advantage'],
                                 'wacc_that_erases_advantage': row['wacc_that_erases_advantage']})
    robust = {'advantage_share_range': [min(g['advantage_share'] for g in grid), max(g['advantage_share'] for g in grid)],
              'utilization_points_range': [min(g['utilization_points_that_erase_advantage'] for g in grid), max(g['utilization_points_that_erase_advantage'] for g in grid)],
              'erasing_wacc_range': [min(g['wacc_that_erases_advantage'] for g in grid), max(g['wacc_that_erases_advantage'] for g in grid)],
              'grid_points': len(grid)}
    report = {'kind': 'steppe-site-economics-scenarios', 'measurement_status': 'scenario arithmetic; no site, quote or meter was observed',
              'assumptions': ASSUMPTIONS, 'base_case': base, 'sensitivity': grid, 'robustness': robust,
              'scale_check': scale_check(base_kw, base_capex), 'transfer_check': transfer_check()}
    report['sha256'] = digest({k: v for k, v in report.items() if k != 'sha256'})
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    for row in base:
        print('reference power $%.2f/kWh: reference $%.3f/GPU-h; Mongolia power+cooling advantage $%.3f (%.1f%%); erased by %.1f utilization points or WACC %.1f%%; 10 points of utilization cost %.1fx the advantage; breakeven utilization %s'
              % (row['reference_power_usd_kwh'], row['reference']['total'], row['power_and_cooling_advantage_usd_per_gpu_hour'], 100 * row['advantage_share_of_reference_cost'],
                 row['utilization_points_that_erase_advantage'], 100 * row['wacc_that_erases_advantage'], row['ten_utilization_points_vs_power_advantage_ratio'],
                 {k: (None if v is None else round(v, 3)) for k, v in row['mongolia_breakeven_utilization_by_wacc'].items()}))
    print('robustness over %d grid points: advantage %.1f-%.1f%% of cost; erased by %.1f-%.1f utilization points; erased at WACC %.1f-%.1f%%'
          % (robust['grid_points'], 100 * robust['advantage_share_range'][0], 100 * robust['advantage_share_range'][1], *robust['utilization_points_range'],
             100 * robust['erasing_wacc_range'][0], 100 * robust['erasing_wacc_range'][1]))
    print(json.dumps(report['scale_check'], indent=1))
    print(json.dumps(report['transfer_check'], indent=1))
    print('wrote', out)


if __name__ == '__main__':
    main()
