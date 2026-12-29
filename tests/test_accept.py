"""steppe accept: every verdict path, with planted (synthetic) faults and recorded November GPU outputs.

The fake probe stands in for the machine. These tests show how accept decides, not how often real machines fail.
"""
import copy
import itertools
import json
import unittest
from pathlib import Path

from steppe import accept

ROOT = Path(__file__).resolve().parents[1]
REF = json.loads(accept.REFERENCE.read_text())
GOOD = [{'id': r['id'], 'raw': r['raw'], 'label': r['label']} for r in REF['records']]
HEALTHY = {'compute_available': True, 'matmul_finite': True, 'matmul_matches_cpu': True, 'model_hashes_ok': True,
           'device': 'cuda', 'device_name': 'NVIDIA RTX 2000 Ada Generation', 'memory_gb': 15.6, 'sm_count': 22,
           'compute_capability': '8.9', 'driver_version': '595.112.07', 'cuda_version': '12.8', 'torch_version': '2.8.0+cu128',
           'power_limit_w': 70.0, 'power_default_limit_w': 70.0}
ADVERTISED = 'RTX 2000 Ada 16GB'


def wrong(records, n, raw='2'):
    out = copy.deepcopy(records)
    for r in out[:n]:
        r['raw'], r['label'] = raw, None if raw not in '1234' else REF_LABELS[int(raw) - 1]
    for r in out[:n]:
        if r['label'] == REF_BY_ID[r['id']]:
            r['raw'], r['label'] = '!!!!', None
    return out


REF_LABELS = json.loads((ROOT / 'data/shared-model-lock.json').read_text())['labels']
REF_BY_ID = {r['id']: r['label'] for r in REF['records']}


class FakeProbe:
    def __init__(self, facts=None, answers=None, rps=45.0, buyer=None):
        self._facts = dict(HEALTHY if facts is None else facts)
        self._answers = answers or (lambda runtime, attempt: GOOD)
        self.rps, self.buyer, self.calls = rps, buyer, []

    def facts(self):
        return dict(self._facts)

    def answers(self, runtime, attempt):
        self.calls.append((runtime, attempt))
        return copy.deepcopy(self._answers(runtime, attempt)), self.rps

    def buyer_answers(self, prompts):
        return self.buyer(prompts)


def go(probe, **kw):
    kw.setdefault('advertised', ADVERTISED)
    return accept.run(probe, **kw)


class Verdicts(unittest.TestCase):
    def test_healthy_machine_is_kept(self):
        receipt = go(FakeProbe())
        self.assertEqual(receipt['verdict'], accept.KEEP)
        self.assertTrue(all(c['status'] == accept.PASS for c in receipt['checks'].values()))
        self.assertTrue(receipt['sentence'].startswith('Keep it'))

    def test_no_gpu_cannot_be_kept(self):
        receipt = go(FakeProbe(facts={'compute_available': False, 'compute_error': 'No GPU could be used.'}))
        self.assertEqual(receipt['verdict'], accept.CANT_TELL)
        self.assertEqual(receipt['checks']['answers']['status'], accept.CANT)

    def test_mislabelled_gpu_is_returned(self):
        receipt = go(FakeProbe(facts=dict(HEALTHY, device_name='NVIDIA GeForce RTX 3060')))
        self.assertEqual(receipt['verdict'], accept.RETURN)
        self.assertIn('advertised as RTX 2000 Ada 16GB but reports NVIDIA GeForce RTX 3060', receipt['sentence'])

    def test_less_memory_than_advertised_is_returned(self):
        receipt = go(FakeProbe(facts=dict(HEALTHY, memory_gb=7.8)))
        self.assertEqual(receipt['verdict'], accept.RETURN)
        self.assertIn('16 GB', receipt['sentence'])

    def test_name_match_is_by_whole_words(self):
        self.assertEqual(accept.check_hardware(dict(HEALTHY, device_name='NVIDIA GeForce RTX 4090 D'), 'RTX 4090')['status'], accept.PASS)
        self.assertEqual(accept.check_hardware(dict(HEALTHY, device_name='NVIDIA GeForce RTX 4080'), 'RTX 4090')['status'], accept.FAIL)
        self.assertEqual(accept.check_hardware(dict(HEALTHY, device_name='NVIDIA H100 PCIe'), 'H100 SXM')['status'], accept.FAIL)

    def test_slow_machine_is_returned(self):
        receipt = go(FakeProbe(rps=15.0))
        self.assertEqual(receipt['verdict'], accept.RETURN)
        self.assertIn('under half the expected 45.34', receipt['sentence'])

    def test_lowered_power_limit_is_returned(self):
        receipt = go(FakeProbe(facts=dict(HEALTHY, power_limit_w=40.0)))
        self.assertEqual(receipt['verdict'], accept.RETURN)
        self.assertIn('power limit', receipt['sentence'])

    def test_repeatable_wrong_answers_are_returned(self):
        probe = FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 7))
        receipt = go(probe)
        self.assertEqual(receipt['verdict'], accept.RETURN)
        self.assertIn('7 of 100 answers differ', receipt['sentence'])
        self.assertEqual(probe.calls, [('safe', 0), ('safe', 2)])

    def test_intermittent_wrong_answers_are_returned(self):
        receipt = go(FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 3) if attempt == 0 else GOOD))
        self.assertEqual(receipt['verdict'], accept.RETURN)
        self.assertIn('intermittent', receipt['sentence'])

    def test_fp16_setting_is_not_blamed_on_the_machine(self):
        """The November incident: FP16 eager attention gave '!!!!' on a healthy GPU."""
        probe = FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 100, '!!!!') if runtime == 'fp16-eager' else GOOD)
        receipt = go(probe, runtime='fp16-eager')
        self.assertEqual(receipt['verdict'], accept.KEEP)
        self.assertEqual(receipt['checks']['answers']['software_setting'], 'fp16-eager')
        self.assertIn('software setting, not this machine', receipt['checks']['answers']['reason'])
        self.assertIn('Your fp16-eager setting gave wrong answers here', receipt['sentence'])
        self.assertEqual(probe.calls, [('fp16-eager', 0), ('safe', 1)])

    def test_wrong_under_both_settings_is_still_returned(self):
        receipt = go(FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 100, '!!!!')), runtime='fp16-eager')
        self.assertEqual(receipt['verdict'], accept.RETURN)

    def test_a_wrong_or_non_finite_matrix_multiply_is_returned(self):
        for fact in ('matmul_finite', 'matmul_matches_cpu'):
            receipt = go(FakeProbe(facts=dict(HEALTHY, **{fact: False})))
            self.assertEqual(receipt['verdict'], accept.RETURN, fact)
            self.assertEqual(receipt['checks']['works']['cause'], 'machine', fact)

    def test_model_hash_mismatch_is_software_and_cannot_tell(self):
        receipt = go(FakeProbe(facts=dict(HEALTHY, model_hashes_ok=False)))
        self.assertEqual(receipt['verdict'], accept.CANT_TELL)
        self.assertEqual(receipt['checks']['works']['cause'], 'software')

    def test_missing_inputs_cannot_tell(self):
        self.assertEqual(go(FakeProbe(), advertised=None)['verdict'], accept.CANT_TELL)
        unknown = dict(HEALTHY, device_name='NVIDIA L4', memory_gb=22.5)
        self.assertEqual(go(FakeProbe(facts=unknown), advertised='L4 24GB')['verdict'], accept.CANT_TELL)
        self.assertEqual(go(FakeProbe(facts=unknown), advertised='L4 24GB', expected_rps=40)['verdict'], accept.KEEP)
        self.assertEqual(go(FakeProbe(facts=dict(HEALTHY, matmul_finite=None)))['verdict'], accept.CANT_TELL)

    def test_never_keep_unless_every_check_ran_and_passed(self):
        fields = ['matmul_finite', 'matmul_matches_cpu', 'model_hashes_ok']
        for values in itertools.product([True, False, None], repeat=3):
            for advertised, rps in ((ADVERTISED, 45.0), (None, 45.0), (ADVERTISED, 10.0), (ADVERTISED, None)):
                facts = dict(HEALTHY, **dict(zip(fields, values)))
                receipt = go(FakeProbe(facts=facts, rps=rps), advertised=advertised)
                if receipt['verdict'] == accept.KEEP:
                    self.assertTrue(all(c['status'] == accept.PASS for c in receipt['checks'].values()))
                    self.assertEqual(values, (True, True, True))


class Receipts(unittest.TestCase):
    def test_receipt_verifies_and_detects_tampering(self):
        receipt = go(FakeProbe())
        self.assertTrue(accept.verify_receipt(receipt)['ok'])
        changed = dict(receipt, verdict=accept.RETURN)
        self.assertFalse(accept.verify_receipt(changed)['ok'])
        answers = copy.deepcopy(receipt)
        answers['answers'][0]['label'] = 'lost_or_stolen_card'
        self.assertIn('answers do not match their Merkle root', accept.verify_receipt(answers)['problems'])

    def test_a_resealed_false_pass_is_caught_against_the_public_reference(self):
        receipt = go(FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 5)))
        forged = copy.deepcopy(receipt)
        forged['checks']['answers'] = accept.result(accept.PASS, 'forged')
        forged['verdict'] = accept.KEEP
        body = {k: v for k, v in forged.items() if k != 'seal'}
        forged['seal'] = accept.seal(body)
        self.assertIn('the receipt says the answers passed but they differ from the reference', accept.verify_receipt(forged)['problems'])

    def test_a_cpu_run_says_so_in_its_receipt(self):
        cpu = dict(HEALTHY, device='cpu', device_name='CPU Intel(R) Xeon(R) Processor @ 2.10GHz', memory_gb=None, sm_count=None,
                   compute_capability=None, driver_version=None, cuda_version=None, power_limit_w=None, power_default_limit_w=None)
        receipt = go(FakeProbe(facts=cpu, rps=1.0), advertised='Intel Xeon')
        self.assertEqual(receipt['device_note'], 'Run on a CPU, not a GPU. Its speed is not a GPU benchmark.')
        self.assertTrue(accept.verify_receipt(receipt)['ok'])
        self.assertNotIn('device_note', go(FakeProbe()))

    def test_receipt_refuses_addresses_and_device_uuids(self):
        for name in ('NVIDIA L4 10.0.0.12', 'GPU-1a2b3c4d-0000', '/home/someone/model'):
            with self.assertRaises(ValueError):
                go(FakeProbe(facts=dict(HEALTHY, device_name=name)))

    def test_receipt_holds_no_identifiers(self):
        text = json.dumps(go(FakeProbe()))
        for word in ('hostname', 'uuid', 'serial', 'pci', 'ip_address', 'user'):
            self.assertNotIn(word, text.lower())

    def test_planted_faults_are_labelled_synthetic(self):
        receipt = go(FakeProbe(), plant='slow')
        self.assertIn('synthetic', receipt['label'])
        self.assertNotIn('label', go(FakeProbe()))


class BuyerPrompts(unittest.TestCase):
    PROMPTS = ['Summarize: the invoice is late.', 'Translate to French: good morning']
    REFERENCE = ['The invoice is late.', 'Bonjour']

    def test_prompts_and_answers_stay_on_the_machine(self):
        probe = FakeProbe(buyer=lambda prompts: list(self.REFERENCE))
        receipt = go(probe, buyer={'prompts': self.PROMPTS, 'reference': self.REFERENCE})
        text = json.dumps(receipt)
        for secret in self.PROMPTS + self.REFERENCE:
            self.assertNotIn(secret, text)
        self.assertEqual(receipt['buyer_prompts']['matching'], 2)
        self.assertEqual(receipt['verdict'], accept.KEEP)

    def test_a_different_answer_to_your_own_prompt_is_cant_tell_not_return(self):
        probe = FakeProbe(buyer=lambda prompts: ['The invoice is late.', 'Bonsoir'])
        receipt = go(probe, buyer={'prompts': self.PROMPTS, 'reference': self.REFERENCE})
        self.assertEqual(receipt['verdict'], accept.CANT_TELL)
        self.assertIn('1 of 2 of your own prompts', receipt['sentence'])


class ReplayedNovemberRun(unittest.TestCase):
    """Replayed: the recorded November GPU outputs, FP16 eager (the incident) and the safe runtime."""

    def test_incident_reads_as_a_software_setting(self):
        base = ROOT / 'evidence/milestone3/nvidia-reference/raw'
        incident = json.loads((base / 'reference/run-0.json').read_text())['payload']['output']['results']
        safe = json.loads((base / 'reference-stable-eager/run-1.json').read_text())['payload']['output']['results']
        pick = lambda rows: [{'id': r['id'], 'raw': r['raw'], 'label': r['label']} for r in rows]
        facts = dict(HEALTHY, matmul_finite=None, matmul_matches_cpu=None, power_limit_w=None, power_default_limit_w=None)
        probe = FakeProbe(facts=facts, answers=lambda runtime, attempt: pick(incident if runtime == 'fp16-eager' else safe))
        receipt = go(probe, runtime='fp16-eager')
        answers = receipt['checks']['answers']
        self.assertEqual(answers['status'], accept.PASS)
        self.assertEqual(answers['software_setting'], 'fp16-eager')
        self.assertIn('100 of 100 answers were wrong (100 invalid)', answers['reason'])
        self.assertEqual(receipt['verdict'], accept.CANT_TELL)  # the matmul check was not recorded in November
        self.assertIn('did not run', receipt['sentence'])


class RecordedReplay(unittest.TestCase):
    def test_saved_replay_matches_the_script(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location('replay', ROOT / 'scripts/accept_replay_november.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        saved = json.loads((ROOT / 'evidence/accept/replayed-november-fp16.json').read_text())
        self.assertEqual(saved, module.build())
        self.assertTrue(accept.verify_receipt(saved)['ok'])
        self.assertEqual(saved['verdict'], accept.CANT_TELL)
        self.assertEqual(saved['checks']['answers']['software_setting'], 'fp16-eager')

    def test_sentences_read_as_one_sentence(self):
        receipt = go(FakeProbe(facts=dict(HEALTHY, device_name='NVIDIA GeForce RTX 3060')))
        self.assertTrue(receipt['sentence'].startswith('Return it: it was advertised'))
        receipt = go(FakeProbe(facts={'compute_available': False, 'compute_error': 'PyTorch sees no usable NVIDIA GPU.'}))
        self.assertTrue(receipt['sentence'].startswith("Can't tell: PyTorch sees"))


if __name__ == '__main__':
    unittest.main()
