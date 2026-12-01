from __future__ import annotations

import re

from .input import InputError, exact_fields

KINDS = ('BOLA', 'BFLA', 'TENANT')
IDENTIFIER = re.compile(r'synthetic-[a-z0-9][a-z0-9-]{0,59}')
MAX_CASES = 500
MAX_RESOURCES = 100


def identifier(value):
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise InputError('invalid_synthetic_identifier')
    return value


def resources(value):
    if not isinstance(value, list) or len(value) > MAX_RESOURCES:
        raise InputError('invalid_resource_list')
    result = {identifier(item) for item in value}
    if len(result) != len(value):
        raise InputError('duplicate_resource')
    return result


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise InputError('invalid_numeric_value')
    return value


def evaluate(document):
    exact_fields(document, {'version', 'mode', 'cases', 'observations'}, 'semantic fixture')
    if document['version'] != '1' or document['mode'] != 'synthetic':
        raise InputError('unsupported_semantic_contract')
    cases, observations = document['cases'], document['observations']
    if not isinstance(cases, list) or not 1 <= len(cases) <= MAX_CASES:
        raise InputError('invalid_case_count')
    if not isinstance(observations, list) or len(observations) > MAX_CASES:
        raise InputError('invalid_observation_count')
    checked, observed = {}, {}
    for case in cases:
        exact_fields(case, {'id', 'kind', 'allowed', 'status', 'allowed_resources', 'required_resources', 'effect_count'}, 'semantic case')
        cid = identifier(case['id'])
        if cid in checked or case['kind'] not in KINDS or type(case['allowed']) is not bool:
            raise InputError('invalid_or_duplicate_case')
        status = integer(case['status'], 100, 599)
        allowed, required = resources(case['allowed_resources']), resources(case['required_resources'])
        effect = integer(case['effect_count'], 0, 100)
        if not required <= allowed:
            raise InputError('required_resource_not_allowed')
        if case['allowed']:
            if not 200 <= status <= 299:
                raise InputError('invalid_allow_status')
        elif status not in (401, 403, 404) or allowed or required or effect:
            raise InputError('invalid_deny_expectation')
        checked[cid] = (case['kind'], case['allowed'], status, allowed, required, effect)
    for row in observations:
        exact_fields(row, {'case_id', 'status', 'resource_ids', 'effect_count'}, 'synthetic observation')
        cid = identifier(row['case_id'])
        if cid not in checked or cid in observed:
            raise InputError('unknown_or_duplicate_observation')
        observed[cid] = (integer(row['status'], 100, 599), resources(row['resource_ids']), integer(row['effect_count'], 0, 100))
    results = []
    coverage = {kind: {'allow': 0, 'deny': 0, 'passed_allow': 0, 'passed_deny': 0} for kind in KINDS}
    for cid, (kind, allowed, status, permitted, required, effect) in sorted(checked.items()):
        control = 'allow' if allowed else 'deny'
        coverage[kind][control] += 1
        reasons = []
        if cid not in observed:
            reasons.append('missing_observation')
        else:
            actual, returned, actual_effect = observed[cid]
            if actual != status:
                reasons.append('status_mismatch')
            if returned - permitted:
                reasons.append('unexpected_resource')
            if required - returned:
                reasons.append('missing_required_resource')
            if actual_effect != effect:
                reasons.append('effect_count_mismatch')
        if not reasons:
            coverage[kind]['passed_' + control] += 1
        results.append({'case_id': cid, 'kind': kind, 'control': control, 'passed': not reasons, 'reasons': reasons})
    complete = all(row['allow'] and row['deny'] for row in coverage.values())
    failed = sum(not row['passed'] for row in results)
    return {'version': '1', 'mode': 'synthetic_semantics', 'network_requests': False, 'execution_authorized': False,
            'summary': {'total': len(results), 'passed': len(results) - failed, 'failed': failed},
            'complete_controls': complete, 'coverage': coverage, 'results': results,
            'limitation': 'Synthetic resource IDs and effect counts only; no response parsing, actual API testing or security proof.'}


def lab(variant):
    if variant not in ('fixed', 'vulnerable'):
        raise InputError('unknown_lab_variant')
    objects = {'synthetic-object-a': ('a', 'alice'), 'synthetic-object-b': ('a', 'bob'), 'synthetic-object-c': ('b', 'carol')}
    actors = {'alice': ('a', 'member'), 'bob': ('a', 'member'), 'carol': ('b', 'member'), 'admin': ('a', 'admin'), 'empty': ('c', 'member')}
    scenarios = (
        ('owner', 'BOLA', 'alice', 'read', 'synthetic-object-a', True, 200, ['synthetic-object-a'], 0),
        ('peer', 'BOLA', 'alice', 'read', 'synthetic-object-b', False, 404, [], 0),
        ('cross-object', 'BOLA', 'alice', 'read', 'synthetic-object-c', False, 404, [], 0),
        ('admin', 'BFLA', 'admin', 'admin', 'a', True, 200, [], 1),
        ('member', 'BFLA', 'alice', 'admin', 'a', False, 403, [], 0),
        ('cross-admin', 'BFLA', 'admin', 'admin', 'b', False, 403, [], 0),
        ('list-a', 'TENANT', 'alice', 'list', 'a', True, 200, ['synthetic-object-a', 'synthetic-object-b'], 0),
        ('list-b', 'TENANT', 'carol', 'list', 'b', True, 200, ['synthetic-object-c'], 0),
        ('list-empty', 'TENANT', 'empty', 'list', 'c', True, 200, [], 0),
        ('cross-list', 'TENANT', 'alice', 'list', 'b', False, 403, [], 0),
    )
    cases, observations = [], []
    faults = {'synthetic-peer', 'synthetic-member', 'synthetic-list-a', 'synthetic-cross-list'} if variant == 'vulnerable' else set()
    for name, kind, actor, operation, target, allowed, expected_status, expected_ids, expected_effect in scenarios:
        cid = 'synthetic-' + name
        cases.append({'id': cid, 'kind': kind, 'allowed': allowed, 'status': expected_status,
                      'allowed_resources': expected_ids, 'required_resources': expected_ids, 'effect_count': expected_effect})
        tenant, role = actors[actor]
        returned, effect = [], 0
        if operation == 'read':
            allowed_by_lab = objects[target] == (tenant, actor)
            status = 200 if allowed_by_lab else 404
            if allowed_by_lab:
                returned = [target]
        elif operation == 'admin':
            allowed_by_lab = role == 'admin' and tenant == target
            status = 200 if allowed_by_lab else 403
            effect = int(allowed_by_lab)
        else:
            status = 200 if tenant == target else 403
            if status == 200:
                returned = sorted(key for key, (owner_tenant, _) in objects.items() if owner_tenant == tenant)
        if variant == 'vulnerable':
            if name == 'peer':
                returned = [target]
            elif name == 'member':
                effect = 1
            elif name == 'list-a':
                returned.append('synthetic-object-c')
            elif name == 'cross-list':
                status = 200
        observations.append({'case_id': cid, 'status': status, 'resource_ids': returned, 'effect_count': effect})
    report = evaluate({'version': '1', 'mode': 'synthetic', 'cases': cases, 'observations': observations})
    detected = {row['case_id'] for row in report['results'] if not row['passed']}
    universe = {row['id'] for row in cases}
    report['lab'] = {'variant': variant, 'ground_truth_fault_cases': len(faults),
                     'true_positive': len(detected & faults), 'false_positive': len(detected - faults),
                     'false_negative': len(faults - detected), 'true_negative': len(universe - faults - detected),
                     'denominator': len(universe), 'scope': 'hand-authored deterministic synthetic corpus only'}
    return report
