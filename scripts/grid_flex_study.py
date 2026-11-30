"""Can Mongolia power it? Grid facts plus a grid-interactive batch fleet study.

Grid facts come from data/mongolia-grid-facts.json (secondary reporting, sourced).
Shed calendars are rules standing in for the grid operator's real peak-risk
hours. Fleet workloads are SYNTHETIC: uniform arrivals, exponential sizes and
24-hour deadlines. Resume overhead (2 minutes per GPU per resume) is an
assumption informed by the measured cold start of about 8.5 s for the 1.5B
model; larger models reload more slowly. No grid or GPU was observed.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from steppe import gridflex  # noqa: E402
from steppe.engine import digest  # noqa: E402

OUT = ROOT / 'evidence/milestone5/grid-flex.json'
RULES = {
    'none': {'label': 'no shedding', 'shed_months': (), 'shed_start': 0, 'shed_end': 0},
    'light': {'label': 'December-January, 18:00-21:00', 'shed_months': (12, 1), 'shed_start': 18, 'shed_end': 21},
    'conservative': {'label': 'November-February, 17:00-22:00', 'shed_months': (11, 12, 1, 2), 'shed_start': 17, 'shed_end': 22},
}
UTILIZATIONS = (0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9)


def facts():
    data = json.loads((ROOT / 'data/mongolia-grid-facts.json').read_text())
    f = {k: v['value'] for k, v in data['facts'].items()}
    return data, {'announced_share_of_installed': f['announced_datacentre_mw'] / f['installed_capacity_mw'],
                  'projected_peak_minus_installed_mw': f['projected_peak_2026_27_mw'] - f['installed_capacity_mw'],
                  'peak_growth_one_winter_mw': f['projected_peak_2026_27_mw'] - f['peak_2025_26_mw'],
                  'tpp5_share_of_announced': f['tpp5_mw'] / f['announced_datacentre_mw']}


def study(capacity_gpus=200, seed=7):
    calendars = {k: gridflex.calendar(shed_months=r['shed_months'], shed_start=r['shed_start'], shed_end=r['shed_end']) for k, r in RULES.items()}
    rows = []
    for u in UTILIZATIONS:
        jobs = gridflex.synthetic_jobs(u, capacity_gpus, 8760, seed=seed)
        row = {'utilization': u, 'jobs': len(jobs)}
        for name, cal in calendars.items():
            r = gridflex.simulate_fleet(jobs, capacity_gpus, cal)
            row[name] = {'on_time': r['on_time_fraction'], 'mean_hours_late_when_late': r['mean_hours_late_when_late'],
                         'overhead_fraction_of_work': r['overhead_fraction_of_work'], 'shed_hours': r['shed_hours']}
        rows.append(row)
    return calendars, rows


def daily_cycle(winter):
    return [not (winter and 17 <= h % 24 < 22) for h in range(24 * 30)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', default=str(OUT))
    args = parser.parse_args()
    source, derived = facts()
    calendars, rows = study()
    winter = daily_cycle(True)
    vectors = [dict(gridflex.run_job(w, s, d, winter), wall=w) for w, s, d in ((6, 16, 24), (3, 10, 24), (10, 20, 12), (16, 0, 48), (2, 18, 6))]
    for v in vectors:
        v['segments'] = [list(s) for s in v['segments']]
    report = {'kind': 'steppe-grid-flex-study',
              'labels': {'facts': 'secondary reporting, sourced per fact', 'fleet': 'SYNTHETIC batch workload on rule-based shed calendars; not grid dispatch data'},
              'facts': source, 'derived': derived,
              'rules': {k: {'label': r['label'], 'shed_hours': 8760 - sum(calendars[k])} for k, r in RULES.items()},
              'fleet': {'capacity_gpus': 200, 'deadline_hours': 24, 'mean_job_gpu_hours': 48, 'max_gpus_per_job': 8,
                        'resume_overhead_minutes_per_gpu': 2, 'rows': rows},
              'winter_available_fraction_conservative': 19 / 24,
              'job_vectors': vectors}
    report['sha256'] = digest({k: v for k, v in report.items() if k != 'sha256'})
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    f = {k: v['value'] for k, v in source['facts'].items()}
    print('installed %d MW, projected winter peak %d MW (+%d MW over installed), announced data centres %d MW = %.0f%% of installed'
          % (f['installed_capacity_mw'], f['projected_peak_2026_27_mw'], derived['projected_peak_minus_installed_mw'], f['announced_datacentre_mw'], 100 * derived['announced_share_of_installed']))
    print('utilization | on time: none / light (%dh) / conservative (%dh) | overhead' % (report['rules']['light']['shed_hours'], report['rules']['conservative']['shed_hours']))
    for r in rows:
        print('  %.2f | %.4f / %.4f / %.4f | %.3f%%' % (r['utilization'], r['none']['on_time'], r['light']['on_time'], r['conservative']['on_time'], 100 * r['conservative']['overhead_fraction_of_work']))
    print('wrote', out)


if __name__ == '__main__':
    main()
