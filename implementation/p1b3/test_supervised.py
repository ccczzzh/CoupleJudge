"""P1B-3 guarded, TEMP-only OS generation + physical pool tests.

Tests validate target OS process existence/generation, NOT RPC peer identity.
No application migration, real database, deployment, or user filesystem path.
"""
from __future__ import annotations
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"p1b2"))
from lab_coordinator import Refused
from os_generation import capture, must_match, Identity, IdentityRefused
from supervised_broker import SupervisedBroker

class GenerationTests(unittest.TestCase):
    def test_self_generation_is_os_observed(self):
        ident=capture(os.getpid())
        self.assertEqual(ident.pid,os.getpid())
        self.assertGreater(ident.generation,0)
        self.assertTrue(must_match(ident))
    def test_invalid_pid_type_fails_closed(self):
        for p in (0,-1,"100",None,1.0,True):
            with self.subTest(p=p),self.assertRaises(IdentityRefused):
                capture(p)
    def test_forged_generation_rejected(self):
        x=capture(os.getpid())
        with self.assertRaises(IdentityRefused):
            must_match(Identity(x.pid,x.generation+1,x.platform))
    def test_platform_fingerprint_cannot_be_changed(self):
        x=capture(os.getpid())
        with self.assertRaises(IdentityRefused):
            must_match(Identity(x.pid,x.generation,"claimed-other-os"))
    def test_fake_identity_type_refused(self):
        with self.assertRaises(IdentityRefused):
            must_match((os.getpid(),1,"fake"))

class PoolOwnership(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="BTWN_P1B2_")
        self.owner="worker-a"
        self.pid=os.getpid()
        self.secret="g"*64
        self.b=SupervisedBroker(self.tmp.name,{self.owner:(self.pid,self.secret)})
        self.b.register(self.owner,self.pid,self.secret)
    def tearDown(self):self.tmp.cleanup()
    def grant(self):return self.b.acquire(self.owner,self.pid,self.secret,"api")
    def rejected(self,fn,reason):
        with self.assertRaises(Refused) as x:fn()
        self.assertEqual(str(x.exception),reason)
    def test_physical_open_identity_checked(self):
        x=self.b.snapshot()
        self.assertTrue(x["kernel_target_process_generation_checked"])
        self.assertFalse(x["kernel_peer_os_identity_attested"])
        self.assertEqual(x["os_generation_observed"],1)
    def test_physical_pool_persists_after_api_session_ends(self):
        grant=self.grant()
        proof=self.b.physical_open(self.owner,self.pid,self.secret,grant,"h"*32)
        self.b.checkout(self.owner,self.pid,self.secret,grant,"h"*32)
        self.b.checkin(self.owner,self.pid,self.secret,grant,"h"*32)
        self.b.release(self.owner,self.pid,self.secret,grant)
        x=self.b.snapshot()
        self.assertEqual(x["physical_open"],1)
        self.assertEqual(x["leases"],0)
        self.assertEqual(x["checkedout"],0)
        self.b.fence()
        self.rejected(lambda:self.b.ack(self.owner,self.pid,self.secret),
                      "IDLE_POOL_CONNECTION_BLOCKS_ACK")
        self.assertTrue(self.b.physical_close(self.owner,self.pid,self.secret,"h"*32,proof))
        self.assertEqual(self.b.ack(self.owner,self.pid,self.secret),"LOCKOUT")
    def test_cannot_close_checkedout_physical(self):
        grant=self.grant()
        proof=self.b.physical_open(self.owner,self.pid,self.secret,grant,"x"*32)
        self.b.checkout(self.owner,self.pid,self.secret,grant,"x"*32)
        self.rejected(lambda:self.b.physical_close(self.owner,self.pid,self.secret,"x"*32,proof),
                      "PHYSICAL_CLOSE_WITH_ACTIVE_CHECKOUT")
    def test_wrong_physical_proof_rejected(self):
        grant=self.grant()
        self.b.physical_open(self.owner,self.pid,self.secret,grant,"x"*32)
        self.rejected(lambda:self.b.physical_close(self.owner,self.pid,self.secret,"x"*32,"z"*48),
                      "FOREIGN_OR_FORGED_PHYSICAL_CLOSE")
    def test_invalid_and_duplicate_physical_refused(self):
        grant=self.grant()
        self.rejected(lambda:self.b.physical_open(self.owner,self.pid,self.secret,grant,"x"),
                      "PHYSICAL_ID_INVALID_OR_DUPLICATE")
        self.b.physical_open(self.owner,self.pid,self.secret,grant,"x"*32)
        self.rejected(lambda:self.b.physical_open(self.owner,self.pid,self.secret,grant,"x"*32),
                      "PHYSICAL_ID_INVALID_OR_DUPLICATE")
    def test_physical_record_persisted(self):
        grant=self.grant()
        self.b.physical_open(self.owner,self.pid,self.secret,grant,"x"*32)
        raw=(Path(self.tmp.name)/"broker.json").read_text(encoding="utf8")
        self.assertIn('"physical_open": 1',raw)
        self.assertIn('"kernel_peer_os_identity_attested": false',raw)
    def test_os_generation_drift_enters_lockout_without_drain(self):
        grant=self.grant()
        self.b.physical_open(self.owner,self.pid,self.secret,grant,"x"*32)
        x=self.b.generations[self.owner]
        self.b.generations[self.owner]=Identity(x.pid,x.generation+1,x.platform)
        snap=self.b.snapshot()
        self.assertEqual(snap["mode"],"LOCKOUT")
        self.assertEqual(snap["lost_os_generation"],[self.owner])
        self.assertEqual(snap["leases"],1)
        self.assertEqual(snap["physical_open"],1)
        self.assertFalse(snap["release_enabled"])
        self.rejected(lambda:self.b.acquire(self.owner,self.pid,self.secret,"api"),
                      "OS_GENERATION_LOST_LOCKOUT")
    def test_restart_keeps_lockout_with_orphan(self):
        grant=self.grant()
        self.b.physical_open(self.owner,self.pid,self.secret,grant,"x"*32)
        recovered=SupervisedBroker(self.tmp.name,{self.owner:(self.pid,self.secret)})
        self.assertEqual(recovered.snapshot()["mode"],"LOCKOUT")
        self.assertFalse(recovered.snapshot()["kernel_peer_os_identity_attested"])
        self.rejected(lambda:recovered.register(self.owner,self.pid,self.secret),
                      "REGISTRATION_FENCED")
    def test_unknown_owner_still_blocks_fence(self):
        self.rejected(lambda:self.b.register("unknown",self.pid,self.secret),
                      "UNTRUSTED_OR_UNKNOWN_OWNER")
        self.rejected(self.b.fence,"UNKNOWN_OR_MISSING_WORKERS")
    def test_lease_after_fence_cannot_open_new_physical_without_prior(self):
        self.b.fence()
        self.rejected(self.grant,"ADMISSION_FENCED_OR_UNREGISTERED")
    def test_wrong_pid_fails_before_pool_mutation(self):
        g=self.grant()
        self.rejected(lambda:self.b.physical_open(self.owner,self.pid+1,self.secret,g,"x"*32),
                      "UNTRUSTED_OR_UNKNOWN_OWNER")
        self.assertEqual(self.b.snapshot()["physical_open"],0)

class ChildDeath(unittest.TestCase):
    def test_actual_killed_process_preserves_orphan(self):
        with tempfile.TemporaryDirectory(prefix="BTWN_P1B2_") as root:
            child=subprocess.Popen(
                [sys.executable,"-c","import time;time.sleep(30)"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                ident=capture(child.pid)
                broker=SupervisedBroker(root,{"worker-child":(child.pid,"x"*64)})
                broker.register("worker-child",child.pid,"x"*64)
                grant=broker.acquire("worker-child",child.pid,"x"*64,"api")
                proof=broker.physical_open("worker-child",child.pid,"x"*64,grant,"r"*32)
                broker.checkout("worker-child",child.pid,"x"*64,grant,"r"*32)
                self.assertEqual(broker.snapshot()["mode"],"OPEN")
                child.kill()
                child.wait(timeout=8)
                with self.assertRaises(IdentityRefused):
                    must_match(ident)
                snap=broker.snapshot()
                self.assertEqual(snap["mode"],"LOCKOUT")
                self.assertEqual(snap["lost_os_generation"],["worker-child"])
                self.assertEqual(snap["leases"],1)
                self.assertEqual(snap["checkedout"],1)
                self.assertEqual(snap["physical_open"],1)
                self.assertFalse(snap["kernel_peer_os_identity_attested"])
                with self.assertRaises(Refused):
                    broker.fence()
            finally:
                if child.poll() is None:
                    child.kill()
                child.wait(timeout=8)

if __name__=="__main__": unittest.main()
