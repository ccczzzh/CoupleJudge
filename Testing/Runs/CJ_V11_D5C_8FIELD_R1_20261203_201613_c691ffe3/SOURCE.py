"""D5-C bounded historical format review; no Docker, DB, F drive, or upload.
Save this exact file under E:\\Code\\Unity Hub\\Code\\CoupleJudge\\Testing\\Scripts.
Run with Python 3.13: python <saved file>. --self-test uses synthetic values only.
"""
import hashlib, json, os, re, stat, subprocess, sys, uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
TARGET = '75bde2922414cc31318adf5bc888453a7fae3924'
OLD = 'da6387678209c9eee3e07e8cebad82897e62c899'
ORIGIN = 'https://github.com/ccczzzh/CoupleJudge.git'
REPORT = 'Testing/Reports/RECOVERY_R1_1_INSPECT_FIELDS_20261128_205012_a8b75ff2.json'
REPORT_SHA = '01a646e0caea61ea266261b3948e25f99e958cb1fc36e064f04ec4f618e784c8'
PINS = {'TODOLIST.md':'20e893a535d5c251853d91a3298945564d70cbcf',
        'docs/LESSONS_LEARNED.md':'2c82d666e9efe294d4475c074a1ff0bc33d43a7f',
        'AGENTS.md':'f416254d4d8add025fd9965a28a6bc423b480381'}
MOUNT_WORDS = ('bind','volume','tmpfs','npipe','cluster','image')

class Blocked(Exception): pass

def need(condition, code):
    if not condition: raise Blocked(code)

def digest(data): return hashlib.sha256(data).hexdigest()

def no_links(path):
    for p in (path, *path.parents):
        if p.exists() or p.is_symlink():
            s = p.lstat()
            need(not p.is_symlink() and not (getattr(s,'st_file_attributes',0) & getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024)), 'REPARSE_PATH')

def strict_object(pairs):
    out = {}
    for k,v in pairs:
        need(k not in out,'DUPLICATE_JSON_KEY')
        out[k] = v
    return out

def read_json(data):
    return json.loads(data.decode('utf-8-sig'),object_pairs_hook=strict_object,
                      parse_constant=lambda _: (_ for _ in ()).throw(Blocked('NONFINITE_JSON')))

def shape(s):
    need(type(s) is str,'UNEXPECTED_FIELD_TYPE')
    t=s.strip()
    # Fixed booleans and counts only; never print content, paths, IDs, or individual characters.
    return {'length':len(s),'trimmed_length':len(t),'ascii_only':s.isascii(),
      'contains_whitespace':any(c.isspace() for c in s),
      'contains_digit':any(c.isdigit() for c in s),'contains_letter':any(c.isalpha() for c in s),
      'has_comma':',' in s,'has_semicolon':';' in s,'has_colon':':' in s,
      'has_slash':('/' in s or '\\' in s),'has_quote':('"' in s or "'" in s),
      'square_wrapped':t.startswith('[') and t.endswith(']'),
      'brace_wrapped':t.startswith('{') and t.endswith('}'),
      'paren_wrapped':t.startswith('(') and t.endswith(')'),
      'has_at': '@' in s,'has_equal':'=' in s,'has_dash':'-' in s,
      'contains_control':any(ord(c)<32 or ord(c)==127 for c in s),
      'ascii_decimal':bool(re.fullmatch(r'[0-9]+',s)),
      'known_mount_word_hits':[w for w in MOUNT_WORDS if re.search(r'(?<![A-Za-z0-9_])'+w+r'(?![A-Za-z0-9_])',t,re.I)],
      'semantic_status':'UNKNOWN'}

def decimal(s): return bool(re.fullmatch(r'[0-9]+',s))

def inspect(obj):
    need(type(obj) is dict and type(obj.get('CONTAINERS')) is list,'HISTORICAL_SCHEMA')
    rows=obj['CONTAINERS']; need(len(rows)==14,'EXPECTED_14_ROWS')
    ids=set(); mounts=[]; ports=[]; empty=0; configured=0; runtime=0
    for i,row in enumerate(rows,1):
        need(type(row) is dict,'ROW_TYPE')
        ident=row.get('id'); need(type(ident) is str and bool(re.fullmatch(r'[0-9a-f]{64}',ident)) and ident not in ids,'ROW_ID')
        ids.add(ident)
        m=row.get('mount_types');need(type(m) is str,'MOUNT_TYPE')
        if m=='': empty+=1
        else: mounts.append({'report_row':i,'field':'mount_types',**shape(m)})
        for field in ('configured_ports','runtime_ports'):
            ps=row.get(field);need(type(ps) is list,'PORT_LIST_TYPE')
            for j,p in enumerate(ps,1):
                need(type(p) is dict and type(p.get('host_port')) is str and type(p.get('container_port')) is str and type(p.get('loopback_only')) is bool,'PORT_SCHEMA')
                if field=='configured_ports': configured+=1
                else: runtime+=1
                if not decimal(p['host_port']):
                    ports.append({'report_row':i,'port_index':j,'field':field+'.host_port',**shape(p['host_port'])})
    need(empty==7 and len(mounts)==7 and configured==4 and runtime==1 and len(ports)==1 and ports[0]['field']=='configured_ports.host_port','EXPECTED_FIXED_8_FIELDS')
    return {'mount_fields':mounts,'host_port_fields':ports,'inspected':8,'resolved_semantics':0,'status':'DIAGNOSTIC_COMPLETE_REVIEW_REQUIRED'}

def self_test():
    rows=[{'id':f'{i:064x}','mount_types':'[volume]' if i<7 else '', 'configured_ports':[], 'runtime_ports':[]} for i in range(14)]
    p=lambda s:{'container_port':'1/tcp','host_port':s,'loopback_only':True}
    rows[0]['configured_ports']=[p('123'),p('456'),p('789'),p('synthetic:unknown')];rows[1]['runtime_ports']=[p('123')]
    a=inspect({'CONTAINERS':rows});assert a['inspected']==8 and a['resolved_semantics']==0
    assert 'synthetic:unknown' not in json.dumps(a) and a['mount_fields'][0]['known_mount_word_hits']==['volume']
    rows[0]['mount_types']=''
    try: inspect({'CONTAINERS':rows})
    except Blocked as e: assert str(e)=='EXPECTED_FIXED_8_FIELDS'
    else: raise AssertionError('must reject changed count')
    try: read_json(b'{"x":1,"x":2}')
    except Blocked: pass
    else: raise AssertionError('must reject duplicate key')
    print('SYNTHETIC_FIXTURES=PASS (4 assertions/groups; no actual report or Git accessed)')

def main():
    need(os.name=='nt','WINDOWS_REQUIRED'); need(ROOT.is_dir(),'ROOT_MISSING'); no_links(ROOT)
    script=Path(__file__).absolute(); no_links(script)
    need(script.parent==ROOT/'Testing'/'Scripts','SAVE_SOURCE_IN_TESTING_SCRIPTS')
    source=script.read_bytes(); runid=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]
    rundir=ROOT/'Testing'/'Runs'/('CJ_V11_D5C_8FIELD_R1_'+runid); no_links(rundir)
    rundir.mkdir(parents=True,exist_ok=False)
    (rundir/'SOURCE.py').write_bytes(source)
    result={'run_id':runid,'source_sha256':digest(source),'target':TARGET,'python':sys.version.split()[0], 'steps':[], 'status':'BLOCKED','inspected':0,'resolved_semantics':0}
    def git(label,*args,allowed=(0,)):
        # No shell, prompts, hooks or submodule recursion. Raw command output is not shared.
        env=dict(os.environ,GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never')
        proc=subprocess.run(['git','-c','core.hooksPath=NUL','-c','submodule.recurse=false','-C',str(ROOT),*args],capture_output=True,timeout=120,env=env)
        result['steps'].append({'step':label,'argv':list(args),'exit':proc.returncode,'stdout_sha256':digest(proc.stdout),'stderr_sha256':digest(proc.stderr)})
        need(proc.returncode in allowed,label+'_FAILED');return proc.stdout
    def gtext(label,*args): return git(label,*args).decode('utf-8').strip()
    error=None
    try:
        need(gtext('ROOT','rev-parse','--show-toplevel').replace('/','\\').casefold()==str(ROOT).casefold(),'ROOT_MISMATCH')
        need(gtext('BRANCH','branch','--show-current')=='main','NOT_MAIN')
        need(gtext('ORIGIN','remote','get-url','origin')==ORIGIN,'ORIGIN_MISMATCH')
        need(not git('TRACKED_CLEAN','status','--porcelain','-uno'),'TRACKED_DIRTY')
        for marker in ('MERGE_HEAD','CHERRY_PICK_HEAD','REVERT_HEAD','rebase-merge','rebase-apply'):
            q=Path(gtext('GIT_STATE','rev-parse','--git-path',marker)); q=q if q.is_absolute() else ROOT/q
            need(not q.exists(),'GIT_OPERATION_IN_PROGRESS')
        head=gtext('HEAD','rev-parse','HEAD');result['head_before']=head
        need(head in (OLD,TARGET),'UNEXPECTED_LOCAL_HEAD')
        remote=gtext('REMOTE','ls-remote','--exit-code','origin','refs/heads/main').split()
        need(remote==[TARGET,'refs/heads/main'],'REMOTE_MOVED_REVIEW_REQUIRED')
        if head!=TARGET:
            git('FETCH','fetch','--no-tags','--no-recurse-submodules','origin','refs/heads/main')
            need(gtext('FETCH_HEAD','rev-parse','FETCH_HEAD')==TARGET,'FETCH_HEAD_MOVED')
            git('ANCESTRY','merge-base','--is-ancestor',head,TARGET)
            added=git('ADDED_PATHS','diff','--name-only','--diff-filter=A','-z',head,TARGET).decode('utf-8').split('\0')
            for rel in filter(None,added):
                p=ROOT/rel;no_links(p);need(not p.exists(),'UNTRACKED_DESTINATION_COLLISION')
                for parent in p.parents:
                    if parent==ROOT: break
                    need(not parent.is_file(),'DESTINATION_PARENT_COLLISION')
            git('SYNC','merge','--ff-only','--no-overwrite-ignore','--no-edit',TARGET)
        need(gtext('HEAD_AFTER','rev-parse','HEAD')==TARGET,'HEAD_AFTER_MISMATCH')
        need(not git('TRACKED_CLEAN_AFTER','status','--porcelain','-uno'),'TRACKED_DIRTY_AFTER')
        for path,pin in PINS.items():
            f=ROOT/path;no_links(f);need(f.is_file(),'GOVERNANCE_FILE_MISSING')
            need(gtext('GOVERNANCE_BLOB','rev-parse',TARGET+':'+path)==pin,'GOVERNANCE_PIN_MISMATCH')
            need(gtext('GOVERNANCE_WORKTREE','hash-object','--path='+path,path)==pin,'GOVERNANCE_WORKTREE_MISMATCH')
        result['local_governance_sync']='PASS_SCOPED'
        for rel in (str(script.relative_to(ROOT)),str(rundir.relative_to(ROOT))):
            need(not git('EVIDENCE_UNTRACKED','ls-files','--',rel),'EVIDENCE_TRACKED')
        report=ROOT/REPORT;no_links(report);need(report.is_file(),'REPORT_MISSING')
        original=report.read_bytes();need(digest(original)==REPORT_SHA,'REPORT_SHA_MISMATCH')
        result['historical_report_sha256']=REPORT_SHA
        evidence=inspect(read_json(original))
        need(digest(report.read_bytes())==REPORT_SHA,'REPORT_CHANGED')
        need(digest(script.read_bytes())==digest(source),'SOURCE_CHANGED')
        result.update(evidence)
    except Blocked as e: error=str(e)
    except Exception as e: error='UNEXPECTED_'+type(e).__name__
    finally:
        if error: result['error']=error;result['status']='BLOCKED';result['inspected']=0;result['resolved_semantics']=0
        result['runtime']='NOT_EXECUTED';result['baseline_promotion']='NOT_AUTHORIZED';result['release']='V1_NO_GO'
        payload=(json.dumps(result,indent=2,ensure_ascii=True)+'\n').encode('utf-8')
        f=rundir/'RESULTS.json';f.write_bytes(payload)
        (rundir/'RESULTS.sha256').write_text(digest(payload)+'\n',encoding='ascii')
        print('RESULTS_SHA256='+digest(payload));print(json.dumps(result,indent=2,ensure_ascii=True));print('RESULTS_PATH='+str(f))
    return 1 if error else 0

if __name__=='__main__':
    if sys.argv[1:]==['--self-test']: self_test()
    elif len(sys.argv)==1:
        try: sys.exit(main())
        except Blocked as e: print('BLOCKED='+str(e));sys.exit(1)
    else: sys.exit('Unsupported arguments')
