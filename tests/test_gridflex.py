"""Grid-interactive batch delivery: calendar, single-job schedule, fleet claims and headroom method."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
from steppe import gridflex as g  # noqa: E402
import grid_flex_study as study  # noqa: E402


class CalendarAndJobTests(unittest.TestCase):
    def test_shed_hours(self):
        self.assertEqual(8760 - sum(g.calendar()), 600)
        self.assertEqual(8760 - sum(g.calendar(shed_months=(12, 1), shed_start=18, shed_end=21)), 186)
        self.assertEqual(8760 - sum(g.calendar(shed_months=())), 0)

    def test_job_without_shedding_runs_straight(self):
        job = g.run_job(6, 10, 24, [True] * 48)
        self.assertAlmostEqual(job['finish'], 16)
        self.assertEqual(job['pauses'], 0)

    def test_job_pauses_for_peak_and_never_runs_in_it(self):
        winter = [not (17 <= h % 24 < 22) for h in range(24 * 5)]
        job = g.run_job(6, 16, 24, winter, resume_overhead_hours=0.5)
        self.assertEqual(job['pauses'], 1)
        self.assertAlmostEqual(job['finish'], 22 + 5 + 0.5)
        self.assertTrue(job['met'])
        self.assertAlmostEqual(sum(b - a for a, b in job['segments']), 6.5)
        for a, b in job['segments']:
            for h in range(int(a), int(-(-b // 1))):
                if b > h and a < h + 1:
                    self.assertTrue(winter[h % len(winter)])

    def test_deadline_miss_is_reported(self):
        winter = [not (17 <= h % 24 < 22) for h in range(24 * 5)]
        self.assertFalse(g.run_job(10, 15, 10, winter)['met'])


class FleetTests(unittest.TestCase):
    def test_work_is_conserved_and_completes(self):
        cal = g.calendar()
        jobs = g.synthetic_jobs(0.5, 50, 8760, seed=3)
        r = g.simulate_fleet(jobs, 50, cal)
        self.assertEqual(r['completed'], r['jobs'])
        self.assertAlmostEqual(r['offered_utilization'], 0.5, places=2)

    def test_published_study_claims(self):
        _, rows = study.study()
        by_u = {r['utilization']: r for r in rows}
        # Claims in docs/mongolia.md and evidence/milestone5/grid-flex.json.
        self.assertEqual(by_u[0.7]['conservative']['on_time'], 1.0)
        self.assertEqual(by_u[0.8]['light']['on_time'], 1.0)
        self.assertLess(by_u[0.85]['conservative']['on_time'], 0.7)
        for r in rows:
            self.assertEqual(r['none']['on_time'], 1.0)
            self.assertLess(r['conservative']['overhead_fraction_of_work'], 0.001)

    def test_facts_are_sourced(self):
        data = json.loads((ROOT / 'data/mongolia-grid-facts.json').read_text())
        for fact in data['facts'].values():
            self.assertTrue(fact['source'].startswith('https://'))
            self.assertTrue(fact['label'])


class HeadroomTests(unittest.TestCase):
    def test_single_peak_hour(self):
        load, cap = [80.0] * 99 + [100.0], [100.0] * 100
        self.assertAlmostEqual(g.curtailment_headroom(load, cap, 0.0), 0.0, delta=0.1)
        self.assertAlmostEqual(g.curtailment_headroom(load, cap, 0.01), 20.0, delta=0.1)

    def test_matches_brute_force_scan(self):
        load = [60 + 30 * ((h * 7) % 24) / 23 for h in range(240)]
        cap = [95.0] * 240
        for fraction in (0.0, 0.005, 0.02, 0.05):
            brute = max(x / 10 for x in range(0, 1000)
                        if x == 0 or sum(min(x / 10, max(0, l + x / 10 - c)) for l, c in zip(load, cap)) / (x / 10 * 240) <= fraction)
            self.assertAlmostEqual(g.curtailment_headroom(load, cap, fraction), brute, delta=0.15)


if __name__ == '__main__':
    unittest.main()
