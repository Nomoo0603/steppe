"""The census plan stays a plan: hard cap, fixed stopping rule, correct bounds, honest scope."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = (ROOT / 'docs/census/plan.md').read_text()


class CensusPlanTests(unittest.TestCase):
    def test_plan_is_marked_unauthorized_with_a_hard_cap(self):
        self.assertIn('**Status: plan only. Nothing here has run, and nothing here is authorized.**', PLAN)
        self.assertIn('**$50, hard**', PLAN)
        self.assertIn('**Hard cap** | **$50.00**', PLAN)
        self.assertIn('Output agreement is not model identity, hardware authenticity or correctness.', PLAN)
        self.assertIn('hypothetical', PLAN)

    def test_stopping_rule_is_fixed_and_ignores_results(self):
        self.assertIn('**Stop at the first of:** $45 spent', PLAN)
        self.assertIn('**Never stop on results.**', PLAN)

    def test_zero_failure_bounds_match_the_formula(self):
        rows = re.findall(r'^\| (\d+) \| ([\d.]+)% \| (\d+)% \| (\d+)% \| (>?\d+)% \|$', PLAN, re.M)
        self.assertEqual([int(r[0]) for r in rows], [100, 150, 250, 300])
        for n, bound, p01, p1, p2 in rows:
            n = int(n)
            self.assertAlmostEqual(float(bound), 100 * (1 - 0.05 ** (1 / n)), places=2)
            self.assertEqual(int(p01), round(100 * (1 - 0.999 ** n)))
            self.assertEqual(int(p1), round(100 * (1 - 0.99 ** n)))
            expected = 100 * (1 - 0.98 ** n)
            self.assertEqual(p2, '>99' if expected > 99.5 else str(round(expected)))

    def test_budget_lines_add_up_under_the_cap(self):
        per = lambda minutes, price, fail: minutes * price / 60 / (1 - fail)
        consumer, datacentre = per(8, 0.40, 0.30), per(8, 1.50, 0.30)
        self.assertIn('$%.3f' % consumer, PLAN)
        self.assertIn('$%.3f' % datacentre, PLAN)
        machines = 160 * consumer + 90 * datacentre
        self.assertIn('| Machines, from the table above | $%.2f |' % machines, PLAN)
        items = [float(x) for x in re.findall(r'^\| (?:Machines, from the table above|Repeat protocol[^|]*|Storage and transfer|Margin for price drift) \| \$([\d.]+) \|$', PLAN, re.M)]
        self.assertEqual(len(items), 4)
        self.assertAlmostEqual(sum(items), 45.00, places=2)
        self.assertLessEqual(sum(items), 50)


if __name__ == '__main__':
    unittest.main()
