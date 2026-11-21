"""P1C-6 fail-closed fixed RPC policy tests (TEMP-free pure unit tests)."""
from __future__ import annotations
import json
import os
from pathlib import Path
import tempfile
import unittest

from native_transport import _parse,PeerError,temp_root,MAX_FRAME
from service_server import Service

def in_memory_service():
    s=object.__new__(Service)
    s.app_id="app-os-identity"
    s.supervisor_id="supervisor-os-identity"
    s.mode="OPEN"
    s.ops=0
    s.stopped=False
    s._count=lambda:1
    s._append=lambda:2
    s._persist=lambda:None
    return s

class Policy(unittest.TestCase):
    def dispatch(self,s,identity,op,**kwargs):
        return s.dispatch(identity,123,{"op":op,**kwargs},1000)
    def test_01_real_app_identity_may_read(self):
        s=in_memory_service()
        self.assertEqual(self.dispatch(s,"app-os-identity","count"),{"ok":True,"value":1})
    def test_02_real_app_identity_may_write_fixed_data(self):
        s=in_memory_service()
        self.assertEqual(self.dispatch(s,"app-os-identity","append"),{"ok":True,"value":2})
        self.assertEqual(s.ops,1)
    def test_03_spoofed_request_role_does_not_change_identity(self):
        s=in_memory_service()
        with self.assertRaisesRegex(RuntimeError,"APP_CANNOT_CONTROL_MAINTENANCE"):
            self.dispatch(s,"app-os-identity","fence",role="supervisor")
        self.assertEqual(s.mode,"OPEN")
    def test_04_unknown_identity_denied(self):
        s=in_memory_service()
        with self.assertRaisesRegex(RuntimeError,"UNKNOWN_OS_PEER"):
            self.dispatch(s,"unknown","append")
    def test_05_arbitrary_sql_rejected_even_with_valid_op(self):
        s=in_memory_service()
        with self.assertRaisesRegex(RuntimeError,"SQL_PAYLOAD_NEVER_ALLOWED"):
            self.dispatch(s,"app-os-identity","append",sql="DROP TABLE events")
    def test_06_unknown_command_rejected(self):
        s=in_memory_service()
        with self.assertRaisesRegex(RuntimeError,"UNKNOWN_OPERATION"):
            self.dispatch(s,"app-os-identity","migrate")
    def test_07_supervisor_cannot_access_app_data_role(self):
        s=in_memory_service()
        with self.assertRaisesRegex(RuntimeError,"SUPERVISOR_MUST_NOT_BYPASS"):
            self.dispatch(s,"supervisor-os-identity","append")
    def test_08_only_supervisor_can_fence(self):
        s=in_memory_service()
        self.assertEqual(self.dispatch(s,"supervisor-os-identity","fence")["value"],"FENCED")
    def test_09_fence_prevents_app_ops(self):
        s=in_memory_service()
        self.dispatch(s,"supervisor-os-identity","fence")
        for op in ("count","append"):
            with self.subTest(op=op),self.assertRaisesRegex(RuntimeError,"FENCED"):
                self.dispatch(s,"app-os-identity",op)
    def test_10_ack_cannot_precede_fence(self):
        s=in_memory_service()
        with self.assertRaisesRegex(RuntimeError,"ACK_REQUIRES_FENCED"):
            self.dispatch(s,"supervisor-os-identity","ack")
    def test_11_ack_seals_lockout(self):
        s=in_memory_service()
        self.dispatch(s,"supervisor-os-identity","fence")
        self.assertEqual(self.dispatch(s,"supervisor-os-identity","ack")["value"],"LOCKOUT")
        with self.assertRaisesRegex(RuntimeError,"APP_DB_OPERATION_FENCED"):
            self.dispatch(s,"app-os-identity","append")
    def test_12_duplicate_fence_denied(self):
        s=in_memory_service()
        self.dispatch(s,"supervisor-os-identity","fence")
        with self.assertRaisesRegex(RuntimeError,"FENCE_REQUIRES_OPEN"):
            self.dispatch(s,"supervisor-os-identity","fence")
    def test_13_incorrect_peer_pid_denied(self):
        s=in_memory_service()
        with self.assertRaisesRegex(RuntimeError,"KERNEL_PEER_GENERATION"):
            s.dispatch("app-os-identity",123,{"op":"count"},0)
    def test_14_supervisor_stop_not_app(self):
        s=in_memory_service()
        with self.assertRaisesRegex(RuntimeError,"APP_CANNOT_CONTROL"):
            self.dispatch(s,"app-os-identity","stop")
        self.assertEqual(self.dispatch(s,"supervisor-os-identity","stop")["value"],"STOPPING")
        self.assertTrue(s.stopped)
    def test_15_persisted_mode_never_claims_approved(self):
        s=in_memory_service()
        status=self.dispatch(s,"supervisor-os-identity","status")["value"]
        self.assertFalse(status["approved"])
        self.assertFalse(status["migration_authorized"])
    def test_16_protocol_rejects_excess_frame(self):
        with self.assertRaises(PeerError):
            _parse(b"x"*(MAX_FRAME+1))
    def test_17_protocol_rejects_non_json(self):
        with self.assertRaises(PeerError):
            _parse(b"{broken")
    def test_18_protocol_rejects_array(self):
        with self.assertRaises(PeerError):
            _parse(b'["append"]')
    def test_19_protocol_rejects_undocumented_keys(self):
        with self.assertRaises(PeerError):
            _parse(b'{"op":"count","db_url":"prod"}')
    def test_20_protocol_rejects_sql_string_oversize(self):
        with self.assertRaises(PeerError):
            _parse(b'{"op":"append","sql":"'+b"X"*4096+b'"}')
    def test_21_os_temp_root_name_enforced(self):
        with self.assertRaises(PeerError):
            temp_root(tempfile.gettempdir())
    def test_22_temp_root_regular_directory(self):
        with tempfile.TemporaryDirectory(prefix="BTWN_P1C6_") as d:
            self.assertEqual(temp_root(d),Path(d))
    def test_23_native_packet_with_claimed_role_still_parses_for_os_decision(self):
        packet=_parse(json.dumps({"op":"fence","role":"supervisor"}).encode())
        self.assertEqual(packet["op"],"fence")
    def test_24_application_identity_cannot_use_status(self):
        s=in_memory_service()
        with self.assertRaisesRegex(RuntimeError,"APP_CANNOT_CONTROL_MAINTENANCE"):
            self.dispatch(s,"app-os-identity","status")

if __name__=="__main__":unittest.main()
