import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from authzproof.contracts import schema_document
from authzproof.input import InputError
from authzproof.semantic import evaluate, lab

ROOT = Path(__file__).resolve().parents[1]


class SemanticTests(unittest.TestCase):
    def setUp(self):
        self.case = {'id': 'synthetic-read', 'kind': 'BOLA', 'allowed': True, 'status': 200,
                     'allowed_resources': ['synthetic-a', 'synthetic-b'], 'required_resources': ['synthetic-a'], 'effect_count': 0}
        self.row = {'case_id': 'synthetic-read', 'status': 200, 'resource_ids': ['synthetic-a'], 'effect_count': 0}
        self.doc = {'version': '1', 'mode': 'synthetic', 'cases': [self.case], 'observations': [self.row]}

    def test_fixed_lab(self):
        report = lab('fixed')
        self.assertEqual(report['summary'], {'total': 10, 'passed': 10, 'failed': 0})
        self.assertTrue(report['complete_controls'])
        self.assertEqual(report['lab']['true_negative'], 10)
        self.assertFalse(report['network_requests'])
        self.assertFalse(report['execution_authorized'])

    def test_vulnerable_lab_ground_truth(self):
        report = lab('vulnerable')
        self.assertEqual(report['summary'], {'total': 10, 'passed': 6, 'failed': 4})
        self.assertEqual([report['lab'][key] for key in ('true_positive', 'false_positive', 'false_negative', 'true_negative')], [4, 0, 0, 6])
        failures = {r['case_id']: r['reasons'] for r in report['results'] if not r['passed']}
        self.assertEqual(failures, {'synthetic-peer': ['unexpected_resource'], 'synthetic-member': ['effect_count_mismatch'],
                                    'synthetic-list-a': ['unexpected_resource'], 'synthetic-cross-list': ['status_mismatch']})

    def test_subset_and_missing_controls(self):
        self.assertEqual(evaluate(self.doc)['summary']['passed'], 1)
        self.assertFalse(evaluate(self.doc)['complete_controls'])
        self.row['resource_ids'].append('synthetic-b')
        self.assertEqual(evaluate(self.doc)['summary']['passed'], 1)

    def test_missing_required(self):
        self.row['resource_ids'] = []
        self.assertEqual(evaluate(self.doc)['results'][0]['reasons'], ['missing_required_resource'])

    def test_unexpected_resource_redacted(self):
        self.row['resource_ids'].append('synthetic-canary')
        result = evaluate(self.doc)
        self.assertEqual(result['results'][0]['reasons'], ['unexpected_resource'])
        self.assertNotIn('synthetic-canary', json.dumps(result))

    def test_missing_observation(self):
        self.doc['observations'] = []
        self.assertEqual(evaluate(self.doc)['results'][0]['reasons'], ['missing_observation'])

    def test_duplicate_and_unknown(self):
        for rows in ([self.row, self.row], [{**self.row, 'case_id': 'synthetic-unknown'}]):
            with self.subTest(rows=len(rows)), self.assertRaises(InputError):
                evaluate({**self.doc, 'observations': rows})
        with self.assertRaises(InputError):
            evaluate({**self.doc, 'cases': [self.case, self.case]})

    def test_invalid_values(self):
        for key, value in [('status', True), ('effect_count', -1), ('resource_ids', ['synthetic-a', 'synthetic-a']), ('resource_ids', ['real-id']), ('resource_ids', ['synthetic-a'] * 101)]:
            with self.subTest(key=key), self.assertRaises(InputError):
                evaluate({**self.doc, 'observations': [{**self.row, key: value}]})

    def test_invalid_expectations(self):
        for patch in ({'allowed': False}, {'required_resources': ['synthetic-foreign']}, {'kind': []}, {'allowed': 1}, {'status': 403}):
            with self.subTest(patch=patch), self.assertRaises(InputError):
                evaluate({**self.doc, 'cases': [{**self.case, **patch}]})

    def test_reject_payload_and_non_synthetic_mode(self):
        with self.assertRaises(InputError):
            evaluate({**self.doc, 'mode': 'live'})
        with self.assertRaises(InputError):
            evaluate({**self.doc, 'observations': [{**self.row, 'body': 'synthetic'}]})

    def test_order_independent(self):
        baseline = evaluate(self.doc)
        self.case['allowed_resources'].reverse()
        self.assertEqual(baseline, evaluate(self.doc))
        self.assertEqual(lab('fixed'), lab('fixed'))

    @unittest.skipUnless(importlib.util.find_spec('jsonschema'), 'optional test extra not installed')
    def test_schema(self):
        from jsonschema import Draft202012Validator
        schema = schema_document('semantic')
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        validator.validate(self.doc)
        invalid = copy.deepcopy(self.doc)
        invalid['cases'][0]['allowed'] = False
        self.assertFalse(validator.is_valid(invalid))

    def test_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fixture.json'
            path.write_text(json.dumps(self.doc), encoding='utf-8')
            for args, code in [(['--lab', 'fixed'], 0), (['--lab', 'vulnerable'], 1), (['--fixture', str(path)], 1)]:
                result = subprocess.run([sys.executable, '-m', 'authzproof', 'semantic', *args], env=env, capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertFalse(json.loads(result.stdout)['network_requests'])
            path.write_text('{"version":"1","version":"1"}', encoding='utf-8')
            result = subprocess.run([sys.executable, '-m', 'authzproof', 'semantic', '--fixture', str(path)], env=env, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)
