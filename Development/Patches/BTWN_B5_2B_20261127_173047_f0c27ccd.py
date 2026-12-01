"""B5.2B: candidate expected-actor consistency check. No live services, no DB, no Git writes."""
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
DIAG='B5_2A_20261127_171751_fec02fad'
FRONT='frontend/src/services/'
BACK='backend/app/services/'
READ=BACK+'g01_couple_me_safe_send_candidate.py'
WRITE=BACK+'g01_business_write_safe_send_candidate.py'
ACCOUNT=BACK+'g01_account_invite_boundary_candidate.py'
UNLINK=BACK+'g01_unlink_boundary_candidate.py'
CLIENT=FRONT+'api-client.ts'
PROFILE='frontend/src/pages/profile/index.tsx'
MODULES=['auth-session','relationship-privacy','api-client','wechat-login','couple-api','decision-api','page-privacy','foreground-privacy']
TARGETS=[READ,WRITE,ACCOUNT,UNLINK,CLIENT,PROFILE]
DOCS={'TODOLIST.md','archive/todolist/README.md','archive/todolist/TODOLIST_2026-11-27_pre-B5-release.md','docs/BTWN_B4_Closure_and_B5_Plan_2026-11-27.md'}
JS="\n'use strict';\nconst fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');\nconst A='11111111-1111-4111-8111-111111111111',B='22222222-2222-4222-8222-222222222222',C='33333333-3333-4333-8333-333333333333';\nconst TA='A'.repeat(43),TB='B'.repeat(43),KEY='couplejudge_auth_session_v1';\nconst ME='/api/v1/couples/me',PENDING='/api/v1/couples/unlink/requests/pending',DEC='/api/v1/decisions';\nfunction server(){\n const s={calls:[],rows:[],mode:'active',hold:null};\n s.request=async o=>{\n  const u=new URL(o.url);assert.equal(u.origin,'https://fixture.invalid');\n  const actor=({['Bearer '+TA]:A,['Bearer '+TB]:B})[o.header.Authorization];\n  const expected=o.header['X-CJ-Expected-User-Id'];\n  s.calls.push({method:o.method,path:u.pathname,actor:actor===A?'A':actor===B?'B':'invalid',expected:expected===A?'A':expected===B?'B':'absent_or_invalid'});\n  const reply=(statusCode,data=null,header={})=>({statusCode,data,header});\n  if(!actor||s.mode==='unauthorized'||(expected!==undefined&&expected!==actor))return reply(401);\n  const h={'x-cj-couple-id':C,'x-cj-relationship-version':'1','x-cj-relationship-status':s.mode==='paused'?'paused':'active'};\n  if(u.pathname===ME){if(s.mode!=='active')return reply(404);return reply(200,{couple_id:C,partner_a_id:A,partner_b_id:B,status:'active'},h);}\n  if(u.pathname===PENDING){return s.mode==='paused'?reply(200,null,h):reply(404);}\n  if(s.mode!=='active')return reply(404);\n  if(u.pathname===DEC&&o.method==='POST'){\n   assert.deepEqual(Object.keys(o.data).sort(),['couple_id','title']);assert.equal(o.data.couple_id,C);\n   const row={case_id:`44444444-4444-4444-8444-${String(s.rows.length+1).padStart(12,'0')}`,created_by:actor,couple_id:C,title:o.data.title,invitation_status:'pending',status:'created'};s.rows.push(row);return reply(200,row,h);\n  }\n  if(u.pathname===DEC&&o.method==='GET'){\n   const result=reply(200,{decisions:s.rows.map(r=>({case_id:r.case_id,created_by_me:r.created_by===actor,invitation_status:'pending',status:'created'})),has_more:false,next_offset:null},h);\n   if(s.hold){const held=s.hold;s.hold=null;held.arrived();await held.promise;}\n   return result;\n  }\n  throw Error('Unexpected mock route');\n };return s;\n}\nfunction client(source,ts,s){\n const cache=new Map(),storage=new Map();let timers=0,interval=null;\n const taro={getStorageSync:k=>storage.get(k),setStorageSync:(k,v)=>storage.set(k,v),removeStorageSync:k=>storage.delete(k),request:s.request,login:async()=>{throw Error('Real login prohibited')},showToast:async()=>{}};\n const allowed=new Set(['auth-session','relationship-privacy','api-client','wechat-login','couple-api','decision-api','page-privacy','foreground-privacy']);\n function load(name){\n  if(name==='api-config')return {API_BASE_URL:'https://fixture.invalid'};\n  assert(allowed.has(name),'Unexpected import');if(cache.has(name))return cache.get(name).exports;\n  const file=path.join(source,name+'.ts');const raw=fs.readFileSync(file,'utf8');\n  const r=ts.transpileModule(raw,{reportDiagnostics:true,compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2020,esModuleInterop:true}});\n  assert(!(r.diagnostics||[]).some(d=>d.category===ts.DiagnosticCategory.Error),'TS transpile error');\n  const module={exports:{}};cache.set(name,module);\n  const sandbox={module,exports:module.exports,require:n=>n==='@tarojs/taro'?taro:n.startsWith('./')?load(n.slice(2)):(()=>{throw Error('Unexpected dependency')})(),setInterval:(f,ms)=>{interval={f,ms};return ++timers},clearInterval:()=>{interval=null}};\n  vm.runInNewContext(r.outputText,sandbox,{filename:name+'.js',timeout:2000});return module.exports;\n }\n function login(id,token){load('auth-session').saveAuthSession({user_id:id,access_token:token,expires_in:3600});}\n return {load,login,storage,interval:()=>interval};\n}\nasync function expectReject(fn){try{await fn();return false}catch{return true}}\nasync function suite(source,ts){\n const s=server(),a=client(source,ts,s),b=client(source,ts,s);a.login(A,TA);b.login(B,TB);\n const refresh=c=>c.load('api-client').refreshRelationship();const list=c=>c.load('decision-api').getMyDecisions();\n const create=(c,title)=>c.load('decision-api').createDecisionInvite(title,new (c.load('page-privacy').PagePrivacyLease)());\n await refresh(a);await refresh(b);await create(a,'fixture-A');await create(b,'fixture-B');\n const ra=await list(a),rb=await list(b);\n const checks={A_CREATOR:s.rows[0]?.created_by===A,B_CREATOR:s.rows[1]?.created_by===B,A_FLAGS:ra.decisions.length===2&&ra.decisions[0].created_by_me===true&&ra.decisions[1].created_by_me===false,B_FLAGS:rb.decisions.length===2&&rb.decisions[0].created_by_me===false&&rb.decisions[1].created_by_me===true};\n // Account metadata deliberately inconsistent; the mock's actor is based ONLY on bearer.\n const m=client(source,ts,s);m.login(B,TA);let n=s.rows.length;let k=s.calls.length;\n checks.MISMATCH_PROBE_REJECTED=await expectReject(()=>refresh(m));\n checks.MISMATCH_SESSION_CLEARED=m.load('auth-session').getAuthSession()===null;\n checks.MISMATCH_CREATE_REJECTED=await expectReject(()=>create(m,'fixture-mismatch'));\n checks.MISMATCH_NO_WRITE=s.rows.length===n&&s.calls.slice(k).every(c=>c.method==='GET');\n checks.MISMATCH_HEADER_SENT=s.calls[k]?.actor==='A'&&s.calls[k]?.expected==='B';\n const mismatch='REJECTED_BEFORE_BUSINESS_WRITE';\n // Same bearer in both independent clients produces the same server-relative role flags.\n const clone=client(source,ts,s);clone.login(A,TA);const ca=await list(clone),aa=await list(a);\n checks.SAME_BEARER_SAME_FLAGS=JSON.stringify(ca.decisions.map(x=>x.created_by_me))===JSON.stringify(aa.decisions.map(x=>x.created_by_me));\n let release,arrived;const gate=new Promise(r=>arrived=r);s.hold={arrived,promise:new Promise(r=>release=r)};\n const late=list(a);const lateResult=expectReject(()=>late);await gate;a.login(B,TB);release();checks.LATE_OLD_ACCOUNT_REJECTED=await lateResult;\n const u=client(source,ts,s);u.login(A,TA);s.mode='unbound';let start=s.calls.length;await refresh(u);await refresh(u);const seq=s.calls.slice(start);start=s.calls.length;await Promise.all([refresh(u),refresh(u),refresh(u)]);const parallel=s.calls.slice(start);\n checks.UNBOUND_PRIVATE_LIST_BLOCKED=await expectReject(()=>list(u));\n checks.UNBOUND_NO_DECISION_GET=s.calls.slice(start).every(c=>c.path!==DEC);\n s.mode='paused';await refresh(u);checks.PAUSED_RECOGNIZED=u.load('relationship-privacy').relationshipPrivacy.ticket().relation?.status==='paused';checks.PAUSED_PRIVATE_LIST_BLOCKED=await expectReject(()=>list(u));\n s.mode='unauthorized';checks.UNAUTHORIZED_REJECTED=await expectReject(()=>refresh(u));checks.UNAUTHORIZED_SESSION_CLEARED=u.load('auth-session').getAuthSession()===null;\n checks.ALL_REQUESTS_EXPECTED_ACTOR=s.calls.every(c=>c.expected==='A'||c.expected==='B');\n return {checks,observations:{storage_bearer_mismatch:mismatch,sequential_unbound_requests:seq.map(c=>c.path===ME?'ME':c.path===PENDING?'PENDING':'OTHER'),parallel_unbound_requests:parallel.map(c=>c.path===ME?'ME':c.path===PENDING?'PENDING':'OTHER')},scope:'ACTUAL_FRONTEND_MODULES_MOCK_TRANSPORT_AND_MOCK_SERVER_NOT_REAL_WECHAT_OR_DB'};\n}\nasync function self(){const s=server();const h={Authorization:'Bearer '+TA};const me=await s.request({url:'https://fixture.invalid'+ME,header:h,method:'GET'});const bad=await s.request({url:'https://fixture.invalid'+ME,header:{},method:'GET'});s.mode='unbound';const u=await s.request({url:'https://fixture.invalid'+ME,header:h,method:'GET'});assert.equal(me.data.partner_a_id,A);assert.equal(bad.statusCode,401);assert.equal(u.statusCode,404);assert(await expectReject(()=>s.request({url:'https://outside.invalid'+ME,header:h,method:'GET'})));s.mode='active';const mismatch=await s.request({url:'https://fixture.invalid'+ME,method:'GET',header:{...h,'X-CJ-Expected-User-Id':B}});assert.equal(mismatch.statusCode,401);return {MOCK_ACTOR:true,MOCK_UNAUTHORIZED:true,MOCK_UNBOUND:true,EXTERNAL_ORIGIN_REJECTED:true,MOCK_EXPECTED_ACTOR_MISMATCH:true};}\n(async()=>{if(process.argv[2]==='--self-test')console.log(JSON.stringify(await self()));else{const ts=require(process.argv[3]);assert.equal(ts.version,'5.9.3');console.log(JSON.stringify(await suite(process.argv[2],ts)));}})().catch(e=>{console.error('HARNESS_ERROR '+e.name);process.exitCode=1});\n"

def sha(b): return hashlib.sha256(b).hexdigest()
def need(v,msg):
    if not v: raise RuntimeError(msg)
def norm(b):
    b.decode('utf-8'); need(b'\0' not in b,'Binary source rejected'); return b.replace(b'\r\n',b'\n')
def once(s,a,b):
    need(s.count(a)==1,'Patch anchor count !=1: '+a.splitlines()[0][:100]); return s.replace(a,b,1)

HELPER='''def expected_user_header(scope):
    """Optional B4-compatible client consistency hint; never an identity source."""
    return tuple(v for k, v in scope.get('headers', [])
                 if k.lower() == b'x-cj-expected-user-id')


def expected_actor_matches(actor, expected=()):
    # Bearer resolution remains authoritative. Duplicate or malformed hints fail closed.
    return isinstance(actor, UUID) and (not expected or (
        len(expected) == 1 and expected[0] == str(actor).encode('ascii')))


'''

def patch(path,s):
    if path==READ:
        s=once(s,'def digest_bearer(scope):',HELPER+'def digest_bearer(scope):')
        s=once(s,'def _forward(self, digest, send, abort, route, query):','def _forward(self, digest, send, abort, route, query, expected=()):')
        s=once(s,'if not isinstance(actor, UUID):\n                return 401','if not expected_actor_matches(actor, expected):\n                return 401')
        s=once(s,'self._forward, digest, send, abort, route, query, abandon_on_cancel=False','self._forward, digest, send, abort, route, query, expected_user_header(scope), abandon_on_cancel=False')
    elif path in (WRITE,ACCOUNT,UNLINK):
        if path==UNLINK:
            s=once(s,'from app.services.g01_couple_me_safe_send_candidate import digest_bearer, now','from app.services.g01_couple_me_safe_send_candidate import digest_bearer, now, expected_user_header, expected_actor_matches')
        else:
            s=once(s,'from app.services.g01_couple_me_safe_send_candidate import digest_bearer, now, managed_send','from app.services.g01_couple_me_safe_send_candidate import digest_bearer, now, managed_send, expected_user_header, expected_actor_matches')
        sig={WRITE:'def _forward(self,digest,route,payload,send,abort):',ACCOUNT:'def _forward(self,route,digest,payload,send,abort):',UNLINK:'def _unlink(self,route,digest,token,key,payload,send,abort):'}[path]
        s=once(s,sig,sig[:-2]+',expected=()):')
        s=once(s,'if not isinstance(actor,UUID):return 401','if not expected_actor_matches(actor,expected):return 401')
        call={WRITE:'self._forward,digest,route,payload,send,abort,abandon_on_cancel=False',ACCOUNT:'self._forward,route,digest,payload,send,abort,abandon_on_cancel=False',UNLINK:'self._unlink,route,digest,token,key,payload,send,abort,abandon_on_cancel=False'}[path]
        s=once(s,call,call.replace('abandon_on_cancel=False','expected_user_header(scope),abandon_on_cancel=False'))
        if path==ACCOUNT:
            s=once(s,"if route[0]=='login' and any(k.lower()==b'authorization' for k,v in scope.get('headers',[])):return await deny(400)","if route[0]=='login' and (expected_user_header(scope) or any(k.lower()==b'authorization' for k,v in scope.get('headers',[]))):return await deny(400)")
    elif path==CLIENT:
        s=once(s,"  const header: Record<string,string> = {'content-type':'application/json', Authorization:`Bearer ${session.accessToken}`}","  if (!currentSession(session)) throw stale()\n  const header: Record<string,string> = {'content-type':'application/json', Authorization:`Bearer ${session.accessToken}`, 'X-CJ-Expected-User-Id':session.userId}")
    elif path==PROFILE:
        s=once(s,"    if (!confirmation.confirm || logoutLock.current) return","    if (!confirmation.confirm || logoutLock.current) return\n    const confirmedSession = getAuthSession()\n    if (!confirmedSession || confirmedSession.userId !== session.userId || confirmedSession.accessToken !== session.accessToken) throw new Error('登录状态已变化，请重新操作')")
        s=once(s,"header: { Authorization: `Bearer ${session.accessToken}` }","header: { Authorization: `Bearer ${session.accessToken}`, 'X-CJ-Expected-User-Id': session.userId }")
        s=once(s,'if (current && current.accessToken === session.accessToken) {','if (current && current.userId === session.userId && current.accessToken === session.accessToken) {')
    else: raise RuntimeError('Unknown patch path')
    return s

def compile_functions(text, names, env):
    tree=ast.parse(text)
    for name in names:
        matches=[n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==name]
        need(len(matches)==1,'Function extraction ambiguous: '+name)
        exec(compile(ast.Module(body=matches,type_ignores=[]),'<actual-candidate-function>','exec'),env)
    return env

# Isolated execution of actual worker functions with a synthetic credential lookup;
# stop before business operations on the allowed path. No app imports or DB.
class StopBeforeBusiness(Exception):pass
class MockUnavailable(Exception):pass
class Field:
    def __eq__(self,other):return self
    def __gt__(self,other):return self
    def is_(self,other):return self
class MockSession:
    def __init__(self,actor):self.actor=actor
    def __enter__(self):return self
    def __exit__(self,*args):return False
    def get_bind(self):return SimpleNamespace(dialect=SimpleNamespace(name='mysql'))
    def scalar(self,query):return self.actor
class Query:
    def where(self,*args):return self
class MockSelf:
    def __init__(self,actor):self.actor=actor;self.calls=0
    def factory(self):
        self.calls+=1
        if self.calls>1:raise StopBeforeBusiness()
        return MockSession(self.actor)

def backend_checks(texts):
    a=UUID('11111111-1111-4111-8111-111111111111');b=UUID('22222222-2222-4222-8222-222222222222')
    aa=str(a).encode();bb=str(b).encode()
    e={'UUID':UUID};compile_functions(texts[READ],['expected_user_header','expected_actor_matches'],e);matches=e['expected_actor_matches'];header=e['expected_user_header']
    cases={'MATCH':matches(a,(aa,)),'LEGACY_ABSENT':matches(a,()),'MISMATCH':not matches(a,(bb,)),'DUPLICATE':not matches(a,(aa,aa)),'EMPTY':not matches(a,(b'',)),'MALFORMED':not matches(a,(b'bad',)),'INVALID_ACTOR':not matches(None,()),'CASE_INSENSITIVE_HEADER':header({'headers':[(b'X-CJ-Expected-User-Id',aa)]})==(aa,),'DUPLICATE_HEADER':header({'headers':[(b'X-CJ-Expected-User-Id',aa),(b'x-cj-expected-user-id',bb)]})==(aa,bb)}
    for p,fn,args in [(READ,'_forward',('digest',None,None,None,None)),(WRITE,'_forward',('digest',None,None,None,SimpleNamespace(is_set=lambda:False))),(ACCOUNT,'_forward',(('logout',None,204),'digest',None,None,SimpleNamespace(is_set=lambda:False))),(UNLINK,'_unlink',(None,'digest',None,None,None,None,SimpleNamespace(is_set=lambda:False)))]:
        env={**e,'Session':MockSession,'AuthSession':SimpleNamespace(user_id=Field(),token_hash=Field(),revoked_at=Field(),expires_at=Field()),'select':lambda *args:Query(),'now':lambda:0,'G01MembershipConflict':MockUnavailable,'G01RelationshipUnavailable':MockUnavailable,'HTTPException':MockUnavailable}
        # For allowed paths stop at the first post-identity business boundary.
        if p==WRITE:env['response_capture']=SimpleNamespace(set=lambda *args:(_ for _ in ()).throw(StopBeforeBusiness()))
        if p==UNLINK:
            # unpacking route is the first step after the check; stop via controlled abort.
            args=(('create',None,201,None),'digest',None,None,None,None,SimpleNamespace(is_set=lambda:(_ for _ in ()).throw(StopBeforeBusiness())))
        compile_functions(texts[p],[fn],env);work=env[fn];key=Path(p).stem
        for label,expected in [('WRONG',(bb,)),('DUP',(aa,aa)),('EMPTY',(b'',))]:
            obj=MockSelf(a);cases[key+'_'+label]=work(obj,*args,expected=expected)==401 and obj.calls==1
        for label,expected in [('MATCH',(aa,)),('LEGACY',())]:
            obj=MockSelf(a)
            try:work(obj,*args,expected=expected);ok=False
            except StopBeforeBusiness:ok=True
            cases[key+'_'+label]=ok
        tree=ast.parse(texts[p]);calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='run_sync' and any(isinstance(x,ast.Attribute) and x.attr==fn for x in n.args)]
        cases[key+'_DISPATCH_PROPAGATES']=len(calls)==1 and any(isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='expected_user_header' for x in calls[0].args)
    need(all(cases.values()),'Backend predicate/worker checks failed: '+','.join(k for k,v in cases.items() if not v));return cases

def selftest():
    checks={'EXACT_ANCHOR':once('abc','b','x')=='axc','EOL':norm(b'a\r\n')==b'a\n'}
    for label,s in [('MISSING_ANCHOR','ac'),('DUPLICATE_ANCHOR','abbc')]:
        try:once(s,'b','x');checks[label]=False
        except RuntimeError:checks[label]=True
    e={'UUID':UUID};compile_functions(HELPER,['expected_user_header','expected_actor_matches'],e);a=UUID('11111111-1111-4111-8111-111111111111');v=str(a).encode();f=e['expected_actor_matches'];checks.update(HINT_MATCH=f(a,(v,)),HINT_MISMATCH=not f(a,(b'bad',)),HINT_DUPLICATE=not f(a,(v,v)),HINT_LEGACY=f(a,()))
    need(all(checks.values()),'Self-test failed');return checks

def main():
    root=Path.cwd().resolve();b5=root.parent/NAME;run=root/'Testing/Runs'/('B5_2B_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]);run.mkdir(parents=True,exist_ok=False)
    start=time.monotonic();stop=threading.Event();lock=threading.Lock();stage=[0,'Starting'];r={'STATUS':'REVIEW_REQUIRED','B5_SOURCE_WRITES':[]}
    def progress(p,msg):
        with lock:
            stage[:]=[p,msg];n=int(p*30/100);print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {msg} | {time.monotonic()-start:.1f}s",flush=True)
    def pulse():
        while not stop.wait(5):progress(*stage)
    threading.Thread(target=pulse,daemon=True).start()
    env=os.environ.copy();env.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0');env.pop('NODE_OPTIONS',None);env.pop('NODE_PATH',None)
    def cmd(args,cwd=b5,timeout=30):
        z=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True,timeout=timeout)
        need(z.returncode==0,'Command failed: '+Path(str(args[0])).name+' '+str(args[1])[:45]+' exit='+str(z.returncode));return z.stdout
    def paths(raw):return {x.decode('utf-8') for x in raw.split(b'\0') if x}
    def changes():return paths(cmd(['git','diff','--name-only','-z']))|paths(cmd(['git','ls-files','--others','--exclude-standard','-z']))
    try:
        progress(5,'Checking runner and mock');r['SELF_TEST']=selftest();harness=run/'identity_regression.cjs';harness.write_text(JS,encoding='utf-8');node=shutil.which('node');need(node,'Node missing');cmd([node,'--check',harness],cwd=run);r['MOCK_SELF_TEST']=json.loads(cmd([node,harness,'--self-test'],cwd=run))
        progress(15,'Checking baseline and B5.2A evidence');raw=(root/'Testing/Runs'/GATE/'B5_BASELINE_GATE.json').read_bytes();need(sha(raw)==GATE_HASH,'Baseline record mismatch');g=json.loads(raw);need(g['source_commit']==BASE and g['branch']==BRANCH and Path(g['worktree']).resolve()==b5.resolve() and g['release_gate']=='V1_NO_GO','Wrong baseline identity');d=json.loads((root/'Testing/Runs'/DIAG/'RESULTS.json').read_bytes());need(d['B5_2A_GATE']=='PASS' and d['MOCK_RESULT']['observations']['storage_bearer_mismatch']=='ACCEPTED_LOCAL_ID_B_BEARER_A' and all(d['MOCK_RESULT']['checks'].values()) and d['BUSINESS_SOURCE_MODIFIED']=='NO','Diagnosis evidence differs');need(cmd(['git','rev-parse','HEAD']).decode().strip()==BASE and cmd(['git','branch','--show-current']).decode().strip()==BRANCH,'Wrong B5 worktree');need(not cmd(['git','diff','--cached','--name-only','-z']),'Unexpected staged changes');need(changes()==DOCS,'Unexpected pre-patch paths');need(all(sha((b5/p).read_bytes())==h for p,h in g['document_sha256'].items()),'Document bytes changed')
        progress(30,'Preparing six-file candidate in isolated evidence directory');scope=sorted(set(TARGETS+[FRONT+x+'.ts' for x in MODULES]));before={};patched={};source=run/'frontend_services';source.mkdir();proposal=run/'proposal';proposal.mkdir();backups=run/'originals';backups.mkdir()
        for i,p in enumerate(scope,1):
            blob=cmd(['git','show',BASE+':'+p]);actual=(b5/p).read_bytes();need(norm(blob)==norm(actual),'Source content changed: '+p);need(p not in d['SOURCE_SCOPE'] or sha(actual)==d['SOURCE_SCOPE'][p]['sha256'],'Source bytes changed since diagnosis: '+p);before[p]=actual
            text=norm(actual).decode();new=patch(p,text) if p in TARGETS else text
            if p in TARGETS:
                need(new!=text,'No patch change: '+p);need(b'\r\n' not in actual or b'\n' not in actual.replace(b'\r\n',b''),'Mixed EOL; review: '+p);newbytes=new.encode().replace(b'\n',b'\r\n') if b'\r\n' in actual else new.encode();patched[p]=newbytes
                for folder,data in [(proposal,newbytes),(backups,actual)]:
                    out=folder/p;out.parent.mkdir(parents=True,exist_ok=True);out.write_bytes(data)
                if p.endswith('.py'):compile(new,p,'exec')
            if p.startswith(FRONT):(source/Path(p).name).write_text(new,encoding='utf-8')
            if i%4==0 or i==len(scope):progress(30+int(20*i/len(scope)),f'Candidate source files {i}/{len(scope)}')
        progress(55,'Executing actual patched backend worker functions against fake credential lookup');r['BACKEND_ISOLATED_CHECKS']=backend_checks({p:norm(patched[p]).decode() for p in TARGETS if p.endswith('.py')})
        progress(70,'Running patched frontend modules with synthetic transport');ts=root/'Testing/Runs/B4_UNIFIED_U5C_R1_20261127_112603_133d302e/frontend/node_modules/typescript';need(json.loads((ts/'package.json').read_text(encoding='utf-8'))['version']=='5.9.3','Wrong TS reference version');r['FRONTEND_MOCK']=json.loads(cmd([node,harness,source,ts],cwd=run,timeout=45));need(all(r['FRONTEND_MOCK']['checks'].values()),'Frontend checks failed: '+','.join(k for k,v in r['FRONTEND_MOCK']['checks'].items() if not v));need(r['FRONTEND_MOCK']['observations']['storage_bearer_mismatch']=='REJECTED_BEFORE_BUSINESS_WRITE','Mismatch regression failed')
        # Transpile the actual profile and API client too, without importing a real Taro runtime.
        checker=run/'transpile_check.cjs';checker.write_text("const fs=require('fs'),ts=require(process.argv[2]);for(const p of process.argv.slice(3)){let r=ts.transpileModule(fs.readFileSync(p,'utf8'),{fileName:p,reportDiagnostics:true,compilerOptions:{jsx:ts.JsxEmit.React,module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2020}});if((r.diagnostics||[]).some(d=>d.category===ts.DiagnosticCategory.Error))process.exit(1);}console.log('PASS');",encoding='utf-8');need(cmd([node,checker,ts,proposal/PROFILE,proposal/CLIENT],cwd=run).decode().strip()=='PASS','TS transpile check failed');r['PROFILE_TRANSPILE']='PASS'
        progress(85,'Checking exact candidate and original bytes before local apply');need(all((b5/p).read_bytes()==v for p,v in before.items()),'Source changed during tests');need(changes()==DOCS and not cmd(['git','diff','--cached','--name-only','-z']),'Worktree changed during tests');r['PATCH_SHA256']={p:{'before':sha(before[p]),'after':sha(v)} for p,v in patched.items()};(run/'PATCH_MANIFEST.json').write_text(json.dumps(r['PATCH_SHA256'],indent=2),encoding='utf-8')
        # Only six explicitly listed files in B5; originals and proposal already preserved.
        # No automatic rollback; if interrupted the per-file journal permits review.
        for p,v in patched.items():
            dest=b5/p;need(dest.read_bytes()==before[p],'Concurrent source edit: '+p);tmp=dest.with_name(dest.name+'.b5-'+uuid4().hex+'.tmp');
            with tmp.open('xb') as f:f.write(v)
            os.replace(tmp,dest);r['B5_SOURCE_WRITES'].append(p);(run/'APPLIED.json').write_text(json.dumps(r['B5_SOURCE_WRITES']),encoding='utf-8')
        progress(95,'Verifying six applied files and unchanged reference inputs');need(all((b5/p).read_bytes()==v for p,v in patched.items()),'Post-apply mismatch');need(all((b5/p).read_bytes()==v for p,v in before.items() if p not in patched),'Unexpected source edit');need(changes()==DOCS|set(TARGETS) and not cmd(['git','diff','--cached','--name-only','-z']),'Unexpected post-patch paths');r.update(STATUS='PASS',B5_2B_GATE='PASS',BUG001='OPEN_PENDING_REAL_STACK_AND_DEVICE_ACCEPTANCE',ORIGINAL_INCIDENT_ROOT_CAUSE='UNPROVEN',OBS001='OPEN',COMPATIBILITY='LEGACY_MISSING_HINT_ACCEPTED; B5_CLIENT_SENDS_HINT',NEXT='B5.2C unbound request review')
    except Exception as exc:r.update(ERROR_TYPE=type(exc).__name__,ERROR=str(exc) if isinstance(exc,RuntimeError) else 'Unexpected local error; inspect evidence; no automatic rollback')
    finally:
        stop.set();r.update(REAL_WECHAT_LOGIN='NO',DATABASE_ACCESSED='NO',CONTAINERS_MODIFIED='NO',GIT_STAGE_COMMIT_PUSH='NO',PRODUCTION_DEPLOYMENT='NO',RELEASE_GATE='V1_NO_GO',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=0 if r['STATUS']=='PASS' else 1);report='===== B5.2B FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in r.items())+'\n===== END FINAL REPORT =====';(run/'RESULTS.json').write_text(json.dumps(r,indent=2,ensure_ascii=True),encoding='utf-8');(run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8');progress(100,'Identity candidate finished');print(report)
    return r['EXIT_CODE']
if __name__=='__main__':
    if '--self-test' in sys.argv:
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'regression.cjs';p.write_text(JS,encoding='utf-8');subprocess.run(['node','--check',str(p)],check=True);subprocess.run(['node',str(p),'--self-test'],check=True);print(json.dumps(selftest()))
    else:raise SystemExit(main())
