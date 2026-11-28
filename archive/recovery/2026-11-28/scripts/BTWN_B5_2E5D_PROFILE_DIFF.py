"""Offline profile provenance diagnostic. Does not modify source or app storage.
Diff is local only; stdout contains no source text or credentials.
"""
import difflib, hashlib, json, os, re, subprocess, sys, uuid
from datetime import datetime
from pathlib import Path
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
AUDIT='B5_2E5D_PAGE_CACHE_AUDIT_20261127_223710_50bb163b'
AUDIT_HASH='54c5be964f9144271342e983140a21ddd8dce9ded5f952766429d659fa3a9970'
STAGE=Path('Development/Stage/B5_2D1_20261127_173711_d3846b21/frontend/src')
PROFILE=Path('pages/profile/index.tsx')
PIN='59e9e22c7c3b14e46794fcd894c01ef59a36e180f84db39c88d26a614ebfdf87'
MAIN_BLOB='5b87d319872961b0b86c3ee093df16cb71349db2'
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def need(ok, code):
    if not ok:raise RuntimeError(code)
def normalized(b):return b.decode('utf-8-sig').replace('\r\n','\n').replace('\r','\n')
def analyze(a,b):
    a,b=normalized(a),normalized(b)
    aa,bb=a.splitlines(keepends=True),b.splitlines(keepends=True)
    groups=[]
    for t,i,j,k,l in difflib.SequenceMatcher(None,aa,bb,autojunk=False).get_opcodes():
        if t=='equal':continue
        delta=''.join(aa[i:j]+bb[k:l]);groups.append({'change':t,'main_lines':[i+1,j] if j>i else [],'candidate_lines':[k+1,l] if l>k else [],'guard_related':bool(re.search(r'\b(?:guard|privacyPage|relationshipPrivacy)\b',delta)),'auth_related':bool(re.search(r'(?i)auth|login|token|session|openid',delta)),'network_related':bool(re.search(r'(?i)request|https?://|api_',delta)),'storage_related':bool(re.search(r'(?i)storage|cache|filesystem',delta))})
    return {'normalized_text_equal':a==b,'trailing_whitespace_only':a!=b and [x.rstrip() for x in a.splitlines()]==[x.rstrip() for x in b.splitlines()],'change_groups':groups},''.join(difflib.unified_diff(aa,bb,fromfile='verified-main-profile',tofile='frozen-candidate-profile',n=3))
def selftest():
    need(analyze(b'a\r\n',b'a\n')[0]['normalized_text_equal'],'LF_TEST')
    need(analyze(b'a\n',b'a  \n')[0]['trailing_whitespace_only'],'SPACE_TEST')
    v,d=analyze(b'guard.run(x)\n',b'guard.run(y)\n');need(v['change_groups'][0]['guard_related'] and '-guard.run(x)' in d,'GUARD_TEST')
    need(analyze(b'a\n',b'getStorageSync(x)\n')[0]['change_groups'][0]['storage_related'],'STORAGE_TEST')
    need(blob(b'')=='e69de29bb2d1d6434b8b29ae775ad8c2e48c5391','BLOB_TEST')
    return '5/5 PASS'
def main():
    t=selftest()
    if '--self-test' in sys.argv:print('SELF_TEST: '+t);return 0
    runs=ROOT/'Testing/Runs';audit=runs/AUDIT/'RESULTS.json';raw=audit.read_bytes();need(sha(raw)==AUDIT_HASH,'AUDIT_HASH_MISMATCH');r=json.loads(raw)
    need(r.get('STATUS')=='PASS' and r.get('PAGE_INVENTORY',{}).get('profile',{}).get('sha256')==PIN and r['PAGE_INVENTORY']['profile']['main_blob_match']=='DIFFERENT_REVIEW','AUDIT_SCOPE_MISMATCH')
    p=ROOT/STAGE/PROFILE;b=p.read_bytes();need(sha(b)==PIN,'CANDIDATE_PROFILE_CHANGED')
    print('[######------------------------] 20% | Frozen audit and profile verified',flush=True)
    # Local object only; suppress lazy fetch for partial clones and reject object replacements.
    env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_TERMINAL_PROMPT':'0','GIT_NO_REPLACE_OBJECTS':'1'}
    proc=subprocess.run(['git','--no-replace-objects','-C',str(ROOT),'cat-file','blob',MAIN_BLOB],capture_output=True,env=env,timeout=15)
    need(proc.returncode==0,'REFERENCE_BLOB_NOT_AVAILABLE_LOCALLY');a=proc.stdout;need(blob(a)==MAIN_BLOB,'REFERENCE_BLOB_HASH_MISMATCH')
    info,diff=analyze(a,b);need(p.read_bytes()==b and audit.read_bytes()==raw,'SOURCE_DRIFT')
    out=runs/('B5_2E5D_PROFILE_DIFF_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir()
    dpath=out/'PROFILE_DIFF_LOCAL_ONLY.txt';dpath.write_bytes(diff.encode('utf-8'));need(dpath.read_bytes()==diff.encode('utf-8'),'DIFF_READBACK')
    # Non-substantive classifications are diagnostic, not formal approval.
    category='NORMALIZED_TEXT_EQUAL' if info['normalized_text_equal'] else 'TRAILING_WHITESPACE_ONLY' if info['trailing_whitespace_only'] else 'SUBSTANTIVE_OR_FORMATTING_REVIEW_REQUIRED'
    res={'STATUS':'PASS','SCOPE':'LOCAL_PROFILE_DIFF_CAPTURE_ONLY','SELF_TEST':t,'AUDIT_HASH':'PASS','CANDIDATE_PROFILE_SHA256':sha(b),'REFERENCE_GIT_BLOB':blob(a),'CLASSIFICATION':category,'DIFF_SUMMARY':info,'DIFF_SHA256':sha(diff.encode('utf-8')),'LOCAL_DIFF_FILE':str(dpath),'SEMANTIC_REVIEW':'NOT_PERFORMED','REAL_DEVICE_STORAGE':'NOT_TESTED','REAL_DEVICE_ASYNC_TIMING':'NOT_TESTED','E5D_5_FORMAL_GATE':'NOT_FINALIZED','DB_WRITES':'NO','NETWORK_REQUESTS':0,'APP_CODE_CHANGES':'NO','RELEASE_GATE':'V1_NO_GO','EVIDENCE_PATH':str(out),'EXIT_CODE':0}
    (out/'RESULTS.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf-8');print('[##############################] 100% | Local diff captured',flush=True);report(res);return 0
def report(r):
    print('===== B5.2E5D-PROFILE-DIFF FINAL REPORT =====')
    for k,v in r.items():print(k+': '+json.dumps(v,ensure_ascii=True))
    print('===== END FINAL REPORT =====')
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        report({'STATUS':'FAIL','ERROR_TYPE':type(e).__name__,'ERROR':str(e) if isinstance(e,RuntimeError) else 'LOCAL_READ_OR_GIT_ERROR','DB_WRITES':'NO','APP_CODE_CHANGES':'NO','RELEASE_GATE':'V1_NO_GO','EXIT_CODE':1});sys.exit(1)
