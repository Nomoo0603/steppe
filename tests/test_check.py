import json
import threading
import unittest
from argparse import Namespace
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from steppe import check

ROOT = Path(__file__).resolve().parents[1]
NV = ROOT / 'evidence/milestone3/nvidia-reference/raw'
REFERENCE = check.load_outputs(ROOT / check.DEFAULT_REFERENCE)


class ParseTests(unittest.TestCase):
    def test_labels(self):
        labels = ['a', 'b', 'c', 'd']
        self.assertEqual(check.parse_label('2', labels), 'b')
        self.assertEqual(check.parse_label(' 4\n', labels), 'd')
        self.assertEqual(check.parse_label('Answer: 3.', labels), 'c')
        for raw in ('', '!!!!', '0', '5', None):
            self.assertIsNone(check.parse_label(raw, labels))

    def test_77_label_workload(self):
        task = check.workload('banking77-77')
        self.assertEqual(len(task['labels']), 77)
        self.assertEqual(len(task['rows']), 3080)
        self.assertEqual(check.parse_label('77', task['labels']), task['labels'][76])
        self.assertIn('77 = ', task['prompt'])


class ReplayTests(unittest.TestCase):
    """The saved NVIDIA runs: the accepted one agrees, the silent FP16 failure is rejected."""

    def run_replay(self, path):
        task = check.workload('banking77-4')
        return check.run_check(check.ReplayProvider(path), task, REFERENCE, provider_name='replay', model='qwen', nonce='fixed')

    def test_accepted_run_agrees(self):
        report = self.run_replay(NV / 'reference-stable-eager/run-1.json')
        self.assertEqual(report['agreement'], 1.0)
        self.assertTrue(report['audit']['accepted'])
        self.assertAlmostEqual(report['accuracy'], 0.91)
        self.assertLess(report['disagreement_upper_bound_95'], 0.031)

    def test_silent_fp16_failure_is_rejected(self):
        report = self.run_replay(NV / 'reference/run-0.json')
        self.assertEqual(report['agreement'], 0.0)
        self.assertEqual(report['valid_fraction'], 0.0)
        self.assertFalse(report['audit']['accepted'])
        self.assertEqual(len(report['audit']['mismatches']), 20)

    def test_commitment_binds_every_answer(self):
        a = self.run_replay(NV / 'reference-stable-eager/run-1.json')
        b = self.run_replay(NV / 'reference/run-0.json')
        self.assertNotEqual(a['commitment']['root'], b['commitment']['root'])
        self.assertEqual(a['audit']['root'], a['commitment']['root'])


class FakeProvider(BaseHTTPRequestHandler):
    """Local OpenAI-compatible endpoint that answers from the reference, wrong on one item."""
    seen = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        FakeProvider.seen.append({'body': body, 'auth': self.headers.get('Authorization')})
        task = check.workload('banking77-4')
        text = body['messages'][-1]['content'][len(task['prompt']):]
        row = next(r for r in task['rows'] if r['text'] == text)
        label = REFERENCE[row['id']]
        answer = str(task['labels'].index(label) + 1) if label in task['labels'] else '!'
        if row['id'] == 'test-0':
            answer = '4' if answer != '4' else '3'
        choice = {'message': {'content': answer}, 'finish_reason': 'stop'}
        if body.get('logprobs'):
            choice['logprobs'] = {'content': [{'token': answer, 'logprob': -0.01,
                                               'top_logprobs': [{'token': answer, 'logprob': -0.01}, {'token': '9', 'logprob': -5.0}]}]}
        data = json.dumps({'model': body['model'], 'choices': [choice],
                           'usage': {'prompt_tokens': 100 + len(text) // 4, 'completion_tokens': 2}}).encode()
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class ChatProviderTests(unittest.TestCase):
    def setUp(self):
        FakeProvider.seen = []
        self.server = HTTPServer(('127.0.0.1', 0), FakeProvider)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.base = 'http://127.0.0.1:%d/v1' % self.server.server_port

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def test_detects_one_wrong_answer(self):
        task = check.workload('banking77-4')
        provider = check.ChatProvider(self.base, 'test-model', 'secret-key', timeout=5)
        report = check.run_check(provider, task, REFERENCE, provider_name='fake', model='test-model', limit=10, sample_size=10, nonce='n')
        self.assertEqual(report['requests'], 10)
        self.assertEqual(report['agreement'], 0.9)
        self.assertEqual([d['id'] for d in report['disagreements']], ['test-0'])
        self.assertFalse(report['audit']['accepted'])
        self.assertEqual(report['served_models'], ['test-model'])
        first = FakeProvider.seen[0]
        self.assertEqual(first['body']['temperature'], 0)
        self.assertEqual(first['body']['model'], 'test-model')
        self.assertEqual(first['auth'], 'Bearer secret-key')
        self.assertNotIn('secret-key', json.dumps(report))

    def test_the_honest_allowance_is_chosen_and_both_errors_are_reported(self):
        task = check.workload('banking77-4')
        provider = check.ChatProvider(self.base, 'test-model', 'k', timeout=5)
        report = check.run_check(provider, task, REFERENCE, provider_name='fake', model='test-model', limit=10, sample_size=10, nonce='n',
                                 max_mismatches='honest')
        allowance = report['allowance']
        self.assertEqual(allowance['differences_allowed'], 1)  # 10 sampled at a borrowed 0.92%: one may differ
        self.assertIn('borrowed', allowance['honest_rate_source'])
        self.assertLessEqual(allowance['honest_rejected'], 0.01)
        self.assertTrue(report['audit']['accepted'])  # the one wrong answer is within the allowance
        self.assertIn('honest rejected', check.summary(report))

    def test_study_controls_are_sent_and_recorded(self):
        task = check.workload('banking77-4')
        provider = check.ChatProvider(self.base, 'test-model', 'k', timeout=5, system='You are a classifier.', logprobs=2, route='SomeHost')
        report = check.run_check(provider, task, REFERENCE, provider_name='fake', model='test-model', limit=3, sample_size=3, nonce='n')
        body = FakeProvider.seen[0]['body']
        self.assertEqual(body['messages'][0], {'role': 'system', 'content': 'You are a classifier.'})
        self.assertEqual((body['temperature'], body['top_p']), (0, 1))
        self.assertEqual((body['logprobs'], body['top_logprobs']), (True, 2))
        self.assertEqual(body['provider'], {'order': ['SomeHost'], 'allow_fallbacks': False})
        record = report['records'][0]
        self.assertEqual(record['finish_reason'], 'stop')
        self.assertIsNotNone(record['prompt_tokens'])
        self.assertEqual(record['top_logprobs'][1], ['9', -5.0])
        self.assertEqual(report['finish_reasons'], {'stop': 3})
        self.assertEqual(report['system_message'], 'You are a classifier.')

    def test_defaults_send_no_system_message_or_routing(self):
        task = check.workload('banking77-4')
        check.run_check(check.ChatProvider(self.base, 'm', 'k', timeout=5), task, REFERENCE, provider_name='fake', model='m', limit=1, sample_size=1, nonce='n')
        body = FakeProvider.seen[0]['body']
        self.assertEqual([m['role'] for m in body['messages']], ['user'])
        self.assertNotIn('provider', body)
        self.assertNotIn('logprobs', body)

    def test_cli_writes_report_and_leaderboard(self):
        with TemporaryDirectory() as out:
            args = Namespace(provider='custom', model='test-model', base_url=self.base, api_key_env='STEPPE_TEST_UNSET_KEY',
                             replay=None, reference=check.DEFAULT_REFERENCE, workload='banking77-4', limit=5, sample=5,
                             out=out, label='local-fake', yes=True)
            report = check.main(args)
            files = list(Path(out).glob('*.json'))
            self.assertEqual(len(files), 1)
            self.assertEqual(json.loads(files[0].read_text())['report_sha256'], report['report_sha256'])
            table = check.leaderboard(files)
            self.assertIn('| local-fake | test-model | 5 | 80.0% |', table)


class SafetyTests(unittest.TestCase):
    def args(self, **kw):
        base = dict(provider='openrouter', model='m', base_url=None, api_key_env='STEPPE_TEST_UNSET_KEY', replay=None,
                    reference=check.DEFAULT_REFERENCE, workload='banking77-4', limit=None, sample=20, out='unused', label=None, yes=False)
        base.update(kw)
        return Namespace(**base)

    def test_refuses_without_yes(self):
        with self.assertRaises(SystemExit) as caught:
            check.main(self.args())
        self.assertIn('--yes', str(caught.exception))

    def test_refuses_without_key(self):
        with self.assertRaises(SystemExit) as caught:
            check.main(self.args(yes=True))
        self.assertIn('STEPPE_TEST_UNSET_KEY', str(caught.exception))

    def test_refuses_plain_http_to_remote_host(self):
        with self.assertRaises(SystemExit):
            check.main(self.args(provider='custom', base_url='http://example.com/v1', yes=True))


if __name__ == '__main__':
    unittest.main()
