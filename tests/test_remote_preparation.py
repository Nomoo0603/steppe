"""Synthetic protocol/control tests only. No inference or provider requests."""
import importlib.util
import copy
import json
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from steppe.pod_guard import IMAGE, validate_watch, validate_pod, cleanup
from steppe.pilot import APIError

ROOT = Path(__file__).resolve().parents[1]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


sys.path.insert(0, str(ROOT / 'worker'))
benchmark = module('pod_benchmark_test', 'worker/pod_benchmark.py')
converter = module('materialize_test', 'worker/materialize_shared.py')
packager = module('package_test', 'scripts/package_remote_worker.py')
verifier = module('pod_verify_test', 'scripts/verify_pod_reference.py')


class RemotePreparationTests(unittest.TestCase):
    def permit(self):
        return {'approved': True, 'approval_reference': 'SYNTHETIC TEST ONLY', 'delete_dedicated_pod': True,
                'billing_overrun_ack': True, 'pod_id': 'test-only', 'expected_name': 'steppe-reference-test',
                'budget_micro': 5_000_000, 'quoted_hourly_micro': 270_000, 'expected_image': IMAGE,
                'expires_epoch': 2000, 'quote_epoch': 995, 'gpu_id': 'NVIDIA RTX A5000'}

    def test_zero_authorization_and_stale_or_excessive_quote_blocked(self):
        validate_watch(self.permit(), clock=lambda: 1000)
        for change in ({'approved': False}, {'budget_micro': 0}, {'quoted_hourly_micro': 600001},
                       {'quote_epoch': 1}, {'expires_epoch': 4000}, {'expected_image': 'mutable:latest'}):
            with self.assertRaises((PermissionError, ValueError)):
                validate_watch({**self.permit(), **change}, clock=lambda: 1000)

    def test_actual_settings_and_compute_price_not_advertised_price(self):
        p = self.permit()
        pod = {'id': p['pod_id'], 'name': p['expected_name'], 'image': IMAGE,
               'gpu': {'id': p['gpu_id'], 'count': 1}, 'mounts': {}, 'disk': 50, 'locked': False,
               'globalNetworking': {'enabled': False}, 'ports': ['22/tcp'], 'cost': .27}
        validate_pod(p, pod)
        for change in ({'cost': .61}, {'mounts': {'network': 'unexpected'}}, {'ports': ['8888/http']}, {'disk': 100}):
            with self.assertRaises(ValueError):
                validate_pod(p, {**pod, **change})

    def test_cleanup_never_deletes_an_unrecognized_pod(self):
        class Client:
            calls = []
            def call(self, method, path):
                self.calls.append(method)
                return {'id': 'test-only', 'name': 'unrelated', 'image': IMAGE}
        client = Client()
        with tempfile.TemporaryDirectory() as out:
            result = cleanup(client, self.permit(), out, sleep=lambda _: None)
        self.assertFalse(result['verified_absent'])
        self.assertNotIn('DELETE', client.calls)

    def test_expired_permit_cleanup_checks_absence(self):
        p = {**self.permit(), 'expires_epoch': 1}
        class Client:
            deleted = False
            def call(self, method, path):
                if method == 'DELETE':
                    self.deleted = True
                elif self.deleted:
                    raise APIError(404)
                else:
                    return {'id': p['pod_id'], 'name': p['expected_name'], 'image': IMAGE}
        with tempfile.TemporaryDirectory() as out:
            self.assertTrue(cleanup(Client(), p, out, sleep=lambda _: None)['verified_absent'])

    def test_bundle_allowlist_has_no_weights_keys_or_git_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = packager.package(Path(tmp) / 'worker.tar')
            self.assertLess(result['bytes'], 2_000_000)
            with tarfile.open(result['path']) as archive:
                self.assertTrue(all(not n.startswith(('/', '../', '.git/', '.env')) for n in archive.getnames()))
                self.assertFalse(any(n.endswith(('.safetensors', '.key', '.pem')) for n in archive.getnames()))
                self.assertIn('worker/shared-model-lock.json', archive.getnames())

    def test_local_export_refused_and_mismatched_files_rejected(self):
        with patch.object(sys, 'argv', ['materialize', '--root', '/unused']), patch.object(converter.platform, 'system', return_value='Darwin'):
            with self.assertRaises(SystemExit):
                converter.main()
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                converter.verify(tmp, {'missing': 'wrong'})
            with self.assertRaises(ValueError):
                converter.verify(tmp, {'../escape': 'wrong'})

    def test_quality_reconciles_and_rejects_cpu_duplicates_and_revision_drift(self):
        manifest = json.loads((ROOT / 'data/shared-model-lock.json').read_text())
        rows = [{'id': 'test-synthetic', 'label': manifest['labels'][0]}]
        reference = {'accuracy': 1, 'results': [{'id': 'test-synthetic', 'label': manifest['labels'][0], 'input_tokens': 4}]}
        result = {'id': 'test-synthetic', 'label': manifest['labels'][0], 'raw': '1', 'input_tokens': 4, 'output_tokens': 2}
        output = {'runtime': {'device': 'cuda', 'gpu': 'SYNTHETIC TEST', 'precision': 'float16', 'cuda_runtime': '12.8',
                              'torch': '2.8.0+cu128', 'artifact_hash': manifest['artifact_hash']},
                  'results': [result], 'input_tokens': 4, 'output_tokens': 2, 'handler_total_seconds': 1., 'warm_inference_seconds': .5}
        self.assertTrue(benchmark.assess(output, rows, reference, manifest)['accepted'])
        for change in ({'results': [result, result]}, {'runtime': {**output['runtime'], 'device': 'cpu'}},
                       {'runtime': {**output['runtime'], 'artifact_hash': 'different'}}, {'input_tokens': 5}):
            with self.assertRaises(ValueError):
                benchmark.assess({**output, **change}, rows, reference, manifest)

    def test_independent_receipt_verifier_rejects_tampered_phase_artifact(self):
        # Existing local predictions reused only as SYNTHETIC protocol fixtures.
        # These temporary files are never retained as NVIDIA evidence.
        manifest = json.loads((ROOT / 'data/shared-model-lock.json').read_text())
        reference = json.loads((ROOT / 'evidence/milestone3/local-fp16.json').read_text())['payload']
        rows = json.loads((ROOT / 'data/banking77-evaluation.json').read_text())
        observations = []
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            for i in range(4):
                output = {'runtime': {'device': 'cuda', 'gpu': 'SYNTHETIC TEST ONLY', 'precision': 'float16',
                                      'cuda_runtime': '12.8', 'torch': '2.8.0+cu128', 'artifact_hash': manifest['artifact_hash']},
                          'results': reference['results'], 'input_tokens': reference['input_tokens'], 'output_tokens': reference['output_tokens'],
                          'handler_total_seconds': 1., 'warm_inference_seconds': .5, 'cold_start_in_handler': i == 0}
                record = {'repetition': i, 'dataset_hash': manifest['dataset_hash'],
                          'phase': 'process_cold' if i == 0 else 'process_warm', 'wrapper_seconds': 1., 'output': output}
                benchmark.atomic(out / f'run-{i}.json', {'payload': record, 'sha256': benchmark.fingerprint(record)})
                observations.append({**record, 'quality': benchmark.assess(output, rows, reference, manifest)})
            payload = {'kind': 'pod_independent_reference', 'artifact_hash': manifest['artifact_hash'],
                       'dataset_hash': manifest['dataset_hash'], 'observations': observations, 'actual_provider_cost_usd': None}
            benchmark.atomic(out / 'receipt.json', {'payload': payload, 'sha256': benchmark.fingerprint(payload)})
            self.assertTrue(verifier.verify(out)['clean_cold_plus_three_warm'])
            altered = copy.deepcopy(observations[0])
            altered['output']['results'][0]['id'] = 'tampered'
            benchmark.atomic(out / 'run-0.json', {'payload': altered, 'sha256': benchmark.fingerprint(altered)})
            with self.assertRaises(ValueError):
                verifier.verify(out)
