"""Agreement analysis: interval and test arithmetic, and the recorded real runs."""
import math
import unittest
from pathlib import Path

from steppe import study
from steppe.check import load_outputs, workload

ROOT = Path(__file__).resolve().parents[1]
NV = ROOT / 'evidence/milestone3/nvidia-reference/raw'


class ArithmeticTests(unittest.TestCase):
    def test_wilson_matches_closed_form(self):
        low, high = study.wilson(0, 100)
        self.assertEqual(low, 0.0)
        self.assertAlmostEqual(high, 0.0370, places=4)
        low, high = study.wilson(91, 100)
        self.assertAlmostEqual(low, 0.8377, places=3)
        self.assertAlmostEqual(high, 0.9519, places=3)
        self.assertEqual(study.wilson(0, 0), (None, None))

    def test_mcnemar_exact(self):
        self.assertEqual(study.mcnemar_exact(0, 0), 1.0)
        self.assertAlmostEqual(study.mcnemar_exact(0, 10), 2 / 2 ** 10)
        self.assertAlmostEqual(study.mcnemar_exact(3, 3), 1.0)
        brute = 2 * sum(math.comb(12, i) for i in range(3)) / 2 ** 12
        self.assertAlmostEqual(study.mcnemar_exact(2, 10), brute)

    def test_repeats_and_disagreements_are_counted(self):
        truth = {'a': 'x', 'b': 'y', 'c': 'x'}
        runs = {'ref': {'a': 'x', 'b': 'y', 'c': 'y'}, 'p#0': {'a': 'x', 'b': 'y', 'c': 'y'}, 'p#1': {'a': 'x', 'b': None, 'c': 'x'}}
        result = study.analyse(runs, truth, 'ref')
        by_run = {r['run']: r for r in result['runs']}
        self.assertEqual((by_run['p#1']['valid'], by_run['p#1']['correct'], by_run['p#1']['agree']), (2, 2, 1))
        self.assertEqual(result['stability'][0]['items_that_changed'], 2)
        self.assertEqual({(p['a'], p['b']): p['disagree'] for p in result['pairs']}[('ref', 'p#1')], 2)


class RecordedRunTests(unittest.TestCase):
    """The saved real runs: three healthy runtime configurations agree; the FP16 eager run does not."""

    def test_recorded_runs(self):
        runs = {'m2-4bit': load_outputs(ROOT / 'evidence/milestone2/llm-baseline/outputs.json'),
                'm2-fp16': load_outputs(ROOT / 'evidence/milestone3/local-fp16.json'),
                'fp16-eager': load_outputs(NV / 'reference/run-0.json')}
        for i in range(4):
            runs['rtx#%d' % i] = load_outputs(NV / ('reference-stable-eager/run-%d.json' % i))
            runs['rtx#%d' % (i + 4)] = load_outputs(NV / ('durable-cli/run-%d/receipt.json' % i))
        truth = {r['id']: r['label'] for r in workload('banking77-4')['rows']}
        result = study.analyse(runs, truth, 'm2-fp16')
        by_run = {r['run']: r for r in result['runs']}
        for name, row in by_run.items():
            expected = (0, 0) if name == 'fp16-eager' else (91, 100)
            self.assertEqual((row['correct'], row['agree']), expected, name)
        self.assertEqual(result['stability'], [dict(result['stability'][0], items_that_changed=0)])
        self.assertTrue(all(p['disagree'] == (100 if 'fp16-eager' in (p['a'], p['b']) else 0) for p in result['pairs']))

    def test_json_output_for_the_results_page(self):
        import json
        import tempfile
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'agreement.json'
            args = SimpleNamespace(runs=['m2=%s' % (ROOT / 'evidence/milestone3/local-fp16.json'), 'rtx#0=%s' % (NV / 'reference-stable-eager/run-0.json')],
                                   truth='banking77-4', reference='m2', json=str(out))
            study.main(args)
            saved = json.loads(out.read_text())
        self.assertEqual({r['run']: r['agree'] for r in saved['runs']}, {'m2': 100, 'rtx#0': 100})


if __name__ == '__main__':
    unittest.main()
