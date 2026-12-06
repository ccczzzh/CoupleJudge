"""Saved isolated runner; source integrity checks precede synthetic execution."""
import datetime, hashlib, json, pathlib, subprocess, sys, uuid
BASE=pathlib.Path(__file__).resolve().parent
ROOT=BASE.parents[2]
OLD=BASE.parent/'CJ_Docker_Collector_v1.1_D4B'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    if sys.argv[1:]!=['--isolated-synthetic'] or sys.platform=='win32':raise SystemExit('ISOLATED_LINUX_ONLY')
    out=ROOT/'Testing'/'Runs'/('CJ_V11_D4C_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(exist_ok=False)
    r=dict(stage='D3.4-ADAPTER-D4-C',scope='ISOLATED_SYNTHETIC_SELECTED_CONFIG',reviewed_main='594e85e6237a6f0184abb3937f1412d830fb609b',standard='1.6',lessons='3.30',registry='1.56',contract='CJ-DOCKER-LAYERED-1.0',python=sys.version.split()[0],LL_PRECHECK='PASS_REVIEWED_REFERENCE',BASELINE_PRECHECK='PASS_SYNTHETIC_ONLY',LL_ERROR_RECORD='NO_NEW_ERROR',LL_RETEST='NOT_EXECUTED',BASELINE_UPDATE='NO_CHANGE',docker_commands='NO',database_writes='NO',f_drive_access='NO',live_capture='NOT_IMPLEMENTED',baseline_approved=False,overall='FAIL',error='NONE')
    rc=1
    try:
        expected={}
        for folder in (OLD,BASE):
            manifest=folder/'SOURCE_SHA256.txt'
            if folder==OLD and sha(manifest)!='4c198e1fa6bfa2622085d40f3814d8b820967538dd09c37dc6eb9a9c8fec24e2':raise ValueError('D4B_MANIFEST_HASH')
            for line in manifest.read_text().splitlines():
                h,name=line.split();p=folder/name
                if p.parent!=folder or p.is_symlink():raise ValueError('SOURCE_PATH')
                expected[p]=h
            expected[manifest]=sha(manifest)
        r['source_sha256']={str(p.relative_to(ROOT)):sha(p) for p in expected}
        if any(sha(p)!=h for p,h in expected.items()):raise ValueError('SOURCE_HASH_MISMATCH')
        code='import sys,runpy; sys.path[:0]=sys.argv[1:3]; sys.argv=sys.argv[3:]; runpy.run_path(sys.argv[0],run_name="__main__")'
        argv=[sys.executable,'-I','-B','-c',code,str(BASE),str(OLD),str(BASE/'config_tests.py'),str(out/'Actual')];r['argv']=argv
        (out/'EXECUTION.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
        z=subprocess.run(argv,capture_output=True,cwd=BASE,timeout=90,check=False);r['child_exit_code']=z.returncode
        (out/'stdout.txt').write_bytes(z.stdout);(out/'stderr.txt').write_bytes(z.stderr)
        p=out/'Actual'/'RESULTS.json';r.update(json.loads(p.read_text()));r['inner_report_sha256']=sha(p)
        r['sources_unchanged']=all(sha(p)==h for p,h in expected.items())
        if z.returncode or r['passed']!=r['tests'] or not r['sources_unchanged']:raise ValueError('OFFLINE_GATE_FAILED')
        r['LL_RETEST']='PASS_SCOPED_SYNTHETIC';rc=0
    except Exception as e:r.update(overall='FAIL',error=str(e),LL_ERROR_RECORD='PENDING_SYNC')
    p=out/'FINAL_RESULTS.json';p.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print('========== FINAL REPORT ==========');print(json.dumps(r,indent=2));print('Report path:',p);print('Report SHA256:',sha(p));print('==================================');return rc
if __name__=='__main__':sys.exit(main())
