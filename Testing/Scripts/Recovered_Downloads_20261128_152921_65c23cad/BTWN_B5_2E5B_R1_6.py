"""CoupleJudge B5.2E5B-R1.6: freeze cancelled-history baseline, diagnostic only.
Run on the existing Windows local test host. No business-source or DB writes.
"""
import ast
import copy
import hashlib
import json
import os
import sys
import textwrap
import types
from collections import Counter
from pathlib import Path

ROOT = Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
SOURCE_NAME = 'BTWN_B5_2E5B_20261127_202411_ec0a2a77.py'
SOURCE_SHA = 'f50e062598a5a02617ecf0c7665aee6066586bac632254b058d61ff820bdf95f'
R2_RUN = 'B5_2E5B_R1_4_R2_20261127_203649_7acad48a'
TABLES = ('couple_unlink_requests', 'couple_lifecycle_events', 'couple_operation_idempotency')
KEY = '__R16_BASELINE__'
DELTAS = dict(auth_sessions=10, compromise_records=0, couple_invites=1,
              couple_lifecycle_events=2, couple_operation_idempotency=2,
              couple_unlink_requests=1, couples=1, current_couple_memberships=2,
              decision_constraints=0, decisions=2, notifications=0,
              outcome_review_archives=0, outcome_reviews=0, outcome_revisions=0, users=2)
PENDING_FALSE = {'PENDING_STATUS', 'PENDING_SLOT', 'NO_RESPONSE', 'VERSION_ZERO', 'ONE_LIFECYCLE', 'ONE_IDEMPOTENCY'}
PENDING_TRUE = {'ONE_REQUEST', 'REQUESTER_A', 'RESPONDER_B', 'VALID_EXPIRY'}
SCOPE_FALSE = {'RELATION_AND_COUNTS', 'PENDING_CHECK_SCHEMA'}
SCOPE_TRUE = set('TWO_DISTINCT_CASES ACTUAL_TITLES A_CREATOR B_CREATOR BOTH_ACCEPTED RESPONSE_TIMESTAMPS BOTH_CREATED NO_PROPOSALS RELATION_NONEMPTY GLOBAL_SESSION_COUNT SESSION_COUNTS PHONE_FRESH_AFTER_EXPOSURE ROW_COUNT_MATCH ALL_ACTIVE_IDS_PRESENT HEALTHY_A_HISTORY EXACT_B_HISTORY USER_SCOPE_PRESENT ACTIVE_OWNER_MATCH FINGERPRINT_TABLE_SET EXACT_E4_SESSIONS BOTH_ACTIVE REQUEST_KEY_PRESENT'.split())
SESSION = dict(total=5, active=1, revoked=4, expired_unrevoked=0)
CREATED = '2026-11-27 20:20:15'
CANCELLED = '2026-11-27 20:20:32'
EXPIRES = '2026-11-30 20:20:15'
EXPECTED_DIAG = {
    'requests': [dict(request_reference='CURRENT_REQUEST', requester='A', responder='B', status='cancelled', pending_slot=None, version=1, created_at=CREATED, responded_at=CANCELLED, expires_at=EXPIRES)],
    'lifecycle_events': [dict(actor='A', event_type='unlink_cancelled', request_reference='CURRENT_REQUEST', timestamp=CANCELLED), dict(actor='A', event_type='unlink_requested', request_reference='CURRENT_REQUEST', timestamp=CREATED)],
    'idempotency_operations': [dict(actor='A', operation='cancel', result_status='cancelled', request_reference='CURRENT_REQUEST', timestamp=CANCELLED), dict(actor='A', operation='create_request', result_status='pending', request_reference='CURRENT_REQUEST', timestamp=CREATED)],
    'couple_status': 'active', 'request_count': 1, 'lifecycle_count': 2, 'idempotency_count': 2,
    'event_timestamp_column': 'occurred_at', 'operation_timestamp_column': 'created_at'
}

def require(ok, msg):
    if not ok:
        raise RuntimeError(msg)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode('utf-8')

def is_sha(value):
    return isinstance(value, str) and len(value) == 64 and all(c in '0123456789abcdef' for c in value)

def shape_checks(obj, yes, no):
    return isinstance(obj, dict) and set(obj) == yes | no and all(obj[k] is True for k in yes) and all(obj[k] is False for k in no)

def evidence(root):
    path = root / 'Testing' / 'Runs' / R2_RUN / 'RESULTS.json'
    raw = path.read_bytes()
    r = json.loads(raw)
    for key, expected in {
        'STATUS':'PASS', 'R1_4_R2_GATE':'PASS', 'B5_2E5B_GATE':'NOT_REVALIDATED',
        'DIAGNOSTIC_ONLY':'YES', 'FORMAL_E5B_GATE_CREATED':'NO', 'SOURCE_FILE_MODIFIED_BY_SCRIPT':'NO',
        'DB_PROJECTION_STABLE':'PASS', 'CONTAINERS_UNCHANGED':'PASS', 'SERVE_UNCHANGED':'PASS',
        'DB_WRITES':'NO', 'PRODUCTION_ACCESS':'NO', 'RELEASE_GATE':'V1_NO_GO', 'EXIT_CODE':0,
        'PENDING_VALIDATION_OBSERVED':'FAIL', 'TABLE_COUNT_DELTAS':DELTAS,
        'UNLINK_DIAGNOSTIC':EXPECTED_DIAG, 'SESSION_COUNTS':{'A':SESSION,'B':SESSION}
    }.items():
        require(r.get(key) == expected, 'R2_EVIDENCE_MISMATCH_' + key)
    require(shape_checks(r.get('PENDING_CHECKS'), PENDING_TRUE, PENDING_FALSE), 'R2_PENDING_CHECKS_MISMATCH')
    require(shape_checks(r.get('SCOPE_CHECKS'), SCOPE_TRUE, SCOPE_FALSE), 'R2_SCOPE_CHECKS_MISMATCH')
    return path, sha(raw)

# This code runs inside the ORIGINAL read-only probe, after its request lookup.
# Only fixed, allowlisted SQL is used. No raw account IDs or raw rows are emitted.
ADDITION = r'''
def r16_role(x):
    return 'A' if x == uids[0] else 'B' if x == uids[1] else 'SYSTEM_OR_NULL' if x is None else 'OTHER'
def r16_ref(x):
    return 'NO_REQUEST_REFERENCE' if x is None else 'CURRENT_REQUEST' if rid is not None and x == rid else 'OTHER_REQUEST'
def r16_time(x):
    return None if x is None else str(x)
def r16_label(x):
    s = str(x) if x is not None else None
    return s if s is None or re.fullmatch(r'[A-Za-z0-9_-]{1,64}', s) else 'REDACTED'
def r16_sorted(rows):
    return sorted(rows, key=lambda x: json.dumps(x, sort_keys=True))
def r16_row_strings(rows):
    return sorted(json.dumps(row, default=str, ensure_ascii=True) for row in rows)
def r16_hash(s):
    return hashlib.sha256(s.encode()).hexdigest()
q.execute('SELECT status FROM couples WHERE couple_id=%s', (cid,))
r16_rel = q.fetchall()
q.execute('SELECT request_id,requester_user_id,responder_user_id,status,pending_slot,version,created_at,responded_at,expires_at FROM couple_unlink_requests WHERE couple_id=%s', (cid,))
r16_req = [dict(request_reference=r16_ref(z[0]), requester=r16_role(z[1]), responder=r16_role(z[2]), status=r16_label(z[3]), pending_slot=None if z[4] is None else int(z[4]), version=int(z[5]), created_at=r16_time(z[6]), responded_at=r16_time(z[7]), expires_at=r16_time(z[8])) for z in q.fetchall()]
q.execute('SELECT actor_user_id,event_type,request_id,occurred_at FROM couple_lifecycle_events WHERE couple_id=%s', (cid,))
r16_events = [dict(actor=r16_role(z[0]), event_type=r16_label(z[1]), request_reference=r16_ref(z[2]), timestamp=r16_time(z[3])) for z in q.fetchall()]
q.execute('SELECT actor_user_id,operation,result_status,result_request_id,created_at FROM couple_operation_idempotency WHERE couple_id=%s', (cid,))
r16_ops = [dict(actor=r16_role(z[0]), operation=r16_label(z[1]), result_status=r16_label(z[2]), request_reference=r16_ref(z[3]), timestamp=r16_time(z[4])) for z in q.fetchall()]
r16_diag = dict(requests=r16_sorted(r16_req), lifecycle_events=r16_sorted(r16_events), idempotency_operations=r16_sorted(r16_ops), couple_status=r16_label(r16_rel[0][0]) if len(r16_rel)==1 else 'RELATION_COUNT_MISMATCH', request_count=len(r16_req), lifecycle_count=len(r16_events), idempotency_count=len(r16_ops), event_timestamp_column='occurred_at', operation_timestamp_column='created_at')
r16_global = {}; r16_scoped = {}; r16_fingerprints = {}
for r16_table in ('couple_unlink_requests','couple_lifecycle_events','couple_operation_idempotency'):
    q.execute('SELECT * FROM `' + r16_table + '`')
    r16_rows = r16_row_strings(q.fetchall())
    r16_global[r16_table] = sorted(r16_hash(s) for s in r16_rows)
    r16_fingerprints[r16_table] = r16_hash(json.dumps(r16_rows))
    q.execute('SELECT * FROM `' + r16_table + '` WHERE couple_id=%s', (cid,))
    r16_scoped[r16_table] = sorted(r16_hash(s) for s in r16_row_strings(q.fetchall()))
pending['__R16_BASELINE__'] = dict(diagnostic=r16_diag, global_rows=r16_global, scoped_rows=r16_scoped, fingerprints=r16_fingerprints)
'''

def build_probe(probe):
    require(isinstance(probe, str) and 'START TRANSACTION READ ONLY' in probe, 'READ_ONLY_PROBE_MISSING')
    tree = ast.parse(probe)
    hits = [n for n in ast.walk(tree) if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'request_key' for t in n.targets)]
    require(len(hits) == 1, 'REQUEST_KEY_ANCHOR_MISMATCH')
    require(any(isinstance(n, ast.Dict) and any(isinstance(k, ast.Constant) and k.value == 'pending_checks' and isinstance(v, ast.Name) and v.id == 'pending' for k,v in zip(n.keys,n.values)) for n in ast.walk(tree)), 'PENDING_TRANSPORT_MISSING')
    lines = probe.splitlines(keepends=True)
    line = lines[hits[0].lineno-1]
    indent = line[:len(line)-len(line.lstrip())]
    require(len(indent) > 0, 'PROBE_INDENT_MISMATCH')
    lines.insert(hits[0].end_lineno, textwrap.indent(ADDITION.strip('\n'), indent)+'\n')
    output = ''.join(lines)
    compile(output, 'r16_readonly_probe', 'exec')
    return output

def extract(v):
    require(isinstance(v,dict) and isinstance(v.get('pending_checks'),dict), 'PROBE_RESPONSE_INVALID')
    extra = v['pending_checks'].pop(KEY, None)
    require(isinstance(extra,dict) and set(extra)=={'diagnostic','global_rows','scoped_rows','fingerprints'}, 'BASELINE_TRANSPORT_MISSING')
    v['r16_history'] = extra
    return v

def verify(v, counts, checks):
    require(v.get('status') == 'PASS', 'PROJECTION_STATUS_INVALID')
    require(v['r16_history']['diagnostic'] == EXPECTED_DIAG, 'CANCELLED_HISTORY_CHANGED')
    require(shape_checks(v.get('pending_checks'), PENDING_TRUE, PENDING_FALSE), 'PENDING_CHECKS_CHANGED')
    require(shape_checks(checks, SCOPE_TRUE, SCOPE_FALSE), 'SCOPE_CHECKS_CHANGED')
    require(set(v['counts']) == set(counts) == set(DELTAS), 'TABLE_SET_CHANGED')
    require({k:v['counts'][k]-counts[k] for k in counts} == DELTAS, 'TABLE_DELTAS_CHANGED')
    require(v['session_counts'] == [SESSION, SESSION], 'SESSION_COUNTS_CHANGED')
    require(is_sha(v.get('request_key')), 'REQUEST_KEY_INVALID')
    require(set(v['fingerprints']) == set(counts)-{'auth_sessions'} and all(is_sha(x) for x in v['fingerprints'].values()), 'TABLE_FINGERPRINTS_INVALID')
    h = v['r16_history']
    for k in ('global_rows','scoped_rows','fingerprints'):
        require(set(h[k]) == set(TABLES), 'HISTORY_TABLE_SET_INVALID')
    for table,n in zip(TABLES,(1,2,2)):
        g,s = h['global_rows'][table], h['scoped_rows'][table]
        require(isinstance(g,list) and isinstance(s,list) and len(g)==v['counts'][table] and len(s)==n, 'ROW_COUNTS_INVALID_'+table)
        require(all(is_sha(x) for x in g+s) and g==sorted(g) and s==sorted(s), 'ROW_HASH_INVALID_'+table)
        require(not (Counter(s)-Counter(g)), 'SCOPED_HASH_NOT_IN_GLOBAL_'+table)
        require(h['fingerprints'][table]==v['fingerprints'][table], 'FINGERPRINT_MISMATCH_'+table)
    case_keys=sorted(x['case_key'] for x in v['accepted_cases'])
    require(len(case_keys)==2 and len(set(case_keys))==2 and all(is_sha(x) for x in case_keys),'CASE_KEYS_INVALID')
    return case_keys

def freeze(run, v, counts, checks, report, root, source, ev_path, ev_sha):
    case_keys = verify(v, counts, checks)
    require(sha(source.read_bytes())==SOURCE_SHA, 'ORIGINAL_SOURCE_CHANGED')
    require(sha(ev_path.read_bytes())==ev_sha, 'R2_EVIDENCE_CHANGED')
    require(report.get('DB_PROJECTION_STABLE')=='PASS' and report.get('CONTAINERS_UNCHANGED')=='PASS' and report.get('SERVE_UNCHANGED')=='PASS', 'PRESERVATION_NOT_VERIFIED')
    h=v['r16_history']
    expected_counts={k:n+(1 if k in TABLES else 0) for k,n in v['counts'].items()}
    baseline={
        'schema':'BTWN_B5_2E5B_R1_6_CANCELLED_BASELINE_V1', 'status':'PASS',
        'diagnostic_only':True, 'release_gate':'V1_NO_GO', 'formal_e5b_gate_created':False,
        'source_sha256':SOURCE_SHA,'r1_4_r2_run':R2_RUN,'r1_4_r2_results_sha256':ev_sha,
        'baseline_run':run.name,'original_d3_counts':counts,'counts':v['counts'],
        'fingerprints':v['fingerprints'],'global_row_sha256':h['global_rows'],'scoped_row_sha256':h['scoped_rows'],
        'row_hash_algorithm':'sha256(utf8(json.dumps(row, default=str, ensure_ascii=True)))',
        'cancelled_request_key':v['request_key'],'cancelled_history':h['diagnostic'],
        'case_keys':case_keys,'accepted_cases_sha256':sha(canonical(v['accepted_cases'])),
        'session_counts':v['session_counts'],'session_projection_sha256':sha(canonical(v['sessions'])),
        'relation_projection_sha256':sha(canonical(v['relation'])),
        'account_projection_sha256':sha(canonical(v['matches'])),
        'users_scope_sha256':sha(canonical(v['users_scope'])),
        'next_expected_counts':expected_counts,
        'next_expected_global_deltas':{k:expected_counts[k]-v['counts'][k] for k in expected_counts},
        'next_expected_scoped_counts':dict(zip(TABLES,(2,3,3))),
        'next_expected_pending':dict(requester='A',responder='B',status='pending',pending_slot=1,responded_at=None,version=0,valid_expiry=True),
        'next_required_new_event':'unlink_requested','next_required_new_operation':'create_request','next_required_new_operation_result':'pending',
        'next_required_invariants':['all baseline rows in three history tables unchanged; exactly one new row each, linked to one new request in same couple','all other table fingerprints unchanged','session, account, case and relation projections unchanged','new request key distinct from cancelled key','no other changes; no response or cancellation before E5B-R2']
    }
    payload=(json.dumps(baseline,sort_keys=True,ensure_ascii=True,indent=2)+'\n').encode('utf-8')
    path=run/'B5_CANCELLED_HISTORY_BASELINE.json'
    temp=run/'B5_CANCELLED_HISTORY_BASELINE.tmp'
    require(not path.exists() and not temp.exists(),'BASELINE_ALREADY_EXISTS')
    created=False
    try:
        with temp.open('xb') as f:
            created=True
            f.write(payload); f.flush(); os.fsync(f.fileno())
        require(temp.read_bytes()==payload,'BASELINE_TEMP_READBACK_FAILED')
        require(not path.exists(),'BASELINE_ALREADY_EXISTS')
        os.replace(temp,path)
        require(path.read_bytes()==payload,'BASELINE_READBACK_FAILED')
    finally:
        if created and temp.exists():
            temp.unlink()
    report.update(CANCELLED_HISTORY='PASS', ROW_HASH_COVERAGE={t:{'global':len(h['global_rows'][t]),'scoped':len(h['scoped_rows'][t])} for t in TABLES}, BASELINE_FILE=str(path), BASELINE_SHA256=sha(payload), BASELINE_FILE_CREATED='YES', NEXT_EXPECTED_SCOPED_COUNTS=baseline['next_expected_scoped_counts'], NEXT_EXPECTED_GLOBAL_DELTAS=baseline['next_expected_global_deltas'], NEXT='B5.2E5A-R2; CREATE ONLY; DO NOT CANCEL OR RESPOND')

def replace_once(s, old, new):
    require(s.count(old)==1,'SOURCE_REPLACE_ANCHOR_MISMATCH')
    return s.replace(old,new,1)

def replace_line(s, marker, new):
    lines=s.splitlines(keepends=True)
    hits=[i for i,line in enumerate(lines) if marker in line]
    require(len(hits)==1,'SOURCE_LINE_ANCHOR_MISMATCH')
    lines[hits[0]]=new+'\n'
    return ''.join(lines)

def prepare(source):
    raw=source.read_bytes()
    require(sha(raw)==SOURCE_SHA,'ORIGINAL_SOURCE_SHA256_MISMATCH')
    s=raw.decode('utf-8-sig').replace('\r\n','\n')
    s=replace_line(s,"v=json.loads(docker('exec','-i',api,'python','-B','-c',PENDING_PROBE", "        v=json.loads(docker('exec','-i',api,'python','-B','-c',R16_PROBE,input=json.dumps(db_input),timeout=40))\n        need(v.get('status')=='PASS','Read-only DB projection failed');return r16_extract(v)")
    s=replace_line(s,"progress(65,'Checking scoped pending unlink", """        progress(65,'Checking exact cancelled history and row hashes')
        v=witness();r['SESSION_COUNTS']=dict(zip(('A','B'),v['session_counts']))
        r['PENDING_CHECKS']=v['pending_checks'];checks=pending_scope(v,counts,ec['SESSION_COUNTS']);r['SCOPE_CHECKS']=checks
        r['TABLE_COUNT_DELTAS']={k:v['counts'][k]-n for k,n in counts.items()}
        r['UNLINK_DIAGNOSTIC']=v['r16_history']['diagnostic']
        r16_verify(v,counts,checks)
        r['PENDING_VALIDATION_OBSERVED']='FAIL_EXPECTED_CANCELLED_HISTORY'""")
    # Keep original line 786 (witness equality, source checks, health, preservation).
    s=replace_line(s,"r.update(STATUS='PASS',B5_2E5B_GATE='PASS'", """        r.update(DB_PROJECTION_STABLE='PASS',CONTAINERS_UNCHANGED='PASS',SERVE_UNCHANGED='PASS')
        progress(95,'Freezing cancelled-history baseline')
        r16_freeze(run,v,counts,checks,r)
        r.update(STATUS='PASS')""")
    s=replace_line(s,"save(run/'B5_PENDING_UNLINK_GATE.json'",'        pass  # No formal E5B acceptance gate.')
    s=replace_once(s,'===== B5.2E5B FINAL REPORT =====','===== B5.2E5B-R1.6 FINAL REPORT =====')
    s=replace_once(s,'Pending unlink verification finished','R1.6 baseline freeze finished')
    s=replace_once(s,'        stop.set();r.update(', """        r['R1_6_GATE']=r.get('STATUS','FAIL')
        r['B5_2E5B_GATE']='NOT_REVALIDATED'
        r['DIAGNOSTIC_ONLY']='YES'
        r['FORMAL_E5B_GATE_CREATED']='NO'
        r['SOURCE_FILE_MODIFIED_BY_SCRIPT']='NO'
        r.setdefault('BASELINE_FILE_CREATED','NO')
        stop.set();r.update(""")
    tree=ast.parse(s,filename=str(source))
    main=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main']
    require(len(main)==1,'MAIN_NOT_UNIQUE')
    assignments=[n for n in ast.walk(main[0]) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='run' for t in n.targets) or isinstance(n,ast.AnnAssign) and isinstance(n.target,ast.Name) and n.target.id=='run' and n.value is not None]
    require(len(assignments)==1,'RUN_DIRECTORY_ASSIGNMENT_NOT_UNIQUE')
    n=assignments[0]
    n.value=ast.Call(func=ast.parse('lambda p: p.with_name("B5_2E5B_R1_6_"+p.name.removeprefix("B5_2E5B_"))',mode='eval').body,args=[n.value],keywords=[])
    ast.fix_missing_locations(tree)
    return compile(tree,str(source),'exec')

def selftest():
    # Synthetic fixtures only. No database, filesystem or network in this test.
    probe="def f():\n    q.execute('START TRANSACTION READ ONLY')\n    request_key='x'\n    return {'pending_checks':pending}\n"
    require(KEY in build_probe(probe),'SELFTEST_PROBE')
    require(extract({'pending_checks':{'ONE_REQUEST':True,KEY:dict(diagnostic={},global_rows={},scoped_rows={},fingerprints={})}})['pending_checks']=={'ONE_REQUEST':True},'SELFTEST_TRANSPORT')
    counts={k:4 for k in DELTAS}; current={k:n+DELTAS[k] for k,n in counts.items()}
    fingerprints={k:sha(k.encode()) for k in counts if k!='auth_sessions'}
    glob={t:sorted(sha(f'{t}{i}'.encode()) for i in range(current[t])) for t in TABLES}
    scoped={t:glob[t][:n] for t,n in zip(TABLES,(1,2,2))}
    v=dict(status='PASS',counts=current,fingerprints=fingerprints,session_counts=[SESSION.copy(),SESSION.copy()],request_key='a'*64,pending_checks={**dict.fromkeys(PENDING_TRUE,True),**dict.fromkeys(PENDING_FALSE,False)},accepted_cases=[dict(case_key='b'*64),dict(case_key='c'*64)],r16_history=dict(diagnostic=copy.deepcopy(EXPECTED_DIAG),global_rows=glob,scoped_rows=scoped,fingerprints={t:fingerprints[t] for t in TABLES}))
    checks={**dict.fromkeys(SCOPE_TRUE,True),**dict.fromkeys(SCOPE_FALSE,False)}
    verify(v,counts,checks)
    for mutate in [lambda x:x['r16_history']['diagnostic']['requests'][0].update(status='pending'),lambda x:x['counts'].__setitem__(TABLES[0],999),lambda x:x['r16_history']['scoped_rows'][TABLES[0]].__setitem__(0,'f'*64),lambda x:x['r16_history']['fingerprints'].__setitem__(TABLES[0],'f'*64),lambda x:x['session_counts'][0].update(active=0),lambda x:x['pending_checks'].update(PENDING_STATUS=True)]:
        bad=copy.deepcopy(v);mutate(bad)
        try: verify(bad,counts,checks)
        except RuntimeError: pass
        else: raise RuntimeError('SELFTEST_NEGATIVE_ACCEPTED')

def main():
    selftest()
    if len(sys.argv)>1 and sys.argv[1]=='--self-test':
        print('R1.6 synthetic self-tests: PASS'); return 0
    root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT.resolve()
    source=root/'Development'/'Patches'/SOURCE_NAME
    require(source.is_file(),'ORIGINAL_SOURCE_MISSING')
    ev_path,ev_sha=evidence(root)
    code=prepare(source)
    module=types.ModuleType('btwn_r16');module.__file__=str(source);sys.modules[module.__name__]=module
    sys.argv=[str(source)]
    exec(code,module.__dict__)
    module.R16_PROBE=build_probe(module.__dict__.get('PENDING_PROBE'))
    module.r16_extract=extract;module.r16_verify=verify
    module.r16_freeze=lambda run,v,counts,checks,r:freeze(run,v,counts,checks,r,root,source,ev_path,ev_sha)
    print('[#-----------------------------] 3% | Original source, R2 evidence and synthetic self-tests verified',flush=True)
    return module.main()

if __name__=='__main__':
    try:
        rc=main()
    except Exception as exc:
        print('\n===== B5.2E5B-R1.6 FINAL REPORT =====')
        print('STATUS: "FAIL"\nR1_6_GATE: "FAIL"\nB5_2E5B_GATE: "NOT_REVALIDATED"')
        print('ERROR_TYPE: '+type(exc).__name__)
        print('ERROR: '+(str(exc) if isinstance(exc,RuntimeError) else 'Preparation or execution failed; raw details suppressed'))
        print('FORMAL_E5B_GATE_CREATED: "NO"\nRELEASE_GATE: "V1_NO_GO"\nEXIT_CODE: 1')
        print('===== END FINAL REPORT =====',flush=True)
        rc=1
    sys.exit(rc)
