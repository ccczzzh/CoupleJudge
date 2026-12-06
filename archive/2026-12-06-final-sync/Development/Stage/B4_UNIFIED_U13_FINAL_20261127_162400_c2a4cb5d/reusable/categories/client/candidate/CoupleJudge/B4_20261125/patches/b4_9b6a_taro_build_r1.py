"""B4.9B6A: isolated real Taro build, no production changes or DB access."""
import hashlib, json, os, shutil, subprocess, sys, traceback, importlib.util, base64
from pathlib import Path
from datetime import datetime
from uuid import uuid4

CHAINS = {
 'protocol': ('B4_9B3A_PROTOCOL_R2_20261125_223731_1860ad59','b4_9b3a_protocol_r2.py','d489870742492f11319e2ce126c80b7c287db3db8cc126790c0c14ffcec2226e'),
 'api': ('B4_9B3B_CLIENT_API_R1_20261125_224126_53fb1392','b4_9b3b_client_api_r1.py','8c7d1ece1412f9abdf3e03a3cc8589307bac96d89259902d7006499a0734051a'),
 'page': ('B4_9B4_PAGE_PRIVACY_R1_20261125_224619_342d7c4c','b4_9b4_page_privacy_r1.py','88b0f7dfa6e711ab844de621804fc18ef97b4ffa6a0ec341f6e0f8d25f4a784e'),
 'unlink': ('B4_9B5_UNLINK_UI_R1_20261125_225009_f9078e24','b4_9b5_unlink_ui_r1.py','71f278476d7bda8bf5dc8c699beac0dab6d9b2cdc52de7011dbb4de7cd15530e'),
 'proxy': ('B4_9B2_PROXY_R1_20261125_222951_768c337f','b4_9b2_proxy_r1.py','a323d929f907776f5d653fc70662c9d57fc13400960eddc0fba6a0a1ee8a5d3a')}
ASSETS = ['src/assets/couplejudge-logo.png'] + ['src/assets/tabbar/'+p+'-'+s+'.png' for p in ('home','decisions','love-bank','profile') for s in ('off','on')]
PAGES = ['index','decisions','love-bank','profile','couple-link','decision-invite','my-proposal','decision-recommendation','decision-outcome']
TEST_URL = 'http://127.0.0.1:18000'

def need(ok,msg):
    if not ok: raise RuntimeError('STOP: '+msg)
def say(s): print(s,flush=True)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(b): return hashlib.sha256(b).hexdigest()
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def manifest(p):
    need(p.is_dir(),'missing '+str(p));return {f.relative_to(p).as_posix():sha(f) for f in p.rglob('*') if f.is_file()}
def load(p):
    spec=importlib.util.spec_from_file_location('verified_'+p.stem,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def patched(m):return {k:digest(base64.b64decode(v,validate=True)) for k,v in m.PATCH.items()}
def expected_front(mods):
    p=mods['protocol'];out={k.removeprefix('frontend/'):v for k,v in p.FRONTEND_BEFORE.items()};out['src/services/relationship-privacy.ts']=digest(base64.b64decode(p.CORE,validate=True))
    for k in ('api','page','unlink'):out.update(patched(mods[k]))
    return out

def copy_resources(source,build):
    hashes={}
    for rel in ASSETS+['package-lock.json']:
        p=source/rel;need(p.is_file() and p.resolve().is_relative_to(source.resolve()),'missing or external resource '+rel)
        if rel.endswith('.png'):need(p.read_bytes()[:8]==b'\x89PNG\r\n\x1a\n','invalid PNG '+rel)
        if rel=='package-lock.json':need(isinstance(read(p),dict),'invalid lockfile')
        q=build/rel;need(not q.exists(),'resource collision '+rel);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q);hashes[rel]=sha(p);need(sha(q)==hashes[rel],'resource copy mismatch '+rel)
    return hashes

def command(args,env,build,log,timeout):
    say('RUN: '+log.name)
    with log.open('wb') as f:
        result=subprocess.run([str(x) for x in args],cwd=build,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=timeout)
    say('EXIT: '+str(result.returncode)+' LOG: '+str(log))
    if result.returncode:
        say(log.read_text(encoding='utf-8',errors='replace')[-14000:])
    return result.returncode

def validate_dist(dist):
    a=read(dist/'app.json');need(a.get('pages')==['pages/'+p+'/index' for p in PAGES],'unexpected built route registry')
    for p in PAGES:
        for ext in ('js','json','wxml'):
            f=dist/'pages'/p/('index.'+ext);need(f.is_file() and f.stat().st_size>0,'missing compiled page '+p+'/'+ext)
    need((dist/'app.js').is_file(),'missing app.js')
    for rel in ASSETS[1:]:need((dist/rel.removeprefix('src/')).is_file(),'missing compiled tab icon '+rel)
    js=[p for p in dist.rglob('*.js') if p.is_file()]
    need(any(TEST_URL.encode() in p.read_bytes() for p in js),'isolated test endpoint not embedded')
    need(any(b'/couples/unlink' in p.read_bytes() for p in js),'unlink code absent from bundle')
    return manifest(dist)

def main():
    need(len(sys.argv)==2,'usage: script root');root=Path(sys.argv[1]).resolve(strict=True);need(root.drive.upper()=='E:','E drive required')
    def git(*args):return subprocess.check_output(['git','-C',str(root),*args],text=True,timeout=30).strip()
    need(Path(git('rev-parse','--show-toplevel')).resolve()==root,'Git root mismatch');exclude=Path(git('rev-parse','--path-format=absolute','--git-path','info/exclude'))
    mods={}
    for k,(stage,name,expected) in CHAINS.items():
        p=root/'Testing/Runs'/stage/name;need(sha(p)==expected,'previous script hash '+k);mods[k]=load(p)
    stage=CHAINS['unlink'][0];source=root/'Development/Stage'/stage;evidence=root/'Testing/Runs'/stage
    gate=read(evidence/'b4_9b5_result.json');need(all(gate.get(k) is True for k in ('unlink_ui_fixture_tested','page_privacy_fixture_tested','client_api_regression_fixture_tested','client_ui_cleanup_fixture_tested','unlink_ui_wired','backend_unchanged','source_unchanged','candidate_unchanged')) and gate.get('release_status')=='V1_NO_GO','previous UI gate')
    front=manifest(source/'frontend');back=manifest(source/'backend');dep=manifest(source/'deployment');p=mods['protocol'];proxy=root/'Development/Stage'/CHAINS['proxy'][0]
    need(front==expected_front(mods)==read(source/'frontend_manifest.json'),'exact frontend manifest mismatch')
    expected_back=read(proxy/'candidate_manifest.json');expected_back.update({k:digest(base64.b64decode(v,validate=True)) for k,v in p.BACKEND_PATCH.items()})
    need(back==expected_back==read(source/'candidate_manifest.json'),'backend manifest mismatch');need(dep==read(proxy/'deployment_manifest.json')==read(source/'deployment_manifest.json'),'deployment manifest mismatch')
    for k,v in p.FRONTEND_BEFORE.items():need(sha(root/k)==v,'working source changed '+k)
    say('PASS: B4_9B5_EXACT_CANDIDATE_AND_PREVIOUS_GATE_VERIFIED')
    node=shutil.which('node');need(node,'Node missing');original=root/'frontend';deps=original/'node_modules';need(deps.is_dir(),'existing node_modules missing')
    need((deps/'typescript/bin/tsc').is_file() and (deps/'@tarojs/cli/package.json').is_file(),'Taro or TypeScript missing')
    # Copy rather than link dependencies, to avoid compiler writes in working tree.
    size=0
    for d,dirs,files in os.walk(deps,followlinks=False):
        for n in dirs+files:
            f=Path(d)/n;st=f.lstat();need(not f.is_symlink() and not (getattr(st,'st_file_attributes',0)&0x400),'dependency contains a reparse point: '+str(f.relative_to(deps)))
            if n in files:size+=st.st_size
    need(shutil.disk_usage(root).free>size+1024**3,'insufficient E drive space for isolated build')
    run=root/'Testing/Runs'/('B4_9B6A_TARO_BUILD_R1_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]);rel=run.relative_to(root).as_posix();need(not git('ls-files','--',rel),'tracked test path')
    with exclude.open('a',encoding='ascii') as f:f.write('\n/'+rel+'/\n')
    need(subprocess.run(['git','-C',str(root),'check-ignore','--no-index','-q','--',rel+'/probe']).returncode==0,'Git exclusion');run.mkdir(parents=True,exist_ok=False)
    say('TEST_DIRECTORY: '+str(run));shutil.copy2(__file__,run/Path(__file__).name)
    build=run/'frontend';shutil.copytree(source/'frontend',build);need(manifest(build)==front,'candidate copy mismatch')
    resources=copy_resources(original,build);(run/'resource_manifest.json').write_text(json.dumps(resources,indent=2))
    (build/'.env.production').write_text('TARO_APP_API_BASE_URL='+TEST_URL+'\nTARO_APP_ID=touristappid\n',encoding='ascii')
    (build/'project.config.json').write_text(json.dumps({'appid':'touristappid','projectname':'cj-local-validation','compileType':'miniprogram','miniprogramRoot':'dist/','setting':{'urlCheck':True}},indent=2),encoding='ascii')
    say('PASS: EXACT_FRONTEND_AND_REQUIRED_RESOURCES_COPIED')
    say('COPYING_EXISTING_DEPENDENCIES_BYTES: '+str(size));shutil.copytree(deps,build/'node_modules')
    local=build/'node_modules';taro=read(local/'@tarojs/cli/package.json');ts=read(local/'typescript/package.json');need(taro.get('version')=='4.3.0','unexpected Taro version')
    bin=taro.get('bin');entry=bin.get('taro') if isinstance(bin,dict) else bin;need(isinstance(entry,str),'Taro bin unavailable');cli=(local/'@tarojs/cli'/entry).resolve();need(cli.is_file() and cli.is_relative_to(local.resolve()),'invalid Taro entry')
    tmp=run/'tmp';tmp.mkdir();env={k:v for k,v in os.environ.items() if k.upper() in ('PATH','SYSTEMROOT','WINDIR','COMSPEC','PATHEXT','SYSTEMDRIVE','NUMBER_OF_PROCESSORS','PROCESSOR_ARCHITECTURE','OS')}
    env.update({'TEMP':str(tmp),'TMP':str(tmp),'HOME':str(tmp),'USERPROFILE':str(tmp),'APPDATA':str(tmp),'LOCALAPPDATA':str(tmp),'NODE_ENV':'production','TARO_ENV':'weapp','TARO_APP_API_BASE_URL':TEST_URL,'TARO_APP_ID':'touristappid','CI':'true','npm_config_offline':'true'})
    report=dict(full_taro_build_tested=False,real_typescript_passed=False,dist_verified=False,source_unchanged=False,candidate_unchanged=False,client_ui_cleanup_tested=False,terminal_http_headers_tested=False,nonterminal_http_headers_tested=False,external_network_tested=False,production_source_modified=False,release_status='V1_NO_GO',taro_version=taro['version'],typescript_version=ts['version'],test_endpoint=TEST_URL)
    try:
        report['typescript_exit_code']=command([node,local/'typescript/bin/tsc','--noEmit','--project',build/'tsconfig.json'],env,build,run/'typescript.log',180)
        report['real_typescript_passed']=report['typescript_exit_code']==0
        if report['real_typescript_passed']:say('PASS: REAL_TARO_TYPESCRIPT_NO_EMIT')
        report['taro_exit_code']=command([node,cli,'build','--type','weapp'],env,build,run/'taro_build.log',600)
        report['full_taro_build_tested']=report['taro_exit_code']==0
        if report['full_taro_build_tested']:
            dm=validate_dist(build/'dist');(run/'dist_manifest.json').write_text(json.dumps(dm,indent=2));report['dist_verified']=True;say('PASS: REAL_TARO_WEAPP_DIST_NINE_PAGES_AND_LOCAL_ENDPOINT')
    finally:
        report['source_unchanged']=all(sha(root/k)==v for k,v in p.FRONTEND_BEFORE.items()) and all(sha(original/k)==v for k,v in resources.items())
        report['candidate_unchanged']=manifest(source/'frontend')==front and manifest(source/'backend')==back and manifest(source/'deployment')==dep
        (run/'b4_9b6a_result.json').write_text(json.dumps(report,indent=2));say(json.dumps(report,indent=2))
    need(all(report[k] for k in ('real_typescript_passed','full_taro_build_tested','dist_verified','source_unchanged','candidate_unchanged')),'real Taro build gate incomplete; inspect logs')
    say('PASS: B4_9B6A_REAL_TARO_BUILD_GATE');say('G02_S2_P0_OPEN');say('V1_NO_GO')
if __name__=='__main__':
    try:main()
    except Exception as e:
        for f in traceback.extract_tb(e.__traceback__):say(f'TRACE_LOCATION: {Path(f.filename).name}:{f.lineno} in {f.name}')
        say(str(e) if isinstance(e,RuntimeError) and str(e).startswith('STOP:') else 'STOP: '+type(e).__name__);sys.exit(2)
