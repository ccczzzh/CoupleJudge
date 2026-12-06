"""Recover R1 exactly; R2 only package guard and approved target update."""
import ast, hashlib, json, pathlib, zipfile, unittest, sys, io, stat
B=pathlib.Path('/mnt/data'); OLD='CJ_Docker_Collector_v1.1_L3_P1C_R1'; NEW='CJ_Docker_Collector_v1.1_L3_P1C_R2'; d=B/NEW
archive=B/'CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip'
sha=lambda x:hashlib.sha256(x).hexdigest()
PIN='c6ed1c4e109f715e97794f59aad998ed387ad797eb7eb1df128bf1a6fed86bce'
oldtarget='ecaa90022f4c23e0ed029a1b24d0b8b9535d92a2';target='2ee4b924a00d29ec333ba957b6f6f30e3d05ca87'
OLD_FILES={'README.md','projection.py','run_p1c.py','sync_pr21.py','test_projection.py','test_transport.py','transport.py','CJ_L3_P1AB_R3_WINDOWS.zip'}
EXPECTED={'README.md','projection.py','run_p1c.py','sync_pr22.py','test_projection.py','test_transport.py','transport.py','CJ_L3_P1AB_R3_WINDOWS.zip','CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip'}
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
        expected={OLD+'/'+n for n in OLD_FILES}|{'BUILD_SOURCE/build_cj_l3_p1c_r1.py','BUILD_EVIDENCE/CJ_L3_P1C_R1_BUILD_FAILURE.json'}
        need(set(names)==expected,'ARCHIVE_SET');original={n:z.read(OLD+'/'+n) for n in OLD_FILES};prior=json.loads(z.read('BUILD_EVIDENCE/CJ_L3_P1C_R1_BUILD_FAILURE.json'))
        need(all(sha(v)==prior['candidate_files'][n]['sha256'] and len(v)==prior['candidate_files'][n]['bytes'] for n,v in original.items()),'ORIGINAL_SOURCE_PINS')
        need(sha(z.read('BUILD_SOURCE/build_cj_l3_p1c_r1.py'))==prior['build_source_sha256'],'ORIGINAL_BUILD_PIN')
    need(runner_files(original['run_p1c.py'].decode())==OLD_FILES,'OLD_RUNNER_SET')
    need(all((B/OLD/n).read_bytes()==v for n,v in original.items()),'ORIGINAL_LOCAL_DRIFT')
    d.mkdir(exist_ok=False)
    content={n:original[n] for n in ('projection.py','test_projection.py','transport.py','test_transport.py','CJ_L3_P1AB_R3_WINDOWS.zip')}
    content[archive.name]=archive.read_bytes()
    s=original['sync_pr21.py'].decode();s=replace(s,'PR21','PR22');s=replace(s,'L3 P1C R1','L3 P1C R2');s=replace(s,oldtarget,target,1)
    s=replace(s,"TARGET='"+target+"'", "INTERMEDIATE='"+oldtarget+"'\nTARGET='"+target+"'",1)
    s=replace(s,'head in (OLD,TARGET)','head in (OLD,INTERMEDIATE,TARGET)',1)
    for a,b in [('0861c26aa7a0b2e243e42af6cd8607a0e30a1232','794d2e9168d52663a1e22504c95764b92371d98a'),('3049ebd4a12d8c0be2cd42dbdca04d52bbe161db','90f0fec52be53a30d5bdcf1795343688537ce3ec'),('5587c7527f3940917e3c75863c50a7f7839145c9','69c14af14ccf59f05f266dc7c1b87ce6fa77079b')]:s=replace(s,a,b,1)
    s=replace(s,OLD,NEW,1);s=replace(s,'CJ_V11_L3_P1C_PR22_SYNC_R1_','CJ_V11_L3_P1C_PR22_SYNC_R2_',1);s=replace(s,"registry['version']=='1.65' and len(registry['records'])==323","registry['version']=='1.66' and len(registry['records'])==331",1)
    s=replace(s,'        # Verify all reference metadata',"        need(registry['docker_collector_v1_1']['l3_p1c_r1']['manifest_generated'] is False and registry['docker_collector_v1_1']['l3_p1c_r1']['tests_executed']==0,'C_R1_FAILURE_DRIFT')\n        need(all(registry['records']['CJ_DOCKER_COLLECTOR_V11_L3_P1C_R1_FAILED_ARCHIVE'].get(k)==v for k,v in {'type':'ARCHIVE_SHA256','object':'CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip','value':'"+PIN+"','status':'HISTORICAL_REFERENCE'}.items()),'C_R1_ARCHIVE_REGISTRY_DRIFT')\n        # Verify all reference metadata",1)
    content['sync_pr22.py']=s.encode()
    s=original['run_p1c.py'].decode();s=replace(s,'P1C-R1','P1C-R2');s=replace(s,OLD,NEW);s=replace(s,'L3_P1C_R1_','L3_P1C_R2_');s=replace(s,'sync_pr21.py','sync_pr22.py');s=replace(s,'PR21','PR22');s=replace(s,oldtarget,target,1)
    s=replace(s,"'CJ_L3_P1AB_R3_WINDOWS.zip','projection.py'","'CJ_L3_P1AB_R3_WINDOWS.zip','CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip','projection.py'",1)
    s=replace(s,"    manifest=BASE/'SOURCE_SHA256.txt';", "    entries=list(BASE.iterdir());need({p.name for p in entries}==FILES|{'SOURCE_SHA256.txt'} and len(entries)==len(FILES)+1,'PACKAGE_EXACT_FILE_SET')\n    for p in entries: no_links(p);need(p.is_file(),'PACKAGE_NONFILE')\n    manifest=BASE/'SOURCE_SHA256.txt';",1)
    s=replace(s,"    need(sha(data['CJ_L3_P1AB_R3_WINDOWS.zip'])", "    need(sha(data['CJ_L3_P1C_R1_BUILD_FAILED_EVIDENCE.zip'])=='"+PIN+"','C_R1_ARCHIVE_PIN_MISMATCH')\n    need(sha(data['CJ_L3_P1AB_R3_WINDOWS.zip'])",1)
    s=replace(s,"'registry':'1.65','lessons_learned':'3.42'","'registry':'1.66','lessons_learned':'3.43'",1);s=replace(s,'REVIEWED_3.42','REVIEWED_3.43',1)
    s=replace(s,"'r1_original_tests':70", "'c_r1_failed_archive_sha256':'"+PIN+"','r1_original_tests':70",1)
    content['run_p1c.py']=s.encode()
    content['README.md']=('''# CJ L3-P1-C R2 — synthetic only\nExact PR22 main, registry1.66/LL3.43. R1 failed archive embedded byte-identical, R1 projection and all tests retained without change; A/B sources unchanged. No real Docker, DB, F drive, historical launcher, endpoint comparison or baseline approval.\nExtract ZIP to E:\\Code\\Unity Hub\\Code\\CoupleJudge\\Testing\\Scripts (one top directory); do not overwrite. Run `python -I -B "E:\\Code\\Unity Hub\\Code\\CoupleJudge\\Testing\\Scripts\\CJ_Docker_Collector_v1.1_L3_P1C_R2\\run_p1c.py"`. On isolated non-Windows only, --isolated-synthetic.\nHelper accepts PR20, PR21 or exact PR22 HEAD, governance-only fast-forward; 24 old registry references, 7 R2 and 8 R3 package pins, R1-C failed archive registry and exact package pin. Public summary uses invented fixture only. All six gates remain open.\n''').encode()
    names_match(content,EXPECTED);need(runner_files(content['run_p1c.py'].decode())==EXPECTED,'RUNNER_VS_BUILD_SET')
    for n,v in content.items():
        if n.endswith('.py'):ast.parse(v)
        with (d/n).open('xb') as f:f.write(v)
    actual=list(d.iterdir());names_match([p.name for p in actual],EXPECTED);need(all(p.is_file() and not p.is_symlink() for p in actual),'BUILD_NONFILE')
    manifest=make_manifest(content);verify_manifest(manifest,{p.name:p.read_bytes() for p in actual})
    with (d/'SOURCE_SHA256.txt').open('xb') as f:f.write(manifest)
    names_match([p.name for p in d.iterdir()],EXPECTED|{'SOURCE_SHA256.txt'});verify_manifest((d/'SOURCE_SHA256.txt').read_bytes(),{n:(d/n).read_bytes() for n in EXPECTED})
    need(all((B/OLD/n).read_bytes()==v for n,v in original.items()) and sha(archive.read_bytes())==PIN,'OLD_MUTATION')
    print('EXACT_FILE_SET_PASS',sorted(EXPECTED));print('MANIFEST_PASS',sha(manifest));print('UNCHANGED_SOURCE',[(n,sha(content[n])) for n in ('projection.py','test_projection.py','transport.py','test_transport.py')]);print('SOURCE_PINS',json.dumps({p.name:sha(p.read_bytes()) for p in sorted(d.iterdir())}));return 0
if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(BuildChecks);tr=unittest.TextTestRunner(stream=sys.stdout,verbosity=2).run(suite)
    if not tr.wasSuccessful():sys.exit(1)
    sys.exit(main())
