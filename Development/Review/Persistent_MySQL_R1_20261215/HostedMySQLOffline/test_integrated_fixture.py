from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
import socket
import authorization as a
from integrated_fixture import activate_live, run_staged_fixture
from engine_lifecycle import Transcript
from test_mutation_recipe import BODY, fixture
from test_offline import GEN
from trusted_helper import phase_command, SESSION_QUERY, REVISION_QUERY

class IntegratedFixtureTests(TestCase):
    def setUp(self):
        self.x, recipe = fixture()
        self.io = Transcript(GEN,self.x.rows,self.x.clock,2000,recipe)
        self.sessions=[]
        self.change=False
    def queries(self,target,phase,position):
        command=phase_command(target,phase)
        def query(statement):
            self.sessions.append((phase,position,statement))
            if statement==SESSION_QUERY:
                cid=45 if self.change and position=="after" else 44
                return [[cid,target.server_uuid,"btwn_b4_synthetic","btwn_b4_test@localhost"]]
            self.assertEqual(statement,REVISION_QUERY)
            rev=command[position+"_revision"]
            return [] if rev is None else [[rev]]
        return query
    def run_case(self, payload=BODY):
        x=self.x
        with patch.object(socket.socket,"connect",side_effect=AssertionError("Engine connect prohibited")) as con:
            try:
                return run_staged_fixture(source=BytesIO(payload),expected_source_sha256=a.digest(BODY),
                    transcript=self.io,generation=GEN,pins=x.pins,env=x.env,
                    probe=lambda r:x.h.details[r]["probe"],grant_bytes=a.canonical(x.grant),
                    api=x.api,review_pr=999,phase_receipt=x.h.receipt,restore_receipt=x.h.restore,
                    query_factory=self.queries,now=lambda:x.h.time,clock=x.clock)
            finally:
                con.assert_not_called()
    def test_staged_fixture_controller_helper_and_sessions(self):
        result=self.run_case()
        self.assertEqual(self.x.h.calls,["0009","restore","0010"])
        self.assertEqual(len(self.sessions),12)
        self.assertEqual(result["runtime_authorization"],"HOLD")
        self.assertEqual(result["container_cleanup"],"SYNTHETIC_4_OF_4")
    def test_source_drift_precedes_all_operations(self):
        with self.assertRaises(a.Hold):
            self.run_case(b"tampered")
        self.assertEqual(self.io.log,[])
        self.assertTrue(self.io.closed)
    def test_phase_session_drift_no_restore_no_mutation_or_retry(self):
        self.change=True
        with self.assertRaises(a.Hold):
            self.run_case()
        self.assertEqual(self.x.h.calls,["0009"])
        self.assertFalse(any(name.startswith(("delete-","stop-")) for name in self.io.log))
        self.assertTrue(self.io.closed)
        with self.assertRaises(a.Hold):
            self.run_case()
        with self.assertRaises(a.Hold):
            activate_live()
