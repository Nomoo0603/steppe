"""The multi-GPU study plan: its budget is computed, not typed, and its results page shows no number without data."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

from steppe import study

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import study_plan  # noqa: E402


def result_cells(page):
    return re.findall(r'<td class="result" data-label="[^"]*">(.*?)</td>', page)


class PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = study_plan.load_plan()

    def test_plan_is_unauthorized_and_covers_the_brief(self):
        self.assertEqual(self.plan['kind'], 'planned_not_executed')
        self.assertFalse(self.plan['authorized'])
        self.assertEqual(self.plan['items'], 3080)
        self.assertGreaterEqual(len(self.plan['gpu_rows']), 4)
        self.assertGreaterEqual(len(self.plan['provider_rows']), 4)
        self.assertGreaterEqual(self.plan['repeats']['gpu'], 3)
        self.assertGreaterEqual(self.plan['repeats']['provider'], 3)
        self.assertGreaterEqual(len(self.plan['floors']), 3)
        lock = json.loads((ROOT / 'data/expanded-workload-lock.json').read_text())
        self.assertEqual((lock['rows'], lock['calibration_rows']), (self.plan['items'], self.plan['calibration_items']))

    def test_every_price_has_a_source_and_budget_covers_listed_prices(self):
        for line in self.plan['gpu_budget']:
            self.assertTrue(line['source'].startswith('https://'), line)
        for price in self.plan['provider_prices']:
            self.assertTrue(price['source'].startswith('https://'), price)
            self.assertLessEqual(max(price['input'], price['output']), self.plan['provider_budget_rate'])
        b = study_plan.budget(self.plan)
        self.assertEqual(b['requests_per_provider'], 3080 * 5 + 154)
        self.assertLess(b['listed_total'], b['total'])
        self.assertLessEqual(b['with_margin'], b['cap'])
        self.assertAlmostEqual(b['total'], b['gpu_total'] + b['provider_total'])

    def test_plan_document_carries_the_generated_budget(self):
        doc = (ROOT / 'docs/study/plan.md').read_text()
        self.assertIn(study_plan.budget_markdown(self.plan), doc)
        self.assertIn('Nothing here has run, and nothing here is authorized.', doc)
        self.assertIn('Agreement is not identity', doc)

    def test_results_page_shows_no_result_without_data(self):
        page = study_plan.render_page(self.plan)
        cells = result_cells(page)
        rows = len(self.plan['gpu_rows']) * 5 + len(self.plan['provider_rows']) * 4 + len(self.plan['floors'])
        self.assertEqual(len(cells), rows)
        for c in cells:
            self.assertEqual(c, '<span class="none">Not run</span>')
        self.assertIn('Planned. Not run.', page)
        self.assertIn('Agreement is not identity.', page)
        self.assertNotIn('{{', page)

    def test_results_page_fills_only_from_agreement_output(self):
        # Synthetic runs, made up for this test only, to check that each cell comes from the analysis output.
        truth = {'q%d' % i: 'x' for i in range(10)}
        ref = dict(truth)
        runs = {'a100-bf16#0': ref, 'a100-bf16#1': dict(ref), 'a100-bf16#2': dict(ref, q0='y'),
                'a100-fp32': dict(ref, q1='y'), 'a100-bf16-b8': dict(ref),
                'groq#0': dict(ref, q2='y', q3=None), 'groq#1': dict(ref)}
        result = json.loads(json.dumps(study.analyse(runs, truth, 'a100-bf16#0')))
        page = study_plan.render_page(self.plan, result, source='synthetic.json')
        self.assertIn('Measured', page)
        self.assertIn('<code>synthetic.json</code>', page)
        a100 = page[page.index('NVIDIA A100'):page.index('</tr>', page.index('NVIDIA A100'))]
        self.assertIn('>10 of 10<', a100)
        self.assertIn('>Reference<', a100)
        self.assertIn('1 of 10 <span class="ci">over 3 passes</span>', a100)
        self.assertIn('0 of 10 differ', a100)
        groq = page[page.index('>Groq<'):page.index('</tr>', page.index('>Groq<'))]
        self.assertIn('>9 of 10<', groq)
        self.assertIn('80.00%', groq)
        self.assertIn('1 of 10 differ', page)  # the precision floor, A100 BF16 against FP32
        # Configurations absent from the analysis still read Not run.
        h100 = page[page.index('NVIDIA H100'):page.index('</tr>', page.index('NVIDIA H100'))]
        self.assertEqual(set(result_cells(h100)), {'<span class="none">Not run</span>'})

    def test_page_is_not_published_with_the_website(self):
        self.assertFalse((ROOT / 'site/study.html').exists())
        for page in (ROOT / 'site').glob('*.html'):
            text = re.sub(r'<script>.*?</script>', '', page.read_text(), flags=re.S).lower()
            # The CPU catch and cheat studies are finished and on the claims page; the paused GPU study is not.
            self.assertNotIn('study', re.sub(r'(catch|cheat)[- ]study', '', text), page)
        with self.assertRaises(SystemExit):
            study_plan.main(['page', '--out', str(ROOT / 'site/study.html')])
        self.assertFalse((ROOT / 'site/study.html').exists())
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'study.html'
            study_plan.main(['page', '--out', str(out)])
            self.assertIn('Not run', out.read_text())


if __name__ == '__main__':
    unittest.main()
