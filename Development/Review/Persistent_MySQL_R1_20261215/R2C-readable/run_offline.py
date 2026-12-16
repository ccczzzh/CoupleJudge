import datetime as dt,hashlib,json,subprocess,sys,uuid
from pathlib import Path
root=Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
assert Path.cwd()==root/'Development/Stage/R2C_7781102140'
folder=Path('Development/Review/Persistent_MySQL_R1_20261215/R2C-readable')
test=folder/'test_R2C_guard.py'
pins={'CJ_Persistent_MySQL_Create_R2C.py':'989845d2e8814ce0d7201f749ec6011c1846fc4b06e3db47f4df20116e178823','test_R2C_guard.py':'0b8ecbc73128cf46be7eecdf226797a5a8ff98ceaebbc2ddcaf7faa138d3e480'}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def now(): return dt.datetime.now(dt.timezone.utc)
runs=root/'Testing/Runs'
assert runs.resolve()==runs and not runs.is_junction() and sys.version_info[:2]==(3,13)
for file,digest in pins.items():
    path=folder/file
    assert path.resolve()==Path.cwd()/path and sha(path)==digest
out=runs/(now().strftime('CJ_R2C_offline_%Y%m%d_%H%M%S_')+uuid.uuid4().hex[:8])
out.mkdir(exist_ok=False)
cmd=[sys.executable,'-I','-B',test.as_posix()]
report=dict(run=out.name,scope='R2C guard and binding only. Real PR123 head objects, synthetic merge/bridge/review/archive. No execution of run() or live services.',
    utc=now().isoformat(),command=cmd,cwd=str(Path.cwd()),python=sys.version,python_sha256=sha(Path(sys.executable)),
    launcher_sha256=sha(Path(__file__)),inputs=pins,base='d01b4da92be3a94a982e32eff4f84088fb0bf6be',docs='8c8698ae67253af138600dd25588513fe688e7cf',review_parent='fadf20b13c82af6cf3bb6d1adc500f974e14e5ea',
    method='CJ-NET-CANON-1',validator_sha256=sha(root/'Testing/Scripts/CJ_Network_Validator_v1.0/network_validator.py'))
print(out,flush=True)
p=subprocess.run(cmd,capture_output=True,timeout=90,stdin=subprocess.DEVNULL)
for n,b in [('stdout',p.stdout),('stderr',p.stderr)]:
    (out/(n+'.txt')).write_bytes(b)
    report[n+'_sha256']=hashlib.sha256(b).hexdigest()
report.update(finished_utc=now().isoformat(),exit_code=p.returncode,status='PASS_SCOPED' if p.returncode==0 else 'HOLD')
(out/'result.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
print(p.stderr.decode('utf-8',errors='replace')[:1750])
print(sha(out/'result.json'))
sys.exit(p.returncode)
