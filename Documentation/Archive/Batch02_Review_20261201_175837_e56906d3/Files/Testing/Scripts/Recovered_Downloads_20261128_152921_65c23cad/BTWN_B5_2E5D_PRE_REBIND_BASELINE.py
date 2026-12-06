"""E5D pre-rebind baseline. Extends the verified R2 read-only witness in memory.
No database writes, no login, no app changes; only the inherited anonymous GET checks.
"""
import ast, contextlib, copy, hashlib, importlib.util, io, json, re, sys, textwrap, uuid
from datetime import datetime
from pathlib import Path
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
PRECHECK='BTWN_B5_2E5C_ACCESS_API_PRECHECK_R2.py'
PRECHECK_SHA='54ecb3a4d7e40cf1d56ae1f31e44123e5ffcf3abffdb09edd5d098ab8274bfc9'
GATE_RUN='B5_2E5C_FINAL_GATE_20261127_215710_87f88d75'
GATE_SHA='4f19dc8a88b5a124d02f02b1ad108705c57af3a18c2d3e5d1d00fd9dc28132c8'
PRE_RUN='B5_2E5C_ACCESS_API_PRECHECK_R2_20261127_215916_87a18d3f'
FINAL_RUN='B5_2E5C_ACCESS_API_PRECHECK_R2_20261127_214952_5d57585a'
FINAL_SHA='713321f528e94ce8b8a19cdac5f059f0ccddcf510683c7521d8a63c8ccbab287'
TABLES=('auth_sessions','compromise_records','couple_invites','couple_lifecycle_events','couple_operation_idempotency','couple_unlink_requests','couples','current_couple_memberships','decision_constraints','decisions','notifications','outcome_review_archives','outcome_reviews','outcome_revisions','users')
KEY='__E5D_PRE_REBIND__'

def need(ok,code):
    if not ok: raise RuntimeError(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=True,indent=2)+'\n').encode()
def digest(x):return sha(enc(x))
def is_sha(x):return isinstance(x,str) and re.fullmatch('[0-9a-f]{64}',x) is not None
def read(path,expected=None):
    raw=path.read_bytes()
    if expected:need(sha(raw)==expected,'SOURCE_HASH_MISMATCH')
    return json.loads(raw),sha(raw)
def verify_report(r):
    flags={'STATUS':'PASS','E5C_DB_CORE_GATE':'PASS','ACCESS_PREFLIGHT_GATE':'PASS','DB_PROJECTION_STABLE':'PASS','CONTAINERS_UNCHANGED':'PASS','SERVE_UNCHANGED':'PASS','EXACT_TERMINAL_LEDGER_CONTRACT':'PASS','DB_WRITES':'NO','PRODUCTION_ACCESS':'NO','RELEASE_GATE':'V1_NO_GO','EXIT_CODE':0,'FAILED_DB_CHECKS':[],'D1_SOURCE':'140/140 PASS','FROZEN_PAYLOAD':'56/56 PASS','D5C_CONTRACTS':'109/109 PASS','RUNNING_APP_SOURCE':'73/73 PASS'}
    need(all(r.get(k)==v for k,v in flags.items()),'PRECHECK_FLAGS_MISMATCH')
    checks=r.get('E5C_DB_CHECKS',{});need(len(checks)==29 and all(x is True for x in checks.values()),'PRECHECK_29_NOT_PASS')
    d=r['UNLINK_DIAGNOSTIC'];need(d['couple']['status']=='unlinked' and d['couple']['unlink_method']=='mutual' and d['couple']['same_partners'] is True and d['bound_flags']==d['member_counts']==d['live_relation_counts']==[0,0] and d['couple_member_count']==0,'NOT_UNBOUND')
    need(r['SESSION_COUNTS']=={k:dict(total=5,active=1,revoked=4,expired_unrevoked=0) for k in ('A','B')},'SESSION_BASELINE_MISMATCH')

def verified_inputs(runs):
    gate,gh=read(runs/GATE_RUN/'B5_2E5C_GATE.json',GATE_SHA)
    need(gate.get('status')=='PASS' and gate.get('scope')=='B5.2E5C_MUTUAL_UNLINK_ACCEPTANCE_WITH_EXPLICIT_LIMITS' and gate.get('release_gate')=='V1_NO_GO' and gate.get('recorded_final_preservation')=='PASS','GATE_SCOPE_MISMATCH')
    final,fh=read(runs/FINAL_RUN/'RESULTS.json',FINAL_SHA)
    pre,ph=read(runs/PRE_RUN/'RESULTS.json')
    verify_report(final);verify_report(pre)
    for k in ('UNLINK_DIAGNOSTIC','SESSION_COUNTS','GLOBAL_DELTAS_FROM_E5B','E5C_DB_CHECKS','E5C_DB_PREDECESSOR_SHA256','E5B_GATE_SHA256'):
        need(pre[k]==final[k],'REPORTED_BASELINE_DRIFT_'+k)
    return {'gate':gh,'final_preservation':fh,'precheck':ph},pre

# Added inside the already verified START TRANSACTION READ ONLY witness.
# Use the identical row serialization as E5C; raw data never leaves the DB subprocess.
EXTRA=r'''
d5_tables=__TABLES__
d5_case_keys=__CASE_KEYS__
q.execute('SELECT case_id FROM decisions WHERE couple_id=%s',(cid,))
d5_cases=[z[0] for z in q.fetchall()]
assert len(d5_cases)==2 and sorted(c_key(z) for z in d5_cases)==d5_case_keys
assert len(uids)==2 and len(set(uids))==2
d5_result={'old_relation_key':c_key(cid),'user_keys':[c_key(z) for z in uids],'old_case_keys':d5_case_keys,'tables':{}}
for d5_t in d5_tables:
    q.execute('SELECT * FROM `'+d5_t+'`')
    d5_cols=[z[0] for z in q.description];d5_rows=q.fetchall()
    assert len(set(d5_cols))==len(d5_cols)
    d5_all=sorted(c_hash(s) for s in c_strings(d5_rows))
    d5_scopes={}
    if 'couple_id' in d5_cols:
        d5_i=d5_cols.index('couple_id');d5_scopes['old_relation']=sorted(c_hash(s) for s in c_strings([z for z in d5_rows if z[d5_i]==cid]))
    if 'case_id' in d5_cols:
        d5_i=d5_cols.index('case_id');d5_scopes['old_cases']=sorted(c_hash(s) for s in c_strings([z for z in d5_rows if z[d5_i] in d5_cases]))
    if 'user_id' in d5_cols:
        d5_i=d5_cols.index('user_id');d5_scopes['test_users']=sorted(c_hash(s) for s in c_strings([z for z in d5_rows if z[d5_i] in uids]))
    d5_result['tables'][d5_t]={'columns':d5_cols,'count':len(d5_rows),'row_sha256':d5_all,'scoped_row_sha256':d5_scopes,'table_fingerprint':c_hash(json.dumps(c_strings(d5_rows)))}
pending['__E5D_PRE_REBIND__']=d5_result
'''
def augment(probe,case_keys):
    need('START TRANSACTION READ ONLY' in probe,'READ_ONLY_ANCHOR_MISSING')
    need(len(case_keys)==2 and len(set(case_keys))==2 and all(is_sha(z) for z in case_keys),'CASE_KEYS_INVALID')
    lines=probe.splitlines(keepends=True);hits=[i for i,l in enumerate(lines) if "pending['__E5C_DB__']=dict(" in l];need(len(hits)==1,'E5C_PROBE_ANCHOR_MISSING')
    i=hits[0];ind=lines[i][:len(lines[i])-len(lines[i].lstrip())]
    extra=EXTRA.replace('__TABLES__',repr(TABLES)).replace('__CASE_KEYS__',repr(sorted(case_keys)))
    lines.insert(i,textwrap.indent(extra,ind));out=''.join(lines);compile(out,'e5d_readonly_witness','exec');return out

def validate(extra,v,case_keys):
    need(isinstance(extra,dict) and set(extra)=={'old_relation_key','user_keys','old_case_keys','tables'},'E5D_PAYLOAD_INVALID')
    need(is_sha(extra['old_relation_key']) and len(extra['user_keys'])==2 and len(set(extra['user_keys']))==2 and all(is_sha(z) for z in extra['user_keys']) and extra['old_case_keys']==sorted(case_keys),'E5D_SCOPE_INVALID')
    tables=extra['tables'];need(set(tables)==set(v['counts'])==set(TABLES),'TABLE_SET_MISMATCH')
    from collections import Counter
    for t in TABLES:
        x=tables[t];rows=x['row_sha256'];cols=x['columns'];sc=x['scoped_row_sha256']
        need(type(x['count']) is int and x['count']==v['counts'][t]==len(rows) and all(is_sha(z) for z in rows) and rows==sorted(rows),'ROW_COVERAGE_'+t)
        need(isinstance(cols,list) and len(cols)==len(set(cols)) and all(isinstance(z,str) and re.fullmatch('[A-Za-z_][A-Za-z0-9_]*',z) for z in cols),'COLUMN_SCHEMA_'+t)
        expected={a for b,a in [('couple_id','old_relation'),('case_id','old_cases'),('user_id','test_users')] if b in cols}
        need(set(sc)==expected and all(isinstance(rr,list) and rr==sorted(rr) and all(is_sha(z) for z in rr) and not (Counter(rr)-Counter(rows)) for rr in sc.values()),'SCOPED_ROW_COVERAGE_'+t)
        need(is_sha(x['table_fingerprint']),'TABLE_HASH_'+t)
        if t in v['fingerprints']:need(x['table_fingerprint']==v['fingerprints'][t],'INHERITED_FINGERPRINT_'+t)
    need(len(tables['couples']['scoped_row_sha256']['old_relation'])==1 and len(tables['decisions']['scoped_row_sha256']['old_relation'])==2 and len(tables['decisions']['scoped_row_sha256']['old_cases'])==2 and len(tables['current_couple_memberships']['scoped_row_sha256']['old_relation'])==0 and len(tables['users']['scoped_row_sha256']['test_users'])==2,'OLD_SCOPE_COUNTS')
    return {'row_projection':extra,'session_projection_sha256':sha(json.dumps(v['sessions'],sort_keys=True).encode()),'session_counts':v['session_counts'],'accepted_cases_sha256':digest(v['accepted_cases']),'inherited_fingerprints':v['fingerprints'],'terminal_diagnostic':v['e5c']['diagnostic']}

def selftest():
    cases=['a'*64,'b'*64];probe="def f():\n    q.execute('START TRANSACTION READ ONLY')\n    pending['__E5C_DB__']=dict()\n";need(KEY in augment(probe,cases),'SELFTEST_AUGMENT')
    try:augment(probe.replace('READ ONLY','READ WRITE'),cases)
    except RuntimeError:pass
    else:raise RuntimeError('SELFTEST_READONLY_NEGATIVE')
    rows={};counts={};fps={}
    for t in TABLES:
        cols=['id'];sc={};n=0
        if t in ('couples','decisions','current_couple_memberships'):cols+=['couple_id'];n={'couples':1,'decisions':2,'current_couple_memberships':0}[t];sc['old_relation']=['d'*64]*n
        if t=='decisions':cols+=['case_id'];sc['old_cases']=['d'*64]*2
        if t=='users':cols+=['user_id'];n=2;sc['test_users']=['d'*64]*2
        counts[t]=n;fps[t]='e'*64;rows[t]=dict(columns=cols,count=n,row_sha256=['d'*64]*n,scoped_row_sha256=sc,table_fingerprint=fps[t])
    extra=dict(old_relation_key='c'*64,user_keys=['1'*64,'2'*64],old_case_keys=cases,tables=rows)
    v=dict(counts=counts,fingerprints=fps,sessions={},session_counts=[],accepted_cases=[],e5c={'diagnostic':{}})
    validate(extra,v,cases)
    for mutate in (lambda x:x['tables']['decisions']['row_sha256'].pop(),lambda x:x['tables']['couples']['scoped_row_sha256']['old_relation'].append('f'*64),lambda x:x['tables']['users'].update(table_fingerprint='f'*64),lambda x:x.update(old_case_keys=['a'*64,'f'*64])):
        bad=copy.deepcopy(extra);mutate(bad)
        try:validate(bad,v,cases)
        except RuntimeError:pass
        else:raise RuntimeError('SELFTEST_NEGATIVE_ACCEPTED')
    return '7/7 PASS'

def main():
    tests=selftest()
    if '--self-test' in sys.argv:print('SELF_TEST: '+tests);return 0
    runs=ROOT/'Testing'/'Runs';hashes,pre=verified_inputs(runs)
    path=Path(__file__).resolve().with_name(PRECHECK);need(sha(path.read_bytes())==PRECHECK_SHA,'PRECHECK_SCRIPT_HASH_MISMATCH')
    spec=importlib.util.spec_from_file_location('e5d_verified_precheck',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    _,g,_=m.evidence(ROOT);case_keys=sorted(g['case_keys']);base_tests=m.selftest();m.selftest=lambda:dict(base_tests)
    ob,oe=m.build_probe,m.extract;captures=[]
    m.build_probe=lambda probe:augment(ob(probe),case_keys)
    def extract(v):
        extra=v['pending_checks'].pop(KEY,None);v=oe(v);captures.append(validate(extra,v,case_keys));return v
    m.extract=extract
    print('[######------------------------] 20% | Gate and recorded baseline verified; capturing full read-only row hashes',flush=True)
    old=sys.argv[:];sys.argv=[str(path),str(ROOT)];buf=io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):rc=m.main()
    finally:sys.argv=old
    need(rc==0,'INHERITED_PRECHECK_FAILED')
    need(len(captures)>=2 and all(z==captures[0] for z in captures),'ROW_PROJECTION_NOT_STABLE_OR_INCOMPLETE')
    need(captures[0]['terminal_diagnostic']==pre['UNLINK_DIAGNOSTIC'],'TERMINAL_DIAGNOSTIC_DRIFT')
    need(dict(zip(('A','B'),captures[0]['session_counts']))==pre['SESSION_COUNTS'],'SESSION_COUNTS_DRIFT')
    again,_=verified_inputs(runs);need(again==hashes,'PREDECESSOR_CHANGED')
    print('[########################------] 80% | Two or more identical row witnesses; freezing baseline',flush=True)
    out=runs/('B5_2E5D_PRE_REBIND_BASELINE_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(exist_ok=False)
    baseline={'schema':'B5_2E5D_PRE_REBIND_BASELINE_V1','status':'PASS','predecessor_hashes':hashes,'precheck_script_sha256':PRECHECK_SHA,'projection':captures[0],'witness_count':len(captures),'release_gate':'V1_NO_GO','scope':'15 tracked tables; full row hashes, selected FK scopes; no raw rows or credentials','rebind_executed':False}
    raw=enc(baseline);p=out/'B5_2E5D_PRE_REBIND_BASELINE.json';p.write_bytes(raw);need(p.read_bytes()==raw,'BASELINE_WRITE_VERIFY')
    report={'STATUS':'PASS','SELF_TEST':tests,'E5C_GATE_HASH':'PASS','INHERITED_PRECHECK':'PASS','READ_ONLY_WITNESSES':len(captures),'ROW_PROJECTION_STABLE':'PASS','TRACKED_TABLES':len(TABLES),'ROW_HASH_COVERAGE':{t:x['count'] for t,x in captures[0]['row_projection']['tables'].items()},'OLD_RELATION_SCOPE':'PASS','OLD_CASE_SCOPE':'2/2 PASS','BASELINE_SHA256':sha(raw),'BASELINE_FILE':str(p),'REBINDED':'NO','FORMAL_E5D_GATE_CREATED':'NO','DB_WRITES':'NO','APP_CODE_CHANGES':'NO','RELEASE_GATE':'V1_NO_GO','EVIDENCE_PATH':str(out),'EXIT_CODE':0}
    (out/'RESULTS.json').write_bytes(enc(report));print('[##############################] 100% | Pre-rebind baseline frozen',flush=True);print('===== B5.2E5D-PRE-REBIND-BASELINE FINAL REPORT =====')
    for k,v in report.items():print(k+': '+json.dumps(v))
    print('===== END FINAL REPORT =====');return 0
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        msg=str(e);safe=msg if isinstance(e,RuntimeError) and re.fullmatch('[A-Za-z0-9_]+',msg) else 'DETAILS_REDACTED'
        print('===== B5.2E5D-PRE-REBIND-BASELINE FINAL REPORT =====\nSTATUS: "FAIL"\nERROR_TYPE: '+type(e).__name__+'\nERROR: '+safe+'\nFORMAL_E5D_GATE_CREATED: "NO"\nRELEASE_GATE: "V1_NO_GO"\nEXIT_CODE: 1\n===== END FINAL REPORT =====');sys.exit(1)
