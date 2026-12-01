"""Inspect the verified B5 frozen candidate's unbound GET contract. No credentials or device IDs collected; no authenticated requests or application changes."""
import contextlib, hashlib, importlib.util, io, json, re, sys, uuid
from datetime import datetime
from pathlib import Path
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
PRE='BTWN_B5_2E5C_ACCESS_API_PRECHECK_R2.py'
SHA='54ecb3a4d7e40cf1d56ae1f31e44123e5ffcf3abffdb09edd5d098ab8274bfc9'
R4='B5_2E5C_ACCESS_DEVICE_PREP_R4_20261127_212517_4c49fd01'
D5C='BTWN_B5_2D5C_R2_20261127_185904_47892f23.py'

def require(ok,code):
    if not ok: raise RuntimeError(code)
def digest(b):return hashlib.sha256(b).hexdigest()
# Source code excerpts only from frozen app/client; exclude auth-secret lines and private URLs.
SENSITIVE=re.compile(r'(?i)password|passwd|secret|access[_-]?token|refresh[_-]?token|token_hash|openid|unionid|authorization|credential|api[_-]?key|database_url|cookie|https?://|[a-f0-9]{32,}|\b[A-Za-z0-9_-]{43,}\b')
INTEREST=re.compile(r'(?i)unbound|expected[_-]?user|expectedUser|negotiat|couples/me|\b204\b|\b404\b|x-cj-|x-btwn-|noRelationMetadata')
HEADER=re.compile(r'(?i)\b(?:x-[a-z][a-z0-9-]{2,70}|accept(?:-version)?|prefer)\b')
def excerpt(p,stage):
    raw=p.read_bytes();lines=raw.decode('utf-8-sig').splitlines();hits={i for i,l in enumerate(lines) if INTEREST.search(l)}
    sel=sorted({j for i in hits for j in range(max(0,i-1),min(len(lines),i+2))})
    rows=[{'line':i+1,'source':lines[i].strip()} for i in sel if len(lines[i])<=260 and not SENSITIVE.search(lines[i]) and lines[i].strip()]
    return {'file':p.relative_to(stage).as_posix(),'sha256':digest(raw),'matching_lines':len(hits),'excerpts':rows[:65],'truncated':len(rows)>65}
def collect(stage,root):
    paths=[stage/'frontend/src/services/api-client.ts',stage/'frontend/src/services/couple-api.ts',stage/'frontend/src/services/relationship-privacy.ts',stage/'backend/app/main.py']
    app=stage/'backend/app'
    for p in sorted(app.rglob('*.py')):
        if p in paths:continue
        raw=p.read_bytes();s=raw.decode('utf-8-sig')
        if re.search(r'(?i)unbound|expected[_-]?user|negotiat|couples/me',s) and ('204' in s or '404' in s or 'header' in s.lower()):paths.append(p)
    require(paths[0].is_file() and app.is_dir(),'FROZEN_SOURCE_MISSING')
    all_rows=[excerpt(p,stage) for p in paths if p.is_file()]
    # For historical runners, no raw lines: report only literal header names, statuses and line numbers.
    d=root/'Development/Patches'/D5C
    hints=[]
    if d.is_file():
        for i,l in enumerate(d.read_text(encoding='utf-8-sig').splitlines(),1):
            if INTEREST.search(l):
                headers=sorted(set(x.lower() for x in HEADER.findall(l)))
                codes=sorted(set(int(x) for x in re.findall(r'\b(?:200|204|400|401|403|404|409|422)\b',l)))
                if headers or 'couples/me' in l or 'unbound' in l.lower():hints.append({'line':i,'headers':headers,'statuses':codes,'mentions_me':'couples/me' in l,'mentions_unbound':'unbound' in l.lower()})
    return {'frozen_sources':all_rows,'d5c_runner_found':d.is_file(),'d5c_hints':hints[:80],'d5c_hints_truncated':len(hints)>80,'scope':'STATIC_SOURCE_ONLY_NOT_AUTHENTICATED_TEST'}
def summary(s):
    allow={'STATUS','FAILED_STAGE','E5C_DB_CORE_GATE','ACCESS_PREFLIGHT_GATE','DB_PROJECTION_STABLE','FAILED_DB_CHECKS','EXIT_CODE'};out={}
    for l in s.splitlines():
        k,sep,v=l.partition(': ')
        if k not in allow or not sep:continue
        try: x=json.loads(v)
        except ValueError:continue
        if type(x)==int or isinstance(x,str) and re.fullmatch(r'[A-Za-z0-9 _./-]{1,120}',x) or isinstance(x,list) and all(isinstance(z,str) and re.fullmatch(r'[A-Z0-9_]{1,120}',z) for z in x):out[k]=x
    return out

def main():
    if '--self-test' in sys.argv:
        assert INTEREST.search('if r.statusCode === 204') and INTEREST.search('expectedUser') and SENSITIVE.search('Authorization: Bearer fake')
        assert summary('STATUS: "PASS"\nEXIT_CODE: 0\nPRIVATE: "x"')=={'STATUS':'PASS','EXIT_CODE':0}
        print('SELF_TEST PASS');return 0
    pre=Path(__file__).resolve().with_name(PRE);require(pre.is_file() and digest(pre.read_bytes())==SHA,'PRECHECK_SHA_MISMATCH')
    r=json.loads((ROOT/'Testing/Runs'/R4/'RESULTS.json').read_bytes());require(all(r.get(k)==v for k,v in {'STATUS':'PASS','DEVICE_PREP_GATE':'PASS','ORIGIN_MATCH':'PASS','OLD_CASE_HASH_MATCH':'PASS','DB_WRITES':'NO','EXIT_CODE':0}.items()),'R4_EVIDENCE_NOT_PASS')
    spec=importlib.util.spec_from_file_location('e5c_verified',pre);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    orig=m.access_precheck;capture={}
    def hook(stage,root,http):
        if Path(root).resolve()==ROOT.resolve():
            try:capture.update(collect(stage,root))
            except Exception as exc:capture['collection_error']=type(exc).__name__
        return orig(stage,root,http)
    m.access_precheck=hook
    print('[###---------------------------] 10% | Inspecting exact frozen unbound response contract',flush=True)
    buf=io.StringIO();old=sys.argv[:];sys.argv=[str(pre),str(ROOT)]
    try:
        with contextlib.redirect_stdout(buf):rc=m.main()
    finally:sys.argv=old
    inherited=summary(buf.getvalue());ok=rc==0 and inherited.get('STATUS')=='PASS' and inherited.get('DB_PROJECTION_STABLE')=='PASS' and bool(capture.get('frozen_sources')) and 'collection_error' not in capture
    report={'STATUS':'PASS' if ok else 'FAIL','DIAGNOSTIC_ONLY':'YES','INHERITED_REPORT':inherited,'INHERITED_EXIT_CODE':rc,'CONTRACT_SOURCE':capture,'AUTHENTICATED_A_STATUS':'CONTROL_404_FAIL','OTHER_AUTHENTICATED_GETS':'NOT_TESTED','DB_WRITES':'NO','FORMAL_E5C_GATE_CREATED':'NO','RELEASE_GATE':'V1_NO_GO','EXIT_CODE':0 if ok else 1}
    out=ROOT/'Testing/Runs'/('B5_2E5C_ACCESS_CONTRACT_DIAG_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True,exist_ok=False);report['EVIDENCE_PATH']=str(out);(out/'RESULTS.json').write_text(json.dumps(report,ensure_ascii=True,indent=2),encoding='utf-8')
    print('[##############################] 100% | Contract diagnostic finished',flush=True);print('===== B5.2E5C-ACCESS-CONTRACT-DIAG FINAL REPORT =====')
    for k,v in report.items():print(k+': '+json.dumps(v,ensure_ascii=True))
    print('===== END FINAL REPORT =====');return report['EXIT_CODE']
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        print('===== B5.2E5C-ACCESS-CONTRACT-DIAG FINAL REPORT =====');print('STATUS: "FAIL"');print('ERROR_TYPE: '+type(e).__name__);print('ERROR: '+(str(e) if re.fullmatch(r'[A-Z0-9_]{3,100}',str(e)) else 'DETAIL_REDACTED'));print('FORMAL_E5C_GATE_CREATED: "NO"\nRELEASE_GATE: "V1_NO_GO"\nEXIT_CODE: 1\n===== END FINAL REPORT =====');sys.exit(1)
