from pathlib import Path
import zipfile, hashlib, json, ast
P=Path('/mnt/data');W=P/'CJ_P1F_R2_work';W.mkdir(exist_ok=False);S=W/'BUILD_SOURCE';S.mkdir();E=W/'BUILD_EVIDENCE';E.mkdir()
h=lambda b:hashlib.sha256(b).hexdigest()
f=P/'CJ_L3_P1F_R1_BUILD_FAILED_EVIDENCE.zip';pin='8c1484212596b070ea9f08bb6fcc228634ac296bb6d6aa8482f477dc7d248ef8'
assert h(f.read_bytes())==pin
with zipfile.ZipFile(f) as z:
 assert z.testzip() is None and len(z.namelist())==11 and len(set(z.namelist()))==11
 for n,sha in [('BUILD_SOURCE/build_f.py','191e2dccd924ac05d0861a2fd64a0663a2961689d500673dbbb1f0d98d723c75'),('BUILD_SOURCE/integrated_pipeline.py','f49e6219f1580dbaa256088a553f723bd6199d676b302a89b73de2ea22ceeea5'),('BUILD_SOURCE/test_integrated_pipeline.py','11206638051d862412030dc51ec919001c59af1483500ec74a8dcfdfc808de97'),('BUILD_SOURCE/package_failed_f.py','fbeba8cf344f3ee7064883fc94473dcbce265e6acbb38a3e1e7527f96ca4743b'),('BUILD_EVIDENCE/PREFLIGHT.json','02b2b55c3895017217561f25d20305ae2754b80708c1eb39cc598d46ac8bfb4f'),('BUILD_EVIDENCE/BUILD.stdout','ab89c84e196c6de9266e4362c1b8bb8f282acbebed1a2baebcabefe2ed1fc403'),('BUILD_EVIDENCE/BUILD.stderr','b40a0afd0435f787a596a817e9d7ebe415bec798d76037a7595a42ff44b9c058'),('BUILD_EVIDENCE/BUILD.exit','4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865'),('BUILD_EVIDENCE/FAILURE_REPORT.json','069cc35febade02ab3a0c11653168a7bea25e6aa8dd8dc5b27011037744f4633')]:assert h(z.read(n))==sha,n
 for n in ('CJ_L3_P1E_R2_WINDOWS.zip','CJ_L3_P1E_R2_ISOLATED_EVIDENCE.zip'):assert z.read('ORIGINAL_R2/'+n)==(P/n).read_bytes()
 s=z.read('BUILD_SOURCE/build_f.py').decode(); integ=z.read('BUILD_SOURCE/integrated_pipeline.py').decode(); tests=z.read('BUILD_SOURCE/test_integrated_pipeline.py')
# Save reviewed preflight before build. Registry old 434 records unchanged at PR27, independent 51-row digest established at PR26.
pre={'main':'f0fc485a090478a24e0e22a6f9ce8164d94daa3f','registry':'1.71','registry_blob':'05ce3db51710d1edf2bc2813cf17598c9bee06aa','ll':'3.48','ll_blob':'0a91cd28a19a59b2b0737c4daeb037296754b24c','todo_blob':'959150192c3479433cab71594c6a0efbc024b017','standard':'1.9','handover':'2026-12-01_FINAL','applicable_LL':['015','018','031','035','036','037','038','039'],'R1_failure_archive_sha256':pin,'R1_members_checked':11,'prior_registry_records_unchanged':434,'registry_contract_51_sha256':'9a9752c808dbf6d9acce54ede539e1ae820d929c313f5e0dff70bbd0c282dbbe','authorization':'OFFLINE_SYNTHETIC_ONLY','runtime':'NOT_EXECUTED','release':'V1_NO_GO','command':['python','-I','-B',str(S/'build_f_r2.py')], 'limits':'No actual E-drive, Git subprocess, Docker, DB, F drive, historical launchers or operational promotion; independent canonical rows verified from exact PR26 plus all 434 old records unchanged at PR27.'}
(E/'PREFLIGHT.json').write_text(json.dumps(pre,indent=2)+'\n')
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:120],s.count(a));s=s.replace(a,b,1)
# New candidate naming only; no global substitutions of historical object paths.
rep("D=W/'CJ_Docker_Collector_v1.1_L3_P1F_R1'","D=W/'CJ_Docker_Collector_v1.1_L3_P1F_R2'")
rep("main='50f017c089695bfa56710224fb7ac23e5f2ada45'","main='f0fc485a090478a24e0e22a6f9ce8164d94daa3f'")
rep("s=one(s,\"'REGISTRY_CONTRACT_41.json'\",\"'REGISTRY_CONTRACT_51.json'\");",'''# Reproduce exact old one() failure against the already-inserted historical pin list.
try:
    one(s,"'REGISTRY_CONTRACT_41.json'","'REGISTRY_CONTRACT_51.json'")
except AssertionError as ex:
    check('LL039_original_ambiguous_replacement_reproduced',str(ex)=="replacement not exact: 'REGISTRY_CONTRACT_41.json'" and s.count("'REGISTRY_CONTRACT_41.json'")==2)
else:raise AssertionError('LL039_NOT_REPRODUCED')
s=one(s,"p=Path(__file__).absolute().parent/'REGISTRY_CONTRACT_41.json';no_links(p)","p=Path(__file__).absolute().parent/'REGISTRY_CONTRACT_51.json';no_links(p)");check('LL039_history_fixture_pin_unchanged',literals(s)['E_R2_PACKAGE_PINS']==oldpins and s.count("'REGISTRY_CONTRACT_41.json'")==1);''')
rep("'TODOLIST.md':'779f0edbb40723f29de321901116a48961ff13d4','docs/LESSONS_LEARNED.md':'e31f76d18552940c6ff03427996ffef772e6e18f','docs/BASELINE_REGISTRY.json':'a8a2409c37639f087d02cb99076678fb528af783'","'TODOLIST.md':'959150192c3479433cab71594c6a0efbc024b017','docs/LESSONS_LEARNED.md':'0a91cd28a19a59b2b0737c4daeb037296754b24c','docs/BASELINE_REGISTRY.json':'05ce3db51710d1edf2bc2813cf17598c9bee06aa'")
rep("s=line(s,'CHECKPOINT','e8d8fdbb87bafc0022200f47f30b2e202c6e16f6')","s=line(s,'CHECKPOINT','a03c8b0fde9367737c07c198c0a1cef42fffc95d');s=one(s,'head in (OLD,TARGET)',\"head in (OLD,'50f017c089695bfa56710224fb7ac23e5f2ada45',TARGET)\")")
rep("registry['version']=='1.70' and len(registry['records'])==434","registry['version']=='1.71' and len(registry['records'])==444")
rep("r=one(r,\"registry='1.69',lessons_learned='3.46'\",\"registry='1.70',lessons_learned='3.47'\")","r=one(r,\"registry='1.69',lessons_learned='3.46'\",\"registry='1.71',lessons_learned='3.48'\")")
rep("LL_PRECHECK='REVIEWED_3.47'","LL_PRECHECK='REVIEWED_3.48'")
# Names for NEW source only, previous P1E/R2 references untouched.
for a,b in [("CJ_Docker_Collector_v1.1_L3_P1F_R1","CJ_Docker_Collector_v1.1_L3_P1F_R2"),("CJ_V11_L3_P1F_PR26_SYNC_R1_","CJ_V11_L3_P1F_PR27_SYNC_R2_"),("CJ_V11_L3_P1F_R1_","CJ_V11_L3_P1F_R2_"),("PR26_LOCAL_SYNC_PASS_SCOPED","PR27_LOCAL_SYNC_PASS_SCOPED"),("CoupleJudge PR26 sync gate for L3 P1F R1.","CoupleJudge PR27 sync gate for L3 P1F R2."),("1.1-L3-P1F-R1","1.1-L3-P1F-R2"),("sync_pr26.py","sync_pr27.py"),("run_p1f.py","run_p1f_r2.py"),("P1F_SOURCE_SHA256.txt","P1F_R2_SOURCE_SHA256.txt"),("P1F_README.md","P1F_R2_README.md"),("# L3-P1-F R1","# L3-P1-F R2"),("pinned PR26","pinned PR27"),("P1-F R1 isolated","P1-F R2 isolated")]:s=s.replace(a,b)
# Include immutable failed archive. Explicitly verify canonical registered metadata at Windows gate.
rep("oldpins={n:H(b) for n,b in original.items()}","oldpins={n:H(b) for n,b in original.items()}\nfailed_name='CJ_L3_P1F_R1_BUILD_FAILED_EVIDENCE.zip'\nfailed_raw=(W.parent/failed_name).read_bytes()\ncheck('LL039_failure_archive_exact',H(failed_raw)=='"+pin+"')\nwith zipfile.ZipFile(W.parent/failed_name) as z:check('LL039_failure_archive_crc',z.testzip() is None and len(z.namelist())==11)\nraws[failed_name]=failed_raw")
rep("s=one(s,\"        for item in result['registry_contract']:\",\"        need(registry['docker_collector_v1_1']['l3_p1e_r2']", "s=one(s,\"        for item in result['registry_contract']:\",\"        need(registry['docker_collector_v1_1']['l3_p1f_r1']['build_exit']==1 and registry['docker_collector_v1_1']['l3_p1f_r1']['tests_executed']==0,'F_R1_FAILURE_DRIFT')\\n        need(all(registry['records']['CJ_DOCKER_COLLECTOR_V11_L3_P1F_R1_FAILED_ARCHIVE'].get(k)==v for k,v in {'type':'ARCHIVE_SHA256','object':'CJ_L3_P1F_R1_BUILD_FAILED_EVIDENCE.zip','value':'"+pin+"','status':'HISTORICAL_REFERENCE'}.items()),'F_R1_ARCHIVE_REGISTRY_DRIFT')\\n        need(registry['docker_collector_v1_1']['l3_p1e_r2']")
rep("len(files)==36","len(files)==37");rep("len(list(D.iterdir()))==37","len(list(D.iterdir()))==38");rep("'final_set_37'","'final_set_38'")
# A stricter new size bound applies to preserved historical archives only; retain 4MiB stream/report write bound.
rep('r=r.replace("4*1024*1024","16*1024*1024") # R2 evidence archive is >4 MiB, bounded ceiling explicitly raised', '''r=one(r,"p.stat().st_size<=4*1024*1024", "p.stat().st_size<=(16*1024*1024 if p.name in ORIGINAL_PINS and p.suffix=='.zip' else 4*1024*1024)")
r=one(r,"write(saved,n,b)","e.exclusive_write(saved,n,b,16*1024*1024 if n in ORIGINAL_PINS and n.endswith('.zip') else 4*1024*1024)")''')
# Preserve current integrated pipeline version provenance.
integ=integ.replace("VERSION = '1.1-L3-P1F-R1'","VERSION = '1.1-L3-P1F-R2'").replace("MAIN = '50f017c089695bfa56710224fb7ac23e5f2ada45'","MAIN = 'f0fc485a090478a24e0e22a6f9ce8164d94daa3f'")
# Static parse before dependent execution, not claimed as runtime test.
ast.parse(s);ast.parse(integ);ast.parse(tests)
(S/'build_f_r2.py').write_text(s);(S/'integrated_pipeline.py').write_text(integ);(S/'test_integrated_pipeline.py').write_bytes(tests);(S/'prepare_f_r2.py').write_bytes(Path(__file__).read_bytes())
print('PREPARED',W)
