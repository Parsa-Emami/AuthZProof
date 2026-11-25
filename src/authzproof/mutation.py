from __future__ import annotations

import re

from .input import InputError, exact_fields

ID = re.compile(r'synthetic-[a-z0-9][a-z0-9-]{0,59}')
KINDS = ('PROPERTY', 'MASS_ASSIGNMENT', 'REPLAY')
MAX_CASES = 100
MAX_STEPS = 100
MAX_TOTAL_STEPS = 1000
MAX_FIELDS = 32
MAX_ACTORS = 16


def identifier(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise InputError('invalid_synthetic_identifier')
    return value


def number(value, maximum=MAX_STEPS):
    if type(value) is not int or not 0 <= value <= maximum:
        raise InputError('invalid_synthetic_integer')
    return value


def field_set(value, known):
    if not isinstance(value, list) or len(value) > MAX_FIELDS:
        raise InputError('invalid_field_list')
    result = {identifier(item) for item in value}
    if len(result) != len(value) or not result <= known:
        raise InputError('duplicate_or_unknown_field')
    return result


def values(value):
    if not isinstance(value, dict) or len(value) > MAX_FIELDS:
        raise InputError('invalid_field_map')
    return {identifier(key): number(item, 1000000) for key, item in value.items()}


def expectation(value, known):
    exact_fields(value, {'status', 'visible', 'changed', 'revision', 'effects', 'state'}, 'mutation expectation')
    if type(value['status']) is not int or value['status'] not in (200, 403, 409):
        raise InputError('invalid_expected_status')
    visible = field_set(value['visible'], known)
    changed = field_set(value['changed'], known)
    if value['status'] != 200 and (visible or changed):
        raise InputError('invalid_denied_expectation')
    state = values(value['state'])
    if set(state) != known:
        raise InputError('invalid_expected_state')
    return value['status'], visible, changed, number(value['revision']), number(value['effects']), state


def validate(document):
    exact_fields(document, {'version', 'mode', 'mutation_consent', 'cases'}, 'mutation fixture')
    if document['version'] != '1' or document['mode'] != 'synthetic' or type(document['mutation_consent']) is not bool:
        raise InputError('invalid_mutation_contract')
    cases = document['cases']
    if not isinstance(cases, list) or not 1 <= len(cases) <= MAX_CASES:
        raise InputError('invalid_case_count')
    checked, total = {}, 0
    for case in cases:
        exact_fields(case, {'id', 'kind', 'initial', 'actors', 'steps'}, 'mutation case')
        cid = identifier(case['id'])
        if cid in checked or case['kind'] not in KINDS:
            raise InputError('invalid_or_duplicate_case')
        initial = values(case['initial'])
        if not initial:
            raise InputError('empty_initial_state')
        known = set(initial)
        actors = case['actors']
        if not isinstance(actors, dict) or not 1 <= len(actors) <= MAX_ACTORS:
            raise InputError('invalid_actors')
        permissions = {}
        for actor, policy in actors.items():
            exact_fields(policy, {'read', 'write'}, 'actor policy')
            permissions[identifier(actor)] = (field_set(policy['read'], known), field_set(policy['write'], known))
        steps = case['steps']
        if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_STEPS:
            raise InputError('invalid_step_count')
        total += len(steps)
        if total > MAX_TOTAL_STEPS:
            raise InputError('step_budget_exceeded')
        normalized = []
        for step in steps:
            exact_fields(step, {'actor', 'action', 'fields', 'revision', 'key', 'expected'}, 'mutation step')
            actor = identifier(step['actor'])
            if actor not in permissions:
                raise InputError('unknown_actor')
            payload = values(step['fields'])
            expected = expectation(step['expected'], known)
            if step['action'] == 'read':
                if payload or step['revision'] is not None or step['key'] is not None or expected[2]:
                    raise InputError('invalid_read_step')
                revision = key = None
            elif step['action'] == 'write':
                if not document['mutation_consent'] or not payload or expected[1]:
                    raise InputError('mutation_consent_or_step_invalid')
                revision, key = number(step['revision']), identifier(step['key'])
            else:
                raise InputError('unknown_action')
            normalized.append((actor, step['action'], payload, revision, key, expected))
        checked[cid] = (case['kind'], initial, permissions, normalized)
    return checked


def run_case(initial, permissions, steps, fault=None):
    state, cache = dict(initial), {}
    revision = effects = 0
    results = []
    for index, (actor, action, payload, version, key, expected) in enumerate(steps, 1):
        readable, writable = permissions[actor]
        status, visible, changed = 200, set(), set()
        if action == 'read':
            visible = set(state) if fault == 'exposure' else set(state) & readable
        elif not set(payload) <= writable and fault != 'mass_assignment':
            status = 403
        elif not set(payload) <= set(initial):
            status = 403
        else:
            scoped_key = (actor, key)
            fingerprint = (version, tuple(sorted(payload.items())))
            if scoped_key in cache and fault != 'duplicate_effect':
                if cache[scoped_key] != fingerprint:
                    status = 409
            elif version != revision and fault not in ('stale_write', 'duplicate_effect'):
                status = 409
            else:
                changed = {name for name, value in payload.items() if state[name] != value}
                if changed or fault == 'duplicate_effect':
                    state.update(payload)
                    revision += 1
                    effects += 1
                cache[scoped_key] = fingerprint
        observed = (status, visible, changed, revision, effects, state)
        reasons = [reason for actual, wanted, reason in zip(observed, expected,
                   ('status_mismatch', 'visible_fields_mismatch', 'changed_fields_mismatch', 'revision_mismatch', 'effect_count_mismatch', 'state_mismatch')) if actual != wanted]
        results.append({'step': index, 'passed': not reasons, 'reasons': reasons})
    return results


def _evaluate(document, faults):
    checked = validate(document)
    coverage = {kind: {'success_controls': 0, 'rejection_controls': 0} for kind in KINDS}
    results = []
    for cid, (kind, initial, permissions, steps) in sorted(checked.items()):
        for step in steps:
            coverage[kind]['success_controls' if step[-1][0] == 200 else 'rejection_controls'] += 1
        rows = run_case(initial, permissions, steps, faults.get(cid))
        results.append({'case_id': cid, 'kind': kind, 'passed': all(row['passed'] for row in rows), 'steps': rows})
    failed = sum(not row['passed'] for row in results)
    step_total = sum(len(row['steps']) for row in results)
    step_failed = sum(not step['passed'] for row in results for step in row['steps'])
    return {'version': '1', 'mode': 'synthetic_mutation', 'network_requests': False, 'execution_authorized': False,
            'persistent_changes': False, 'summary': {'total': len(results), 'passed': len(results) - failed, 'failed': failed,
            'steps': step_total, 'failed_steps': step_failed}, 'coverage': coverage,
            'complete_controls': all(row['success_controls'] and row['rejection_controls'] for row in coverage.values()),
            'results': results, 'limitation': 'In-memory serial schedule only; no real API, database, concurrent execution or security proof.'}


def evaluate(document):
    return _evaluate(document, {})


def lab_document():
    public, private = 'synthetic-public', 'synthetic-private'
    member, admin = 'synthetic-member', 'synthetic-admin'
    def step(actor, action, status, visible=(), changed=(), revision=0, effects=0, payload=None, base=None, key=None, state=(0, 0)):
        return {'actor': actor, 'action': action, 'fields': {} if payload is None else payload,
                'revision': base, 'key': key, 'expected': {'status': status, 'visible': list(visible),
                'changed': list(changed), 'revision': revision, 'effects': effects, 'state': {public: state[0], private: state[1]}}}
    def case(name, kind, steps):
        return {'id': 'synthetic-' + name, 'kind': kind, 'initial': {public: 0, private: 0},
                'actors': {member: {'read': [public], 'write': [public]}, admin: {'read': [public, private], 'write': [public, private]}}, 'steps': steps}
    def write(actor, key, base, payload, status, changed=(), revision=0, effects=0, state=(0, 0)):
        return step(actor, 'write', status, changed=changed, revision=revision, effects=effects,
                    payload=payload, base=base, key='synthetic-' + key, state=state)
    cases = [
        case('field-access', 'PROPERTY', [step(member, 'read', 200, [public]), step(admin, 'read', 200, [public, private]), write(member, 'denied', 0, {private: 1}, 403)]),
        case('mixed-write', 'MASS_ASSIGNMENT', [write(member, 'mixed', 0, {public: 1, private: 1}, 403), write(member, 'valid', 0, {public: 1}, 200, [public], 1, 1, (1, 0)), step(admin, 'read', 200, [public, private], revision=1, effects=1, state=(1, 0))]),
        case('unknown-field', 'MASS_ASSIGNMENT', [write(admin, 'unknown', 0, {'synthetic-unknown': 1}, 403), write(admin, 'known', 0, {private: 2}, 200, [private], 1, 1, (0, 2))]),
        case('repeat', 'REPLAY', [write(member, 'same', 0, {public: 1}, 200, [public], 1, 1, (1, 0)), write(member, 'same', 0, {public: 1}, 200, [], 1, 1, (1, 0)), write(member, 'same', 0, {public: 2}, 409, [], 1, 1, (1, 0))]),
        case('stale', 'REPLAY', [write(member, 'first', 0, {public: 1}, 200, [public], 1, 1, (1, 0)), write(admin, 'second', 0, {private: 2}, 409, [], 1, 1, (1, 0)), write(admin, 'second', 1, {private: 2}, 200, [private], 2, 2, (1, 2))]),
        case('actor-key', 'REPLAY', [write(member, 'shared', 0, {public: 1}, 200, [public], 1, 1, (1, 0)), write(admin, 'shared', 1, {private: 2}, 200, [private], 2, 2, (1, 2))]),
        case('noop', 'REPLAY', [write(member, 'noop', 0, {public: 0}, 200), write(member, 'noop', 0, {public: 0}, 200), write(member, 'noop', 0, {public: 1}, 409)]),
    ]
    return {'version': '1', 'mode': 'synthetic', 'mutation_consent': True, 'cases': cases}


def lab(variant):
    if variant not in ('fixed', 'vulnerable'):
        raise InputError('unknown_lab_variant')
    faults = {} if variant == 'fixed' else {'synthetic-field-access': 'exposure', 'synthetic-mixed-write': 'mass_assignment',
                                             'synthetic-repeat': 'duplicate_effect', 'synthetic-stale': 'stale_write'}
    report = _evaluate(lab_document(), faults)
    detected = {row['case_id'] for row in report['results'] if not row['passed']}
    truth = set(faults)
    universe = {row['case_id'] for row in report['results']}
    report['lab'] = {'variant': variant, 'true_positive': len(detected & truth), 'false_positive': len(detected - truth),
                     'false_negative': len(truth - detected), 'true_negative': len(universe - truth - detected),
                     'denominator': len(universe), 'scope': 'hand-authored synthetic case corpus only'}
    return report
