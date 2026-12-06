"""Update only development status documents; preserve previous Git blob verbatim."""
import os, sys, subprocess, pathlib, json, time, threading, uuid, tempfile, hashlib, stat
from datetime import datetime
ROOT=pathlib.Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
BASE='906f1381890eabad132d8f4bb9019f1788bc4d9c'
TREE='ec468720fff79d25c0bc5b68a321966c89ca9b06'
TODO='TODOLIST.md'; INDEX='archive/todolist/README.md'
SNAP='archive/todolist/TODOLIST_2026-11-27_pre-main-sync-close.md'
URLS={'https://github.com/ccczzzh/couplejudge.git','https://github.com/ccczzzh/couplejudge','git@github.com:ccczzzh/couplejudge.git','git@github.com:ccczzzh/couplejudge','ssh://git@github.com/ccczzzh/couplejudge.git','ssh://git@github.com/ccczzzh/couplejudge'}
HEADLINE='**B4 unified integration: 11/13 (84.6%).**'
START='## 1. B4 unified integration'; END='## 3. Evidence boundaries'
SECTION='''## 1. B4 unified integration (scoped closure)

- [x] U01-U05: Environment, dependency and source integration.
- [x] U06: Frontend privacy and runtime validation.
- [x] U07: Backend and isolated MySQL regression.
- [x] U08: TypeScript noEmit, zero diagnostics in validated candidate.
- [x] U09: Frozen WeChat build and private HTTPS test stack.
- [x] U10: Business workflow acceptance (see evidence boundaries; BUG-001 remains open).
- [x] U11: Two-device controlled persistence acceptance.
- [x] U12: Candidate Git integration, review, authorized commit and push.
  - [x] U12A-F: Inventory, separate worktree, content verification, handover and candidate publication.
- [x] U13: Reusable asset and development-standard archival; independent reusable-tool acceptance NOT_EXECUTED.

B4 business candidate `2629a28217bb3ff14bc64809ac3908a7afe1f718` was fast-forwarded to main. Scoped B4 closure does not close global P0 or authorize production.

## 2. B5 release preparation and next priorities

B5 weighted planning estimate: **16%**, B5.2: **60%**, B5.2D: **80%**. These are retained planning estimates, not a new overall V1 measurement.

- [x] B5.1: Baseline A/B/C.
- [ ] B5.2: U10-BUG-001 and unbound-state OBS-001.
  - [x] A: Local diagnosis; original incident cause unproven.
  - [x] B: Expected-user consistency guard (not independent authentication).
  - [x] C: Negotiated unbound-state response and client handling.
  - [ ] D: Integration acceptance.
    - [x] D1: Frozen source snapshot (140 files).
    - [x] D2: Independent synthetic MySQL/API/proxy runtime.
    - [x] D3: Real loopback HTTP synthetic-session checks (105/105 reported).
    - [x] D4: TypeScript and Taro build, frozen WeChat payload (56 files reported).
    - [ ] D5A: Private HTTPS isolation, planned 8444; no public Funnel.
    - [ ] D5B: Authorized test WeChat credential injection.
    - [ ] D5C: HTTPS contract regression.
  - [ ] E: Real dual-device identity and unbound-state acceptance. BUG-001 and OBS-001 not formally closed.
- [ ] B5.3: Final privacy transport and weak-network acceptance.
- [ ] B5.4: Joint-account/data design.
- [ ] B5.5: G02 account cancellation.
- [ ] B5.6: G03 export.
- [ ] B5.7: G04 deletion/anonymization.
- [ ] B5.8: G05 policy.
- [ ] B5.9: Integrated regression.
- [ ] B5.10: Git and asset archival after acceptance.

B5 business changes remain in a separate local worktree based on B4; not merged into main. Preserve both isolated test runtimes; do not restart or delete their databases. Reconcile this status update with the B5 worktree's separately edited TODO when integrating, not by overwriting either version.

### Main synchronization and historical archive

- [x] B4 business source fast-forward to GitHub main.
- [x] Four append-only historical archive batches, aggregate summary and local reconciliation.
- [x] 434/434 original hashes and 361/361 reference files verified in local user-reported acceptance.
- [x] 370 added archive/management files; 262 exact original entries, 21 redacted references, 12 partial ZIP references, 139 local-only entries. 20 outside-review entries and 146 skipped subtrees remain excluded. Not a complete backup.
- [x] Local main fast-forward to `906f1381890eabad132d8f4bb9019f1788bc4d9c` (user-reported clean tracked state, no B5 worktree change).
- [ ] B5 source publication after independent acceptance and explicit authorization.

See [historical archive status](archive/development/ARCHIVE_STATUS_2026-11-27.md). Next development task: B5.2D5A. No production deployment or real database access authorized.

'''
def need(x,m):
    if not x: raise RuntimeError(m)
def git(r,*a,data=None,index=None):
    env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')};env.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0')
    if index:env['GIT_INDEX_FILE']=str(index)
    p=subprocess.run(['git','-c','core.longpaths=true','-c','core.fsmonitor=false','-C',str(r),*a],input=data,capture_output=True,env=env,timeout=120)
    need(p.returncode==0,'Git failed: '+a[0]);return p.stdout
def txt(r,*a):return git(r,*a).decode().strip()
def clean(r):return not git(r,'status','--porcelain=v1','-z','--untracked-files=no')
def remote(r,expected):
    for a in [('remote','get-url','--all','origin'),('remote','get-url','--push','--all','origin')]:
        u=txt(r,*a).splitlines();need(len(u)==1 and u[0].lower() in URLS,'Unexpected origin URL')
    need(txt(r,'ls-remote','--refs','origin','refs/heads/main')==expected+'\trefs/heads/main','Remote changed')
def documents(old,idx):
    s=old.decode('utf-8'); i=idx.decode('utf-8');need(s.count(HEADLINE)==1 and s.count(START)==1 and s.count(END)==1 and s.index(START)<s.index(END),'TODO anchors changed')
    need('## 4. 全局 P0' in s and 'V1_NO_GO' in s and 'G02_S2_P0_OPEN' in s and 'F5C2_READ_TIMING_RISK_OPEN' in s,'Missing release gates')
    s=s.replace(HEADLINE,'**B4 unified integration: 13/13 (100%, scoped only).**\n**B5 release preparation: 16% (planning estimate).**')
    s=s[:s.index(START)]+SECTION+s[s.index(END):]
    need(SNAP.split('/')[-1] not in i,'Historical snapshot already indexed')
    i=i.rstrip('\n')+'\n\n- 2026-11-27: [Pre-main-sync-close TODO](./'+SNAP.split('/')[-1]+') preserved byte-for-byte from `'+BASE+'`; root TODO updated for scoped B4 closure, B5 progress and historical archive reconciliation. Release remains V1_NO_GO.\n'
    need(s[s.index(END):]==old.decode()[old.decode().index(END):],'Inherited evidence or release section changed')
    return {TODO:s.encode(),INDEX:i.encode(),SNAP:old}
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(r,c,p):return git(r,'cat-file','blob',c+':'+p)
def verify_diff(r,base,c):
    raw=git(r,'diff-tree','--no-commit-id','--name-status','--no-renames','-r','-z',base,c).split(b'\0');need(raw[-1]==b'' and len(raw)==7,'Unexpected diff count');need({raw[j+1].decode():raw[j].decode() for j in range(0,6,2)}=={TODO:'M',INDEX:'M',SNAP:'A'},'Unexpected commit paths')
def make_commit(r,base,docs,ix):
    git(r,'read-tree',base,index=ix)
    for p,b in docs.items():
        oid=git(r,'hash-object','-w','--stdin',data=b).decode().strip();git(r,'update-index','--add','--cacheinfo',f'100644,{oid},{p}',index=ix)
    tree=git(r,'write-tree',index=ix).decode().strip();c=txt(r,'-c','commit.gpgsign=false','commit-tree',tree,'-p',base,'-m','docs: reconcile B4 closure, B5 progress and archive status')
    verify_diff(r,base,c);need(txt(r,'show','-s','--format=%P',c)==base,'Parent mismatch')
    for p,b in docs.items():need(blob(r,c,p)==b,'Commit bytes mismatch')
    return c,tree
def guard(r):
    need(txt(r,'branch','--show-current')=='main' and txt(r,'rev-parse','HEAD')==BASE and clean(r),'Local main changed or dirty')
    for s in ('MERGE_HEAD','CHERRY_PICK_HEAD','REVERT_HEAD','rebase-merge','rebase-apply','sequencer','BISECT_START'):
        p=pathlib.Path(txt(r,'rev-parse','--git-path',s));need(not (p if p.is_absolute() else r/p).exists(),'Git operation in progress')
    for p in (TODO,INDEX,SNAP):
        q=r
        for j,part in enumerate(p.split('/')):
            q=q/part
            if not os.path.lexists(q):continue
            st=q.lstat();need(not stat.S_ISLNK(st.st_mode) and not getattr(st,'st_file_attributes',0)&0x400,'Reparse point in doc path')
        if p==SNAP:need(not os.path.lexists(q),'Snapshot path collision')
def verify_snapshot(r,c,old):
    need(blob(r,c,SNAP)==old,'Historical snapshot Git blob differs from original')
    need(txt(r,'rev-parse',c+':'+SNAP)==txt(r,'rev-parse',txt(r,'show','-s','--format=%P',c)+':'+TODO),'Historical snapshot blob identity differs')

def selftest(res=None):
    if res is None:res={}
    o=(HEADLINE+'\nG02_S2_P0_OPEN F5C2_READ_TIMING_RISK_OPEN V1_NO_GO\n'+START+'\nold\n'+END+'\n## 4. 全局 P0\nkeep\n').encode();i=b'index\n';d=documents(o,i)
    res.update(SNAPSHOT_EXACT=d[SNAP]==o,P0_PRESERVED=d[TODO].endswith(o[o.index(END.encode()):]),STATUS_UPDATED=b'13/13' in d[TODO] and b'16%' in d[TODO],INDEX_UPDATED=SNAP.split('/')[-1].encode() in d[INDEX])
    for name,b in [('ANCHOR_REJECT',o.replace(HEADLINE.encode(),b'x')),('GATE_REJECT',o.replace(b'V1_NO_GO',b'x'))]:
        try:documents(b,i);res[name]=False
        except RuntimeError:res[name]=True
    for mode in ('LF','CRLF'):
        try:
            with tempfile.TemporaryDirectory() as td:
                r=pathlib.Path(td);git(r,'init','-q','-b','main');git(r,'config','user.name','Fixture');git(r,'config','user.email','fixture@example.invalid');git(r,'config','core.autocrlf','true' if mode=='CRLF' else 'false');git(r,'config','core.eol','crlf' if mode=='CRLF' else 'lf');git(r,'config','commit.gpgsign','false');hooks=r/'empty-hooks';hooks.mkdir();git(r,'config','core.hooksPath',str(hooks));(r/INDEX).parent.mkdir(parents=True);(r/TODO).write_bytes(o);(r/INDEX).write_bytes(i);git(r,'add',TODO,INDEX);git(r,'commit','-qm','base');base=txt(r,'rev-parse','HEAD');need(blob(r,base,TODO)==o,'Fixture base blob differs');c,t=make_commit(r,base,d,r/'isolated-index');res[mode+'_EXACT_DIFF']=True;res[mode+'_LOCAL_UNCHANGED']=txt(r,'rev-parse','HEAD')==base and clean(r);res[mode+'_EXACT_TREE']=txt(r,'rev-parse',c+'^{tree}')==t
                (r/'untracked.txt').write_bytes(b'keep');git(r,'merge','--ff-only','--no-autostash','--no-overwrite-ignore',c);res[mode+'_REAL_FAST_FORWARD']=txt(r,'rev-parse','HEAD')==c and clean(r);res[mode+'_UNTRACKED_PRESERVED']=(r/'untracked.txt').read_bytes()==b'keep'
                verify_snapshot(r,c,o);res[mode+'_ARCHIVED_BLOB_EXACT']=True
                raw=(r/SNAP).read_bytes();res[mode+'_CHECKOUT_EOL']=raw==(o.replace(b'\n',b'\r\n') if mode=='CRLF' else o)
                res[mode+'_CHECKOUT_FILTERED_BLOB']=txt(r,'hash-object','--path='+SNAP,str(r/SNAP))==txt(r,'rev-parse',c+':'+SNAP)
                try:verify_snapshot(r,c,o+b'changed');res[mode+'_WRONG_SNAPSHOT_REJECTED']=False
                except RuntimeError:res[mode+'_WRONG_SNAPSHOT_REJECTED']=True
        except Exception as e:
            res[mode+'_FIXTURE_COMPLETED']=False
            raise RuntimeError('Selftest '+mode+' fixture failed: '+(str(e) if isinstance(e,RuntimeError) else type(e).__name__)) from e
    failed=[k for k,v in res.items() if not v];need(not failed,'Selftest failed: '+', '.join(failed));return res
def main():
    start=time.monotonic();stage=['Start'];stop=threading.Event();r={'STATUS':'FAIL','REMOTE_PUSH':'NO','LOCAL_UPDATE':'NO','RELEASE_GATE':'V1_NO_GO','B5_WORKTREE_TOUCHED':'NO'};run=None
    def progress(n,s):
        stage[0]=s;print(f'[{"#"*(n//5)}{"-"*(20-n//5)}] {n}% | {s} | {time.monotonic()-start:.1f}s',flush=True)
    def beat():
        while not stop.wait(5):print(f'Working | {stage[0]} | {time.monotonic()-start:.1f}s',flush=True)
    th=threading.Thread(target=beat,daemon=True);th.start()
    try:
        progress(5,'Running Git self-tests');need(pathlib.Path(txt(ROOT,'rev-parse','--show-toplevel')).resolve()==ROOT.resolve(),'Wrong repo root');run=ROOT/'Testing'/'Runs'/('Main_TODO_Update_R2_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);run.mkdir(parents=True);r['EVIDENCE_PATH']=str(run);r['SELF_TEST']={};selftest(r['SELF_TEST'])
        progress(20,'Checking pinned clean local and remote main');guard(ROOT);remote(ROOT,BASE);need(txt(ROOT,'rev-parse','HEAD^{tree}')==TREE,'Unexpected base tree');old=blob(ROOT,BASE,TODO);idx=blob(ROOT,BASE,INDEX);docs=documents(old,idx)
        preview=run/'PREVIEW';preview.mkdir();
        for p,b in docs.items():q=preview/p;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
        r.update(PREVIEW_PATH=str(preview),PREVIEW_HASHES={p:sha(b) for p,b in docs.items()});progress(55,'Awaiting document-only approval');print('Review 3 preview documents. Confirm no external auto-deploy. Type PUBLISH TODO STATUS ONLY or Enter to stop.',flush=True)
        if input().strip()!='PUBLISH TODO STATUS ONLY':r['STATUS']='PREVIEW_ONLY';return 0
        progress(70,'Creating exact three-path documentation commit');guard(ROOT);remote(ROOT,BASE)
        for p,b in docs.items():need((preview/p).read_bytes()==b,'Preview changed')
        c,t=make_commit(ROOT,BASE,docs,run/'isolated-index');verify_snapshot(ROOT,c,old);r.update(COMMIT=c,TREE=t,ADDED_FILES=1,MODIFIED_FILES=2,DELETED_FILES=0);guard(ROOT);remote(ROOT,BASE);hooks=run/'empty-hooks';hooks.mkdir();progress(85,'Publishing documentation commit without force');r['REMOTE_PUSH']='ATTEMPTED_VERIFY_REQUIRED';git(ROOT,'-c','core.hooksPath='+str(hooks),'push','origin',c+':refs/heads/main');remote(ROOT,c);r['REMOTE_PUSH']='VERIFIED';guard(ROOT);progress(92,'Fast-forwarding local main to same document commit');r['LOCAL_UPDATE']='ATTEMPTED';git(ROOT,'-c','core.hooksPath='+str(hooks),'merge','--ff-only','--no-autostash','--no-overwrite-ignore',c);need(txt(ROOT,'rev-parse','HEAD')==c and txt(ROOT,'rev-parse','HEAD^{tree}')==t and clean(ROOT),'Final local verification failed');remote(ROOT,c);verify_snapshot(ROOT,c,old);r.update(STATUS='PASS',LOCAL_UPDATE='FAST_FORWARD',TRACKED_CLEAN=True,OLD_TODO_SHA256=sha(old),SNAPSHOT_EXACT=True,GLOBAL_P0_PRESERVED=True)
    except Exception as e:r.update(ERROR_TYPE=type(e).__name__,ERROR=str(e) if isinstance(e,RuntimeError) else 'Stopped; inspect evidence, do not retry blindly')
    finally:
        stop.set();th.join(1);progress(100,'TODO update finished');r['ELAPSED_SECONDS']=round(time.monotonic()-start,2);r['EXIT_CODE']=int(r['STATUS']=='FAIL');
        if run:(run/'FINAL_REPORT.json').write_text(json.dumps(r,indent=2),encoding='utf-8')
        print('===== MAIN TODO UPDATE R2 FINAL REPORT =====');print(json.dumps(r,indent=2));print('===== END FINAL REPORT =====')
    return r['EXIT_CODE']
if __name__=='__main__':
    if sys.argv[1:]==['--self-test']:
        checks={}
        try:selftest(checks)
        except Exception as e:
            print(json.dumps({'checks':checks,'error':str(e)},indent=2));sys.exit(1)
        print(json.dumps(checks,indent=2))
    else:sys.exit(main())
