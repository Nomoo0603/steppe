"""The Workload Reproducibility Report applies the fixed acceptance rule to real saved runs."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import reproducibility_report as report  # noqa: E402

NV = ROOT / 'evidence/milestone3/nvidia-reference/raw'


class ReportTests(unittest.TestCase):
    def test_verdicts_on_recorded_runs(self):
        runs = {'fp16-eager': NV / 'reference/run-0.json', 'fixed#0': NV / 'reference-stable-eager/run-0.json',
                'fixed#1': NV / 'durable-cli/run-1/receipt.json'}
        text, verdicts = report.build('test site', runs, NV / 'environment.json', when='2026-11-30')
        self.assertEqual(verdicts, {'fp16-eager': False, 'fixed#0': True, 'fixed#1': True})
        self.assertIn('REJECT: valid answers', text)
        self.assertIn('NVIDIA RTX 2000 Ada Generation', text)
        self.assertIn('0 of 100 items changed', text)
        self.assertIn('does not establish which model or hardware ran', text)

    def test_committed_reference_report_is_current(self):
        runs = {'fp16-eager': NV / 'reference/run-0.json'}
        runs.update({'fp32-scores#%d' % i: NV / ('reference-stable-eager/run-%d.json' % i) for i in range(4)})
        runs.update({'fp32-scores#%d' % (i + 4): NV / ('durable-cli/run-%d/receipt.json' % i) for i in range(4)})
        text, _ = report.build('Reference run: one rented NVIDIA RTX 2000 Ada (Runpod, EU region)', runs, NV / 'environment.json',
                               status='Reference report (demonstration of the format; not an operator evaluation)', when='2026-11-30')
        self.assertEqual((ROOT / 'docs/pilot/reference-report.md').read_text(), text)


if __name__ == '__main__':
    unittest.main()
