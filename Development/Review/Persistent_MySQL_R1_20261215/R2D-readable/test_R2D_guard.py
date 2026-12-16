"""Synthetic/offline R2D delta only; never invokes the live runner or Docker/WSL/GitHub."""
import argparse
import ast
import base64
import io
import copy
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest
import zipfile
from unittest.mock import patch, Mock

HERE=Path(__file__).resolve().parent
SRC=HERE/'CJ_Persistent_MySQL_Create_R2D.py'
P=argparse.ArgumentParser()
P.add_argument('--validator',required=True,type=Path)
P.add_argument('--prior-runner',required=True,type=Path)
ARGS=P.parse_args()
S=SRC.read_bytes(); N={'__name__':'r2d_offline','__file__':str(SRC)}
exec(compile(S,str(SRC),'exec'),N)
V={'__name__':'validator_offline'}
validator=ARGS.validator.read_bytes()
assert hashlib.sha256(validator).hexdigest()==N['VALIDATOR_SHA']
exec(compile(validator,str(ARGS.validator),'exec'),V)
OLD=ARGS.prior_runner.read_bytes()
assert hashlib.sha256(OLD).hexdigest()=='989845d2e8814ce0d7201f749ec6011c1846fc4b06e3db47f4df20116e178823'
Hold=N['Hold']; Runner=N['Runner']
TOKEN='12345678-1234-1234-1234-123456789abc|77|12345|6789'
NEW='f'*64; OTHER='e'*64
PIN='sha256:'+'a'*64
PROTECTED={f'{i:064x}|net{i}' for i in range(1,12)}
RAW={'networks':sorted(PROTECTED|{N['OLD_BRIDGE']+'|bridge'}),'images':[PIN],'volumes':['v']}
EXPECTED=(frozenset({'v'}),frozenset(PROTECTED|{NEW+'|bridge'}),frozenset({PIN}))
PRIOR={f'{i+50:064x}':('exited','old','no','0') for i in range(20)}
OBJ={'Id':NEW,'Name':'bridge','Created':'2026-12-16T00:00:00Z','Driver':'bridge','Scope':'local','Internal':False,'Containers':{},'Options':{'com.docker.network.bridge.default_bridge':'true'},'IPAM':{},'UnknownField':'pinned'}
CONFIG=V['digest']({k:v for k,v in OBJ.items() if k not in ('Id','Created')})
FULL=V['digest'](OBJ)
IMAGE={'Id':PIN,'Os':'linux','Architecture':'amd64','Config':{'Volumes':{'/var/lib/mysql':{}},'Entrypoint':['docker-entrypoint.sh']}}


def envelope(token=TOKEN,payload='data',end=None):
    return 'CJ_LIVE='+token+'\n'+payload+'\nCJ_LIVE='+(end or token)


def info(stamp):
    return N['ENGINE']+'|linux|x86_64|/var/lib/docker|'+stamp


class FakeSnapshot:
    def __init__(self,lists=None,objects=None):
        self.r={'daemon_generation_sha256':'g'*64}; self.events=[]
        self.snapshots=iter(lists or [EXPECTED]*4); self.objects=iter(objects or [OBJ]*2)
    def freshness(self,phase): self.events.append(('fresh',phase))
    def historic(self,prior): self.events.append(('historic',prior))
    def historic_config(self,prior): self.events.append(('config',prior)); return N['HISTORIC_CONFIG']
    def lists(self): self.events.append(('lists',)); return next(self.snapshots)
    def docker(self,*args):
        self.events.append(('docker',args))
        if args[:2]==('image','inspect'): return json.dumps(IMAGE)
        if args[:2]==('network','inspect'): return json.dumps(next(self.objects))
        raise AssertionError(args)


class TestDelta(unittest.TestCase):
    def test_source_and_shell_parse(self):
        compile(S,str(SRC),'exec')
        if os.name=='posix':
            self.assertEqual(subprocess.run(['sh','-n'],input=N['LIVE_SH'],text=True,check=False,timeout=5).returncode,0)
        self.assertEqual(N['BRIDGE_POLICY'],'CJ_LL015_ACTIVE_DAEMON_FREEZE_V1')
        self.assertEqual(N['BRIDGE_CONFIG'],'a6f0d68a3e605d9f6843e4b7254a6b88a4c893e346c48d06394636e73b8546f0')
        self.assertEqual(N['PRIOR_MAIN'],'bba25393c68d2e105fe1032b90cda017c3719878')

    @unittest.skipUnless(os.name=='posix','POSIX isolated shell fixture only')
    def test_shell_owned_socket_and_no_proxy_fallback(self):
        # Execute exact shell body with ONLY fixture path substitution; no real proc/daemon/CLI.
        with tempfile.TemporaryDirectory(prefix='cj-live-fixture-') as td:
            p=Path(td); proc=p/'proc'; pid=proc/'77'; root=pid/'root'; run=root/'run'
            for d in [run,pid/'net',pid/'fd',proc/'sys/kernel/random',p/'bin']: d.mkdir(parents=True)
            (proc/'sys/kernel/random/boot_id').write_text(TOKEN.split('|')[0]+'\n')
            (pid/'comm').write_text('dockerd\n')
            (pid/'stat').write_text('77 (dockerd) S '+' '.join(['0']*18+['12345'])+'\n')
            (pid/'fd/4').symlink_to('socket:[6789]')
            row='00000000: 00000002 00000000 00010000 0001 01 6789 /run/docker.sock\n'
            (pid/'net/unix').write_text(row)
            stub=p/'bin/pidof'; stub.write_text('#!/bin/sh\nprintf "77\\n"\n'); stub.chmod(0o755)
            # Native ELF echo is a harmless test double; it only prints the exact selected CLI argv.
            echo=Path('/bin/echo'); self.assertEqual(echo.read_bytes()[:4],b'\x7fELF')
            shell=N['LIVE_SH'].replace('/proc/',str(proc)+'/').replace('/mnt/wsl/docker-desktop/cli-tools/usr/bin/docker /usr/bin/docker /usr/local/bin/docker',str(echo))
            env=dict(os.environ,PATH=str(p/'bin')+os.pathsep+os.environ['PATH'])
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as sock:
                sock.bind(str(run/'docker.sock'))
                def run_fixture(): return subprocess.run(['sh','-c',"set -- info --format 'safe';\n"+shell],text=True,capture_output=True,env=env,timeout=5)
                result=run_fixture(); self.assertEqual(result.returncode,0,result.stderr)
                token,out=N['live_payload'](result.stdout.strip()); self.assertEqual(token,TOKEN)
                self.assertEqual(out,'--host unix://'+str(run/'docker.sock')+' info --format safe')
                # Similar pathname without daemon-owned listener is not accepted; no CLI output.
                (pid/'fd/4').unlink(); (pid/'fd/4').symlink_to('socket:[9999]')
                result=run_fixture(); self.assertEqual(result.returncode,82); self.assertEqual(result.stdout,'')
                (pid/'fd/4').unlink(); (pid/'fd/4').symlink_to('socket:[6789]')
                (pid/'net/unix').write_text(row+row.replace('6789','9999'))
                result=run_fixture(); self.assertEqual(result.returncode,82); self.assertEqual(result.stdout,'')
                (pid/'net/unix').write_text(row); (pid/'stat').write_text('77 (dockerd) T '+' '.join(['0']*18+['12345'])+'\n')
                result=run_fixture(); self.assertEqual(result.returncode,81); self.assertEqual(result.stdout,'')

    def test_daemon_generation_envelope(self):
        self.assertEqual(N['live_payload'](envelope()),(TOKEN,'data'))
        for bad in ['data',envelope(end=TOKEN+'0'),envelope(token='bad'),envelope(payload='CJ_LIVE='+TOKEN)]:
            with self.subTest(bad=bad), self.assertRaises(Hold): N['live_payload'](bad)
        with self.assertRaises(Hold): N['live_payload'](envelope(TOKEN+'0'),TOKEN)

    def test_stopped_distro_and_readonly_route(self):
        r=Runner({'commands':[]}); r.call=Mock(return_value=(0,'Ubuntu'))
        with self.assertRaises(Hold): r.live_read('info','--format',N['LIVE_INFO'])
        self.assertEqual(r.call.call_count,1)
        r.call.reset_mock()
        with self.assertRaises(Hold): r.live_read('network','create','x')
        r.call.assert_not_called()
        r.call=Mock(side_effect=[(0,'docker-desktop'),(0,envelope()),(0,'docker-desktop'),(0,envelope(TOKEN+'0'))])
        self.assertEqual(r.live_read('network','ls'),'data'); self.assertEqual(r.generation,TOKEN)
        with self.assertRaises(Hold): r.live_read('network','ls')
        self.assertEqual(r.generation,TOKEN)
        self.assertTrue(all(c.args[0]=='wsl.exe' for c in r.call.call_args_list))

    def test_freshness_sandwich_and_cache_rejection(self):
        r=Runner({'daemon_generation_sha256':'g'}); base=N['info_ns'](info('2026-12-16T19:00:00Z'))
        r.direct_info=Mock(side_effect=[base+1,base+3]); r.call=Mock(return_value=(0,info('2026-12-16T19:00:00.000000002Z')))
        r.freshness('fresh'); self.assertEqual(len(r.r['freshness']),1)
        for bad in ['2026-12-16T18:59:59Z','2026-12-16T19:00:00.000000001Z','2026-12-16T19:00:00.000000004Z']:
            r.direct_info=Mock(side_effect=[base+1,base+3]); r.call=Mock(return_value=(0,info(bad)))
            with self.subTest(bad=bad),self.assertRaises(Hold): r.freshness('cached')
        self.assertEqual(len(r.r['freshness']),1)
        r.direct_info=Mock(side_effect=[base+1,Hold('daemon slept')]); r.call=Mock(return_value=(0,info('2026-12-16T19:00:00.000000002Z')))
        with self.assertRaises(Hold): r.freshness('transition')

    def test_system_time_actual_ns_and_stale(self):
        t=N['info_ns'](info('2026-12-16T19:00:00.123456789Z'))
        self.assertEqual(t%10**9,123456789)
        self.assertEqual(N['info_ns'](info('2026-12-16T20:00:00.123456789+01:00')),t)
        for bad in [info('not-a-time'),info('2026-12-16T19:00:00'),info('2026-12-16T19:00:00Z').replace(N['ENGINE'],'wrong')]:
            with self.assertRaises(Hold): N['info_ns'](bad)
        r=Runner({}); r.live_read=Mock(return_value=info('2026-12-16T19:00:00.123456789Z'))
        with patch.object(N['time'],'time_ns',side_effect=[t-1,t+1,t-1,t+1]):
            self.assertEqual(r.direct_info(),t)
            with self.assertRaises(Hold): r.direct_info()
        r.last_stamp=None
        with patch.object(N['time'],'time_ns',side_effect=[t+3*10**9,t+4*10**9]):
            with self.assertRaises(Hold): r.direct_info()

    def test_two_whole_samples_freeze_once(self):
        r=FakeSnapshot()
        with patch.dict(N,{'BRIDGE_CONFIG':CONFIG}):
            expected,ident,full=N['frozen_inventory'](r,V,RAW,PRIOR,PIN)
            self.assertEqual((expected,ident,full),(EXPECTED,NEW,FULL))
            self.assertEqual(r.r['frozen']['bridge_id'],NEW)
            self.assertEqual(r.r['frozen']['historical_config_sha256'],N['HISTORIC_CONFIG'])
            self.assertEqual(sum(x[0]=='historic' for x in r.events),2)
            self.assertEqual(sum(x[0]=='config' for x in r.events),2)
            self.assertEqual([x[1] for x in r.events if x[0]=='fresh'],['sample-1-before','sample-1-after','sample-2-before','sample-2-after'])
            with self.assertRaises(Hold): N['frozen_inventory'](r,V,RAW,PRIOR,PIN)

    def test_no_relearn_after_first_sample(self):
        next_snapshot=(EXPECTED[0],frozenset(PROTECTED|{OTHER+'|bridge'}),EXPECTED[2])
        r=FakeSnapshot([EXPECTED,EXPECTED,next_snapshot,next_snapshot])
        with patch.dict(N,{'BRIDGE_CONFIG':CONFIG}),self.assertRaises(Hold): N['frozen_inventory'](r,V,RAW,PRIOR,PIN)
        self.assertNotIn('frozen',r.r)
        self.assertIn('resource_delta',r.r)
        r=FakeSnapshot(); r.freshness=Mock(side_effect=[None,None,Hold('sleep')])
        with patch.dict(N,{'BRIDGE_CONFIG':CONFIG}),self.assertRaises(Hold): N['frozen_inventory'](r,V,RAW,PRIOR,PIN)
        self.assertNotIn('frozen',r.r)

    def test_only_default_pair_can_differ(self):
        for new in [NEW,OTHER,N['OLD_BRIDGE']]:
            actual=(EXPECTED[0],frozenset(PROTECTED|{new+'|bridge'}),EXPECTED[2])
            expected,ident=N['expected_resources'](RAW,actual)
            self.assertEqual(ident,new); N['check_resources']({},expected,actual)
        for rows in [PROTECTED,PROTECTED|{NEW+'|bridge',OTHER+'|bridge'},PROTECTED|{'1'*64+'|bridge', '1'*64+'|renamed'}]:
            with self.assertRaises(Hold): N['expected_resources'](RAW,(EXPECTED[0],rows,EXPECTED[2]))
        cases=[(EXPECTED[0]|{'unexpected'},EXPECTED[1],EXPECTED[2]),(EXPECTED[0],EXPECTED[1]|{OTHER+'|extra'},EXPECTED[2]),(EXPECTED[0],EXPECTED[1],set()),(EXPECTED[0],(EXPECTED[1]-{f'{1:064x}|net1'})|{f'{1:064x}|renamed'},EXPECTED[2])]
        for actual in cases:
            r=FakeSnapshot([actual]*4)
            with patch.dict(N,{'BRIDGE_CONFIG':CONFIG}),self.assertRaises(Hold): N['frozen_inventory'](r,V,RAW,PRIOR,PIN)
            self.assertNotIn('frozen',r.r)
            self.assertNotIn('unexpected',json.dumps(r.r.get('resource_delta',{})))

    def test_full_config_and_attributes_frozen(self):
        for key,value in [('Created','new'),('UnknownField','drift'),('Internal',True),('Containers',{'x':{}}),('Driver','overlay')]:
            changed=copy.deepcopy(OBJ); changed[key]=value
            r=FakeSnapshot(objects=[OBJ,changed])
            with patch.dict(N,{'BRIDGE_CONFIG':CONFIG}),self.assertRaises(Hold): N['frozen_inventory'](r,V,RAW,PRIOR,PIN)
            self.assertNotIn('frozen',r.r)
        r=FakeSnapshot([EXPECTED,(EXPECTED[0],EXPECTED[1]|{OTHER+'|extra'},EXPECTED[2])])
        with patch.dict(N,{'BRIDGE_CONFIG':CONFIG}),self.assertRaises(Hold): N['guard'](r,V,EXPECTED,NEW,'post',FULL)

    def test_mutation_requires_frozen_grant_freshness_and_time(self):
        r=Runner({}); r.call=Mock(return_value=(0,'id')); r.freshness=Mock()
        with self.assertRaises(Hold): r.proxy_mutation('network','create','x')
        r.call.assert_not_called()
        r.r.update(grant_consumed=True,frozen={'bridge_id':NEW}); r.dispatch_clock=Mock()
        r.freshness.side_effect=Hold('sleep')
        with self.assertRaises(Hold): r.proxy_mutation('network','create','x')
        r.call.assert_not_called(); r.freshness.side_effect=None
        r.dispatch_clock.side_effect=Hold('expired')
        with self.assertRaises(Hold): r.proxy_mutation('network','create','x')
        r.call.assert_not_called(); r.dispatch_clock.side_effect=None
        self.assertEqual(r.proxy_mutation('start','id'),(0,'id')); r.dispatch_clock.assert_called_with(240)
        r.call.assert_called_once_with('docker.exe','--context','desktop-linux','start','id')
        with self.assertRaises(Hold): r.proxy_mutation('system','prune')

    def test_actual_doc_graph_and_retired_authority(self):
        self.assertEqual(N['DOC_HEAD'],'ba37d78d0a9ad533b5744d4fa0deefa50a3d2778')
        self.assertEqual(N['DOC_TREE'],'1fddfd623be5b22292eca61641184569ac08b36e')
        self.assertEqual(N['DOC_BLOBS'],{'TODOLIST.md':'aad92a3c4defc4433bb527060e51bd4d46fa056d','docs/BASELINE_REGISTRY.json':'4b9236229344c9172848660233111dc9c8035a98','docs/LESSONS_LEARNED.md':'83bc312fe30b1ea85543fb487fef755617254a9b','docs/BTWN_V1_0_Daily_Handover_2026-12-14_EOD.md':'645a7e4a8c49f349988c2d5535e093949108fa4e','RELEASE_EFFORT_ESTIMATE.md':'6a05a2c8a948237a34d4ab2b145fa8ef8b1bf671'})
        main='d'*40
        pr={'number':124,'merged':True,'merge_commit_sha':main,'head':{'sha':N['DOC_HEAD']},'base':{'ref':'main'}}
        commit={'sha':main,'tree':{'sha':N['DOC_TREE']},'parents':[{'sha':N['BASE_MAIN']},{'sha':N['DOC_HEAD']}]}
        def api(path): return {'pulls/124':pr,'git/commits/'+main:commit}[path]
        def git(cmd,target):
            if target==main+'^{tree}': return N['DOC_TREE']
            if cmd=='show': return '**Version:** 4.34\n'
            return N['DOC_BLOBS'][target.split(':',1)[1]]
        N['verify_transition'](api,git,main)
        pr['merged']=False
        with self.assertRaises(Hold): N['verify_transition'](api,git,main)
        pr['merged']=True; commit['parents'].reverse()
        with self.assertRaises(Hold): N['verify_transition'](api,git,main)
        commit['parents'].reverse()
        with self.assertRaises(Hold): N['verify_transition'](api,lambda cmd,target:'wrong' if target.endswith('TODOLIST.md') else git(cmd,target),main)
        pins=N['pins']('a'*40,'b'*64,'c'*64,PIN,main)
        self.assertIn('BRIDGE_POLICY='+N['BRIDGE_POLICY'],pins); self.assertNotIn('BRIDGE=',pins)
        for oldid in (7782234638,7782495986,7782566953):
            with self.assertRaises(Hold): N['comment'](Mock(),oldid)
        review_id=N['REVIEW_FLOOR']+1; grant_id=review_id+1
        def comment(i,when,body): return {'id':i,'created_at':when,'updated_at':when,'issue_url':'https://api.github.com/repos/'+N['REPO']+'/issues/111','user':{'id':N['OWNER_ID'],'login':'ccczzzh'},'author_association':'OWNER','body':body}
        review=comment(review_id,'2026-12-16T19:00:00Z','PASS_SCOPED CJ_PERSISTENT_MYSQL_R2D '+pins)
        rows={'issues/comments/'+str(review_id):review}
        _,_,prefix=N['review_prefix'](rows.__getitem__,review_id,pins)
        issued=N['timestamp']('2026-12-16T19:00:01Z'); expiry=int(issued)+600
        grant=comment(grant_id,'2026-12-16T19:00:01Z',prefix+str(expiry)); rows['issues/comments/'+str(grant_id)]=grant
        N['authorize'](rows.__getitem__,review_id,grant_id,pins,issued+1)
        for body in [grant['body']+'\n',grant['body'].replace('R2D','R2C',1),grant['body'].replace(N['BRIDGE_POLICY'],'other')]:
            previous=grant['body']; grant['body']=body
            with self.assertRaises(Hold): N['authorize'](rows.__getitem__,review_id,grant_id,pins,issued+1)
            grant['body']=previous
        with self.assertRaises(Hold): N['authorize'](rows.__getitem__,review_id,grant_id,pins,expiry)

    def test_protected_historic_and_image_mismatch_blocks_freeze(self):
        r=FakeSnapshot(); r.historic=Mock(side_effect=Hold('historical state changed'))
        with patch.dict(N,{'BRIDGE_CONFIG':CONFIG}),self.assertRaises(Hold): N['frozen_inventory'](r,V,RAW,PRIOR,PIN)
        self.assertNotIn('frozen',r.r)
        r=FakeSnapshot(); r.historic_config=Mock(return_value='0'*64)
        with patch.dict(N,{'BRIDGE_CONFIG':CONFIG}),self.assertRaises(Hold): N['frozen_inventory'](r,V,RAW,PRIOR,PIN)
        self.assertNotIn('frozen',r.r)
        r=FakeSnapshot(); r.docker=Mock(return_value=json.dumps(dict(IMAGE,Architecture='arm64')))
        with patch.dict(N,{'BRIDGE_CONFIG':CONFIG}),self.assertRaises(Hold): N['frozen_inventory'](r,V,RAW,PRIOR,PIN)
        self.assertNotIn('frozen',r.r)

    def test_candidate_archive_and_parent_binding(self):
        self.assertEqual(N['CANDIDATE_PARENT'],'2af7e336fb4888c3090dc177da696d7d8f404bd6')
        self.assertEqual(N['RUNNER_NAME'],SRC.name)
        commit='d'*40
        graph={'sha':commit,'parents':[{'sha':N['CANDIDATE_PARENT']}]}
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z: z.writestr(SRC.name,S)
        raw=buf.getvalue(); digest=hashlib.sha256(raw).hexdigest()
        row={'type':'file','encoding':'base64','size':len(raw),'content':base64.b64encode(raw).decode()}
        def api(path): return {'git/commits/'+commit:graph,'contents/'+N['ARCHIVE_PATH']+'?ref='+commit:row}[path]
        N['verify_candidate'](api,commit,digest,hashlib.sha256(S).hexdigest())
        graph['parents']=[{'sha':'a'*40}]
        with self.assertRaises(Hold): N['verify_candidate'](api,commit,digest,hashlib.sha256(S).hexdigest())
        graph['parents']=[{'sha':N['CANDIDATE_PARENT']}]
        with self.assertRaises(Hold): N['verify_candidate'](api,commit,'b'*64,hashlib.sha256(S).hexdigest())
        with self.assertRaises(Hold): N['verify_candidate'](api,commit,digest,'c'*64)

    def test_preserved_r2c_sql_acl_and_order(self):
        a=ast.parse(OLD); b=ast.parse(S)
        def nodes(tree): return {x.name:ast.dump(x,include_attributes=False) for x in tree.body if isinstance(x,ast.FunctionDef)}
        old,new=nodes(a),nodes(b)
        for name in ('check_prior','check_inventory','check_mounts','check_sql','consume_once','authorize','verify_candidate','check_resources','validator'):
            self.assertEqual(old[name],new[name],name)
        def constants(tree): return {x.targets[0].id:ast.dump(x.value,include_attributes=False) for x in tree.body if isinstance(x,ast.Assign) and isinstance(x.targets[0],ast.Name)}
        for k in ('SQL','ACL','CLIENT','ENTRY_PATCH','ENTRYPOINT','ENV_PROBE','MYSQL_ARGS','PRIOR_HASH','HISTORIC_CONFIG','ENGINE','EPOCH','SECRET_TARGET'):
            self.assertEqual(constants(a)[k],constants(b)[k],k)
        text=S.decode(); previous=OLD.decode()
        for line in previous.splitlines():
            if "r.docker('create','--pull=never'" in line or "r.docker('network','create'" in line or "r.docker('volume','create'" in line or "r.docker('start',cid" in line:
                self.assertIn(line,text)
        order=["args.grant_id=prompt_grant",'expiry,review_ref,grant_hash=authorize','expected,bridge,frozen=frozen_inventory','recheck(\'before-consumption\')',"r.freshness('immediately-before-consumption')",'consume_once(ROOT/',"report['grant_consumed']=True", "recheck('before-create')", "r.docker('network','create'", "recheck('after-network'", "r.docker('volume','create'", "recheck('after-volume'", "r.docker('create','--pull=never'", "recheck('before-start'", "r.docker('start',cid", "recheck('after-start'", "recheck('final'"]
        offsets=[text.index(x,text.index('def run(args):')) for x in order]
        self.assertEqual(offsets,sorted(offsets))
        self.assertIn("code,out=r.proxy_mutation('exec'",text)
        self.assertNotIn("r.call('docker.exe','--context','desktop-linux','exec'",text)


if __name__=='__main__':
    unittest.main(argv=[__file__],verbosity=2)
