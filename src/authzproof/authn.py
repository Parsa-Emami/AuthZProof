from __future__ import annotations

from .input import InputError, exact_fields
from .semantic import identifier, integer

MAX_ROWS = 500
MAX_TIME = 4102444800
MAX_LIFETIME = 3600
KINDS = ('access', 'id')


def ids(value, limit=32):
    if not isinstance(value, list) or len(value) > limit:
        raise InputError('invalid_claim_list')
    result = {identifier(item) for item in value}
    if len(result) != len(value):
        raise InputError('duplicate_claim')
    return result


def optional_id(value):
    return None if value is None else identifier(value)


def timestamp(value):
    return integer(value, 0, MAX_TIME)


def table(rows, fields):
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ROWS:
        raise InputError('invalid_authn_row_count')
    result = {}
    for row in rows:
        exact_fields(row, fields, 'synthetic authn row')
        key = identifier(row['id'])
        if key in result:
            raise InputError('duplicate_authn_id')
        result[key] = row
    return result


def evaluate(document):
    exact_fields(document, {'version', 'mode', 'personas', 'tokens', 'cases'}, 'synthetic authn fixture')
    if document['version'] != '1' or document['mode'] != 'synthetic':
        raise InputError('unsupported_authn_contract')
    personas = table(document['personas'], {'id', 'subject'})
    tokens = table(document['tokens'], {'id', 'kind', 'issuer', 'audiences', 'subject', 'scopes', 'iat', 'nbf', 'exp', 'revoked_at', 'nonce', 'signature_ok'})
    cases = table(document['cases'], {'id', 'persona_id', 'token_id', 'purpose', 'issuer', 'audience', 'required_scopes', 'nonce', 'now', 'expected_allowed'})
    subjects = set()
    for persona in personas.values():
        subject = identifier(persona['subject'])
        if subject in subjects:
            raise InputError('duplicate_persona_subject')
        subjects.add(subject)
    for token in tokens.values():
        if token['kind'] not in KINDS or type(token['signature_ok']) is not bool:
            raise InputError('invalid_token_metadata')
        identifier(token['issuer'])
        identifier(token['subject'])
        ids(token['audiences'], 16)
        ids(token['scopes'])
        optional_id(token['nonce'])
        for field in ('iat', 'nbf', 'exp'):
            timestamp(token[field])
        if token['revoked_at'] is not None:
            timestamp(token['revoked_at'])
    results = []
    coverage = {kind: {'allow': 0, 'deny': 0, 'passed_allow': 0, 'passed_deny': 0} for kind in KINDS}
    for cid, case in sorted(cases.items()):
        purpose = case['purpose']
        if purpose not in KINDS or type(case['expected_allowed']) is not bool:
            raise InputError('invalid_authn_case')
        persona = personas.get(identifier(case['persona_id']))
        token = tokens.get(identifier(case['token_id']))
        if persona is None or token is None:
            raise InputError('unknown_authn_reference')
        issuer, audience = identifier(case['issuer']), identifier(case['audience'])
        required = ids(case['required_scopes'])
        nonce = optional_id(case['nonce'])
        now = timestamp(case['now'])
        if (purpose == 'id' and (required or nonce is None)) or (purpose == 'access' and nonce is not None):
            raise InputError('invalid_purpose_expectation')
        reasons = []
        if not token['signature_ok']:
            reasons.append('simulated_signature_invalid')
        if token['kind'] != purpose:
            reasons.append('wrong_token_kind')
        if token['issuer'] != issuer:
            reasons.append('issuer_mismatch')
        if set(token['audiences']) != {audience}:
            reasons.append('audience_mismatch')
        if token['subject'] != persona['subject']:
            reasons.append('subject_mismatch')
        iat, nbf, exp = (token[field] for field in ('iat', 'nbf', 'exp'))
        if not iat <= nbf < exp or not 0 < exp - iat <= MAX_LIFETIME:
            reasons.append('invalid_lifetime')
        if now < iat:
            reasons.append('issued_in_future')
        if now < nbf:
            reasons.append('not_yet_valid')
        if now >= exp:
            reasons.append('expired')
        if token['revoked_at'] is not None and now >= token['revoked_at']:
            reasons.append('revoked')
        if purpose == 'access':
            if not required <= set(token['scopes']):
                reasons.append('missing_scope')
            if token['nonce'] is not None:
                reasons.append('unexpected_nonce')
        else:
            if token['nonce'] != nonce:
                reasons.append('nonce_mismatch')
            if token['scopes']:
                reasons.append('id_token_scopes_not_supported')
        allowed = not reasons
        expected = case['expected_allowed']
        control = 'allow' if expected else 'deny'
        passed = allowed == expected
        coverage[purpose][control] += 1
        if passed:
            coverage[purpose]['passed_' + control] += 1
        results.append({'case_id': cid, 'purpose': purpose, 'expected_allowed': expected, 'simulated_allowed': allowed, 'passed': passed, 'reasons': reasons})
    failed = sum(not row['passed'] for row in results)
    return {'version': '1', 'mode': 'synthetic_authn_contract', 'network_requests': False, 'execution_authorized': False,
            'cryptographic_verification': False, 'summary': {'total': len(results), 'passed': len(results) - failed, 'failed': failed},
            'complete_controls': all(row['allow'] and row['deny'] for row in coverage.values()), 'coverage': coverage, 'results': results,
            'limitation': 'Synthetic claim metadata only; no JWT parsing, signature verification, issuer, token issuance or actual authentication.'}


def lab_fixture():
    def sid(name):
        return 'synthetic-' + name

    common = {'kind': 'access', 'issuer': sid('issuer'), 'audiences': [sid('api')], 'subject': sid('alice-subject'),
              'scopes': [sid('read')], 'iat': 100, 'nbf': 100, 'exp': 200, 'revoked_at': None, 'nonce': None, 'signature_ok': True}
    tokens = []
    cases = []

    def add(name, changes=None):
        tokens.append({'id': sid(name), **common, **(changes or {})})

    def case(name, token, expected, **changes):
        cases.append({'id': sid(name), 'persona_id': sid('alice'), 'token_id': sid(token), 'purpose': 'access',
                      'issuer': sid('issuer'), 'audience': sid('api'), 'required_scopes': [sid('read')],
                      'nonce': None, 'now': 150, 'expected_allowed': expected, **changes})

    add('access')
    add('wrong-issuer', {'issuer': sid('other-issuer')})
    add('wrong-audience', {'audiences': [sid('other-api')]})
    add('multiple-audiences', {'audiences': [sid('api'), sid('other-api')]})
    add('wrong-subject', {'subject': sid('bob-subject')})
    add('no-scope', {'scopes': []})
    add('bad-signature', {'signature_ok': False})
    add('old', {'revoked_at': 160})
    add('replacement', {'iat': 160, 'nbf': 160, 'exp': 260})
    add('bad-lifetime', {'exp': 4000})
    add('id', {'kind': 'id', 'audiences': [sid('client')], 'scopes': [], 'nonce': sid('nonce')})
    add('id-no-nonce', {'kind': 'id', 'audiences': [sid('client')], 'scopes': []})
    case('valid-access', 'access', True)
    case('at-issue', 'access', True, now=100)
    case('at-expiry', 'access', False, now=200)
    case('before-issue', 'access', False, now=99)
    for name in ('wrong-issuer', 'wrong-audience', 'multiple-audiences', 'wrong-subject', 'no-scope', 'bad-signature', 'bad-lifetime'):
        case(name, name, False)
    case('before-revocation', 'old', True, now=159)
    case('at-revocation', 'old', False, now=160)
    case('replacement-valid', 'replacement', True, now=160)
    case('id-as-access', 'id', False)
    id_context = {'purpose': 'id', 'audience': sid('client'), 'required_scopes': [], 'nonce': sid('nonce')}
    case('valid-id', 'id', True, **id_context)
    case('wrong-nonce', 'id', False, **{**id_context, 'nonce': sid('other-nonce')})
    case('missing-nonce', 'id-no-nonce', False, **id_context)
    case('access-as-id', 'access', False, **id_context)
    return {'version': '1', 'mode': 'synthetic', 'personas': [{'id': sid('alice'), 'subject': sid('alice-subject')}], 'tokens': tokens, 'cases': cases}


def lab():
    return evaluate(lab_fixture())
