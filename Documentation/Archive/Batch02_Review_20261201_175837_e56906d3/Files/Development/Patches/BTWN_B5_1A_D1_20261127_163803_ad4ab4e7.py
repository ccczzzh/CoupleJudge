"""Read-only diagnosis of B5.1A R2 baseline predicates; no recovery writes."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import threading
import time
from datetime import datetime
from uuid import uuid4

ROOT = Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
B4_FOLDER = 'CoupleJudge-B4-candidate-20261127_160345_21bc8688'
EXPECTED = {
    'original': {'head':'e8683e824d352e35c72aa5e4f2deb51b4ace0509', 'branch':'checkpoint/parser-runtime-20261127', 'local_main':'48831852e3b9c7e29384fa10092e366910ae5317', 'status':''},
    'candidate': {'head':'2629a28217bb3ff14bc64809ac3908a7afe1f718', 'branch':'candidate/b4-unified-20261127_160345_21bc8688', 'tree':'ad2f9fe61d89509f634a4db9a0be6246c216bf34', 'status':''},
}

def git(cwd,*args):
    env = os.environ.copy()
    env.update(GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
    p = subprocess.run(['git','-c','core.longpaths=true','-c','color.ui=false',*args], cwd=cwd, env=env, capture_output=True, timeout=60)
    if p.returncode:
        raise RuntimeError(f'Git {args[0]} exit {p.returncode}; raw stderr withheld')
    return p.stdout

def txt(cwd,*args):
    return git(cwd,*args).decode('utf-8','replace').strip()

def names(cwd,*args):
    return [x.decode('utf-8','replace') for x in git(cwd,*args).split(b'\0') if x]

def compare(actual,expected):
    return {key:actual.get(key)==value for key,value in expected.items()}

def snapshot(cwd,role):
    if not cwd.is_dir():
        raise RuntimeError('Worktree directory missing: '+role)
    top=Path(txt(cwd,'rev-parse','--show-toplevel')).resolve()
    if top != cwd.resolve():
        raise RuntimeError('Worktree root mismatch: '+role)
    actual={'head':txt(cwd,'rev-parse','HEAD'), 'branch':txt(cwd,'branch','--show-current')}
    if role=='original':
        actual['local_main']=txt(cwd,'rev-parse','refs/heads/main')
    else:
        actual['tree']=txt(cwd,'rev-parse','HEAD^{tree}')
    mode='no' if role=='original' else 'all'
    actual['status']=txt(cwd,'status','--porcelain=v1','--untracked-files='+mode)
    checks=compare(actual,EXPECTED[role])
    staged=names(cwd,'diff','--cached','--no-renames','--name-only','-z')
    unstaged=names(cwd,'diff','--no-renames','--name-only','-z')
    untracked=names(cwd,'ls-files','--others','--exclude-standard','-z') if role=='candidate' else []
    return {'head':actual['head'],'branch':actual['branch'], **{k:actual[k] for k in ('tree','local_main') if k in actual}, 'checks':checks,'tracked_staged_count':len(staged),'tracked_staged_paths':staged[:30],'tracked_unstaged_count':len(unstaged),'tracked_unstaged_paths':unstaged[:30], 'untracked_checked':role=='candidate','untracked_count':len(untracked) if role=='candidate' else None,'untracked_paths':untracked[:30], 'status_preview':actual['status'].splitlines()[:30]}

def self_test():
    # Test independent predicate reporting, including each individual mismatch.
    for expected in EXPECTED.values():
        if not all(compare(expected,expected).values()): raise RuntimeError('Positive fixture failed')
        for key in expected:
            changed=dict(expected); changed[key]='__different__'
            if [k for k,v in compare(changed,expected).items() if not v]!=[key]: raise RuntimeError('Negative fixture failed: '+key)
    return 10

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--self-test',action='store_true'); args=ap.parse_args()
    if args.self_test:
        print('Predicate fixtures passed:',self_test()); return 0
    root=ROOT.resolve()
    if not (root/'Testing/Runs').is_dir(): raise RuntimeError('Canonical project evidence directory missing')
    run=root/'Testing/Runs'/('B5_1A_D1_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]); run.mkdir(exist_ok=False)
    start=time.monotonic(); stop=threading.Event(); stage=[0,'Starting']
    def progress(p,msg):
        stage[:]=[p,msg]; n=int(p*30/100)
        print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {msg} | {time.monotonic()-start:.1f}s",flush=True)
    def heartbeat():
        while not stop.wait(5): progress(*stage)
    threading.Thread(target=heartbeat,daemon=True).start()
    result={'STATUS':'FAIL','FAILED_CHECKS':[]}; exitcode=1
    try:
        progress(5,'Checking diagnostic predicates'); result['SELF_TEST_FIXTURES']=self_test()
        for p,role,cwd in ((25,'original',root),(60,'candidate',root.parent/B4_FOLDER)):
            progress(p,'Inspecting '+role+' worktree read-only')
            try:
                s=snapshot(cwd,role); result[role.upper()]=s
                result['FAILED_CHECKS'] += [role+'.'+k for k,v in s['checks'].items() if not v]
            except Exception as e:
                result[role.upper()]={'error':str(e) if isinstance(e,RuntimeError) else type(e).__name__}; result['FAILED_CHECKS'].append(role+'.inspection_error')
        progress(90,'Summarising exact baseline differences')
        result['BASELINE_GATE']='PASS' if not result['FAILED_CHECKS'] else 'REVIEW_REQUIRED'
        result['STATUS']='PASS'; exitcode=0
    except Exception as e:
        result['ERROR']=str(e) if isinstance(e,RuntimeError) else type(e).__name__
    finally:
        stop.set(); result.update(GIT_STAGE_COMMIT_PUSH='NO',GIT_RESET_CLEAN='NO',WORKTREE_CREATED='NO',DATABASE_ACCESSED='NO',CONTAINERS_MODIFIED='NO',RELEASE_GATE='V1_NO_GO',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=exitcode)
        report='===== B5.1A D1 FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in result.items())+'\n===== END FINAL REPORT ====='
        (run/'RESULTS.json').write_text(json.dumps(result,indent=2,ensure_ascii=True),encoding='utf-8'); (run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8'); progress(100,'Diagnostic finished'); print(report)
    return exitcode

if __name__=='__main__': raise SystemExit(main())
