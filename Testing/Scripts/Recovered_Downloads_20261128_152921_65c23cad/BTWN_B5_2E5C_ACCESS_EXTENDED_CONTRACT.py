"""Read-only post A/B R5 core GET contract audit. No real account requests or credentials.
Captures only pinned frozen source excerpts and safe inherited evidence; no release gate.
"""
import ast, contextlib, hashlib, importlib.util, io, json, re, sys, uuid
from pathlib import Path
from datetime import datetime
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
PRE='BTWN_B5_2E5C_ACCESS_API_PRECHECK_R2.py'
PRE_SHA='54ecb3a4d7e40cf1d56ae1f31e44123e5ffcf3abffdb09edd5d098ab8274bfc9'
R5='B5_2E5C_ACCESS_DEVICE_PREP_R5_20261127_213329_90b0c849'
FILES={
 'backend/app/services/g01_couple_me_safe_send_candidate.py':'da09b42ee05c9aefd118db3843d98ff6539856db151addd67f01cf4e3012c75e',
 'backend/app/services/g01_private_get_registry_candidate.py':'82e8cc04fba40f202e1cde53be0d5a6d1ff5c6830c0413ad8d9e831e8d2eb79e',
 'frontend/src/services/api-client.ts':'701e3af5d04267b40df49e4a2c8b89f0e6791366cf11745219d31a5e8c3180f2',
}
FUNC={'expected_user_header','expected_actor_matches','probe_header','_forward','__call__','_deliver_unbound','deny','route_for'}
# No raw credentials/URLs/identifiers, even if accidentally present in source.
SECRET=re.compile(r'https?://|(?i:[0-9a-f]{32,}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})|[\'"][A-Za-z0-9_-]{40,}[\'"]|(?i:(?:password|secret|api_key|access_token|token_hash)\s*=\s*[\'"][^\'"]+[\'"])')
def need(v,c):
    if not v:raise RuntimeError(c)
def sha(b):return hashlib.sha256(b).hexdigest()
def safe_line(s):
    return '[REDACTED_SOURCE_LINE]' if SECRET.search(s) or len(s)>600 else s

def extract(stage):
    result={}
    for name,expected in FILES.items():
        raw=(stage/name).read_bytes();need(sha(raw)==expected,'FROZEN_CONTRACT_SHA_MISMATCH')
        source=raw.decode('utf-8-sig');lines=source.splitlines();sel=set();functions=[]
        if name.endswith('g01_private_get_registry_candidate.py'):
            # Complete registry incl path patterns and actual dispatch, not just decorator hints.
            ast.parse(source);need(len(lines)<=220,'REGISTRY_SOURCE_TOO_LONG');sel.update(range(len(lines)))
        elif name.endswith('.py'):
            tree=ast.parse(source)
            for n in ast.walk(tree):
                if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in FUNC:
                    functions.append(n.name);sel.update(range(n.lineno-1,n.end_lineno))
            need({'expected_user_header','expected_actor_matches','_forward','__call__'}.issubset(functions),'GUARD_FUNCTIONS_MISSING')
            # Include module-level denial/response constants and helper references if present.
            for i,l in enumerate(lines):
                if re.search(r'\b(?:404|401|422|Unavailable|no-store|JSONResponse|expected_actor_matches)\b',l):sel.update(range(max(0,i-1),min(len(lines),i+2)))
        else:
            for i,l in enumerate(lines):
                if re.search(r'(?i)expected.user|relationship.probe|unboundHeader|statusCode === 204|Authorization',l):sel.update(range(max(0,i-2),min(len(lines),i+3)))
            need(bool(sel),'CLIENT_HEADER_CONTRACT_MISSING')
        result[name]={'sha256':expected,'functions':sorted(set(functions)),'lines':[{'n':i+1,'source':safe_line(lines[i])} for i in sorted(sel)]}
    return result

def summary(s):
    out={};allowed={'STATUS','EXIT_CODE','E5C_DB_CORE_GATE','ACCESS_PREFLIGHT_GATE','DB_PROJECTION_STABLE','FAILED_DB_CHECKS','CONTAINERS_UNCHANGED','SERVE_UNCHANGED'}
    for l in s.splitlines():
        k,sep,v=l.partition(': ')
        if k not in allowed or not sep:continue
        try:x=json.loads(v)
        except ValueError:continue
        if type(x)is int or isinstance(x,str) and re.fullmatch(r'[A-Z0-9_ /.-]{1,100}',x) or isinstance(x,list) and all(isinstance(y,str) and re.fullmatch(r'[A-Z0-9_]{1,100}',y) for y in x):out[k]=x
    return out

def main():
    if '--self-test' in sys.argv:
        assert safe_line('return 404')=='return 404'
        assert safe_line('url="https://private.example"')=='[REDACTED_SOURCE_LINE]'
        assert safe_line('token="'+'a'*43+'"')=='[REDACTED_SOURCE_LINE]'
        assert summary('STATUS: "PASS"\nEXIT_CODE: 0\nRAW: "secret"')=={'STATUS':'PASS','EXIT_CODE':0}
        print('SELF_TEST PASS: 4');return 0
    pre=Path(__file__).resolve().with_name(PRE);need(pre.is_file() and sha(pre.read_bytes())==PRE_SHA,'PRECHECK_SHA_MISMATCH')
    r=json.loads((ROOT/'Testing/Runs'/R5/'RESULTS.json').read_bytes());need(all(r.get(k)==v for k,v in {'STATUS':'PASS','DEVICE_PREP_GATE':'PASS','PROBE_CONTRACT_SOURCE':'PASS','OLD_CASE_HASH_MATCH':'PASS','ORIGIN_MATCH':'PASS','DB_WRITES':'NO','EXIT_CODE':0}.items()),'R5_PREDECESSOR_NOT_PASS')
    spec=importlib.util.spec_from_file_location('verified_e5c_precheck',pre);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    original=m.access_precheck;capture={}
    def hook(stage,root,http):
        if Path(root).resolve()==ROOT.resolve():
            try:capture['source']=extract(stage)
            except Exception as e:capture['error']=str(e) if re.fullmatch(r'[A-Z0-9_]{3,100}',str(e)) else type(e).__name__
        return original(stage,root,http)
    m.access_precheck=hook
    print('[###---------------------------] 10% | Inspecting exact frozen GET and identity contracts',flush=True)
    old=sys.argv[:];sys.argv=[str(pre),str(ROOT)];buf=io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):rc=m.main()
    finally:sys.argv=old
    inherited=summary(buf.getvalue());ok=rc==0 and inherited.get('STATUS')=='PASS' and inherited.get('DB_PROJECTION_STABLE')=='PASS' and len(capture.get('source',{}))==len(FILES) and 'error' not in capture
    report={'STATUS':'PASS' if ok else 'FAIL','DIAGNOSTIC_ONLY':'YES','INHERITED_REPORT':inherited,'INHERITED_EXIT_CODE':rc,'FROZEN_CONTRACT':capture,'AUTHENTICATED_EXTENDED_GETS':'NOT_TESTED','REAL_AUTHENTICATED_REQUESTS':0,'DB_WRITES':'NO','FORMAL_E5C_GATE_CREATED':'NO','RELEASE_GATE':'V1_NO_GO','EXIT_CODE':0 if ok else 1}
    out=ROOT/'Testing/Runs'/('B5_2E5C_ACCESS_EXTENDED_CONTRACT_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True,exist_ok=False);report['EVIDENCE_PATH']=str(out);(out/'RESULTS.json').write_text(json.dumps(report,ensure_ascii=True,indent=2),encoding='utf-8')
    print('[##############################] 100% | Contract audit finished',flush=True)
    print('===== B5.2E5C-ACCESS-EXTENDED-CONTRACT FINAL REPORT =====')
    for k,v in report.items():print(k+': '+json.dumps(v,ensure_ascii=True))
    print('===== END FINAL REPORT =====');return report['EXIT_CODE']
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        print('===== B5.2E5C-ACCESS-EXTENDED-CONTRACT FINAL REPORT =====\nSTATUS: "FAIL"');print('ERROR_TYPE: '+type(e).__name__);print('ERROR: '+(str(e) if re.fullmatch(r'[A-Z0-9_]{3,100}',str(e)) else 'DETAIL_REDACTED'));print('FORMAL_E5C_GATE_CREATED: "NO"\nRELEASE_GATE: "V1_NO_GO"\nEXIT_CODE: 1\n===== END FINAL REPORT =====');sys.exit(1)
