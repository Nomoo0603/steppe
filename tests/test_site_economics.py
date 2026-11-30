"""Scenario economics: arithmetic identities and the robustness claims cited in the strategy."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import site_economics as econ  # noqa: E402


class SiteEconomicsTests(unittest.TestCase):
    def test_capital_recovery_factor(self):
        self.assertAlmostEqual(econ.crf(0, 4), 0.25)
        self.assertAlmostEqual(econ.crf(0.08, 4), 0.3019208, places=6)

    def test_lower_utilization_raises_cost_but_not_energy(self):
        busy = econ.gpu_hour(50_000, 1.75, 1.15, 0.04, 0.08, 0.7)
        idle = econ.gpu_hour(50_000, 1.75, 1.15, 0.04, 0.08, 0.4)
        self.assertGreater(idle['capital'], busy['capital'])
        self.assertEqual(idle['electricity'], busy['electricity'])
        with self.assertRaises(ValueError):
            econ.gpu_hour(50_000, 1.75, 1.15, 0.04, 0.08, 0)

    def test_breakeven_reproduces_reference_cost(self):
        row = econ.analyse(50_000, 1.75)[0]
        u = row['mongolia_breakeven_utilization_by_wacc']['8%']
        mn = econ.gpu_hour(50_000, 1.75, 1.15, 0.04, 0.08, u)['total']
        self.assertAlmostEqual(mn, row['reference']['total'], places=6)

    def test_strategy_claims_hold_across_sensitivity_grid(self):
        # Claims in docs/milestone5/STRATEGY.md: the power-and-cooling advantage stays a minor share
        # of GPU-hour cost and is erased by modest utilization or financing gaps.
        for capex in (35_000, 50_000, 65_000):
            for kw in (1.2, 1.75, 2.2):
                for years in (3, 5):
                    for row in econ.analyse(capex, kw, years):
                        self.assertLess(row['advantage_share_of_reference_cost'], 0.17)
                        self.assertLess(row['utilization_points_that_erase_advantage'], 12.5)
                        self.assertLess(row['wacc_that_erases_advantage'], 0.17)

    def test_batch_payload_is_small_relative_to_compute(self):
        t = econ.transfer_check()
        self.assertLess(t['seconds_at_100_mbps'] * 100, t['measured_rtx2000_seconds_for_million_items'])


if __name__ == '__main__':
    unittest.main()
