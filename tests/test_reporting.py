import copy
import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

from authzproof import authn, orchestration as orch, reporting as rep
from authzproof.input import InputError

ROOT = Path(__file__).resolve().parents[1]


class ReportingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixed = orch.run(orch.lab_manifest())
        cls.faulty = orch.run(orch.lab_manifest('vulnerable'))

    def test_summary(self):
        self.assertEqual(rep.build_report(self.fixed)['summary'], {'jobs': 3, 'cases': 36, 'passed_cases': 36, 'failed_cases': 0, 'findings': 0, 'blocking_gates': 0})
        self.assertTrue(rep.build_report(self.fixed)['passed'])
        self.assertEqual(rep.build_report(self.faulty)['summary']['findings'], 20)

    def test_baseline(self):
        report = rep.build_report(self.faulty, self.fixed)
        self.assertEqual(report['comparison']['regression_candidates'], 8)
        self.assertEqual(report['comparison']['changed_inputs'], 2)
        self.assertEqual(report['summary']['blocking_gates'], 1)
        self.assertFalse(report['passed'])
        self.assertTrue(rep.build_report(self.fixed, self.fixed)['passed'])
        self.assertFalse(rep.build_report(self.fixed, self.faulty)['passed'])

    def test_missing_engine(self):
        manifest = orch.lab_manifest()
        manifest['jobs'].pop(0)
        evidence = orch.run(manifest)
        report = rep.build_report(evidence)
        self.assertEqual(report['summary']['failed_cases'], 0)
        self.assertEqual(report['gates'][0]['code'], 'missing_engine')
        self.assertFalse(report['passed'])
        self.assertEqual(ET.fromstring(rep.render(evidence, 'junit')[0]).attrib['failures'], '1')

    def test_incomplete_controls(self):
        manifest = orch.lab_manifest()
        fixture = authn.lab_fixture()
        fixture['cases'] = fixture['cases'][:1]
        manifest['jobs'][0].update(profile='custom', fixture=fixture)
        report = rep.build_report(orch.run(manifest))
        self.assertEqual(report['gates'][0]['code'], 'incomplete_controls')
        self.assertFalse(report['passed'])

    def test_sarif(self):
        output, passed = rep.render(self.faulty, 'sarif', self.fixed)
        report = json.loads(output)
        self.assertFalse(passed)
        self.assertEqual(report['version'], '2.1.0')
        run = report['runs'][0]
        self.assertEqual(len(run['results']), 21)
        rules = {rule['id'] for rule in run['tool']['driver']['rules']}
        self.assertTrue(all(row['ruleId'] in rules and row['level'] == 'error' and 'locations' not in row for row in run['results']))
        self.assertEqual(len({next(iter(row['partialFingerprints'].values())) for row in run['results']}), 21)

    def test_junit_counts(self):
        root = ET.fromstring(rep.render(self.faulty, 'junit', self.fixed)[0])
        self.assertEqual(root.attrib['tests'], '37')
        self.assertEqual(root.attrib['failures'], '9')
        self.assertEqual(len(root.findall('.//testcase')), 37)
        self.assertEqual(len(root.findall('.//failure')), 9)
        self.assertEqual(sum(int(row.attrib['failures']) for row in root.findall('testsuite')), 9)
        self.assertEqual(ET.fromstring(rep.render(self.fixed, 'junit')[0]).attrib['failures'], '0')

    def test_html_offline(self):
        output, passed = rep.render(self.faulty, 'html', self.fixed)
        self.assertFalse(passed)
        for marker in ('<details>', 'Baseline comparison', 'severity unassessed', "default-src 'none'", 'BLOCKED'):
            self.assertIn(marker, output)
        for marker in ('<script', 'src=', 'href=', 'http://', 'https://', 'onclick='):
            self.assertNotIn(marker, output)

    def test_html_escapes_text(self):
        model = rep.build_report(self.fixed)
        model['jobs'][0]['engine'] = '<img src=x onerror=alert(1)>'
        output = rep.html_report(model)
        self.assertNotIn('<img', output)
        self.assertIn('&lt;img', output)

    def test_evidence_export_and_redaction(self):
        self.assertEqual(json.loads(rep.render(self.fixed, 'evidence')[0]), self.fixed)
        for format in ('json', 'sarif', 'junit', 'html'):
            output, _ = rep.render(self.faulty, format)
            for value in ('synthetic-authn', 'synthetic-semantic', 'synthetic-mutation', 'synthetic-private', 'synthetic-member'):
                self.assertNotIn(value, output)
        with self.assertRaises(InputError):
            rep.render(self.fixed, 'evidence', self.fixed)

    def test_reject_tampered_evidence_all_formats(self):
        bad = copy.deepcopy(self.fixed)
        bad['summary']['passed'] = 999
        for format in rep.FORMATS:
            with self.subTest(format=format), self.assertRaises(InputError):
                rep.render(bad, format)
        with self.assertRaises(InputError):
            rep.render(self.fixed, 'html', bad)

    def test_reject_injection_even_with_recomputed_hash(self):
        bad = copy.deepcopy(self.fixed)
        bad['jobs'][0]['job_id'] = '<script>alert(1)</script>'
        del bad['evidence_sha256']
        bad['evidence_sha256'] = orch.digest(bad)
        with self.assertRaises(InputError):
            rep.render(bad, 'html')

    def test_severity_and_mapping(self):
        report = rep.build_report(self.faulty)
        self.assertTrue(all(f['vulnerability_severity'] == 'unassessed' for f in report['findings']))
        self.assertEqual(rep.context('authn', 'decision_mismatch'), ['API2:2023'])
        self.assertEqual(rep.context('mutation', 'revision_mismatch'), [])
        self.assertEqual(rep.context('mutation', 'visible_fields_mismatch'), ['API3:2023'])

    def test_deterministic_and_nonmutating(self):
        snapshot = copy.deepcopy(self.faulty)
        for format in rep.FORMATS:
            self.assertEqual(rep.render(self.faulty, format), rep.render(self.faulty, format))
        self.assertEqual(snapshot, self.faulty)

    def test_output_budget(self):
        with patch.object(rep, 'MAX_OUTPUT', 10), self.assertRaisesRegex(InputError, 'report_size_limit'):
            rep.render(self.fixed, 'json')

    def test_unknown_format(self):
        with self.assertRaises(InputError):
            rep.render(self.fixed, 'pdf')

    @unittest.skipUnless(importlib.util.find_spec('jsonschema'), 'optional test extra not installed')
    def test_schema(self):
        from jsonschema import Draft202012Validator
        schema = json.loads((ROOT / 'src/authzproof/schemas/report-v1.json').read_text())
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        for report in (rep.build_report(self.fixed), rep.build_report(self.faulty, self.fixed)):
            validator.validate(report)
        bad = rep.build_report(self.faulty)
        bad['findings'][0]['vulnerability_severity'] = 'critical'
        self.assertFalse(validator.is_valid(bad))
