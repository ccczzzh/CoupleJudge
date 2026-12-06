"""Prepare GET-only device test scripts, using the already verified E5C probe.
No credentials are read by this Python script. Raw test IDs remain in local JS files.
"""
import ast, contextlib, hashlib, importlib.util, io, json, re, sys, textwrap, uuid
from pathlib import Path
from datetime import datetime
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
PRECHECK='BTWN_B5_2E5C_ACCESS_API_PRECHECK_R2.py'
PRECHECK_SHA='54ecb3a4d7e40cf1d56ae1f31e44123e5ffcf3abffdb09edd5d098ab8274bfc9'
RUN='B5_2E5C_ACCESS_API_PRECHECK_R2_20261127_210749_8acf99b8'
HOST='https://zhengismworkpc.tail8cb30a.ts.net:8444'

def need(x,code):
    if not x: raise RuntimeError(code)
def sha(x):return hashlib.sha256(x).hexdigest()
def digest_id(x):return sha(x.encode())
def canonical_uuid(x):
    try:return str(uuid.UUID(str(x)))==str(x).lower()
    except (ValueError,TypeError,AttributeError):return False

def storage_keys(source):
    names={m.group(1):m.group(3) for m in re.finditer(r'\b(?:const|let)\s+([A-Za-z_$][\w$]*)\s*(?::[^=;\n]+)?=\s*([\'\"])([^\'\"\r\n]{1,100})\2',source)}
    keys=[]
    for m in re.finditer(r'\bgetStorageSync\s*(?:<[^>]+>)?\s*\(\s*([\'\"])([^\'\"\r\n]{1,100})\1\s*\)',source):keys.append(m.group(2))
    for m in re.finditer(r'\bgetStorageSync\s*(?:<[^>]+>)?\s*\(\s*([A-Za-z_$][\w$]*)\s*\)',source):
        if m.group(1) in names:keys.append(names[m.group(1)])
    return sorted(set(keys))

JS=r'''(async function () {
  'use strict';
  const config = __CONFIG__;
  const results = [];
  let identity = 'NOT_VERIFIED_FROM_STORAGE';
  let error = null;
  try {
    if (typeof wx === 'undefined' || typeof wx.request !== 'function') throw Error('WECHAT_APP_SERVICE_CONSOLE_REQUIRED');
    let session = wx.getStorageSync(config.storageKey);
    if (typeof session === 'string') {
      try { session = JSON.parse(session); } catch (_) { throw Error('STORAGE_SHAPE_NOT_RECOGNIZED'); }
    }
    if (!session || typeof session !== 'object') throw Error('SESSION_STORAGE_NOT_FOUND');
    const userIds = [session.userId, session.user_id, session.user && session.user.id, session.user && session.user.userId, session.user && session.user.user_id].filter(x=>typeof x==='string' && /^[0-9a-f-]{36}$/i.test(x));
    if (userIds.length) {
      if (userIds.some(x=>x.toLowerCase()!==config.expectedUser.toLowerCase())) throw Error('STORED_ACCOUNT_MISMATCH');
      identity = 'LOCAL_STORED_ACCOUNT_MATCH';
    }
    const tokens = [...new Set([session.accessToken,session.access_token,session.token].filter(x=>typeof x==='string' && x.length>0 && !/\s/.test(x)))];
    if (tokens.length!==1) throw Error('TOKEN_FIELD_NOT_UNIQUE_OR_UNRECOGNIZED');
    const token = tokens[0];
    const request = (path) => new Promise((resolve,reject)=>wx.request({url:config.host+path,method:'GET',header:{Authorization:'Bearer '+token},timeout:10000,success:resolve,fail:()=>reject(Error('NETWORK_REQUEST_FAILED'))}));
    const cases = config.caseIds;
    const plan = [{name:'CURRENT_RELATION',path:'/api/v1/couples/me',expected:204},{name:'CASE_LIST_OBSERVATION',path:'/api/v1/decisions',expected:null},...cases.map((id,i)=>({name:'OLD_CASE_'+(i+1),path:'/api/v1/decisions/'+encodeURIComponent(id),expected:404}))];
    for (const item of plan) {
      const response = await request(item.path);
      const status = response.statusCode;
      let listEmpty = null;
      if (item.name==='CASE_LIST_OBSERVATION' && status===200) {
        const d=response.data;
        const list=Array.isArray(d)?d:d&&Array.isArray(d.items)?d.items:d&&Array.isArray(d.decisions)?d.decisions:null;
        listEmpty=list===null?null:list.length===0;
      }
      results.push({test:item.name,expected:item.expected,status,pass:item.expected===null?null:status===item.expected,emptyList:listEmpty});
    }
  } catch (e) {
    const code=String(e&&e.message||'');
    error=/^[A-Z_]{3,80}$/.test(code)?code:'DEVICE_TEST_ERROR';
  }
  console.log('===== B5.2E5C-ACCESS-DEVICE FINAL REPORT =====\n'+JSON.stringify({account:config.role,identity,checks:results,error,GET_ONLY:true,formalGate:'NOT_FINALIZED'},null,2)+'\n===== END FINAL REPORT =====');
})();'''

def main():
    if '--self-test' in sys.argv:
        need(storage_keys("const SESSION_KEY = 'test_session'; Taro.getStorageSync<Session>(SESSION_KEY); wx.getStorageSync('test_session')")==['test_session'],'STORAGE_KEY_SELFTEST');need(storage_keys('Taro.getStorageSync(variable)')==[],'STORAGE_KEY_NEGATIVE');need(canonical_uuid('00000000-0000-0000-0000-000000000001'),'UUID_SELFTEST');print('SELF_TEST PASS');return 0
    previous=Path(__file__).resolve().with_name(PRECHECK)
    need(previous.is_file(),'PRECHECK_R2_SCRIPT_MISSING_KEEP_BOTH_IN_SAME_FOLDER')
    need(sha(previous.read_bytes())==PRECHECK_SHA,'PRECHECK_R2_SCRIPT_SHA_MISMATCH')
    r=json.loads((ROOT/'Testing'/'Runs'/RUN/'RESULTS.json').read_bytes())
    need(all(r.get(k)==v for k,v in {'STATUS':'PASS','ACCESS_PREFLIGHT_GATE':'PASS','E5C_DB_CORE_GATE':'PASS','AUTHENTICATED_A_B_API_ACCESS':'NOT_TESTED','DB_PROJECTION_STABLE':'PASS','EXIT_CODE':0,'RELEASE_GATE':'V1_NO_GO'}.items()),'PRECHECK_PREDECESSOR_NOT_PASS')
    spec=importlib.util.spec_from_file_location('verified_e5c_precheck',previous);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    b,g,_=m.evidence(ROOT)
    inherited_selftest=m.selftest()
    m.selftest=lambda: dict(inherited_selftest)
    captured={}; original_build=m.build_probe; original_extract=m.extract; original_access=m.access_precheck
    def build(probe):
        probe=original_build(probe)
        anchor="pending['__E5C_DB__']=dict("
        lines=probe.splitlines(keepends=True); hits=[i for i,l in enumerate(lines) if anchor in l];need(len(hits)==1,'LOCAL_ID_PROBE_ANCHOR')
        i=hits[0]; ind=lines[i][:len(lines[i])-len(lines[i].lstrip())]
        extra="q.execute('SELECT decision_id FROM decisions WHERE couple_id=%s ORDER BY decision_id',(cid,))\npending['__LOCAL_DEVICE_IDS__']={'users':[str(x) for x in uids],'cases':[str(z[0]) for z in q.fetchall()]}\n"
        lines.insert(i,textwrap.indent(extra,ind)); result=''.join(lines);compile(result,'local_device_ids_probe','exec');return result
    def extract(v):
        local=v['pending_checks'].pop('__LOCAL_DEVICE_IDS__',None)
        need(isinstance(local,dict) and len(local.get('users',[]))==2 and len(local.get('cases',[]))==2,'LOCAL_ID_SCOPE')
        need(all(canonical_uuid(z) for z in local['users']+local['cases']),'LOCAL_ID_FORMAT')
        need(len(set(local['users']))==2 and len(set(local['cases']))==2,'LOCAL_ID_DISTINCT')
        need(sorted(digest_id(z) for z in local['cases'])==sorted(g['case_keys']),'OLD_CASE_HASH_MISMATCH')
        if captured.get('ids') is not None:need(captured['ids']==local,'LOCAL_ID_SCOPE_CHANGED')
        captured['ids']=local
        return original_extract(v)
    def access(stage,root,http):
        if Path(root).resolve()!=ROOT.resolve():return original_access(stage,root,http)
        # Only the verified frozen frontend may supply the credential destination.
        frontend=stage/'frontend'
        host_found=any(HOST.encode() in p.read_bytes() for p in frontend.rglob('*') if p.is_file() and p.suffix.lower() in ('.ts','.tsx','.js','.jsx','.json','.env') and p.stat().st_size<2000000)
        need(host_found,'FROZEN_TEST_ORIGIN_NOT_CONFIRMED')
        auth=stage/'frontend'/'src'/'services'/'auth-session.ts'
        need(auth.is_file(),'FROZEN_AUTH_SOURCE_MISSING');source=auth.read_text(encoding='utf-8-sig')
        keys=storage_keys(source);need(len(keys)==1,'STORAGE_KEY_NOT_UNIQUE_OR_UNRESOLVED')
        captured['key']=keys[0]
        captured['auth_source_sha']=sha(auth.read_bytes())
        return original_access(stage,root,http)
    m.build_probe=build;m.extract=extract;m.access_precheck=access
    print('[##----------------------------] 8% | Preparing old-case identifiers from verified read-only scope',flush=True)
    # Keep original report on disk, but do not echo its detailed payload to the terminal.
    oldargv=sys.argv[:];sys.argv=[str(previous),str(ROOT)]
    try:
        with contextlib.redirect_stdout(io.StringIO()):rc=m.main()
    finally:sys.argv=oldargv
    need(rc==0,'INHERITED_READ_ONLY_PREFLIGHT_FAILED');need('ids' in captured and 'key' in captured,'PREPARATION_INCOMPLETE')
    print('[########################------] 80% | Read-only scope, predecessor and preservation checks passed',flush=True)
    out=ROOT/'Testing'/'Runs'/('B5_2E5C_ACCESS_DEVICE_PREP_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True,exist_ok=False)
    for i,role in enumerate(('A','B')):
        cfg=dict(role=role,host=HOST,storageKey=captured['key'],expectedUser=captured['ids']['users'][i],caseIds=sorted(captured['ids']['cases']))
        p=out/('DEVICE_'+role+'_GET_TEST.js');p.write_text(JS.replace('__CONFIG__',json.dumps(cfg,ensure_ascii=True)),encoding='utf-8')
    report=dict(STATUS='PASS',DEVICE_PREP_GATE='PASS',OLD_CASE_HASH_MATCH='PASS',OLD_CASE_COUNT=2,STORAGE_KEY_RESOLVED='PASS',AUTH_SOURCE_SHA256=captured['auth_source_sha'],LOCAL_DEVICE_A_SCRIPT=str(out/'DEVICE_A_GET_TEST.js'),LOCAL_DEVICE_B_SCRIPT=str(out/'DEVICE_B_GET_TEST.js'),AUTHENTICATED_A_B_API_ACCESS='NOT_TESTED',DB_WRITES='NO',FORMAL_E5C_GATE_CREATED='NO',RELEASE_GATE='V1_NO_GO',EXIT_CODE=0)
    (out/'RESULTS.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('[##############################] 100% | Device test files prepared',flush=True)
    print('===== B5.2E5C-ACCESS-DEVICE-PREP FINAL REPORT =====')
    for k,v in report.items():print(k+': '+json.dumps(v))
    print('===== END FINAL REPORT =====');return 0
if __name__=='__main__':
    try:rc=main()
    except Exception as e:
        msg=str(e);print('===== B5.2E5C-ACCESS-DEVICE-PREP FINAL REPORT =====');print('STATUS: "FAIL"');print('ERROR_TYPE:',type(e).__name__);print('ERROR:',msg if re.fullmatch('[A-Z0-9_]{3,100}',msg) else 'Scoped preparation failed; raw details suppressed');print('AUTHENTICATED_A_B_API_ACCESS: "NOT_TESTED"\nFORMAL_E5C_GATE_CREATED: "NO"\nRELEASE_GATE: "V1_NO_GO"\nEXIT_CODE: 1\n===== END FINAL REPORT =====');rc=1
    sys.exit(rc)
