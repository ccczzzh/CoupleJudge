"""B5.1B read-only readiness audit. No installation, service change or business writes."""
import hashlib, json, os, re, shutil, ssl, subprocess, sys, threading, time, urllib.request
from pathlib import Path
from datetime import datetime
from uuid import uuid4
BASE='2629a28217bb3ff14bc64809ac3908a7afe1f718'
BRANCH='release/b5-20261127_164000_aa16acc2'
B5_NAME='CoupleJudge-B5-20261127_164000_aa16acc2'
FINGERPRINT='0868263fdb577cd8151009676ce85cf0cddad10817d9c8b4e98c017fac55a609'
DOCS={'TODOLIST.md':'134c09c32f3383aee743eb0b4698403c84afddbe10f52b4222107769e4d0a4cc','archive/todolist/README.md':'9167fa0fb3eb67501ca57fa5f67ece5d5d21e5a8351f487e414dd3fc9b7ea1b8','archive/todolist/TODOLIST_2026-11-27_pre-B5-release.md':'90a410518b26ab3a8acc68311ce3c414a4b760af2062f9926778865b3da17c10','docs/BTWN_B4_Closure_and_B5_Plan_2026-11-27.md':'b2b6b7ec5d3f572f7e19827a564c6c95fc824f81d4590f4d31672c65400b91e9'}
LOCAL='http://127.0.0.1:7140'
MOUNTS=('/health','/api/v1/auth/wechat/login','/api/v1/auth/logout','/api/v1/couples','/api/v1/decisions')
EXPECTED_BIND={'8080/tcp':[{'HostIp':'127.0.0.1','HostPort':'7140'}]}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def check_serve(obj):
    hosts=[k for k in (obj.get('Web') or {}) if k.endswith(':8443')]
    if len(hosts)!=1 or not re.fullmatch(r'[a-zA-Z0-9.-]+\.ts\.net:8443',hosts[0]): return None
    if (obj.get('TCP') or {}).get('8443')!={'HTTPS':True}: return None
    if any(bool(v) for k,v in (obj.get('AllowFunnel') or {}).items() if k.endswith(':8443')): return None
    if obj['Web'][hosts[0]].get('Handlers')!={p:{'Proxy':LOCAL+p} for p in MOUNTS}: return None
    return 'https://'+hosts[0]
def check_health(status,data,headers):
    return status==200 and data.get('phase')=='B4.8B-supervised' and data.get('release_ready') is False and 'no-store' in headers.get('Cache-Control','').lower()
def selftest():
    host='fixture.example.ts.net:8443'
    obj={'Web':{host:{'Handlers':{p:{'Proxy':LOCAL+p} for p in MOUNTS}}},'TCP':{'8443':{'HTTPS':True}},'AllowFunnel':{}}
    import copy
    bad=copy.deepcopy(obj); bad['AllowFunnel'][host]=True
    missing=copy.deepcopy(obj); del missing['Web'][host]['Handlers']['/health']
    wrong=copy.deepcopy(obj); wrong['Web'][host]['Handlers']['/health']={'Proxy':'http://127.0.0.1:1234/health'}
    h={'phase':'B4.8B-supervised','release_ready':False}
    c={'Cache-Control':'private, no-store, max-age=0'}
    checks={'PRIVATE_SERVE_ACCEPTED':check_serve(obj)=='https://'+host,'FUNNEL_REJECTED':check_serve(bad) is None,'MISSING_ROUTE_REJECTED':check_serve(missing) is None,'WRONG_PROXY_REJECTED':check_serve(wrong) is None,'HEALTH_ACCEPTED':check_health(200,h,c),'BAD_STATUS_REJECTED':not check_health(502,h,c),'RELEASE_READY_REJECTED':not check_health(200,dict(h,release_ready=True),c),'CACHE_MISSING_REJECTED':not check_health(200,h,{})}
    need(all(checks.values()),'Self test failed'); return checks
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw): return None
def health(base):
    ctx=ssl.create_default_context();ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPSHandler(context=ctx),NoRedirect())
    with op.open(base+'/health',timeout=8) as r:
        data=json.loads(r.read(65536)); need(check_health(r.status,data,r.headers),'Health contract changed'); return data

def main():
    root=Path.cwd().resolve(); b5=root.parent/B5_NAME
    run=root/'Testing/Runs'/('B5_1B_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]);run.mkdir(parents=True,exist_ok=False)
    start=time.monotonic(); stop=threading.Event(); stage=[0,'Starting']; lock=threading.Lock(); results={}; failed=[]
    def progress(p,msg):
        with lock:
            stage[:]=[p,msg]; n=int(p*30/100);print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {msg} | {time.monotonic()-start:.1f}s",flush=True)
    def heartbeat():
        while not stop.wait(5):progress(*stage)
    threading.Thread(target=heartbeat,daemon=True).start()
    def cmd(*args,cwd=root,timeout=30,env=None):
        e=os.environ.copy() if env is None else env.copy();e['GIT_OPTIONAL_LOCKS']='0';e['GIT_TERMINAL_PROMPT']='0'
        p=subprocess.run(list(map(str,args)),cwd=cwd,env=e,capture_output=True,timeout=timeout)
        need(p.returncode==0,'Command failed: '+Path(str(args[0])).name+' exit='+str(p.returncode));return p.stdout.decode('utf-8',errors='strict').strip()
    def group(key,p,msg,fn):
        progress(p,msg)
        try: results[key]=fn();return True
        except Exception as e:
            failed.append(key);results[key]={'status':'FAIL','type':type(e).__name__,'reason':str(e) if isinstance(e,RuntimeError) else 'Inspect local environment; raw exception withheld'};return False
    def baseline():
        prev=load(root/'Testing/Runs/B5_1A_R3_20261127_164000_aa16acc2/RESULTS.json')
        need(prev['B5_1A_GATE']=='PASS' and prev['DOCUMENT_SHA256']==DOCS and prev['B5_BASE_COMMIT']==BASE and prev['NEW_BRANCH']==BRANCH,'B5.1A evidence mismatch')
        need(Path(prev['NEW_WORKTREE']).resolve()==b5.resolve(),'Worktree path mismatch')
        need(cmd('git','rev-parse','HEAD',cwd=b5)==BASE,'B5 HEAD changed');need(cmd('git','branch','--show-current',cwd=b5)==BRANCH,'B5 branch changed')
        need(all(sha(b5/p)==v for p,v in DOCS.items()),'Prepared document changed')
        need(not cmd('git','diff','--cached','--name-only',cwd=b5),'Unexpected staged changes')
        # No full byte re-audit: R3 is the full baseline, this is a scope check.
        actual=set(cmd('git','diff','--name-only',cwd=b5).splitlines())|set(cmd('git','ls-files','--others','--exclude-standard',cwd=b5).splitlines())
        need(actual==set(DOCS),'Unexpected changed path scope')
        return {'status':'PASS','documents':4,'base_commit':BASE,'full_byte_audit':'INHERITED_B5_1A_R3'}
    def frontend():
        build=root/'Testing/Runs/B4_UNIFIED_U5C_R1_20261127_112603_133d302e/frontend'
        deps=build/'node_modules';node=shutil.which('node');need(node is not None,'Node missing')
        versions={name:load(deps/name/'package.json')['version'] for name in ['@tarojs/cli','typescript','webpack']}
        need(versions=={'@tarojs/cli':'4.3.0','typescript':'5.9.3','webpack':'5.91.0'},'Frontend dependency versions differ')
        nv=cmd(node,'--version');need(nv=='v24.22.0','Node version differs')
        need((deps/'@tarojs/cli/bin/taro').is_file() and (deps/'typescript/bin/tsc').is_file(),'CLI files missing')
        need(sha(b5/'frontend/package-lock.json')==sha(build/'package-lock.json') or (b5/'frontend/package-lock.json').read_bytes().replace(b'\r\n',b'\n')==(build/'package-lock.json').read_bytes().replace(b'\r\n',b'\n'),'Lockfile differs')
        return {'status':'PASS','node':nv,'packages':versions,'dependencies':'EXISTING_B4_REFERENCE_ONLY','fresh_b5_dependencies':'NOT_PREPARED'}
    def python_env():
        tmp=Path(os.environ['LOCALAPPDATA'])/'Temp'
        py=tmp/'CoupleJudge_M5L_Test_67273ddca0da/source/.venv-p8f6e/Scripts/python.exe'
        vendor=tmp/'CoupleJudge_P8F6I_Stage_567cb68e7134/mysql_driver_0a57a5d632b4/vendor'
        need(py.is_file() and vendor.is_dir(),'Previously validated Python environment missing')
        probe="""import sys,json,importlib.metadata as m
from pathlib import Path
v=Path(sys.argv[1]).resolve();sys.path.insert(0,str(v))
import fastapi,pydantic,pydantic_core,pymysql
class SyntheticModel(pydantic.BaseModel):
    value:int
assert SyntheticModel(value='123').value==123
assert Path(pymysql.__file__).resolve().is_relative_to(v)
print(json.dumps({'python':'.'.join(map(str,sys.version_info[:3])),'fastapi':m.version('fastapi'),'pydantic':m.version('pydantic'),'pydantic_core':m.version('pydantic_core'),'pymysql':m.version('PyMySQL')}))"""
        compile(probe,'<dependency_probe>','exec')
        e=os.environ.copy();e.pop('PYTHONPATH',None);e.pop('PYTHONHOME',None)
        versions=json.loads(cmd(py,'-I','-B','-c',probe,vendor,env=e))
        need(versions=={'python':'3.11.9','fastapi':'0.165.0','pydantic':'2.14.4','pydantic_core':'2.50.5','pymysql':'1.1.2'},'Python dependency versions differ')
        return {'status':'PASS','versions':versions,'synthetic_model':'PASS','business_app_imported':False}
    def stack():
        need(not any(os.getenv(k) for k in ('DOCKER_HOST','DOCKER_CONTEXT')),'Ambient Docker override')
        ctx=cmd('docker','context','show');host=cmd('docker','context','inspect',ctx,'--format','{{.Endpoints.docker.Host}}');need(host.lower().startswith('npipe:'),'Not local Windows Docker')
        need(cmd('docker','info','--format','{{.OSType}}')=='linux','Docker is not Linux mode')
        owned=load(root/'Testing/Runs/B4_UNIFIED_U9B3B_R2_20261127_134741_f5595212/OWNERSHIP.json');need(owned['build_fingerprint']==FINGERPRINT,'Stack fingerprint mismatch')
        nonce=owned['nonce']; checks={}
        for role in ('db','api','proxy'):
            item=owned['containers'][role];cid=item['id'];need(re.fullmatch('[0-9a-f]{64}',cid),'Invalid container identity')
            actual=cmd('docker','inspect','--format','{{.Id}}|{{.Image}}|{{.State.Running}}|{{index .Config.Labels "btwn.u9.nonce"}}',cid)
            checks[role+'_identity_running']=actual=='|'.join([cid,item['image'],'true',nonce])
            bindings=json.loads(cmd('docker','inspect','--format','{{json .HostConfig.PortBindings}}',cid))
            checks[role+'_ports']=(bindings==EXPECTED_BIND if role=='proxy' else not bindings)
            nets=json.loads(cmd('docker','inspect','--format','{{json .NetworkSettings.Networks}}',cid))
            want={'db':['dbnet'],'api':['dbnet','proxynet'],'proxy':['proxynet']}[role]
            checks[role+'_networks']=set(nets)=={owned['networks'][k]['name'] for k in want}
        for name,roles in [('dbnet',['db','api']),('proxynet',['api','proxy'])]:
            item=owned['networks'][name]; actual=cmd('docker','network','inspect','--format','{{.Id}}|{{.Name}}|{{index .Labels "btwn.u9.nonce"}}|{{.Internal}}',item['id'])
            checks[name+'_identity']=actual=='|'.join([item['id'],item['name'],nonce,'true' if name=='dbnet' else 'false'])
            members=json.loads(cmd('docker','network','inspect','--format','{{json .Containers}}',item['id'])) or {}
            checks[name+'_members']=set(members)=={owned['containers'][k]['id'] for k in roles}
        results['B4_STACK_CHECKS']=checks;need(all(checks.values()),'Stack mismatch: '+','.join(k for k,v in checks.items() if not v))
        return {'status':'PASS','ownership_checks':len(checks),'preserve_b4_db':True}
    def https():
        ts=shutil.which('tailscale') or str(Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Tailscale/tailscale.exe')
        obj=json.loads(cmd(ts,'serve','status','--json'));remote=check_serve(obj);need(remote is not None,'Private listener or handlers changed')
        need(health(LOCAL)==health(remote),'Local and HTTPS health differ')
        return {'status':'PASS','private_8443':True,'public_funnel_8443':False,'health_match':True,'access_policy':'INHERITED_USER_CONFIRMED_NOT_REAUDITED'}
    def frozen():
        u9a=root/'Testing/Runs/B4_UNIFIED_U9A_R1_20261127_121749_886e3984';m=load(u9a/'DIST_SHA256.json');need(len(m)==56,'Frozen manifest count differs')
        fp=hashlib.sha256(json.dumps(m,sort_keys=True,separators=(',',':')).encode()).hexdigest();need(fp==FINGERPRINT,'Manifest fingerprint differs')
        folder=u9a/'frozen_weapp';actual={p.relative_to(folder).as_posix():sha(p) for p in folder.rglob('*') if p.is_file()};need(actual==m,'Frozen build differs')
        return {'status':'PASS','payload_files':56,'fingerprint':fp,'purpose':'B4_REFERENCE_ONLY'}
    try:
        if group('RUNNER_SELF_TEST',5,'Checking preflight predicates',selftest) and group('B5_BASELINE',15,'Checking B5 identity and four documents',baseline):
            group('FRONTEND_TOOLCHAIN',30,'Checking existing frontend toolchain',frontend)
            group('PYTHON_TOOLCHAIN',45,'Checking isolated Python dependencies',python_env)
            group('B4_REFERENCE_BUILD',55,'Checking frozen 56-file reference build',frozen)
            stack_ok=group('B4_REFERENCE_STACK',70,'Checking existing Docker ownership and isolation',stack)
            if stack_ok:group('PRIVATE_HTTPS_HEALTH',85,'Checking private HTTPS and local health only',https)
            else:results['PRIVATE_HTTPS_HEALTH']='NOT_EXECUTED_STACK_NOT_VERIFIED'
        results['B5_1B_GATE']='PASS' if not failed else 'REVIEW_REQUIRED'
    finally:
        stop.set();results.update(FAILED_GROUPS=failed,STATUS='PASS' if not failed else 'REVIEW_REQUIRED',B5_RUNTIME_CREATION='NOT_EXECUTED',DATABASE_QUERIES_BY_SCRIPT='NO',BUSINESS_WRITES='NO',CONTAINER_CHANGES='NO',SERVE_CHANGES='NO',GIT_STAGE_COMMIT_PUSH='NO',RELEASE_GATE='V1_NO_GO',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=0 if not failed else 1)
        report='===== B5.1B FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in results.items())+'\n===== END FINAL REPORT ====='
        (run/'RESULTS.json').write_text(json.dumps(results,indent=2,ensure_ascii=True),encoding='utf-8');(run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8');progress(100,'Preflight finished');print(report)
    return results['EXIT_CODE']
if __name__=='__main__':
    if '--self-test' in sys.argv: print(json.dumps(selftest(),indent=2))
    else: raise SystemExit(main())
