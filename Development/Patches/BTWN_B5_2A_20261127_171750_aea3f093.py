"""B5.2A: verified-source mock transport diagnosis; no real service requests."""
import hashlib,json,os,shutil,subprocess,sys,threading,time
from datetime import datetime
from pathlib import Path
from uuid import uuid4
BASE='2629a28217bb3ff14bc64809ac3908a7afe1f718'
BRANCH='release/b5-20261127_164000_aa16acc2'
NAME='CoupleJudge-B5-20261127_164000_aa16acc2'
GATE='B5_1C_20261127_164758_807f2704'
GATE_HASH='9e91e13b74eeb808a82aad0c9f291af94d3728527d5a9f94f76aa45b7140a246'
MODULES=['auth-session','relationship-privacy','api-client','wechat-login','couple-api','decision-api','page-privacy','foreground-privacy']
PATHS=['frontend/src/services/'+x+'.ts' for x in MODULES]+['frontend/src/pages/profile/index.tsx','frontend/src/pages/decisions/index.tsx','backend/app/api/decisions.py','backend/app/dependencies.py','backend/app/services/g01_couple_me_safe_send_candidate.py','backend/app/services/g01_business_write_safe_send_candidate.py','backend/app/services/g01_private_get_registry_candidate.py']
JS=r'''
'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const A='11111111-1111-4111-8111-111111111111',B='22222222-2222-4222-8222-222222222222',C='33333333-3333-4333-8333-333333333333';
const TA='A'.repeat(43),TB='B'.repeat(43),KEY='couplejudge_auth_session_v1';
const ME='/api/v1/couples/me',PENDING='/api/v1/couples/unlink/requests/pending',DEC='/api/v1/decisions';
function server(){
 const s={calls:[],rows:[],mode:'active',hold:null};
 s.request=async o=>{
  const u=new URL(o.url);assert.equal(u.origin,'https://fixture.invalid');
  const actor=({'Bearer '+TA:A,'Bearer '+TB:B})[o.header.Authorization];
  s.calls.push({method:o.method,path:u.pathname,actor:actor===A?'A':actor===B?'B':'invalid'});
  const reply=(statusCode,data=null,header={})=>({statusCode,data,header});
  if(!actor||s.mode==='unauthorized')return reply(401);
  const h={'x-cj-couple-id':C,'x-cj-relationship-version':'1','x-cj-relationship-status':s.mode==='paused'?'paused':'active'};
  if(u.pathname===ME){if(s.mode!=='active')return reply(404);return reply(200,{couple_id:C,partner_a_id:A,partner_b_id:B,status:'active'},h);}
  if(u.pathname===PENDING){return s.mode==='paused'?reply(200,null,h):reply(404);}
  if(s.mode!=='active')return reply(404);
  if(u.pathname===DEC&&o.method==='POST'){
   assert.deepEqual(Object.keys(o.data).sort(),['couple_id','title']);assert.equal(o.data.couple_id,C);
   const row={case_id:`44444444-4444-4444-8444-${String(s.rows.length+1).padStart(12,'0')}`,created_by:actor,couple_id:C,title:o.data.title,invitation_status:'pending',status:'created'};s.rows.push(row);return reply(200,row,h);
  }
  if(u.pathname===DEC&&o.method==='GET'){
   const result=reply(200,{decisions:s.rows.map(r=>({case_id:r.case_id,created_by_me:r.created_by===actor,invitation_status:'pending',status:'created'})),has_more:false,next_offset:null},h);
   if(s.hold){const held=s.hold;s.hold=null;held.arrived();await held.promise;}
   return result;
  }
  throw Error('Unexpected mock route');
 };return s;
}
function client(source,ts,s){
 const cache=new Map(),storage=new Map();let timers=0,interval=null;
 const taro={getStorageSync:k=>storage.get(k),setStorageSync:(k,v)=>storage.set(k,v),removeStorageSync:k=>storage.delete(k),request:s.request,login:async()=>{throw Error('Real login prohibited')},showToast:async()=>{}};
 const allowed=new Set(['auth-session','relationship-privacy','api-client','wechat-login','couple-api','decision-api','page-privacy','foreground-privacy']);
 function load(name){
  if(name==='api-config')return {API_BASE_URL:'https://fixture.invalid'};
  assert(allowed.has(name),'Unexpected import');if(cache.has(name))return cache.get(name).exports;
  const file=path.join(source,name+'.ts');const raw=fs.readFileSync(file,'utf8');
  const r=ts.transpileModule(raw,{reportDiagnostics:true,compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2020,esModuleInterop:true}});
  assert(!(r.diagnostics||[]).some(d=>d.category===ts.DiagnosticCategory.Error),'TS transpile error');
  const module={exports:{}};cache.set(name,module);
  const sandbox={module,exports:module.exports,require:n=>n==='@tarojs/taro'?taro:n.startsWith('./')?load(n.slice(2)):(()=>{throw Error('Unexpected dependency')})(),setInterval:(f,ms)=>{interval={f,ms};return ++timers},clearInterval:()=>{interval=null}};
  vm.runInNewContext(r.outputText,sandbox,{filename:name+'.js',timeout:2000});return module.exports;
 }
 function login(id,token){load('auth-session').saveAuthSession({user_id:id,access_token:token,expires_in:3600});}
 return {load,login,storage,interval:()=>interval};
}
async function expectReject(fn){try{await fn();return false}catch{return true}}
async function suite(source,ts){
 const s=server(),a=client(source,ts,s),b=client(source,ts,s);a.login(A,TA);b.login(B,TB);
 const refresh=c=>c.load('api-client').refreshRelationship();const list=c=>c.load('decision-api').getMyDecisions();
 const create=(c,title)=>c.load('decision-api').createDecisionInvite(title,new (c.load('page-privacy').PagePrivacyLease)());
 await refresh(a);await refresh(b);await create(a,'fixture-A');await create(b,'fixture-B');
 const ra=await list(a),rb=await list(b);
 const checks={A_CREATOR:s.rows[0]?.created_by===A,B_CREATOR:s.rows[1]?.created_by===B,A_FLAGS:ra.decisions.length===2&&ra.decisions[0].created_by_me===true&&ra.decisions[1].created_by_me===false,B_FLAGS:rb.decisions.length===2&&rb.decisions[0].created_by_me===false&&rb.decisions[1].created_by_me===true};
 // Account metadata deliberately inconsistent; the mock's actor is based ONLY on bearer.
 const m=client(source,ts,s);m.login(B,TA);await refresh(m);let mismatch='REJECTED';
 try{await create(m,'fixture-mismatch');const row=s.rows.find(r=>r.title==='fixture-mismatch');if(row)mismatch=row.created_by===A&&m.load('auth-session').getAuthSession().userId===B?'ACCEPTED_LOCAL_ID_B_BEARER_A':'UNEXPECTED_ACTOR';}catch{}
 // Same bearer in both independent clients produces the same server-relative role flags.
 const clone=client(source,ts,s);clone.login(A,TA);const ca=await list(clone),aa=await list(a);
 checks.SAME_BEARER_SAME_FLAGS=JSON.stringify(ca.decisions.map(x=>x.created_by_me))===JSON.stringify(aa.decisions.map(x=>x.created_by_me));
 let release,arrived;const gate=new Promise(r=>arrived=r);s.hold={arrived,promise:new Promise(r=>release=r)};
 const late=list(a);const lateResult=expectReject(()=>late);await gate;a.login(B,TB);release();checks.LATE_OLD_ACCOUNT_REJECTED=await lateResult;
 const u=client(source,ts,s);u.login(A,TA);s.mode='unbound';let start=s.calls.length;await refresh(u);await refresh(u);const seq=s.calls.slice(start);start=s.calls.length;await Promise.all([refresh(u),refresh(u),refresh(u)]);const parallel=s.calls.slice(start);
 checks.UNBOUND_PRIVATE_LIST_BLOCKED=await expectReject(()=>list(u));
 checks.UNBOUND_NO_DECISION_GET=s.calls.slice(start).every(c=>c.path!==DEC);
 s.mode='paused';await refresh(u);checks.PAUSED_RECOGNIZED=u.load('relationship-privacy').relationshipPrivacy.ticket().relation?.status==='paused';checks.PAUSED_PRIVATE_LIST_BLOCKED=await expectReject(()=>list(u));
 s.mode='unauthorized';checks.UNAUTHORIZED_REJECTED=await expectReject(()=>refresh(u));checks.UNAUTHORIZED_SESSION_CLEARED=u.load('auth-session').getAuthSession()===null;
 return {checks,observations:{storage_bearer_mismatch:mismatch,sequential_unbound_requests:seq.map(c=>c.path===ME?'ME':c.path===PENDING?'PENDING':'OTHER'),parallel_unbound_requests:parallel.map(c=>c.path===ME?'ME':c.path===PENDING?'PENDING':'OTHER')},scope:'ACTUAL_FRONTEND_MODULES_MOCK_TRANSPORT_AND_MOCK_SERVER_NOT_REAL_WECHAT_OR_DB'};
}
async function self(){const s=server();const h={Authorization:'Bearer '+TA};const me=await s.request({url:'https://fixture.invalid'+ME,header:h,method:'GET'});const bad=await s.request({url:'https://fixture.invalid'+ME,header:{},method:'GET'});s.mode='unbound';const u=await s.request({url:'https://fixture.invalid'+ME,header:h,method:'GET'});assert.equal(me.data.partner_a_id,A);assert.equal(bad.statusCode,401);assert.equal(u.statusCode,404);assert(await expectReject(()=>s.request({url:'https://outside.invalid'+ME,header:h,method:'GET'})));return {MOCK_ACTOR:true,MOCK_UNAUTHORIZED:true,MOCK_UNBOUND:true,EXTERNAL_ORIGIN_REJECTED:true};}
(async()=>{if(process.argv[2]==='--self-test')console.log(JSON.stringify(await self()));else{const ts=require(process.argv[3]);assert.equal(ts.version,'5.9.3');console.log(JSON.stringify(await suite(process.argv[2],ts)));}})().catch(e=>{console.error('HARNESS_ERROR '+e.name);process.exitCode=1});
'''.replace("({'Bearer '+TA:A,'Bearer '+TB:B})", "({['Bearer '+TA]:A,['Bearer '+TB]:B})")
def sha(b):return hashlib.sha256(b).hexdigest()
def need(v,m):
 if not v:raise RuntimeError(m)
def compare(a,b):
 if a==b:return 'EXACT'
 try:
  a.decode('utf-8');b.decode('utf-8')
 except UnicodeError:return 'DIFFERENT'
 return 'EOL_ONLY' if b'\0' not in a+b and a.replace(b'\r\n',b'\n')==b.replace(b'\r\n',b'\n') else 'DIFFERENT'
def selftest():
 r={'EXACT':compare(b'a\n',b'a\n')=='EXACT','EOL':compare(b'a\n',b'a\r\n')=='EOL_ONLY','EDIT':compare(b'a',b'b')=='DIFFERENT','BINARY':compare(b'\0\n',b'\0\r\n')=='DIFFERENT'};need(all(r.values()),'Comparator self-test failed');return r
def main():
 root=Path.cwd().resolve();b5=root.parent/NAME;run=root/'Testing/Runs'/('B5_2A_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid4().hex[:8]);run.mkdir(parents=True,exist_ok=False);start=time.monotonic();stop=threading.Event();lock=threading.Lock();stage=[0,'Starting'];r={'STATUS':'REVIEW_REQUIRED'}
 def progress(p,msg):
  with lock:
   stage[:]=[p,msg];n=int(p*30/100);print(f"[{'#'*n}{'-'*(30-n)}] {p}% | {msg} | {time.monotonic()-start:.1f}s",flush=True)
 def pulse():
  while not stop.wait(5):progress(*stage)
 threading.Thread(target=pulse,daemon=True).start()
 env=os.environ.copy();env.update(GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0');env.pop('NODE_OPTIONS',None);env.pop('NODE_PATH',None)
 def cmd(args,cwd=b5,timeout=30):
  p=subprocess.run(list(map(str,args)),cwd=cwd,env=env,capture_output=True,timeout=timeout);need(p.returncode==0,'Command failed: '+Path(str(args[0])).name+' '+str(args[1])[:50]+' exit='+str(p.returncode));return p.stdout
 try:
  progress(5,'Checking runner and mock transport');r['SELF_TEST']=selftest();harness=run/'identity_probe.cjs';harness.write_text(JS,encoding='utf-8');node=shutil.which('node');need(node,'Node missing');cmd([node,'--check',harness],cwd=run);r['MOCK_SELF_TEST']=json.loads(cmd([node,harness,'--self-test'],cwd=run))
  progress(20,'Checking approved baseline evidence');raw=(root/'Testing/Runs'/GATE/'B5_BASELINE_GATE.json').read_bytes();need(sha(raw)==GATE_HASH,'Baseline evidence hash differs');g=json.loads(raw);need(g['source_commit']==BASE and g['branch']==BRANCH and g['release_gate']=='V1_NO_GO' and Path(g['worktree']).resolve()==b5.resolve(),'Wrong baseline');need(cmd(['git','rev-parse','HEAD']).decode().strip()==BASE and cmd(['git','branch','--show-current']).decode().strip()==BRANCH,'Wrong worktree identity')
  progress(35,'Verifying exact diagnosis source scope');manifest={};source=run/'source';source.mkdir()
  for i,p in enumerate(PATHS,1):
   blob=cmd(['git','show',BASE+':'+p]);actual=(b5/p).read_bytes();kind=compare(blob,actual);manifest[p]={'comparison':kind,'sha256':sha(actual)};need(kind!='DIFFERENT','Source differs: '+p)
   if p.startswith('frontend/src/services/'):(source/Path(p).name).write_bytes(blob)
   if i%5==0:progress(35+int(20*i/len(PATHS)),f'Source files {i}/{len(PATHS)}')
  r['SOURCE_SCOPE']=manifest
  progress(60,'Running actual frontend services against synthetic mock transport');ts=root/'Testing/Runs/B4_UNIFIED_U5C_R1_20261127_112603_133d302e/frontend/node_modules/typescript';need(json.loads((ts/'package.json').read_text(encoding='utf-8'))['version']=='5.9.3','Wrong reference TS version');result=json.loads(cmd([node,harness,source,ts],cwd=run,timeout=40));r['MOCK_RESULT']=result;need(all(result['checks'].values()),'Mock contract checks failed: '+','.join(k for k,v in result['checks'].items() if not v))
  progress(90,'Verifying source scope unchanged');need(all(sha((b5/p).read_bytes())==v['sha256'] for p,v in manifest.items()),'Source changed during diagnosis');r.update(STATUS='PASS',B5_2A_GATE='PASS',ORIGINAL_INCIDENT_ROOT_CAUSE='UNPROVEN',BUG001='OPEN',OBS001='OPEN',NEXT='B5.2B targeted review')
 except Exception as e:r.update(ERROR_TYPE=type(e).__name__,ERROR=str(e) if isinstance(e,RuntimeError) else 'Unexpected error; inspect local evidence')
 finally:
  stop.set();r.update(BUSINESS_SOURCE_MODIFIED='NO',REAL_NETWORK_REQUESTS_BY_HARNESS='NO',REAL_WECHAT_LOGIN='NO',DATABASE_ACCESSED='NO',CONTAINERS_MODIFIED='NO',GIT_STAGE_COMMIT_PUSH='NO',RELEASE_GATE='V1_NO_GO',ELAPSED_SECONDS=round(time.monotonic()-start,2),EVIDENCE_PATH=str(run),EXIT_CODE=0 if r['STATUS']=='PASS' else 1)
  report='===== B5.2A FINAL REPORT =====\n'+'\n'.join(k+': '+json.dumps(v,ensure_ascii=True) for k,v in r.items())+'\n===== END FINAL REPORT =====';(run/'RESULTS.json').write_text(json.dumps(r,indent=2,ensure_ascii=True),encoding='utf-8');(run/'FINAL_REPORT.txt').write_text(report,encoding='utf-8');progress(100,'Diagnosis finished');print(report)
 return r['EXIT_CODE']
if __name__=='__main__':
 if '--self-test' in sys.argv:
  import tempfile
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'probe.cjs';p.write_text(JS,encoding='utf-8');subprocess.run(['node','--check',str(p)],check=True);subprocess.run(['node',str(p),'--self-test'],check=True);print(json.dumps(selftest()))
 else:raise SystemExit(main())
