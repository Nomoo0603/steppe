"""Offline pilot controls and economics; no new model, device or provider call."""
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from pilot import run, preflight, verify
from package_provider_kit import package
from pilot_economics import economics


class ProviderPilotTests(unittest.TestCase):
    def approved(self):
        return {'operator_authorized': True, 'attended_billing_limit_ack': True,
                'approval_reference': 'SYNTHETIC TEST ONLY', 'max_execution_seconds': 300,
                'all_in_supplier_usd_hour': 5, 'authorized_execution_usd': 1}

    def test_unknown_price_zero_without_sponsor_and_insufficient_budget_blocked(self):
        self.assertEqual(run.authorization(self.approved()), 300)
        for changes in ({'operator_authorized': False}, {'all_in_supplier_usd_hour': None},
                        {'all_in_supplier_usd_hour': 0}, {'authorized_execution_usd': .01},
                        {'max_execution_seconds': 901}, {'all_in_supplier_usd_hour': 'NaN'}):
            with self.assertRaises(ValueError):
                run.authorization({**self.approved(), **changes})

    def test_timeout_kills_only_owned_process_group_and_starts_no_retry(self):
        child = Mock(pid=12345)
        child.wait.side_effect = [subprocess.TimeoutExpired(['fixed-script'], .1), 0]
        with tempfile.TemporaryDirectory() as tmp, patch.object(run.subprocess, 'Popen', return_value=child) as create, patch.object(run.os, 'killpg') as kill:
            with self.assertRaises(TimeoutError):
                run.bounded(['fixed-script'], Path(tmp) / 'log', {}, .1)
            create.assert_called_once()
            kill.assert_called_once_with(12345, run.signal.SIGTERM)

    def test_mac_preflight_refused_before_torch_import(self):
        with patch.object(preflight.platform, 'system', return_value='Darwin'):
            with self.assertRaises(ValueError):
                preflight.check('/unused', '/unused')

    def test_provider_kit_contains_review_docs_but_no_account_or_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'kit.tar'
            result = package(path)
            self.assertLess(result['bytes'], 2_000_000)
            with tarfile.open(path) as archive:
                self.assertIn('pilot/authorization.example.json', archive.getnames())
                for member in archive.getmembers():
                    self.assertFalse(member.name.startswith(('/', '../', '.git', 'artifacts/')))
                    self.assertFalse(member.name.endswith(('.safetensors', '.key', '.pem')))
                    data = archive.extractfile(member).read()
                    self.assertNotIn(b'6krani8hrq9ye9', data)
                    self.assertNotIn(b'BEGIN OPENSSH PRIVATE KEY', data)

    def test_actual_saved_output_reconciles_with_provider_verifier(self):
        original = ROOT / 'evidence/milestone3/nvidia-reference/raw'
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            for src, dest in [('reference-stable-eager', 'reference'), ('durable-cli', 'durable-cli'), ('completed-replay', 'completed-replay')]:
                shutil.copytree(original / src, target / dest)
            self.assertTrue(verify.verify(target)['technical_accepted'])
            path = target / 'completed-replay/receipt.json'
            bundle = json.loads(path.read_text())
            bundle['payload']['resumed_completed_items'] = 99
            path.write_text(json.dumps(bundle))
            with self.assertRaises(ValueError):
                verify.verify(target)

    def test_economics_units_margin_and_impossible_throughput(self):
        args = dict(units=100, seconds_per_100=100, supplier_hour=36, revenue=10,
                    utilization=1, retry_fraction=0, setup_seconds=0, operations_hours=0,
                    support_hours=0, labor_hour=30, transfer_cost=1, storage_cost=1,
                    payment_fraction=.1, target_margin=.2)
        result = economics(**args)
        self.assertEqual(result['total_attributable_usd'], 4)
        self.assertEqual(result['contribution_margin'], .6)
        self.assertEqual(result['supplier_price_ceiling_usd_hour'], 180)
        for change in ({'seconds_per_100': 0}, {'utilization': 0}):
            with self.assertRaises(ValueError):
                economics(**{**args, **change})
        result = economics(**{**args, 'operations_hours': 1})
        self.assertFalse(result['viable_even_at_free_compute'])
        self.assertIsNone(result['supplier_price_ceiling_usd_hour'])
