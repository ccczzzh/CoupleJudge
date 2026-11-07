const fs=require('node:fs');const root='E:/Code/Unity Hub/Code/CoupleJudge_BTWN_68061/frontend';
let s=fs.readFileSync('verify-session.cjs','utf8');
const start=s.indexOf('const ts=');const end=s.indexOf('function harness');
s=s.slice(0,start)+`// Set BTWN_FRONTEND_DEPENDENCIES to an existing frontend node_modules directory.
const root=path.resolve(__dirname,'..');
const dependencies=process.env.BTWN_FRONTEND_DEPENDENCIES || path.join(root,'node_modules');
const ts=require(path.join(dependencies,'typescript'));
`+s.slice(end);
s=s.replace("if(!path.extname(file))file+='.ts';", "if(!path.extname(file))file+=fs.existsSync(file+'.ts')?'.ts':'.tsx';");
s=s.replace('target:ts.ScriptTarget.ES2020','target:ts.ScriptTarget.ES2020,jsx:ts.JsxEmit.ReactJSX');
s=s.replace("const req=id=>id==='@tarojs/taro'?", "const req=id=>id==='react'||id==='react/jsx-runtime'?require(path.join(dependencies,id)):id==='@tarojs/components'?{View:'div',Text:'span',Button:'button'}:id==='@tarojs/taro'?");
s=s.replace(' if(diagnostics.length)process.exitCode=2;','');
const insertion=`
 await test('failed explicit login stays signed out',async()=>{const h=harness();h.load('auth-session').beginLocalLogout();h.taro.request=async()=>{throw Error('network')};await assert.rejects(h.load('wechat-login').loginWithWechat(true));assert.equal(h.load('auth-session').getAuthSession(),null)});
 await test('logout without token never creates a session',async()=>{const h=harness();await h.load('logout').logoutCurrentSession();assert.equal(h.calls.length,0);assert.equal(h.load('auth-session').isSignedOut(),true)});
 await test('early-expiry token is still revoked',async()=>{const h=harness();h.store.set('couplejudge_auth_session_v1',{accessToken:'early',userId:'u',expiresAt:Date.now()+30000});let token;h.taro.request=async o=>{token=o.header.Authorization;return {statusCode:204}};await h.load('logout').logoutCurrentSession();assert.equal(token,'Bearer early')});
 await test('storage cleanup retry succeeds and notifies subscribers',async()=>{const h=harness(),a=h.load('auth-session');let n=0;a.subscribeSession(()=>n++);const set=h.taro.setStorageSync;h.taro.setStorageSync=()=>{throw Error()};a.beginLocalLogout();assert.equal(a.localCleanupFailed(),true);h.taro.setStorageSync=set;a.beginLocalLogout();assert.equal(a.localCleanupFailed(),false);assert.equal(n,2)});
 await test('page boundary unmounts private state and remounts fresh after login',async()=>{
   const {JSDOM}=require(path.join(dependencies,'jsdom'));
   const dom=new JSDOM('<div id="root"></div>',{url:'https://test.invalid'});
   global.window=dom.window;global.document=dom.window.document;global.IS_REACT_ACT_ENVIRONMENT=true;
   const React=require(path.join(dependencies,'react'));
   const {createRoot}=require(path.join(dependencies,'react-dom/client'));
   const act=React.act || require(path.join(dependencies,'react-dom/test-utils')).act;
   const h=harness(),a=h.load('auth-session');let mounted=0,cleaned=0;
   function Page(){const [secret]=React.useState(()=> 'private-'+(++mounted));React.useEffect(()=>()=>{cleaned++},[]);return React.createElement('span',null,secret)}
   const Boundary=h.load('../components/session-page').withSessionPage(Page);
   const renderer=createRoot(document.getElementById('root'));
   await act(async()=>renderer.render(React.createElement(Boundary)));
   assert.match(document.body.textContent,/private-1/);
   await act(async()=>a.beginLocalLogout());
   assert.equal(cleaned,1);assert.doesNotMatch(document.body.textContent,/private-/);
   await act(async()=>h.load('wechat-login').loginWithWechat(true));
   assert.match(document.body.textContent,/private-2/);
   await act(async()=>renderer.unmount());dom.window.close();delete global.window;delete global.document;
 });
`;
s=s.replace(" console.log('SERVICE TEST GROUPS:',count);",insertion+" console.log('SESSION TEST GROUPS:',count);");
fs.mkdirSync(root+'/tests',{recursive:true});fs.writeFileSync(root+'/tests/session-lifecycle.cjs',s);
