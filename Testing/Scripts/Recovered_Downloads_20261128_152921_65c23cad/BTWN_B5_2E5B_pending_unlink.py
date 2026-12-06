"""B5.2E5B: scoped pending unlink witness; read-only local B5 verification."""
import getpass, warnings, copy, hashlib, json, os, re, secrets, shutil, ssl, subprocess, sys, threading, time, traceback
import http.client as http_client
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4, UUID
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
DB_PROBE=r'''
import os,sys,json,re,socket
import pymysql
from urllib.parse import urlsplit
try:
    p=json.load(sys.stdin);u=urlsplit(os.environ['COUPLEJUDGE_DATABASE_URL'])
    assert u.scheme=='mysql+pymysql' and u.hostname=='cj-test-db' and u.port==3306 and u.username=='btwn_b4_test' and u.path=='/btwn_b4_synthetic' and u.query=='charset=utf8mb4' and re.fullmatch('[0-9a-f]{48}',u.password)
    assert {x[4][0] for x in socket.getaddrinfo(u.hostname,3306,socket.AF_INET,socket.SOCK_STREAM)}=={p['db_ip']}
    assert re.fullmatch('[0-9a-f]{8}',p['relation_prefix'])
    assert len(p['prefixes'])==2 and len(set(p['prefixes']))==2 and all(re.fullmatch('[0-9a-f]{8}',v) for v in p['prefixes'])
    c=pymysql.connect(host=u.hostname,port=3306,user=u.username,password=u.password,database=u.path[1:],charset='utf8mb4',autocommit=True,connect_timeout=5,read_timeout=10,write_timeout=10)
    try:
        with c.cursor() as q:
            q.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ');q.execute('START TRANSACTION READ ONLY');q.execute('SELECT DATABASE(), @@hostname');assert q.fetchone()==(u.path[1:],p['db_hostname'])
            q.execute('SHOW TABLES');tables=sorted(x[0] for x in q.fetchall());assert len(tables)==15 and set(tables)==set(p['counts']) and all(re.fullmatch('[a-z_0-9]+',t) for t in tables)
            counts={}
            for t in tables:
                q.execute('SELECT COUNT(*) FROM `'+t+'`');counts[t]=q.fetchone()[0]
            q.execute("SELECT COUNT(*) FROM users WHERE wechat_openid IS NULL AND user_name REGEXP '^B5D3-[0-9a-f]{12}-[ABCD]$'");synthetic=q.fetchone()[0]
            q.execute('SELECT COUNT(*), COUNT(DISTINCT wechat_openid) FROM users WHERE wechat_openid IS NOT NULL AND wechat_openid <> %s',('',));real,distinct=q.fetchone()
            matches=[];uids=[];summaries=[];active_ids=[]
            for prefix in p['prefixes']:
                q.execute("SELECT user_id, wechat_openid IS NOT NULL AND wechat_openid <> '', is_couple_linked FROM users WHERE LOWER(LEFT(REPLACE(CAST(user_id AS CHAR),'-',''),8))=%s",(prefix,));rows=q.fetchall();assert len(rows)==1
                uid,w,bound=rows[0];uids.append(uid)
                q.execute("SELECT COUNT(*), COALESCE(SUM(revoked_at IS NULL AND expires_at>UTC_TIMESTAMP()),0), COALESCE(SUM(revoked_at IS NOT NULL),0) FROM auth_sessions WHERE user_id=%s",(uid,));total,active,revoked=q.fetchone()
                q.execute("SELECT COUNT(*) FROM auth_sessions WHERE user_id=%s AND revoked_at IS NULL AND expires_at<=UTC_TIMESTAMP()",(uid,));expired=q.fetchone()[0]
                summaries.append({'total':int(total),'active':int(active),'revoked':int(revoked),'expired_unrevoked':int(expired)})
                q.execute("SELECT session_id FROM auth_sessions WHERE user_id=%s AND revoked_at IS NULL AND expires_at>UTC_TIMESTAMP() ORDER BY session_id",(uid,));active_ids.append([str(x[0]) for x in q.fetchall()])
                q.execute("SELECT couple_id,side FROM current_couple_memberships WHERE user_id=%s",(uid,));members=q.fetchall();assert len(members)==1
                q.execute("SELECT couple_id FROM couples WHERE (partner_a_id=%s OR partner_b_id=%s) AND status IN ('active','paused')",(uid,uid));relationships=q.fetchall()
                matches.append({'unique_prefix':True,'wechat_identity_present':bool(w),'bound_flag':bound==1,'one_valid_session':active==1,'prior_session_revoked':revoked>=1,'no_other_valid_sessions':total>=2 and active==1,'one_current_membership':len(members)==1,'one_live_relationship':len(relationships)==1 and relationships[0][0]==members[0][0]})
            q.execute("SELECT couple_id,partner_a_id,partner_b_id,status FROM couples WHERE LOWER(LEFT(REPLACE(CAST(couple_id AS CHAR),'-',''),8))=%s",(p['relation_prefix'],));rels=q.fetchall();assert len(rels)==1
            cid,pa,pb,status=rels[0]
            q.execute('SELECT user_id,side FROM current_couple_memberships WHERE couple_id=%s',(cid,));members=q.fetchall()
            q.execute("SELECT COUNT(*) FROM couple_invites WHERE inviter_user_id=%s AND accepted_by_user_id=%s AND status='accepted' AND used_at IS NOT NULL",tuple(uids));accepted=q.fetchone()[0]
            q.execute('SELECT COUNT(*) FROM decisions WHERE couple_id=%s',(cid,));dec=q.fetchone()[0]
            q.execute('SELECT COUNT(*) FROM couples WHERE partner_a_id IN (%s,%s) OR partner_b_id IN (%s,%s)',tuple(uids+uids));history=q.fetchone()[0]
            relation={'unique_prefix':True,'active':status=='active','correct_partners':set((pa,pb))==set(uids),'member_sides_match':set(members)=={(pa,'A'),(pb,'B')},'one_accepted_invite':accepted==1,'no_decisions':dec==0,'no_prior_relationship':history==1}
            import hashlib
            fingerprints={}
            for t in tables:
                if t=='auth_sessions':continue
                q.execute('SELECT * FROM `'+t+'`')
                fingerprints[t]=hashlib.sha256(json.dumps(sorted(json.dumps(row,default=str,ensure_ascii=True) for row in q.fetchall())).encode()).hexdigest()
            q.execute('SELECT session_id,user_id,token_hash,created_at,expires_at,revoked_at FROM auth_sessions')
            sessions={str(row[0]):{'immutable':hashlib.sha256(json.dumps(row[:-1],default=str).encode()).hexdigest(),'revoked':str(row[-1]) if row[-1] is not None else None} for row in q.fetchall()}
        c.rollback()
    finally:c.close()
    print(json.dumps({'status':'PASS','counts':counts,'synthetic_users':synthetic,'real_users':real,'distinct_wechat':distinct,'matches':matches,'relation':relation,'session_counts':summaries,'active_ids':active_ids,'fingerprints':fingerprints,'sessions':sessions,'ids':[str(x) for x in uids]}))
except Exception:
    print('{"status":"FAIL"}');sys.exit(1)
'''
APP_PROBE=r'''import pathlib,hashlib,json
r=pathlib.Path('/app/app');print(json.dumps({p.relative_to(r).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in r.rglob('*') if p.is_file()}))'''
D5B='B5_2D5B_20261127_185256_f32ce877'
ME='/api/v1/couples/me'

D5C="B5_2D5C_R2_20261127_185904_23637f12"
HINT="X-CJ-Expected-User-Id"; PROBE="X-CJ-Relationship-Probe"

PAGES=['pages/'+p+'/index' for p in ['index','decisions','love-bank','profile','couple-link','decision-invite','my-proposal','decision-recommendation','decision-outcome']]
def check_payload(src,m,host,appid):
    need(manifest(src)==m,'Payload bytes mismatch')
    need(load(src/'app.json').get('pages')==PAGES,'Unexpected pages')
    cfg=load(src/'project.config.json')
    need(cfg.get('appid')==appid and cfg.get('setting',{}).get('urlCheck') is True,'Frozen AppID/domain check mismatch')
    js=[(src/k).read_bytes() for k in m if k.endswith('.js')]
    need(sum(('https://'+host+':8444').encode() in b for b in js)==1 and all(('https://'+host+':8443').encode() not in b for b in js),'Endpoint mismatch')
    need(all(any(h.encode() in b for b in js) for h in (HINT,PROBE)),'Missing protocol markers')
    need(not any(Path(k).name.lower().startswith('.env') or Path(k).name.lower()=='project.private.config.json' or k.lower().endswith(('.pem','.key','.pfx','.db','.sqlite')) for k in m),'Unexpected private payload file')

def make_project(src,dst,m,host,appid):
    check_payload(src,m,host,appid)
    need(not dst.exists(),'Import directory already exists')
    dst.mkdir();shutil.copytree(src,dst/'dist')
    cfg={'appid':appid,'projectname':'btwn-b5-e1-test','compileType':'miniprogram','miniprogramRoot':'dist/','setting':{'urlCheck':True}}
    save(dst/'project.config.json',cfg)
    need(load(dst/'project.config.json')==cfg and manifest(dst/'dist')==m,'Import copy differs')
    need(set(p.name for p in dst.iterdir())=={'project.config.json','dist'},'Extra import files')
    return manifest(dst)

def gate_ok(g,r,ownership):
    return (g.get('status')=='PASS' and g.get('source_manifest_sha256')==MAN and g.get('fingerprint')==FP and g.get('stack_run')==D2 and g.get('https_run')==D5A and g.get('wechat_run')==D5B and Path(g['ownership']).resolve()==ownership.resolve() and g.get('port')==8444 and g.get('synthetic_only') is True and g.get('original_db_unchanged') is True and g.get('real_wechat_login') is False and g.get('release_gate')=='V1_NO_GO' and r.get('STATUS')=='PASS' and r.get('B5_2D5C_GATE')=='PASS' and r.get('CHECKS_PASSED')==r.get('CHECKS_EXECUTED')==109 and len(r.get('CHECKS',{}))==109 and all(v is True for v in r['CHECKS'].values()) and r.get('ORIGINAL_DB_UNCHANGED')=='15/15 PASS' and r.get('FIXTURE_CLEANUP')=='8 sessions and 1 synthetic user removed')

def selftest():
    import tempfile
    h='fixture.test.ts.net';a='wx'+'a'*16;checks=transport_selftest()
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);src=p/'src';src.mkdir();save(src/'app.json',{'pages':PAGES});save(src/'project.config.json',{'appid':a,'setting':{'urlCheck':True}});(src/'app.js').write_text('https://'+h+':8444 '+HINT+' '+PROBE);m=manifest(src)
        d=p/'import';copied=make_project(src,d,m,h,a);checks['COPY_EXACT']=manifest(d/'dist')==m and manifest(src)==m;checks['IMPORT_CONFIG']=load(d/'project.config.json')['miniprogramRoot']=='dist/' and load(d/'project.config.json')['setting']['urlCheck'] is True;checks['IMPORT_COUNT']=len(copied)==len(m)+1
        for name,fn in [('COLLISION_REJECT',lambda:make_project(src,d,m,h,a)),('WRONG_APPID_REJECT',lambda:check_payload(src,m,h,'wx'+'b'*16)),('WRONG_HOST_REJECT',lambda:check_payload(src,m,'other.test.ts.net',a))]:
            try:fn();checks[name]=False
            except RuntimeError:checks[name]=True
        (src/'app.js').write_text('changed')
        try:check_payload(src,m,h,a);checks['DRIFT_REJECT']=False
        except RuntimeError:checks['DRIFT_REJECT']=True
        g={'status':'PASS','source_manifest_sha256':MAN,'fingerprint':FP,'stack_run':D2,'https_run':D5A,'wechat_run':D5B,'ownership':str(p/'own.json'),'port':8444,'synthetic_only':True,'original_db_unchanged':True,'real_wechat_login':False,'release_gate':'V1_NO_GO'};r={'STATUS':'PASS','B5_2D5C_GATE':'PASS','CHECKS_PASSED':109,'CHECKS_EXECUTED':109,'CHECKS':{str(i):True for i in range(109)},'ORIGINAL_DB_UNCHANGED':'15/15 PASS','FIXTURE_CLEANUP':'8 sessions and 1 synthetic user removed'}
        checks['GATE_ACCEPT']=gate_ok(g,r,p/'own.json');checks['GATE_COUNT_REJECT']=not gate_ok(g,{**r,'CHECKS_PASSED':108},p/'own.json');checks['GATE_WRONG_OWNER_REJECT']=not gate_ok(g,r,p/'wrong.json');checks['GATE_FALSE_CHECK_REJECT']=not gate_ok(g,{**r,'CHECKS':{**r['CHECKS'],'0':False}},p/'own.json')
    compile(APP_PROBE,'app_probe','exec');compile(DB_PROBE,'db_probe','exec');checks['READ_PROBE_SYNTAX']=True
    need(all(checks.values()),'Selftest failed: '+','.join(k for k,v in checks.items() if not v));return checks
E1='B5_2E1_20261127_190334_07ceb511'

def prefix_pair(a,b):
    values=[a.strip().lower(),b.strip().lower()]
    need(all(re.fullmatch('[0-9a-f]{8}',v) for v in values) and len(set(values))==2,'Enter two distinct eight-character account prefixes only')
    return values

E2B='B5_2E2B_20261127_191929_497d30da'
ACCOUNT_KEYS={'unique_prefix','wechat_identity_present','bound_flag','one_valid_session','prior_session_revoked','no_other_valid_sessions','one_current_membership','one_live_relationship'}
REL_KEYS={'unique_prefix','active','correct_partners','member_sides_match','one_accepted_invite','no_decisions','no_prior_relationship'}
DELTAS={'users':2,'couples':1,'current_couple_memberships':2,'couple_invites':1}
def all_exact(v,keys):return isinstance(v,dict) and set(v)==keys and all(x is True for x in v.values())
def projection_ok(v,counts):
    c=v.get('counts',{});matches=v.get('matches',[])
    return (v.get('status')=='PASS' and set(c)==set(counts) and set(DELTAS).issubset(counts) and v.get('synthetic_users')==4 and v.get('real_users')==v.get('distinct_wechat')==2 and c.get('auth_sessions',0)>=counts['auth_sessions']+4 and all(c[k]==counts[k]+DELTAS.get(k,0) for k in counts if k!='auth_sessions') and len(matches)==2 and all(all_exact(m,ACCOUNT_KEYS) for m in matches) and all_exact(v.get('relation'),REL_KEYS))
def prior_gate_ok(g,r,ownership):
    return g.get('status')=='PASS' and g.get('fingerprint')==FP and g.get('source_manifest_sha256')==MAN and g.get('contract_run')==D5C and g.get('import_run')==E1 and g.get('account_projection_pass') is True and g.get('release_gate')=='V1_NO_GO' and Path(g['ownership']).resolve()==ownership.resolve() and r.get('B5_2E2B_GATE')=='PASS' and r.get('ACCOUNT_PREFIX_MATCH')=='2/2 PASS' and r.get('UNBOUND')=='2/2 PASS' and r.get('DB_WRITES')=='NO'
def identity_selftest():
    x=selftest();counts={'users':4,'auth_sessions':6,'couples':3,'current_couple_memberships':4,'couple_invites':3,'decisions':2};m={k:True for k in ACCOUNT_KEYS};rel={k:True for k in REL_KEYS};v={'status':'PASS','counts':{**{k:n+DELTAS.get(k,0) for k,n in counts.items()},'auth_sessions':10},'synthetic_users':4,'real_users':2,'distinct_wechat':2,'matches':[m,m],'relation':rel}
    x['PREFIX_PAIR']=prefix_pair('ABCDEF12','12345678')==['abcdef12','12345678']
    for n,a,b in [('DUP_PREFIX','abcdef12','ABCDEF12'),('FULL_ID_REJECT','123456789','12345678')]:
        try:prefix_pair(a,b);x[n]=False
        except RuntimeError:x[n]=True
    x['PROJECTION_PASS']=projection_ok(v,counts)
    x['SHARED_WECHAT_REJECT']=not projection_ok({**v,'distinct_wechat':1},counts)
    for key in ACCOUNT_KEYS:x['REJECT_ACCOUNT_'+key.upper()]=not projection_ok({**v,'matches':[m,{**m,key:False}]},counts)
    for key in REL_KEYS:x['REJECT_REL_'+key.upper()]=not projection_ok({**v,'relation':{**rel,key:False}},counts)
    for key in counts:x['REJECT_COUNT_'+key.upper()]=not projection_ok({**v,'counts':{**v['counts'],key:0}},counts)
    with __import__('tempfile').TemporaryDirectory() as tmp:
        own=Path(tmp)/'own.json';g={'status':'PASS','fingerprint':FP,'source_manifest_sha256':MAN,'contract_run':D5C,'import_run':E1,'account_projection_pass':True,'release_gate':'V1_NO_GO','ownership':str(own)};r={'B5_2E2B_GATE':'PASS','ACCOUNT_PREFIX_MATCH':'2/2 PASS','UNBOUND':'2/2 PASS','DB_WRITES':'NO'}
        x['PRIOR_GATE']=prior_gate_ok(g,r,own);x['PRIOR_GATE_REJECT']=not prior_gate_ok(g,{**r,'UNBOUND':'FAIL'},own)
    need(all(x.values()),'Identity selftest failed: '+','.join(k for k,v in x.items() if not v));return x
def binding_ok(v,counts):
    # The historical count is not proof of invalidation; assess that separately.
    m=copy.deepcopy(v)
    if len(m.get('matches',[]))!=2:return False
    for a in m['matches']:
        for k in ('one_valid_session','prior_session_revoked','no_other_valid_sessions'):a[k]=True
    return projection_ok(m,counts)

def session_summary_ok(v):
    c=v.get('session_counts',[]);states=v.get('old_states',[])
    return (len(c)==len(states)==2 and all(set(a)=={'total','active','revoked','expired_unrevoked'} and all(type(x) is int and x>=0 for x in a.values()) and a['total']==a['active']+a['revoked']+a['expired_unrevoked'] for a in c) and all(x in ('ACTIVE','REVOKED','EXPIRED','ABSENT') for x in states))

def safe_to_proceed(v):
    return session_summary_ok(v) and all(a['active']==1 for a in v['session_counts']) and all(x!='ACTIVE' for x in v['old_states'])

def old_denied(a):return a[0]==401 and cached(a[2])
def logout_ok(a):return a[0]==204 and a[1]==b'' and cached(a[2])
def extra_selftest():
    x=identity_selftest();c={'total':2,'active':1,'revoked':1,'expired_unrevoked':0};v={'session_counts':[c,c],'old_states':['REVOKED','EXPIRED']}
    x['SESSION_COUNTS']=session_summary_ok(v);x['SESSION_GATE']=safe_to_proceed(v)
    x['ACTIVE_OLD_REJECT']=not safe_to_proceed({**v,'old_states':['ACTIVE','REVOKED']})
    x['MULTIPLE_ACTIVE_REJECT']=not safe_to_proceed({**v,'session_counts':[c,{'total':3,'active':2,'revoked':1,'expired_unrevoked':0}]})
    x['NO_ACTIVE_REJECT']=not safe_to_proceed({**v,'session_counts':[c,{'total':1,'active':0,'revoked':1,'expired_unrevoked':0}]})
    x['COUNT_INCONSISTENCY_REJECT']=not session_summary_ok({**v,'session_counts':[c,{**c,'total':9}]})
    h=list(POLICY.items());x['OLD_401']=old_denied((401,b'',h));x['OLD_200_REJECT']=not old_denied((200,b'',h));x['LOGOUT_204']=logout_ok((204,b'',h));x['LOGOUT_BODY_REJECT']=not logout_ok((204,b'x',h))
    need(all(x.values()),'R2 selftest failed: '+','.join(k for k,v in x.items() if not v));return x
R2='B5_2E3B_R2_20261127_193806_66aad0ee'
DEFAULT_PREFIXES=('8cca93fd','afa18239'); DEFAULT_REL='0afc67d9'
def old_report_ok(r):
    return r.get('B5_2E3B_GATE')=='FAIL' and r.get('BOUND_RELATION')=='PASS' and r.get('OLD_SESSION_STATES_AFTER')=={'A':'REVOKED','B':'REVOKED'} and r.get('SUPPLIED_OLD_TOKENS_DENIED')=='2/2 PASS (HTTP and HTTPS)' and r.get('OLD_LOGOUT_CONFIRMED')==2 and r.get('SESSION_COUNTS_AFTER')=={'A':{'total':1,'active':0,'revoked':1,'expired_unrevoked':0},'B':{'total':3,'active':2,'revoked':1,'expired_unrevoked':0}}
def summary_ok(v):
    c=v.get('session_counts',[]);a=v.get('active_ids',[])
    return len(c)==len(a)==2 and all(set(x)=={'total','active','revoked','expired_unrevoked'} and all(type(n) is int and n>=0 for n in x.values()) and x['total']==x['active']+x['revoked']+x['expired_unrevoked'] and len(y)==len(set(y))==x['active'] for x,y in zip(c,a))
def unchanged(v,w,targets=(),new=0):
    if v['fingerprints']!=w['fingerprints'] or v['ids']!=w['ids'] or v['relation']!=w['relation']:return False
    if len(w['sessions'])!=len(v['sessions'])+new or not set(v['sessions'])<=set(w['sessions']):return False
    if any(w['counts'][k]!=n+(new if k=='auth_sessions' else 0) for k,n in v['counts'].items()):return False
    for k,a in v['sessions'].items():
        b=w['sessions'][k]
        if k in targets:
            if a['immutable']!=b['immutable'] or a['revoked'] is not None or b['revoked'] is None:return False
        elif a!=b:return False
    return True
R3='B5_2E3B_R3_20261127_194139_99ff16c5'
R3_POST=[{'total':1,'active':0,'revoked':1,'expired_unrevoked':0},{'total':4,'active':1,'revoked':3,'expired_unrevoked':0}]
WANT=[{'total':2,'active':1,'revoked':1,'expired_unrevoked':0},R3_POST[1]]
def r3_report_ok(r):
    return (r.get('B5_2E3B_GATE')=='FAIL' and r.get('BOUND_RELATION')=='PASS' and r.get('RESET_CONFIRMED')==2 and r.get('RESET_PRESERVATION')=='PASS' and r.get('PREVIOUS_OLD_TOKEN_REVOCATION')=='R2_REPORT_2/2_DENIED' and r.get('SESSION_COUNTS_FINAL')==dict(zip(('A','B'),R3_POST)) and r.get('FAILED_STAGE')=='Awaiting one fresh login on each device' and r.get('EXIT_CODE')==1)
def session_phase(v,counts):
    if not binding_ok(v,counts) or not summary_ok(v):return 'UNEXPECTED'
    c=v['session_counts']
    if v['counts']['auth_sessions']!=counts['auth_sessions']+sum(a['total'] for a in c):return 'UNEXPECTED'
    return 'A_LOGIN_NEEDED' if c==R3_POST else 'READY' if c==WANT else 'UNEXPECTED'
def r4_selftest():
    x=extra_selftest();counts={'users':4,'auth_sessions':6,'couples':3,'current_couple_memberships':4,'couple_invites':3,'decisions':2};m={k:True for k in ACCOUNT_KEYS};rel={k:True for k in REL_KEYS};v={'status':'PASS','counts':{**{k:n+DELTAS.get(k,0) for k,n in counts.items()},'auth_sessions':11},'synthetic_users':4,'real_users':2,'distinct_wechat':2,'matches':[m,m],'relation':rel,'session_counts':R3_POST,'active_ids':[[],['b']]}
    x['A_LOGIN_NEEDED']=session_phase(v,counts)=='A_LOGIN_NEEDED';w=copy.deepcopy(v);w['session_counts']=copy.deepcopy(WANT);w['active_ids']=[['a'],['b']];w['counts']['auth_sessions']=12;x['READY']=session_phase(w,counts)=='READY';x['EXTRA_SESSION_REJECT']=session_phase({**w,'counts':{**w['counts'],'auth_sessions':13}},counts)=='UNEXPECTED';x['INVALID_REL_REJECT']=session_phase({**w,'relation':{**rel,'active':False}},counts)=='UNEXPECTED';x['DUP_SESSION_REJECT']=session_phase({**w,'active_ids':[['a','a'],['b']]},counts)=='UNEXPECTED'
    prior={'B5_2E3B_GATE':'FAIL','BOUND_RELATION':'PASS','RESET_CONFIRMED':2,'RESET_PRESERVATION':'PASS','PREVIOUS_OLD_TOKEN_REVOCATION':'R2_REPORT_2/2_DENIED','SESSION_COUNTS_FINAL':dict(zip(('A','B'),R3_POST)),'FAILED_STAGE':'Awaiting one fresh login on each device','EXIT_CODE':1};x['R3_EVIDENCE']=r3_report_ok(prior);x['R3_WRONG_EVIDENCE_REJECT']=not r3_report_ok({**prior,'RESET_CONFIRMED':1})
    base={'fingerprints':{'users':'a'},'ids':['a','b'],'relation':{'active':True},'counts':{'auth_sessions':2,'users':2},'sessions':{'s1':{'immutable':'a','revoked':'old'},'s2':{'immutable':'b','revoked':None}}};after=copy.deepcopy(base);after['sessions']['s3']={'immutable':'c','revoked':None};after['counts']['auth_sessions']=3;x['ONE_NEW_SESSION']=unchanged(base,after,new=1);x['PHONE_OR_HISTORY_CHANGE_REJECT']=not unchanged(base,{**after,'sessions':{**after['sessions'],'s2':{'immutable':'b','revoked':'now'}}},new=1);x['OTHER_TABLE_REJECT']=not unchanged(base,{**after,'fingerprints':{'users':'b'}},new=1);x['MISSING_ROW_REJECT']=not unchanged(base,{**after,'sessions':{'s2':after['sessions']['s2'],'s3':after['sessions']['s3']}},new=1);need(all(x.values()),'R4 selftest failed: '+','.join(k for k,v in x.items() if not v));return x

R4='B5_2E3B_R4_20261127_194525_583896ec'
TITLES=['B5-E3C-\u7535\u8111\u53d1\u8d77\u6d4b\u8bd5','B5-E3D-\u624b\u673a\u53d1\u8d77\u6d4b\u8bd5']
# Read only scoped case metadata; never return IDs or titles in the final report.
DECISION_PROBE=DB_PROBE.replace("            import hashlib\n", """            q.execute('SELECT case_id,title,created_by,invitation_status,status,invitation_responded_at FROM decisions WHERE couple_id=%s',(cid,));cases=q.fetchall()
            decisions=[]
            for case_id,title,creator,invitation,case_status,responded in cases:
                decisions.append({'title_slot':p['titles'].index(title) if title in p['titles'] else -1,'creator_slot':uids.index(creator) if creator in uids else -1,'pending':invitation=='pending','created':case_status=='created','not_responded':responded is None})
            decisions.sort(key=lambda x:(x['title_slot'],x['creator_slot']))
            distinct_cases=len({x[0] for x in cases})
            import hashlib
""").replace("'status':'PASS','counts':counts,", "'status':'PASS','decision_projection':decisions,'distinct_cases':distinct_cases,'counts':counts,")

def r4_gate_ok(g,r,ownership):
    return (g.get('status')=='PASS' and g.get('fingerprint')==FP and g.get('source_manifest_sha256')==MAN and g.get('contract_run')==D5C and g.get('import_run')==E1 and Path(g['ownership']).resolve()==ownership.resolve() and g.get('bound_relation_pass') is True and g.get('account_projection_pass') is True and g.get('user_supplied_old_tokens_denied') is True and g.get('session_reset_confirmed') is True and g.get('one_valid_session_per_account') is True and g.get('release_gate')=='V1_NO_GO' and r.get('STATUS')=='PASS' and r.get('B5_2E3B_GATE')=='PASS' and r.get('SESSION_COUNTS_FINAL')==dict(zip(('A','B'),WANT)) and r.get('VALID_SESSIONS')=='2/2 PASS' and r.get('BOUND_RELATION')=='PASS' and r.get('ACCOUNT_PROJECTION_STABLE')=='PASS')

def decision_checks(v,counts):
    # Normalize ONLY the expected two new decision rows and formerly-empty relation;
    # retain every other R4 gate including exact account/session counts.
    rows=v.get('decision_projection',[])
    keys={'title_slot','creator_slot','pending','created','not_responded'}
    shape=isinstance(rows,list) and len(rows)==2 and all(isinstance(z,dict) and set(z)==keys for z in rows)
    checks={'EXACT_TWO_CASES':shape and v.get('distinct_cases')==2,
            'EXACT_TEST_TITLES':shape and [z['title_slot'] for z in rows]==[0,1],
            'A_CREATOR':shape and rows[0]['title_slot']==0 and rows[0]['creator_slot']==0,
            'B_CREATOR':shape and rows[1]['title_slot']==1 and rows[1]['creator_slot']==1,
            'BOTH_PENDING':shape and all(z['pending'] is True for z in rows),
            'BOTH_CREATED':shape and all(z['created'] is True for z in rows),
            'NO_RESPONSE_YET':shape and all(z['not_responded'] is True for z in rows),
            'GLOBAL_DECISION_DELTA':v.get('counts',{}).get('decisions')==counts['decisions']+2,
            'RELATION_NOT_EMPTY':v.get('relation',{}).get('no_decisions') is False}
    normalized=copy.deepcopy(v)
    normalized['counts']['decisions']-=2
    normalized['relation']['no_decisions']=True
    checks['RELATION_AND_SESSIONS']=session_phase(normalized,counts)=='READY' and all(all_exact(z,ACCOUNT_KEYS) for z in normalized['matches'])
    return checks

def e3e_selftest():
    x=r4_selftest();compile(DECISION_PROBE,'decision_probe','exec');x['DECISION_PROBE_SYNTAX']=True
    counts={'users':4,'auth_sessions':6,'couples':3,'current_couple_memberships':4,'couple_invites':3,'decisions':2}
    v={'status':'PASS','counts':{**{k:n+DELTAS.get(k,0) for k,n in counts.items()},'auth_sessions':12,'decisions':4},'synthetic_users':4,'real_users':2,'distinct_wechat':2,'matches':[{k:True for k in ACCOUNT_KEYS} for _ in range(2)],'relation':{**{k:True for k in REL_KEYS},'no_decisions':False},'session_counts':copy.deepcopy(WANT),'active_ids':[['a'],['b']],'distinct_cases':2,'decision_projection':[{'title_slot':i,'creator_slot':i,'pending':True,'created':True,'not_responded':True} for i in range(2)]}
    x['DECISIONS_PASS']=all(decision_checks(v,counts).values())
    for name,edit in [('WRONG_A',lambda w:w['decision_projection'][0].update(creator_slot=1)),('WRONG_B',lambda w:w['decision_projection'][1].update(creator_slot=0)),('WRONG_TITLE',lambda w:w['decision_projection'][1].update(title_slot=-1)),('DUP_CASE',lambda w:w.update(distinct_cases=1)),('EXTRA_CASE',lambda w:w['decision_projection'].append(w['decision_projection'][0])),('NOT_PENDING',lambda w:w['decision_projection'][0].update(pending=False)),('NOT_CREATED',lambda w:w['decision_projection'][0].update(created=False)),('ALREADY_RESPONDED',lambda w:w['decision_projection'][0].update(not_responded=False)),('WRONG_COUNT',lambda w:w['counts'].update(decisions=5)),('OTHER_TABLE',lambda w:w['counts'].update(couples=5)),('SESSION_DRIFT',lambda w:w['session_counts'][1].update(active=2)),('RELATION_DRIFT',lambda w:w['relation'].update(correct_partners=False)),('ACCOUNT_DRIFT',lambda w:w['matches'][0].update(one_valid_session=False))]:
        w=copy.deepcopy(v);edit(w);x['DECISION_REJECT_'+name]=not all(decision_checks(w,counts).values())
    own=Path('fixture-own.json');g={'status':'PASS','fingerprint':FP,'source_manifest_sha256':MAN,'contract_run':D5C,'import_run':E1,'ownership':str(own),'bound_relation_pass':True,'account_projection_pass':True,'user_supplied_old_tokens_denied':True,'session_reset_confirmed':True,'one_valid_session_per_account':True,'release_gate':'V1_NO_GO'};r={'STATUS':'PASS','B5_2E3B_GATE':'PASS','SESSION_COUNTS_FINAL':dict(zip(('A','B'),WANT)),'VALID_SESSIONS':'2/2 PASS','BOUND_RELATION':'PASS','ACCOUNT_PROJECTION_STABLE':'PASS'}
    x['R4_GATE_ACCEPT']=r4_gate_ok(g,r,own);x['R4_GATE_REJECT']=not r4_gate_ok(g,{**r,'VALID_SESSIONS':'FAIL'},own)
    need(all(x.values()),'E3E selftest failed: '+','.join(k for k,v in x.items() if not v));return x

R1_E3E='B5_2E3E_20261127_195141_82bda2bd'
# Local-only case titles, sorted by case ID, never included in saved reports.
# Separate mapping from creator so a title mismatch cannot masquerade as creator mismatch.
DIAGNOSTIC_PROBE=DB_PROBE.replace("            import hashlib\n", """            import hashlib
            q.execute('SELECT case_id,title,created_by,invitation_status,status,invitation_responded_at FROM decisions WHERE couple_id=%s',(cid,));cases=q.fetchall()
            diagnostic=[]
            for case_id,title,creator,invitation,case_status,responded in cases:
                diagnostic.append({'case_key':hashlib.sha256(str(case_id).encode()).hexdigest(),'title':title,'creator_slot':uids.index(creator) if creator in uids else -1,'pending':invitation=='pending','created':case_status=='created','not_responded':responded is None})
            diagnostic.sort(key=lambda x:x['case_key'])
            distinct_cases=len({x[0] for x in cases})
""").replace("'status':'PASS','counts':counts,", "'status':'PASS','diagnostic_cases':diagnostic,'distinct_cases':distinct_cases,'counts':counts,")

def diagnostic_shape(rows):
    keys={'case_key','title','creator_slot','pending','created','not_responded'}
    return isinstance(rows,list) and len(rows)==2 and all(isinstance(z,dict) and set(z)==keys and isinstance(z['title'],str) and bool(re.fullmatch('[0-9a-f]{64}',z['case_key'])) and type(z['creator_slot']) is int and z['creator_slot'] in (-1,0,1) and all(type(z[k]) is bool for k in ('pending','created','not_responded')) for z in rows) and len({z['case_key'] for z in rows})==2

def automatic_mapping(rows):
    if not diagnostic_shape(rows):return None
    slots=[next((i for i,z in enumerate(rows) if z['title']==t),-1) for t in TITLES]
    return slots if sorted(slots)==[0,1] else None

def explicit_mapping(rows,answer):
    # Choice is based ONLY on displayed title / independent user recollection.
    # Never derive the intended creator from database creator_slot.
    if not diagnostic_shape(rows) or rows[0]['title']==rows[1]['title'] or answer not in ('1','2'):return None
    a=int(answer)-1;return [a,1-a]

def normalized_cases(v,mapping):
    need(diagnostic_shape(v.get('diagnostic_cases')) and isinstance(mapping,list) and sorted(mapping)==[0,1],'Invalid independent case mapping')
    w=copy.deepcopy(v);rows=w['diagnostic_cases'];w['decision_projection']=[{'title_slot':i,**{k:rows[j][k] for k in ('creator_slot','pending','created','not_responded')}} for i,j in enumerate(mapping)]
    return w

def independent_checks(v,counts,mapping):
    checks=decision_checks(normalized_cases(v,mapping),counts)
    # Exact preset title is now a separate observation, not a substituted PASS.
    checks['INDEPENDENT_CASE_MAPPING']=checks.pop('EXACT_TEST_TITLES')
    return checks

def r1_e3e_ok(r):
    c=r.get('DECISION_CHECKS',{});return (r.get('STATUS')=='FAIL' and r.get('B5_2E3E_GATE')=='FAIL' and r.get('E3B_R4_GATE')=='PASS' and r.get('EXIT_CODE')==1 and r.get('FAILED_STAGE')=='Verifying actual decision creators and relation scope' and c.get('EXACT_TEST_TITLES') is False and c.get('EXACT_TWO_CASES') is True and c.get('BOTH_PENDING') is True and c.get('RELATION_AND_SESSIONS') is True and r.get('DB_WRITES')=='NO')

def r2_selftest():
    x=e3e_selftest();compile(DIAGNOSTIC_PROBE,'diagnostic_probe','exec');x['DIAGNOSTIC_PROBE_SYNTAX']=True
    counts={'users':4,'auth_sessions':6,'couples':3,'current_couple_memberships':4,'couple_invites':3,'decisions':2}
    rows=[{'case_key':str(i+1)*64,'title':TITLES[i],'creator_slot':i,'pending':True,'created':True,'not_responded':True} for i in range(2)]
    v={'status':'PASS','counts':{**{k:n+DELTAS.get(k,0) for k,n in counts.items()},'auth_sessions':12,'decisions':4},'synthetic_users':4,'real_users':2,'distinct_wechat':2,'matches':[{k:True for k in ACCOUNT_KEYS} for _ in range(2)],'relation':{**{k:True for k in REL_KEYS},'no_decisions':False},'session_counts':copy.deepcopy(WANT),'active_ids':[['a'],['b']],'distinct_cases':2,'diagnostic_cases':rows}
    x['AUTOMATIC_EXACT_MAPPING']=automatic_mapping(rows)==[0,1] and all(independent_checks(v,counts,[0,1]).values())
    flipped=copy.deepcopy(v);flipped['diagnostic_cases'].reverse();x['REVERSED_ROW_MAPPING']=automatic_mapping(flipped['diagnostic_cases'])==[1,0] and all(independent_checks(flipped,counts,[1,0]).values())
    w=copy.deepcopy(v);w['diagnostic_cases'][0]['title']='alternate A';w['diagnostic_cases'][1]['title']='alternate B';x['NO_GUESS_ON_TITLE_MISMATCH']=automatic_mapping(w['diagnostic_cases']) is None
    x['MANUAL_INDEPENDENT_MAPPING']=explicit_mapping(w['diagnostic_cases'],'1')==[0,1] and all(independent_checks(w,counts,[0,1]).values())
    x['WRONG_MANUAL_MAPPING_REJECTED']=not all(independent_checks(w,counts,[1,0]).values())
    wrong=copy.deepcopy(w);wrong['diagnostic_cases'][1]['creator_slot']=0;x['SAME_CREATOR_REJECTED']=not all(independent_checks(wrong,counts,[0,1]).values())
    wrong=copy.deepcopy(w);wrong['diagnostic_cases'][0]['creator_slot']=-1;x['UNKNOWN_CREATOR_REJECTED']=not all(independent_checks(wrong,counts,[0,1]).values())
    dup=copy.deepcopy(w);dup['diagnostic_cases'][1]['title']=dup['diagnostic_cases'][0]['title'];x['AMBIGUOUS_TITLE_REJECTED']=explicit_mapping(dup['diagnostic_cases'],'1') is None
    x['INVALID_CHOICE_REJECTED']=all(explicit_mapping(w['diagnostic_cases'],a) is None for a in ('','3','A','0'))
    dup=copy.deepcopy(w);dup['diagnostic_cases'][1]['case_key']=dup['diagnostic_cases'][0]['case_key'];x['DUPLICATE_CASE_REJECTED']=not diagnostic_shape(dup['diagnostic_cases'])
    x['NO_RAW_CASES_IN_CHECKS']=not any(z['title'] in json.dumps(independent_checks(w,counts,[0,1])) or z['case_key'] in json.dumps(independent_checks(w,counts,[0,1])) for z in w['diagnostic_cases'])
    r={'STATUS':'FAIL','B5_2E3E_GATE':'FAIL','E3B_R4_GATE':'PASS','EXIT_CODE':1,'FAILED_STAGE':'Verifying actual decision creators and relation scope','DECISION_CHECKS':{'EXACT_TEST_TITLES':False,'EXACT_TWO_CASES':True,'BOTH_PENDING':True,'RELATION_AND_SESSIONS':True},'DB_WRITES':'NO'}
    x['R1_EVIDENCE']=r1_e3e_ok(r);x['R1_WRONG_EVIDENCE_REJECTED']=not r1_e3e_ok({**r,'DB_WRITES':'YES'})
    need(all(x.values()),'R2 selftest failed: '+','.join(k for k,v in x.items() if not v));return x


E3E='B5_2E3E_R2_20261127_195359_7e02165b'
ACTUAL_TITLES=['\u5728\u5e72\u561b','\u5468\u672b\u4e00\u8d77\u770b\u4ec0\u4e48\u7535\u5f71']
EXPOSURE_UTC='2026-11-27 19:48:14'
AFTER_E3F=[WANT[0],{'total':5,'active':1,'revoked':4,'expired_unrevoked':0}]
ACCEPTED_PROBE=DB_PROBE.replace("            import hashlib\n", """            import hashlib
            q.execute('SELECT case_id,title,created_by,invitation_status,status,invitation_responded_at,option_a,reason_a,option_b,reason_b FROM decisions WHERE couple_id=%s',(cid,));cases=q.fetchall()
            diagnostic=[]
            for case_id,title,creator,invitation,case_status,responded,oa,ra,ob,rb in cases:
                diagnostic.append({'case_key':hashlib.sha256(str(case_id).encode()).hexdigest(),'title':title,'creator_slot':uids.index(creator) if creator in uids else -1,'accepted':invitation=='accepted','created':case_status=='created','responded':responded is not None,'no_proposals':all(x is None or x=='' for x in (oa,ra,ob,rb))})
            diagnostic.sort(key=lambda x:x['case_key'])
            q.execute('SELECT COUNT(*) FROM auth_sessions WHERE user_id=%s AND revoked_at IS NULL AND expires_at>UTC_TIMESTAMP() AND created_at>%s',(uids[1],p['exposure_utc']));phone_fresh=q.fetchone()[0]==1
""").replace("'status':'PASS','counts':counts,", "'status':'PASS','accepted_cases':diagnostic,'phone_fresh':phone_fresh,'counts':counts,")

def e3e_gate_ok(g,r,ownership):
    checks=r.get('DECISION_CHECKS',{})
    return (g.get('status')=='PASS' and g.get('fingerprint')==FP and g.get('source_manifest_sha256')==MAN and g.get('contract_run')==D5C and g.get('import_run')==E1 and Path(g['ownership']).resolve()==ownership.resolve() and g.get('bound_relation_run')==R4 and g.get('decision_creators_pass') is True and g.get('pending_cases')==2 and g.get('valid_sessions')==2 and g.get('case_mapping_source')=='USER_CONFIRMED_ACTUAL_TITLE_NOT_PRESET' and g.get('release_gate')=='V1_NO_GO' and r.get('STATUS')=='PASS' and r.get('B5_2E3E_GATE')=='PASS' and r.get('DECISION_CREATORS')=='2/2 PASS' and r.get('PENDING_CASES')=='2/2 PASS' and r.get('ACTUAL_CREATOR_DISTRIBUTION')=={'A':1,'B':1,'OTHER':0} and r.get('SESSION_COUNTS')==dict(zip(('A','B'),WANT)) and bool(checks) and all(x is True for x in checks.values()) and g.get('decision_checks')==checks and r.get('DB_WRITES')=='NO')

def accepted_checks(v,counts):
    rows=v.get('accepted_cases',[]);keys={'case_key','title','creator_slot','accepted','created','responded','no_proposals'}
    shape=isinstance(rows,list) and len(rows)==2 and all(isinstance(z,dict) and set(z)==keys and isinstance(z['title'],str) and isinstance(z['case_key'],str) and re.fullmatch('[0-9a-f]{64}',z['case_key']) and type(z['creator_slot']) is int and all(type(z[k]) is bool for k in ('accepted','created','responded','no_proposals')) for z in rows) and len({z['case_key'] for z in rows})==2
    titles=shape and set(z['title'] for z in rows)==set(ACTUAL_TITLES)
    norm=copy.deepcopy(v);norm['counts']['decisions']-=2;norm['relation']['no_decisions']=True
    return {'TWO_DISTINCT_CASES':bool(shape),'ACTUAL_TITLES':bool(titles),'A_CREATOR':bool(titles and any(z['title']==ACTUAL_TITLES[0] and z['creator_slot']==0 for z in rows)),'B_CREATOR':bool(titles and any(z['title']==ACTUAL_TITLES[1] and z['creator_slot']==1 for z in rows)),'BOTH_ACCEPTED':bool(shape and all(z['accepted'] for z in rows)),'RESPONSE_TIMESTAMPS':bool(shape and all(z['responded'] for z in rows)),'BOTH_CREATED':bool(shape and all(z['created'] for z in rows)),'NO_PROPOSALS':bool(shape and all(z['no_proposals'] for z in rows)),'RELATION_NONEMPTY':v['relation']['no_decisions'] is False,'RELATION_AND_COUNTS':projection_ok(norm,counts),'GLOBAL_SESSION_COUNT':v['counts']['auth_sessions']==counts['auth_sessions']+7,'SESSION_COUNTS':summary_ok(v) and v['session_counts']==AFTER_E3F,'PHONE_FRESH_AFTER_EXPOSURE':v.get('phone_fresh') is True}

def e3g_selftest():
    x=r2_selftest();compile(ACCEPTED_PROBE,'accepted_probe','exec');x['ACCEPTED_PROBE_SYNTAX']=True
    counts={'users':4,'auth_sessions':6,'couples':3,'current_couple_memberships':4,'couple_invites':3,'decisions':2,'notifications':0}
    v={'status':'PASS','counts':{**{k:n+DELTAS.get(k,0) for k,n in counts.items()},'auth_sessions':13,'decisions':4},'synthetic_users':4,'real_users':2,'distinct_wechat':2,'matches':[{k:True for k in ACCOUNT_KEYS} for _ in range(2)],'relation':{**{k:True for k in REL_KEYS},'no_decisions':False},'session_counts':copy.deepcopy(AFTER_E3F),'active_ids':[['a'],['b']],'phone_fresh':True,'accepted_cases':[{'case_key':str(i+1)*64,'title':ACTUAL_TITLES[i],'creator_slot':i,'accepted':True,'created':True,'responded':True,'no_proposals':True} for i in range(2)]}
    x['ACCEPTED_PASS']=all(accepted_checks(v,counts).values())
    for name,edit in [('PENDING',lambda w:w['accepted_cases'][0].update(accepted=False)),('NO_RESPONSE',lambda w:w['accepted_cases'][1].update(responded=False)),('PROPOSAL',lambda w:w['accepted_cases'][0].update(no_proposals=False)),('WRONG_CREATOR',lambda w:w['accepted_cases'][1].update(creator_slot=0)),('WRONG_TITLE',lambda w:w['accepted_cases'][1].update(title='wrong')),('DUP_CASE',lambda w:w['accepted_cases'][1].update(case_key=w['accepted_cases'][0]['case_key'])),('STALE_PHONE',lambda w:w.update(phone_fresh=False)),('EXTRA_SESSION',lambda w:w['session_counts'][1].update(active=2)),('EXTRA_DATA',lambda w:w['counts'].update(notifications=1)),('WRONG_REL',lambda w:w['relation'].update(active=False))]:
        w=copy.deepcopy(v);edit(w);x['E3G_REJECT_'+name]=not all(accepted_checks(w,counts).values())
    o=Path('fixture-own.json');checks={'A_CREATOR':True,'B_CREATOR':True};g={'status':'PASS','fingerprint':FP,'source_manifest_sha256':MAN,'contract_run':D5C,'import_run':E1,'ownership':str(o),'bound_relation_run':R4,'decision_creators_pass':True,'pending_cases':2,'valid_sessions':2,'case_mapping_source':'USER_CONFIRMED_ACTUAL_TITLE_NOT_PRESET','release_gate':'V1_NO_GO','decision_checks':checks};r={'STATUS':'PASS','B5_2E3E_GATE':'PASS','DECISION_CREATORS':'2/2 PASS','PENDING_CASES':'2/2 PASS','ACTUAL_CREATOR_DISTRIBUTION':{'A':1,'B':1,'OTHER':0},'SESSION_COUNTS':dict(zip(('A','B'),WANT)),'DECISION_CHECKS':checks,'DB_WRITES':'NO'}
    x['E3E_GATE']=e3e_gate_ok(g,r,o);x['E3E_GATE_REJECT']=not e3e_gate_ok(g,{**r,'DECISION_CREATORS':'FAIL'},o)
    need(all(x.values()),'E3G selftest failed: '+','.join(k for k,b in x.items() if not b));return x


E3G='B5_2E3G_20261127_195915_1aed3dc0'
E4A_R1='B5_2E4A_20261127_200211_838a58d9'
R2_BASE=[{'total':3,'active':1,'revoked':2,'expired_unrevoked':0},copy.deepcopy(AFTER_E3F[1])]

def r1_baseline_ok(r):
    return (r.get('STATUS')=='FAIL' and r.get('B5_2E4A_GATE')=='FAIL' and r.get('EXIT_CODE')==1 and r.get('FAILED_STAGE')=='Recording original session and business state' and r.get('ERROR')=='Original E3G scope changed; do not log out yet' and r.get('SESSION_COUNTS_BEFORE')==dict(zip(('A','B'),R2_BASE)) and r.get('AUTH_LOGOUT_REQUESTS')==0 and r.get('RELEASE_GATE')=='V1_NO_GO' and r.get('D1_SOURCE')=='140/140 PASS' and r.get('FROZEN_PAYLOAD')=='56/56 PASS' and r.get('RUNNING_APP_SOURCE')=='73/73 PASS')

def refreshed_checks(v,counts):
    # All business, identity, membership and phone freshness predicates still apply.
    # Only the two historical absolute session counters are rebased to the witnessed R1 state.
    checks=accepted_checks(v,counts)
    checks['SESSION_COUNTS']=summary_ok(v) and v['session_counts']==R2_BASE
    checks['GLOBAL_SESSION_COUNT']=v['counts']['auth_sessions']==counts['auth_sessions']+sum(x['total'] for x in R2_BASE)
    checks['ROW_COUNT_MATCH']=len(v.get('sessions',{}))==v['counts']['auth_sessions']
    checks['ALL_ACTIVE_IDS_PRESENT']=all(k in v.get('sessions',{}) and v['sessions'][k]['revoked'] is None for group in v['active_ids'] for k in group)
    return checks


def e3g_gate_ok(g,r,ownership):
    return (g.get('status')=='PASS' and g.get('fingerprint')==FP and g.get('source_manifest_sha256')==MAN and Path(g['ownership']).resolve()==ownership.resolve() and g.get('creator_run')==E3E and g.get('accepted_cases')==2 and g.get('release_gate')=='V1_NO_GO' and r.get('B5_2E3G_GATE')=='PASS' and r.get('ACCEPTED_CASES')=='2/2 PASS' and r.get('DECISION_CREATORS')=='2/2 PASS' and r.get('DB_WRITES')=='NO' and bool(r.get('CHECKS')) and all(v is True for v in r['CHECKS'].values()) and g.get('checks')==r['CHECKS'])

def transition_ok(base,after,phase):
    # Only A's original active row may acquire a revocation timestamp; exactly one new A session on login.
    if not summary_ok(base) or not summary_ok(after) or base['session_counts'] not in (AFTER_E3F,R2_BASE):return False
    a=base['active_ids'][0][0];b=base['active_ids'][1][0]
    expected=copy.deepcopy(base['session_counts'])
    expected[0].update(active=0,revoked=expected[0]['revoked']+1)
    if phase=='LOGIN':expected[0].update(total=expected[0]['total']+1,active=1)
    elif phase!='LOGOUT':return False
    if after['session_counts']!=expected or after['active_ids'][1]!=[b]:return False
    if after.get('accepted_cases')!=base.get('accepted_cases') or after.get('phone_fresh') is not True:return False
    for i,m in enumerate(after['matches']):
        for k in ACCOUNT_KEYS-{'one_valid_session','no_other_valid_sessions','prior_session_revoked'}:
            if m.get(k) is not True:return False
    if not unchanged(base,after,targets=(a,),new=int(phase=='LOGIN')):return False
    if phase=='LOGOUT':return after['active_ids'][0]==[]
    new=set(after['sessions'])-set(base['sessions'])
    return len(new)==1 and set(after['active_ids'][0])==new and after['sessions'][next(iter(new))]['revoked'] is None

def e4_selftest():
    x=e3g_selftest()
    v={'session_counts':copy.deepcopy(AFTER_E3F),'active_ids':[['a'],['b']],'fingerprints':{'users':'u','decisions':'d'},'ids':['A','B'],'relation':{'active':True},'counts':{'auth_sessions':7,'decisions':2},'sessions':{k:{'immutable':k,'revoked':None if k in ('a','b') else 'old'} for k in ('a','b','x1','x2','x3','x4','x5')},'accepted_cases':[1,2],'phone_fresh':True,'matches':[{k:True for k in ACCOUNT_KEYS} for _ in range(2)]}
    w=copy.deepcopy(v);w['sessions']['a']['revoked']='now';w['active_ids'][0]=[];w['session_counts'][0].update(active=0,revoked=2)
    z=copy.deepcopy(w);z['sessions']['new']={'immutable':'new','revoked':None};z['active_ids'][0]=['new'];z['session_counts'][0].update(active=1,total=3);z['counts']['auth_sessions']+=1
    x['E4_LOGOUT_EXACT']=transition_ok(v,w,'LOGOUT');x['E4_LOGIN_EXACT']=transition_ok(v,z,'LOGIN')
    x['E4_LOCAL_ONLY_LOGOUT_REJECT']=not transition_ok(v,v,'LOGOUT')
    for name,edit in [('PHONE_CHANGED',lambda t:t['sessions']['b'].update(immutable='different')),('HISTORY_CHANGED',lambda t:t['sessions']['x1'].update(revoked='new')),('BUSINESS_CHANGED',lambda t:t['fingerprints'].update(decisions='different')),('OLD_ACTIVE',lambda t:t['sessions']['a'].update(revoked=None)),('EXTRA_SESSION',lambda t:t['sessions'].update(extra={'immutable':'extra','revoked':None})),('WRONG_ACTIVE',lambda t:t['active_ids'].__setitem__(0,['a'])),('CASE_CHANGED',lambda t:t.update(accepted_cases=[2,3]))]:
        t=copy.deepcopy(z);edit(t);x['E4_REJECT_'+name]=not transition_ok(v,t,'LOGIN')
    o=Path('fixture-own.json');checks={'A_CREATOR':True};g={'status':'PASS','fingerprint':FP,'source_manifest_sha256':MAN,'ownership':str(o),'creator_run':E3E,'accepted_cases':2,'checks':checks,'release_gate':'V1_NO_GO'};r={'B5_2E3G_GATE':'PASS','ACCEPTED_CASES':'2/2 PASS','DECISION_CREATORS':'2/2 PASS','DB_WRITES':'NO','CHECKS':checks}
    x['E4_PRIOR_GATE']=e3g_gate_ok(g,r,o);x['E4_PRIOR_GATE_REJECT']=not e3g_gate_ok(g,{**r,'ACCEPTED_CASES':'FAIL'},o)
    # Repeat real transition predicates on the observed R1 baseline, including its extra revoked A row.
    v2=copy.deepcopy(v);v2['session_counts']=copy.deepcopy(R2_BASE);v2['sessions']['priorA']={'immutable':'priorA','revoked':'old'};v2['counts']['auth_sessions']+=1
    w2=copy.deepcopy(v2);w2['sessions']['a']['revoked']='now';w2['active_ids'][0]=[];w2['session_counts'][0].update(active=0,revoked=3)
    z2=copy.deepcopy(w2);z2['sessions']['new']={'immutable':'new','revoked':None};z2['active_ids'][0]=['new'];z2['session_counts'][0].update(total=4,active=1);z2['counts']['auth_sessions']+=1
    x['R2_LOGOUT_EXACT']=transition_ok(v2,w2,'LOGOUT');x['R2_LOGIN_EXACT']=transition_ok(v2,z2,'LOGIN') and unchanged(w2,z2,new=1)
    x['R2_LOCAL_ONLY_LOGOUT_REJECT']=not transition_ok(v2,v2,'LOGOUT')
    bad=copy.deepcopy(z2);bad['sessions']['priorA']['revoked']='changed';x['R2_PRIOR_ROW_CHANGE_REJECT']=not transition_ok(v2,bad,'LOGIN')
    bad=copy.deepcopy(z2);bad['sessions']['b']['revoked']='changed';x['R2_PHONE_CHANGE_REJECT']=not transition_ok(v2,bad,'LOGIN')
    bad=copy.deepcopy(z2);bad['session_counts'][0]['active']=2;x['R2_EXTRA_ACTIVE_REJECT']=not transition_ok(v2,bad,'LOGIN')
    counts={'users':4,'auth_sessions':6,'couples':3,'current_couple_memberships':4,'couple_invites':3,'decisions':2,'notifications':0}
    b={'status':'PASS','counts':{**{k:n+DELTAS.get(k,0) for k,n in counts.items()},'auth_sessions':14,'decisions':4},'synthetic_users':4,'real_users':2,'distinct_wechat':2,'matches':[{k:True for k in ACCOUNT_KEYS} for _ in range(2)],'relation':{**{k:True for k in REL_KEYS},'no_decisions':False},'session_counts':copy.deepcopy(R2_BASE),'active_ids':[['a'],['b']],'sessions':{k:{'revoked':None if k in ('a','b') else 'old'} for k in ['a','b']+[str(i) for i in range(12)]},'phone_fresh':True,'accepted_cases':[{'case_key':str(i+1)*64,'title':ACTUAL_TITLES[i],'creator_slot':i,'accepted':True,'created':True,'responded':True,'no_proposals':True} for i in range(2)]}
    x['R2_BASELINE_ACCEPT']=all(refreshed_checks(b,counts).values())
    for name,edit in [('EXTRA_GLOBAL_SESSION',lambda t:t['counts'].update(auth_sessions=15)),('PHONE_DRIFT',lambda t:t['session_counts'][1].update(total=6,revoked=5)),('CASE_DRIFT',lambda t:t['accepted_cases'][0].update(accepted=False)),('MISSING_ACTIVE_ROW',lambda t:t['sessions'].pop('a')),('STALE_PHONE',lambda t:t.update(phone_fresh=False))]:
        bad=copy.deepcopy(b);edit(bad);x['R2_BASELINE_REJECT_'+name]=not all(refreshed_checks(bad,counts).values())
    r={'STATUS':'FAIL','B5_2E4A_GATE':'FAIL','EXIT_CODE':1,'FAILED_STAGE':'Recording original session and business state','ERROR':'Original E3G scope changed; do not log out yet','SESSION_COUNTS_BEFORE':dict(zip(('A','B'),R2_BASE)),'AUTH_LOGOUT_REQUESTS':0,'RELEASE_GATE':'V1_NO_GO','D1_SOURCE':'140/140 PASS','FROZEN_PAYLOAD':'56/56 PASS','RUNNING_APP_SOURCE':'73/73 PASS'}
    x['R2_R1_EVIDENCE']=r1_baseline_ok(r);x['R2_R1_EVIDENCE_REJECT']=not r1_baseline_ok({**r,'AUTH_LOGOUT_REQUESTS':1})
    need(all(x.values()),'E4 selftest failed: '+','.join(k for k,b in x.items() if not b));return x

E4A_R2='B5_2E4A_R2_20261127_200435_0e55d3cf'
R3_OUT=[{'total':3,'active':0,'revoked':3,'expired_unrevoked':0},copy.deepcopy(AFTER_E3F[1])]
R3_READY=[{'total':4,'active':1,'revoked':3,'expired_unrevoked':0},copy.deepcopy(AFTER_E3F[1])]

def r2_exit_witness_ok(r):
    b=r.get('BASELINE_CHECKS',{})
    return (r.get('STATUS')=='FAIL' and r.get('B5_2E4A_GATE')=='FAIL' and r.get('EXIT_CODE')==1 and r.get('FAILED_STAGE')=='Validating R1 evidence and current session baseline' and r.get('ERROR')=='R2 baseline differs; do not log out yet' and r.get('SESSION_COUNTS_BEFORE')==dict(zip(('A','B'),R3_OUT)) and r.get('AUTH_LOGOUT_REQUESTS')==0 and r.get('RELEASE_GATE')=='V1_NO_GO' and r.get('D1_SOURCE')=='140/140 PASS' and r.get('FROZEN_PAYLOAD')=='56/56 PASS' and r.get('RUNNING_APP_SOURCE')=='73/73 PASS' and set(b)=={'TWO_DISTINCT_CASES','ACTUAL_TITLES','A_CREATOR','B_CREATOR','BOTH_ACCEPTED','RESPONSE_TIMESTAMPS','BOTH_CREATED','NO_PROPOSALS','RELATION_NONEMPTY','RELATION_AND_COUNTS','GLOBAL_SESSION_COUNT','SESSION_COUNTS','PHONE_FRESH_AFTER_EXPOSURE','ROW_COUNT_MATCH','ALL_ACTIVE_IDS_PRESENT'} and all(v is (k not in {'RELATION_AND_COUNTS','SESSION_COUNTS'}) for k,v in b.items()))

def live_checks(v,counts,expected):
    checks=accepted_checks(v,counts)
    normalized=copy.deepcopy(v);normalized['counts']['decisions']-=2;normalized['relation']['no_decisions']=True
    # For logged-out A only, validate actual false session predicates before normalization.
    if expected[0]['active']==0:
        m=normalized['matches'][0]
        allowed=(m.get('one_valid_session') is False and m.get('no_other_valid_sessions') is False and m.get('prior_session_revoked') is True)
        m['one_valid_session']=True;m['no_other_valid_sessions']=True
    else:allowed=True
    checks['RELATION_AND_COUNTS']=allowed and projection_ok(normalized,counts)
    checks['SESSION_COUNTS']=summary_ok(v) and v['session_counts']==expected
    checks['GLOBAL_SESSION_COUNT']=v['counts']['auth_sessions']==counts['auth_sessions']+sum(x['total'] for x in expected)
    checks['ROW_COUNT_MATCH']=len(v.get('sessions',{}))==v['counts']['auth_sessions']
    active=[k for group in v['active_ids'] for k in group]
    checks['ALL_ACTIVE_IDS_PRESENT']=len(set(active))==len(active) and all(k in v.get('sessions',{}) and v['sessions'][k]['revoked'] is None for k in active)
    return checks

def resume_login_ok(v,z,counts):
    return (all(live_checks(v,counts,R3_OUT).values()) and all(live_checks(z,counts,R3_READY).values()) and unchanged(v,z,new=1) and z['active_ids'][1]==v['active_ids'][1] and set(z['active_ids'][0])==set(z['sessions'])-set(v['sessions']) and z['accepted_cases']==v['accepted_cases'])

def rotation_r3_ok(v,z,counts,phase):
    expected=copy.deepcopy(R3_READY);expected[0].update(active=0,revoked=4)
    if phase=='LOGIN':expected[0].update(total=5,active=1)
    elif phase!='LOGOUT':return False
    if not all(live_checks(v,counts,R3_READY).values()) or not all(live_checks(z,counts,expected).values()):return False
    a=v['active_ids'][0][0]
    if z['active_ids'][1]!=v['active_ids'][1] or z['accepted_cases']!=v['accepted_cases'] or not unchanged(v,z,targets=(a,),new=int(phase=='LOGIN')):return False
    return z['active_ids'][0]==[] if phase=='LOGOUT' else set(z['active_ids'][0])==set(z['sessions'])-set(v['sessions'])

def r3_selftest():
    x=e4_selftest()
    counts={'users':4,'auth_sessions':6,'couples':3,'current_couple_memberships':4,'couple_invites':3,'decisions':2,'notifications':0}
    v={'status':'PASS','counts':{**{k:n+DELTAS.get(k,0) for k,n in counts.items()},'auth_sessions':14,'decisions':4},'synthetic_users':4,'real_users':2,'distinct_wechat':2,'matches':[{k:True for k in ACCOUNT_KEYS} for _ in range(2)],'relation':{**{k:True for k in REL_KEYS},'no_decisions':False},'session_counts':copy.deepcopy(R3_OUT),'active_ids':[[],['b']],'sessions':{k:{'immutable':k,'revoked':None if k=='b' else 'old'} for k in ['b']+[str(i) for i in range(13)]},'phone_fresh':True,'accepted_cases':[{'case_key':str(i+1)*64,'title':ACTUAL_TITLES[i],'creator_slot':i,'accepted':True,'created':True,'responded':True,'no_proposals':True} for i in range(2)],'ids':['A','B'],'fingerprints':{'users':'u','decisions':'d'}}
    v['matches'][0].update(one_valid_session=False,no_other_valid_sessions=False)
    z=copy.deepcopy(v);z['matches'][0].update(one_valid_session=True,no_other_valid_sessions=True);z['session_counts']=copy.deepcopy(R3_READY);z['active_ids'][0]=['a'];z['sessions']['a']={'immutable':'a','revoked':None};z['counts']['auth_sessions']+=1
    w=copy.deepcopy(z);w['matches'][0].update(one_valid_session=False,no_other_valid_sessions=False);w['session_counts'][0].update(active=0,revoked=4);w['active_ids'][0]=[];w['sessions']['a']['revoked']='now'
    t=copy.deepcopy(w);t['matches'][0].update(one_valid_session=True,no_other_valid_sessions=True);t['session_counts'][0].update(total=5,active=1);t['active_ids'][0]=['new'];t['sessions']['new']={'immutable':'new','revoked':None};t['counts']['auth_sessions']+=1
    x.update(R3_OUT_ACCEPT=all(live_checks(v,counts,R3_OUT).values()),R3_READY_ACCEPT=all(live_checks(z,counts,R3_READY).values()),R3_RESUME_LOGIN=resume_login_ok(v,z,counts),R3_MONITORED_LOGOUT=rotation_r3_ok(z,w,counts,'LOGOUT'),R3_MONITORED_LOGIN=rotation_r3_ok(z,t,counts,'LOGIN') and unchanged(w,t,new=1),R3_NO_LOGOUT_REJECT=not rotation_r3_ok(z,z,counts,'LOGOUT'))
    for name,edit in [('PHONE_CHANGE',lambda q:q['sessions']['b'].update(immutable='wrong')),('HISTORY_CHANGE',lambda q:q['sessions']['0'].update(revoked='wrong')),('BUSINESS_CHANGE',lambda q:q['fingerprints'].update(users='wrong')),('EXTRA_ACTIVE',lambda q:q['session_counts'][0].update(active=2)),('CASE_CHANGE',lambda q:q['accepted_cases'][0].update(accepted=False)),('REL_CHANGE',lambda q:q['relation'].update(active=False))]:
        bad=copy.deepcopy(t);edit(bad);x['R3_REJECT_'+name]=not rotation_r3_ok(z,bad,counts,'LOGIN')
    bad=copy.deepcopy(v);bad['matches'][0]['one_valid_session']=True;x['R3_INCONSISTENT_LOGOUT_REJECT']=not all(live_checks(bad,counts,R3_OUT).values())
    b=live_checks(v,counts,R3_OUT);b['RELATION_AND_COUNTS']=False;b['SESSION_COUNTS']=False
    r={'STATUS':'FAIL','B5_2E4A_GATE':'FAIL','EXIT_CODE':1,'FAILED_STAGE':'Validating R1 evidence and current session baseline','ERROR':'R2 baseline differs; do not log out yet','SESSION_COUNTS_BEFORE':dict(zip(('A','B'),R3_OUT)),'AUTH_LOGOUT_REQUESTS':0,'RELEASE_GATE':'V1_NO_GO','D1_SOURCE':'140/140 PASS','FROZEN_PAYLOAD':'56/56 PASS','RUNNING_APP_SOURCE':'73/73 PASS','BASELINE_CHECKS':b}
    x['R3_R2_EVIDENCE']=r2_exit_witness_ok(r);x['R3_R2_EVIDENCE_REJECT']=not r2_exit_witness_ok({**r,'AUTH_LOGOUT_REQUESTS':1})
    need(all(x.values()),'R3 selftest failed: '+','.join(k for k,b in x.items() if not b));return x


E4A_R3='B5_2E4A_R3_20261127_200645_e5179719'
# Same read-only transaction and ownership guards; only extra metadata, no token output.
ROTATION_PROBE=ACCEPTED_PROBE.replace("            q.execute('SELECT session_id,user_id,token_hash,created_at,expires_at,revoked_at FROM auth_sessions')", """            q.execute('SELECT * FROM users')
            cols=[x[0] for x in q.description]; assert 'user_id' in cols and 'last_login_at' in cols
            ui=cols.index('user_id');li=cols.index('last_login_at');ur=q.fetchall();ar=[row for row in ur if row[ui]==uids[0]];assert len(ar)==1
            def digest(rows):return hashlib.sha256(json.dumps(sorted(json.dumps(row,default=str,ensure_ascii=True) for row in rows)).encode()).hexdigest()
            a=ar[0];users_scope={'other_users':digest([row for row in ur if row[ui]!=uids[0]]),'a_except_login':digest([a[:li]+a[li+1:]]),'a_last_login':str(a[li]) if a[li] is not None else None}
            q.execute('SELECT session_id,user_id,token_hash,created_at,expires_at,revoked_at FROM auth_sessions')""").replace("'revoked':str(row[-1]) if row[-1] is not None else None}","'revoked':str(row[-1]) if row[-1] is not None else None,'created':str(row[3]),'owner_slot':uids.index(row[1]) if row[1] in uids else -1}").replace("'fingerprints':fingerprints,'sessions':sessions", "'fingerprints':fingerprints,'users_scope':users_scope,'sessions':sessions")

def r3_resume_report_ok(r):
    return (r.get('STATUS')=='FAIL' and r.get('B5_2E4A_GATE')=='FAIL' and r.get('EXIT_CODE')==1 and r.get('FAILED_STAGE')=='Awaiting initial computer login only' and r.get('ERROR')=='Initial login or preservation failed; no further actions' and r.get('SESSION_COUNTS_AT_ENTRY')==dict(zip(('A','B'),R3_OUT)) and r.get('SESSION_COUNTS_AFTER_RESUME')==dict(zip(('A','B'),R3_READY)) and r.get('AUTH_LOGOUT_REQUESTS')==0 and r.get('RELEASE_GATE')=='V1_NO_GO' and r.get('RUNNING_APP_SOURCE')=='73/73 PASS' and bool(r.get('BASELINE_CHECKS')) and all(x is True for x in r['BASELINE_CHECKS'].values()))

def timestamp(x):
    try:return datetime.fromisoformat(x)
    except (TypeError,ValueError):return None

def baseline_r4(v,counts):
    expected=copy.deepcopy(v['session_counts']);a,b=expected
    checks=live_checks(v,counts,expected)
    checks['HEALTHY_A_HISTORY']=a['total']>=4 and a['active'] in (0,1) and a['revoked']==a['total']-a['active'] and a['expired_unrevoked']==0
    checks['EXACT_B_HISTORY']=b==AFTER_E3F[1]
    checks['USER_SCOPE_PRESENT']=set(v.get('users_scope',{}))=={'other_users','a_except_login','a_last_login'} and timestamp(v['users_scope']['a_last_login']) is not None
    checks['ACTIVE_OWNER_MATCH']=all(v['sessions'].get(k,{}).get('owner_slot')==i for i,g in enumerate(v['active_ids']) for k in g)
    checks['FINGERPRINT_TABLE_SET']=set(v['fingerprints'])==set(counts)-{'auth_sessions'}
    return checks

def rotation_r4_checks(v,z,counts,phase):
    a=v['session_counts'][0]; expected=copy.deepcopy(v['session_counts']);out=expected[0]
    login=phase=='LOGIN';logout=phase=='LOGOUT'
    if login:out.update(total=a['total']+1,active=1)
    if logout:out.update(active=0,revoked=a['revoked']+1)
    previous=v['sessions'];current=z['sessions'];added=set(current)-set(previous);target=set(v['active_ids'][0]) if logout else set()
    vs=v['users_scope'];zs=z['users_scope'];oldtime=timestamp(vs['a_last_login']);newtime=timestamp(zs['a_last_login'])
    checks={'VALID_PHASE':(login and a['active']==0) or (logout and a['active']==1), 'START_SCOPE':all(baseline_r4(v,counts).values()),'END_SCOPE':all(baseline_r4(z,counts).values()),'EXPECTED_SESSION_COUNTS':z['session_counts']==expected,'COUNTS_EXACT':set(v['counts'])==set(z['counts']) and all(z['counts'][k]==n+int(login and k=='auth_sessions') for k,n in v['counts'].items()),'RELATION_AND_IDENTITIES_UNCHANGED':v['ids']==z['ids'] and v['relation']==z['relation'],'CASES_UNCHANGED':v['accepted_cases']==z['accepted_cases'],'PHONE_ACTIVE_ID_UNCHANGED':v['active_ids'][1]==z['active_ids'][1], 'NON_USER_TABLES_UNCHANGED':{k:x for k,x in v['fingerprints'].items() if k!='users'}=={k:x for k,x in z['fingerprints'].items() if k!='users'},'OTHER_USERS_UNCHANGED':vs['other_users']==zs['other_users'],'A_OTHER_FIELDS_UNCHANGED':vs['a_except_login']==zs['a_except_login'],'EXACT_NEW_SESSION_COUNT':len(added)==int(login) and set(previous)<=set(current),'PRIOR_SESSION_ROWS_EXACT':all(k in current and (current[k]==old if k not in target else old['revoked'] is None and current[k]['revoked'] is not None and {j:x for j,x in old.items() if j!='revoked'}=={j:x for j,x in current[k].items() if j!='revoked'}) for k,old in previous.items())}
    if login:
        checks['A_ACTIVE_SESSION_EXACT']=len(added)==1 and set(z['active_ids'][0])==added and all(current[k]['owner_slot']==0 and current[k]['revoked'] is None for k in added)
        checks['A_LOGIN_TIMESTAMP_MATCH']=oldtime is not None and newtime is not None and newtime>=oldtime and len(added)==1 and all(timestamp(current[k]['created'])==newtime for k in added)
    else:
        checks['A_ACTIVE_SESSION_EXACT']=z['active_ids'][0]==[]
        checks['A_LOGIN_TIMESTAMP_MATCH']=vs==zs and v['fingerprints']['users']==z['fingerprints']['users']
    return checks

def e4a_r4_selftest():
    x=r3_selftest();compile(ROTATION_PROBE,'rotation_probe','exec');x['R4_PROBE_SYNTAX']=True
    x['R4_PROBE_SCOPE_PRESENT']='users_scope' in ROTATION_PROBE and "'owner_slot':uids.index(row[1])" in ROTATION_PROBE and 'START TRANSACTION READ ONLY' in ROTATION_PROBE
    counts={'users':4,'auth_sessions':6,'couples':3,'current_couple_memberships':4,'couple_invites':3,'decisions':2,'notifications':0}
    v={'status':'PASS','counts':{**{k:n+DELTAS.get(k,0) for k,n in counts.items()},'auth_sessions':15,'decisions':4},'synthetic_users':4,'real_users':2,'distinct_wechat':2,'matches':[{k:True for k in ACCOUNT_KEYS} for _ in range(2)],'relation':{**{k:True for k in REL_KEYS},'no_decisions':False},'session_counts':copy.deepcopy(R3_READY),'active_ids':[['a'],['b']],'sessions':{k:{'immutable':k,'revoked':None if k in ('a','b') else 'old','created':'2026-11-27 20:06:00','owner_slot':0 if k=='a' else 1 if k=='b' else -1} for k in ['a','b']+[str(i) for i in range(13)]},'phone_fresh':True,'accepted_cases':[{'case_key':str(i+1)*64,'title':ACTUAL_TITLES[i],'creator_slot':i,'accepted':True,'created':True,'responded':True,'no_proposals':True} for i in range(2)],'ids':['A','B'],'fingerprints':{k:k for k in counts if k!='auth_sessions'},'users_scope':{'a_last_login':'2026-11-27 20:06:00','a_except_login':'a-profile','other_users':'other-profiles'}}
    w=copy.deepcopy(v);w['matches'][0].update(one_valid_session=False,no_other_valid_sessions=False);w['session_counts'][0].update(active=0,revoked=4);w['active_ids'][0]=[];w['sessions']['a']['revoked']='now'
    z=copy.deepcopy(w);z['matches'][0].update(one_valid_session=True,no_other_valid_sessions=True);z['session_counts'][0].update(total=5,active=1);z['active_ids'][0]=['new'];z['sessions']['new']={'immutable':'new','revoked':None,'created':'2026-11-27 20:07:00','owner_slot':0};z['counts']['auth_sessions']+=1;z['users_scope']['a_last_login']='2026-11-27 20:07:00';z['fingerprints']['users']='updated'
    x['R4_BASELINE_READY']=all(baseline_r4(v,counts).values());x['R4_BASELINE_LOGGED_OUT']=all(baseline_r4(w,counts).values());x['R4_LOGOUT']=all(rotation_r4_checks(v,w,counts,'LOGOUT').values());x['R4_LOGIN_WITH_TIMESTAMP_CHANGE']=all(rotation_r4_checks(w,z,counts,'LOGIN').values())
    for name,edit in [('A_PROFILE',lambda q:q['users_scope'].update(a_except_login='changed')),('OTHER_USER',lambda q:q['users_scope'].update(other_users='changed')),('TIMESTAMP_MISMATCH',lambda q:q['users_scope'].update(a_last_login='2026-11-27 20:07:01')),('TIMESTAMP_BACKWARD',lambda q:(q['users_scope'].update(a_last_login='2026-11-27 20:05:00'),q['sessions']['new'].update(created='2026-11-27 20:05:00'))),('BUSINESS_TABLE',lambda q:q['fingerprints'].update(decisions='wrong')),('PHONE_ROW',lambda q:q['sessions']['b'].update(immutable='wrong')),('OLD_ROW',lambda q:q['sessions']['a'].update(revoked=None)),('WRONG_NEW_OWNER',lambda q:q['sessions']['new'].update(owner_slot=1)),('EXTRA_SESSION',lambda q:q['sessions'].update(extra={'immutable':'bad','revoked':None})),('CASE_CHANGE',lambda q:q['accepted_cases'][0].update(accepted=False))]:
        bad=copy.deepcopy(z);edit(bad);x['R4_REJECT_'+name]=not all(rotation_r4_checks(w,bad,counts,'LOGIN').values())
    bad=copy.deepcopy(w);bad['users_scope']['a_last_login']='2026-11-27 20:07:00';x['R4_LOGOUT_REJECT_TIMESTAMP_CHANGE']=not all(rotation_r4_checks(v,bad,counts,'LOGOUT').values())
    x['R4_REJECT_LOCAL_ONLY_LOGOUT']=not all(rotation_r4_checks(v,v,counts,'LOGOUT').values())
    r={'STATUS':'FAIL','B5_2E4A_GATE':'FAIL','EXIT_CODE':1,'FAILED_STAGE':'Awaiting initial computer login only','ERROR':'Initial login or preservation failed; no further actions','SESSION_COUNTS_AT_ENTRY':dict(zip(('A','B'),R3_OUT)),'SESSION_COUNTS_AFTER_RESUME':dict(zip(('A','B'),R3_READY)),'AUTH_LOGOUT_REQUESTS':0,'RELEASE_GATE':'V1_NO_GO','RUNNING_APP_SOURCE':'73/73 PASS','BASELINE_CHECKS':{'A_CREATOR':True}}
    x['R4_R3_EVIDENCE']=r3_resume_report_ok(r);x['R4_R3_EVIDENCE_REJECT']=not r3_resume_report_ok({**r,'AUTH_LOGOUT_REQUESTS':1})
    need(all(x.values()),'R4 selftest failed: '+','.join(k for k,b in x.items() if not b));return x

E4A_CHECK_KEYS=frozenset(('VALID_PHASE', 'START_SCOPE', 'END_SCOPE', 'EXPECTED_SESSION_COUNTS', 'COUNTS_EXACT', 'RELATION_AND_IDENTITIES_UNCHANGED', 'CASES_UNCHANGED', 'PHONE_ACTIVE_ID_UNCHANGED', 'NON_USER_TABLES_UNCHANGED', 'OTHER_USERS_UNCHANGED', 'A_OTHER_FIELDS_UNCHANGED', 'EXACT_NEW_SESSION_COUNT', 'PRIOR_SESSION_ROWS_EXACT', 'A_ACTIVE_SESSION_EXACT', 'A_LOGIN_TIMESTAMP_MATCH'))
E4A_REPORT_FIXTURE={'STATUS': 'PASS', 'B5_2E4A_GATE': 'PASS', 'EXIT_CODE': 0, 'SERVER_LOGOUT': 'PASS', 'SERVER_RELOGIN': 'PASS', 'LOGOUT_CHECKS': {'VALID_PHASE': True, 'START_SCOPE': True, 'END_SCOPE': True, 'EXPECTED_SESSION_COUNTS': True, 'COUNTS_EXACT': True, 'RELATION_AND_IDENTITIES_UNCHANGED': True, 'CASES_UNCHANGED': True, 'PHONE_ACTIVE_ID_UNCHANGED': True, 'NON_USER_TABLES_UNCHANGED': True, 'OTHER_USERS_UNCHANGED': True, 'A_OTHER_FIELDS_UNCHANGED': True, 'EXACT_NEW_SESSION_COUNT': True, 'PRIOR_SESSION_ROWS_EXACT': True, 'A_ACTIVE_SESSION_EXACT': True, 'A_LOGIN_TIMESTAMP_MATCH': True}, 'LOGIN_CHECKS': {'VALID_PHASE': True, 'START_SCOPE': True, 'END_SCOPE': True, 'EXPECTED_SESSION_COUNTS': True, 'COUNTS_EXACT': True, 'RELATION_AND_IDENTITIES_UNCHANGED': True, 'CASES_UNCHANGED': True, 'PHONE_ACTIVE_ID_UNCHANGED': True, 'NON_USER_TABLES_UNCHANGED': True, 'OTHER_USERS_UNCHANGED': True, 'A_OTHER_FIELDS_UNCHANGED': True, 'EXACT_NEW_SESSION_COUNT': True, 'PRIOR_SESSION_ROWS_EXACT': True, 'A_ACTIVE_SESSION_EXACT': True, 'A_LOGIN_TIMESTAMP_MATCH': True}, 'PHONE_SESSION_UNCHANGED': True, 'PRIOR_COMPUTER_SESSION_REVOKED': True, 'NEW_COMPUTER_SESSION': 'EXACTLY_ONE', 'USER_LOGIN_METADATA': 'MATCHES NEW SESSION CREATED_AT', 'BUSINESS_TABLES_UNCHANGED': '13/13 NON-USER TABLES; USERS ONLY A LAST_LOGIN_AT ALLOWED', 'CONTAINERS_UNCHANGED': 'PASS', 'SERVE_UNCHANGED': 'PASS', 'RELEASE_GATE': 'V1_NO_GO', 'SESSION_COUNTS_BEFORE': {'A': {'total': 4, 'active': 1, 'revoked': 3, 'expired_unrevoked': 0}, 'B': {'total': 5, 'active': 1, 'revoked': 4, 'expired_unrevoked': 0}}, 'SESSION_COUNTS_AFTER_LOGOUT': {'A': {'total': 4, 'active': 0, 'revoked': 4, 'expired_unrevoked': 0}, 'B': {'total': 5, 'active': 1, 'revoked': 4, 'expired_unrevoked': 0}}, 'SESSION_COUNTS_FINAL': {'A': {'total': 5, 'active': 1, 'revoked': 4, 'expired_unrevoked': 0}, 'B': {'total': 5, 'active': 1, 'revoked': 4, 'expired_unrevoked': 0}}}

def rotation_gate_checks(g,r,owner):
    def exact_checks(name):
        d=r.get(name)
        return isinstance(d,dict) and set(d)==E4A_CHECK_KEYS and all(v is True for v in d.values())
    return {
        'GATE_STATUS':g.get('status')=='PASS',
        'FINGERPRINT':g.get('fingerprint')==FP and g.get('source_manifest_sha256')==MAN,
        'OWNERSHIP':isinstance(g.get('ownership'),str) and bool(g['ownership']) and Path(g['ownership']).resolve()==owner.resolve(),
        'GATE_FLAGS':all(g.get(k) is True for k in ['computer_logout_verified','computer_relogin_verified','phone_session_unchanged']),
        'GATE_PREDECESSORS':g.get('invitation_run')=='B5_2E3G_20261127_195915_1aed3dc0' and g.get('baseline_run')=='B5_2E4A_R3_20261127_200645_e5179719',
        'GATE_METADATA_ALLOWANCE':g.get('user_metadata_allowance')=='ONLY_A_LAST_LOGIN_AT_MATCH_NEW_SESSION_CREATED_AT',
        'RELEASE_GATE':g.get('release_gate')==r.get('RELEASE_GATE')=='V1_NO_GO',
        'REPORT_STATUS':r.get('B5_2E4A_GATE')==r.get('STATUS')=='PASS' and r.get('EXIT_CODE')==0,
        'SERVER_ACTIONS':r.get('SERVER_LOGOUT')==r.get('SERVER_RELOGIN')=='PASS',
        'LOGOUT_CHECK_SCHEMA':exact_checks('LOGOUT_CHECKS'),
        'LOGIN_CHECK_SCHEMA':exact_checks('LOGIN_CHECKS'),
        'REPORT_SESSION_EVIDENCE':r.get('PHONE_SESSION_UNCHANGED') is True and r.get('PRIOR_COMPUTER_SESSION_REVOKED') is True and r.get('NEW_COMPUTER_SESSION')=='EXACTLY_ONE',
        'REPORT_METADATA':r.get('USER_LOGIN_METADATA')=='MATCHES NEW SESSION CREATED_AT' and r.get('BUSINESS_TABLES_UNCHANGED')=='13/13 NON-USER TABLES; USERS ONLY A LAST_LOGIN_AT ALLOWED',
        'REPORT_PRESERVATION':r.get('CONTAINERS_UNCHANGED')==r.get('SERVE_UNCHANGED')=='PASS',
        'REPORT_COUNTS':all(r.get(k)==E4A_REPORT_FIXTURE[k] for k in ['SESSION_COUNTS_BEFORE','SESSION_COUNTS_AFTER_LOGOUT','SESSION_COUNTS_FINAL']),
    }


E4A='B5_2E4A_R4_20261127_200946_c31d2cc4'
E4B='B5_2E4B_R2_20261127_201554_ee8c3c0e'
ISOLATION_KEYS=set("LATE_200_REJECTED LATE_200_B_SESSION_PRESERVED LATE_200_B_RELATION_PRESERVED LATE_200_OLD_UI_BLOCKED LATE_200_NEW_REQUEST_B_ONLY LATE_401_REJECTED LATE_401_B_SESSION_PRESERVED LATE_401_B_RELATION_PRESERVED LATE_401_OLD_UI_BLOCKED LATE_401_NEW_REQUEST_B_ONLY STALE_ME_REJECTED NEW_UNBOUND_PRESERVED NEW_UNBOUND_NO_PRIVATE_GET LOGOUT_LATE_READ_REJECTED LOGOUT_NOT_RESTORED EXPLICIT_LOGOUT_NO_AUTOLOGIN SAME_ACCOUNT_OLD_TOKEN_REJECTED SAME_ACCOUNT_NEW_TOKEN_PRESERVED CURRENT_401_REJECTED CURRENT_401_CLEARS".split())
DENIAL_KEYS={'EXPIRED_LOCAL','EXPIRED_HTTPS','EXPIRED_PARITY','REVOKED_LOCAL','REVOKED_HTTPS','REVOKED_PARITY','LOGOUT_HTTPS','LOGOUT_REVOKED_HTTPS','LOGOUT_REVOKED_LOCAL'}
def isolation_ok(g,r):
    return g.get('status')=='PASS' and g.get('fingerprint')==FP and g.get('source_manifest_sha256')==MAN and g.get('rotation_run')==E4A and g.get('mock_checks')==20 and g.get('actual_device_account_switch') is False and g.get('release_gate')=='V1_NO_GO' and r.get('STATUS')==r.get('B5_2E4B_GATE')=='PASS' and r.get('EXIT_CODE')==0 and r.get('MOCK_ACCOUNT_ISOLATION')=='20/20 PASS' and r.get('EXACT_MODULES')=='8/8 PASS' and r.get('ACTUAL_DEVICE_ACCOUNT_SWITCH')=='NOT_EXECUTED' and r.get('RELEASE_GATE')=='V1_NO_GO' and all_exact(r.get('ACCOUNT_ISOLATION_CHECKS'),ISOLATION_KEYS)
def denial_ok(r):
    return r.get('STATUS')=='PASS' and all(r.get('CHECKS',{}).get(k) is True for k in DENIAL_KEYS)
def closure_selftest():
    g={'status':'PASS','fingerprint':FP,'source_manifest_sha256':MAN,'rotation_run':E4A,'mock_checks':20,'actual_device_account_switch':False,'release_gate':'V1_NO_GO'}
    r={'STATUS':'PASS','B5_2E4B_GATE':'PASS','EXIT_CODE':0,'MOCK_ACCOUNT_ISOLATION':'20/20 PASS','EXACT_MODULES':'8/8 PASS','ACTUAL_DEVICE_ACCOUNT_SWITCH':'NOT_EXECUTED','RELEASE_GATE':'V1_NO_GO','ACCOUNT_ISOLATION_CHECKS':dict.fromkeys(ISOLATION_KEYS,True)}
    k=sorted(ISOLATION_KEYS)[0];d={'STATUS':'PASS','CHECKS':dict.fromkeys(DENIAL_KEYS,True)}
    owner=Path('OWNERSHIP.json');a={'status':'PASS','fingerprint':FP,'source_manifest_sha256':MAN,'ownership':str(owner),'computer_logout_verified':True,'computer_relogin_verified':True,'phone_session_unchanged':True,'invitation_run':E3G,'baseline_run':E4A_R3,'user_metadata_allowance':'ONLY_A_LAST_LOGIN_AT_MATCH_NEW_SESSION_CREATED_AT','release_gate':'V1_NO_GO'}
    ar=copy.deepcopy(E4A_REPORT_FIXTURE)
    x={'PROBE_SYNTAX':bool(compile(ROTATION_PROBE,'<rotation-probe>','exec')),'E4A_SCHEMA':all(rotation_gate_checks(a,ar,owner).values()),'E4A_FALSE_REJECT':not all(rotation_gate_checks(a,{**ar,'LOGIN_CHECKS':{}},owner).values()),'E4B_ACCEPT':isolation_ok(g,r),'E4B_FALSE_REJECT':not isolation_ok(g,{**r,'ACCOUNT_ISOLATION_CHECKS':{**r['ACCOUNT_ISOLATION_CHECKS'],k:False}}),'E4B_MISSING_REJECT':not isolation_ok(g,{**r,'ACCOUNT_ISOLATION_CHECKS':{j:v for j,v in r['ACCOUNT_ISOLATION_CHECKS'].items() if j!=k}}),'E4B_WRONG_RUN_REJECT':not isolation_ok({**g,'rotation_run':'wrong'},r),'E4B_REAL_SCOPE_OVERCLAIM_REJECT':not isolation_ok({**g,'actual_device_account_switch':True},r),'E4B_SOURCE_DRIFT_REJECT':not isolation_ok({**g,'fingerprint':'wrong'},r),'DENIAL_ACCEPT':denial_ok(d),'DENIAL_MISSING_REJECT':not denial_ok({'STATUS':'PASS','CHECKS':{}}),'DENIAL_FALSE_REJECT':not denial_ok({**d,'CHECKS':{**d['CHECKS'],'LOGOUT_REVOKED_LOCAL':False}})}
    need(all(x.values()),'Closure selftest failed: '+','.join(k for k,v in x.items() if not v));return x


E4C='B5_2E4C_20261127_201840_8d61e4c2'
UNLINK_DELTAS={'couple_unlink_requests':1,'couple_lifecycle_events':1,'couple_operation_idempotency':1}
PAUSE_KEYS={'PAUSED_ME','PAUSED_ME_GENERIC','PAUSED_PENDING','PAUSED_METADATA','PAUSED_PRIVATE','PAUSED_PRIVATE_GENERIC'}
PENDING_KEYS={'ONE_REQUEST','REQUESTER_A','RESPONDER_B','PENDING_STATUS','PENDING_SLOT','NO_RESPONSE','VALID_EXPIRY','VERSION_ZERO','ONE_LIFECYCLE','ONE_IDEMPOTENCY'}
PENDING_PROBE=ROTATION_PROBE.replace('            import hashlib\n', '''            import hashlib
            q.execute("SELECT request_id,requester_user_id,responder_user_id,status,pending_slot,responded_at,expires_at>UTC_TIMESTAMP() AND expires_at>created_at,version FROM couple_unlink_requests WHERE couple_id=%s",(cid,))
            reqs=q.fetchall();pending={'ONE_REQUEST':len(reqs)==1};rid=reqs[0][0] if len(reqs)==1 else None
            if rid is not None:
                row=reqs[0];pending.update(REQUESTER_A=row[1]==uids[0],RESPONDER_B=row[2]==uids[1],PENDING_STATUS=row[3]=='pending',PENDING_SLOT=row[4]==1,NO_RESPONSE=row[5] is None,VALID_EXPIRY=bool(row[6]),VERSION_ZERO=row[7]==0)
            else:pending.update(dict.fromkeys(('REQUESTER_A','RESPONDER_B','PENDING_STATUS','PENDING_SLOT','NO_RESPONSE','VALID_EXPIRY','VERSION_ZERO'),False))
            q.execute('SELECT actor_user_id,event_type,request_id FROM couple_lifecycle_events WHERE couple_id=%s',(cid,));events=q.fetchall()
            pending['ONE_LIFECYCLE']=rid is not None and events==((uids[0],'unlink_requested',rid),)
            q.execute('SELECT actor_user_id,operation,result_status,result_request_id FROM couple_operation_idempotency WHERE couple_id=%s',(cid,));ops=q.fetchall()
            pending['ONE_IDEMPOTENCY']=rid is not None and ops==((uids[0],'create_request','pending',rid),)
            request_key=hashlib.sha256(str(rid).encode()).hexdigest() if rid is not None else None
''').replace("'status':'PASS','accepted_cases'", "'status':'PASS','pending_checks':pending,'request_key':request_key,'accepted_cases'")

def e4c_gate_ok(g,r,owner):
    return (g.get('status')=='PASS' and g.get('scope')=='MONITORED_REAL_LOGOUT_RELOGIN_AND_MOCK_ACCOUNT_SWITCH' and g.get('fingerprint')==FP and g.get('source_manifest_sha256')==MAN and Path(g.get('ownership','')).resolve()==owner.resolve() and g.get('rotation_run')==E4A and g.get('isolation_run')==E4B and g.get('denial_contract_run')==D5C and g.get('actual_device_account_switch') is False and g.get('e4a_old_token_replay') is False and g.get('release_gate')=='V1_NO_GO' and r.get('STATUS')==r.get('B5_2E4C_GATE')=='PASS' and r.get('EXIT_CODE')==0 and r.get('E4_SCOPE')=='PASS_WITH_EXPLICIT_LIMITS' and r.get('DB_PROJECTION_STABLE')=='PASS' and r.get('DB_WRITES')=='NO' and r.get('E4B_MOCK_ISOLATION')=='20/20 PASS' and r.get('HISTORICAL_DENIAL_CONTRACTS')=='9/9 PASS' and r.get('ACTUAL_DEVICE_ACCOUNT_SWITCH')=='NOT_EXECUTED' and r.get('E4A_OLD_TOKEN_REPLAY')=='NOT_EXECUTED' and r.get('RELEASE_GATE')=='V1_NO_GO')

def pending_scope(v,counts,expected):
    # Remove only three explicitly permitted additions for the inherited bound-scope predicate.
    n=copy.deepcopy(v)
    for k,d in UNLINK_DELTAS.items():n['counts'][k]-=d
    c=baseline_r4(n,counts)
    c['EXACT_E4_SESSIONS']=dict(zip(('A','B'),v['session_counts']))==expected
    c['BOTH_ACTIVE']=all(x['active']==1 for x in v['session_counts'])
    c['PENDING_CHECK_SCHEMA']=all_exact(v.get('pending_checks'),PENDING_KEYS)
    c['REQUEST_KEY_PRESENT']=bool(re.fullmatch('[0-9a-f]{64}',v.get('request_key') or ''))
    return c

def e5b_selftest():
    x=closure_selftest();x['PENDING_PROBE_SYNTAX']=bool(compile(PENDING_PROBE,'pending_probe','exec'));x['READONLY_SCOPE']='START TRANSACTION READ ONLY' in PENDING_PROBE and "'pending_checks':pending" in PENDING_PROBE
    counts={k:0 for k in ('users','auth_sessions','couples','current_couple_memberships','couple_invites','decisions','notifications','compromise_records','decision_constraints','outcome_review_archives','outcome_reviews','outcome_revisions',*UNLINK_DELTAS)};counts.update(users=4,auth_sessions=6,couples=3,current_couple_memberships=4,couple_invites=3,decisions=2,couple_lifecycle_events=1,couple_operation_idempotency=1)
    exp=[{'total':5,'active':1,'revoked':4,'expired_unrevoked':0} for _ in range(2)];expected=dict(zip(('A','B'),exp));v={'status':'PASS','counts':{k:n+DELTAS.get(k,0)+UNLINK_DELTAS.get(k,0) for k,n in counts.items()},'synthetic_users':4,'real_users':2,'distinct_wechat':2,'matches':[dict.fromkeys(ACCOUNT_KEYS,True) for _ in range(2)],'relation':{**dict.fromkeys(REL_KEYS,True),'no_decisions':False},'session_counts':exp,'active_ids':[['a'],['b']],'sessions':{k:{'revoked':None if k in ('a','b') else 'old','owner_slot':0 if k=='a' else 1 if k=='b' else -1} for k in ['a','b']+[str(i) for i in range(14)]},'phone_fresh':True,'accepted_cases':[{'case_key':str(i+1)*64,'title':ACTUAL_TITLES[i],'creator_slot':i,'accepted':True,'created':True,'responded':True,'no_proposals':True} for i in range(2)],'ids':['A','B'],'fingerprints':{k:k for k in counts if k!='auth_sessions'},'users_scope':{'a_last_login':'2026-11-27 20:06:00','a_except_login':'profile','other_users':'others'},'pending_checks':dict.fromkeys(PENDING_KEYS,True),'request_key':'a'*64}
    v['counts'].update(auth_sessions=16,decisions=4)
    x['PENDING_PASS']=all(pending_scope(v,counts,expected).values())
    for k in PENDING_KEYS:
        z=copy.deepcopy(v);z['pending_checks'][k]=False;x['REJECT_'+k]=not all(pending_scope(z,counts,expected).values())
    for k in (*UNLINK_DELTAS,'notifications'):
        z=copy.deepcopy(v);z['counts'][k]+=1;x['REJECT_COUNT_'+k.upper()]=not all(pending_scope(z,counts,expected).values())
    z=copy.deepcopy(v);z['relation']['active']=False;x['REJECT_PAUSED']=not all(pending_scope(z,counts,expected).values())
    z=copy.deepcopy(v);z['accepted_cases'][0]['accepted']=False;x['REJECT_CASE_CHANGED']=not all(pending_scope(z,counts,expected).values())
    z=copy.deepcopy(v);z['request_key']=None;x['REJECT_MISSING_REQUEST_KEY']=not all(pending_scope(z,counts,expected).values())
    o=Path('fixture.json');g={'status':'PASS','scope':'MONITORED_REAL_LOGOUT_RELOGIN_AND_MOCK_ACCOUNT_SWITCH','fingerprint':FP,'source_manifest_sha256':MAN,'ownership':str(o),'rotation_run':E4A,'isolation_run':E4B,'denial_contract_run':D5C,'actual_device_account_switch':False,'e4a_old_token_replay':False,'release_gate':'V1_NO_GO'};r={'STATUS':'PASS','B5_2E4C_GATE':'PASS','EXIT_CODE':0,'E4_SCOPE':'PASS_WITH_EXPLICIT_LIMITS','DB_PROJECTION_STABLE':'PASS','DB_WRITES':'NO','E4B_MOCK_ISOLATION':'20/20 PASS','HISTORICAL_DENIAL_CONTRACTS':'9/9 PASS','ACTUAL_DEVICE_ACCOUNT_SWITCH':'NOT_EXECUTED','E4A_OLD_TOKEN_REPLAY':'NOT_EXECUTED','RELEASE_GATE':'V1_NO_GO'}
    x['E4C_ACCEPT']=e4c_gate_ok(g,r,o);x['E4C_WRONG_SCOPE_REJECT']=not e4c_gate_ok({**g,'actual_device_account_switch':True},r,o)
    need(all(x.values()),'E5B selftest failed: '+','.join(k for k,b in x.items() if not b));return x


def main():
    root=Path.cwd().resolve();runs=root/'Testing/Runs';run=runs/('B5_2E5B_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]);run.mkdir(parents=True,exist_ok=False);start=time.monotonic();stop=threading.Event();lock=threading.Lock();st=[0,'Start'];r={'STATUS':'FAIL','B5_2E5B_GATE':'FAIL'};before=None;db_before=None;tokens={};ids={}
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
        v=json.loads(docker('exec','-i',api,'python','-B','-c',PENDING_PROBE,input=json.dumps(db_input),timeout=40));need(v.get('status')=='PASS','Read-only DB projection failed');return v
    try:
        progress(5,'Testing closure gate predicates and nested read-only probe');r['SELF_TEST']=e5b_selftest()
        progress(15,'Checking D1/D3/D4/D5A/D5B gates and immutable payload');stage=root/'Development/Stage'/D1;mp=runs/D1/'B5_RUNTIME_SOURCE_SHA256.json';need(sha(mp)==MAN,'D1 manifest');m=load(mp);need(len(m)==140 and manifest(stage)==m,'D1 bytes');fm=load(runs/D4/'DIST_SHA256.json');frozen=runs/D4/'frozen_weapp';need(len(fm)==56 and fp(fm)==FP and manifest(frozen)==fm,'D4 bytes');g=load(runs/D4/'B5_BUILD_GATE.json');a=load(runs/D5A/'B5_PRIVATE_HTTPS_GATE.json');b=load(runs/D5B/'B5_WECHAT_CONFIG_GATE.json');need(all(x.get('status')=='PASS' and x.get('fingerprint')==FP and x.get('stack_run')==D2 and x.get('release_gate')=='V1_NO_GO' for x in (g,a,b)) and b.get('source_manifest_sha256')==MAN and b.get('https_run')==D5A and b.get('port')==8444 and b.get('wechat_credentials_injected') is True and b.get('real_wechat_login') is False and Path(b['ownership']).resolve()==(runs/D5B/'OWNERSHIP.json').resolve(),'Gate mismatch');d3gate=load(runs/D3/'B5_2D3_GATE.json');need(d3gate.get('status')=='PASS' and d3gate.get('stack_run')==D2 and d3gate.get('source_manifest_sha256')==MAN and d3gate.get('synthetic_only') is True and d3gate.get('real_wechat_login') is False and d3gate.get('release_gate')=='V1_NO_GO','D3 gate mismatch');host=safe_host(g['planned_https_origin']);appid=load(frozen/'project.config.json')['appid'];r.update(D1_SOURCE='140/140 PASS',FROZEN_PAYLOAD='56/56 PASS')
        need(gate_ok(load(runs/D5C/'B5_HTTPS_CONTRACT_GATE.json'),load(runs/D5C/'RESULTS.json'),runs/D5B/'OWNERSHIP.json'),'D5C acceptance gate mismatch');r['D5C_CONTRACTS']='109/109 PASS'
        progress(25,'Checking current D5B ownership and private routes');need(not any(os.getenv(k) for k in ('DOCKER_HOST','DOCKER_CONTEXT')),'Ambient Docker override');ctx=docker('context','show');need(docker('context','inspect',ctx,'--format','{{.Endpoints.docker.Host}}').lower().startswith('npipe:') and docker('info','--format','{{.OSType}}')=='linux','Not local Windows Docker');o=load(runs/D5B/'OWNERSHIP.json');old=load(runs/D2/'OWNERSHIP.json');b4=load(runs/B4/'OWNERSHIP.json');need(o['label']==LABEL and o['nonce'].startswith('93c11eba6002') and o['nonce']==old['nonce'] and o['previous_api']==old['containers']['api'] and o['networks']==old['networks'] and all(o['containers'][k]==old['containers'][k] for k in ('db','proxy')) and o['source_manifest_sha256']==MAN and o['database']==DB and o['local_proxy_port']==7141 and b4['label']=='btwn.u9.nonce','Ownership chain mismatch');cs={k:own(o,k) for k in ('db','api','proxy')};bs={k:own(b4,k) for k in ('db','api','proxy')};need(not ({v['Id'] for v in cs.values()}&{v['Id'] for v in bs.values()}) and all(cs[k]['Image']==IMG[k] for k in cs),'Container overlap/image');api=cs['api']['Id'];need(cs['api']['Config']['Labels'].get(CUT)==D5B and no_ports(cs['api']) and no_ports(cs['db']) and fixed_proxy(cs['proxy'],7141) and fixed_proxy(bs['proxy'],7140),'Container boundary');dn=o['networks']['dbnet']['name'];pn=o['networks']['proxynet']['name'];need(set(cs['api']['NetworkSettings']['Networks'])=={dn,pn} and set(cs['db']['NetworkSettings']['Networks'])=={dn} and set(cs['proxy']['NetworkSettings']['Networks'])=={pn} and '/var/lib/mysql' in cs['db']['HostConfig']['Tmpfs'],'Network/DB isolation');need(len(cs['api']['Mounts'])==1 and cs['api']['Mounts'][0]['Destination']=='/app/app' and not cs['api']['Mounts'][0]['RW'],'Readonly app mount');ae=envmap(cs['api']);need(dsn_ok(ae.get(KEY_DB,'')) and credential_ok(ae,appid) and ae[KEY_DB]!=envmap(bs['api']).get(KEY_DB),'Credential boundary');del ae
        am={k.removeprefix('backend/app/'):v for k,v in m.items() if k.startswith('backend/app/')};need(len(am)==73 and json.loads(docker('exec',api,'python','-B','-c',APP_PROBE))==am,'Running source bytes');r['RUNNING_APP_SOURCE']='73/73 PASS';ts=shutil.which('tailscale') or str(Path(os.environ.get('ProgramFiles',r'C:\Program Files'))/'Tailscale/tailscale.exe');routes_before=serve();need(routes_before==load(runs/D5A/'SERVE_FINAL.json') and route_ok(routes_before,host),'Serve mismatch');before=snapshot();net_before=networks();preserve();need(health(request_http(False,'GET','/health')) and health(request_http(True,'GET','/health')),'B5 health mismatch')
        progress(35,'Checking E1 import and frozen payload');e=runs/E1;eg=load(e/'B5_DEVICE_IMPORT_GATE.json');er=load(e/'RESULTS.json');project=e/'weapp_project';need(eg.get('status')=='PASS' and eg.get('fingerprint')==FP and eg.get('source_manifest_sha256')==MAN and eg.get('contract_run')==D5C and eg.get('release_gate')=='V1_NO_GO' and eg.get('real_wechat_login') is False and Path(eg['ownership']).resolve()==(runs/D5B/'OWNERSHIP.json').resolve() and Path(eg['import_path']).resolve()==project.resolve() and sha(e/'IMPORT_SHA256.json')==eg.get('import_manifest_sha256') and er.get('STATUS')=='PASS' and er.get('IMPORT_FILES')==57,'E1 gate mismatch');check_payload(project/'dist',fm,host,appid);cfg=load(project/'project.config.json');need(cfg.get('appid')==appid and cfg.get('miniprogramRoot')=='dist/' and cfg.get('setting',{}).get('urlCheck') is True,'Import config mismatch');priv=project/'project.private.config.json';need(not priv.exists() or load(priv).get('setting',{}).get('urlCheck') is not False,'Private config disables URL check')
        need(prior_gate_ok(load(runs/E2B/'B5_REAL_ACCOUNT_PROJECTION_GATE.json'),load(runs/E2B/'RESULTS.json'),runs/D5B/'OWNERSHIP.json'),'E2B prior gate mismatch');progress(40,'Using preset local test identifiers');prefixes=prefix_pair(*DEFAULT_PREFIXES);rp=DEFAULT_REL;need(old_report_ok(load(runs/R2/'RESULTS.json')),'R2 revocation evidence mismatch')
        d3=load(runs/D3/'RESULTS.json');counts=d3['FINAL_DB_AUDIT']['counts'];need(d3.get('STATUS')=='PASS' and len(counts)==15 and counts.get('users')==4 and counts.get('auth_sessions')==6 and counts.get('decisions')==2 and counts.get('current_couple_memberships')==4,'D3 baseline');db_input={'db_ip':cs['db']['NetworkSettings']['Networks'][dn]['IPAddress'],'db_hostname':cs['db']['Config']['Hostname'],'counts':counts,'prefixes':prefixes,'relation_prefix':rp}
        need(r3_report_ok(load(runs/R3/'RESULTS.json')),'R3 reset evidence mismatch')
        need(r4_gate_ok(load(runs/R4/'B5_BOUND_RELATION_GATE.json'),load(runs/R4/'RESULTS.json'),runs/D5B/'OWNERSHIP.json'),'R4 bound relationship gate mismatch');r['E3B_R4_GATE']='PASS';db_input['titles']=TITLES
        need(e3e_gate_ok(load(runs/E3E/'B5_DECISION_CREATOR_GATE.json'),load(runs/E3E/'RESULTS.json'),runs/D5B/'OWNERSHIP.json'),'E3E prior creator gate mismatch');r['E3E_GATE']='PASS';db_input['exposure_utc']=EXPOSURE_UTC
        need(e3g_gate_ok(load(runs/E3G/'B5_INVITATION_ACCEPTANCE_GATE.json'),load(runs/E3G/'RESULTS.json'),runs/D5B/'OWNERSHIP.json'),'E3G prior acceptance gate mismatch')
        progress(50,'Checking exact E4A/E4B evidence and prior denial contracts')
        ar=load(runs/E4A/'RESULTS.json');ag=load(runs/E4A/'B5_SESSION_ROTATION_GATE.json');ac=rotation_gate_checks(ag,ar,runs/D5B/'OWNERSHIP.json');r['E4A_EVIDENCE_CHECKS']=ac;need(all(ac.values()),'E4A evidence: '+','.join(k for k,v in ac.items() if not v));r['E4A_GATE']='PASS'
        br=load(runs/E4B/'RESULTS.json');bg=load(runs/E4B/'B5_ACCOUNT_ISOLATION_GATE.json');need(isolation_ok(bg,br),'E4B evidence mismatch');r['E4B_MOCK_ISOLATION']='20/20 PASS'
        need(denial_ok(load(runs/D5C/'RESULTS.json')),'Historical denial contract missing');r['HISTORICAL_DENIAL_CONTRACTS']='9/9 PASS';r['PREVIOUS_EXPOSED_TOKENS']='R2 2/2 HTTP AND HTTPS DENIED'
        ec=load(runs/E4C/'RESULTS.json');need(e4c_gate_ok(load(runs/E4C/'B5_SESSION_ISOLATION_GATE.json'),ec,runs/D5B/'OWNERSHIP.json'),'E4C closure mismatch');r['E4C_GATE']='PASS'
        need(all(d3.get('CHECKS',{}).get(k) is True for k in PAUSE_KEYS),'Missing prior paused-scope checks');r['PAUSE_HISTORICAL']='6/6 D3 PASS; REAL ACCOUNT NOT FORCED PAUSED'
        progress(65,'Checking scoped pending unlink, event and idempotency records');v=witness();r['SESSION_COUNTS']=dict(zip(('A','B'),v['session_counts']));r['PENDING_CHECKS']=v['pending_checks'];checks=pending_scope(v,counts,ec['SESSION_COUNTS']);r['SCOPE_CHECKS']=checks;r['TABLE_COUNT_DELTAS']={k:v['counts'][k]-n for k,n in counts.items()};need(all(checks.values()),'Pending scope mismatch: '+','.join(k for k,b in checks.items() if not b)+'; pending: '+','.join(k for k,b in v['pending_checks'].items() if not b))
        progress(85,'Verifying read-only preservation');preserve();need(witness()==v,'Database changed during pending verification');need(manifest(stage)==m and manifest(frozen)==fm and manifest(project/'dist')==fm and json.loads(docker('exec',api,'python','-B','-c',APP_PROBE))==am,'Source/import drift');need(health(request_http(True,'GET','/health')),'B5 HTTPS health changed')
        r.update(STATUS='PASS',B5_2E5B_GATE='PASS',REQUEST_SCOPE='A_REQUESTS_B; ACTIVE_RELATION; EXACT_PENDING',USER_REPORTED_UI='E5A 10/10',DB_PROJECTION_STABLE='PASS',CONTAINERS_UNCHANGED='PASS',SERVE_UNCHANGED='PASS',NEXT='B5.2E5C monitored mutual unlink')
        save(run/'B5_PENDING_UNLINK_GATE.json',{'status':'PASS','fingerprint':FP,'source_manifest_sha256':MAN,'ownership':str(runs/D5B/'OWNERSHIP.json'),'e4c_run':E4C,'request_key':v['request_key'],'case_keys':[x['case_key'] for x in v['accepted_cases']],'counts':v['counts'],'fingerprints':v['fingerprints'],'session_projection_sha256':hashlib.sha256(json.dumps(v['sessions'],sort_keys=True).encode()).hexdigest(),'release_gate':'V1_NO_GO'})
    except Exception as e:r.update(STATUS='FAIL',B5_2E5B_GATE='FAIL',FAILED_STAGE=st[1],ERROR_TYPE=type(e).__name__,ERROR=str(e) if isinstance(e,RuntimeError) else 'Scoped exception; raw diagnostics suppressed',TRACE=[{'file':Path(f.filename).name,'line':f.lineno,'function':f.name} for f in traceback.extract_tb(e.__traceback__)])
    finally:
        stop.set();r.update(REAL_WECHAT_LOGIN='NO',DB_WRITES='NO',AUTH_LOGOUT_REQUESTS=0,PRODUCTION_ACCESS='NO',CONTAINER_CHANGES_BY_SCRIPT='NO',TAILSCALE_CHANGES_BY_SCRIPT='NO',GIT_STAGE_COMMIT_PUSH='NO',RELEASE_GATE='V1_NO_GO',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=0 if r['STATUS']=='PASS' else 1);save(run/'RESULTS.json',r);report='===== B5.2E5B FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in r.items())+'\n===== END FINAL REPORT =====';(run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8');progress(100,'Pending unlink verification finished');print(report,flush=True)
    return r['EXIT_CODE']
if __name__=='__main__':
    if '--self-test' in sys.argv:print(json.dumps(e5b_selftest(),indent=2))
    else:raise SystemExit(main())
