"""Prepare GET-only device test scripts, using the already verified E5C probe.
No credentials are read by this Python script. Raw test IDs remain in local JS files.
"""
import ast, contextlib, hashlib, importlib.util, inspect, io, json, re, sys, textwrap, uuid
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
    try:return isinstance(x,str) and bool(re.fullmatch(r"[0-9a-fA-F]{32}|[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",x)) and uuid.UUID(x).hex==x.replace("-","").lower()
    except (ValueError,TypeError,AttributeError):return False

def wire_uuid(x):
    need(canonical_uuid(x),"INVALID_WIRE_UUID")
    return str(uuid.UUID(x))

CLIENT_SHA="701e3af5d04267b40df49e4a2c8b89f0e6791366cf11745219d31a5e8c3180f2"
SERVER_SHA="da09b42ee05c9aefd118db3843d98ff6539856db151addd67f01cf4e3012c75e"
AUTH_SHA="eee34b859f851588a42b681146c80a4518bbb74ac92da6d44060486d90428d36"
ORIGIN_SHA="b7260ec4da6cfe8c4bf0142a63da0a4f1f68e5b8687799e06a941ef64d5da319"
def verify_origins(frozen,dist):
    need(sha(HOST.encode())==ORIGIN_SHA,"EXPECTED_ORIGIN_HASH_MISMATCH")
    need(isinstance(frozen,Path) and isinstance(dist,Path),"FROZEN_BUILD_CONTEXT_MISSING")
    for folder in (frozen,dist):
        p=folder/"common.js"
        need(p.is_file() and p.stat().st_size<=20_000_000,"COMMON_JS_MISSING_OR_OVERSIZE")
        raw=p.read_bytes()
        origins=set(re.findall(rb"https?://[A-Za-z0-9.-]+\.ts\.net(?::[0-9]{1,5})?(?![A-Za-z0-9.:-])",raw))
        need(origins=={HOST.encode()},"FROZEN_BUILD_ORIGIN_NOT_EXACT_OR_AMBIGUOUS")
    need(sha((frozen/"common.js").read_bytes())==sha((dist/"common.js").read_bytes()),"DEVICE_COMMON_JS_HASH_MISMATCH")
    return sha((frozen/"common.js").read_bytes())

def storage_keys(source):
    names={m.group(1):m.group(3) for m in re.finditer(r'\b(?:const|let)\s+([A-Za-z_$][\w$]*)\s*(?::[^=;\n]+)?=\s*([\'\"])([^\'\"\r\n]{1,100})\2',source)}
    keys=[]
    for m in re.finditer(r'\bgetStorageSync\s*(?:<[^>]+>)?\s*\(\s*([\'\"])([^\'\"\r\n]{1,100})\1\s*\)',source):keys.append(m.group(2))
    for m in re.finditer(r'\bgetStorageSync\s*(?:<[^>]+>)?\s*\(\s*([A-Za-z_$][\w$]*)\s*\)',source):
        if m.group(1) in names:keys.append(names[m.group(1)])
    return sorted(set(keys))

# This code runs only in the inherited verified READ ONLY transaction.
# Match both frozen case hashes in one actual column rather than assuming a name.
LOCAL_PROBE=r'''
local_payload={'status':'NOT_RUN'}
try:
    import uuid as local_uuid
    def local_is_uuid(value):
        try: return isinstance(value,str) and len(value)==32 and local_uuid.UUID(value).hex==value
        except (ValueError,TypeError,AttributeError): return False
    def local_match(columns, rows, expected):
        if len(rows)!=2 or len(expected)!=2 or len(set(expected))!=2:
            return {'status':'LOCAL_CASE_COUNT_OR_BASELINE_MISMATCH'}
        matches=[]
        for i,col in enumerate(columns):
            vals=[str(row[i]) for row in rows]
            if all(local_is_uuid(z) for z in vals) and sorted(hashlib.sha256(z.encode()).hexdigest() for z in vals)==sorted(expected):
                matches.append((col,sorted(vals)))
        if len(matches)!=1: return {'status':'LOCAL_CASE_HASH_COLUMN_NOT_UNIQUE','match_count':len(matches)}
        return {'status':'PASS','cases':matches[0][1]}
    q.execute('SELECT case_id FROM decisions WHERE couple_id=%s',(cid,))
    local_columns=[z[0] for z in q.description]
    local_rows=q.fetchall()
    local_payload=local_match(local_columns,local_rows,__EXPECTED_CASE_HASHES__)
    if local_payload['status']=='PASS' and local_columns!=['case_id']:
        local_payload={'status':'LOCAL_CASE_COLUMN_MISMATCH'}
    if local_payload['status']=='PASS':
        local_payload['users']=[str(z) for z in uids]
        local_payload['couple']=str(cid)
except Exception as local_exc:
    local_errno=getattr(local_exc,'errno',None)
    if not isinstance(local_errno,int):
        local_args=getattr(local_exc,'args',())
        local_errno=local_args[0] if local_args and type(local_args[0]) is int else None
    local_payload={'status':'LOCAL_CASE_QUERY_FAILED','error_type':type(local_exc).__name__,'error_number':local_errno if type(local_errno) is int else None}
pending['__LOCAL_DEVICE_IDS__']=local_payload
'''

def probe_extra(hashes):
    need(len(hashes)==2 and len(set(hashes))==2 and all(re.fullmatch(r'[0-9a-f]{64}',x) for x in hashes),'LOCAL_BASELINE_CASE_HASHES_INVALID')
    return LOCAL_PROBE.replace('__EXPECTED_CASE_HASHES__',repr(sorted(hashes)))

def inherited_summary(output):
    # Read only fixed safe fields; do not forward raw inherited output or exceptions.
    allowed={'STATUS','FAILED_STAGE','ERROR_TYPE','ERROR','EXIT_CODE','E5C_DB_CORE_GATE','ACCESS_PREFLIGHT_GATE','DB_PROJECTION_STABLE','FAILED_DB_CHECKS'}
    summary={}
    for line in output.splitlines():
        k,sep,v=line.partition(': ')
        if not sep or k not in allowed:continue
        try: val=json.loads(v)
        except ValueError: continue
        if k=='ERROR':
            if isinstance(val,str) and re.fullmatch(r'[A-Z0-9_]{3,100}',val): summary[k]=val
            elif isinstance(val,str) and ('command' in val.lower() or 'docker' in val.lower()): summary[k]='INHERITED_COMMAND_FAILURE_DETAILS_REDACTED'
            else: summary[k]='DETAIL_REDACTED'
        elif isinstance(val,str) and re.fullmatch(r'[A-Za-z0-9 _./-]{1,120}',val):summary[k]=val
        elif type(val) is int:summary[k]=val
        elif k=='FAILED_DB_CHECKS' and isinstance(val,list) and all(isinstance(z,str) and re.fullmatch(r'[A-Za-z0-9_]{1,120}',z) for z in val):summary[k]=val
    return summary

JS=r'''(async function () {
  'use strict';
  const config = __CONFIG__;
  const checks = [];
  let identity = 'NOT_VERIFIED_FROM_STORAGE', error = null;
  const norm = x => typeof x==='string' && /^(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/i.test(x) ? x.replace(/-/g,'').toLowerCase() : null;
  const me='/api/v1/couples/me';
  const plan=[{name:'CURRENT_RELATION',path:me,expected:204},
    {name:'CASE_LIST',path:'/api/v1/decisions',expected:404},
    {name:'PENDING_INVITATIONS',path:'/api/v1/decisions/invitations/pending',expected:404},
    {name:'PENDING_UNLINK',path:'/api/v1/couples/unlink/requests/pending',expected:404}];
  for (const [i,id] of config.caseIds.entries()) {
    for (const [label,suffix] of [['DETAIL',''],['CONSTRAINTS','/constraints'],['RECOMMENDATION','/recommendation'],['OUTCOME','/outcome'],['REVIEWS','/outcome/reviews']])
      plan.push({name:'OLD_CASE_'+(i+1)+'_'+label,path:'/api/v1/decisions/'+id+suffix,expected:404});
  }
  for (const [label,suffix] of [['LOVE_BANK',''],['LOVE_BANK_INSIGHTS','/insights'],['LOVE_BANK_HISTORY','/history']])
    plan.push({name:label,path:'/api/v1/couples/'+config.coupleId+'/love-bank'+suffix,expected:404});
  plan.push({name:'WRONG_EXPECTED_USER',path:me,expected:401,wrong:true});
  try {
    if(typeof wx==='undefined'||typeof wx.request!=='function')throw Error('WECHAT_APP_SERVICE_CONSOLE_REQUIRED');
    if(plan.length!==18||new Set(plan.map(x=>x.name)).size!==18||!norm(config.peerUser)||norm(config.peerUser)===norm(config.expectedUser)||!norm(config.coupleId)||config.caseIds.length!==2||new Set(config.caseIds).size!==2||!config.caseIds.every(norm))throw Error('INVALID_PLAN');
    const readSession=()=>{let x=wx.getStorageSync(config.storageKey);if(typeof x==='string'){try{x=JSON.parse(x)}catch(_){throw Error('STORAGE_SHAPE_NOT_RECOGNIZED')}}return x;};
    const session=readSession();
    if(!session||!norm(session.userId)||norm(session.userId)!==norm(config.expectedUser))throw Error('STORED_ACCOUNT_MISMATCH');
    identity='LOCAL_STORED_ACCOUNT_MATCH';
    const token=session.accessToken;
    if(typeof token!=='string'||!/^[A-Za-z0-9_-]{43}$/.test(token))throw Error('TOKEN_FIELD_NOT_RECOGNIZED');
    const ensureCurrent=()=>{const x=readSession();if(!x||norm(x.userId)!==norm(config.expectedUser)||x.accessToken!==token||!Number.isFinite(x.expiresAt)||x.expiresAt<=Date.now()+60000)throw Error('SESSION_CHANGED_OR_NEAR_EXPIRY');};
    for(const item of plan){
      ensureCurrent();
      const header={Authorization:'Bearer '+token,'X-CJ-Expected-User-Id':item.wrong?config.peerUser:config.expectedUser};
      if(item.path===me)header['X-CJ-Relationship-Probe']='1';
      const response=await new Promise((resolve,reject)=>wx.request({url:config.host+item.path,method:'GET',header,timeout:10000,success:resolve,fail:()=>reject(Error('NETWORK_REQUEST_FAILED'))}));
      ensureCurrent();
      const h=response.header, valid=!!h&&typeof h==='object'&&!Array.isArray(h);
      const keys=valid?Object.keys(h).filter(k=>k.toLowerCase().startsWith('x-cj-')):[];
      const value=name=>{const ks=valid?Object.keys(h).filter(k=>k.toLowerCase()===name):[];return ks.length===1?h[ks[0]]:null;};
      const receipt=valid&&keys.length===1&&value('x-cj-relationship-status')==='unbound';
      const noMetadata=valid&&keys.length===0;
      const noStore=typeof value('cache-control')==='string'&&/(^|,)\s*no-store\s*(,|$)/i.test(value('cache-control'));
      const empty=response.data===''||response.data===null||typeof response.data==='undefined';
      let body=response.data;if(typeof body==='string'){try{body=JSON.parse(body)}catch(_){body=null;}}
      const generic=!!body&&typeof body==='object'&&!Array.isArray(body)&&Object.keys(body).length===1&&Object.prototype.hasOwnProperty.call(body,'detail')&&body.detail==='Unavailable';
      const bearerChallenge=value('www-authenticate')==='Bearer';
      const pass=response.statusCode===item.expected&&noStore&&(item.expected===204?receipt&&empty:generic&&noMetadata&&(item.expected!==401||bearerChallenge));
      checks.push({test:item.name,expected:item.expected,status:response.statusCode,pass,cacheNoStore:noStore,unboundReceipt:item.expected===204?receipt:null,emptyBody:item.expected===204?empty:null,genericDenialBody:item.expected!==204?generic:null,noRelationMetadata:item.expected!==204?noMetadata:null,bearerChallenge:item.expected===401?bearerChallenge:null});
      if(!pass)throw Error('CONTRACT_CHECK_FAILED');
    }
  }catch(e){const x=String(e&&e.message||'');error=/^[A-Z_]{3,80}$/.test(x)?x:'DEVICE_TEST_ERROR';}
  const report={account:config.role,identity,checks,passed:checks.filter(x=>x.pass).length,planned:18,status:checks.length===18&&checks.every(x=>x.pass)&&!error?'PASS':'FAIL',error,GET_ONLY:true,formalGate:'NOT_FINALIZED'};
  return '===== B5.2E5C-ACCESS-EXTENDED-DEVICE FINAL REPORT =====\n'+JSON.stringify(report,null,2)+'\n===== END FINAL REPORT =====';
})();'''

DIAGNOSTICS={}

def main():
    if '--self-test' in sys.argv:
        need(storage_keys("const SESSION_KEY = 'test_session'; Taro.getStorageSync<Session>(SESSION_KEY); wx.getStorageSync('test_session')")==['test_session'],'STORAGE_KEY_SELFTEST')
        need(storage_keys('Taro.getStorageSync(variable)')==[],'STORAGE_KEY_NEGATIVE')
        ids=['00000000000000000000000000000001','00000000000000000000000000000002']
        expected=[digest_id(z) for z in ids]
        class Cursor:
            def __init__(self,cols,rows,fail=False):self.description=[(c,) for c in cols];self.rows=rows;self.fail=fail
            def execute(self,sql,args):
                assert sql=='SELECT case_id FROM decisions WHERE couple_id=%s' and args==('test-couple',)
                if self.fail:raise RuntimeError(1054,'raw test secret')
            def fetchall(self):return self.rows
        def run(cols,rows,fail=False):
            ns={'q':Cursor(cols,rows,fail),'cid':'test-couple','uids':ids,'hashlib':hashlib,'pending':{}}
            exec(compile(probe_extra(expected),'mock_probe','exec'),ns)
            return ns['pending']['__LOCAL_DEVICE_IDS__']
        need(run(['case_id'],[(ids[0],),(ids[1],)])=={'status':'PASS','cases':ids,'users':ids,'couple':'test-couple'},'PROBE_MATCH_TEST')
        need(run(['id','other_id'],[(ids[0],ids[0]),(ids[1],ids[1])])['status']=='LOCAL_CASE_HASH_COLUMN_NOT_UNIQUE','PROBE_AMBIGUOUS_TEST')
        need(run(['id'],[(ids[0],)])['status']=='LOCAL_CASE_COUNT_OR_BASELINE_MISMATCH','PROBE_COUNT_TEST')
        need(run(['id'],[(ids[0],),(ids[0],)])['status']=='LOCAL_CASE_HASH_COLUMN_NOT_UNIQUE','PROBE_WRONG_HASH_TEST')
        need(run(['id'],[],True)=={'status':'LOCAL_CASE_QUERY_FAILED','error_type':'RuntimeError','error_number':1054},'PROBE_SANITIZED_EXCEPTION_TEST')
        need(inherited_summary('ERROR: "command failed: raw secret"\nEXIT_CODE: 1\nTOKEN: "secret"')=={'ERROR':'INHERITED_COMMAND_FAILURE_DETAILS_REDACTED','EXIT_CODE':1},'REPORT_REDACTION_TEST')
        need(wire_uuid(ids[0])=='00000000-0000-0000-0000-000000000001' and canonical_uuid(wire_uuid(ids[0])) and not canonical_uuid('x'*32),'WIRE_UUID_TEST')
        need(digest_id(ids[0])!=digest_id(wire_uuid(ids[0])),'RAW_HASH_TEST')
        need(run(['case_id'],[(wire_uuid(ids[0]),),(wire_uuid(ids[1]),)])['status']=='LOCAL_CASE_HASH_COLUMN_NOT_UNIQUE','RAW_UUID_NEGATIVE')
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/'a';b=Path(tmp)/'b';a.mkdir();b.mkdir()
            for p in (a,b):(p/'common.js').write_bytes(HOST.encode())
            need(verify_origins(a,b)==sha(HOST.encode()),'BUILD_ORIGIN_TEST')
            (b/'common.js').write_bytes(b'https://other.ts.net:8444')
            try:verify_origins(a,b)
            except RuntimeError:pass
            else:raise RuntimeError('WRONG_ORIGIN_ACCEPTED')
            (b/'common.js').write_bytes(HOST.encode()+b' https://other.ts.net:8444')
            try:verify_origins(a,b)
            except RuntimeError:pass
            else:raise RuntimeError('AMBIGUOUS_ORIGIN_ACCEPTED')
        print('SELF_TEST PASS: 14 checks');return 0
    r4=ROOT/'Testing'/'Runs'/'B5_2E5C_ACCESS_DEVICE_PREP_R4_20261127_212517_4c49fd01'/'RESULTS.json'
    diag=ROOT/'Testing'/'Runs'/'B5_2E5C_ACCESS_CONTRACT_DIAG_20261127_213157_1d0fa262'/'RESULTS.json'
    need(r4.is_file() and diag.is_file(),'PREDECESSOR_REPORT_MISSING')
    r4_data=json.loads(r4.read_bytes());diag_data=json.loads(diag.read_bytes())
    runs=ROOT/'Testing'/'Runs'
    r5=json.loads((runs/'B5_2E5C_ACCESS_DEVICE_PREP_R5_20261127_213329_90b0c849'/'RESULTS.json').read_bytes())
    ext=json.loads((runs/'B5_2E5C_ACCESS_EXTENDED_CONTRACT_20261127_214117_7d3a760a'/'RESULTS.json').read_bytes())
    need(all(r5.get(k)==v for k,v in {'STATUS':'PASS','DEVICE_PREP_GATE':'PASS','PROBE_CONTRACT_SOURCE':'PASS','EXIT_CODE':0}.items()),'R5_PREDECESSOR_NOT_PASS')
    need(all(ext.get(k)==v for k,v in {'STATUS':'PASS','DIAGNOSTIC_ONLY':'YES','DB_WRITES':'NO','EXIT_CODE':0}.items()),'EXTENDED_CONTRACT_NOT_PASS')
    need(ext.get('INHERITED_REPORT',{}).get('DB_PROJECTION_STABLE')=='PASS','EXTENDED_PREDECESSOR_DB_NOT_STABLE')
    need(all(r4_data.get(k)==v for k,v in {'STATUS':'PASS','DEVICE_PREP_GATE':'PASS','ORIGIN_MATCH':'PASS','OLD_CASE_HASH_MATCH':'PASS','EXIT_CODE':0}.items()),'R4_PREDECESSOR_NOT_PASS')
    need(all(diag_data.get(k)==v for k,v in {'STATUS':'PASS','DIAGNOSTIC_ONLY':'YES','AUTHENTICATED_A_STATUS':'CONTROL_404_FAIL','EXIT_CODE':0}.items()),'CONTRACT_DIAG_NOT_PASS')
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
        extra=probe_extra(g['case_keys'])
        lines.insert(i,textwrap.indent(extra,ind)); result=''.join(lines);compile(result,'local_device_ids_probe','exec');return result
    def extract(v):
        local=v['pending_checks'].pop('__LOCAL_DEVICE_IDS__',None)
        if not isinstance(local,dict):
            captured['local_error']={'status':'LOCAL_ID_TRANSPORT_MISSING'}
        elif local.get('status')!='PASS':
            captured['local_error']={k:local[k] for k in ('status','error_type','error_number','match_count') if k in local}
        else:
            ids={k:local.get(k,[]) for k in ('users','cases')}
            ids['couple']=local.get('couple')
            if not (canonical_uuid(ids['couple']) and len(ids['users'])==2 and len(ids['cases'])==2 and all(canonical_uuid(z) for z in ids['users']+ids['cases']) and len(set(ids['users']))==2 and len(set(ids['cases']))==2 and sorted(digest_id(z) for z in ids['cases'])==sorted(g['case_keys'])):
                captured['local_error']={'status':'LOCAL_ID_SCOPE_OR_HASH_MISMATCH'}
            elif captured.get('ids') is not None and captured['ids']!=ids:
                captured['local_error']={'status':'LOCAL_ID_SCOPE_CHANGED'}
            else:
                captured['ids']=ids
        return original_extract(v)
    def access(stage,root,http):
        if Path(root).resolve()!=ROOT.resolve():return original_access(stage,root,http)
        # Only the verified frozen frontend may supply the credential destination.
        try:
            frontend=stage/'frontend'
            frame=inspect.currentframe().f_back
            try:
                ctx=frame.f_locals;frozen=ctx.get('frozen');project=ctx.get('project')
                need(isinstance(project,Path),'DEVICE_PROJECT_CONTEXT_MISSING')
                captured['build_sha']=verify_origins(frozen,project/'dist')
            finally:del frame
            auth=frontend/'src'/'services'/'auth-session.ts'
            need(auth.is_file() and sha(auth.read_bytes())==AUTH_SHA,'FROZEN_AUTH_SOURCE_HASH_MISMATCH')
            source=auth.read_text(encoding='utf-8-sig')
            keys=storage_keys(source);need(len(keys)==1,'STORAGE_KEY_NOT_UNIQUE_OR_UNRESOLVED')
            need(all(z in source for z in ('accessToken','userId','expiresAt')),'SESSION_FIELDS_NOT_CONFIRMED')
            client=frontend/'src'/'services'/'decision-api.ts'
            need(client.is_file(),'FROZEN_DECISION_CLIENT_MISSING')
            client_source=client.read_text(encoding='utf-8-sig')
            need('/api/v1/decisions/${caseId}' in client_source and 'validateCaseId' in client_source,'FROZEN_CASE_DETAIL_PATH_NOT_CONFIRMED')
            api_client=frontend/'src'/'services'/'api-client.ts'
            guard=stage/'backend'/'app'/'services'/'g01_couple_me_safe_send_candidate.py'
            need(api_client.is_file() and sha(api_client.read_bytes())==CLIENT_SHA,'FROZEN_PROBE_CLIENT_HASH_MISMATCH')
            need(guard.is_file() and sha(guard.read_bytes())==SERVER_SHA,'FROZEN_PROBE_SERVER_HASH_MISMATCH')
            registry=guard.with_name('g01_private_get_registry_candidate.py')
            need(registry.is_file() and sha(registry.read_bytes())=='82e8cc04fba40f202e1cde53be0d5a6d1ff5c6830c0413ad8d9e831e8d2eb79e','FROZEN_GET_REGISTRY_SHA_MISMATCH')
            need("header['X-CJ-Relationship-Probe'] = '1'" in api_client.read_text(encoding='utf-8-sig'),'FROZEN_PROBE_HEADER_MISSING')
            captured['key']=keys[0]
            captured['auth_source_sha']=sha(auth.read_bytes())
        except Exception as exc:
            msg=str(exc)
            captured['storage_error']=msg if re.fullmatch('[A-Z0-9_]{3,100}',msg) else 'FROZEN_CLIENT_INSPECTION_FAILED'
        return original_access(stage,root,http)
    m.build_probe=build;m.extract=extract;m.access_precheck=access
    print('[##----------------------------] 8% | Preparing old-case identifiers from verified read-only scope',flush=True)
    # Capture safe details instead of replacing the underlying failure with a single code.
    oldargv=sys.argv[:];sys.argv=[str(previous),str(ROOT)];buf=io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):rc=m.main()
    finally:sys.argv=oldargv
    DIAGNOSTICS.update(INHERITED_REPORT=inherited_summary(buf.getvalue()),INHERITED_EXIT_CODE=rc,LOCAL_QUERY_STATUS=captured.get('local_error',{'status':'PASS' if 'ids' in captured else 'NOT_REACHED'}),STORAGE_STATUS=captured.get('storage_error','PASS' if 'key' in captured else 'NOT_REACHED'))
    need(rc==0,'INHERITED_READ_ONLY_PREFLIGHT_FAILED')
    need('local_error' not in captured and 'ids' in captured,'LOCAL_ID_PREPARATION_FAILED')
    need('storage_error' not in captured and 'key' in captured,'CLIENT_STORAGE_PREPARATION_FAILED')
    print('[########################------] 80% | Read-only scope, predecessor and preservation checks passed',flush=True)
    out=ROOT/'Testing'/'Runs'/('B5_2E5C_ACCESS_EXTENDED_PREP_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True,exist_ok=False)
    need(captured['build_sha']==r4_data.get('FROZEN_AND_DEVICE_COMMON_JS_SHA256'),'R4_BUILD_SHA_DRIFT')
    for i,role in enumerate(('A','B')):
        cfg=dict(role=role,host=HOST,storageKey=captured['key'],expectedUser=wire_uuid(captured['ids']['users'][i]),caseIds=sorted(wire_uuid(z) for z in captured['ids']['cases']),coupleId=wire_uuid(captured['ids']['couple']),peerUser=wire_uuid(captured['ids']['users'][1-i]))
        p=out/('DEVICE_'+role+'_EXTENDED_GET_TEST.js');p.write_text(JS.replace('__CONFIG__',json.dumps(cfg,ensure_ascii=True)),encoding='utf-8')
    report=dict(**DIAGNOSTICS,STATUS='PASS',PROBE_CONTRACT_SOURCE='PASS',PROBE_REQUEST_HEADER='X-CJ-Relationship-Probe: 1',EXPECTED_UNBOUND_RECEIPT='204 + unbound + empty body',DEVICE_PREP_GATE='PASS',OLD_CASE_HASH_MATCH='PASS',OLD_CASE_COUNT=2,CASE_DB_FORMAT='32_HEX_RAW_HASH',CASE_API_FORMAT='36_HYPHENATED_UUID',FROZEN_AND_DEVICE_COMMON_JS_SHA256=captured['build_sha'],ORIGIN_MATCH='PASS',STORAGE_KEY_RESOLVED='PASS',AUTH_SOURCE_SHA256=captured['auth_source_sha'],LOCAL_DEVICE_A_SCRIPT=str(out/'DEVICE_A_EXTENDED_GET_TEST.js'),LOCAL_DEVICE_B_SCRIPT=str(out/'DEVICE_B_EXTENDED_GET_TEST.js'),PLANNED_GETS_PER_ACCOUNT=18,AUTHENTICATED_EXTENDED_GETS='NOT_TESTED',AUTHENTICATED_A_B_API_ACCESS='NOT_TESTED',SERVER_IDENTITY_AND_FULL_BODY_LEAKAGE='NOT_TESTED',DB_WRITES='NO',FORMAL_E5C_GATE_CREATED='NO',RELEASE_GATE='V1_NO_GO',EXIT_CODE=0)
    (out/'RESULTS.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('[##############################] 100% | Device test files prepared',flush=True)
    print('===== B5.2E5C-ACCESS-EXTENDED-PREP FINAL REPORT =====')
    for k,v in report.items():print(k+': '+json.dumps(v))
    print('===== END FINAL REPORT =====');return 0
if __name__=='__main__':
    try:rc=main()
    except Exception as e:
        msg=str(e);print('===== B5.2E5C-ACCESS-EXTENDED-PREP FINAL REPORT =====');print('STATUS: "FAIL"');print('ERROR_TYPE:',type(e).__name__);print('ERROR:',msg if re.fullmatch('[A-Z0-9_]{3,100}',msg) else 'Scoped preparation failed; raw details suppressed')
        for k,v in DIAGNOSTICS.items():print(k+': '+json.dumps(v))
        print('AUTHENTICATED_A_B_API_ACCESS: "NOT_TESTED"\nFORMAL_E5C_GATE_CREATED: "NO"\nRELEASE_GATE: "V1_NO_GO"\nEXIT_CODE: 1\n===== END FINAL REPORT =====');rc=1
    sys.exit(rc)
