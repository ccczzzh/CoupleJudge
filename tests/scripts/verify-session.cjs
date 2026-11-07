const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const ts=require('E:/Code/Unity Hub/Code/CoupleJudge/frontend/node_modules/typescript');
const root='E:/Code/Unity Hub/Code/CoupleJudge_BTWN_68061/frontend';
const main='E:/Code/Unity Hub/Code/CoupleJudge/frontend';
const config=ts.readConfigFile(root+'/tsconfig.json',ts.sys.readFile);
const parsed=ts.parseJsonConfigFileContent(config.config,ts.sys,root);
const host=ts.createCompilerHost(parsed.options);
const exists=host.fileExists.bind(host), read=host.readFile.bind(host);
host.fileExists=p=>exists(p)||exists(p.replace(root+'/node_modules',main+'/node_modules'));
host.readFile=p=>read(p)??read(p.replace(root+'/node_modules',main+'/node_modules'));
host.directoryExists=p=>ts.sys.directoryExists(p)||ts.sys.directoryExists(p.replace(root+'/node_modules',main+'/node_modules'));
const program=ts.createProgram(parsed.fileNames,{...parsed.options,noEmit:true,typeRoots:[main+'/node_modules/@types']},host);
const diagnostics=ts.getPreEmitDiagnostics(program);
fs.writeFileSync('session-typecheck.txt',ts.formatDiagnosticsWithColorAndContext(diagnostics,{getCanonicalFileName:p=>p,getCurrentDirectory:()=>root,getNewLine:()=> '\n'}));
console.log('Type diagnostics:',diagnostics.length);
function harness(store=new Map()){
 const cache=new Map();const calls=[];
 const taro={getStorageSync:k=>store.get(k),setStorageSync:(k,v)=>store.set(k,v),removeStorageSync:k=>store.delete(k),login:async()=>({code:'fake'}),request:async o=>{calls.push(o);return {statusCode:200,data:{access_token:'test',user_id:'u',expires_in:86400}}}};
 function load(file){file=path.resolve(root+'/src/services',file);if(!path.extname(file))file+='.ts';if(cache.has(file))return cache.get(file).exports;
 const mod={exports:{}};cache.set(file,mod);
 const js=ts.transpileModule(fs.readFileSync(file,'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2020}}).outputText;
 const req=id=>id==='@tarojs/taro'?{default:taro}:id==='./api-config'?{API_BASE_URL:'https://test.invalid'}:load(path.resolve(path.dirname(file),id));
 vm.runInNewContext('(function(require,module,exports){'+js+'\n})',{console,Date,Set,Promise,Error,Number})(req,mod,mod.exports);return mod.exports;
 }return {load,taro,store,calls};
}
const deferred=()=>{let resolve;const promise=new Promise(r=>resolve=r);return {promise,resolve}};
let count=0;
async function test(name,fn){await fn();console.log('PASS',name);count++}
(async()=>{
 await test('logout 204/401/500/network: local blocked and old token only',async()=>{for(const status of [204,401,500,0]){const h=harness(),a=h.load('auth-session');a.saveAuthSession({access_token:'old',user_id:'u',expires_in:86400});h.taro.request=async o=>{assert.equal(o.header.Authorization,'Bearer old');assert.equal(a.isSignedOut(),true);if(!status)throw Error();return {statusCode:status}};const r=await h.load('logout').logoutCurrentSession();assert.equal(r.confirmed,status===204||status===401);assert.equal(a.getAuthSession(),null);assert.equal(harness(h.store).load('auth-session').isSignedOut(),true)}});
 await test('signed out blocks automatic login and requests',async()=>{const h=harness();h.load('auth-session').beginLocalLogout();await assert.rejects(h.load('wechat-login').loginWithWechat());await assert.rejects(h.load('api-client').authenticatedRequest('/x','GET'));assert.equal(h.calls.length,0)});
 await test('explicit login restores access and repeated clicks share promise',async()=>{const h=harness();const a=h.load('auth-session');a.beginLocalLogout();const l=h.load('wechat-login');const p=l.loginWithWechat(true);assert.equal(p,l.loginWithWechat(true));await p;assert.equal(a.getAuthSession().accessToken,'test');assert.equal(a.isSignedOut(),false)});
 await test('old login response cannot replace explicit new login',async()=>{const h=harness(),a=h.load('auth-session'),l=h.load('wechat-login');const d=deferred();h.taro.request=()=>d.promise;const old=l.loginWithWechat();const rejected=assert.rejects(old);await Promise.resolve();a.beginLocalLogout();h.taro.request=async()=>({statusCode:200,data:{access_token:'new',user_id:'u',expires_in:86400}});await l.loginWithWechat(true);d.resolve({statusCode:200,data:{access_token:'old',user_id:'u',expires_in:86400}});await rejected;assert.equal(a.getAuthSession().accessToken,'new')});
 await test('late GET success and 401 after logout never delivered or retried',async()=>{for(const status of [200,401]){const h=harness(),a=h.load('auth-session');a.saveAuthSession({access_token:'old',user_id:'u',expires_in:86400});const d=deferred();let n=0;h.taro.request=()=>{n++;return d.promise};const p=h.load('api-client').authenticatedRequest('/x','GET');const rejected=assert.rejects(p);a.beginLocalLogout();d.resolve({statusCode:status,data:{private:true}});await rejected;assert.equal(n,1)}});
 await test('late logout does not clear new login',async()=>{const h=harness(),a=h.load('auth-session');a.saveAuthSession({access_token:'old',user_id:'u',expires_in:86400});const d=deferred();h.taro.request=()=>d.promise;const p=h.load('logout').logoutCurrentSession();h.taro.request=async()=>({statusCode:200,data:{access_token:'new',user_id:'u',expires_in:86400}});await h.load('wechat-login').loginWithWechat(true);d.resolve({statusCode:204});await p;assert.equal(a.getAuthSession().accessToken,'new')});
 await test('natural 401: GET retries once, writes never replay',async()=>{for(const method of ['GET','POST','PATCH']){const h=harness(),a=h.load('auth-session');a.saveAuthSession({access_token:'old',user_id:'u',expires_in:86400});let n=0;h.taro.request=async o=>o.url.endsWith('/login')?{statusCode:200,data:{access_token:'new',user_id:'u',expires_in:86400}}:{statusCode:++n===1?401:200,data:'ok'};const p=h.load('api-client').authenticatedRequest('/x',method);if(method==='GET'){assert.equal(await p,'ok');assert.equal(n,2)}else{await assert.rejects(p);assert.equal(n,1)}}});
 await test('logout storage errors still block current process',async()=>{const h=harness(),a=h.load('auth-session');h.taro.setStorageSync=()=>{throw Error()};h.taro.removeStorageSync=()=>{throw Error()};const r=await h.load('logout').logoutCurrentSession();assert.equal(r.storageOK,false);assert.equal(a.isSignedOut(),true)});
 console.log('SERVICE TEST GROUPS:',count);
 if(diagnostics.length)process.exitCode=2;
})().catch(e=>{console.error(e);process.exitCode=1});
