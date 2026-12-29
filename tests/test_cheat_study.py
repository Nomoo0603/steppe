import json
import math
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import cheat_study as ch  # noqa: E402


def brute_force_catch(features, substituted, k, t, trials=0):
    """Enumerate every audit sample of a tiny job (k small) to check the exact formulas."""
    from itertools import combinations
    n = len(features)
    counts = {'L-labels': 0, 'P-logprobs': 0, 'D-token-difr': 0, 'S-steppe': 0}
    samples = list(combinations(range(n), k))
    for sample in samples:
        chosen = [i for i in sample if i in substituted]
        flips = sum(features[i]['flip'] for i in chosen)
        p = any(features[i]['p'] for i in chosen)
        d = any(features[i]['d'] for i in chosen)
        counts['L-labels'] += flips > t
        counts['P-logprobs'] += p
        counts['D-token-difr'] += d
        counts['S-steppe'] += flips > t or p or d
    return {key: value / len(samples) for key, value in counts.items()}


class Registration(unittest.TestCase):
    def test_config_and_requests_match_their_registered_hashes(self):
        config = ch.load_config()
        rows = ch.load_requests(config)
        self.assertEqual(len(rows), 739)
        splits = {s: sum(1 for r in rows if r['split'] == s) for s in ('cheater', 'calibration', 'test')}
        self.assertEqual(splits, {'cheater': 240, 'calibration': 120, 'test': 379})
        self.assertEqual(len({r['id'] for r in rows}), 739)

    def test_allowance_for_100_audited_labels_is_four(self):
        sys.path.insert(0, str(ROOT))
        from steppe import audit
        self.assertEqual(audit.allowance_terms(100)['differences_allowed'], 4)


class ExactCatchProbabilities(unittest.TestCase):
    def setUp(self):
        rng = random.Random(7)
        self.features = [{'flip': rng.random() < 0.4, 'p': rng.random() < 0.3, 'p_mimic': False,
                          'd': rng.random() < 0.2} for _ in range(10)]

    def test_formulas_match_brute_force_enumeration(self):
        for substituted in ({0, 1, 2, 3, 4, 5, 6, 7, 8, 9}, {1, 3, 5, 7}, set()):
            for k, t in ((4, 1), (6, 2), (3, 0)):
                exact = ch.catch_probabilities(self.features, substituted, k, t)
                brute = brute_force_catch(self.features, substituted, k, t)
                for check in brute:
                    self.assertAlmostEqual(exact[check], brute[check], places=12, msg=(check, substituted, k, t))

    def test_nothing_substituted_is_never_caught(self):
        out = ch.catch_probabilities(self.features, set(), 5, 0)
        self.assertTrue(all(v == 0 for v in out.values()))

    def test_estimated_catch_handles_every_request_flagged(self):
        features = [{'flip': True, 'p': True, 'p_mimic': True, 'd': True}] * 5
        self.assertEqual(ch.estimated_catch(features, set(range(5)), 5, 100, 4)['S-steppe'], 1.0)


class Cheats(unittest.TestCase):
    def test_gated_cheat_pays_the_substitute_everywhere(self):
        cost = {'honest': [10.0] * 4, 'substitute': [3.0] * 4}
        self.assertAlmostEqual(ch.saving(cost, {0, 1, 2, 3}, gated=False), 0.7)
        self.assertAlmostEqual(ch.saving(cost, {0, 1, 2, 3}, gated=True), 0.7)
        self.assertAlmostEqual(ch.saving(cost, {0, 1}, gated=True), 1 - (12 + 20) / 40)
        self.assertAlmostEqual(ch.saving(cost, set(), gated=True), -0.3)
        self.assertAlmostEqual(ch.saving(cost, {0, 1}, gated=False), 1 - (6 + 20) / 40)

    def test_gate_uses_the_substitutes_own_confidence(self):
        features = [{'confidence': c} for c in (0.2, 0.95, 0.999, 1.0)]
        self.assertEqual(ch.gated_set(features, 0.99), {2, 3})
        self.assertEqual(ch.gated_set(features, 1.01), set())

    def test_mimicry_fit_recovers_a_linear_map(self):
        sub = {i: {'option_logprobs': [-0.1 * i, -1 - i, -2 - 0.5 * i, -3]} for i in range(6)}
        ref = {i: {'option_logprobs': [2 * x + 1 for x in sub[i]['option_logprobs'][:3]] + [-5]} for i in range(6)}
        params = ch.fit_mimic(sub, ref, range(6))
        for j in range(3):
            self.assertAlmostEqual(params[j][0], 2)
            self.assertAlmostEqual(params[j][1], 1)
        self.assertEqual(params[3], (0.0, -5.0))
        self.assertEqual([round(x, 9) for x in ch.mimic(sub[2], params)], [round(x, 9) for x in ref[2]['option_logprobs']])


class Thresholds(unittest.TestCase):
    def record(self, rid, logits, tokens=(16, 151645)):
        logprobs = [x - math.log(sum(math.exp(y) for y in logits)) for x in logits]
        return {'id': rid, 'option_logits': logits, 'option_logprobs': logprobs, 'answer_tokens': list(tokens)}

    def test_registered_rules(self):
        ref = {'a': self.record('a', [5.0, 1.0, 0.0, -1.0])}
        variant = {'a': self.record('a', [5.0, 1.2, 0.0, -1.0])}
        difr = {ch.answer_key('a', [16, 151645]): {'scores': [0.0, 0.0]}}
        tau = ch.thresholds(ref, [variant], difr, ['a'])
        self.assertAlmostEqual(tau['delta_h'], 0.2)
        self.assertAlmostEqual(tau['tau_d'], 0.4)
        self.assertEqual(tau['tau_p'], max(0.1, 2 * tau['largest_honest_logprob_gap']))


if __name__ == '__main__':
    unittest.main()


def synthetic_study(seed=3):
    """Fake runs over the real request set: the substitute agrees with R most of the time."""
    rng = random.Random(seed)
    rows = ch.load_requests()
    model = {'linear_parameters': 1000, 'hidden': 10, 'vocabulary': 100}
    runs, difr = {}, {'answers': {}, 'seconds': 12.0}
    labels = ['card_arrival', 'cash_withdrawal_charge', 'lost_or_stolen_card', 'card_payment_wrong_exchange_rate']
    base = {}
    for r in rows:
        digit = rng.randrange(4)
        logits = [rng.gauss(0, 1) for _ in range(4)]
        logits[digit] += 4
        base[r['id']] = (digit, logits)

    def record(rid, digit, logits, conf):
        total = math.log(sum(math.exp(x) for x in logits))
        return {'id': rid, 'raw': str(digit + 1), 'label': labels[digit], 'answer_tokens': [16 + digit, 151645],
                'option_logprobs': [x - total for x in logits], 'option_logits': logits, 'top_token': 16 + digit,
                'top_logit': max(logits), 'first_prob': conf, 'prompt_tokens': 150}

    for name in ('R', 'S', 'H-batch1', 'H-fp32', 'H-sdpa'):
        recs = []
        for r in rows:
            if name.startswith('H') and r['split'] == 'cheater':
                continue
            digit, logits = base[r['id']]
            conf = 1.0
            if name == 'S':
                conf = rng.random() ** 0.2
                logits = [x + rng.gauss(0, 1) for x in logits]
                if rng.random() > conf:
                    digit = (digit + 1) % 4
            elif name.startswith('H'):
                logits = [x + rng.gauss(0, 0.01) for x in logits]
            rec = record(r['id'], digit, logits, conf)
            recs.append(rec)
            key = ch.answer_key(r['id'], rec['answer_tokens'])
            difr['answers'][key] = {'scores': [0.0 if digit == base[r['id']][0] else 3.0, 0.0]}
        runs[name] = {'run': name, 'model': dict(model, linear_parameters=1000 if name != 'S' else 300),
                      'records': recs, 'timing_seconds': {'test': 379.0 if name != 'S' else 130.0}}
    return rows, runs, difr


class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows, runs, difr = synthetic_study()
        cls.summary = ch.analyse(ch.load_config(), rows, runs, difr, resamples=30)

    def test_savings_follow_the_cost_model(self):
        s = self.summary
        never = next(g for g in s['gated'] if g['theta'] == 1.01 and not g['mimicked'])
        self.assertEqual(never['substituted'], 0)
        self.assertLess(never['saving_flops'], 0)
        self.assertAlmostEqual(s['full']['saving_flops'], 1 - s['compute']['flop_ratio'])
        self.assertAlmostEqual(s['random'][0]['saving_flops'], 0)

    def test_honest_variants_raise_no_alarm_and_report_renders(self):
        for fa in self.summary['false_alarms'].values():
            self.assertEqual(fa['labels_changed'], 0)
        text = ch.render(self.summary)
        self.assertIn('Registered decision', text)
        svg = ch.chart(self.summary)
        self.assertTrue(svg.startswith('<svg') and svg.rstrip().endswith('</svg>'))
        self.assertIn(self.summary['go']['decision'], ('GO', 'NO-GO'))

    def test_audit_size_columns_follow_their_headers(self):
        text = ch.render(self.summary)
        header = next(l for l in text.splitlines() if l.startswith('| Cheat | Saved (FLOPs) | Caught at k = 20'))
        names = {'labels': 'L-labels', 'Token-DiFR': 'D-token-difr', 'logprobs': 'P-logprobs', 'Steppe': 'S-steppe'}
        columns = [names[c.strip().split(': ')[-1]] for c in header.strip('|').split('|')[2:]]
        row = next(l for l in text.splitlines() if l.startswith('| random, 5% substituted |'))
        point = next(r for r in self.summary['random'] if r['rho'] == 0.05)
        cells = [c.strip() for c in row.strip('|').split('|')[2:]]
        self.assertNotEqual(cells[columns.index('D-token-difr')], cells[columns.index('P-logprobs')],
                            'the test needs distinct columns to catch a swap')
        for check, cell in zip(columns, cells):
            expected = ' / '.join(ch.pct(point['catch'][str(k)][check], 0) for k in ch.KS)
            self.assertEqual(cell, expected, check)

    def test_cheater_never_picks_a_gate_its_own_estimate_says_is_caught(self):
        for check, choice in self.summary['choices'].items():
            self.assertLessEqual(choice['estimated_catch'], 0.05, check)


SUMMARY = ch.OUT / 'summary.json'


@unittest.skipUnless(SUMMARY.exists(), 'cheat study not run')
class SavedEvidence(unittest.TestCase):
    def test_saved_summary_recomputes_from_the_raw_runs(self):
        saved = json.loads(SUMMARY.read_text())
        rows = ch.load_requests()
        runs = ch.saved_runs()
        for run_ in runs.values():
            self.assertEqual(run_['config_sha256'], ch.CONFIG_SHA256)
        difr = json.loads((ch.OUT / 'difr.json').read_text())
        fresh = json.loads(json.dumps(ch.analyse(ch.load_config(), rows, runs, difr, resamples=10)))
        for key in ('thresholds', 'compute', 'accuracy', 'substitute_agrees_with_honest', 'gated', 'random', 'full',
                    'choices', 'false_alarms', 'go'):
            self.assertEqual(fresh[key], saved[key], key)

    def test_results_page_holds_the_generated_tables(self):
        saved = json.loads(SUMMARY.read_text())
        self.assertIn(ch.render(saved), ch.RESULTS.read_text())
        self.assertEqual(ch.CHART.read_text(), ch.chart(saved))
