"""P1-F R2 isolated and Windows Git-only joint acceptance. Never run old launchers."""
import ast, hashlib, importlib, io, json, os, pathlib, re, stat, subprocess, sys, unittest, uuid
from datetime import datetime, timezone
BASE=pathlib.Path(__file__).absolute().parent
NAME = 'CJ45'
ROOT=pathlib.Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
TARGET = 'dcdf719e57776dea5eef3dd3abd8efaf358ea4b2'
GOVERNANCE_PINS = {'TODOLIST.md': 'cee99cc35c41ce785d8c8832e0219a1329c1bf5c', 'docs/LESSONS_LEARNED.md': '62aae232b5a9c679b157ac9e51ce55889c00a405', 'docs/BASELINE_REGISTRY.json': '8d3d2757e933bd460a8a03e7483b50df7b09c97f', 'AGENTS.md': 'f416254d4d8add025fd9965a28a6bc423b480381', 'docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md': 'ebbeaccf263826656178f5c85b8854c5325d5138', 'docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md': '41b7377a435d3cbf95fc3c3251b7a5955c3e7e76', 'docs/BTWN_V1_0_Daily_Handover_2026-12-01_FINAL.md': '6317e4c3723002a6fcf7e069c34fc250c37a9391', 'docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md': 'ed854d226d7c014ee4145483c6e9f5e32db4686f', 'docs/BTWN_Docker_Collector_V1_1_Layered_Baseline_Contract.md': '1e84db578908f5cbaee0cb9179a7b22b01a27e55', 'docs/INDEX.md': 'a30bf6e08cd66d5d6e925960e1bb27b5e0f2a98c'}
MANIFEST = 'R45_SHA256.txt'
# Original pins independently derived from the two exact registered archives.
ORIGINAL_PINS = {'CJ_L3_P1AB_R3_WINDOWS.zip': '2c275eb32b91e6cc86b9d9e825618cbc57541edb96b2c8244384a4b062f7b1d3', 'CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip': 'c6ed1c4e109f715e97794f59aad998ed387ad797eb7eb1df128bf1a6fed86bce', 'CJ_L3_P1C_R2_WINDOWS.zip': 'dec27afd284d635b8668401afe1b68229ab0077c4d0807f0ae743fd50f1a4841', 'CJ_L3_P1D_R1_ISOLATED_EVIDENCE.zip': 'c25295251e41dfebbf942d761dd098767cbbef509fc6890d77276f68064ff2e2', 'CJ_L3_P1D_R1_WINDOWS.zip': 'c2c37b48c95cef8be3ae2ff87f399c40355606e8e5ce0d353c4a7d899b1e7f97', 'CJ_L3_P1E_R1_ISOLATED_EVIDENCE.zip': 'e147ae5df4fe0d793952ba4411dff716b236093479e798db3e6b5ba588b5c3b5', 'CJ_L3_P1E_R1_WINDOWS.zip': 'eaebc54c7f8b481815bff788460f268a744d2623692ac65a91cea91ebc7aab23', 'CJ_L3_P1E_R2_ISOLATED_EVIDENCE.zip': '6335746cd87d543b95cd5027431ff52ab28adfc3125c06efa3fa8fd2674de49e', 'CJ_L3_P1E_R2_WINDOWS.zip': '3fba34a86e0ec7e1d429e3d87ce60b0df7223eb2f56f2a34f829d441f0eb3ade', 'CJ_L3_P1F_R1_BUILD_FAILED_EVIDENCE.zip': '8c1484212596b070ea9f08bb6fcc228634ac296bb6d6aa8482f477dc7d248ef8', 'P1E_R2_README.md': '4f8506fbe30d037ef99307180061a3544bf367c370d13077897f5d6f55ced24e', 'P1E_R2_SOURCE_SHA256.txt': '35bc33dd624a15691cc5a68c7054e3deb01224b9dac6e3fc2a570f3856790b2a', 'P1E_README.md': '4c17f25436da32c5f521feca045c2f7d272a1e9654ad38d2fb234872b25c5895', 'P1E_SOURCE_SHA256.txt': '077e653d8b9a67fc3bab2d3c1db13a282f9f87d3224f2dd1fdcb25e7379a03b4', 'P1F_R2_README.md': '18dd9e2099ad7712ad0b947fbd15c92623e6f7fd1a655b48920e30b0bd0fd1ff', 'P1F_R2_SOURCE_SHA256.txt': '89b8a8e4f4a54c5f989c014a1633e92842d1ee6f2695b302eab2b66fb512087e', 'README.md': 'e4b07d0f6c3ce855ea0cd0f34596fa9d017bef87e8c5ceb29bd2a3c9724d40d4', 'REGISTRY_CONTRACT_41.json': '705c32ea7cabbe4be8a77a994837fcea2f0525a7213797ac1852bade3d518584', 'REGISTRY_CONTRACT_51.json': '9a9752c808dbf6d9acce54ede539e1ae820d929c313f5e0dff70bbd0c282dbbe', 'SOURCE_SHA256.txt': 'ad0c5477bd962e5912e10b6e339b8aa30212fcca892f5f1d20a9daf7954ce2fb', 'endpoint_compare.py': '385e5cd053bb7d6a2977d8a5524261d40aec7db2829cdd31bf41d32816d20fad', 'fault_evidence.py': 'd8084d1859aee153ad382a570e20786d5e03ec2a90564855fe3d016d99bbb16c', 'integrated_pipeline.py': '2e1a55d84bf0e6f30b1b2710d2179ecec0408fc9d05e33455fcd1556a6aedfa7', 'projection.py': '05736c39b3e86b3464ed21479eeca66362babd1b8cdecc14575ba783d2aaf2c9', 'run_p1d.py': '385f2aba03dcafd7172f42fced17956017556b272be8d47846ee5d6823b88e7b', 'run_p1e.py': '9dde9d6fc78997af91224ae0c0cc9e5ec40fb22aa8e57ea651ed0c71487413ad', 'run_p1e_r2.py': 'bba93c4f559ada97246058cb53965db8bd243aad572fc48abee088f91f21ddea', 'run_p1f_r2.py': '9529de63379e145f88670dca069198f08985b5ed191df2c6bf4b182a1a23dcac', 'sync_pr23.py': '995477f62092ece98f6f4d5770b6a8674b461c7a045fc5ebd9bc27f078e8ad8c', 'sync_pr24.py': 'fe3c24d29359cc151e5158056e235c4a5c40b67f4bbad00dc8a8133d086d357e', 'sync_pr25.py': 'd4f24b977e9be34eee309fcba1e580591918a2b2c623f79056891ba7290739b7', 'sync_pr27.py': '565def50a364f7982d76883aa08f7fcc30d18d7f46adc7f17862b35c371488fd', 'test_endpoint_compare.py': 'd1f17ea07caee2d4f8966f6bff6a9c552e2f330dd08ec75d584fccc3a3dc36c6', 'test_fault_evidence.py': '5c7fa162253ef507aa6a6c7f37836bd1953f0453e71a893f08eea9355b1a7f3e', 'test_integrated_pipeline.py': '11206638051d862412030dc51ec919001c59af1483500ec74a8dcfdfc808de97', 'test_projection.py': 'd9d279290c2f305879adee04033a62f394314f7778a3df86f2b7626c0c0ca3e2', 'test_transport.py': 'c73edb1f4430ca78ff3408c2fbaee76f110dbc9eb2485ac5915053520d798a3e', 'transport.py': '2fd780e5053dac70644f0f42ed85281f6a8c25ba46a4c5ff21077039032cac46'}
NEW_FILES = {'run_joint_r45.py', 'revalidate_build_r45.py', 'sync_joint_r45.py'}
FILES=set(ORIGINAL_PINS)|NEW_FILES
GROUPS = {'governance': 10, 'source_pins': 11, 'prior_evidence': 5, 'failed_evidence': 3, 'r2_package_pins': 7, 'r3_package_pins': 8, 'r3_evidence': 5, 'c_evidence': 6, 'c_package_pins': 10, 'd_evidence': 7, 'd_package_pins': 13, 'e_failed_evidence': 4, 'e_r1_package_pins': 21, 'registry_contract': 51, 'e_r2_evidence': 10, 'e_r2_package_pins': 28}
SUITES = [('AB', 'test_transport', 88), ('C', 'test_projection', 89), ('D', 'test_endpoint_compare', 65), ('E', 'test_fault_evidence', 46), ('F', 'test_integrated_pipeline', 32)]
HELPER_COUNT = 40
GATES=['SOURCE_FULL_CONFIG','DEPENDENCY_HELPER_FULL_CONFIG','FAILED_HELPER_FULL_CONFIG','HISTORICAL_ATTRIBUTE_MAPPING','NORMALIZED_PROJECTION_TRANSPORT','HELPER_CAPADD_TMPFS_CMD_ARGV_PROVENANCE']
class Blocked(Exception):pass
def need(ok,code):
    if not ok:raise Blocked(code)
def sha(b):return hashlib.sha256(b).hexdigest()
def check_path(p,kind):
    need(p.is_absolute() and '..' not in p.parts,'UNSAFE_PATH')
    for q in reversed((p,*p.parents)):
        s=q.lstat();need(not stat.S_ISLNK(s.st_mode) and not (getattr(s,'st_file_attributes',0)&1024),'REPARSE_PATH')
        need(stat.S_ISDIR(s.st_mode) if q!=p or kind=='dir' else stat.S_ISREG(s.st_mode),'NONREGULAR_PATH')
def read_file(p):
    check_path(p,'file');need(p.stat().st_size<=(16*1024*1024 if p.name in ORIGINAL_PINS and p.suffix=='.zip' else 4*1024*1024),'PACKAGE_FILE_LIMIT');return p.read_bytes()
def load_package(base=BASE):
    need(base.name==NAME,'PACKAGE_NAME');check_path(base,'dir')
    entries=list(base.iterdir());need(len(entries)==len(FILES)+1 and {p.name for p in entries}==FILES|{MANIFEST},'PACKAGE_EXACT_SET')
    manifest=read_file(base/MANIFEST);pins={}
    for line in manifest.decode('ascii').splitlines():
        h,sep,n=line.partition('  ');need(sep=='  ' and n in FILES and n not in pins and re.fullmatch('[0-9a-f]{64}',h),'MANIFEST_SCHEMA');pins[n]=h
    need(set(pins)==FILES,'MANIFEST_SET')
    need(all(pins[n]==h for n,h in ORIGINAL_PINS.items()),'ORIGINAL_PIN_DRIFT')
    data={}
    for n,h in pins.items():
        b=read_file(base/n);need(sha(b)==h,'SOURCE_HASH_MISMATCH');data[n]=b
    data[MANIFEST]=manifest;return data

def validate_helper_pins(raw):
    helper_ast=ast.parse(raw)
    assignments={n.targets[0].id:n.value for n in helper_ast.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
    need(ast.literal_eval(assignments['TARGET'])==TARGET,'HELPER_TARGET_DRIFT')
    need(ast.literal_eval(assignments['PINS'])==GOVERNANCE_PINS,'HELPER_GOVERNANCE_DRIFT')

def main():
    args=sys.argv[1:];isolated=args==['--isolated-synthetic']
    need((isolated and os.name!='nt') or (args==['--owner-windows-joint'] and os.name=='nt'),'MODE_NOT_ALLOWED')
    if not isolated:need(BASE==ROOT/'Testing'/'Scripts'/NAME,'CANONICAL_PACKAGE_PATH')
    data=load_package();sys.dont_write_bytecode=True
    validate_helper_pins(data['sync_joint_r45.py'])
    if not isolated:
        longest=max(len(str(BASE/n)) for n in data)
        need(longest<=240,'PACKAGE_PATH_BUDGET')
        need(len(str(ROOT/'Testing'/'Runs'/'CJ45_20000101_000000_123456789012'/'BUILD_REVALIDATION'/'CJ_Docker_Collector_v1.1_L3_P1F_R2'/max(ORIGINAL_PINS,key=len)))<=240,'RUN_PATH_BUDGET')
    # Only after exact-package verification; use the reviewed new writer for evidence.
    sys.path.insert(0,str(BASE));import fault_evidence as e
    need(pathlib.Path(e.__file__).absolute().parent==BASE,'EVIDENCE_MODULE_ORIGIN')
    parent=BASE.parent/'isolated_evidence' if isolated else ROOT/'Testing'/'Runs'
    if isolated and not parent.exists():parent.mkdir(exist_ok=False)
    check_path(parent,'dir')
    rid=datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')+'_'+uuid.uuid4().hex[:12]
    rd=parent/('CJ45_'+rid);rd.mkdir(exist_ok=False);saved=rd/'SOURCE';saved.mkdir(exist_ok=False)
    report=dict(run_id=rid,version='1.1-L3-P1F-JOINT-R4-FINAL',python=sys.version.split()[0],mode='ISOLATED_NON_WINDOWS_SYNTHETIC' if isolated else 'WINDOWS_GIT_SYNC_THEN_SYNTHETIC',reviewed_main=TARGET,registry='1.84',lessons_learned='3.61',standard='1.9',status='BLOCKED',local_sync='NOT_EXECUTED',source_pins={},tests={},total_passed=0,total_expected=sum(x[2] for x in SUITES)+HELPER_COUNT,unverified_gates=GATES,historical_semantics_resolved=0,runtime='NOT_EXECUTED',historical_runner='NOT_EXECUTED',baseline_approved=False,release='V1_NO_GO',actual_cli_compatibility='NOT_TESTED',capture_independence='NOT_VERIFIED',intervening_activity='NOT_VERIFIED',windows_filesystem_behavior='NOT_TESTED' if isolated else 'SYNTHETIC_TESTS_ONLY',durability='FILE_FSYNC_AND_READBACK_ONLY_NOT_CRASH_OR_ACL_PROOF',LL_PRECHECK='REVIEWED_3.61',LL_ERROR_RECORD='NONE_REPORTED_BY_THIS_RUN',LL_RETEST='NOT_EXECUTED',BASELINE_UPDATE='PENDING_SYNC')
    def write(root,name,b):return e.exclusive_write(root,name,b,4*1024*1024)
    def verify():
        need(load_package()==data,'SOURCE_CHANGED');need({p.name for p in saved.iterdir()}==set(data),'SAVED_SOURCE_SET');need(all(read_file(saved/n)==b for n,b in data.items()),'SAVED_SOURCE_DRIFT')
    def child(label,path,arguments,timeout,allow_blocked=False):
        cmd=[sys.executable,'-I','-B',str(path),*arguments]
        report[label+'_argv']=cmd
        try:
            cp=subprocess.run(cmd,capture_output=True,timeout=timeout,check=False);stdout,stderr=cp.stdout,cp.stderr;exit_code=cp.returncode
        except subprocess.TimeoutExpired as ex:
            stdout,stderr=ex.stdout or b'',ex.stderr or b'';exit_code=None
        # Preserve exact bounded child streams locally; never print raw Git output.
        report[label+'_exit']=exit_code
        report[label+'_stdout_sha256']=write(rd,label+'.stdout',stdout)
        report[label+'_stderr_sha256']=write(rd,label+'.stderr',stderr)
        need((allow_blocked or exit_code==0) and not stderr,label+'_FAILED');return stdout
    try:
        for n,b in data.items():report['source_pins'][n]={'sha256':e.exclusive_write(saved,n,b,16*1024*1024 if n in ORIGINAL_PINS and n.endswith('.zip') else 4*1024*1024),'size':len(b)}
        verify()
        buildraw=child('BUILD_REVALIDATION',saved/'revalidate_build_r45.py',[str(rd/'BUILD_REVALIDATION')],120)
        need(buildraw.decode('utf-8').splitlines()[-1]=='BUILD_CHECKS 23 PASS','BUILD_23_COUNT')
        rebuilt=rd/'BUILD_REVALIDATION'/'CJ_Docker_Collector_v1.1_L3_P1F_R2'
        need(set(x.name for x in rebuilt.iterdir())==set(ORIGINAL_PINS) and all(read_file(rebuilt/n)==data[n] for n in ORIGINAL_PINS),'BUILD_REPRODUCTION_BYTES')
        report['build_passed']=23;report['build_reproduction_files']=len(ORIGINAL_PINS)
        if not isolated:
            raw=child('SYNC',BASE/'sync_joint_r45.py',[],2400,allow_blocked=True)
            lines=raw.decode('utf-8').splitlines();need(lines and lines[0].startswith('RESULTS_SHA256=') and lines[-1].startswith('RESULTS_PATH='),'SYNC_REPORT_FORMAT')
            syncraw=('\n'.join(lines[1:-1])+'\n').encode();need(sha(syncraw)==lines[0].split('=',1)[1],'SYNC_REPORT_HASH')
            sync=json.loads(syncraw);report['sync_report_sha256']=sha(syncraw);report['sync_run_id']=sync['run_id'];report['sync_child_status']=sync['status'];report['local_sync']=sync['local_sync'];report['sync_child_error']=sync.get('error');report['sync_failed_registry_key']=sync.get('failed_registry_key');report['sync_failed_registry_field']=sync.get('failed_registry_field')
            need(sync['source_sha256']==sha(data['sync_joint_r45.py']) and sync['target']==TARGET and sync['status']=='JOINT_R45_LOCAL_SYNC_PASS_SCOPED' and report['SYNC_exit']==0 and sync['local_sync']=='PASS_SCOPED','SYNC_PROVENANCE_OR_GATE')
            for group,count in GROUPS.items():need(len(sync[group])==count and all(x['status']=='PASS' for x in sync[group]),'SYNC_GROUP_'+group)
            report['sync_counts']={g:len(sync[g]) for g in GROUPS};report['sync_git_calls']=len(sync['steps']);need(sync['owner_recovery']['restored_verified']==32,'OWNER_RECOVERY_GATE');report['owner_recovery']=sync['owner_recovery']
        verify()
        raw=child('SYNC_HELPER_SELFTEST',saved/'sync_joint_r45.py',['--self-test'],30)
        helper=json.loads(raw);need(helper['passed']==HELPER_COUNT and len(set(helper['synthetic_checks']))==HELPER_COUNT,'HELPER_COUNT');report['helper_passed']=HELPER_COUNT;report['total_passed']+=HELPER_COUNT
        # Execute only the pure source and tests from the exact saved copy. The evidence
        # writer used for launcher logging was imported from the verified identical package.
        sys.path.insert(0,str(saved))
        for mod in ('fault_evidence','transport','projection','endpoint_compare'):
            sys.modules.pop(mod,None)
        for label,module,count in SUITES:
            need(module not in sys.modules,'TEST_ALREADY_IMPORTED');m=importlib.import_module(module)
            need(pathlib.Path(m.__file__).absolute().parent==saved,'TEST_MODULE_ORIGIN')
            stream=io.StringIO();tr=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(m));log=stream.getvalue().encode()
            stats=dict(count=tr.testsRun,failures=len(tr.failures),errors=len(tr.errors),skipped=len(tr.skipped),expected_failures=len(tr.expectedFailures),unexpected_successes=len(tr.unexpectedSuccesses));stats['passed']=tr.testsRun-sum(v for k,v in stats.items() if k!='count');stats['log_sha256']=write(rd,label+'_TESTS.txt',log);report['tests'][label]=stats;report['total_passed']+=stats['passed']
            verify();need(tr.wasSuccessful() and stats['count']==count and stats['passed']==count,'TEST_ACCEPTANCE_'+label)
        for mod in ('fault_evidence','transport','projection','endpoint_compare'):
            need(pathlib.Path(sys.modules[mod].__file__).absolute().parent==saved,'CORE_MODULE_ORIGIN')
        # Preserve a representative complete chain and a blocked transport chain.
        import integrated_pipeline as f, test_integrated_pipeline as fi
        import transport as t, fault_evidence as fe
        need(pathlib.Path(f.__file__).absolute().parent==saved,'INTEGRATION_MODULE_ORIGIN')
        a,b=fi.endpoint(),fi.endpoint(); sample=f.run(rd,a,b)
        need(sample['status']==f.SUCCESS and len(sample['evidence_chain'])==12,'F_SAMPLE_CHAIN')
        a,b=fi.endpoint(),fi.endpoint(); b.replies[t.Op.CONTEXT_SHOW]=fe.SyntheticReply(t.Reply(timed_out=True));blocked=f.run(rd,a,b)
        need(blocked['status']=='BLOCKED' and blocked['primary_error']=='TRANSPORT_TIMEOUT','F_SAMPLE_BLOCKED')
        report['f_samples_sha256']=write(rd,'F_SAMPLES.json',(json.dumps([sample,blocked],indent=2)+'\n').encode())
        need(report['total_passed']==report['total_expected'],'TOTAL_COUNT');verify();report['LL_RETEST']='PASS_SCOPED_NEW_SYNTHETIC_ONLY';report['status']='PASS_SCOPED_SYNTHETIC_REVIEW_REQUIRED'
    except Blocked as ex:report['error']=str(ex);report['LL_ERROR_RECORD']='PENDING_REVIEW'
    except Exception as ex:report['error']='UNEXPECTED_'+type(ex).__name__;report['LL_ERROR_RECORD']='PENDING_REVIEW'
    # Final report is not accepted unless both exclusive writes and exact readbacks succeed.
    try:
        raw=(json.dumps(report,indent=2,ensure_ascii=True)+'\n').encode();digest=write(rd,'RESULTS.json',raw);write(rd,'RESULTS.sha256',(digest+'\n').encode('ascii'))
    except Exception as ex:
        print('BLOCKED_FINAL_EVIDENCE_SAVE='+type(ex).__name__);print('RUN_PATH='+str(rd));return 1
    print('RESULTS_SHA256='+digest);print(raw.decode(),end='');print('RESULTS_PATH='+str(rd/'RESULTS.json'))
    return 0 if report['status']=='PASS_SCOPED_SYNTHETIC_REVIEW_REQUIRED' else 1
if __name__=='__main__':
    try:sys.exit(main())
    except Blocked as ex:print('BLOCKED='+str(ex));sys.exit(1)
    except Exception as ex:print('BLOCKED_UNEXPECTED='+type(ex).__name__);sys.exit(1)
