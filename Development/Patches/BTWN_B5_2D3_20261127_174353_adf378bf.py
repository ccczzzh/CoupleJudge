"""B5.2D3: real local HTTP + isolated synthetic MySQL only; no real WeChat."""
import hashlib,http.client,json,os,re,secrets,subprocess,sys,threading,time,traceback
from datetime import datetime
from pathlib import Path
from uuid import uuid4
D1='B5_2D1_20261127_173711_d3846b21'; D2='B5_2D2_20261127_173947_7f6493c9'; B4='B4_UNIFIED_U9B3B_R2_20261127_134741_f5595212'
MAN='8c0b8482ee670f745c0bda3000db3089c6429e61f6240170869f7716ec9b751b'
PORT=7141; DB='btwn_b4_synthetic'; LABEL='btwn.b5.nonce'; PREFIX='btwn-b5-93c11eba6002-'
IMAGES={'db':'sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b','api':'sha256:902451100580c2614a487eaeac218ef0f84fec4f03b6f8dfef5ef325c0825dc0','proxy':'sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3'}
POLICY={'cache-control':'private, no-store, max-age=0','pragma':'no-cache','expires':'0','surrogate-control':'no-store','x-accel-buffering':'no'}
ME='/api/v1/couples/me'; PENDING='/api/v1/couples/unlink/requests/pending'; DEC='/api/v1/decisions'; INV='/api/v1/couples/invites'; LOGOUT='/api/v1/auth/logout'; PROBE='X-CJ-Relationship-Probe'; HINT='X-CJ-Expected-User-Id'
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,obj):
    with p.open('x',encoding='utf-8') as f:json.dump(obj,f,indent=2,sort_keys=True)
def values(h,k):return [v for n,v in h if n.lower()==k.lower()]
def metadata(h):return [(n.lower(),v) for n,v in h if n.lower().startswith('x-cj-')]
def response_ok(status,body,headers,expected,kind=None):
    if status!=expected or not all(values(headers,k)==[v] for k,v in POLICY.items()):return False
    if kind=='unbound':return body==b'' and metadata(headers)==[('x-cj-relationship-status','unbound')]
    if kind=='deny':return not metadata(headers)
    if kind=='receipt':return metadata(headers)==[('x-cj-relationship-status','unbound')]
    if kind=='empty':return body==b'' and not metadata(headers)
    return True

def ownership_ok(d,item,nonce,label):
    return d.get('Id')==item.get('id') and d.get('Name')=='/'+item.get('name','') and d.get('Image')==item.get('image') and d.get('Config',{}).get('Labels',{}).get(label)==nonce and d.get('State',{}).get('Running') is True

def target_ok(o,gate,stage):
    return (o.get('label')==LABEL and o.get('nonce','').startswith('93c11eba6002') and o.get('source_manifest_sha256')==MAN and o.get('stage')==str(stage) and o.get('database')==DB and o.get('local_proxy_port')==PORT and gate.get('status')=='PASS' and gate.get('source_manifest_sha256')==MAN and gate.get('local_proxy_url')==f'http://127.0.0.1:{PORT}' and gate.get('release_gate')=='V1_NO_GO' and gate.get('wechat_credentials_injected') is False and gate.get('tailscale_modified') is False)

DB_HELPER=r'''
import os,json,sys,socket,hashlib,traceback
from datetime import datetime,timedelta,timezone
from uuid import UUID
from sqlalchemy import select,func,inspect,update
from sqlalchemy.engine import make_url
from app.database import _session_factory
from app.models import User,AuthSession,Couple,Decision,CurrentCoupleMembership,CoupleInvite,CoupleUnlinkRequest
from app.services.g01_mysql_unlink_scope_stage_v1 import mysql_unlink_write_scope
from app.services.couple_unlink import safety_exit

def need(ok,msg):
    if not ok:raise RuntimeError(msg)
phase='target'
try:
    p=json.load(sys.stdin); mode=p['mode']; u=make_url(os.environ['COUPLEJUDGE_DATABASE_URL'])
    need(u.drivername=='mysql+pymysql' and u.host=='cj-test-db' and u.port==3306 and u.database=='btwn_b4_synthetic' and u.username=='btwn_b4_test','DSN target')
    need(set(x[4][0] for x in socket.getaddrinfo(u.host,3306,socket.AF_INET,socket.SOCK_STREAM))=={p['db_ip']},'DB DNS target')
    need(not os.environ.get('COUPLEJUDGE_WECHAT_APP_SECRET') and not os.environ.get('COUPLEJUDGE_WECHAT_APP_ID'),'Wechat secrets present')
    factory=_session_factory();engine=factory.kw['bind']
    def target(db):
        r=db.connection().exec_driver_sql('SELECT DATABASE(), @@hostname').one();need(tuple(r)==(u.database,p['db_hostname']),'DB server target')
    with factory() as db:
        target(db); tables=sorted(inspect(db.connection()).get_table_names());need(len(tables)==15,'schema table count')
    def counts(db):
        return {t:db.connection().exec_driver_sql('SELECT COUNT(*) FROM '+engine.dialect.identifier_preparer.quote(t)).scalar_one() for t in tables}
    ids={k:UUID(v) for k,v in p['ids'].items()}; labels={v:k for k,v in ids.items()}; marker=p['marker']
    def synthetic_only(db):
        rows=db.scalars(select(User)).all();need(len(rows)==4 and {r.user_id for r in rows}==set(ids.values()) and all(r.user_name==marker+'-'+labels[r.user_id] and r.wechat_openid is None for r in rows),'Unexpected user scope')
    phase=mode
    if mode=='seed':
        with factory() as db,db.begin():
            target(db); c=counts(db);need(all(v==0 for v in c.values()),'DB must be empty; preserve existing data')
            now=datetime.now(timezone.utc).replace(tzinfo=None)
            for k,v in ids.items():db.add(User(user_id=v,user_name=marker+'-'+k,role='user',is_couple_linked=False,created_at=now,last_login_at=now))
            db.flush()
            for k,digest in p['digests'].items():
                db.add(AuthSession(user_id=ids[k if k in ids else 'A'],token_hash=digest,created_at=now-timedelta(hours=2) if k=='expired' else now,expires_at=now-timedelta(hours=1) if k=='expired' else now+timedelta(hours=1),revoked_at=now if k=='revoked' else None))
            db.flush();out={'empty_tables_before':len(c),'users':4,'sessions':len(p['digests'])}
    elif mode=='audit':
        with factory() as db:
            target(db);synthetic_only(db)
            rows=db.scalars(select(Decision)).all();pairs=db.scalars(select(Couple)).all();sessions=db.scalars(select(AuthSession)).all()
            need(all(r.created_by in labels for r in rows),'Unexpected decision owner')
            need(all(r.partner_a_id in labels and r.partner_b_id in labels for r in pairs),'Unexpected pair owner')
            out={'counts':counts(db),'decisions':sorted([{'title':r.title,'creator':labels[r.created_by],'invitation':r.invitation_status} for r in rows],key=lambda x:x['title']),'relations':sorted([{'members':sorted([labels[r.partner_a_id],labels[r.partner_b_id]]),'status':r.status,'version':r.version} for r in pairs],key=lambda x:(x['members'],x['status'],x['version'])),'revoked':sum(r.revoked_at is not None for r in sessions),'invite_states':sorted(r.status for r in db.scalars(select(CoupleInvite)).all()),'pending_unlinks':sum(r.status=='pending' for r in db.scalars(select(CoupleUnlinkRequest)).all())}
    elif mode in ('pause','exit'):
        # Intentional state fixture: use real exclusive relationship scope; no WeChat proof claimed.
        with factory() as db:
            target(db);synthetic_only(db)
        with factory() as db:
            with mysql_unlink_write_scope(db,ids['A']) as ctx:
                need(ctx.couple_id==UUID(p['couple_id']) and {ctx.partner_a_id,ctx.partner_b_id}=={ids['A'],ids['B']},'Fixture pair mismatch')
                if mode=='pause':
                    need(ctx.status=='active','Pause requires active');n=db.execute(update(Couple).where(Couple.couple_id==ctx.couple_id,Couple.status=='active',Couple.version==ctx.version).values(status='paused',version=ctx.version+1)).rowcount;need(n==1,'Pause CAS');out={'fixture':'paused','version_increment':1}
                else:
                    need(ctx.status=='paused','Exit requires paused fixture');r=safety_exit(db,actor=ids['A'],idempotency_key=p['key'],confirm=True);need(r.status=='unlinked' and r.couple_id==ctx.couple_id,'Exit result');out={'fixture':'unlinked','method':r.method,'replayed':r.replayed}
    else:raise RuntimeError('Unknown mode')
    engine.dispose();print(json.dumps({'status':'PASS','result':out}),flush=True)
except Exception as e:
    print(json.dumps({'status':'FAIL','phase':phase,'error_type':type(e).__name__,'trace':[{'file':os.path.basename(f.filename),'line':f.lineno,'function':f.name} for f in traceback.extract_tb(e.__traceback__)]}),flush=True);sys.exit(1)
'''

def selftest():
    compile(DB_HELPER,'db_helper','exec');h=list(POLICY.items());u=h+[('X-CJ-Relationship-Status','unbound')];a={'id':'a','name':'n','image':'i'};d={'Id':'a','Name':'/n','Image':'i','Config':{'Labels':{LABEL:'x'}},'State':{'Running':True}}
    checks={'UNBOUND':response_ok(204,b'',u,204,'unbound'),'BODY_REJECTED':not response_ok(204,b'x',u,204,'unbound'),'HEADER_MISSING':not response_ok(204,b'',h,204,'unbound'),'HEADER_DUPLICATE':not response_ok(204,b'',u+u[-1:],204,'unbound'),'PRIVATE_HEADER_REJECTED':not response_ok(204,b'',u+[('X-CJ-Couple-Id','x')],204,'unbound'),'DENIAL':response_ok(401,b'{}',h,401,'deny'),'DENIAL_METADATA_REJECTED':not response_ok(401,b'{}',u,401,'deny'),'CACHE_REQUIRED':not response_ok(401,b'{}',[],401,'deny'),'WRONG_STATUS':not response_ok(404,b'{}',h,401,'deny'),'OWNERSHIP':ownership_ok(d,a,'x',LABEL),'WRONG_OWNER':not ownership_ok(d,a,'y',LABEL),'STOPPED_REJECTED':not ownership_ok({**d,'State':{'Running':False}},a,'x',LABEL)}
    o={'label':LABEL,'nonce':'93c11eba6002fixture','source_manifest_sha256':MAN,'stage':'fixture','database':DB,'local_proxy_port':PORT};g={'status':'PASS','source_manifest_sha256':MAN,'local_proxy_url':f'http://127.0.0.1:{PORT}','release_gate':'V1_NO_GO','wechat_credentials_injected':False,'tailscale_modified':False};checks.update(TARGET_ACCEPTED=target_ok(o,g,Path('fixture')),TARGET_WRONG_DB=not target_ok({**o,'database':'production'},g,Path('fixture')),TARGET_WRONG_PORT=not target_ok({**o,'local_proxy_port':7140},g,Path('fixture')),TARGET_WECHAT_REJECTED=not target_ok(o,{**g,'wechat_credentials_injected':True},Path('fixture')))
    need(all(checks.values()),'Self-test failed');return checks

def main():
    root=Path.cwd().resolve();run=root/'Testing/Runs'/('B5_2D3_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]);run.mkdir(parents=True,exist_ok=False);start=time.monotonic();stop=threading.Event();lock=threading.Lock();state=[0,'Start'];r={'STATUS':'FAIL','B5_2D3_GATE':'FAIL','SYNTHETIC_SEED_STARTED':False};checks={};details={};before=None;guarded=False
    def progress(p,msg):
        with lock:
            state[:]=[p,msg];n=p*30//100;print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {msg} | {time.monotonic()-start:.1f}s",flush=True)
    def pulse():
        while not stop.wait(5):progress(*state)
    threading.Thread(target=pulse,daemon=True).start()
    def docker(*args,stdin=None,timeout=45):
        p=subprocess.run(['docker',*map(str,args)],input=stdin,capture_output=True,encoding='utf-8',errors='replace',timeout=timeout);need(p.returncode==0,'Docker '+args[0]+' failed (exit '+str(p.returncode)+')');return p.stdout.strip()
    def ins(i):return json.loads(docker('inspect',i))[0]
    def inventory():return sorted(docker('ps','-a','--no-trunc','--format','{{.ID}}|{{.Names}}|{{.State}}').splitlines())
    def snapshot():
        z={}
        for o in (own,old):
            for k in ('db','api','proxy'):
                i=o['containers'][k];d=ins(i['id']);need(ownership_ok(d,i,o['nonce'],o['label']),'Container ownership/running '+k);z[i['id']]=(d['State']['StartedAt'],d['RestartCount'],sorted(d['NetworkSettings']['Networks']),d['HostConfig']['PortBindings'])
        return {'inventory':inventory(),'identity':z}
    def check(name,v,extra=None):
        checks[name]=bool(v)
        if extra is not None:details[name]=extra
        need(v,'Check failed: '+name)
    def request(name,method,path,who=None,hint='match',probe=False,data=None,expected=200,kind=None,extra=()):
        need(path.startswith('/api/v1/') or path=='/health','Unexpected path');c=http.client.HTTPConnection('127.0.0.1',PORT,timeout=15)
        try:
            c.putrequest(method,path,skip_accept_encoding=True)
            if who:c.putheader('Authorization','Bearer '+tokens[who])
            if hint=='match' and who:c.putheader(HINT,ids.get(who,ids['A']))
            elif hint is not None and hint!='match':c.putheader(HINT,ids.get(hint,hint))
            if probe:c.putheader(PROBE,'1')
            for k,v in extra:c.putheader(k,v)
            payload=json.dumps(data).encode() if data is not None else None
            if payload is not None:c.putheader('Content-Type','application/json');c.putheader('Content-Length',str(len(payload)))
            elif method=='POST':c.putheader('Content-Length','0')
            c.endheaders(payload);resp=c.getresponse();body=resp.read(1048577);headers=resp.getheaders();status=resp.status
            check(name,response_ok(status,body,headers,expected,kind) and len(body)<=1048576,{'actual_status':status,'expected_status':expected,'cache':all(values(headers,k)==[v] for k,v in POLICY.items()),'body_bytes':len(body),'metadata_names':[k for k,v in metadata(headers)]})
            if kind=='deny':check(name+'_GENERIC',json.loads(body)=={'detail':'Unavailable'})
            return (json.loads(body) if body else None,headers)
        finally:c.close()
    def helper(mode,**kwargs):
        p={'mode':mode,'ids':ids,'marker':marker,'db_ip':db_ip,'db_hostname':db_hostname,**kwargs};cmd=['docker','exec','-i',own['containers']['api']['id'],'python','-B','-c',DB_HELPER];x=subprocess.run(cmd,input=json.dumps(p),capture_output=True,encoding='utf-8',errors='replace',timeout=60)
        try:z=json.loads(x.stdout.strip().splitlines()[-1])
        except (ValueError,IndexError):z={'status':'FAIL','phase':mode,'error_type':'NoStructuredOutput'}
        if x.returncode!=0 or z.get('status')!='PASS':r['DB_HELPER_FAILURE']=z if z.get('status')=='FAIL' else {'phase':mode};raise RuntimeError('DB helper failed: '+mode)
        return z['result']
    try:
        progress(5,'Checking runner predicates and nested Python syntax');r['SELF_TEST']=selftest()
        progress(15,'Checking D2 gate, fixed local Docker ownership and isolated network');prior=root/'Testing/Runs'/D2;stage=root/'Development/Stage'/D1;own=load(prior/'OWNERSHIP.json');gate=load(prior/'LOCAL_STACK_GATE.json');old=load(root/'Testing/Runs'/B4/'OWNERSHIP.json');d2=load(prior/'RESULTS.json');need(d2.get('B5_2D2_GATE')=='PASS' and d2.get('MIGRATION_RESULT')=={'status':'PASS','migrations':9,'tables':15,'empty_tables':15,'triggers':4},'D2 evidence invalid');need(target_ok(own,gate,stage),'B5 ownership/gate mismatch');need(not any(os.environ.get(k) for k in ('DOCKER_HOST','DOCKER_CONTEXT')),'Ambient Docker override');ctx=docker('context','show');need(docker('context','inspect',ctx,'--format','{{.Endpoints.docker.Host}}').lower().startswith('npipe:'),'Not local Docker');need(docker('info','--format','{{.OSType}}')=='linux','Wrong Docker OS')
        before=snapshot();cs={k:ins(own['containers'][k]['id']) for k in IMAGES};need(all(own['containers'][k]['name']==PREFIX+k and own['containers'][k]['image']==IMAGES[k] for k in IMAGES),'Unexpected owned container');need(not set(i['id'] for i in own['containers'].values()) & set(i['id'] for i in old['containers'].values()),'B4 overlap')
        ns={k:own['networks'][k]['name'] for k in ('dbnet','proxynet')};need(all(ns[k]==PREFIX+k for k in ns),'Network name');
        for k,roles in [('dbnet',('db','api')),('proxynet',('api','proxy'))]:
            n=json.loads(docker('network','inspect',own['networks'][k]['id']))[0];need(n['Name']==ns[k] and n['Id']==own['networks'][k]['id'] and n['Labels'].get(LABEL)==own['nonce'] and n['Internal']==(k=='dbnet') and set(n.get('Containers',{}))=={cs[j]['Id'] for j in roles},'Network ownership '+k)
        need(set(cs['db']['NetworkSettings']['Networks'])=={ns['dbnet']} and set(cs['api']['NetworkSettings']['Networks'])==set(ns.values()) and set(cs['proxy']['NetworkSettings']['Networks'])=={ns['proxynet']},'Unexpected network membership');need(all(not (cs[k]['HostConfig'].get('PortBindings') or {}) and not any((cs[k]['NetworkSettings'].get('Ports') or {}).values()) for k in ('db','api')),'Private port exposed');need({k:v for k,v in cs['proxy']['NetworkSettings']['Ports'].items() if v}=={'8080/tcp':[{'HostIp':'127.0.0.1','HostPort':str(PORT)}]} and cs['proxy']['HostConfig']['PortBindings']=={'8080/tcp':[{'HostIp':'127.0.0.1','HostPort':str(PORT)}]},'Proxy binding mismatch');need('/var/lib/mysql' in cs['db']['HostConfig']['Tmpfs'],'DB not tmpfs');need(any(m['Destination']=='/app/app' and m['Type']=='bind' and not m['RW'] for m in cs['api']['Mounts']),'App not readonly')
        # Verify exact 4 changed backend files against D1 manifest; other source evidence inherited.
        mp=root/'Testing/Runs'/D1/'B5_RUNTIME_SOURCE_SHA256.json';need(sha(mp)==MAN,'Manifest digest');manifest=load(mp);files=[p.removeprefix('backend/') for p in manifest if p.startswith('backend/app/services/g01_') and p.endswith(('account_invite_boundary_candidate.py','business_write_safe_send_candidate.py','couple_me_safe_send_candidate.py','unlink_boundary_candidate.py'))];need(len(files)==4,'Patch file scope');code='import hashlib,json,pathlib; fs='+repr(files)+'; print(json.dumps({p:hashlib.sha256(pathlib.Path("/app",p).read_bytes()).hexdigest() for p in fs}))';need(json.loads(docker('exec',cs['api']['Id'],'python','-B','-c',code))=={p:manifest['backend/'+p] for p in files},'Running patched bytes');r['RUNNING_PATCH_FILES']='4/4 PASS';db_ip=cs['db']['NetworkSettings']['Networks'][ns['dbnet']]['IPAddress'];db_hostname=cs['db']['Config']['Hostname'];need(re.fullmatch(r'[0-9.]+',db_ip) and db_hostname,'DB identity missing');guarded=True;r['OWNED_STACK']='PASS'
        progress(25,'Checking actual local health before synthetic seed');tokens={k:secrets.token_urlsafe(32) for k in ['A','B','C','D','expired','revoked']};ids={k:str(uuid4()) for k in ['A','B','C','D']};marker='B5D3-'+uuid4().hex[:12];h,_=request('HEALTH','GET','/health',hint=None);check('HEALTH_IDENTITY',h.get('status')=='ok' and h.get('release_ready') is False)
        progress(32,'Seeding four synthetic accounts and six test sessions');r['SYNTHETIC_SEED_STARTED']=True;r['SEED']=helper('seed',digests={k:hashlib.sha256(v.encode('ascii')).hexdigest() for k,v in tokens.items()});check('SEED_COUNTS',r['SEED']=={'empty_tables_before':15,'users':4,'sessions':6});base=helper('audit')
        progress(40,'Testing real unbound, legacy, expired and mismatched credentials');
        for k in ids:request('UNBOUND_'+k,'GET',ME,k,probe=True,expected=204,kind='unbound')
        request('LEGACY_ME','GET',ME,'A',hint=None,expected=404,kind='deny');request('LEGACY_PENDING','GET',PENDING,'A',hint=None,expected=404,kind='deny');request('UNBOUND_PRIVATE','GET',DEC,'A',expected=404,kind='deny');request('UNBOUND_MISMATCH','GET',ME,'A',hint='B',probe=True,expected=401,kind='deny');request('EXPIRED','GET',ME,'expired',probe=True,expected=401,kind='deny');request('REVOKED','GET',ME,'revoked',probe=True,expected=401,kind='deny');request('BAD_HINT','GET',ME,'A',hint='invalid',probe=True,expected=401,kind='deny');request('DUP_HINT','GET',ME,'A',probe=True,extra=((HINT,ids['A']),),expected=401,kind='deny');request('BAD_PROBE','GET',ME,'A',extra=((PROBE,'2'),),expected=400,kind='deny');request('DUP_PROBE','GET',ME,'A',probe=True,extra=((PROBE,'1'),),expected=400,kind='deny');request('WRONG_ROUTE_PROBE','GET',DEC,'A',probe=True,expected=400,kind='deny');request('MISMATCH_INVITE','POST',INV,'A',hint='B',data={'ttl_minutes':30},expected=401,kind='deny');request('MISMATCH_LOGOUT','POST',LOGOUT,'A',hint='B',expected=401,kind='deny');check('UNBOUND_DENIALS_NO_WRITES',helper('audit')==base)
        def bind_pair(a,b,label):
            x,_=request(label+'_INVITE','POST',INV,a,data={'ttl_minutes':30},expected=201,kind='receipt');check(label+'_INVITE_CODE',isinstance(x.get('code'),str) and len(x['code'])==12);y,hh=request(label+'_ACCEPT','POST',INV+'/accept',b,data={'code':x['code']});cid=y['couple_id'];check(label+'_MEMBERS',set([y['partner_a_id'],y['partner_b_id']])=={ids[a],ids[b]} and y['status']=='active' and values(hh,'x-cj-couple-id')==[cid]);return cid
        progress(52,'Creating two distinct synthetic couples via actual HTTP');cid=bind_pair('A','B','AB');other=bind_pair('C','D','CD');check('DISTINCT_PAIRS',cid!=other)
        for k in ('A','B'):
            obj,hh=request('ACTIVE_ME_'+k,'GET',ME,k,probe=True);check('ACTIVE_METADATA_'+k,obj['couple_id']==cid and values(hh,'x-cj-relationship-status')==['active'])
        progress(62,'Testing actual bidirectional creation and role flags');cases={}
        for k in ('A','B'):
            x,hh=request('CREATE_'+k,'POST',DEC,k,data={'couple_id':cid,'title':marker+'-'+k},expected=201);check('CREATOR_'+k,x['created_by']==ids[k] and x['couple_id']==cid and x['invitation_status']=='pending' and values(hh,'x-cj-couple-id')==[cid]);cases[k]=x['case_id']
        for k in ('A','B'):
            x,_=request('LIST_'+k,'GET',DEC,k);flags={z['case_id']:z['created_by_me'] for z in x['decisions']};check('ROLE_FLAGS_'+k,flags=={cases['A']:k=='A',cases['B']:k=='B'} and all(type(v) is bool for v in flags.values()));x,_=request('PENDING_'+k,'GET',DEC+'/invitations/pending',k);check('PENDING_ROLE_'+k,{z['case_id'] for z in x['invitations']}=={cases['B' if k=='A' else 'A']})
        after_create=helper('audit');check('DB_ACTUAL_CREATORS',after_create['decisions']==[{'title':marker+'-A','creator':'A','invitation':'pending'},{'title':marker+'-B','creator':'B','invitation':'pending'}]);r['CREATOR_AUDIT']='PASS'
        progress(72,'Testing denial before mutation across all four boundaries');request('MISMATCH_PRIVATE','GET',DEC,'A',hint='B',expected=401,kind='deny');request('MISMATCH_CREATE','POST',DEC,'A',hint='B',data={'couple_id':cid,'title':marker+'-wrong'},expected=401,kind='deny');request('MISMATCH_UNLINK','POST','/api/v1/couples/unlink/safety-exit','A',hint='B',data={'confirm':True,'wechat_code':'synthetic-not-real'},extra=(('Idempotency-Key',secrets.token_hex(20)),),expected=401,kind='deny');request('CROSS_READ','GET',DEC+'/'+cases['A'],'C',expected=404,kind='deny');request('CROSS_WRITE','POST',DEC,'C',data={'couple_id':cid,'title':marker+'-cross'},expected=404,kind='deny');request('SELF_ACCEPT','POST',DEC+'/'+cases['A']+'/invitation/respond','A',data={'action':'accept'},expected=403,kind='deny');check('DENIALS_NO_WRITES',helper('audit')==after_create)
        for owner,peer in [('A','B'),('B','A')]:
            x,_=request('RESPOND_'+peer,'POST',DEC+'/'+cases[owner]+'/invitation/respond',peer,data={'action':'accept'});check('ACCEPTED_'+peer,x['invitation_status']=='accepted')
        accepted=helper('audit');check('DB_ACCEPTED',len(accepted['decisions'])==2 and all(z['invitation']=='accepted' for z in accepted['decisions']))
        progress(82,'Applying scoped paused/unlinked synthetic fixtures and testing actual HTTP');r['PAUSE_FIXTURE']=helper('pause',couple_id=cid);request('PAUSED_ME','GET',ME,'A',probe=True,expected=404,kind='deny');x,hh=request('PAUSED_PENDING','GET',PENDING,'A');check('PAUSED_METADATA',x is None and values(hh,'x-cj-relationship-status')==['paused'] and values(hh,'x-cj-couple-id')==[cid]);request('PAUSED_PRIVATE','GET',DEC,'A',expected=404,kind='deny');r['EXIT_FIXTURE']=helper('exit',couple_id=cid,key=secrets.token_hex(20));
        for k in ('A','B'):
            request('POST_EXIT_UNBOUND_'+k,'GET',ME,k,probe=True,expected=204,kind='unbound');request('POST_EXIT_PRIVATE_'+k,'GET',DEC+'/'+cases['A'],k,expected=404,kind='deny')
        ended=helper('audit');check('HISTORY_RETAINED',ended['decisions']==accepted['decisions'] and ended['counts']['current_couple_memberships']==2 and sum(z['status']=='unlinked' for z in ended['relations'])==1);new=bind_pair('B','A','REBIND');check('NEW_RELATION_ID',new not in (cid,other));request('OLD_CASE_AFTER_REBIND','GET',DEC+'/'+cases['A'],'A',expected=404,kind='deny');x,_=request('NEW_LIST_EMPTY','GET',DEC,'A');check('REBIND_EMPTY',x['decisions']==[]);request('LOGOUT_D','POST',LOGOUT,'D',expected=204,kind='empty');request('LOGOUT_D_REJECTED','GET',ME,'D',probe=True,expected=401,kind='deny');r['FINAL_DB_AUDIT']=helper('audit');check('FINAL_DATA_INTEGRITY',r['FINAL_DB_AUDIT']['decisions']==accepted['decisions'] and r['FINAL_DB_AUDIT']['counts']['current_couple_memberships']==4 and r['FINAL_DB_AUDIT']['revoked']==2)
        progress(95,'Verifying unchanged owned containers and B4 reference');check('CONTAINERS_UNCHANGED',snapshot()==before);r.update(STATUS='PASS',B5_2D3_GATE='PASS')
    except Exception as e:r.update(ERROR_TYPE=type(e).__name__,FAILED_STAGE=state[1],ERROR=str(e) if isinstance(e,RuntimeError) else 'Inspect safe traceback metadata',TRACE=[{'file':Path(f.filename).name,'line':f.lineno,'function':f.name} for f in traceback.extract_tb(e.__traceback__)])
    finally:
        if before is not None:
            try:need(snapshot()==before,'Container state changed');r['B4_AND_B5_CONTAINERS_UNCHANGED']='PASS'
            except Exception:r.update(STATUS='FAIL',B5_2D3_GATE='FAIL',B4_AND_B5_CONTAINERS_UNCHANGED='FAIL')
        stop.set();r.update(CHECKS=checks,CHECK_DETAILS=details,CHECKS_PASSED=sum(checks.values()),CHECKS_EXECUTED=len(checks),SCOPE='REAL_LOOPBACK_HTTP_NGINX_SUPERVISED_FASTAPI_MYSQL; SYNTHETIC_SESSIONS; PAUSE_AND_EXIT_SERVICE_FIXTURES',REAL_WECHAT_LOGIN='NO',PRODUCTION_DB='NO',TAILSCALE_MODIFIED='NO',GIT_STAGE_COMMIT_PUSH='NO',RELEASE_GATE='V1_NO_GO',RECOVERY='PRESERVE_SYNTHETIC_ROWS_AND_REPORT; DO NOT RERUN SEED OR RESTART TMPFS DB',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=0 if r['STATUS']=='PASS' else 1);save(run/'RESULTS.json',r)
        if r['STATUS']=='PASS':save(run/'B5_2D3_GATE.json',{'status':'PASS','source_manifest_sha256':MAN,'stack_run':D2,'synthetic_only':True,'release_gate':'V1_NO_GO','real_wechat_login':False,'next':'B5.2D4'})
        report='===== B5.2D3 FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in r.items())+'\n===== END FINAL REPORT =====';(run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8');progress(100,'Protocol acceptance finished');print(report,flush=True)
    return r['EXIT_CODE']
if __name__=='__main__':
    if '--self-test' in sys.argv:print(json.dumps(selftest()))
    else:raise SystemExit(main())
