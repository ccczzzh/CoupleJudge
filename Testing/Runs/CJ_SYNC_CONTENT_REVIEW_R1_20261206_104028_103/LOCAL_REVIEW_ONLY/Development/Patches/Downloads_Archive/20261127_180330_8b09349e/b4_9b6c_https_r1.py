"""B4.9B6C: exact candidate Docker build and loopback TLS proxy integration.
Only synthetic data, no production migrations, no real WeChat exchange, no public HTTPS.
"""
RUN='B4_9B6A_TARO_BUILD_R1_20261125_225159_e49c392f'
RESUME='Resume_R2_20261125_231350_d17c13c2'
import hashlib,base64,importlib.util,json,os,shutil,ssl,subprocess,sys,time,traceback
from pathlib import Path
from datetime import datetime,timezone,timedelta
from uuid import UUID,uuid4

def need(ok,msg):
    if not ok:raise RuntimeError('STOP: '+msg)
def say(msg):print(msg,flush=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def load(p,h):
    need(sha(p)==h,'runner hash '+p.name);spec=importlib.util.spec_from_file_location('verified_'+p.stem,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def docker(*args,timeout=60,env=None,check=True):
    r=subprocess.run(['docker',*map(str,args)],capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=timeout,env=env)
    if check:need(r.returncode==0,'docker '+args[0]+' failed; inspect isolated evidence')
    return r

def d(*args,**kw):return docker(*args,**kw).stdout.strip()
def openssl_path():
    path=shutil.which('openssl')
    if path:return path
    git=shutil.which('git')
    if git:
        for parent in Path(git).resolve().parents:
            p=parent/'usr/bin/openssl.exe'
            if p.is_file():return str(p)
    raise RuntimeError('STOP: OpenSSL not found (Git for Windows usr/bin/openssl.exe is sufficient)')

def make_tls(run,config):
    # Local TLS only. Self-signed CA/server certificate trusted exclusively by test client.
    cert=run/'test_tls.crt';key=run/'test_tls.key';conf=run/'nginx.tls.conf'
    exe=openssl_path();env=dict(os.environ)
    cmd=[exe,'req','-x509','-newkey','rsa:2048','-nodes','-sha256','-days','2','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost,IP:127.0.0.1','-addext','extendedKeyUsage=serverAuth','-keyout',str(key),'-out',str(cert)]
    # Passing argv directly avoids MSYS shell argument conversion.
    r=subprocess.run(cmd,cwd=run,env=env,capture_output=True,timeout=60);need(r.returncode==0 and key.is_file() and cert.is_file(),'test certificate generation failed')
    need(config.count('listen 8080;')==1,'proxy listener mismatch')
    text=config.replace('listen 8080;', 'listen 8443 ssl;\n        ssl_certificate /etc/nginx/test_tls.crt;\n        ssl_certificate_key /etc/nginx/test_tls.key;\n        ssl_protocols TLSv1.2 TLSv1.3;\n        ssl_session_tickets off;')
    conf.write_bytes(text.encode('utf-8'));ctx=ssl.create_default_context(cafile=str(cert));ctx.minimum_version=ssl.TLSVersion.TLSv1_2
    need(ctx.check_hostname and ctx.verify_mode==ssl.CERT_REQUIRED,'TLS verification disabled');return cert,key,conf,ctx

def build_image(b,run,nonce,report):
    tag='couplejudge-b4-9b6c-test:'+nonce[:16];iid=run/'backend_image_id.txt'
    need(not iid.exists(),'image evidence exists');need(docker('image','inspect',tag,check=False).returncode!=0,'test image tag already exists')
    say('RUN: Docker backend image build (existing candidate Dockerfile; dependency downloads may be required)')
    log=run/'docker_build.log';start=time.monotonic()
    with log.open('wb') as f:
        p=subprocess.Popen(['docker','build','--progress=plain','--label','btwn.b4.tls='+nonce,'--iidfile',str(iid),'-t',tag,'-f',str(b/'Dockerfile.supervised-candidate'),str(b)],stdout=f,stderr=subprocess.STDOUT)
        try:
            while True:
                try:p.wait(timeout=10);break
                except subprocess.TimeoutExpired:
                    elapsed=int(time.monotonic()-start);say(f'DOCKER_BUILD_RUNNING: {elapsed}s LOG_BYTES: {log.stat().st_size}')
                    need(elapsed<1200,'Docker build timeout; inspect owned build evidence')
        finally:
            if p.poll() is None:p.kill();p.wait(timeout=10)
    need(p.returncode==0 and iid.is_file(),'Docker build failed; see docker_build.log');image=iid.read_text().strip();need(image.startswith('sha256:') and len(image)==71,'invalid backend image ID')
    info=json.loads(d('image','inspect',tag))[0];need(info['Id'].startswith('sha256:') and info['Config']['Labels'].get('btwn.b4.tls')==nonce,'image ownership mismatch');need(info['Config']['User']=='appuser' and info['Config']['Cmd']==['python','-m','app.supervised_entry','--port','8000'],'unexpected deployment entry or user')
    image=info['Id'];report['backend_image_built']=True;report['backend_image_id']=image;report['backend_image_tag']=tag;say('PASS: EXACT_SUPERVISED_DOCKER_IMAGE_BUILT');return image

def exercise(engine,b,migrate,run,config,nginx,proxy,nonce,image,report,tls):
    import httpx
    from sqlalchemy.orm import sessionmaker
    from app.models import User,AuthSession,Couple,CurrentCoupleMembership
    from app.services.g01_mysql_unlink_scope_stage_v1 import mysql_unlink_write_scope
    from app.services.couple_unlink import safety_exit
    need(engine.url.host=='127.0.0.1' and engine.url.database=='btwn_b4_synthetic','not owned test DB')
    migrate(engine,b);factory=sessionmaker(bind=engine,autoflush=False,expire_on_commit=False)
    users={a:UUID(int=i) for i,a in enumerate(('a','b','c'),1)};tokens={a:uuid4().hex+uuid4().hex[:11] for a in users};now=datetime.now(timezone.utc).replace(tzinfo=None)
    with factory.begin() as db:
        for a,u in users.items():db.add(User(user_id=u,user_name='synthetic',wechat_openid='b49b6c-'+a,role='user',is_couple_linked=False,long_distance=False))
        db.flush()
        for a,u in users.items():db.add(AuthSession(user_id=u,token_hash=hashlib.sha256(tokens[a].encode()).hexdigest(),created_at=now,expires_at=now+timedelta(hours=1)))
    cert,key,conf,ctx=tls;name='btwn-b4-tls-'+nonce[:12];net=None;containers={};attached=False
    (run/'tls_ownership_plan.json').write_text(json.dumps({'nonce':nonce,'network':name,'backend':name+'-api','proxy':name+'-proxy','backend_image':image,'nginx_image':nginx},indent=2));owned=read(run/'owned_container.json');dbinfo=json.loads(d('inspect',owned['id']))[0]
    need(dbinfo['Id']==owned['id'] and dbinfo['Name']=='/'+owned['name'] and dbinfo['Image']==owned['image'] and dbinfo['Config']['Labels'].get('btwn.b4.nonce')==owned['label'].split('=',1)[1],'DB ownership mismatch')
    def container_info(n,i,img):
        info=json.loads(d('inspect',i))[0];need(info['Id']==i and info['Name']=='/'+n and info['Image']==img and info['Config']['Labels'].get('btwn.b4.tls')==nonce,'container ownership mismatch');return info
    def create(n,img,args,env=None):
        # Create then start; track container before any subsequent operation.
        need(docker('inspect',n,check=False).returncode!=0,'container name collision');i=d('create','--pull=never','--name',n,'--label','btwn.b4.tls='+nonce,*args,img,env=env);containers[n]=(i,img);container_info(n,i,img);d('start',i);return i
    def no_publish(info):return not any(info['NetworkSettings']['Ports'].values())
    try:
        need(docker('network','inspect',name,check=False).returncode!=0,'network name collision')
        net=d('network','create','--driver','bridge','--label','btwn.b4.tls='+nonce,name)
        d('network','connect','--alias','cj-test-db',net,owned['id']);attached=True
        env=dict(os.environ);env['COUPLEJUDGE_DATABASE_URL']=engine.url.set(host='cj-test-db',port=3306).render_as_string(hide_password=False)
        api_name=name+'-api';api=create(api_name,image,['--network',net,'--network-alias','couplejudge-backend','--env','COUPLEJUDGE_DATABASE_URL','--memory','768m','--pids-limit','128'],env)
        need(no_publish(container_info(api_name,api,image)),'backend port published');say('PASS: BACKEND_CONTAINER_NO_PUBLISHED_PORT')
        # Verify application content inside the actual built image, not only host context.
        hashcode='import pathlib,hashlib,json;root=pathlib.Path("/app/app");print(json.dumps({"app/"+p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob("*") if p.is_file()}))'
        actual=json.loads(d('exec',api,'python','-B','-c',hashcode));expected={'app/'+p.relative_to(b/'app').as_posix():sha(p) for p in (b/'app').rglob('*') if p.is_file()};need(actual==expected,'image application manifest mismatch')
        (run/'image_app_manifest.json').write_text(json.dumps(actual,indent=2));(run/'image_pip_freeze.txt').write_text(d('exec',api,'python','-m','pip','freeze'),encoding='utf-8');say('PASS: DOCKER_IMAGE_APPLICATION_HASHES_AND_RUNTIME_DEPENDENCIES_RECORDED')
        # Wait for actual Uvicorn health INSIDE its container, not an exposed port.
        health='import urllib.request;assert urllib.request.urlopen("http://127.0.0.1:8000/health",timeout=2).status==200'
        deadline=time.monotonic()+60
        while docker('exec',api,'python','-c',health,check=False,timeout=10).returncode!=0:
            need(time.monotonic()<deadline,'backend startup timeout; inspect isolated container');time.sleep(.5)
        logs=d('logs',api);need('SUPERVISED_WORKER_PID:' in logs,'supervisor did not start');say('PASS: LINUX_CONTAINER_SUPERVISED_UVICORN_HEALTH')
        prox_name=name+'-proxy'
        mounts=[]
        for p,target in [(conf,'/etc/nginx/nginx.conf'),(cert,'/etc/nginx/test_tls.crt'),(key,'/etc/nginx/test_tls.key')]:mounts+=['--mount',f'type=bind,source={p},target={target},readonly']
        # Official image's standard CMD is nginx -g daemon off; entrypoint is bypassed for exact config.
        need(docker('inspect',prox_name,check=False).returncode!=0,'proxy name collision')
        px=d('create','--pull=never','--name',prox_name,'--label','btwn.b4.tls='+nonce,'--network',net,'--publish','127.0.0.1::8443',*mounts,'--entrypoint','nginx',nginx,'-g','daemon off;');containers[prox_name]=(px,nginx);container_info(prox_name,px,nginx);d('start',px)
        cfg=d('exec',px,'nginx','-T');(run/'nginx_effective_config.txt').write_text(cfg,encoding='utf-8')
        for x in ('listen 8443 ssl;','ssl_protocols TLSv1.2 TLSv1.3;','proxy_cache off;','proxy_buffering off;','proxy_request_buffering off;','proxy_next_upstream off;','proxy_max_temp_file_size 0;'):need(x in cfg,'missing nginx policy '+x)
        info=container_info(prox_name,px,nginx);maps=info['NetworkSettings']['Ports'];need(all(not v for k,v in maps.items() if k!='8443/tcp'),'unexpected proxy published port');port=maps['8443/tcp'];need(len(port)==1 and port[0]['HostIp']=='127.0.0.1','proxy not loopback only');url='https://127.0.0.1:'+port[0]['HostPort']
        report['tls_test_endpoint']=url
        with httpx.Client(base_url=url,verify=ctx,trust_env=False,timeout=12) as c:
            deadline=time.monotonic()+30
            while True:
                try:
                    h=c.get('/health');need(h.status_code==200,'TLS health response');proxy.check_headers(h);break
                except httpx.TransportError:need(time.monotonic()<deadline,'TLS health timeout');time.sleep(.25)
            # The default trust store must not accept our ephemeral test cert.
            try:
                with httpx.Client(base_url=url,trust_env=False,timeout=5) as untrusted:untrusted.get('/health')
            except httpx.ConnectError as exc:need('CERTIFICATE_VERIFY_FAILED' in str(exc).upper() or 'CERTIFICATE VERIFY FAILED' in str(exc).upper(),'unexpected untrusted TLS failure')
            else:raise RuntimeError('STOP: ephemeral certificate unexpectedly trusted by default')
            say('PASS: HTTPS_CERTIFICATE_VALIDATION_AND_UNTRUSTED_CERT_REJECTED')
            def req(method,path,a=None,body=None,status=200):
                kw={'headers':{'Authorization':'Bearer '+tokens[a]} if a else {}}
                if body is not None:kw['json']=body
                r=c.request(method,'/api/v1'+path,**kw);need(r.status_code==status,f'{method} {path.split("/")[-1]} expected {status} got {r.status_code}');proxy.check_headers(r);return r
            def absent(r):need(not any(k.startswith('x-cj-') for k in r.headers),'denial leaked relationship metadata')
            def rel(r,cid):
                with factory() as db:row=db.get(Couple,UUID(cid));need(row is not None,'missing relationship');version=row.version;state=row.status
                want={'x-cj-couple-id':cid,'x-cj-relationship-version':str(version),'x-cj-relationship-status':state};need({k for k in r.headers if k.startswith('x-cj-')}==set(want),'relationship header set mismatch')
                for k,v in want.items():need(r.headers.get_list(k)==[v],'relationship header '+k)
            def bind(a,z):
                r=req('POST','/couples/invites',a,{},201);r=req('POST','/couples/invites/accept',z,{'code':r.json()['code']});cid=r.json()['couple_id'];rel(r,cid);return cid
            absent(req('GET','/couples/me',status=401));cid=bind('a','b');rel(req('GET','/couples/me','a'),cid);rel(req('GET','/couples/me','b'),cid);absent(req('GET','/couples/me','c',status=404))
            r=req('POST','/decisions','a',{'couple_id':cid,'title':'synthetic TLS fixture'},201);rel(r,cid);case=r.json()['case_id'];path='/decisions/'+case;rel(req('GET',path,'a'),cid);absent(req('GET',path,'c',status=404))
            say('PASS: HTTPS_MYSQL_AUTHORIZED_AND_FOREIGN_DENIED_NO_STORE_RELATION_HEADERS')
            # Real unlink service, not fake WeChat; no live identity exchange in deployed image.
            with factory() as db:
                with mysql_unlink_write_scope(db,users['b']):result=safety_exit(db,actor=users['b'],idempotency_key=uuid4().hex,confirm=True);need(result.status=='unlinked','unlink result')
            for a in ('a','b'):
                absent(req('GET','/couples/me',a,status=404));absent(req('GET',path,a,status=404))
            with factory() as db:need(db.get(Couple,UUID(cid)).status=='unlinked' and all(db.get(CurrentCoupleMembership,users[a]) is None for a in ('a','b')),'unlink commit mismatch')
            new=bind('a','c');need(new!=cid,'old relationship reused');rel(req('GET','/couples/me','a'),new);absent(req('GET',path,'a',status=404));absent(req('GET',path,'c',status=404))
            say('PASS: HTTPS_POST_UNLINK_AND_REBIND_OLD_RELATION_DENIED')
            req('POST','/auth/logout','a',status=204);absent(req('GET','/couples/me','a',status=401));say('PASS: HTTPS_LOGOUT_REVOKED_SESSION_DENIED')
            # Stop the actual Linux supervised container; proxy must fail closed.
            d('stop','-t','5',api,timeout=20);need(not container_info(api_name,api,image)['State']['Running'],'backend still running');r=c.get('/health');need(r.status_code in (502,503,504),'proxy did not fail closed');proxy.check_headers(r);absent(r)
            say('PASS: HTTPS_PROXY_UPSTREAM_UNAVAILABLE_NO_STORE')
        report['https_mysql_chain_tested']=True;report['tls_certificate_validation_tested']=True;report['image_application_verified']=True
    finally:
        errors=[]
        for n,(i,img) in reversed(list(containers.items())):
            try:
                container_info(n,i,img)
                if n.endswith('-api'):
                    logs=docker('logs',i,check=False);(run/'backend_container.log').write_text(logs.stdout+'\n'+logs.stderr,encoding='utf-8')
                d('rm','-f',i)
                need(docker('inspect',i,check=False).returncode!=0,'container still present')
            except Exception:errors.append('container '+n)
        if attached:
            try:d('network','disconnect',net,owned['id'])
            except Exception:errors.append('MySQL test network disconnect')
        if net:
            try:
                info=json.loads(d('network','inspect',net))[0];need(info['Id']==net and info['Name']==name and info['Labels'].get('btwn.b4.tls')==nonce and not info['Containers'],'network ownership or attachment mismatch');d('network','rm',net)
            except Exception:errors.append('network '+name)
        need(not errors and not any(x.startswith(name) for x in d('ps','-a','--format','{{.Names}}').splitlines()),'cleanup incomplete; inspect tls_ownership_plan.json: '+', '.join(errors));report['proxy_backend_network_removed']=True;say('PASS: OWNED_TLS_BACKEND_PROXY_NETWORK_REMOVED')

def main():
    need(len(sys.argv)==4,'usage: script root site vendor');root,site,vendor=[Path(x).resolve(strict=True) for x in sys.argv[1:]];need(root.drive.upper()=='E:','E drive required')
    for k in ('DATABASE_URL','COUPLEJUDGE_DATABASE_URL','SQLALCHEMY_DATABASE_URL','COUPLEJUDGE_MIGRATION_SQLITE_PATH','CJ_B4_CLI_URL','CJ_B4_CLI_RUN','CJ_B4_CLI_NONCE'):need(not os.getenv(k),'ambient DB environment '+k)
    def git(*a):return subprocess.check_output(['git','-C',str(root),*a],text=True,timeout=30).strip()
    need(Path(git('rev-parse','--show-toplevel')).resolve()==root,'Git root mismatch');exclude=Path(git('rev-parse','--path-format=absolute','--git-path','info/exclude'))
    old=root/'Testing/Runs'/RUN;ev=old/RESUME;build=old/'frontend'
    prior=root/'Testing/Runs/B4_9B6B_WIRE_R1_20261125_231645_83916462';load(prior/'b4_9b6b_wire_r1.py','7b1384d27a6317059ec5605565363568b4593b6d0eaba719720376fc20adef72');pg=read(prior/'b4_9b6b_result.json');need(all(pg.get(k) is True for k in ('mysql_wire_contract_tested','terminal_http_headers_tested','nonterminal_http_headers_tested','client_services_real_tcp_tested','container_removed','source_unchanged','candidate_unchanged','build_unchanged')) and pg.get('release_status')=='V1_NO_GO','previous wire gate')
    m=load(old/'b4_9b6a_taro_build_r1.py','95171d7e8f2343f294ae4be8eab9a0a56799846effc37a825b428faebfaedc88');resume=load(ev/'b4_9b6a_resume_r2.py','cc2643bff70f9b9476b73a54bd019467dd944344cc96872c15b5d9106d93c5d2')
    gate=read(ev/'b4_9b6a_r2_result.json');need(all(gate.get(k) is True for k in ('full_taro_build_tested','real_typescript_passed','dist_verified','source_unchanged','candidate_unchanged','build_source_verified')) and gate.get('release_status')=='V1_NO_GO' and gate.get('typescript_exit_code')==gate.get('taro_exit_code')==0,'R2 build gate')
    mods={k:load(root/'Testing/Runs'/stage/name,h) for k,(stage,name,h) in m.CHAINS.items()};source=root/'Development/Stage'/m.CHAINS['unlink'][0];proxy=root/'Development/Stage'/m.CHAINS['proxy'][0]
    front=m.expected_front(mods);back=read(proxy/'candidate_manifest.json');back.update({k:m.digest(base64.b64decode(v,validate=True)) for k,v in mods['protocol'].BACKEND_PATCH.items()});dep=read(proxy/'deployment_manifest.json')
    def candidate_ok():return front==m.manifest(source/'frontend')==read(source/'frontend_manifest.json') and back==m.manifest(source/'backend')==read(source/'candidate_manifest.json') and dep==m.manifest(source/'deployment')==read(source/'deployment_manifest.json')
    need(candidate_ok(),'candidate changed');resources=read(old/'resource_manifest.json');need(set(resources)==set(m.ASSETS+['package-lock.json']),'resource registry')
    fixed,tsfixed=resume.config_changes((source/'frontend/config/index.ts').read_bytes(),(source/'frontend/tsconfig.json').read_bytes());expected={**front,'config/index.ts':m.digest(fixed),'tsconfig.json':m.digest(tsfixed)}
    def build_ok():
        actual={k:sha(build/k) for k in expected};return actual==expected==read(ev/'frontend_manifest.json') and all(sha(build/k)==v for k,v in resources.items()) and m.validate_dist(build/'dist')==read(ev/'dist_manifest.json')
    def original_ok():return all(sha(root/k)==v for k,v in mods['protocol'].FRONTEND_BEFORE.items()) and all(sha(root/'frontend'/k)==v for k,v in resources.items())
    need(build_ok() and original_ok(),'R2 build or original source changed');say('PASS: B4_9B6B_WIRE_GATE_AND_EXACT_BUILD_VERIFIED')
    run=root/'Testing/Runs'/('B4_9B6C_HTTPS_R1_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]);rel=run.relative_to(root).as_posix();need(not git('ls-files','--',rel),'tracked run path')
    with exclude.open('a',encoding='ascii') as f:f.write('\n/'+rel+'/\n')
    need(subprocess.run(['git','-C',str(root),'check-ignore','--no-index','-q','--',rel+'/probe']).returncode==0,'Git exclusion');run.mkdir(parents=True,exist_ok=False);shutil.copy2(__file__,run/Path(__file__).name);say('TEST_DIRECTORY: '+str(run))
    b=run/'backend';shutil.copytree(source/'backend',b);need(m.manifest(b)==back,'backend copy mismatch')
    f02=load(root/'Testing/Runs/B4_4A_F02_R1_20261125_214059_ea106452/b4_4a_f02_r1.py','dc941bf8b9b620706c4c1f90a4c61e88334163d6bb6f65a862242bbf850c68a6')
    r2=root/'Development/Stage/B4_3B2_MYSQL_R2_20261125_212034_29f10f01';owner=load(r2/'run_mysql.py','9abb933311ecd8f9641b9efe4bb2d548f53a26c90a9f629682b52c30b48c4be0');sys.path[:0]=[str(b),str(site),str(vendor)]
    need(owner.cmd('info','--format','{{.OSType}}').stdout.strip()=='linux','Docker Linux engine');need(owner.cmd('image','inspect',owner.IMAGE,'--format','{{.Id}}').stdout.strip()==owner.IMAGE,'Docker image mismatch');need(not any(x.startswith(('btwn-b3-','btwn-b4-')) for x in owner.cmd('ps','-a','--format','{{.Names}}').stdout.splitlines()),'existing test container')
    pxy=mods['proxy'];nginx='sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3';need(d('image','inspect',nginx,'--format','{{.Id}}')==nginx,'previous verified nginx image missing')
    config=(source/'deployment/nginx.conf').read_bytes().decode('utf-8');need(config==pxy.CONFIG,'exact nginx candidate mismatch')
    report=dict(backend_image_built=False,image_application_verified=False,https_mysql_chain_tested=False,tls_certificate_validation_tested=False,proxy_backend_network_removed=False,container_removed=False,source_unchanged=False,candidate_unchanged=False,build_unchanged=False,client_ui_cleanup_tested=False,live_wechat_tested=False,external_network_tested=False,production_migration_applied=False,production_proxy_installed=False,release_status='V1_NO_GO',nginx_image_id=nginx)
    nonce=uuid4().hex
    try:
        tls=make_tls(run,config);say('PASS: LOCAL_TEST_CERTIFICATE_AND_TLS_CONFIGURATION_CREATED')
        image=build_image(b,run,nonce,report)
        owner.test=lambda engine,backend,new:exercise(engine,b,f02.migrate,run,config,nginx,pxy,nonce,image,report,tls)
        sys.argv=[str(r2/'run_mysql.py'),str(r2),str(site),str(vendor),str(run)];owner.main()
        need(read(run/'result.json').get('mysql_synthetic_passed') is True,'MySQL owner gate')
    finally:
        if (run/'result.json').is_file():report['container_removed']=read(run/'result.json').get('container_removed') is True
        report['source_unchanged']=original_ok();report['candidate_unchanged']=candidate_ok() and m.manifest(b)==back;report['build_unchanged']=build_ok()
        # Test-only key is not needed after the isolated test; leave public cert and evidence.
        if report['proxy_backend_network_removed'] or not report['backend_image_built']:(run/'test_tls.key').unlink(missing_ok=True)
        (run/'b4_9b6c_result.json').write_text(json.dumps(report,indent=2));say(json.dumps(report,indent=2))
    need(all(report[k] for k in ('backend_image_built','image_application_verified','https_mysql_chain_tested','tls_certificate_validation_tested','proxy_backend_network_removed','container_removed','source_unchanged','candidate_unchanged','build_unchanged')),'HTTPS deployment gate incomplete');say('PASS: B4_9B6C_LOCAL_HTTPS_DEPLOYMENT_GATE');say('G02_S2_P0_OPEN');say('V1_NO_GO')
if __name__=='__main__':
    try:main()
    except Exception as e:
        for f in traceback.extract_tb(e.__traceback__):say(f'TRACE_LOCATION: {Path(f.filename).name}:{f.lineno} in {f.name}')
        say(str(e) if isinstance(e,RuntimeError) and str(e).startswith('STOP:') else 'STOP: '+type(e).__name__);sys.exit(2)
