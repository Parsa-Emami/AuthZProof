import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from authzproof.authn import evaluate, lab, lab_fixture
from authzproof.contracts import schema_document
from authzproof.input import InputError

ROOT = Path(__file__).resolve().parents[1]


class AuthnTests(unittest.TestCase):
    def setUp(self):
        self.doc = lab_fixture()

    def rows(self):
        return {row['case_id']: row for row in evaluate(self.doc)['results']}

    def token(self, name):
        return next(row for row in self.doc['tokens'] if row['id'] == 'synthetic-' + name)

    def case(self, name):
        return next(row for row in self.doc['cases'] if row['id'] == 'synthetic-' + name)

    def test_lab_controls(self):
        report = lab()
        self.assertEqual(report['summary'], {'total': 19, 'passed': 19, 'failed': 0})
        self.assertTrue(report['complete_controls'])
        for key in ('network_requests', 'execution_authorized', 'cryptographic_verification'):
            self.assertFalse(report[key])

    def test_temporal_boundaries(self):
        rows = self.rows()
        self.assertTrue(rows['synthetic-at-issue']['simulated_allowed'])
        self.assertEqual(rows['synthetic-at-expiry']['reasons'], ['expired'])
        self.assertEqual(rows['synthetic-before-issue']['reasons'], ['issued_in_future', 'not_yet_valid'])
        self.token('access')['nbf'] = 151
        self.assertIn('not_yet_valid', self.rows()['synthetic-valid-access']['reasons'])
        self.token('access')['exp'] = 150
        self.assertIn('invalid_lifetime', self.rows()['synthetic-valid-access']['reasons'])

    def test_claim_denials(self):
        rows = self.rows()
        for name, reason in [('wrong-issuer', 'issuer_mismatch'), ('wrong-audience', 'audience_mismatch'),
                             ('multiple-audiences', 'audience_mismatch'), ('wrong-subject', 'subject_mismatch'),
                             ('no-scope', 'missing_scope'), ('bad-signature', 'simulated_signature_invalid'),
                             ('bad-lifetime', 'invalid_lifetime')]:
            with self.subTest(name=name):
                self.assertEqual(rows['synthetic-' + name]['reasons'], [reason])

    def test_revocation_and_replacement(self):
        rows = self.rows()
        self.assertTrue(rows['synthetic-before-revocation']['simulated_allowed'])
        self.assertEqual(rows['synthetic-at-revocation']['reasons'], ['revoked'])
        self.assertTrue(rows['synthetic-replacement-valid']['simulated_allowed'])
        self.case('at-revocation')['now'] = 161
        self.assertEqual(self.rows()['synthetic-at-revocation']['reasons'], ['revoked'])

    def test_token_purpose_and_nonce(self):
        rows = self.rows()
        self.assertTrue(rows['synthetic-valid-id']['simulated_allowed'])
        for name in ('id-as-access', 'access-as-id'):
            self.assertIn('wrong_token_kind', rows['synthetic-' + name]['reasons'])
        for name in ('wrong-nonce', 'missing-nonce'):
            self.assertEqual(rows['synthetic-' + name]['reasons'], ['nonce_mismatch'])
        self.token('id')['scopes'] = ['synthetic-read']
        self.assertIn('id_token_scopes_not_supported', self.rows()['synthetic-valid-id']['reasons'])

    def test_regression_fails(self):
        self.token('access')['signature_ok'] = False
        self.assertEqual(evaluate(self.doc)['summary']['failed'], 2)

    def test_control_gap(self):
        self.doc['cases'] = [self.case('valid-access')]
        self.assertFalse(evaluate(self.doc)['complete_controls'])
        self.assertEqual(evaluate(self.doc)['summary']['passed'], 1)

    def test_duplicate_references(self):
        for key in ('personas', 'tokens', 'cases'):
            with self.subTest(key=key), self.assertRaises(InputError):
                evaluate({**self.doc, key: self.doc[key] + [self.doc[key][0]]})
        self.case('valid-access')['token_id'] = 'synthetic-missing'
        with self.assertRaises(InputError):
            evaluate(self.doc)

    def test_invalid_types_and_budgets(self):
        original = self.token('access')
        for key, value in [('iat', True), ('exp', -1), ('signature_ok', 1), ('scopes', ['synthetic-read'] * 2),
                           ('audiences', ['synthetic-a'] * 17), ('issuer', 'https://example.invalid'), ('kind', [])]:
            with self.subTest(key=key), self.assertRaises(InputError):
                evaluate({**self.doc, 'tokens': [{**original, key: value}] + self.doc['tokens'][1:]})
        with self.assertRaises(InputError):
            evaluate({**self.doc, 'cases': self.doc['cases'] * 27})

    def test_no_raw_token_and_redaction(self):
        self.token('access')['raw_token'] = 'private-canary-value'
        with self.assertRaises(InputError) as exc:
            evaluate(self.doc)
        self.assertNotIn('private-canary-value', str(exc.exception))
        del self.token('access')['raw_token']
        self.token('access')['subject'] = 'synthetic-secret-canary'
        self.assertNotIn('synthetic-secret-canary', json.dumps(evaluate(self.doc)))

    def test_invalid_purpose_and_mode(self):
        with self.assertRaises(InputError):
            evaluate({**self.doc, 'mode': 'live'})
        self.case('valid-id')['required_scopes'] = ['synthetic-read']
        with self.assertRaises(InputError):
            evaluate(self.doc)

    def test_order_independence(self):
        baseline = evaluate(self.doc)
        for key in ('personas', 'tokens', 'cases'):
            self.doc[key].reverse()
        self.assertEqual(baseline, evaluate(self.doc))

    @unittest.skipUnless(importlib.util.find_spec('jsonschema'), 'optional test extra not installed')
    def test_schema(self):
        from jsonschema import Draft202012Validator
        schema = schema_document('authn')
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        validator.validate(self.doc)
        bad = copy.deepcopy(self.doc)
        bad['tokens'][0]['raw_token'] = 'synthetic-canary'
        self.assertFalse(validator.is_valid(bad))
        validator.validate(json.loads((ROOT / 'examples/authn.json').read_text()))

    def test_cli(self):
        env = dict(os.environ, PYTHONPATH=str(ROOT / 'src'))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'fixture.json'
            self.token('access')['signature_ok'] = False
            path.write_text(json.dumps(self.doc), encoding='utf-8')
            for args, code in [(['--lab'], 0), (['--fixture', str(ROOT / 'examples/authn.json')], 0), (['--fixture', str(path)], 1)]:
                result = subprocess.run([sys.executable, '-m', 'authzproof', 'authn', *args], env=env, capture_output=True, text=True, timeout=15)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertFalse(json.loads(result.stdout)['execution_authorized'])
            path.write_text('{"version":"1","version":"1"}', encoding='utf-8')
            result = subprocess.run([sys.executable, '-m', 'authzproof', 'authn', '--fixture', str(path)], env=env, capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 2)
            self.assertNotIn('Traceback', result.stderr)
