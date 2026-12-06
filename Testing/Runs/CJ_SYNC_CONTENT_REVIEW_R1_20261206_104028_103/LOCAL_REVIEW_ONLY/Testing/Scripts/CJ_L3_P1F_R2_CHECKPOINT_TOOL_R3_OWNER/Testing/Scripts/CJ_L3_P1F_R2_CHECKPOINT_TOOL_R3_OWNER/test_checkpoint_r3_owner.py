import importlib.util, pathlib, tempfile, subprocess, json, shutil, sys, zipfile, hashlib
import contextlib, os, re
from datetime import datetime, timezone
ROOT=pathlib.Path(sys.argv[1]).resolve(strict=True)
RUN=pathlib.Path(sys.argv[2]).resolve(strict=True)
assert RUN.is_relative_to(ROOT) and RUN.is_dir()
SCRIPTS=pathlib.Path(__file__).resolve().parent
INPUTS={"CJ_L3_P1F_R2_WINDOWS.zip":pathlib.Path(sys.argv[3]).resolve(strict=True),"CJ_L3_P1F_R2_ISOLATED_EVIDENCE.zip":pathlib.Path(sys.argv[4]).resolve(strict=True)}
assert len(sys.argv)==5
def h(b): return hashlib.sha256(b).hexdigest()
assert h((SCRIPTS/"CJ_P1F_R2_CHECKPOINT_R3_OWNER.py").read_bytes())=="9b889ca3166dfa0a328068fe88b16a2b8478bedd2e56498248ee605c6f8b6025"
assert h((SCRIPTS/"CJ_P1F_R2_CHECKPOINT.py").read_bytes())=="0cb753f384e30331807e769f0ab526f741bbc69139515bcda5d499e7fcc01539"
@contextlib.contextmanager
def retained(name):
    d=RUN/name
    d.mkdir(exist_ok=False)
    yield d
def journal_class(mod):
    Base=mod.Git
    class LoggedGit(Base):
        def call(self,repo,step,*args,raw=None):
            assert self.local_test and pathlib.Path(repo).resolve().is_relative_to(RUN)
            i=len(self.report["git_steps"])+1
            native=repo==getattr(self,"active_worktree",None)
            argv=[self.exe,"-C",str(repo),"-c","core.hooksPath="+str(self.hooks),*([] if native else ["-c","core.autocrlf=false"]),"-c","fetch.recurseSubmodules=false","-c","push.recurseSubmodules=no","-c","protocol.file.allow=always",*args]
            event={"argv":argv,"step":step,"started_utc":datetime.now(timezone.utc).isoformat(),"stdin_sha256":None if raw is None else h(raw)}
            with (self.log/f"{i:04d}.start.json").open("x") as f: json.dump(event,f)
            try:
                return super().call(repo,step,*args,raw=raw)
            finally:
                event["ended_utc"]=datetime.now(timezone.utc).isoformat()
                event["result"]=self.report["git_steps"][i-1] if len(self.report["git_steps"])>=i else None
                with (self.log/f"{i:04d}.result.json").open("x") as f: json.dump(event,f)
    mod.Git=LoggedGit

P=pathlib.Path; p=SCRIPTS/'CJ_P1F_R2_CHECKPOINT_R3_OWNER.py'; spec=importlib.util.spec_from_file_location('checkpoint',p); m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
root=SCRIPTS; assert len(m.PLAN['archives'])==2
with retained('INHERITED') as td:
 d=P(td);rep={'git_steps':[]};g=m.Git(shutil.which('git'),m.mkdir(d/'LOG'),m.mkdir(d/'HOOKS'),rep,local_test=True)
 data=[]
 for name,meta in m.PLAN['archives'].items():
  q=INPUTS[name];data.append(m.archive_members(q.read_bytes(),q,meta))
 candidate,builders,excluded,upload=m.prepare(*data); assert (len(candidate),len(builders),len(excluded),len(upload))==(38,3,78,32)
 print('PASS exact candidate/archive/allowlist 38/3/78/32')
 # Reject tamper and unsafe paths without running any candidate code.
 n=next(iter(data[0]));bad=dict(data[0]);bad[n]+=b'x'
 try:m.prepare(bad,data[1]);raise AssertionError('tamper accepted')
 except m.Blocked as e:assert str(e)=='CANDIDATE_PIN_MISMATCH'
 print('PASS tampered source rejected')
 for n in ['../x','C:/a','a/../b','a//b','a\\b','a.','/a']:
  try:m.safe_rel(n);raise AssertionError('unsafe accepted')
  except m.Blocked:pass
 print('PASS seven unsafe path variants')
 # Model remote is an independent bare local Git repository, no network.
 bare=m.mkdir(d/'REMOTE',unique=True);g.call(bare,'INIT_BARE','init','--bare','--initial-branch=main','--template='+str(g.hooks))
 seed=d/'SEED';m.init_repo(g,seed,str(bare));oid=g.call(seed,'SEED_BLOB','hash-object','-w','--stdin',raw=b'unchanged\n').decode().strip();g.call(seed,'SEED_INDEX','update-index','--add','--cacheinfo','100644,'+oid+',base.txt');tree=g.txt(seed,'SEED_TREE','write-tree');base=g.txt(seed,'SEED_COMMIT','-c','user.name=Test','-c','user.email=test@example.invalid','commit-tree',tree,'-m','base');g.call(seed,'SEED_PUSH','push','origin',base+':refs/heads/main')
 branch='checkpoint/test-exact';commit=m.publish(g,d/'PUBLISH',d/'RECOVERY',d/'RESTORED',str(bare),base,branch,upload,rep,check_gov=False);assert rep['remote_readback']=='PASS_SCOPED' and len(rep['restored_files'])==32 and all((d/'RESTORED'/m.safe_rel(n)).read_bytes()==b for n,b in upload.items());assert m.ref_head(g,d/'RECOVERY','refs/heads/main')==base
 print('PASS isolated git normal push/fresh fetch/raw recovery: 32/32 exact')
 try:m.publish(g,d/'PUBLISH2',d/'RECOVERY2',d/'RESTORED2',str(bare),base,branch,upload,rep,check_gov=False);raise AssertionError('existing branch accepted')
 except m.Blocked as e:assert str(e)=='CHECKPOINT_BRANCH_EXISTS'
 print('PASS existing branch blocked; main unchanged')
 # File write cannot overwrite existing content.
 a=d/'existing';m.put(a,b'old')
 try:m.put(a,b'new');raise AssertionError('overwrite')
 except FileExistsError:assert a.read_bytes()==b'old'
 print('PASS exclusive file writes')
 print(json.dumps({'checks':6,'recovered_files':32,'git_steps':len(rep['git_steps']),'actual_github':'NOT_EXECUTED','actual_windows':'NOT_EXECUTED'}))
# Independent CRLF repository, no mutation of owner worktree or network.
oldspec=importlib.util.spec_from_file_location('checkpoint_original',root/'CJ_P1F_R2_CHECKPOINT.py');old=importlib.util.module_from_spec(oldspec);oldspec.loader.exec_module(old); journal_class(old)
with retained('CRLF') as td:
 d=P(td);repo=m.mkdir(d/'ACTIVE',unique=True); hooks=m.mkdir(d/'HOOKS',unique=True); rep={'git_steps':[]}; origrep={'git_steps':[]}
 original=old.Git(shutil.which('git'),m.mkdir(d/'OLD_LOG'),hooks,origrep,local_test=True)
 fixed=m.Git(shutil.which('git'),m.mkdir(d/'NEW_LOG'),hooks,rep,local_test=True,active_worktree=repo)
 fixed.call(repo,'INIT','init','--initial-branch=main','--template='+str(hooks))
 fixed.call(repo,'CONFIG_CRLF','config','--local','core.autocrlf','true')
 paths=['TODOLIST.md','docs/BASELINE_REGISTRY.json','docs/LESSONS_LEARNED.md']
 for n in paths:m.put(repo/n,b'first\nsecond\n')
 fixed.call(repo,'ADD','add','--',*paths);fixed.call(repo,'COMMIT','-c','user.name=Test','-c','user.email=test@example.invalid','commit','-m','synthetic LF baseline')
 for n in paths:(repo/n).unlink()
 fixed.call(repo,'CHECKOUT_SYNTHETIC','checkout-index','-a','-f','-u')
 assert all((repo/n).read_bytes()==b'first\r\nsecond\r\n' for n in paths)
 assert all(fixed.call(repo,'RAW_BLOB','cat-file','blob','HEAD:'+n)==b'first\nsecond\n' for n in paths)
 debug=fixed.txt(repo,'INDEX_STAT','ls-files','--debug','--',*paths)
 assert [int(x) for x in re.findall(r'size: (\d+)',debug)]==[(repo/n).stat().st_size for n in paths]
 m.require_clean(fixed,repo,'NATIVE_BEFORE_FORCED','TRACKED_DIRTY')
 original_status=original.call(repo,'ORIGINAL_STATUS','status','--porcelain','-uno')
 assert sorted(original_status.decode().splitlines())==sorted(' M '+n for n in paths),original_status
 print('PASS CP03 original forced-autocrlf-false reproduces exact three false positives')
 # Actual pre/post guard function uses repository-native config, not a mocked status.
 m.require_clean(fixed,repo,'TRACKED_CLEAN','TRACKED_DIRTY');m.require_clean(fixed,repo,'LOCAL_CLEAN_AFTER','ACTIVE_WORKTREE_CHANGED')
 assert rep['git_steps'][-1]['git_config_scope']=='REPOSITORY_NATIVE'
 print('PASS CP04 native clean CRLF at both pre/post guard stages')
 p=repo/paths[0];p.write_bytes(b'first\r\nchanged\r\n')
 def blocked(step,code):
  try:m.require_clean(fixed,repo,step,code);raise AssertionError('real modification accepted')
  except m.Blocked as e:assert str(e)==code
 blocked('TRACKED_CLEAN','TRACKED_DIRTY');blocked('LOCAL_CLEAN_AFTER','ACTIVE_WORKTREE_CHANGED')
 print('PASS CP05 genuine unstaged content change blocked by both guards')
 fixed.call(repo,'STAGE_EDIT','add','--',paths[0]);blocked('TRACKED_CLEAN','TRACKED_DIRTY');blocked('LOCAL_CLEAN_AFTER','ACTIVE_WORKTREE_CHANGED')
 print('PASS CP06 genuine staged content change blocked by both guards')
 try:m.require_clean(fixed,d,'WRONG_SCOPE','TRACKED_DIRTY');raise AssertionError('wrong active repo accepted')
 except m.Blocked as e:assert str(e)=='ACTIVE_WORKTREE_SCOPE_REQUIRED'
 print('PASS active scope mismatch rejected')
 assert fixed.txt(repo,'VERIFY_USER_CONFIG','config','--local','--get','core.autocrlf')=='true'
 isolated=m.mkdir(d/'ISOLATED',unique=True);fixed.call(isolated,'INIT_ISOLATED','init','--template='+str(hooks));assert rep['git_steps'][-1]['git_config_scope']=='ISOLATED_RAW_BLOB'
 raw=b'first\r\nsecond\r\n';oid=fixed.call(isolated,'RAW_WRITE','hash-object','-w','--stdin',raw=raw).decode().strip();assert fixed.call(isolated,'RAW_READ','cat-file','blob',oid)==raw
 assert rep['git_steps'][-1]['git_config_scope']=='ISOLATED_RAW_BLOB'
 print('PASS CP01/CP02/CP07 user config unchanged; isolated raw CRLF blob exact')
 print(json.dumps({'crlf_check_groups':6,'original_git_calls':len(origrep['git_steps']),'revised_git_calls':len(rep['git_steps']),'actual_windows':'NOT_EXECUTED','actual_github':'NOT_EXECUTED'}))

with retained("FAILURE_EVIDENCE") as d:
 repo=m.mkdir(d/"ACTIVE",unique=True); hooks=m.mkdir(d/"HOOKS",unique=True); report={"git_steps":[]}
 g=m.Git(shutil.which("git"),m.mkdir(d/"LOG"),hooks,report,local_test=True,active_worktree=repo)
 g.call(repo,"INIT","init","--initial-branch=main","--template="+str(hooks))
 try:
    g.call(repo,"EXPECTED_INVALID_REF","rev-parse","--verify","refs/heads/nonexistent-r3-fixture")
    raise AssertionError("expected failure not raised")
 except m.Blocked as e:
    assert str(e)=="GIT_EXPECTED_INVALID_REF_BLOCKED"
 row=json.loads((g.log/"0002.result.json").read_text())
 assert row["result"]["exit"]!=0 and row["result"]["stdout_sha256"]==h((g.log/"0002.stdout").read_bytes()) and row["result"]["stderr_sha256"]==h((g.log/"0002.stderr").read_bytes())
 assert (g.log/"0002.start.json").is_file() and (repo/".git").is_dir()
 print("PASS supplementary retained failure fixture, exact Git argv, streams and nonzero exit")

# R3.6 additions. Use synthetic Git governance blobs, then restore production pins.
pre=json.loads((RUN/'PREFLIGHT.json').read_text());assert m.GOV==pre['governance'] and m.MAIN==pre['reviewed_main'] and m.PLAN['registry']=='1.76' and m.PLAN['registry_records']==541
actual_gov=dict(m.GOV)
with retained('GOVERNANCE_FIXTURES') as d:
    report={'git_steps':[]};g=m.Git(shutil.which('git'),m.mkdir(d/'LOG'),m.mkdir(d/'HOOKS'),report,local_test=True)
    bare=m.mkdir(d/'REMOTE',unique=True);g.call(bare,'INIT_BARE','init','--bare','--initial-branch=main','--template='+str(g.hooks))
    seed=d/'SEED';m.init_repo(g,seed,str(bare)); registry_path='docs/BASELINE_REGISTRY.json'
    def commit_fixture(version,count,approved,tag):
        files={n:('synthetic governance '+n+'\n').encode() for n in actual_gov}
        files[registry_path]=m.enc({'version':version,'records':{str(i):{'fixture':True} for i in range(count)},'docker_collector_v1_1':{'operational_baseline_approved':approved}})
        pins={}
        for n,b in sorted(files.items()):
            oid=g.call(seed,'GOV_FIXTURE_BLOB','hash-object','-w','--stdin',raw=b).decode().strip();pins[n]=oid
            g.call(seed,'GOV_FIXTURE_INDEX','update-index','--add','--cacheinfo','100644,'+oid+','+n)
        tree=g.txt(seed,'GOV_FIXTURE_TREE','write-tree')
        commit=g.txt(seed,'GOV_FIXTURE_COMMIT','-c','user.name=Test','-c','user.email=test@example.invalid','commit-tree',tree,'-m',tag)
        return commit,pins
    def blocked_expected(fn,code):
        try:fn();raise AssertionError('unexpected acceptance '+code)
        except m.Blocked as e:assert str(e)==code,(str(e),code)
    try:
        good,pins=commit_fixture('1.76',541,False,'synthetic valid')
        m.GOV=pins
        g.call(seed,'SEED_PUSH','push','origin',good+':refs/heads/main')
        # Actual publish path with check_gov=True; small payload, separate from original 32/32.
        payload={'test-only-source.txt':b'synthetic\r\n'}; m.publish(g,d/'PUBLISH',d/'RECOVERY',d/'RESTORED',str(bare),good,'checkpoint/test-governance',payload,report)
        assert report['governance_pins']==10 and (d/'RESTORED'/'test-only-source.txt').read_bytes()==payload['test-only-source.txt']
        print('PASS R3-G01 governance enabled, ten synthetic pins + exact registry gate + isolated push/restore')
        m.GOV=dict(pins);m.GOV['TODOLIST.md']='0'*40
        blocked_expected(lambda:m.verify_governance(g,seed,good,{}),'GOVERNANCE_PIN_MISMATCH')
        print('PASS R3-G02 wrong governance blob rejected')
        for name,version,count,approved in [('G03','1.75',541,False),('G04','1.76',540,False),('G05','1.76',541,True)]:
            bad,bpins=commit_fixture(version,count,approved,name);m.GOV=bpins
            blocked_expected(lambda:m.verify_governance(g,seed,bad,{}),'REGISTRY_GATE');print('PASS R3-'+name+' registry gate rejected')
    finally:m.GOV=actual_gov
assert m.GOV==pre['governance']
# Original owner report unavailable in cloud. Test exact original source and synthetic report/stream pins, never fake the owner report.
with retained('PRIOR_FAILURE_FIXTURES') as d:
    orig=(SCRIPTS/'CJ_P1F_R2_CHECKPOINT.py').read_bytes(); assert h(orig)=='0cb753f384e30331807e769f0ab526f741bbc69139515bcda5d499e7fcc01539'
    stdout=b' M TODOLIST.md\n M docs/BASELINE_REGISTRY.json\n M docs/LESSONS_LEARNED.md\n';stderr=b''
    def fixture(label,mut=None,stream=None,source=None,tool=None):
        base=m.mkdir(d/label,unique=True);prior=base/'Testing/Runs/CJ_L3_P1F_R2_CHECKPOINT_20261204_094752_9e1b8e0a9207';rd=m.mkdir(base/'RUN',unique=True)
        r={'error':'TRACKED_DIRTY','stage':'PRECHECK','git_steps':[{}]*6+[{'step':'TRACKED_CLEAN','exit':0,'stdout_sha256':h(stdout),'stderr_sha256':h(stderr)}]}
        if mut:mut(r)
        raw=m.enc(r);m.put(prior/'RESULTS.json',raw);m.put(prior/'SOURCE.py',orig if source is None else source);m.put(base/'Testing/Scripts/CJ_L3_P1F_R2_CHECKPOINT_TOOL/CJ_P1F_R2_CHECKPOINT.py',orig if tool is None else tool);m.put(prior/'PRIVATE_GIT/0007.stdout',stdout if stream is None else stream);m.put(prior/'PRIVATE_GIT/0007.stderr',stderr)
        return base,rd,raw
    def reject(label,code,**kw):
        b,rd,raw=fixture(label,**kw)
        blocked_expected(lambda:m.preserve_prior_failure(b,rd,{},h(raw)),code)
    b,rd,raw=fixture('valid');rep={};m.preserve_prior_failure(b,rd,rep,h(raw));assert rep['prior_failure_preservation']=='PASS_SCOPED' and (rd/'PRIOR_FAILURE/RESULTS.json').read_bytes()==raw and (rd/'PRIOR_FAILURE/SOURCE.py').read_bytes()==orig and (rd/'PRIOR_FAILURE/0007.stdout').read_bytes()==stdout and (rd/'PRIOR_FAILURE/0007.stderr').read_bytes()==stderr
    print('PASS R3-P01 synthetic prior failure exact source/report/stream recovery')
    b,rd,raw=fixture('bad-pin');blocked_expected(lambda:m.preserve_prior_failure(b,rd,{},'0'*64),'PRIOR_FAILURE_REPORT_HASH');print('PASS R3-P02 mismatched report hash rejected')
    reject('bad-scope','PRIOR_FAILURE_REPORT_SCOPE',mut=lambda r:r.update(stage='WRONG'));print('PASS R3-P03 wrong stage rejected')
    reject('bad-source','PRIOR_SOURCE_HASH',source=b'tamper');print('PASS R3-P04 changed source rejected')
    reject('bad-tool','PRIOR_TOOL_CHANGED',tool=b'tamper');print('PASS R3-P05 changed original tool rejected')
    reject('bad-step','PRIOR_FAILURE_STEP',mut=lambda r:r['git_steps'][6].update(exit=1));print('PASS R3-P06 wrong prior failure step rejected')
    reject('bad-stream','PRIOR_FAILURE_STREAM_HASH',stream=b'tamper');print('PASS R3-P07 changed failure stream rejected')

# Every actual Git log directory is enumerated; each known historical input/copy is separately exact-pinned.
# Scope is the full run before independent validator-negative fixtures are created.
def validate_journal_scope(root,log_dirs,historical_streams):
    assert len(set(log_dirs))==len(log_dirs) and all(p.is_dir() and p.is_relative_to(root) for p in log_dirs)
    actual_starts=set();actual_results=set();actual_stdout=set();actual_stderr=set();counts={};n=0
    for d in log_dirs:
        starts=set(d.glob('*.start.json'));assert starts
        expected={p.name.removesuffix('.start.json') for p in starts}
        assert all(re.fullmatch(r'\d{4}',x) for x in expected)
        results={d/(p+'.result.json') for p in expected};outs={d/(p+'.stdout') for p in expected};errs={d/(p+'.stderr') for p in expected}
        assert set(d.glob('*.result.json'))==results and set(d.glob('[0-9][0-9][0-9][0-9].stdout'))==outs and set(d.glob('[0-9][0-9][0-9][0-9].stderr'))==errs
        for p in sorted(starts):
            key=p.name.removesuffix('.start.json');q=d/(key+'.result.json');a=json.loads(p.read_text());b=json.loads(q.read_text());row=b['result']
            assert a['argv']==b['argv'] and a['step']==row['step'] and row['stdout_sha256']==h((d/(key+'.stdout')).read_bytes()) and row['stderr_sha256']==h((d/(key+'.stderr')).read_bytes())
            n+=1;counts[str(row['exit'])]=counts.get(str(row['exit']),0)+1
        actual_starts|=starts;actual_results|=results;actual_stdout|=outs;actual_stderr|=errs
    assert len(actual_starts)==len(actual_results)==len(actual_stdout)==len(actual_stderr)==n
    assert all(p.is_relative_to(root) and p.is_file() and p.read_bytes()==b for p,b in historical_streams.items())
    histout={p for p in historical_streams if p.suffix=='.stdout'};histerr={p for p in historical_streams if p.suffix=='.stderr'}
    assert histout.isdisjoint(actual_stdout) and histerr.isdisjoint(actual_stderr)
    assert set(root.rglob('*.start.json'))==actual_starts and set(root.rglob('*.result.json'))==actual_results
    assert set(root.rglob('[0-9][0-9][0-9][0-9].stdout'))==actual_stdout|histout and set(root.rglob('[0-9][0-9][0-9][0-9].stderr'))==actual_stderr|histerr
    return n,counts
log_dirs=[RUN/'INHERITED/LOG',RUN/'CRLF/OLD_LOG',RUN/'CRLF/NEW_LOG',RUN/'FAILURE_EVIDENCE/LOG',RUN/'GOVERNANCE_FIXTURES/LOG']
historical={}
for label in ('valid','bad-pin','bad-scope','bad-source','bad-tool','bad-step','bad-stream'):
    p=RUN/'PRIOR_FAILURE_FIXTURES'/label/'Testing/Runs/CJ_L3_P1F_R2_CHECKPOINT_20261204_094752_9e1b8e0a9207/PRIVATE_GIT'
    historical[p/'0007.stdout']=b'tamper' if label=='bad-stream' else stdout
    historical[p/'0007.stderr']=stderr
p=RUN/'PRIOR_FAILURE_FIXTURES/valid/RUN/PRIOR_FAILURE';historical[p/'0007.stdout']=stdout;historical[p/'0007.stderr']=stderr
assert len(historical)==16
count,exits=validate_journal_scope(RUN,log_dirs,historical);assert count==468 and exits=={'0':467,'128':1}
print('PASS R3-J01 all 468 actual journals exact; eight historical stream pairs independently classified and exact; no unclassified entries')
# Independently verify validator fail-closed; each fixture is separate and retained, no edits to actual journals.
with retained('JOURNAL_VALIDATOR_NEGATIVES') as d:
    src=log_dirs[0];first=sorted(src.glob('*.start.json'))[0];key=first.name.removesuffix('.start.json')
    def validator_fixture(label,mutation):
        root=m.mkdir(d/label,unique=True);log=m.mkdir(root/'LOG',unique=True);hist=m.mkdir(root/'HISTORY',unique=True);hp=hist/'0007.stdout';m.put(hp,b'historical input');m.put(hist/'0007.stderr',b'')
        for suffix in ('.start.json','.result.json','.stdout','.stderr'):m.put(log/(key+suffix),(src/(key+suffix)).read_bytes())
        expected={hp:b'historical input',hist/'0007.stderr':b''}
        assert validate_journal_scope(root,[log],expected)[0]==1
        mutation(root,log,hist)
        try:validate_journal_scope(root,[log],expected)
        except (AssertionError,FileNotFoundError):return
        raise AssertionError('validator accepted '+label)
    validator_fixture('missing-log',lambda root,log,hist:(log/(key+'.stderr')).rename(log/'missing.stderr'));print('PASS R3-J02 missing current stream rejected')
    validator_fixture('extra-log',lambda root,log,hist:m.put(log/'9999.stdout',b'extra'));print('PASS R3-J03 orphan current stream rejected')
    validator_fixture('tampered-log',lambda root,log,hist:(log/(key+'.stdout')).write_bytes(b'tampered'));print('PASS R3-J04 tampered current stream rejected')
    validator_fixture('unexpected-history',lambda root,log,hist:m.put(hist/'9999.stderr',b'extra'));print('PASS R3-J05 unclassified historical stream rejected')
    validator_fixture('tampered-history',lambda root,log,hist:(hist/'0007.stdout').write_bytes(b'tampered'));print('PASS R3-J06 tampered historical stream rejected')
print(json.dumps({'original_groups':12,'supplementary_failure_retention':1,'governance_groups':5,'prior_failure_groups':7,'journal_validator_groups':6,'total_groups':31,'journal_verified':count,'git_exit_counts':exits,'historical_stream_pairs':8,'actual_owner_report':'NOT_EXECUTED','actual_GitHub':'NOT_EXECUTED','actual_Windows':'NOT_EXECUTED'}))
