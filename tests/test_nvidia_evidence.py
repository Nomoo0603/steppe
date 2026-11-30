"""Offline adversarial checks of real saved evidence; no GPU or network calls."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import verify_nvidia_experiment as verifier


class NvidiaEvidenceTests(unittest.TestCase):
    def test_saved_real_bundle_reconciles(self):
        self.assertTrue(verifier.verify()['technical_accepted'])

    def changed(self, mutate):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'evidence'
            shutil.copytree(verifier.DEFAULT, target)
            mutate(target)
            with self.assertRaises(ValueError):
                verifier.verify(target)

    def test_rehashed_fabricated_billing_rejected_when_records_missing(self):
        def mutate(target):
            path = target / 'compute-receipt.json'
            bundle = json.loads(path.read_text())
            bundle['payload']['cost']['actual_attributable_usd'] = 0
            bundle['sha256'] = verifier.fingerprint(bundle['payload'])
            path.write_text(json.dumps(bundle))
        self.changed(mutate)

    def test_tampered_output_detected(self):
        def mutate(target):
            path = target / 'raw/reference-stable-eager/run-0.json'
            bundle = json.loads(path.read_text())
            bundle['payload']['output']['results'][0]['id'] = 'wrong-id'
            path.write_text(json.dumps(bundle))
        self.changed(mutate)

    def test_false_cleanup_detected(self):
        def mutate(target):
            path = target / 'control/post-cleanup-pods.json'
            path.write_text(json.dumps({'pods': [{'id': 'still-billable'}]}))
        self.changed(mutate)
