"""R17 negative lifecycle contract tests, all synthetic.
Never runs real database, migration, backup, or application startup.
"""
from __future__ import annotations
import json
from pathlib import Path
import tempfile
import unittest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from inert_driver import DBAPI, InertOperationalError, METER
from topology import Topology, Refused

class R17Contract(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="BTWN_R17_")
        self.g=Topology(Path(self.temp.name),("api:1","auth:1"))
    def tearDown(self):
        for _,e in self.g.engines:
            e.dispose(close=True)
        self.temp.cleanup()
    def denied(self,fn,reason):
        with self.assertRaises(Refused) as got:fn()
        self.assertEqual(str(got.exception),reason)
    def both(self):
        self.g.register("api:1")
        self.g.register("auth:1")
    def test_roster_and_offline_state(self):
        self.assertEqual(self.g.snapshot()["mode"],"RUNNING")
        self.assertEqual(len(self.g.expected),2)
    def test_no_os_provenance(self):
        self.assertFalse(self.g.snapshot()["real_os_attested"])
    def test_no_production_owner_proof(self):
        self.assertFalse(self.g.snapshot()["production_owner_verified"])
    def test_no_release_authority(self):
        self.assertFalse(self.g.snapshot()["release_authorized"])
    def test_bad_temp_parent_denied(self):
        self.denied(lambda:Topology(Path(tempfile.gettempdir()),("api:1",)),
                    "TEMP_ONLY_ROOT_REQUIRED")
    def test_missing_temp_dir_denied(self):
        self.denied(lambda:Topology(Path(self.temp.name)/"absent",("api:1",)),
                    "ROOT_NOT_PRESENT")
    def test_duplicate_initial_state_denied(self):
        self.denied(lambda:Topology(Path(self.temp.name),("api:1",)),
                    "STATE_ALREADY_EXISTS")
    def test_invalid_duplicate_roster_denied(self):
        self.denied(lambda:Topology(Path(self.temp.name),("api:1","api:1")),
                    "INVALID_ROSTER")
    def test_invalid_role_denied(self):
        self.denied(lambda:Topology(Path(self.temp.name),("migration:1",)),
                    "INVALID_OWNER")
    def test_invalid_instance_denied(self):
        self.denied(lambda:Topology(Path(self.temp.name),("api:evil:name",)),
                    "INVALID_OWNER")
    def test_duplicate_registration_denied(self):
        self.g.register("api:1")
        self.denied(lambda:self.g.register("api:1"),"DUPLICATE_WRITER")
    def test_unknown_owner_recorded(self):
        self.denied(lambda:self.g.register("cli:rogue"),"UNKNOWN_WRITER_RECORDED")
        self.assertEqual(self.g.snapshot()["unknown"],["cli:rogue"])
    def test_unregistered_scope_denied(self):
        self.denied(lambda:self.g.scope("api:1").__enter__(),"WRITER_NOT_REGISTERED")
    def test_scope_creates_durable_lease(self):
        self.g.register("api:1")
        with self.g.scope("api:1") as t:
            self.assertEqual(self.g.snapshot()["active_leases"],1)
        self.g.finish(t)
        self.assertEqual(self.g.snapshot()["active_leases"],0)
    def test_unknown_lease_denied(self):
        self.denied(lambda:self.g.finish("fake"),"UNKNOWN_LEASE")
    def test_engine_requires_admission(self):
        self.denied(self.g.bind_engine,"UNLEASED_DBAPI_CHECKOUT_DENIED")
    def test_real_sqla_connection_checks_out(self):
        self.g.register("api:1")
        with self.g.scope("api:1") as t:
            e=self.g.bind_engine()
            with e.connect() as cn:
                self.assertEqual(cn.execute(text("SELECT 42")).scalar_one(),42)
                self.assertEqual(self.g.snapshot()["checkedout"],1)
            self.assertEqual(self.g.snapshot()["checkedout"],0)
        self.g.finish(t)
    def test_sql_mutation_refused(self):
        self.g.register("api:1")
        with self.g.scope("api:1") as t:
            e=self.g.bind_engine()
            with e.connect() as cn:
                with self.assertRaises(DBAPIError) as raised:
                    cn.execute(text("DELETE FROM users"))
                self.assertIsInstance(raised.exception.orig,InertOperationalError)
        self.g.finish(t)
    def test_outstanding_pool_blocks_finish(self):
        self.g.register("api:1")
        with self.g.scope("api:1") as t:
            e=self.g.bind_engine()
            cn=e.connect()
        self.denied(lambda:self.g.finish(t),"CHECKEDOUT_CONNECTION_BLOCKS_FINISH")
        cn.close();self.g.finish(t)
    def test_unleased_checkout_from_registered_engine_denied(self):
        self.g.register("api:1")
        with self.g.scope("api:1") as t:e=self.g.bind_engine()
        self.g.finish(t)
        self.denied(lambda:e.connect(),"UNLEASED_DBAPI_CHECKOUT_DENIED")
    def test_fence_requires_all_expected(self):
        self.g.register("api:1")
        self.denied(self.g.fence,"UNKNOWN_OR_MISSING_WRITER")
    def test_unknown_owner_blocks_fence(self):
        self.both()
        self.denied(lambda:self.g.register("cli:rogue"),"UNKNOWN_WRITER_RECORDED")
        self.denied(self.g.fence,"UNKNOWN_OR_MISSING_WRITER")
    def test_fence_persists_intent(self):
        self.both();self.g.fence()
        self.assertEqual(json.loads(self.g.statefile.read_text())["mode"],"FENCED")
    def test_second_fence_denied(self):
        self.both();self.g.fence()
        self.denied(self.g.fence,"ALREADY_FENCED")
    def test_fenced_scope_refused(self):
        self.both();self.g.fence()
        self.denied(lambda:self.g.scope("api:1").__enter__(),"NEW_LEASE_FENCED")
    def test_ack_before_fence_denied(self):
        self.both()
        self.denied(lambda:self.g.ack("api:1"),"FENCE_REQUIRED")
    def test_active_owner_cannot_ack(self):
        self.both()
        with self.g.scope("api:1") as t:
            self.g.fence()
            self.denied(lambda:self.g.ack("api:1"),"OWNER_STILL_ACTIVE")
        self.g.finish(t)
    def test_partial_ack_does_not_lockout(self):
        self.both();self.g.fence()
        self.g.ack("api:1")
        self.denied(self.g.drain,"UNCERTAIN_WRITER_OR_CONNECTION")
    def test_dispose_idle_dbapi_on_drain(self):
        self.both()
        with self.g.scope("api:1") as t:
            e=self.g.bind_engine()
            with e.connect() as c:c.execute(text("SELECT 1")).scalar_one()
        self.g.finish(t)
        self.g.fence()
        self.g.ack("api:1");self.g.ack("auth:1")
        self.g.drain()
        self.assertEqual(self.g.snapshot()["mode"],"LOCKOUT")
        self.assertEqual(METER.snapshot()["active"],0)
    def test_unregistered_raw_driver_blocks_drain(self):
        self.both();raw=DBAPI.connect()
        try:
            self.g.fence()
            self.g.ack("api:1");self.g.ack("auth:1")
            self.denied(self.g.drain,"UNREGISTERED_RAW_DBAPI_HANDLE")
        finally:raw.close()
        self.g.drain()
        self.assertEqual(self.g.snapshot()["mode"],"LOCKOUT")
    def test_restart_is_default_lockout(self):
        self.g.register("api:1")
        recovered=Topology(Path(self.temp.name),("api:1","auth:1"),create=False)
        self.assertEqual(recovered.snapshot()["mode"],"LOCKOUT")
        self.denied(lambda:recovered.register("auth:1"),"REGISTRATION_LOCKED")
    def test_tampered_saved_authority_denied_on_restart(self):
        self.g.statefile.write_text('{"mode":"RUNNING","real_os_attested":true}',encoding="utf-8")
        self.denied(lambda:Topology(Path(self.temp.name),("api:1","auth:1"),create=False),
                    "INVALID_SAVED_STATE")
    def test_multiple_instances_same_role_still_not_attested(self):
        with tempfile.TemporaryDirectory(prefix="BTWN_R17_") as t:
            g=Topology(Path(t),("api:1","api:2"))
            g.register("api:1");g.register("api:2")
            self.assertEqual(len(g.snapshot()["owners"]),2)
            self.assertFalse(g.snapshot()["real_os_attested"])

if __name__=="__main__":unittest.main()
