"""Execute only the reviewed readiness loop AST with synthetic inputs."""
import ast, hashlib, pathlib, sys, unittest
from unittest.mock import Mock
src=pathlib.Path(__file__).with_name('CJ_Persistent_MySQL_Create_R2E.py').read_bytes()
assert hashlib.sha256(src).hexdigest()=='9f55acda8dec5051de7fad9a10a334a9f1d05d906f37361608cb413954073f3c'
N={'__name__':'offline','__file__':__file__}
exec(compile(src,'candidate','exec'),N)
loop,=[x for x in ast.walk(ast.parse(src)) if isinstance(x,ast.While) and "r.proxy_mutation(" in ast.unparse(x)]
code=compile(ast.Module([loop],[]),'readiness-loop','exec')
pending=(0,'CJ_BOOTSTRAP_PENDING')
success=(0,'\t'.join(['8.0.46',N['SCHEMA'],'READ-COMMITTED','READ-COMMITTED','STRICT_TRANS_TABLES','1','1','utf8mb4','utf8mb4_0900_bin','utf8mb4','utf8mb4_0900_bin','0','0']))
class Loop(unittest.TestCase):
    def fixture(self,*responses):
        r=Mock(); r.proxy_mutation.side_effect=responses
        timer=Mock(); timer.monotonic.return_value=1
        return dict(N,r=r,time=timer,clock=Mock(),inspect=lambda:{'State':{'Status':'running'}},cid='fixture',report={},until=180,print=Mock())
    def test_no_retry(self):
        for response in [OSError('lost'),N['Hold']('timeout'),(75,''),(1,'denied'),(0,'invalid')]:
            f=self.fixture(response,success)
            with self.assertRaises((OSError,N['Hold'])): exec(code,f)
            self.assertEqual(f['r'].proxy_mutation.call_count,1)
            f['time'].sleep.assert_not_called()
    def test_only_explicit_wait(self):
        f=self.fixture(pending,success)
        exec(code,f)
        self.assertEqual(f['r'].proxy_mutation.call_count,2)
        f['time'].sleep.assert_called_once_with(5)
        self.assertEqual(f['report']['mysql']['schema'],N['SCHEMA'])
    def test_drift_and_deadline(self):
        f=self.fixture(pending,success); f['r'].freshness.side_effect=N['Hold']('drift')
        with self.assertRaises(N['Hold']): exec(code,f)
        f['time'].sleep.assert_not_called()
        f=self.fixture(success); f['until']=16
        with self.assertRaises(N['Hold']): exec(code,f)
        f['r'].proxy_mutation.assert_not_called()
if __name__=='__main__':
    print(sys.version,hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest(),flush=True)
    unittest.main(verbosity=2)
