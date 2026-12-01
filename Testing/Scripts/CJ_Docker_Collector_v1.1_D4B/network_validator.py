"""CJ-NET-VALIDATOR 1.0. Offline only; never invokes Docker or Git.
New method, NOT the historical D4-R3-R2 Canonical-Json method.
"""
import hashlib
import json
import re

VERSION = '1.0'
METHOD = 'CJ-NET-CANON-1'
HEX = re.compile(r'[0-9a-f]{64}\Z')

class Invalid(ValueError):
    pass

def need(condition, code):
    if not condition:
        raise Invalid(code)

def object_pairs(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, 'DUPLICATE_JSON_KEY')
        result[key] = value
    return result

def reject_number(value):
    raise Invalid('UNSUPPORTED_NONINTEGER_NUMBER')

def parse(text):
    return json.loads(text, object_pairs_hook=object_pairs,
                      parse_float=reject_number, parse_constant=reject_number)

def canonical(value):
    # Objects sorted by Unicode code point, arrays retain order, ASCII JSON
    # escapes, no whitespace, integer/bool/null/string only. No implicit coercion.
    def validate(v):
        if v is None or type(v) in (bool, int, str):
            return
        if type(v) is list:
            for x in v: validate(x)
            return
        need(type(v) is dict, 'UNSUPPORTED_JSON_TYPE')
        for k, x in v.items():
            need(type(k) is str, 'NONSTRING_KEY')
            validate(x)
    validate(value)
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(',', ':'), allow_nan=False).encode('ascii')

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def id_ok(value):
    return type(value) is str and HEX.fullmatch(value) is not None

def ids(values):
    need(type(values) is list and all(id_ok(x) for x in values), 'BAD_ID_LIST')
    need(len(set(values)) == len(values), 'DUPLICATE_ID')
    return set(values)

def registry_contract(reg):
    """Read historical keys for diagnosis only; never change registry."""
    n = reg['network_baseline']
    rec = reg['records']
    need(n['status'] == 'BLOCKED_PENDING_HISTORICAL_CONFIG_REVIEW', 'WRONG_GATE')
    keys = n['active_keys']
    need(type(keys) is list and len(keys) == 10 and len(set(keys)) == 10,
         'BAD_HISTORICAL_KEY_SET')
    old_key = n['precheck_20261201']['d1']['removed_key']
    new_key = n['precheck_20261201']['d1']['observed_added_key']
    need(old_key in keys and new_key not in keys, 'BAD_BRIDGE_KEYS')
    need(n['precheck_20261201']['d1']['approved'] is False, 'UNEXPECTED_APPROVAL')
    def pin(key, status):
        r = rec[key]
        need(r['type'] == 'NETWORK_ID' and r['status'] == status, 'BAD_PIN:' + key)
        need(id_ok(r['value']) and type(r['object']) is str and r['object'], 'BAD_PIN_VALUE:' + key)
        return r['value'], r['object']
    old_id, old_name = pin(old_key, 'REFERENCE_CURRENT_RECHECK_REQUIRED')
    new_id, new_name = pin(new_key, 'OBSERVED_UNAPPROVED')
    need(old_name == new_name == 'bridge' and old_id != new_id, 'BAD_BRIDGE_PIN')
    expected = {}
    for key in keys:
        if key == old_key: continue
        ident, name = pin(key, 'REFERENCE_CURRENT_RECHECK_REQUIRED')
        need(ident not in expected and name not in expected.values() and name != 'bridge', 'DUPLICATE_PROTECTED_PIN')
        expected[ident] = name
    need(old_id not in expected and new_id not in expected and len(expected) == 9, 'BAD_PROTECTED_SET')
    expected[new_id] = 'bridge'
    return expected, old_id, new_id

def validate_snapshot(snapshot, expected, bridge_id):
    need(type(snapshot) is dict, 'BAD_SNAPSHOT')
    actual = ids(snapshot['ids'])
    need(actual == set(expected), 'NETWORK_ID_SET_MISMATCH')
    named = snapshot['named']
    need(type(named) is list and all(type(x) is dict for x in named), 'BAD_NAMED_LIST')
    need(ids([x['id'] for x in named]) == actual, 'DUAL_LIST_MISMATCH')
    need({x['id']: x['name'] for x in named} == expected, 'NETWORK_NAME_MISMATCH')
    inspected = snapshot['inspect']
    need(type(inspected) is list and all(type(x) is dict for x in inspected), 'BAD_INSPECT_LIST')
    need(ids([x['Id'] for x in inspected]) == actual, 'INSPECT_ID_SET_MISMATCH')
    result = {}
    for obj in inspected:
        ident = obj['Id']
        need(obj['Name'] == expected[ident], 'INSPECT_NAME_MISMATCH')
        need(type(obj['Created']) is str and bool(obj['Created']), 'MISSING_CREATION_METADATA')
        need(type(obj['Driver']) is str and bool(obj['Driver']), 'BAD_DRIVER')
        need(type(obj['Scope']) is str and bool(obj['Scope']), 'BAD_SCOPE')
        need(type(obj['Internal']) is bool, 'BAD_INTERNAL_FLAG')
        need(type(obj['Containers']) is dict and len(obj['Containers']) == 0, 'NONEMPTY_OR_UNKNOWN_MEMBERS')
        need(type(obj['Options']) is dict and type(obj['IPAM']) is dict, 'MISSING_CONFIG')
        if ident == bridge_id:
            need(obj['Driver'] == 'bridge' and obj['Scope'] == 'local' and obj['Internal'] is False, 'DEFAULT_BRIDGE_ATTRIBUTES')
            need(obj['Options'].get('com.docker.network.bridge.default_bridge') == 'true', 'DEFAULT_BRIDGE_FLAG')
        projection = {k:v for k,v in obj.items() if k not in ('Id', 'Created')}
        result[ident] = {'name': obj['Name'], 'full_sha256': digest(obj),
                         'config_sha256': digest(projection),
                         'options_sha256': digest(obj['Options']),
                         'ipam_sha256': digest(obj['IPAM'])}
    return result

def evaluate(reg, before, after):
    """Return candidate evidence; cannot approve or assert historical equivalence."""
    expected, old_id, bridge_id = registry_contract(reg)
    a = validate_snapshot(before, expected, bridge_id)
    b = validate_snapshot(after, expected, bridge_id)
    need(a == b, 'SNAPSHOT_METADATA_CHANGED')
    return {'status': 'CANDIDATE_EVIDENCE_ONLY', 'method': METHOD,
            'version': VERSION, 'network_count': len(a), 'protected_ids_match': True,
            'prior_bridge': old_id, 'candidate_bridge': bridge_id,
            'historical_config_hash_match': 'NOT_TESTED', 'baseline_approved': False,
            'execution_authorized': False, 'root_cause': 'UNKNOWN', 'networks': a}
