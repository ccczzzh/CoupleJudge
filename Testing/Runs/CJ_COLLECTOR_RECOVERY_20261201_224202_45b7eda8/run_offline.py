"""D3.4 PREP offline launcher; no Docker executable is invoked."""
import argparse, datetime, hashlib, json, os, pathlib, subprocess, sys, uuid

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(x,code):
    if not x:raise ValueError(code)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--isolated-fixture-root');ap.add_argument('--reviewed-main');a=ap.parse_args()
    r={'stage':'D3.4-PREP COLLECTOR OFFLINE','version':'1.0','overall':'FAIL','error':'NONE','live_capture':'NOT_IMPLEMENTED','docker_commands':'NO','database_writes':'NO','f_drive_access':'NO','baseline_approved':'NO','historical_config_hash_match':'NOT_TESTED','v1_release':'NO_GO'}
    out=None;h='NOT_SAVED';rc=1
    try:
        root=pathlib.Path(a.isolated_fixture_root or r'E:\Code\Unity Hub\Code\CoupleJudge').resolve(strict=True)
        base=root/'Testing'/'Scripts'/'CJ_Docker_Collector_v1.0';runs=root/'Testing'/'Runs';dep=base.parent/'CJ_Network_Validator_v1.0'/'network_validator.py'
        require(pathlib.Path(__file__).resolve().parent==base and base.resolve()==base and runs.resolve()==runs and dep.resolve()==dep,'PATH_REDIRECTED')
        if not a.isolated_fixture_root:require(os.name=='nt' and (root/'.git').exists() and a.reviewed_main,'PROJECT_OR_REVIEW_INVALID')
        run_id=datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8];out=runs/('CJ_DOCKER_COLLECTOR_PREP_'+run_id);out.mkdir(parents=True,exist_ok=False)
        r.update(run_id=run_id,python=sys.version.split()[0],scope='ISOLATED_SYNTHETIC' if a.isolated_fixture_root else 'WINDOWS_SYNTHETIC')
        paths={'collector.py':base/'collector.py','offline_tests.py':base/'offline_tests.py','run_offline.py':base/'run_offline.py','network_validator.py':dep}
        require(all(p.resolve()==p and p.is_file() for p in paths.values()),'SOURCE_MISSING_OR_REDIRECTED')
        r['source_sha256']={n:sha(p) for n,p in paths.items()}
        manifest=json.loads((base/'SOURCE_SHA256.json').read_text(encoding='utf-8'));require(r['source_sha256']==manifest,'SOURCE_HASH_MISMATCH')
        require(r['source_sha256']['network_validator.py']=='862eed1e1981ed9e197695638a9cfe3b643b41545014aa0d7f2d5ef3af0b965a','DEPENDENCY_HASH_MISMATCH')
        r['LL_PRECHECK']='ISOLATED_REVIEW_REFERENCE';r['BASELINE_PRECHECK']='PASS_SYNTHETIC_ONLY';r['LL_ERROR_RECORD']='NO_NEW_ERROR';r['BASELINE_UPDATE']='NO_CHANGE';r['LL_RETEST']='NOT_EXECUTED'
        if not a.isolated_fixture_root:
            def git(*args):
                z=subprocess.run(['git','-C',str(root),*args],capture_output=True,timeout=30,check=False);require(z.returncode==0,'GIT_FAILED:'+args[0]);return z.stdout.decode('utf-8').strip()
            require(git('rev-parse','HEAD')==a.reviewed_main and git('branch','--show-current')=='main' and git('status','--porcelain','-uno')=='','GIT_PRECHECK_FAILED')
            require(git('ls-remote','origin','refs/heads/main').split()[0]==a.reviewed_main,'REMOTE_CHANGED')
            reg=json.loads((root/'docs'/'BASELINE_REGISTRY.json').read_text(encoding='utf-8-sig'))
            for key,name in [('CJ_DOCKER_COLLECTOR_V1_CORE','collector.py'),('CJ_DOCKER_COLLECTOR_V1_TESTS','offline_tests.py'),('CJ_DOCKER_COLLECTOR_V1_LAUNCHER','run_offline.py'),('CJ_NET_VALIDATOR_V1_CORE','network_validator.py')]:
                pin=reg['records'][key];require(pin['type']=='SCRIPT_SHA256' and pin['value']==r['source_sha256'][name],'REGISTRY_SOURCE_HASH:'+key)
            ll=(root/'docs'/'LESSONS_LEARNED.md').read_text(encoding='utf-8-sig');std=(root/'docs'/'standards'/'DEVELOPMENT_FILE_STORAGE_STANDARD.md').read_text(encoding='utf-8-sig');require('**Version:** 1.6' in std,'STANDARD_CHANGED')
            r.update(reviewed_main=a.reviewed_main,registry_version=reg['version'],lessons_version=ll.split('**Version:** ')[1].split()[0],standard='1.6',LL_PRECHECK='PASS_SCOPED',BASELINE_PRECHECK='PASS_SYNTHETIC_ONLY')
            # Read only the pinned historical report; never expose its contents. Shape report for later adapter review.
            try:
                pin=reg['records']['R1_1_INSPECT_FIELDS_REPORT'];p=root/pathlib.Path(pin['object']);require(p.resolve()==p and p.is_relative_to(root) and p.is_file(),'HISTORICAL_REPORT_MISSING');require(sha(p)==pin['value'],'HISTORICAL_REPORT_HASH_MISMATCH')
                obj=json.loads(p.read_text(encoding='utf-8-sig'));r['historical_report_hash']='PASS';r['historical_report_shape']={k:(f'list[{len(x)}] keys={sorted(x[0]) if x and isinstance(x[0],dict) else []}' if isinstance(x,list) else f'object keys={sorted(x)[:40]}' if isinstance(x,dict) else type(x).__name__) for k,x in obj.items()} if isinstance(obj,dict) else {'type':type(obj).__name__,'length':len(obj) if isinstance(obj,list) else None}
            except Exception as ex:r['historical_report_hash']='REVIEW_REQUIRED';r['historical_report_error']=str(ex) if isinstance(ex,ValueError) else type(ex).__name__
        argv=[sys.executable,'-I','-B',str(paths['offline_tests.py']),str(out/'Actual')]
        (out/'EXECUTION.json').write_text(json.dumps({'argv':argv,'source_sha256':r['source_sha256'],'scope':r['scope'],'reviewed_main':a.reviewed_main,'registry_version':r.get('registry_version'),'method':'CJ-NET-CANON-1'},indent=2)+'\n',encoding='utf-8')
        z=subprocess.run(argv,capture_output=True,timeout=90,check=False,cwd=str(root));(out/'stdout.txt').write_bytes(z.stdout);(out/'stderr.txt').write_bytes(z.stderr);r['child_exit_code']=z.returncode
        p=out/'Actual'/'RESULTS.json';q=json.loads(p.read_text(encoding='utf-8'));r.update({k:q[k] for k in ('tests','passed','errors','failures','skipped')});r['inner_report_sha256']=sha(p);r['sources_unchanged']=all(sha(paths[n])==x for n,x in manifest.items());require(z.returncode==0 and r['passed']==r['tests']==30 and r['sources_unchanged'],'OFFLINE_GATE_FAILED');r['LL_RETEST']='PASS_SCOPED_SYNTHETIC';r['overall']='PASS_SCOPED_SYNTHETIC';rc=0
        if r.get('historical_report_hash')=='REVIEW_REQUIRED':r['overall']='PASS_SYNTHETIC_HISTORICAL_REFERENCE_BLOCKED';r['LL_ERROR_RECORD']='PENDING_SYNC';rc=1
    except Exception as ex:r['error']=str(ex) if isinstance(ex,ValueError) else type(ex).__name__;r['LL_ERROR_RECORD']='PENDING_SYNC'
    finally:
        if out:
            try:
                p=out/'FINAL_RESULTS.json';p.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');h=sha(p)
            except OSError:r['overall']='FAIL';r['error']='REPORT_SAVE_FAILED';rc=1
        print('========== FINAL REPORT ==========')
        for k,v in r.items():print(k+': '+(json.dumps(v,ensure_ascii=True) if isinstance(v,dict) else str(v)))
        print('Report path:',out/'FINAL_RESULTS.json' if out else 'NOT_CREATED');print('Report SHA256:',h);print('==================================')
    return rc
if __name__=='__main__':sys.exit(main())
