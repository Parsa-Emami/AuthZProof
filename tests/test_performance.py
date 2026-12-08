import copy
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from authzproof import performance as perf
from authzproof.input import InputError
from authzproof.orchestration import run

ROOT = Path(__file__).resolve().parents[1]


class PerformanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = perf.benchmark('standard', 3)

    def test_workload_sizes(self):
        for profile, count in perf.WORKLOADS.items():
            result = run(perf.workload(profile))
            self.assertTrue(result['passed'])
            self.assertEqual(result['summary']['total'], count)

    def test_percentiles(self):
        self.assertEqual(perf.stats(list(range(1, 101))), {'p50': 50, 'p95': 95, 'p99': 99, 'max': 100})

    def test_measured_samples(self):
        report = perf.verify(self.report)
        self.assertEqual(len(report['samples']), 3)
        self.assertTrue(all(row['wall_ns'] > 0 and row['peak_bytes'] > 0 for row in report['samples']))
        self.assertFalse(report['network_requests'])

    def test_tamper(self):
        bad = copy.deepcopy(self.report)
        bad['metrics']['wall_ns']['p95'] = 0
        with self.assertRaises(InputError):
            perf.verify(bad)

    def test_drift(self):
        bad = copy.deepcopy(self.report)
        bad['samples'][0]['evidence_sha256'] = '0' * 64
        with self.assertRaisesRegex(InputError, 'drift'):
            perf.verify(bad)

    def test_budgets(self):
        report = self.report
        budget = {**report['budget'], 'peak_bytes': 1}
        bad = perf.assemble(report['profile'], report['iterations'], budget, report['environment'], report['source_sha256'], report['samples'])
        self.assertFalse(bad['passed'])
        self.assertIn('python_heap_budget', bad['violations'])

    def test_regression(self):
        old = self.report
        samples = [{**row, 'wall_ns': row['wall_ns'] * 2} for row in old['samples']]
        new = perf.assemble(old['profile'], old['iterations'], old['budget'], old['environment'], old['source_sha256'], samples)
        result = perf.compare(old, new)
        self.assertTrue(result['comparable'])
        self.assertTrue(result['metrics'][0]['regression'])
        self.assertFalse(result['passed'])
        self.assertTrue(perf.compare(old, old)['passed'])

    def test_environment_mismatch(self):
        old = self.report
        new = perf.assemble(old['profile'], old['iterations'], old['budget'], {**old['environment'], 'machine': 'different'}, old['source_sha256'], old['samples'])
        self.assertFalse(perf.compare(old, new)['comparable'])

    def test_deadline_and_worker_failure(self):
        with patch.object(perf.subprocess, 'run', side_effect=subprocess.TimeoutExpired('worker', 1)), self.assertRaisesRegex(InputError, 'deadline'):
            perf.benchmark('standard', 3)
        with patch.object(perf.subprocess, 'run', return_value=subprocess.CompletedProcess([], 1, b'', b'')), self.assertRaisesRegex(InputError, 'worker_failed'):
            perf.benchmark('standard', 3)
        self.assertTrue(perf.benchmark('standard', 3)['passed'])

    def test_invalid_bounds(self):
        for value in (True, 0, 31):
            with self.assertRaises(InputError):
                perf.benchmark('standard', value)
        with self.assertRaises(InputError):
            perf.workload([])

    def test_html(self):
        text = perf.html_report(self.report)
        self.assertIn('Local performance metrics', text)
        self.assertIn('P99', text)
        self.assertNotIn('<script', text)
        self.assertNotIn('https://', text)

    def test_cli(self):
        result = subprocess.run([sys.executable, '-m', 'authzproof.performance', '--run', 'standard', '--iterations', '3', '--log-events'],
                                env=dict(os.environ, PYTHONPATH=str(ROOT / 'src')), capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(perf.verify(json.loads(result.stdout))['passed'])
        self.assertEqual(len([json.loads(line) for line in result.stderr.splitlines()]), 3)
