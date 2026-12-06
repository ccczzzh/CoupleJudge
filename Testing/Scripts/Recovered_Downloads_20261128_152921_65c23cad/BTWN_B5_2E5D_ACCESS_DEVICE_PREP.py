"""E5D.4 device preparation: 21 GETs per account; credentials remain in device storage. Local files only. No actual authenticated API requests in preparation."""
"""E5D.3 read-only comparison of the frozen pre-rebind rows and current DB.
Reuses the exact locally verified R2 host/ownership/transaction harness. No writes.
Checks strict row-level expectations, not authenticated access or E5D formal gate.
R2: user explicitly corrected actual invitation direction to B (phone) -> A (PC).
Preserve the original 26/27 FAIL evidence; only the expected direction is corrected.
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
d_invite_ok=len(d_added)==1 and d_get(d_i,d_added[0],'status')=='accepted' and d_get(d_i,d_added[0],'inviter_user_id')==uids[1] and d_get(d_i,d_added[0],'accepted_by_user_id')==uids[0] and d_get(d_i,d_added[0],'used_at')==d_at and d_get(d_i,d_added[0],'created_at')<=d_at<d_get(d_i,d_added[0],'expires_at') if d_at is not None else False
d_d,d_dr=d_raw['decisions'];d_old_cases=sorted(c_key(d_get(d_d,z,'case_id')) for z in d_dr if len(d_old)==1 and d_get(d_d,z,'couple_id')==d_get(d_c,d_old[0],'couple_id'))
d_new_case_count=sum(d_get(d_d,z,'couple_id')==d_newid for z in d_dr) if d_newid is not None else None
pending['__E5D_DEVICE_LOCAL__']={'users':[str(z) for z in uids],'old':str(d_get(d_c,d_old[0],'couple_id')) if len(d_old)==1 else None,'new':str(d_newid),'partners':[str(z) for z in d_pair],'cases':sorted(str(d_get(d_d,z,'case_id')) for z in d_dr if len(d_old)==1 and d_get(d_d,z,'couple_id')==d_get(d_c,d_old[0],'couple_id'))}
pending['__E5D_POST_REBIND__']={'tables':d_tables,'user_keys':[c_key(z) for z in uids],'old_relation_rows':sorted(d_hash(z) for z in d_old),'old_case_keys':d_old_cases,'new_relation_key':c_key(d_newid),'new_relation_row':d_hash(d_new) if d_new is not None else None,'live_relation_count':len(d_live),'new_relation_valid':bool(d_new_ok),'new_members_valid':d_members_ok,'new_member_rows':sorted(d_hash(z) for z in d_members),'bound_flags':sorted(d_flags),'user_reverse':d_user_reverse,'invite_reverse':sorted(d_reverse),'invite_rotations':d_rotations,'new_invite_valid':bool(d_invite_ok),'new_case_count':d_new_case_count}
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
    c['ONE_NEW_ACCEPTED_INVITE_B_TO_A']=x['new_invite_valid'] is True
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
    # Execute the exact embedded predicate on synthetic rows, not a duplicate.
    assignment=[line for line in EXTRA.splitlines() if line.startswith('d_invite_ok=')]
    need(len(assignment)==1,'INVITE_PREDICATE_ANCHOR')
    code=compile(assignment[0],'invite_direction_predicate','exec')
    cols=['status','inviter_user_id','accepted_by_user_id','used_at','created_at','expires_at']
    good=['accepted','B','A',20,10,30]
    def evaluate(rows,at=20):
        ns={'d_added':rows,'d_i':cols,'d_get':lambda c,r,k:r[c.index(k)],'uids':['A','B'],'d_at':at}
        exec(code,ns);return ns['d_invite_ok']
    need(evaluate([good]) is True,'SELFTEST_B_TO_A_REJECTED')
    need(evaluate([['accepted','A','B',20,10,30]]) is False,'SELFTEST_A_TO_B_ACCEPTED')
    need(evaluate([['accepted','B','C',20,10,30]]) is False,'SELFTEST_WRONG_ACCEPTOR')
    need(evaluate([['pending','B','A',20,10,30]]) is False,'SELFTEST_PENDING')
    need(evaluate([['accepted','B','A',21,10,30]]) is False,'SELFTEST_USED_TIME')
    need(evaluate([['accepted','B','A',20,10,20]]) is False,'SELFTEST_EXPIRED')
    need(evaluate([['accepted','B','A',20,21,30]]) is False,'SELFTEST_CREATED_AFTER')
    need(evaluate([good,good]) is False,'SELFTEST_DUPLICATE_INVITE')
    return '18/18 PASS' 


# Contract inspection runs only inside the already validated frozen stage.
import ast
PINNED={
 'backend/app/services/g01_couple_me_safe_send_candidate.py':'da09b42ee05c9aefd118db3843d98ff6539856db151addd67f01cf4e3012c75e',
 'backend/app/services/g01_private_get_registry_candidate.py':'82e8cc04fba40f202e1cde53be0d5a6d1ff5c6830c0413ad8d9e831e8d2eb79e',
 'frontend/src/services/api-client.ts':'701e3af5d04267b40df49e4a2c8b89f0e6791366cf11745219d31a5e8c3180f2',
}
PRIOR_RUN='B5_2E5D_POST_REBIND_DB_R2_20261127_221342_68aa1b52'
PRIOR_SHA='ee5bb6ad647e9bd843d3a59d0bf65bc1605083d9e1002e67f23772f0703135be'
TARGETS={'relation_headers','require_locked_target','list_my_decisions','get_pending_invitations','get_love_bank','get_love_bank_insights','get_love_bank_history'}
SECRET=re.compile(r"https?://|(?i:[0-9a-f]{32,}|[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})|[\"'][A-Za-z0-9_-]{40,}[\"']|(?i:(?:password|secret|api_key|access_token|token_hash)\s*=\s*[\"'][^\"']+[\"'])")
def safe_line(s):
    return '[REDACTED_SOURCE_LINE]' if SECRET.search(s) or len(s)>600 else s

def inspect_contract(stage):
    pins={}
    for path,h in PINNED.items():
        actual=sha((stage/path).read_bytes());need(actual==h,'FROZEN_CONTRACT_HASH_MISMATCH');pins[path]=actual
    app=stage/'backend/app';need(app.is_dir(),'FROZEN_APP_MISSING')
    sources={};found=set();schema_modules=set()
    for p in sorted(app.rglob('*.py')):
        raw=p.read_bytes();src=raw.decode('utf-8-sig');tree=ast.parse(src);lines=src.splitlines();selected=[]
        funcs=[n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name in TARGETS]
        if not funcs:continue
        for n in funcs:found.add(n.name);selected.extend(range(n.lineno-1,n.end_lineno))
        for n in tree.body:
            if isinstance(n,(ast.Import,ast.ImportFrom)):
                selected.extend(range(n.lineno-1,n.end_lineno))
                if isinstance(n,ast.ImportFrom) and n.module and n.module.startswith('app.schemas.'):
                    schema_modules.add(n.module)
        sources[p.relative_to(stage).as_posix()]={'sha256':sha(raw),'lines':[{'n':i+1,'source':safe_line(lines[i])} for i in sorted(set(selected))]}
    need(found==TARGETS,'BOUND_HANDLER_DISCOVERY_INCOMPLETE')
    schema_modules.add('app.schemas.couples')
    for name in sorted(schema_modules):
        p=stage/'backend'/Path(*name.split('.')).with_suffix('.py');raw=p.read_bytes();lines=raw.decode('utf-8-sig').splitlines();ast.parse('\n'.join(lines));need(len(lines)<=350,'SCHEMA_FILE_TOO_LARGE')
        sources[p.relative_to(stage).as_posix()]={'sha256':sha(raw),'lines':[{'n':i+1,'source':safe_line(l)} for i,l in enumerate(lines)]}
    return {'pinned_sha256':pins,'functions':sorted(found),'source':sources}


CONTRACT_RUN='B5_2E5D_ACCESS_CONTRACT_20261127_221553_568b90bc'
CONTRACT_SOURCE_HASHES={'backend/app/api/decision_invitations.py': '623008ef5decfcfcf0b136b974b13491a76502bad9c1e75fa0b8dcd3e817cba9', 'backend/app/api/decisions.py': 'a08d46910f9936a36ee927d443a5276f32dab284db8348b86011a13d93134d77', 'backend/app/api/love_bank.py': 'a825a5ee377ce50a48078558c2ef28e0738f433450e14627f23c68e8ee6982d8', 'backend/app/services/g01_mysql_read_scope_v1.py': '64ff47d6b6632f1829abc4621fadb45e1bd53f3fa441a749d63397c1bf7c2be3', 'backend/app/services/g01_relationship_headers_candidate.py': 'faaba1671fe18e9aafc43d9c2b8d85264f53cd62ada8aaf04a6f3ebf3e7c5c65', 'backend/app/schemas/couples.py': 'd643ec0009c3993338f14dccabc0c1d3c2cb7b1b36e4bd2df09a4c3bcdb016d1', 'backend/app/schemas/decisions.py': '12ef300f9cd74034685ad5bf4b06ce0d0ee7c81af1cf8e4d610413c80d5fb2c9', 'backend/app/schemas/love_bank.py': '2ac826da47cd3e3a4eacf8a0f5673562af3376c1f3b1cb622bd00c6a2a9564b8'}
COMMON_SHA='0b065da7c5d15a09d1f360c97856912da75c5a8eb1d82db1561da413d9b19deb'
HOST='https://zhengismworkpc.tail8cb30a.ts.net:8444'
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


JS="(async function () {\n  'use strict';\n  const config = __CONFIG__;\n  const checks = [];\n  let identity = 'NOT_VERIFIED_FROM_STORAGE', error = null;\n  const norm = x => typeof x==='string' && /^(?:[0-9a-f]{32}|[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})$/i.test(x) ? x.replace(/-/g,'').toLowerCase() : null;\n  const me='/api/v1/couples/me';\n  const plan=[{name:'CURRENT_RELATION',path:me,expected:200},\n    {name:'CASE_LIST',path:'/api/v1/decisions',expected:200},\n    {name:'PENDING_INVITATIONS',path:'/api/v1/decisions/invitations/pending',expected:200},\n    {name:'PENDING_UNLINK',path:'/api/v1/couples/unlink/requests/pending',expected:200}];\n  for (const [i,id] of config.caseIds.entries()) {\n    for (const [label,suffix] of [['DETAIL',''],['CONSTRAINTS','/constraints'],['RECOMMENDATION','/recommendation'],['OUTCOME','/outcome'],['REVIEWS','/outcome/reviews']])\n      plan.push({name:'OLD_CASE_'+(i+1)+'_'+label,path:'/api/v1/decisions/'+id+suffix,expected:404});\n  }\n  for (const [label,suffix] of [['OLD_LOVE_BANK',''],['OLD_LOVE_BANK_INSIGHTS','/insights'],['OLD_LOVE_BANK_HISTORY','/history']])\n    plan.push({name:label,path:'/api/v1/couples/'+config.coupleId+'/love-bank'+suffix,expected:404});\n  for (const [label,suffix] of [['NEW_LOVE_BANK',''],['NEW_LOVE_BANK_INSIGHTS','/insights'],['NEW_LOVE_BANK_HISTORY','/history']])\n    plan.push({name:label,path:'/api/v1/couples/'+config.newCoupleId+'/love-bank'+suffix,expected:200});\n  plan.push({name:'WRONG_EXPECTED_USER',path:me,expected:401,wrong:true});\n  try {\n    if(typeof wx==='undefined'||typeof wx.request!=='function')throw Error('WECHAT_APP_SERVICE_CONSOLE_REQUIRED');\n    if(plan.length!==21||new Set(plan.map(x=>x.name)).size!==21||!norm(config.peerUser)||norm(config.peerUser)===norm(config.expectedUser)||!norm(config.coupleId)||!norm(config.newCoupleId)||norm(config.coupleId)===norm(config.newCoupleId)||!Array.isArray(config.partnerIds)||config.partnerIds.length!==2||new Set(config.partnerIds.map(norm)).size!==2||!config.partnerIds.every(norm)||!config.partnerIds.map(norm).includes(norm(config.expectedUser))||!config.partnerIds.map(norm).includes(norm(config.peerUser))||config.caseIds.length!==2||new Set(config.caseIds).size!==2||!config.caseIds.every(norm))throw Error('INVALID_PLAN');\n    const readSession=()=>{let x=wx.getStorageSync(config.storageKey);if(typeof x==='string'){try{x=JSON.parse(x)}catch(_){throw Error('STORAGE_SHAPE_NOT_RECOGNIZED')}}return x;};\n    const session=readSession();\n    if(!session||!norm(session.userId)||norm(session.userId)!==norm(config.expectedUser))throw Error('STORED_ACCOUNT_MISMATCH');\n    identity='LOCAL_STORED_ACCOUNT_MATCH';\n    const token=session.accessToken;\n    if(typeof token!=='string'||!/^[A-Za-z0-9_-]{43}$/.test(token))throw Error('TOKEN_FIELD_NOT_RECOGNIZED');\n    const ensureCurrent=()=>{const x=readSession();if(!x||norm(x.userId)!==norm(config.expectedUser)||x.accessToken!==token||!Number.isFinite(x.expiresAt)||x.expiresAt<=Date.now()+60000)throw Error('SESSION_CHANGED_OR_NEAR_EXPIRY');};\n    for(const item of plan){\n      ensureCurrent();\n      const header={Authorization:'Bearer '+token,'X-CJ-Expected-User-Id':item.wrong?config.peerUser:config.expectedUser};\n      if(item.path===me)header['X-CJ-Relationship-Probe']='1';\n      const response=await new Promise((resolve,reject)=>wx.request({url:config.host+item.path,method:'GET',header,timeout:10000,success:resolve,fail:()=>reject(Error('NETWORK_REQUEST_FAILED'))}));\n      ensureCurrent();\n      const h=response.header, valid=!!h&&typeof h==='object'&&!Array.isArray(h);\n      const keys=valid?Object.keys(h).filter(k=>k.toLowerCase().startsWith('x-cj-')):[];\n      const value=name=>{const ks=valid?Object.keys(h).filter(k=>k.toLowerCase()===name):[];return ks.length===1?h[ks[0]]:null;};\n      const noMetadata=valid&&keys.length===0;\n      const noStore=typeof value('cache-control')==='string'&&/(^|,)\\s*no-store\\s*(,|$)/i.test(value('cache-control'));\n      const newReceipt=valid&&keys.length===3&&norm(value('x-cj-couple-id'))===norm(config.newCoupleId)&&value('x-cj-relationship-version')==='0'&&value('x-cj-relationship-status')==='active';\n      let body=response.data, decoded=true;if(typeof body==='string'){try{body=JSON.parse(body)}catch(_){decoded=false;}}\n      const exact=(o,names)=>!!o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).sort().join('|')===names.slice().sort().join('|');\n      const empty=x=>Array.isArray(x)&&x.length===0;\n      const generic=decoded&&exact(body,['detail'])&&body.detail==='Unavailable';\n      const bearerChallenge=value('www-authenticate')==='Bearer';\n      const sameNew=()=>norm(body.couple_id)===norm(config.newCoupleId);\n      let content=false;\n      if(decoded&&item.expected===200){\n        switch(item.name){\n          case 'CURRENT_RELATION':content=exact(body,['couple_id','partner_a_id','partner_b_id','status'])&&sameNew()&&norm(body.partner_a_id)===norm(config.partnerIds[0])&&norm(body.partner_b_id)===norm(config.partnerIds[1])&&body.status==='active';break;\n          case 'CASE_LIST':content=exact(body,['decisions','has_more','next_offset'])&&empty(body.decisions)&&body.has_more===false&&body.next_offset===null;break;\n          case 'PENDING_INVITATIONS':content=exact(body,['invitations'])&&empty(body.invitations);break;\n          case 'PENDING_UNLINK':content=body===null;break;\n          case 'NEW_LOVE_BANK':content=exact(body,['couple_id','verified_decisions','partner_a_supported_b','partner_b_supported_a','latest_supporter','latest_consecutive_support_count'])&&sameNew()&&body.verified_decisions===0&&body.partner_a_supported_b===0&&body.partner_b_supported_a===0&&body.latest_supporter===null&&body.latest_consecutive_support_count===0;break;\n          case 'NEW_LOVE_BANK_INSIGHTS':content=exact(body,['couple_id','window_days','window_verified_decisions','window_partner_a_supported_b','window_partner_b_supported_a','latest_supporter','latest_consecutive_support_count','insight_level','insight_text'])&&sameNew()&&body.window_days===30&&body.window_verified_decisions===0&&body.window_partner_a_supported_b===0&&body.window_partner_b_supported_a===0&&body.latest_supporter===null&&body.latest_consecutive_support_count===0&&body.insight_level===null&&body.insight_text===null;break;\n          case 'NEW_LOVE_BANK_HISTORY':content=exact(body,['couple_id','total_verified','items'])&&sameNew()&&body.total_verified===0&&empty(body.items);break;\n        }\n      }\n      const pass=response.statusCode===item.expected&&noStore&&(item.expected===200?newReceipt&&content:generic&&noMetadata&&(item.expected!==401||bearerChallenge));\n      checks.push({test:item.name,expected:item.expected,status:response.statusCode,pass,cacheNoStore:noStore,newRelationReceipt:item.expected===200?newReceipt:null,expectedBody:item.expected===200?content:null,genericDenialBody:item.expected!==200?generic:null,noRelationMetadata:item.expected!==200?noMetadata:null,bearerChallenge:item.expected===401?bearerChallenge:null});\n      if(!pass)throw Error('CONTRACT_CHECK_FAILED');\n    }\n  }catch(e){const x=String(e&&e.message||'');error=/^[A-Z_]{3,80}$/.test(x)?x:'DEVICE_TEST_ERROR';}\n  const report={account:config.role,identity,checks,passed:checks.filter(x=>x.pass).length,planned:21,status:checks.length===21&&checks.every(x=>x.pass)&&!error?'PASS':'FAIL',error,GET_ONLY:true,formalGate:'NOT_FINALIZED'};\n  return '===== B5.2E5D-ACCESS-DEVICE FINAL REPORT =====\\n'+JSON.stringify(report,null,2)+'\\n===== END FINAL REPORT =====';\n})();"

def local_scope(local,base,projection):
    need(isinstance(local,dict) and set(local)=={'users','old','new','partners','cases'},'LOCAL_IDS_MISSING')
    need(all(isinstance(local[k],list) and len(local[k])==2 and len(set(local[k]))==2 for k in ('users','partners','cases')),'LOCAL_ID_COUNTS')
    ids=local['users']+local['partners']+local['cases']+[local['old'],local['new']]
    need(all(canonical_uuid(z) for z in ids),'LOCAL_UUID_FORMAT')
    h=lambda z:sha(z.encode())
    need([h(z) for z in local['users']]==base['user_keys'] and sorted(h(z) for z in local['cases'])==base['old_case_keys'] and h(local['old'])==base['old_relation_key'] and h(local['new'])==projection['new_relation_key'],'LOCAL_ID_HASH_SCOPE')
    need(set(local['partners'])==set(local['users']) and local['old']!=local['new'],'LOCAL_PAIR_SCOPE')
    return local

def main():
    test=selftest()
    if '--self-test' in sys.argv:print('SELF_TEST: '+test);return 0
    runs=ROOT/'Testing'/'Runs';b=baseline(runs);base=b['projection']['row_projection']
    record=json.loads((runs/CONTRACT_RUN/'RESULTS.json').read_bytes());need(all(record.get(k)==v for k,v in {'STATUS':'PASS','BOUND_CONTRACT_CAPTURE':'PASS','POST_REBIND_R2_PROJECTION_MATCH':'PASS','POST_REBIND_PROJECTION_SHA256':PRIOR_SHA,'REAL_AUTHENTICATED_REQUESTS':0,'EXIT_CODE':0}.items()),'CONTRACT_PREDECESSOR_NOT_PASS')
    need(read(runs/CONTRACT_RUN/'POST_REBIND_PROJECTION.json',PRIOR_SHA)==read(runs/PRIOR_RUN/'POST_REBIND_PROJECTION.json',PRIOR_SHA),'CONTRACT_PROJECTION_MISMATCH')
    prior=read(runs/PRIOR_RUN/'POST_REBIND_PROJECTION.json',PRIOR_SHA);need(prior['stable'] is True and len(prior['checks'])==27 and all(v is True for v in prior['checks'].values()),'R2_PREDECESSOR_NOT_PASS')
    path=Path(__file__).resolve().with_name(PRECHECK);need(sha(path.read_bytes())==PRECHECK_SHA,'PRECHECK_SCRIPT_HASH_MISMATCH')
    spec=importlib.util.spec_from_file_location('e5d_host_harness',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    base_tests=m.selftest();m.selftest=lambda:dict(base_tests)
    # Rename the inherited harness evidence to prevent treating this as another E5C gate.
    src=inspect.getsource(m.prepare)
    for a,z in [('B5_2E5C_ACCESS_API_PRECHECK_R2_','B5_2E5D_ACCESS_DEVICE_PREP_INHERITED_'),('B5.2E5C-ACCESS-API-PRECHECK-R2 FINAL REPORT','B5.2E5D-ACCESS-DEVICE-PREP-INHERITED FINAL REPORT'),('E5C_DB_CHECKS','E5D_DB_CHECKS'),('E5C_DB_CORE_GATE','E5D_DB_WITNESS_GATE'),('UNLINK_DIAGNOSTIC','INHERITED_RELATION_DIAGNOSTIC'),('AUTHENTICATED_A_B_GET_ACCESS_TESTS','E5D_AUTHENTICATED_ACCESS_PENDING')]:src=src.replace(a,z)
    exec(compile(src,'e5d_host_prepare','exec'),m.__dict__)
    ob,oe=m.build_probe,m.extract;captures=[];all_checks={};local_captures=[];client_scope={}
    m.build_probe=lambda probe:augment(ob(probe),base)
    def extract(v):
        local=v['pending_checks'].pop('__E5D_DEVICE_LOCAL__',None);x=v['pending_checks'].pop(KEY,None);need(isinstance(x,dict),'POST_REBIND_WITNESS_MISSING');v=oe(v);captures.append(x);local_captures.append(local_scope(local,base,x));return v
    m.extract=extract
    def verify(v,*unused):
        c=checks(captures[-1],b);all_checks.update(c);return c
    m.verify=verify
    contract={};original_access=m.access_precheck
    def access(stage,root,http):
        if Path(root).resolve()==ROOT.resolve():
            try:
                contract.update(inspect_contract(stage))
                need({k:v['sha256'] for k,v in contract['source'].items()}==CONTRACT_SOURCE_HASHES,'BOUND_SOURCE_DRIFT')
                frame=inspect.currentframe().f_back
                try:
                    ctx=frame.f_locals;frozen=ctx.get('frozen');project=ctx.get('project');need(isinstance(project,Path),'DEVICE_PROJECT_CONTEXT_MISSING')
                    build_sha=verify_origins(frozen,project/'dist')
                finally:del frame
                need(build_sha==COMMON_SHA,'FROZEN_COMMON_JS_DRIFT')
                auth=stage/'frontend/src/services/auth-session.ts';need(sha(auth.read_bytes())==AUTH_SHA,'AUTH_SOURCE_DRIFT');keys=storage_keys(auth.read_text(encoding='utf-8-sig'));need(keys==['couplejudge_auth_session_v1'],'SESSION_STORAGE_KEY_DRIFT')
                registry=(stage/'backend/app/services/g01_private_get_registry_candidate.py').read_text(encoding='utf-8-sig');guard=(stage/'backend/app/services/g01_couple_me_safe_send_candidate.py').read_text(encoding='utf-8-sig')
                need('if row is None:return None' in registry and "JSONResponse(None if dto is None else dto.model_dump(mode='json'), headers=relation_headers(current))" in guard,'PENDING_NULL_CONTRACT_NOT_CONFIRMED')
                client_scope.update(build_sha=build_sha,key=keys[0])
            except Exception as e:contract['error']=str(e) if re.fullmatch('[A-Z0-9_]+',str(e)) else type(e).__name__
        return original_access(stage,root,http)
    m.access_precheck=access
    print('[######------------------------] 20% | Verifying frozen baseline and read-only post-rebind witnesses',flush=True)
    old=sys.argv[:];sys.argv=[str(path),str(ROOT)];buf=io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):rc=m.main()
    finally:sys.argv=old
    out=runs/('B5_2E5D_ACCESS_DEVICE_PREP_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(exist_ok=False)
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
    same=bool(captures) and captures[0]==prior['projection'];contract_ok=bool(contract.get('source')) and 'error' not in contract;ok=ok and same and contract_ok and bool(client_scope) and len(local_captures)>=2 and all(z==local_captures[0] for z in local_captures)
    p=out/'POST_REBIND_PROJECTION.json';raw=enc({'baseline_sha256':BASE_SHA,'expected_invite_direction':'B_TO_A','direction_provenance':'USER_CONFIRMED_PHONE_GENERATED_PC_ACCEPTED','witnesses':len(captures),'stable':stable,'checks':all_checks,'projection':captures[0] if captures else None});p.write_bytes(raw);need(p.read_bytes()==raw,'EVIDENCE_WRITE_MISMATCH')
    report={'STATUS':'PASS' if ok else 'FAIL','SELF_TEST':test,'PRE_REBIND_BASELINE_SHA256':BASE_SHA,'INHERITED_HOST_CHECKS':safe,'READ_ONLY_WITNESSES':len(captures),'ROW_PROJECTION_STABLE':'PASS' if stable else 'FAIL','DB_CHECKS':all_checks,'FAILED_DB_CHECKS':[k for k,v in all_checks.items() if not v],'DB_CHECKS_PASSED':str(sum(all_checks.values()))+'/'+str(len(all_checks)),'POST_REBIND_COUNTS':{k:v['count'] for k,v in captures[0]['tables'].items()} if captures else {},'NEW_RELATION_DISTINCT':'PASS' if all_checks.get('NEW_RELATION_DISTINCT') else 'NOT_PASSED','POST_REBIND_PROJECTION_SHA256':sha(raw),'UI_REBIND':'10/10 USER_REPORTED_PASS_DIRECTION_CORRECTED','EXPECTED_INVITE_DIRECTION':'B_PHONE_TO_A_PC','DIRECTION_PROVENANCE':'USER_CONFIRMED_PHONE_GENERATED_PC_ACCEPTED','PRIOR_FAILED_RUN':'B5_2E5D_POST_REBIND_DB_20261127_220907_0e229cf8','AUTHENTICATED_ACCESS':'NOT_TESTED','FORMAL_E5D_GATE_CREATED':'NO','DB_WRITES':'NO','APP_CODE_CHANGES':'NO','RELEASE_GATE':'V1_NO_GO','EVIDENCE_PATH':str(out),'EXIT_CODE':0 if ok else 1}
    report.update(POST_REBIND_R2_PROJECTION_MATCH='PASS' if same else 'FAIL',BOUND_CONTRACT_CAPTURE='PASS' if contract_ok else 'FAIL',DEVICE_PREP_GATE='PASS' if ok else 'FAIL',LOCAL_SCOPE_MATCH='PASS' if ok else 'NOT_PASSED',STORAGE_ORIGIN_CHECK='PASS' if client_scope else 'NOT_PASSED',PREP_ERROR=contract.get('error'),LOCAL_WITNESSES=len(local_captures),PLANNED_GETS_PER_ACCOUNT=21,REAL_AUTHENTICATED_REQUESTS=0)
    if ok:
        loc=local_captures[0]
        for i,role in enumerate(('A','B')):
            cfg=dict(role=role,host=HOST,storageKey=client_scope['key'],expectedUser=wire_uuid(loc['users'][i]),peerUser=wire_uuid(loc['users'][1-i]),coupleId=wire_uuid(loc['old']),newCoupleId=wire_uuid(loc['new']),partnerIds=[wire_uuid(z) for z in loc['partners']],caseIds=sorted(wire_uuid(z) for z in loc['cases']))
            path=out/('DEVICE_'+role+'_REBIND_GET_TEST.js');path.write_text(JS.replace('__CONFIG__',json.dumps(cfg,ensure_ascii=True)),encoding='utf-8');report['LOCAL_DEVICE_'+role+'_SCRIPT']=str(path);report['DEVICE_'+role+'_SCRIPT_SHA256']=sha(path.read_bytes())
    (out/'RESULTS.json').write_bytes(enc(report));print('[##############################] 100% | Device preparation finished',flush=True);print('===== B5.2E5D-ACCESS-DEVICE-PREP FINAL REPORT =====')
    for k,v in report.items():print(k+': '+json.dumps(v))
    print('===== END FINAL REPORT =====');return report['EXIT_CODE']
if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        msg=str(e);safe=msg if isinstance(e,RuntimeError) and re.fullmatch('[A-Za-z0-9_]+',msg) else 'DETAILS_REDACTED'
        print('===== B5.2E5D-ACCESS-DEVICE-PREP FINAL REPORT =====\nSTATUS: "FAIL"\nERROR_TYPE: '+type(e).__name__+'\nERROR: '+safe+'\nFORMAL_E5D_GATE_CREATED: "NO"\nRELEASE_GATE: "V1_NO_GO"\nEXIT_CODE: 1\n===== END FINAL REPORT =====');sys.exit(1)
