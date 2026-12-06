"""Real temporary filesystem tests and deterministic fault injection; no live transport."""
import json, os, pathlib, tempfile, unittest
from dataclasses import replace
from unittest.mock import patch
import fault_evidence as e
import transport as t

OP=t.Op.CONTEXT_SHOW
GOOD=t.Reply(stdout=b'desktop-linux\n')
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.parent=pathlib.Path(self.tmp.name).resolve();self.store=e.EvidenceStore(self.parent)
    def call(self,reply=GOOD,complete=True):
        return e.EvidenceCollector(self.store,{OP:e.SyntheticReply(reply,complete)}).collect(OP)
    def record(self): return json.loads((self.store.root/(OP.value+'.json')).read_bytes())
    def blocked(self,reply,code,complete=True):
        result=self.call(reply,complete);self.assertEqual(result.status,'BLOCKED');self.assertEqual(result.primary_error,code);self.assertIsNone(result.evidence_error);self.assertIsNotNone(result.evidence_sha256);self.assertIsNone(result.value);self.assertEqual(self.record()['primary_error'],code);self.assertEqual(self.record()['status'],'BLOCKED')
    def test_success(self):
        out=self.call();self.assertEqual(out.status,'PARSED_SYNTHETIC_EVIDENCE_VERIFIED');self.assertEqual(out.value,'desktop-linux');self.assertEqual(out.evidence_sha256,e.sha((self.store.root/(OP.value+'.json')).read_bytes()));self.assertEqual(self.record()['status'],'PARSED_SYNTHETIC_PENDING_EVIDENCE_VERIFICATION')
    def test_timeout_flag(self):self.blocked(replace(GOOD,timed_out=True),'TRANSPORT_TIMEOUT')
    def test_timeout_elapsed(self):self.blocked(replace(GOOD,elapsed_ms=t.TIMEOUT_MS+1),'TRANSPORT_TIMEOUT')
    def test_timeout_boundary(self):self.assertEqual(self.call(replace(GOOD,elapsed_ms=t.TIMEOUT_MS)).status,'PARSED_SYNTHETIC_EVIDENCE_VERIFIED')
    def test_nonzero(self):self.blocked(replace(GOOD,exit_code=3),'TRANSPORT_EXIT_NONZERO_OR_MISSING')
    def test_missing_exit(self):self.blocked(replace(GOOD,exit_code=None),'TRANSPORT_EXIT_NONZERO_OR_MISSING')
    def test_stderr(self):self.blocked(replace(GOOD,stderr=b'PRIVATE_FIXTURE_STRING'),'STDERR_REVIEW_REQUIRED');self.assertNotIn('PRIVATE_FIXTURE_STRING',json.dumps(self.record()));self.assertEqual(self.record()['stderr_sha256'],e.sha(b'PRIVATE_FIXTURE_STRING'))
    def test_partial_valid_output(self):self.blocked(GOOD,'PARTIAL_OUTPUT',False)
    def test_partial_timeout_precedence(self):self.blocked(replace(GOOD,timed_out=True),'TRANSPORT_TIMEOUT',False);self.assertFalse(self.record()['complete'])
    def test_partial_hash(self):self.blocked(replace(GOOD,stdout=b'desk'),'PARTIAL_OUTPUT',False);self.assertEqual(self.record()['stdout_sha256'],e.sha(b'desk'))
    def test_byte_limit(self):self.blocked(replace(GOOD,stdout=b'x'*(t.MAX_BYTES+1)),'OUTPUT_BYTE_LIMIT_OR_TYPE');self.assertIsNone(self.record()['stdout_sha256']);self.assertEqual(self.record()['stdout_bytes'],t.MAX_BYTES+1)
    def test_stderr_limit(self):self.blocked(replace(GOOD,stderr=b'x'*(t.MAX_BYTES+1)),'OUTPUT_BYTE_LIMIT_OR_TYPE');self.assertIsNone(self.record()['stderr_sha256'])
    def test_byte_type(self):self.blocked(replace(GOOD,stdout='secret'),'REPLY_BYTE_TYPE');self.assertIsNone(self.record()['stdout_bytes']);self.assertNotIn('secret',json.dumps(self.record()))
    def test_time_type(self):self.blocked(replace(GOOD,elapsed_ms=True),'REPLY_TIMING_TYPE')
    def test_time_negative(self):self.blocked(replace(GOOD,elapsed_ms=-1),'REPLY_TIMING_TYPE')
    def test_time_huge(self):self.blocked(replace(GOOD,elapsed_ms=10**1000),'REPLY_TIMING_TYPE')
    def test_exit_bool(self):self.blocked(replace(GOOD,exit_code=False),'EXIT_CODE_TYPE')
    def test_exit_huge(self):self.blocked(replace(GOOD,exit_code=10**1000),'EXIT_CODE_TYPE')
    def test_complete_type(self):self.blocked(GOOD,'COMPLETENESS_TYPE',1)
    def test_invalid_utf8(self):self.blocked(replace(GOOD,stdout=b'\xff'),'INVALID_UTF8')
    def test_context_mismatch(self):self.blocked(replace(GOOD,stdout=b'wrong'),'CONTEXT_MISMATCH')
    def test_malformed_json(self):
        op=t.Op.CONTEXT_NAME;out=e.EvidenceCollector(self.store,{op:e.SyntheticReply(t.Reply(stdout=b'{'))}).collect(op);self.assertEqual(out.primary_error,'MALFORMED_JSON')
    def test_missing_fixture(self):
        out=e.EvidenceCollector(self.store,{}).collect(OP);self.assertEqual(out.primary_error,'FIXTURE_MISSING');self.assertIsNotNone(out.evidence_sha256)
    def test_fixed_argv_and_scope(self):self.call();r=self.record();self.assertEqual(r['argv'],list(t.plan(OP)));self.assertEqual(r['reviewed_main'],e.MAIN);self.assertEqual(r['scope'],'SYNTHETIC_ONLY');self.assertFalse(r['baseline_approved']);self.assertEqual(r['release'],'V1_NO_GO');self.assertFalse(r['raw_output_retained'])
    def test_no_retry(self):
        c=e.EvidenceCollector(self.store,{OP:e.SyntheticReply(GOOD)});a=c.collect(OP);b=c.collect(OP);self.assertEqual(b.primary_error,'RETRY_FORBIDDEN');self.assertIsNone(b.value);self.assertEqual(a.evidence_sha256,e.sha((self.store.root/(OP.value+'.json')).read_bytes()))
    def test_unique_runs(self):self.assertNotEqual(self.store.root,e.EvidenceStore(self.parent).root)
    def test_unsafe_names(self):
        for name in ('../x','/x','C:foo','a/b','a\\b','x.','x ','..','NUL.txt','COM1.txt','LPT9'):
            with self.subTest(name=name),self.assertRaises(e.EvidenceError):e.exclusive_write(self.store.root,name,b'x')
    def test_relative_root(self):
        with self.assertRaises(e.EvidenceError):e.EvidenceStore(pathlib.Path('.'))
    def test_non_directory(self):
        f=self.parent/'file';f.write_bytes(b'x')
        with self.assertRaises(e.EvidenceError):e.EvidenceStore(f)
    def test_collision(self):
        p=self.store.root/(OP.value+'.json');p.write_bytes(b'original');out=self.call();self.assertEqual(out.status,'BLOCKED');self.assertEqual(out.evidence_error,'EVIDENCE_IO_FileExistsError');self.assertEqual(p.read_bytes(),b'original');self.assertIsNone(out.value)
    def test_directory_collision(self):
        (self.store.root/(OP.value+'.json')).mkdir();out=self.call();self.assertEqual(out.status,'BLOCKED');self.assertIsNotNone(out.evidence_error)
    def test_symlink_injected_lstat(self):
        # Deterministic on Windows without elevated symlink privilege.
        real=pathlib.Path.lstat;root=self.store.root
        from types import SimpleNamespace
        def fake(p,*a,**kw):
            s=real(p,*a,**kw)
            return SimpleNamespace(st_mode=0o120777,st_file_attributes=0) if p==root else s
        with patch.object(pathlib.Path,'lstat',fake):out=self.call()
        self.assertEqual(out.evidence_error,'REPARSE_OR_SYMLINK');self.assertIsNone(out.value)
    def test_reparse_injected_lstat(self):
        real=pathlib.Path.lstat;root=self.store.root
        from types import SimpleNamespace
        def fake(p,*a,**kw):
            s=real(p,*a,**kw)
            return SimpleNamespace(st_mode=s.st_mode,st_file_attributes=1024) if p==root else s
        with patch.object(pathlib.Path,'lstat',fake):out=self.call()
        self.assertEqual(out.evidence_error,'REPARSE_OR_SYMLINK')
    def test_permission_failure(self):
        with patch.object(os,'open',side_effect=PermissionError('SECRET_PATH')):out=self.call()
        self.assertEqual(out.evidence_error,'EVIDENCE_IO_PermissionError');self.assertIsNone(out.value);self.assertNotIn('SECRET_PATH',repr(out))
    def test_two_errors(self):
        with patch.object(os,'open',side_effect=PermissionError()):out=self.call(replace(GOOD,timed_out=True))
        self.assertEqual((out.primary_error,out.evidence_error),('TRANSPORT_TIMEOUT','EVIDENCE_IO_PermissionError'));self.assertIsNone(out.evidence_sha256)
    def test_write_zero(self):
        with patch.object(os,'write',return_value=0):out=self.call()
        self.assertEqual(out.evidence_error,'SHORT_WRITE');self.assertIsNone(out.value);self.assertTrue((self.store.root/(OP.value+'.json')).exists())
    def test_partial_write_then_disk_full(self):
        real=os.write;calls=[]
        def fail(fd,view):
            if calls:raise OSError(28,'disk full')
            calls.append(1);return real(fd,view[:5])
        with patch.object(os,'write',fail):out=self.call()
        self.assertEqual(out.status,'BLOCKED');self.assertEqual(out.evidence_error,'EVIDENCE_IO_OSError');self.assertEqual((self.store.root/(OP.value+'.json')).stat().st_size,5)
    def test_short_writes_completed(self):
        real=os.write
        with patch.object(os,'write',lambda fd,v:real(fd,v[:17])):out=self.call()
        self.assertEqual(out.status,'PARSED_SYNTHETIC_EVIDENCE_VERIFIED')
    def test_fsync_failure(self):
        with patch.object(os,'fsync',side_effect=OSError()):out=self.call()
        self.assertEqual(out.evidence_error,'EVIDENCE_IO_OSError');self.assertIsNone(out.value)
    def test_readback_mismatch(self):
        real=os.fsync;root=self.store.root
        def mutate(fd):
            real(fd)
            with (root/(OP.value+'.json')).open('r+b') as f:f.write(b'!')
        with patch.object(os,'fsync',mutate):out=self.call()
        self.assertEqual(out.evidence_error,'READBACK_MISMATCH');self.assertIsNone(out.value)
    def test_readback_open_failure(self):
        real=os.open;count=[]
        def fail(*a,**kw):
            if count:raise PermissionError()
            count.append(1);return real(*a,**kw)
        with patch.object(os,'open',fail):out=self.call()
        self.assertEqual(out.evidence_error,'EVIDENCE_IO_PermissionError');self.assertIsNone(out.value)
    def test_nonregular_injected(self):
        from types import SimpleNamespace
        with patch.object(os,'fstat',return_value=SimpleNamespace(st_mode=0o010000,st_nlink=1)):out=self.call()
        self.assertEqual(out.evidence_error,'NONREGULAR_WRITE')
    def test_evidence_bound(self):
        with self.assertRaises(e.EvidenceError):e.exclusive_write(self.store.root,'large.json',b'x'*(e.MAX_EVIDENCE+1))
    def test_bad_fixture_type(self):
        with self.assertRaises(e.EvidenceError):e.EvidenceCollector(self.store,{OP:GOOD})
    def test_unknown_operation(self):
        c=e.EvidenceCollector(self.store,{})
        with self.assertRaises(e.EvidenceError):c.collect('docker')
    def test_projection_failure_and_evidence_failure(self):
        with patch.object(os,'fsync',side_effect=OSError()):out=self.call(replace(GOOD,stdout=b'\xff'))
        self.assertEqual((out.primary_error,out.evidence_error),('INVALID_UTF8','EVIDENCE_IO_OSError'))
if __name__=='__main__':unittest.main()
