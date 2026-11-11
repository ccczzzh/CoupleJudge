const fs=require('node:fs');const root='E:/Code/Unity Hub/Code/CoupleJudge_BTWN_68061/frontend/';
let s=fs.readFileSync(root+'tests/session-lifecycle.cjs','utf8');
s=s.replace('const cache=new Map();const calls=[];', 'const cache=new Map();const calls=[];const mocks={};const timers=new Map();let timerId=0;');
s=s.replace("const req=id=>id==='react'", "const req=id=>mocks[id] || (id.endsWith('.scss')?{}:undefined) || (id==='react'");
// Parenthesize the existing conditional chain after the mock lookup.
s=s.replace("load(path.resolve(path.dirname(file),id));", "load(path.resolve(path.dirname(file),id)));");
s=s.replace("?{default:taro}","?{...taro,default:taro}");
s=s.replace("{View:'div',Text:'span',Button:'button'}", "{View:'div',Text:'span',Button:({loading,...props})=>require(path.join(dependencies,'react')).createElement('button',props)}");
s=s.replace('{console,Date,Set,Promise,Error,Number}', '{console,Date,Set,Promise,Error,Number,setInterval:fn=>{timers.set(++timerId,fn);return timerId},clearInterval:id=>timers.delete(id)}');
s=s.replace('return {load,taro,store,calls}', 'return {load,taro,store,calls,mocks,timers}');
const test=`
 await test('invitation monitor stops on logout and ignores late private result',async()=>{
   const h=harness(),a=h.load('auth-session'),hooks={};let modalCount=0,polls=0;
   h.taro.useLaunch=fn=>{hooks.launch=fn};h.taro.useDidShow=fn=>{hooks.show=fn};h.taro.useDidHide=fn=>{hooks.hide=fn};
   h.taro.getEnv=()=> 'weapp';h.taro.ENV_TYPE={WEAPP:'weapp'};
   h.taro.showModal=async()=>{modalCount++;return {confirm:false}};
   const d=deferred();h.mocks['./services/decision-api']={getPendingDecisionInvitations:()=>{polls++;return d.promise}};
   a.saveAuthSession({access_token:'old',user_id:'u',expires_in:86400});
   h.load('../app').default({children:null});hooks.show();assert.equal(polls,1);assert.equal(h.timers.size,1);
   a.beginLocalLogout();assert.equal(h.timers.size,0);
   d.resolve({invitations:[{case_id:'private',title:'private title',created_by:'partner',invitation_status:'pending'}]});
   await Promise.resolve();await Promise.resolve();assert.equal(modalCount,0);
   hooks.hide();hooks.show();hooks.launch();assert.equal(h.timers.size,0);assert.equal(polls,1);
 });
`;
s=s.replace(" console.log('SESSION TEST GROUPS:',count);",test+" console.log('SESSION TEST GROUPS:',count);");
fs.writeFileSync(root+'tests/session-lifecycle.cjs',s);
