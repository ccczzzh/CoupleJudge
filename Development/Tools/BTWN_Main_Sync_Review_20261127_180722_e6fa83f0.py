"""CoupleJudge main synchronization: local inventory + explicitly approved B4 fast-forward only.
No local file content is uploaded by the inventory. Never stages local files.
"""
import argparse, collections, hashlib, json, os, re, stat, subprocess, sys, tempfile, time, threading, uuid
from pathlib import Path
from datetime import datetime

ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
MAIN='1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77'
B4='2629a28217bb3ff14bc64809ac3908a7afe1f718'
TREE='ad2f9fe61d89509f634a4db9a0be6246c216bf34'
BRANCH='candidate/b4-unified-20261127_160345_21bc8688'
B5_NAME='CoupleJudge-B5-20261127_164000_aa16acc2'
ALLOWED={'https://github.com/ccczzzh/couplejudge','https://github.com/ccczzzh/couplejudge.git','git@github.com:ccczzzh/couplejudge.git','git@github.com:ccczzzh/couplejudge','ssh://git@github.com/ccczzzh/couplejudge.git','ssh://git@github.com/ccczzzh/couplejudge'}
SKIP={'.git','node_modules','dist','build','__pycache__','.pytest_cache','.mypy_cache','.cache','.venv','venv','site-packages','.taro','.npm','library','temp','obj'}
SECRET=re.compile(r'(?i)(^\.env(?:\.|$)|credential|secret|password|token|private[_. -]?key|^project\.private\.config|^id_rsa|^id_ed25519|\.(pem|key|pfx|p12|sqlite3?|db|dump)$)')
CODE={'.py','.ps1','.bat','.cmd','.js','.cjs','.ts','.tsx','.cs','.sh','.sql','.css','.scss','.html'}
DOC={'.md','.txt','.pdf','.docx','.xlsx','.pptx'}

def need(ok,msg):
    if not ok: raise RuntimeError(msg)

def git(root,*args,timeout=90):
    env=os.environ.copy();env.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0')
    # Do not allow an inherited alternate repo/index or object store.
    for k in ('GIT_DIR','GIT_WORK_TREE','GIT_INDEX_FILE','GIT_OBJECT_DIRECTORY','GIT_ALTERNATE_OBJECT_DIRECTORIES','GIT_COMMON_DIR'):
        env.pop(k,None)
    p=subprocess.run(['git','-c','core.longpaths=true','-c','core.fsmonitor=false','-c','core.untrackedCache=false','-c','color.ui=false',*args],cwd=root,env=env,capture_output=True,timeout=timeout)
    if p.returncode:raise RuntimeError(f'Git {args[0]} failed (exit {p.returncode}); no raw credential-bearing output printed')
    return p.stdout

def txt(root,*args):return git(root,*args).decode('utf-8').strip()
def z(raw):return [s.decode('utf-8') for s in raw.split(b'\0') if s]
def safe(p):
    s=p.lstat();return not stat.S_ISLNK(s.st_mode) and not bool(getattr(s,'st_file_attributes',0)&0x400)
def allowed_url(s):return s.lower() in ALLOWED

def classify(rel):
    parts=rel.parts; lo=tuple(x.lower() for x in parts);name=lo[-1]
    if any(SECRET.search(p) for p in parts):return 'SENSITIVE_LOCAL_ONLY'
    if len(lo)>=2 and lo[:2] in [('development','stage'),('testing','runs')] and 'downloads_archive' not in lo:return 'RUNTIME_EVIDENCE_LOCAL_ONLY'
    if any(x in SKIP or x.startswith('.venv-') for x in lo):return 'GENERATED_LOCAL_ONLY'
    if name.endswith(('.py.txt','.ps1.txt','.bat.txt','.cmd.txt')) or rel.suffix.lower() in CODE:return 'CODE_REVIEW'
    if rel.suffix.lower() in DOC:return 'DOCUMENT_REVIEW'
    return 'OTHER_REVIEW'

def dir_skip(rel):
    lo=tuple(x.lower() for x in rel.parts)
    if lo[-1] in SKIP or lo[-1].startswith('.venv-') or any(SECRET.search(x) for x in rel.parts):return 'generated or sensitive subtree'
    if lo==('development','stage'):return 'isolated runtime/build snapshots'
    if len(lo)==3 and lo[:2]==('testing','runs') and lo[-1]!='downloads_archive':return 'historical execution evidence subtree'
    return None

def counts_diff(raw):
    # --name-status -z --no-renames emits status, path pairs.
    p=z(raw);need(len(p)%2==0,'Invalid diff record');return dict(collections.Counter(p[i] for i in range(0,len(p),2)))

def remote(root):
    raw=txt(root,'ls-remote','--refs','origin','refs/heads/main','refs/heads/'+BRANCH)
    result={}
    for line in raw.splitlines():
        v,k=line.split('\t');need(re.fullmatch('[0-9a-f]{40}',v) is not None and k not in result,'Invalid remote ref');result[k]=v
    return result

def can_publish(refs,commit,tree,parents,diff):
    return refs=={'refs/heads/main':MAIN,'refs/heads/'+BRANCH:B4} and commit==B4 and tree==TREE and parents==[MAIN] and diff=={'A':40,'M':37}

def selftest():
    checks={
        'HTTPS_TARGET':allowed_url('https://github.com/ccczzzh/CoupleJudge.git'),
        'SSH_TARGET':allowed_url('git@github.com:ccczzzh/CoupleJudge.git'),
        'OTHER_REPO_REJECTED':not allowed_url('https://github.com/ccczzzh/other.git'),
        'CREDENTIAL_URL_REJECTED':not allowed_url('https://secret@github.com/ccczzzh/CoupleJudge.git'),
        'CODE_REVIEW':classify(Path('Development/Patches/Downloads_Archive/foo.py'))=='CODE_REVIEW',
        'SECRET_EXCLUDED':classify(Path('backend/.env.production'))=='SENSITIVE_LOCAL_ONLY',
        'DB_EXCLUDED':classify(Path('Testing/example.db'))=='SENSITIVE_LOCAL_ONLY',
        'RUNTIME_SKIP':dir_skip(Path('Development/Stage')) is not None,
        'ARCHIVE_NOT_SKIPPED':dir_skip(Path('Testing/Runs/Downloads_Archive')) is None,
        'DIFF_PARSER':counts_diff(b'A\0a\0M\0b\0')=={'A':1,'M':1},
    }
    refs={'refs/heads/main':MAIN,'refs/heads/'+BRANCH:B4};d={'A':40,'M':37}
    checks.update(PUBLISH_EXACT=can_publish(refs,B4,TREE,[MAIN],d), CHANGED_MAIN_REJECTED=not can_publish({**refs,'refs/heads/main':'0'*40},B4,TREE,[MAIN],d), DELETION_REJECTED=not can_publish(refs,B4,TREE,[MAIN],{**d,'D':1}), WRONG_TREE_REJECTED=not can_publish(refs,B4,'0'*40,[MAIN],d))
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);git(p,'init','-q');git(p,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','--allow-empty','-qm','base');(p/'a').write_text('abc');git(p,'add','a');git(p,'-c','user.name=Fixture','-c','user.email=fixture@example.invalid','commit','-qm','new');checks['REAL_GIT_DIFF']=counts_diff(git(p,'diff','--name-status','--no-renames','-z','HEAD~1','HEAD'))=={'A':1}
    need(all(checks.values()),'Self-test failed');return checks

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--self-test',action='store_true');ap.add_argument('--review-only',action='store_true');a=ap.parse_args();start=time.monotonic();checks=selftest()
    if a.self_test:print(json.dumps(checks));return 0
    root=ROOT;need(root.is_dir() and safe(root),'Missing or unsafe project root');need(Path(txt(root,'rev-parse','--show-toplevel')).resolve()==root.resolve(),'Wrong Git root')
    for arg in [('remote','get-url','--all','origin'),('remote','get-url','--push','--all','origin')]:need(len((urls:=txt(root,*arg).splitlines()))==1 and allowed_url(urls[0]),'Unexpected origin URL')
    # Evidence folder creation is the only local write; never follow junctions.
    ev=root
    for name in ('Testing','Runs','Main_Sync_Review_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]):
        ev=ev/name;ev.mkdir(exist_ok=True);need(safe(ev) and ev.is_dir(),'Unsafe evidence directory')
    def save(name,value):
        with (ev/name).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2)
    report={'STATUS':'FAIL','SELF_TEST':checks,'REMOTE_PUSH':'NOT_ATTEMPTED','LOCAL_STAGE_COMMIT':'NO','RELEASE_GATE':'V1_NO_GO','EVIDENCE_PATH':str(ev)}
    stage=['Initial Git review'];stop=threading.Event()
    def beat():
        while not stop.wait(5):print(f'Working | {stage[0]} | {time.monotonic()-start:.1f}s',flush=True)
    t=threading.Thread(target=beat,daemon=True);t.start()
    def progress(n,s):stage[0]=s;print(f'[{"#"*(n//5):<20}] {n}% | {s} | {time.monotonic()-start:.1f}s',flush=True)
    try:
        progress(10,'Checking local and remote Git identities')
        refs=remote(root);report['REMOTE_BEFORE']=refs
        head=txt(root,'rev-parse','HEAD');branch=txt(root,'rev-parse','--abbrev-ref','HEAD');tracked=set(z(git(root,'ls-files','-z')))
        status=git(root,'status','--porcelain=v1','-z','--untracked-files=no');status_hash=hashlib.sha256(status).hexdigest()
        save('LOCAL_TRACKED_STATUS.json',z(status))
        report.update(LOCAL_HEAD=head,LOCAL_BRANCH=branch,TRACKED_FILES=len(tracked),TRACKED_STATUS_RECORDS=len(z(status)))
        progress(25,'Checking B4 candidate exact commit and diff')
        candidate=txt(root,'rev-parse',B4+'^{commit}');tree=txt(root,'rev-parse',B4+'^{tree}');parents=txt(root,'show','-s','--format=%P',B4).split();diff=counts_diff(git(root,'diff','--name-status','--no-renames','-z',MAIN,B4));report['B4_DIFF']=diff
        save('ORIGINAL_HEAD_VS_B4.json',z(git(root,'diff','--name-status','--no-renames','-z',head,B4)))
        report['B4_FAST_FORWARD_ELIGIBLE']=can_publish(refs,candidate,tree,parents,diff)
        b5=root.parent/B5_NAME
        if b5.is_dir() and safe(b5):report['SEPARATE_B5']={'head':txt(b5,'rev-parse','HEAD'),'branch':txt(b5,'rev-parse','--abbrev-ref','HEAD'),'tracked_status_records':len(z(git(b5,'status','--porcelain=v1','-z','--untracked-files=no'))),'included':False}
        else:report['SEPARATE_B5']='NOT_INSPECTED'
        progress(40,'Inventorying local files and archives (metadata only)')
        items=[];skipped=[];errors=[];n=0
        def walk_error(e):errors.append({'error':type(e).__name__})
        for folder,dirs,files in os.walk(root,followlinks=False,onerror=walk_error):
            base=Path(folder)
            for d in list(dirs):
                q=base/d;r=q.relative_to(root)
                try:why=dir_skip(r) or ('link or reparse point' if not safe(q) else None)
                except OSError:why='unreadable directory'
                if why:dirs.remove(d);skipped.append({'path':r.as_posix(),'reason':why})
            for name in files:
                p=base/name;r=p.relative_to(root);key=r.as_posix();n+=1
                if key in tracked:continue
                try:
                    if not safe(p) or not p.is_file():skipped.append({'path':key,'reason':'nonregular or linked file'});continue
                    items.append({'path':key,'bytes':p.stat().st_size,'category':classify(r)})
                except OSError:errors.append({'path':key,'error':'metadata unreadable'})
            stage[0]=f'Inventory metadata: {n} file entries visited; {len(items)} untracked/ignored files listed'
        save('LOCAL_FILE_REVIEW.json',items);save('SKIPPED_SUBTREES.json',skipped);save('INVENTORY_ERRORS.json',errors)
        report.update(FILE_ENTRIES_VISITED=n,LOCAL_FILE_CATEGORIES=dict(collections.Counter(i['category'] for i in items)),SKIPPED_SUBTREES=len(skipped),INVENTORY_ERRORS=len(errors),INVENTORY_SCOPE='paths and sizes only; runtime/generated/sensitive subtrees not descended; no secret scan or upload approval')
        progress(75,'Review summary; local files remain unchanged')
        print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
        print('Local inventory: '+str(ev/'LOCAL_FILE_REVIEW.json'),flush=True)
        print('IMPORTANT: B4 push includes ONLY the exact 77 already committed candidate changes. No local archives or B5 changes. Main is not release approved. External deployment automation is not audited.',flush=True)
        if a.review_only or not report['B4_FAST_FORWARD_ELIGIBLE'] or errors:
            report['STATUS']='REVIEW_COMPLETE';report['REMOTE_PUSH']='NOT_ATTEMPTED'
        else:
            stage[0]='Awaiting optional explicit B4 main approval'
            answer=input('Type PUBLISH VERIFIED B4 ONLY to fast-forward GitHub main; otherwise press Enter for inventory only: ').strip()
            if answer!='PUBLISH VERIFIED B4 ONLY':report['STATUS']='REVIEW_COMPLETE'
            else:
                progress(85,'Rechecking target and pushing exact B4 commit without force')
                need(remote(root)==refs,'Remote changed; stop');need(txt(root,'rev-parse','HEAD')==head,'Local HEAD changed');need(hashlib.sha256(git(root,'status','--porcelain=v1','-z','--untracked-files=no')).hexdigest()==status_hash,'Local tracked status changed')
                report['REMOTE_PUSH']='ATTEMPTED_VERIFY_REQUIRED';git(root,'push','origin',B4+':refs/heads/main',timeout=180)
                after=remote(root);report['REMOTE_AFTER']=after;need(after=={'refs/heads/main':B4,'refs/heads/'+BRANCH:B4},'Post-push remote ref differs')
                report['REMOTE_PUSH']='VERIFIED_B4_FAST_FORWARD';report['STATUS']='B4_PUBLISHED_LOCAL_ARCHIVE_REVIEW_PENDING'
        need(txt(root,'rev-parse','HEAD')==head,'Local HEAD changed');need(hashlib.sha256(git(root,'status','--porcelain=v1','-z','--untracked-files=no')).hexdigest()==status_hash,'Local tracked status changed')
        report['LOCAL_TRACKED_STATUS_UNCHANGED']=True
    except Exception as e:report['STATUS']='FAIL';report['ERROR']=str(e)
    finally:
        stop.set();t.join(timeout=1);progress(100,'Review finished');report['ELAPSED_SECONDS']=round(time.monotonic()-start,2);report['EXIT_CODE']=int(report['STATUS']=='FAIL');save('FINAL_REPORT.json',report);print('===== MAIN SYNC FINAL REPORT =====');print(json.dumps(report,ensure_ascii=False,indent=2));print('===== END FINAL REPORT =====')
    return report['EXIT_CODE']
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:print('STOP:',str(e));sys.exit(1)
