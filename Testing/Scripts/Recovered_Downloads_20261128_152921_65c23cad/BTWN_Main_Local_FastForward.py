import os, sys, subprocess, pathlib, json, time, threading, uuid, tempfile, re, stat
from datetime import datetime
BASE='87af030a99241259e98172ee3911217614e70f91'
TARGET='906f1381890eabad132d8f4bb9019f1788bc4d9c'
TREE='ec468720fff79d25c0bc5b68a321966c89ca9b06'
ROOT=pathlib.Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
URLS={'https://github.com/ccczzzh/couplejudge.git','https://github.com/ccczzzh/couplejudge','git@github.com:ccczzzh/couplejudge.git','git@github.com:ccczzzh/couplejudge','ssh://git@github.com/ccczzzh/couplejudge.git'}

def require(x,msg):
    if not x: raise RuntimeError(msg)
def git(root,*args,raw=False):
    env=os.environ.copy(); env.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0')
    p=subprocess.run(['git','-C',str(root),*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,timeout=120)
    if p.returncode: raise RuntimeError('Git command failed: '+args[0]+' (exit '+str(p.returncode)+')')
    return p.stdout if raw else p.stdout.decode('utf-8','strict').strip()
def safe_url(s): return s.lower().rstrip('/') in URLS
def clean(root): return not git(root,'status','--porcelain=v1','-z','--untracked-files=no',raw=True)
def additions(root,old,new,n):
    data=git(root,'diff','--name-status','--no-renames','-z',old,new,raw=True).split(b'\0')
    require(data[-1]==b'' and len(data)==2*n+1,'Unexpected change count')
    paths=[]
    for i in range(0,len(data)-1,2):
        p=data[i+1].decode('utf-8'); parts=p.split('/')
        require(data[i]==b'A' and p.startswith('archive/development/') and all(x not in ('','.','..') and not re.search(r'[\\:*?"<>|\x00-\x1f]',x) and not x.endswith((' ','.')) for x in parts),'Unexpected change outside approved archive')
        paths.append(p)
    require(len(set(x.casefold() for x in paths))==n,'Case collision'); return paths

def guard_paths(root,paths):
    for p in paths:
        parts=p.split('/'); q=root
        for i,x in enumerate(parts):
            q=q/x
            if not os.path.lexists(q): continue
            s=q.lstat()
            require(not stat.S_ISLNK(s.st_mode) and not (getattr(s,'st_file_attributes',0)&0x400),'Reparse point in archive path')
            require(i<len(parts)-1 and q.is_dir(),'Existing local path collision: '+p)

def advance(root,target,hooks):
    git(root,'-c','core.hooksPath='+str(hooks),'-c','merge.autostash=false','merge','--ff-only','--no-autostash','--no-overwrite-ignore',target)

def selftest():
    result={}
    with tempfile.TemporaryDirectory() as d:
        r=pathlib.Path(d); h=r/'empty-hooks';h.mkdir();git(r,'init','-q','-b','main');git(r,'config','user.name','Synthetic');git(r,'config','user.email','test@example.invalid')
        (r/'base.txt').write_text('base');git(r,'add','base.txt');git(r,'commit','-qm','base');a=git(r,'rev-parse','HEAD')
        git(r,'checkout','-qb','next');p=r/'archive/development/a.txt';p.parent.mkdir(parents=True);p.write_text('archive');git(r,'add','archive');git(r,'commit','-qm','add');b=git(r,'rev-parse','HEAD');git(r,'checkout','-q','main')
        result['URL_ALLOWED']=safe_url('https://github.com/ccczzzh/CoupleJudge.git');result['WRONG_URL_REJECTED']=not safe_url('https://github.com/other/CoupleJudge.git');result['CREDENTIAL_URL_REJECTED']=not safe_url('https://token@github.com/ccczzzh/CoupleJudge.git');result['CLEAN']=clean(r)
        paths=additions(r,a,b,1);result['EXACT_ADDITION']=paths==['archive/development/a.txt'];guard_paths(r,paths);result['ABSENT_PATH_ALLOWED']=True
        p.parent.mkdir(parents=True,exist_ok=True);p.write_text('local');
        try: guard_paths(r,paths); result['COLLISION_REJECTED']=False
        except RuntimeError: result['COLLISION_REJECTED']=True
        p.unlink();(r/'base.txt').write_text('dirty');result['DIRTY_REJECTED']=not clean(r);git(r,'restore','base.txt')
        (r/'unrelated.txt').write_text('preserve');advance(r,b,h);result['REAL_FAST_FORWARD']=git(r,'rev-parse','HEAD')==b and clean(r);result['UNTRACKED_PRESERVED']=(r/'unrelated.txt').read_text()=='preserve';result['ARCHIVE_CHECKOUT']=p.read_text()=='archive'
        try: additions(r,b,a,1);result['DELETE_REJECTED']=False
        except RuntimeError:result['DELETE_REJECTED']=True
    require(all(result.values()),'Self-test failure');return result

def main():
    start=time.monotonic(); report={'STATUS':'FAIL','REMOTE_PUSH':'NO','RELEASE_GATE':'V1_NO_GO','LOCAL_UPDATE':'NOT_STARTED'};stage=['Starting'];stop=threading.Event()
    def progress(n,s):
        stage[0]=s; print(f'[{"#"*(n//5)}{"-"*(20-n//5)}] {n}% | {s} | {time.monotonic()-start:.1f}s',flush=True)
    def beat():
        while not stop.wait(5): print(f'Working | {stage[0]} | {time.monotonic()-start:.1f}s',flush=True)
    t=threading.Thread(target=beat,daemon=True);t.start();run=None
    try:
        progress(5,'Running independent Git self-tests');report['SELF_TEST']=selftest()
        require(ROOT.is_dir() and pathlib.Path(git(ROOT,'rev-parse','--show-toplevel')).resolve()==ROOT.resolve(),'Wrong repository root')
        run=ROOT/'Testing'/'Runs'/('Main_Local_FastForward_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);run.mkdir(parents=True);report['EVIDENCE_PATH']=str(run)
        hooks=run/'empty-hooks';hooks.mkdir()
        progress(20,'Checking local main and exact remote target')
        require(git(ROOT,'symbolic-ref','--short','HEAD')=='main','Not on local main')
        old=git(ROOT,'rev-parse','HEAD');report['LOCAL_BEFORE']=old;require(old in (BASE,TARGET),'Unexpected local HEAD; stop without checkout')
        require(clean(ROOT),'Tracked local changes present; stop without checkout')
        for state in ('MERGE_HEAD','CHERRY_PICK_HEAD','REVERT_HEAD','rebase-merge','rebase-apply','sequencer','BISECT_START'):
            path=pathlib.Path(git(ROOT,'rev-parse','--git-path',state));require(not (path if path.is_absolute() else ROOT/path).exists(),'Git operation already in progress')
        require(safe_url(git(ROOT,'remote','get-url','origin')),'Unexpected origin URL')
        git(ROOT,'fetch','--no-tags','origin','refs/heads/main:refs/remotes/origin/main');require(git(ROOT,'rev-parse','refs/remotes/origin/main')==TARGET,'Remote main changed')
        require(git(ROOT,'rev-parse',TARGET+'^{tree}')==TREE,'Target tree mismatch')
        require(git(ROOT,'rev-list','--count',BASE+'..'+TARGET)=='2','Unexpected commit count')
        git(ROOT,'merge-base','--is-ancestor',BASE,TARGET)
        progress(50,'Checking 172 additions and local path collisions');paths=additions(ROOT,BASE,TARGET,172);report['APPROVED_ADDITIONS']=len(paths)
        if old!=TARGET: guard_paths(ROOT,paths)
        (run/'APPROVED_PATHS.json').write_text(json.dumps(paths,indent=2),encoding='utf-8')
        require(git(ROOT,'rev-parse','HEAD')==old and clean(ROOT) and git(ROOT,'symbolic-ref','--short','HEAD')=='main','Local state changed during preflight')
        progress(75,'Fast-forwarding local main only; no push')
        if old!=TARGET:
            report['LOCAL_UPDATE']='ATTEMPTED';advance(ROOT,TARGET,hooks)
        report['LOCAL_UPDATE']='FAST_FORWARD' if old!=TARGET else 'ALREADY_CURRENT'
        progress(90,'Verifying final HEAD, tree and clean tracked state')
        require(git(ROOT,'rev-parse','HEAD')==TARGET and git(ROOT,'rev-parse','HEAD^{tree}')==TREE and clean(ROOT),'Post-update verification failed')
        require(git(ROOT,'symbolic-ref','--short','HEAD')=='main','Branch changed')
        remote=git(ROOT,'ls-remote','--exit-code','origin','refs/heads/main').split();require(remote==[TARGET,'refs/heads/main'],'Remote main changed during operation')
        report.update(STATUS='PASS',LOCAL_AFTER=TARGET,REMOTE_MAIN=TARGET,TREE=TREE,TRACKED_CLEAN=True,B5_WORKTREE_TOUCHED='NO',EXIT_CODE=0)
    except Exception as e:
        report.update(ERROR_TYPE=type(e).__name__,ERROR=str(e),EXIT_CODE=1)
        if report['LOCAL_UPDATE']!='NOT_STARTED': report['RECOVERY']='Inspect current Git status; do not reset or retry blindly.'
    finally:
        stop.set();t.join(1);progress(100,'Local synchronization finished');report['ELAPSED_SECONDS']=round(time.monotonic()-start,2)
        if run: (run/'RESULTS.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print('===== MAIN LOCAL FAST FORWARD FINAL REPORT =====');print(json.dumps(report,indent=2));print('===== END FINAL REPORT =====')
    return report['EXIT_CODE']
if __name__=='__main__':
    if sys.argv[1:]==['--self-test']: print(json.dumps(selftest(),indent=2))
    else: sys.exit(main())
