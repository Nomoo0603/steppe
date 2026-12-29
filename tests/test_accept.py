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

    def test_the_exact_variant_must_match(self):
        cases = [  # (what the machine reports, what was advertised, expected)
            ('NVIDIA GeForce RTX 4090', 'RTX 4090', accept.PASS),
            ('NVIDIA GeForce RTX 4090', 'RTX4090 24GB', accept.PASS),
            ('NVIDIA GeForce RTX 4090 Laptop GPU', 'RTX 4090', accept.FAIL),
            ('NVIDIA GeForce RTX 4090 D', 'RTX 4090', accept.FAIL),
            ('NVIDIA GeForce RTX 4070 Ti', 'RTX 4070', accept.FAIL),
            ('NVIDIA GeForce RTX 4070 Ti', 'RTX 4070 Ti', accept.PASS),
            ('NVIDIA GeForce RTX 4080', 'RTX 4090', accept.FAIL),
            ('NVIDIA RTX 2000 Ada Generation', 'RTX 2000 Ada', accept.PASS),
            ('NVIDIA L40S', 'L40', accept.FAIL),
            ('NVIDIA H100 80GB HBM3', 'H100 80GB', accept.PASS),
            ('NVIDIA H100 80GB HBM3', 'H100 SXM 80GB', accept.PASS),
            ('NVIDIA H100 PCIe', 'H100 SXM', accept.FAIL),
            ('NVIDIA H100 80GB HBM3', 'H100 PCIe', accept.FAIL),
            ('NVIDIA A100-SXM4-80GB', 'A100 80GB', accept.PASS),
            ('NVIDIA A100 80GB PCIe', 'A100 PCIe 80GB', accept.PASS),
        ]
        for seen, advertised, expected in cases:
            got = accept.check_hardware(dict(HEALTHY, device_name=seen, memory_gb=None), advertised)['status']
            self.assertEqual(got, expected, '%s advertised as %s' % (seen, advertised))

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
        # over the allowance of 4 on the first run, clean on the repeat (3 wrong once is now within the allowance)
        receipt = go(FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 8) if attempt == 0 else GOOD))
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
        receipt = go(FakeProbe(facts=unknown), advertised='L4 24GB')  # no measured speed for an L4: kept, speed not judged
        self.assertEqual((receipt['verdict'], receipt['checks']['speed']['status']), (accept.KEEP, accept.NOT_JUDGED))
        self.assertEqual(go(FakeProbe(facts=unknown), advertised='L4 24GB', expected_rps=40)['verdict'], accept.KEEP)
        self.assertEqual(go(FakeProbe(facts=dict(HEALTHY, matmul_finite=None)))['verdict'], accept.CANT_TELL)

    def test_never_keep_unless_every_check_ran_and_passed(self):
        fields = ['matmul_finite', 'matmul_matches_cpu', 'model_hashes_ok']
        for values in itertools.product([True, False, None], repeat=3):
            for advertised, rps in ((ADVERTISED, 45.0), (None, 45.0), (ADVERTISED, 10.0), (ADVERTISED, None)):
                facts = dict(HEALTHY, **dict(zip(fields, values)))
                receipt = go(FakeProbe(facts=facts, rps=rps), advertised=advertised)
                if receipt['verdict'] == accept.KEEP:
                    checks = receipt['checks']
                    self.assertTrue(all(checks[c]['status'] == accept.PASS for c in ('works', 'hardware', 'answers')))
                    self.assertIn(checks['speed']['status'], (accept.PASS, accept.NOT_JUDGED))
                    self.assertEqual(values, (True, True, True))


UNKNOWN_SPEED = {'RTX 4090 24GB': ('NVIDIA GeForce RTX 4090', 23.99), 'H100 80GB': ('NVIDIA H100 80GB HBM3', 79.6),
                 'B300 288GB': ('NVIDIA B300', 268.2)}


class ReviewFixes(unittest.TestCase):
    """Faults a review reproduced in the first version of accept."""

    def test_a_healthy_gpu_with_no_measured_speed_is_kept_and_says_speed_was_not_judged(self):
        for advertised, (name, memory) in UNKNOWN_SPEED.items():
            facts = dict(HEALTHY, device_name=name, memory_gb=memory, power_limit_w=450.0, power_default_limit_w=450.0)
            receipt = go(FakeProbe(facts=facts, rps=300.0), advertised=advertised)
            self.assertEqual(receipt['verdict'], accept.KEEP, name)
            self.assertEqual(receipt['checks']['speed']['status'], accept.NOT_JUDGED, name)
            self.assertIn('speed was not judged', receipt['sentence'].lower(), name)

    def test_speed_not_judged_does_not_hide_a_lowered_power_limit_or_a_check_that_did_not_run(self):
        name, memory = UNKNOWN_SPEED['RTX 4090 24GB']
        facts = dict(HEALTHY, device_name=name, memory_gb=memory, power_limit_w=300.0, power_default_limit_w=450.0)
        self.assertEqual(go(FakeProbe(facts=facts, rps=300.0), advertised='RTX 4090 24GB')['verdict'], accept.RETURN)
        facts = dict(facts, power_limit_w=450.0)
        self.assertEqual(go(FakeProbe(facts=facts, rps=300.0), advertised=None)['verdict'], accept.CANT_TELL)
        self.assertEqual(go(FakeProbe(facts=dict(facts, model_hashes_ok=False), rps=300.0), advertised='RTX 4090 24GB')['verdict'],
                         accept.CANT_TELL)

    def test_a_verdict_edited_and_resealed_is_caught(self):
        receipt = go(FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 100)))
        self.assertEqual(receipt['verdict'], accept.RETURN)
        forged = copy.deepcopy(receipt)
        forged['verdict'], forged['sentence'] = accept.KEEP, 'Keep it.'
        forged['seal'] = accept.seal({k: v for k, v in forged.items() if k != 'seal'})
        report = accept.verify_receipt(forged)
        self.assertFalse(report['ok'])
        self.assertIn('the verdict does not follow from the recorded checks', report['problems'])

    def test_a_hardware_or_speed_check_edited_and_resealed_is_caught(self):
        receipt = go(FakeProbe(facts=dict(HEALTHY, device_name='NVIDIA GeForce RTX 3060')))
        forged = copy.deepcopy(receipt)
        forged['checks']['hardware'] = accept.result(accept.PASS, 'forged')
        forged['verdict'], forged['sentence'] = accept.decide(forged['checks'])
        forged['seal'] = accept.seal({k: v for k, v in forged.items() if k != 'seal'})
        self.assertIn('the hardware check does not follow from the recorded device and listing', accept.verify_receipt(forged)['problems'])
        receipt = go(FakeProbe(rps=15.0))
        forged = copy.deepcopy(receipt)
        forged['checks']['speed'] = accept.result(accept.PASS, 'forged')
        forged['verdict'], forged['sentence'] = accept.decide(forged['checks'])
        forged['seal'] = accept.seal({k: v for k, v in forged.items() if k != 'seal'})
        self.assertIn('the speed check does not follow from the recorded speed', accept.verify_receipt(forged)['problems'])

    def test_a_cpu_receipt_relabelled_as_a_gpu_is_caught_or_shown_as_only_claimed(self):
        cpu = dict(HEALTHY, device='cpu', device_name='CPU Intel(R) Xeon(R) Processor @ 2.10GHz', memory_gb=None, sm_count=None,
                   compute_capability=None, driver_version=None, cuda_version=None, power_limit_w=None, power_default_limit_w=None)
        receipt = go(FakeProbe(facts=cpu, rps=1.0), advertised='Intel Xeon')
        forged = copy.deepcopy(receipt)
        forged['hardware'].update(device='cuda', device_name='NVIDIA B300', memory_gb=268.2)
        forged.pop('device_note')
        forged['seal'] = accept.seal({k: v for k, v in forged.items() if k != 'seal'})
        self.assertFalse(accept.verify_receipt(forged)['ok'])  # its recorded speed and listing no longer fit
        report = accept.verify_receipt(receipt)
        self.assertTrue(report['ok'])
        claimed = ' '.join(report['claimed']).lower()
        for words in ('device name', 'produced on this machine', 'speed'):
            self.assertIn(words, claimed)
        rechecked = ' '.join(report['rechecked']).lower()
        for words in ('seal', 'merkle root', 'reference', 'verdict'):
            self.assertIn(words, rechecked)

    def test_verify_never_prints_a_bare_verified(self):
        import contextlib
        import io
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipt.json'
            path.write_text(json.dumps(go(FakeProbe())))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = accept.verify_main(str(path))
        text = out.getvalue()
        self.assertEqual(code, 0)
        self.assertNotIn('verified', text.lower())
        self.assertIn('Only claimed', text)
        self.assertIn('Re-checked', text)

    def test_blaming_a_software_setting_is_rechecked_from_the_safe_rerun(self):
        probe = FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 100, '!!!!') if runtime == 'fp16-eager' else GOOD)
        receipt = go(probe, runtime='fp16-eager')
        self.assertEqual(len(receipt['safe_answers']), 100)
        self.assertTrue(accept.verify_receipt(receipt)['ok'])
        bad = go(FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 100, '!!!!')), runtime='fp16-eager')
        self.assertEqual(bad['verdict'], accept.RETURN)
        forged = copy.deepcopy(bad)
        forged['checks']['answers'] = accept.result(accept.PASS, 'forged', None, software_setting='fp16-eager')
        forged['verdict'], forged['sentence'] = accept.decide(forged['checks'])
        forged['seal'] = accept.seal({k: v for k, v in forged.items() if k != 'seal'})
        self.assertIn('the safe-runtime rerun does not support blaming the setting', accept.verify_receipt(forged)['problems'])

    def test_a_partial_run_is_never_kept(self):
        receipt = go(FakeProbe(answers=lambda runtime, attempt: GOOD[:1]))
        self.assertNotEqual(receipt['verdict'], accept.KEEP)
        self.assertEqual(receipt['checks']['answers']['status'], accept.CANT)
        self.assertIn('1 of 100', receipt['checks']['answers']['reason'])
        broken = go(FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 10)[:10]))
        self.assertEqual(broken['verdict'], accept.RETURN)  # wrong answers on part of the workload are still evidence


class HonestDifferences(unittest.TestCase):
    """A few differing answers are allowed, chosen from a stated (borrowed) honest rate; both errors are reported."""

    def test_a_few_differences_within_the_allowance_are_kept_and_reported(self):
        receipt = go(FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 3)))
        self.assertEqual(receipt['verdict'], accept.KEEP)
        allowance = receipt['allowance']
        self.assertEqual(allowance['differences_allowed'], 4)
        self.assertIn('borrowed', allowance['honest_rate_source'])
        self.assertLessEqual(allowance['honest_rejected'], 0.01)
        self.assertIn('3.50%', allowance['bad_missed'])
        self.assertIn('3 of 100 answers differ', receipt['checks']['answers']['reason'])
        self.assertIn('allowance', receipt['checks']['answers']['reason'])

    def test_more_than_the_allowance_is_still_returned(self):
        receipt = go(FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 5)))
        self.assertEqual(receipt['verdict'], accept.RETURN)

    def test_honest_noise_that_differs_between_runs_is_not_called_intermittent(self):
        # first run over the allowance, the repeat within it: still a fault, because an honest supplier rarely exceeds it
        receipt = go(FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 6) if attempt < 2 else wrong(GOOD, 1)))
        self.assertEqual(receipt['verdict'], accept.RETURN)
        both = go(FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 6) if attempt == 1 else wrong(GOOD, 7)))
        self.assertEqual(both['verdict'], accept.RETURN)
        self.assertIn('more than the 4 allowed', both['checks']['answers']['reason'])

    def test_verify_recomputes_the_allowance(self):
        receipt = go(FakeProbe(answers=lambda runtime, attempt: wrong(GOOD, 30)))
        forged = copy.deepcopy(receipt)
        forged['allowance']['differences_allowed'] = 40
        forged['checks']['answers'] = accept.result(accept.PASS, 'forged')
        forged['verdict'], forged['sentence'] = accept.decide(forged['checks'])
        forged['seal'] = accept.seal({k: v for k, v in forged.items() if k != 'seal'})
        problems = accept.verify_receipt(forged)['problems']
        self.assertIn('the allowance does not follow from the stated honest rate', problems)

    def test_the_audit_helpers_match_the_stated_arithmetic(self):
        from steppe import audit
        self.assertEqual(audit.choose_allowance(919, 0.0092, 0.01), 16)
        self.assertAlmostEqual(audit.binomial_tail(919, 0.0092, 16), 0.0061, places=4)
        self.assertAlmostEqual(audit.miss_probability(919, 0.035, 16), 0.0011, places=4)
        self.assertEqual(audit.choose_allowance(100, 0.0092, 0.01), 4)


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
        saved = json.loads((ROOT / 'evidence/accept-2/replayed-november-fp16.json').read_text())
        self.assertEqual(saved, module.build())
        self.assertTrue(accept.verify_receipt(saved)['ok'])
        self.assertEqual(saved['verdict'], accept.CANT_TELL)
        self.assertEqual(saved['checks']['answers']['software_setting'], 'fp16-eager')

    def test_recorded_accept2_receipts_check_with_nothing_left_unchecked(self):
        for path in sorted((ROOT / 'evidence/accept-2').glob('*.json')):
            receipt = json.loads(path.read_text())
            report = accept.verify_receipt(receipt)
            self.assertTrue(report['ok'], path.name)
            self.assertEqual(report['not_rechecked'], [], path.name)
            self.assertEqual(receipt['tool'], 'accept-2')
        healthy = json.loads((ROOT / 'evidence/accept-2/cpu-healthy.json').read_text())
        self.assertEqual((healthy['verdict'], healthy['checks']['speed']['status']), (accept.KEEP, accept.NOT_JUDGED))
        self.assertIn('device_note', healthy)

    def test_first_version_receipts_still_check_and_say_what_they_lack(self):
        for path in sorted((ROOT / 'evidence/accept').glob('*.json')):
            report = accept.verify_receipt(json.loads(path.read_text()))
            self.assertTrue(report['ok'], path.name)
            self.assertTrue(any('older than accept-2' in line for line in report['not_rechecked']), path.name)

    def test_sentences_read_as_one_sentence(self):
        receipt = go(FakeProbe(facts=dict(HEALTHY, device_name='NVIDIA GeForce RTX 3060')))
        self.assertTrue(receipt['sentence'].startswith('Return it: it was advertised'))
        receipt = go(FakeProbe(facts={'compute_available': False, 'compute_error': 'PyTorch sees no usable NVIDIA GPU.'}))
        self.assertTrue(receipt['sentence'].startswith("Can't tell: PyTorch sees"))


if __name__ == '__main__':
    unittest.main()
