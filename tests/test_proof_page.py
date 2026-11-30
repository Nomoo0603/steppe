"""The shareable page is built from evidence and carries no account or infrastructure identifiers."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_proof_page as page  # noqa: E402


class ProofPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = page.build_data()
        cls.html = page.render(cls.data, True)
        cls.fragment = page.render(cls.data, False)

    def test_data_reconciles_with_evidence(self):
        self.assertEqual(len(self.data['items']), 100)
        self.assertEqual(self.data['evidence']['agreement'], 100)
        self.assertAlmostEqual(self.data['evidence']['accuracy'], 0.91)
        self.assertTrue(all(it['fp16'] is None for it in self.data['items']))
        self.assertEqual(len(self.data['vector']['indices']), 10)

    def test_no_account_or_infrastructure_identifiers(self):
        receipt = json.loads((page.NV / 'compute-receipt.json').read_text())['payload']
        for secret in (receipt['pod_id'], receipt.get('image'), 'ssh', 'api_key', 'Keychain'):
            if secret:
                self.assertNotIn(str(secret), self.html)

    def test_fragment_has_no_document_skeleton_and_standalone_does(self):
        self.assertTrue(self.html.startswith('<!doctype html>'))
        for tag in ('<!doctype', '<html', '<head>', '<body>'):
            self.assertNotIn(tag, self.fragment.lower())
        self.assertIn('<title>STEPPE Proof of Delivery</title>', self.fragment[:8000])
        self.assertNotIn('/*__STEPPE_DATA__*/', self.html)

    def test_committed_page_is_current(self):
        self.assertEqual((ROOT / 'reports/STEPPE-Proof-of-Delivery.html').read_text(), self.html)


if __name__ == '__main__':
    unittest.main()
