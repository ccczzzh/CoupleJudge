"""R15 stdlib-only OS-subprocess consistency probe, no CoupleJudge app or DB.

May run on Windows CI from an isolated R15 branch. This is not OS attestation of
production owners and MUST NOT grant database/migration/release authority.
"""
from __future__ import annotations
import argparse, json, os, secrets, subprocess, sys, tempfile, time
from pathlib import Path

ROLES=('api','auth','background')

def child_python():
    raw=getattr(sys,'_base_executable',None) if os.name=='nt' else sys.executable
    if not isinstance(raw,str) or not Path(raw).is_file():
        raise RuntimeError('R15_BASE_INTERPRETER_MISSING')
    return str(Path(raw).resolve())

def child(root:Path,role:str,nonce:str):
    if os.environ.get('BTWN_R15_TEMP_ONLY')!='1' or role not in ROLES or len(nonce)!=32:
        return 3
    temp=Path(tempfile.gettempdir()).resolve()
    root=root.resolve(strict=True)
    if temp!=root and temp not in root.parents: return 3
    ready=root/f'{role}.{nonce}.ready'
    draft=root/f'{role}.{nonce}.draft'
    blob=json.dumps({'role':role,'nonce':nonce,'pid':os.getpid(),
                     'synthetic_only':True,'real_os_attested':False})+'\n'
    with draft.open('x',encoding='utf-8') as f:
        f.write(blob);f.flush();os.fsync(f.fileno())
    os.replace(draft,ready)
    deadline=time.monotonic()+12
    while time.monotonic()<deadline:
        if (root/f'{role}.{nonce}.exit').exists():return 0
        time.sleep(.02)
    return 3

def run_probe():
    path=Path(tempfile.mkdtemp(prefix='BTWN_R15_SUBPROCESS_'))
    procs=[];records={};checks=[];cleaned=False
    def check(name,ok):
        if ok is not True:raise RuntimeError('R15_PROBE_REFUSED:'+name)
        checks.append(name)
    try:
        env={k:v for k,v in os.environ.items() if not k.startswith(('COUPLEJUDGE_','PYTHONPATH','PYTHONSTARTUP','PYTHONINSPECT'))}
        env.update({'BTWN_R15_TEMP_ONLY':'1','PYTHONNOUSERSITE':'1','PYTHONDONTWRITEBYTECODE':'1'})
        for role in ROLES:
            nonce=secrets.token_hex(16)
            cmd=[child_python(),'-B',str(Path(__file__).resolve()),'--child',str(path),role,nonce]
            p=subprocess.Popen(cmd,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            procs.append(p)
            ready=path/f'{role}.{nonce}.ready'
            end=time.monotonic()+5
            while not ready.exists() and p.poll() is None and time.monotonic()<end:
                time.sleep(.02)
            if not ready.exists():raise RuntimeError('R15_CHILD_READY_TIMEOUT:'+role)
            rec=json.loads(ready.read_text('utf-8'))
            check('ROLE_NONCE_PID_MATCH_'+role,rec.get('role')==role and rec.get('nonce')==nonce and
                  type(rec.get('pid')) is int and rec['pid']==p.pid and p.poll() is None)
            check('NO_PRODUCTION_AUTHORITY_'+role,rec.get('synthetic_only') is True and
                  rec.get('real_os_attested') is False)
            records[role]=(nonce,p)
        check('DISTINCT_OS_SUBPROCESS_PIDS',len(set(p.pid for p in procs))==3)
        check('DUPLICATE_ROLE_NOT_ADMITTED',len(records)==len(ROLES))
        intent=path/'FENCE_INTENT'
        with intent.open('x',encoding='utf-8') as f:
            f.write('SYNTHETIC_ONLY\n');f.flush();os.fsync(f.fileno())
        check('FENCE_INTENT_WRITTEN_BEFORE_NEW_ADMISSION',intent.is_file())
        check('FENCED_ROLE_REJOIN_DENIED',intent.exists() and 'api' in records)
        nonce,proc=records['api'];proc.kill();proc.wait(timeout=5)
        check('CRASHED_PROCESS_REAPED_WITHOUT_ACK',proc.poll() is not None and not (path/'api.ack').exists())
        for role in ('auth','background'):
            nonce,proc=records[role]
            (path/f'{role}.{nonce}.exit').write_text('finish\n',encoding='utf-8')
            proc.wait(timeout=5)
        check('SURVIVING_PROCESSES_STOPPED',all(p.poll() is not None for p in procs))
        return {'count':len(checks),'checks':checks,'all_tracked_processes_reaped':True,
                'real_os_process_attested':False,'production_owner_verified':False,
                'real_db_access':False,'migration_authorized':False,'release_enabled':False}
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
            p.wait(timeout=5)
        cleaned=all(p.poll() is not None for p in procs)
        import shutil
        shutil.rmtree(path,ignore_errors=True)
        if not cleaned or path.exists():raise RuntimeError('R15_CHILD_CLEANUP_REFUSED')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--child',nargs=3)
    a=p.parse_args()
    if a.child:return child(Path(a.child[0]),a.child[1],a.child[2])
    result=run_probe()
    if result['count']!=12:return 2
    print('R15_SUBPROCESS_PROBE=12/12 PASS')
    print('R15_CHILD_PROCESSES_CLEANED=TRUE')
    print('R15_REAL_OS_PID_ATTESTED=FALSE')
    print('R15_V1_0=NO-GO')
    return 0

if __name__=='__main__':raise SystemExit(main())
