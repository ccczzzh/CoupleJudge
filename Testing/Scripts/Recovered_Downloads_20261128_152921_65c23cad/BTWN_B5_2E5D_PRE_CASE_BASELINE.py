"""E5D.6A: pin scoped gate and refresh the previously validated R2 read-only witness.
No Case creation, account change, or application modification. Inherited R2
host checks may make anonymous HTTPS GETs to the isolated test stack.
"""
import copy, hashlib, json, subprocess, sys, uuid
from datetime import datetime
from pathlib import Path
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
GATE_RUN='B5_2E5D_ISOLATION_GATE_20261127_224944_e79151ac'
GATE='0f8c227bb767ab68823eee7a668d03fa9c107f57a52130241f992ead4647e4aa'
FROZEN={'REPORTED_PAGE_UI.json':'0bdf7ad5bcae8088cf6d0e5c2bf0255c2320159146af41ef406d3912e4851bda','REPORTED_STORAGE.json':'7d335cccdaf678d54e2d35c594d58c88ea35778a16def1e3146b1471975a29aa','STATIC_REVIEW_SUMMARY.json':'4938173e062dea5568a13680642e3459389ab21bcfebf6b17a092dc9297b7b89'}
R2='BTWN_B5_2E5D_POST_REBIND_DB_R2.py'
R2_SHA='571e1bec525825029cdc7e22f04d59362a498e5a3c21cbfb4316188412d79400'
PRECHECK='BTWN_B5_2E5C_ACCESS_API_PRECHECK_R2.py'
PRECHECK_SHA='54ecb3a4d7e40cf1d56ae1f31e44123e5ffcf3abffdb09edd5d098ab8274bfc9'
PROJECTION='ee5bb6ad647e9bd843d3a59d0bf65bc1605083d9e1002e67f23772f0703135be'
PRIOR='B5_2E5D_POST_REBIND_DB_R2_20261127_222708_d6d2d77f'
PRIOR_REPORT='64759b38e3b481cdc85f3ccdcd14148d3ccedf41fb0c721c70aac2b6cc8a7a43'
COUNTS={'auth_sessions':16,'compromise_records':0,'couple_invites':5,'couple_lifecycle_events':5,'couple_operation_idempotency':5,'couple_unlink_requests':2,'couples':5,'current_couple_memberships':6,'decision_constraints':0,'decisions':4,'notifications':0,'outcome_review_archives':0,'outcome_reviews':0,'outcome_revisions':0,'users':6}
NAMES=('TABLE_SET_AND_SCHEMA ROW_HASH_COVERAGE EXACT_COUNTS FROZEN_ACTOR_IDENTITIES OLD_RELATION_UNCHANGED OLD_CASE_KEYS_UNCHANGED NEW_RELATION_DISTINCT NEW_RELATION_ACTIVE_AND_CORRECT_PAIR ONLY_ONE_RELATION_ADDED EXACT_NEW_MEMBERS ONLY_TWO_MEMBERS_ADDED BOUND_FLAGS_TRUE USER_ONLY_BOUND_FLAG_CHANGED INVITE_HISTORY_ONLY_ALLOWED_ROTATIONS ONE_NEW_ACCEPTED_INVITE_B_TO_A NEW_RELATION_EMPTY_CASES').split()+['UNCHANGED_'+k for k in COUNTS if k not in {'couples','current_couple_memberships','users','couple_invites'}]
HOST={'STATUS':'PASS','D1_SOURCE':'140/140 PASS','FROZEN_PAYLOAD':'56/56 PASS','D5C_CONTRACTS':'109/109 PASS','RUNNING_APP_SOURCE':'73/73 PASS','DB_PROJECTION_STABLE':'PASS','CONTAINERS_UNCHANGED':'PASS','SERVE_UNCHANGED':'PASS','E5D_DB_WITNESS_GATE':'PASS','EXIT_CODE':0}
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,indent=2,ensure_ascii=True)+'\n').encode()
def need(ok,code):
    if not ok:raise RuntimeError(code)
def pin(path,h):
    b=path.read_bytes();need(sha(b)==h,'PIN_MISMATCH_'+path.name);return b
def match(v,e):return isinstance(v,dict) and all(k in v and enc(v[k])==enc(x) for k,x in e.items())
GATE_EXPECTED={'STATUS':'PASS','E5D_5_GATE':'PASS_WITH_EXPLICIT_LIMITS','SCOPE':'E5D_5_SCOPED_MOCK_STATIC_AND_REPORTED_DEVICE_OBSERVATIONS','PINNED_INPUT_HASHES':'9/9 PASS','ASYNC_MOCK':'14/14 RECORDED_PASS','STATIC_AUDIT':'6/6 RECORDED_PASS','PAGE_UI':'16/16 USER_REPORTED_PASS','STORAGE_KEY_INVENTORY':'2/2 USER_REPORTED_PASS','FROZEN_FILE_SHA256':FROZEN,'E5D_6':'NOT_STARTED','NEW_CASE_AUTHORIZED_BY_SCRIPT':'NO','FORMAL_E5D_GATE_CREATED':'NO','RELEASE_GATE':'V1_NO_GO','EXIT_CODE':0}
REPORT_EXPECTED={'STATUS':'PASS','SELF_TEST':'18/18 PASS','DB_CHECKS':dict.fromkeys(NAMES,True),'DB_CHECKS_PASSED':'27/27','FAILED_DB_CHECKS':[],'POST_REBIND_COUNTS':COUNTS,'POST_REBIND_PROJECTION_SHA256':PROJECTION,'READ_ONLY_WITNESSES':2,'ROW_PROJECTION_STABLE':'PASS','INHERITED_HOST_CHECKS':HOST,'DB_WRITES':'NO','APP_CODE_CHANGES':'NO','FORMAL_E5D_GATE_CREATED':'NO','RELEASE_GATE':'V1_NO_GO','EXIT_CODE':0}
def verify_gate(g):need(match(g,GATE_EXPECTED),'GATE_CONTRACT')
def verify_report(r):need(match(r,REPORT_EXPECTED),'R2_REPORT_CONTRACT')
def verify_projection(p):
    need(p.get('stable') is True and p.get('witnesses')==2 and match(p.get('checks'),dict.fromkeys(NAMES,True)) and set(p['checks'])==set(NAMES),'PROJECTION_WITNESSES')
    x=p['projection'];need(x['new_case_count']==0 and x['new_relation_valid'] is True and x['new_members_valid'] is True,'NEW_RELATION_SCOPE')
    t=x['tables'];need(set(t)==set(COUNTS) and all(t[k]['count']==COUNTS[k]==len(t[k]['row_sha256']) for k in t) and sum(COUNTS.values())==54,'ROW_COVERAGE')
def selftest():
    p={'stable':True,'witnesses':2,'checks':dict.fromkeys(NAMES,True),'projection':{'new_case_count':0,'new_relation_valid':True,'new_members_valid':True,'tables':{k:{'count':n,'row_sha256':['x']*n} for k,n in COUNTS.items()}}}
    verify_gate(GATE_EXPECTED);verify_report(REPORT_EXPECTED);verify_projection(p);n=1
    for f,o,k,v in [(verify_gate,GATE_EXPECTED,'E5D_5_GATE','PASS'),(verify_gate,GATE_EXPECTED,'NEW_CASE_AUTHORIZED_BY_SCRIPT','YES'),(verify_report,REPORT_EXPECTED,'POST_REBIND_PROJECTION_SHA256','0'*64),(verify_report,REPORT_EXPECTED,'DB_CHECKS',{}),(verify_report,REPORT_EXPECTED,'READ_ONLY_WITNESSES',1),(verify_report,REPORT_EXPECTED,'DB_WRITES','YES'),(verify_projection,p,'stable',False)]:
        d=copy.deepcopy(o);d[k]=v
        try:f(d)
        except RuntimeError:n+=1
        else:raise RuntimeError('SELFTEST_NEGATIVE_ACCEPTED')
    d=copy.deepcopy(p);d['projection']['new_case_count']=1
    try:verify_projection(d)
    except RuntimeError:n+=1
    else:raise RuntimeError('SELFTEST_CASE_ACCEPTED')
    return f'{n}/9 PASS'
def report(r):
    print('===== B5.2E5D-PRE-CASE-BASELINE FINAL REPORT =====')
    for k,v in r.items():print(k+': '+json.dumps(v,ensure_ascii=True))
    print('===== END FINAL REPORT =====')
def main():
    st=selftest()
    if '--self-test' in sys.argv:print(st);return 0
    print('[######------------------------] 20% | Pin E5D.5 gate and prior read-only evidence',flush=True)
    runs=ROOT/'Testing'/'Runs';here=Path(__file__).resolve().parent
    pins={runs/GATE_RUN/'B5_2E5D_5_GATE.json':GATE,**{runs/GATE_RUN/k:v for k,v in FROZEN.items()},runs/PRIOR/'RESULTS.json':PRIOR_REPORT,runs/PRIOR/'POST_REBIND_PROJECTION.json':PROJECTION,here/R2:R2_SHA,here/PRECHECK:PRECHECK_SHA}
    raw={p:pin(p,h) for p,h in pins.items()};verify_gate(json.loads(raw[runs/GATE_RUN/'B5_2E5D_5_GATE.json']));verify_report(json.loads(raw[runs/PRIOR/'RESULTS.json']));verify_projection(json.loads(raw[runs/PRIOR/'POST_REBIND_PROJECTION.json']))
    before=set(runs.glob('B5_2E5D_POST_REBIND_DB_R2_*'))
    print('[###############---------------] 50% | Fresh inherited read-only R2 witness',flush=True)
    proc=subprocess.run([sys.executable,str(here/R2)],cwd=ROOT,capture_output=True,timeout=900)
    need(proc.returncode==0,'INHERITED_R2_FAILED')
    fresh=set(runs.glob('B5_2E5D_POST_REBIND_DB_R2_*'))-before;need(len(fresh)==1,'FRESH_RUN_NOT_UNIQUE');run=fresh.pop()
    rr=(run/'RESULTS.json').read_bytes();r=json.loads(rr);verify_report(r);need(Path(r['EVIDENCE_PATH']).resolve()==run.resolve(),'FRESH_RUN_PATH')
    pr=pin(run/'POST_REBIND_PROJECTION.json',PROJECTION);verify_projection(json.loads(pr));need(pr==raw[runs/PRIOR/'POST_REBIND_PROJECTION.json'],'PROJECTION_BYTES_CHANGED')
    need(all(p.read_bytes()==b for p,b in raw.items()),'PINNED_INPUT_CHANGED')
    out=runs/('B5_2E5D_PRE_CASE_BASELINE_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(exist_ok=False)
    f=out/'PRE_CASE_PROJECTION.json';f.write_bytes(pr);need(f.read_bytes()==pr,'PROJECTION_WRITE')
    b={'STATUS':'PASS','SELF_TEST':st,'SCOPE':'E5D_6_PRE_CASE_READ_ONLY_BASELINE','E5D_5_GATE_SHA256':GATE,'PINNED_INPUT_HASHES':'8/8 PASS','FRESH_R2_RUN':run.name,'FRESH_R2_RESULTS_SHA256':sha(rr),'DB_CHECKS_PASSED':'27/27','HOST_CHECKS':HOST,'READ_ONLY_WITNESSES':2,'PRE_CASE_PROJECTION_SHA256':sha(pr),'PRE_CASE_PROJECTION_MATCH':'PASS','PRE_CASE_TABLE_COUNTS':COUNTS,'NEW_RELATION_CASE_COUNT':0,'ROW_COUNT':54,'DB_WRITES':'NO','APP_CODE_CHANGES':'NO','NETWORK_SCOPE':'INHERITED_R2_READ_ONLY_TEST_STACK_CHECKS','NEW_CASE_CREATED':'NO','NEW_CASE_AUTHORIZED_BY_SCRIPT':'NO','FORMAL_E5D_GATE_CREATED':'NO','RELEASE_GATE':'V1_NO_GO','EXIT_CODE':0}
    z=enc(b);f=out/'B5_2E5D_PRE_CASE_BASELINE.json';f.write_bytes(z);need(f.read_bytes()==z,'BASELINE_WRITE');print('[##############################] 100% | Pre-case baseline frozen',flush=True);report({**b,'BASELINE_SHA256':sha(z),'EVIDENCE_PATH':str(out)});return 0
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        report({'STATUS':'FAIL','ERROR_TYPE':type(e).__name__,'ERROR':str(e) if isinstance(e,RuntimeError) else 'DETAILS_REDACTED','NEW_CASE_AUTHORIZED_BY_SCRIPT':'NO','RELEASE_GATE':'V1_NO_GO','EXIT_CODE':1});sys.exit(1)
