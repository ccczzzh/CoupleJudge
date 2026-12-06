"""Versioned L3-P1AB-R3 launcher. Windows: Git-only sync, then pure synthetic tests.
Isolated non-Windows: synthetic tests only, no Git or real resources.
All executable sources saved into a unique run before dependent execution.
"""
import hashlib
import io
import json
import os
import pathlib
import stat
import subprocess
import sys
import unittest
import uuid
from datetime import datetime, timezone

BASE=pathlib.Path(__file__).absolute().parent
NAME='CJ_Docker_Collector_v1.1_L3_P1AB_R3'
ROOT=pathlib.Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
TARGET='db5c5ac32e074df200774023a270cb004824d6ed'
FILES={'transport.py','test_transport.py','sync_pr20.py','run_p1ab.py','README.md','CJ_L3_P1AB_R1_FAILED_EVIDENCE.zip','CJ_L3_P1AB_R2_WINDOWS.zip'}
GATES=['SOURCE_FULL_CONFIG','DEPENDENCY_HELPER_FULL_CONFIG','FAILED_HELPER_FULL_CONFIG','HISTORICAL_ATTRIBUTE_MAPPING','NORMALIZED_PROJECTION_TRANSPORT','HELPER_CAPADD_TMPFS_CMD_ARGV_PROVENANCE']
class Blocked(Exception): pass

def need(ok,code):
    if not ok: raise Blocked(code)
def sha(raw): return hashlib.sha256(raw).hexdigest()
def no_links(p):
    for q in (p,*p.parents):
        if q.exists() or q.is_symlink():
            s=q.lstat();need(not q.is_symlink() and not (getattr(s,'st_file_attributes',0)&getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',1024)),'REPARSE_PATH')
def write_new(path,data):
    no_links(path)
    with path.open('xb') as f: f.write(data)
    need(path.read_bytes()==data,'EVIDENCE_WRITE_VERIFY')
def load_package():
    need(BASE.name==NAME,'PACKAGE_DIRECTORY_NAME')
    no_links(BASE)
    manifest=BASE/'SOURCE_SHA256.txt';no_links(manifest);raw=manifest.read_bytes();pins={}
    for line in raw.decode('ascii').splitlines():
        h,sep,name=line.partition('  ')
        need(sep=='  ' and name in FILES and name not in pins and len(h)==64 and all(x in '0123456789abcdef' for x in h),'MANIFEST_SCHEMA')
        pins[name]=h
    need(set(pins)==FILES,'MANIFEST_FILE_SET')
    data={}
    for name,h in pins.items():
        path=BASE/name;no_links(path);need(path.is_file(),'SOURCE_MISSING')
        b=path.read_bytes();need(sha(b)==h,'SOURCE_HASH_MISMATCH');data[name]=b
    need(sha(data['CJ_L3_P1AB_R1_FAILED_EVIDENCE.zip'])=='1f1f7ab3689e9e98508eef251bdf56be14e869c9d9134066c9dc78ac6e7bd3a3','R1_ARCHIVE_PIN_MISMATCH')
    need(sha(data['CJ_L3_P1AB_R2_WINDOWS.zip'])=='3b0bd1fe374d355c5ccd53a139552b32051a01f9368f6ddbbf7bcfe6843b0f05','R2_ARCHIVE_PIN_MISMATCH')
    need(sha(data['transport.py'])=='2fd780e5053dac70644f0f42ed85281f6a8c25ba46a4c5ff21077039032cac46' and sha(data['test_transport.py'])=='c73edb1f4430ca78ff3408c2fbaee76f110dbc9eb2485ac5915053520d798a3e','R2_CORE_CHANGED')
    data[manifest.name]=raw
    return data

def execute():
    args=sys.argv[1:]
    isolated=args==['--isolated-synthetic']
    need((isolated and os.name!='nt') or (not args and os.name=='nt'),'MODE_NOT_ALLOWED')
    if not isolated:
        no_links(ROOT);need(BASE==ROOT/'Testing'/'Scripts'/NAME,'SAVE_PACKAGE_IN_CANONICAL_DIRECTORY')
    data=load_package()
    runid=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:8]
    parent=(BASE.parent/'isolated_evidence' if isolated else ROOT/'Testing'/'Runs')
    rd=parent/('CJ_V11_L3_P1AB_R3_'+runid);no_links(rd);rd.mkdir(parents=True,exist_ok=False)
    saved=rd/'SOURCE';saved.mkdir()
    report={'run_id':runid,'version':'1.1-L3-P1AB-R3','python':sys.version.split()[0],
            'mode':'ISOLATED_NON_WINDOWS_SYNTHETIC' if isolated else 'WINDOWS_GIT_SYNC_THEN_SYNTHETIC',
            'reviewed_main':TARGET,'registry':'1.64','lessons_learned':'3.41','standard':'1.9',
            'reviewed_p0_report_sha256':'7675b77bfaa24f11c1bf5a9ebb525c7836b71f4efc4a3b306114922a62d1db36',
            'r1_archive_sha256':'1f1f7ab3689e9e98508eef251bdf56be14e869c9d9134066c9dc78ac6e7bd3a3','r1_original_tests':70,'r2_added_tests':18,'status':'BLOCKED','local_sync':'NOT_EXECUTED','source_pins':{},'test_count':0,'passed':0,'failures':0,'errors':0,'skipped':0,
            'unverified_gates':GATES,'historical_semantics_resolved':0,'runtime':'NOT_EXECUTED','historical_runner':'NOT_EXECUTED',
            'baseline_approved':False,'release':'V1_NO_GO','actual_cli_compatibility':'NOT_TESTED',
            'BASELINE_PRECHECK':'PENDING','BASELINE_UPDATE':'PENDING_SYNC','LL_PRECHECK':'REVIEWED_3.41',
            'LL_ERROR_RECORD':'NONE_REPORTED_BY_THIS_RUN','LL_RETEST':'NOT_EXECUTED'}
    try:
        for name,b in data.items():
            write_new(saved/name,b);report['source_pins'][name]={'sha256':sha(b),'size':len(b)}
        need(load_package()==data,'SOURCE_CHANGED_BEFORE_EXECUTION')
        if not isolated:
            # Git-only helper, no transport command is executed. Full helper stdout stays local.
            argv=[sys.executable,'-I','-B',str(BASE/'sync_pr20.py')]
            report['sync_argv']=argv
            cp=subprocess.run(argv,capture_output=True,timeout=2400,check=False)
            write_new(rd/'SYNC.stdout',cp.stdout);write_new(rd/'SYNC.stderr',cp.stderr)
            report['sync_exit']=cp.returncode;report['sync_stdout_sha256']=sha(cp.stdout);report['sync_stderr_sha256']=sha(cp.stderr)
            # Parse stdout only as evidence, never as a command. Recompute reported JSON bytes.
            lines=cp.stdout.decode('utf-8').splitlines();need(lines and lines[0].startswith('RESULTS_SHA256=') and lines[-1].startswith('RESULTS_PATH='),'SYNC_REPORT_FORMAT')
            syncraw=('\n'.join(lines[1:-1])+'\n').encode('utf-8');need(sha(syncraw)==lines[0].split('=',1)[1],'SYNC_REPORT_SHA_MISMATCH')
            sync=json.loads(syncraw);need(sync['target']==TARGET and sync['source_sha256']==sha(data['sync_pr20.py']),'SYNC_PROVENANCE_MISMATCH')
            report['sync_report_sha256']=sha(syncraw);report['sync_run_id']=sync['run_id'];report['local_sync']=sync['local_sync'];report['sync_child_status']=sync['status'];report['sync_child_error']=sync.get('error')
            need(cp.returncode==0,'PR20_SYNC_FAILED')
            need(sync['target']==TARGET and sync['status']=='PR20_LOCAL_SYNC_PASS_SCOPED' and sync['local_sync']=='PASS_SCOPED','SYNC_GATE_MISMATCH')
            need(len(sync['governance'])==10 and len(sync['source_pins'])==11 and len(sync['prior_evidence'])==5 and len(sync['failed_evidence'])==3 and len(sync['r2_package_pins'])==7 and len(sync['registry_contract'])==19,'SYNC_COUNTS')
            need(all(x['status']=='PASS' for k in ('governance','source_pins','prior_evidence','failed_evidence','r2_package_pins','registry_contract') for x in sync[k]),'SYNC_PIN_FAILED')
            report['sync_report_sha256']=sha(syncraw);report['sync_run_id']=sync['run_id'];report['local_sync']='PASS_SCOPED'
            report['sync_counts']={'git':len(sync['steps']),'governance':10,'old_sources':11,'prior_evidence':5,'failed_evidence':3,'r2_package_pins':7,'registry_contract':19}
            report['BASELINE_PRECHECK']='PASS_SCOPED_LOCAL_OFFLINE_PINS'
        else:
            report['BASELINE_PRECHECK']='PASS_SCOPED_ISOLATED_PACKAGE_ONLY_WINDOWS_PENDING'
        need(load_package()==data and all((saved/n).read_bytes()==b for n,b in data.items()),'SOURCE_CHANGED_BEFORE_TEST')
        # Helper self-test does not execute Git or any real resource operations.
        helper_argv=[sys.executable,'-I','-B',str(saved/'sync_pr20.py'),'--self-test']
        helper=subprocess.run(helper_argv,capture_output=True,timeout=30,check=False)
        write_new(rd/'SYNC_HELPER_SELFTEST.stdout',helper.stdout);write_new(rd/'SYNC_HELPER_SELFTEST.stderr',helper.stderr)
        report.update(sync_helper_selftest_exit=helper.returncode,sync_helper_selftest_sha256=sha(helper.stdout))
        need(helper.returncode==0 and not helper.stderr,'SYNC_HELPER_SELFTEST_FAILED')
        helper_result=json.loads(helper.stdout);need(helper_result['passed']==20,'SYNC_HELPER_SELFTEST_COUNT')
        report['sync_helper_selftest_passed']=helper_result['passed']
        # Test only the immutable saved source copy. No subprocess for transport/testing.
        sys.dont_write_bytecode=True
        sys.path.insert(0,str(saved))
        need('transport' not in sys.modules and 'test_transport' not in sys.modules,'MODULE_ALREADY_IMPORTED')
        import test_transport
        import transport
        need(pathlib.Path(test_transport.__file__).parent==saved and pathlib.Path(transport.__file__).parent==saved,'MODULE_ORIGIN')
        suite=unittest.defaultTestLoader.loadTestsFromModule(test_transport)
        stream=io.StringIO();runner=unittest.TextTestRunner(stream=stream,verbosity=2);tr=runner.run(suite)
        log=stream.getvalue().encode('utf-8');write_new(rd/'TESTS.txt',log)
        report.update(test_count=tr.testsRun,passed=tr.testsRun-len(tr.failures)-len(tr.errors)-len(tr.skipped)-len(tr.expectedFailures)-len(tr.unexpectedSuccesses),failures=len(tr.failures),errors=len(tr.errors),skipped=len(tr.skipped),expected_failures=len(tr.expectedFailures),unexpected_successes=len(tr.unexpectedSuccesses),test_log_sha256=sha(log),transport_scope=transport.scope())
        need(load_package()==data and all((saved/n).read_bytes()==b for n,b in data.items()),'SOURCE_CHANGED_AFTER_TEST')
        need(tr.wasSuccessful() and tr.testsRun==88 and report['passed']==88,'TEST_ACCEPTANCE_FAILED')
        report['LL_RETEST']='PASS_SCOPED_NEW_SYNTHETIC_ONLY';report['status']='PASS_SCOPED_SYNTHETIC_REVIEW_REQUIRED'
    except Blocked as e:
        report['error']=str(e);report['LL_ERROR_RECORD']='PENDING_REVIEW'
    except Exception as e:
        report['error']='UNEXPECTED_'+type(e).__name__;report['LL_ERROR_RECORD']='PENDING_REVIEW'
    finally:
        b=(json.dumps(report,indent=2,ensure_ascii=True)+'\n').encode('utf-8')
        write_new(rd/'RESULTS.json',b);write_new(rd/'RESULTS.sha256',(sha(b)+'\n').encode('ascii'))
        print('RESULTS_SHA256='+sha(b));print(b.decode(),end='');print('RESULTS_PATH='+str(rd/'RESULTS.json'))
    return 0 if report['status']=='PASS_SCOPED_SYNTHETIC_REVIEW_REQUIRED' else 1

if __name__=='__main__':
    try: sys.exit(execute())
    except Blocked as e: print('BLOCKED='+str(e));sys.exit(1)
    except Exception as e: print('BLOCKED_UNEXPECTED='+type(e).__name__);sys.exit(1)
