"""P1B-2 broker fail-closed unit tests, using only TEMP state."""
from __future__ import annotations
import os
from pathlib import Path
import tempfile
import unittest

from lab_coordinator import _Broker, Refused

class BrokerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="BTWN_P1B2_")
        self.root=Path(self.temp.name)
        self.pid=os.getpid()
        self.owner="worker:01"
        self.secret="a"*64
        self.registry={self.owner:(self.pid,self.secret)}
        self.b=_Broker(self.root,self.registry)
        self.register()
    def tearDown(self):
        self.temp.cleanup()
    def register(self):
        return self.b.register(self.owner,self.pid,self.secret)
    def denied(self,op,reason):
        with self.assertRaises(Refused) as x:op()
        self.assertEqual(str(x.exception),reason)
    def grant(self,role="api"):
        return self.b.acquire(self.owner,self.pid,self.secret,role)
    def test_01_initial_open(self):
        self.assertEqual(self.b.snapshot()["mode"],"OPEN")
    def test_02_trusted_test_worker_recorded(self):
        self.assertEqual(self.b.snapshot()["registered"],[self.owner])
    def test_03_test_only_os_attestation_false(self):
        self.assertIs(self.b.snapshot()["kernel_peer_os_identity_attested"],False)
    def test_04_no_release_or_migration(self):
        self.assertFalse(self.b.snapshot()["release_enabled"])
        self.assertFalse(self.b.snapshot()["migration_authorized"])
    def test_05_duplicate_registration_denied(self):
        self.denied(self.register,"DUPLICATE_OWNER")
    def test_06_fake_pid_denied(self):
        self.denied(lambda:self.b.acquire(self.owner,self.pid+4,self.secret,"api"),
                    "UNTRUSTED_OR_UNKNOWN_OWNER")
    def test_07_wrong_secret_denied(self):
        self.denied(lambda:self.b.acquire(self.owner,self.pid,"x"*64,"api"),
                    "UNTRUSTED_OR_UNKNOWN_OWNER")
    def test_08_unknown_owner_records_uncertainty(self):
        self.denied(lambda:self.b.acquire("rogue",self.pid,self.secret,"api"),
                    "UNTRUSTED_OR_UNKNOWN_OWNER")
        self.assertEqual(self.b.snapshot()["unknown"],["rogue"])
    def test_09_unrecognized_role_denied(self):
        self.denied(lambda:self.grant("migration"),"ROLE_DENIED")
    def test_10_distinct_api_auth_leases(self):
        a=self.grant("api");b=self.grant("auth")
        self.assertNotEqual(a["lease_id"],b["lease_id"])
        self.assertEqual(self.b.snapshot()["leases"],2)
    def test_11_verify_real_test_lease(self):
        g=self.grant()
        self.assertTrue(self.b.verify(self.owner,self.pid,self.secret,g))
    def test_12_forged_epoch_denied(self):
        g=self.grant();g["worker_epoch"]="x"*48
        self.denied(lambda:self.b.verify(self.owner,self.pid,self.secret,g),
                    "STALE_FORGED_OR_FOREIGN_LEASE")
    def test_13_forged_lease_id_denied(self):
        g=self.grant();g["lease_id"]="x"*48
        self.denied(lambda:self.b.verify(self.owner,self.pid,self.secret,g),
                    "STALE_FORGED_OR_FOREIGN_LEASE")
    def test_14_checkout_requires_registered_lease(self):
        g=self.grant()
        self.assertTrue(self.b.checkout(self.owner,self.pid,self.secret,g,"x"*32))
        self.assertEqual(self.b.snapshot()["checkedout"],1)
    def test_15_duplicate_checkout_refused(self):
        g=self.grant();self.b.checkout(self.owner,self.pid,self.secret,g,"x"*32)
        self.denied(lambda:self.b.checkout(self.owner,self.pid,self.secret,g,"x"*32),
                    "CONNECTION_ALREADY_CHECKED_OUT")
    def test_16_held_connection_prevents_lease_release(self):
        g=self.grant();self.b.checkout(self.owner,self.pid,self.secret,g,"x"*32)
        self.denied(lambda:self.b.release(self.owner,self.pid,self.secret,g),
                    "HELD_DBAPI_CONNECTION_BLOCKS_RELEASE")
    def test_17_connection_checkin_then_release(self):
        g=self.grant();self.b.checkout(self.owner,self.pid,self.secret,g,"x"*32)
        self.assertTrue(self.b.checkin(self.owner,self.pid,self.secret,g,"x"*32))
        self.assertTrue(self.b.release(self.owner,self.pid,self.secret,g))
        self.assertEqual(self.b.snapshot()["leases"],0)
    def test_18_checkout_after_fence_requires_old_lease(self):
        g=self.grant();self.b.fence()
        self.assertTrue(self.b.checkout(self.owner,self.pid,self.secret,g,"x"*32))
        self.b.checkin(self.owner,self.pid,self.secret,g,"x"*32)
        self.b.release(self.owner,self.pid,self.secret,g)
    def test_19_new_lease_after_fence_denied(self):
        self.b.fence()
        self.denied(lambda:self.grant(),"ADMISSION_FENCED_OR_UNREGISTERED")
    def test_20_missing_worker_prevents_fence(self):
        temp=tempfile.TemporaryDirectory(prefix="BTWN_P1B2_")
        try:
            x=_Broker(Path(temp.name),{"worker:a":(self.pid,"z"*64)})
            self.denied(x.fence,"UNKNOWN_OR_MISSING_WORKERS")
        finally:temp.cleanup()
    def test_21_unknown_worker_prevents_fence(self):
        self.denied(lambda:self.b.register("rogue",self.pid,self.secret),
                    "UNTRUSTED_OR_UNKNOWN_OWNER")
        self.denied(self.b.fence,"UNKNOWN_OR_MISSING_WORKERS")
    def test_22_active_lease_prevents_ack(self):
        self.grant();self.b.fence()
        self.denied(lambda:self.b.ack(self.owner,self.pid,self.secret),
                    "OWNER_STILL_HOLDS_LEASE")
    def test_23_all_acks_seal_lockout(self):
        self.b.fence()
        self.assertEqual(self.b.ack(self.owner,self.pid,self.secret),"LOCKOUT")
    def test_24_restart_locks_out_all(self):
        prior=self.b.snapshot()["epoch"]
        replacement=_Broker(self.root,self.registry)
        self.assertEqual(replacement.snapshot()["mode"],"LOCKOUT")
        self.assertNotEqual(replacement.snapshot()["epoch"],prior)
        self.denied(lambda:replacement.register(self.owner,self.pid,self.secret),
                    "REGISTRATION_FENCED")
    def test_25_stale_lease_after_release_denied(self):
        g=self.grant();self.b.release(self.owner,self.pid,self.secret,g)
        self.denied(lambda:self.b.verify(self.owner,self.pid,self.secret,g),
                    "STALE_FORGED_OR_FOREIGN_LEASE")
    def test_26_invalid_root_denied(self):
        self.denied(lambda:_Broker(Path(tempfile.gettempdir()),self.registry),
                    "LAB_TEMP_ONLY_REQUIRED")
    def test_27_state_is_explicitly_not_approved(self):
        self.assertFalse(self.b.snapshot()["production_approved"])
    def test_28_wrong_record_id_denied(self):
        g=self.grant()
        self.denied(lambda:self.b.checkout(self.owner,self.pid,self.secret,g,"short"),
                    "INVALID_CONNECTION_RECORD")
    def test_29_checkin_without_checkout_denied(self):
        g=self.grant()
        self.denied(lambda:self.b.checkin(self.owner,self.pid,self.secret,g,"x"*32),
                    "CROSS_OWNER_CONNECTION_RELEASE")
    def test_30_released_lease_cannot_checkin(self):
        g=self.grant()
        self.b.release(self.owner,self.pid,self.secret,g)
        self.denied(lambda:self.b.checkin(self.owner,self.pid,self.secret,g,"x"*32),
                    "STALE_FORGED_OR_FOREIGN_LEASE")

if __name__=="__main__":unittest.main()
