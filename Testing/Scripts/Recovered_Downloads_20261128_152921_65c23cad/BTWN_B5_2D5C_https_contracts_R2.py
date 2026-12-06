"""B5.2D5C: private HTTPS synthetic contract regression; no real login or production.
Temporary synthetic auth fixtures only; no container or route modifications.
"""
import copy, hashlib, json, os, re, secrets, shutil, ssl, subprocess, sys, threading, time, traceback
import http.client as http_client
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


D5B='B5_2D5B_20261127_185256_f32ce877'
ME='/api/v1/couples/me'; PENDING='/api/v1/couples/unlink/requests/pending'; DEC='/api/v1/decisions'; INV='/api/v1/couples/invites'; LOGOUT='/api/v1/auth/logout'; HINT='X-CJ-Expected-User-Id'; PROBE='X-CJ-Relationship-Probe'
APPROVAL='RUN B5 SYNTHETIC HTTPS ONLY'
# All returned fixture identifiers stay in memory. The cleanup plan stores hashes, never bearer values.
FIXTURE=r'''
import os,sys,json,socket,re
from datetime import datetime,timedelta,timezone
from uuid import UUID
from sqlalchemy import select,inspect
from sqlalchemy.engine import make_url
from app.database import _session_factory
from app.models import User,AuthSession,Couple,Decision,CurrentCoupleMembership

def need(v):
    if not v:raise RuntimeError('fixture invariant')
try:
    p=json.load(sys.stdin);u=make_url(os.environ['COUPLEJUDGE_DATABASE_URL']);need(u.drivername=='mysql+pymysql' and u.host=='cj-test-db' and u.port==3306 and u.database=='btwn_b4_synthetic' and u.username=='btwn_b4_test');need({x[4][0] for x in socket.getaddrinfo(u.host,3306,socket.AF_INET,socket.SOCK_STREAM)}=={p['db_ip']})
    f=_session_factory();eng=f.kw['bind'];mode=p['mode'];uid=UUID(p['uid']);dig=p['digests'];need(set(dig)=={'A','B','C','D','U','expired','revoked','logout'} and len(set(dig.values()))==8 and all(re.fullmatch('[0-9a-f]{64}',x) for x in dig.values()));need(re.fullmatch('B5D5C-[0-9a-f]{12}-U',p['marker']))
    with f() as db,db.begin():
        need(tuple(db.connection().exec_driver_sql('SELECT DATABASE(), @@hostname').one())==(u.database,p['db_hostname']));tables=sorted(inspect(db.connection()).get_table_names());need(len(tables)==15 and set(tables)==set(p['counts']));counts={t:db.connection().exec_driver_sql('SELECT COUNT(*) FROM '+eng.dialect.identifier_preparer.quote(t)).scalar_one() for t in tables};users=db.scalars(select(User)).all();base=[x for x in users if x.user_id!=uid];extra=[x for x in users if x.user_id==uid];need(len(base)==4 and all(x.wechat_openid is None and re.fullmatch('B5D3-[0-9a-f]{12}-[ABCD]',x.user_name) for x in base) and len({x.user_name[:-2] for x in base})==1);ids={x.user_name[-1]:x.user_id for x in base};need(set(ids)==set('ABCD'));ids['U']=uid
        sessions=db.scalars(select(AuthSession).where(AuthSession.token_hash.in_(list(dig.values())))).all();owner={v:ids[k if k in ids else 'A'] for k,v in dig.items()}
        if mode=='seed':
            need(counts==p['counts'] and not extra and not sessions);pairs=db.scalars(select(Couple)).all();active=[x for x in pairs if x.status=='active'];old=[x for x in pairs if x.status=='unlinked'];need(len(active)==2 and len(old)==1);ab=[x for x in active if {x.partner_a_id,x.partner_b_id}=={ids['A'],ids['B']}];cd=[x for x in active if {x.partner_a_id,x.partner_b_id}=={ids['C'],ids['D']}];need(len(ab)==len(cd)==1);need({old[0].partner_a_id,old[0].partner_b_id}=={ids['A'],ids['B']});dec=db.scalars(select(Decision)).all();need(len(dec)==2 and {x.created_by for x in dec}=={ids['A'],ids['B']} and all(x.couple_id==old[0].couple_id and x.invitation_status=='accepted' for x in dec));now=datetime.now(timezone.utc).replace(tzinfo=None)
            db.add(User(user_id=uid,user_name=p['marker'],role='user',is_couple_linked=False,created_at=now,last_login_at=now));db.flush()
            for k,h in dig.items():db.add(AuthSession(user_id=owner[h],token_hash=h,created_at=now-timedelta(hours=2) if k=='expired' else now,expires_at=now-timedelta(hours=1) if k=='expired' else now+timedelta(minutes=15),revoked_at=now if k=='revoked' else None))
            db.flush();out={'ids':{k:str(v) for k,v in ids.items()},'ab':str(ab[0].couple_id),'cd':str(cd[0].couple_id),'old_case':str(dec[0].case_id)}
        elif mode=='cleanup':
            if not extra and not sessions:need(counts==p['counts']);out={'removed_sessions':0,'removed_users':0}
            else:
                expected=dict(p['counts']);expected['users']+=1;expected['auth_sessions']+=8;need(counts==expected and len(extra)==1 and extra[0].user_name==p['marker'] and extra[0].wechat_openid is None and not extra[0].is_couple_linked and len(sessions)==8 and all(x.user_id==owner[x.token_hash] for x in sessions));need(not db.scalars(select(CurrentCoupleMembership).where(CurrentCoupleMembership.user_id==uid)).first());need(not db.scalars(select(Couple).where((Couple.partner_a_id==uid)|(Couple.partner_b_id==uid))).first())
                for s in sessions:db.delete(s)
                db.flush();db.delete(extra[0]);db.flush();out={'removed_sessions':8,'removed_users':1}
        else:raise RuntimeError('bad mode')
    eng.dispose();print(json.dumps({'status':'PASS','result':out}))
except Exception as e:
    import traceback
    print(json.dumps({'status':'FAIL','error_type':type(e).__name__,'trace':[{'line':f.lineno,'function':f.name} for f in traceback.extract_tb(e.__traceback__) if f.filename=='<string>']}));sys.exit(1)
'''

def values(h,k):return [v for n,v in h if n.lower()==k.lower()]
def meta(h):return sorted((n.lower(),v) for n,v in h if n.lower().startswith('x-cj-'))
def contract(a,want,kind=None,cid=None):
    s,b,h=a
    if s!=want or not cached(h):return False
    if kind=='health':return health(a)
    if kind=='deny':return not meta(h) and json.loads(b)=={'detail':'Unavailable'}
    if kind=='unbound':return b==b'' and meta(h)==[('x-cj-relationship-status','unbound')]
    if kind=='active':return values(h,'x-cj-relationship-status')==['active'] and values(h,'x-cj-couple-id')==[cid] and json.loads(b).get('couple_id')==cid
    if kind=='empty':return b==b'' and not meta(h)
    if kind=='list':return json.loads(b).get('decisions')==[]
    if kind=='pending':return json.loads(b) is None
    return True

def equal_contract(a,b):return a[0]==b[0] and a[1]==b[1] and meta(a[2])==meta(b[2]) and cached(a[2]) and cached(b[2])

def request_transport(host,remote,method,path,who=None,hint='match',probe=False,data=None,extra=(),port=None,tokens=None,ids=None):
    if remote:
        ctx=ssl.create_default_context();ctx.minimum_version=ssl.TLSVersion.TLSv1_2
        c=http_client.HTTPSConnection(host,port or 8444,timeout=10,context=ctx)
    else:c=http_client.HTTPConnection('127.0.0.1',port or 7141,timeout=10)
    tokens=tokens or {};ids=ids or {}
    try:
        c.putrequest(method,path,skip_accept_encoding=True)
        if who:c.putheader('Authorization','Bearer '+tokens[who]);
        if who and hint=='match':c.putheader(HINT,ids.get(who,ids['A']))
        elif hint not in ('match',None):c.putheader(HINT,ids.get(hint,hint))
        if probe:c.putheader(PROBE,'1')
        for k,v in extra:c.putheader(k,v)
        body=json.dumps(data).encode() if data is not None else None
        if body is not None:c.putheader('Content-Type','application/json');c.putheader('Content-Length',str(len(body)))
        elif method=='POST':c.putheader('Content-Length','0')
        c.endheaders(body);a=c.getresponse();b=a.read(1048577);need(len(b)<=1048576,'Oversize response');return a.status,b,a.getheaders()
    finally:c.close()


def transport_selftest():
    from http.server import BaseHTTPRequestHandler,HTTPServer
    from unittest.mock import patch
    seen=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def respond(self):
            b=self.rfile.read(int(self.headers.get('Content-Length','0')))
            seen.append((self.command,self.path,self.headers.get_all(HINT),self.headers.get_all(PROBE),self.headers.get('Authorization'),b))
            self.send_response(200)
            for k,v in POLICY.items():self.send_header(k,v)
            payload=b'{"status":"ok","phase":"B4.8B-supervised","release_ready":false}'
            self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
        do_GET=respond;do_POST=respond
    server=HTTPServer(('127.0.0.1',0),Handler);th=threading.Thread(target=server.serve_forever,daemon=True);th.start();port=server.server_address[1]
    try:
        x=request_transport('fixture.test.ts.net',False,'GET','/health',port=port)
        y=request_transport('fixture.test.ts.net',False,'POST','/fixture',who='A',probe=True,extra=((HINT,'fixture-id'),),data={'test':True},port=port,tokens={'A':'fixture-token'},ids={'A':'fixture-id'})
        z=request_transport('fixture.test.ts.net',False,'GET','/fixture',who='A',hint=None,port=port,tokens={'A':'fixture-token'},ids={'A':'fixture-id'})
        q=request_transport('fixture.test.ts.net',False,'POST','/fixture',port=port)
        # Mock only TLS transport constructor; actual request and response still exercise loopback HTTP.
        captured=[];real=http_client.HTTPConnection
        def tls_constructor(host,port,timeout,context):
            captured.append((host,port,timeout,context.check_hostname,context.verify_mode,context.minimum_version));return real('127.0.0.1',server.server_address[1],timeout=timeout)
        with patch.object(http_client,'HTTPSConnection',side_effect=tls_constructor):
            t=request_transport('fixture.test.ts.net',True,'GET','/health')
        return {'REAL_LOOPBACK_HEALTH':health(x),'REAL_LOOPBACK_POST':health(y) and seen[1]==('POST','/fixture',['fixture-id','fixture-id'],['1'],'Bearer fixture-token',b'{"test": true}'),'REAL_LOOPBACK_LEGACY':health(z) and seen[2][2] is None and seen[2][4]=='Bearer fixture-token','REAL_LOOPBACK_EMPTY_POST':health(q) and seen[3][5]==b'','HTTPS_CONSTRUCTOR_WIRING':health(t) and captured==[('fixture.test.ts.net',8444,10,True,ssl.CERT_REQUIRED,ssl.TLSVersion.TLSv1_2)]}
    finally:server.shutdown();server.server_close();th.join(timeout=2)

def test_all():
    checks=selftest();h=list(POLICY.items());uh=h+[('X-CJ-Relationship-Status','unbound')];ah=h+[('X-CJ-Relationship-Status','active'),('X-CJ-Couple-Id','c')];deny=(401,b'{"detail":"Unavailable"}',h)
    checks.update(UNBOUND_EMPTY=contract((204,b'',uh),204,'unbound'),UNBOUND_BODY_REJECT=not contract((204,b'x',uh),204,'unbound'),UNBOUND_DUP_REJECT=not contract((204,b'',uh+uh[-1:]),204,'unbound'),GENERIC_DENIAL=contract(deny,401,'deny'),LEAK_REJECT=not contract((401,b'{"detail":"Unavailable"}',uh),401,'deny'),ACTIVE_RELATION=contract((200,b'{"couple_id":"c"}',ah),200,'active','c'),WRONG_RELATION=not contract((200,b'{"couple_id":"c"}',ah),200,'active','d'),EMPTY_LIST=contract((200,b'{"decisions":[]}',h),200,'list'),PENDING_NULL=contract((200,b'null',h),200,'pending'),PAIR_EQUAL=equal_contract(deny,deny),PAIR_DRIFT=not equal_contract(deny,(401,b'{}',h)),PAIR_HEADER_DRIFT=not equal_contract(deny,(401,deny[1],uh)))
    compile(FIXTURE,'fixture','exec');checks['FIXTURE_SYNTAX']=True;checks.update(transport_selftest());need(all(checks.values()),'Selftest failed: '+','.join(k for k,v in checks.items() if not v));return checks

def main():
    root=Path.cwd().resolve();runs=root/'Testing/Runs';run=runs/('B5_2D5C_R2_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]);run.mkdir(parents=True,exist_ok=False);start=time.monotonic();stop=threading.Event();lock=threading.Lock();st=[0,'Start'];r={'STATUS':'FAIL','B5_2D5C_GATE':'FAIL','USER_APPROVAL':'NO','FIXTURE_CLEANUP':'NOT_NEEDED'};checks={};attempted=False;before=None;db_before=None;tokens={};ids={}
    def progress(p,s):
        with lock:
            st[:]=[p,s];n=p*30//100;print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {s} | {time.monotonic()-start:.1f}s",flush=True)
    def pulse():
        while not stop.wait(5):progress(*st)
    threading.Thread(target=pulse,daemon=True).start()
    def cmd(*args,timeout=30,input=None):
        p=subprocess.run(list(map(str,args)),capture_output=True,encoding='utf-8',errors='replace',timeout=timeout,input=input);need(p.returncode==0,'Command failed: '+Path(str(args[0])).name+' '+str(args[1])+' exit='+str(p.returncode));return p.stdout.strip()
    def docker(*args,**kw):return cmd('docker',*args,**kw)
    def ins(i):return json.loads(docker('inspect',i))[0]
    def own(o,k):
        i=o['containers'][k];need(re.fullmatch('[0-9a-f]{64}',i['id']) is not None,'Invalid ownership ID');d=ins(i['id']);need(ident(d,i,o) and d['State']['Running'],'Ownership '+k);return d
    def snapshot():
        return {x:{k:state(own(y,k)) for k in ('db','api','proxy')} for x,y in [('B4',b4),('B5',o)]}
    def serve():return json.loads(cmd(ts,'serve','status','--json'))
    def networks():
        out={}
        for k in ('dbnet','proxynet'):
            i=o['networks'][k];d=json.loads(docker('network','inspect',i['id']))[0]
            need(d['Id']==i['id'] and d['Name']==i['name'] and d['Labels'].get(LABEL)==o['nonce'] and d['Internal']==(k=='dbnet'),'Network ownership '+k)
            out[k]=set((d.get('Containers') or {}).keys())
        need(out['proxynet']=={cs['api']['Id'],cs['proxy']['Id']},'Unexpected proxy network membership')
        req={cs['api']['Id'],cs['db']['Id']}
        need(req.issubset(out['dbnet']) and out['dbnet'].issubset(req|{o['previous_api']['id']}),'Unexpected database network membership')
        return out
    def preserve():
        need(snapshot()==before and serve()==routes_before and networks()==net_before,'Container, network or Serve state changed');d=ins(o['previous_api']['id']);need(ident(d,o['previous_api'],o) and not d['State']['Running'],'Previous API changed');need(health(request_http(False,'GET','/health',port=7140)) and health(request_http(True,'GET','/health',port=8443)),'B4 health changed')
    def request_http(remote,method,path,**kw):
        return request_transport(host,remote,method,path,tokens=tokens,ids=ids,**kw)
    def witness():
        v=json.loads(docker('exec','-i',api,'python','-B','-c',DB_PROBE,input=json.dumps(db_input),timeout=40));need(v.get('status')=='PASS' and v.get('tables')==15 and re.fullmatch('[0-9a-f]{64}',v.get('fingerprint','')),'DB witness failed');return v['fingerprint']
    def fixture(mode):
        p=subprocess.run(['docker','exec','-i',api,'python','-B','-c',FIXTURE],input=json.dumps({**fixture_input,'mode':mode}),capture_output=True,encoding='utf-8',errors='replace',timeout=40)
        try:v=json.loads(p.stdout.strip().splitlines()[-1])
        except (ValueError,IndexError):v={}
        if p.returncode or v.get('status')!='PASS':
            r['FIXTURE_FAILURE']={'mode':mode,'exit':p.returncode,'error_type':v.get('error_type','NoStructuredOutput'),'trace':v.get('trace',[])}
            raise RuntimeError('Synthetic fixture '+mode+' failed')
        return v['result']
    def check(n,v):checks[n]=bool(v);need(v,'Contract failed: '+n)
    try:
        progress(5,'Testing predicates and nested fixture syntax');r['SELF_TEST']=test_all()
        progress(15,'Checking D1/D3/D4/D5A/D5B gates and immutable payload');stage=root/'Development/Stage'/D1;mp=runs/D1/'B5_RUNTIME_SOURCE_SHA256.json';need(sha(mp)==MAN,'D1 manifest');m=load(mp);need(len(m)==140 and manifest(stage)==m,'D1 bytes');fm=load(runs/D4/'DIST_SHA256.json');frozen=runs/D4/'frozen_weapp';need(len(fm)==56 and fp(fm)==FP and manifest(frozen)==fm,'D4 bytes');g=load(runs/D4/'B5_BUILD_GATE.json');a=load(runs/D5A/'B5_PRIVATE_HTTPS_GATE.json');b=load(runs/D5B/'B5_WECHAT_CONFIG_GATE.json');need(all(x.get('status')=='PASS' and x.get('fingerprint')==FP and x.get('stack_run')==D2 and x.get('release_gate')=='V1_NO_GO' for x in (g,a,b)) and b.get('source_manifest_sha256')==MAN and b.get('https_run')==D5A and b.get('port')==8444 and b.get('wechat_credentials_injected') is True and b.get('real_wechat_login') is False and Path(b['ownership']).resolve()==(runs/D5B/'OWNERSHIP.json').resolve(),'Gate mismatch');d3gate=load(runs/D3/'B5_2D3_GATE.json');need(d3gate.get('status')=='PASS' and d3gate.get('stack_run')==D2 and d3gate.get('source_manifest_sha256')==MAN and d3gate.get('synthetic_only') is True and d3gate.get('real_wechat_login') is False and d3gate.get('release_gate')=='V1_NO_GO','D3 gate mismatch');host=safe_host(g['planned_https_origin']);appid=load(frozen/'project.config.json')['appid'];r.update(D1_SOURCE='140/140 PASS',FROZEN_PAYLOAD='56/56 PASS')
        progress(25,'Checking current D5B ownership and private routes');need(not any(os.getenv(k) for k in ('DOCKER_HOST','DOCKER_CONTEXT')),'Ambient Docker override');ctx=docker('context','show');need(docker('context','inspect',ctx,'--format','{{.Endpoints.docker.Host}}').lower().startswith('npipe:') and docker('info','--format','{{.OSType}}')=='linux','Not local Windows Docker');o=load(runs/D5B/'OWNERSHIP.json');old=load(runs/D2/'OWNERSHIP.json');b4=load(runs/B4/'OWNERSHIP.json');need(o['label']==LABEL and o['nonce'].startswith('93c11eba6002') and o['nonce']==old['nonce'] and o['previous_api']==old['containers']['api'] and o['networks']==old['networks'] and all(o['containers'][k]==old['containers'][k] for k in ('db','proxy')) and o['source_manifest_sha256']==MAN and o['database']==DB and o['local_proxy_port']==7141 and b4['label']=='btwn.u9.nonce','Ownership chain mismatch');cs={k:own(o,k) for k in ('db','api','proxy')};bs={k:own(b4,k) for k in ('db','api','proxy')};need(not ({v['Id'] for v in cs.values()}&{v['Id'] for v in bs.values()}) and all(cs[k]['Image']==IMG[k] for k in cs),'Container overlap/image');api=cs['api']['Id'];need(cs['api']['Config']['Labels'].get(CUT)==D5B and no_ports(cs['api']) and no_ports(cs['db']) and fixed_proxy(cs['proxy'],7141) and fixed_proxy(bs['proxy'],7140),'Container boundary');dn=o['networks']['dbnet']['name'];pn=o['networks']['proxynet']['name'];need(set(cs['api']['NetworkSettings']['Networks'])=={dn,pn} and set(cs['db']['NetworkSettings']['Networks'])=={dn} and set(cs['proxy']['NetworkSettings']['Networks'])=={pn} and '/var/lib/mysql' in cs['db']['HostConfig']['Tmpfs'],'Network/DB isolation');need(len(cs['api']['Mounts'])==1 and cs['api']['Mounts'][0]['Destination']=='/app/app' and not cs['api']['Mounts'][0]['RW'],'Readonly app mount');ae=envmap(cs['api']);need(dsn_ok(ae.get(KEY_DB,'')) and credential_ok(ae,appid) and ae[KEY_DB]!=envmap(bs['api']).get(KEY_DB),'Credential boundary');del ae
        am={k.removeprefix('backend/app/'):v for k,v in m.items() if k.startswith('backend/app/')};need(len(am)==73 and json.loads(docker('exec',api,'python','-B','-c',APP_PROBE))==am,'Running source bytes');r['RUNNING_APP_SOURCE']='73/73 PASS';ts=shutil.which('tailscale') or str(Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Tailscale/tailscale.exe');routes_before=serve();need(routes_before==load(runs/D5A/'SERVE_FINAL.json') and route_ok(routes_before,host),'Serve mismatch');before=snapshot();net_before=networks();preserve();need(health(request_http(False,'GET','/health')) and health(request_http(True,'GET','/health')),'B5 health mismatch')
        progress(35,'Reading original synthetic DB fingerprint');d3=load(runs/D3/'RESULTS.json');counts=d3['FINAL_DB_AUDIT']['counts'];need(d3.get('STATUS')=='PASS' and len(counts)==15 and counts.get('users')==4 and counts.get('auth_sessions')==6 and counts.get('decisions')==2 and counts.get('current_couple_memberships')==4,'D3 baseline');db_input={'db_ip':cs['db']['NetworkSettings']['Networks'][dn]['IPAddress'],'db_hostname':cs['db']['Config']['Hostname'],'counts':counts,'salt':secrets.token_hex(32)};db_before=witness();r['DB_BASELINE']='15/15 PASS'
        progress(40,'Awaiting synthetic fixture approval');print('Stop B5 clients; confirm private ACL. This creates one temporary unbound synthetic user and eight short-lived synthetic sessions (four existing fixture users plus test variants). Only owned fixture rows are removed after testing. Type '+APPROVAL,flush=True)
        if input().strip()!=APPROVAL:r['STATUS']='NOT_APPROVED';return 1
        r['USER_APPROVAL']='CONFIRMED';preserve();need(witness()==db_before,'DB changed before approval');tokens={k:secrets.token_urlsafe(32) for k in ('A','B','C','D','U','expired','revoked','logout')};fixture_input={**db_input,'uid':str(uuid4()),'marker':'B5D5C-'+uuid4().hex[:12]+'-U','digests':{k:hashlib.sha256(v.encode('ascii')).hexdigest() for k,v in tokens.items()}};save(run/'LOCAL_FIXTURE_RECOVERY.json',{k:v for k,v in fixture_input.items() if k not in ('salt','db_ip','db_hostname')});attempted=True;progress(45,'Creating isolated short-lived auth fixtures');f=fixture('seed');ids=f['ids'];ab=f['ab'];cd=f['cd'];oldcase=f['old_case'];need(ab!=cd,'Active relation collision');r['TEMPORARY_FIXTURES']='1 user; 8 sessions'
        # All paired operations are reads or expected-denial POSTs; no real WeChat call.
        cases=[('HEALTH','GET','/health',{},200,'health',None),('UNAUTH_ME','GET',ME,{},401,'deny',None),('UNAUTH_DEC','GET',DEC,{},401,'deny',None),('UNAUTH_PENDING','GET',PENDING,{},401,'deny',None),('UNAUTH_LOGOUT','POST',LOGOUT,{},401,'deny',None),('INVALID_LOGIN','POST','/api/v1/auth/wechat/login',{'data':{}},422,None,None),('UNBOUND','GET',ME,{'who':'U','probe':True},204,'unbound',None),('LEGACY_UNBOUND','GET',ME,{'who':'U','hint':None},404,'deny',None),('UNBOUND_PENDING','GET',PENDING,{'who':'U'},404,'deny',None),('UNBOUND_DEC','GET',DEC,{'who':'U'},404,'deny',None),('EXPIRED','GET',ME,{'who':'expired','probe':True},401,'deny',None),('REVOKED','GET',ME,{'who':'revoked','probe':True},401,'deny',None),('WRONG_HINT','GET',ME,{'who':'A','hint':'B','probe':True},401,'deny',None),('BAD_HINT','GET',ME,{'who':'A','hint':'invalid'},401,'deny',None),('DUP_HINT','GET',ME,{'who':'A','extra':((HINT,ids['A']),)},401,'deny',None),('BAD_PROBE','GET',ME,{'who':'A','extra':((PROBE,'2'),)},400,'deny',None),('DUP_PROBE','GET',ME,{'who':'A','probe':True,'extra':((PROBE,'1'),)},400,'deny',None),('WRONG_ROUTE_PROBE','GET',DEC,{'who':'A','probe':True},400,'deny',None),('MISMATCH_INVITE','POST',INV,{'who':'A','hint':'B','data':{'ttl_minutes':30}},401,'deny',None),('MISMATCH_LOGOUT','POST',LOGOUT,{'who':'A','hint':'B'},401,'deny',None),('MISMATCH_CREATE','POST',DEC,{'who':'A','hint':'B','data':{'couple_id':ab,'title':'B5D5C synthetic denial'}},401,'deny',None),('CROSS_WRITE','POST',DEC,{'who':'C','data':{'couple_id':ab,'title':'B5D5C synthetic denial'}},404,'deny',None)]
        for k in 'ABCD':
            cases.extend([(f'ACTIVE_{k}','GET',ME,{'who':k,'probe':True},200,'active',ab if k in 'AB' else cd),(f'LIST_{k}','GET',DEC,{'who':k},200,'list',None),(f'OLD_CASE_{k}','GET',DEC+'/'+oldcase,{'who':k},404,'deny',None)])
        for i,(n,method,path,kw,want,kind,cid) in enumerate(cases,1):
            r['CURRENT_CONTRACT']=n
            x=request_http(False,method,path,**kw);y=request_http(True,method,path,**kw);r['LAST_CONTRACT_META']={'local_status':x[0],'https_status':y[0],'expected':want,'local_bytes':len(x[1]),'https_bytes':len(y[1]),'local_cache':cached(x[2]),'https_cache':cached(y[2]),'local_metadata_names':[k for k,v in meta(x[2])],'https_metadata_names':[k for k,v in meta(y[2])]};check(n+'_LOCAL',contract(x,want,kind,cid));check(n+'_HTTPS',contract(y,want,kind,cid));check(n+'_PARITY',equal_contract(x,y));progress(48+int(30*i/len(cases)),f'Paired HTTP/HTTPS contract {i}/{len(cases)}')
        r.pop('CURRENT_CONTRACT',None);r.pop('LAST_CONTRACT_META',None);r['PAIRED_CONTRACTS']=len(cases);progress(80,'Checking private route closure and HTTPS logout');
        for p in ('/','/docs','/openapi.json','/api/v1/unknown'):check('CLOSED_'+p,request_http(True,'GET',p)[0]==404)
        check('LOGOUT_HTTPS',contract(request_http(True,'POST',LOGOUT,who='logout'),204,'empty'));check('LOGOUT_REVOKED_HTTPS',contract(request_http(True,'GET',ME,who='logout'),401,'deny'));check('LOGOUT_REVOKED_LOCAL',contract(request_http(False,'GET',ME,who='logout'),401,'deny'))
        need(len(checks)==109 and all(checks.values()),'Contract total mismatch');progress(88,'Removing exact temporary fixtures only');preserve();cl=fixture('cleanup');need(cl=={'removed_sessions':8,'removed_users':1},'Unexpected cleanup result');attempted=False;r['FIXTURE_CLEANUP']='8 sessions and 1 synthetic user removed';need(witness()==db_before,'Original DB fingerprint changed');r['ORIGINAL_DB_UNCHANGED']='15/15 PASS';progress(95,'Verifying immutable source and environment');preserve();need(manifest(stage)==m and manifest(frozen)==fm and json.loads(docker('exec',api,'python','-B','-c',APP_PROBE))==am,'Source/build drift');r.update(STATUS='PASS',B5_2D5C_GATE='PASS',CONTAINERS_UNCHANGED='PASS',SERVE_UNCHANGED='PASS',PUBLIC_FUNNEL_8444=False,TLS_VALIDATION='PASS')
        save(run/'B5_HTTPS_CONTRACT_GATE.json',{'status':'PASS','source_manifest_sha256':MAN,'fingerprint':FP,'stack_run':D2,'https_run':D5A,'wechat_run':D5B,'ownership':str(runs/D5B/'OWNERSHIP.json'),'port':8444,'synthetic_only':True,'original_db_unchanged':True,'real_wechat_login':False,'release_gate':'V1_NO_GO','next':'B5.2E'})
    except Exception as e:r.update(STATUS='FAIL',B5_2D5C_GATE='FAIL',FAILED_STAGE=st[1],ERROR_TYPE=type(e).__name__,ERROR=str(e) if isinstance(e,RuntimeError) else 'Scoped exception; raw diagnostics suppressed',TRACE=[{'file':Path(f.filename).name,'line':f.lineno,'function':f.name} for f in traceback.extract_tb(e.__traceback__)])
    finally:
        if attempted:
            try:
                progress(96,'Guarded cleanup of owned fixtures');preserve();cl=fixture('cleanup');need(witness()==db_before,'Original DB fingerprint differs');r['FIXTURE_CLEANUP']='PASS_AFTER_FAILURE';r['ORIGINAL_DB_UNCHANGED']='15/15 PASS'
            except Exception as e:r['FIXTURE_CLEANUP']='UNVERIFIED_PRESERVE_AND_DIAGNOSE';r['CLEANUP_ERROR_TYPE']=type(e).__name__;r['CLEANUP_TRACE']=[{'file':Path(f.filename).name,'line':f.lineno,'function':f.name} for f in traceback.extract_tb(e.__traceback__)]
        stop.set();r.update(CHECKS=checks,CHECKS_PASSED=sum(checks.values()),CHECKS_EXECUTED=len(checks),REAL_WECHAT_LOGIN='NO',PRODUCTION_ACCESS='NO',CONTAINER_CHANGES_BY_SCRIPT='NO',TAILSCALE_CHANGES_BY_SCRIPT='NO',GIT_STAGE_COMMIT_PUSH='NO',RELEASE_GATE='V1_NO_GO',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=0 if r['STATUS']=='PASS' else 1);save(run/'RESULTS.json',r);report='===== B5.2D5C R2 FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in r.items())+'\n===== END FINAL REPORT =====';(run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8');progress(100,'HTTPS contract acceptance finished');print(report,flush=True)
    return r['EXIT_CODE']
if __name__=='__main__':
    if '--self-test' in sys.argv:print(json.dumps(test_all(),indent=2))
    else:raise SystemExit(main())
