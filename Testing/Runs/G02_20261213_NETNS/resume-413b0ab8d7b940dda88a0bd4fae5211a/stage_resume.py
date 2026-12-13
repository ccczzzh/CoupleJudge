"""G02 resume from existing dedicated network; NEVER releases MySQL FIFO.
Default is read-only; --execute requires scoped approval and reviewed main.
No network creation, cleanup, rule installation, SQL or product source edits.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import tarfile
import time
import uuid
from datetime import datetime, timezone

ROOT = Path(r'E:\Code\Unity Hub\Code\CoupleJudge\Testing\Runs\G02_20261213_NETNS')
BRIDGE_OLD = '24e8a9b5eab4658d9450d86e72d7f76330a36914489c8285a028b23e7ef36973'
BRIDGE = 'a5f8b47ad57b62a5003a0b70bf79ef63be608313899384257c2831621e0868bf'
NET = 'a16f1513e6afda797f263e55882e8a7d982936d93df90c9fdd24b00be67e2f8c'
NONCE = 'ccc34a7a34ea4de18a6e36cce8cbc052'
HEAD = '37bdfe4634e8944b3a49af6b7ea14a83594a882a'
OLD_MAIN = '12bb7651fd2541f5cdfe3152ee6365212cc4ecf9'
IMAGE = 'sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b'
HASHES = {
 'stage.py':'fdd9b456e6fe2f7d8d9ae1adb8082a2a1aaedf242427a6ca231eda8091735b68',
 'offline.py':'ab9567d4ddaf011e42a851184f3127a35db4eded1ab5aef3c0a9238d5b33d56b',
 'offline.tar':'d3fc83435594d911b71a9aa9d4aca5a709cf89c22c98ccd48b7f35735775fccf',
 'intent.json':'7bf0da350c880afe2c37c9cf0a82e9027a323e47f813e9371f49cfa6ec4c90bd',
 'network.json':'6165426c504bfe2b54d8745815886607be86f83c7dce8ec8aa84f7ed57e58d30',
 'before.json':'c26df7cf60076646de334c7c103ee6c20d8f9385b07749896dddd16bccc7c977',
 'after-network-guard.json':'b35f63c6289cdfbe7ffe8f5b96ff708ec14773d2edb8e617307c378d1c0b00e7',
 'tools.json':'8b949f219d168a95ee15d58b27d578ab27e67b58f7a949a37e72d97f2232f4f6',
 'gate-result.json':'24593ed74dba14fb56640caa207f5c08eb70cd7d4ddefe19435560363fb55c11'}
PREPARE_HASH = '0fb3b4528cc30863e9f4ef493b54ca1531ada41664a906840cf2ac3b605d62ff'


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding='utf-8'))


def without(d, *keys):
    return {k:v for k,v in d.items() if k not in keys}


def historical_transition(before, after):
    a, b = copy.deepcopy(before), copy.deepcopy(after)
    old = a['networks'].pop(BRIDGE_OLD)
    new = b['networks'].pop(BRIDGE)
    require(old['Id']==BRIDGE_OLD and new['Id']==BRIDGE and old['Name']==new['Name']=='bridge', 'bridge identity')
    require(not old['Containers'] and not new['Containers'], 'bridge active endpoints')
    require(without(old,'Id','Created')==without(new,'Id','Created'), 'bridge configuration drift')
    require(a==b, 'historical resources drifted at prior stop')


def compare(now, reference, dedicated, cids=(), members=()):
    x=copy.deepcopy(now)
    n=x['networks'].pop(NET,None)
    require(n is not None, 'dedicated network absent')
    require(without(n,'Containers')==without(dedicated,'Containers'), 'dedicated network configuration drift')
    require(set((n['Containers'] or {}).keys())==set(members), 'unexpected dedicated network membership')
    for cid in cids:
        require(x['containers'].pop(cid,None) is not None, 'owned container absent')
    require(x==reference, 'protected resource drift (including default bridge)')


def git(r2,*args):
    p=subprocess.run(['git','--no-optional-locks','-C',str(r2),*args],capture_output=True,text=True,timeout=45,env=dict(os.environ,GIT_TERMINAL_PROMPT='0'))
    require(p.returncode==0,'git '+args[0]+' failed')
    return p.stdout.strip()


def verify_payload(root):
    manifest=read(root/'tools.json')['files']
    require(len(manifest)==13,'tool count mismatch')
    seen=set()
    with tarfile.open(root/'offline.tar','r:') as t:
        for item in t:
            require(item.isfile() and item.name.startswith('g02tool/'),'unsafe tool archive member')
            name=item.name[len('g02tool/'):]
            require(re.fullmatch(r'[A-Za-z0-9_.+-]+',name) and name in manifest and name not in seen,'unexpected tool archive member')
            data=t.extractfile(item).read()
            m=manifest[name]
            require(len(data)==m['size'] and hashlib.sha256(data).hexdigest()==m['sha256'],'tool member hash mismatch')
            seen.add(name)
    require(seen==set(manifest) and {'nft','ld-linux-x86-64.so.2'}<=seen,'tool archive incomplete')


def load_stage(root, old):
    sys.dont_write_bytecode=True
    spec=importlib.util.spec_from_file_location('g02_original_stage',root/'stage.py')
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    require(Path(mod.prior.__file__).resolve()==(old/'prepare.py').resolve(),'wrong prepare dependency')
    require(mod.prior.image==IMAGE,'wrong image constant')
    return mod


def preflight(root, r2, old):
    require(sys.flags.optimize==0,'optimized Python not allowed')
    for name,digest in HASHES.items():
        require(sha(root/name)==digest,'hash mismatch: '+name)
    require(sha(old/'prepare.py')==PREPARE_HASH,'prepare hash mismatch')
    verify_payload(root)
    require(git(r2,'rev-parse','HEAD')==HEAD and not git(r2,'status','--porcelain'),'R2 identity/status mismatch')
    intent=read(root/'intent.json')
    name='btwn-b4-'+NONCE[:14]; net='btwn-g02-'+NONCE[:14]+'-net'
    require(all(intent.get(k)==v for k,v in dict(nonce=NONCE,name=name,net=net,helper=name+'-netsetup').items()),'intent mismatch')
    require(read(root/'network.json')==NET,'saved network mismatch')
    require(not any((root/n).exists() for n in ('main.json','helper.json','binding.json')),'prior container creation evidence exists; do not retry')
    before=read(root/'before.json'); ref=read(root/'after-network-guard.json')
    historical_transition(before,ref)
    require(len(ref['containers'])==18 and len(ref['networks'])==11 and IMAGE in ref['images'],'prior inventory shape mismatch')
    mod=load_stage(root,old)
    p=subprocess.run(['docker','context','inspect','desktop-linux','--format','{{.Endpoints.docker.Host}}'],capture_output=True,text=True,timeout=30)
    require(p.returncode==0 and p.stdout.strip()=='npipe:////./pipe/dockerDesktopLinuxEngine','Docker context mismatch')
    require(mod.cmd('version','--format','{{.Server.Version}}')=='29.10.1','engine version changed')
    now=mod.prior.inventory(); d=now['networks'].get(NET)
    require(d is not None and d['Id']==NET and d['Name']==net and d['Driver']=='bridge' and d['Scope']=='local' and not d['Internal'] and not d['EnableIPv6'] and not d['Containers'] and d['Labels'].get('btwn.b4.nonce')==NONCE and d['Options'].get('com.docker.network.bridge.enable_icc')=='false','dedicated network guard')
    compare(now,ref,d)
    return mod,ref,d,name,net


def execute(mod, ref, dedicated, name, net, root, reviewed_main):
    # An exclusive marker makes execution once-only even if Docker fails mid-stage.
    marker=root/'resume-execution.json'
    with marker.open('x',encoding='utf-8') as f:
        json.dump(dict(bridge=BRIDGE,network=NET,head=HEAD,reviewed_main=reviewed_main,source_sha256=sha(Path(__file__)),utc=datetime.now(timezone.utc).isoformat()),f)
    out=root/('resume-'+uuid.uuid4().hex)
    out.mkdir()
    with (out/'stage_resume.py').open('xb') as f: f.write(Path(__file__).read_bytes())
    def save(n,o):
        with (out/n).open('x',encoding='utf-8') as f: json.dump(o,f,indent=2)
    def snap(tag,cids=(),members=()):
        now=mod.prior.inventory(); save(tag+'.json',now); compare(now,ref,dedicated,cids,members)
    def run(*a,**kw):
        # Never print raw Docker stderr or environment (ephemeral credentials).
        try: return mod.cmd(*a,**kw)
        except Exception as e:
            m=re.search(r' exit (\d+):',str(e))
            code=m.group(1) if m else 'TIMEOUT' if isinstance(e,subprocess.TimeoutExpired) else 'UNKNOWN'
            raise RuntimeError('Docker command failed: '+a[0]+' exit='+code) from None
    def inspect(cid): return json.loads(run('inspect',cid))[0]
    def safe_mounts(d, size):
        h=d['HostConfig']
        require(not h['Privileged'] and not h['AutoRemove'] and not h.get('Binds') and not h.get('Mounts') and not h.get('Devices') and h['RestartPolicy']['Name']=='no' and h['Tmpfs']=={'/var/lib/mysql':'rw,size='+size} and all(m['Type']=='tmpfs' and m['Destination']=='/var/lib/mysql' for m in d['Mounts']),'mount/privilege guard')
        require('no-new-privileges' in ' '.join(h.get('SecurityOpt') or []),'no-new-privileges missing')
    def wait_fifo(cid,path):
        for _ in range(15):
            try:
                if run('exec',cid,'bash','-c','test -p '+path+' && cat /proc/1/comm')=='bash': return
            except RuntimeError: pass
            time.sleep(1)
        raise RuntimeError('waiting entrypoint not verified')
    def caps(cid):
        v=run('exec',cid,'bash','-c','grep -E "^(CapEff|CapBnd):" /proc/1/status')
        return {k:int(x,16) for k,x in (line.split() for line in v.splitlines())}
    cid=hid=None
    print('EVIDENCE_DIR='+str(out),flush=True)
    try:
        snap('before-resume')
        label='btwn.b4.nonce='+NONCE
        gate='set -eu; umask 077; rm -f /dev/shm/g02-start; mkfifo /dev/shm/g02-start; IFS= read -r permit </dev/shm/g02-start; rm -f /dev/shm/g02-start; test "$permit" = "$1"; shift; exec /usr/local/bin/docker-entrypoint.sh "$@"'
        env=dict(os.environ,MYSQL_ROOT_PASSWORD=secrets.token_hex(24),MYSQL_PASSWORD=secrets.token_hex(24))
        cid=run('create','--pull=never','--name',name,'--label',label,'--network',net,'--publish','127.0.0.1::3306/tcp','--cap-drop','NET_ADMIN','--cap-drop','NET_RAW','--security-opt','no-new-privileges=true','--tmpfs','/var/lib/mysql:rw,size=1024m','--memory','1536m','--cpus','2','--pids-limit','256','--restart=no','--entrypoint','/bin/bash','-e','MYSQL_ROOT_PASSWORD','-e','MYSQL_PASSWORD','-e','MYSQL_DATABASE=btwn_b4_synthetic','-e','MYSQL_USER=btwn_b4_test',IMAGE,'-c',gate,'g02',NONCE,'mysqld','--character-set-server=utf8mb4','--collation-server=utf8mb4_0900_bin','--skip-log-bin','--mysqlx=0',env=env)
        del env
        save('main.json',cid); print('MAIN_ID='+cid,flush=True)
        require(re.fullmatch('[a-f0-9]{64}',cid),'bad main ID')
        snap('after-main-create',[cid]); d=inspect(cid); h=d['HostConfig']; safe_mounts(d,'1024m')
        require(d['Id']==cid and d['Name']=='/'+name and d['Image']==IMAGE and d['State']['Status']=='created' and d['Config']['Labels']['btwn.b4.nonce']==NONCE and not h['CapAdd'] and set(h['CapDrop'])=={'NET_ADMIN','NET_RAW'},'main identity/capability guard')
        require(h['Memory']==1536*1024**2 and h['NanoCpus']==2000000000 and h['PidsLimit']==256,'main resource limits')
        require(h['NetworkMode'] in (NET,net) and set(d['NetworkSettings']['Networks'])=={net} and h['PortBindings']=={'3306/tcp':[{'HostIp':'127.0.0.1','HostPort':''}]},'main network guard')
        run('start',cid); snap('after-main-start',[cid],[cid]); d=inspect(cid)
        ports={k:v for k,v in d['NetworkSettings']['Ports'].items() if v}
        require(set(ports)=={'3306/tcp'} and len(ports['3306/tcp'])==1 and ports['3306/tcp'][0]['HostIp']=='127.0.0.1' and 0<int(ports['3306/tcp'][0]['HostPort'])<=65535,'actual loopback binding missing')
        require(d['State']['Running'] and d['RestartCount']==0 and set(d['NetworkSettings']['Networks'])=={net},'main running identity')
        save('binding.json',ports); wait_fifo(cid,'/dev/shm/g02-start')
        c=caps(cid); require(set(c)=={'CapEff:','CapBnd:'} and all(not (v & ((1<<12)|(1<<13))) for v in c.values()),'main forbidden capabilities')
        helper='set -eu; umask 077; mkfifo /dev/shm/g02-finish; read -r done </dev/shm/g02-finish; test "$done" = finish'
        hid=run('create','--pull=never','--name',name+'-netsetup','--label','btwn.g02.setup='+NONCE,'--network','container:'+cid,'--cap-drop','ALL','--cap-add','NET_ADMIN','--security-opt','no-new-privileges=true','--tmpfs','/var/lib/mysql:rw,size=1m','--memory','96m','--pids-limit','24','--restart=no','--entrypoint','/bin/bash',IMAGE,'-c',helper)
        save('helper.json',hid); print('HELPER_ID='+hid,flush=True)
        require(re.fullmatch('[a-f0-9]{64}',hid),'bad helper ID')
        snap('after-helper-create',[cid,hid],[cid]); d=inspect(hid); h=d['HostConfig']; safe_mounts(d,'1m')
        require(d['Id']==hid and d['Name']=='/'+name+'-netsetup' and d['Image']==IMAGE and d['State']['Status']=='created' and d['Config']['Labels']['btwn.g02.setup']==NONCE and h['NetworkMode']=='container:'+cid and h['CapDrop']==['ALL'] and h['CapAdd']==['NET_ADMIN'] and not h['PortBindings'] and h['Memory']==96*1024**2 and h['PidsLimit']==24,'helper guard')
        run('cp','-',hid+':/',data=(root/'offline.tar').read_bytes()); snap('after-tool-copy',[cid,hid],[cid])
        run('start',hid); snap('after-helper-start',[cid,hid],[cid]); wait_fifo(hid,'/dev/shm/g02-finish')
        require(inspect(hid)['State']['Running'] and inspect(hid)['RestartCount']==0,'helper running guard')
        hc=caps(hid); require(hc=={'CapEff:':1<<12,'CapBnd:':1<<12},'helper runtime capability guard')
        mn=run('exec',cid,'readlink','/proc/1/ns/net'); hn=run('exec',hid,'readlink','/proc/1/ns/net')
        require(re.fullmatch(r'net:\[\d+\]',mn) and mn==hn,'namespace identity mismatch')
        wait_fifo(cid,'/dev/shm/g02-start'); snap('final',[cid,hid],[cid])
        save('result.json',dict(status='GATED_CONTAINERS_READY',main=cid,helper=hid,ports=ports,namespace=mn,main_caps=c,helper_caps=hc,mysql_gate='NOT_RELEASED',rules='NOT_EXECUTED'))
        print('STAGE_RESULT=GATED_CONTAINERS_READY')
    except Exception as e:
        save('failure.json',dict(status='FAIL_STOPPED',reason=str(e),main=cid,helper=hid,mysql_gate='NOT_RELEASED'))
        raise


def self_test():
    def reject(fn):
        try: fn()
        except (RuntimeError,KeyError): return
        raise AssertionError('guard unexpectedly accepted')
    a={'containers':{'x':['exited']},'images':['i'],'volumes':['v'],'networks':{BRIDGE_OLD:{'Id':BRIDGE_OLD,'Name':'bridge','Created':'a','Containers':{},'Options':{'x':1}}}}
    b=copy.deepcopy(a); n=b['networks'].pop(BRIDGE_OLD); n.update(Id=BRIDGE,Created='b'); b['networks'][BRIDGE]=n
    historical_transition(a,b)
    x=copy.deepcopy(b); x['networks'][BRIDGE]['Options']['x']=2; reject(lambda:historical_transition(a,x))
    x=copy.deepcopy(b); x['containers']['x']=['running']; reject(lambda:historical_transition(a,x))
    dedicated={'Id':NET,'Containers':{},'Options':{'icc':'false'}}; x=copy.deepcopy(b); x['networks'][NET]=dedicated
    compare(x,b,dedicated)
    y=copy.deepcopy(x); y['networks'][NET]['Containers']={'bad':{}}; reject(lambda:compare(y,b,dedicated))
    y=copy.deepcopy(x); y['containers']['bad']=['created']; reject(lambda:compare(y,b,dedicated))
    y=copy.deepcopy(x); y['networks'][BRIDGE]['Created']='new'; reject(lambda:compare(y,b,dedicated))
    y=copy.deepcopy(x); y['networks'][NET]['Options']['icc']='true'; reject(lambda:compare(y,b,dedicated))
    print('SELF_TEST=8/8 PASS (synthetic guard checks only)')


def main():
    p=argparse.ArgumentParser(); p.add_argument('--self-test',action='store_true'); p.add_argument('--execute',action='store_true'); p.add_argument('--approved-bridge'); p.add_argument('--reviewed-main'); args=p.parse_args()
    if args.self_test: self_test(); return
    old=Path(os.environ['LOCALAPPDATA'])/'CJ-G02'/'d0627a1c9ee344b0a3749ba0cd1447a9'/'evidence'; r2=old.parent/'r2'
    if args.execute:
        require(args.approved_bridge==BRIDGE,'explicit scoped bridge authorization required')
        require(args.reviewed_main and re.fullmatch('[a-f0-9]{40}',args.reviewed_main) and args.reviewed_main!=OLD_MAIN,'reviewed canonical synchronization commit required')
        remote=git(r2,'ls-remote','https://github.com/ccczzzh/CoupleJudge.git','refs/heads/main')
        require(remote.split()==[args.reviewed_main,'refs/heads/main'],'reviewed main no longer current')
        require(not (ROOT/'resume-execution.json').exists(),'execution marker exists; inspect prior attempt, do not rerun')
    mod,ref,d,name,net=preflight(ROOT,r2,old)
    print('PREFLIGHT=PASS_SCOPED')
    if args.execute: execute(mod,ref,d,name,net,ROOT,args.reviewed_main)
    else: print('STAGE_RESULT=READ_ONLY_COMPLETE; no Docker mutation')


if __name__=='__main__':
    try: main()
    except Exception as e:
        # Never dump traceback or inspect environment to the conversation.
        print('STAGE_RESULT=FAIL_STOPPED'); print('REASON='+str(e)); sys.exit(1)
    finally:
        print('MYSQL_GATE=NOT_RELEASED; NFT_RULES=NOT_EXECUTED; G02_ACCEPTANCE=BLOCKED')
