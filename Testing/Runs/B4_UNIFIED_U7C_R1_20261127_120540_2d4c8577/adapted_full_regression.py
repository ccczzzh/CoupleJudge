"""B4.7 cumulative regression; no source changes; not production."""
import base64, hashlib, json, os, sys, shutil, subprocess, traceback, importlib.util
from pathlib import Path
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4
from concurrent.futures import ThreadPoolExecutor

def need(ok,msg):
    if not ok: raise RuntimeError('STOP: '+msg)
def say(s): print(s,flush=True)
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(p): return {f.relative_to(p).as_posix():digest(f) for f in p.rglob('*') if f.is_file()}
def load(p):
    spec=importlib.util.spec_from_file_location('cj_'+p.stem,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m

def exercise_inner(engine,b,migrate):
    import asyncio, threading
    import sqlalchemy as sa
    import httpx
    from sqlalchemy.orm import sessionmaker
    from fastapi import HTTPException
    from app.models import User,AuthSession,Couple,CurrentCoupleMembership,CoupleOperationIdempotency,CoupleLifecycleEvent,Decision,OutcomeReview,CompromiseRecord
    from app.api import auth
    from app.services import g01_recent_auth as recent
    from app.main import app
    from app.services.g01_mysql_f02_stage_v1 import mysql_f02_accept_scope
    from app.services.couple_linking import accept_couple_invite
    from app.services.g01_private_get_registry_candidate import route_for
    from app.services.g01_business_write_safe_send_candidate import write_route
    from app.services.g01_account_invite_boundary_candidate import account_route
    from app.services.g01_unlink_boundary_candidate import unlink_route
    kind=engine.dialect.name.upper();migrate(engine,b)
    factory=sessionmaker(bind=engine,autoflush=False,expire_on_commit=False)
    users={};tokens={};coverage=set();old_login=auth.exchange_wechat_code;old_recent=recent.exchange_wechat_code
    barrier=None
    race_generation=0
    def exchange(code):
        nonlocal barrier
        who=code.split('-')[0]
        if who not in ('a','b','c','d','e','f','g','h'):raise HTTPException(401,'synthetic denial')
        if code.endswith('-race'):
            need(barrier is not None,'missing concurrency barrier');barrier.wait(timeout=8)
        return 'cj-b47-synthetic-'+who
    auth.exchange_wechat_code=recent.exchange_wechat_code=exchange
    p='/couples/unlink/requests';safe='/couples/unlink/safety-exit';invite='/couples/invites';login='/auth/wechat/login';logout='/auth/logout'
    u=str(UUID(int=100));detail='/decisions/'+u;bank='/couples/'+u+'/love-bank'
    gets=['/couples/me','/decisions','/decisions/invitations/pending',detail,detail+'/constraints',detail+'/outcome',detail+'/outcome/reviews',detail+'/recommendation',bank,bank+'/insights',bank+'/history',p+'/pending']
    writes=[('POST','/decisions'),('PATCH',detail+'/proposal'),('PATCH',detail+'/constraints'),('POST',detail+'/invitation/respond'),('POST',detail+'/recommendation'),('POST',detail+'/outcome'),('POST',detail+'/outcome/confirmation'),('POST',detail+'/outcome/feedback'),('POST',detail+'/outcome/revision')]
    accounts=[('POST',x) for x in (login,logout,invite,invite+'/accept',invite+'/revoke')]
    unlinks=[('POST',x) for x in (p,p+'/'+u+'/respond',p+'/'+u+'/cancel',safe)]
    def scope(method,path,headers=()):
        path='/api/v1'+path
        return dict(type='http',method=method,path=path,raw_path=path.encode(),root_path='',query_string=b'',headers=list(headers),asgi={'version':'3.0','spec_version':'2.4'},http_version='1.1',scheme='http',server=('test',80),client=('127.0.0.1',1))
    regs=(route_for,write_route,account_route,unlink_route)
    def route_key(method,path):
        # UUIDs are normalized only for coverage accounting, never for routing.
        import re
        return method,re.sub(r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}',u,path)
    expected={(m,x) for m,x in [('GET',x) for x in gets]+writes+accounts+unlinks}
    need(len(expected)==30,'route inventory count')
    for m,x in expected:
        sc=scope(m,x);need(sum(r(sc) is not None for r in regs)==1,'route collision or missing: '+m+' '+x)
        need(all(r(dict(sc,root_path='/proxy')) is None for r in regs),'root path bypass')
        need(all(r(dict(sc,raw_path=sc['raw_path']+b'/')) is None for r in regs),'raw path bypass')
    say('PASS: '+kind+'_THIRTY_ROUTE_REGISTRY_NO_COLLISIONS')
    async def req(path,i=None,body=None,status=200,key=None,method='POST'):
        h={}
        if i is not None:h['Authorization']='Bearer '+tokens.get(i,i)
        if key is not None:h['Idempotency-Key']=key
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as c:
            kw={'headers':h}
            if body is not None:kw['json']=body
            r=await c.request(method,'/api/v1'+path,**kw)
        need(r.status_code in (status if isinstance(status,tuple) else (status,)),f'{kind} {method} {route_key(method,path)[1]} expected {status} got {r.status_code}')
        need(all(r.headers.get_list(k)==[v] for k,v in {'cache-control':'private, no-store, max-age=0','pragma':'no-cache','expires':'0','surrogate-control':'no-store','x-accel-buffering':'no'}.items()),'cache policy')
        if r.status_code<300:coverage.add(route_key(method,path))
        if r.status_code==204:return None
        if r.status_code>=400:need(r.json()=={'detail':'Unavailable'},'error exposure')
        return (r.status_code,r.json()) if isinstance(status,tuple) else r.json()
    async def basic():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as c:
            r=await c.get('/health');need(r.status_code==200 and r.json()['release_ready'] is False,'health release flag')
            for path in ('/openapi.json','/docs','/api/v1/unknown'):
                need((await c.get(path)).status_code==404,'unapproved route')
        await req('/couples/me',status=401,method='GET')
        await req(p,None,{'confirm':True,'wechat_code':'a'},401,uuid4().hex)
        if kind=='SQLITE':await req(login,body={'code':'a'},status=503)
        say('PASS: '+kind+'_FULL_MAIN_NEGATIVE_BOUNDARY')
    async def log(i):
        r=await req(login,body={'code':i});tokens[i]=r['access_token'];users[i]=UUID(r['user_id'])
    async def bind(a,z):
        code=(await req(invite,a,{},201))['code'];return (await req(invite+'/accept',z,{'code':code}))['couple_id']
    async def terminal(i,key,status=200,race=None):return await req(safe,i,{'confirm':True,'wechat_code':i+('-'+str(race)+'-race' if race is not None else '')},status,key)
    async def pending(i):return await req(p,i,{'confirm':True,'wechat_code':i},201,uuid4().hex)
    async def race_pair(fn,other=None):
        nonlocal barrier,race_generation
        race_generation+=1
        barrier=threading.Barrier(2)
        try:return await asyncio.wait_for(asyncio.gather(fn(f'{race_generation}-1'),(other or fn)(f'{race_generation}-2')),20)
        finally:barrier=None
    def snapshot():
        with engine.connect() as c:
            q=engine.dialect.identifier_preparer.quote
            return {t:sorted([tuple(r) for r in c.exec_driver_sql('SELECT * FROM '+q(t))],key=repr) for t in sa.inspect(c).get_table_names()}
    def verify_terminal(cid,actor,other,operation,event):
        with factory() as db:
            cid=UUID(cid)
            need(db.get(Couple,cid).status=='unlinked','terminal state')
            need(all(db.get(CurrentCoupleMembership,users[i]) is None and db.get(User,users[i]).is_couple_linked is False for i in (actor,other)),'membership remains')
            for model,cond in ((CoupleOperationIdempotency,CoupleOperationIdempotency.operation==operation),(CoupleLifecycleEvent,CoupleLifecycleEvent.event_type==event)):
                n=db.scalar(sa.select(sa.func.count()).select_from(model).where(model.couple_id==cid,model.actor_user_id==users[actor],cond))
                need(n==1,'duplicate or missing terminal ledger/event')
    def receipts(results):
        need(len(results)==2 and sorted(x['replayed'] for x in results)==[False,True],'expected exactly one mutation and one replay')
        a,z=results;need(dict(a,replayed=False)==dict(z,replayed=False),'receipt divergence')
        return dict(a,replayed=True)
    async def flow():
        for i in ('a','b','c','d','e','f','g','h'):await log(i)
        old=(await req(invite,'a',{},201))['code'];await req(invite+'/revoke','a',{'code':old},204)
        cid=await bind('a','b');foreign=await bind('c','d')
        case=(await req('/decisions','a',{'couple_id':cid,'title':'b47-private-fixture'},201))['case_id'];d='/decisions/'+case
        await req(d+'/invitation/respond','b',{'action':'accept'})
        for i in ('a','b'):
            await req(d+'/proposal',i,{'option':'dinner','reason':'synthetic '+i},method='PATCH')
            await req(d+'/constraints',i,{},method='PATCH')
        await req(d+'/recommendation','a',status=201)
        await req(d+'/outcome','a',{'final_choice':'option_a'},201)
        await req(d+'/outcome/confirmation','b',{'expected_revision':1,'confirmation':'disputed'},201)
        await req(d+'/outcome/feedback','b',{'expected_revision':1,'satisfaction_score':4},201)
        await req(d+'/outcome/revision','a',{'expected_revision':1,'final_choice':'option_b','reason':'synthetic correction'})
        for i in ('a','b'):await req(d+'/outcome/confirmation',i,{'expected_revision':2,'confirmation':'confirmed'},201)
        await req(d+'/outcome/feedback','b',{'expected_revision':2,'satisfaction_score':5},201)
        with factory() as db:
            need(db.get(Decision,UUID(case)).outcome_revision==2,'revision missing')
            need(db.get(OutcomeReview,(UUID(case),users['b'])).satisfaction_score==5,'feedback missing')
            need(db.scalar(sa.select(sa.func.count()).select_from(CompromiseRecord).where(CompromiseRecord.case_id==UUID(case)))==1,'Love Bank missing')
        paths=[x.replace(u,case) if x.startswith('/decisions/') else x.replace(u,cid) for x in gets]
        for x in paths:await req(x,'a',method='GET')
        need((await req(d+'/outcome/reviews','b',method='GET'))['my_feedback']['satisfaction_score']==5,'own feedback')
        need((await req(d+'/outcome/reviews','a',method='GET'))['my_feedback'] is None,'foreign feedback')
        await req(d,'c',status=404,method='GET')
        await req('/couples/'+foreign+'/love-bank','a',status=404,method='GET')
        r=await pending('a');await req(p+'/'+r['request_id']+'/cancel','a',{'wechat_code':'a'},key=uuid4().hex)
        r=await pending('a');reply=p+'/'+r['request_id']+'/respond';ak=uuid4().hex
        async def accept(n):return await req(reply,'b',{'action':'accept','confirm':True,'wechat_code':'b-'+str(n)+'-race'},200,ak)
        expected_receipt=receipts(await race_pair(accept));verify_terminal(cid,'b','a','respond','unlink_accepted')
        before=snapshot();need(await race_pair(accept)==[expected_receipt,expected_receipt],'mutual concurrent retry mismatch');need(snapshot()==before,'mutual replay mutated data')
        for x in paths:await req(x,'a',status=404,method='GET')
        say('PASS: MYSQL_MUTUAL_CONCURRENT_FIRST_AND_REPLAY_EXACTLY_ONCE')
        new=await bind('a','b');need(new!=cid,'relationship identity reused')
        before=snapshot();await req(reply,'b',{'action':'accept','confirm':True,'wechat_code':'b'},409,ak);await req(d,'a',status=404,method='GET');await req(d+'/proposal','a',{'option':'forbidden','reason':'forbidden'},404,method='PATCH');need(snapshot()==before,'old relation modified')
        # Concurrent first safety exit with the same key and fresh proof per request.
        pair=await bind('e','f');sk=uuid4().hex
        async def exit_race(n):return await terminal('e',sk,race=n)
        expected_receipt=receipts(await race_pair(exit_race));verify_terminal(pair,'e','f','safety_exit','safety_exit')
        before=snapshot();need(await race_pair(exit_race)==[expected_receipt,expected_receipt],'safety concurrent retry mismatch');await terminal('f',sk,404);need(snapshot()==before,'safety replay mutated data')
        say('PASS: MYSQL_SAFETY_CONCURRENT_FIRST_AND_REPLAY_EXACTLY_ONCE')
        # Independent users race with independent keys against the same pair.
        ck,dk=uuid4().hex,uuid4().hex
        async def exit_c(n):return await terminal('c',ck,(200,404),race=n)
        async def exit_d(n):return await terminal('d',dk,(200,404),race=n)
        results=await race_pair(exit_c,exit_d)
        need(sorted(r[0] for r in results)==[200,404],'competing terminal writes did not have exactly one winner')
        winner,loser=('c','d') if results[0][0]==200 else ('d','c')
        verify_terminal(foreign,winner,loser,'safety_exit','safety_exit')
        with factory() as db:
            need(db.scalar(sa.select(sa.func.count()).select_from(CoupleOperationIdempotency).where(CoupleOperationIdempotency.couple_id==UUID(foreign),CoupleOperationIdempotency.operation=='safety_exit'))==1,'competing keys duplicated mutation')
        say('PASS: MYSQL_COMPETING_TERMINAL_ACTORS_DISTINCT_KEYS_SINGLE_WINNER')
        # Pause the actual terminal replay send while independent F02 bind competes.
        code=(await req(invite,'g',{},201))['code'];entered=asyncio.Event();release=asyncio.Event();frames=[]
        competitor=sa.create_engine(engine.url,isolation_level='READ COMMITTED',hide_parameters=True,connect_args={'connect_timeout':3,'read_timeout':8,'write_timeout':8})
        @sa.event.listens_for(competitor,'connect')
        def config(c,r):
            cur=c.cursor();cur.execute('SET SESSION innodb_lock_wait_timeout=1');cur.close()
        competing=sessionmaker(bind=competitor,autoflush=False,expire_on_commit=False)
        def compete():
            try:
                with competing() as db:
                    with mysql_f02_accept_scope(db,users['g'],users['e']):accept_couple_invite(db,code=code,acceptor_user_id=users['e'])
                return 'committed'
            except sa.exc.OperationalError as exc:return exc.orig.args[0]
        headers=[(b'content-type',b'application/json'),(b'authorization',('Bearer '+tokens['e']).encode()),(b'idempotency-key',sk.encode())]
        async def receive():return {'type':'http.request','body':b'{"confirm":true,"wechat_code":"e"}','more_body':False}
        async def send(msg):
            if len(frames)==2:entered.set();await release.wait()
            frames.append(msg)
        task=asyncio.create_task(app(scope('POST',safe,headers),receive,send))
        try:
            try:
                await asyncio.wait_for(entered.wait(),5);need(await asyncio.to_thread(compete)==1205,'terminal replay did not block binding')
            finally:release.set()
            await asyncio.wait_for(task,8)
            need(len(frames)==3 and frames[0]['status']==200 and json.loads(b''.join(f['body'] for f in frames[1:]))==expected_receipt,'terminal replay frames')
        finally:competitor.dispose()
        fresh=(await req(invite+'/accept','e',{'code':code}))['couple_id'];need(fresh!=pair,'rebind ID')
        before=snapshot();await terminal('e',sk,409);need(snapshot()==before,'old safety key mutated new relationship')
        say('PASS: MYSQL_TERMINAL_REPLAY_SEND_BLOCKS_REBIND_1205_AND_OLD_KEY_DENIED')
        await req(logout,'a',status=204);await req('/couples/me','a',status=401,method='GET')
        need(coverage==expected,'successful route coverage mismatch: '+repr(sorted(expected-coverage)))
        say('PASS: MYSQL_ALL_30_ROUTES_CONTINUOUS_REAL_MAIN_FLOW')
    try:
        asyncio.run(basic())
        if kind=='MYSQL':asyncio.run(flow())
    finally:auth.exchange_wechat_code=old_login;recent.exchange_wechat_code=old_recent

def exercise(engine,b,migrate):
    from app.database import _session_factory
    need(not os.getenv('COUPLEJUDGE_DATABASE_URL'),'ambient application DB URL')
    url=engine.url
    need((url.get_backend_name()=='sqlite' and Path(url.database).resolve().name=='send_synthetic.sqlite3') or (url.get_backend_name()=='mysql' and url.host=='127.0.0.1'),'not isolated target')
    _session_factory.cache_clear()
    os.environ['COUPLEJUDGE_DATABASE_URL']=url.render_as_string(hide_password=False)
    try:
        factory=_session_factory()
        need(factory.kw['bind'].url==url,'actual factory URL mismatch')
        if url.get_backend_name()=='mysql':
            with factory.kw['bind'].connect() as c:need(c.get_isolation_level()=='READ COMMITTED','actual factory isolation mismatch')
        exercise_inner(engine,b,migrate)
    finally:
        try:_session_factory().kw['bind'].dispose()
        finally:
            _session_factory.cache_clear();os.environ.pop('COUPLEJUDGE_DATABASE_URL',None)

def main():
    root,site,vendor=[Path(x).resolve(strict=True) for x in sys.argv[1:4]]
    need(not any(os.getenv(k) for k in ('DATABASE_URL','COUPLEJUDGE_DATABASE_URL','SQLALCHEMY_DATABASE_URL','COUPLEJUDGE_MIGRATION_SQLITE_PATH','CJ_B4_CLI_URL','CJ_B4_CLI_RUN','CJ_B4_CLI_NONCE')),'ambient database configuration')
    source=root/'Development/Stage/B4_4B1_WRITE_R1_20261125_214448_9e73ab2a'
    prior=root/'Testing/Runs/B4_4B1_WRITE_R1_20261125_214448_9e73ab2a'
    gate=json.loads((prior/'b4_4b1_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_write_passed','mysql_write_passed','source_unchanged','candidate_unchanged','container_removed')) and gate.get('production_migration_applied') is False,'previous write gate')
    prevfile=prior/'b4_4b1_write_r1.py';need(digest(prevfile)=='30d75fc9a9c99cf4793ad7ae2300de559a8dd6b3e1765d37a1828d56a6a26564','previous write runner hash');priorpatch=load(prevfile)
    cli=root/'Development/Stage/B4_3C2B_CLI_R1_20261125_213717_bb32f156'
    r2=root/'Development/Stage/B4_3B2_MYSQL_R2_20261125_212034_29f10f01'
    prev=root/'Testing/Runs/B4_4A_F02_R1_20261125_214059_ea106452'
    evidence=json.loads((prev/'b4_4a_result.json').read_text(encoding='utf-8-sig'));need(all(evidence.get(k) is True for k in ('sqlite_f02_passed','mysql_f02_passed','container_removed','source_unchanged','candidate_unchanged')) and evidence.get('production_migration_applied') is False,'prior F02 gate')
    f02file=prev/'b4_4a_f02_r1.py';need(digest(f02file)=='dc941bf8b9b620706c4c1f90a4c61e88334163d6bb6f65a862242bbf850c68a6','F02 runner hash');f02=load(f02file)
    for name,h in f02.OWNER_HASHES.items():need(digest(r2/name)==h,'R2 component mismatch: '+name)
    baseline={**json.loads((r2/'baseline.json').read_text()),**json.loads((r2/'changes.json').read_text())}
    need(len(baseline)==62 and manifest(r2/'backend')==baseline,'R2 baseline mismatch')
    original_cli=manifest(cli/'backend');need(original_cli==json.loads((cli/'cli_manifest.json').read_text()),'CLI manifest mismatch');need(all(original_cli.get(k)==v for k,v in baseline.items()),'CLI baseline mismatch')
    for k,v in f02.EXTRA_HASHES.items():need(original_cli.get(k)==v,'CLI addition mismatch: '+k)
    need(set(original_cli)==set(baseline)|set(f02.EXTRA_HASHES)|set(f02.CONFIG_HASHES),'unexpected CLI files')
    def blob(data):return hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()
    for k,v in f02.CONFIG_HASHES.items():
        data=(cli/'backend'/k).read_bytes();need(blob(data)==v or blob(data.replace(b'\r\n',b'\n'))==v,'CLI config mismatch: '+k)
    expected={**original_cli,**{k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in f02.PATCH.items()}}
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in priorpatch.PATCH.items()})
    last=root/'Development/Stage/B4_4B2A_HTTP_R1_20261125_214711_ddafd2b4'
    evidence=root/'Testing/Runs/B4_4B2A_HTTP_R1_20261125_214711_ddafd2b4'
    gate=json.loads((evidence/'b4_4b2a_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_http_passed','mysql_http_passed','source_unchanged','candidate_unchanged','container_removed')) and gate.get('production_migration_applied') is False,'previous HTTP gate')
    prev=evidence/'b4_4b2a_http_r1.py';need(digest(prev)=='43a3af934b7087ca5267a7af7ea50a2f67ec94a0d529f0938c01ea29984bffff','previous HTTP patch hash');b2a=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in b2a.PATCH.items()})
    last=root/'Development/Stage/B4_4B2B_TERMINAL_R1_20261125_214942_4064e3d0'
    evidence=root/'Testing/Runs/B4_4B2B_TERMINAL_R1_20261125_214942_4064e3d0'
    gate=json.loads((evidence/'b4_4b2b_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_http_passed','mysql_http_passed','source_unchanged','candidate_unchanged','container_removed','terminal_http_tested')) and gate.get('production_migration_applied') is False,'previous terminal gate')
    prev=evidence/'b4_4b2b_terminal_r1.py';need(digest(prev)=='eb534444133a319b30beb6ab2d03ebf8fd756bde29ce1250a945ccbd02100e73','previous terminal patch hash');terminal=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in terminal.PATCH.items()})
    last=root/'Development/Stage/B4_5A_SAFE_SEND_R1_20261125_215329_2de4f0b5'
    evidence=root/'Testing/Runs/B4_5A_SAFE_SEND_R1_20261125_215329_2de4f0b5'
    gate=json.loads((evidence/'b4_5a_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_negative_and_bridge_passed','mysql_safe_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'previous safe send gate')
    prev=evidence/'b4_5a_safe_send_r1.py';need(digest(prev)=='cd53b669573bb200f2217d4ce36c0bfc829e3d489d7a44327d4cdec95ed4aa04','previous safe send patch hash');safe=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in safe.PATCH.items()})
    last=root/'Development/Stage/B4_5B_MAIN_R1_20261125_215643_12766559'
    evidence=root/'Testing/Runs/B4_5B_MAIN_R1_20261125_215643_12766559'
    gate=json.loads((evidence/'b4_5b_result.json').read_text());need(all(gate.get(k) is True for k in ('restricted_main_tested','mysql_safe_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'previous restricted main gate')
    prev=evidence/'b4_5b_main_r1.py';need(digest(prev)=='ac458929054a60df1a01419631c77575ec02b5517b6d7aab288e86e9d1dc6d19','previous restricted main patch hash');mainpatch=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in mainpatch.PATCH.items()})
    last=root/'Development/Stage/B4_6A_PRIVATE_GET_R1_20261125_220017_26b44551'
    evidence=root/'Testing/Runs/B4_6A_PRIVATE_GET_R1_20261125_220017_26b44551'
    gate=json.loads((evidence/'b4_6a_result.json').read_text());need(all(gate.get(k) is True for k in ('private_gets_tested','restricted_main_tested','mysql_safe_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'6A previous gate')
    prev=evidence/'b4_6a_private_get_r1.py';need(digest(prev)=='6dbc50e89deccee11e5f6992802d4d1e1083845edd9e6177a56570d9e2a5b050','6A runner hash');priorget=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in priorget.PATCH.items()})
    last=root/'Development/Stage/B4_6B1_PENDING_R1_20261125_220255_f2712e98'
    evidence=root/'Testing/Runs/B4_6B1_PENDING_R1_20261125_220255_f2712e98'
    gate=json.loads((evidence/'b4_6b1_result.json').read_text());need(all(gate.get(k) is True for k in ('pending_get_tested','private_gets_tested','restricted_main_tested','mysql_safe_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'6B1 previous gate')
    prev=evidence/'b4_6b1_pending_r1.py';need(digest(prev)=='786ced395d1e01ec06e55da3a36feaa3e12d8b1d53fcaf1f1f513eabe0d4904a','6B1 runner hash');pending=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in pending.PATCH.items()})
    last=root/'Development/Stage/B4_6B2_WRITE_SEND_R1_20261125_220628_7d7b7330'
    evidence=root/'Testing/Runs/B4_6B2_WRITE_SEND_R1_20261125_220628_7d7b7330'
    gate=json.loads((evidence/'b4_6b2_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_write_boundary_passed','mysql_write_send_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'6B2 previous gate')
    prev=evidence/'b4_6b2_write_send_r1.py';need(digest(prev)=='4e0f8b7a2ecf7e6159bd43becd129290cb269128dc104453277b2de4cfa432f6','6B2 runner hash');write_send=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in write_send.PATCH.items()})
    last=root/'Development/Stage/B4_6C1_ACCOUNT_INVITE_R1_20261125_220918_f6cf59fd'
    evidence=root/'Testing/Runs/B4_6C1_ACCOUNT_INVITE_R1_20261125_220918_f6cf59fd'
    gate=json.loads((evidence/'b4_6c1_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_account_boundary_passed','mysql_account_invite_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False,'6C1 previous gate')
    prev=evidence/'b4_6c1_account_invite_r1.py';need(digest(prev)=='8c5e53b4ff8baecf06858a77fd10f0416a040ee75934c6f2fe1e1f9910d3f5c9','6C1 runner hash');account=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in account.PATCH.items()})
    last=root/'Development/Stage/B4_6C2_UNLINK_R1_20261125_221211_61dea108'
    evidence=root/'Testing/Runs/B4_6C2_UNLINK_R1_20261125_221211_61dea108'
    gate=json.loads((evidence/'b4_6c2_result.json').read_text());need(all(gate.get(k) is True for k in ('sqlite_unlink_boundary_passed','mysql_unlink_boundary_passed','container_removed','source_unchanged','candidate_unchanged')) and gate.get('production_safe_send_installed') is False and gate.get('production_migration_applied') is False,'6C2 previous gate')
    prev=evidence/'b4_6c2_unlink_r1.py';need(digest(prev)=='f069aba13edbfcd2cf88008e8b8425e103cd7f4e50601848d9c9f87a0a75f793','6C2 runner hash');unlink=load(prev)
    expected.update({k:hashlib.sha256(base64.b64decode(v)).hexdigest() for k,v in unlink.PATCH.items()})
    source=last
    b0=source/'backend';original=manifest(b0);need(original==expected==json.loads((source/'candidate_manifest.json').read_text()),'6C2 exact baseline mismatch')
    say('PASS: UNLINK_EXACT_CANDIDATE_AND_PREVIOUS_GATE_VERIFIED')
    sys.path[:0]=[str(site),str(vendor)]
    import sqlalchemy as sa
    owner=load(r2/'run_mysql.py');need(owner.cmd('info','--format','{{.OSType}}').stdout.strip()=='linux','Docker Linux engine');need(owner.cmd('image','inspect',owner.IMAGE,'--format','{{.Id}}').stdout.strip()==owner.IMAGE,'Docker image mismatch');need(not any(n.startswith(('btwn-b3-','btwn-b4-')) for n in owner.cmd('ps','-a','--format','{{.Names}}').stdout.splitlines()),'existing containers')
    def git(*a):return subprocess.check_output(['git','-C',str(root),*a],text=True,timeout=30).strip()
    need(Path(git('rev-parse','--show-toplevel')).resolve()==root,'Git root mismatch');exclude=Path(git('rev-parse','--path-format=absolute','--git-path','info/exclude'))
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8];target=root/'Development/Stage'/('B4_7_REGRESSION_R1_'+stamp);run=root/'Testing/Runs'/('B4_7_REGRESSION_R1_'+stamp)
    for p in (target,run):
        rel=p.relative_to(root).as_posix()
        with exclude.open('a',encoding='ascii') as f:f.write('\n/'+rel+'/\n')
        need(subprocess.run(['git','-C',str(root),'check-ignore','--no-index','-q','--',rel+'/probe']).returncode==0,'Git exclusion');p.mkdir(parents=True,exist_ok=False)
    say('CANDIDATE_DIRECTORY: '+str(target));say('TEST_DIRECTORY: '+str(run));shutil.copy2(__file__,run/'b4_7_regression_r1.py')
    b=target/'backend';shutil.copytree(b0,b);built=manifest(b)
    need(original==built,'regression copy differs');
    for f in b.rglob('*.py'):compile(f.read_bytes(),str(f),'exec')
    (target/'candidate_manifest.json').write_text(json.dumps(built,indent=2));(target/'status.txt').write_text('B4.7 identical regression copy; not release-ready.\nV1_NO_GO\n');say('PASS: B4_7_EXACT_REGRESSION_COPY_BUILT')
    sys.path.insert(0,str(b))
    report=dict(sqlite_regression_boundary_passed=False,mysql_full_main_regression_passed=False,container_removed=False,source_unchanged=False,candidate_unchanged=False,production_migration_applied=False,production_safe_send_installed=False,external_network_tested=False,noncooperative_supervisor_tested=False,full_app_tested=False,live_wechat_tested=False,all_30_routes_tested=False,concurrent_terminal_replay_tested=False,release_status='V1_NO_GO')
    try:
        engine=sa.create_engine(sa.engine.URL.create('sqlite+pysqlite',database=str(run/'send_synthetic.sqlite3')))
        @sa.event.listens_for(engine,'connect')
        def fk(conn,record):conn.execute('PRAGMA foreign_keys=ON')
        try:exercise(engine,b,f02.migrate)
        finally:engine.dispose()
        report['sqlite_regression_boundary_passed']=True
        owner.test=lambda engine,backend,new:exercise(engine,b,f02.migrate)
        sys.argv=[str(r2/'run_mysql.py'),str(r2),str(site),str(vendor),str(run)];owner.main()
        report['mysql_full_main_regression_passed']=json.loads((run/'result.json').read_text()).get('mysql_synthetic_passed') is True
        for k in ('full_app_tested','all_30_routes_tested','concurrent_terminal_replay_tested'):report[k]=report['mysql_full_main_regression_passed']
    finally:
        if (run/'result.json').is_file():report['container_removed']=json.loads((run/'result.json').read_text()).get('container_removed') is True
        report['source_unchanged']=manifest(b0)==original and manifest(cli/'backend')==original_cli and manifest(r2/'backend')==baseline
        report['candidate_unchanged']=manifest(b)==built
        (run/'b4_7_result.json').write_text(json.dumps(report,indent=2));say(json.dumps(report,indent=2))
    need(all(report[k] for k in ('sqlite_regression_boundary_passed','mysql_full_main_regression_passed','container_removed','source_unchanged','candidate_unchanged')),'B4.7 gate failed');say('PASS: B4_7_FULL_MAIN_REGRESSION_GATE');say('G02_S2_P0_OPEN');say('V1_NO_GO')
if __name__=='__main__':
    try:main()
    except Exception as exc:
        for f in traceback.extract_tb(exc.__traceback__):print(f'TRACE_LOCATION: {Path(f.filename).name}:{f.lineno} in {f.name}',file=sys.stderr)
        print(str(exc) if isinstance(exc,RuntimeError) and str(exc).startswith('STOP:') else 'STOP: '+type(exc).__name__,file=sys.stderr);sys.exit(2)
