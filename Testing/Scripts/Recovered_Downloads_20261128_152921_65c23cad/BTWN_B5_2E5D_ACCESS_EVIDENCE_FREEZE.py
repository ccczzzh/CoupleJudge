"""Freeze E5D.4 reported device evidence and existing local witnesses, offline.
No DB/network/application operations. Device reports are transcribed from the
user's two complete PromiseResults, NOT independently captured network data.
"""
import copy
import hashlib
import json
import sys
import uuid
from datetime import datetime
from pathlib import Path

ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
BASE='1b6e01407b751eab211fbc3420d343dbaba90bf5fd0e15a76ac3f820c7254041'
GATE='4f19dc8a88b5a124d02f02b1ad108705c57af3a18c2d3e5d1d00fd9dc28132c8'
PROJECTION='ee5bb6ad647e9bd843d3a59d0bf65bc1605083d9e1002e67f23772f0703135be'
RUNS={
 'R2':'B5_2E5D_POST_REBIND_DB_R2_20261127_221342_68aa1b52',
 'CONTRACT':'B5_2E5D_ACCESS_CONTRACT_20261127_221553_568b90bc',
 'PREP':'B5_2E5D_ACCESS_DEVICE_PREP_20261127_221912_060ad66b',
 'FINAL':'B5_2E5D_POST_REBIND_DB_R2_20261127_222708_d6d2d77f',
}
JS_HASH={'A':'f2539a1325ce785c194975460a32fe40da2664165368f0e06a2aa4261aa79454','B':'524cb3fedcf4e42b795dae04b1834ae34af8c79f79a34ace9592c7a9e912c8c5'}
COUNTS={'auth_sessions':16,'compromise_records':0,'couple_invites':5,'couple_lifecycle_events':5,'couple_operation_idempotency':5,'couple_unlink_requests':2,'couples':5,'current_couple_memberships':6,'decision_constraints':0,'decisions':4,'notifications':0,'outcome_review_archives':0,'outcome_reviews':0,'outcome_revisions':0,'users':6}
CHECK_NAMES=('TABLE_SET_AND_SCHEMA ROW_HASH_COVERAGE EXACT_COUNTS FROZEN_ACTOR_IDENTITIES OLD_RELATION_UNCHANGED OLD_CASE_KEYS_UNCHANGED NEW_RELATION_DISTINCT NEW_RELATION_ACTIVE_AND_CORRECT_PAIR ONLY_ONE_RELATION_ADDED EXACT_NEW_MEMBERS ONLY_TWO_MEMBERS_ADDED BOUND_FLAGS_TRUE USER_ONLY_BOUND_FLAG_CHANGED INVITE_HISTORY_ONLY_ALLOWED_ROTATIONS ONE_NEW_ACCEPTED_INVITE_B_TO_A NEW_RELATION_EMPTY_CASES').split()+['UNCHANGED_'+k for k in COUNTS if k not in {'couples','current_couple_memberships','users','couple_invites'}]
HOST={'STATUS':'PASS','D1_SOURCE':'140/140 PASS','FROZEN_PAYLOAD':'56/56 PASS','D5C_CONTRACTS':'109/109 PASS','RUNNING_APP_SOURCE':'73/73 PASS','DB_PROJECTION_STABLE':'PASS','CONTAINERS_UNCHANGED':'PASS','SERVE_UNCHANGED':'PASS','E5D_DB_WITNESS_GATE':'PASS','EXIT_CODE':0}
EXPECTED={'STATUS':'PASS','SELF_TEST':'18/18 PASS','PRE_REBIND_BASELINE_SHA256':BASE,'INHERITED_HOST_CHECKS':HOST,'READ_ONLY_WITNESSES':2,'ROW_PROJECTION_STABLE':'PASS','DB_CHECKS':dict.fromkeys(CHECK_NAMES,True),'FAILED_DB_CHECKS':[],'DB_CHECKS_PASSED':'27/27','POST_REBIND_COUNTS':COUNTS,'NEW_RELATION_DISTINCT':'PASS','POST_REBIND_PROJECTION_SHA256':PROJECTION,'UI_REBIND':'10/10 USER_REPORTED_PASS_DIRECTION_CORRECTED','EXPECTED_INVITE_DIRECTION':'B_PHONE_TO_A_PC','DIRECTION_PROVENANCE':'USER_CONFIRMED_PHONE_GENERATED_PC_ACCEPTED','PRIOR_FAILED_RUN':'B5_2E5D_POST_REBIND_DB_20261127_220907_0e229cf8','AUTHENTICATED_ACCESS':'NOT_TESTED','FORMAL_E5D_GATE_CREATED':'NO','DB_WRITES':'NO','APP_CODE_CHANGES':'NO','RELEASE_GATE':'V1_NO_GO','EXIT_CODE':0}
CONTRACT_EXTRA={'DIAGNOSTIC_ONLY':'YES','POST_REBIND_R2_PROJECTION_MATCH':'PASS','BOUND_CONTRACT_CAPTURE':'PASS','REAL_AUTHENTICATED_REQUESTS':0}
PREP_EXTRA={'POST_REBIND_R2_PROJECTION_MATCH':'PASS','BOUND_CONTRACT_CAPTURE':'PASS','DEVICE_PREP_GATE':'PASS','LOCAL_SCOPE_MATCH':'PASS','STORAGE_ORIGIN_CHECK':'PASS','PREP_ERROR':None,'LOCAL_WITNESSES':2,'PLANNED_GETS_PER_ACCOUNT':21,'REAL_AUTHENTICATED_REQUESTS':0,**{'DEVICE_'+a+'_SCRIPT_SHA256':h for a,h in JS_HASH.items()}}
# Ordered transcription of both complete reports from the user; identical
# predicates were reported by A and B, with only the account label differing.
PLAN=[(x,200) for x in ('CURRENT_RELATION','CASE_LIST','PENDING_INVITATIONS','PENDING_UNLINK')]+[(f'OLD_CASE_{i}_{x}',404) for i in (1,2) for x in ('DETAIL','CONSTRAINTS','RECOMMENDATION','OUTCOME','REVIEWS')]+[(x,404) for x in ('OLD_LOVE_BANK','OLD_LOVE_BANK_INSIGHTS','OLD_LOVE_BANK_HISTORY')]+[(x,200) for x in ('NEW_LOVE_BANK','NEW_LOVE_BANK_INSIGHTS','NEW_LOVE_BANK_HISTORY')]+[('WRONG_EXPECTED_USER',401)]

def device_report(a):
    return {'account':a,'identity':'LOCAL_STORED_ACCOUNT_MATCH','checks':[{'test':n,'expected':s,'status':s,'pass':True,'cacheNoStore':True,'newRelationReceipt':True if s==200 else None,'expectedBody':True if s==200 else None,'genericDenialBody':True if s!=200 else None,'noRelationMetadata':True if s!=200 else None,'bearerChallenge':True if s==401 else None} for n,s in PLAN],'passed':21,'planned':21,'status':'PASS','error':None,'GET_ONLY':True,'formalGate':'NOT_FINALIZED'}
REPORTS={a:device_report(a) for a in ('A','B')}

def need(ok,code):
    if not ok:raise RuntimeError(code)
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=True,indent=2)+'\n').encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def matches(a,b):
    # Canonical encoding rejects bool/int type confusion and nested drift.
    return isinstance(a,dict) and all(k in a and enc(a[k])==enc(v) for k,v in b.items())
def verify(reports,devices):
    need(len(CHECK_NAMES)==len(set(CHECK_NAMES))==27 and sum(COUNTS.values())==54,'EXPECTED_SCHEMA')
    need(set(reports)==set(RUNS),'REPORT_SET')
    for k,r in reports.items():
        need(matches(r,EXPECTED),'REPORT_MISMATCH_'+k)
        need(Path(r.get('EVIDENCE_PATH','')).name==RUNS[k],'RUN_ID_MISMATCH_'+k)
    need(matches(reports['CONTRACT'],CONTRACT_EXTRA),'CONTRACT_MISMATCH')
    need(matches(reports['PREP'],PREP_EXTRA),'PREP_MISMATCH')
    need(set(devices)=={'A','B'} and len(PLAN)==len(set(n for n,s in PLAN))==21,'DEVICE_SET')
    need([sum(s==n for _,s in PLAN) for n in (200,404,401)]==[7,13,1],'PLAN_COUNTS')
    for a,r in devices.items():
        need(enc(r)==enc(device_report(a)),'DEVICE_REPORT_MISMATCH_'+a)
    return True

def selftest():
    rs={k:copy.deepcopy(EXPECTED) for k in RUNS}
    for k in rs:rs[k]['EVIDENCE_PATH']=RUNS[k]
    rs['CONTRACT'].update(CONTRACT_EXTRA);rs['PREP'].update(PREP_EXTRA)
    verify(rs,REPORTS)
    tests=1
    def reject(r,d):
        nonlocal tests
        try:verify(r,d)
        except RuntimeError:tests+=1
        else:raise RuntimeError('NEGATIVE_SELFTEST_FAILED')
    for k,field,value in [('FINAL','POST_REBIND_PROJECTION_SHA256','0'*64),('FINAL','DB_WRITES','YES'),('R2','DB_CHECKS',{}),('FINAL','EVIDENCE_PATH','wrong_run'),('PREP','PLANNED_GETS_PER_ACCOUNT',20),('CONTRACT','REAL_AUTHENTICATED_REQUESTS',1)]:
        r=copy.deepcopy(rs);r[k][field]=value;reject(r,REPORTS)
    for a,i,key,val in [('A',0,'newRelationReceipt',False),('B',4,'noRelationMetadata',False),('A',20,'bearerChallenge',False),('B',0,'cacheNoStore',False)]:
        d=copy.deepcopy(REPORTS);d[a]['checks'][i][key]=val;reject(rs,d)
    d=copy.deepcopy(REPORTS);d['B']['checks'].pop();reject(rs,d)
    return f'{tests}/12 PASS'

def main():
    test=selftest()
    if '--self-test' in sys.argv:print('SELF_TEST: '+test);return 0
    root=ROOT/'Testing'/'Runs'
    print('[######------------------------] 20% | Verifying local reports and pinned evidence',flush=True)
    paths={}
    for k,run in RUNS.items():
        paths[k+'_REPORT']=root/run/'RESULTS.json'
        paths[k+'_PROJECTION']=root/run/'POST_REBIND_PROJECTION.json'
    paths['BASELINE']=root/'B5_2E5D_PRE_REBIND_BASELINE_20261127_220215_08356022'/'B5_2E5D_PRE_REBIND_BASELINE.json'
    paths['E5C_GATE']=root/'B5_2E5C_FINAL_GATE_20261127_215710_87f88d75'/'B5_2E5C_GATE.json'
    for a in ('A','B'):paths['DEVICE_'+a+'_JS']=root/RUNS['PREP']/('DEVICE_'+a+'_REBIND_GET_TEST.js')
    raw={k:p.read_bytes() for k,p in paths.items()}
    pinned={**{k+'_PROJECTION':PROJECTION for k in RUNS},'BASELINE':BASE,'E5C_GATE':GATE,**{'DEVICE_'+a+'_JS':h for a,h in JS_HASH.items()}}
    need(all(sha(raw[k])==h for k,h in pinned.items()),'PINNED_HASH_MISMATCH')
    reports={k:json.loads(raw[k+'_REPORT']) for k in RUNS}
    verify(reports,REPORTS)
    print('[#####################---------] 70% | 42 reported checks and all local evidence predicates matched',flush=True)
    out=root/('B5_2E5D_ACCESS_EVIDENCE_FREEZE_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(exist_ok=False)
    frozen={f'REPORTED_DEVICE_{a}.json':r for a,r in REPORTS.items()}
    frozen['PRESERVATION_SUMMARY.json']={**EXPECTED,'PRE_ACCESS_RUN':RUNS['R2'],'POST_ACCESS_RUN':RUNS['FINAL'],'PROJECTION_MATCH':'PASS','EVIDENCE_SCOPE':'RECORDED_READ_ONLY_WITNESSES_NOT_LIVE_REVALIDATION'}
    hashes={}
    for name,obj in frozen.items():
        b=enc(obj);p=out/name;p.write_bytes(b);need(p.read_bytes()==b,'FROZEN_READBACK');hashes[name]=sha(b)
    need(all(p.read_bytes()==raw[k] for k,p in paths.items()),'SOURCE_CHANGED_DURING_FREEZE')
    manifest={'STATUS':'PASS','SELF_TEST':test,'SCOPE':'E5D_4_GET_ACCESS_AND_PRESERVATION_ONLY','DEVICE_REPORT_PROVENANCE':'USER_SUBMITTED_COMPLETE_PROMISE_RESULTS_TRANSCRIBED_NOT_RAW_CAPTURE','AUTHENTICATED_A':'21/21 RECORDED_PASS','AUTHENTICATED_B':'21/21 RECORDED_PASS','AUTHENTICATED_TOTAL':'42/42 RECORDED_PASS','HTTP_200':'14/14','HTTP_404':'26/26','HTTP_401':'2/2','FINAL_PRESERVATION':'27/27 RECORDED_PASS','POST_REBIND_PROJECTION_MATCH':'PASS','PINNED_INPUT_HASHES':'8/8 PASS','SOURCE_FILE_SHA256':{str(p.relative_to(root)):sha(raw[k]) for k,p in paths.items()},'FROZEN_FILE_SHA256':hashes,'LIVE_REVALIDATION':'NO','E5D_5':'NOT_STARTED','E5D_6':'NOT_STARTED','FORMAL_E5D_GATE_CREATED':'NO','BUG_001':'OPEN_E5E','OBS_001':'OPEN_E5E_REGRESSION','RELEASE_GATE':'V1_NO_GO','DB_WRITES':'NO','NETWORK_REQUESTS':0,'APP_CODE_CHANGES':'NO','EXIT_CODE':0}
    p=out/'MANIFEST.json';b=enc(manifest);p.write_bytes(b);need(p.read_bytes()==b,'MANIFEST_READBACK')
    print('[##############################] 100% | E5D.4 local evidence frozen',flush=True)
    print('===== B5.2E5D-ACCESS-EVIDENCE-FREEZE FINAL REPORT =====')
    for k,v in manifest.items():print(k+': '+json.dumps(v))
    print('MANIFEST_SHA256: '+json.dumps(sha(b)))
    print('EVIDENCE_PATH: '+json.dumps(str(out)))
    print('===== END FINAL REPORT =====');return 0
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        print('===== B5.2E5D-ACCESS-EVIDENCE-FREEZE FINAL REPORT =====')
        print('STATUS: "FAIL"\nERROR_TYPE: '+type(e).__name__)
        if isinstance(e,RuntimeError):print('ERROR: '+str(e))
        print('FORMAL_E5D_GATE_CREATED: "NO"\nRELEASE_GATE: "V1_NO_GO"\nEXIT_CODE: 1\n===== END FINAL REPORT =====');sys.exit(1)
