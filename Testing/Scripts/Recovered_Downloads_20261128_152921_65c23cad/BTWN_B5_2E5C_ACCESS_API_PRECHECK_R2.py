"""Read-only E5C database verification on the existing local test host.
API discovery and anonymous HTTPS access checks; no formal E5C closure gate is written.
"""
import ast, copy, hashlib, json, sys, textwrap, types
from pathlib import Path
from collections import Counter

ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
SOURCE='BTWN_B5_2E5B_20261127_202411_ec0a2a77.py'
SOURCE_SHA='f50e062598a5a02617ecf0c7665aee6066586bac632254b058d61ff820bdf95f'
BASE_RUN='B5_2E5B_R1_6_20261127_204325_8711ab10'
BASE_SHA='72b0942a04ed8bd7d8e4e1fee4e5cf56d5ef0d9c3a5cea5f32e858cadd86b3fd'
GATE_RUN='B5_2E5B_R2_20261127_205104_0501b1ba'
GATE_SHA='a60a4ecfc0ea802b9136fb0b3a39132b788b574ffa16c35f585291d56bc7c377'
NEW='905caea33f0f213a267cc52c0329d440712b24c2ae73fa7558aca46da952d145'
OLD='92110dfe272521f4dda04d5dfb7f1f8d62477cd4d70c9c2c6440c945b9fe4b97'
TABLES=('couple_unlink_requests','couple_lifecycle_events','couple_operation_idempotency')
KEY='__E5C_DB__'

def require(ok,msg):
    if not ok: raise RuntimeError(msg)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def canonical(obj): return json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()
def digest(obj): return sha(canonical(obj))
def is_sha(x): return isinstance(x,str) and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def replace_once(s,a,b):
    require(s.count(a)==1,'SOURCE_ANCHOR_MISMATCH');return s.replace(a,b,1)
def replace_line(s,marker,new):
    lines=s.splitlines(keepends=True);hits=[i for i,l in enumerate(lines) if marker in l]
    require(len(hits)==1,'SOURCE_LINE_ANCHOR_MISMATCH: '+marker[:55]);lines[hits[0]]=new+'\n';return ''.join(lines)

def evidence(root):
    runs=root/'Testing'/'Runs';bp=runs/BASE_RUN/'B5_CANCELLED_HISTORY_BASELINE.json';gp=runs/GATE_RUN/'B5_PENDING_UNLINK_GATE.json'
    br=bp.read_bytes();gr=gp.read_bytes();require(sha(br)==BASE_SHA and sha(gr)==GATE_SHA,'PREDECESSOR_SHA256_MISMATCH')
    b=json.loads(br);g=json.loads(gr);r=json.loads((gp.parent/'RESULTS.json').read_bytes())
    for k,w in dict(status='PASS',request_key=NEW,release_gate='V1_NO_GO').items():require(g.get(k)==w,'E5B_GATE_'+k)
    for k,w in dict(STATUS='PASS',B5_2E5B_GATE='PASS',B5_2E5B_R2_GATE='PASS',FORMAL_E5B_GATE_CREATED='YES',GATE_SHA256=GATE_SHA,BASELINE_SHA256=BASE_SHA,BASELINE_RUN=BASE_RUN,NEW_PENDING='PASS',CANCELLED_HISTORY='PASS',DB_PROJECTION_STABLE='PASS',DB_WRITES='NO',PRODUCTION_ACCESS='NO',RELEASE_GATE='V1_NO_GO',EXIT_CODE=0).items():require(r.get(k)==w,'E5B_REPORT_'+k)
    require(b.get('cancelled_request_key')==OLD and b.get('next_expected_counts')==g['counts'] and sorted(g['case_keys'])==b['case_keys'],'PREDECESSOR_SCOPE_MISMATCH')
    require(len(r['R2_CHECKS'])==42 and all(x is True for x in r['R2_CHECKS'].values()),'E5B_R2_CHECKS')
    require(len(r['PENDING_CHECKS'])==10 and all(x is True for x in r['PENDING_CHECKS'].values()),'E5B_PENDING_CHECKS')
    require(len(r['SCOPE_CHECKS'])==24 and all(x is True for x in r['SCOPE_CHECKS'].values()),'E5B_SCOPE_CHECKS')
    return b,g,r

# Added statements execute inside the original read-only transaction.
ADDITION=r'''
def c_hash(x): return hashlib.sha256(x.encode()).hexdigest()
def c_key(x): return None if x is None else c_hash(str(x))
def c_role(x): return 'A' if x==uids[0] else 'B' if x==uids[1] else 'SYSTEM_OR_NULL' if x is None else 'OTHER'
def c_time(x): return None if x is None else str(x)
def c_label(x):
    s=None if x is None else str(x)
    return s if s is None or re.fullmatch(r'[A-Za-z0-9_-]{1,64}',s) else 'REDACTED'
def c_sort(rows): return sorted(rows,key=lambda z:json.dumps(z,sort_keys=True))
def c_strings(rows): return sorted(json.dumps(z,default=str,ensure_ascii=True) for z in rows)
c_new='905caea33f0f213a267cc52c0329d440712b24c2ae73fa7558aca46da952d145'
c_old='92110dfe272521f4dda04d5dfb7f1f8d62477cd4d70c9c2c6440c945b9fe4b97'
q.execute('SELECT status,unlink_method,unlinked_at,partner_a_id,partner_b_id FROM couples WHERE couple_id=%s',(cid,))
c_rel=q.fetchall();assert len(c_rel)==1
z=c_rel[0]
c_diag=dict(couple=dict(status=c_label(z[0]),unlink_method=c_label(z[1]),unlinked_at=c_time(z[2]),same_partners=set(z[3:5])==set(uids)),bound_flags=e5c_bound,member_counts=[],live_relation_counts=[])
for c_uid in uids:
    q.execute('SELECT COUNT(*) FROM current_couple_memberships WHERE user_id=%s',(c_uid,));c_diag['member_counts'].append(int(q.fetchone()[0]))
    q.execute("SELECT COUNT(*) FROM couples WHERE (partner_a_id=%s OR partner_b_id=%s) AND status IN ('active','paused')",(c_uid,c_uid));c_diag['live_relation_counts'].append(int(q.fetchone()[0]))
q.execute('SELECT COUNT(*) FROM current_couple_memberships WHERE couple_id=%s',(cid,));c_diag['couple_member_count']=int(q.fetchone()[0])
q.execute('SELECT request_id,requester_user_id,responder_user_id,status,pending_slot,version,created_at,responded_at,expires_at FROM couple_unlink_requests WHERE couple_id=%s',(cid,))
c_req=q.fetchall()
c_diag['requests']=c_sort([dict(request_key=c_key(z[0]),requester=c_role(z[1]),responder=c_role(z[2]),status=c_label(z[3]),pending_slot=None if z[4] is None else int(z[4]),version=int(z[5]),created_at=c_time(z[6]),responded_at=c_time(z[7]),expires_at=c_time(z[8])) for z in c_req])
q.execute('SELECT actor_user_id,event_type,request_id,occurred_at FROM couple_lifecycle_events WHERE couple_id=%s',(cid,))
c_diag['lifecycle_events']=c_sort([dict(actor=c_role(z[0]),event_type=c_label(z[1]),request_key=c_key(z[2]),timestamp=c_time(z[3])) for z in q.fetchall()])
q.execute('SELECT actor_user_id,operation,result_status,result_request_id,created_at FROM couple_operation_idempotency WHERE couple_id=%s',(cid,))
c_diag['idempotency_operations']=c_sort([dict(actor=c_role(z[0]),operation=c_label(z[1]),result_status=c_label(z[2]),request_key=c_key(z[3]),timestamp=c_time(z[4])) for z in q.fetchall()])
c_global={};c_scoped={};c_fps={};c_old_rows={};c_pre_fps={};c_removed_counts={}
for c_t,c_col,c_kind,c_initial in (('couple_unlink_requests','request_id',None,None),('couple_lifecycle_events','request_id','event_type','unlink_requested'),('couple_operation_idempotency','result_request_id','operation','create_request')):
    q.execute('SELECT * FROM `'+c_t+'`');c_cols=[x[0] for x in q.description];c_rows=q.fetchall()
    c_ci=c_cols.index(c_col);c_couple=c_cols.index('couple_id')
    c_global[c_t]=sorted(c_hash(s) for s in c_strings(c_rows));c_fps[c_t]=c_hash(json.dumps(c_strings(c_rows)))
    c_scoped[c_t]=sorted(c_hash(s) for s in c_strings([z for z in c_rows if z[c_couple]==cid]))
    c_old_rows[c_t]=sorted(c_hash(s) for s in c_strings([z for z in c_rows if z[c_couple]==cid and c_key(z[c_ci])==c_old]))
    if c_kind is not None:
        c_ki=c_cols.index(c_kind)
        c_ai=c_cols.index('actor_user_id')
        c_ti=c_cols.index('occurred_at' if c_t=='couple_lifecycle_events' else 'created_at')
        c_at=c_diag['couple']['unlinked_at']
        if c_t=='couple_lifecycle_events':
            c_drop=lambda z: z[c_couple]==cid and z[c_ai]==uids[1] and z[c_ci] is None and z[c_ki]=='unlink_accepted' and c_time(z[c_ti])==c_at
        else:
            c_si=c_cols.index('result_status')
            c_drop=lambda z: z[c_couple]==cid and z[c_ai]==uids[1] and c_key(z[c_ci])==c_new and z[c_ki]=='respond' and z[c_si]=='unlinked' and c_time(z[c_ti])==c_at
        c_keep=[z for z in c_rows if not c_drop(z)]
        c_pre_fps[c_t]=c_hash(json.dumps(c_strings(c_keep)));c_removed_counts[c_t]=len(c_rows)-len(c_keep)
pending['__E5C_DB__']=dict(diagnostic=c_diag,global_rows=c_global,scoped_rows=c_scoped,fingerprints=c_fps,old_rows=c_old_rows,pre_accept_fingerprints=c_pre_fps,new_terminal_row_counts=c_removed_counts)
'''

def build_probe(probe):
    require(isinstance(probe,str) and 'START TRANSACTION READ ONLY' in probe,'READ_ONLY_PROBE_MISSING')
    # The original probe asserts one active membership. Remove only that assertion;
    # terminal membership and flags are independently verified below.
    probe=replace_once(probe,'members=q.fetchall();assert len(members)==1','members=q.fetchall()')
    probe=replace_once(probe,'len(relationships)==1 and relationships[0][0]==members[0][0]','len(members)==1 and len(relationships)==1 and relationships[0][0]==members[0][0]')
    # Record the actual bound flag without exposing user identity.
    lines=probe.splitlines(keepends=True);hits=[i for i,l in enumerate(lines) if 'uid,w,bound=rows[0];uids.append(uid)' in l]
    require(len(hits)==1,'BOUND_FLAG_ANCHOR');i=hits[0];ind=lines[i][:len(lines[i])-len(lines[i].lstrip())]
    lines.insert(i+1,ind+'if len(uids)==1: e5c_bound=[]\n'+ind+'e5c_bound.append(None if bound is None else int(bound))\n')
    probe=''.join(lines);tree=ast.parse(probe)
    hits=[n for n in ast.walk(tree) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='request_key' for t in n.targets)]
    require(len(hits)==1,'REQUEST_KEY_ANCHOR')
    require(any(isinstance(n,ast.Dict) and any(isinstance(k,ast.Constant) and k.value=='pending_checks' and isinstance(v,ast.Name) and v.id=='pending' for k,v in zip(n.keys,n.values)) for n in ast.walk(tree)),'TRANSPORT_ANCHOR')
    lines=probe.splitlines(keepends=True);line=lines[hits[0].lineno-1];ind=line[:len(line)-len(line.lstrip())];lines.insert(hits[0].end_lineno,textwrap.indent(ADDITION.strip('\n'),ind)+'\n')
    out=''.join(lines);compile(out,'e5c_readonly_probe','exec');return out

def extract(v):
    require(isinstance(v,dict) and isinstance(v.get('pending_checks'),dict),'PROBE_RESPONSE_INVALID')
    x=v['pending_checks'].pop(KEY,None)
    require(isinstance(x,dict) and set(x)=={'diagnostic','global_rows','scoped_rows','fingerprints','old_rows','pre_accept_fingerprints','new_terminal_row_counts'},'E5C_TRANSPORT_MISSING')
    v['e5c']=x;return v

def verify(v,b,g,previous):
    x=v['e5c'];d=x['diagnostic'];out={}
    def check(k,ok):out[k]=bool(ok)
    old=[z for z in d['requests'] if z['request_key']==OLD];new=[z for z in d['requests'] if z['request_key']==NEW]
    prev=previous['UNLINK_DIAGNOSTIC'];pnew=[z for z in prev['requests'] if z['request_key']==NEW]
    c=d['couple'];check('COUPLE_UNLINKED_MUTUAL',c['status']=='unlinked' and c['unlink_method']=='mutual' and isinstance(c['unlinked_at'],str) and c['same_partners'] is True)
    check('BOTH_MEMBERSHIPS_REMOVED',d['member_counts']==[0,0] and d['couple_member_count']==0 and d['live_relation_counts']==[0,0])
    check('BOTH_BOUND_FLAGS_ZERO',d['bound_flags']==[0,0])
    check('EXACT_REQUEST_KEYS',len(d['requests'])==2 and len(old)==len(new)==len(pnew)==1)
    check('OLD_REQUEST_FIELDS_UNCHANGED',old==[z for z in prev['requests'] if z['request_key']==OLD])
    check('NEW_ACCEPTED_FIELDS',len(new)==len(pnew)==1 and new[0]['status']=='accepted' and new[0]['pending_slot'] is None and new[0]['version']==pnew[0]['version']+1 and isinstance(new[0]['responded_at'],str) and pnew[0]['created_at']<=new[0]['responded_at']<pnew[0]['expires_at'] and isinstance(c['unlinked_at'],str) and c['unlinked_at']==new[0]['responded_at'] and all(new[0][k]==pnew[0][k] for k in ('request_key','requester','responder','created_at','expires_at')))
    check('TABLE_SET',set(v['counts'])==set(g['counts']) and set(v['fingerprints'])==set(g['fingerprints']))
    changed={'users','couples','current_couple_memberships',*TABLES}
    check('UNRELATED_TABLES_UNCHANGED',all(v['fingerprints'].get(k)==z for k,z in g['fingerprints'].items() if k not in changed))
    check('EXACT_NON_LEDGER_COUNTS',all(v['counts'].get(k)==n-(2 if k=='current_couple_memberships' else 0) for k,n in g['counts'].items() if k not in TABLES[1:]))
    check('SESSION_COUNTS_UNCHANGED',v['session_counts']==b['session_counts'])
    check('SESSION_PROJECTION_UNCHANGED',sha(json.dumps(v['sessions'],sort_keys=True).encode())==g['session_projection_sha256'])
    check('CASE_PROJECTION_UNCHANGED',digest(v['accepted_cases'])==b['accepted_cases_sha256'] and sorted(z['case_key'] for z in v['accepted_cases'])==sorted(g['case_keys']))
    check('FROZEN_CANCELLED_ROW_HASHES',all(x['old_rows'][t]==b['scoped_row_sha256'][t] for t in TABLES))
    for t,field in zip(TABLES,('requests','lifecycle_events','idempotency_operations')):
        a=x['global_rows'][t];s=x['scoped_rows'][t];prior=b['global_row_sha256'][t]
        check('ROW_HASH_AND_COVERAGE_'+t,all(is_sha(h) for h in a+s) and len(a)==v['counts'][t] and len(s)==len(d[field]) and not(Counter(s)-Counter(a)))
        check('PRE_CANCEL_BASELINE_UNCHANGED_'+t,not(Counter(prior)-Counter(a)))
        check('FINGERPRINT_MATCH_'+t,x['fingerprints'][t]==v['fingerprints'][t])
        terminal_event=dict(actor='B',event_type='unlink_accepted',request_key=None,timestamp=c['unlinked_at'])
        check('ONLY_KNOWN_REQUEST_REFERENCES_'+t,all(z['request_key'] in (OLD,NEW) or (t=='couple_lifecycle_events' and z==terminal_event) for z in d[field]))
    for t,field in zip(TABLES[1:],('lifecycle_events','idempotency_operations')):
        check('E5B_FULL_LEDGER_HISTORY_UNCHANGED_'+t,x['pre_accept_fingerprints'][t]==g['fingerprints'][t])
        additions=list((Counter(json.dumps(z,sort_keys=True) for z in d[field])-Counter(json.dumps(z,sort_keys=True) for z in prev[field])).elements())
        removed=Counter(json.dumps(z,sort_keys=True) for z in prev[field])-Counter(json.dumps(z,sort_keys=True) for z in d[field]);new_rows=[json.loads(z) for z in additions]
        expected=terminal_event if t=='couple_lifecycle_events' else dict(actor='B',operation='respond',result_status='unlinked',request_key=NEW,timestamp=c['unlinked_at'])
        check('TERMINAL_LEDGER_SCOPE_'+t,not removed and new_rows==[expected] and x['new_terminal_row_counts'][t]==v['counts'][t]-g['counts'][t]==1)
    # The one allowed null reference is an exact relationship-level event.
    return out

def verify_contract_ast(tree):
    def fn(name):
        nodes=[n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==name]
        require(len(nodes)==1,'TERMINAL_CONTRACT_FUNCTION_'+name);return nodes[0]
    def calls(n,name):return [x for x in ast.walk(n) if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id==name]
    def kw(n):return {k.arg:ast.unparse(k.value) for k in n.keywords}
    def matching(n,name,expected,absent=()):
        return any(all(kw(x).get(k)==v for k,v in expected.items()) and all(k not in kw(x) for k in absent) and not any(k.arg is None for k in x.keywords) for x in calls(n,name))
    f=fn('_finalize_unlink');r=fn('respond_unlink_request')
    require(matching(f,'_event',dict(couple_id='ctx.couple_id',actor='actor',event_type="'unlink_accepted' if method == 'mutual' else 'safety_exit'",at='at'),('request_id',)),'TERMINAL_EVENT_SOURCE_CONTRACT')
    require(matching(r,'_finalize_unlink',dict(ctx='ctx',actor='actor',method="'mutual'",at='at')),'MUTUAL_FINALIZE_SOURCE_CONTRACT')
    require(matching(r,'_record_operation',dict(couple_id='ctx.couple_id',actor='actor',operation="'respond'",result_status='result_status',request_id='request_id',now='at')),'TERMINAL_OPERATION_SOURCE_CONTRACT')
    require(any(isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='result_status' for t in n.targets) and ast.unparse(n.value)=="'unlinked' if action == 'accept' else 'rejected'" for n in ast.walk(r)),'TERMINAL_RESULT_SOURCE_CONTRACT')
    return True

def contract_source(stage):
    # Static source only; no execution. Expose bounded, literal terminal contract lines.
    candidates=[stage/'backend'/'app'/'services'/'couple_unlink.py',stage/'backend'/'app'/'services'/'g01_unlink_candidate.py',stage/'backend'/'app'/'api'/'g01_unlink_candidate.py',stage/'backend'/'app'/'services'/'g01_unlink_boundary_candidate.py']
    service=candidates[0];require(service.is_file(),'TERMINAL_CONTRACT_SOURCE_MISSING')
    tree=ast.parse(service.read_text(encoding='utf-8-sig'))
    verify_contract_ast(tree)
    out=[]
    for p in candidates:
        if not p.is_file():continue
        source=p.read_text(encoding='utf-8-sig');tree=ast.parse(source);lines=source.splitlines()
        for n in ast.walk(tree):
            if not isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) or not any(s in n.name.lower() for s in ('accept','terminal','unlink','event','idempot')):continue
            selected=set()
            for sub in ast.walk(n):
                if isinstance(sub,ast.Constant) and isinstance(sub.value,str) and (sub.value in ('accept','accepted','unlinked','mutual') or sub.value.startswith(('unlink_','couple_unlink'))):
                    selected.update(range(max(n.lineno,sub.lineno-2),min(n.end_lineno,sub.lineno+2)+1))
            for i in sorted(selected):
                line=lines[i-1].strip()
                if any(k in line.lower() for k in ('password','secret','token','openid','authorization','credential','database_url','api_key')):continue
                if len(line)<=220:out.append({'file':str(p.relative_to(stage)),'function':n.name,'line':i,'source':line})
    # Deduplicate and cap only the output, not source validation.
    unique={(z['file'],z['line']):z for z in out};return list(unique.values())[:90]


# API preflight: no credentials are read, copied, printed, or requested.
# Source inventory is limited to route literals and sanitized static snippets.
import re

DB_RUN='B5_2E5C_DB_R2_20261127_210002_94691ecc'
D5C_RUN='B5_2D5C_20261127_185640_7b4e8884'
ROUTE_PATTERN=re.compile(r"(?:/api/v1/|/)(?:auth|users|couples|decisions|love-bank|love_bank|notifications|profile)(?:/[A-Za-z0-9_{}.-]+)*")
SENSITIVE=re.compile(r'(?i)password|passwd|secret|bearer|token|openid|unionid|authorization|credential|api[_-]?key|database_url|cookie|session[_-]?id')

def verify_db_report(root):
    path=root/'Testing'/'Runs'/DB_RUN/'RESULTS.json'
    data=path.read_bytes();require(sha(data)=='f0ca1caff05cf8414e1e4852f605f77f4238bd73ccb00c87541f20f503fbefb2','E5C_DB_PREDECESSOR_SHA_MISMATCH');r=json.loads(data)
    required=dict(STATUS='PASS',E5C_DB_CORE_GATE='PASS',EXACT_TERMINAL_LEDGER_CONTRACT='PASS',DB_PROJECTION_STABLE='PASS',E5B_GATE_SHA256=GATE_SHA,DB_WRITES='NO',PRODUCTION_ACCESS='NO',POST_UNLINK_API_ACCESS='NOT_TESTED',FORMAL_E5C_GATE_CREATED='NO',RELEASE_GATE='V1_NO_GO',EXIT_CODE=0)
    require(all(r.get(k)==v for k,v in required.items()),'E5C_DB_PREDECESSOR_MISMATCH')
    require(len(r.get('E5C_DB_CHECKS',{}))==29 and all(x is True for x in r['E5C_DB_CHECKS'].values()) and r.get('FAILED_DB_CHECKS')==[],'E5C_DB_PREDECESSOR_CHECKS')
    return sha(data),r

def safe_path_literal(value):
    return isinstance(value,str) and len(value)<=160 and re.fullmatch(r'/[A-Za-z0-9_/{}/.\-]*',value) is not None and not any(re.fullmatch(r'[0-9a-fA-F-]{24,}',x) for x in value.split('/'))

def route_literal(value):
    return isinstance(value,str) and (value=='' or safe_path_literal(value))

def static_value(node, names):
    if isinstance(node,ast.Constant):return node.value
    if isinstance(node,ast.Name):return names.get(node.id)
    if isinstance(node,(ast.List,ast.Tuple)):
        return [static_value(x,names) for x in node.elts]
    if isinstance(node,ast.BinOp) and isinstance(node.op,ast.Add):
        left,right=static_value(node.left,names),static_value(node.right,names)
        if isinstance(left,str) and isinstance(right,str):return left+right
    return None

def arg_at(call,index,*keys):
    for k in call.keywords:
        if k.arg in keys:return k.value
    return call.args[index] if len(call.args)>index else None

def scan_backend(app,stage):
    require(app.is_dir(),'FROZEN_BACKEND_NOT_FOUND')
    result=[];prefixes=[];registrations=[];unresolved=[];parse_errors=[];files=0
    verbs={'GET','POST','PUT','DELETE','PATCH','HEAD','OPTIONS','API_ROUTE','ADD_API_ROUTE','ADD_ROUTE','ROUTE'}
    for path in sorted(app.rglob('*.py')):
        rel=str(path.relative_to(stage));files+=1
        try: tree=ast.parse(path.read_text(encoding='utf-8-sig'))
        except (SyntaxError,UnicodeError,OSError) as exc:
            parse_errors.append(dict(file=rel,error_type=type(exc).__name__));continue
        names={}; ambiguous=set()
        # Resolve only simple top-level literal aliases, never evaluate code.
        for n in tree.body:
            if isinstance(n,ast.Assign):targets=n.targets;value=n.value
            elif isinstance(n,ast.AnnAssign):targets=[n.target];value=n.value
            else:continue
            for t in targets:
                if not isinstance(t,ast.Name):continue
                if t.id in names:ambiguous.add(t.id)
                names[t.id]=static_value(value,names)
        for k in ambiguous:names.pop(k,None)
        owners={id(d):n for n in ast.walk(tree) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) for d in n.decorator_list}
        for d in ast.walk(tree):
            if not isinstance(d,ast.Call):continue
            func=d.func; attr=func.attr if isinstance(func,ast.Attribute) else func.id if isinstance(func,ast.Name) else ''
            if attr in ('APIRouter','include_router','mount'):
                pref=static_value(arg_at(d,0 if attr=='mount' else 99,'prefix','path'),names)
                target=arg_at(d,0,'router') if attr=='include_router' else None
                entry=dict(file=rel,line=d.lineno,kind=attr,prefix=pref if route_literal(pref) else None)
                if isinstance(target,ast.Name):entry['router_symbol']=target.id
                if attr=='APIRouter':prefixes.append(entry)
                else:registrations.append(entry)
            method=attr.upper()
            if method not in verbs:continue
            # GET-like calls are declarations only when used as decorators;
            # add_api_route is a registration call. Exclude ordinary client requests.
            owner=owners.get(id(d))
            if owner is None and method not in ('ADD_API_ROUTE','ADD_ROUTE'):continue
            route=static_value(arg_at(d,0,'path','route'),names)
            if not route_literal(route):
                unresolved.append(dict(file=rel,line=d.lineno,kind=method));continue
            methods=static_value(arg_at(d,99,'methods'),names)
            methods=sorted(set(x.upper() for x in methods if isinstance(x,str) and x.upper() in verbs)) if isinstance(methods,list) else []
            receiver=func.value.id if isinstance(func,ast.Attribute) and isinstance(func.value,ast.Name) else None
            statuses=set()
            for sub in ast.walk(owner if owner is not None else d):
                if isinstance(sub,ast.Call):
                    for k in sub.keywords:
                        if k.arg=='status_code' and isinstance(k.value,ast.Constant) and type(k.value.value) is int and 100<=k.value.value<=599:statuses.add(k.value.value)
            result.append(dict(file=rel,line=d.lineno,function=owner.name if owner else None,method=method,methods=methods,router_symbol=receiver,path_literal=route,local_explicit_statuses=sorted(statuses)))
    return dict(backend_route_declarations=result,router_prefix_declarations=prefixes,router_registrations=registrations,unresolved_route_declarations=unresolved,python_files_scanned=files,parse_errors=parse_errors)

def route_inventory(stage,root):
    inventory=scan_backend(stage/'backend'/'app',stage)
    # Test scripts may contain credentials. Never output complete lines, only route literals
    # and nearby status numbers, which are discovery hints, not certified expectations.
    matches=sorted((root/'Development'/'Patches').glob('*D5C*https*contract*R2*.py'))
    if not matches:matches=sorted((root/'Development'/'Patches').glob('*D5C*R2*.py'))
    hints=[]
    for p in matches[:5]:
        lines=p.read_text(encoding='utf-8-sig',errors='replace').splitlines()
        for i,line in enumerate(lines):
            paths=sorted(set(x.group(0) for x in ROUTE_PATTERN.finditer(line) if safe_path_literal(x.group(0)) and x.group(0).startswith('/api/v1/')))
            if not paths:continue
            nearby=' '.join(lines[max(0,i-1):i+2]);statuses=sorted(set(int(x) for x in re.findall(r'\b(?:200|201|204|400|401|403|404|409|410|422|429|503)\b',nearby)))
            hints.append(dict(file=p.name,line=i+1,paths=paths,nearby_status_literals=statuses))
    # The report lists source locations only, never storage values or auth code contents.
    # These locations permit later device-side testing through the existing application session.
    clients=[]
    roots=[(stage/'frontend'/'src','FROZEN_STAGE'),(root/'frontend'/'src','WORKTREE_UNVERIFIED')]
    for directory,scope in roots:
        if not directory.is_dir():continue
        for p in sorted(directory.rglob('*')):
            if p.suffix.lower() not in ('.ts','.tsx','.js','.jsx') or not p.is_file():continue
            if p.stat().st_size>500000:continue
            lines=p.read_text(encoding='utf-8-sig',errors='replace').splitlines()
            for i,line in enumerate(lines):
                labels=[]
                if re.search(r'\b(?:getStorageSync|getStorage|setStorageSync)\s*\(',line):labels.append('STORAGE_CALL')
                if re.search(r'\b(?:Taro|wx)\.request\s*\(',line):labels.append('REQUEST_CALL')
                if re.search(r'(?i)authorization|bearer',line):labels.append('AUTH_HEADER_REFERENCE')
                routes=sorted(set(x.group(0) for x in ROUTE_PATTERN.finditer(line) if safe_path_literal(x.group(0)) and x.group(0).startswith('/api/v1/')))
                if labels or routes:clients.append(dict(scope=scope,file=str(p.relative_to(directory)),line=i+1,kinds=labels,paths=routes))
    inventory.update(d5c_route_hints=hints,client_source_locations=clients[:100],client_locations_truncated=len(clients)>100,d5c_test_files=[p.name for p in matches[:5]])
    return inventory

def response_status(response):
    if type(response) is int:return response
    if isinstance(response,dict):
        for k in ('status','status_code','code','http_status'):
            if type(response.get(k)) is int and 100<=response[k]<=599:return response[k]
    if isinstance(response,(tuple,list)) and response and type(response[0]) is int and 100<=response[0]<=599:return response[0]
    for k in ('status','status_code','code'):
        v=getattr(response,k,None)
        if type(v) is int and 100<=v<=599:return v
    raise RuntimeError('HTTP_HELPER_STATUS_SHAPE_UNRECOGNIZED')

def anonymous_checks(request_http):
    # Existing helper performs the test-host routing established by the original preflight.
    # No authentication header, no request body, no response contents in report.
    out=[]
    for path in ('/api/v1/couples/me','/api/v1/decisions'):
        try:
            status=response_status(request_http(True,'GET',path))
            out.append(dict(method='GET',path=path,expected=401,actual=status,passed=status==401))
        except Exception as exc:
            out.append(dict(method='GET',path=path,expected=401,actual=None,passed=False,error_type=type(exc).__name__))
    return out

def access_precheck(stage,root,request_http):
    try:
        inventory=route_inventory(stage,root)
        inventory_ok=bool(inventory['backend_route_declarations']) and not inventory['parse_errors']
        inventory['discovery_scope']='STATIC_DECLARATIONS_ONLY_NOT_EFFECTIVE_ROUTE_OR_AUTH_CONTRACT'
        if not inventory_ok:inventory['error_code']='NO_STATIC_ROUTES_FOUND' if not inventory['backend_route_declarations'] else 'BACKEND_PARSE_ERRORS'
    except Exception as exc:
        inventory=dict(error_type=type(exc).__name__,error_code='FROZEN_BACKEND_NOT_FOUND' if isinstance(exc,RuntimeError) and str(exc)=='FROZEN_BACKEND_NOT_FOUND' else 'ROUTE_SCAN_EXCEPTION');inventory_ok=False
    anonymous=anonymous_checks(request_http)
    return dict(route_inventory=inventory,inventory_ok=inventory_ok,anonymous_https=anonymous,anonymous_pass=all(x['passed'] for x in anonymous),authenticated_A='NOT_TESTED',authenticated_B='NOT_TESTED')


def prepare(source):
    raw=source.read_bytes();require(sha(raw)==SOURCE_SHA,'ORIGINAL_SOURCE_SHA_MISMATCH');s=raw.decode('utf-8-sig').replace('\r\n','\n')
    s=replace_line(s,"v=json.loads(docker('exec','-i',api,'python','-B','-c',PENDING_PROBE", "        v=json.loads(docker('exec','-i',api,'python','-B','-c',E5C_PROBE,input=json.dumps(db_input),timeout=40))\n        need(v.get('status')=='PASS','Read-only terminal DB projection failed');return e5c_extract(v)")
    s=replace_line(s,"progress(65,'Checking scoped pending unlink",'''        progress(65,'Checking mutual unlink terminal state and preserved history')
        need(counts==E5C_BASE['original_d3_counts'],'Original D3 baseline mismatch')
        need(E5C_PRE['fingerprint']==FP and E5C_PRE['source_manifest_sha256']==MAN and Path(E5C_PRE['ownership']).resolve()==(runs/D5B/'OWNERSHIP.json').resolve() and E5C_PRE['e4c_run']==E4C,'E5B predecessor scope mismatch')
        v=witness();r['SESSION_COUNTS']=dict(zip(('A','B'),v['session_counts']))
        r['UNLINK_DIAGNOSTIC']=v['e5c']['diagnostic'];r['E5B_GATE_SHA256']=E5C_GATE_SHA
        r['GLOBAL_DELTAS_FROM_E5B']={k:v['counts'][k]-n for k,n in E5C_PRE['counts'].items()}
        r['TERMINAL_LEDGER_ROW_COUNTS']=v['e5c']['new_terminal_row_counts']
        r['TERMINAL_CONTRACT_SOURCE']=e5c_contract(stage)
        r['E5C_DB_CHECKS']=e5c_verify(v,E5C_BASE,E5C_PRE,E5C_REPORT)
        r['FAILED_DB_CHECKS']=[k for k,b in r['E5C_DB_CHECKS'].items() if not b]
        r['E5C_DB_PREDECESSOR_SHA256']=ACCESS_DB_SHA
        if not r['FAILED_DB_CHECKS']:
            r['ACCESS_PREFLIGHT']=access_precheck(stage,ACCESS_ROOT,request_http)
        # Always complete preservation checks even when a business predicate fails.''')
    s=replace_line(s,"r.update(STATUS='PASS',B5_2E5B_GATE='PASS'",'''        r.update(DB_PROJECTION_STABLE='PASS',CONTAINERS_UNCHANGED='PASS',SERVE_UNCHANGED='PASS')
        e5c_recheck();need(not r['FAILED_DB_CHECKS'],'Terminal DB mismatch: '+','.join(r['FAILED_DB_CHECKS']))
        r['E5C_DB_CORE_GATE']='PASS'
        need(r.get('ACCESS_PREFLIGHT',{}).get('anonymous_pass') is True,'Anonymous HTTPS access contract mismatch')
        need(r.get('ACCESS_PREFLIGHT',{}).get('inventory_ok') is True,'Route inventory unavailable')
        r.update(STATUS='PASS',ACCESS_PREFLIGHT_GATE='PASS',NEXT='AUTHENTICATED_A_B_GET_ACCESS_TESTS')''')
    s=replace_line(s,"save(run/'B5_PENDING_UNLINK_GATE.json'",'        pass  # No formal gate in this core-only database review.')
    s=replace_once(s,'===== B5.2E5B FINAL REPORT =====','===== B5.2E5C-ACCESS-API-PRECHECK-R2 FINAL REPORT =====')
    s=replace_once(s,'Pending unlink verification finished','E5C access precheck R2 finished')
    s=replace_once(s,'        stop.set();r.update(','''        r['B5_2E5B_GATE']='PREDECESSOR_PASS_NOT_REVALIDATED'
        r.setdefault('E5C_DB_CORE_GATE','FAIL')
        r['B5_2E5C_GATE']='NOT_FINALIZED'
        r['EXACT_TERMINAL_LEDGER_CONTRACT']='PASS' if r.get('E5C_DB_CORE_GATE')=='PASS' else 'NOT_PASSED'
        r['POST_UNLINK_API_ACCESS']='ANONYMOUS_ONLY_PASS' if r.get('ACCESS_PREFLIGHT',{}).get('anonymous_pass') is True else 'NOT_PASSED'
        r.setdefault('ACCESS_PREFLIGHT_GATE','FAIL')
        r['AUTHENTICATED_A_B_API_ACCESS']='NOT_TESTED'
        r['FORMAL_E5C_GATE_CREATED']='NO'
        r['SOURCE_FILE_MODIFIED_BY_SCRIPT']='NO'
        stop.set();r.update(''')
    tree=ast.parse(s,filename=str(source));main=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main'];require(len(main)==1,'MAIN_ANCHOR')
    assignments=[n for n in ast.walk(main[0]) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='run' for t in n.targets) or isinstance(n,ast.AnnAssign) and isinstance(n.target,ast.Name) and n.target.id=='run' and n.value is not None]
    require(len(assignments)==1,'RUN_DIRECTORY_ANCHOR');n=assignments[0];n.value=ast.Call(func=ast.parse('lambda p:p.with_name("B5_2E5C_ACCESS_API_PRECHECK_R2_"+p.name.removeprefix("B5_2E5B_"))',mode='eval').body,args=[n.value],keywords=[])
    ast.fix_missing_locations(tree);return compile(tree,str(source),'exec')

def selftest():
    probe="""def f():
    q.execute('START TRANSACTION READ ONLY')
    for x in xs:
        uid,w,bound=rows[0];uids.append(uid)
        members=q.fetchall();assert len(members)==1
        matches.append({'one_live_relationship':len(relationships)==1 and relationships[0][0]==members[0][0]})
    request_key='x'
    return {'pending_checks':pending}
"""
    require(KEY in build_probe(probe),'PROBE_TEST');require(extract({'pending_checks':{KEY:dict(diagnostic={},global_rows={},scoped_rows={},fingerprints={},old_rows={},pre_accept_fingerprints={},new_terminal_row_counts={})}})['e5c']['diagnostic']=={},'TRANSPORT_TEST')
    # Synthetic terminal state: check predicates, not a live database.
    ts='2026-11-27 20:55:00';created='2026-11-27 20:47:27';expiry='2026-11-30 20:47:27'
    old=dict(request_key=OLD,requester='A',responder='B',status='cancelled',pending_slot=None,version=1,created_at='2026-11-27 20:20:15',responded_at='2026-11-27 20:20:32',expires_at='2026-11-30 20:20:15')
    new=dict(request_key=NEW,requester='A',responder='B',status='pending',pending_slot=1,version=0,created_at=created,responded_at=None,expires_at=expiry)
    ev=[dict(request_key=OLD,actor='A',event_type='unlink_requested',timestamp=old['created_at']),dict(request_key=OLD,actor='A',event_type='unlink_cancelled',timestamp=old['responded_at']),dict(request_key=NEW,actor='A',event_type='unlink_requested',timestamp=created)]
    op=[dict(request_key=OLD,actor='A',operation='create_request',result_status='pending',timestamp=old['created_at']),dict(request_key=OLD,actor='A',operation='cancel',result_status='cancelled',timestamp=old['responded_at']),dict(request_key=NEW,actor='A',operation='create_request',result_status='pending',timestamp=created)]
    previous={'UNLINK_DIAGNOSTIC':dict(requests=[old,new],lifecycle_events=ev,idempotency_operations=op)}
    pre=dict(zip(TABLES,(2,4,4)));pre.update(users=6,couples=4,current_couple_memberships=6,decisions=4,auth_sessions=16)
    fps={k:sha(k.encode()) for k in pre if k!='auth_sessions'};newfps={k:(sha(('new'+k).encode()) if k in {*TABLES,'users','couples','current_couple_memberships'} else h) for k,h in fps.items()}
    cases=[{'case_key':'a'*64},{'case_key':'b'*64}];sessions={'a':{'owner_slot':0}};sc=[{'active':1},{'active':1}]
    oldg={t:[sha((t+str(i)).encode()) for i in range(n)] for t,n in zip(TABLES,(1,3,3))};olds={t:oldg[t][:n] for t,n in zip(TABLES,(1,2,2))}
    glob={t:sorted(oldg[t]+[sha((t+'new'+str(i)).encode()) for i in range(n)]) for t,n in zip(TABLES,(1,2,2))};scope={t:sorted(olds[t]+[sha((t+'new'+str(i)).encode()) for i in range(n)]) for t,n in zip(TABLES,(1,2,2))}
    g=dict(counts=pre,fingerprints=fps,case_keys=[z['case_key'] for z in cases],session_projection_sha256=sha(json.dumps(sessions,sort_keys=True).encode()))
    b=dict(session_counts=sc,accepted_cases_sha256=digest(cases),global_row_sha256=oldg,scoped_row_sha256=olds)
    counts=pre.copy();counts['current_couple_memberships']-=2
    for t in TABLES[1:]:counts[t]+=1
    d=dict(couple=dict(status='unlinked',unlink_method='mutual',unlinked_at=ts,same_partners=True),bound_flags=[0,0],member_counts=[0,0],live_relation_counts=[0,0],couple_member_count=0,requests=[old,{**new,'status':'accepted','pending_slot':None,'version':1,'responded_at':ts}],lifecycle_events=ev+[dict(request_key=None,actor='B',event_type='unlink_accepted',timestamp=ts)],idempotency_operations=op+[dict(request_key=NEW,actor='B',operation='respond',result_status='unlinked',timestamp=ts)])
    v=dict(counts=counts,fingerprints=newfps,session_counts=sc,sessions=sessions,accepted_cases=cases,e5c=dict(diagnostic=d,global_rows=glob,scoped_rows=scope,fingerprints={t:newfps[t] for t in TABLES},old_rows=olds,pre_accept_fingerprints={t:fps[t] for t in TABLES[1:]},new_terminal_row_counts={t:1 for t in TABLES[1:]}))
    actual=verify(v,b,g,previous);require(all(actual.values()),'SYNTHETIC_POSITIVE:'+','.join(k for k,x in actual.items() if not x))
    mutations=[lambda z:z['e5c']['diagnostic']['couple'].update(status='active'),lambda z:z['e5c']['diagnostic'].update(member_counts=[0,1]),lambda z:z['e5c']['diagnostic']['requests'][1].update(status='pending'),lambda z:z['e5c']['diagnostic']['requests'][0].update(version=9),lambda z:z['fingerprints'].update(decisions='f'*64),lambda z:z['sessions']['a'].update(owner_slot=1),lambda z:z['e5c']['pre_accept_fingerprints'].update(couple_lifecycle_events='f'*64),lambda z:z['e5c']['diagnostic']['idempotency_operations'][-1].update(actor='A')]
    mutations.extend([
        lambda z:z['e5c']['diagnostic']['lifecycle_events'][-1].update(request_key=NEW),
        lambda z:z['e5c']['diagnostic']['lifecycle_events'][-1].update(actor='A'),
        lambda z:z['e5c']['diagnostic']['lifecycle_events'][-1].update(event_type='safety_exit'),
        lambda z:z['e5c']['diagnostic']['lifecycle_events'][-1].update(timestamp=created),
        lambda z:z['e5c']['diagnostic']['lifecycle_events'].append(copy.deepcopy(z['e5c']['diagnostic']['lifecycle_events'][-1])),
        lambda z:z['e5c']['diagnostic']['lifecycle_events'][0].update(timestamp=created),
        lambda z:z['e5c']['new_terminal_row_counts'].update(couple_lifecycle_events=0),
        lambda z:z['e5c']['diagnostic']['idempotency_operations'][-1].update(operation='cancel'),
        lambda z:z['e5c']['diagnostic']['idempotency_operations'][-1].update(result_status='accepted'),
        lambda z:z['e5c']['diagnostic']['idempotency_operations'][-1].update(request_key=None),
        lambda z:z['e5c']['diagnostic']['requests'][1].update(responded_at=created),
    ])
    for i,mutate in enumerate(mutations):
        bad=copy.deepcopy(v);mutate(bad);require(not all(verify(bad,b,g,previous).values()),'SYNTHETIC_NEGATIVE_'+str(i))
    fixture="""def _finalize_unlink():
    _event(session, couple_id=ctx.couple_id, actor=actor, event_type='unlink_accepted' if method == 'mutual' else 'safety_exit', at=at)
def respond_unlink_request():
    _finalize_unlink(session,ctx=ctx,actor=actor,method='mutual',at=at)
    result_status='unlinked' if action=='accept' else 'rejected'
    _record_operation(session,couple_id=ctx.couple_id,actor=actor,operation='respond',result_status=result_status,request_id=request_id,now=at)
"""
    require(verify_contract_ast(ast.parse(fixture)),'SOURCE_CONTRACT_TEST')
    try: verify_contract_ast(ast.parse(fixture.replace('at=at)\n','at=at,request_id=request_id)\n',1)))
    except RuntimeError: pass
    else: raise RuntimeError('SOURCE_CONTRACT_NEGATIVE_TEST')
    return {'probe_compile':True,'transport':True,'positive_checks':len(actual),'negative_mutations':len(mutations),'source_contract_test':True}

def main():
    tests=selftest()
    require(response_status({'status':401})==401 and response_status((204,{}))==204,'STATUS_PARSER_SELFTEST')
    require(anonymous_checks(lambda tls,method,path:(401,{}))[0]['passed'],'ANONYMOUS_POSITIVE_SELFTEST')
    require(not anonymous_checks(lambda tls,method,path:(200,{}))[0]['passed'],'ANONYMOUS_NEGATIVE_SELFTEST')
    tests['access_precheck_selftest']=True
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        stage=Path(tmp);app=stage/'backend'/'app';app.mkdir(parents=True)
        (app/'routes.py').write_text("""from fastapi import APIRouter
router=APIRouter(prefix='/decisions')
PATH='/'+ 'detail'
@router.get('')
def list_items():pass
@router.get(path=PATH)
def detail():pass
router.add_api_route('/{item_id}',detail,methods=['GET'])
app.include_router(router,prefix='/api/v1')
@router.get(dynamic_path())
def unknown():pass
""",encoding='utf-8')
        result=route_inventory(stage,stage)
        require({z['path_literal'] for z in result['backend_route_declarations']}=={'','/detail','/{item_id}'},'ROUTE_SCANNER_POSITIVE')
        require(len(result['unresolved_route_declarations'])==1 and result['router_prefix_declarations'][0]['prefix']=='/decisions' and result['router_registrations'][0]['prefix']=='/api/v1','ROUTE_SCANNER_PREFIX_TEST')
        (app/'routes.py').write_text('x=1',encoding='utf-8')
        require(not access_precheck(stage,stage,lambda *a:(401,{}))['inventory_ok'],'ROUTE_SCANNER_EMPTY_NEGATIVE')
    tests['route_scanner_selftest']=True
    if len(sys.argv)>1 and sys.argv[1]=='--self-test':print(json.dumps(tests));return 0
    root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else ROOT.resolve();source=root/'Development'/'Patches'/SOURCE
    b,g,r=evidence(root);db_sha,db_report=verify_db_report(root);code=prepare(source)
    def recheck():
        require(sha(source.read_bytes())==SOURCE_SHA and evidence(root)==(b,g,r) and verify_db_report(root)==(db_sha,db_report),'PREDECESSOR_EVIDENCE_CHANGED')
    m=types.ModuleType('btwn_e5c_db');m.__file__=str(source);sys.modules[m.__name__]=m;sys.argv=[str(source)];exec(code,m.__dict__)
    m.ACCESS_ROOT=root;m.ACCESS_DB_SHA=db_sha;m.access_precheck=access_precheck
    m.E5C_PROBE=build_probe(m.PENDING_PROBE);m.E5C_BASE=b;m.E5C_PRE=g;m.E5C_REPORT=r;m.E5C_GATE_SHA=GATE_SHA;m.e5c_extract=extract;m.e5c_verify=verify;m.e5c_contract=contract_source;m.e5c_recheck=recheck
    print('[#-----------------------------] 3% | Frozen E5B/E5C evidence and access precheck prepared',flush=True)
    return m.main()
if __name__=='__main__':
    try:rc=main()
    except Exception as exc:
        print('\n===== B5.2E5C-ACCESS-API-PRECHECK-R2 FINAL REPORT =====');print('STATUS: "FAIL"\nE5C_DB_CORE_GATE: "FAIL"\nB5_2E5C_GATE: "NOT_FINALIZED"');print('ERROR_TYPE:',type(exc).__name__);print('ERROR:',str(exc) if isinstance(exc,RuntimeError) else 'Preparation or execution failed; raw details suppressed');print('FORMAL_E5C_GATE_CREATED: "NO"\nRELEASE_GATE: "V1_NO_GO"\nEXIT_CODE: 1\n===== END FINAL REPORT =====',flush=True);rc=1
    sys.exit(rc)
