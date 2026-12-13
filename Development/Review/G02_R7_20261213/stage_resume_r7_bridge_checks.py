"""Offline exact-function bridge checks; never execute the operational module."""
import ast
import copy
import contextlib
import io
import json
import os
import time
import uuid
from datetime import datetime, timezone
import hashlib
import re
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

FUNCTIONS = ('require', 'without', 'default_bridge', 'compare', 'compare_running', 'preflight', 'snap', 'configured_caps', 'verify_existing_command', 'check_caps', 'helper_limits', 'execute')

def load_functions(path):
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    top = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    if 'execute' in top:
        top['snap'] = next(n for n in top['execute'].body if isinstance(n, ast.FunctionDef) and n.name == 'snap')
    ns = {'copy': copy, 're': re, 'sys': sys, 'json': json, 'os': os, 'uuid': uuid, 'time': SimpleNamespace(sleep=lambda _: None), 'datetime': datetime, 'timezone': timezone, 'Path': Path, '__file__': str(path)}
    for name in FUNCTIONS:
        node = top[name]
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(path), 'exec'), ns)
    return ns

def main():
    path = Path(sys.argv[1]) if len(sys.argv) == 2 else Path(__file__).with_name('stage_resume_r7.py')
    g = load_functions(path)
    old, pinned, foreign = '1'*64, '2'*64, '3'*64
    net_id, main_id = '4'*64, '5'*64
    nonce, head, image = 'fixture-nonce', 'fixture-head', 'fixture-image'
    name, net = 'btwn-b4-'+nonce[:14], 'btwn-g02-'+nonce[:14]+'-net'
    state = ['running','started','finished','no','0']
    def bridge(i, created):
        return dict(Id=i, Name='bridge', Created=created, Driver='bridge', Scope='local', Internal=False, Options={'com.docker.network.bridge.default_bridge':'true'}, Containers={})
    ref = dict(containers={str(i):['exited'] for i in range(18)}, networks={old:bridge(old,'older'), **{str(i):{'Name':'other-'+str(i)} for i in range(10)}}, images=[image], volumes=[])
    active = dict(Id=net_id, Name=net, Driver='bridge', Scope='local', Internal=False, EnableIPv6=False, Containers={main_id:{}}, Labels={'btwn.b4.nonce':nonce}, Options={'com.docker.network.bridge.enable_icc':'false'}, Status={'fixture':True})
    def snapshot(i=pinned, created='pinned'):
        n=copy.deepcopy(ref); n['networks'].pop(old); n['networks'][i]=bridge(i,created); n['networks'][net_id]=copy.deepcopy(active); n['containers'][main_id]=state[:]; return n
    last={'Id':pinned,'Created':'pinned'}
    # Upstream historical evidence and environment commands are stubbed; the real
    # affected preflight and comparison functions run on synthetic snapshots.
    vals={'intent.json':dict(nonce=nonce,name=name,net=net,helper=name+'-netsetup'),'network.json':net_id,'before.json':ref,'after-network-guard.json':ref}
    g.update(NET=net_id, EXISTING_MAIN=main_id, MAIN_STATE=state, NONCE=nonce, HEAD=head, IMAGE=image, HASHES={}, PREPARE_HASH='fixture-hash', sha=lambda p:'fixture-hash', verify_payload=lambda p:None, git=lambda p,*a:head if a[0]=='rev-parse' else '', read=lambda p:vals[p.name], historical_transition=lambda a,b:None, subprocess=SimpleNamespace(run=lambda *a,**k:SimpleNamespace(returncode=0,stdout='npipe:////./pipe/dockerDesktopLinuxEngine')), docker=lambda *a,**k:'29.10.1', failed_attempt=lambda *a:{}, r4_checkpoint=lambda *a:(['created'],{}), r5_checkpoint=lambda *a:(active,last))
    count=0
    def check(label, action, failure=False):
        nonlocal count
        try: action()
        except RuntimeError as e:
            if not failure: raise
            assert 'bridge' in str(e) and 'drift' in str(e), str(e)
        else:
            assert not failure, label+' unexpectedly accepted'
        count+=1
        print(label+'=PASS')
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for label,i,c,fail in [('PREFLIGHT_PIN_MATCH',pinned,'pinned',False),('PREFLIGHT_NEW_ID',foreign,'new',True),('PREFLIGHT_CREATED_DRIFT',pinned,'changed',True)]:
            g['inventory']=lambda i=i,c=c:snapshot(i,c)
            check(label,lambda:g['preflight'](root,root,root),fail)
    # Exercise the actual nested snapshot function with mocked inventory/save;
    # check that failed snapshots never append an accepted bridge transition.
    g.update(ref=ref,dedicated=active,states={},transitions=[dict(stage='preflight',**last)],save=lambda *a:None)
    def snap(tag,i,c):
        g['inventory']=lambda:snapshot(i,c)
        g['snap'](tag,[main_id],[main_id],['running'])
    check('SNAP_FIRST_MATCH',lambda:snap('before-resume',pinned,'pinned'))
    check('SNAP_SECOND_MATCH',lambda:snap('before-helper-create',pinned,'pinned'))
    for tag,i,c in [('before-resume',foreign,'new'),('before-helper-create',foreign,'new'),('before-helper-create',pinned,'changed'),('after-helper-create',foreign,'new'),('final',pinned,'changed')]:
        prior=copy.deepcopy(g['transitions'])
        check('SNAP_REJECT_'+tag+'_'+('ID' if i!=pinned else 'CREATED'),lambda:snap(tag,i,c),True)
        assert g['transitions']==prior
    # Run the actual execute body with only synthetic Docker responses and temp files.
    # The mock records every would-be mutation, including helper create/start/copy.
    gate = ast.literal_eval(next(n for n in ast.parse(path.read_text(encoding='utf-8')).body if isinstance(n, ast.FunctionDef) and n.name=='verify_existing_command').body[0].value)
    helper_id='e'*64
    created=['created','0001-01-01T00:00:00Z','0001-01-01T00:00:00Z','no','0']
    main_caps={'CHOWN':0,'DAC_OVERRIDE':1,'FOWNER':3,'FSETID':4,'KILL':5,'SETGID':6,'SETUID':7,'SETPCAP':8,'NET_BIND_SERVICE':10,'SYS_CHROOT':18,'MKNOD':27,'AUDIT_WRITE':29,'SETFCAP':31}
    main_mask=sum(1<<v for v in main_caps.values())
    main_port={'3306/tcp':[{'HostIp':'127.0.0.1','HostPort':'11987'}]}
    g.update(MAIN_CAPS=main_caps, MAIN_MASK=main_mask, MAIN_PORT=main_port, POLICY='fixture-policy', CONTINUATION_MARKER='fixture-marker.json', HELPER_CPUS='0.5', sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest())
    def flow(fault):
        calls=[]; states={main_id:state[:]}; snaps=0
        def inspect(cid):
            main=cid==main_id; st=states[cid]
            cfg={'Labels':{('btwn.b4.nonce' if main else 'btwn.g02.setup'):nonce}}
            if main:cfg.update(Entrypoint=['/bin/bash'],Cmd=['-c',gate,'g02',nonce,'mysqld','--character-set-server=utf8mb4','--collation-server=utf8mb4_0900_bin','--skip-log-bin','--mysqlx=0'],Env=['MYSQL_DATABASE=btwn_b4_synthetic','MYSQL_USER=btwn_b4_test','MYSQL_PASSWORD='+'a'*48,'MYSQL_ROOT_PASSWORD='+'b'*48])
            h=dict(Privileged=False,AutoRemove=False,Binds=None,Mounts=None,Devices=None,RestartPolicy={'Name':'no'},Tmpfs={'/var/lib/mysql':'rw,size='+('1024m' if main else '1m')},SecurityOpt=['no-new-privileges=true'],CapDrop=['ALL'],CapAdd=['CAP_'+v for v in (main_caps if main else ['NET_ADMIN'])],Memory=(1536 if main else 96)*1024**2,NanoCpus=2000000000 if main else 500000000,PidsLimit=256 if main else 24,NetworkMode=net if main else 'container:'+main_id,PortBindings={'3306/tcp':[{'HostIp':'127.0.0.1','HostPort':''}]} if main else {})
            if main and fault=='configured_caps':h['CapAdd'].append('CAP_NET_RAW')
            ports=copy.deepcopy(main_port) if main else {}
            if main and fault=='port':ports['3306/tcp'][0]['HostPort']='12345'
            return dict(Id=cid,Name='/'+name+('' if main else '-netsetup'),Image=image,State=dict(Status=st[0],Running=st[0]=='running',StartedAt=st[1],FinishedAt=st[2]),RestartCount=0,Config=cfg,HostConfig=h,Mounts=[],NetworkSettings={'Networks':{net:{}},'Ports':ports})
        def inv():
            nonlocal snaps
            snaps+=1
            x=snapshot()
            if (fault=='id_first' and snaps==1) or (fault=='id_before_helper' and snaps==2) or (fault=='id_after_helper' and snaps==3):x=snapshot(foreign,'new')
            if fault=='created_before_helper' and snaps==2:x=snapshot(pinned,'changed')
            x['containers'].update(copy.deepcopy(states))
            if fault=='status_after_helper' and helper_id in states:x['networks'][net_id]['Status']={'drift':True}
            return x
        def docker(*args,**kw):
            calls.append(args)
            if args[0]=='inspect':return json.dumps([inspect(args[1])])
            if args[0]=='create':
                assert name+'-netsetup' in args and 'container:'+main_id in args
                states[helper_id]=created[:];return helper_id
            if args[0]=='cp':return ''
            if args[0]=='start':
                assert args[1]==helper_id;states[helper_id]=['running','helper-started','finished','no','0'];return helper_id
            if args[0]=='exec':
                if args[2]=='readlink':return 'net:[12345]'
                if 'test -p' in args[-1]:return '' if fault=='fifo' else 'bash'
                if 'CapEff' in args[-1]:
                    mask=main_mask if args[1]==main_id else 1<<12
                    if fault=='runtime_caps' and args[1]==main_id:mask|=1<<12
                    return f'CapEff: {mask:x}\nCapBnd: {mask:x}'
            raise AssertionError('unexpected mock call '+repr(args))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'offline.tar').write_bytes(b'mock');g.update(docker=docker, inventory=inv)
            with contextlib.redirect_stdout(io.StringIO()):
                try:g['execute'](ref,active,name,net,root,'a'*40,last,123,456);passed=True
                except RuntimeError:passed=False
            assert passed==(fault is None)
            out=next(x for x in root.glob('resume-*') if x.is_dir())
            assert (root/g['CONTINUATION_MARKER']).is_file()
            mutations=[a[0] for a in calls if a[0] in ('create','start','cp')]
            if fault is None:
                assert mutations==['create','cp','start'] and (out/'result.json').is_file()
            elif fault in ('status_after_helper','id_after_helper'):
                assert mutations==['create'] and (out/'failure.json').is_file()
            else:
                assert not mutations and (out/'failure.json').is_file()
            if fault in ('id_first','id_before_helper','created_before_helper','id_after_helper'):
                assert 'bridge' in json.loads((out/'failure.json').read_text())['reason']
    for fault in [None,'configured_caps','port','fifo','runtime_caps','status_after_helper','id_first','id_before_helper','created_before_helper','id_after_helper']:
        flow(fault); count+=1; print('MOCK_EXECUTE_'+str(fault)+'=PASS')
    print(f'FOCUSED_BRIDGE_CHECKS={count}/{count} PASS (extracted actual functions; synthetic mocks only)')
    print('SOURCE_FILE_SHA256='+hashlib.sha256(path.read_bytes()).hexdigest())
    print('FULL_RUNNER_REGRESSION=NOT_EXECUTED; DOCKER=NOT_EXECUTED; REMOTE_API=NOT_EXECUTED')

if __name__=='__main__':
    main()
