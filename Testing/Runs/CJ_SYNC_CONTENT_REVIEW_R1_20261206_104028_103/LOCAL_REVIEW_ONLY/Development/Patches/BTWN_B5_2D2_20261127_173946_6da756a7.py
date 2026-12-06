"""B5.2D2: project-bound isolated synthetic runtime; never deploy to production."""
import hashlib,json,os,re,secrets,socket,subprocess,sys,tempfile,threading,time,urllib.request,urllib.error
from pathlib import Path,PurePosixPath
from datetime import datetime
from uuid import uuid4
D1='B5_2D1_20261127_173711_d3846b21'
PLAN_SHA='084070bd82761dd62536eb3d2181e8cf9088b6c9ce5bab5fc83f17f33a5b50b3'
MAN_SHA='8c0b8482ee670f745c0bda3000db3089c6429e61f6240170869f7716ec9b751b'
BASE='2629a28217bb3ff14bc64809ac3908a7afe1f718'
BRANCH='release/b5-20261127_164000_aa16acc2'
B4='B4_UNIFIED_U9B3B_R2_20261127_134741_f5595212'
IMAGES={'mysql':'sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b','backend':'sha256:902451100580c2614a487eaeac218ef0f84fec4f03b6f8dfef5ef325c0825dc0','nginx':'sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3'}
LABEL='btwn.b5.nonce'; PORT=7141; DB='btwn_b4_synthetic'; USER='btwn_b4_test'
POLICY={'Cache-Control':'private, no-store, max-age=0','Pragma':'no-cache','Expires':'0','Surrogate-Control':'no-store','X-Accel-Buffering':'no'}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,obj):
    with p.open('x',encoding='utf-8') as f:json.dump(obj,f,indent=2,sort_keys=True)
def reparse(p):return p.is_symlink() or bool(getattr(p.lstat(),'st_file_attributes',0)&0x400)
def manifest(p):
    need(p.is_dir() and not reparse(p),'Invalid manifest root')
    out={}
    for d,dirs,files in os.walk(p,followlinks=False):
        for n in dirs+files:need(not reparse(Path(d)/n),'Reparse in snapshot')
        for n in files:
            f=Path(d)/n;out[f.relative_to(p).as_posix()]=sha(f)
    return out
def valid_plan(p,stage):
    return p.get('stage')==str(stage) and p.get('source_commit')==BASE and p.get('branch')==BRANCH and p.get('source_manifest_sha256')==MAN_SHA and p.get('images')==IMAGES and p.get('database')=='NEW_SYNTHETIC_ONLY' and p.get('b5_runtime')=='NOT_CREATED' and p.get('release_gate')=='V1_NO_GO'
def identity(d,item,nonce,label):
    return d.get('Id')==item['id'] and d.get('Name')=='/'+item['name'] and d.get('Image')==item['image'] and d.get('Config',{}).get('Labels',{}).get(label)==nonce
def no_ports(d):return not any((d['NetworkSettings'].get('Ports') or {}).values()) and not (d['HostConfig'].get('PortBindings') or {})
def loopback(d):
    return d['NetworkSettings'].get('Ports',{}).get('8080/tcp')==[{'HostIp':'127.0.0.1','HostPort':str(PORT)}] and d['HostConfig'].get('PortBindings',{}).get('8080/tcp')==[{'HostIp':'127.0.0.1','HostPort':str(PORT)}]
def safe_env():
    allow={'PATH','SYSTEMROOT','WINDIR','COMSPEC','PATHEXT','SYSTEMDRIVE','OS','USERPROFILE','APPDATA','LOCALAPPDATA','TEMP','TMP','HOME','PROGRAMFILES','PROGRAMFILES(X86)','PROGRAMDATA','PROCESSOR_ARCHITECTURE','NUMBER_OF_PROCESSORS'}
    return {k:v for k,v in os.environ.items() if k.upper() in allow}

MIGRATION = r"""
import os
import time
import json
import importlib.util
from pathlib import Path
import traceback

migration_phase = "IMPORT_DEPENDENCIES"

try:
    import sqlalchemy as sa
    from sqlalchemy.engine import make_url
    from alembic.migration import MigrationContext
    from alembic.operations import Operations

    url = make_url(
        os.environ["COUPLEJUDGE_DATABASE_URL"]
    )

    assert url.host == "127.0.0.1"
    assert url.port == 3306
    assert url.database == "btwn_b4_synthetic"
    assert url.username == "btwn_b4_test"

    engine = sa.create_engine(
        url,
        isolation_level="READ COMMITTED",
        hide_parameters=True,
        connect_args={
            "connect_timeout":3,
            "read_timeout":20,
            "write_timeout":20
        }
    )

    migration_phase = "WAIT_FOR_MYSQL"

    deadline = time.monotonic()+90

    while True:
        try:
            with engine.connect() as c:
                assert c.exec_driver_sql(
                    "SELECT DATABASE()"
                ).scalar()==url.database
            break

        except sa.exc.OperationalError:
            if time.monotonic()>=deadline:
                raise
            time.sleep(1)

    migration_phase = "LOAD_MIGRATION_CHAIN"

    versions = []

    for path in sorted(
        Path("/candidate/migrations/versions").glob("*.py")
    ):
        spec = importlib.util.spec_from_file_location(
            "migration_"+path.stem,path
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        versions.append(module)

    assert len(versions)==9
    assert versions[0].down_revision is None
    assert versions[-1].revision=="0009_g01_unlink_lifecycle"

    assert all(
        b.down_revision==a.revision
        for a,b in zip(versions,versions[1:])
    )

    with engine.begin() as c:
        assert not sa.inspect(c).get_table_names()

        c.info["b4_3b2_synthetic"] = True

        for migration in versions:
            migration_phase = (
                "UPGRADE_" + str(migration.revision)
            )

            with Operations.context(
                MigrationContext.configure(c)
            ):
                migration.upgrade()

    migration_phase = "VERIFY_DATABASE_SCHEMA"

    with engine.connect() as c:
        tables = sa.inspect(c).get_table_names()

        assert len(tables)==15

        for table in tables:
            quoted = engine.dialect.identifier_preparer.quote(
                table
            )

            assert c.exec_driver_sql(
                "SELECT COUNT(*) FROM "+quoted
            ).scalar()==0

        triggers = {
            row[0] for row in c.exec_driver_sql(
                "SELECT TRIGGER_NAME "
                "FROM information_schema.TRIGGERS "
                "WHERE TRIGGER_SCHEMA=DATABASE()"
            )
        }

        assert triggers=={
            "g01_couples_guard_insert",
            "g01_couples_guard_update",
            "g01_lifecycle_events_immutable_update",
            "g01_lifecycle_events_immutable_delete"
        }

    engine.dispose()

    print(json.dumps({
        "status":"PASS",
        "migrations":9,
        "tables":15,
        "empty_tables":15,
        "triggers":4
    }))

except Exception as error:
    details = {
        "status":"FAIL",
        "error_type":type(error).__name__,
        "phase":migration_phase,
        "trace":[
            {
                "file":Path(frame.filename).name,
                "line":frame.lineno,
                "function":frame.name
            }
            for frame in traceback.extract_tb(
                error.__traceback__
            )
        ]
    }

    # Report only known safe guard messages.
    if str(error) in (
        "STOP: synthetic localhost MySQL only",
        "STOP: unsupported MySQL version or settings"
    ):
        details["guard"] = str(error)

    print(json.dumps(details),flush=True)
    raise SystemExit(2)
"""
def selftest():
    import copy
    compile(MIGRATION,'migration','exec')
    p={'stage':'fixture','source_commit':BASE,'branch':BRANCH,'source_manifest_sha256':MAN_SHA,'images':IMAGES,'database':'NEW_SYNTHETIC_ONLY','b5_runtime':'NOT_CREATED','release_gate':'V1_NO_GO'}
    item={'id':'a','name':'test','image':'i'};d={'Id':'a','Name':'/test','Image':'i','Config':{'Labels':{LABEL:'n'}},'NetworkSettings':{'Ports':{}},'HostConfig':{'PortBindings':{}}}
    checks={'PLAN':valid_plan(p,Path('fixture')),'WRONG_STAGE':not valid_plan(p,Path('other')),'WRONG_DB':not valid_plan({**p,'database':'production'},Path('fixture')),'WRONG_GATE':not valid_plan({**p,'release_gate':'GO'},Path('fixture')),'IDENTITY':identity(d,item,'n',LABEL),'WRONG_LABEL':not identity(d,item,'x',LABEL),'WRONG_IMAGE':not identity(d,{**item,'image':'x'},'n',LABEL),'NO_PORTS':no_ports(d)}
    q=copy.deepcopy(d);q['NetworkSettings']['Ports']={'8080/tcp':[{'HostIp':'127.0.0.1','HostPort':str(PORT)}]};q['HostConfig']['PortBindings']=copy.deepcopy(q['NetworkSettings']['Ports']);checks['LOOPBACK']=loopback(q);checks['PUBLISHED_REJECT']=not no_ports(q);q['NetworkSettings']['Ports']['8080/tcp'][0]['HostIp']='0.0.0.0';checks['PUBLIC_REJECT']=not loopback(q)
    with tempfile.TemporaryDirectory() as td:
        a=Path(td)/'a';a.write_bytes(b'a');m=manifest(Path(td));checks['MANIFEST']=m=={'a':sha(a)};a.write_bytes(b'b');checks['CHANGED_BYTES']=m!=manifest(Path(td))
    need(all(checks.values()),'Self test failure');return checks

def main():
    root=Path.cwd().resolve(); stage=root/'Development/Stage'/D1; prior=root/'Testing/Runs'/D1; stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]; run=root/'Testing/Runs'/('B5_2D2_'+stamp);run.mkdir(parents=True,exist_ok=False)
    nonce=uuid4().hex;prefix='btwn-b5-'+nonce[:12];owned={};nets={};start=time.monotonic();stop=threading.Event();lock=threading.Lock();state=[0,'Starting'];r={'STATUS':'FAIL','B5_2D2_GATE':'FAIL','RESOURCES_CREATED':False};before=None;expected=None;b4_before=None
    def progress(p,msg):
        with lock:
            state[:]=[p,msg];n=p*30//100;print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {msg} | {time.monotonic()-start:.1f}s",flush=True)
    def pulse():
        while not stop.wait(5):progress(*state)
    threading.Thread(target=pulse,daemon=True).start()
    def docker(*args,timeout=45,env=None):
        proc=subprocess.run(['docker',*map(str,args)],capture_output=True,encoding='utf-8',errors='replace',timeout=timeout,env=env)
        need(proc.returncode==0,'Docker command failed: '+str(args[0])+' (exit '+str(proc.returncode)+')');return proc.stdout.strip()
    def inspect(ident):return json.loads(docker('inspect',ident))[0]
    def inv():return sorted(docker('ps','-a','--no-trunc','--format','{{.ID}}|{{.Names}}|{{.State}}').splitlines())
    def ownership():
        obj={'nonce':nonce,'label':LABEL,'containers':owned,'networks':nets,'source_manifest_sha256':MAN_SHA,'stage':str(stage),'database':DB,'local_proxy_port':PORT}
        # Retain each ownership snapshot, including partial creation on failure.
        save(run/('OWNERSHIP_'+uuid4().hex[:8]+'.json'),obj)
        (run/'OWNERSHIP.json').write_text(json.dumps(obj,indent=2,sort_keys=True),encoding='utf-8')
    def ci(role):
        item=owned[role];d=inspect(item['id']);need(identity(d,item,nonce,LABEL),'Ownership mismatch: '+role);return d
    def ni(role):
        item=nets[role];d=json.loads(docker('network','inspect',item['id']))[0];need(d['Id']==item['id'] and d['Name']==item['name'] and d['Labels'].get(LABEL)==nonce,'Network ownership mismatch: '+role);return d
    def network(role,internal):
        name=prefix+'-'+role;ident=docker('network','create','--driver','bridge','--label',LABEL+'='+nonce,*(['--internal'] if internal else []),name);nets[role]={'id':ident,'name':name};r['RESOURCES_CREATED']=True;ownership();need(ni(role)['Internal']==internal,'Wrong network mode');return name
    def create(role,image,args,tail=(),env=None):
        name=prefix+'-'+role;ident=docker('create','--pull=never','--name',name,'--label',LABEL+'='+nonce,*args,image,*tail,timeout=90,env=env);need(re.fullmatch('[0-9a-f]{64}',ident) is not None,'Invalid container ID');owned[role]={'id':ident,'name':name,'image':image};r['RESOURCES_CREATED']=True;ownership();ci(role);return ident
    def start_role(role):
        ci(role);docker('start',owned[role]['id']);need(ci(role)['State']['Running'],'Not running: '+role)
    def b4_state():
        o=load(root/'Testing/Runs'/B4/'OWNERSHIP.json');res={}
        for role in ('db','api','proxy'):
            item=o['containers'][role];d=inspect(item['id']);need(identity(d,item,o['nonce'],o['label']) and d['State']['Running'],'B4 reference identity/running mismatch: '+role);res[role]={'id':d['Id'],'started':d['State']['StartedAt'],'restart':d['RestartCount'],'networks':sorted(d['NetworkSettings']['Networks']),'ports':d['HostConfig'].get('PortBindings'),'mounts':[(x['Type'],x['Destination'],x['RW']) for x in d['Mounts']]}
        return res
    def request(path):
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));req=urllib.request.Request(f'http://127.0.0.1:{PORT}'+path)
        try:resp=opener.open(req,timeout=5)
        except urllib.error.HTTPError as e:resp=e
        with resp:return resp.status,resp.read(65536),all(resp.headers.get_all(k)==[v] for k,v in POLICY.items())
    try:
        progress(5,'Checking runtime predicates and nested migration syntax');r['SELF_TEST']=selftest()
        progress(12,'Checking exact D1 plan and snapshot');need(sha(prior/'B5_RUNTIME_PLAN.json')==PLAN_SHA and sha(prior/'B5_RUNTIME_SOURCE_SHA256.json')==MAN_SHA,'D1 manifest/plan digest mismatch');plan=load(prior/'B5_RUNTIME_PLAN.json');e=load(prior/'RESULTS.json');need(e.get('B5_2D1_GATE')=='PASS' and e.get('SNAPSHOT_MANIFEST_SHA256')==MAN_SHA and e.get('PLAN_SHA256')==PLAN_SHA,'D1 gate mismatch');need(valid_plan(plan,stage),'D1 plan identity mismatch');expected=load(prior/'B5_RUNTIME_SOURCE_SHA256.json');need(len(expected)==140 and manifest(stage)==expected,'D1 snapshot mismatch');wanted={k.removeprefix('backend/app/'):v for k,v in expected.items() if k.startswith('backend/app/')};need(len(wanted)==73,'App scope mismatch');r['D1_SOURCE']='140/140 PASS'
        progress(20,'Checking local Docker, pinned images and B4 preservation');need(not any(os.environ.get(k) for k in ('DOCKER_HOST','DOCKER_CONTEXT')),'Ambient Docker override');ctx=docker('context','show');need(docker('context','inspect',ctx,'--format','{{.Endpoints.docker.Host}}').lower().startswith('npipe:'),'Not local Windows named pipe');need(docker('info','--format','{{.OSType}}')=='linux','Docker Linux engine required');before=inv();b4_before=b4_state()
        for img in IMAGES.values():need(docker('image','inspect',img,'--format','{{.Id}}')==img,'Pinned image missing')
        ic=json.loads(docker('image','inspect',IMAGES['backend']))[0]['Config'];need(ic['User']=='appuser' and ic['Cmd']==['python','-m','app.supervised_entry','--port','8000'],'Unexpected backend image entrypoint');need(ic.get('WorkingDir')=='/app','Unexpected backend workdir');need(not any(x.split('=',1)[0] in ('COUPLEJUDGE_DATABASE_URL','COUPLEJUDGE_WECHAT_APP_SECRET','COUPLEJUDGE_WECHAT_APP_ID') and x.partition('=')[2] for x in ic.get('Env',[])),'Unexpected baked configuration');r['PINNED_IMAGES']='3/3 PASS'
        # Binding check is not a reservation; Docker must still atomically bind the same loopback port.
        with socket.socket() as s:s.bind(('127.0.0.1',PORT))
        progress(25,'Creating new private Docker networks');dbnet=network('dbnet',True);proxynet=network('proxynet',False)
        progress(35,'Starting new synthetic MySQL');pw=secrets.token_hex(24);db_env=safe_env();db_env.update(MYSQL_ROOT_PASSWORD=secrets.token_hex(24),MYSQL_DATABASE=DB,MYSQL_USER=USER,MYSQL_PASSWORD=pw)
        db=create('db',IMAGES['mysql'],['--network',dbnet,'--network-alias','cj-test-db','--tmpfs','/var/lib/mysql:rw,size=1024m','--memory','1536m','--cpus','2','--pids-limit','256','-e','MYSQL_ROOT_PASSWORD','-e','MYSQL_DATABASE','-e','MYSQL_USER','-e','MYSQL_PASSWORD'],['--character-set-server=utf8mb4','--collation-server=utf8mb4_0900_bin','--skip-log-bin'],db_env);start_role('db');need(no_ports(ci('db')) and '/var/lib/mysql' in ci('db')['HostConfig']['Tmpfs'],'Database isolation mismatch');r['SYNTHETIC_DB_CREATED']=True
        progress(45,'Migrating new empty database with unchanged nine migrations');api_env=safe_env();api_env['COUPLEJUDGE_DATABASE_URL']=f'mysql+pymysql://{USER}:{pw}@cj-test-db:3306/{DB}?charset=utf8mb4';m_env=dict(api_env);m_env['COUPLEJUDGE_DATABASE_URL']=api_env['COUPLEJUDGE_DATABASE_URL'].replace('@cj-test-db:3306/','@127.0.0.1:3306/',1)
        helper=create('migration',IMAGES['backend'],['--network','container:'+db,'--mount',f'type=bind,source={stage/"backend"},target=/candidate,readonly','--env','COUPLEJUDGE_DATABASE_URL','--entrypoint','python'],['-B','-c',MIGRATION],m_env);need(ci('migration')['HostConfig']['NetworkMode']=='container:'+db and no_ports(ci('migration')),'Migration namespace mismatch')
        proc=subprocess.run(['docker','start','-a',helper],capture_output=True,encoding='utf-8',errors='replace',timeout=180);m=None
        for line in reversed(proc.stdout.splitlines()):
            try:
                v=json.loads(line)
                if isinstance(v,dict) and v.get('status') in ('PASS','FAIL'):m=v;break
            except ValueError:pass
        # Nested helper emits only fixed schema metrics or sanitized traceback metadata.
        r['MIGRATION_RESULT']=m or {'status':'FAIL','phase':'NO_STRUCTURED_OUTPUT'};save(run/'MIGRATION_RESULT.json',r['MIGRATION_RESULT']);need(proc.returncode==0 and ci('migration')['State']['ExitCode']==0 and m=={'status':'PASS','migrations':9,'tables':15,'empty_tables':15,'triggers':4},'Migration failed; preserve new resources')
        progress(60,'Starting supervised B5 backend from read-only source mount');api=create('api',IMAGES['backend'],['--network',dbnet,'--env','COUPLEJUDGE_DATABASE_URL','--env','PYTHONDONTWRITEBYTECODE=1','--mount',f'type=bind,source={stage/"backend/app"},target=/app/app,readonly','--memory','768m','--pids-limit','128'],env=api_env);ci('api');docker('network','connect','--alias','couplejudge-backend',proxynet,api);start_role('api');need(no_ports(ci('api')),'Backend port published');mounts=[m for m in ci('api')['Mounts'] if m['Destination']=='/app/app'];need(len(mounts)==1 and mounts[0]['Type']=='bind' and not mounts[0]['RW'],'Source mount not read-only')
        progress(70,'Starting separate loopback-only Nginx proxy');px=create('proxy',IMAGES['nginx'],['--network',proxynet,'--publish',f'127.0.0.1:{PORT}:8080','--mount',f'type=bind,source={stage/"deployment/nginx.conf"},target=/etc/nginx/nginx.conf,readonly','--entrypoint','nginx'],['-g','daemon off;']);start_role('proxy');need(loopback(ci('proxy')),'Proxy binding mismatch');r['LOCAL_PROXY_PORT']=PORT
        progress(80,'Checking real health and denial contracts');deadline=time.monotonic()+60
        while True:
            try:
                status,body,cache=request('/health')
                if status==200:break
            except (urllib.error.URLError,TimeoutError):pass
            need(time.monotonic()<deadline,'Local health timeout');time.sleep(1)
        h=json.loads(body);need(cache and h.get('status')=='ok' and h.get('phase')=='B4.8B-supervised' and h.get('release_ready') is False,'Health identity or cache mismatch');r['HEALTH']='PASS';checks={}
        for p,code in [('/api/v1/couples/me',401),('/api/v1/decisions',401),('/api/v1/unknown',404),('/docs',404),('/openapi.json',404)]:
            status,_,cache=request(p);checks[p]={'status':status,'expected':code,'cache':cache}
        r['HTTP_DENIAL_CHECKS']=checks;need(all(x['status']==x['expected'] and x['cache'] for x in checks.values()),'Denial/cache contract mismatch')
        cfg=docker('exec',px,'nginx','-T');need(all(x in cfg for x in ('proxy_cache off;','proxy_buffering off;','proxy_request_buffering off;','proxy_next_upstream off;','proxy_max_temp_file_size 0;')),'Nginx policy mismatch')
        progress(90,'Checking exact running application source and network membership');code='import pathlib,hashlib,json; r=pathlib.Path("/app/app");print(json.dumps({p.relative_to(r).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in r.rglob("*") if p.is_file()}))';compile(code,'hash_probe','exec');actual=json.loads(docker('exec',api,'python','-B','-c',code));need(actual==wanted,'Running app bytes mismatch');r['RUNNING_APP_SOURCE']='73/73 PASS'
        for role,ns in [('db',{dbnet}),('api',{dbnet,proxynet}),('proxy',{proxynet})]:need(set(ci(role)['NetworkSettings']['Networks'])==ns,'Network membership mismatch: '+role)
        for role,ids in [('dbnet',{db,api}),('proxynet',{api,px})]:n=ni(role);need(n['Internal']==(role=='dbnet') and set(n.get('Containers',{}))==ids,'Network membership or internal mismatch: '+role)
        need(no_ports(ci('db')) and no_ports(ci('api')) and loopback(ci('proxy')),'Port isolation mismatch');r['NETWORK_ISOLATION']='PASS'
        r.update(STATUS='PASS',B5_2D2_GATE='PASS')
    except Exception as ex:r.update(ERROR_TYPE=type(ex).__name__,FAILED_STAGE=state[1],ERROR=str(ex) if isinstance(ex,RuntimeError) else 'Command or filesystem exception; inspect preserved evidence')
    finally:
        try:
            if expected is not None:need(manifest(stage)==expected,'Snapshot changed');r['SOURCE_AFTER']='140/140 PASS'
            if before is not None and b4_before is not None:
                ids={x['id'] for x in owned.values()};need([x for x in inv() if x.split('|',1)[0] not in ids]==before,'Preexisting container inventory changed');need(b4_state()==b4_before,'B4 running identity changed');r['PREEXISTING_CONTAINERS_UNCHANGED']='PASS';r['B4_REFERENCE_UNCHANGED']='PASS'
        except Exception as ex:r.update(STATUS='FAIL',B5_2D2_GATE='FAIL',FINAL_INTEGRITY='FAIL',FINAL_ERROR=str(ex) if isinstance(ex,RuntimeError) else type(ex).__name__)
        if r['STATUS']=='PASS':save(run/'LOCAL_STACK_GATE.json',{'status':'PASS','source_manifest_sha256':MAN_SHA,'local_proxy_url':f'http://127.0.0.1:{PORT}','database':DB,'backend_image':IMAGES['backend'],'wechat_credentials_injected':False,'tailscale_modified':False,'ownership':str(run/'OWNERSHIP.json'),'release_gate':'V1_NO_GO'})
        stop.set();r.update(NEW_CONTAINERS={k:v['name'] for k,v in owned.items()},NEW_NETWORKS={k:v['name'] for k,v in nets.items()},RECOVERY='RETAIN_OWNED_RESOURCES_AND_EVIDENCE; DO_NOT_RESTART_TMPFS_DB_OR_RERUN_BLINDLY',WECHAT_CREDENTIALS_INJECTED='NO',TAILSCALE_MODIFIED='NO',PRODUCTION_DATABASE_ACCESSED='NO',BUSINESS_WRITES='NO_EXCEPT_SYNTHETIC_SCHEMA_MIGRATION',GIT_STAGE_COMMIT_PUSH='NO',RELEASE_GATE='V1_NO_GO',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=0 if r['STATUS']=='PASS' else 1);save(run/'RESULTS.json',r);report='===== B5.2D2 FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in r.items())+'\n===== END FINAL REPORT =====';(run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8');progress(100,'Runtime preparation finished');print(report,flush=True)
    return r['EXIT_CODE']
if __name__=='__main__':
    if '--self-test' in sys.argv:print(json.dumps(selftest()))
    else:raise SystemExit(main())
