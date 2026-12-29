"""The long-answer check: its pre-registration is fixed, and its arithmetic works on made-up inputs.

Synthetic inputs only; no real model runs here."""
import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import catch_study as cs  # noqa: E402
import long_answer_check as lac  # noqa: E402

HAS_TORCH = importlib.util.find_spec('torch') is not None


class PreRegistration(unittest.TestCase):
    def test_config_hash_is_fixed_in_the_document_and_the_script(self):
        config = json.loads(lac.CONFIG.read_text())
        self.assertEqual(cs.fingerprint(config), lac.CONFIG_SHA256)
        self.assertIn(lac.CONFIG_SHA256, (ROOT / 'docs/catch-study/long-answer-preregistration.md').read_text())

    def test_calibration_and_test_runs_cover_every_run_once(self):
        config = lac.load_config()
        everything = ['R'] + [c['id'] for c in cs.conditions(cs.load_config()) if c['id'] != 'R']
        self.assertEqual(sorted(config['calibration_runs'] + config['test_runs']), sorted(set(everything)))
        self.assertFalse(set(config['calibration_runs']) & set(config['test_runs']))
        self.assertIn('F7-int8', config['test_runs'])
        self.assertIn('F8-int4', config['test_runs'])


def fake_runs(config, statistic):
    """One request per run; each run's single token gets the given score."""
    runs, sequences = {}, {}
    for i, name in enumerate(config['calibration_runs'] + config['test_runs']):
        tokens = [i]
        runs[name] = {'records': [{'id': 'test-0', 'long_tokens': tokens}]}
        sequences[lac.sequence_key('test-0', tokens)] = {'id': 'test-0', 'tokens': 1, 'margins': [statistic(name)], 'seconds': 0.1}
    return runs, sequences


class Summary(unittest.TestCase):
    def test_threshold_is_twice_the_largest_calibration_statistic(self):
        config = lac.load_config()
        runs, sequences = fake_runs(config, lambda n: 0.3 if n == 'H5-sdpa' else 0.0 if n.startswith(('R', 'H')) else 5.0)
        summary = lac.summarize(config, runs, sequences)
        self.assertAlmostEqual(summary['tau'], 0.6)
        self.assertEqual(summary['faults_caught'], 49)
        self.assertTrue(summary['passed'])

    def test_a_false_alarm_or_too_few_catches_fails(self):
        config = lac.load_config()
        runs, sequences = fake_runs(config, lambda n: 1.0 if n == 'H2-batch1' else 0.1 if n.startswith(('R', 'H')) else 5.0)
        self.assertFalse(lac.summarize(config, runs, sequences)['passed'])
        runs, sequences = fake_runs(config, lambda n: 0.1 if n.startswith(('R', 'H', 'B')) else 5.0)
        summary = lac.summarize(config, runs, sequences)
        self.assertEqual(summary['faults_caught'], 9)
        self.assertFalse(summary['passed'])


class SavedResult(unittest.TestCase):
    def test_summary_is_recomputed_from_the_saved_scores(self):
        saved = json.loads((lac.OUT / 'summary.json').read_text())
        again = lac.summarize(lac.load_config(), lac.saved_runs(), json.loads((lac.OUT / 'sequences.json').read_text()))
        self.assertEqual(json.loads(json.dumps(again)), saved)

    def test_results_page_matches_the_summary_and_reports_the_failure(self):
        summary = json.loads((lac.OUT / 'summary.json').read_text())
        text = lac.RESULTS.read_text()
        self.assertIn(lac.render(summary), text)
        self.assertFalse(summary['passed'])
        self.assertIn('**Result: failed.**', text)
        self.assertEqual((summary['faults_caught'], summary['false_alarms']), (23, []))
        for words in ('Measured on a CPU', 'not a GPU benchmark', 'Output agreement is not model identity', 'Token-DiFR', 'MIT'):
            self.assertIn(words, text)


@unittest.skipUnless(HAS_TORCH, 'torch is not installed')
class Margins(unittest.TestCase):
    def test_margin_is_zero_for_the_top_token_and_the_gap_otherwise(self):
        import torch
        logits = torch.tensor([[0.0, 0.0, 0.0], [1.0, 3.0, 0.5], [2.0, 0.0, 4.0]])
        # prompt of 2 tokens; supplied tokens are predicted from positions 1 and 2
        self.assertEqual(lac.token_margins(logits, 2, [1, 0]), [0.0, 2.0])


if __name__ == '__main__':
    unittest.main()
