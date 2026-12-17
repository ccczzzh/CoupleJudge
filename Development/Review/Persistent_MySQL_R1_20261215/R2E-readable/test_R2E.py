"""R2E offline delta. No external services, live grants or database clients."""
import ast, hashlib, pathlib, shutil, subprocess, sys, tempfile, unittest
from unittest.mock import Mock, patch
here=pathlib.Path(__file__).resolve().parent
source=here/'CJ_Persistent_MySQL_Create_R2E.py'
old,validator=map(pathlib.Path,sys.argv[1:])
raw=source.read_bytes()
N={'__name__':'offline','__file__':str(source)}
exec(compile(raw,str(source),'exec'),N)
Runner,Hold=N['Runner'],N['Hold']
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def functions(b):
    return {n.name:ast.dump(n) for n in ast.walk(ast.parse(b)) if isinstance(n,ast.FunctionDef)}
class Delta(unittest.TestCase):
    def test_reuse(self):
        self.assertEqual(digest(old),'5187a47dca51dcc24957e6bc565d6e4152dbcc86cdea2db19747948357c59f1e')
        self.assertEqual(digest(validator),N['VALIDATOR_SHA'])
        before,after=functions(old.read_bytes()),functions(raw)
        for k in ('check_sql','check_mounts','acl','guard','historic','historic_config','frozen_inventory','verify_transition','check_prior','check_image'):
            self.assertEqual(before[k],after[k],k)
        self.assertNotIn(b'tolerate=',raw)
        self.assertEqual(N['CANDIDATE_PARENT'],'22dbee1e5c4824a2630f39b7d7e9377d79d0a875')
    def test_hard_hold(self):
        r=Runner({'commands':[],'grant_consumed':True,'frozen':{}})
        r.dispatch_clock=Mock()
        with patch.object(subprocess,'run') as proc,patch.object(shutil,'which') as lookup,patch('builtins.input') as inp:
            for fn,args in [(N['run'],(None,)),(N['prompt_grant'],(None,None,None)),(N['consume_once'],(None,None)),(r.live_read,('ps',)),(r.freshness,('pre',)),(r.call,('docker.exe','info')),(r.call,('wsl.exe','-d'))]:
                with self.assertRaisesRegex(Hold,'OFFLINE ONLY'): fn(*args)
            for args in [('network','create'),('volume','create'),('create',),('start',),('exec',)]:
                with self.assertRaisesRegex(Hold,'OFFLINE ONLY'): r.proxy_mutation(*args)
            proc.assert_not_called(); lookup.assert_not_called(); inp.assert_not_called()
    def test_scope(self):
        pins=N['pins']('fixture','fixture','fixture','fixture','fixture')
        self.assertIn('ACTIVITY=ALREADY_ACTIVE_ONLY_NO_WAKE_UNTIL_GRANT_EXPIRY',pins)
        self.assertIn(N['ENGINE'],pins); self.assertIn(N['EPOCH'],pins)
        self.assertIn("re.escape(prefix)",raw.decode())
    def test_window(self):
        window=N['activity_window']
        for params in [(200,100,99,10),(200,100,200,10),(1901,100,101,10)]:
            with self.assertRaises(Hold): window(*params)
        clock=window(200,100,110,10)
        with patch.object(N['time'],'time') as wall,patch.object(N['time'],'monotonic') as mono:
            wall.return_value=120; mono.return_value=20
            clock(79)
            for w,m,reserve in [(200,20,0),(120,100,0),(99,20,0),(120,20,80),(120,20,-1)]:
                wall.return_value=w; mono.return_value=m
                with self.assertRaises(Hold): clock(reserve)
    def test_client_signal(self):
        # Parse the whole script. Run only the inert PID classifier on temporary files.
        client=N['CLIENT']
        subprocess.run(['sh','-n'],input=client,text=True,check=True,timeout=3)
        classifier=client.split('umask 077')[0]
        self.assertNotIn('/run/secrets',classifier)
        with tempfile.TemporaryDirectory() as tmp:
            d=pathlib.Path(tmp)
            script=classifier.replace('/proc/1/',tmp+'/')+'\necho SERVER\n'
            for name,argv,want in [('bash',b'bash\0/tmp/cj-mysql-entry.abc12345/docker-entrypoint.sh\0mysqld\0','CJ_BOOTSTRAP_PENDING'),('bash',b'bash\0wrong\0mysqld\0',None),('other',b'',None),('mysqld',b'','SERVER'),('',b'',None)]:
                (d/'comm').write_text(name); (d/'cmdline').write_bytes(argv)
                p=subprocess.run(['sh','-c',script],capture_output=True,text=True,timeout=3)
                if want: self.assertEqual((p.returncode,p.stdout.strip()),(0,want))
                else: self.assertNotEqual(p.returncode,0)
    def test_readiness(self):
        read=N['readiness']; token='CJ_BOOTSTRAP_PENDING'
        self.assertIsNone(read(0,token))
        for code,out in [(75,token),(1,token),(125,''),(False,token),(0,''),(0,token+'\nextra'),(0,'access denied')]:
            with self.assertRaises(Hold): read(code,out)
        sql='\t'.join(['8.0.46',N['SCHEMA'],'READ-COMMITTED','READ-COMMITTED','STRICT_TRANS_TABLES','1','1','utf8mb4','utf8mb4_0900_bin','utf8mb4','utf8mb4_0900_bin','0','0'])
        self.assertEqual(read(0,sql)['schema'],N['SCHEMA'])
    def test_intercepted_transport(self):
        # Stub proof only in isolated test namespace. No subprocess is launched.
        for err in [subprocess.TimeoutExpired('stub',1),OSError('lost'),1,75,125,0]:
            r=Runner({'commands':[],'grant_consumed':True,'frozen':{}})
            r.dispatch_clock=Mock(); r.freshness=Mock()
            with patch.dict(N,require_bound_transport=Mock()),patch.object(shutil,'which',return_value='stub'),patch.object(subprocess,'run') as proc:
                if isinstance(err,Exception): proc.side_effect=err
                else: proc.return_value=subprocess.CompletedProcess([],err,b'CJ_BOOTSTRAP_PENDING',b'failure')
                with self.assertRaises((Hold,OSError)): r.proxy_mutation('exec','fixture',timeout=15)
                self.assertEqual(proc.call_count,1)
                self.assertEqual(r.r['dispatch_outcome'],'UNKNOWN_NO_RETRY')
    def test_block_before_send(self):
        r=Runner({'commands':[],'grant_consumed':True,'frozen':{}})
        r.freshness=Mock(); r.dispatch_clock=Mock(side_effect=[None,Hold('expired')])
        with patch.dict(N,require_bound_transport=Mock()),patch.object(subprocess,'run') as proc:
            with self.assertRaisesRegex(Hold,'expired'): r.proxy_mutation('start','fixture')
            proc.assert_not_called()
        with self.assertRaisesRegex(Hold,'OFFLINE ONLY'): r.proxy_mutation('start','fixture')
if __name__=='__main__':
    print('Python',sys.version,'runner',digest(source),'test',digest(pathlib.Path(__file__)),flush=True)
    unittest.main(argv=[sys.argv[0]],verbosity=2)
