"""Local private directory and hashes only; no enrolled coordinator or grants."""
import os
from pathlib import Path
import tempfile
import unittest
from authorization import Hold, canonical, digest, json_object
from aws_once_ledger import LEDGER_DOMAIN, RECORD_DOMAIN
from aws_authorization import SCOPE, STAGE
import aws_coordinator_readback as cr


class CoordinatorReadbackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        st = self.root.stat()
        self.anchor = canonical({"schema":LEDGER_DOMAIN,"ledger_id":"a"*64,
                                 "absolute_root":str(self.root),"device":st.st_dev,
                                 "inode":st.st_ino,"coordinator_uid":os.geteuid()})
        self.file(self.root/"ledger.json", self.anchor)
        self.now = 1000
        self.boot = "b"*64
        self.challenge = "c"*64

    def file(self, p, raw):
        p.write_bytes(raw)
        p.chmod(0o600)

    def snapshot(self):
        fd = os.open(self.root, os.O_DIRECTORY | os.O_RDONLY)
        try:
            return cr._snapshot(fd, os.geteuid(), self.anchor)
        finally:
            os.close(fd)

    def marker(self):
        n = "d"*64
        p = self.root/("once-"+n)
        p.mkdir(mode=0o700)
        rec = canonical({"schema":RECORD_DOMAIN,"scope":SCOPE,"stage":STAGE,"once_key":n,
            "request_sha256":"e"*64,"policy_sha256":"f"*64,"ledger_anchor_sha256":digest(self.anchor),
            "signature_binding_sha256":"1"*64,"review_context_sha256":"2"*64,
            "expires":1234,"runtime_authorization":"HOLD","grant_consumed":False})
        self.file(p/"record.json", rec)
        return p

    def witness(self, snap):
        return canonical({"schema":cr.WITNESS_DOMAIN,"scope":SCOPE,"stage":STAGE,
            "anchor_sha256":digest(self.anchor),"boot_id_sha256":self.boot,"snapshot_sha256":snap,
            "exercise_challenge_sha256":self.challenge,"observed_at":900,"expires":1100})

    def compare(self, w, snap, **kw):
        return cr._compare(w, digest(w), self.anchor, kw.get("boot",self.boot), snap,
                           kw.get("challenge",self.challenge), kw.get("now",self.now))

    def test_exact_snapshot_returns_hold_only(self):
        self.marker()
        s = self.snapshot()
        result = json_object(self.compare(self.witness(s), s))
        self.assertFalse(result["grant_consumed"])
        self.assertEqual(result["rollback_exclusion"], "NOT_ESTABLISHED")

    def test_marker_addition_invalidates_old_external_witness(self):
        old = self.snapshot()
        w = self.witness(old)
        self.marker()
        with self.assertRaises(Hold):
            self.compare(w, self.snapshot())

    def test_rollback_to_an_earlier_snapshot_is_rejected_against_later_witness(self):
        old = self.snapshot()
        self.marker()
        high = self.snapshot()
        with self.assertRaises(Hold):
            self.compare(self.witness(high), old)

    def test_unknown_empty_marker_is_terminal_readback_hold(self):
        p = self.root/("once-"+"f"*64)
        p.mkdir(mode=0o700)
        with self.assertRaises(Hold):
            self.snapshot()
        self.assertTrue(p.is_dir())

    def test_stale_boot_and_challenge(self):
        s = self.snapshot()
        w = self.witness(s)
        for kw in ({"boot":"d"*64},{"challenge":"d"*64},{"now":1100}):
            with self.subTest(kw=kw), self.assertRaises(Hold):
                self.compare(w,s,**kw)

    def test_unexpected_entry_and_symlink(self):
        (self.root/"other").touch()
        with self.assertRaises(Hold):
            self.snapshot()
        (self.root/"other").unlink()
        (self.root/("once-"+"d"*64)).symlink_to(self.root)
        with self.assertRaises(OSError):
            self.snapshot()

if __name__ == "__main__":
    unittest.main()
