from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

from . import __version__
from .input import InputError, read_json
from .orchestration import compare, digest, verify_evidence

VERSION = '1'
FORMATS = ('json', 'sarif', 'junit', 'html', 'evidence')
LIMITATION = 'Synthetic offline assertions only; vulnerability severity unassessed. Hashes do not prove execution or authenticity.'
MAX_OUTPUT = 8 * 1024 * 1024


def context(engine, reason):
    if engine == 'authn':
        return ['API2:2023']
    if engine == 'semantic' and reason in ('unexpected_resource', 'missing_required_resource', 'status_mismatch', 'effect_count_mismatch'):
        return ['API1:2023', 'API5:2023']
    if engine == 'mutation' and reason in ('visible_fields_mismatch', 'changed_fields_mismatch', 'state_mismatch'):
        return ['API3:2023']
    return []


def build_report(evidence, baseline=None):
    source = verify_evidence(evidence)
    jobs, findings, gates = [], [], []
    labels = {job['job_id']: digest(['report-job-v1', job['job_id']]) for job in source['jobs']}
    engines = {job['job_id']: job['engine'] for job in source['jobs']}
    def gate(code, subject):
        gates.append({'id': digest(['report-gate-v1', code, subject]), 'code': code, 'subject': subject})
    for job in source['jobs']:
        label = labels[job['job_id']]
        jobs.append({'job_key': label, 'engine': job['engine'], 'complete_controls': job['complete_controls'],
                     'cases': job['cases']})
        if not job['complete_controls']:
            gate('incomplete_controls', label)
    for engine in source['summary']['missing_engines']:
        gate('missing_engine', engine)
    for item in source['findings']:
        engine = engines[item['job_id']]
        findings.append({'id': item['id'], 'job_key': labels[item['job_id']], 'case_key': item['case_key'],
                         'engine': engine, 'reason': item['reason'], 'level': 'error',
                         'vulnerability_severity': 'unassessed', 'owasp_context': context(engine, item['reason'])})
    delta = None
    if baseline is not None:
        old = verify_evidence(baseline)
        difference = compare(old, source)
        delta = {'baseline_run_id': old['run_id'], 'baseline_evidence_sha256': old['evidence_sha256'],
                 'same_inputs': difference['same_inputs'], 'passed': difference['passed'],
                 **{key: len(difference[key]) for key in ('changed_inputs', 'added', 'removed', 'regression_candidates',
                                                        'improvements', 'new_findings', 'resolved_findings')}}
        if not delta['same_inputs']:
            gate('baseline_scope_changed', 'comparison')
    totals = source['summary']
    return {'version': VERSION, 'mode': 'synthetic_reporting', 'network_requests': False,
            'execution_authorized': False, 'run_id': source['run_id'], 'source_evidence_sha256': source['evidence_sha256'],
            'passed': source['passed'] and (delta is None or delta['passed']),
            'summary': {'jobs': len(jobs), 'cases': totals['total'], 'passed_cases': totals['passed'],
                        'failed_cases': totals['failed'], 'findings': len(findings), 'blocking_gates': len(gates)},
            'jobs': sorted(jobs, key=lambda job: job['job_key']), 'findings': findings,
            'gates': sorted(gates, key=lambda item: item['id']), 'comparison': delta, 'limitation': LIMITATION}


def sarif_report(model):
    rules, results = {}, []
    for finding in model['findings']:
        rule = 'AZP_ASSERT_' + finding['reason'].upper()
        rules[rule] = {'id': rule, 'shortDescription': {'text': finding['reason'].replace('_', ' ')},
                       'properties': {'tags': ['synthetic-assertion']}}
        results.append({'ruleId': rule, 'level': 'error', 'message': {'text': 'Synthetic assertion mismatch: ' + finding['reason']},
                        'partialFingerprints': {'authzproofFinding/v1': finding['id']},
                        'properties': {'engine': finding['engine'], 'case_key': finding['case_key'],
                                       'vulnerability_severity': 'unassessed', 'owasp_context': finding['owasp_context']}})
    for gate in model['gates']:
        rule = 'AZP_GATE_' + gate['code'].upper()
        rules[rule] = {'id': rule, 'shortDescription': {'text': gate['code'].replace('_', ' ')},
                       'properties': {'tags': ['synthetic-coverage-gate']}}
        results.append({'ruleId': rule, 'level': 'error', 'message': {'text': 'Blocking gate: ' + gate['code']},
                        'partialFingerprints': {'authzproofGate/v1': gate['id']},
                        'properties': {'subject': gate['subject']}})
    return {'$schema': 'https://json.schemastore.org/sarif-2.1.0.json', 'version': '2.1.0', 'runs': [
        {'tool': {'driver': {'name': 'AuthZProof', 'version': __version__, 'rules': [rules[k] for k in sorted(rules)]}},
         'results': results, 'properties': {'run_id': model['run_id'], 'source_evidence_sha256': model['source_evidence_sha256'],
                                            'passed': model['passed'], 'limitation': LIMITATION}}]}


def junit_report(model):
    summary = model['summary']
    failures = summary['failed_cases'] + summary['blocking_gates']
    root = ET.Element('testsuites', name='AuthZProof synthetic', tests=str(summary['cases'] + summary['blocking_gates']),
                      failures=str(failures), errors='0', skipped='0')
    for job in model['jobs']:
        rows = job['cases']
        suite = ET.SubElement(root, 'testsuite', name=job['engine'] + '.' + job['job_key'], tests=str(len(rows)),
                              failures=str(sum(not row['passed'] for row in rows)), errors='0', skipped='0')
        for row in rows:
            case = ET.SubElement(suite, 'testcase', classname=job['engine'] + '.' + job['job_key'], name=row['case_key'])
            if not row['passed']:
                ET.SubElement(case, 'failure', message='Synthetic assertion mismatch', type='assertion').text = ', '.join(row['reasons'])
    if model['gates']:
        suite = ET.SubElement(root, 'testsuite', name='blocking-gates', tests=str(len(model['gates'])),
                              failures=str(len(model['gates'])), errors='0', skipped='0')
        for gate in model['gates']:
            case = ET.SubElement(suite, 'testcase', classname='authzproof.gate', name=gate['id'])
            ET.SubElement(case, 'failure', message=gate['code'], type='gate').text = gate['subject']
    return ET.tostring(root, encoding='unicode', xml_declaration=True)


def html_report(model):
    esc = lambda value: html.escape(str(value), quote=True)
    counts = ''.join('<li>' + esc(key.replace('_', ' ')) + ': <strong>' + esc(value) + '</strong></li>' for key, value in model['summary'].items())
    details = []
    for job in model['jobs']:
        rows = ''.join('<tr><td><code>' + esc(row['case_key']) + '</code></td><td>' + ('PASS' if row['passed'] else 'FAIL') +
                       '</td><td>' + esc(', '.join(row['reasons'])) + '</td></tr>' for row in job['cases'])
        details.append('<details><summary>' + esc(job['engine']) + ' &middot; ' + esc(job['job_key'][:12]) +
                       ' &middot; ' + ('controls complete' if job['complete_controls'] else 'controls incomplete') +
                       '</summary><table><thead><tr><th>Case key</th><th>Result</th><th>Reasons</th></tr></thead><tbody>' + rows + '</tbody></table></details>')
    gate_rows = ''.join('<li>' + esc(gate['code']) + ' &mdash; ' + esc(gate['subject']) + '</li>' for gate in model['gates'])
    comparison = '' if model['comparison'] is None else '<h2>Baseline comparison</h2><pre>' + esc(json.dumps(model['comparison'], indent=2)) + '</pre>'
    findings = ''.join('<li><code>' + esc(f['id']) + '</code> &mdash; ' + esc(f['reason']) + ' &middot; ' + esc(f['engine']) +
                       ' &middot; OWASP context: ' + esc(', '.join(f['owasp_context']) or 'not mapped') + ' &middot; severity unassessed</li>' for f in model['findings'])
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" '
            'content="default-src \'none\'; style-src \'unsafe-inline\'; base-uri \'none\'; form-action \'none\'">'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><title>AuthZProof offline report</title>'
            '<style>body{font:16px system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#182230;background:#f8fafc} '
            'table{border-collapse:collapse;width:100%;font-size:.9rem}th,td{text-align:left;padding:.5rem;border-bottom:1px solid #ccd5e0} '
            'code,pre,li{overflow-wrap:anywhere}pre{white-space:pre-wrap}details{padding:1rem;background:white;margin:.75rem 0;border:1px solid #ccd5e0}summary{cursor:pointer}</style></head><body>'
            '<h1>AuthZProof offline report</h1><p><strong>' + ('PASS' if model['passed'] else 'BLOCKED') + '</strong></p><p>' + esc(LIMITATION) + '</p>'
            '<p>Run: <code>' + esc(model['run_id']) + '</code></p><p>Evidence SHA-256: <code>' + esc(model['source_evidence_sha256']) +
            '</code></p><h2>Executive summary</h2><ul>' + counts + '</ul><h2>Blocking gates</h2><ul>' + gate_rows +
            '</ul>' + comparison + '<h2>Jobs</h2>' + ''.join(details) + '<h2>Findings</h2><ul>' + findings + '</ul></body></html>')


def render(evidence, format='json', baseline=None):
    if format not in FORMATS or (format == 'evidence' and baseline is not None):
        raise InputError('invalid_report_format')
    model = build_report(evidence, baseline)
    if format == 'html':
        output = html_report(model)
    elif format == 'junit':
        output = junit_report(model)
    else:
        value = sarif_report(model) if format == 'sarif' else verify_evidence(evidence) if format == 'evidence' else model
        output = json.dumps(value, ensure_ascii=True, separators=(',', ':'), sort_keys=True, allow_nan=False)
    if len(output.encode('utf-8')) > MAX_OUTPUT:
        raise InputError('report_size_limit')
    return output, model['passed']


def configure_parser(parser):
    parser.add_argument('--evidence', required=True, type=Path)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--format', choices=FORMATS, default='json')


def execute(args):
    output, passed = render(read_json(args.evidence), args.format, read_json(args.baseline) if args.baseline else None)
    print(output)
    return 0 if passed else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description='Render verified synthetic orchestration evidence offline')
    configure_parser(parser)
    try:
        return execute(parser.parse_args(argv))
    except InputError:
        print('AuthZProof report input or evidence error', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
