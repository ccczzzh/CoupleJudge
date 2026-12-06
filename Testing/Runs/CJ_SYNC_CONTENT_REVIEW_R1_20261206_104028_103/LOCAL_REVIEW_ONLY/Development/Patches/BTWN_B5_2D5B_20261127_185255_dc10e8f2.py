"""B5.2D5B - authorized private test credential configuration. No real login.
Only the owned B5 API and fixed-port proxy may be cut over. Never stop either DB.
Secrets are never printed, written to evidence, or supplied as CLI values.
"""
import copy, hashlib, http.client, json, os, re, secrets, shutil, ssl, subprocess, sys, threading, time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4
D1='B5_2D1_20261127_173711_d3846b21'; D2='B5_2D2_20261127_173947_7f6493c9'; D3='B5_2D3_20261127_174353_6887baa4'; D4='B5_2D4_20261127_174650_a21ea649'; D5A='B5_2D5A_20261127_184925_5e86f93c'; B4='B4_UNIFIED_U9B3B_R2_20261127_134741_f5595212'
MAN='8c0b8482ee670f745c0bda3000db3089c6429e61f6240170869f7716ec9b751b'; FP='bb1132b5da355b6ab029c62512c159345b43347f126fd091f33b5e052d088165'
LABEL='btwn.b5.nonce'; PREFIX='btwn-b5-93c11eba6002-'; CUT='btwn.b5.d5b'; DB='btwn_b4_synthetic'; USER='btwn_b4_test'; PORT=7141
IMG={'db':'sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b','api':'sha256:902451100580c2614a487eaeac218ef0f84fec4f03b6f8dfef5ef325c0825dc0','proxy':'sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3'}
KEY_ID='COUPLEJUDGE_WECHAT_APP_ID'; KEY_SECRET='COUPLEJUDGE_WECHAT_APP_SECRET'; KEY_DB='COUPLEJUDGE_DATABASE_URL'
MOUNTS=('/health','/api/v1/auth/wechat/login','/api/v1/auth/logout','/api/v1/couples','/api/v1/decisions')
POLICY={'cache-control':'private, no-store, max-age=0','pragma':'no-cache','expires':'0','surrogate-control':'no-store','x-accel-buffering':'no'}
APPROVAL='CONFIGURE B5 PRIVATE WECHAT ONLY'
def need(v,msg):
    if not v: raise RuntimeError(msg)
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def save(p,x):
    with p.open('x',encoding='utf-8') as f:json.dump(x,f,indent=2,sort_keys=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fp(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def manifest(root):
    need(root.is_dir() and not reparse(root),'Bad snapshot root'); out={}
    for p in root.rglob('*'):
        need(not reparse(p),'Snapshot reparse point')
        if p.is_file():out[p.relative_to(root).as_posix()]=sha(p)
    return out
def reparse(p):return p.is_symlink() or bool(getattr(p.lstat(),'st_file_attributes',0)&0x400)
def envmap(d):
    pairs=[x.split('=',1) for x in d['Config']['Env']];need(all(len(x)==2 for x in pairs) and len({x[0] for x in pairs})==len(pairs),'Ambiguous container environment');return dict(pairs)
def credential_ok(e,appid):return bool(re.fullmatch(r'wx[0-9a-fA-F]{16}',appid or '') and e.get(KEY_ID)==appid and re.fullmatch(r'[0-9a-fA-F]{32}',e.get(KEY_SECRET,'')))
def dsn_ok(s):
    try:
        u=urlsplit(s);return u.scheme=='mysql+pymysql' and u.username==USER and bool(re.fullmatch(r'[0-9a-f]{48}',u.password or '')) and u.hostname=='cj-test-db' and u.port==3306 and u.path=='/'+DB and u.query=='charset=utf8mb4' and not u.fragment
    except ValueError:return False
def safe_host(origin):
    u=urlsplit(origin);need(u.scheme=='https' and u.hostname and re.fullmatch(r'[a-z0-9.-]+\.ts\.net',u.hostname) and u.netloc==u.hostname+':8444' and not(u.path or u.query or u.fragment),'Unexpected frozen HTTPS origin');return u.hostname
def route_ok(s,host):
    for port,local in [(8443,7140),(8444,7141)]:
        if (s.get('TCP') or {}).get(str(port))!={'HTTPS':True}:return False
        if (s.get('Web') or {}).get(f'{host}:{port}',{}).get('Handlers')!={p:{'Proxy':f'http://127.0.0.1:{local}'+p} for p in MOUNTS}:return False
    return not any(bool(v) for k,v in (s.get('AllowFunnel') or {}).items() if k.endswith((':8443',':8444')))
def ident(d,i,o):return d['Id']==i['id'] and d['Name']=='/'+i['name'] and d['Image']==i['image'] and d['Config']['Labels'].get(o['label'])==o['nonce']
def state(d):return {'id':d['Id'],'started':d['State']['StartedAt'],'restart':d['RestartCount'],'running':d['State']['Running'],'networks':sorted(d['NetworkSettings']['Networks']),'ports':d['HostConfig'].get('PortBindings') or {}}
def no_ports(d):return not (d['HostConfig'].get('PortBindings') or {}) and not any((d['NetworkSettings'].get('Ports') or {}).values())
def fixed_proxy(d,port):
    want={'8080/tcp':[{'HostIp':'127.0.0.1','HostPort':str(port)}]};return d['HostConfig'].get('PortBindings')==want and d['NetworkSettings'].get('Ports',{}).get('8080/tcp')==want['8080/tcp']
def cached(h):return all([v for k,v in h if k.lower()==n]==[wanted] for n,wanted in POLICY.items())
def health(a):
    try:return a[0]==200 and cached(a[2]) and json.loads(a[1]).get('status')=='ok' and json.loads(a[1]).get('phase')=='B4.8B-supervised' and json.loads(a[1]).get('release_ready') is False
    except (ValueError,AttributeError):return False
def safe_env():
    allow={'PATH','SYSTEMROOT','WINDIR','COMSPEC','PATHEXT','SYSTEMDRIVE','OS','USERPROFILE','APPDATA','LOCALAPPDATA','TEMP','TMP','HOME','PROGRAMFILES','PROGRAMFILES(X86)','PROGRAMDATA','PROCESSOR_ARCHITECTURE','NUMBER_OF_PROCESSORS'}
    return {k:v for k,v in os.environ.items() if k.upper() in allow}
# Read-only synthetic DB witness. Salted fingerprints are never printed or saved outside memory.
DB_PROBE=r'''
import os,sys,json,re,socket,hashlib
import pymysql
from urllib.parse import urlsplit
try:
    p=json.load(sys.stdin);u=urlsplit(os.environ['COUPLEJUDGE_DATABASE_URL'])
    assert u.scheme=='mysql+pymysql' and u.hostname=='cj-test-db' and u.port==3306 and u.username=='btwn_b4_test' and u.path=='/btwn_b4_synthetic' and u.query=='charset=utf8mb4' and re.fullmatch('[0-9a-f]{48}',u.password)
    assert {x[4][0] for x in socket.getaddrinfo(u.hostname,3306,socket.AF_INET,socket.SOCK_STREAM)}=={p['db_ip']}
    c=pymysql.connect(host=u.hostname,port=3306,user=u.username,password=u.password,database=u.path[1:],charset='utf8mb4',autocommit=True,connect_timeout=5,read_timeout=10,write_timeout=10)
    try:
        with c.cursor() as q:
            q.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ');q.execute('START TRANSACTION READ ONLY');q.execute('SELECT DATABASE(), @@hostname');assert q.fetchone()==(u.path[1:],p['db_hostname'])
            q.execute('SHOW TABLES');tables=sorted(x[0] for x in q.fetchall());assert len(tables)==15 and set(tables)==set(p['counts']) and all(re.fullmatch('[a-z_0-9]+',t) for t in tables)
            q.execute('SELECT user_name, wechat_openid FROM users');users=q.fetchall();assert len(users)==4 and all(v is None and re.fullmatch('B5D3-[0-9a-f]{12}-[ABCD]',n) for n,v in users) and len({n[:-2] for n,v in users})==1 and {n[-1] for n,v in users}==set('ABCD')
            out={}
            for t in tables:
                q.execute('SELECT COUNT(*) FROM `'+t+'`');n=q.fetchone()[0];assert n==p['counts'][t] and n<=1000
                q.execute('SELECT * FROM `'+t+'`');rows=q.fetchall();assert len(rows)==n
                out[t]=hashlib.sha256((p['salt']+repr(sorted(repr(row) for row in rows))).encode()).hexdigest()
        c.rollback()
    finally:c.close()
    print(json.dumps({'status':'PASS','tables':15,'fingerprint':hashlib.sha256(json.dumps(out,sort_keys=True).encode()).hexdigest()}))
except Exception:
    print('{"status":"FAIL"}');sys.exit(1)
'''
APP_PROBE=r'''import pathlib,hashlib,json
r=pathlib.Path('/app/app');print(json.dumps({p.relative_to(r).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in r.rglob('*') if p.is_file()}))'''
DIRECT_HEALTH=r'''import http.client,json
c=http.client.HTTPConnection('127.0.0.1',8000,timeout=3);c.request('GET','/health');r=c.getresponse();print(json.dumps([r.status,r.read(65536).decode(),r.getheaders()]));c.close()'''
def selftest():
    host='fixture.test.ts.net';s={'TCP':{'8443':{'HTTPS':True},'8444':{'HTTPS':True}},'Web':{f'{host}:{p}':{'Handlers':{m:{'Proxy':f'http://127.0.0.1:{l}'+m} for m in MOUNTS}} for p,l in [(8443,7140),(8444,7141)]}}
    f=copy.deepcopy(s);f['AllowFunnel']={host+':8444':True};wrong=copy.deepcopy(s);wrong['Web'][host+':8444']['Handlers']['/health']={'Proxy':'http://127.0.0.1:7140/health'}
    app='wx'+'a'*16;e={KEY_ID:app,KEY_SECRET:'b'*32};ds='mysql+pymysql://'+USER+':'+'c'*48+'@cj-test-db:3306/'+DB+'?charset=utf8mb4';h=list(POLICY.items());b=b'{"status":"ok","phase":"B4.8B-supervised","release_ready":false}'
    d={'Id':'a','Name':'/n','Image':'i','Config':{'Labels':{LABEL:'x'}},'State':{'StartedAt':'t','Running':True},'RestartCount':0,'NetworkSettings':{'Networks':{},'Ports':{}},'HostConfig':{}};i={'id':'a','name':'n','image':'i'};o={'label':LABEL,'nonce':'x'}
    checks={'CREDENTIAL_MATCH':credential_ok(e,app),'APPID_MISMATCH':not credential_ok(e,'wx'+'d'*16),'SECRET_MISSING':not credential_ok({KEY_ID:app},app),'DSN_TARGET':dsn_ok(ds),'DSN_WRONG_DB':not dsn_ok(ds.replace(DB,'production')),'DSN_WRONG_HOST':not dsn_ok(ds.replace('cj-test-db','prod')),'PRIVATE_ROUTES':route_ok(s,host),'FUNNEL_REJECTED':not route_ok(f,host),'WRONG_PROXY':not route_ok(wrong,host),'HEALTH':health((200,b,h)),'CACHE_REJECTED':not health((200,b,[])),'OWNERSHIP':ident(d,i,o),'WRONG_OWNER':not ident(d,i,{**o,'nonce':'y'}),'NO_PUBLISHED_PORT':no_ports(d),'PORT_REJECTED':not no_ports({**d,'HostConfig':{'PortBindings':{'8000/tcp':[{}]}}}),'SECRET_ENV_ALLOWLIST':KEY_SECRET not in safe_env() and KEY_DB not in safe_env()}
    for name,code in [('DB_PROBE_SYNTAX',DB_PROBE),('APP_PROBE_SYNTAX',APP_PROBE),('DIRECT_HEALTH_SYNTAX',DIRECT_HEALTH)]:compile(code,name,'exec');checks[name]=True
    need(all(checks.values()),'Selftest failed: '+','.join(k for k,v in checks.items() if not v));return checks

def main():
    root=Path.cwd().resolve();runs=root/'Testing/Runs';run=runs/('B5_2D5B_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]);run.mkdir(parents=True,exist_ok=False);start=time.monotonic();stop=threading.Event();lock=threading.Lock();st=[0,'Start'];r={'STATUS':'FAIL','B5_2D5B_GATE':'FAIL','CREDENTIAL_SOURCE':'NOT_READ','API_CANDIDATE_CREATED':False,'CUTOVER_STARTED':False,'ROLLBACK':'NOT_NEEDED','USER_APPROVAL':'NOT_GIVEN'};new=None;cut=False;before=None;ts=None;host=None;secret_env=None
    def progress(p,s):
        with lock:
            st[:]=[p,s];n=p*30//100;print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {s} | {time.monotonic()-start:.1f}s",flush=True)
    def pulse():
        while not stop.wait(5):progress(*st)
    threading.Thread(target=pulse,daemon=True).start()
    def cmd(*args,timeout=30,env=None,input=None):
        p=subprocess.run(list(map(str,args)),capture_output=True,encoding='utf-8',errors='replace',timeout=timeout,env=env,input=input);need(p.returncode==0,'Command failed: '+Path(str(args[0])).name+' '+str(args[1])+' exit='+str(p.returncode));return p.stdout.strip()
    def docker(*args,**kw):return cmd('docker',*args,**kw)
    def ins(i):return json.loads(docker('inspect',i))[0]
    def own_ins(o,role,running=True):
        i=o['containers'][role];need(re.fullmatch('[0-9a-f]{64}',i['id']) is not None,'Bad recorded ID');d=ins(i['id']);need(ident(d,i,o) and (not running or d['State']['Running']),'Owned container mismatch '+role);return d
    def serve():return json.loads(cmd(ts,'serve','status','--json'))
    def network(k):
        i=o['networks'][k];d=json.loads(docker('network','inspect',i['id']))[0];need(d['Id']==i['id'] and d['Name']==i['name'] and d['Labels'].get(LABEL)==o['nonce'] and d['Internal']==(k=='dbnet'),'Network ownership mismatch '+k);return d
    def request(remote,port,path,method='GET',body=None):
        if remote:
            ctx=ssl.create_default_context();ctx.minimum_version=ssl.TLSVersion.TLSv1_2;c=http.client.HTTPSConnection(host,port,timeout=8,context=ctx)
        else:c=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
        try:
            c.request(method,path,body=body,headers={'Content-Type':'application/json'} if body is not None else {});a=c.getresponse();b=a.read(65537);need(len(b)<=65536,'Oversize response');return a.status,b,a.getheaders()
        finally:c.close()
    def wait_health(remote,port):
        deadline=time.monotonic()+40
        while time.monotonic()<deadline:
            try:
                if health(request(remote,port,'/health')):return
            except (OSError,http.client.HTTPException):pass
            time.sleep(.5)
        raise RuntimeError('Health wait timeout')
    def source_probe(api):need(json.loads(docker('exec',api,'python','-B','-c',APP_PROBE))==app_manifest,'Running application bytes differ')
    def db_probe(api):
        v=json.loads(docker('exec','-i',api,'python','-B','-c',DB_PROBE,input=json.dumps(db_input),timeout=35));need(v.get('status')=='PASS' and v.get('tables')==15 and re.fullmatch('[0-9a-f]{64}',v.get('fingerprint','')),'Synthetic DB witness failed');return v['fingerprint']
    def preserved():
        need(all(state(own_ins(b4,k))==b4_state[k] for k in ('db','api','proxy')),'B4 state changed');need(state(own_ins(o,'db'))==db_state,'B5 DB changed');need(serve()==before,'Serve configuration changed');need(health(request(True,8443,'/health')),'B4 HTTPS health changed')
    def new_ins():
        d=ins(new['id']);need(ident(d,new,o) and d['Config']['Labels'].get(CUT)==run.name,'Candidate ownership mismatch');return d
    def rollback():
        # Do not manipulate any resource unless the B5 ownership and routes still match.
        preserved();d=own_ins(o,'proxy',False)
        if d['State']['Running']:docker('stop','--time','10',d['Id'],timeout=25)
        d=new_ins()
        if pn in d['NetworkSettings']['Networks']:docker('network','disconnect',pn,new['id'])
        if new_ins()['State']['Running']:docker('stop','--time','10',new['id'],timeout=25)
        d=own_ins(o,'api',False)
        if pn not in d['NetworkSettings']['Networks']:docker('network','connect','--alias','couplejudge-backend',pn,d['Id'])
        d=own_ins(o,'api',False)
        if not d['State']['Running']:docker('start',d['Id'])
        source_probe(d['Id']);docker('start',proxy);wait_health(False,7141);wait_health(True,8444);preserved();need(db_probe(d['Id'])==db_before,'Rollback DB witness differs');r['ROLLBACK']='PASS_OLD_API_RESTORED'
    try:
        progress(5,'Checking predicates and nested read-only probes');r['SELF_TEST']=selftest()
        progress(12,'Checking exact source, build and D5A gates');mp=runs/D1/'B5_RUNTIME_SOURCE_SHA256.json';stage=root/'Development/Stage'/D1;need(sha(mp)==MAN,'D1 manifest digest');m=load(mp);need(len(m)==140 and manifest(stage)==m,'D1 snapshot differs');app_manifest={k.removeprefix('backend/app/'):v for k,v in m.items() if k.startswith('backend/app/')};need(len(app_manifest)==73,'Backend scope');g=load(runs/D4/'B5_BUILD_GATE.json');d5=load(runs/D5A/'B5_PRIVATE_HTTPS_GATE.json');need(g.get('status')=='PASS' and g.get('fingerprint')==FP and g.get('source_manifest_sha256')==MAN and g.get('stack_run')==D2 and d5.get('status')=='PASS' and d5.get('fingerprint')==FP and d5.get('stack_run')==D2 and d5.get('port')==8444 and d5.get('mounts')==list(MOUNTS) and d5.get('public_funnel') is False and d5.get('wechat_credentials_injected') is False and d5.get('release_gate')=='V1_NO_GO','D4/D5A gate mismatch');frozen=runs/D4/'frozen_weapp';fm=load(runs/D4/'DIST_SHA256.json');need(len(fm)==56 and fp(fm)==FP and manifest(frozen)==fm,'Frozen build differs');appid=load(frozen/'project.config.json')['appid'];host=safe_host(g['planned_https_origin']);r['FROZEN_PAYLOAD']='56/56 PASS';r['D1_SOURCE']='140/140 PASS'
        progress(22,'Checking B4 and B5 ownership, network isolation and fixed ports');need(not any(os.getenv(k) for k in ('DOCKER_HOST','DOCKER_CONTEXT')),'Ambient Docker override');ctx=docker('context','show');need(docker('context','inspect',ctx,'--format','{{.Endpoints.docker.Host}}').lower().startswith('npipe:') and docker('info','--format','{{.OSType}}')=='linux','Not local Windows Linux Docker');o=load(runs/D2/'OWNERSHIP.json');b4=load(runs/B4/'OWNERSHIP.json');need(o['label']==LABEL and o['nonce'].startswith('93c11eba6002') and o['source_manifest_sha256']==MAN and Path(o['stage']).resolve()==stage and o['database']==DB and o['local_proxy_port']==7141 and b4['label']=='btwn.u9.nonce','Ownership gate mismatch');cs={k:own_ins(o,k) for k in ('db','api','proxy')};b4cs={k:own_ins(b4,k) for k in ('db','api','proxy')};need(all(cs[k]['Image']==IMG[k] and o['containers'][k]['name']==PREFIX+k for k in cs),'B5 pinned identity mismatch');need(not ({v['Id'] for v in cs.values()} & {v['Id'] for v in b4cs.values()}),'B4/B5 overlap');b4_state={k:state(v) for k,v in b4cs.items()};db_state=state(cs['db']);oldapi=cs['api']['Id'];proxy=cs['proxy']['Id'];dn=o['networks']['dbnet']['name'];pn=o['networks']['proxynet']['name'];need(dn==PREFIX+'dbnet' and pn==PREFIX+'proxynet','Network names');need(set(network('dbnet')['Containers'])=={cs['db']['Id'],oldapi} and set(network('proxynet')['Containers'])=={oldapi,proxy},'Network membership differs');need(set(cs['api']['NetworkSettings']['Networks'])=={dn,pn} and set(cs['db']['NetworkSettings']['Networks'])=={dn} and set(cs['proxy']['NetworkSettings']['Networks'])=={pn},'Network isolation differs');need(no_ports(cs['api']) and no_ports(cs['db']) and '/var/lib/mysql' in cs['db']['HostConfig']['Tmpfs'] and fixed_proxy(cs['proxy'],7141) and fixed_proxy(b4cs['proxy'],7140),'Port or DB isolation mismatch');need('couplejudge-backend' in cs['api']['NetworkSettings']['Networks'][pn]['Aliases'],'Old API alias missing');need(len(cs['api']['Mounts'])==1 and cs['api']['Mounts'][0]['Destination']=='/app/app' and cs['api']['Mounts'][0]['Type']=='bind' and not cs['api']['Mounts'][0]['RW'],'Old source mount differs');old_env=envmap(cs['api']);need(dsn_ok(old_env.get(KEY_DB,'')) and not old_env.get(KEY_ID) and not old_env.get(KEY_SECRET),'B5 DSN or prior credential configuration differs');source_probe(oldapi);r['RUNNING_APP_SOURCE']='73/73 PASS'
        ts=shutil.which('tailscale') or str(Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Tailscale/tailscale.exe');before=serve();need(before==load(runs/D5A/'SERVE_FINAL.json') and route_ok(before,host),'Private route baseline mismatch');need(all(health(request(remote,port,'/health')) for remote,port in [(False,7140),(False,7141),(True,8443),(True,8444)]),'Initial health mismatch');preserved();r['BASELINE']='PASS'
        progress(32,'Checking synthetic data baseline without writes');d3=load(runs/D3/'RESULTS.json');counts=d3['FINAL_DB_AUDIT']['counts'];need(d3.get('STATUS')=='PASS' and len(counts)==15 and counts.get('users')==4 and counts.get('auth_sessions')==6 and counts.get('current_couple_memberships')==4 and counts.get('decisions')==2,'D3 final counts mismatch');db_input={'db_ip':cs['db']['NetworkSettings']['Networks'][dn]['IPAddress'],'db_hostname':cs['db']['Config']['Hostname'],'counts':counts,'salt':secrets.token_hex(32)};db_before=db_probe(oldapi);r['SYNTHETIC_DB_BASELINE']='15 TABLES PASS'
        progress(40,'Awaiting explicit credential cutover approval');print('Stop all B5 test clients. Confirm the private ACL is still restricted to intended testers, and permit reading the existing B4 test WeChat credentials into a new B5 API container. B5 API and proxy will briefly stop; neither database nor B4 will restart. Type exactly: '+APPROVAL,flush=True)
        if input().strip()!=APPROVAL:r['STATUS']='NOT_APPROVED';return 1
        r['USER_APPROVAL']='CONFIRMED';preserved();need(state(own_ins(o,'api'))==state(cs['api']) and state(own_ins(o,'proxy'))==state(cs['proxy']),'B5 state changed while awaiting approval');need(db_probe(oldapi)==db_before,'Synthetic data changed before cutover');cred=envmap(own_ins(b4,'api'));need(credential_ok(cred,appid),'B4 test credential not present or AppID mismatch');need(cred.get(KEY_DB)!=old_env[KEY_DB],'B4/B5 DSN overlap');r['CREDENTIAL_SOURCE']='B4_TEST_API_MEMORY_ONLY';r['APPID_MATCH']='PASS';secret_env=safe_env();secret_env.update({KEY_DB:old_env[KEY_DB],KEY_ID:cred[KEY_ID],KEY_SECRET:cred[KEY_SECRET]});name=PREFIX+'api-d5b-'+uuid4().hex[:8];save(run/'CUTOVER_PLAN.json',{'new_name':name,'old_api':o['containers']['api'],'proxy':o['containers']['proxy'],'db':o['containers']['db'],'scope':'B5_ONLY','credential_values_saved':False})
        progress(50,'Creating new B5 API with same readonly source and DB');nid=docker('create','--pull=never','--name',name,'--label',LABEL+'='+o['nonce'],'--label',CUT+'='+run.name,'--network',dn,'--env',KEY_DB,'--env',KEY_ID,'--env',KEY_SECRET,'--env','PYTHONDONTWRITEBYTECODE=1','--mount',f'type=bind,source={stage/"backend/app"},target=/app/app,readonly','--memory','768m','--pids-limit','128',IMG['api'],env=secret_env,timeout=60);need(re.fullmatch('[0-9a-f]{64}',nid) is not None,'Bad candidate ID');new={'id':nid,'name':name,'image':IMG['api']};save(run/'CANDIDATE_OWNERSHIP.json',new);r['API_CANDIDATE_CREATED']=True;d=new_ins();ne=envmap(d);need(d['Config']['Cmd']==cs['api']['Config']['Cmd'] and d['Config']['Entrypoint']==cs['api']['Config']['Entrypoint'] and d['Config']['User']==cs['api']['Config']['User'] and d['Config']['WorkingDir']==cs['api']['Config']['WorkingDir'],'Candidate entrypoint mismatch');need(not d['State']['Running'] and no_ports(d) and all(ne.get(k)==secret_env[k] for k in (KEY_DB,KEY_ID,KEY_SECRET)) and len(d['Mounts'])==1 and d['Mounts'][0]['Destination']=='/app/app' and not d['Mounts'][0]['RW'],'Candidate configuration mismatch');del ne,cred;secret_env.clear();secret_env=None
        progress(60,'Cutting over owned B5 API only; keeping both DBs running');preserved();cut=True;r['CUTOVER_STARTED']=True;docker('stop','--time','10',proxy,timeout=25);docker('network','disconnect',pn,oldapi);docker('stop','--time','10',oldapi,timeout=25);need(not own_ins(o,'api',False)['State']['Running'],'Old API not stopped');docker('network','connect','--alias','couplejudge-backend',pn,nid);docker('start',nid);need(new_ins()['State']['Running'],'New API not running');deadline=time.monotonic()+40
        while True:
            try:
                v=json.loads(docker('exec',nid,'python','-B','-c',DIRECT_HEALTH,timeout=8));ok=health((v[0],v[1].encode(),v[2]))
            except Exception:ok=False
            if ok:break
            need(time.monotonic()<deadline,'New API health timeout');time.sleep(.5)
        source_probe(nid);need(db_probe(nid)==db_before,'Synthetic data changed during API switch');r['DB_DATA_UNCHANGED']='15/15 PASS';r['NEW_API_SOURCE']='73/73 PASS'
        progress(75,'Starting same B5 proxy and checking fixed-port HTTPS');docker('start',proxy);wait_health(False,7141);wait_health(True,8444);need(fixed_proxy(own_ins(o,'proxy'),7141),'Fixed proxy binding changed');checks={}
        for n,method,path,body,want in [('HEALTH','GET','/health',None,200),('ME','GET','/api/v1/couples/me',None,401),('DECISIONS','GET','/api/v1/decisions',None,401),('PENDING','GET','/api/v1/couples/unlink/requests/pending',None,401),('LOGOUT','POST','/api/v1/auth/logout',None,401),('INVALID_LOGIN','POST','/api/v1/auth/wechat/login',b'{}',422)]:
            a=request(False,7141,path,method,body);b=request(True,8444,path,method,body);checks[n]={'local':a[0],'https':b[0],'body_equal':a[1]==b[1],'cache':cached(a[2]) and cached(b[2])};need(a[0]==b[0]==want and checks[n]['body_equal'] and checks[n]['cache'],'HTTP contract mismatch '+n)
        r['HTTP_CHECKS']=checks;need(all(request(True,8444,p)[0]==404 for p in ('/','/docs','/openapi.json','/api/v1/unknown')),'Unexpected exposed route')
        progress(92,'Verifying ownership, immutable source, database and B4 preservation');preserved();need(db_probe(nid)==db_before,'Synthetic DB witness changed');need(set(network('proxynet')['Containers'])=={nid,proxy} and set(new_ins()['NetworkSettings']['Networks'])=={dn,pn} and no_ports(new_ins()) and not own_ins(o,'api',False)['State']['Running'] and pn not in own_ins(o,'api',False)['NetworkSettings']['Networks'],'Final API isolation mismatch');need(set(network('dbnet')['Containers']).issubset({nid,oldapi,cs['db']['Id']}) and {nid,cs['db']['Id']}.issubset(set(network('dbnet')['Containers'])),'DB network unexpected membership');need(manifest(stage)==m and manifest(frozen)==fm,'Source or build changed');r.update(B4_UNCHANGED='PASS',B5_DB_UNCHANGED='PASS',SERVE_UNCHANGED='PASS',B5_PROXY_PORT=7141,OLD_API_RETAINED_STOPPED=True,WECHAT_CREDENTIALS_INJECTED='YES');new_o=copy.deepcopy(o);new_o['containers']['api']=new;new_o['previous_api']=o['containers']['api'];save(run/'OWNERSHIP.json',new_o);save(run/'B5_WECHAT_CONFIG_GATE.json',{'status':'PASS','stack_run':D2,'https_run':D5A,'fingerprint':FP,'source_manifest_sha256':MAN,'ownership':str(run/'OWNERSHIP.json'),'port':8444,'wechat_credentials_injected':True,'real_wechat_login':False,'release_gate':'V1_NO_GO'});r.update(STATUS='PASS',B5_2D5B_GATE='PASS')
    except Exception as e:
        r.update(STATUS='FAIL',B5_2D5B_GATE='FAIL',FAILED_STAGE=st[1],ERROR_TYPE=type(e).__name__,ERROR=str(e) if isinstance(e,RuntimeError) else 'Scoped command, file or connection exception; raw diagnostics suppressed to protect secrets')
        if cut and new:
            progress(95,'Attempting guarded B5-only rollback')
            try:rollback()
            except Exception:r['ROLLBACK']='UNVERIFIED_STOP_AND_PRESERVE'
    finally:
        if secret_env is not None:secret_env.clear()
        stop.set();r.update(REAL_WECHAT_LOGIN='NO',PRODUCTION_ACCESS='NO',DATABASE_BUSINESS_WRITES='NO',DATABASE_RESTART_BY_SCRIPT='NO',B4_CONTAINER_CHANGES_BY_SCRIPT='NO',TAILSCALE_CHANGES_BY_SCRIPT='NO',GIT_STAGE_COMMIT_PUSH='NO',RELEASE_GATE='V1_NO_GO',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=0 if r['STATUS']=='PASS' else 1);save(run/'RESULTS.json',r);report='===== B5.2D5B FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in r.items())+'\n===== END FINAL REPORT =====';(run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8');progress(100,'Credential configuration finished');print(report,flush=True)
    return r['EXIT_CODE']
if __name__=='__main__':
    if '--self-test' in sys.argv:print(json.dumps(selftest(),indent=2))
    else:raise SystemExit(main())
