"""Freeze recorded E5D.5 evidence only. No requests, DB, app changes or new Case.
User-reported UI and storage observations are transcribed, not raw captures.
"""
import copy, hashlib, json, sys, uuid
from pathlib import Path
from datetime import datetime
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
FREEZE='B5_2E5D_ACCESS_EVIDENCE_FREEZE_20261127_222909_f8ce937c'
ASYNC='B5_2E5D_ASYNC_ISOLATION_20261127_223227_efd873aa'
AUDIT='B5_2E5D_PAGE_CACHE_AUDIT_20261127_223710_50bb163b'
DIFF='B5_2E5D_PROFILE_DIFF_20261127_223910_21212bbc'
STAGE='Development/Stage/B5_2D1_20261127_173711_d3846b21'
PINS={
 f'Testing/Runs/{FREEZE}/MANIFEST.json':'12e3c07bce738766d7fd4670fb02b9b280f9c1f014fca6c4e99424087a49af32',
 f'Testing/Runs/{FREEZE}/REPORTED_DEVICE_A.json':'404438373165e9d793093534cd5a64100a14b9aa4465a9ef78879d636dd1f4da',
 f'Testing/Runs/{FREEZE}/REPORTED_DEVICE_B.json':'bc8b781b3b95d47db0fedfa95333b96c58a405e5e681da44317e21197be97306',
 f'Testing/Runs/{FREEZE}/PRESERVATION_SUMMARY.json':'70f856470a97727d25075ce856ef913ec3ec252451a07fbd799261c2849f9a82',
 f'Testing/Runs/{ASYNC}/RESULTS.json':'0ba6bd9c0f820a0558a5bf848e8089951863219ed5d369024f43727580b03280',
 f'Testing/Runs/{AUDIT}/RESULTS.json':'54c5be964f9144271342e983140a21ddd8dce9ded5f952766429d659fa3a9970',
 f'Testing/Runs/{DIFF}/PROFILE_DIFF_LOCAL_ONLY.txt':'f6eada34bca2154a126332bf7b65b073a9e01e68f6b9002db8b0622dcc0ab51c',
 f'{STAGE}/frontend/src/pages/profile/index.tsx':'59e9e22c7c3b14e46794fcd894c01ef59a36e180f84db39c88d26a614ebfdf87',
 f'{STAGE}/backend/app/services/g01_account_invite_boundary_candidate.py':'d5507fccc3819496ec4edb53418dbeb4cc7f886e6e23be45ceb3640f42907f4a',
}
NAMES=['CORRECT_ACTIVE_PARTNER','HOME_NO_OLD_DATA','CASE_LIST_EMPTY','LOVE_BANK_NO_OLD_DATA','FOUR_TABS_NO_OLD_DATA','BACKGROUND_FOREGROUND_NORMAL','NO_HANG_ERROR_CRASH','ACCOUNT_RELATION_UNCHANGED']
UI={'provenance':'USER_REPORTED_CHECKLIST','A':dict.fromkeys(NAMES,'PASS'),'B':dict.fromkeys(NAMES,'PASS'),'notes':'NOT_PROVIDED'}
STORAGE={'provenance':'USER_SUBMITTED_CONSOLE_OUTPUT_TRANSCRIBED_NOT_RAW_CAPTURE','A':{'test':'E5D_5_STORAGE_INVENTORY','totalKeys':1,'authSessionPresent':True,'unexpectedKeyCount':0,'status':'PASS','READ_ONLY':True},'B':{'test':'E5D_5_STORAGE_INVENTORY','totalKeys':1,'authSessionPresent':True,'unexpectedKeyCount':0,'status':'PASS','READ_ONLY':True}}
LIMITS=['REAL_DELAYED_NETWORK_RESPONSE_TIMING_NOT_TESTED','DYNAMIC_STORAGE_NATIVE_CACHE_MEMORY_RESIDUE_NOT_PROVEN','REAL_ACCOUNT_SWITCH_NOT_TESTED','WRONG_EXPECTED_USER_LOGOUT_POST_NOT_TESTED','UI_USER_REPORTED_NOT_RAW_RENDER_TRACE','STORAGE_KEY_COUNTS_ONLY_NO_VALUES_READ','LOGOUT_STATIC_CALL_PATH_ONLY_HELPER_NOT_REAUDITED','CANDIDATE_MAIN_SECURITY_DIFF_RETAIN_FOR_MERGE_REVIEW','NO_LIVE_DB_REVALIDATION_IN_THIS_GATE','BUG_001_OPEN_E5E','OBS_001_OPEN_E5E_REGRESSION']
REVIEW={'profile':'FRONTEND_THREE_CHANGES_REVIEWED','logout':'FROZEN_STATIC_CALL_PATH_REVIEWED','provenance':'USER_SUBMITTED_HASH_VERIFIED_DIFF_AND_POWERSHELL_SOURCE_EXCERPTS','diff_changes':['CONFIRMATION_RECHECK_USER_AND_TOKEN','EXPECTED_USER_HEADER','CLEAR_ONLY_MATCHING_USER_AND_TOKEN'],'backend_order':['PARSE_EXPECTED_HEADER','RESOLVE_ACTOR_FROM_BEARER_DIGEST','EXPECTED_ACTOR_MATCH_ELSE_401','LOGOUT_UPDATE_ACTOR_AND_DIGEST'],'semantic_scope':'STATIC_ONLY','real_logout':'NOT_TESTED'}
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,sort_keys=True,indent=2,ensure_ascii=False)+'\n').encode('utf-8')
def need(ok,why):
    if not ok:raise RuntimeError(why)
def match(d,expected):return all(k in d and type(d[k]) is type(v) and d[k]==v for k,v in expected.items())
def validate(m,a,p,u,s):
    need(match(m,{'STATUS':'PASS','SCOPE':'E5D_4_GET_ACCESS_AND_PRESERVATION_ONLY','AUTHENTICATED_TOTAL':'42/42 RECORDED_PASS','FINAL_PRESERVATION':'27/27 RECORDED_PASS','POST_REBIND_PROJECTION_MATCH':'PASS','FORMAL_E5D_GATE_CREATED':'NO','EXIT_CODE':0}),'ACCESS_SCOPE')
    need(match(a,{'STATUS':'PASS','SCOPE':'E5D_5_PINNED_SERVICE_MODULES_OFFLINE_MOCK_ONLY','MOCK_PASSED':'14/14','FAILED_CHECKS':[],'REAL_DEVICE_ASYNC_TIMING':'NOT_TESTED','CROSS_ACCOUNT_SCOPE':'SYNTHETIC_MOCK_ONLY','EXIT_CODE':0}) and len(a.get('MOCK_CHECKS',{}))==14 and all(x is True for x in a['MOCK_CHECKS'].values()),'ASYNC_SCOPE')
    need(match(p,{'STATUS':'PASS','SCOPE':'STATIC_PAGE_AND_EXPLICIT_PERSISTENCE_INVENTORY_ONLY','STATIC_CHECKS_PASSED':'6/6','UNEXPECTED_STORAGE_SYMBOLS':[],'REAL_DEVICE_STORAGE':'NOT_TESTED','DYNAMIC_STORAGE_AND_NATIVE_CACHE':'NOT_PROVEN','EXIT_CODE':0}) and len(p.get('STATIC_CHECKS',{}))==6 and all(x is True for x in p['STATIC_CHECKS'].values()),'AUDIT_SCOPE')
    need(enc(u)==enc(UI),'UI_REPORT_MISMATCH');need(enc(s)==enc(STORAGE),'STORAGE_REPORT_MISMATCH')
def verify_hashes(raw):need(set(raw)==set(PINS) and all(sha(raw[k])==v for k,v in PINS.items()),'PINNED_INPUT_HASH_MISMATCH')
def selftest():
    m={'STATUS':'PASS','SCOPE':'E5D_4_GET_ACCESS_AND_PRESERVATION_ONLY','AUTHENTICATED_TOTAL':'42/42 RECORDED_PASS','FINAL_PRESERVATION':'27/27 RECORDED_PASS','POST_REBIND_PROJECTION_MATCH':'PASS','FORMAL_E5D_GATE_CREATED':'NO','EXIT_CODE':0}
    a={'STATUS':'PASS','SCOPE':'E5D_5_PINNED_SERVICE_MODULES_OFFLINE_MOCK_ONLY','MOCK_PASSED':'14/14','FAILED_CHECKS':[],'REAL_DEVICE_ASYNC_TIMING':'NOT_TESTED','CROSS_ACCOUNT_SCOPE':'SYNTHETIC_MOCK_ONLY','EXIT_CODE':0,'MOCK_CHECKS':dict.fromkeys(map(str,range(14)),True)}
    p={'STATUS':'PASS','SCOPE':'STATIC_PAGE_AND_EXPLICIT_PERSISTENCE_INVENTORY_ONLY','STATIC_CHECKS_PASSED':'6/6','UNEXPECTED_STORAGE_SYMBOLS':[],'REAL_DEVICE_STORAGE':'NOT_TESTED','DYNAMIC_STORAGE_AND_NATIVE_CACHE':'NOT_PROVEN','EXIT_CODE':0,'STATIC_CHECKS':dict.fromkeys(map(str,range(6)),True)}
    v=[m,a,p,UI,STORAGE];validate(*v);n=1
    for i,k,value in [(0,'AUTHENTICATED_TOTAL','41/42'),(1,'MOCK_CHECKS',{}),(1,'REAL_DEVICE_ASYNC_TIMING','PASS'),(2,'UNEXPECTED_STORAGE_SYMBOLS',['unexpected']),(2,'DYNAMIC_STORAGE_AND_NATIVE_CACHE','PASS'),(3,'A',{}),(4,'B',{'status':'PASS'})]:
        x=copy.deepcopy(v);x[i][k]=value
        try:validate(*x)
        except RuntimeError:n+=1
        else:raise RuntimeError('NEGATIVE_SELF_TEST_FAILED')
    try:verify_hashes({})
    except RuntimeError:n+=1
    else:raise RuntimeError('HASH_TEST_FAILED')
    return f'{n}/9 PASS'
def report(r):
    print('===== B5.2E5D-ISOLATION-GATE FINAL REPORT =====')
    for k,v in r.items():print(k+': '+json.dumps(v,ensure_ascii=True))
    print('===== END FINAL REPORT =====')
def main():
    st=selftest()
    if '--self-test' in sys.argv:print('SELF_TEST: '+st);return 0
    print('[######------------------------] 20% | Verify pinned evidence and candidate source',flush=True)
    raw={k:(ROOT/k).read_bytes() for k in PINS};verify_hashes(raw)
    m=json.loads(raw[f'Testing/Runs/{FREEZE}/MANIFEST.json']);a=json.loads(raw[f'Testing/Runs/{ASYNC}/RESULTS.json']);p=json.loads(raw[f'Testing/Runs/{AUDIT}/RESULTS.json']);validate(m,a,p,UI,STORAGE)
    print('[#####################---------] 70% | Freeze recorded UI, storage and review scope',flush=True)
    out=ROOT/'Testing/Runs'/('B5_2E5D_ISOLATION_GATE_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(exist_ok=False)
    files={'REPORTED_PAGE_UI.json':UI,'REPORTED_STORAGE.json':STORAGE,'STATIC_REVIEW_SUMMARY.json':REVIEW};hashes={}
    for name,obj in files.items():
        b=enc(obj);f=out/name;f.write_bytes(b);need(f.read_bytes()==b,'OUTPUT_READBACK');hashes[name]=sha(b)
    need(all((ROOT/k).read_bytes()==b for k,b in raw.items()),'SOURCE_CHANGED')
    gate={'STATUS':'PASS','SELF_TEST':st,'SCOPE':'E5D_5_SCOPED_MOCK_STATIC_AND_REPORTED_DEVICE_OBSERVATIONS','E5D_5_GATE':'PASS_WITH_EXPLICIT_LIMITS','PINNED_INPUT_HASHES':'9/9 PASS','ASYNC_MOCK':'14/14 RECORDED_PASS','STATIC_AUDIT':'6/6 RECORDED_PASS','PROFILE_LOGOUT_STATIC_REVIEW':'PASS_WITH_LIMITS','PAGE_UI':'16/16 USER_REPORTED_PASS','STORAGE_KEY_INVENTORY':'2/2 USER_REPORTED_PASS','SOURCE_FILE_SHA256':PINS,'FROZEN_FILE_SHA256':hashes,'LIMITATIONS':LIMITS,'LIVE_REVALIDATION':'NO','DB_WRITES':'NO','NETWORK_REQUESTS':0,'APP_CODE_CHANGES':'NO','E5D_6':'NOT_STARTED','NEW_CASE_AUTHORIZED_BY_SCRIPT':'NO','FORMAL_E5D_GATE_CREATED':'NO','RELEASE_GATE':'V1_NO_GO','EXIT_CODE':0}
    b=enc(gate);f=out/'B5_2E5D_5_GATE.json';f.write_bytes(b);need(f.read_bytes()==b,'GATE_READBACK');print('[##############################] 100% | Scoped E5D.5 evidence frozen',flush=True);report({**gate,'GATE_SHA256':sha(b),'EVIDENCE_PATH':str(out)});return 0
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        report({'STATUS':'FAIL','ERROR_TYPE':type(e).__name__,'ERROR':str(e) if isinstance(e,RuntimeError) else 'LOCAL_EVIDENCE_READ_OR_WRITE_ERROR','E5D_5_GATE':'NOT_FINALIZED','FORMAL_E5D_GATE_CREATED':'NO','DB_WRITES':'NO','NETWORK_REQUESTS':0,'APP_CODE_CHANGES':'NO','RELEASE_GATE':'V1_NO_GO','EXIT_CODE':1});sys.exit(1)
