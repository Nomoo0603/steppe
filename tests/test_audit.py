"""Commit-then-audit protocol: brute-force checks of the math and real-evidence replay."""
import itertools
import json
import math
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'scripts'))
from steppe import audit  # noqa: E402
from steppe.engine import digest  # noqa: E402
import audit_demo  # noqa: E402


def batch(n, output='a'):
    return [{'id': 'i%d' % i, 'input_sha256': '%064x' % i, 'output': output} for i in range(n)]


def contract(records, nonce, k, allowance=0):
    return {'items': len(records), 'input_hashes': [r['input_sha256'] for r in records], 'valid_outputs': ['a', 'b'],
            'sample_size': k, 'max_mismatches': allowance, 'nonce_commitment': audit.nonce_commitment(nonce)}


class MerkleTests(unittest.TestCase):
    def test_every_leaf_proves_for_odd_and_even_sizes(self):
        for n in range(1, 18):
            records = batch(n)
            root = audit.merkle_root(records)
            for i in range(n):
                self.assertTrue(audit.verify_proof(records[i], audit.proof(records, i), root))

    def test_changed_record_or_root_fails(self):
        records = batch(9)
        root = audit.merkle_root(records)
        path = audit.proof(records, 4)
        self.assertFalse(audit.verify_proof({**records[4], 'output': 'b'}, path, root))
        self.assertFalse(audit.verify_proof(records[4], path, audit.merkle_root(batch(9, 'b'))))
        self.assertFalse(audit.verify_proof(records[3], path, root))

    def test_leaf_schema_is_strict(self):
        with self.assertRaises(ValueError):
            audit.leaf({'id': 'x', 'output': 'a'})


class SamplingTests(unittest.TestCase):
    def test_deterministic_distinct_and_nonce_dependent(self):
        a = audit.sample_indices('c', 'r', 'n1', 100, 10)
        self.assertEqual(a, audit.sample_indices('c', 'r', 'n1', 100, 10))
        self.assertEqual(len(set(a)), 10)
        self.assertTrue(all(0 <= i < 100 for i in a))
        self.assertNotEqual(a, audit.sample_indices('c', 'r', 'n2', 100, 10))
        self.assertNotEqual(a, audit.sample_indices('c', 'r2', 'n1', 100, 10))

    def test_marginal_frequencies_are_roughly_uniform(self):
        counts = Counter(i for t in range(3000) for i in audit.sample_indices('c', 'r', str(t), 10, 3))
        for i in range(10):
            self.assertTrue(780 <= counts[i] <= 1020, counts)

    def test_full_sample_and_bounds(self):
        self.assertEqual(audit.sample_indices('c', 'r', 'n', 5, 5), list(range(5)))
        with self.assertRaises(ValueError):
            audit.sample_indices('c', 'r', 'n', 5, 6)


class ProbabilityTests(unittest.TestCase):
    def test_detection_matches_exhaustive_enumeration(self):
        n = 8
        for bad in range(n + 1):
            for k in range(n + 1):
                combos = list(itertools.combinations(range(n), k))
                exact = sum(any(i < bad for i in c) for c in combos) / len(combos)
                self.assertAlmostEqual(audit.detection_probability(n, bad, k), exact, places=12)

    def test_required_sample_is_minimal(self):
        for n, f, target in ((1000, 0.01, 0.95), (10_000, 0.005, 0.99), (100, 0.2, 0.9)):
            k = audit.required_sample(n, f, target)
            bad = math.ceil(n * f)
            self.assertGreaterEqual(audit.detection_probability(n, bad, k), target)
            self.assertLess(audit.detection_probability(n, bad, k - 1), target)

    def test_deterrence_endpoint_rule_matches_brute_force(self):
        for n, k, saved, penalty in ((50, 1, 1.0, 10.0), (50, 3, 1.0, 5.0), (40, 2, 0.5, 60.0), (30, 5, 2.0, 1.0)):
            brute = max(m * saved - penalty * audit.detection_probability(n, m, k) for m in range(1, n + 1))
            self.assertAlmostEqual(audit.deterrence(n, k, saved, penalty)['worst_expected_profit'], brute, places=9)

    def test_binomial_tail_and_zero_failure_bound(self):
        self.assertEqual(audit.binomial_tail(10, 0.0, 0), 0.0)
        self.assertEqual(audit.binomial_tail(10, 0.3, 10), 0.0)
        self.assertAlmostEqual(audit.binomial_tail(2, 0.5, 0), 0.75)
        self.assertAlmostEqual(audit.binomial_tail(5000, 0.0092, 46), 0.461, places=3)  # large samples do not overflow
        self.assertLess(audit.binomial_tail(5000, 0.0092, 80), 0.001)
        self.assertAlmostEqual(audit.zero_failure_upper_bound(100), 1 - 0.05 ** 0.01)


class AuditDecisionTests(unittest.TestCase):
    def setUp(self):
        self.records = batch(40)
        self.reference = {r['id']: 'a' for r in self.records}

    def run_audit(self, records, nonce='secret', reveal='secret', k=8, allowance=0, indices=None):
        c = contract(records, nonce, k, allowance)
        commitment = audit.commit(records)
        sample = indices or audit.sample_indices(digest(c), commitment['root'], reveal, len(records), k)
        return audit.audit(c, commitment, reveal, audit.open_sample(records, sample), self.reference)

    def test_honest_batch_accepted(self):
        self.assertTrue(self.run_audit(self.records)['accepted'])

    def test_wrong_nonce_and_chosen_indices_rejected(self):
        self.assertFalse(self.run_audit(self.records, reveal='other')['accepted'])
        self.assertFalse(self.run_audit(self.records, indices=list(range(8)))['accepted'])

    def test_mismatch_allowance(self):
        records = batch(40, 'b')
        self.assertFalse(self.run_audit(records)['accepted'])
        one_bad = [dict(r) for r in self.records]
        one_bad[5]['output'] = 'b'
        root = audit.merkle_root(one_bad)
        # The sample depends on the committed root, so find a nonce whose sample includes the bad item.
        nonce = next(n for n in map(str, range(1000))
                     if 5 in audit.sample_indices(digest(contract(one_bad, n, 8)), root, n, 40, 8))
        self.assertFalse(self.run_audit(one_bad, nonce=nonce, reveal=nonce, allowance=0)['accepted'])
        self.assertTrue(self.run_audit(one_bad, nonce=nonce, reveal=nonce, allowance=1)['accepted'])


class RealEvidenceTests(unittest.TestCase):
    def test_demo_on_saved_nvidia_and_mac_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'audit.json'
            argv = sys.argv
            sys.argv = ['audit_demo.py', '--out', str(out), '--trials', '200']
            try:
                audit_demo.main()
            finally:
                sys.argv = argv
            report = json.loads(out.read_text())
        self.assertEqual(report['cross_hardware_agreement']['disagreements_per_run'], [0, 0, 0, 0])
        self.assertEqual([c['accepted'] for c in report['cases']], [True, False, False])
        self.assertTrue(report['cases'][0]['case'].startswith('measured'))
        self.assertTrue(report['cases'][2]['case'].startswith('synthetic'))
        self.assertTrue(report['deterrence_example']['deterred'])


if __name__ == '__main__':
    unittest.main()
