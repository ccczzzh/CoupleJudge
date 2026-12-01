"""E5D.5 deterministic offline tests of pinned TypeScript service modules.
No actual Taro runtime, database, device requests or business source modifications.
"""
import hashlib,json,os,shutil,subprocess,sys,uuid,tempfile
from pathlib import Path
from datetime import datetime
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
FREEZE='B5_2E5D_ACCESS_EVIDENCE_FREEZE_20261127_222909_f8ce937c'
MAN='12e3c07bce738766d7fd4670fb02b9b280f9c1f014fca6c4e99424087a49af32'
FROZEN={'REPORTED_DEVICE_A.json':'404438373165e9d793093534cd5a64100a14b9aa4465a9ef78879d636dd1f4da','REPORTED_DEVICE_B.json':'bc8b781b3b95d47db0fedfa95333b96c58a405e5e681da44317e21197be97306','PRESERVATION_SUMMARY.json':'70f856470a97727d25075ce856ef913ec3ec252451a07fbd799261c2849f9a82'}
PINS={'api-client.ts':'701e3af5d04267b40df49e4a2c8b89f0e6791366cf11745219d31a5e8c3180f2','auth-session.ts':'eee34b859f851588a42b681146c80a4518bbb74ac92da6d44060486d90428d36'}
BLOBS={'relationship-privacy.ts':'ed9c234c620b2d45fe25652865bd95857cd00883','page-privacy.ts':'252ec3620944b6d6ea8f4863a07d3a1b04f33983'}
NAMES=['CURRENT_RESPONSE_ACCEPTED','LATE_OLD_RESPONSE_AFTER_REBIND','OLD_RECEIPT_ON_NEW_REQUEST','WRONG_VERSION_ON_NEW_REQUEST','LATE_RESPONSE_AFTER_INVALIDATE_AND_REBIND','LATE_401_AFTER_ACCOUNT_SWITCH','LATE_200_AFTER_ACCOUNT_SWITCH','CLOSED_PAGE_LEASE_REJECTS_LATE_RESULT','OLD_LEASE_REJECTS_AFTER_REBIND','SUPERSEDED_PROBE_CANNOT_RESTORE_OLD','LATE_TERMINAL_RECEIPT_CANNOT_CLEAR_NEW','FRESH_PAGE_LEASE_ACCEPTS_CURRENT','OLD_SESSION_TICKET_REJECTS_SAME_USER_NEW_TOKEN','WRONG_STATUS_RECEIPT_REJECTED']
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def verify_freeze(runs):
    d=runs/FREEZE;raw=(d/'MANIFEST.json').read_bytes();need(sha(raw)==MAN,'FREEZE_MANIFEST_HASH')
    m=json.loads(raw);need(all(m.get(k)==v for k,v in {'STATUS':'PASS','SCOPE':'E5D_4_GET_ACCESS_AND_PRESERVATION_ONLY','AUTHENTICATED_TOTAL':'42/42 RECORDED_PASS','FINAL_PRESERVATION':'27/27 RECORDED_PASS','FROZEN_FILE_SHA256':FROZEN,'DB_WRITES':'NO','NETWORK_REQUESTS':0,'E5D_5':'NOT_STARTED','FORMAL_E5D_GATE_CREATED':'NO','RELEASE_GATE':'V1_NO_GO'}.items()),'FREEZE_SCOPE')
    for f,h in FROZEN.items():need(sha((d/f).read_bytes())==h,'FROZEN_FILE_HASH')
    return 4

def verify_sources(folder):
    raw={n:(folder/n).read_bytes() for n in [*PINS,*BLOBS]}
    need(all(sha(raw[n])==h for n,h in PINS.items()),'API_OR_AUTH_SHA_MISMATCH')
    modes={}
    for n,h in BLOBS.items():
        b=raw[n]
        if blob(b)==h:modes[n]='GIT_BLOB_EXACT'
        elif blob(b.replace(b'\r\n',b'\n'))==h:modes[n]='GIT_BLOB_LF_NORMALIZED'
        else:raise RuntimeError('PRIVACY_SOURCE_BLOB_MISMATCH')
    return raw,modes

def find_sources(root):
    candidates=[];scanned=0;pair_hits=0
    for path,dirs,files in os.walk(root,followlinks=False):
        here=Path(path);scanned+=1;need(scanned<=40000,'DISCOVERY_LIMIT')
        dirs[:]=[n for n in dirs if n.lower() not in {'.git','node_modules','dist','__pycache__','.venv','venv','.cache','logs','backups'} and not (here/n).is_symlink() and not getattr(here/n,'is_junction',lambda:False)()]
        if here.name!='services' or here.parent.name!='src' or here.parent.parent.name!='frontend' or 'api-client.ts' not in files:continue
        if here.resolve()==(root/'frontend/src/services').resolve():continue
        if not all((here/n).is_file() for n in [*PINS,*BLOBS]):continue
        if not all(sha((here/n).read_bytes())==h for n,h in PINS.items()):continue
        pair_hits+=1
        try:raw,modes=verify_sources(here)
        except RuntimeError:continue
        candidates.append((here,raw,modes))
    need(bool(candidates),'NO_PINNED_FROZEN_SOURCE_CANDIDATE' if not pair_hits else 'PRIVACY_SOURCE_BLOB_MISMATCH')
    groups={tuple(sha(c[1][n]) for n in [*PINS,*BLOBS]) for c in candidates};need(len(groups)==1,'MULTIPLE_DIFFERENT_SOURCE_GROUPS')
    candidates.sort(key=lambda c:str(c[0]));return candidates[0],len(candidates)

JS=r'''
'use strict';
const fs=require('fs'),vm=require('vm');
const ts=require(process.argv[2]);
const sources=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const OLD='11111111-1111-4111-8111-111111111111', NEW='22222222-2222-4222-8222-222222222222';
const A='aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', B='bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb';
const ME='/api/v1/couples/me', LIST='/api/v1/decisions';
const relation=(coupleId,version=0,status='active')=>({coupleId,version,status});
const headers=r=>({'Cache-Control':'no-store','X-CJ-Couple-Id':r.coupleId,'X-CJ-Relationship-Version':String(r.version),'X-CJ-Relationship-Status':r.status});
const body=r=>({couple_id:r.coupleId,partner_a_id:A,partner_b_id:B,status:r.status});
const reply=(r,data)=>({statusCode:200,header:headers(r),data});
const ensure=(ok,code)=>{if(!ok)throw Error(code)};
const defer=()=>{let resolve;const promise=new Promise(r=>resolve=r);return {promise,resolve}};
const settled=p=>Promise.resolve(p).then(value=>({ok:true,value}),()=>({ok:false}));
const results={};
function harness(){
 let server=relation(OLD),handler=null,calls=0,storage={};
 const taro={getStorageSync:k=>storage[k],setStorageSync:(k,v)=>{storage[k]=v},removeStorageSync:k=>{delete storage[k]},request:async o=>{
   calls++;ensure(o.method==='GET','UNEXPECTED_METHOD');ensure(o.url.startsWith('https://mock.invalid/'),'UNEXPECTED_ORIGIN');
   const p=o.url.slice('https://mock.invalid'.length);if(p===ME)return reply(server,body(server));
   ensure(p===LIST,'UNEXPECTED_PATH');return handler?await handler():reply(server,{decisions:[],has_more:false,next_offset:null});
 }};
 const cache={};const ctx=vm.createContext({});
 const load=n=>{
  if(n==='@tarojs/taro')return taro;
  if(n==='./api-config')return {API_BASE_URL:'https://mock.invalid'};
  if(n==='./wechat-login')return {loginWithWechat:async()=>{throw Error('MOCK_LOGIN_FORBIDDEN')}};
  const file=n.replace(/^\.\//,'')+'.ts';ensure(Object.hasOwn(sources,file),'UNEXPECTED_IMPORT');
  if(cache[file])return cache[file].exports;
  const m={exports:{}};cache[file]=m;
  const output=ts.transpileModule(sources[file],{fileName:file,compilerOptions:{module:ts.ModuleKind.CommonJS,target:ts.ScriptTarget.ES2020,esModuleInterop:true},reportDiagnostics:true});
  ensure(!output.diagnostics.some(d=>d.category===ts.DiagnosticCategory.Error),'TS_TRANSPILE_ERROR');
  vm.runInContext('(function(require,module,exports){'+output.outputText+'\n})',ctx,{timeout:2000})(load,m,m.exports);return m.exports;
 };
 const auth=load('./auth-session'),privacy=load('./relationship-privacy').relationshipPrivacy,api=load('./api-client'),Lease=load('./page-privacy').PagePrivacyLease;
 const login=(u=A,t='a')=>auth.saveAuthSession({user_id:u,access_token:t.repeat(43),expires_in:3600});
 login();
 const refresh=()=>api.refreshRelationship();
 const get=()=>api.authenticatedRequest(LIST,'GET');
 const change=async(r=relation(NEW))=>{server=r;await refresh();ensure(privacy.ticket().relation.coupleId===r.coupleId,'NEW_RELATION_NOT_OBSERVED')};
 const pending=async()=>{const start=defer(),response=defer();handler=()=>{start.resolve();return response.promise};const result=settled(get());await start.promise;return {result,resolve:response.resolve}};
 return {auth,privacy,api,Lease,login,refresh,get,change,pending,setHandler:h=>handler=h,getCalls:()=>calls};
}
const old=relation(OLD),fresh=relation(NEW),privateBody={decisions:[{title:'SYNTHETIC_OLD_DATA'}],has_more:false,next_offset:null};
async function run(name,fn){try{const h=harness();await fn(h);results[name]=true}catch(e){results[name]=false}}
(async()=>{
 await run('CURRENT_RESPONSE_ACCEPTED',async h=>{await h.refresh();const x=await h.get();ensure(Array.isArray(x.decisions)&&x.decisions.length===0,'CURRENT_REJECTED')});
 await run('LATE_OLD_RESPONSE_AFTER_REBIND',async h=>{await h.refresh();const p=await h.pending();await h.change();p.resolve(reply(old,privateBody));ensure(!(await p.result).ok,'OLD_ACCEPTED')});
 await run('OLD_RECEIPT_ON_NEW_REQUEST',async h=>{await h.change();h.setHandler(()=>reply(old,privateBody));ensure(!(await settled(h.get())).ok,'WRONG_RELATION_ACCEPTED')});
 await run('WRONG_VERSION_ON_NEW_REQUEST',async h=>{await h.change();h.setHandler(()=>reply(relation(NEW,1),privateBody));ensure(!(await settled(h.get())).ok,'WRONG_VERSION_ACCEPTED')});
 await run('LATE_RESPONSE_AFTER_INVALIDATE_AND_REBIND',async h=>{await h.refresh();const p=await h.pending();h.privacy.invalidate();await h.change();p.resolve(reply(old,privateBody));ensure(!(await p.result).ok,'OLD_ACCEPTED')});
 await run('LATE_401_AFTER_ACCOUNT_SWITCH',async h=>{await h.refresh();const p=await h.pending();h.login(B,'b');await h.change();p.resolve({statusCode:401,header:{},data:{detail:'Unavailable'}});ensure(!(await p.result).ok&&h.auth.getAuthSession().userId===B&&h.privacy.ticket().relation.coupleId===NEW,'STALE_401_SIDE_EFFECT')});
 await run('LATE_200_AFTER_ACCOUNT_SWITCH',async h=>{await h.refresh();const p=await h.pending();h.login(B,'b');await h.change();p.resolve(reply(old,privateBody));ensure(!(await p.result).ok&&h.auth.getAuthSession().userId===B,'STALE_200_ACCEPTED')});
 await run('CLOSED_PAGE_LEASE_REJECTS_LATE_RESULT',async h=>{await h.refresh();const lease=new h.Lease(),d=defer(),r=settled(lease.run(()=>d.promise));lease.close();d.resolve(privateBody);ensure(!(await r).ok,'CLOSED_LEASE_ACCEPTED')});
 await run('OLD_LEASE_REJECTS_AFTER_REBIND',async h=>{await h.refresh();const lease=new h.Lease(),d=defer(),r=settled(lease.run(()=>d.promise));await h.change();d.resolve(privateBody);let fired=false;lease.fire(()=>{fired=true});ensure(!(await r).ok&&!lease.current()&&!fired,'OLD_LEASE_ACCEPTED')});
 await run('SUPERSEDED_PROBE_CANNOT_RESTORE_OLD',async h=>{await h.refresh();const p1=h.privacy.beginProbe(),p2=h.privacy.beginProbe();ensure(h.privacy.observe(p2,fresh)&&!h.privacy.observe(p1,old)&&h.privacy.ticket().relation.coupleId===NEW,'OLD_PROBE_ACCEPTED')});
 await run('LATE_TERMINAL_RECEIPT_CANNOT_CLEAR_NEW',async h=>{await h.refresh();const t=h.privacy.ticket();await h.change();ensure(!h.privacy.terminal(t)&&h.privacy.ticket().relation.coupleId===NEW,'OLD_TERMINAL_ACCEPTED')});
 await run('FRESH_PAGE_LEASE_ACCEPTS_CURRENT',async h=>{await h.refresh();const lease=new h.Lease();await h.change();const freshLease=new h.Lease();ensure(!lease.current()&&freshLease.current()&&(await freshLease.run(()=>42))===42,'FRESH_LEASE_REJECTED')});
 await run('OLD_SESSION_TICKET_REJECTS_SAME_USER_NEW_TOKEN',async h=>{await h.refresh();const p=await h.pending();h.login(A,'c');await h.change();p.resolve(reply(old,privateBody));ensure(!(await p.result).ok&&h.auth.getAuthSession().accessToken==='c'.repeat(43),'OLD_SESSION_ACCEPTED')});
 await run('WRONG_STATUS_RECEIPT_REJECTED',async h=>{await h.change();h.setHandler(()=>reply(relation(NEW,0,'paused'),privateBody));ensure(!(await settled(h.get())).ok,'WRONG_STATUS_ACCEPTED')});
 process.stdout.write(JSON.stringify(results));
})().catch(()=>{process.exitCode=1});
// Pending promises with no timers would otherwise silently exit: Python checks exact result set.
'''

def execute(raw,ts,node):
    with tempfile.TemporaryDirectory(prefix='btwn_e5d5_') as td:
        d=Path(td);(d/'harness.cjs').write_text(JS,encoding='utf-8');(d/'sources.json').write_text(json.dumps({n:b.decode('utf-8-sig') for n,b in raw.items()}),encoding='utf-8')
        proc=subprocess.run([node,str(d/'harness.cjs'),str(ts),str(d/'sources.json')],capture_output=True,text=True,timeout=60,check=False)
        need(proc.returncode==0,'NODE_HARNESS_FAILED');need(bool(proc.stdout.strip()),'NODE_HARNESS_NO_RESULT')
        data=json.loads(proc.stdout);need(set(data)==set(NAMES) and all(type(x) is bool for x in data.values()),'NODE_RESULT_SCHEMA');return data

def main():
    if '--self-test' in sys.argv:
        need(len(NAMES)==len(set(NAMES))==14,'TEST_NAME_SET');need(blob(b'')=='e69de29bb2d1d6434b8b29ae775ad8c2e48c5391','GIT_BLOB_SELFTEST');print('PYTHON_HELPER_SELF_TEST: 2/2 PASS');return 0
    runs=ROOT/'Testing/Runs';print('[######------------------------] 20% | Verify E5D.4 evidence and discover matching source',flush=True);n=verify_freeze(runs)
    (folder,raw,modes),copies=find_sources(ROOT);node=shutil.which('node');need(bool(node),'NODE_NOT_FOUND');ts=ROOT/'frontend/node_modules/typescript';need((ts/'package.json').is_file(),'LOCAL_TYPESCRIPT_NOT_FOUND')
    print('[###############---------------] 50% | Run deterministic deferred-response tests (offline)',flush=True)
    checks=execute(raw,ts,node);need(all((folder/k).read_bytes()==v for k,v in raw.items()),'SOURCE_CHANGED_DURING_TEST');need(verify_freeze(runs)==n,'EVIDENCE_CHANGED')
    passed=sum(checks.values());r={'STATUS':'PASS' if passed==len(NAMES) else 'FAIL','SCOPE':'E5D_5_PINNED_SERVICE_MODULES_OFFLINE_MOCK_ONLY','E5D_4_MANIFEST_SHA256':MAN,'FROZEN_EVIDENCE_HASHES':f'{n}/{n} PASS','SOURCE_PATH':str(folder.relative_to(ROOT)),'MATCHING_SOURCE_COPIES':copies,'SOURCE_SHA256':{k:sha(v) for k,v in raw.items()},'PRIVACY_SOURCE_GIT_BLOB_MATCH':modes,'MOCK_CHECKS':checks,'MOCK_PASSED':f'{passed}/{len(NAMES)}','FAILED_CHECKS':[k for k,v in checks.items() if not v],'REAL_DEVICE_ASYNC_TIMING':'NOT_TESTED','REACT_PAGE_RENDER_AND_PERSISTED_CACHE':'NOT_TESTED','CROSS_ACCOUNT_SCOPE':'SYNTHETIC_MOCK_ONLY','DB_WRITES':'NO','REAL_NETWORK_REQUESTS':0,'APP_CODE_CHANGES':'NO','E5D_5_FORMAL_GATE':'NOT_FINALIZED','FORMAL_E5D_GATE_CREATED':'NO','RELEASE_GATE':'V1_NO_GO','EXIT_CODE':0 if passed==len(NAMES) else 1}
    out=runs/('B5_2E5D_ASYNC_ISOLATION_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir();r['EVIDENCE_PATH']=str(out);p=out/'RESULTS.json';b=(json.dumps(r,sort_keys=True,indent=2)+'\n').encode();p.write_bytes(b);need(p.read_bytes()==b,'REPORT_READBACK');r['RESULTS_SHA256']=sha(b)
    print('[##############################] 100% | Offline async isolation tests finished',flush=True);report(r);return r['EXIT_CODE']
def report(r):
    print('===== B5.2E5D-ASYNC-ISOLATION FINAL REPORT =====')
    for k,v in r.items():print(k+': '+json.dumps(v,ensure_ascii=True))
    print('===== END FINAL REPORT =====')
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        report({'STATUS':'FAIL','ERROR_TYPE':type(e).__name__,'ERROR':str(e) if isinstance(e,RuntimeError) else 'LOCAL_PREPARATION_OR_EXECUTION_ERROR','DB_WRITES':'NO','REAL_NETWORK_REQUESTS':0,'APP_CODE_CHANGES':'NO','FORMAL_E5D_GATE_CREATED':'NO','RELEASE_GATE':'V1_NO_GO','EXIT_CODE':1});sys.exit(1)
