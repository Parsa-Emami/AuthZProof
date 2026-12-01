from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from . import authn, mutation, semantic
from .input import InputError, exact_fields, MAX_BYTES, read_json

SDK_VERSION = '1'
ENGINES = ('authn', 'semantic', 'mutation')
MAX_JOBS = 12
MAX_CASES = 1500
HEX = re.compile(r'[0-9a-f]{64}')
REASONS = frozenset(('missing_observation', 'status_mismatch', 'unexpected_resource', 'missing_required_resource',
                     'effect_count_mismatch', 'visible_fields_mismatch', 'changed_fields_mismatch', 'revision_mismatch',
                     'state_mismatch', 'decision_mismatch'))


def digest(value):
    try:
        raw = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('ascii')
    except (ValueError, TypeError, RecursionError) as exc:
        raise InputError('invalid_evidence_json') from exc
    if len(raw) > MAX_BYTES:
        raise InputError('orchestration_size_limit')
    return hashlib.sha256(raw).hexdigest()


def hex_digest(value):
    if not isinstance(value, str) or not HEX.fullmatch(value):
        raise InputError('invalid_digest')
    return value


def lab_manifest(profile='fixed'):
    if profile not in ('fixed', 'vulnerable'):
        raise InputError('invalid_lab_profile')
    return {'version': SDK_VERSION, 'mode': 'synthetic', 'jobs': [
        {'id': 'synthetic-' + engine, 'engine': engine, 'profile': 'fixed' if engine == 'authn' else profile, 'fixture': None}
        for engine in ENGINES]}


def dispatch(job):
    engine, profile, fixture = job['engine'], job['profile'], job['fixture']
    if engine == 'authn':
        return authn.evaluate(fixture) if profile == 'custom' else authn.lab()
    if engine == 'semantic':
        return semantic.evaluate(fixture) if profile == 'custom' else semantic.lab(profile)
    return mutation.evaluate(fixture) if profile == 'custom' else mutation.lab(profile)


def normalize(job, report):
    if report.get('network_requests') is not False or report.get('execution_authorized') is not False:
        raise InputError('unsafe_adapter_result')
    if type(report.get('complete_controls')) is not bool:
        raise InputError('invalid_adapter_coverage')
    rows = []
    for row in report['results']:
        passed = row['passed']
        if type(passed) is not bool:
            raise InputError('invalid_adapter_result')
        case = semantic.identifier(row['case_id'])
        if passed:
            reasons = []
        elif job['engine'] == 'authn':
            reasons = ['decision_mismatch']
        elif job['engine'] == 'mutation':
            reasons = sorted({reason for step in row['steps'] if not step['passed'] for reason in step['reasons']})
        else:
            reasons = sorted(set(row['reasons']))
        rows.append({'case_key': digest([job['id'], job['engine'], case]), 'passed': passed, 'reasons': reasons})
    return {'job_id': job['id'], 'engine': job['engine'], 'input_sha256': digest(job),
            'complete_controls': report['complete_controls'], 'cases': sorted(rows, key=lambda row: row['case_key'])}


def envelope(jobs):
    if not isinstance(jobs, list) or not 1 <= len(jobs) <= MAX_JOBS:
        raise InputError('invalid_job_count')
    seen, total, failed, findings, covered, engines = set(), 0, 0, [], 0, set()
    for job in jobs:
        exact_fields(job, {'job_id', 'engine', 'input_sha256', 'complete_controls', 'cases'}, 'evidence job')
        jid = semantic.identifier(job['job_id'])
        if jid in seen or job['engine'] not in ENGINES or type(job['complete_controls']) is not bool:
            raise InputError('invalid_evidence_job')
        seen.add(jid)
        engines.add(job['engine'])
        hex_digest(job['input_sha256'])
        covered += job['complete_controls']
        cases = job['cases']
        if not isinstance(cases, list) or not cases:
            raise InputError('invalid_evidence_cases')
        keys = set()
        for row in cases:
            exact_fields(row, {'case_key', 'passed', 'reasons'}, 'evidence case')
            key = hex_digest(row['case_key'])
            reasons = row['reasons']
            if (key in keys or type(row['passed']) is not bool or not isinstance(reasons, list) or
                    any(not isinstance(reason, str) or reason not in REASONS for reason in reasons) or
                    reasons != sorted(set(reasons)) or row['passed'] != (not reasons)):
                raise InputError('invalid_evidence_case')
            keys.add(key)
            total += 1
            if total > MAX_CASES:
                raise InputError('case_budget_exceeded')
            failed += not row['passed']
            for reason in reasons:
                findings.append({'id': digest([jid, job['engine'], key, reason]), 'job_id': jid,
                                 'case_key': key, 'reason': reason})
        if cases != sorted(cases, key=lambda row: row['case_key']):
            raise InputError('noncanonical_case_order')
    if jobs != sorted(jobs, key=lambda job: job['job_id']):
        raise InputError('noncanonical_job_order')
    missing = sorted(set(ENGINES) - engines)
    summary = {'jobs': len(jobs), 'total': total, 'passed': total - failed, 'failed': failed,
               'jobs_with_complete_controls': covered, 'missing_engines': missing}
    body = {'version': SDK_VERSION, 'mode': 'synthetic_orchestration', 'network_requests': False,
            'execution_authorized': False, 'run_id': digest([SDK_VERSION, [[j['job_id'], j['engine'], j['input_sha256']] for j in jobs]]),
            'summary': summary, 'passed': failed == 0 and covered == len(jobs) and not missing,
            'jobs': jobs, 'findings': sorted(findings, key=lambda finding: finding['id'])}
    return {**body, 'evidence_sha256': digest(body)}


def run(document):
    digest(document)
    exact_fields(document, {'version', 'mode', 'jobs'}, 'orchestration manifest')
    if document['version'] != SDK_VERSION or document['mode'] != 'synthetic':
        raise InputError('invalid_orchestration_contract')
    jobs = document['jobs']
    if not isinstance(jobs, list) or not 1 <= len(jobs) <= MAX_JOBS:
        raise InputError('invalid_job_count')
    seen = set()
    for job in jobs:
        exact_fields(job, {'id', 'engine', 'profile', 'fixture'}, 'orchestration job')
        jid = semantic.identifier(job['id'])
        if jid in seen or job['engine'] not in ENGINES or job['profile'] not in ('fixed', 'vulnerable', 'custom'):
            raise InputError('invalid_or_duplicate_job')
        seen.add(jid)
        if job['profile'] == 'custom':
            if not isinstance(job['fixture'], dict):
                raise InputError('custom_fixture_required')
        elif job['fixture'] is not None or (job['engine'] == 'authn' and job['profile'] == 'vulnerable'):
            raise InputError('invalid_lab_job')
    reports = []
    for job in sorted(jobs, key=lambda row: row['id']):
        try:
            reports.append(normalize(job, dispatch(job)))
        except InputError as exc:
            raise InputError('invalid_job_fixture_or_result') from exc
    return envelope(reports)


def verify_evidence(report):
    digest(report)
    if not isinstance(report, dict) or 'jobs' not in report or 'evidence_sha256' not in report:
        raise InputError('invalid_evidence')
    expected = envelope(report['jobs'])
    if digest(report) != digest(expected):
        raise InputError('evidence_integrity_mismatch')
    return expected


def compare(baseline, current):
    before, after = verify_evidence(baseline), verify_evidence(current)
    old = {(j['job_id'], j['engine'], row['case_key']): row for j in before['jobs'] for row in j['cases']}
    new = {(j['job_id'], j['engine'], row['case_key']): row for j in after['jobs'] for row in j['cases']}
    old_inputs = {j['job_id']: (j['engine'], j['input_sha256']) for j in before['jobs']}
    new_inputs = {j['job_id']: (j['engine'], j['input_sha256']) for j in after['jobs']}
    changed = sorted(jid for jid in old_inputs.keys() & new_inputs.keys() if old_inputs[jid] != new_inputs[jid])
    common = old.keys() & new.keys()
    def records(keys):
        return [{'job_id': jid, 'engine': engine, 'case_key': key} for jid, engine, key in sorted(keys)]
    regressions = records(key for key in common if old[key]['passed'] and not new[key]['passed'])
    improvements = records(key for key in common if not old[key]['passed'] and new[key]['passed'])
    removed = records(old.keys() - new.keys())
    added = records(new.keys() - old.keys())
    old_findings = {f['id'] for f in before['findings']}
    new_findings = {f['id'] for f in after['findings']}
    return {'version': SDK_VERSION, 'baseline_run_id': before['run_id'], 'current_run_id': after['run_id'],
            'changed_inputs': changed, 'added': added, 'removed': removed, 'regression_candidates': regressions,
            'improvements': improvements, 'new_findings': sorted(new_findings - old_findings),
            'resolved_findings': sorted(old_findings - new_findings),
            'same_inputs': not changed and not added and not removed,
            'passed': after['passed'] and not changed and not added and not removed and not regressions,
            'network_requests': False, 'execution_authorized': False,
            'limitation': 'Structural hashes are not signatures; changed inputs require review; no live security conclusion.'}


def configure_parser(parser):
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--lab', choices=('fixed', 'vulnerable'))
    source.add_argument('--manifest', type=Path)
    source.add_argument('--verify-evidence', type=Path)
    source.add_argument('--compare', nargs=2, type=Path, metavar=('BASELINE', 'CURRENT'))


def execute(args):
    if args.lab:
        report = run(lab_manifest(args.lab))
    elif args.manifest:
        report = run(read_json(args.manifest))
    elif args.verify_evidence:
        report = verify_evidence(read_json(args.verify_evidence))
    else:
        report = compare(*(read_json(path) for path in args.compare))
    print(json.dumps(report, indent=2))
    return 0 if report['passed'] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description='Offline synthetic orchestration and evidence')
    configure_parser(parser)
    try:
        return execute(parser.parse_args(argv))
    except InputError:
        print('AuthZProof orchestration input or evidence error', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
