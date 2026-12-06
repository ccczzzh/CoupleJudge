"""B5.2D4: isolated frontend build from approved D1 snapshot. No service changes."""
import hashlib,json,os,re,shutil,subprocess,sys,tempfile,threading,time
from pathlib import Path,PurePosixPath
from datetime import datetime
from uuid import uuid4
from urllib.parse import urlsplit
D1='B5_2D1_20261127_173711_d3846b21'; D2='B5_2D2_20261127_173947_7f6493c9'; D3='B5_2D3_20261127_174353_6887baa4'
MAN='8c0b8482ee670f745c0bda3000db3089c6429e61f6240170869f7716ec9b751b'
U5='B4_UNIFIED_U5C_R1_20261127_112603_133d302e';U9='B4_UNIFIED_U9A_R1_20261127_121749_886e3984'
OLD_FP='0868263fdb577cd8151009676ce85cf0cddad10817d9c8b4e98c017fac55a609'
PORT=8444
PAGES=['pages/'+p+'/index' for p in ['index','decisions','love-bank','profile','couple-link','decision-invite','my-proposal','decision-recommendation','decision-outcome']]
VERS={'@tarojs/cli':'4.3.0','typescript':'5.9.3','webpack':'5.91.0'}
def need(v,m):
    if not v:raise RuntimeError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return sha(p.read_bytes())
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,x):
    with p.open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,sort_keys=True,ensure_ascii=True)
def fp(m):return sha(json.dumps(m,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode())
def reparse(p):return p.is_symlink() or bool(getattr(p.lstat(),'st_file_attributes',0)&0x400)
def rel(p):
    return isinstance(p,str) and bool(p) and not any(c in p for c in '\\:\0') and not PurePosixPath(p).is_absolute() and PurePosixPath(p).as_posix()==p and all(x not in ('.','..','') for x in PurePosixPath(p).parts)
def safe_file(base,k):
    need(rel(k),'Invalid relative path');p=base;need(not reparse(p),'Reparse root')
    for s in PurePosixPath(k).parts:
        p=p/s;need(not reparse(p),'Reparse path: '+k)
    need(p.is_file(),'Missing file: '+k);return p
def manifest(p):
    need(p.is_dir() and not reparse(p),'Invalid manifest directory');m={}
    for d,dirs,files in os.walk(p,followlinks=False):
        for n in dirs+files:need(not reparse(Path(d)/n),'Reparse in manifest')
        for n in files:
            q=Path(d)/n;m[q.relative_to(p).as_posix()]=digest(q)
    return m
def endpoint(v):
    u=urlsplit(v)
    need(u.scheme=='https' and u.hostname and re.fullmatch(r'[a-z0-9.-]+\.ts\.net',u.hostname) and u.port==8443 and not u.username and not u.password and u.path in ('','/') and not u.query and not u.fragment,'Invalid B4 reference HTTPS endpoint')
    return 'https://'+u.hostname+':'+str(PORT)
def env_url(s):
    vals=re.findall(r'^\s*TARO_APP_API_BASE_URL\s*=\s*([^\r\n]+)',s,re.M)
    need(len(vals)==1,'Expected exactly one reference API endpoint');return vals[0].strip().strip('"\'')
def dep_manifest(m):
    if isinstance(m,dict) and isinstance(m.get('files'),dict):m=m['files']
    need(isinstance(m,dict) and len(m)==48132,'Unexpected approved dependency manifest count')
    out={}
    for k,v in m.items():
        k=k.removeprefix('node_modules/') if isinstance(k,str) else k
        if isinstance(v,dict):v=v.get('sha256')
        need(rel(k) and isinstance(v,str) and re.fullmatch('[0-9a-f]{64}',v) and k not in out,'Invalid dependency manifest entry');out[k]=v
    return out
def validate_payload(p,new,old,appid):
    m=manifest(p);app=load(p/'app.json');cfg=load(p/'project.config.json');checks={}
    checks['PAGES']=app.get('pages')==PAGES
    checks['PAGE_FILES']=all(x+ext in m for x in PAGES for ext in ('.js','.json','.wxml'))
    tabs=app.get('tabBar',{}).get('list',[]);icons=[x.get(k) for x in tabs for k in ('iconPath','selectedIconPath')]
    checks['TAB_ICONS']=len(icons)==8 and len(set(icons))==8 and all(i in m for i in icons)
    checks['APPID']=cfg.get('appid')==appid
    checks['URL_CHECK']=cfg.get('setting',{}).get('urlCheck') is True
    checks['NO_PRIVATE_CONFIG']=not any(PurePosixPath(k).name=='project.private.config.json' for k in m)
    js=[(p/k).read_bytes() for k in m if k.endswith('.js')]
    checks['B5_ENDPOINT']=sum(new.encode() in b for b in js)==1
    checks['NO_B4_ENDPOINT']=all(old.encode() not in b for b in js)
    checks['NO_UNRESOLVED_ENV']=all(b'process.env.TARO_APP_API_BASE_URL' not in b for b in js)
    checks['IDENTITY_HEADER']=any(b'X-CJ-Expected-User-Id' in b for b in js)
    checks['PROBE_HEADER']=any(b'X-CJ-Relationship-Probe' in b for b in js)
    checks['NO_SECRET_FILE']=not any(PurePosixPath(k).name.lower().startswith('.env') or k.lower().endswith(('.pem','.key','.pfx','.sqlite','.db')) for k in m)
    return m,checks

def selftest():
    old='https://fixture.example.ts.net:8443';new=endpoint(old);a='wx1234567890abcdef';checks={'ENDPOINT':new=='https://fixture.example.ts.net:8444','ENV_PARSE':env_url('TARO_APP_API_BASE_URL="'+old+'"\n')==old,'RELATIVE':rel('src/a.ts'),'PATH_REJECT':all(not rel(k) for k in ('../x','a/../x','/x','a\\b','C:/a'))}
    for key,v in [('PUBLIC','https://example.com:8443'),('OTHER_PORT','https://fixture.example.ts.net:443'),('USERINFO','https://x@fixture.example.ts.net:8443'),('QUERY',old+'?x=1')]:
        try:endpoint(v);checks[key]=False
        except RuntimeError:checks[key]=True
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);tabs=[]
        for i in range(4):
            tab={}
            for k in ('iconPath','selectedIconPath'):
                n=f'icon{i}-{k}.png';(p/n).write_bytes(b'fixture');tab[k]=n
            tabs.append(tab)
        for x in PAGES:
            for ext in ('.js','.json','.wxml'):
                q=p/(x+ext);q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b'fixture')
        save(p/'app.json',{'pages':PAGES,'tabBar':{'list':tabs}});save(p/'project.config.json',{'appid':a,'setting':{'urlCheck':True}})
        (p/'app.js').write_text(new+' X-CJ-Expected-User-Id X-CJ-Relationship-Probe')
        m,c=validate_payload(p,new,old,a);checks['PAYLOAD_ACCEPT']=all(c.values());checks['MANIFEST']=len(m)==38 and fp(m)==fp(dict(reversed(list(m.items()))))
        (p/'app.js').write_text(old+' X-CJ-Expected-User-Id');_,c=validate_payload(p,new,old,a);checks['WRONG_ENDPOINT_REJECT']=not c['B5_ENDPOINT'] and not c['NO_B4_ENDPOINT'];checks['MISSING_PROBE_REJECT']=not c['PROBE_HEADER']
    need(all(checks.values()),'Self-test failed: '+','.join(k for k,v in checks.items() if not v));return checks

def main():
    root=Path.cwd().resolve();runs=root/'Testing/Runs';run=runs/('B5_2D4_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]);run.mkdir(parents=True,exist_ok=False);build=run/'frontend';stage=root/'Development/Stage'/D1;ref=runs/U5/'frontend';freeze=run/'frozen_weapp';start=time.monotonic();stop=threading.Event();lock=threading.Lock();state=[0,'Starting'];r={'STATUS':'FAIL','B5_2D4_GATE':'FAIL'}
    def progress(p,msg):
        with lock:
            state[:]=[p,msg];n=p*30//100;print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {msg} | {time.monotonic()-start:.1f}s",flush=True)
    def pulse():
        while not stop.wait(5):progress(*state)
    threading.Thread(target=pulse,daemon=True).start()
    # Deliberately strip ambient Node/Taro, credential, proxy and npm variables.
    allow={'PATH','SYSTEMROOT','WINDIR','COMSPEC','PATHEXT','SYSTEMDRIVE','OS','USERPROFILE','APPDATA','LOCALAPPDATA','TEMP','TMP','HOME','PROGRAMFILES','PROGRAMFILES(X86)','PROGRAMDATA','PROCESSOR_ARCHITECTURE','NUMBER_OF_PROCESSORS'}
    env={k:v for k,v in os.environ.items() if k.upper() in allow}
    def command(args,log,timeout):
        with (run/log).open('xb') as f:
            p=subprocess.run(list(map(str,args)),cwd=build,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
        need(p.returncode==0,log+' failed, exit='+str(p.returncode))
    try:
        progress(5,'Checking build predicates');r['SELF_TEST']=selftest()
        progress(12,'Checking D1 and D3 evidence');mp=runs/D1/'B5_RUNTIME_SOURCE_SHA256.json';need(digest(mp)==MAN,'D1 manifest mismatch');source=load(mp);need(len(source)==140,'D1 source count');d3=load(runs/D3/'RESULTS.json');gate=load(runs/D3/'B5_2D3_GATE.json');need(d3.get('B5_2D3_GATE')=='PASS' and d3.get('CHECKS_PASSED')==d3.get('CHECKS_EXECUTED')==105 and gate.get('status')=='PASS' and gate.get('source_manifest_sha256')==MAN and gate.get('stack_run')==D2 and gate.get('release_gate')=='V1_NO_GO' and gate.get('synthetic_only') is True,'D3 gate mismatch')
        front={k.removeprefix('frontend/'):v for k,v in source.items() if k.startswith('frontend/')};need(len(front)==47,'Frontend count');need(all(digest(safe_file(stage/'frontend',k))==v for k,v in front.items()),'D1 frontend changed')
        progress(20,'Preparing fresh frontend and explicit B5 endpoint');build.mkdir();old=env_url((ref/'.env.production').read_text(encoding='utf-8-sig'));new=endpoint(old);old=old.rstrip('/');cfg=load(ref/'project.config.json');appid=cfg.get('appid');need(isinstance(appid,str) and re.fullmatch('wx[0-9a-fA-F]{16}',appid) and cfg.get('setting',{}).get('urlCheck') is True,'Reference AppID or domain setting invalid')
        oldm=load(runs/U9/'DIST_SHA256.json');need(len(oldm)==56 and fp(oldm)==OLD_FP,'B4 reference fingerprint mismatch');need(load(runs/U9/'frozen_weapp/project.config.json').get('appid')==appid,'Reference AppID mismatch')
        for k,v in front.items():
            p=build/k;p.parent.mkdir(parents=True,exist_ok=True);data=safe_file(stage/'frontend',k).read_bytes();need(sha(data)==v,'Source changed: '+k);p.write_bytes(data)
        (build/'.env.production').write_bytes(('TARO_APP_API_BASE_URL='+new+'\n').encode());save(build/'project.config.json',{'appid':appid,'projectname':'btwn-b5-isolated-test','compileType':'miniprogram','miniprogramRoot':'dist/','setting':{'urlCheck':True}})
        build_inputs=manifest(build);need(len(build_inputs)==49,'Unexpected input files');save(run/'BUILD_INPUT_SHA256.json',build_inputs)
        node=shutil.which('node');need(node,'Node missing');v=subprocess.run([node,'--version'],env=env,capture_output=True,timeout=10);need(v.returncode==0 and v.stdout.strip()==b'v24.22.0','Node version changed');need(digest(ref/'package-lock.json')==front['package-lock.json'],'Dependency lock differs')
        progress(28,'Copying only approved dependency files into fresh build');deps=dep_manifest(load(runs/U5/'DEPENDENCY_MANIFEST.json'));dst=build/'node_modules';dst.mkdir();src=ref/'node_modules';total=len(deps)
        for i,(k,h) in enumerate(sorted(deps.items()),1):
            q=safe_file(src,k);p=dst/k;p.parent.mkdir(parents=True,exist_ok=True);data=q.read_bytes();need(sha(data)==h,'Approved dependency differs: '+k);p.write_bytes(data);need(digest(p)==h,'Copied dependency differs: '+k)
            if i%4000==0 or i==total:progress(28+int(32*i/total),f'Dependency files {i}/{total}')
        need({k:load(dst/k/'package.json')['version'] for k in VERS}==VERS,'Dependency version mismatch');r['DEPENDENCIES']=f'{total}/{total} PASS';r['FRONTEND_SOURCE']='47/47 PASS';env.update(TARO_APP_API_BASE_URL=new,NODE_ENV='production')
        progress(65,'Running full TypeScript noEmit check');command([node,dst/'typescript/bin/tsc','--noEmit','--pretty','false','-p',build/'tsconfig.json'],'TYPESCRIPT.log',120);r['TYPESCRIPT']='PASS_NO_EMIT'
        progress(75,'Building actual WeChat mini-program with Taro production mode');need(not (build/'dist').exists(),'Existing dist forbidden');command([node,dst/'@tarojs/cli/bin/taro','build','--type','weapp','--env','production','--mode','production'],'TARO_BUILD.log',240);r['TARO_BUILD']='PASS'
        progress(88,'Checking compiled endpoint, protocol markers, pages and icons');m,c=validate_payload(build/'dist',new,old,appid);r['PAYLOAD_CHECKS']=c;need(all(c.values()),'Compiled payload check failed: '+','.join(k for k,v in c.items() if not v));shutil.copytree(build/'dist',freeze);need(manifest(freeze)==m,'Frozen payload differs');save(run/'DIST_SHA256.json',m)
        progress(96,'Verifying build inputs and frozen B4 reference remain unchanged');need(all(digest(safe_file(build,k))==v for k,v in build_inputs.items()),'Build input changed');need(all(digest(safe_file(stage/'frontend',k))==v for k,v in front.items()),'D1 source changed');need(manifest(runs/U9/'frozen_weapp')==oldm,'B4 frozen payload changed');save(run/'B5_BUILD_GATE.json',{'status':'PASS','source_manifest_sha256':MAN,'stack_run':D2,'protocol_run':D3,'frozen_path':str(freeze),'payload_files':len(m),'fingerprint':fp(m),'planned_https_port':PORT,'planned_https_origin':new,'https_configured':False,'release_gate':'V1_NO_GO'});r.update(STATUS='PASS',B5_2D4_GATE='PASS',DIST_FILES=len(m),DIST_FINGERPRINT=fp(m),FROZEN_PATH=str(freeze),B4_REFERENCE_UNCHANGED='PASS',NEXT='B5.2D5 private HTTPS and WeChat configuration')
    except Exception as e:r.update(ERROR_TYPE=type(e).__name__,ERROR=str(e) if isinstance(e,RuntimeError) else 'Unexpected filesystem or command error; see local logs')
    finally:
        stop.set();r.update(PLANNED_HTTPS_PORT=PORT,HTTPS_CONFIGURED='NO',DEPENDENCY_INSTALL='NO',DATABASE_ACCESSED='NO',CONTAINERS_MODIFIED='NO',TAILSCALE_MODIFIED='NO',REAL_WECHAT_LOGIN='NO',GIT_STAGE_COMMIT_PUSH='NO',RELEASE_GATE='V1_NO_GO',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=0 if r['STATUS']=='PASS' else 1);save(run/'RESULTS.json',r);report='===== B5.2D4 FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in r.items())+'\n===== END FINAL REPORT =====';(run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8');progress(100,'Build acceptance finished');print(report,flush=True)
    return r['EXIT_CODE']
if __name__=='__main__':
    if '--self-test' in sys.argv:print(json.dumps(selftest()))
    else:raise SystemExit(main())
