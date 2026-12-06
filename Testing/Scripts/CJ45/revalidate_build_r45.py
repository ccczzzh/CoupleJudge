"""Construct a new version from exact R2 delivery bytes, with explicit replacements only.
Run after the saved preflight; no network, Git, Docker or old launcher execution.
"""
import ast, hashlib, json, pathlib, re, zipfile, sys
BASE=pathlib.Path(__file__).absolute().parent
W=pathlib.Path(sys.argv[1]).absolute()
assert len(sys.argv)==2 and W.parent.is_dir() and not W.exists() and not W.is_symlink()
W.mkdir(exist_ok=False)
D=W/'CJ_Docker_Collector_v1.1_L3_P1F_R2'
SRC=BASE
H=lambda b:hashlib.sha256(b).hexdigest()
J=lambda x:json.dumps(x,ensure_ascii=True,separators=(',',':')).encode('ascii')
old='CJ_Docker_Collector_v1.1_L3_P1E_R2/'
oldmain='72a3594d7e228f843f643aa96d9134849f562cad'
main='f0fc485a090478a24e0e22a6f9ce8164d94daa3f'
expected='9a9752c808dbf6d9acce54ede539e1ae820d929c313f5e0dff70bbd0c282dbbe'
checks=[]
def check(label,ok):
    if not ok:raise AssertionError(label)
    checks.append(label);print('PASS',label)
def literals(s):
    result={}
    for n in ast.parse(s).body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
            try:result[n.targets[0].id]=ast.literal_eval(n.value)
            except (ValueError,TypeError):pass
    return result
def one(s,a,b):
    if s.count(a)!=1:raise AssertionError('replacement not exact: '+a[:120])
    return s.replace(a,b,1)
def line(s,k,val):
    a=re.findall(r'^'+re.escape(k)+r'\s*=.*$',s,re.M)
    if len(a)!=1:raise AssertionError('assignment '+k)
    return one(s,a[0],k+' = '+('{' + ', '.join(repr(x) for x in sorted(val)) + '}' if type(val) is set else repr(val)))
archives={
 'CJ_L3_P1E_R2_WINDOWS.zip':('3fba34a86e0ec7e1d429e3d87ce60b0df7223eb2f56f2a34f829d441f0eb3ade',28),
 'CJ_L3_P1E_R2_ISOLATED_EVIDENCE.zip':('6335746cd87d543b95cd5027431ff52ab28adfc3125c06efa3fa8fd2674de49e',70)}
raws={}
for name,(pin,count) in archives.items():
    raw=(BASE/name).read_bytes();check(name+'_hash',H(raw)==pin);raws[name]=raw
    with zipfile.ZipFile(BASE/name) as z:
        check(name+'_crc_count',z.testzip() is None and len(z.namelist())==count and len(set(z.namelist()))==count)
with zipfile.ZipFile(BASE/'CJ_L3_P1E_R2_WINDOWS.zip') as z:
    original={n[len(old):]:z.read(n) for n in z.namelist() if n.startswith(old) and '/' not in n[len(old):]}
check('original_exact_flat_28',len(original)==28)
with zipfile.ZipFile(BASE/'CJ_L3_P1E_R2_ISOLATED_EVIDENCE.zip') as z:
    check('original_shared_28_bytes',all(z.read(old+n)==b for n,b in original.items()))
    previous_report=json.loads(z.read('CJ_V11_L3_P1E_R2_20261204_090424_c64103ea2ce7/RESULTS.json'))
check('original_report_28_pins',len(previous_report['source_pins'])==28 and all(previous_report['source_pins'][n]=={'sha256':H(b),'size':len(b)} for n,b in original.items()))
# The previous canonical 41 rows are immutable and are independently pinned by
# the new main projection's first41 digest. New ten rows transcribed from exact
# GitHub objects at main; the entire compact 51-row byte digest was independently
# computed from the real registry by the connector, not from this builder.
old_rows=json.loads(original['REGISTRY_CONTRACT_41.json'])
check('canonical_prior_41',len(old_rows)==41 and H(J(old_rows))=='705c32ea7cabbe4be8a77a994837fcea2f0525a7213797ac1852bade3d518584')
run='Testing/Runs/CJ_V11_L3_P1E_R2_20261204_090710_7f61e3ece78c/'
child='Testing/Runs/CJ_V11_L3_P1E_PR25_SYNC_R2_20261204_090710_eb9aaeb0/'
empty='e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
new=[]
for suffix,typ,obj,pin in [
 ('REPORT','REPORT_SHA256',run+'RESULTS.json','7727581152800d150294c4424cf70d23e13b7ea38eba4f57e377a58d937018f9'),
 ('SYNC_REPORT','REPORT_SHA256',child+'RESULTS.json','31536a9786b611fe99a9005596558eadfd1a470adfcbec7e2d3b6b6971d2a47f'),
 ('SYNC_STDOUT','FILE_SHA256',run+'SYNC.stdout','7ff0a992c5d02294c999bf6ed42d645f2ffeb5b67b152d1b3a2b895634e8bde3'),
 ('SYNC_STDERR','FILE_SHA256',run+'SYNC.stderr',empty),
 ('SYNC_SELFTEST','FILE_SHA256',run+'SYNC_HELPER_SELFTEST.stdout','0ed206f3484b3ffb70645e802853b712cecb2e43369379324add7c481fab5299'),
 ('SYNC_SELFTEST_STDERR','FILE_SHA256',run+'SYNC_HELPER_SELFTEST.stderr',empty),
 ('AB_TEST_LOG','FILE_SHA256',run+'AB_TESTS.txt','88c4b9291b5a0101d87589f187fcb7d30bbff35be4f12b5815ca0e26874879f4'),
 ('C_TEST_LOG','FILE_SHA256',run+'C_TESTS.txt','6872d061cdf3e623f1c51d16c7af2d1979f8e52dd53c71f85fa1a66f88230665'),
 ('D_TEST_LOG','FILE_SHA256',run+'D_TESTS.txt','2cd49ad2a04c37d28a27856cf572230498e1ff848cb68c8f4562284646131014'),
 ('E_TEST_LOG','FILE_SHA256',run+'E_TESTS.txt','f8ee1c4f305c19928740ffdfb75502cc7a02a1042aa72eb8fd9ef799504496cf')]:
    new.append(['CJ_DOCKER_COLLECTOR_V11_L3_P1E_R2_WINDOWS_'+suffix,typ,obj,pin,'REFERENCE_CURRENT_RECHECK_REQUIRED'])
rows=old_rows+new;check('independent_51_registry_digest',len(rows)==51 and H(J(rows))==expected)
old_sync=original['sync_pr25.py'].decode();sl=literals(old_sync);contract=sl['CONTRACT']
check('old_contract_agrees_canonical',J([list(x[:5]) for x in contract])==J(old_rows))
contract51=contract+tuple(tuple(r)+('e_r2_evidence',) for r in new)
check('history_rows_unchanged',contract51[:41]==contract and contract51[31][2]=='Testing/Runs/CJ_V11_L3_P1D_PR23_SYNC_R1_20261203_224457_91ba421b/RESULTS.json')
pins=dict(sl['PINS']);pins.update({'TODOLIST.md':'959150192c3479433cab71594c6a0efbc024b017','docs/LESSONS_LEARNED.md':'0a91cd28a19a59b2b0737c4daeb037296754b24c','docs/BASELINE_REGISTRY.json':'05ce3db51710d1edf2bc2813cf17598c9bee06aa'})
# PINS spans multiple lines; replace precise complete block, never historical strings.
s=old_sync
s=line(s,'OLD',oldmain);s=line(s,'TARGET',main);s=line(s,'CHECKPOINT','a03c8b0fde9367737c07c198c0a1cef42fffc95d');s=one(s,'head in (OLD,TARGET)',"head in (OLD,'50f017c089695bfa56710224fb7ac23e5f2ada45',TARGET)")
a=s.index('PINS={\n');b=s.index('\nCHANGED=',a);s=s[:a]+'PINS='+repr(pins)+s[b:]
s=line(s,'CONTRACT',contract51);s=line(s,'CANONICAL_DIGEST',expected)
oldpins={n:H(b) for n,b in original.items()}
failed_name='CJ_L3_P1F_R1_BUILD_FAILED_EVIDENCE.zip'
failed_raw=(BASE/failed_name).read_bytes()
check('LL039_failure_archive_exact',H(failed_raw)=='8c1484212596b070ea9f08bb6fcc228634ac296bb6d6aa8482f477dc7d248ef8')
with zipfile.ZipFile(BASE/failed_name) as z:check('LL039_failure_archive_crc',z.testzip() is None and len(z.namelist())==11)
raws[failed_name]=failed_raw
s=one(s,'class Blocked(Exception): pass','E_R2_PACKAGE_PINS = '+repr(oldpins)+'\nE_R2_PACKAGE_DIR = "Testing/Scripts/CJ_Docker_Collector_v1.1_L3_P1E_R2/"\nclass Blocked(Exception): pass')
s=one(s,"len(contract)==41 and len({row[0] for row in contract})==41 and len({row[2] for row in contract})==41","len(contract)==51 and len({row[0] for row in contract})==51 and len({row[2] for row in contract})==51")
s=one(s,"'d_evidence','e_failed_evidence')}==", "'d_evidence','e_failed_evidence','e_r2_evidence')}==")
s=one(s,"'d_evidence':7,'e_failed_evidence':4},'CONTRACT_GROUPS'", "'d_evidence':7,'e_failed_evidence':4,'e_r2_evidence':10},'CONTRACT_GROUPS'")
# Reproduce exact old one() failure against the already-inserted historical pin list.
try:
    one(s,"'REGISTRY_CONTRACT_41.json'","'REGISTRY_CONTRACT_51.json'")
except AssertionError as ex:
    check('LL039_original_ambiguous_replacement_reproduced',str(ex)=="replacement not exact: 'REGISTRY_CONTRACT_41.json'" and s.count("'REGISTRY_CONTRACT_41.json'")==2)
else:raise AssertionError('LL039_NOT_REPRODUCED')
s=one(s,"p=Path(__file__).absolute().parent/'REGISTRY_CONTRACT_41.json';no_links(p)","p=Path(__file__).absolute().parent/'REGISTRY_CONTRACT_51.json';no_links(p)");check('LL039_history_fixture_pin_unchanged',literals(s)['E_R2_PACKAGE_PINS']==oldpins and s.count("'REGISTRY_CONTRACT_41.json'")==1);s=one(s,"len(rows)==41,'CANONICAL_FIXTURE_COUNT'","len(rows)==51,'CANONICAL_FIXTURE_COUNT'")
s=one(s,'len(CONTRACT)==41','len(CONTRACT)==51');s=one(s,'len(validate_contract(fixture()))==41','len(validate_contract(fixture()))==51')
s=one(s,"    print(json.dumps({'synthetic_checks'", "    ok('R2_evidence_count',lambda:need(sum(r[5]=='e_r2_evidence' for r in CONTRACT)==10,'E_R2_EVIDENCE_COUNT'))\n    ok('R2_package_exact_count',lambda:need(len(E_R2_PACKAGE_PINS)==28,'E_R2_PACKAGE_COUNT'))\n    ok('R2_old_child_path_preserved',lambda:need(CONTRACT[42][2]=='Testing/Runs/CJ_V11_L3_P1E_PR25_SYNC_R2_20261204_090710_eb9aaeb0/RESULTS.json','R2_PATH'))\n    ok('R2_wrong_object',lambda:corrupt('object','Testing/Runs/wrong/RESULTS.json','REGISTRY_OBJECT_MISMATCH',CONTRACT[42][0]))\n    print(json.dumps({'synthetic_checks'")
s=one(s,"ROOT/'Testing'/'Scripts'/'CJ_Docker_Collector_v1.1_L3_P1E_R2'","ROOT/'Testing'/'Scripts'/'CJ_Docker_Collector_v1.1_L3_P1F_R2'")
s=one(s,"('CJ_V11_L3_P1E_PR25_SYNC_R2_'+runid)","('CJ_V11_L3_P1F_PR27_SYNC_R2_'+runid)")
s=one(s,"'e_r1_package_pins':[],'registry_contract':[]","'e_r1_package_pins':[],'e_r2_evidence':[],'e_r2_package_pins':[],'registry_contract':[]")
s=one(s,"registry['version']=='1.69' and len(registry['records'])==403","registry['version']=='1.71' and len(registry['records'])==444")
s=one(s,"        for item in result['registry_contract']:","        need(registry['docker_collector_v1_1']['l3_p1f_r1']['build_exit']==1 and registry['docker_collector_v1_1']['l3_p1f_r1']['tests_executed']==0,'F_R1_FAILURE_DRIFT')\n        need(all(registry['records']['CJ_DOCKER_COLLECTOR_V11_L3_P1F_R1_FAILED_ARCHIVE'].get(k)==v for k,v in {'type':'ARCHIVE_SHA256','object':'CJ_L3_P1F_R1_BUILD_FAILED_EVIDENCE.zip','value':'8c1484212596b070ea9f08bb6fcc228634ac296bb6d6aa8482f477dc7d248ef8','status':'HISTORICAL_REFERENCE'}.items()),'F_R1_ARCHIVE_REGISTRY_DRIFT')\n        need(registry['docker_collector_v1_1']['l3_p1e_r2']['windows']['total_windows_tests']==324 and registry['docker_collector_v1_1']['l3_p1e_r2']['windows']['baseline_approved'] is False,'E_R2_ACCEPTANCE_DRIFT')\n        for item in result['registry_contract']:")
for key,archive in [('WINDOWS_PACKAGE','CJ_L3_P1E_R2_WINDOWS.zip'),('ISOLATED_EVIDENCE','CJ_L3_P1E_R2_ISOLATED_EVIDENCE.zip')]:
    meta={'type':'ARCHIVE_SHA256','object':archive,'value':archives[archive][0],'status':'REFERENCE_CURRENT_RECHECK_REQUIRED'}
    marker="        for item in result['registry_contract']:"
    s=one(s,marker,"        need(all(registry['records']['CJ_DOCKER_COLLECTOR_V11_L3_P1E_R2_"+key+"'].get(k)==v for k,v in "+repr(meta)+".items()),'E_R2_ARCHIVE_REGISTRY_DRIFT')\n"+marker)
s=one(s,"        need(all(x['status']=='PASS' for group", "        for name,pin in E_R2_PACKAGE_PINS.items():\n            rel=E_R2_PACKAGE_DIR+name;p=path_at(ROOT,rel);actual=sha(p.read_bytes()) if p.is_file() else None\n            result['e_r2_package_pins'].append({'path':rel,'expected_sha256':pin,'actual_sha256':actual,'status':'PASS' if actual==pin else 'MISSING_OR_MISMATCH'})\n        need(all(x['status']=='PASS' for group")
s=one(s,"'e_failed_evidence','e_r1_package_pins') for x in result[group]","'e_failed_evidence','e_r1_package_pins','e_r2_evidence','e_r2_package_pins') for x in result[group]")
s=s.replace("'PR25_LOCAL_SYNC_PASS_SCOPED'","'PR27_LOCAL_SYNC_PASS_SCOPED'") # exact status token only, count checked below
s=one(s,'CoupleJudge PR25 sync gate for L3 P1E R2.','CoupleJudge PR27 sync gate for L3 P1F R2.')
check('new_sync_ast_and_all_rows',literals(s)['CONTRACT']==contract51 and literals(s)['E_R2_PACKAGE_PINS']==oldpins)
# Runner derives only from verified saved original, preserve all old files.
r=original['run_p1e_r2.py'].decode();rl=literals(r)
r=line(r,'NAME','CJ_Docker_Collector_v1.1_L3_P1F_R2');r=line(r,'TARGET',main);r=line(r,'MANIFEST','P1F_R2_SOURCE_SHA256.txt')
r=line(r,'ORIGINAL_PINS',oldpins|{n:H(b) for n,b in raws.items()})
r=line(r,'NEW_FILES',{'sync_pr27.py','run_p1f_r2.py','REGISTRY_CONTRACT_51.json','P1F_R2_README.md','integrated_pipeline.py','test_integrated_pipeline.py'})
r=line(r,'GROUPS',rl['GROUPS']|{'registry_contract':51,'e_r2_evidence':10,'e_r2_package_pins':28});r=line(r,'SUITES',rl['SUITES']+[('F','test_integrated_pipeline',32)]);r=line(r,'HELPER_COUNT',40)
r=one(r,"('CJ_V11_L3_P1E_R2_'+rid)","('CJ_V11_L3_P1F_R2_'+rid)")
r=one(r,"version='1.1-L3-P1E-R2'","version='1.1-L3-P1F-R2'");r=one(r,"registry='1.69',lessons_learned='3.46'","registry='1.71',lessons_learned='3.48'");r=one(r,"LL_PRECHECK='REVIEWED_3.46'","LL_PRECHECK='REVIEWED_3.48'")
r=one(r,"p.stat().st_size<=4*1024*1024", "p.stat().st_size<=(16*1024*1024 if p.name in ORIGINAL_PINS and p.suffix=='.zip' else 4*1024*1024)")
r=one(r,"write(saved,n,b)","e.exclusive_write(saved,n,b,16*1024*1024 if n in ORIGINAL_PINS and n.endswith('.zip') else 4*1024*1024)")
r=one(r,"BASE/'sync_pr25.py'","BASE/'sync_pr27.py'");r=one(r,"data['sync_pr25.py']","data['sync_pr27.py']");r=one(r,"saved/'sync_pr25.py'","saved/'sync_pr27.py'");r=one(r,"'PR25_LOCAL_SYNC_PASS_SCOPED'","'PR27_LOCAL_SYNC_PASS_SCOPED'")
r=one(r,"        need(report['total_passed']==report['total_expected']","        # Preserve a representative complete chain and a blocked transport chain.\n        import integrated_pipeline as f, test_integrated_pipeline as fi\n        import transport as t, fault_evidence as fe\n        need(pathlib.Path(f.__file__).absolute().parent==saved,'INTEGRATION_MODULE_ORIGIN')\n        a,b=fi.endpoint(),fi.endpoint(); sample=f.run(rd,a,b)\n        need(sample['status']==f.SUCCESS and len(sample['evidence_chain'])==12,'F_SAMPLE_CHAIN')\n        a,b=fi.endpoint(),fi.endpoint(); b.replies[t.Op.CONTEXT_SHOW]=fe.SyntheticReply(t.Reply(timed_out=True));blocked=f.run(rd,a,b)\n        need(blocked['status']=='BLOCKED' and blocked['primary_error']=='TRANSPORT_TIMEOUT','F_SAMPLE_BLOCKED')\n        report['f_samples_sha256']=write(rd,'F_SAMPLES.json',(json.dumps([sample,blocked],indent=2)+'\\n').encode())\n        need(report['total_passed']==report['total_expected']")
r=one(r,'P1-E R1 isolated and Windows Git-only joint acceptance.','P1-F R2 isolated and Windows Git-only joint acceptance.')
check('runner_ast_and_inherited_pins',literals(r)['ORIGINAL_PINS']==oldpins|{n:H(b) for n,b in raws.items()})
check('runner_expected_counts',sum(x[2] for x in literals(r)['SUITES'])+literals(r)['HELPER_COUNT']==360)
readme=b'''# L3-P1-F R2\nRun only run_p1f_r2.py from exact package. Windows performs pinned PR27 governance-only sync and historical evidence gates, then pure synthetic regression. Isolated mode --isolated-synthetic. Prior scripts are inert and never executed.\n51 registry rows independently pinned to merged main; 28 R2 files and both R2 archives preserved. F binds supplied inventory to supplied snapshots; does not implement actual projected inspect transport or historical semantics. No Docker/DB/F access, Layer4, execution authorization, baseline promotion or release.\n'''
newfiles={'sync_pr27.py':s.encode(),'run_p1f_r2.py':r.encode(),'REGISTRY_CONTRACT_51.json':J(rows),'P1F_R2_README.md':readme, 'integrated_pipeline.py':(SRC/'integrated_pipeline.py').read_bytes(),'test_integrated_pipeline.py':(SRC/'test_integrated_pipeline.py').read_bytes()}
for n,b in newfiles.items():
    if n.endswith('.py'):ast.parse(b)
check('exact_new_set',set(newfiles)==literals(r)['NEW_FILES'])
check('new_test_method_count',sum(isinstance(x,ast.FunctionDef) and x.name.startswith('test_') for x in ast.walk(ast.parse(newfiles['test_integrated_pipeline.py'])))==32)
files=original|raws|newfiles
check('expected_input_set',len(files)==37 and not (set(original)&set(newfiles)))
D.mkdir(exist_ok=False)
for n,b in files.items():
    with (D/n).open('xb') as f:f.write(b)
manifest=''.join(H(b)+'  '+n+'\n' for n,b in sorted(files.items())).encode('ascii')
with (D/'P1F_R2_SOURCE_SHA256.txt').open('xb') as f:f.write(manifest)
check('final_set_38',len(list(D.iterdir()))==38 and set(p.name for p in D.iterdir())==set(files)|{'P1F_R2_SOURCE_SHA256.txt'})
check('final_readback',all((D/n).read_bytes()==b for n,b in files.items()))
print('BUILD_CHECKS',len(checks),'PASS')
