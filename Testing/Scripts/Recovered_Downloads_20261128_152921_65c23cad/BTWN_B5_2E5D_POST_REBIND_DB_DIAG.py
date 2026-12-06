"""E5D.3 read-only comparison of the frozen pre-rebind rows and current DB.
Reuses the exact locally verified R2 host/ownership/transaction harness. No writes.
Checks strict row-level expectations, not authenticated access or E5D formal gate.
"""
import contextlib, copy, hashlib, importlib.util, inspect, io, json, re, sys, textwrap, uuid
from collections import Counter
from datetime import datetime
from pathlib import Path
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
BASE_RUN='B5_2E5D_PRE_REBIND_BASELINE_20261127_220215_08356022'
BASE_SHA='1b6e01407b751eab211fbc3420d343dbaba90bf5fd0e15a76ac3f820c7254041'
GATE_RUN='B5_2E5C_FINAL_GATE_20261127_215710_87f88d75'
GATE_SHA='4f19dc8a88b5a124d02f02b1ad108705c57af3a18c2d3e5d1d00fd9dc28132c8'
PRECHECK='BTWN_B5_2E5C_ACCESS_API_PRECHECK_R2.py'
PRECHECK_SHA='54ecb3a4d7e40cf1d56ae1f31e44123e5ffcf3abffdb09edd5d098ab8274bfc9'
COUNTS={'auth_sessions':16,'compromise_records':0,'couple_invites':4,'couple_lifecycle_events':5,'couple_operation_idempotency':5,'couple_unlink_requests':2,'couples':4,'current_couple_memberships':4,'decision_constraints':0,'decisions':4,'notifications':0,'outcome_review_archives':0,'outcome_reviews':0,'outcome_revisions':0,'users':6}
DELTA={'couples':1,'current_couple_memberships':2,'couple_invites':1}
KEY='__E5D_POST_REBIND__'
def need(ok,code):
    if not ok:raise RuntimeError(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=True,indent=2)+'\n').encode()
def is_sha(x):return isinstance(x,str) and re.fullmatch('[0-9a-f]{64}',x) is not None
def read(p,h):
    raw=p.read_bytes();need(sha(raw)==h,'EVIDENCE_HASH_MISMATCH');return json.loads(raw)
def baseline(runs):
    b=read(runs/BASE_RUN/'B5_2E5D_PRE_REBIND_BASELINE.json',BASE_SHA)
    g=read(runs/GATE_RUN/'B5_2E5C_GATE.json',GATE_SHA)
    need(g.get('status')=='PASS' and g.get('scope')=='B5.2E5C_MUTUAL_UNLINK_ACCEPTANCE_WITH_EXPLICIT_LIMITS','E5C_GATE_SCOPE')
    need(b.get('schema')=='B5_2E5D_PRE_REBIND_BASELINE_V1' and b.get('status')=='PASS' and b.get('rebind_executed') is False and b.get('witness_count')>=2 and b.get('release_gate')=='V1_NO_GO' and b.get('predecessor_hashes',{}).get('gate')==GATE_SHA,'BASELINE_SCOPE')
    p=b['projection'];r=p['row_projection'];need(set(r['tables'])==set(COUNTS),'TABLE_SET')
    need(is_sha(r['old_relation_key']) and len(r['user_keys'])==2 and len(set(r['user_keys']))==2 and all(is_sha(z) for z in r['user_keys']) and len(r['old_case_keys'])==2 and len(set(r['old_case_keys']))==2 and all(is_sha(z) for z in r['old_case_keys']),'BASELINE_IDENTITIES')
    for t,n in COUNTS.items():
        x=r['tables'][t];need(x['count']==n==len(x['row_sha256']) and all(is_sha(z) for z in x['row_sha256']),'BASELINE_ROW_COVERAGE_'+t)
    return b
# The payload is injected into the previously verified DB subprocess, inside its
# START TRANSACTION READ ONLY. Never emit raw rows, IDs, invite hashes or tokens.
EXTRA=r'''
from collections import Counter as dCounter
d_base=__BASE__
def d_hash(row):return c_hash(json.dumps(row,default=str,ensure_ascii=True))
def d_rows(t):
    q.execute('SELECT * FROM `'+t+'`');cols=[z[0] for z in q.description];rows=q.fetchall();return cols,rows
def d_get(cols,row,k):return row[cols.index(k)]
def d_replace(cols,row,k,value):
    a=list(row);a[cols.index(k)]=value;return a
d_tables={};d_raw={}
for d_t in d_base['tables']:
    d_cols,d_rs=d_rows(d_t);d_raw[d_t]=(d_cols,d_rs)
    d_tables[d_t]={'columns':d_cols,'count':len(d_rs),'row_sha256':sorted(d_hash(z) for z in d_rs)}
d_c,d_r=d_raw['couples'];d_old=[z for z in d_r if c_key(d_get(d_c,z,'couple_id'))==d_base['old_relation_key']]
d_live=[z for z in d_r if d_get(d_c,z,'status') in ('active','paused') and (d_get(d_c,z,'partner_a_id') in uids or d_get(d_c,z,'partner_b_id') in uids)]
d_new=d_live[0] if len(d_live)==1 else None
d_newid=d_get(d_c,d_new,'couple_id') if d_new is not None else None
d_pair=[d_get(d_c,d_new,k) for k in ('partner_a_id','partner_b_id')] if d_new is not None else []
d_at=d_get(d_c,d_new,'linked_date') if d_new is not None else None
d_new_ok=d_new is not None and set(d_pair)==set(uids) and d_get(d_c,d_new,'status')=='active' and d_get(d_c,d_new,'version')==0 and d_get(d_c,d_new,'unlinked_at') is None and d_get(d_c,d_new,'unlink_method') is None and d_at is not None
d_m,d_mr=d_raw['current_couple_memberships'];d_members=[z for z in d_mr if d_get(d_m,z,'user_id') in uids or d_get(d_m,z,'couple_id')==d_newid]
d_members_ok=bool(d_new_ok and len(d_members)==2 and {(d_get(d_m,z,'user_id'),d_get(d_m,z,'side')) for z in d_members}=={(d_pair[0],'A'),(d_pair[1],'B')} and all(d_get(d_m,z,'couple_id')==d_newid and d_get(d_m,z,'created_at')==d_at for z in d_members))
d_u,d_ur=d_raw['users'];d_users=[z for z in d_ur if d_get(d_u,z,'user_id') in uids];d_flags=[int(d_get(d_u,z,'is_couple_linked')) for z in d_users]
d_user_reverse=sorted(d_hash(d_replace(d_u,z,'is_couple_linked',0)) if d_get(d_u,z,'user_id') in uids else d_hash(z) for z in d_ur)
d_i,d_ir=d_raw['couple_invites'];d_old_inv=dCounter(d_base['tables']['couple_invites']['row_sha256']);d_reverse=[];d_added=[];d_rotations=0
for z in d_ir:
    h=d_hash(z)
    if d_old_inv[h]>0:
        d_reverse.append(h);d_old_inv[h]-=1;continue
    if d_get(d_i,z,'status')=='revoked' and d_get(d_i,z,'inviter_user_id') in uids:
        prior=d_hash(d_replace(d_i,z,'status','pending'))
        if d_old_inv[prior]>0:
            d_old_inv[prior]-=1;d_reverse.append(prior);d_rotations+=1;continue
    d_added.append(z)
d_invite_ok=len(d_added)==1 and d_get(d_i,d_added[0],'status')=='accepted' and d_get(d_i,d_added[0],'inviter_user_id')==uids[0] and d_get(d_i,d_added[0],'accepted_by_user_id')==uids[1] and d_get(d_i,d_added[0],'used_at')==d_at and d_get(d_i,d_added[0],'created_at')<=d_at<d_get(d_i,d_added[0],'expires_at') if d_at is not None else False
# Decompose the original acceptance predicate without changing it.
def d_delta(a,b):
    if a is None or b is None:return None
    try:return (a-b).total_seconds()
    except (TypeError,AttributeError,ValueError):return None
def d_invite_diagnostic(added,cols,at,actors):
    result={'new_invite_count':len(added),'linked_date_present':at is not None,'linked_date_type':type(at).__name__,'original_predicate':bool(d_invite_ok)}
    if len(added)!=1:return result
    z=added[0];status=d_get(cols,z,'status');inv=d_get(cols,z,'inviter_user_id');acc=d_get(cols,z,'accepted_by_user_id');used=d_get(cols,z,'used_at');created=d_get(cols,z,'created_at');expires=d_get(cols,z,'expires_at')
    result.update(status_accepted=status=='accepted',inviter_is_A=inv==actors[0],inviter_is_B=inv==actors[1],acceptor_is_A=acc==actors[0],acceptor_is_B=acc==actors[1],used_at_present=used is not None,created_at_present=created is not None,expires_at_present=expires is not None,used_at_equals_linked_date=used is not None and at is not None and used==at,created_at_le_linked_date=created is not None and at is not None and created<=at,linked_date_lt_expires_at=expires is not None and at is not None and at<expires,used_minus_linked_seconds=d_delta(used,at),linked_minus_created_seconds=d_delta(at,created),expires_minus_linked_seconds=d_delta(expires,at),used_minus_created_seconds=d_delta(used,created),expires_minus_used_seconds=d_delta(expires,used),time_types={k:type(v).__name__ for k,v in [('used_at',used),('created_at',created),('expires_at',expires)]})
    return result
d_inv_diag=d_invite_diagnostic(d_added,d_i,d_at,uids)
q.execute("SELECT TABLE_NAME,COLUMN_NAME,DATA_TYPE,DATETIME_PRECISION FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=DATABASE() AND ((TABLE_NAME='couple_invites' AND COLUMN_NAME IN ('created_at','expires_at','used_at')) OR (TABLE_NAME='couples' AND COLUMN_NAME='linked_date') OR (TABLE_NAME='current_couple_memberships' AND COLUMN_NAME='created_at')) ORDER BY TABLE_NAME,COLUMN_NAME")
d_inv_diag['time_column_metadata']=[list(z) for z in q.fetchall()]
d_d,d_dr=d_raw['decisions'];d_old_cases=sorted(c_key(d_get(d_d,z,'case_id')) for z in d_dr if len(d_old)==1 and d_get(d_d,z,'couple_id')==d_get(d_c,d_old[0],'couple_id'))
d_new_case_count=sum(d_get(d_d,z,'couple_id')==d_newid for z in d_dr) if d_newid is not None else None
pending['__E5D_POST_REBIND__']={'tables':d_tables,'user_keys':[c_key(z) for z in uids],'old_relation_rows':sorted(d_hash(z) for z in d_old),'old_case_keys':d_old_cases,'new_relation_key':c_key(d_newid),'new_relation_row':d_hash(d_new) if d_new is not None else None,'live_relation_count':len(d_live),'new_relation_valid':bool(d_new_ok),'new_members_valid':d_members_ok,'new_member_rows':sorted(d_hash(z) for z in d_members),'bound_flags':sorted(d_flags),'user_reverse':d_user_reverse,'invite_reverse':sorted(d_reverse),'invite_rotations':d_rotations,'new_invite_valid':bool(d_invite_ok),'invite_diagnostic':d_inv_diag,'new_case_count':d_new_case_count}
'''
def augment(probe,base):
    need('START TRANSACTION READ ONLY' in probe,'READ_ONLY_ANCHOR_MISSING')
    lines=probe.splitlines(keepends=True);hits=[i for i,l in enumerate(lines) if "pending['__E5C_DB__']=dict(" in l];need(len(hits)==1,'E5C_ANCHOR_MISSING')
    i=hits[0];ind=lines[i][:len(lines[i])-len(lines[i].lstrip())]
    small={'old_relation_key':base['old_relation_key'],'tables':{k:{'row_sha256':v['row_sha256']} for k,v in base['tables'].items()}}
    lines.insert(i,textwrap.indent(EXTRA.replace('__BASE__',repr(small)),ind));out=''.join(lines);compile(out,'e5d_post_rebind_readonly','exec');return out

def checks(x,b):
    base=b['projection']['row_projection'];t=x['tables'];bt=base['tables'];c={}
    c['TABLE_SET_AND_SCHEMA']=set(t)==set(bt) and all(t[k]['columns']==bt[k]['columns'] for k in bt)
    c['ROW_HASH_COVERAGE']=all(t[k]['count']==len(t[k]['row_sha256']) and all(is_sha(z) for z in t[k]['row_sha256']) for k in bt)
    c['EXACT_COUNTS']=all(t[k]['count']==bt[k]['count']+DELTA.get(k,0) for k in bt)
    c['FROZEN_ACTOR_IDENTITIES']=x['user_keys']==base['user_keys']
    c['OLD_RELATION_UNCHANGED']=x['old_relation_rows']==bt['couples']['scoped_row_sha256']['old_relation'] and len(x['old_relation_rows'])==1
    c['OLD_CASE_KEYS_UNCHANGED']=x['old_case_keys']==base['old_case_keys']
    c['NEW_RELATION_DISTINCT']=is_sha(x['new_relation_key']) and x['new_relation_key']!=base['old_relation_key']
    c['NEW_RELATION_ACTIVE_AND_CORRECT_PAIR']=x['live_relation_count']==1 and x['new_relation_valid'] is True
    c['ONLY_ONE_RELATION_ADDED']=is_sha(x['new_relation_row']) and Counter(t['couples']['row_sha256'])==Counter(bt['couples']['row_sha256'])+Counter([x['new_relation_row']])
    c['EXACT_NEW_MEMBERS']=x['new_members_valid'] is True and len(x['new_member_rows'])==2
    c['ONLY_TWO_MEMBERS_ADDED']=Counter(t['current_couple_memberships']['row_sha256'])==Counter(bt['current_couple_memberships']['row_sha256'])+Counter(x['new_member_rows'])
    c['BOUND_FLAGS_TRUE']=x['bound_flags']==[1,1]
    c['USER_ONLY_BOUND_FLAG_CHANGED']=x['user_reverse']==bt['users']['row_sha256']
    c['INVITE_HISTORY_ONLY_ALLOWED_ROTATIONS']=x['invite_reverse']==bt['couple_invites']['row_sha256']
    c['ONE_NEW_ACCEPTED_INVITE_A_TO_B']=x['new_invite_valid'] is True
    c['NEW_RELATION_EMPTY_CASES']=x['new_case_count']==0
    for k in bt:
        if k not in {'couples','current_couple_memberships','users','couple_invites'}:c['UNCHANGED_'+k]=t[k]['row_sha256']==bt[k]['row_sha256']
    return c

def selftest():
    h=lambda n:sha(str(n).encode());tables={k:dict(columns=['id'],count=n,row_sha256=sorted(h((k,i)) for i in range(n))) for k,n in COUNTS.items()}
    tables['couples']['scoped_row_sha256']={'old_relation':tables['couples']['row_sha256'][:1]}
    base=dict(tables=tables,old_relation_key=h('old'),old_case_keys=sorted([h('c1'),h('c2')]),user_keys=[h('A'),h('B')]);b={'projection':{'row_projection':base}}
    t=copy.deepcopy(tables);x=dict(tables=t,user_keys=base['user_keys'],old_relation_rows=tables['couples']['scoped_row_sha256']['old_relation'],old_case_keys=base['old_case_keys'],new_relation_key=h('new'),new_relation_row=h('nr'),live_relation_count=1,new_relation_valid=True,new_members_valid=True,new_member_rows=sorted([h('m1'),h('m2')]),bound_flags=[1,1],user_reverse=tables['users']['row_sha256'],invite_reverse=tables['couple_invites']['row_sha256'],invite_rotations=0,new_invite_valid=True,new_case_count=0)
    for k,add in [('couples',[x['new_relation_row']]),('current_couple_memberships',x['new_member_rows']),('couple_invites',[h('i')])]:t[k]['row_sha256']=sorted(t[k]['row_sha256']+add);t[k]['count']+=len(add)
    need(all(checks(x,b).values()),'SELFTEST_POSITIVE')
    mutations=[lambda z:z.update(new_relation_key=base['old_relation_key']),lambda z:z.update(new_members_valid=False),lambda z:z.update(user_reverse=[]),lambda z:z.update(invite_reverse=[]),lambda z:z.update(new_case_count=1),lambda z:z['tables']['decisions']['row_sha256'].pop(),lambda z:z['tables']['auth_sessions']['row_sha256'].__setitem__(0,h('modified')),lambda z:z.update(old_relation_rows=[])]
    for f in mutations:
        bad=copy.deepcopy(x);f(bad);need(not all(checks(bad,b).values()),'SELFTEST_NEGATIVE_ACCEPTED')
    augment("def f():\n    q.execute('START TRANSACTION READ ONLY')\n    pending['__E5C_DB__']=dict()\n",base)
    from datetime import timedelta
    code=EXTRA[EXTRA.index('def d_delta('):EXTRA.index('d_inv_diag=d_invite_diagnostic(')]
    cols=['status','inviter_user_id','accepted_by_user_id','used_at','created_at','expires_at'];at=datetime(2026,11,27,22,0)
    ns={'d_get':lambda c,r,k:r[c.index(k)],'d_invite_ok':True};exec(code,ns)
    f=ns['d_invite_diagnostic'];row=['accepted','A','B',at,at-timedelta(seconds=10),at+timedelta(seconds=10)]
    diag=f([row],cols,at,['A','B']);need(diag['inviter_is_A'] and diag['acceptor_is_B'] and diag['used_at_equals_linked_date'],'DIAG_POSITIVE')
    row[3]=at+timedelta(seconds=1);diag=f([row],cols,at,['A','B']);need(diag['used_minus_linked_seconds']==1 and not diag['used_at_equals_linked_date'],'DIAG_TIME_MISMATCH')
    row[1]='B';row[2]='A';diag=f([row],cols,at,['A','B']);need(diag['inviter_is_B'] and diag['acceptor_is_A'] and not diag['inviter_is_A'],'DIAG_ROLE_MISMATCH')
    return '13/13 PASS' 

def main():
    test=selftest()
    if '--self-test' in sys.argv:print('SELF_TEST: '+test);return 0
    runs=ROOT/'Testing'/'Runs';b=baseline(runs);base=b['projection']['row_projection']
    path=Path(__file__).resolve().with_name(PRECHECK);need(sha(path.read_bytes())==PRECHECK_SHA,'PRECHECK_SCRIPT_HASH_MISMATCH')
    spec=importlib.util.spec_from_file_location('e5d_host_harness',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    base_tests=m.selftest();m.selftest=lambda:dict(base_tests)
    # Rename the inherited harness evidence to prevent treating this as another E5C gate.
    src=inspect.getsource(m.prepare)
    for a,z in [('B5_2E5C_ACCESS_API_PRECHECK_R2_','B5_2E5D_POST_REBIND_DIAG_INHERITED_'),('B5.2E5C-ACCESS-API-PRECHECK-R2 FINAL REPORT','B5.2E5D-POST-REBIND-INHERITED FINAL REPORT'),('E5C_DB_CHECKS','E5D_DB_CHECKS'),('E5C_DB_CORE_GATE','E5D_DB_WITNESS_GATE'),('UNLINK_DIAGNOSTIC','INHERITED_RELATION_DIAGNOSTIC'),('AUTHENTICATED_A_B_GET_ACCESS_TESTS','E5D_AUTHENTICATED_ACCESS_PENDING')]:src=src.replace(a,z)
    exec(compile(src,'e5d_host_prepare','exec'),m.__dict__)
    ob,oe=m.build_probe,m.extract;captures=[];all_checks={}
    m.build_probe=lambda probe:augment(ob(probe),base)
    def extract(v):
        x=v['pending_checks'].pop(KEY,None);need(isinstance(x,dict),'POST_REBIND_WITNESS_MISSING');v=oe(v);captures.append(x);return v
    m.extract=extract
    def verify(v,*unused):
        c=checks(captures[-1],b);all_checks.update(c);return c
    m.verify=verify
    print('[######------------------------] 20% | Verifying frozen baseline and read-only post-rebind witnesses',flush=True)
    old=sys.argv[:];sys.argv=[str(path),str(ROOT)];buf=io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):rc=m.main()
    finally:sys.argv=old
    out=runs/('B5_2E5D_POST_REBIND_DB_DIAG_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(exist_ok=False)
    safe={}
    for line in buf.getvalue().splitlines():
        k,sep,val=line.partition(': ')
        if sep and k in {'STATUS','FAILED_STAGE','ERROR_TYPE','EXIT_CODE','D1_SOURCE','FROZEN_PAYLOAD','D5C_CONTRACTS','RUNNING_APP_SOURCE','DB_PROJECTION_STABLE','CONTAINERS_UNCHANGED','SERVE_UNCHANGED','E5D_DB_WITNESS_GATE'}:
            try:
                y=json.loads(val)
                if type(y) is int or isinstance(y,str) and re.fullmatch('[A-Za-z0-9 _./-]{1,120}',y):safe[k]=y
            except ValueError:pass
    stable=len(captures)>=2 and all(z==captures[0] for z in captures)
    unchanged=baseline(runs)==b
    required={'D1_SOURCE':'140/140 PASS','FROZEN_PAYLOAD':'56/56 PASS','D5C_CONTRACTS':'109/109 PASS','RUNNING_APP_SOURCE':'73/73 PASS','DB_PROJECTION_STABLE':'PASS','CONTAINERS_UNCHANGED':'PASS','SERVE_UNCHANGED':'PASS'}
    ok=rc==0 and stable and unchanged and bool(all_checks) and all(all_checks.values()) and all(safe.get(k)==v for k,v in required.items())
    p=out/'POST_REBIND_PROJECTION.json';raw=enc({'baseline_sha256':BASE_SHA,'witnesses':len(captures),'stable':stable,'checks':all_checks,'projection':captures[0] if captures else None});p.write_bytes(raw);need(p.read_bytes()==raw,'EVIDENCE_WRITE_MISMATCH')
    report={'STATUS':'PASS' if ok else 'FAIL','SELF_TEST':test,'DIAGNOSTIC_ONLY':True,'PRE_REBIND_BASELINE_SHA256':BASE_SHA,'INHERITED_HOST_CHECKS':safe,'READ_ONLY_WITNESSES':len(captures),'ROW_PROJECTION_STABLE':'PASS' if stable else 'FAIL','INVITE_DIAGNOSTIC':captures[0]['invite_diagnostic'] if stable else None,'DIAGNOSTIC_CAPTURE': 'PASS' if stable and isinstance(captures[0].get('invite_diagnostic'),dict) else 'FAIL','DB_CHECKS':all_checks,'FAILED_DB_CHECKS':[k for k,v in all_checks.items() if not v],'DB_CHECKS_PASSED':str(sum(all_checks.values()))+'/'+str(len(all_checks)),'POST_REBIND_COUNTS':{k:v['count'] for k,v in captures[0]['tables'].items()} if captures else {},'NEW_RELATION_DISTINCT':'PASS' if all_checks.get('NEW_RELATION_DISTINCT') else 'NOT_PASSED','POST_REBIND_PROJECTION_SHA256':sha(raw),'UI_REBIND':'10/10 USER_REPORTED_PASS','AUTHENTICATED_ACCESS':'NOT_TESTED','FORMAL_E5D_GATE_CREATED':'NO','DB_WRITES':'NO','APP_CODE_CHANGES':'NO','RELEASE_GATE':'V1_NO_GO','EVIDENCE_PATH':str(out),'EXIT_CODE':0 if ok else 1}
    (out/'RESULTS.json').write_bytes(enc(report));print('[##############################] 100% | Post-rebind comparison finished',flush=True);print('===== B5.2E5D-POST-REBIND-DB-DIAG FINAL REPORT =====')
    for k,v in report.items():print(k+': '+json.dumps(v))
    print('===== END FINAL REPORT =====');return report['EXIT_CODE']
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        msg=str(e);safe=msg if isinstance(e,RuntimeError) and re.fullmatch('[A-Za-z0-9_]+',msg) else 'DETAILS_REDACTED'
        print('===== B5.2E5D-POST-REBIND-DB-DIAG FINAL REPORT =====\nSTATUS: "FAIL"\nERROR_TYPE: '+type(e).__name__+'\nERROR: '+safe+'\nFORMAL_E5D_GATE_CREATED: "NO"\nRELEASE_GATE: "V1_NO_GO"\nEXIT_CODE: 1\n===== END FINAL REPORT =====');sys.exit(1)
