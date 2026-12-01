"""D4-A isolated synthetic runner. No historical file or Docker access."""
import datetime, hashlib, json, pathlib, subprocess, sys, uuid

EXPECTED={'historical_adapter.py':'4638912e0e8fbb28d03384d572ad0841f2d421744d71474ddacb49caad52da1d','offline_tests.py':'5b97cd3e0694756dde9192e88d2f037e461e82b4ac805950a470698187af6db5'}
BASE=pathlib.Path(__file__).resolve().parent
ROOT=BASE.parents[2]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    r={'stage':'D3.4-ADAPTER-D4-A','version':'1.1-D4A','scope':'ISOLATED_SYNTHETIC_L1_L2','reviewed_main':'1f5d125fbccca018883e4debc7ad1758a3b5f404','standard':'1.6','lessons':'3.28','registry':'1.54','contract':'CJ-DOCKER-LAYERED-1.0','LL_PRECHECK':'PASS_REVIEWED_REFERENCE','BASELINE_PRECHECK':'PASS_SYNTHETIC_ONLY','LL_RETEST':'NOT_EXECUTED','LL_ERROR_RECORD':'NO_NEW_ERROR','BASELINE_UPDATE':'NO_CHANGE','python':sys.version.split()[0],'docker_commands':'NO','database_writes':'NO','f_drive_access':'NO','live_capture':'NOT_IMPLEMENTED','baseline_approved':False,'overall':'FAIL','error':'NONE'}
    out=None; code=1
    try:
        if len(sys.argv)!=2 or sys.argv[1]!='--isolated-synthetic':raise ValueError('EXPLICIT_SYNTHETIC_SCOPE_REQUIRED')
        if sys.platform=='win32':raise ValueError('WINDOWS_LAUNCHER_REVIEW_PENDING')
        out=ROOT/'Testing'/'Runs'/('CJ_V11_D4A_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(parents=True,exist_ok=False)
        r['source_sha256']={n:sha(BASE/n) for n in (*EXPECTED,'run_offline.py')}
        if any(r['source_sha256'][n]!=h for n,h in EXPECTED.items()):raise ValueError('SOURCE_HASH_MISMATCH')
        argv=[sys.executable,'-B',str(BASE/'offline_tests.py'),str(out/'Actual')];r['argv']=argv
        (out/'EXECUTION.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
        z=subprocess.run(argv,cwd=str(BASE),capture_output=True,timeout=60,check=False);r['child_exit_code']=z.returncode
        (out/'stdout.txt').write_bytes(z.stdout);(out/'stderr.txt').write_bytes(z.stderr)
        result=out/'Actual'/'RESULTS.json';r.update(json.loads(result.read_text()));r['inner_report_sha256']=sha(result)
        r['sources_unchanged']=all(sha(BASE/n)==h for n,h in r['source_sha256'].items())
        if z.returncode or r['passed']!=r['tests'] or not r['sources_unchanged']:raise ValueError('OFFLINE_GATE_FAILED')
        r['LL_RETEST']='PASS_SCOPED_SYNTHETIC';r['overall']='PASS_SCOPED_SYNTHETIC';code=0
    except Exception as e:r['error']=str(e);r['LL_ERROR_RECORD']='PENDING_SYNC';r['overall']='FAIL'
    finally:
        p=None;h='NOT_SAVED'
        if out:
            p=out/'FINAL_RESULTS.json';p.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');h=sha(p)
        print('========== FINAL REPORT ==========')
        for k,v in r.items():print(k+': '+json.dumps(v))
        print('Report path:',p);print('Report SHA256:',h);print('==================================')
    return code
if __name__=='__main__':sys.exit(main())
