"""Offline test-only ledger initialization and actual local atomic reservation tests."""
from multiprocessing import get_context
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

from authorization import Hold, canonical, digest, json_object
from test_aws_signature_verifier import signed_fixture
from aws_signature_verifier import verify_candidate
import aws_once_ledger as ledger

CONTEXT="b"*64


def ledger_fixture(root):
    """TEST ONLY: external coordinator designation; no production initializer."""
    root = Path(root)
    root.mkdir(mode=0o700)
    s=root.stat()
    raw=canonical({"schema":ledger.LEDGER_DOMAIN,"ledger_id":"8"*64,
       "absolute_root":str(root),"device":s.st_dev,"inode":s.st_ino,"coordinator_uid":os.geteuid()})
    fd=os.open(root/ledger.ANCHOR_FILE,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:
        f.write(raw); f.flush(); os.fsync(f.fileno())
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)
    return raw


def reserve(raw, verification, context=CONTEXT):
    return ledger.reserve_candidate(ledger_anchor_raw=raw,verification=verification,
                                    review_context_sha256=context)


def contender(raw, verification, pipe):
    try:
        reserve(raw,verification)
        pipe.send("reserved")
    except Hold:
        pipe.send("hold")
    finally:
        pipe.close()


class AwsOnceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)/"ledger"
        self.anchor=ledger_fixture(self.root)
        self.inputs=signed_fixture(ledger_sha256=digest(self.anchor))
        self.key=verify_candidate(**self.inputs).candidate.once_key
        self.marker=self.root/("once-"+self.key)

    def test_durable_record_is_offline_never_grant(self):
        r=reserve(self.anchor,self.inputs)
        self.assertEqual(r.runtime_authorization,"HOLD")
        self.assertFalse(r.consumed)
        self.assertEqual(r.kind,ledger.RECORD_DOMAIN)
        data=(self.marker/ledger.RECORD_FILE).read_bytes()
        self.assertEqual(digest(data),r.record_sha256)
        obj=json_object(data)
        self.assertEqual(obj["once_key"],self.key)
        self.assertEqual(obj["review_context_sha256"],CONTEXT)
        self.assertFalse(obj["grant_consumed"])
        with self.assertRaises(Hold): ledger.activate_live(r)
        with self.assertRaises(Hold): reserve(self.anchor,self.inputs)
        self.assertEqual((self.marker/ledger.RECORD_FILE).read_bytes(),data)

    def test_changed_request_or_policy_cannot_reuse_exercise(self):
        reserve(self.anchor,self.inputs)
        old=(self.marker/ledger.RECORD_FILE).read_bytes()
        changed=signed_fixture(ledger_sha256=digest(self.anchor),
                               request_overrides={"nonce_sha256":"9"*64})
        self.assertEqual(verify_candidate(**changed).candidate.once_key,self.key)
        with self.assertRaises(Hold): reserve(self.anchor,changed)
        self.assertEqual((self.marker/ledger.RECORD_FILE).read_bytes(),old)

    def test_concurrent_coordinator_processes_only_one_reserves(self):
        ctx=get_context("fork")
        pipes=[ctx.Pipe(duplex=False) for _ in range(4)]
        procs=[ctx.Process(target=contender,args=(self.anchor,self.inputs,w)) for r,w in pipes]
        try:
            for p in procs:p.start()
            for r,w in pipes:w.close()
            self.assertTrue(all(r.poll(5) for r,w in pipes))
            self.assertEqual(sorted(r.recv() for r,w in pipes),["hold","hold","hold","reserved"])
            for p in procs:
                p.join(5); self.assertEqual(p.exitcode,0)
        finally:
            for p in procs:
                if p.is_alive():p.terminate();p.join()
            for r,w in pipes:r.close();w.close()
        self.assertTrue((self.marker/ledger.RECORD_FILE).is_file())

    def test_torn_or_empty_marker_is_terminal(self):
        self.marker.mkdir(mode=0o700)
        with self.assertRaises(Hold): reserve(self.anchor,self.inputs)
        self.assertEqual(list(self.marker.iterdir()),[])
        (self.marker/ledger.RECORD_FILE).write_bytes(b"partial")
        with self.assertRaises(Hold): reserve(self.anchor,self.inputs)
        self.assertEqual((self.marker/ledger.RECORD_FILE).read_bytes(),b"partial")

    def test_fsync_failure_preserves_attempt_and_no_retry(self):
        with patch.object(ledger.os,"fsync",side_effect=OSError("synthetic storage failure")):
            with self.assertRaises(Hold): reserve(self.anchor,self.inputs)
        self.assertTrue(self.marker.is_dir())
        with self.assertRaises(Hold): reserve(self.anchor,self.inputs)

    def test_post_attempt_readback_failure_is_unknown_no_retry(self):
        read = ledger._read_exact
        def check(fd,name,expected,uid):
            if name == ledger.RECORD_FILE:
                raise Hold("synthetic record readback drift")
            return read(fd,name,expected,uid)
        with patch.object(ledger,"_read_exact",side_effect=check):
            with self.assertRaisesRegex(Hold,"UNKNOWN_NO_RETRY"):
                reserve(self.anchor,self.inputs)
        self.assertTrue((self.marker/ledger.RECORD_FILE).is_file())
        with self.assertRaises(Hold): reserve(self.anchor,self.inputs)

    def test_rebinding_to_other_or_missing_root_is_rejected(self):
        other=Path(self.temp.name)/"other"
        replacement=ledger_fixture(other)
        with self.assertRaises(Hold):reserve(replacement,self.inputs)
        self.assertFalse(any(other.glob("once-*")))
        (self.root/ledger.ANCHOR_FILE).unlink()
        self.root.rmdir()
        with self.assertRaises(Hold):reserve(self.anchor,self.inputs)
        self.assertFalse(self.root.exists())

    def test_signature_forgery_does_not_write(self):
        i=dict(self.inputs,signatures=dict(self.inputs["signatures"],owner=b"0"*64))
        with self.assertRaises(Hold):reserve(self.anchor,i)
        self.assertFalse(self.marker.exists())

    def test_symlink_or_changed_anchor_rejected_before_reservation(self):
        (self.root/ledger.ANCHOR_FILE).unlink()
        other=Path(self.temp.name)/"other"
        other.write_bytes(self.anchor)
        (self.root/ledger.ANCHOR_FILE).symlink_to(other)
        with self.assertRaises(Hold):reserve(self.anchor,self.inputs)
        self.assertFalse(self.marker.exists())


if __name__ == "__main__":
    unittest.main()
