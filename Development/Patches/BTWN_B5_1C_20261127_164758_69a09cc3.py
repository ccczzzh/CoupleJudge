"""B5.1C: seal local technical baseline evidence; no Git or service writes."""
import copy, hashlib, json, os, subprocess, sys, threading, time
from datetime import datetime
from pathlib import Path
from uuid import uuid4
BASE='2629a28217bb3ff14bc64809ac3908a7afe1f718'
BRANCH='release/b5-20261127_164000_aa16acc2'
NAME='CoupleJudge-B5-20261127_164000_aa16acc2'
A='B5_1A_R3_20261127_164000_aa16acc2'
B='B5_1B_20261127_164257_83a5d711'
DOCS={'TODOLIST.md':'134c09c32f3383aee743eb0b4698403c84afddbe10f52b4222107769e4d0a4cc','archive/todolist/README.md':'9167fa0fb3eb67501ca57fa5f67ece5d5d21e5a8351f487e414dd3fc9b7ea1b8','archive/todolist/TODOLIST_2026-11-27_pre-B5-release.md':'90a410518b26ab3a8acc68311ce3c414a4b760af2062f9926778865b3da17c10','docs/BTWN_B4_Closure_and_B5_Plan_2026-11-27.md':'b2b6b7ec5d3f572f7e19827a564c6c95fc824f81d4590f4d31672c65400b91e9'}
GROUPS=('B5_BASELINE','FRONTEND_TOOLCHAIN','PYTHON_TOOLCHAIN','B4_REFERENCE_BUILD','B4_REFERENCE_STACK','PRIVATE_HTTPS_HEALTH')
FP='0868263fdb577cd8151009676ce85cf0cddad10817d9c8b4e98c017fac55a609'
def sha(raw): return hashlib.sha256(raw).hexdigest()
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def predicates(a,b):
    return {
        'A_GATE':a.get('B5_1A_GATE')=='PASS' and a.get('STATUS')=='PASS' and a.get('EXIT_CODE')==0,
        'A_IDENTITY':a.get('B5_BASE_COMMIT')==BASE and a.get('NEW_BRANCH')==BRANCH,
        'A_PRESERVATION':a.get('ORIGINAL_WORKTREE_UNCHANGED') is True and a.get('B4_WORKTREE_UNCHANGED') is True and a.get('BUSINESS_SOURCE_CHANGED') is False,
        'A_DOCUMENTS':a.get('DOCUMENT_SHA256')==DOCS and a.get('DOCUMENT_FILES')==4,
        'B_GATE':b.get('B5_1B_GATE')=='PASS' and b.get('STATUS')=='PASS' and b.get('EXIT_CODE')==0 and b.get('FAILED_GROUPS')==[],
        'B_GROUPS':all(isinstance(b.get(k),dict) and b[k].get('status')=='PASS' for k in GROUPS),
        'B_BASE':b.get('B5_BASELINE',{}).get('base_commit')==BASE,
        'B_REFERENCE':b.get('B4_REFERENCE_BUILD',{}).get('fingerprint')==FP and b.get('B4_REFERENCE_BUILD',{}).get('payload_files')==56,
        'B_ISOLATION':b.get('B4_REFERENCE_STACK',{}).get('preserve_b4_db') is True and b.get('PRIVATE_HTTPS_HEALTH',{}).get('public_funnel_8443') is False,
        'NO_RUNTIME_CREATION':b.get('B5_RUNTIME_CREATION')=='NOT_EXECUTED',
        'NO_RELEASE':a.get('RELEASE_GATE')==b.get('RELEASE_GATE')=='V1_NO_GO',
    }
def selftest():
    a=dict(B5_1A_GATE='PASS',STATUS='PASS',EXIT_CODE=0,B5_BASE_COMMIT=BASE,NEW_BRANCH=BRANCH,ORIGINAL_WORKTREE_UNCHANGED=True,B4_WORKTREE_UNCHANGED=True,BUSINESS_SOURCE_CHANGED=False,DOCUMENT_SHA256=DOCS,DOCUMENT_FILES=4,RELEASE_GATE='V1_NO_GO')
    b={k:{'status':'PASS'} for k in GROUPS}; b.update(B5_1B_GATE='PASS',STATUS='PASS',EXIT_CODE=0,FAILED_GROUPS=[],B5_RUNTIME_CREATION='NOT_EXECUTED',RELEASE_GATE='V1_NO_GO');b['B5_BASELINE']['base_commit']=BASE;b['B4_REFERENCE_BUILD'].update(fingerprint=FP,payload_files=56);b['B4_REFERENCE_STACK']['preserve_b4_db']=True;b['PRIVATE_HTTPS_HEALTH']['public_funnel_8443']=False
    result={'VALID_ACCEPTED':all(predicates(a,b).values())}
    for name, side, key, value, expected in [('FAILED_A',0,'B5_1A_GATE','FAIL','A_GATE'),('WRONG_BRANCH',0,'NEW_BRANCH','main','A_IDENTITY'),('CHANGED_SOURCE',0,'BUSINESS_SOURCE_CHANGED',True,'A_PRESERVATION'),('WRONG_DOCS',0,'DOCUMENT_SHA256',{},'A_DOCUMENTS'),('FAILED_B',1,'FAILED_GROUPS',['X'],'B_GATE'),('MISSING_GROUP',1,'PYTHON_TOOLCHAIN',{},'B_GROUPS'),('WRONG_BUILD',1,'B4_REFERENCE_BUILD',{'status':'PASS','fingerprint':'bad','payload_files':56},'B_REFERENCE'),('PUBLIC_FUNNEL',1,'PRIVATE_HTTPS_HEALTH',{'status':'PASS','public_funnel_8443':True},'B_ISOLATION'),('RELEASE_CLAIM',1,'RELEASE_GATE','GO','NO_RELEASE'),('NEW_RUNTIME',1,'B5_RUNTIME_CREATION','PASS','NO_RUNTIME_CREATION')]:
        pair=[copy.deepcopy(a),copy.deepcopy(b)];pair[side][key]=value;result[name]=not predicates(*pair)[expected]
    need(all(result.values()),'Self-test failed');return result

def main():
    root=Path.cwd().resolve(); b5=root.parent/NAME
    run=root/'Testing/Runs'/('B5_1C_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]);run.mkdir(parents=True,exist_ok=False)
    start=time.monotonic();stop=threading.Event();stage=[0,'Starting'];lock=threading.Lock();r={'STATUS':'REVIEW_REQUIRED'}
    def progress(p,msg):
        with lock:
            stage[:]=[p,msg];n=int(p*30/100);print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {msg} | {time.monotonic()-start:.1f}s",flush=True)
    def heartbeat():
        while not stop.wait(5):progress(*stage)
    threading.Thread(target=heartbeat,daemon=True).start()
    def git(*args):
        env=os.environ.copy();env.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0')
        p=subprocess.run(['git',*args],cwd=b5,env=env,capture_output=True,timeout=30)
        need(p.returncode==0,'Git read failed: '+args[0]);return p.stdout
    def paths(raw):return {x.decode('utf-8') for x in raw.split(b'\0') if x}
    try:
        progress(5,'Checking evidence acceptance predicates');r['RUNNER_SELF_TEST']=selftest()
        progress(25,'Checking previous local evidence and release gates')
        evidence={}; reports=[]
        for name in (A,B):
            p=root/'Testing/Runs'/name/'RESULTS.json'; raw=p.read_bytes();reports.append(json.loads(raw.decode('utf-8-sig')));evidence[name]=sha(raw)
        a,b=reports;r['INHERITED_EVIDENCE_CHECKS']=predicates(a,b);r['EVIDENCE_SHA256']=evidence
        failed=[k for k,v in r['INHERITED_EVIDENCE_CHECKS'].items() if not v];need(not failed,'Evidence checks failed: '+','.join(failed))
        progress(60,'Checking current B5 identity and document scope')
        checks={'WORKTREE_PATH':Path(a['NEW_WORKTREE']).resolve()==b5.resolve(),'HEAD':git('rev-parse','HEAD').decode().strip()==BASE,'BRANCH':git('branch','--show-current').decode().strip()==BRANCH,'DOC_HASHES':all(sha((b5/p).read_bytes())==h for p,h in DOCS.items()),'NO_STAGED':not git('diff','--cached','--name-only','-z'),'CHANGED_PATHS':paths(git('diff','--name-only','-z'))|paths(git('ls-files','--others','--exclude-standard','-z'))==set(DOCS)}
        r['CURRENT_BASELINE_CHECKS']=checks;need(all(checks.values()),'Baseline checks failed: '+','.join(k for k,v in checks.items() if not v))
        progress(85,'Recording technical baseline and resource boundaries')
        record={'source_commit':BASE,'branch':BRANCH,'worktree':str(b5),'document_sha256':DOCS,'evidence_sha256':evidence,'full_byte_audit':'INHERITED_B5_1A_R3','toolchain_and_network':'INHERITED_B5_1B','b4_database':'PRESERVE; no B5 mutation tests','b4_dependencies':'REFERENCE_ONLY; prepare separate B5 runtime when needed','b5_runtime':'NOT_CREATED','next':'B5.2A read-only identity and role source diagnosis','open_gates':['U10-BUG-001','OBS-001','G02_S2_P0','F5C2_READ_TIMING_RISK','WEAK_NETWORK_DUPLICATE_POST','G02-G05','PRODUCTION_RELEASE'],'release_gate':'V1_NO_GO','approval':'TECHNICAL_BASELINE_ONLY_NOT_RELEASE_APPROVAL'}
        raw=json.dumps(record,indent=2,ensure_ascii=True).encode('utf-8');(run/'B5_BASELINE_GATE.json').write_bytes(raw);r.update(BASELINE_RECORD_SHA256=sha(raw),B5_1C_GATE='PASS',B5_1_GATE='PASS',B5_COMPLETED_STAGES='1/10',NEXT_STAGE='B5.2A',STATUS='PASS')
    except Exception as e:r.update(ERROR_TYPE=type(e).__name__,ERROR=str(e) if isinstance(e,RuntimeError) else 'Unexpected local evidence error; inspect files')
    finally:
        stop.set();r.update(FULL_AUDIT_REPEATED='NO',B5_RUNTIME_CREATED='NO',BUSINESS_SOURCE_MODIFIED='NO',GIT_STAGE_COMMIT_PUSH='NO',DATABASE_ACCESSED='NO',CONTAINERS_MODIFIED='NO',PRODUCTION_DEPLOYMENT='NO',RELEASE_GATE='V1_NO_GO',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=0 if r['STATUS']=='PASS' else 1)
        report='===== B5.1C FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in r.items())+'\n===== END FINAL REPORT =====';(run/'RESULTS.json').write_text(json.dumps(r,indent=2,ensure_ascii=True),encoding='utf-8');(run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8');progress(100,'Baseline review finished');print(report)
    return r['EXIT_CODE']
if __name__=='__main__':
    if '--self-test' in sys.argv:print(json.dumps(selftest(),indent=2))
    else:raise SystemExit(main())
