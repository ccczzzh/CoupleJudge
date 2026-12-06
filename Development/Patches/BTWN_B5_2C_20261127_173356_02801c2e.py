"""B5.2C scoped unbound probe candidate; no live services or database access."""
import ast, hashlib, json, os, shutil, subprocess, sys, threading, time, tempfile
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4
from types import SimpleNamespace
BASE='2629a28217bb3ff14bc64809ac3908a7afe1f718'
BRANCH='release/b5-20261127_164000_aa16acc2'
NAME='CoupleJudge-B5-20261127_164000_aa16acc2'
GATE='B5_1C_20261127_164758_807f2704'
GATE_HASH='9e91e13b74eeb808a82aad0c9f291af94d3728527d5a9f94f76aa45b7140a246'
PRIOR='B5_2B_20261127_173047_bec304e8'
FRONT='frontend/src/services/'
READ='backend/app/services/g01_couple_me_safe_send_candidate.py'
CLIENT=FRONT+'api-client.ts'
MODULES=['auth-session','relationship-privacy','api-client','wechat-login','couple-api','decision-api','page-privacy','foreground-privacy']
DOCS={'TODOLIST.md','archive/todolist/README.md','archive/todolist/TODOLIST_2026-11-27_pre-B5-release.md','docs/BTWN_B4_Closure_and_B5_Plan_2026-11-27.md'}
PRIOR_HASHES={
'backend/app/services/g01_account_invite_boundary_candidate.py':'d5507fccc3819496ec4edb53418dbeb4cc7f886e6e23be45ceb3640f42907f4a',
'backend/app/services/g01_business_write_safe_send_candidate.py':'722d0e3668caed7838e918a1dab47225f77d99bc85430fa738347b47376e2c04',
READ:'4b00a260f161e4213adc9b2d57be6a8f5818d0993564c9922fbff0624d291dca',
'backend/app/services/g01_unlink_boundary_candidate.py':'5a940040470c1bf222173dfb17100e847e6323525ff1f3569f8082db58bfa3a2',
'frontend/src/pages/profile/index.tsx':'59e9e22c7c3b14e46794fcd894c01ef59a36e180f84db39c88d26a614ebfdf87',
CLIENT:'c1f24cb831906a0d75944caa0b062ce6d1a50f7610a5c50ebc39b9cc634cc633'}
JS="\n'use strict';\nconst fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');\nconst A='11111111-1111-4111-8111-111111111111',B='22222222-2222-4222-8222-222222222222',C='33333333-3333-4333-8333-333333333333';\nconst TA='A'.repeat(43),TB='B'.repeat(43),KEY='couplejudge_auth_session_v1';\nconst ME='/api/v1/couples/me',PENDING='/api/v1/couples/unlink/requests/pending',DEC='/api/v1/decisions';\nfunction server(){\n const s={calls:[],rows:[],mode:'active',hold:null};\n s.request=async o=>{\n  const u=new URL(o.url);assert.equal(u.origin,'https://fixture.invalid');\n  const actor=({['Bearer '+TA]:A,['Bearer '+TB]:B})[o.header.Authorization];\n  const expected=o.header['X-CJ-Expected-User-Id'];\n  s.calls.push({method:o.method,path:u.pathname,actor:actor===A?'A':actor===B?'B':'invalid',expected:expected===A?'A':expected===B?'B':'absent_or_invalid'});\n  const reply=(statusCode,data=null,header={})=>({statusCode,data,header});\n  if(!actor||s.mode==='unauthorized'||(expected!==undefined&&expected!==actor))return reply(401);\n  const h={'x-cj-couple-id':C,'x-cj-relationship-version':'1','x-cj-relationship-status':s.mode==='paused'?'paused':'active'};\n  if(u.pathname===ME){\n   if(s.mode==='unbound'&&o.header['X-CJ-Relationship-Probe']==='1')return reply(204,null,{'x-cj-relationship-status':'unbound'});\n   if(s.mode==='bad204')return reply(204,null,{});\n   if(s.mode==='mixed204')return reply(204,null,{'x-cj-relationship-status':'unbound','x-cj-couple-id':C});\n   if(s.mode!=='active')return reply(404);return reply(200,{couple_id:C,partner_a_id:A,partner_b_id:B,status:'active'},h);}\n  if(u.pathname===PENDING){return s.mode==='paused'?reply(200,null,h):reply(404);}\n  if(s.mode!=='active')return reply(404);\n  if(u.pathname===DEC&&o.method==='POST'){\n   assert.deepEqual(Object.keys(o.data).sort(),['couple_id','title']);assert.equal(o.data.couple_id,C);\n   const row={case_id:`44444444-4444-4444-8444-${String(s.rows.length+1).padStart(12,'0')}`,created_by:actor,couple_id:C,title:o.data.title,invitation_status:'pending',status:'created'};s.rows.push(row);return reply(200,row,h);\n  }\n  if(u.pathname===DEC&&o.method==='GET'){\n   const result=reply(200,{decisions:s.rows.map(r=>({case_id:r.case_id,created_by_me:r.created_by===actor,invitation_status:'pending',status:'created'})),has_more:false,next_offset:null},h);\n   if(s.hold){const held=s.hold;s.hold=null;held.arrived();await held.promise;}\n   return result;\n  }\n  throw Error('Unexpected mock route');\n };return s;\n}\nfunction client(source,ts,s){\n const cache=new Map(),storage=new Map();let timers=0,interval=null;\n const taro={getStorageSync:k=>storage.get(k),setStorageSync:(k,v)=>storage.set(k,v),removeStorageSync:k=>storage.delete(k),request:s.request,login:async()=>{throw Error('Real login prohibited')},showToast:async()=>{}};\n const allowed=new Set(['auth-session','relationship-privacy','api-client','wechat-login','couple-api','decision-api','page-privacy','foreground-privacy']);\n function load(name){\n  if(name==='api-config')return {API_BASE_URL:'https://fixture.invalid'};\n  assert(allowed.has(name),'Unexpected import');if(cache.has(name))return cache.get(name).exports;\n  const file=path.join(source,name+'.ts');const raw=fs.readFileSync(file,'utf8');\n  const r=ts.transpileModule(raw,{reportDiagnostics:true,compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2020,esModuleInterop:true}});\n  assert(!(r.diagnostics||[]).some(d=>d.category===ts.DiagnosticCategory.Error),'TS transpile error');\n  const module={exports:{}};cache.set(name,module);\n  const sandbox={module,exports:module.exports,require:n=>n==='@tarojs/taro'?taro:n.startsWith('./')?load(n.slice(2)):(()=>{throw Error('Unexpected dependency')})(),setInterval:(f,ms)=>{interval={f,ms};return ++timers},clearInterval:()=>{interval=null}};\n  vm.runInNewContext(r.outputText,sandbox,{filename:name+'.js',timeout:2000});return module.exports;\n }\n function login(id,token){load('auth-session').saveAuthSession({user_id:id,access_token:token,expires_in:3600});}\n return {load,login,storage,interval:()=>interval};\n}\nasync function expectReject(fn){try{await fn();return false}catch{return true}}\nasync function suite(source,ts){\n const s=server(),a=client(source,ts,s),b=client(source,ts,s);a.login(A,TA);b.login(B,TB);\n const refresh=c=>c.load('api-client').refreshRelationship();const list=c=>c.load('decision-api').getMyDecisions();\n const create=(c,title)=>c.load('decision-api').createDecisionInvite(title,new (c.load('page-privacy').PagePrivacyLease)());\n await refresh(a);await refresh(b);await create(a,'fixture-A');await create(b,'fixture-B');\n const ra=await list(a),rb=await list(b);\n const checks={A_CREATOR:s.rows[0]?.created_by===A,B_CREATOR:s.rows[1]?.created_by===B,A_FLAGS:ra.decisions.length===2&&ra.decisions[0].created_by_me===true&&ra.decisions[1].created_by_me===false,B_FLAGS:rb.decisions.length===2&&rb.decisions[0].created_by_me===false&&rb.decisions[1].created_by_me===true};\n // Account metadata deliberately inconsistent; the mock's actor is based ONLY on bearer.\n const m=client(source,ts,s);m.login(B,TA);let n=s.rows.length;let k=s.calls.length;\n checks.MISMATCH_PROBE_REJECTED=await expectReject(()=>refresh(m));\n checks.MISMATCH_SESSION_CLEARED=m.load('auth-session').getAuthSession()===null;\n checks.MISMATCH_CREATE_REJECTED=await expectReject(()=>create(m,'fixture-mismatch'));\n checks.MISMATCH_NO_WRITE=s.rows.length===n&&s.calls.slice(k).every(c=>c.method==='GET');\n checks.MISMATCH_HEADER_SENT=s.calls[k]?.actor==='A'&&s.calls[k]?.expected==='B';\n const mismatch='REJECTED_BEFORE_BUSINESS_WRITE';\n // Same bearer in both independent clients produces the same server-relative role flags.\n const clone=client(source,ts,s);clone.login(A,TA);const ca=await list(clone),aa=await list(a);\n checks.SAME_BEARER_SAME_FLAGS=JSON.stringify(ca.decisions.map(x=>x.created_by_me))===JSON.stringify(aa.decisions.map(x=>x.created_by_me));\n let release,arrived;const gate=new Promise(r=>arrived=r);s.hold={arrived,promise:new Promise(r=>release=r)};\n const late=list(a);const lateResult=expectReject(()=>late);await gate;a.login(B,TB);release();checks.LATE_OLD_ACCOUNT_REJECTED=await lateResult;\n const u=client(source,ts,s);u.login(A,TA);s.mode='unbound';let start=s.calls.length;await refresh(u);await refresh(u);const seq=s.calls.slice(start);start=s.calls.length;await Promise.all([refresh(u),refresh(u),refresh(u)]);const parallel=s.calls.slice(start);\n checks.SEQUENTIAL_ONE_EACH=seq.length===2&&seq.every(c=>c.path===ME);\n checks.PARALLEL_ONE=parallel.length===1&&parallel[0].path===ME;\n checks.UNBOUND_PRIVATE_LIST_BLOCKED=await expectReject(()=>list(u));\n checks.UNBOUND_NO_DECISION_GET=s.calls.slice(start).every(c=>c.path!==DEC);\n s.mode='ambiguous';checks.AMBIGUOUS_404_REJECTED=await expectReject(()=>refresh(u));\n s.mode='bad204';checks.MISSING_HEADER_REJECTED=await expectReject(()=>refresh(u));\n s.mode='mixed204';checks.MIXED_HEADER_REJECTED=await expectReject(()=>refresh(u));\n s.mode='active';await refresh(u);checks.RECOVERY_ACTIVE=u.load('relationship-privacy').relationshipPrivacy.ticket().relation?.status==='active';\n const activeTicket=u.load('relationship-privacy').relationshipPrivacy.ticket();\n s.mode='unbound';await refresh(u);checks.OLD_RELATION_INVALIDATED=!u.load('relationship-privacy').relationshipPrivacy.current(activeTicket)&&u.load('relationship-privacy').relationshipPrivacy.ticket().relation===null;\n s.mode='active';await refresh(u);checks.REBIND_VISIBLE=u.load('relationship-privacy').relationshipPrivacy.ticket().relation?.status==='active';\n s.mode='paused';await refresh(u);checks.PAUSED_RECOGNIZED=u.load('relationship-privacy').relationshipPrivacy.ticket().relation?.status==='paused';checks.PAUSED_PRIVATE_LIST_BLOCKED=await expectReject(()=>list(u));\n s.mode='unauthorized';checks.UNAUTHORIZED_REJECTED=await expectReject(()=>refresh(u));checks.UNAUTHORIZED_SESSION_CLEARED=u.load('auth-session').getAuthSession()===null;\n checks.ALL_REQUESTS_EXPECTED_ACTOR=s.calls.every(c=>c.expected==='A'||c.expected==='B');\n return {checks,observations:{storage_bearer_mismatch:mismatch,sequential_unbound_requests:seq.map(c=>c.path===ME?'ME':c.path===PENDING?'PENDING':'OTHER'),parallel_unbound_requests:parallel.map(c=>c.path===ME?'ME':c.path===PENDING?'PENDING':'OTHER')},scope:'ACTUAL_FRONTEND_MODULES_MOCK_TRANSPORT_AND_MOCK_SERVER_NOT_REAL_WECHAT_OR_DB'};\n}\nasync function self(){const s=server();const h={Authorization:'Bearer '+TA};const me=await s.request({url:'https://fixture.invalid'+ME,header:h,method:'GET'});const bad=await s.request({url:'https://fixture.invalid'+ME,header:{},method:'GET'});s.mode='unbound';const u=await s.request({url:'https://fixture.invalid'+ME,header:h,method:'GET'});assert.equal(me.data.partner_a_id,A);assert.equal(bad.statusCode,401);assert.equal(u.statusCode,404);const v=await s.request({url:'https://fixture.invalid'+ME,method:'GET',header:{...h,'X-CJ-Relationship-Probe':'1'}});assert.equal(v.statusCode,204);assert.equal(v.header['x-cj-relationship-status'],'unbound');assert(await expectReject(()=>s.request({url:'https://outside.invalid'+ME,header:h,method:'GET'})));s.mode='active';const mismatch=await s.request({url:'https://fixture.invalid'+ME,method:'GET',header:{...h,'X-CJ-Expected-User-Id':B}});assert.equal(mismatch.statusCode,401);return {MOCK_ACTOR:true,MOCK_UNAUTHORIZED:true,MOCK_UNBOUND:true,MOCK_NEW_UNBOUND:true,EXTERNAL_ORIGIN_REJECTED:true,MOCK_EXPECTED_ACTOR_MISMATCH:true};}\n(async()=>{if(process.argv[2]==='--self-test')console.log(JSON.stringify(await self()));else{const ts=require(process.argv[3]);assert.equal(ts.version,'5.9.3');console.log(JSON.stringify(await suite(process.argv[2],ts)));}})().catch(e=>{console.error('HARNESS_ERROR '+e.name);process.exitCode=1});\n"

def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,msg):
    if not v:raise RuntimeError(msg)
def norm(b):
    b.decode('utf-8');need(b'\0' not in b,'Unexpected binary');return b.replace(b'\r\n',b'\n')
def once(s,a,b):
    need(s.count(a)==1,'Patch anchor count not one: '+a.splitlines()[0][:100]);return s.replace(a,b,1)

def probe_header(scope):
    return tuple(v for k,v in scope.get('headers',[]) if k.lower()==b'x-cj-relationship-probe')

DELIVER='''    def _deliver_unbound(self, actor, digest, send, abort):
        # New contract only for the authenticated actor's own /me. Lock the
        # same user row as F02 writers; recheck credentials and actual absence.
        # A stale discovery result, paused relation or conflict is not unbound.
        with self.factory() as db, db.begin():
            if db.get_bind().dialect.name != 'mysql':
                return 503
            user = db.scalar(select(User.user_id).where(User.user_id == actor).with_for_update(read=True))
            if user is None:
                return 401
            credential = db.scalar(select(AuthSession.session_id).where(AuthSession.user_id == actor, AuthSession.token_hash == digest, AuthSession.revoked_at.is_(None), AuthSession.expires_at > now()).with_for_update(read=True))
            if credential is None:
                return 401
            try:
                eligible = _eligible(db, actor)
            except ValueError:
                return 404
            if eligible.is_couple_linked is not False:
                return 404
            response = Response(status_code=204, headers={'Cache-Control':'no-store','X-CJ-Relationship-Status':'unbound'})
            deadline = time.monotonic() + self.window
            for frame in ({'type':'http.response.start','status':204,'headers':response.raw_headers}, {'type':'http.response.body','body':b'','more_body':False}):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError('Send window expired')
                from_thread.run(managed_send, send, frame, abort, remaining)
        return None

'''

def patch(p,s):
    if p==READ:
        s=once(s,'from fastapi.responses import JSONResponse','from fastapi.responses import JSONResponse, Response')
        s=once(s,'from app.models import AuthSession','from app.models import AuthSession, User\nfrom app.services.couple_linking import _eligible')
        import inspect
        s=once(s,'def digest_bearer(scope):',inspect.getsource(probe_header)+'\n\ndef digest_bearer(scope):')
        s=once(s,'    def _forward(self, digest, send, abort, route, query, expected=()):',DELIVER+'    def _forward(self, digest, send, abort, route, query, expected=(), probe_v1=False):')
        s=once(s,'''        except (G01MembershipConflict, G01RelationshipUnavailable):
            if started:
                raise
            return 404''','''        except G01MembershipConflict:
            if started:
                raise
            return 404
        except G01RelationshipUnavailable:
            if started:
                raise
            if probe_v1 and route[0] == 'me':
                return self._deliver_unbound(actor, digest, send, abort)
            return 404''')
        s=once(s,'        digest = digest_bearer(scope)','''        probe = probe_header(scope)
        if probe and (route[0] != 'me' or probe != (b'1',)):
            return await deny(400)
        digest = digest_bearer(scope)''')
        s=once(s,'expected_user_header(scope), abandon_on_cancel=False','expected_user_header(scope), probe == (b\'1\',), abandon_on_cancel=False')
    elif p==CLIENT:
        s=once(s,'  if (key !== undefined) header[\'Idempotency-Key\'] = key',"  if (path === ME && method === 'GET') header['X-CJ-Relationship-Probe'] = '1'\n  if (key !== undefined) header['Idempotency-Key'] = key")
        s=once(s,'''      if (r.statusCode === 404 && noRelationMetadata(r.header)) {''','''      if (r.statusCode === 204) {
        if (!unboundHeader(r.header)) throw stale()
      } else if (r.statusCode === 404 && noRelationMetadata(r.header)) {''')
        s=once(s,'''        if (!(pending.statusCode === 404 && noRelationMetadata(pending.header))) {
          check(pending,session)
          relation = readRelation(pending.header)
          if (relation.status !== 'paused') throw stale()
        }''','''        // Two generic denials do not prove absence. B5 requires the explicit
        // authenticated unbound receipt; legacy server failure stays closed.
        if (pending.statusCode === 404) throw stale()
        check(pending,session)
        relation = readRelation(pending.header)
        if (relation.status !== 'paused') throw stale()''')
    else:raise RuntimeError('Unexpected patch path')
    return s

def extract(text,name,env):
    nodes=[n for n in ast.walk(ast.parse(text)) if isinstance(n,ast.FunctionDef) and n.name==name]
    need(len(nodes)==1,'Function extraction ambiguous: '+name)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'<candidate-function>','exec'),env)
    return env[name]

class Field:
    def __eq__(self,x):return self
    def __gt__(self,x):return self
    def is_(self,x):return self
class Query:
    def where(self,*x):return self
    def with_for_update(self,*,read):need(read is True,'Expected shared lock');return self
class MockResponse:
    def __init__(self,*,status_code,headers):
        need(status_code==204,'Wrong status');self.raw_headers=[(k.lower().encode(),v.encode()) for k,v in headers.items()]
class Denied(Exception):pass
class Conflict(Exception):pass
class MockDB:
    def __init__(self,values,events,dialect='mysql'):self.values=iter(values);self.events=events;self.dialect=dialect;self.in_tx=False
    def __enter__(self):return self
    def __exit__(self,*a):return False
    def begin(self):
        db=self
        class Tx:
            def __enter__(self):db.in_tx=True;db.events.append('begin');return self
            def __exit__(self,*a):db.in_tx=False;db.events.append('end');return False
        return Tx()
    def get_bind(self):return SimpleNamespace(dialect=SimpleNamespace(name=self.dialect))
    def scalar(self,q):need(self.in_tx,'Query outside tx');self.events.append('query');return next(self.values)

def backend_checks(text):
    a=UUID('11111111-1111-4111-8111-111111111111');checks={}
    env={'UUID':UUID};h=extract(text,'probe_header',env)
    checks['HEADER_CASE_INSENSITIVE']=h({'headers':[(b'X-CJ-Relationship-Probe',b'1')]})==(b'1',)
    checks['HEADER_DUPLICATE_DISTINGUISHED']=h({'headers':[(b'x-cj-relationship-probe',b'1')]*2})!=(b'1',)
    for name,values,flag,denied,dialect,expected in [
        ('UNBOUND',[a,a],False,False,'mysql',None),('NO_USER',[None],False,False,'mysql',401),('REVOKED',[a,None],False,False,'mysql',401),('ACTIVE_OR_PAUSED',[a,a],False,True,'mysql',404),('CORRUPT_FLAG',[a,a],None,False,'mysql',404),('LINKED_FLAG',[a,a],True,False,'mysql',404),('NON_MYSQL',[],False,False,'sqlite',503)]:
        ev=[];frames=[];db=MockDB(values,ev,dialect)
        def eligible(d,actor):
            need(d.in_tx and actor==a,'Eligible outside lock');ev.append('eligible')
            if denied:raise ValueError('fixture relationship exists')
            return SimpleNamespace(is_couple_linked=flag)
        def emit(fn,send,frame,abort,remain):
            need(db.in_tx and remain>0,'Send outside transaction');frames.append(frame);ev.append('send')
        e={'User':SimpleNamespace(user_id=Field()),'AuthSession':SimpleNamespace(**{x:Field() for x in ['session_id','user_id','token_hash','revoked_at','expires_at']}),'select':lambda *a:Query(),'now':lambda:0,'_eligible':eligible,'Response':MockResponse,'time':time,'from_thread':SimpleNamespace(run=emit),'managed_send':object()}
        f=extract(text,'_deliver_unbound',e);result=f(SimpleNamespace(factory=lambda:db,window=8),a,'synthetic',None,None)
        checks[name]=result==expected and (len(frames)==2 if expected is None else not frames)
        if name=='UNBOUND':
            checks['EMPTY_BODY']=frames[1]['body']==b'' and not frames[1]['more_body'];checks['EXACT_MARKER']=dict(frames[0]['headers'])=={b'cache-control':b'no-store',b'x-cj-relationship-status':b'unbound'};checks['LOCK_THROUGH_SEND']=ev==['begin','query','query','eligible','send','send','end']
    # Exercise actual _forward's exception dispatch with fake credential lookup and read scope.
    class Lookup(MockDB):
        def scalar(self,q):return a
    from contextlib import contextmanager
    for name,exc,route,mode,expected in [('NEW_ME',Denied,('me',),True,204),('LEGACY_ME',Denied,('me',),False,404),('PRIVATE_DENIAL',Denied,('list',),True,404),('CONFLICT',Conflict,('me',),True,404)]:
        @contextmanager
        def scope(*args,**kwargs):raise exc();yield
        e={'Session':Lookup,'AuthSession':SimpleNamespace(**{x:Field() for x in ['session_id','user_id','token_hash','revoked_at','expires_at']}),'select':lambda *a:Query(),'now':lambda:0,'expected_actor_matches':lambda actor,expected:actor==a,'mysql_current_read_scope':scope,'G01MembershipConflict':Conflict,'G01RelationshipUnavailable':Denied,'HTTPException':type('HTTPException',(Exception,),{})}
        f=extract(text,'_forward',e);calls=[];obj=SimpleNamespace(factory=lambda:Lookup([],[]),_deliver_unbound=lambda *x:calls.append(x) or 204)
        checks['DISPATCH_'+name]=f(obj,'synthetic',None,None,route,None,(),mode)==expected and len(calls)==(1 if expected==204 else 0)
    need(all(checks.values()),'Backend isolated check failed: '+','.join(k for k,v in checks.items() if not v));return checks

def selftest():
    checks={'ANCHOR':once('abc','b','x')=='axc','EOL':norm(b'a\r\n')==b'a\n','HEADER_ABSENT':probe_header({})==(),'HEADER_PRESENT':probe_header({'headers':[(b'X-CJ-Relationship-Probe',b'1')]})==(b'1',)}
    for label,s in [('MISSING','ac'),('DUPLICATE','abbc')]:
        try:once(s,'b','x');checks[label]=False
        except RuntimeError:checks[label]=True
    need(all(checks.values()),'Self test failed');return checks

def main():
    root=Path.cwd().resolve();b5=root.parent/NAME;run=root/'Testing/Runs'/('B5_2C_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]);run.mkdir(parents=True,exist_ok=False)
    start=time.monotonic();stop=threading.Event();lock=threading.Lock();stage=[0,'Starting'];r={'STATUS':'REVIEW_REQUIRED','B5_SOURCE_WRITES':[]}
    def progress(p,msg):
        with lock:
            stage[:]=[p,msg];n=p*30//100;print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {msg} | {time.monotonic()-start:.1f}s",flush=True)
    def pulse():
        while not stop.wait(5):progress(*stage)
    threading.Thread(target=pulse,daemon=True).start()
    env=os.environ.copy();env.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0');env.pop('NODE_OPTIONS',None);env.pop('NODE_PATH',None)
    def cmd(args,cwd=b5,timeout=30):
        z=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True,timeout=timeout)
        need(z.returncode==0,'Command failed: '+Path(str(args[0])).name+' '+str(args[1])[:45]+' exit='+str(z.returncode));return z.stdout
    def paths(raw):return {x.decode('utf-8') for x in raw.split(b'\0') if x}
    def changes():return paths(cmd(['git','diff','--name-only','-z']))|paths(cmd(['git','ls-files','--others','--exclude-standard','-z']))
    def verify_worktree(g):
        need(cmd(['git','rev-parse','HEAD']).decode().strip()==BASE,'Wrong HEAD');need(cmd(['git','branch','--show-current']).decode().strip()==BRANCH,'Wrong branch');need(not cmd(['git','diff','--cached','--name-only','-z']),'Unexpected staged paths');need(changes()==DOCS|set(PRIOR_HASHES),'Unexpected changed paths');need(all(sha((b5/p).read_bytes())==h for p,h in g['document_sha256'].items()),'Document bytes changed')
    try:
        progress(5,'Checking runner and mock transport');r['SELF_TEST']=selftest();harness=run/'unbound_regression.cjs';harness.write_text(JS,encoding='utf-8');node=shutil.which('node');need(node,'Node missing');cmd([node,'--check',harness],cwd=run);r['MOCK_SELF_TEST']=json.loads(cmd([node,harness,'--self-test'],cwd=run))
        progress(20,'Checking prior baseline and six applied files');raw=(root/'Testing/Runs'/GATE/'B5_BASELINE_GATE.json').read_bytes();need(sha(raw)==GATE_HASH,'Baseline record mismatch');g=json.loads(raw);need(g['source_commit']==BASE and g['branch']==BRANCH and Path(g['worktree']).resolve()==b5.resolve() and g['release_gate']=='V1_NO_GO','Wrong baseline identity');d=json.loads((root/'Testing/Runs'/PRIOR/'RESULTS.json').read_bytes());need(d['B5_2B_GATE']=='PASS' and d['RELEASE_GATE']=='V1_NO_GO' and set(d['B5_SOURCE_WRITES'])==set(PRIOR_HASHES) and {p:v['after'] for p,v in d['PATCH_SHA256'].items()}==PRIOR_HASHES and all(d['FRONTEND_MOCK']['checks'].values()) and all(d['BACKEND_ISOLATED_CHECKS'].values()),'Previous evidence mismatch');verify_worktree(g)
        before={p:(b5/p).read_bytes() for p in PRIOR_HASHES};need(all(sha(before[p])==h for p,h in PRIOR_HASHES.items()),'Prior patch bytes changed')
        progress(35,'Preparing two-file candidate and scoped source snapshot');scope=sorted(set(PRIOR_HASHES)|{FRONT+x+'.ts' for x in MODULES}|{'backend/app/services/couple_linking.py','backend/app/services/g01_mysql_lock_v2.py','backend/app/services/g01_mysql_read_scope_v1.py'});source=run/'frontend_services';source.mkdir();proposal=run/'proposal';proposal.mkdir();originals=run/'originals';originals.mkdir();patched={}
        for i,p in enumerate(scope,1):
            actual=(b5/p).read_bytes();before[p]=actual
            if p not in PRIOR_HASHES:need(norm(actual)==norm(cmd(['git','show',BASE+':'+p])),'Unexpected source content: '+p)
            text=norm(actual).decode();new=patch(p,text) if p in (READ,CLIENT) else text
            if p in (READ,CLIENT):
                need(new!=text,'No change: '+p);need(b'\r\n' not in actual or b'\n' not in actual.replace(b'\r\n',b''),'Mixed EOL: '+p);data=new.encode().replace(b'\n',b'\r\n') if b'\r\n' in actual else new.encode();patched[p]=data
                for folder,value in [(proposal,data),(originals,actual)]:
                    dest=folder/p;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(value)
            if p.startswith(FRONT):(source/Path(p).name).write_text(new,encoding='utf-8')
            if i%4==0 or i==len(scope):progress(35+20*i//len(scope),f'Source files {i}/{len(scope)}')
        progress(60,'Testing actual candidate backend functions against synthetic DB control flow');read=norm(patched[READ]).decode();compile(read,READ,'exec');r['BACKEND_ISOLATED_CHECKS']=backend_checks(read)
        progress(75,'Running actual frontend modules against mock transport');ts=root/'Testing/Runs/B4_UNIFIED_U5C_R1_20261127_112603_133d302e/frontend/node_modules/typescript';need(json.loads((ts/'package.json').read_text(encoding='utf-8'))['version']=='5.9.3','Wrong TS reference version');r['FRONTEND_MOCK']=json.loads(cmd([node,harness,source,ts],cwd=run,timeout=45));need(all(r['FRONTEND_MOCK']['checks'].values()),'Frontend checks failed: '+','.join(k for k,v in r['FRONTEND_MOCK']['checks'].items() if not v))
        progress(85,'Verifying exact input bytes before local apply');verify_worktree(g);need(all((b5/p).read_bytes()==v for p,v in before.items()),'Source changed during tests');r['PATCH_SHA256']={p:{'before':sha(before[p]),'after':sha(v)} for p,v in patched.items()};(run/'PATCH_MANIFEST.json').write_text(json.dumps(r['PATCH_SHA256'],indent=2),encoding='utf-8')
        for p,v in patched.items():
            dest=b5/p;need(dest.read_bytes()==before[p],'Concurrent source edit: '+p);tmp=dest.with_name(dest.name+'.b5-'+uuid4().hex+'.tmp')
            with tmp.open('xb') as f:f.write(v)
            os.replace(tmp,dest);r['B5_SOURCE_WRITES'].append(p);(run/'APPLIED.json').write_text(json.dumps(r['B5_SOURCE_WRITES']),encoding='utf-8')
        progress(95,'Verifying exact two-file patch and preserved inputs');verify_worktree(g);need(all((b5/p).read_bytes()==patched.get(p,v) for p,v in before.items()),'Post-apply mismatch');r.update(STATUS='PASS',B5_2C_GATE='PASS',BUG001='OPEN_PENDING_REAL_STACK_AND_DEVICE_ACCEPTANCE',OBS001='CANDIDATE_FIXED_MOCK_SCOPE_PENDING_REAL_STACK',ORIGINAL_INCIDENT_ROOT_CAUSE='UNPROVEN',POLL_INTERVAL_CHANGED='NO',LEGACY_CLIENT='UNCHANGED_404_WITHOUT_PROBE_HEADER',NEW_CLIENT_OLD_SERVER='FAIL_CLOSED_IF_UNBOUND',NEXT='B5.2D isolated runtime integration')
    except Exception as exc:r.update(ERROR_TYPE=type(exc).__name__,ERROR=str(exc) if isinstance(exc,RuntimeError) else 'Unexpected local error; preserve evidence; no automatic rollback')
    finally:
        stop.set();r.update(REAL_WECHAT_LOGIN='NO',DATABASE_ACCESSED='NO',CONTAINERS_MODIFIED='NO',GIT_STAGE_COMMIT_PUSH='NO',PRODUCTION_DEPLOYMENT='NO',RELEASE_GATE='V1_NO_GO',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=0 if r['STATUS']=='PASS' else 1);report='===== B5.2C FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in r.items())+'\n===== END FINAL REPORT =====';(run/'RESULTS.json').write_text(json.dumps(r,indent=2,ensure_ascii=True),encoding='utf-8');(run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8');progress(100,'Unbound candidate finished');print(report)
    return r['EXIT_CODE']
if __name__=='__main__':
    if '--self-test' in sys.argv:
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'regression.cjs';p.write_text(JS,encoding='utf-8');subprocess.run(['node','--check',str(p)],check=True,timeout=10);subprocess.run(['node',str(p),'--self-test'],check=True,timeout=10);print(json.dumps(selftest()))
    else:raise SystemExit(main())
