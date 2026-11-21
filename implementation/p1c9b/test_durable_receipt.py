"""P1C-9B direct real-dispatch, disposable SQLite idempotency abuse tests.

Uses exact audited P1C-9A test fixture and a P1C-9B subclass instance.
No OS-service startup in these unit tests; actual OS peers are validated
independently by run_lab.py on GitHub Windows and Ubuntu CI.
"""
from __future__ import annotations

from contextlib import closing
import importlib.util
from pathlib import Path
import sqlite3
import sys
import time
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
P1C9A=ROOT/"implementation"/"p1c9a"

# The P1C9A unit fixture correctly imports the pinned real P1C9A service
# (and in turn the real P1C8 class through a stub native base). Only
# fixture boot is skipped to avoid machine-local account changes.
spec=importlib.util.spec_from_file_location(
    "p1c9a_unit_fixture",P1C9A/"test_grant_contract.py")
if spec is None or spec.loader is None:
    raise RuntimeError("P1C9B_PINNED_P1C9A_FIXTURE_MISSING")
parent=importlib.util.module_from_spec(spec)
sys.modules["p1c9a_unit_fixture"]=parent
spec.loader.exec_module(parent)
sys.modules["p1c9a_base_server"]=sys.modules["service_server"]
sub_spec=importlib.util.spec_from_file_location(
    "p1c9b_real_service",HERE/"service_server.py")
if sub_spec is None or sub_spec.loader is None:
    raise RuntimeError("P1C9B_SERVICE_SOURCE_MISSING")
real=importlib.util.module_from_spec(sub_spec)
sys.modules["p1c9b_real_service"]=real
sub_spec.loader.exec_module(real)

Refused=real.Refused
_sha=real._sha

class ReceiptContract(unittest.TestCase):
    def setUp(self):
        parent.GrantContract.setUp(self)
        orig=self.s
        service=real.DurableRevokeService.__new__(real.DurableRevokeService)
        service.__dict__.update(orig.__dict__)
        self.s=service
        with closing(sqlite3.connect(self.path)) as db:
            db.execute(real.RECEIPT_SCHEMA)
            db.commit()

    def dispatch(self,packet,identity=parent.APP,pid=parent.PID,
                 generation=parent.GEN):
        return self.s.dispatch(identity,pid,packet,generation)

    def enroll(self,code=parent.GOOD):
        value=self.dispatch({"op":"p1c9a_enroll","digest":_sha(code)})
        self.assertEqual(value["value"],"ENROLLED")

    def issue(self,code=parent.GOOD,token=parent.TOKEN):
        value=self.dispatch({
            "op":"p1c9a_issue","digest":_sha(code),
            "auth_digest":_sha(token),
        },identity=parent.SUP,pid=9001,generation=3741)
        self.assertTrue(value.get("ok"),str(value))
        return value["value"]

    def grant(self,code=parent.GOOD,token=parent.TOKEN):
        self.enroll(code)
        return self.issue(code,token)

    def commit(self,secret,code=parent.GOOD,pid=parent.PID,
               generation=parent.GEN,identity=parent.APP):
        return self.dispatch({
            "op":"p1c9b_commit","digest":_sha(code),
            "auth_digest":secret,
        },identity=identity,pid=pid,generation=generation)

    def receipt(self,secret,code=parent.GOOD,identity=parent.SUP):
        return self.dispatch({
            "op":"p1c9b_receipt","digest":_sha(code),
            "auth_digest":secret,
        },identity=identity,pid=9001,generation=3741)

    def count(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(
                "SELECT COUNT(*) FROM durable_revoke_receipts").fetchone()[0]

    def status(self,code=parent.GOOD):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(
                "SELECT status FROM couple_invites WHERE code_hash=?",
                (_sha(code),)).fetchone()[0]

    def test_01_single_commit_creates_one_durable_receipt(self):
        secret=self.grant()
        self.assertEqual(self.commit(secret),
                         {"ok":True,"value":"REVOKED","replayed":False})
        self.assertEqual(self.status(),"revoked")
        self.assertEqual(self.count(),1)

    def test_02_repeat_grant_returns_result_not_second_update(self):
        secret=self.grant()
        self.commit(secret)
        self.assertEqual(self.commit(secret),
                         {"ok":True,"value":"REVOKED","replayed":True})
        self.assertEqual(self.count(),1)

    def test_03_lost_client_reply_simulated_then_replay(self):
        secret=self.grant()
        _discarded=self.commit(secret)
        _discarded=None
        self.assertEqual(self.commit(secret)["replayed"],True)
        self.assertEqual(self.count(),1)

    def test_04_postcommit_error_still_has_atomic_record(self):
        secret=self.grant(parent.RACE)
        output=self.commit(secret,parent.RACE)
        self.assertEqual(output["error"],"P1C9B_SYNTHETIC_POSTCOMMIT_UNCERTAIN")
        self.assertEqual(self.status(parent.RACE),"revoked")
        self.assertEqual(self.count(),1)
        self.assertEqual(self.commit(secret,parent.RACE)["replayed"],True)

    def test_05_precommit_error_rolls_back_both_rows(self):
        secret=self.grant(parent.FAIL)
        with self.assertRaisesRegex(Refused,"SYNTHETIC_PRECOMMIT_FAILURE"):
            self.commit(secret,parent.FAIL)
        self.assertEqual(self.status(parent.FAIL),"pending")
        self.assertEqual(self.count(),0)

    def test_06_failed_token_consumed_permanently(self):
        secret=self.grant(parent.FAIL)
        with self.assertRaises(Refused):
            self.commit(secret,parent.FAIL)
        with self.assertRaisesRegex(Refused,"ALREADY_CONSUMED"):
            self.commit(secret,parent.FAIL)
        self.assertEqual(self.count(),0)

    def test_07_old_unreceipted_redeem_denied(self):
        secret=self.grant()
        with self.assertRaisesRegex(Refused,"OLD_NO_RECEIPT_REDEEM_DENIED"):
            self.dispatch({"op":"p1c9a_redeem","digest":_sha(parent.GOOD),
                           "auth_digest":secret})
        self.assertEqual(self.count(),0)

    def test_08_legacy_bearer_write_denied(self):
        with self.assertRaisesRegex(Refused,"NO_LEGACY_BEARER_ONLY_WRITE"):
            self.dispatch({"op":"revoke_invite_atomic",
                           "digest":_sha(parent.GOOD),
                           "auth_digest":_sha(parent.TOKEN)})
        self.assertEqual(self.count(),0)

    def test_09_cross_pid_denied_even_when_receipt_exists(self):
        secret=self.grant()
        self.commit(secret)
        with self.assertRaisesRegex(Refused,"KERNEL_WORKER_OR_OPERATION"):
            self.commit(secret,pid=parent.PID+1)
        self.assertEqual(self.count(),1)

    def test_10_cross_generation_denied(self):
        secret=self.grant()
        with self.assertRaisesRegex(Refused,"KERNEL_WORKER_OR_OPERATION"):
            self.commit(secret,generation=parent.GEN+1)
        self.assertEqual(self.status(),"pending")

    def test_11_wrong_target_denied_but_correct_target_can_commit(self):
        secret=self.grant()
        with self.assertRaisesRegex(Refused,"KERNEL_WORKER_OR_OPERATION"):
            self.commit(secret,code=parent.RACE)
        self.assertEqual(self.commit(secret)["value"],"REVOKED")

    def test_12_app_cannot_query_durable_receipt(self):
        secret=self.grant()
        self.commit(secret)
        with self.assertRaisesRegex(Refused,"RECEIPT_SUPERVISOR_OS_ONLY"):
            self.receipt(secret,identity=parent.APP)

    def test_13_receipt_available_after_fence(self):
        secret=self.grant()
        self.commit(secret)
        self.s.mode="FENCED"
        self.assertTrue(self.receipt(secret)["value"]["durable"])
        with self.assertRaises(Refused):
            self.commit(secret)

    def test_14_receipt_available_after_lockout(self):
        secret=self.grant()
        self.commit(secret)
        self.s.mode="LOCKOUT"
        self.assertEqual(self.receipt(secret)["value"]["result"],"REVOKED")
        with self.assertRaisesRegex(Refused,"FENCED_OR_LOCKOUT"):
            self.commit(secret)

    def test_15_no_new_issue_after_lockout(self):
        self.enroll()
        self.s.mode="LOCKOUT"
        with self.assertRaisesRegex(Refused,"FENCED_OR_LOCKOUT"):
            self.issue()

    def test_16_unknown_receipt_not_a_success(self):
        with self.assertRaisesRegex(Refused,"NO_COMMITTED_RECEIPT"):
            self.receipt("f"*64)

    def test_17_receipt_wrong_target_denied(self):
        secret=self.grant()
        self.commit(secret)
        with self.assertRaisesRegex(Refused,"RECEIPT_TARGET_OR_OPERATION_MISMATCH"):
            self.receipt(secret,code=parent.RACE)

    def test_18_malformed_receipt_hash_denied(self):
        with self.assertRaises(Refused):
            self.receipt("invalid")

    def test_19_revoked_session_cannot_commit_or_write_receipt(self):
        secret=self.grant()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("UPDATE auth_sessions SET revoked_at=? WHERE token_hash=?",
                       ("2026-01-01T00:00:00",_sha(parent.TOKEN)))
            db.commit()
        with self.assertRaisesRegex(Refused,"AUTH_SESSION_NOT_LIVE"):
            self.commit(secret)
        self.assertEqual(self.status(),"pending")
        self.assertEqual(self.count(),0)

    def test_20_second_grant_for_finished_invite_denied_at_issuance(self):
        secret=self.grant()
        self.commit(secret)
        self.enroll()
        with self.assertRaisesRegex(Refused,"TRUSTED_USER_NOT_PENDING_INVITER"):
            self.issue()
        self.assertEqual(self.count(),1)

    def test_21_receipt_count_supervisor_only(self):
        secret=self.grant()
        self.commit(secret)
        with self.assertRaisesRegex(Refused,"RECEIPT_COUNT_SUPERVISOR_ONLY"):
            self.dispatch({"op":"p1c9b_receipt_count"})
        self.assertEqual(self.dispatch(
            {"op":"p1c9b_receipt_count"},identity=parent.SUP,
            pid=9001,generation=3741)["value"],1)

    def test_22_corrupted_receipt_fails_closed_on_replay(self):
        secret=self.grant()
        self.commit(secret)
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("UPDATE durable_revoke_receipts SET worker_generation=99")
            db.commit()
        with self.assertRaisesRegex(Refused,"NO_MATCHING_DURABLE_RESULT"):
            self.commit(secret)

    def test_23_extra_packet_field_does_not_mutate(self):
        secret=self.grant()
        with self.assertRaisesRegex(Refused,"UNEXPECTED_IPC_FIELDS"):
            self.dispatch({"op":"p1c9b_commit","digest":_sha(parent.GOOD),
                           "auth_digest":secret,
                           "sql":"UPDATE users SET user_id=user_id"})
        self.assertEqual(self.status(),"pending")
        self.assertEqual(self.count(),0)

    def test_24_grant_expiry_blocks_all_mutation(self):
        secret=self.grant()
        self.s._grants[_sha(secret)]["expires"]=time.monotonic()-1
        with self.assertRaisesRegex(Refused,"UNCOMMITTED_GRANT_EXPIRED"):
            self.commit(secret)
        self.assertEqual(self.status(),"pending")
        self.assertEqual(self.count(),0)

if __name__=="__main__":
    unittest.main()
