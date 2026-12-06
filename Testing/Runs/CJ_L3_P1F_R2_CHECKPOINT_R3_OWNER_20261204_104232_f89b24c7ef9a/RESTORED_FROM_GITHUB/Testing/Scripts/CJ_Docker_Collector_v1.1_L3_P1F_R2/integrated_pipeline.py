"""P1-F synthetic orchestration only. No process, network, Docker or live input adapter.
A/B parses fixture replies; C validates independently supplied normalized snapshots;
D compares the two; E retains bounded fingerprints. F binds inventory to each snapshot.
Identical supplied snapshots do not prove capture independence or continuity.
"""
from dataclasses import dataclass
from pathlib import Path
import json
import hashlib
import transport as t
import projection as p
import endpoint_compare as d
import fault_evidence as e

VERSION = '1.1-L3-P1F-R2'
MAIN = 'f0fc485a090478a24e0e22a6f9ce8164d94daa3f'
OPS = tuple(t.Op)
SUCCESS = 'PASS_SCOPED_SYNTHETIC_REVIEW_REQUIRED'

@dataclass(frozen=True)
class Endpoint:
    replies: dict
    snapshot: bytes

class Gate(Exception):
    pass

def need(ok, code):
    if not ok:
        raise Gate(code)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def report():
    return dict(version=VERSION, reviewed_main=MAIN, scope='SYNTHETIC_END_TO_END_ONLY',
                status='BLOCKED', stage='INPUT', primary_error=None, evidence_error=None,
                endpoint_operations=[0, 0], evidence_chain=[], comparison=None,
                historical_semantics_resolved=0, unverified_gates=list(t.GATES),
                normalized_projection_transport='NOT_TESTED_REAL',
                capture_independence='NOT_VERIFIED', intervening_activity='NOT_VERIFIED',
                actual_cli_compatibility='NOT_TESTED', runtime='NOT_EXECUTED',
                baseline_approved=False, execution_authorized=False, release='V1_NO_GO')

def checked_reply_evidence(store, op, expected):
    path = e.inspect_path(store.root / (op.value + '.json'))
    need(path.stat().st_size <= e.MAX_EVIDENCE, 'EVIDENCE_SIZE')
    raw = path.read_bytes()
    need(digest(raw) == expected, 'EVIDENCE_CHAIN_MISMATCH')
    record = json.loads(raw)
    need(record['operation'] == op.value and record['run_id'] == store.run_id
         and record['scope'] == 'SYNTHETIC_ONLY' and record['argv'] == list(t.plan(op))
         and record['status'] == 'PARSED_SYNTHETIC_PENDING_EVIDENCE_VERIFICATION'
         and record['primary_error'] is None and record['raw_output_retained'] is False
         and record['baseline_approved'] is False and record['release'] == 'V1_NO_GO',
         'EVIDENCE_CHAIN_SCHEMA')
    return raw

def match_inventory(values, normalized):
    need(values[t.Op.CONTEXT_SHOW] == normalized['context'] == values[t.Op.CONTEXT_NAME], 'CONTEXT_BINDING')
    need(sorted(values[t.Op.CONTAINER_IDS]) == [r['Id'] for r in normalized['containers']], 'CONTAINER_BINDING')
    need(sorted(values[t.Op.IMAGE_IDS]) == normalized['images'], 'IMAGE_BINDING')
    need(sorted(values[t.Op.VOLUME_NAMES]) == sorted(r['Name'] for r in normalized['volumes']), 'VOLUME_BINDING')
    actual = sorted((r['id'], r['name']) for r in values[t.Op.NETWORK_IDENTITIES])
    expected = sorted((r['Id'], r['Name']) for r in normalized['networks'])
    need(actual == expected, 'NETWORK_BINDING')

def run(parent, first, second, history_first=None, history_second=None):
    """Only supplied synthetic observations; a new run directory on each invocation.
    Report status is returned only after final exclusive write/readback; stored
    candidate summary deliberately says PENDING_FINAL_READBACK, never PASS.
    No raw replies/snapshots or exception messages are printed or stored by F.
    """
    r = report(); final = None; chain = []
    try:
        final = e.EvidenceStore(parent)
        r['run_id'] = final.run_id
        need(type(first) is Endpoint and type(second) is Endpoint, 'ENDPOINT_TYPE')
        for i, item in enumerate((first, second)):
            r['stage'] = 'ENDPOINT_' + str(i + 1) + '_TRANSPORT'
            need(type(item.replies) is dict and set(item.replies) == set(OPS), 'FIXTURE_SET')
            store = e.EvidenceStore(final.root)
            collector = e.EvidenceCollector(store, item.replies)
            values = {}
            for op in OPS:
                outcome = collector.collect(op)
                r['endpoint_operations'][i] += 1
                if outcome.status != 'PARSED_SYNTHETIC_EVIDENCE_VERIFIED':
                    r['primary_error'] = outcome.primary_error or 'EVIDENCE_REQUIRED'
                    r['evidence_error'] = outcome.evidence_error
                    if outcome.evidence_sha256:
                        chain.append((store, op, outcome.evidence_sha256, False))
                    raise Gate('TRANSPORT_OR_EVIDENCE_BLOCKED')
                need(type(outcome.evidence_sha256) is str and len(outcome.evidence_sha256) == 64, 'EVIDENCE_HASH_REQUIRED')
                checked_reply_evidence(store, op, outcome.evidence_sha256)
                chain.append((store, op, outcome.evidence_sha256, True))
                values[op] = outcome.value
            r['stage'] = 'ENDPOINT_' + str(i + 1) + '_PROJECTION'
            normalized = p.project(item.snapshot)
            r['stage'] = 'ENDPOINT_' + str(i + 1) + '_BINDING'
            match_inventory(values, normalized)
        r['stage'] = 'COMPARISON'
        comparison = d.compare(first.snapshot, second.snapshot, history_first, history_second)
        r['comparison'] = comparison
        if comparison['status'] != 'SYNTHETIC_ENDPOINT_MATCH_REVIEW_REQUIRED':
            r['primary_error'] = comparison.get('error', 'COMPARISON_REJECTED')
            raise Gate('COMPARISON_BLOCKED')
        r['stage'] = 'CHAIN_READBACK'
        need(len(chain) == 12 and all(ok for _, _, _, ok in chain), 'EVIDENCE_CHAIN_COUNT')
        for store, op, pin, _ in chain:
            checked_reply_evidence(store, op, pin)
        r['stage'] = 'FINAL_EVIDENCE'
        r['status'] = 'PENDING_FINAL_READBACK'
    except Gate as ex:
        r['primary_error'] = r['primary_error'] or str(ex)
    except t.Blocked:
        r['primary_error'] = r['primary_error'] or 'INHERITED_VALIDATION_BLOCKED'
    except (OSError, e.EvidenceError):
        r['evidence_error'] = r['evidence_error'] or 'EVIDENCE_IO_OR_PATH_BLOCKED'
    except Exception:
        r['primary_error'] = r['primary_error'] or 'UNEXPECTED_SYNTHETIC_ERROR'
    r['evidence_chain'] = [{'endpoint_run': store.run_id, 'operation': op.value, 'sha256': pin,
                            'parsed': ok} for store, op, pin, ok in chain]
    if final is None:
        r['status'] = 'BLOCKED'
        return r
    try:
        pin = final.save('SUMMARY.json', r)
        r['summary_sha256'] = pin
    except Exception:
        r['status'] = 'BLOCKED'
        r['evidence_error'] = r['evidence_error'] or 'FINAL_EVIDENCE_SAVE_BLOCKED'
        r['final_evidence'] = 'NOT_VERIFIED'
        return r
    r['final_evidence'] = 'VERIFIED'
    if r['status'] == 'PENDING_FINAL_READBACK' and r['primary_error'] is None and r['evidence_error'] is None:
        r['status'] = SUCCESS
    else:
        r['status'] = 'BLOCKED'
    return r
