"""U13 controlled archival. No historical scripts are executed.
Requires Python 3.11+, Git and existing authorized private-repo access.
Use --self-test for offline helper tests. Run from original CoupleJudge root.
"""
import argparse, ast, hashlib, json, os, re, subprocess, sys, tempfile, threading, time, zipfile
from pathlib import Path, PurePosixPath
from datetime import datetime
from uuid import uuid4

SRC='2629a28217bb3ff14bc64809ac3908a7afe1f718'
SRC_TREE='ad2f9fe61d89509f634a4db9a0be6246c216bf34'
BASE='1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77'
CHECKPOINT='e8683e824d352e35c72aa5e4f2deb51b4ace0509'
DST='30f5940b1de4f8a2103dc8bbc4610c654b149d68'
URL='https://github.com/ccczzzh/Reusable-tools-and-code-files.git'
ZIP_SHA='3e7ddf5978796d0d4867cbdae1e0e20662f9d840f8eabacfeff2dcc4b1a78f02'
ZIP_REL='Development/Review/B4_UNIFIED_U13C_20261127_161612_3e1ecd35/B4_U13C_SOURCE_REVIEW.zip'
SLUG='B4_UNIFIED_20261127'
SNAP='sources/CoupleJudge/'+SLUG
NEW={
'backend/app/models/__init__.py':('ef03df585d64f8883bc4c07c36c221fbc6623c23','database'),
'backend/app/models/couple.py':('edc5fbdb151f9f9d828376f51ab34abb155fe123','database'),
'backend/app/models/couple_lifecycle_event.py':('afd26f16a0c61874bee3fd32c6e014366174b306','database'),
'backend/app/models/couple_operation_idempotency.py':('f0800af2d0478aa7fdc50c981327a038cd143898','database'),
'backend/app/models/couple_unlink_request.py':('829221898d3d93d3d4a06b3a2b22a70d842e263f','database'),
'backend/app/models/current_couple_membership.py':('55435a95f5cee182ed7e9dbdbb1952985858997e','database'),
'backend/migrations/env.py':('fc741c7ef0853608597d567169eaf16b9f45c243','database'),
'backend/migrations/g01_sqlite_implementation.py':('1838899a2482a4ce423f167e2c7298b8bcf37a00','database'),
'backend/migrations/versions/0009_g01_unlink_lifecycle.py':('91d6b033e735cb2695025321aa24f578fb378347','database'),
'frontend/config/index.ts':('f69a445b28ae550c0bc4f1e90ee0caf1f8be8171','client'),
'frontend/scripts/build-weapp-isolated.cjs':('7eccd77062925495bd498af52bc637efb94c949f','environment'),
'frontend/src/pages/decision-recommendation/index.tsx':('628e8f729c07f614c3dab01b0ed8dd78052eae48','client'),
'frontend/tests/test_build_environment.cjs':('455dcf0a8076e201b7eebe1e9db3b6fbf4ff9b51','testing'),
'frontend/tests/test_saved_random_display.cjs':('f6dfdfe1d522ad87f7b240756c85168b51180ef4','testing'),
'frontend/tsconfig.json':('725396f427ff303679913cf4ea06d9457f4cccac','client'),
}
EOL={p:('categories/'+cat+'/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/'+p) for p,cat in [
('backend/app/database.py','database'),('backend/app/schemas/couple_unlink.py','security'),('backend/app/services/couple_access.py','security'),('backend/app/services/couple_linking.py','security'),('backend/app/services/couple_unlink.py','security'),('backend/app/services/g01_mysql_f02_stage_v1.py','security'),('backend/app/services/g01_mysql_read_scope_v1.py','security'),('backend/app/services/g01_mysql_unlink_scope_stage_v1.py','security')]}
PATTERNS={
'private_key':rb'-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----',
'github_token':rb'(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})',
'wechat_secret':rb'(?i)(?:wechat_app_secret|appsecret)\s*[:=]\s*[\'"]?[a-f0-9]{32}(?![a-f0-9])',
'credential_url':rb'(?i)(?:mysql(?:\+pymysql)?|postgresql(?:\+psycopg2)?)://[^/\s:\'"{}<>]+:[^@\s\'"{}<>]+@',
'private_host':rb'[A-Za-z0-9.-]+\.ts\.net',
'local_user':rb'(?i)[a-z]:[\\/]+users[\\/]+[^\\/\s]+',
'appid':rb'\bwx[a-fA-F0-9]{16}\b',
'aws_key':rb'AKIA[0-9A-Z]{16}',
'jwt':rb'eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}'
}

def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def blobid(b): return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def norm(b): return b.replace(b'\r\n',b'\n')
def jsonbytes(obj): return (json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode('utf-8')
def zpaths(b): return {s.decode('utf-8') for s in b.split(b'\0') if s}
def safe_path(rel):
    p=PurePosixPath(rel)
    need(bool(rel) and not p.is_absolute() and p.as_posix()==rel and '\\' not in rel and ':' not in rel and '..' not in p.parts and '.git' not in p.parts,'Unsafe relative path')
    return rel

def classify_git_failure(stderr):
    # Only fixed labels leave the process; never export raw stderr or credentials.
    msg=stderr.decode('utf-8',errors='replace').casefold()
    checks=[
        ('WINDOWS_PATH_LENGTH', ('filename too long','file name too long','path too long','maximum path length')),
        ('LOCAL_DESTINATION_CONFLICT', ('already exists and is not an empty directory','destination path already exists')),
        ('REPOSITORY_NOT_FOUND_OR_ACCESS_DENIED', ('repository not found','not found','permission denied (publickey)')),
        ('AUTHENTICATION_REQUIRED', ('authentication failed','could not read username','could not read password','terminal prompts disabled','invalid username or token','invalid credentials','access denied','http 401','http 403','returned error: 401','returned error: 403','authorization failed','credential manager')),
        ('TLS_CERTIFICATE_ERROR', ('certificate problem','certificate verify failed','ssl certificate','schannel:')),
        ('NETWORK_OR_PROXY_ERROR', ('could not resolve host','could not resolve proxy','failed to connect','connection timed out','connection reset','proxy connect','network is unreachable','early eof','rpc failed','http/2 stream','unexpected disconnect')),
        ('LOCAL_FILESYSTEM_ERROR', ('unable to create file','unable to checkout','could not create work tree','permission denied','no space left','disk full','invalid path')),
    ]
    for label,patterns in checks:
        if any(x in msg for x in patterns):return label
    return 'UNCLASSIFIED_GIT_ERROR'

def git(cwd,*args,timeout=120):
    env=os.environ.copy(); env['GIT_TERMINAL_PROMPT']='0';env['GIT_OPTIONAL_LOCKS']='0'
    try:
        p=subprocess.run(['git','-c','color.ui=false',*args],cwd=cwd,env=env,capture_output=True,timeout=timeout)
    except subprocess.TimeoutExpired:
        raise RuntimeError('Git '+args[0]+' failed: TIMEOUT (no raw output exported)') from None
    need(p.returncode==0,'Git '+args[0]+' failed, exit='+str(p.returncode)+'; category='+classify_git_failure(p.stderr)+' (no raw stderr exported)')
    return p.stdout

def text(cwd,*args,**kw): return git(cwd,*args,**kw).decode('utf-8').strip()
def tree(cwd,ref):
    rows={}
    for entry in git(cwd,'ls-tree','-r','-z',ref).split(b'\0'):
        if entry:
            header,path=entry.split(b'\t',1);mode,kind,oid=header.decode().split();rows[path.decode('utf-8')]=(mode,kind,oid)
    return rows

def read_blob(cwd,ref,path): return git(cwd,'cat-file','blob',ref+':'+safe_path(path))
def scan(b): return [name for name,pat in PATTERNS.items() if re.search(pat,b)]
def choose_match(paths):
    return sorted(paths,key=lambda p:(not p.startswith('categories/'),'/archive/' in p,p))[0]
def category_path(cat): return 'categories/'+cat+'/candidate/CoupleJudge/'+SLUG

def get_zip(path):
    raw=path.read_bytes();need(sha(raw)==ZIP_SHA,'Uploaded/reviewed ZIP SHA mismatch')
    with zipfile.ZipFile(path) as z:
        names=z.namelist();need(len(names)==17 and len(set(names))==17 and z.testzip() is None,'ZIP structure mismatch')
        m=json.loads(z.read('REVIEW_MANIFEST.json'));need(m['source_commit']==SRC and len(m['included'])==16,'ZIP manifest mismatch')
        out=[];expected={'REVIEW_MANIFEST.json'}
        for row in m['included']:
            n=row['name'];need(Path(n).name==n and n.endswith('.py') and safe_path(n)==n,'Unsafe script name')
            member='scripts/'+n;expected.add(member);b=z.read(member)
            need(sha(b)==row['sha256'],'Runner source hash mismatch: '+n)
            compile(b,n,'exec');need(not scan(b),'Runner requires additional sensitivity review: '+n)
            out.append((row,b))
        need(set(names)==expected,'Unexpected archive member')
        return out

def write_checked(root,rel,b,existing=None):
    p=root/safe_path(rel);need(p.resolve().is_relative_to(root.resolve()) and not p.is_symlink(),'Unsafe output path')
    if existing is None: need(not p.exists(),'Unexpected existing target: '+rel)
    else: need(p.is_file() and norm(p.read_bytes())==norm(existing),'Inherited document drift: '+rel)
    p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);need(p.read_bytes()==b,'Write mismatch: '+rel)

def self_test():
    assert classify_git_failure(b'fatal: could not read Username: terminal prompts disabled')=='AUTHENTICATION_REQUIRED'
    assert classify_git_failure(b'ERROR: Repository not found.')=='REPOSITORY_NOT_FOUND_OR_ACCESS_DENIED'
    assert classify_git_failure(b'error: unable to create file x: Filename too long')=='WINDOWS_PATH_LENGTH'
    assert classify_git_failure(b'fatal: unable to access: Could not resolve host')=='NETWORK_OR_PROXY_ERROR'
    assert classify_git_failure(b'fatal: SSL certificate problem')=='TLS_CERTIFICATE_ERROR'
    assert classify_git_failure(b'opaque failure')=='UNCLASSIFIED_GIT_ERROR'
    assert blobid(b'')=='e69de29bb2d1d6434b8b29ae775ad8c2e48c5391'
    assert norm(b'a\r\nb\n')==b'a\nb\n'
    assert choose_match(['sources/a','categories/a/archive/b','categories/a/b'])=='categories/a/b'
    for p in ('../bad','/bad','a\\b','a/.git/x','C:/bad'):
        try: safe_path(p)
        except RuntimeError: pass
        else: raise AssertionError('Unsafe path accepted')
    assert scan(b'no secret')==[] and 'github_token' in scan(b'ghp_'+b'a'*32)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);git(root,'init','-q');git(root,'config','core.autocrlf','false')
        write_checked(root,'a/b.txt',b'first\r\n');git(root,'add','--','a/b.txt')
        assert read_blob(root,'','a/b.txt')==b'first\r\n'
        t=text(root,'write-tree');assert tree(root,t)['a/b.txt'][2]==blobid(b'first\r\n')
        try: write_checked(root,'a/b.txt',b'replacement')
        except RuntimeError: pass
        else: raise AssertionError('Overwrite accepted')
    print('SELF_TEST: PASS (offline path, hash, EOL, secret fixture, exact Git blob and no-overwrite checks)')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--self-test',action='store_true');parser.add_argument('--root',type=Path,default=Path.cwd());args=parser.parse_args()
    if args.self_test: self_test();return 0
    root=args.root.resolve();stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]
    need((root/'Development/Patches').is_dir() and (root/'Testing/Runs').is_dir(),'Invalid project root')
    run=root/'Testing/Runs'/('B4_UNIFIED_U13_FINAL_R2_'+stamp);run.mkdir(exist_ok=False)
    stage=root/'Development/Stage'/('B4_UNIFIED_U13_FINAL_R2_'+stamp);clone=stage/'reusable'
    start=time.monotonic();stop=threading.Event();waiting=threading.Event();state=[0,'Starting'];result={'STATUS':'FAIL','BUSINESS_REPO_MODIFIED':'NO','HISTORICAL_SCRIPTS_EXECUTED':'NO','PRODUCTION_DEPLOYMENT':'NO','RELEASE_GATE':'V1_NO_GO','PUSH_ATTEMPTED':False};rc=1
    def progress(p,msg):
        state[:]=[p,msg];n=int(p*30/100);print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {msg} | {time.monotonic()-start:.1f}s",flush=True)
    def beat():
        while not stop.wait(5):
            if not waiting.is_set():progress(*state)
    threading.Thread(target=beat,daemon=True).start()
    try:
        progress(5,'Checking exact source and archive inputs')
        need(not any(os.environ.get(k) for k in ('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_COMMON_DIR','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_NAMESPACE')),'Ambient Git override')
        need(Path(text(root,'rev-parse','--show-toplevel')).resolve()==root,'Wrong project repository')
        need(text(root,'rev-parse','HEAD')==CHECKPOINT,'Original checkpoint changed')
        need(text(root,'rev-parse',SRC+'^{tree}')==SRC_TREE and text(root,'rev-list','--parents','-n','1',SRC)==SRC+' '+BASE,'Candidate commit identity mismatch')
        runners=get_zip(root/ZIP_REL)
        source_paths=sorted(p for p in zpaths(git(root,'diff','--no-renames','--name-only','-z',BASE,SRC)) if p.startswith(('backend/','frontend/','deployment/')))
        need(len(source_paths)==73 and set(NEW)|set(EOL)<=set(source_paths),'Candidate technical inventory mismatch')
        progress(10,'Checking private repository read access')
        remote=text(root,'ls-remote','--refs',URL,'refs/heads/main',timeout=90).split()
        need(remote==[DST,'refs/heads/main'],'Reusable repository head changed or main is unavailable')
        result['PRIVATE_REPOSITORY_READ_ACCESS']='PASS'
        progress(15,'Cloning reviewed reusable repository into isolated stage')
        stage.mkdir(parents=True,exist_ok=False)
        git(stage,'clone','--no-tags','--single-branch','--branch','main','--config','core.autocrlf=false','--config','core.longpaths=true',URL,str(clone),timeout=240)
        result['CLONE_GATE']='PASS'
        need(text(clone,'rev-parse','HEAD')==DST and text(clone,'branch','--show-current')=='main','Reusable repository base changed; review required')
        need(text(clone,'remote','get-url','origin').lower()==URL.lower() and text(clone,'remote','get-url','--push','origin').lower()==URL.lower(),'Unexpected reusable remote')
        need(not text(clone,'status','--porcelain=v1','--untracked-files=all'),'Clone is not clean')
        oldtree=tree(clone,DST);byid={}
        for p,(mode,kind,oid) in oldtree.items():
            if kind=='blob':byid.setdefault(oid,[]).append(p)
        files={};updates={};refs=[];cat_rows={};counts={'exact':0,'eol_only':0,'new_or_updated':0}
        def plan(rel,b):
            safe_path(rel);need(rel not in files and rel not in updates and rel not in oldtree,'Unexpected target collision: '+rel);files[rel]=b
        def addcat(cat,title,path):cat_rows.setdefault(cat,[]).append((title,path))
        progress(25,'Comparing all 73 committed technical files')
        for i,p in enumerate(source_paths,1):
            b=read_blob(root,SRC,p);oid=blobid(b)
            row={'source_path':p,'source_blob':oid,'source_sha256':sha(b)}
            if p in NEW:
                expect,cat=NEW[p];need(oid==expect and oid not in byid,'New asset identity changed: '+p);need(not scan(b),'Source sensitivity review required: '+p)
                snap=SNAP+'/technical/'+p;target=category_path(cat)+'/technical/'+p
                plan(snap,b);plan(target,b);addcat(cat,p,target)
                row.update(disposition='NEW_CANDIDATE',snapshot=snap,reference=target);counts['new_or_updated']+=1
            elif p in EOL:
                prior=EOL[p];old=read_blob(clone,DST,prior);need(oid not in byid and b!=old and norm(b)==norm(old),'EOL comparison changed: '+p)
                row.update(disposition='EOL_ONLY_REUSE',reference=prior,reference_blob=blobid(old));counts['eol_only']+=1
            else:
                need(oid in byid,'Expected exact asset not found: '+p);prior=choose_match(byid[oid]);row.update(disposition='EXACT_REUSE',reference=prior,reference_blob=oid);counts['exact']+=1
            refs.append(row)
            if i%10==0 or i==73:progress(25+int(25*i/73),f'Technical files {i}/73')
        need(counts=={'exact':50,'eol_only':8,'new_or_updated':15},'Unexpected source comparison totals')
        result['TECHNICAL_COMPARISON']=counts
        progress(55,'Preparing reviewed historical runner references')
        runner_rows=[]
        for row,b in runners:
            cat='environment' if 'u7b_r3_probe' in row['name'] else row['category'];target=category_path(cat)+'/historical-runners/'+row['name']+'.txt'
            need(blobid(b) not in byid,'Runner identical to existing repository blob; review mapping')
            plan(target,b);addcat(cat,row['name']+' (historical text; do not execute)',target)
            runner_rows.append({**row,'archive_path':target,'git_blob':blobid(b),'status':'HISTORICAL_PROJECT_SPECIFIC_CANDIDATE_NOT_EXECUTABLE_TOOL'})
        plan(SNAP+'/IMPORT_MANIFEST.json',jsonbytes({'source_commit':SRC,'source_tree':SRC_TREE,'reusable_base':DST,'technical':refs,'historical_runners':runner_rows,'duplicate_policy':'58 referenced, not recopied; prior baselines retained for historical reproduction; no replacement/deletion inferred','release_gate':'V1_NO_GO'}))
        standard='standards/TEST_RUNNER_STANDARD.md';review=category_path('project-management')+'/REVIEW.md'
        plan(standard,STANDARD.replace('生效版本候选：','生效：').replace('正式归档前为待批准文本。','正式归档后为当前版本。').encode('utf-8'))
        plan(review,REVIEW.replace('GitHub 归档待批准/执行','GitHub 收录（以该提交为准）').encode('utf-8'))
        addcat('project-management','U13 review and acceptance boundaries',review)
        def update(rel,section):
            old=read_blob(clone,DST,rel);need(SLUG.encode() not in old,'Existing U13 index entry: '+rel);updates[rel]=(old,old.rstrip()+b'\n\n'+section.encode('utf-8')+b'\n')
        def rel_link(frm,to):return os.path.relpath(to,os.path.dirname(frm) or '.').replace('\\','/')
        for cat,rows in sorted(cat_rows.items()):
            readme=category_path(cat)+'/README.md';category_readme='categories/'+cat+'/README.md'
            body='# '+SLUG+' — project-specific candidate\n\nSource: CoupleJudge @ `'+SRC+'`. No standalone tool acceptance. Older baselines retained for historical reproduction; migration guards and environment-specific configuration are not universal replacements. Historical `.py.txt` contains original code for inspection only, not a runnable tool; may have side effects if manually executed. Do not upload raw logs or private test configs.\n\n'
            body+='\n'.join('- ['+title+']('+rel_link(readme,p)+')' for title,p in rows)+'\n'
            plan(readme,body.encode('utf-8'))
            update(category_readme,'## '+SLUG+'\n\n- [Candidate assets and historical reference runners]('+rel_link(category_readme,readme)+') — no production or independent-tool approval.')
        section='## '+SLUG+' — reviewed candidate and provenance\n\n- [Import manifest]('+SNAP+'/IMPORT_MANIFEST.json): 73 technical assets (50 identical, 8 EOL-only, 15 new/updated); 16 original historical runner texts.\n- [Review and acceptance boundaries]('+review+')\n- [RDC-STD-003 test runner standard]('+standard+')\n- Source: `'+SRC+'`; previous B4 baselines retained for historical reproduction. No active duplicate for the 58 reused assets. No independent tool or release approval.\n\n'
        section+='\n'.join('- ['+cat+']('+category_path(cat)+'/README.md)' for cat in sorted(cat_rows))
        update('README.md',section);update('INDEX.md',section)
        update('CONTRIBUTING.md','## '+SLUG+' — test-runner standard\n\nSee [RDC-STD-003]('+standard+') for test self-check, state transitions, recovery, evidence and Git gates; use alongside RDC-STD-001/002.')
        result['PROPOSED_NEW_FILES']=len(files);result['PROPOSED_UPDATED_INDEX_FILES']=len(updates);result['PROPOSED_REMOVED_FILES']=0;result['HISTORICAL_RUNNERS']=len(runner_rows)
        progress(65,'Writing isolated archival proposal')
        for p,b in sorted(files.items()):write_checked(clone,p,b)
        for p,(old,b) in sorted(updates.items()):write_checked(clone,p,b,old)
        expected={**files,**{p:b for p,(old,b) in updates.items()}}
        git(clone,'add','--',*sorted(expected))
        need(zpaths(git(clone,'diff','--cached','--no-renames','--name-only','-z'))==set(expected),'Unexpected staged paths')
        need(not git(clone,'diff','--name-only','-z') and not git(clone,'ls-files','--others','--exclude-standard','-z'),'Unexpected unstaged files')
        for p,b in expected.items():need(read_blob(clone,'',p)==b,'Index byte mismatch: '+p)
        approved_tree=text(clone,'write-tree');newtree=tree(clone,approved_tree)
        need(set(newtree)==set(oldtree)|set(files) and all(newtree[p]==v for p,v in oldtree.items() if p not in updates),'Unplanned existing asset change')
        result['APPROVED_TREE']=approved_tree;result['STAGED_FILES']=len(expected);result['ARCHIVE_CLONE']=str(clone)
        (run/'PROPOSED_PATHS.json').write_bytes(jsonbytes({'new':sorted(files),'updated':sorted(updates),'tree':approved_tree,'source':SRC,'base':DST}))
        progress(75,'Awaiting explicit reusable-repository archival authorization')
        print(f'Proposed: {len(files)} new + {len(updates)} updated index files; 0 deletes. 15 new/updated technical assets (source and category copies), 16 historical .py.txt files, provenance and standard. Destination: {URL} main. Business main unchanged.',flush=True)
        waiting.set();answer=input('Type ARCHIVE to commit and push this exact tree, or STOP: ').strip();waiting.clear()
        need(answer=='ARCHIVE','User did not authorize archival; staged proposal retained')
        need(text(clone,'write-tree')==approved_tree and text(clone,'rev-parse','HEAD')==DST,'Approved index or head changed')
        need(text(clone,'ls-remote','--refs','origin','refs/heads/main',timeout=120).split()==[DST,'refs/heads/main'],'Reusable remote changed')
        progress(80,'Committing reviewed archive')
        git(clone,'commit','-m','docs: archive validated B4 candidates and test runner standard',timeout=120)
        commit=text(clone,'rev-parse','HEAD');result['LOCAL_COMMIT']=commit
        need(text(clone,'rev-parse','HEAD^{tree}')==approved_tree and text(clone,'rev-list','--parents','-n','1','HEAD')==commit+' '+DST and not text(clone,'status','--porcelain=v1','--untracked-files=all'),'Committed archive differs from approved tree')
        need(text(clone,'ls-remote','--refs','origin','refs/heads/main').split()==[DST,'refs/heads/main'],'Reusable remote changed before push')
        progress(90,'Pushing exact archival commit to reusable main')
        result['PUSH_ATTEMPTED']=True
        git(clone,'push','--porcelain','--no-follow-tags','--recurse-submodules=no','origin',commit+':refs/heads/main',timeout=180)
        remote=text(clone,'ls-remote','--refs','origin','refs/heads/main').split();need(remote==[commit,'refs/heads/main'],'Remote archival commit mismatch')
        need(text(root,'rev-parse','HEAD')==CHECKPOINT and text(root,'rev-parse',SRC+'^{tree}')==SRC_TREE,'Business repository source changed')
        result.update(STATUS='PASS',REMOTE_COMMIT=commit,REMOTE_VERIFIED=True,U13_ARCHIVE_GATE='PASS',B4_SCOPE_PROGRESS='100%',INDEPENDENT_TOOL_ACCEPTANCE='NOT_EXECUTED');rc=0
    except Exception as e:
        result['ERROR_TYPE']=type(e).__name__;result['ERROR']=str(e) if isinstance(e,RuntimeError) else 'Unexpected failure; preserve stage and review';result['RECOVERY']='Do not reset or rerun blindly; preserve local clone and evidence.'
    finally:
        stop.set();result['ELAPSED_SECONDS']=round(time.monotonic()-start,2);result['EVIDENCE_PATH']=str(run);result['EXIT_CODE']=rc;result['ARCHIVE_CLONE']=str(clone)
        report='\n'.join(['===== B4 U13 FINAL R2 REPORT =====']+[k+': '+json.dumps(v,ensure_ascii=True) for k,v in result.items()]+['===== END FINAL REPORT ====='])
        (run/'RESULTS.json').write_bytes(jsonbytes(result));(run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8');progress(100,'Archival workflow finished');print('\n'+report)
    return rc

STANDARD = '# RDC-STD-003 v1.0 — 测试执行器设计、验证与断点恢复标准\nTest Runner Design, Validation and Recovery Standard\n\n生效版本候选：2026-11-27（Europe/London）。适用于软件、游戏、App、自动化工具、测试、迁移、部署及 Git 整合。与 RDC-STD-001、RDC-STD-002 配套，不替代项目发布门禁。正式归档前为待批准文本。\n\n## 1. 自检和隔离\n1. 执行器必须先验证自身；外层和嵌套 Python/JS/SQL/PowerShell 等分别进行语法或适用的静态检查。语法通过不代表功能通过。\n2. 对核心断言使用正例、反例和边界 fixture；至少覆盖正常状态、预期失败、恢复状态及合法状态迁移。区分实测、自测、mock 与人工报告。\n3. 默认采用合成数据和隔离环境，验证资源所有权、路径、身份、源版本、运行环境和依赖。禁止未经批准访问生产库、真实用户数据或执行生产部署。\n4. 所有外部命令具有超时、退出码检查和可控副作用；不自动重置、删除、强推或覆盖未知资源。写入、推送、迁移、清理需要明确授权和精确目标检查；只清理可证明由本次运行创建的资源。临时容器不等于 OS 沙箱。\n\n## 2. 断言与证据\n5. 断言应对应明确的业务字段、状态和权威数据源，不以通用关键词或模糊 UI 字样替代。以 BTWN 为例，条件提醒在 recommendation 字段，不在通用 recommendation_reason 中。\n6. 分离组合断言并报告失败字段、预期/实际类型、数量和安全差异；不要输出凭据、原始身份或私密数据。\n7. 人工步骤必须明确设备、操作、完成标准和禁止动作；DONE 只表示该步实际完成。记录人工报告与自动证据，不能自动将操作提前/滞后归类为产品缺陷。\n8. 检查合法状态迁移（例如双方确认后新增记录）而非一律要求快照不变；不静默放宽关键业务判据。中断后的新基线需要明确说明并核验。\n9. 内容校验需明确范围、序列化、换行、哈希算法与盐值；不同盐值的摘要不能直接比较。精确字节与允许的 EOL 等价单独记录，不能把规范化等同于逐字节相同。\n\n## 3. 运行及恢复\n10. 唯一运行 ID（时间戳 + 随机后缀）；脚本、日志、报告、manifest 和依赖引用存入项目规定目录。原始脚本和失败证据不覆盖、不删除。按 RDC-STD-002 归档。\n11. 显示真实进度（阶段/计数/已耗时间）；长任务约每5秒输出心跳。ETA 仅在有测量依据时提供。等待人工输入时区分等待状态；不伪造进度。\n12. 最终验收集中在 FINAL REPORT，记录每项状态、失败原因、运行时间、证据路径、退出码、环境/版本与副作用。过程提示不替代最终报告。明确 PASS / FAIL / REVIEW_REQUIRED / NOT_EXECUTED / N/A。\n13. 支持从已验证的阶段恢复，检查前置证据和当前状态；已完成且未发生相关变更的测试不重复执行。若 Git commit 已成功，恢复推送应复用已批准的精确提交，不重复提交。\n14. 记录真实执行边界：业务验收、工具验收、静态审查、Git 完整性及正式发布许可分别判断。后续 PASS 不覆盖历史 FAIL；没有证据时不能声明通过。\n\n## 4. Git 与资产收录\n15. 提交前验证精确仓库、目标分支、HEAD、index/tree、允许的路径和敏感信息；避免 git add .、无授权 merge/reset/clean/force push。提交后比较 tree、parent 与路径；推送后核对远程提交。通过启发式秘密扫描不等于脱敏完成。\n16. 相同用途和兼容范围内确认替代关系后才无损归档旧版；旧报告、迁移序列、仍被依赖的基线和适配器应保留。历史项目绑定执行器需标明输入依赖和副作用；含写入能力的历史参考不能作为通用可运行工具。将 .py 保存为 .py.txt 仅防误运行，并非安全边界。未经独立功能测试及参数化，不晋升 tools。\n\n## 5. 变更记录\n| 版本 | 日期 | 说明 |\n|---|---|---|\n| 1.0 | 2026-11-27 | 根据 B4 U11I-R1–R11、U12D、U12F 的实际证据，建立自检、证据分层、状态迁移、失败定位和恢复规范。 |\n'
REVIEW = '# B4 U13C 源码及复用资产审查（2026-11-27）\n\n状态：STATIC_REVIEW_COMPLETE；独立功能测试未运行；GitHub 归档待批准/执行。V1_NO_GO。\n\n## 来源与完整性\n- 上传包 SHA256：`3e7ddf5978796d0d4867cbdae1e0e20662f9d840f8eabacfeff2dcc4b1a78f02`；17 个成员（16 个 Python 源码和 1 个 manifest）；CRC 和16个源码 SHA256 均通过；外层 Python 编译检查 16/16 通过。未执行历史脚本。\n- CoupleJudge 候选提交：`2629a28217bb3ff14bc64809ac3908a7afe1f718`，Tree `ad2f9fe61d89509f634a4db9a0be6246c216bf34`。复用私有仓库审核基线：`30f5940b1de4f8a2103dc8bbc4610c654b149d68`。\n- 73个技术文件：50个 Git blob 相同，8个与历史候选仅 CRLF/LF 差异，4个实质更新，11个新增。15个新/变化文件均读取并做启发式隐私/凭证检查。58个不重复创建活动副本。\n- 源码中未检出真实 AppID 字面量、私有 Tailscale 主机名、个人用户目录字面量、真实凭据 URL、私钥或常见 GitHub token。U6D 中的 SECRET 是合成测试文本，Git SSH 地址不是邮箱。此检查不是所有秘密或运行时输出的证明。\n\n## 16个执行器逐项审查\n| 资产 | 用途与依赖 | 风险和收录决定 |\n|---|---|---|\n| R02 | 对比历史 stage、manifest、冻结包和导入包 | 只读比对，写本地报告；项目绑定历史参考 |\n| U5C-R1 | 受控构建环境、真实 DefinePlugin，依赖历史配置与 node_modules | 复制依赖、生成 .env.production 和 project.config.json，调用 Node；真实运行输出不入库 |\n| U6D-R1 | 页面、privacy wrapper 与模拟生命周期测试，依赖实际前端、TS/Node | mock 并非实机/真实传输；内置合成旧私密文本 |\n| U7A-R1 | 隔离后端 mock 推荐及安全测试 | 复制后端、生成测试、子进程执行；不得对生产环境使用 |\n| U7B-R3 probe | 验证 Python、vendor、Pydantic native extension、PyMySQL | import 会执行依赖代码；输出 executable/site 路径，不上传原始输出。不是完整 MySQL 集成执行器 |\n| U8-R1 | TypeScript noEmit、有效配置检查 | 依赖历史构建与 TSC；报告可能含本机路径 |\n| U9B1-R1 | 镜像源码核对、私有配置预检 | 创建未启动容器、复制文件、检查 Tailscale、删除自有临时容器；不是纯只读命令 |\n| U9B2A-R2 | 合成 MySQL、迁移、API/Nginx 双网络栈 | 创建/启动容器、网络，随机密码、tmpfs；失败时清理自有资源，绝不能对真实库复用；成功栈保留 |\n| U9B4-R1 | 私有 HTTPS 路由及 88 项 HTTP 合约 | 实际修改 Tailscale Serve 路由；依赖历史所有权和授权；无真实登录数据写入，不能当只读探针 |\n| U10A-R1 | 冻结 payload 导入准备 | 复制构建、生成项目配置、读取实际 AppID；不上传运行产物 |\n| U11I-R11 | 完成决策、安全退出前后只读数据库审计 | 容器内只读事务、HMAC 摘要；人工安全退出会修改测试状态；依赖特定案例与历史快照 |\n| U12A | Git/manifest 整合前清单 | 只读 Git，写报告；固定历史提交与项目路径 |\n| U12BC | fetch、独立 worktree、候选文件复制 | 实际改变远程跟踪引用并建立工作区，需重新授权；不得直接运行 |\n| U12D-R2 | Git index、blob、EOL、历史文件与敏感模式审计 | 实际 git add；不是纯只读。范围限制和格式例外需重新评估 |\n| U12DE | 空白例外、交接文档和归档 | 实际写/暂存文档，固定11月27日状态，不作通用文档生成器 |\n| U12F-R2 | 复用精确已提交对象，远程一致性核对 | 实际 git push，脚本中的历史授权不适用于新运行；只保留不可自动执行的历史参考 |\n\n上述16个均为 PROJECT_SPECIFIC_CANDIDATE；保留原字节为 .py.txt（历史证据，不是可执行工具）。分类引用、哈希、依赖及副作用需随收录记录。U7B-R3、U7C-R2 完整执行器和 U9A 原件含本地路径/AppID 标记，未在此包中，不能声称已审查/上传。其它未选脚本保留本地，不删除。\n\n## 版本决定\n- 8个仅 EOL 差异的后端文件继续引用已存在的历史候选，不重复上传。\n- 15个实际更新/新增文件按用途分类，保持源码 blob 不变。迁移 env.py 明确要求合成测试授权、限制 SQLite/MySQL 目标；不能覆盖生产迁移入口。0009 与 SQLite 实现为迁移链组成部分；不能独立用于生产。模型入口、模型和迁移文件需要其相关依赖。\n- 前端 config 与 tsconfig 是已验收微信候选配置，不替代其他平台配置；新推荐页含精确方案前缀和尾文解析修复。旧 B4 提取基线仍用于历史复现，保持独立，不假定已无引用，不移动或删除。最新候选索引指向 20261127 版本；无独立通用工具晋升。\n\n## 验收边界\nR11：14/14 完成决策检查、9/9 安全退出后检查；89项先前人工验收为用户报告。内容哈希仅证明同轮安全退出前后一致，不证明跨轮原始文本相同。G02_S2_P0、F5C2、模拟器 BUG-001、重复404及其它发布级门禁仍开放。\n'

if __name__=='__main__':
    raise SystemExit(main())
