"""CoupleJudge PR19 sync gate for L3 P1AB R2. No Docker/DB/F access.
Save the complete versioned package in Testing/Scripts.
No historical scripts are imported or executed. --self-test is synthetic only.
"""
import hashlib, json, os, stat, subprocess, sys, uuid
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
OLD='96c753e7be34f88f1f66cb50eff64f38f1f74062'
TARGET='34e599163b6c183d58523d4d5b87781a52557624'
CHECKPOINT='1c1993f81c096a0dfaeba2efc909be48707d6a9c'
ORIGIN='https://github.com/ccczzzh/CoupleJudge.git'
PINS={
'TODOLIST.md':'3a323e25bfd1b49221bb83605102b58a22f305e3',
'docs/LESSONS_LEARNED.md':'b695a6e684d3b42c10628c6a5da3218108fab49e',
'docs/BASELINE_REGISTRY.json':'22b193e82c919092d3766042b435d2fbd544507c',
'AGENTS.md':'f416254d4d8add025fd9965a28a6bc423b480381',
'docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md':'ebbeaccf263826656178f5c85b8854c5325d5138',
'docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md':'41b7377a435d3cbf95fc3c3251b7a5955c3e7e76',
'docs/BTWN_V1_0_Daily_Handover_2026-12-01_FINAL.md':'6317e4c3723002a6fcf7e069c34fc250c37a9391',
'docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md':'ed854d226d7c014ee4145483c6e9f5e32db4686f',
'docs/BTWN_Docker_Collector_V1_1_Layered_Baseline_Contract.md':'1e84db578908f5cbaee0cb9179a7b22b01a27e55',
'docs/INDEX.md':'a30bf6e08cd66d5d6e925960e1bb27b5e0f2a98c'}
CHANGED=set(list(PINS)[:3])
B='Testing/Scripts/CJ_Docker_Collector_v1.1_D4B/'
C='Testing/Scripts/CJ_Docker_Collector_v1.1_D4C/'
SOURCES={
B+'historical_adapter.py':'4638912e0e8fbb28d03384d572ad0841f2d421744d71474ddacb49caad52da1d',
B+'adapter_tests.py':'5b97cd3e0694756dde9192e88d2f037e461e82b4ac805950a470698187af6db5',
B+'network_validator.py':'862eed1e1981ed9e197695638a9cfe3b643b41545014aa0d7f2d5ef3af0b965a',
B+'compare.py':'6123fea9694a3e66c859c0b06e5ae52a545695224338ad20622e713dabff0c2b',
B+'comparator_tests.py':'5d2158d5d6ed8b6a650654b5f7a367fb2ceda50aa5e816149071ac80ad962b27',
B+'run_isolated.py':'d2e51debec2e961cc2418f0cecb77cecd37947ba81a434c2b0b885e3f508e243',
B+'SOURCE_SHA256.txt':'4c198e1fa6bfa2622085d40f3814d8b820967538dd09c37dc6eb9a9c8fec24e2',
C+'config_review.py':'b1ed61bd3cbf99238f256657ff0b50e2391dc1ca3dc0720db3b61c069e3f217b',
C+'config_tests.py':'82242cfc8705102118d625b6e36913b0d90e23cd6372306b0aaf377e4728cc7e',
C+'run_d4c.py':'f375bc35874ecd530d562b2e0e09de17ba83de1aa82b175b46d68fdbf1e03bd4',
C+'SOURCE_SHA256.txt':'3341f2813c07cee671dec0cecbc8df08622e070885a3d3b7ade2c1bf28ad635a'}
EVIDENCE={
'Testing/Runs/CJ_V11_D5C_8FIELD_R1_20261203_201613_c691ffe3/RESULTS.json':'12d03ed602584e6fb3885bccc483c5f3d0df112f72a4c492ecaf3e2a909dee14',
'Testing/Scripts/CJ_D5C_8Field_Review_R1.py':'7bf675a56dd7031405683aa22ef76eb10eb6c9e1cefac978d061a44af5262613',
'Testing/Reports/RECOVERY_R1_1_INSPECT_FIELDS_20261128_205012_a8b75ff2.json':'01a646e0caea61ea266261b3948e25f99e958cb1fc36e064f04ec4f618e784c8',
'Testing/Scripts/CJ_L3_P0_Sync_R1.py':'b36868e9a13a1ecd23c8a9c342e7c003ef2c7b112beac485577d0dc3ebc1ccd2',
'Testing/Runs/CJ_V11_L3_P0_SYNC_R2_20261203_203247_914eca64/RESULTS.json':'7675b77bfaa24f11c1bf5a9ebb525c7836b71f4efc4a3b306114922a62d1db36'}
class Blocked(Exception): pass
def need(ok,code):
    if not ok: raise Blocked(code)
def sha(b): return hashlib.sha256(b).hexdigest()
def no_links(p):
    for q in (p,*p.parents):
        if q.exists() or q.is_symlink():
            s=q.lstat(); need(not q.is_symlink() and not (getattr(s,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024)),'REPARSE_PATH')
def path_at(root,rel):
    p=Path(rel);need(not p.is_absolute() and not p.drive and '..' not in p.parts,'UNSAFE_RELATIVE_PATH');q=root/p;no_links(q);return q
def pairs(items):
    d={}
    for k,v in items: need(k not in d,'DUPLICATE_JSON_KEY');d[k]=v
    return d
def read_json(raw):
    return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=lambda _: (_ for _ in ()).throw(Blocked('NONFINITE_JSON')))
def check_pin(raw,pin): return sha(raw)==pin
def changed_paths(raw):
    rows=raw.decode('utf-8').split('\0'); need(rows[-1]=='','DIFF_FORMAT');rows=rows[:-1]
    need(len(rows)==len(set(rows))==3 and set(rows)==CHANGED,'UNEXPECTED_CHANGED_PATHS');return rows
def self_test():
    checks=[]
    def ok(label,fn): fn();checks.append(label)
    def reject(fn,code):
        try: fn()
        except Blocked as e: need(str(e)==code,'WRONG_ERROR')
        else: raise AssertionError('expected rejection')
    ok('exact_hash',lambda:need(check_pin(b'abc',sha(b'abc')),'hash'))
    ok('changed_hash',lambda:need(not check_pin(b'abd',sha(b'abc')),'hash'))
    ok('duplicate_json',lambda:reject(lambda:read_json(b'{"a":1,"a":2}'),'DUPLICATE_JSON_KEY'))
    ok('nonfinite_json',lambda:reject(lambda:read_json(b'{"a":NaN}'),'NONFINITE_JSON'))
    ok('exact_diff',lambda:changed_paths(('\0'.join(sorted(CHANGED))+'\0').encode()))
    ok('extra_diff',lambda:reject(lambda:changed_paths(b'other\0'),'UNEXPECTED_CHANGED_PATHS'))
    ok('traversal',lambda:reject(lambda:path_at(Path('.'),'../bad'),'UNSAFE_RELATIVE_PATH'))
    ok('pin_counts',lambda:need(len(PINS)==10 and len(SOURCES)==11 and len(EVIDENCE)==5,'PIN_COUNT'))
    print(json.dumps({'synthetic_checks':checks,'passed':len(checks),'scope':'SYNC_LAUNCHER_ONLY_NO_GIT_OR_RUNTIME'},indent=2))
def main():
    need(os.name=='nt','WINDOWS_REQUIRED'); no_links(ROOT);need(ROOT.is_dir(),'ROOT_MISSING')
    script=Path(__file__).absolute();no_links(script);need(script.parent==ROOT/'Testing'/'Scripts'/'CJ_Docker_Collector_v1.1_L3_P1AB_R2','SAVE_SOURCE_IN_TESTING_SCRIPTS')
    raw=script.read_bytes();runid=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]
    rd=ROOT/'Testing'/'Runs'/('CJ_V11_L3_P1AB_PR19_SYNC_R2_'+runid);no_links(rd);rd.mkdir(parents=True,exist_ok=False)
    (rd/'SOURCE.py').write_bytes(raw);(rd/'PRIVATE_GIT_OUTPUT').mkdir();(rd/'NO_HOOKS').mkdir()
    result={'run_id':runid,'source_sha256':sha(raw),'python':sys.version.split()[0],'target':TARGET,'checkpoint':CHECKPOINT,'status':'BLOCKED','local_sync':'NOT_VERIFIED','steps':[],'governance':[],'source_pins':[],'prior_evidence':[],'layer3_p1':'SYNC_GATE_ONLY','runtime':'NOT_EXECUTED','baseline_approved':False,'release':'V1_NO_GO'}
    def git(label,*args):
        # Reject inherited repository redirection/config injections. No prompts, shell or hooks.
        env={k:v for k,v in os.environ.items() if not k.upper().startswith('GIT_')};env.update(GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never',GIT_NO_REPLACE_OBJECTS='1',GIT_OPTIONAL_LOCKS='0')
        argv=['git','-c','core.hooksPath='+str(rd/'NO_HOOKS'),'-c','submodule.recurse=false','-c','fetch.recurseSubmodules=false','-C',str(ROOT),*args]
        i=len(result['steps'])+1;entry={'step':label,'argv':list(args),'exit':None};result['steps'].append(entry)
        try:
            p=subprocess.run(argv,capture_output=True,timeout=120,env=env)
            out,err=p.stdout,p.stderr;entry['exit']=p.returncode
        except subprocess.TimeoutExpired as e:
            out,err=e.stdout or b'',e.stderr or b'';entry['timeout']=True
        (rd/'PRIVATE_GIT_OUTPUT'/f'{i:03d}.stdout').write_bytes(out);(rd/'PRIVATE_GIT_OUTPUT'/f'{i:03d}.stderr').write_bytes(err)
        entry.update(stdout_sha256=sha(out),stderr_sha256=sha(err));need(entry['exit']==0,label+'_FAILED');return out
    def txt(label,*args): return git(label,*args).decode('utf-8').strip()
    try:
        need(txt('ROOT','rev-parse','--show-toplevel').replace('/','\\').casefold()==str(ROOT).casefold(),'ROOT_MISMATCH')
        need(txt('BRANCH','branch','--show-current')=='main','NOT_MAIN')
        need(txt('ORIGIN','remote','get-url','origin')==ORIGIN,'ORIGIN_MISMATCH')
        need(not git('TRACKED_CLEAN','status','--porcelain','-uno'),'TRACKED_DIRTY')
        for marker in ('MERGE_HEAD','CHERRY_PICK_HEAD','REVERT_HEAD','rebase-merge','rebase-apply','BISECT_START','sequencer'):
            p=Path(txt('GIT_STATE','rev-parse','--git-path',marker));p=p if p.is_absolute() else ROOT/p;no_links(p);need(not p.exists(),'GIT_OPERATION_IN_PROGRESS')
        head=txt('HEAD','rev-parse','HEAD');result['head_before']=head;need(head in (OLD,'e6977a430cf01831b2843badc007994ea7565e78',TARGET),'UNEXPECTED_LOCAL_HEAD')
        need(txt('REMOTE','ls-remote','--exit-code','origin','refs/heads/main').split()==[TARGET,'refs/heads/main'],'REMOTE_MOVED_REVIEW_REQUIRED')
        for rel in (script.parent.relative_to(ROOT).as_posix(),rd.relative_to(ROOT).as_posix()): need(not git('EVIDENCE_UNTRACKED','ls-files','--',rel),'EVIDENCE_TRACKED')
        if head!=TARGET:
            git('FETCH','fetch','--no-tags','--no-recurse-submodules','origin','refs/heads/main');need(txt('FETCH_HEAD','rev-parse','FETCH_HEAD')==TARGET,'FETCH_HEAD_MOVED')
            git('ANCESTRY','merge-base','--is-ancestor',head,TARGET)
            paths=changed_paths(git('DIFF_PATHS','diff','--name-only','-z',head,TARGET))
            need(not git('ADDED_PATHS','diff','--name-only','--diff-filter=A','-z',head,TARGET),'ADDED_PATHS_BLOCK')
            for rel in paths: need(path_at(ROOT,rel).is_file(),'TRACKED_DESTINATION_MISSING')
            git('SYNC','merge','--ff-only','--no-overwrite-ignore','--no-edit',TARGET)
        need(txt('HEAD_AFTER','rev-parse','HEAD')==TARGET,'HEAD_AFTER_MISMATCH');need(not git('TRACKED_CLEAN_AFTER','status','--porcelain','-uno'),'TRACKED_DIRTY_AFTER')
        need(txt('REMOTE_AFTER','ls-remote','--exit-code','origin','refs/heads/main').split()==[TARGET,'refs/heads/main'],'REMOTE_MOVED_REVIEW_REQUIRED')
        for path,pin in PINS.items():
            need(path_at(ROOT,path).is_file(),'GOVERNANCE_MISSING')
            need(txt('GOVERNANCE_BLOB','rev-parse',TARGET+':'+path)==pin,'GOVERNANCE_BLOB_MISMATCH')
            need(txt('GOVERNANCE_WORKTREE','hash-object','--path='+path,path)==pin,'GOVERNANCE_WORKTREE_MISMATCH')
            result['governance'].append({'path':path,'blob':pin,'status':'PASS'})
        result['local_sync']='PASS_SCOPED'
        registry=read_json(path_at(ROOT,'docs/BASELINE_REGISTRY.json').read_bytes());need(registry['version']=='1.63' and len(registry['records'])==294,'REGISTRY_VERSION_COUNT')
        need(registry['docker_collector_v1_1']['d5c_8field_r1']['resolved_semantics']==0,'HISTORICAL_SEMANTIC_DRIFT')
        need(registry['docker_collector_v1_1']['operational_baseline_approved'] is False,'BASELINE_PROMOTION')
        need(registry['docker_collector_v1_1']['l3_p0']['old_source_sha256_matched']==11 and registry['docker_collector_v1_1']['l3_p0']['historical_semantics_resolved']==0,'P0_EVIDENCE_DRIFT')
        need(registry['docker_collector_v1_1']['l3_p0']['baseline_approved'] is False and registry['docker_collector_v1_1']['l3_p0']['release']=='V1_NO_GO','P0_GATE_DRIFT')
        need(registry['docker_collector_v1_1']['l3_p1ab_r1']['failures']==1 and registry['docker_collector_v1_1']['l3_p1ab_r1']['passed']==69,'R1_FAILURE_EVIDENCE_DRIFT')
        need(registry['docker_collector_v1_1']['l3_p1ab_r1']['baseline_approved'] is False,'R1_BASELINE_PROMOTION')
        for group,items in [('source_pins',SOURCES),('prior_evidence',EVIDENCE)]:
            for rel,pin in items.items():
                p=path_at(ROOT,rel);actual=sha(p.read_bytes()) if p.is_file() else None
                result[group].append({'path':rel,'expected_sha256':pin,'actual_sha256':actual,'status':'PASS' if actual==pin else 'MISSING_OR_MISMATCH'})
        need(all(x['status']=='PASS' for x in result['source_pins']+result['prior_evidence']),'LOCAL_PIN_REVIEW_REQUIRED')
        need(sha(script.read_bytes())==sha(raw),'LAUNCHER_CHANGED');need(sha((rd/'SOURCE.py').read_bytes())==sha(raw),'SOURCE_COPY_CHANGED')
        result['status']='PR19_LOCAL_SYNC_PASS_SCOPED'
    except Blocked as e: result['error']=str(e)
    except Exception as e: result['error']='UNEXPECTED_'+type(e).__name__
    finally:
        data=(json.dumps(result,indent=2,ensure_ascii=True)+'\n').encode();(rd/'RESULTS.json').write_bytes(data);(rd/'RESULTS.sha256').write_text(sha(data)+'\n',encoding='ascii');print('RESULTS_SHA256='+sha(data));print(data.decode(),end='');print('RESULTS_PATH='+str(rd/'RESULTS.json'))
    return 0 if result['status']=='PR19_LOCAL_SYNC_PASS_SCOPED' else 1
if __name__=='__main__':
    if sys.argv[1:]==['--self-test']:self_test()
    elif len(sys.argv)==1:
        try:sys.exit(main())
        except Blocked as e:print('BLOCKED='+str(e));sys.exit(1)
    else:sys.exit('Unsupported arguments')
