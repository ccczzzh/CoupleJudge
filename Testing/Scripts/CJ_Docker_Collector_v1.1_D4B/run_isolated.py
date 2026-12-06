"""Isolated synthetic D4-B runner; no Git or Docker transport."""
import datetime,hashlib,json,pathlib,subprocess,sys,uuid
BASE=pathlib.Path(__file__).resolve().parent
ROOT=BASE.parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    if sys.argv[1:]!=['--isolated-synthetic'] or sys.platform=='win32':raise SystemExit('ISOLATED_LINUX_ONLY')
    out=ROOT/'Testing'/'Runs'/('CJ_V11_D4B_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]);out.mkdir(exist_ok=False)
    r=dict(stage='D3.4-ADAPTER-D4-B',scope='ISOLATED_SYNTHETIC_METADATA_ONLY',reviewed_main='bdb4ff6a7f91755f2257b7f2d53f7bcf96195677',standard='1.6',lessons='3.29',registry='1.55',contract='CJ-DOCKER-LAYERED-1.0',python=sys.version.split()[0],LL_PRECHECK='PASS_REVIEWED_REFERENCE',BASELINE_PRECHECK='PASS_SYNTHETIC_ONLY',LL_ERROR_RECORD='NO_NEW_ERROR',LL_RETEST='NOT_EXECUTED',BASELINE_UPDATE='NO_CHANGE',docker_commands='NO',database_writes='NO',f_drive_access='NO',live_capture='NOT_IMPLEMENTED',baseline_approved=False,overall='FAIL',error='NONE')
    rc=1
    try:
        expected={name:hashval for hashval,name in (line.split() for line in (BASE/'SOURCE_SHA256.txt').read_text().splitlines())}
        r['source_sha256']={name:sha(BASE/name) for name in expected};r['manifest_sha256']=sha(BASE/'SOURCE_SHA256.txt')
        if r['source_sha256']!=expected:raise ValueError('SOURCE_HASH_MISMATCH')
        argv=[sys.executable,'-B',str(BASE/'comparator_tests.py'),str(out/'Actual')];r['argv']=argv
        (out/'EXECUTION.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
        z=subprocess.run(argv,capture_output=True,cwd=BASE,timeout=90,check=False);r['child_exit_code']=z.returncode
        (out/'stdout.txt').write_bytes(z.stdout);(out/'stderr.txt').write_bytes(z.stderr)
        p=out/'Actual'/'RESULTS.json';r.update(json.loads(p.read_text()));r['inner_report_sha256']=sha(p)
        r['sources_unchanged']=all(sha(BASE/name)==h for name,h in expected.items()) and sha(BASE/'SOURCE_SHA256.txt')==r['manifest_sha256']
        if z.returncode!=0 or r['passed']!=r['tests'] or not r['sources_unchanged']:raise ValueError('OFFLINE_GATE_FAILED')
        r['LL_RETEST']='PASS_SCOPED_SYNTHETIC';rc=0
    except Exception as e:r.update(overall='FAIL',error=str(e),LL_ERROR_RECORD='PENDING_SYNC')
    p=out/'FINAL_RESULTS.json';p.write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print('========== FINAL REPORT ==========');print(json.dumps(r,indent=2));print('Report path:',p);print('Report SHA256:',sha(p));print('==================================');return rc
if __name__=='__main__':sys.exit(main())
