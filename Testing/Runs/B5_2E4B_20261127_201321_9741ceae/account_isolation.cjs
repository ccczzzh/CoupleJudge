
'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const A='11111111-1111-4111-8111-111111111111',B='22222222-2222-4222-8222-222222222222',C='33333333-3333-4333-8333-333333333333';
const TA='A'.repeat(43),TA2='D'.repeat(43),TB='B'.repeat(43),KEY='couplejudge_auth_session_v1';
const ME='/api/v1/couples/me',PENDING='/api/v1/couples/unlink/requests/pending',DEC='/api/v1/decisions';
function server(){
 const s={calls:[],rows:[],mode:'active',hold:null};
 s.request=async o=>{
  const u=new URL(o.url);assert.equal(u.origin,'https://fixture.invalid');
  const actor=({['Bearer '+TA]:A,['Bearer '+TA2]:A,['Bearer '+TB]:B})[o.header.Authorization];
  const expected=o.header['X-CJ-Expected-User-Id'];
  s.calls.push({method:o.method,path:u.pathname,actor:actor===A?'A':actor===B?'B':'invalid',expected:expected===A?'A':expected===B?'B':'absent_or_invalid'});
  const reply=(statusCode,data=null,header={})=>({statusCode,data,header});
  if(!actor||s.mode==='unauthorized'||(expected!==undefined&&expected!==actor))return reply(401);
  const h={'x-cj-couple-id':C,'x-cj-relationship-version':'1','x-cj-relationship-status':s.mode==='paused'?'paused':'active'};
  if(u.pathname===ME){
   if(s.mode==='unbound'&&o.header['X-CJ-Relationship-Probe']==='1')return reply(204,null,{'x-cj-relationship-status':'unbound'});
   if(s.mode==='bad204')return reply(204,null,{});
   if(s.mode==='mixed204')return reply(204,null,{'x-cj-relationship-status':'unbound','x-cj-couple-id':C});
   if(s.mode!=='active')return reply(404);return reply(200,{couple_id:C,partner_a_id:A,partner_b_id:B,status:'active'},h);}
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
 const m=client(source,ts,s);m.login(B,TA);let n=s.rows.length;let k=s.calls.length;
 checks.MISMATCH_PROBE_REJECTED=await expectReject(()=>refresh(m));
 checks.MISMATCH_SESSION_CLEARED=m.load('auth-session').getAuthSession()===null;
 checks.MISMATCH_CREATE_REJECTED=await expectReject(()=>create(m,'fixture-mismatch'));
 checks.MISMATCH_NO_WRITE=s.rows.length===n&&s.calls.slice(k).every(c=>c.method==='GET');
 checks.MISMATCH_HEADER_SENT=s.calls[k]?.actor==='A'&&s.calls[k]?.expected==='B';
 const mismatch='REJECTED_BEFORE_BUSINESS_WRITE';
 // Same bearer in both independent clients produces the same server-relative role flags.
 const clone=client(source,ts,s);clone.login(A,TA);const ca=await list(clone),aa=await list(a);
 checks.SAME_BEARER_SAME_FLAGS=JSON.stringify(ca.decisions.map(x=>x.created_by_me))===JSON.stringify(aa.decisions.map(x=>x.created_by_me));
 let release,arrived;const gate=new Promise(r=>arrived=r);s.hold={arrived,promise:new Promise(r=>release=r)};
 const late=list(a);const lateResult=expectReject(()=>late);await gate;a.login(B,TB);release();checks.LATE_OLD_ACCOUNT_REJECTED=await lateResult;
 const u=client(source,ts,s);u.login(A,TA);s.mode='unbound';let start=s.calls.length;await refresh(u);await refresh(u);const seq=s.calls.slice(start);start=s.calls.length;await Promise.all([refresh(u),refresh(u),refresh(u)]);const parallel=s.calls.slice(start);
 checks.SEQUENTIAL_ONE_EACH=seq.length===2&&seq.every(c=>c.path===ME);
 checks.PARALLEL_ONE=parallel.length===1&&parallel[0].path===ME;
 checks.UNBOUND_PRIVATE_LIST_BLOCKED=await expectReject(()=>list(u));
 checks.UNBOUND_NO_DECISION_GET=s.calls.slice(start).every(c=>c.path!==DEC);
 s.mode='ambiguous';checks.AMBIGUOUS_404_REJECTED=await expectReject(()=>refresh(u));
 s.mode='bad204';checks.MISSING_HEADER_REJECTED=await expectReject(()=>refresh(u));
 s.mode='mixed204';checks.MIXED_HEADER_REJECTED=await expectReject(()=>refresh(u));
 s.mode='active';await refresh(u);checks.RECOVERY_ACTIVE=u.load('relationship-privacy').relationshipPrivacy.ticket().relation?.status==='active';
 const activeTicket=u.load('relationship-privacy').relationshipPrivacy.ticket();
 s.mode='unbound';await refresh(u);checks.OLD_RELATION_INVALIDATED=!u.load('relationship-privacy').relationshipPrivacy.current(activeTicket)&&u.load('relationship-privacy').relationshipPrivacy.ticket().relation===null;
 s.mode='active';await refresh(u);checks.REBIND_VISIBLE=u.load('relationship-privacy').relationshipPrivacy.ticket().relation?.status==='active';
 s.mode='paused';await refresh(u);checks.PAUSED_RECOGNIZED=u.load('relationship-privacy').relationshipPrivacy.ticket().relation?.status==='paused';checks.PAUSED_PRIVATE_LIST_BLOCKED=await expectReject(()=>list(u));
 s.mode='unauthorized';checks.UNAUTHORIZED_REJECTED=await expectReject(()=>refresh(u));checks.UNAUTHORIZED_SESSION_CLEARED=u.load('auth-session').getAuthSession()===null;
 checks.ALL_REQUESTS_EXPECTED_ACTOR=s.calls.every(c=>c.expected==='A'||c.expected==='B');
 return {checks,observations:{storage_bearer_mismatch:mismatch,sequential_unbound_requests:seq.map(c=>c.path===ME?'ME':c.path===PENDING?'PENDING':'OTHER'),parallel_unbound_requests:parallel.map(c=>c.path===ME?'ME':c.path===PENDING?'PENDING':'OTHER')},scope:'ACTUAL_FRONTEND_MODULES_MOCK_TRANSPORT_AND_MOCK_SERVER_NOT_REAL_WECHAT_OR_DB'};
}
async function self(){const s=server();const h={Authorization:'Bearer '+TA};const me=await s.request({url:'https://fixture.invalid'+ME,header:h,method:'GET'});const bad=await s.request({url:'https://fixture.invalid'+ME,header:{},method:'GET'});s.mode='unbound';const u=await s.request({url:'https://fixture.invalid'+ME,header:h,method:'GET'});assert.equal(me.data.partner_a_id,A);assert.equal(bad.statusCode,401);assert.equal(u.statusCode,404);const v=await s.request({url:'https://fixture.invalid'+ME,method:'GET',header:{...h,'X-CJ-Relationship-Probe':'1'}});assert.equal(v.statusCode,204);assert.equal(v.header['x-cj-relationship-status'],'unbound');assert(await expectReject(()=>s.request({url:'https://outside.invalid'+ME,header:h,method:'GET'})));s.mode='active';const mismatch=await s.request({url:'https://fixture.invalid'+ME,method:'GET',header:{...h,'X-CJ-Expected-User-Id':B}});assert.equal(mismatch.statusCode,401);return {MOCK_ACTOR:true,MOCK_UNAUTHORIZED:true,MOCK_UNBOUND:true,MOCK_NEW_UNBOUND:true,EXTERNAL_ORIGIN_REJECTED:true,MOCK_EXPECTED_ACTOR_MISMATCH:true};}

// Only synthetic transport; pause a single selected response after it has been constructed.
function controlled(){
 const s=server(),base=s.request;let pending=null;
 s.arm=(pathname,status)=>{assert.equal(pending,null);let arrived,release;const ready=new Promise(r=>arrived=r),wait=new Promise(r=>release=r);pending={pathname,status,arrived,wait};return {ready,release};};
 s.request=async o=>{const r=await base(o);if(pending&&new URL(o.url).pathname===pending.pathname){const h=pending;pending=null;h.arrived();await h.wait;return h.status===401?{statusCode:401,data:null,header:{}}:r;}return r;};return s;
}
async function accountSuite(source,ts){
 const checks={}; const refresh=c=>c.load('api-client').refreshRelationship(), list=c=>c.load('decision-api').getMyDecisions();
 const session=c=>c.load('auth-session').getAuthSession(), privacy=c=>c.load('relationship-privacy').relationshipPrivacy;
 async function setup(){const s=controlled(),c=client(source,ts,s);c.login(A,TA);await refresh(c);return {s,c};}
 for(const status of [200,401]){
  const {s,c}=await setup(), lease=new (c.load('page-privacy').PagePrivacyLease)();let ui=0;
  const h=s.arm(DEC,status), old=expectReject(()=>lease.run(()=>list(c)));await h.ready;
  c.login(B,TB);await refresh(c);const ticket=privacy(c).ticket();h.release();
  checks['LATE_'+status+'_REJECTED']=await old;checks['LATE_'+status+'_B_SESSION_PRESERVED']=session(c)?.userId===B&&session(c)?.accessToken===TB;
  checks['LATE_'+status+'_B_RELATION_PRESERVED']=privacy(c).current(ticket);lease.fire(()=>ui++);checks['LATE_'+status+'_OLD_UI_BLOCKED']=!lease.current()&&ui===0;
  const start=s.calls.length;await list(c);checks['LATE_'+status+'_NEW_REQUEST_B_ONLY']=s.calls.slice(start).length>0&&s.calls.slice(start).every(x=>x.actor==='B'&&x.expected==='B');
 }
 {const {s,c}=await setup();const h=s.arm(ME,200),old=expectReject(()=>refresh(c));await h.ready;c.login(B,TB);s.mode='unbound';await refresh(c);const ticket=privacy(c).ticket();h.release();checks.STALE_ME_REJECTED=await old;checks.NEW_UNBOUND_PRESERVED=privacy(c).current(ticket)&&ticket.relation===null;const start=s.calls.length;checks.NEW_UNBOUND_NO_PRIVATE_GET=await expectReject(()=>list(c))&&s.calls.slice(start).length>0&&s.calls.slice(start).every(x=>x.path===ME&&x.actor==='B'&&x.expected==='B');}
 {const {s,c}=await setup();const h=s.arm(DEC,200),old=expectReject(()=>list(c));await h.ready;c.load('auth-session').clearAuthSession();h.release();checks.LOGOUT_LATE_READ_REJECTED=await old;checks.LOGOUT_NOT_RESTORED=session(c)===null&&privacy(c).ticket().relation===null;checks.EXPLICIT_LOGOUT_NO_AUTOLOGIN=!c.load('auth-session').automaticLoginAllowed();}
 {const {s,c}=await setup();const h=s.arm(DEC,401),old=expectReject(()=>list(c));await h.ready;c.login(A,TA2);await refresh(c);h.release();checks.SAME_ACCOUNT_OLD_TOKEN_REJECTED=await old;checks.SAME_ACCOUNT_NEW_TOKEN_PRESERVED=session(c)?.userId===A&&session(c)?.accessToken===TA2;}
 {const {s,c}=await setup();s.mode='unauthorized';checks.CURRENT_401_REJECTED=await expectReject(()=>refresh(c));checks.CURRENT_401_CLEARS=session(c)===null;}
 return {checks,scope:'FROZEN_TYPESCRIPT_MODULES_SYNTHETIC_TRANSPORT_NOT_DEVICE_OR_REAL_WECHAT'};
}
async function fixtureSelf(){const s=controlled(),h=s.arm(ME,401);const p=s.request({url:'https://fixture.invalid'+ME,method:'GET',header:{Authorization:'Bearer '+TA,'X-CJ-Expected-User-Id':A}});await h.ready;h.release();assert.equal((await p).statusCode,401);return {CONTROLLED_DELAY_AND_401:true,...await self()};}
(async()=>{let r;if(process.argv[2]==='--self-test')r=await fixtureSelf();else{const ts=require(process.argv[3]);assert.equal(ts.version,'5.9.3');r=await accountSuite(process.argv[2],ts);}console.log(JSON.stringify(r));})().catch(e=>{console.error('HARNESS_ERROR '+e.name);process.exitCode=1});
