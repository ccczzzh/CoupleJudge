from pathlib import Path
import hashlib, zipfile, json, ast
P=Path('/mnt/data'); r2=P/'CJ_Docker_Collector_v1.1_L3_P1AB_R2'; r3=P/'CJ_Docker_Collector_v1.1_L3_P1AB_R3'; z2=P/'CJ_L3_P1AB_R2_WINDOWS.zip'
sha=lambda b:hashlib.sha256(b).hexdigest()
assert sha(z2.read_bytes())=='3b0bd1fe374d355c5ccd53a139552b32051a01f9368f6ddbbf7bcfe6843b0f05'
with zipfile.ZipFile(z2) as z:
 assert z.testzip() is None and len(z.namelist())==7
 for n in z.namelist(): assert z.read(n)==(P/n).read_bytes()
assert sha((P/'CJ_L3_P1AB_R1_FAILED_EVIDENCE.zip').read_bytes())=='1f1f7ab3689e9e98508eef251bdf56be14e869c9d9134066c9dc78ac6e7bd3a3'
assert (r2/'CJ_L3_P1AB_R1_FAILED_EVIDENCE.zip').read_bytes()==(P/'CJ_L3_P1AB_R1_FAILED_EVIDENCE.zip').read_bytes()
old=(r2/'sync_pr19.py').read_text(); tree=ast.parse(old); env={}
for node in tree.body:
 if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ('B','C','SOURCES','EVIDENCE'):
  exec(compile(ast.Module(body=[node],type_ignores=[]),'constants','exec'),{},env) if node.targets[0].id in ('B','C') else exec(compile(ast.Module(body=[node],type_ignores=[]),'constants','exec'),env)
sources=env['SOURCES']; ev=env['EVIDENCE']; assert len(sources)==11 and len(ev)==5
prefix='CJ_DOCKER_COLLECTOR_V11_'; sourcekeys=['D4B_ADAPTER','D4B_ADAPTER_TESTS','D4B_NETWORK_DEPENDENCY','D4B_COMPARATOR','D4B_TESTS','D4B_LAUNCHER','D4B_MANIFEST','D4C_CONFIG_REVIEW','D4C_TESTS','D4C_LAUNCHER','D4C_MANIFEST']; ekeys=[prefix+'D5C_8FIELD_R1_REPORT',prefix+'D5C_8FIELD_R1_RUNNER','R1_1_INSPECT_FIELDS_REPORT',prefix+'L3_P0_SYNC_R1_RUNNER',prefix+'L3_P0_SYNC_R1_REPORT']
rows=[]
for key,(obj,h) in zip([prefix+k for k in sourcekeys],sources.items()): rows.append((key,'MANIFEST_SHA256' if obj.endswith('.txt') else 'SCRIPT_SHA256',obj,h,'REFERENCE_CURRENT_RECHECK_REQUIRED','source_pins'))
for key,(obj,h) in zip(ekeys,ev.items()): rows.append((key,'SCRIPT_SHA256' if obj.endswith('.py') else 'REPORT_SHA256',obj.replace('CJ_V11_L3_P0_SYNC_R2_','CJ_V11_L3_P0_SYNC_R1_'),h,'REFERENCE_CURRENT_RECHECK_REQUIRED','prior_evidence'))
rows.extend([(prefix+'L3_P1AB_R2_WINDOWS_BLOCKED_REPORT','REPORT_SHA256','Testing/Runs/CJ_V11_L3_P1AB_R2_20261203_210142_2cffdd53/RESULTS.json','0a15cbd48649e940f483cca9bcab28d37e99011707246ee790b6093fd1389c09','HISTORICAL_REFERENCE','failed_evidence'),(prefix+'L3_P1AB_R2_WINDOWS_SYNC_BLOCKED_REPORT','REPORT_SHA256','Testing/Runs/CJ_V11_L3_P1AB_PR19_SYNC_R2_20261203_210142_95028fe5/RESULTS.json','b7c642f82ac6152043cd0481ffc9c48b0548fd827bdefca30861d8f6fce49727','HISTORICAL_REFERENCE','failed_evidence'),(prefix+'L3_P1AB_R2_WINDOWS_SYNC_STDOUT','FILE_SHA256','Testing/Runs/CJ_V11_L3_P1AB_R2_20261203_210142_2cffdd53/SYNC.stdout','8ec5eb17459d6773cf7bf0e51711656054bf15eabc9226f70f55bac60c85e903','HISTORICAL_REFERENCE','failed_evidence')])
# Exact old package per-entry bytes, separate from canonical project-relative registry references.
with zipfile.ZipFile(z2) as z: oldpackage={n.split('/')[-1]:sha(z.read(n)) for n in z.namelist()}
new=old.replace('PR19','PR20').replace('L3 P1AB R2','L3 P1AB R3').replace('CJ_Docker_Collector_v1.1_L3_P1AB_R2','CJ_Docker_Collector_v1.1_L3_P1AB_R3').replace('SYNC_R2_','SYNC_R3_')
new=new.replace("OLD='96c753e7be34f88f1f66cb50eff64f38f1f74062'","OLD='34e599163b6c183d58523d4d5b87781a52557624'").replace("TARGET='34e599163b6c183d58523d4d5b87781a52557624'","TARGET='db5c5ac32e074df200774023a270cb004824d6ed'")
for a,b in [('3a323e25bfd1b49221bb83605102b58a22f305e3','63d5ea19a2abe50a946ce297f2e3eb3e99c6ad0f'),('b695a6e684d3b42c10628c6a5da3218108fab49e','27e768116179fe18b1cfd1546b9de5f2a7359703'),('22b193e82c919092d3766042b435d2fbd544507c','8d2a0ea9ff67618c69a79f1479dcb08dfad164af')]: new=new.replace(a,b)
start=new.index("B='Testing/"); end=new.index('class Blocked',start)
new=new[:start]+'# Stable registry key, type, exact object, SHA256, status, report group.\nCONTRACT = '+repr(tuple(rows))+'\nOLD_PACKAGE_PINS = '+repr(oldpackage)+'\nOLD_PACKAGE_DIR = "Testing/Scripts/CJ_Docker_Collector_v1.1_L3_P1AB_R2/"\n'+new[end:]
new=new.replace("head in (OLD,'e6977a430cf01831b2843badc007994ea7565e78',TARGET)","head in (OLD,TARGET)")
new=new.replace("'prior_evidence':[],", "'prior_evidence':[],'failed_evidence':[],'r2_package_pins':[],'registry_contract':[],")
new=new.replace("registry['version']=='1.63' and len(registry['records'])==294", "registry.get('registry_id')=='CJ-BASELINE-001' and registry['version']=='1.64' and len(registry['records'])==308")
a=new.index("        for group,items in [('source_pins',SOURCES)"); b=new.index("        need(sha(script.read_bytes())",a)
new=new[:a]+'''        # Verify all reference metadata before any dependent file read. No fallback or path search.
        result['registry_contract']=validate_contract(registry)
        for item in result['registry_contract']:
            rel,pin,group=item['object'],item['sha256'],item['group']
            p=path_at(ROOT,rel);actual=sha(p.read_bytes()) if p.is_file() else None
            result[group].append({'key':item['key'],'path':rel,'expected_sha256':pin,'actual_sha256':actual,'status':'PASS' if actual==pin else 'MISSING_OR_MISMATCH'})
        for name,pin in OLD_PACKAGE_PINS.items():
            rel=OLD_PACKAGE_DIR+name;p=path_at(ROOT,rel);actual=sha(p.read_bytes()) if p.is_file() else None
            result['r2_package_pins'].append({'path':rel,'expected_sha256':pin,'actual_sha256':actual,'status':'PASS' if actual==pin else 'MISSING_OR_MISMATCH'})
        need(all(x['status']=='PASS' for group in ('source_pins','prior_evidence','failed_evidence','r2_package_pins') for x in result[group]),'LOCAL_PIN_REVIEW_REQUIRED')
'''+new[b:]
# Contract lookup deliberately validates path equality, status, full digest and key before reading.
fn='''def validate_contract(registry, contract=CONTRACT):
    need(type(registry) is dict and type(registry.get('records')) is dict,'REGISTRY_RECORDS_TYPE')
    need(len(contract)==19 and len({row[0] for row in contract})==19 and len({row[2] for row in contract})==19,'CONTRACT_SET')
    need({g:sum(r[5]==g for r in contract) for g in ('source_pins','prior_evidence','failed_evidence')}=={'source_pins':11,'prior_evidence':5,'failed_evidence':3},'CONTRACT_GROUPS')
    result=[]
    for key,typ,obj,digest,status,group in contract:
        record=registry['records'].get(key)
        need(type(record) is dict,'REGISTRY_KEY_MISSING')
        need(type(record.get('type')) is str and record['type']==typ,'REGISTRY_TYPE_MISMATCH')
        need(type(record.get('object')) is str and record['object']==obj,'REGISTRY_OBJECT_MISMATCH')
        need(type(record.get('value')) is str and len(digest)==64 and all(c in '0123456789abcdef' for c in digest) and record['value']==digest,'REGISTRY_HASH_MISMATCH')
        need(record.get('status')==status,'REGISTRY_STATUS_MISMATCH')
        need(obj.startswith('Testing/') and all(part not in ('','.','..') for part in obj.split('/')) and '\\\\' not in obj and ':' not in obj,'REGISTRY_OBJECT_UNSAFE')
        result.append({'key':key,'type':typ,'object':obj,'sha256':digest,'registry_status':status,'group':group,'status':'PASS'})
    return result

def fixture():
    return {'records':{k:{'type':t,'object':p,'value':h,'status':s} for k,t,p,h,s,g in CONTRACT}}
'''
new=new.replace('def self_test():',fn+'\ndef self_test():')
new=new.replace("ok('pin_counts',lambda:need(len(PINS)==10 and len(SOURCES)==11 and len(EVIDENCE)==5,'PIN_COUNT'))",'''ok('pin_counts',lambda:need(len(PINS)==10 and len(CONTRACT)==19 and len(OLD_PACKAGE_PINS)==7,'PIN_COUNT'))
    ok('exact_registry_contract',lambda:need(len(validate_contract(fixture()))==19,'CONTRACT_COUNT'))
    def corrupt(field,value,code,key=CONTRACT[15][0]):
        f=fixture();f['records'][key][field]=value;reject(lambda:validate_contract(f),code)
    ok('original_wrong_p0_path',lambda:corrupt('object',CONTRACT[15][2].replace('SYNC_R1_','SYNC_R2_'),'REGISTRY_OBJECT_MISMATCH'))
    ok('same_hash_wrong_object',lambda:corrupt('object','Testing/Runs/other/RESULTS.json','REGISTRY_OBJECT_MISMATCH'))
    ok('wrong_type',lambda:corrupt('type','FILE_SHA256','REGISTRY_TYPE_MISMATCH'))
    ok('wrong_hash',lambda:corrupt('value','0'*64,'REGISTRY_HASH_MISMATCH'))
    ok('missing_hash',lambda:corrupt('value',None,'REGISTRY_HASH_MISMATCH'))
    ok('wrong_status',lambda:corrupt('status','OBSERVED_UNAPPROVED','REGISTRY_STATUS_MISMATCH'))
    def missing():
        f=fixture();del f['records'][CONTRACT[15][0]];reject(lambda:validate_contract(f),'REGISTRY_KEY_MISSING')
    ok('missing_key',missing)
    ok('duplicate_contract_key',lambda:reject(lambda:validate_contract(fixture(),CONTRACT[:-1]+(CONTRACT[0],)),'CONTRACT_SET'))
    ok('extra_contract',lambda:reject(lambda:validate_contract(fixture(),CONTRACT+(CONTRACT[0],)),'CONTRACT_SET'))
    ok('blocked_failure_evidence_status',lambda:corrupt('status','REFERENCE_CURRENT_RECHECK_REQUIRED','REGISTRY_STATUS_MISMATCH',CONTRACT[16][0]))
    def old_static_typo():
        rows=list(CONTRACT);r=list(rows[15]);r[2]=r[2].replace('SYNC_R1_','SYNC_R2_');rows[15]=tuple(r);reject(lambda:validate_contract(fixture(),tuple(rows)),'REGISTRY_OBJECT_MISMATCH')
    ok('old_static_typo_vs_correct_registry',old_static_typo)''')
# Outer runner remains R2 logic, uses new helper and preserves failed child sync status when available.
runner=(r2/'run_p1ab.py').read_text().replace('L3-P1AB-R2','L3-P1AB-R3').replace('L3_P1AB_R2','L3_P1AB_R3').replace('34e599163b6c183d58523d4d5b87781a52557624','db5c5ac32e074df200774023a270cb004824d6ed').replace('sync_pr19.py','sync_pr20.py').replace('PR19','PR20').replace("'registry':'1.63','lessons_learned':'3.40'","'registry':'1.64','lessons_learned':'3.41'").replace('REVIEWED_3.40','REVIEWED_3.41')
runner=runner.replace("'CJ_L3_P1AB_R1_FAILED_EVIDENCE.zip'}","'CJ_L3_P1AB_R1_FAILED_EVIDENCE.zip','CJ_L3_P1AB_R2_WINDOWS.zip'}")
runner=runner.replace("    data[manifest.name]=raw", "    need(sha(data['CJ_L3_P1AB_R2_WINDOWS.zip'])=='3b0bd1fe374d355c5ccd53a139552b32051a01f9368f6ddbbf7bcfe6843b0f05','R2_ARCHIVE_PIN_MISMATCH')\n    need(sha(data['transport.py'])=='2fd780e5053dac70644f0f42ed85281f6a8c25ba46a4c5ff21077039032cac46' and sha(data['test_transport.py'])=='c73edb1f4430ca78ff3408c2fbaee76f110dbc9eb2485ac5915053520d798a3e','R2_CORE_CHANGED')\n    data[manifest.name]=raw")
runner=runner.replace("            need(cp.returncode==0,'PR20_SYNC_FAILED')\n",'')
runner=runner.replace("sync=json.loads(syncraw);need(sync['target']==TARGET", "sync=json.loads(syncraw);need(sync['target']==TARGET and sync['source_sha256']==sha(data['sync_pr20.py']),'SYNC_PROVENANCE_MISMATCH')\n            report['sync_report_sha256']=sha(syncraw);report['sync_run_id']=sync['run_id'];report['local_sync']=sync['local_sync'];report['sync_child_status']=sync['status'];report['sync_child_error']=sync.get('error')\n            need(cp.returncode==0,'PR20_SYNC_FAILED')\n            need(sync['target']==TARGET")
runner=runner.replace("len(sync['prior_evidence'])==5", "len(sync['prior_evidence'])==5 and len(sync['failed_evidence'])==3 and len(sync['r2_package_pins'])==7 and len(sync['registry_contract'])==19")
runner=runner.replace("('governance','source_pins','prior_evidence')", "('governance','source_pins','prior_evidence','failed_evidence','r2_package_pins','registry_contract')")
runner=runner.replace("'prior_evidence':5}","'prior_evidence':5,'failed_evidence':3,'r2_package_pins':7,'registry_contract':19}")
runner=runner.replace("helper_result['passed']==8", "helper_result['passed']==20")
# All source bytes preserved before tests. No R1/R2 execution or live transport.
r3.mkdir(exist_ok=False)
for n in ('transport.py','test_transport.py','CJ_L3_P1AB_R1_FAILED_EVIDENCE.zip'): (r3/n).write_bytes((r2/n).read_bytes())
(r3/z2.name).write_bytes(z2.read_bytes()); (r3/'sync_pr20.py').write_text(new,encoding='utf-8',newline='\n'); (r3/'run_p1ab.py').write_text(runner,encoding='utf-8',newline='\n')
(r3/'README.md').write_text('''# CoupleJudge L3-P1AB R3 — sync-only correction
Reviewed main db5c5ac32e074df200774023a270cb004824d6ed (PR20 merged, 3/3 exact readback), registry1.64 (308), LL3.41, standard1.9. CJ-LL-036: exact P0 R1 path, 19 registry key/type/object/hash/status checks (11 old sources, 5 prior evidence, 3 failed run evidence), verify 7 original R2 local package bytes. The previous R2 transport.py and test_transport.py are BYTE IDENTICAL. Original R1 and R2 archives embedded, never executed. R2 core reports version R2 intentionally. Git sync target accepts only last verified PR19 or exact PR20, three approved governance paths only; no old runner replay. Helper 20 synthetic checks, core 88 synthetic tests. Preserve both source archives and all prior failure run directories. No actual Docker or database, F drive, release, baseline promotion, or automatic retry. Six historical gates remain open, 0/8 semantic resolution. Actual CLI compatibility untested. Windows: save this exact directory under E:\\Code\\Unity Hub\\Code\\CoupleJudge\\Testing\\Scripts, verify delivered ZIP/manifest before running python -I -B run_p1ab.py (absolute path recommended). Non-Windows: python -I -B run_p1ab.py --isolated-synthetic. Windows tests pending until user executes. Keep future documentation PR unmerged until actual Windows evidence unless a new failure requires prior error registration.\n''',encoding='utf-8',newline='\n')
(r3/'SOURCE_SHA256.txt').write_text(''.join(f'{sha(p.read_bytes())}  {p.name}\n' for p in sorted(r3.iterdir())),encoding='ascii',newline='\n')
for p in r3.glob('*.py'): ast.parse(p.read_text())
print('saved',r3, 'files',len(list(r3.iterdir())))
