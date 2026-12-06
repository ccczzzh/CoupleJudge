"""P1-D R1 build; preserve C R2, exact-set package and sync changes."""
import ast, hashlib, json, pathlib, zipfile, unittest, sys, io, stat
B=pathlib.Path('/mnt/data'); OLD='CJ_Docker_Collector_v1.1_L3_P1C_R2'; NEW='CJ_Docker_Collector_v1.1_L3_P1D_R1'; d=B/NEW
inputs=B/'P1D_R1_build_inputs'; archive=B/'CJ_L3_P1C_R2_WINDOWS.zip'
sha=lambda x:hashlib.sha256(x).hexdigest()
PIN='dec27afd284d635b8668401afe1b68229ab0077c4d0807f0ae743fd50f1a4841'
oldtarget='2ee4b924a00d29ec333ba957b6f6f30e3d05ca87';target='9f3c7e8d6a0a997034004614a2cedd207894dca6'
EXPECTED={'README.md','projection.py','run_p1d.py','sync_pr23.py','test_projection.py','test_transport.py','transport.py','CJ_L3_P1AB_R3_WINDOWS.zip','CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip','CJ_L3_P1C_R2_WINDOWS.zip','endpoint_compare.py','test_endpoint_compare.py'}
def need(ok,code):
    if not ok: raise ValueError(code)
def names_match(names,expected):
    seq=list(names);need(all(type(n) is str and n and '/' not in n and '\\' not in n and n not in ('.','..') for n in seq),'INVALID_FILENAME');need(len(seq)==len(set(seq)),'DUPLICATE_FILENAME');need(set(seq)==expected,'EXACT_FILE_SET');return True
def runner_files(s):
    vals=[ast.literal_eval(n.value) for n in ast.parse(s).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='FILES' for t in n.targets)]
    need(len(vals)==1 and type(vals[0]) is set,'RUNNER_FILE_CONTRACT');return vals[0]
def manifest_pins(raw,expected):
    p={}
    for row in raw.decode('ascii').splitlines():
        h,sep,n=row.partition('  ');need(sep=='  ' and len(h)==64 and all(c in '0123456789abcdef' for c in h),'MANIFEST_SYNTAX');need(n not in p,'DUPLICATE_MANIFEST_NAME');p[n]=h
    names_match(p,expected);return p
def verify_manifest(raw,contents):
    p=manifest_pins(raw,set(contents));need(all(sha(contents[n])==h for n,h in p.items()),'MANIFEST_HASH');return p
def make_manifest(contents):return ''.join(sha(contents[n])+'  '+n+'\n' for n in sorted(contents)).encode('ascii')
class BuildChecks(unittest.TestCase):
    def test_exact(self): self.assertTrue(names_match(sorted(EXPECTED),EXPECTED))
    def test_order_independent(self): self.assertTrue(names_match(reversed(sorted(EXPECTED)),EXPECTED))
    def test_missing(self): self.assertRaisesRegex(ValueError,'EXACT_FILE_SET',names_match,EXPECTED-{'projection.py'},EXPECTED)
    def test_extra(self): self.assertRaisesRegex(ValueError,'EXACT_FILE_SET',names_match,EXPECTED|{'extra.py'},EXPECTED)
    def test_same_count_wrong_name(self): self.assertRaisesRegex(ValueError,'EXACT_FILE_SET',names_match,(EXPECTED-{'projection.py'})|{'other.py'},EXPECTED)
    def test_duplicate(self): self.assertRaisesRegex(ValueError,'DUPLICATE_FILENAME',names_match,list(EXPECTED)+['projection.py'],EXPECTED)
    def test_traversal(self): self.assertRaisesRegex(ValueError,'INVALID_FILENAME',names_match,{'../projection.py'},EXPECTED)
    def test_manifest_valid(self): self.assertEqual(verify_manifest(make_manifest({'a':b'x'}),{'a':b'x'}),{'a':sha(b'x')})
    def test_manifest_duplicate(self): self.assertRaisesRegex(ValueError,'DUPLICATE_MANIFEST_NAME',manifest_pins,make_manifest({'a':b'x'})*2,{'a'})
    def test_manifest_missing(self): self.assertRaisesRegex(ValueError,'EXACT_FILE_SET',manifest_pins,b'',{'a'})
    def test_manifest_extra(self): self.assertRaisesRegex(ValueError,'EXACT_FILE_SET',manifest_pins,make_manifest({'a':b'x','b':b'y'}),{'a'})
    def test_manifest_hash(self): self.assertRaisesRegex(ValueError,'MANIFEST_HASH',verify_manifest,make_manifest({'a':b'x'}),{'a':b'y'})
    def test_manifest_invalid(self): self.assertRaisesRegex(ValueError,'MANIFEST_SYNTAX',manifest_pins,b'X  a\n',{'a'})
    def test_runner_contract(self): self.assertEqual(runner_files('FILES='+repr(EXPECTED)),EXPECTED)
    def test_runner_duplicate_assignment(self): self.assertRaisesRegex(ValueError,'RUNNER_FILE_CONTRACT',runner_files,'FILES={"a"}\nFILES={"b"}')
def replace(s,a,b,n=None):
    need(a in s,'REPLACE_MISSING:'+a)
    if n is not None:need(s.count(a)==n,'REPLACE_COUNT:'+a)
    return s.replace(a,b)
def main():
    need(sha(archive.read_bytes())==PIN,'ARCHIVE_PIN');need(not d.exists(),'NEW_DIR_EXISTS')
    with zipfile.ZipFile(archive) as z:
        need(z.testzip() is None,'ARCHIVE_CRC');names=z.namelist();need(len(names)==len(set(names)),'ARCHIVE_DUPLICATE')
        original={n.split('/')[-1]:z.read(n) for n in names};need(set(names)=={OLD+'/'+n for n in original},'ARCHIVE_PATHS')
    need(runner_files(original['run_p1c.py'].decode())|{'SOURCE_SHA256.txt'}==set(original),'OLD_RUNNER_SET')
    verify_manifest(original['SOURCE_SHA256.txt'],{n:v for n,v in original.items() if n!='SOURCE_SHA256.txt'})
    need(all((B/OLD/n).read_bytes()==v for n,v in original.items()),'ORIGINAL_LOCAL_DRIFT')
    content={n:original[n] for n in ('projection.py','test_projection.py','transport.py','test_transport.py','CJ_L3_P1AB_R3_WINDOWS.zip','CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip')}
    content[archive.name]=archive.read_bytes()
    for n in ('endpoint_compare.py','test_endpoint_compare.py'):content[n]=(inputs/n).read_bytes()
    test_count=sum(isinstance(x,ast.FunctionDef) and x.name.startswith('test_') for x in ast.walk(ast.parse(content['test_endpoint_compare.py'])))
    need(test_count==65,'D_TEST_COUNT')
    s=original['sync_pr22.py'].decode()
    s=replace(s,'PR22','PR23');s=replace(s,'L3 P1C R2','L3 P1D R1')
    s=replace(s,"OLD='db5c5ac32e074df200774023a270cb004824d6ed'\nINTERMEDIATE='ecaa90022f4c23e0ed029a1b24d0b8b9535d92a2'\nTARGET='"+oldtarget+"'","OLD='"+oldtarget+"'\nTARGET='"+target+"'",1)
    s=replace(s,'head in (OLD,INTERMEDIATE,TARGET)','head in (OLD,TARGET)',1)
    for a,b in [('794d2e9168d52663a1e22504c95764b92371d98a','0e60e8bb64b358a5ae1d86184e6cd923c8710b29'),('90f0fec52be53a30d5bdcf1795343688537ce3ec','6a6b11270af76a85fe213cb50eb63a4aae0acdc2'),('69c14af14ccf59f05f266dc7c1b87ce6fa77079b','9b80212fa14be2f43932c4222d4111efc793c282')]:s=replace(s,a,b,1)
    s=replace(s,'CJ_V11_L3_P1C_PR23_SYNC_R2_','CJ_V11_L3_P1D_PR23_SYNC_R1_',1)
    # replace only canonical NEW script path, before introducing C package path
    s=replace(s,"/'"+OLD+"','SAVE_SOURCE_IN_TESTING_SCRIPTS'","/'"+NEW+"','SAVE_SOURCE_IN_TESTING_SCRIPTS'",1)
    s=replace(s,"registry['version']=='1.66' and len(registry['records'])==331","registry['version']=='1.67' and len(registry['records'])==350",1)
    tree=ast.parse(s);rows=[ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CONTRACT' for t in n.targets)][0]
    need(sha(json.dumps(rows,separators=(',',':')).encode())=='410acd06c00f0e0346cef715340091957481d2641e2b1d002ad7b6b1112a5c97','OLD_CONTRACT_PIN')
    newrows=rows+tuple(tuple(r) for r in json.loads((inputs/'c_registry_rows.json').read_bytes()))
    s=replace(s,'CONTRACT = '+repr(rows),'CONTRACT = '+repr(newrows),1)
    s=replace(s,"len(contract)==24 and len({row[0] for row in contract})==24 and len({row[2] for row in contract})==24","len(contract)==30 and len({row[0] for row in contract})==30 and len({row[2] for row in contract})==30",1)
    s=replace(s,"('source_pins','prior_evidence','failed_evidence','r3_evidence')}=={'source_pins':11,'prior_evidence':5,'failed_evidence':3,'r3_evidence':5}","('source_pins','prior_evidence','failed_evidence','r3_evidence','c_evidence')}=={'source_pins':11,'prior_evidence':5,'failed_evidence':3,'r3_evidence':5,'c_evidence':6}",1)
    s=replace(s,'len(CONTRACT)==24','len(CONTRACT)==30',1);s=replace(s,'len(validate_contract(fixture()))==24','len(validate_contract(fixture()))==30',1)
    cpins={n:sha(v) for n,v in sorted(original.items())}
    s=replace(s,'class Blocked(Exception): pass', 'C_PACKAGE_PINS = '+repr(cpins)+'\nC_PACKAGE_DIR = "Testing/Scripts/'+OLD+'/"\nclass Blocked(Exception): pass',1)
    s=replace(s,"    print(json.dumps({'synthetic_checks':checks", "    ok('c_report_wrong_path',lambda:corrupt('object','Testing/Runs/incorrect/RESULTS.json','REGISTRY_OBJECT_MISMATCH',CONTRACT[24][0]))\n    ok('c_report_wrong_hash',lambda:corrupt('value','0'*64,'REGISTRY_HASH_MISMATCH',CONTRACT[24][0]))\n    ok('c_package_exact_set',lambda:need(set(C_PACKAGE_PINS)=="+repr(set(original))+",'PIN_SET'))\n    ok('c_evidence_group_count',lambda:need(sum(r[5]=='c_evidence' for r in CONTRACT)==6,'CONTRACT_GROUPS'))\n    print(json.dumps({'synthetic_checks':checks",1)
    s=replace(s,"'r3_evidence':[],'registry_contract':[]","'r3_evidence':[],'c_evidence':[],'c_package_pins':[],'registry_contract':[]",1)
    s=replace(s,'        # Verify all reference metadata',"        need(registry['docker_collector_v1_1']['l3_p1c_r2']['windows']['total_windows_tests']==200 and registry['docker_collector_v1_1']['l3_p1c_r2']['windows']['baseline_approved'] is False,'C_ACCEPTANCE_DRIFT')\n        need(all(registry['records']['CJ_DOCKER_COLLECTOR_V11_L3_P1C_R2_WINDOWS_PACKAGE'].get(k)==v for k,v in {'type':'ARCHIVE_SHA256','object':'CJ_L3_P1C_R2_WINDOWS.zip','value':'"+PIN+"','status':'REFERENCE_CURRENT_RECHECK_REQUIRED'}.items()),'C_R2_ARCHIVE_REGISTRY_DRIFT')\n        # Verify all reference metadata",1)
    s=replace(s,"        need(all(x['status']=='PASS' for group in ('source_pins','prior_evidence','failed_evidence','r3_evidence','r2_package_pins','r3_package_pins')", "        for name,pin in C_PACKAGE_PINS.items():\n            rel=C_PACKAGE_DIR+name;p=path_at(ROOT,rel);actual=sha(p.read_bytes()) if p.is_file() else None\n            result['c_package_pins'].append({'path':rel,'expected_sha256':pin,'actual_sha256':actual,'status':'PASS' if actual==pin else 'MISSING_OR_MISMATCH'})\n        need(all(x['status']=='PASS' for group in ('source_pins','prior_evidence','failed_evidence','r3_evidence','r2_package_pins','r3_package_pins','c_evidence','c_package_pins')",1)
    content['sync_pr23.py']=s.encode()
    s=original['run_p1c.py'].decode();s=replace(s,'P1C-R2','P1D-R1');s=replace(s,OLD,NEW);s=replace(s,'CJ_V11_L3_P1C_R2_','CJ_V11_L3_P1D_R1_');s=replace(s,'sync_pr22.py','sync_pr23.py');s=replace(s,'run_p1c.py','run_p1d.py');s=replace(s,'PR22','PR23');s=replace(s,oldtarget,target,1)
    s=replace(s,"'projection.py','test_projection.py'}","'projection.py','test_projection.py','endpoint_compare.py','test_endpoint_compare.py','CJ_L3_P1C_R2_WINDOWS.zip'}",1)
    s=replace(s,"    data[manifest.name]=raw", "    need(sha(data['CJ_L3_P1C_R2_WINDOWS.zip'])=='"+PIN+"','C_R2_ARCHIVE_PIN_MISMATCH')\n    need(sha(data['projection.py'])=='"+cpins['projection.py']+"' and sha(data['test_projection.py'])=='"+cpins['test_projection.py']+"','C_CORE_CHANGED')\n    data[manifest.name]=raw",1)
    s=replace(s,"'registry':'1.66','lessons_learned':'3.43'","'registry':'1.67','lessons_learned':'3.44'",1);s=replace(s,'REVIEWED_3.43','REVIEWED_3.44',1)
    s=replace(s,"len(sync['registry_contract'])==24","len(sync['registry_contract'])==30 and len(sync['c_evidence'])==6 and len(sync['c_package_pins'])==10",1)
    s=replace(s,"'r3_evidence','registry_contract')","'r3_evidence','c_evidence','c_package_pins','registry_contract')",1)
    s=replace(s,"'r3_evidence':5,'registry_contract':24","'r3_evidence':5,'c_evidence':6,'c_package_pins':10,'registry_contract':30",1)
    s=replace(s,"helper_result['passed']==23","helper_result['passed']==27",1)
    s=replace(s,"        report['LL_RETEST']='PASS_SCOPED_NEW_SYNTHETIC_ONLY'",'''        need('endpoint_compare' not in sys.modules and 'test_endpoint_compare' not in sys.modules,'ENDPOINT_ALREADY_IMPORTED')
        import endpoint_compare, test_endpoint_compare
        need(pathlib.Path(endpoint_compare.__file__).parent==saved and pathlib.Path(test_endpoint_compare.__file__).parent==saved,'ENDPOINT_MODULE_ORIGIN')
        suite=unittest.defaultTestLoader.loadTestsFromModule(test_endpoint_compare)
        stream=io.StringIO();dt=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        log=stream.getvalue().encode('utf-8');write_new(rd/'ENDPOINT_TESTS.txt',log)
        dp=dt.testsRun-len(dt.failures)-len(dt.errors)-len(dt.skipped)-len(dt.expectedFailures)-len(dt.unexpectedSuccesses)
        report['endpoint_tests']={'count':dt.testsRun,'passed':dp,'failures':len(dt.failures),'errors':len(dt.errors),'skipped':len(dt.skipped),'expected_failures':len(dt.expectedFailures),'unexpected_successes':len(dt.unexpectedSuccesses),'log_sha256':sha(log)}
        need(load_package()==data and all((saved/n).read_bytes()==b for n,b in data.items()),'SOURCE_CHANGED_AFTER_ENDPOINT')
        need(dt.wasSuccessful() and dt.testsRun==65 and dp==65,'ENDPOINT_TEST_ACCEPTANCE_FAILED')
        report['endpoint_scope']=endpoint_compare.compare(projection.canonical(projection.fixture()),projection.canonical(projection.fixture()))
        need(report['endpoint_scope']['status']=='SYNTHETIC_ENDPOINT_MATCH_REVIEW_REQUIRED','ENDPOINT_SCOPE_FAILED')
        report['LL_RETEST']='PASS_SCOPED_NEW_SYNTHETIC_ONLY' ''',1)
    content['run_p1d.py']=s.encode()
    content['README.md']=('''# CJ L3-P1-D R1 — synthetic only
Exact PR23 main, registry1.67/LL3.44. C R2 package and R1 failure archive unchanged; A/B and C sources/tests byte-identical. No real Docker, DB, F drive, historical launcher, operational baseline approval. Compare independently supplied synthetic snapshots only, no proof of capture independence or intervening activity. Historical representations remain UNKNOWN; invented known-state examples separate.
Extract ZIP into E:\\Code\\Unity Hub\\Code\\CoupleJudge\\Testing\\Scripts; one top directory, no overwrite, no extra files. Run `python -I -B "E:\\Code\\Unity Hub\\Code\\CoupleJudge\\Testing\\Scripts\\CJ_Docker_Collector_v1.1_L3_P1D_R1\\run_p1d.py"`. Non-Windows isolated only: --isolated-synthetic.
Helper accepts last verified PR22 or exact PR23 HEAD, governance-only fast-forward, 30 old registry rows, 7 R2/8 R3/10 C package pins. Tests: 88 AB +89 C +65 D +27 helper. All six gates remain OPEN.
''').encode()
    names_match(content,EXPECTED);need(runner_files(content['run_p1d.py'].decode())==EXPECTED,'RUNNER_VS_BUILD_SET')
    for n,v in content.items():
        if n.endswith('.py'):ast.parse(v)
    d.mkdir(exist_ok=False)
    for n,v in content.items():
        with (d/n).open('xb') as f:f.write(v)
    actual=list(d.iterdir());names_match([p.name for p in actual],EXPECTED);need(all(p.is_file() and not p.is_symlink() for p in actual),'BUILD_NONFILE')
    manifest=make_manifest(content);verify_manifest(manifest,{p.name:p.read_bytes() for p in actual})
    with (d/'SOURCE_SHA256.txt').open('xb') as f:f.write(manifest)
    names_match([p.name for p in d.iterdir()],EXPECTED|{'SOURCE_SHA256.txt'});verify_manifest((d/'SOURCE_SHA256.txt').read_bytes(),{n:(d/n).read_bytes() for n in EXPECTED})
    need(all((B/OLD/n).read_bytes()==v for n,v in original.items()) and sha(archive.read_bytes())==PIN,'OLD_MUTATION')
    print('EXACT_FILE_SET_PASS',sorted(EXPECTED));print('CONTRACT_SHA256',sha(json.dumps(newrows,separators=(',',':')).encode()));print('SOURCE_PINS',json.dumps({p.name:sha(p.read_bytes()) for p in sorted(d.iterdir())}));return 0
if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(BuildChecks);tr=unittest.TextTestRunner(stream=sys.stdout,verbosity=2).run(suite)
    if not tr.wasSuccessful():sys.exit(1)
    sys.exit(main())
