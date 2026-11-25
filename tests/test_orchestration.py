import copy
import json
import unittest

from authzproof import authn, mutation
from authzproof.input import InputError
from authzproof.orchestration import compare, digest, lab_manifest, run, verify_evidence


class OrchestrationTests(unittest.TestCase):
    def setUp(self):
        self.fixed = run(lab_manifest())
        self.bad = run(lab_manifest('vulnerable'))

    def test_fixed(self):
        self.assertEqual(self.fixed['summary'], {'jobs': 3, 'total': 36, 'passed': 36, 'failed': 0,
                                                'jobs_with_complete_controls': 3, 'missing_engines': []})
        self.assertTrue(self.fixed['passed'])
        self.assertEqual(self.fixed['findings'], [])
        self.assertFalse(self.fixed['execution_authorized'])

    def test_faults_and_dedup(self):
        self.assertEqual(self.bad['summary']['failed'], 8)
        self.assertEqual(self.bad['summary']['passed'], 28)
        keys = [(f['job_id'], f['case_key'], f['reason']) for f in self.bad['findings']]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertFalse(self.bad['passed'])

    def test_determinism(self):
        manifest = lab_manifest()
        manifest['jobs'].reverse()
        self.assertEqual(run(manifest), self.fixed)
        self.assertEqual(verify_evidence(self.fixed), self.fixed)

    def test_regression_and_input_change(self):
        delta = compare(self.fixed, self.bad)
        self.assertEqual(len(delta['regression_candidates']), 8)
        self.assertEqual(delta['changed_inputs'], ['synthetic-mutation', 'synthetic-semantic'])
        self.assertFalse(delta['same_inputs'])
        self.assertFalse(delta['passed'])
        self.assertEqual(len(compare(self.bad, self.fixed)['improvements']), 8)
        self.assertTrue(compare(self.fixed, self.fixed)['passed'])

    def test_removed_suite(self):
        manifest = lab_manifest()
        manifest['jobs'].pop(0)
        current = run(manifest)
        self.assertEqual(current['summary']['missing_engines'], ['authn'])
        self.assertFalse(current['passed'])
        self.assertEqual(len(compare(self.fixed, current)['removed']), 19)

    def test_missing_control(self):
        manifest = lab_manifest()
        fixture = authn.lab_fixture()
        fixture['cases'] = fixture['cases'][:1]
        manifest['jobs'][0].update(profile='custom', fixture=fixture)
        report = run(manifest)
        self.assertEqual(report['summary']['failed'], 0)
        self.assertFalse(report['passed'])

    def test_custom_and_authn_denial_not_finding(self):
        manifest = lab_manifest()
        manifest['jobs'][0].update(profile='custom', fixture=authn.lab_fixture())
        self.assertTrue(run(manifest)['passed'])
        manifest['jobs'][0]['fixture']['cases'][0]['expected_allowed'] = False
        self.assertEqual(run(manifest)['findings'][0]['reason'], 'decision_mismatch')

    def test_tampered_report(self):
        for key, value in [('passed', False), ('summary', {}), ('evidence_sha256', 'a' * 64), ('raw', 'secret')]:
            with self.subTest(key=key), self.assertRaises(InputError):
                verify_evidence({**self.fixed, key: value})

    def test_recomputed_hash_inconsistent_counts(self):
        bad = copy.deepcopy(self.fixed)
        bad['summary']['total'] = 0
        del bad['evidence_sha256']
        bad['evidence_sha256'] = digest(bad)
        with self.assertRaises(InputError):
            verify_evidence(bad)

    def test_duplicate_or_unknown_job(self):
        manifest = lab_manifest()
        manifest['jobs'].append(manifest['jobs'][0])
        with self.assertRaises(InputError):
            run(manifest)
        manifest = lab_manifest()
        manifest['jobs'][0]['engine'] = 'http'
        with self.assertRaises(InputError):
            run(manifest)

    def test_invalid_profile_and_raw_input(self):
        for patch in ({'profile': 'vulnerable'}, {'fixture': {}}, {'profile': 'custom', 'fixture': {'token': 'raw'}}, {'path': '/tmp/example'}):
            manifest = lab_manifest()
            manifest['jobs'][0].update(patch)
            with self.subTest(patch=patch), self.assertRaises(InputError):
                run(manifest)

    def test_redaction(self):
        manifest = lab_manifest()
        manifest['jobs'][2].update(profile='custom', fixture=mutation.lab_document())
        text = json.dumps(run(manifest))
        for raw in ('synthetic-public', 'synthetic-private', 'synthetic-member', 'synthetic-shared', 'synthetic-alice-subject', 'synthetic-at-expiry'):
            self.assertNotIn(raw, text)

    def test_size_limit(self):
        manifest = lab_manifest()
        manifest['jobs'][0]['fixture'] = 'x' * (2 * 1024 * 1024)
        with self.assertRaisesRegex(InputError, 'size_limit'):
            run(manifest)

    def test_reject_unknown_reason(self):
        bad = copy.deepcopy(self.bad)
        job = next(j for j in bad['jobs'] if j['engine'] == 'mutation')
        row = next(row for row in job['cases'] if not row['passed'])
        row['reasons'] = ['raw_sensitive_value']
        with self.assertRaises(InputError):
            verify_evidence(bad)
