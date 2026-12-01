"""CoupleJudge B5.2E5B-R2: formal pending acceptance against frozen cancelled history.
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
KEY = '__E5B_R2__'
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

BASE_RUN = 'B5_2E5B_R1_6_20261127_204325_8711ab10'
BASE_SHA = '72b0942a04ed8bd7d8e4e1fee4e5cf56d5ef0d9c3a5cea5f32e858cadd86b3fd'
PENDING_KEYS_R2 = PENDING_TRUE | PENDING_FALSE
SCOPE_KEYS_R2 = SCOPE_TRUE | SCOPE_FALSE
HISTORY_COUNTS = dict(zip(TABLES, (1,2,2)))


def baseline(root):
    run = root/'Testing'/'Runs'/BASE_RUN
    path = run/'B5_CANCELLED_HISTORY_BASELINE.json'
    raw = path.read_bytes()
    require(sha(raw)==BASE_SHA,'BASELINE_SHA256_MISMATCH')
    b = json.loads(raw)
    r = json.loads((run/'RESULTS.json').read_bytes())
    for k,w in dict(STATUS='PASS',R1_6_GATE='PASS',B5_2E5B_GATE='NOT_REVALIDATED',BASELINE_FILE_CREATED='YES',BASELINE_SHA256=BASE_SHA,CANCELLED_HISTORY='PASS',DB_PROJECTION_STABLE='PASS',CONTAINERS_UNCHANGED='PASS',SERVE_UNCHANGED='PASS',DB_WRITES='NO',PRODUCTION_ACCESS='NO',RELEASE_GATE='V1_NO_GO',EXIT_CODE=0).items():
        require(r.get(k)==w,'R16_REPORT_MISMATCH_'+k)
    for k,w in dict(schema='BTWN_B5_2E5B_R1_6_CANCELLED_BASELINE_V1',status='PASS',diagnostic_only=True,formal_e5b_gate_created=False,release_gate='V1_NO_GO',source_sha256=SOURCE_SHA,baseline_run=BASE_RUN,r1_4_r2_run=R2_RUN,cancelled_history=EXPECTED_DIAG,next_expected_scoped_counts=dict(zip(TABLES,(2,3,3))),next_expected_pending=dict(requester='A',responder='B',status='pending',pending_slot=1,responded_at=None,version=0,valid_expiry=True),next_required_new_event='unlink_requested',next_required_new_operation='create_request',next_required_new_operation_result='pending').items():
        require(b.get(k)==w,'BASELINE_FIELD_MISMATCH_'+k)
    require(b['row_hash_algorithm']=='sha256(utf8(json.dumps(row, default=str, ensure_ascii=True)))','BASELINE_HASH_ALGORITHM_MISMATCH')
    require(set(b['counts'])==set(b['original_d3_counts'])==set(DELTAS),'BASELINE_TABLE_SET_MISMATCH')
    require({k:b['counts'][k]-b['original_d3_counts'][k] for k in DELTAS}==DELTAS,'BASELINE_ORIGINAL_DELTAS_MISMATCH')
    require(b['next_expected_counts']=={k:n+int(k in TABLES) for k,n in b['counts'].items()},'BASELINE_EXPECTED_COUNTS_MISMATCH')
    require(b['next_expected_global_deltas']=={k:int(k in TABLES) for k in DELTAS},'BASELINE_EXPECTED_DELTAS_MISMATCH')
    require(b['session_counts']==[SESSION,SESSION],'BASELINE_SESSION_MISMATCH')
    ev=root/'Testing'/'Runs'/R2_RUN/'RESULTS.json'
    require(sha(ev.read_bytes())==b['r1_4_r2_results_sha256'],'R14_EVIDENCE_HASH_MISMATCH')
    require(is_sha(b['cancelled_request_key']),'BASELINE_REQUEST_KEY_INVALID')
    return path,b,ev

# Runs inside the existing verified read-only transaction; only SELECTs are added.
# The previous request is identified by its frozen request-key hash, not by its position.
ADDITION = r'''
def r2_role(x):
    return 'A' if x==uids[0] else 'B' if x==uids[1] else 'SYSTEM_OR_NULL' if x is None else 'OTHER'
def r2_sha(s):
    return hashlib.sha256(s.encode()).hexdigest()
def r2_key(x):
    return None if x is None else r2_sha(str(x))
def r2_label(x):
    s=str(x) if x is not None else None
    return s if s is None or re.fullmatch(r'[A-Za-z0-9_-]{1,64}',s) else 'REDACTED'
def r2_time(x):
    return None if x is None else str(x)
def r2_sort(rows):
    return sorted(rows,key=lambda x:json.dumps(x,sort_keys=True))
def r2_strings(rows):
    return sorted(json.dumps(row,default=str,ensure_ascii=True) for row in rows)
q.execute('SELECT request_id,requester_user_id,responder_user_id,status,pending_slot,version,created_at,responded_at,expires_at,expires_at>UTC_TIMESTAMP() AND expires_at>created_at FROM couple_unlink_requests WHERE couple_id=%s',(cid,))
r2_req=q.fetchall()
r2_pending=[z for z in r2_req if z[3]=='pending']
r2_new=r2_pending[0] if len(r2_pending)==1 else None
r2_id=r2_new[0] if r2_new is not None else None
q.execute('SELECT actor_user_id,event_type,request_id,occurred_at FROM couple_lifecycle_events WHERE couple_id=%s',(cid,))
r2_events=q.fetchall()
q.execute('SELECT actor_user_id,operation,result_status,result_request_id,created_at FROM couple_operation_idempotency WHERE couple_id=%s',(cid,))
r2_ops=q.fetchall()
r2_new_events=[z for z in r2_events if r2_id is not None and z[2]==r2_id]
r2_new_ops=[z for z in r2_ops if r2_id is not None and z[3]==r2_id]
r2_checks=dict(ONE_REQUEST=len(r2_pending)==1,REQUESTER_A=r2_new is not None and r2_new[1]==uids[0],RESPONDER_B=r2_new is not None and r2_new[2]==uids[1],PENDING_STATUS=r2_new is not None and r2_new[3]=='pending',PENDING_SLOT=r2_new is not None and r2_new[4]==1,NO_RESPONSE=r2_new is not None and r2_new[7] is None,VALID_EXPIRY=r2_new is not None and bool(r2_new[9]),VERSION_ZERO=r2_new is not None and r2_new[5]==0,ONE_LIFECYCLE=len(r2_new_events)==1 and r2_new_events[0][:3]==(uids[0],'unlink_requested',r2_id),ONE_IDEMPOTENCY=len(r2_new_ops)==1 and r2_new_ops[0][:4]==(uids[0],'create_request','pending',r2_id))
r2_diag=dict(requests=r2_sort([dict(request_key=r2_key(z[0]),requester=r2_role(z[1]),responder=r2_role(z[2]),status=r2_label(z[3]),pending_slot=None if z[4] is None else int(z[4]),version=int(z[5]),created_at=r2_time(z[6]),responded_at=r2_time(z[7]),expires_at=r2_time(z[8])) for z in r2_req]),lifecycle_events=r2_sort([dict(actor=r2_role(z[0]),event_type=r2_label(z[1]),request_key=r2_key(z[2]),timestamp=r2_time(z[3])) for z in r2_events]),idempotency_operations=r2_sort([dict(actor=r2_role(z[0]),operation=r2_label(z[1]),result_status=r2_label(z[2]),request_key=r2_key(z[3]),timestamp=r2_time(z[4])) for z in r2_ops]))
r2_global={};r2_scoped={};r2_linked={};r2_fps={}
for r2_t,r2_col in (('couple_unlink_requests','request_id'),('couple_lifecycle_events','request_id'),('couple_operation_idempotency','result_request_id')):
    q.execute('SELECT * FROM `'+r2_t+'`')
    r2_rows=r2_strings(q.fetchall())
    r2_global[r2_t]=sorted(r2_sha(s) for s in r2_rows)
    r2_fps[r2_t]=r2_sha(json.dumps(r2_rows))
    q.execute('SELECT * FROM `'+r2_t+'` WHERE couple_id=%s',(cid,))
    r2_scoped[r2_t]=sorted(r2_sha(s) for s in r2_strings(q.fetchall()))
    if r2_id is not None:
        q.execute('SELECT * FROM `'+r2_t+'` WHERE couple_id=%s AND `'+r2_col+'`=%s',(cid,r2_id))
        r2_linked[r2_t]=sorted(r2_sha(s) for s in r2_strings(q.fetchall()))
    else:
        r2_linked[r2_t]=[]
pending['__E5B_R2__']=dict(diagnostic=r2_diag,global_rows=r2_global,scoped_rows=r2_scoped,linked_rows=r2_linked,fingerprints=r2_fps,new_key=r2_key(r2_id),new_checks=r2_checks)
'''

def build_probe(probe):
    require(isinstance(probe,str) and 'START TRANSACTION READ ONLY' in probe,'READ_ONLY_PROBE_MISSING')
    tree=ast.parse(probe)
    hits=[n for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='request_key' for t in n.targets)]
    require(len(hits)==1,'REQUEST_KEY_ANCHOR_MISMATCH')
    require(any(isinstance(n,ast.Dict) and any(isinstance(k,ast.Constant) and k.value=='pending_checks' and isinstance(v,ast.Name) and v.id=='pending' for k,v in zip(n.keys,n.values)) for n in ast.walk(tree)),'PENDING_TRANSPORT_MISSING')
    lines=probe.splitlines(keepends=True);line=lines[hits[0].lineno-1];indent=line[:len(line)-len(line.lstrip())]
    require(bool(indent),'PROBE_INDENT_MISSING')
    lines.insert(hits[0].end_lineno,textwrap.indent(ADDITION.strip('\n'),indent)+'\n')
    result=''.join(lines);compile(result,'e5b_r2_readonly_probe','exec');return result


def extract(v):
    require(isinstance(v,dict) and isinstance(v.get('pending_checks'),dict),'PROBE_RESPONSE_INVALID')
    x=v['pending_checks'].pop(KEY,None)
    require(isinstance(x,dict) and set(x)=={'diagnostic','global_rows','scoped_rows','linked_rows','fingerprints','new_key','new_checks'},'R2_TRANSPORT_MISSING')
    v['legacy_pending_checks']=v['pending_checks'];v['legacy_request_key']=v.get('request_key')
    v['pending_checks']=x['new_checks'];v['request_key']=x['new_key'];v['r2_history']=x
    return v


def scope_input(v):
    # Original pending_scope itself subtracts the NEW request/event/operation.
    # Remove only frozen historical contributions here; actual counts stay intact in v.
    n=copy.deepcopy(v)
    for k,d in HISTORY_COUNTS.items(): n['counts'][k]-=d
    return n


def verify(v,counts,checks,b):
    h=v['r2_history'];diag=h['diagnostic'];old=b['cancelled_request_key'];new=v['request_key']
    results={}
    def check(k,ok): results[k]=bool(ok)
    check('NEW_REQUEST_KEY_DISTINCT',is_sha(new) and new!=old)
    check('ORIGINAL_D3_BASELINE',counts==b['original_d3_counts'])
    check('EXACT_NEW_PENDING_PREDICATES',shape_checks(v['pending_checks'],PENDING_KEYS_R2,set()))
    check('EXACT_INHERITED_SCOPE',shape_checks(checks,SCOPE_KEYS_R2,set()))
    check('EXACT_GLOBAL_COUNTS',v['counts']==b['next_expected_counts'])
    check('EXACT_GLOBAL_DELTAS',set(v['counts'])==set(b['counts']) and {k:v['counts'][k]-b['counts'][k] for k in b['counts']}==b['next_expected_global_deltas'])
    check('EXACT_TABLE_FINGERPRINT_SET',set(v['fingerprints'])==set(b['fingerprints']))
    check('UNRELATED_TABLES_UNCHANGED',all(v['fingerprints'].get(k)==x for k,x in b['fingerprints'].items() if k not in TABLES))
    check('SESSIONS_UNCHANGED',v['session_counts']==b['session_counts'] and sha(canonical(v['sessions']))==b['session_projection_sha256'])
    for name,field in [('CASE','accepted_cases'),('RELATION','relation'),('ACCOUNT','matches'),('USERS_SCOPE','users_scope')]:
        key={'CASE':'accepted_cases_sha256','RELATION':'relation_projection_sha256','ACCOUNT':'account_projection_sha256','USERS_SCOPE':'users_scope_sha256'}[name]
        check(name+'_PROJECTION_UNCHANGED',sha(canonical(v[field]))==b[key])
    check('CASE_KEYS_UNCHANGED',sorted(x['case_key'] for x in v['accepted_cases'])==b['case_keys'])
    check('LEGACY_SINGLE_REQUEST_CHECK_NOT_USED',v['legacy_pending_checks'].get('ONE_REQUEST') is False and v['legacy_request_key'] is None)
    for t in TABLES:
        g,s,l=h['global_rows'][t],h['scoped_rows'][t],h['linked_rows'][t]
        og,os_=b['global_row_sha256'][t],b['scoped_row_sha256'][t]
        check('ROW_HASH_FORMAT_'+t,all(isinstance(a,list) and all(is_sha(x) for x in a) and a==sorted(a) for a in (g,s,l,og,os_)))
        check('ROW_COUNT_'+t,len(g)==v['counts'][t] and len(s)==b['next_expected_scoped_counts'][t] and len(l)==1 and len(og)==b['counts'][t] and len(os_)==HISTORY_COUNTS[t])
        check('SCOPED_SUBSET_'+t,not(Counter(s)-Counter(g)) and not(Counter(os_)-Counter(og)))
        check('GLOBAL_HISTORY_UNCHANGED_'+t,Counter(g)==Counter(og)+Counter(l))
        check('SCOPED_HISTORY_UNCHANGED_'+t,Counter(s)==Counter(os_)+Counter(l))
        check('FINGERPRINT_MATCH_'+t,h['fingerprints'][t]==v['fingerprints'][t])
    # Verify both rows and their respective event and operation histories explicitly.
    fields=('requests','lifecycle_events','idempotency_operations')
    for field,t in zip(fields,TABLES):
        old_rows=[{**{k:x for k,x in z.items() if k!='request_key'},'request_reference':'CURRENT_REQUEST'} for z in diag[field] if z['request_key']==old]
        check('CANCELLED_HISTORY_'+field,old_rows==b['cancelled_history'][field])
        check('NO_OTHER_REQUEST_REFERENCE_'+field,len(diag[field])==b['next_expected_scoped_counts'][t] and all(z['request_key'] in (old,new) for z in diag[field]))
    req=[z for z in diag['requests'] if z['request_key']==new]
    ev=[z for z in diag['lifecycle_events'] if z['request_key']==new]
    op=[z for z in diag['idempotency_operations'] if z['request_key']==new]
    expected={k:x for k,x in b['next_expected_pending'].items() if k!='valid_expiry'}
    check('NEW_REQUEST_FIELDS',len(req)==1 and all(req[0].get(k)==x for k,x in expected.items()) and isinstance(req[0].get('created_at'),str) and req[0]['created_at']>=CANCELLED)
    check('NEW_LIFECYCLE_FIELDS',len(ev)==1 and ev[0]['actor']=='A' and ev[0]['event_type']==b['next_required_new_event'])
    check('NEW_IDEMPOTENCY_FIELDS',len(op)==1 and op[0]['actor']=='A' and op[0]['operation']==b['next_required_new_operation'] and op[0]['result_status']==b['next_required_new_operation_result'])
    return results


def replace_once(s,old,new):
    require(s.count(old)==1,'SOURCE_REPLACE_ANCHOR_MISMATCH')
    return s.replace(old,new,1)


def replace_line(s,marker,new):
    lines=s.splitlines(keepends=True);hits=[i for i,l in enumerate(lines) if marker in l]
    require(len(hits)==1,'SOURCE_LINE_ANCHOR_MISMATCH')
    lines[hits[0]]=new+'\n';return ''.join(lines)


def prepare(source):
    raw=source.read_bytes();require(sha(raw)==SOURCE_SHA,'ORIGINAL_SOURCE_SHA256_MISMATCH')
    s=raw.decode('utf-8-sig').replace('\r\n','\n')
    s=replace_line(s,"v=json.loads(docker('exec','-i',api,'python','-B','-c',PENDING_PROBE", "        v=json.loads(docker('exec','-i',api,'python','-B','-c',E5B_R2_PROBE,input=json.dumps(db_input),timeout=40))\n        need(v.get('status')=='PASS','Read-only DB projection failed');return e5b_r2_extract(v)")
    s=replace_line(s,"progress(65,'Checking scoped pending unlink", """        progress(65,'Verifying new pending request and frozen cancelled history')
        v=witness();r['SESSION_COUNTS']=dict(zip(('A','B'),v['session_counts']))
        r['PENDING_CHECKS']=v['pending_checks'];checks=pending_scope(e5b_r2_scope(v),counts,ec['SESSION_COUNTS']);r['SCOPE_CHECKS']=checks
        r['TABLE_COUNT_DELTAS']={k:v['counts'][k]-n for k,n in counts.items()}
        r['BASELINE_SHA256']=E5B_R2_BASE_SHA;r['BASELINE_RUN']=E5B_R2_BASE_RUN
        r['BASELINE_GLOBAL_DELTAS']={k:v['counts'][k]-n for k,n in E5B_R2_BASE['counts'].items()}
        r['UNLINK_DIAGNOSTIC']=v['r2_history']['diagnostic']
        r['R2_CHECKS']=e5b_r2_verify(v,counts,checks,E5B_R2_BASE)
        r['FAILED_R2_CHECKS']=[k for k,b in r['R2_CHECKS'].items() if not b]
        need(all(r['R2_CHECKS'].values()),'Pending R2 mismatch: '+','.join(r['FAILED_R2_CHECKS']))""")
    s=replace_line(s,"r.update(STATUS='PASS',B5_2E5B_GATE='PASS'", """        r.update(DB_PROJECTION_STABLE='PASS',CONTAINERS_UNCHANGED='PASS',SERVE_UNCHANGED='PASS',CANCELLED_HISTORY='PASS',NEW_PENDING='PASS',USER_REPORTED_UI='E5A-R2 10/10',REQUEST_SCOPE='A_REQUESTS_B; ACTIVE_RELATION; EXACT_PENDING_WITH_FROZEN_CANCELLED_HISTORY')
        progress(95,'Writing formal pending acceptance gate')
        e5b_r2_recheck()
        e5b_r2_gate(run,{'status':'PASS','fingerprint':FP,'source_manifest_sha256':MAN,'ownership':str(runs/D5B/'OWNERSHIP.json'),'e4c_run':E4C,'request_key':v['request_key'],'case_keys':[x['case_key'] for x in v['accepted_cases']],'counts':v['counts'],'fingerprints':v['fingerprints'],'session_projection_sha256':hashlib.sha256(json.dumps(v['sessions'],sort_keys=True).encode()).hexdigest(),'release_gate':'V1_NO_GO'},r)
        r.update(STATUS='PASS',B5_2E5B_GATE='PASS',NEXT='B5.2E5C monitored mutual unlink')""")
    s=replace_line(s,"save(run/'B5_PENDING_UNLINK_GATE.json'",'        pass  # Gate written and read back by e5b_r2_gate.')
    s=replace_once(s,'===== B5.2E5B FINAL REPORT =====','===== B5.2E5B-R2 FINAL REPORT =====')
    s=replace_once(s,'Pending unlink verification finished','E5B-R2 pending acceptance finished')
    s=replace_once(s,'        stop.set();r.update(',"""        r['B5_2E5B_R2_GATE']=r.get('STATUS','FAIL')
        r.setdefault('FORMAL_E5B_GATE_CREATED','NO')
        r['SOURCE_FILE_MODIFIED_BY_SCRIPT']='NO'
        stop.set();r.update(""")
    tree=ast.parse(s,filename=str(source));main=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main'];require(len(main)==1,'MAIN_NOT_UNIQUE')
    assignments=[n for n in ast.walk(main[0]) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='run' for t in n.targets) or isinstance(n,ast.AnnAssign) and isinstance(n.target,ast.Name) and n.target.id=='run' and n.value is not None]
    require(len(assignments)==1,'RUN_DIRECTORY_ASSIGNMENT_NOT_UNIQUE');n=assignments[0]
    n.value=ast.Call(func=ast.parse('lambda p: p.with_name("B5_2E5B_R2_"+p.name.removeprefix("B5_2E5B_"))',mode='eval').body,args=[n.value],keywords=[])
    ast.fix_missing_locations(tree);return compile(tree,str(source),'exec')


def write_gate(run,gate,report):
    # Keep the original E5B gate schema for compatibility with the next stage.
    path=run/'B5_PENDING_UNLINK_GATE.json';temp=run/'B5_PENDING_UNLINK_GATE.tmp'
    require(not path.exists() and not temp.exists(),'GATE_ALREADY_EXISTS')
    raw=(json.dumps(gate,sort_keys=True,ensure_ascii=True,indent=2)+'\n').encode('utf-8')
    created=False;published=False
    try:
        with temp.open('xb') as f:
            created=True;f.write(raw);f.flush();os.fsync(f.fileno())
        require(temp.read_bytes()==raw,'GATE_TEMP_READBACK_FAILED')
        require(not path.exists(),'GATE_ALREADY_EXISTS')
        os.replace(temp,path);published=True
        require(path.read_bytes()==raw and json.loads(path.read_bytes())==gate,'GATE_READBACK_FAILED')
        report.update(FORMAL_E5B_GATE_CREATED='YES',GATE_FILE=str(path),GATE_SHA256=sha(raw))
    except Exception:
        if published and path.exists(): path.unlink()
        raise
    finally:
        if created and temp.exists(): temp.unlink()


def fixture():
    old,new='a'*64,'b'*64
    counts={k:4 for k in DELTAS};bc={k:n+DELTAS[k] for k,n in counts.items()};vc={k:n+int(k in TABLES) for k,n in bc.items()}
    # Actual history table global sizes match the frozen report.
    for t,n in zip(TABLES,(1,3,3)):
        bc[t]=n;counts[t]=n-DELTAS[t];vc[t]=n+1
    of={k:sha(('old'+k).encode()) for k in bc if k!='auth_sessions'};nf={k:sha(('new'+k).encode()) if k in TABLES else x for k,x in of.items()}
    og={t:sorted(sha((t+str(i)).encode()) for i in range(bc[t])) for t in TABLES};os_={t:og[t][:n] for t,n in HISTORY_COUNTS.items()};linked={t:[sha(('new'+t).encode())] for t in TABLES};g={t:sorted(og[t]+linked[t]) for t in TABLES};s={t:sorted(os_[t]+linked[t]) for t in TABLES}
    diag={k:[{**{a:b for a,b in z.items() if a!='request_reference'},'request_key':old} for z in EXPECTED_DIAG[k]] for k in ('requests','lifecycle_events','idempotency_operations')}
    diag['requests'].append(dict(request_key=new,requester='A',responder='B',status='pending',pending_slot=1,version=0,responded_at=None,created_at='2026-11-27 20:50:00',expires_at='2026-11-30 20:50:00'))
    diag['lifecycle_events'].append(dict(request_key=new,actor='A',event_type='unlink_requested',timestamp='2026-11-27 20:50:00'))
    diag['idempotency_operations'].append(dict(request_key=new,actor='A',operation='create_request',result_status='pending',timestamp='2026-11-27 20:50:00'))
    cases=[dict(case_key='c'*64),dict(case_key='d'*64)]
    v=dict(status='PASS',counts=vc,fingerprints=nf,session_counts=[SESSION.copy(),SESSION.copy()],sessions={'a':{'owner_slot':0}},accepted_cases=cases,relation={'active':True},matches=[{'bound':True}],users_scope={'x':'x'},request_key=new,pending_checks=dict.fromkeys(PENDING_KEYS_R2,True),legacy_pending_checks={'ONE_REQUEST':False},legacy_request_key=None,r2_history=dict(diagnostic=diag,global_rows=g,scoped_rows=s,linked_rows=linked,fingerprints={t:nf[t] for t in TABLES}))
    b=dict(cancelled_request_key=old,original_d3_counts=counts,counts=bc,next_expected_counts=vc.copy(),next_expected_global_deltas={k:int(k in TABLES) for k in bc},fingerprints=of,session_counts=copy.deepcopy(v['session_counts']),session_projection_sha256=sha(canonical(v['sessions'])),accepted_cases_sha256=sha(canonical(cases)),relation_projection_sha256=sha(canonical(v['relation'])),account_projection_sha256=sha(canonical(v['matches'])),users_scope_sha256=sha(canonical(v['users_scope'])),case_keys=sorted(x['case_key'] for x in cases),global_row_sha256=og,scoped_row_sha256=os_,next_expected_scoped_counts=dict(zip(TABLES,(2,3,3))),cancelled_history=copy.deepcopy(EXPECTED_DIAG),next_expected_pending=dict(requester='A',responder='B',status='pending',pending_slot=1,responded_at=None,version=0,valid_expiry=True),next_required_new_event='unlink_requested',next_required_new_operation='create_request',next_required_new_operation_result='pending')
    return v,counts,dict.fromkeys(SCOPE_KEYS_R2,True),b


def selftest():
    probe="def f():\n    q.execute('START TRANSACTION READ ONLY')\n    request_key='x'\n    return {'pending_checks':pending}\n"
    require(KEY in build_probe(probe),'SELFTEST_PROBE')
    v,counts,checks,b=fixture()
    actual=verify(v,counts,checks,b);require(all(actual.values()),'SELFTEST_POSITIVE:'+','.join(k for k,x in actual.items() if not x))
    mutations=[lambda x:x['pending_checks'].update(PENDING_STATUS=False),lambda x:x.update(request_key='a'*64),lambda x:x['counts'].update(users=99),lambda x:x['fingerprints'].update(users='f'*64),lambda x:x['sessions']['a'].update(owner_slot=1),lambda x:x['accepted_cases'][0].update(case_key='e'*64),lambda x:x['r2_history']['global_rows'][TABLES[1]].__setitem__(0,'f'*64),lambda x:x['r2_history']['scoped_rows'][TABLES[1]].__setitem__(0,'f'*64),lambda x:x['r2_history']['linked_rows'][TABLES[1]].__setitem__(0,'f'*64),lambda x:x['r2_history']['diagnostic']['requests'][0].update(status='pending'),lambda x:x['r2_history']['diagnostic']['lifecycle_events'][-1].update(actor='B'),lambda x:x['r2_history']['diagnostic']['idempotency_operations'][-1].update(operation='cancel')]
    for i,mutate in enumerate(mutations):
        bad=copy.deepcopy(v);mutate(bad);require(not all(verify(bad,counts,checks,b).values()),'SELFTEST_NEGATIVE_ACCEPTED_'+str(i))
    n=scope_input(v);require(n['counts']=={k:x-HISTORY_COUNTS.get(k,0) for k,x in v['counts'].items()} and v['counts']==b['next_expected_counts'],'SELFTEST_SCOPE_NORMALIZATION')
    return {'positive':len(actual),'negative':len(mutations),'probe_compile':True,'scope_normalization':True}


def main():
    tests=selftest()
    if len(sys.argv)>1 and sys.argv[1]=='--self-test':
        print('E5B-R2 synthetic self-tests: PASS',json.dumps(tests));return 0
    root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT.resolve()
    source=root/'Development'/'Patches'/SOURCE_NAME;require(source.is_file(),'ORIGINAL_SOURCE_MISSING')
    path,b,ev=baseline(root);code=prepare(source)
    def recheck():
        require(sha(path.read_bytes())==BASE_SHA and sha(source.read_bytes())==SOURCE_SHA and sha(ev.read_bytes())==b['r1_4_r2_results_sha256'],'FROZEN_EVIDENCE_CHANGED')
        _,again,_=baseline(root);require(again==b,'BASELINE_CHANGED')
    module=types.ModuleType('btwn_e5b_r2');module.__file__=str(source);sys.modules[module.__name__]=module;sys.argv=[str(source)]
    exec(code,module.__dict__)
    module.E5B_R2_PROBE=build_probe(module.__dict__.get('PENDING_PROBE'));module.e5b_r2_extract=extract;module.e5b_r2_scope=scope_input;module.e5b_r2_verify=verify;module.E5B_R2_BASE=b;module.E5B_R2_BASE_SHA=BASE_SHA;module.E5B_R2_BASE_RUN=BASE_RUN;module.e5b_r2_recheck=recheck;module.e5b_r2_gate=write_gate
    print('[#-----------------------------] 3% | Original source, frozen baseline and R2 synthetic tests verified',flush=True)
    return module.main()


if __name__=='__main__':
    try: rc=main()
    except Exception as exc:
        print('\n===== B5.2E5B-R2 FINAL REPORT =====')
        print('STATUS: "FAIL"\nB5_2E5B_R2_GATE: "FAIL"\nB5_2E5B_GATE: "FAIL"')
        print('ERROR_TYPE: '+type(exc).__name__)
        print('ERROR: '+(str(exc) if isinstance(exc,RuntimeError) else 'Preparation or execution failed; raw details suppressed'))
        print('FORMAL_E5B_GATE_CREATED: "NO"\nRELEASE_GATE: "V1_NO_GO"\nEXIT_CODE: 1')
        print('===== END FINAL REPORT =====',flush=True);rc=1
    sys.exit(rc)
