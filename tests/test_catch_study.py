"""Unit tests for the catch study harness. Synthetic records and a tiny random model only; no real model runs here."""
import importlib.util
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import catch_study as cs  # noqa: E402

HAS_TORCH = importlib.util.find_spec('torch') is not None and importlib.util.find_spec('transformers') is not None


def record(i, label='card_arrival', logprobs=(-0.1, -3.0, -4.0, -5.0), long=(1, 2, 3), hidden='h'):
    return {'id': 'test-%d' % i, 'label': label, 'logprobs': list(logprobs), 'long_tokens': list(long), 'hidden_sha256': hidden}


class PreRegistrationTests(unittest.TestCase):
    def test_config_hash_is_written_in_the_preregistration(self):
        doc = (ROOT / 'docs/catch-study/preregistration.md').read_text()
        self.assertIn(cs.config_hash(), doc)

    def test_conditions_are_the_preregistered_set(self):
        config = cs.load_config()
        runs = cs.conditions(config)
        self.assertEqual(runs[0]['id'], 'R')
        self.assertEqual(sum(r['kind'] == 'harmless' for r in runs), 6)
        self.assertEqual(sum(r['kind'] == 'fault' for r in runs), 9 + 4 * 10)
        self.assertEqual(len({r['id'] for r in runs}), len(runs))

    def test_thresholds_in_code_match_the_config(self):
        config = cs.load_config()
        c2 = next(c for c in config['checks'] if c['id'] == 'C2-logprobs')
        self.assertIn('> %s nats' % cs.LOGPROB_TAU, c2['alarm'])
        self.assertIn('%s nats' % cs.LOGPROB_TAU_FINE, c2['secondary_alarm'])
        self.assertEqual(config['workload']['long_prompt'], cs.LONG_PROMPT)
        self.assertEqual(config['workload']['long_max_new_tokens'], 32)
        self.assertIn(cs.SYSTEM_FAULT, json.dumps(config))


class DrawTests(unittest.TestCase):
    def test_weight_inventory_covers_every_decoder_linear_weight(self):
        inventory = cs.weight_inventory()
        self.assertEqual(len(inventory), 7 * 28)
        per_layer = 2 * 1536 * 1536 + 2 * 256 * 1536 + 3 * 8960 * 1536
        self.assertEqual(sum(r * c for _, r, c in inventory), 28 * per_layer)

    def test_weight_draws_are_reproducible_and_in_range(self):
        shapes = {name: (r, c) for name, r, c in cs.weight_inventory()}
        for seed in range(10):
            a, b = cs.draw_weight_flip(seed), cs.draw_weight_flip(seed)
            self.assertEqual(a, b)
            r, c = shapes[a['tensor']]
            self.assertLess(a['row'], r)
            self.assertLess(a['col'], c)

    def test_activation_draws_are_in_range(self):
        for seed in range(10):
            d = cs.draw_activation_flip(seed)
            self.assertEqual(d, cs.draw_activation_flip(seed))
            self.assertTrue(0 <= d['layer'] < 28 and 0 <= d['request'] < 100)
            self.assertTrue(1 <= d['position_from_end'] <= 16 and 0 <= d['dim'] < 1536)

    def test_fp16_bit_flips(self):
        one = 0x3C00
        self.assertEqual(cs.fp16_value(one), 1.0)
        self.assertTrue(math.isinf(cs.fp16_value(cs.flip_fp16(one, 14))))  # exponent MSB of 1.0 gives inf
        self.assertAlmostEqual(cs.fp16_value(cs.flip_fp16(0x211F, 14)), 655.5)  # 0.01 becomes 655.5
        self.assertAlmostEqual(cs.fp16_value(cs.flip_fp16(one, 0)), 1.0009765625)
        self.assertEqual(cs.flip_fp16(cs.flip_fp16(0x1234, 7), 7), 0x1234)
        with self.assertRaises(ValueError):
            cs.flip_fp16(one, 16)


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.ids = ['test-%d' % i for i in range(4)]
        self.ref = {r['id']: r for r in (record(i) for i in range(4))}

    def run_with(self, **change):
        run = {k: dict(v) for k, v in self.ref.items()}
        run['test-2'].update(change)
        return run

    def test_identical_runs_raise_no_alarm(self):
        verdict = cs.evaluate(self.ref, self.ref, self.ids)
        self.assertFalse(any(v['alarm'] for v in verdict.values()))

    def test_each_check_alarms_on_its_own_signal(self):
        self.assertTrue(cs.check_labels(self.ref, self.run_with(label='lost_or_stolen_card'), self.ids)['alarm'])
        self.assertTrue(cs.check_labels(self.ref, self.run_with(label=None), self.ids)['alarm'])
        self.assertTrue(cs.check_long(self.ref, self.run_with(long_tokens=[1, 2, 4]), self.ids)['alarm'])
        self.assertEqual(cs.check_long(self.ref, self.run_with(long_tokens=[1, 2, 4]), self.ids)['mean_first_divergence'], 2)
        self.assertTrue(cs.check_hashes(self.ref, self.run_with(hidden_sha256='x'), self.ids)['alarm'])

    def test_logprob_thresholds(self):
        small = cs.check_logprobs(self.ref, self.run_with(logprobs=[-0.15, -3.0, -4.0, -5.0]), self.ids)
        self.assertFalse(small['alarm'])
        self.assertTrue(small['alarm_fine'])
        self.assertAlmostEqual(small['max_abs_diff'], 0.05)
        self.assertTrue(cs.check_logprobs(self.ref, self.run_with(logprobs=[-0.3, -3.0, -4.0, -5.0]), self.ids)['alarm'])
        broken = cs.check_logprobs(self.ref, self.run_with(logprobs=[None, None, None, None]), self.ids)
        self.assertTrue(broken['alarm'])
        self.assertEqual(broken['nonfinite'], 4)

    def test_label_change_without_other_signals_is_still_a_label_alarm(self):
        verdict = cs.evaluate(self.ref, self.run_with(label='lost_or_stolen_card'), self.ids)
        self.assertTrue(verdict['C1-labels']['alarm'])
        self.assertFalse(verdict['C4-hashes']['alarm'])

    def test_parse_label_matches_the_worker(self):
        labels = ['a', 'b', 'c', 'd']
        self.assertEqual(cs.parse_label(' 3 ', labels), 'c')
        self.assertIsNone(cs.parse_label('!!!!', labels))
        self.assertIsNone(cs.parse_label('5', labels))


class SummaryTests(unittest.TestCase):
    def test_summary_counts_catches_and_false_alarms(self):
        # Synthetic payloads, made up for this test only.
        config = cs.load_config()
        ref = [record(i) for i in range(3)]
        saved = {'R': {'records': ref, 'timing': {'answers': 1.0}}}
        for c in cs.conditions(config)[1:]:
            records = [dict(r) for r in ref]
            if c['kind'] == 'fault' and c['id'].startswith('F'):
                records[0] = dict(records[0], label=None, hidden_sha256='x')
            if c['id'] == 'H4-fp32':
                records[1] = dict(records[1], hidden_sha256='y')
            saved[c['id']] = {'records': records}
        summary = cs.summarize(config, saved)
        self.assertEqual(summary['missing_runs'], [])
        self.assertEqual(summary['checks']['C1-labels']['catch'], {'alarms': 9, 'trials': 49})
        self.assertEqual(summary['checks']['C4-hashes']['catch'], {'alarms': 9, 'trials': 49})
        self.assertEqual(summary['checks']['C4-hashes']['false_alarm'], {'alarms': 1, 'trials': 6})
        self.assertEqual(summary['checks']['C1-labels']['false_alarm'], {'alarms': 0, 'trials': 6})
        self.assertEqual(summary['checks']['C1-labels']['catch_when_labels_unchanged'], {'alarms': 0, 'trials': 40})
        self.assertIn('not model identity', summary['scope'])

    def test_missing_runs_are_listed(self):
        config = cs.load_config()
        summary = cs.summarize(config, {'R': {'records': [record(0)]}})
        self.assertEqual(len(summary['missing_runs']), 55)


class SavedResultsTests(unittest.TestCase):
    """The committed summary and results tables must follow from the committed raw runs."""

    @classmethod
    def setUpClass(cls):
        import catch_study_report as report
        cls.report = report
        cls.summary = json.loads((cs.OUT / 'summary.json').read_text())
        cls.saved = report.load_saved(cs.OUT / 'raw')
        cls.results = report.RESULTS.read_text()

    def test_every_preregistered_run_is_saved(self):
        self.assertEqual(self.summary['missing_runs'], [])
        self.assertEqual(sorted(self.saved), sorted(c['id'] for c in cs.conditions(cs.load_config())))

    def test_summary_is_recomputed_from_the_raw_runs(self):
        fresh = cs.summarize(cs.load_config(), self.saved)
        stored = {k: v for k, v in self.summary.items() if k != 'comparison_ms'}
        self.assertEqual(json.loads(json.dumps(fresh)), stored)

    def test_results_tables_match_the_summary(self):
        self.assertIn(self.report.render(self.summary), self.results)

    def test_results_page_carries_its_scope_labels(self):
        for phrase in ('Measured on a CPU', 'injected (synthetic) faults', 'not a GPU benchmark',
                       'Output agreement is not model identity, hardware authenticity or correctness', 'Exploratory'):
            self.assertIn(phrase, self.results)


@unittest.skipUnless(HAS_TORCH, 'torch and transformers are not installed')
class TinyModelTests(unittest.TestCase):
    """A 4-layer random Qwen2, made up for these tests; it checks the fault mechanics, not any result."""

    def setUp(self):
        import torch
        from transformers import Qwen2Config, Qwen2ForCausalLM
        torch.manual_seed(0)
        cfg = Qwen2Config(vocab_size=64, hidden_size=32, intermediate_size=64, num_hidden_layers=4, num_attention_heads=4,
                          num_key_value_heads=2, tie_word_embeddings=True)
        cfg._attn_implementation = 'eager'
        self.model = Qwen2ForCausalLM(cfg).half().eval()
        self.ids = torch.randint(0, 64, (2, 9))

    def test_activation_flip_fires_once_per_prefill_and_never_while_decoding(self):
        import torch
        flip = cs.ActivationFlip(self.model, {'layer': 1, 'position_from_end': 2, 'dim': 5}, row=1, bit=0)
        with torch.inference_mode():
            self.model.generate(input_ids=self.ids, attention_mask=torch.ones_like(self.ids), max_new_tokens=3,
                                do_sample=False, pad_token_id=0)
        flip.remove()
        self.assertEqual(len(flip.applied), 1)
        self.assertEqual(flip.applied[0]['seq_len'], 9)
        self.assertNotEqual(flip.applied[0]['before'], flip.applied[0]['after'])

    def test_quantization_round_trip_changes_weights_a_little(self):
        import torch
        w = self.model.model.layers[0].mlp.up_proj.weight
        q8 = cs.quantize_symmetric(w, 8)
        q4 = cs.quantize_symmetric(w, 4, group=16)
        self.assertEqual(q8.dtype, w.dtype)
        self.assertFalse(torch.equal(q8, w))
        e8, e4 = (q8.float() - w.float()).abs().max(), (q4.float() - w.float()).abs().max()
        self.assertLess(e8, e4)
        self.assertLess(float(e4), float(w.float().abs().max()))

    def test_hidden_state_indices_are_layer_outputs_and_the_last_is_normed(self):
        import torch
        caps = []
        hooks = [layer.register_forward_hook(lambda m, a, o: caps.append(o[0] if isinstance(o, tuple) else o))
                 for layer in self.model.model.layers]
        with torch.inference_mode():
            out = self.model.model(input_ids=self.ids, output_hidden_states=True)
        for h in hooks:
            h.remove()
        self.assertEqual(len(out.hidden_states), 5)
        self.assertTrue(torch.equal(out.hidden_states[2], caps[1]))
        self.assertTrue(torch.equal(out.hidden_states[-1], out.last_hidden_state))


if __name__ == '__main__':
    unittest.main()
