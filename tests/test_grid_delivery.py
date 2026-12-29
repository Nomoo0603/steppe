"""Grid-aware planner, engine grid gate, output commitments and the end-to-end verified delivery."""
import json
import tempfile
import time
import unittest
from pathlib import Path

from steppe import delivery
from steppe.__main__ import fixture
from steppe.engine import Engine, digest, verify_receipt
from steppe.planner import Contract, Provider, advance, solve


class AdvanceTests(unittest.TestCase):
    def test_no_windows_is_plain_addition(self):
        self.assertEqual(advance(3.0, 4.5), 7.5)

    def test_pause_mid_run_pays_resume(self):
        segments = []
        self.assertAlmostEqual(advance(16, 6, [(17, 22)], 0.5, segments), 22 + 5 + 0.5)
        self.assertEqual(segments, [(16.0, 17.0), (22.0, 27.5)])

    def test_start_inside_window_waits_without_resume_cost(self):
        self.assertEqual(advance(18, 2, [(17, 22)], 9), 24)

    def test_several_windows(self):
        self.assertAlmostEqual(advance(0, 10, [(2, 4), (6, 7)], 0.25), 13.5)

    def test_planner_sees_peak_windows(self):
        gpu = Provider('g', 1.0, 3_600_000, capacity=1, jurisdiction='j', hardware='h', software='s', model='m', evidence='measured')
        base = dict(budget_micro=10**9, max_workers=1, jurisdictions=('j',), hardware='h', software='s', model='m', chunk_sizes=(10,))
        self.assertTrue(solve(Contract(10, deadline_seconds=12, **base), [gpu])['feasible'])
        self.assertFalse(solve(Contract(10, deadline_seconds=12, blackouts=((5, 10),), **base), [gpu])['feasible'])
        self.assertTrue(solve(Contract(10, deadline_seconds=16, blackouts=((5, 10),), **base), [gpu])['feasible'])
        with self.assertRaises(ValueError):
            solve(Contract(10, deadline_seconds=16, blackouts=((5, 4),), **base), [gpu])


class EngineGridTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'db'
        self.c, self.rows, self.model, self.p, self.cal = fixture()

    def tearDown(self):
        self.tmp.cleanup()

    def test_operator_signal_pauses_durably_and_resumes_without_repeats(self):
        e = Engine(self.path)
        run = e.submit(self.c, self.rows, self.model, self.p, self.cal)
        e.approve(run)
        e.execute(run, grid_signal=delivery.OperatorSignal(2))
        self.assertEqual(e.get(run)['state'], 'running')
        done = e.db.execute("SELECT count(*) FROM work WHERE run=? AND state='completed'", (run,)).fetchone()[0]
        self.assertEqual(done, 2)
        e.db.close()
        e = Engine(self.path)
        e.execute(run, grid_signal=lambda: True)
        receipt = e.receipt(run)
        e.db.close()
        p = receipt['payload']
        self.assertTrue(verify_receipt(receipt))
        self.assertEqual((p['grid']['pauses'], p['grid']['resumes']), (1, 1))
        self.assertEqual(p['attempts'], len(self.rows))

    def test_contract_peak_window_blocks_leasing(self):
        c = dict(self.c, id='peak-now', grid={'peak_windows': [[time.time() - 10, time.time() + 600]], 'resume_seconds': 60})
        c['deadline_epoch'] = time.time() + 7200
        e = Engine(self.path)
        run = e.submit(c, self.rows, self.model, self.p, self.cal)
        e.approve(run)
        e.execute(run)
        kinds = [r[0] for r in e.db.execute('SELECT kind FROM events WHERE run=? ORDER BY seq', (run,))]
        self.assertIn('grid_pause', kinds)
        self.assertNotIn('leased', kinds)
        self.assertIn('peak window', e.db.execute("SELECT details FROM events WHERE kind='grid_pause'").fetchone()[0])
        e.db.close()

    def test_peak_window_that_breaks_the_deadline_is_refused_at_planning(self):
        now = time.time()
        c = dict(self.c, id='peak-late', deadline_epoch=now + 300, grid={'peak_windows': [[now - 1, now + 3600]], 'resume_seconds': 0})
        with self.assertRaises(ValueError):
            Engine(self.path).submit(c, self.rows, self.model, self.p, self.cal)

    def test_invalid_grid_term_rejected(self):
        c = dict(self.c, id='bad-grid', grid={'peak_windows': [[5, 1]], 'resume_seconds': 0})
        with self.assertRaises(ValueError):
            Engine(self.path).submit(c, self.rows, self.model, self.p, self.cal)


class ReceiptCommitmentTests(unittest.TestCase):
    def receipt(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        c, rows, model, p, cal = fixture()
        e = Engine(Path(tmp.name) / 'db')
        run = e.submit(c, rows, model, p, cal)
        e.approve(run)
        e.execute(run, grid_signal=delivery.OperatorSignal(1))
        e.execute(run, grid_signal=lambda: True)
        r = e.receipt(run)
        e.db.close()
        return r

    def rehash(self, r):
        r['payload']['outputs_hash'] = digest(r['payload']['outputs'])
        r['sha256'] = digest(r['payload'])
        return r

    def test_rehashed_output_change_breaks_commitment(self):
        r = self.receipt()
        self.assertTrue(verify_receipt(r))
        out = r['payload']['outputs'][0]
        out['label'] = next(l for l in ('billing', 'shipping', 'account', 'technical') if l != out['label'])
        self.assertFalse(verify_receipt(self.rehash(r)))

    def test_work_recorded_during_pause_is_rejected(self):
        r = self.receipt()
        events = r['payload']['events']
        i = next(n for n, e in enumerate(events) if e['kind'] == 'grid_pause')
        events.insert(i + 1, {'time': events[i]['time'], 'kind': 'result', 'details': '{}'})
        self.assertFalse(verify_receipt(self.rehash(r)))


class EndToEndTests(unittest.TestCase):
    def test_verified_delivery_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = delivery.deliver(Path(tmp) / 'run', nonce='test-secret')
            cert, receipt, report = result['certificate'], result['receipt'], result['audit']
            self.assertTrue(result['verified'])
            self.assertEqual(cert['verdict'], 'VERIFIED')
            self.assertEqual(result['state_during_peak'], 'running')
            self.assertEqual(cert['grid'], {'pauses': 1, 'resumes': 1, 'work_during_pause': 0, 'items_repeated_after_resume': 0})
            self.assertEqual((report['sample_size'], report['mismatches']), (20, 0))
            self.assertTrue(all(c['proof_valid'] and c['input_hash_valid'] for c in report['checked']))
            self.assertTrue(cert['delivery']['deadline_met'])
            plan24, plan10 = cert['production_plan']
            self.assertTrue(plan24['feasible'])
            self.assertFalse(plan10['feasible'])
            self.assertTrue(json.loads((Path(tmp) / 'run' / 'certificate.json').read_text())['sha256'] == cert['sha256'])
            forged = dict(cert, verdict='VERIFIED', grid=dict(cert['grid'], pauses=0))
            self.assertFalse(delivery.verify_certificate(forged, receipt, report))

    def test_wrong_secret_or_bad_reference_fails_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = delivery.deliver(Path(tmp) / 'run', nonce='right')
            texts = {r['id']: r['text'] for r in delivery.assets()[2]}
            receipt = result['receipt']
            self.assertFalse(delivery.audit_receipt(receipt, 'wrong', texts, lambda t: 'card_arrival')['accepted'])
            lying_reference = delivery.audit_receipt(receipt, 'right', texts, lambda t: 'card_arrival')
            self.assertFalse(lying_reference['accepted'])
            self.assertGreater(lying_reference['mismatches'], 0)


class LLMEngineGridTests(unittest.TestCase):
    def test_llm_engine_honours_operator_signal(self):
        from steppe.llm import LLMEngine, assets
        lock, rows, calrows, model = assets()

        class Adapter:
            def predict(self, text):
                return {'label': 'card_arrival', 'raw': '1', 'seconds': 0.001, 'input_tokens': 1, 'output_tokens': 1}
        cal = {'model_hash': digest(model), 'config': model['config'], 'items_per_second': 100.0, 'startup_seconds': 0.1, 'accuracy': 1.0,
               'raw': [{'label': 'card_arrival'}]}
        c = {'id': 'llm-grid', 'version': 1, 'workload': 'text-classification', 'dataset_hash': digest(rows), 'model_hash': digest(model),
             'config': model['config'], 'output_format': 'json-label-v1', 'min_accuracy': 0.0, 'completion_fraction': 0.95, 'budget_usd': 0,
             'deadline_epoch': time.time() + 600, 'providers': ['local'], 'jurisdictions': ['local-device-unattested'], 'hardware': ['apple-metal'],
             'software': ['mlx'], 'sensitivity': 'public', 'retry_limit': 0, 'exceptions': [], 'pricing': 'test',
             'grid': {'peak_windows': [], 'resume_seconds': 60}}
        provider = {'id': 'local', 'jurisdiction': 'local-device-unattested', 'hardware': 'apple-metal', 'software': 'mlx', 'authorized': True,
                    'verified': True, 'price_usd_hour': 0, 'interface': 'in-process'}
        with tempfile.TemporaryDirectory() as tmp:
            e = LLMEngine(Path(tmp) / 'db', Adapter())
            run = e.submit(c, rows, model, provider, cal)
            e.approve(run)
            e.execute(run, grid_signal=delivery.OperatorSignal(5))
            self.assertEqual(e.get(run)['state'], 'running')
            e.execute(run, grid_signal=lambda: True)
            receipt = e.receipt(run)
            e.db.close()
        self.assertTrue(verify_receipt(receipt))
        self.assertEqual(receipt['payload']['grid']['pauses'], 1)
        self.assertEqual(len(receipt['payload']['inference_metrics']), len(rows))



class FakeAdapter:
    """Deterministic stand-in for MLXAdapter.predict; no model is loaded. Labels come from a text lookup."""
    def __init__(self, wrong=False):
        from steppe.llm import LABELS, assets
        lock, rows, calrows, model = assets()
        self.labels, self.truth, self.wrong = LABELS, {r['text']: r['label'] for r in rows + calrows}, wrong

    def predict(self, text):
        label = self.truth[text]
        if self.wrong:
            label = self.labels[(self.labels.index(label) + 1) % len(self.labels)]
        return {'label': label, 'raw': str(self.labels.index(label) + 1), 'seconds': 0.001, 'input_tokens': 10, 'output_tokens': 1,
                'peak_rss_bytes': 0, 'mlx_peak_bytes': 0}


class LLMDeliveryTests(unittest.TestCase):
    def test_llm_delivery_verified_with_pause_and_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = delivery.deliver(Path(tmp) / 'run', nonce='llm-secret', llm=True, adapter=FakeAdapter())
            cert, receipt, report = result['certificate'], result['receipt'], result['audit']
            self.assertTrue(result['verified'])
            self.assertEqual(cert['verdict'], 'VERIFIED')
            self.assertEqual(result['state_during_peak'], 'running')
            self.assertEqual(cert['grid'], {'pauses': 1, 'resumes': 1, 'work_during_pause': 0, 'items_repeated_after_resume': 0})
            self.assertEqual(cert['subject']['hardware'], 'apple-metal')
            self.assertEqual(receipt['payload']['contract']['software'], ['mlx'])
            self.assertIn('audit', receipt['payload']['contract'])
            self.assertEqual(len(receipt['payload']['inference_metrics']), receipt['payload']['attempts'])
            self.assertEqual((report['sample_size'], report['mismatches']), (20, 0))
            terms = receipt['payload']['contract']['audit']
            self.assertEqual((terms['max_mismatches'], terms['allowance']['differences_allowed']), (2, 2))  # borrowed honest rate
            self.assertIn('borrowed', terms['allowance']['honest_rate_source'])
            self.assertEqual(report['reference'], delivery.LLM_REFERENCE)
            self.assertFalse(any('Naive Bayes' in l for l in cert['limitations']))
            self.assertTrue(any('MLX 4-bit' in l for l in cert['limitations']))
            self.assertTrue(delivery.verify_certificate(cert, receipt, report))

    def test_llm_disagreeing_reference_is_not_verified(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = delivery.deliver(Path(tmp) / 'run', nonce='llm-secret', llm=True, adapter=FakeAdapter(), reference=FakeAdapter(wrong=True))
            self.assertEqual(result['certificate']['verdict'], 'NOT VERIFIED')
            self.assertFalse(result['audit']['accepted'])
            self.assertEqual(result['audit']['mismatches'], 20)
            self.assertTrue(result['verified'])  # the certificate honestly records the failed audit

    def test_default_path_does_not_import_mlx(self):
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            delivery.deliver(Path(tmp) / 'run', nonce='x')
        self.assertNotIn('mlx', sys.modules)


if __name__ == '__main__':
    unittest.main()
