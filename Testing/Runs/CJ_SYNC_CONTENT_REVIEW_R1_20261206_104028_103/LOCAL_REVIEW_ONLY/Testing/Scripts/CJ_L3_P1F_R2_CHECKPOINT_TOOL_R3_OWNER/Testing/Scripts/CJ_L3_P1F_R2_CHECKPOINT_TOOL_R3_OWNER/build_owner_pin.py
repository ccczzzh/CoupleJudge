import ast,hashlib,json,pathlib,sys,difflib
P=pathlib.Path;root=P(sys.argv[1]).resolve(strict=True);here=P(__file__).resolve().parent;run=root/'Testing/Runs/R3_OWNER_BASELINE_PIN_RETEST';prev=P(sys.argv[2]).resolve(strict=True);h=lambda b:hashlib.sha256(b).hexdigest();pre=json.loads((run/'PREFLIGHT.json').read_text());assert h(P(sys.argv[3]).read_bytes())==pre['accepted_archive'];assert here==root/'Testing/Scripts/CJ_L3_P1F_R2_CHECKPOINT_TOOL_R3_OWNER'
raw=(prev/'CJ_P1F_R2_CHECKPOINT_R3_R2.py').read_bytes();assert h(raw)==pre['accepted_tool'];old=raw.decode();s=old
def replace(text,old,new):
 assert text.count(old)==1,old[:100]
 return text.replace(old,new,1)
a={t.targets[0].id:t for t in ast.parse(s).body if isinstance(t,ast.Assign) and isinstance(t.targets[0],ast.Name)};p=json.loads(ast.literal_eval(a['PLAN'].value.args[0]));orig=json.loads(json.dumps(p));p.update(reviewed_main=pre['reviewed_main'],reviewed_pr32=pre['approved_pr32_head'],registry=pre['registry'],ll=pre['ll'],registry_records=pre['registry_records']);assert all(p[k]==orig[k] for k in ['archives','candidate','builders','excluded_evidence_members','review_scope','reviewed_pr28','reviewed_pr30','reviewed_pr31'])
s=replace(s,ast.get_source_segment(s,a['PLAN']),'PLAN = json.loads('+repr(json.dumps(p,separators=(',',':')))+')')
a={t.targets[0].id:t for t in ast.parse(s).body if isinstance(t,ast.Assign) and isinstance(t.targets[0],ast.Name)};s=replace(s,ast.get_source_segment(s,a['GOV']),'GOV = '+repr(pre['governance']));s=replace(s,'BASES = {MAIN,','BASES = {MAIN,'+repr(pre['previous_reviewed_main'])+',')
s=replace(s,'revision R3.6 R2 only.','revision R3 OWNER only.')
assert s.count("'reviewed_pr31':PLAN['reviewed_pr31'],")==2;s=s.replace("'reviewed_pr31':PLAN['reviewed_pr31'],","'reviewed_pr31':PLAN['reviewed_pr31'],'reviewed_pr32':PLAN['reviewed_pr32'],")
s=replace(s,"'CJ_L3_P1F_R2_CHECKPOINT_TOOL_R3_R2','SOURCE_NOT_IN_DESIGNATED_E_DIRECTORY'","'CJ_L3_P1F_R2_CHECKPOINT_TOOL_R3_OWNER','SOURCE_NOT_IN_DESIGNATED_E_DIRECTORY'")
assert s.count("('CJ_L3_P1F_R2_CHECKPOINT_R3_R2_'+runid)")==2;s=s.replace("('CJ_L3_P1F_R2_CHECKPOINT_R3_R2_'+runid)","('CJ_L3_P1F_R2_CHECKPOINT_R3_OWNER_'+runid)")
s=replace(s,"'checkpoint_tool_revision':'R3_R2','LL_PRECHECK':'REVIEWED_SCOPED_3.52'","'checkpoint_tool_revision':'R3_OWNER','LL_PRECHECK':'REVIEWED_SCOPED_3.53'")
s=replace(s,"branch='checkpoint/2026-12-04-l3-p1f-r2-cp-r3-r2-'+runid","branch='checkpoint/2026-12-04-l3-p1f-r2-cp-r3-owner-'+runid")
oldfunc={t.name:ast.get_source_segment(old,t) for t in ast.parse(old).body if isinstance(t,(ast.FunctionDef,ast.ClassDef))};newfunc={t.name:ast.get_source_segment(s,t) for t in ast.parse(s).body if isinstance(t,(ast.FunctionDef,ast.ClassDef))};assert all(oldfunc[n]==newfunc[n] for n in oldfunc if n not in ('main','prepare'));compile(s,'CJ_P1F_R2_CHECKPOINT_R3_OWNER.py','exec');sh=h(s.encode())
traw=(prev/'test_checkpoint_r3_6_r2.py').read_bytes();assert h(traw)==pre['accepted_harness'];t=traw.decode();t_old=t
assert t.count('CJ_P1F_R2_CHECKPOINT_R3_R2.py')==2;t=t.replace('CJ_P1F_R2_CHECKPOINT_R3_R2.py','CJ_P1F_R2_CHECKPOINT_R3_OWNER.py');t=replace(t,pre['accepted_tool'],sh)
t=replace(t,"m.PLAN['registry']=='1.75' and m.PLAN['registry_records']==531","m.PLAN['registry']=='1.76' and m.PLAN['registry_records']==541")
t=replace(t,"commit_fixture('1.75',531,False,'synthetic valid')","commit_fixture('1.76',541,False,'synthetic valid')")
t=replace(t,"[('G03','1.74',531,False),('G04','1.75',530,False),('G05','1.75',531,True)]","[('G03','1.75',541,False),('G04','1.76',540,False),('G05','1.76',541,True)]")
assert t[t.index('# Every actual Git log directory'):]==t_old[t_old.index('# Every actual Git log directory'):];compile(t,'test_checkpoint_r3_owner.py','exec')
for path,data in [(here/'CJ_P1F_R2_CHECKPOINT_R3_OWNER.py',s),(here/'test_checkpoint_r3_owner.py',t),(run/'PLAN_OWNER.json',json.dumps(p,indent=2)+'\n'),(run/'TOOL_DIFF.txt',''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='R3.6_R2',tofile='R3_OWNER'))),(run/'HARNESS_DIFF.txt',''.join(difflib.unified_diff(t_old.splitlines(True),t.splitlines(True),fromfile='R3.6_R2',tofile='R3_OWNER')))]:
 with path.open('x',encoding='utf-8',newline='\n') as f:f.write(data)
print(json.dumps({'status':'BUILT_STATIC_ONLY','source_sha256':sh,'source_size':len(s.encode()),'test_sha256':h(t.encode()),'test_size':len(t.encode()),'governance_pins':len(pre['governance']),'prior_pass_archive_verified':True,'unchanged_tool_functions':len(oldfunc)-2,'unchanged_assets':{k:len(p[k]) for k in ['archives','candidate','builders','excluded_evidence_members']}},indent=2))
