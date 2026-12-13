"""Scoped synthetic R7 checks (reused R6 suite; R7 execution pending). No Docker/remote API calls."""
import ast, copy, contextlib, io, importlib.util, json, tempfile
from pathlib import Path
p=Path(__file__).with_name('stage_resume_r7.py')
spec=importlib.util.spec_from_file_location('r7',p); m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
count=0
def ok(f):
 global count
 f();count+=1
def reject(f):
 global count
 try:f()
 except (RuntimeError,KeyError,TypeError):count+=1;return
 raise AssertionError('unexpected accept')
bridge={'Id':m.R5_BRIDGE,'Name':'bridge','Driver':'bridge','Scope':'local','Internal':False,'Options':{'com.docker.network.bridge.default_bridge':'true'},'Containers':{},'Created':'a'}
ref={'containers':{'old':['exited']},'images':['image'],'volumes':[],'networks':{m.R5_BRIDGE:bridge}}
def status(a,b):return {'IPAM':{'Subnets':{'172.26.0.0/16':{'IPsInUse':a,'DynamicIPsAvailable':b}}}}
ded={'Id':m.NET,'Containers':{},'Options':{'icc':'false'},'IPAM':{'Config':[{'Subnet':'172.26.0.0/16'}]},'Status':status(3,65533)}
active=copy.deepcopy(ded);active['Containers']={m.EXISTING_MAIN:{'EndpointID':'e','IPv4Address':'172.26.0.2/16'}};active['Status']=status(4,65532)
ok(lambda:m.active_network(ded,active))
for field,value in [('Status',status(5,65531)),('Status',status(4,65533)),('Status',{}),('Status',dict(status(4,65532),other=1)),('Options',{'icc':'true'}),('IPAM',{}),('Containers',{}),('Containers',{'foreign':{}}),('Containers',dict(active['Containers'],foreign={})),('EnableIPv6',True)]:
 x=copy.deepcopy(active);x[field]=value;reject(lambda:m.active_network(ded,x))
x=copy.deepcopy(ded);x['Status']=status(2,65534);reject(lambda:m.active_network(x,active))
before=copy.deepcopy(ref);before['networks'][m.NET]=copy.deepcopy(ded);created=['created','0001-01-01T00:00:00Z','0001-01-01T00:00:00Z','no','0'];before['containers'][m.EXISTING_MAIN]=created
running=copy.deepcopy(before);running['containers'][m.EXISTING_MAIN]=m.MAIN_STATE[:];running['networks'][m.NET]=copy.deepcopy(active)
ok(lambda:m.compare_running(running,ref,active,[m.EXISTING_MAIN]))
for change in ['endpoint','status','extra_container','main_restart','other_network','image','volume']:
 x=copy.deepcopy(running)
 if change=='endpoint':x['networks'][m.NET]['Containers'][m.EXISTING_MAIN]['EndpointID']='different'
 elif change=='status':x['networks'][m.NET]['Status']=status(5,65531)
 elif change=='extra_container':x['containers']['extra']=['created']
 elif change=='main_restart':x['containers'][m.EXISTING_MAIN][-1]='1'
 elif change=='other_network':x['networks']['foreign']={'Name':'foreign'}
 elif change=='image':x['images'].append('foreign')
 elif change=='volume':x['volumes'].append('foreign')
 reject(lambda:m.compare_running(x,ref,active,[m.EXISTING_MAIN]))
# Test checkpoint pins and exact delta with synthetic file bytes only.
with tempfile.TemporaryDirectory() as t:
 root=Path(t);r=root/m.R5_RUN;r.mkdir(); diag=root/m.DIAGNOSTIC_RUN;diag.mkdir()
 def write(path,obj):path.write_text(json.dumps(obj))
 write(r/'before-resume.json',before);write(r/'after-main-start.json',running);write(r/'before-resume-bridge.json',dict(stage='before-resume',Id=m.R5_BRIDGE,Created='a'))
 write(r/'main.json',m.EXISTING_MAIN);write(r/'failure.json',dict(status='FAIL_STOPPED',reason='dedicated network configuration drift',main=m.EXISTING_MAIN,helper=None,mysql_gate='NOT_RELEASED',docker_outcome='RECHECK_REQUIRED_NO_RETRY'))
 write(r/'command-intent-ec10258f075b49349bbe5bed2eb3adce.json',dict(action='start',target_role=m.EXISTING_MAIN,utc='2026-12-13T15:15:15.031491+00:00'));(r/'stage_resume.py').write_text('fixture')
 for n in m.MARKER_HASHES:write(root/n,{})
 write(root/'resume-execution-after-main.json',dict(reused_main=m.EXISTING_MAIN,policy=m.POLICY,network=m.NET,head=m.HEAD,reviewed_main=m.OLD_MAIN,review_id=6320528761,owner_confirmation_id=7674777167,source_sha256=m.R5_SOURCE,evidence_dir=m.R5_RUN))
 write(diag/'report.json',{'fixture':True})
 m.R5_HASHES={f.name:m.sha(f) for f in r.iterdir()};m.MARKER_HASHES={n:m.sha(root/n) for n in m.MARKER_HASHES};m.DIAGNOSTIC_HASH=m.sha(diag/'report.json')
 ok(lambda:m.r5_checkpoint(root,ref,ded,created))
 (r/'extra').touch();reject(lambda:m.r5_checkpoint(root,ref,ded,created));(r/'extra').unlink()
 for path in [r/'failure.json',root/'resume-execution-after-main.json',diag/'report.json']:
  old=path.read_bytes();path.write_bytes(old+b' ');reject(lambda:m.r5_checkpoint(root,ref,ded,created));path.write_bytes(old)
 x=copy.deepcopy(running);x['networks'][m.NET]['Status']=status(5,65531);write(r/'after-main-start.json',x);m.R5_HASHES['after-main-start.json']=m.sha(r/'after-main-start.json');reject(lambda:m.r5_checkpoint(root,ref,ded,created))
# Only actual helper creation/start/copy in mocked successful execution.
tree=ast.parse(p.read_text());fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='execute')
mut=[n for n in ast.walk(fn) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='run' and n.args and isinstance(n.args[0],ast.Constant) and n.args[0].value in ('create','start','cp')]
assert sorted(n.args[0].value for n in mut)==['cp','create','start'] and all(ast.unparse(n.args[1])=='hid' for n in mut if n.args[0].value=='start');count+=1
func=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='verify_existing_command');gate=ast.literal_eval(func.body[0].value)
helper_id='e'*64;name='btwn-b4-'+m.NONCE[:14];net='btwn-g02-'+m.NONCE[:14]+'-net'
def mock_flow(fault=None):
 calls=[];states={m.EXISTING_MAIN:m.MAIN_STATE[:]}
 def inspect(cid):
  main=cid==m.EXISTING_MAIN;st=states[cid]
  cfg={'Labels':{('btwn.b4.nonce' if main else 'btwn.g02.setup'):m.NONCE}}
  if main:cfg.update(Entrypoint=['/bin/bash'],Cmd=['-c',gate,'g02',m.NONCE,'mysqld','--character-set-server=utf8mb4','--collation-server=utf8mb4_0900_bin','--skip-log-bin','--mysqlx=0'],Env=['MYSQL_DATABASE=btwn_b4_synthetic','MYSQL_USER=btwn_b4_test','MYSQL_PASSWORD='+'a'*48,'MYSQL_ROOT_PASSWORD='+'b'*48])
  h=dict(Privileged=False,AutoRemove=False,Binds=None,Mounts=None,Devices=None,RestartPolicy={'Name':'no'},Tmpfs={'/var/lib/mysql':'rw,size='+('1024m' if main else '1m')},SecurityOpt=['no-new-privileges=true'],CapDrop=['ALL'],CapAdd=['CAP_'+v for v in (m.MAIN_CAPS if main else ['NET_ADMIN'])],Memory=(1536 if main else 96)*1024**2,NanoCpus=2000000000 if main else 500000000,PidsLimit=256 if main else 24,NetworkMode=net if main else 'container:'+m.EXISTING_MAIN,PortBindings={'3306/tcp':[{'HostIp':'127.0.0.1','HostPort':''}]} if main else {})
  if main and fault=='configured_caps':h['CapAdd'].append('CAP_NET_RAW')
  ports=copy.deepcopy(m.MAIN_PORT) if main else {}
  if main and fault=='port':ports['3306/tcp'][0]['HostPort']='12345'
  return dict(Id=cid,Name='/'+name+('' if main else '-netsetup'),Image=m.IMAGE,State=dict(Status=st[0],Running=st[0]=='running',StartedAt=st[1],FinishedAt=st[2]),RestartCount=0,Config=cfg,HostConfig=h,Mounts=[],NetworkSettings={'Networks':{net:{}},'Ports':ports})
 def inventory():
  x=copy.deepcopy(running);x['containers'].update(copy.deepcopy(states))
  if fault=='status_after_helper' and helper_id in states:x['networks'][m.NET]['Status']=status(5,65531)
  return x
 def docker(*args,**kw):
  calls.append(args)
  if args[0]=='inspect':return json.dumps([inspect(args[1])])
  if args[0]=='create':
   assert name+'-netsetup' in args and 'container:'+m.EXISTING_MAIN in args
   states[helper_id]=created[:];return helper_id
  if args[0]=='cp':return ''
  if args[0]=='start':
   assert args[1]==helper_id;states[helper_id]=['running','2026-12-13T15:20:00Z','0001-01-01T00:00:00Z','no','0'];return helper_id
  if args[0]=='exec':
   if args[2]=='readlink':return 'net:[12345]'
   if 'test -p' in args[-1]:return '' if fault=='fifo' else 'bash'
   if 'CapEff' in args[-1]:
    mask=m.MAIN_MASK if args[1]==m.EXISTING_MAIN else 1<<12
    if fault=='runtime_caps' and args[1]==m.EXISTING_MAIN:mask|=1<<12
    return f'CapEff: {mask:x}\nCapBnd: {mask:x}'
  raise AssertionError('unexpected mock call '+repr(args))
 with tempfile.TemporaryDirectory() as t:
  root=Path(t);(root/'offline.tar').write_bytes(b'mock');orig=m.docker,m.inventory,m.time.sleep;m.docker,m.inventory,m.time.sleep=docker,inventory,lambda _:None
  try:
   with contextlib.redirect_stdout(io.StringIO()):
    try:m.execute(ref,active,name,net,root,'a'*40,{'Id':m.R5_BRIDGE,'Created':'a'},123,456);passed=True
    except RuntimeError:passed=False
   assert passed==(fault is None)
   out=next(x for x in root.glob('resume-*') if x.is_dir());assert (root/m.CONTINUATION_MARKER).is_file()
   mutations=[(a[0],a[1]) for a in calls if a[0] in ('create','start','cp')]
   if fault is None:
    assert mutations==[('create','--pull=never'),('cp','-'),('start',helper_id)] and (out/'result.json').is_file()
   elif fault=='status_after_helper':assert mutations==[('create','--pull=never')] and (out/'failure.json').is_file()
   else:assert not mutations and (out/'failure.json').is_file()
  finally:m.docker,m.inventory,m.time.sleep=orig
for fault in [None,'configured_caps','port','fifo','runtime_caps','status_after_helper']:ok(lambda:mock_flow(fault))
# Verify reused functions exactly at AST level, including the R4 review protocol except PR-specific literals.
old=ast.parse(p.with_name('stage_resume_r5.py').read_text());a={n.name:ast.dump(n,include_attributes=False) for n in old.body if isinstance(n,ast.FunctionDef)};b={n.name:ast.dump(n,include_attributes=False) for n in tree.body if isinstance(n,ast.FunctionDef)}
unchanged=sorted(k for k in a if a[k]==b.get(k));assert {'compare','configured_caps','check_caps','helper_limits','inventory','verify_existing_command','validate_owner_confirmation'}<=set(unchanged)
print(f'TARGETED_CHECKS={count}/{count} PASS (synthetic only; no external calls)')
print('UNCHANGED_AST_FUNCTIONS='+str(len(unchanged)))
