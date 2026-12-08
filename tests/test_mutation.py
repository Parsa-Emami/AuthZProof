import copy
import importlib.util
import json
import unittest
from pathlib import Path

from authzproof.input import InputError
from authzproof.mutation import evaluate, lab, lab_document

ROOT = Path(__file__).resolve().parents[1]


class MutationTests(unittest.TestCase):
    def setUp(self):
        self.doc = lab_document()

    def test_fixed_lab(self):
        result = lab('fixed')
        self.assertEqual(result['summary'], {'total': 7, 'passed': 7, 'failed': 0, 'steps': 19, 'failed_steps': 0})
        self.assertTrue(result['complete_controls'])
        for key in ('network_requests', 'execution_authorized', 'persistent_changes'):
            self.assertFalse(result[key])

    def test_fault_ground_truth(self):
        report = lab('vulnerable')
        self.assertEqual([report['lab'][key] for key in ('true_positive', 'false_positive', 'false_negative', 'true_negative')], [4, 0, 0, 3])
        failures = {row['case_id']: row for row in report['results'] if not row['passed']}
        self.assertEqual(set(failures), {'synthetic-field-access', 'synthetic-mixed-write', 'synthetic-repeat', 'synthetic-stale'})
        self.assertIn('visible_fields_mismatch', failures['synthetic-field-access']['steps'][0]['reasons'])
        self.assertIn('state_mismatch', failures['synthetic-mixed-write']['steps'][0]['reasons'])
        self.assertIn('effect_count_mismatch', failures['synthetic-repeat']['steps'][1]['reasons'])

    def test_consent_required(self):
        self.doc['mutation_consent'] = False
        with self.assertRaisesRegex(InputError, 'consent'):
            evaluate(self.doc)

    def test_read_only_without_consent(self):
        self.doc['mutation_consent'] = False
        self.doc['cases'] = self.doc['cases'][:1]
        self.doc['cases'][0]['steps'] = self.doc['cases'][0]['steps'][:2]
        report = evaluate(self.doc)
        self.assertEqual(report['summary']['failed'], 0)
        self.assertFalse(report['complete_controls'])

    def test_does_not_mutate_fixture_or_share_state(self):
        snapshot = copy.deepcopy(self.doc)
        self.assertEqual(evaluate(self.doc), evaluate(self.doc))
        self.assertEqual(self.doc, snapshot)

    def test_order_independent_cases(self):
        report = evaluate(self.doc)
        self.doc['cases'].reverse()
        self.assertEqual(report, evaluate(self.doc))

    def test_step_order_matters(self):
        self.doc['cases'][4]['steps'].reverse()
        self.assertGreater(evaluate(self.doc)['summary']['failed'], 0)

    def test_wrong_state_detected(self):
        self.doc['cases'][1]['steps'][0]['expected']['state']['synthetic-private'] = 1
        result = evaluate(self.doc)
        row = next(row for row in result['results'] if row['case_id'] == 'synthetic-mixed-write')
        self.assertEqual(row['steps'][0]['reasons'], ['state_mismatch'])

    def test_missing_state_field(self):
        del self.doc['cases'][0]['steps'][0]['expected']['state']['synthetic-private']
        with self.assertRaisesRegex(InputError, 'expected_state'):
            evaluate(self.doc)

    def test_duplicate_case(self):
        self.doc['cases'].append(self.doc['cases'][0])
        with self.assertRaises(InputError):
            evaluate(self.doc)

    def test_unknown_actor(self):
        self.doc['cases'][0]['steps'][0]['actor'] = 'synthetic-unknown'
        with self.assertRaisesRegex(InputError, 'unknown_actor'):
            evaluate(self.doc)

    def test_bad_types(self):
        for patch in ({'revision': True}, {'key': 'real-key'}, {'fields': {'synthetic-public': True}}, {'action': 'delete'}, {'extra': 1}):
            with self.subTest(patch=patch), self.assertRaises(InputError):
                doc = copy.deepcopy(self.doc)
                doc['cases'][1]['steps'][0].update(patch)
                evaluate(doc)

    def test_reject_unknown_policy_fields(self):
        self.doc['cases'][0]['actors']['synthetic-member']['read'].append('synthetic-unknown')
        with self.assertRaisesRegex(InputError, 'unknown_field'):
            evaluate(self.doc)

    def test_budget(self):
        self.doc['cases'][0]['steps'] *= 51
        with self.assertRaisesRegex(InputError, 'step_count'):
            evaluate(self.doc)

    def test_total_budget(self):
        case = self.doc['cases'][0]
        case['steps'] = case['steps'][:1] * 100
        self.doc['cases'] = [{**case, 'id': f'synthetic-case-{i}'} for i in range(11)]
        with self.assertRaisesRegex(InputError, 'step_budget'):
            evaluate(self.doc)

    def test_no_field_values_or_actor_keys_in_report(self):
        raw = json.dumps(evaluate(self.doc))
        for value in ('synthetic-private', 'synthetic-member', 'synthetic-shared', 'synthetic-public'):
            self.assertNotIn(value, raw)

    @unittest.skipUnless(importlib.util.find_spec('jsonschema'), 'optional test extra not installed')
    def test_schema(self):
        from jsonschema import Draft202012Validator
        schema = json.loads((ROOT / 'src/authzproof/schemas/mutation-v1.json').read_text())
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        validator.validate(self.doc)
        self.doc['cases'][0]['steps'][0]['key'] = 'synthetic-bad'
        self.assertFalse(validator.is_valid(self.doc))
