"""Prepare B5 isolated runtime inputs. No runtime startup, secrets, or database access."""
import hashlib, json, os, re, subprocess, sys, tempfile, threading, time
from pathlib import Path, PurePosixPath
from datetime import datetime
from uuid import uuid4
BASE='2629a28217bb3ff14bc64809ac3908a7afe1f718'
BRANCH='release/b5-20261127_164000_aa16acc2'
NAME='CoupleJudge-B5-20261127_164000_aa16acc2'
GATE='B5_1C_20261127_164758_807f2704'
GATE_HASH='9e91e13b74eeb808a82aad0c9f291af94d3728527d5a9f94f76aa45b7140a246'
B='B5_2B_20261127_173047_bec304e8'; C='B5_2C_20261127_173357_c74c152e'
STAGE='Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_111328_266f26d1'
MANIFEST='Testing/Runs/B4_UNIFIED_U3_U5_R1_20261127_111328_266f26d1/SOURCE_INTEGRATED_SHA256.json'
NGINX='Development/Stage/B4_9B5_UNLINK_UI_R1_20261125_225009_f9078e24/deployment/nginx.conf'
NGINX_SHA='f17dae99ba7b69eca49a98a0a229cb0ffc8708efb6f4ce9700ab2a3578592d40'
READ='backend/app/services/g01_couple_me_safe_send_candidate.py'; CLIENT='frontend/src/services/api-client.ts'
BH={'backend/app/services/g01_account_invite_boundary_candidate.py':'d5507fccc3819496ec4edb53418dbeb4cc7f886e6e23be45ceb3640f42907f4a','backend/app/services/g01_business_write_safe_send_candidate.py':'722d0e3668caed7838e918a1dab47225f77d99bc85430fa738347b47376e2c04',READ:'4b00a260f161e4213adc9b2d57be6a8f5818d0993564c9922fbff0624d291dca','backend/app/services/g01_unlink_boundary_candidate.py':'5a940040470c1bf222173dfb17100e847e6323525ff1f3569f8082db58bfa3a2','frontend/src/pages/profile/index.tsx':'59e9e22c7c3b14e46794fcd894c01ef59a36e180f84db39c88d26a614ebfdf87',CLIENT:'c1f24cb831906a0d75944caa0b062ce6d1a50f7610a5c50ebc39b9cc634cc633'}
CH={READ:'da09b42ee05c9aefd118db3843d98ff6539856db151addd67f01cf4e3012c75e',CLIENT:'701e3af5d04267b40df49e4a2c8b89f0e6791366cf11745219d31a5e8c3180f2'}
PATCH={**BH,**CH}
IMAGES={'mysql':'sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b','backend':'sha256:902451100580c2614a487eaeac218ef0f84fec4f03b6f8dfef5ef325c0825dc0','nginx':'sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3'}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,obj):
    with p.open('x',encoding='utf-8') as f:json.dump(obj,f,indent=2,sort_keys=True,ensure_ascii=True)
def rel_ok(p):
    if not isinstance(p,str) or '\\' in p or ':' in p or '\0' in p:return False
    x=PurePosixPath(p)
    if x.is_absolute() or x.as_posix()!=p or any(a in ('.','..') for a in x.parts) or len(x.parts)<2 or x.parts[0] not in ('frontend','backend'):return False
    for a in x.parts:
        low=a.lower()
        if low in ('node_modules','dist','.git','__pycache__','.venv','venv','project.config.json','project.private.config.json','credentials.json') or (low.startswith('.env') and low!='.env.example') or low.endswith(('.db','.sqlite','.sqlite3','.pem','.key','.pfx','.pyc')):return False
    return True
def reparse(p):return p.is_symlink() or bool(getattr(p.lstat(),'st_file_attributes',0)&0x400)
def safe_file(base,rel):
    p=base
    need(not reparse(p),'Reparse base')
    for part in PurePosixPath(rel).parts:
        p=p/part;need(not reparse(p),'Reparse source: '+rel)
    need(p.is_file(),'Not a regular file: '+rel);return p

def equal(a,b):
    if a==b:return 'EXACT'
    if b'\x00' in a or b'\x00' in b:return 'DIFFERENT'
    try:a.decode('utf-8');b.decode('utf-8')
    except UnicodeError:return 'DIFFERENT'
    return 'EOL_ONLY' if a.replace(b'\r\n',b'\n')==b.replace(b'\r\n',b'\n') else 'DIFFERENT'
def compare(original,live,oldhash,newhash=None):
    need(sha(original)==oldhash,'Reference bytes changed')
    if newhash is not None:
        need(sha(live)==newhash,'Approved patch bytes changed');need(equal(original,live)=='DIFFERENT','Patch lacks content change');return live,'PATCH'
    mode=equal(original,live);need(mode!='DIFFERENT','Unexpected live content difference');return original,mode

def manifest(base):
    out={}
    for d,dirs,files in os.walk(base,followlinks=False):
        for n in dirs+files:need(not reparse(Path(d)/n),'Reparse in snapshot')
        for n in files:
            p=Path(d)/n;out[p.relative_to(base).as_posix()]=sha(p.read_bytes())
    return out

def selftest():
    x=b'a\n';y=b'a\r\n';z=b'b\n';checks={'EXACT':compare(x,x,sha(x))==(x,'EXACT'),'EOL':compare(x,y,sha(x))==(x,'EOL_ONLY'),'PATCH':compare(x,z,sha(x),sha(z))==(z,'PATCH'),'BINARY':equal(b'\x00a\n',b'\x00a\r\n')=='DIFFERENT','PATH_ACCEPT':rel_ok('backend/app/main.py'),'PATH_REJECT':all(not rel_ok(p) for p in ['../backend/a','backend/../a','backend/.env','frontend/dist/a','frontend/node_modules/a','backend/x.db','backend/C:/x','frontend/project.private.config.json'])}
    for k,args in [('REFERENCE_REJECT',(z,x,sha(x))),('EDIT_REJECT',(x,z,sha(x))),('PATCH_REJECT',(x,y,sha(x),sha(z)))]:
        try:compare(*args);checks[k]=False
        except RuntimeError:checks[k]=True
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);(p/'backend').mkdir();(p/'backend/a.py').write_bytes(x);checks['MANIFEST']=manifest(p)=={'backend/a.py':sha(x)};checks['SAFE_FILE']=safe_file(p,'backend/a.py').read_bytes()==x
    need(all(checks.values()),'Self test failed: '+','.join(k for k,v in checks.items() if not v));return checks

def main():
    root=Path.cwd().resolve();b5=root.parent/NAME;stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8];run=root/'Testing/Runs'/('B5_2D1_'+stamp);run.mkdir(parents=True,exist_ok=False);target=root/'Development/Stage'/('B5_2D1_'+stamp)
    start=time.monotonic();stop=threading.Event();lock=threading.Lock();stage=[0,'Starting'];r={'STATUS':'FAIL','STAGE_PATH':str(target),'STAGE_CREATED':False}
    def progress(p,msg):
        with lock:
            stage[:]=[p,msg];n=p*30//100;print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {msg} | {time.monotonic()-start:.1f}s",flush=True)
    def pulse():
        while not stop.wait(5):progress(*stage)
    threading.Thread(target=pulse,daemon=True).start()
    def git(*args):
        e=os.environ.copy();e.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0');p=subprocess.run(['git',*args],cwd=b5,env=e,capture_output=True,timeout=30);need(p.returncode==0,'Git read failed: '+args[0]);return p.stdout
    def paths(b):return {x.decode('utf-8') for x in b.split(b'\0') if x}
    def check_tree(g):
        need(git('rev-parse','HEAD').decode().strip()==BASE,'HEAD mismatch');need(git('branch','--show-current').decode().strip()==BRANCH,'Branch mismatch');need(not git('diff','--cached','--name-only','-z'),'Unexpected staged paths');need(paths(git('diff','--name-only','-z'))|paths(git('ls-files','--others','--exclude-standard','-z'))==set(g['document_sha256'])|set(PATCH),'Changed path scope mismatch');need(all(sha(safe_file(b5,p).read_bytes())==h for p,h in g['document_sha256'].items()),'Document bytes mismatch')
    try:
        progress(5,'Checking snapshot preparation predicates');r['SELF_TEST']=selftest()
        progress(15,'Checking exact B5 baseline and B/C evidence');graw=(root/'Testing/Runs'/GATE/'B5_BASELINE_GATE.json').read_bytes();need(sha(graw)==GATE_HASH,'Baseline record mismatch');g=json.loads(graw);need(g['source_commit']==BASE and g['branch']==BRANCH and Path(g['worktree']).resolve()==b5.resolve() and g['release_gate']=='V1_NO_GO','Baseline identity mismatch');check_tree(g)
        for label,folder,expected in [('B',B,BH),('C',C,CH)]:
            f=root/'Testing/Runs'/folder/'RESULTS.json';raw=f.read_bytes();v=json.loads(raw);need(v['B5_2'+label+'_GATE']=='PASS' and v['RELEASE_GATE']=='V1_NO_GO' and set(v['B5_SOURCE_WRITES'])==set(expected) and {p:x['after'] for p,x in v['PATCH_SHA256'].items()}==expected and all(v['BACKEND_ISOLATED_CHECKS'].values()) and all(v['FRONTEND_MOCK']['checks'].values()),'Prior evidence mismatch '+label);r['EVIDENCE_'+label+'_SHA256']=sha(raw)
            if label=='C':need({p:x['before'] for p,x in v['PATCH_SHA256'].items()}=={p:BH[p] for p in CH},'Patch chain mismatch')
        progress(25,'Checking approved source inventory');original=root/STAGE;expected=load(root/MANIFEST);need(isinstance(expected,dict) and len(expected)==139 and all(rel_ok(p) and isinstance(h,str) and re.fullmatch('[a-f0-9]{64}',h) for p,h in expected.items()),'Invalid reference manifest');need(sum(p.startswith('backend/') for p in expected)==92 and sum(p.startswith('frontend/') for p in expected)==47 and set(PATCH)<=set(expected),'Unexpected manifest scope');need(manifest(original)==expected,'Reference source inventory changed')
        nginx=(root/NGINX).read_bytes();need(sha(nginx)==NGINX_SHA,'Original Nginx config changed');need(equal(nginx,safe_file(b5,'deployment/candidate/b4/nginx.conf').read_bytes())!='DIFFERENT','B5 Nginx config differs')
        progress(35,'Preparing separate source snapshot');target.mkdir(parents=True,exist_ok=False);r['STAGE_CREATED']=True;out={};inputs={};counts={'EXACT':0,'EOL_ONLY':0,'PATCH':0}
        for i,(p,h) in enumerate(sorted(expected.items()),1):
            old=safe_file(original,p).read_bytes();live=safe_file(b5,p).read_bytes();data,mode=compare(old,live,h,PATCH.get(p));inputs[p]=sha(live);counts[mode]+=1
            dest=target/p;dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f:f.write(data)
            out[p]=sha(data)
            if i%20==0 or i==len(expected):progress(35+35*i//len(expected),f'Source files {i}/{len(expected)}')
        need(counts['PATCH']==6 and counts['EXACT']+counts['EOL_ONLY']==133,'Snapshot scope mismatch')
        cfg=target/'deployment/nginx.conf';cfg.parent.mkdir();cfg.write_bytes(nginx);out['deployment/nginx.conf']=NGINX_SHA
        progress(80,'Verifying separate runtime inputs and unchanged source');need(manifest(target)==out,'Snapshot byte verification failed');need(all(sha(safe_file(b5,p).read_bytes())==h for p,h in inputs.items()),'B5 input changed during preparation');check_tree(g)
        # Syntax check only the four changed Python files, without importing the app.
        for p in PATCH:
            if p.endswith('.py'):compile((target/p).read_bytes(),p,'exec')
        progress(90,'Saving immutable input manifest and runtime plan');save(run/'B5_RUNTIME_SOURCE_SHA256.json',out);save(run/'B5_WORKTREE_INPUT_SHA256.json',inputs)
        plan={'stage':str(target),'source_commit':BASE,'branch':BRANCH,'source_files':139,'backend_files':92,'frontend_files':47,'nginx_files':1,'patched_files':PATCH,'source_manifest_sha256':sha((run/'B5_RUNTIME_SOURCE_SHA256.json').read_bytes()),'images':IMAGES,'database':'NEW_SYNTHETIC_ONLY','b4_stack':'PRESERVE_NO_RESTART_NO_WRITES','b5_runtime':'NOT_CREATED','release_gate':'V1_NO_GO'};save(run/'B5_RUNTIME_PLAN.json',plan)
        r.update(STATUS='PASS',B5_2D1_GATE='PASS',SOURCE_COUNTS=counts,SNAPSHOT_FILES=len(out),BACKEND_PYTHON_SYNTAX='PASS',SNAPSHOT_MANIFEST_SHA256=plan['source_manifest_sha256'],PLAN_SHA256=sha((run/'B5_RUNTIME_PLAN.json').read_bytes()),NEXT='B5.2D2 isolated MySQL and backend runtime')
    except Exception as exc:r.update(ERROR_TYPE=type(exc).__name__,ERROR=str(exc) if isinstance(exc,RuntimeError) else 'Unexpected filesystem or command error; preserve run and stage')
    finally:
        stop.set();r.update(B5_WORKTREE_WRITES='NO',DATABASE_ACCESSED='NO',CONTAINERS_MODIFIED='NO',DEPENDENCIES_COPIED='NO',SECRETS_COPIED='NO_EXPLICIT_SECRET_INPUTS',GIT_STAGE_COMMIT_PUSH='NO',PRODUCTION_DEPLOYMENT='NO',RELEASE_GATE='V1_NO_GO',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=0 if r['STATUS']=='PASS' else 1);report='===== B5.2D1 FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in r.items())+'\n===== END FINAL REPORT =====';save(run/'RESULTS.json',r);(run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8');progress(100,'Preparation finished');print(report)
    return r['EXIT_CODE']
if __name__=='__main__':
    if '--self-test' in sys.argv:print(json.dumps(selftest()))
    else:raise SystemExit(main())
