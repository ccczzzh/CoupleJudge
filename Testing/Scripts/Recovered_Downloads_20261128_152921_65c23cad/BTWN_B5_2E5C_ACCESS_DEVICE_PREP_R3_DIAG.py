"""Diagnostic only. Inherits verified E5C READ ONLY precheck. No device JS or tokens.
Reports only source expressions, schema metadata, match counts, and origin hashes.
"""
import ast, contextlib, hashlib, importlib.util, inspect, io, json, re, sys, textwrap, uuid
from pathlib import Path
from datetime import datetime
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
PRE='BTWN_B5_2E5C_ACCESS_API_PRECHECK_R2.py'
PRE_SHA='54ecb3a4d7e40cf1d56ae1f31e44123e5ffcf3abffdb09edd5d098ab8274bfc9'
SOURCE='BTWN_B5_2E5B_20261127_202411_ec0a2a77.py'
SOURCE_SHA='f50e062598a5a02617ecf0c7665aee6066586bac632254b058d61ff820bdf95f'
EXPECTED='https://zhengismworkpc.tail8cb30a.ts.net:8444'
ORIGIN_RE=re.compile(r'(?i)(?:https?://)?[a-z0-9][a-z0-9.-]*\.ts\.net(?::[0-9]{1,5})?')
REPORT={}
def sha(b):return hashlib.sha256(b).hexdigest()
def need(ok,code):
    if not ok:raise RuntimeError(code)
def safe_expr(node):
    # Report code structure, never arbitrary string literal values.
    class Redact(ast.NodeTransformer):
        def visit_Constant(self,n):
            if isinstance(n.value,str) and n.value not in ('utf-8','utf8','ascii','case_key','id','case_id','decision_id','', '-', ':'):
                return ast.copy_location(ast.Constant('<literal-redacted>'),n)
            if isinstance(n.value,bytes):return ast.copy_location(ast.Constant('<bytes-redacted>'),n)
            return n
    import copy
    return ast.unparse(Redact().visit(copy.deepcopy(node)))[:350]
def source_contract(probe):
    tree=ast.parse(probe); expr=[]; helpers=[]; selects=[]
    for n in ast.walk(tree):
        if isinstance(n,ast.Dict):
            for k,v in zip(n.keys,n.values):
                if isinstance(k,ast.Constant) and k.value=='case_key':expr.append(safe_expr(v))
        if isinstance(n,ast.keyword) and n.arg=='case_key':expr.append(safe_expr(n.value))
        if isinstance(n,ast.FunctionDef) and any(isinstance(x,ast.Attribute) and x.attr=='sha256' for x in ast.walk(n)):
            for x in n.body:
                if isinstance(x,ast.Return):helpers.append({'name':n.name,'expression':safe_expr(x.value)})
        if isinstance(n,ast.Constant) and isinstance(n.value,str) and re.search(r'\bSELECT\b.*\bFROM\s+`?decisions\b',n.value,re.I|re.S):
            # Restrict to identifier-only select projection; no literals or WHERE values.
            v=re.search(r'\bSELECT\s+([\w`.,*\s]+?)\s+FROM\s+`?decisions\b',n.value,re.I|re.S)
            if v:selects.append(' '.join(v.group(1).split())[:250])
    return dict(case_key_expressions=sorted(set(expr)),hash_helpers=helpers,decision_select_projections=sorted(set(selects)))
PROBE=r'''
try:
    import uuid as diag_uuid
    def diag_hash(b):return hashlib.sha256(b).hexdigest()
    def diag_variants(v):
        s=str(v); out={'str_utf8':s.encode(),'strip_utf8':s.strip().encode(),'lower_utf8':s.lower().encode(),'upper_utf8':s.upper().encode(),'json_string_utf8':json.dumps(s,ensure_ascii=True).encode()}
        if isinstance(v,(bytes,bytearray)):
            out['bytes_raw']=bytes(v);out['bytes_hex']=bytes(v).hex().encode()
            try:out['bytes_decoded_utf8']=bytes(v).decode().encode()
            except UnicodeError:pass
        try:
            u=diag_uuid.UUID(s) if not isinstance(v,(bytes,bytearray)) else diag_uuid.UUID(bytes=bytes(v)) if len(v)==16 else diag_uuid.UUID(bytes(v).decode())
            out.update(uuid_canonical=str(u).encode(),uuid_hex=u.hex.encode(),uuid_bytes=u.bytes)
        except (ValueError,TypeError,AttributeError,UnicodeError):pass
        return out
    q.execute('SELECT * FROM decisions WHERE couple_id=%s',(cid,));diag_cols=[x[0] for x in q.description];diag_rows=q.fetchall()
    diag_expected=set(__HASHES__);diag_columns=[]
    for i,col in enumerate(diag_cols):
        vals=[z[i] for z in diag_rows];variants=[diag_variants(v) for v in vals];common=set.intersection(*(set(x) for x in variants)) if variants else set();matches={}
        for kind in sorted(common):
            h=[diag_hash(x[kind]) for x in variants];matches[kind]=sum(x in diag_expected for x in h)
        diag_columns.append(dict(column=col,types=sorted({type(v).__name__ for v in vals}),lengths=sorted({len(str(v)) for v in vals}),uuid_parse_count=sum('uuid_canonical' in x for x in variants),full_set_matches=[k for k in sorted(common) if len(variants)==2 and {diag_hash(x[k]) for x in variants}==diag_expected],nonzero_matches={k:v for k,v in matches.items() if v}))
    diag_primary=[];diag_pk_status='PASS'
    try:
        q.execute("SHOW INDEX FROM decisions WHERE Key_name = 'PRIMARY'");diag_desc=[x[0].lower() for x in q.description];diag_primary=[str(z[diag_desc.index('column_name')]) for z in q.fetchall()]
    except Exception as ex:diag_pk_status=type(ex).__name__
    pending['__DEVICE_R3_DIAG__']=dict(status='PASS',row_count=len(diag_rows),expected_hash_count=len(diag_expected),primary_key_columns=diag_primary,primary_key_status=diag_pk_status,columns=diag_columns)
except Exception as ex:
    errno=getattr(ex,'errno',None);args=getattr(ex,'args',());errno=errno if type(errno) is int else args[0] if args and type(args[0]) is int else None
    pending['__DEVICE_R3_DIAG__']=dict(status='QUERY_FAILED',error_type=type(ex).__name__,error_number=errno)
'''
def insert_probe(probe, hashes):
    need(len(hashes)==2 and len(set(hashes))==2 and all(re.fullmatch('[a-f0-9]{64}',h) for h in hashes),'CASE_GATE_HASH_FORMAT')
    lines=probe.splitlines(keepends=True);hits=[i for i,l in enumerate(lines) if "pending['__E5C_DB__']=dict(" in l];need(len(hits)==1,'PROBE_ANCHOR')
    i=hits[0];ind=lines[i][:len(lines[i])-len(lines[i].lstrip())];lines.insert(i,textwrap.indent(PROBE.replace('__HASHES__',repr(sorted(hashes))),ind));result=''.join(lines);compile(result,'r3_diag','exec');return result

def origin_hits(raw):
    found=[]
    for m in ORIGIN_RE.finditer(raw):
        value=m.group(0).lower();host=value.split('://')[-1];parts=host.rsplit(':',1);port=int(parts[1]) if len(parts)==2 and parts[1].isdigit() else None
        found.append(dict(origin_sha256=sha(value.encode()),host_sha256=sha(parts[0].encode()),scheme=value.split('://')[0] if '://' in value else None,port=port,exact_r2_origin=value==EXPECTED,host_matches_r2=parts[0]==EXPECTED.split('://')[1].split(':')[0]))
    return list({json.dumps(z,sort_keys=True):z for z in found}.values())
def scan_roots(roots):
    out={};allowed={'.ts','.tsx','.js','.jsx','.json','.env','.html','.wxml','.wxss','.mjs','.cjs','.map'}
    for label,root in roots.items():
        if not isinstance(root,Path) or not root.is_dir():out[label]={'available':False};continue
        hits=[];count=0;skips=0
        for p in sorted(root.rglob('*')):
            rel=p.relative_to(root)
            if any(x in ('node_modules','.git','__pycache__') for x in rel.parts) or not p.is_file() or p.is_symlink():continue
            if p.suffix.lower() not in allowed and not p.name.startswith('.env'):continue
            if count>=3000:skips+=1;continue
            if p.stat().st_size>20_000_000:skips+=1;continue
            count+=1
            matches=origin_hits(p.read_text(encoding='utf-8',errors='replace'))
            if matches:hits.append({'file':str(rel),'matches':matches})
        out[label]={'available':True,'files_scanned':count,'files_skipped_limit':skips,'matches':hits[:50],'matches_truncated':len(hits)>50}
    return out

def selftest():
    ids=['a'*32,'b'*32];h=[sha(x.encode()) for x in ids]
    class Cursor:
        description=[]
        def execute(self,s,args=None):self.description=[('case_id',)] if s.startswith('SELECT') else [('Column_name',)];self.rows=[(x,) for x in ids] if s.startswith('SELECT') else [('case_id',)]
        def fetchall(self):return self.rows
    ns={'q':Cursor(),'cid':'mock','pending':{},'hashlib':hashlib,'json':json};exec(PROBE.replace('__HASHES__',repr(h)),ns);d=ns['pending']['__DEVICE_R3_DIAG__'];need(d['status']=='PASS' and d['primary_key_columns']==['case_id'] and 'str_utf8' in d['columns'][0]['full_set_matches'],'MOCK_HASH')
    need('a'*32 not in json.dumps(d),'RAW_ID_LEAK');need(source_contract("x={'case_key':hashlib.sha256(str(row[0]).encode()).hexdigest()}\nq.execute('SELECT case_id FROM decisions WHERE couple_id=%s')")['case_key_expressions']==['hashlib.sha256(str(row[0]).encode()).hexdigest()'],'HASH_EXPRESSION')
    need(origin_hits(EXPECTED)[0]['exact_r2_origin'] and EXPECTED not in json.dumps(origin_hits(EXPECTED)),'ORIGIN_REDACTION');need(not origin_hits('https://example.com'),'ORIGIN_FILTER');print('SELF_TEST PASS: 5 checks');return 0

def main():
    if '--self-test' in sys.argv:return selftest()
    previous=Path(__file__).resolve().with_name(PRE);need(previous.is_file() and sha(previous.read_bytes())==PRE_SHA,'PRECHECK_R2_FILE_OR_HASH_MISMATCH')
    source=ROOT/'Development'/'Patches'/SOURCE;need(source.is_file() and sha(source.read_bytes())==SOURCE_SHA,'ORIGINAL_SOURCE_HASH_MISMATCH')
    spec=importlib.util.spec_from_file_location('e5c_precheck_verified',previous);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    b,g,r=m.evidence(ROOT); original_build=m.build_probe; original_extract=m.extract; original_access=m.access_precheck
    # Precheck self-test uses synthetic probes; run it unchanged before attaching diagnostic hooks.
    tests=m.selftest();m.selftest=lambda:dict(tests)
    captured=[]
    def build(probe):
        REPORT['CASE_HASH_SOURCE_CONTRACT']=source_contract(probe)
        return insert_probe(original_build(probe),g['case_keys'])
    def extract(v):
        d=v['pending_checks'].pop('__DEVICE_R3_DIAG__',None);captured.append(d)
        return original_extract(v)
    def access(stage,root,http):
        frame=inspect.currentframe().f_back
        try:
            ctx=frame.f_locals;frozen=ctx.get('frozen');project=ctx.get('project');frontend=stage/'frontend'
            REPORT['ORIGIN_SCAN']=scan_roots({'stage_frontend':frontend,'frozen_payload':frozen if isinstance(frozen,Path) else None,'device_import_dist':project/'dist' if isinstance(project,Path) else None})
            REPORT['ORIGINAL_RUNNER_ORIGINS']=origin_hits(source.read_text(encoding='utf-8-sig'))
            auth=frontend/'src'/'services'/'auth-session.ts';REPORT['AUTH_SOURCE_EXISTS']=auth.is_file();REPORT['AUTH_SOURCE_SHA256']=sha(auth.read_bytes()) if auth.is_file() else None
        finally:del frame
        return original_access(stage,root,http)
    m.build_probe=build;m.extract=extract;m.access_precheck=access
    print('[##----------------------------] 8% | Inspecting frozen hash contract and verified test environment',flush=True)
    argv=sys.argv[:];sys.argv=[str(previous),str(ROOT)];buf=io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):rc=m.main()
    finally:sys.argv=argv
    allow={'STATUS','E5C_DB_CORE_GATE','ACCESS_PREFLIGHT_GATE','DB_PROJECTION_STABLE','EXIT_CODE','FAILED_DB_CHECKS'};summary={}
    for line in buf.getvalue().splitlines():
        k,sep,val=line.partition(': ')
        if sep and k in allow:
            try:summary[k]=json.loads(val)
            except ValueError:pass
    REPORT.update(INHERITED_REPORT=summary,INHERITED_EXIT_CODE=rc,CASE_SCHEMA_DIAGNOSTIC=captured[0] if captured else None,CASE_DIAGNOSTIC_STABLE=len(captured)>=2 and all(x==captured[0] for x in captured))
    need(rc==0,'INHERITED_PREFLIGHT_FAILED');need(REPORT['CASE_DIAGNOSTIC_STABLE'] and isinstance(captured[0],dict) and captured[0].get('status')=='PASS','DIAGNOSTIC_QUERY_NOT_STABLE_OR_FAILED');need('ORIGIN_SCAN' in REPORT,'ORIGIN_SCAN_NOT_REACHED')
    REPORT['STATUS']='PASS';return 0

if __name__=='__main__':
    if '--self-test' in sys.argv:sys.exit(main())
    try:rc=main()
    except Exception as ex:
        rc=1;REPORT.update(STATUS='FAIL',ERROR_TYPE=type(ex).__name__,ERROR=str(ex) if re.fullmatch('[A-Z0-9_]{3,100}',str(ex)) else 'DETAIL_REDACTED')
    REPORT.update(DIAGNOSTIC_ONLY='YES',DEVICE_PREP_GATE='NOT_FINALIZED',AUTHENTICATED_A_B_API_ACCESS='NOT_TESTED',FORMAL_E5C_GATE_CREATED='NO',RELEASE_GATE='V1_NO_GO',EXIT_CODE=rc)
    try:
        if ROOT.is_dir() and (ROOT/'Testing'/'Runs').is_dir():
            out=ROOT/'Testing'/'Runs'/('B5_2E5C_ACCESS_DEVICE_PREP_R3_DIAG_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(exist_ok=False);REPORT['EVIDENCE_PATH']=str(out);(out/'RESULTS.json').write_text(json.dumps(REPORT,indent=2),encoding='utf-8')
    except Exception:REPORT['EVIDENCE_SAVE']='FAIL'
    print('===== B5.2E5C-ACCESS-DEVICE-PREP-R3-DIAG FINAL REPORT =====')
    for k,v in REPORT.items():print(k+': '+json.dumps(v,ensure_ascii=True))
    print('===== END FINAL REPORT =====');sys.exit(rc)
