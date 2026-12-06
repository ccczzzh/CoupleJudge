"""Saved launcher for CJ-NET-VALIDATOR 1.0, synthetic-only acceptance."""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import uuid

EXPECTED = {'network_validator.py':'862eed1e1981ed9e197695638a9cfe3b643b41545014aa0d7f2d5ef3af0b965a',
            'offline_tests.py':'306b907d53c250f0fb51a2fd14295e5ceca588e3888ed28f63f2988e2003f22f'}

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--isolated-fixture-root', help='Explicit override for a synthetic test package only; no runtime use')
    args=p.parse_args()
    root=pathlib.Path(args.isolated_fixture_root or r'E:\Code\Unity Hub\Code\CoupleJudge').resolve(strict=True)
    source=pathlib.Path(__file__).resolve().parent
    expected_dir=root/'Testing'/'Scripts'/'CJ_Network_Validator_v1.0'
    report={'stage':'CJ_NET_VALIDATOR_V1_OFFLINE_LOCAL','method':'CJ-NET-CANON-1','overall':'FAIL','error':'NONE','docker_commands':'NO','database_writes':'NO','f_drive_access':'NO','baseline_approved':'NO','historical_config_hash_match':'NOT_TESTED','v1_release':'NO_GO'}
    out=None; report_hash='NOT_SAVED'; status=1
    try:
        if source != expected_dir or expected_dir.resolve()!=expected_dir: raise ValueError('SOURCE_ROOT_MISMATCH')
        if not args.isolated_fixture_root and not (root/'.git').exists(): raise ValueError('PROJECT_ROOT_INVALID')
        if not args.isolated_fixture_root and os.name!='nt': raise ValueError('WINDOWS_PROJECT_REQUIRED')
        runs=root/'Testing'/'Runs'
        if runs.resolve()!=runs: raise ValueError('RUN_ROOT_REDIRECTED')
        run_id=datetime.datetime.now().strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]
        out=runs/('CJ_NET_VALIDATOR_V1_OFFLINE_'+run_id); out.mkdir(parents=True,exist_ok=False)
        report['run_id']=run_id; report['python']=sys.version.split()[0]
        report['source_sha256']={name:sha(source/name) for name in (*EXPECTED,'run_offline.py')}
        for name,value in EXPECTED.items():
            if (source/name).resolve()!=source/name or report['source_sha256'][name]!=value: raise ValueError('SOURCE_HASH_MISMATCH:'+name)
        command=[sys.executable,'-B',str(source/'offline_tests.py'),str(out/'Actual')]
        (out/'EXECUTION.json').write_text(json.dumps({'argv':command,'source_sha256':report['source_sha256'],'scope':'synthetic only'},indent=2)+'\n',encoding='utf-8')
        completed=subprocess.run(command,capture_output=True,timeout=60,check=False,cwd=str(root))
        (out/'stdout.txt').write_bytes(completed.stdout); (out/'stderr.txt').write_bytes(completed.stderr)
        report['child_exit_code']=completed.returncode
        inner=json.loads((out/'Actual'/'RESULTS.json').read_text(encoding='utf-8'))
        report['inner_report_sha256']=sha(out/'Actual'/'RESULTS.json')
        report['tests']=inner['tests']; report['passed']=inner['passed']; report['failures']=inner['failures']; report['errors']=inner['errors']; report['skipped']=inner['skipped']
        report['sources_unchanged']=all(sha(source/name)==value for name,value in report['source_sha256'].items())
        if completed.returncode!=0 or inner['overall']!='PASS_SCOPED_SYNTHETIC' or inner['tests']!=30 or inner['passed']!=30 or not report['sources_unchanged']: raise ValueError('OFFLINE_TEST_GATE_FAILED')
        report['overall']='PASS_SCOPED_SYNTHETIC'; status=0
    except Exception as ex:
        report['error']=str(ex) if isinstance(ex,ValueError) else type(ex).__name__
        if isinstance(ex,subprocess.TimeoutExpired) and out is not None:
            (out/'stdout.txt').write_bytes(ex.stdout or b''); (out/'stderr.txt').write_bytes(ex.stderr or b'')
    finally:
        if out is not None:
            try:
                result=out/'FINAL_RESULTS.json'; result.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8'); report_hash=sha(result)
            except OSError:
                status=1; report['overall']='FAIL'; report['error']='REPORT_SAVE_FAILED'
        print('========== FINAL REPORT ==========')
        for k,val in report.items(): print(k+': '+(json.dumps(val,ensure_ascii=True) if isinstance(val,dict) else str(val)))
        print('Report path:',out/'FINAL_RESULTS.json' if out is not None else 'NOT_CREATED')
        print('Report SHA256:',report_hash)
        print('==================================')
    return status

if __name__=='__main__': raise SystemExit(main())
