"""P1C-9C negative/atomicity unit tests using actual service dispatch.

Fixture extends the unchanged pinned P1C-9B unit fixture through the EXACT
P1C-9C fresh-temp-schema helper. No OS service, real database or migration.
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
P1C9B=ROOT/"implementation"/"p1c9b"
spec=importlib.util.spec_from_file_location(
    "p1c9b_unit_fixture",P1C9B/"test_durable_receipt.py")
if spec is None or spec.loader is None:
    raise RuntimeError("P1C9C_PINNED_P1C9B_FIXTURE_MISSING")
parent=importlib.util.module_from_spec(spec)
sys.modules["p1c9b_unit_fixture"]=parent
spec.loader.exec_module(parent)
sys.modules["p1c9b_base_server"]=sys.modules["p1c9b_real_service"]
sub_spec=importlib.util.spec_from_file_location(
    "p1c9c_real_service",HERE/"service_server.py")
if sub_spec is None or sub_spec.loader is None:
    raise RuntimeError("P1C9C_REAL_SERVICE_SOURCE_MISSING")
real=importlib.util.module_from_spec(sub_spec)
sys.modules["p1c9c_real_service"]=real
sub_spec.loader.exec_module(real)
Refused=real.Refused
_sha=real._sha
APP=parent.parent.APP
SUP=parent.parent.SUP
PID=parent.parent.PID
GEN=parent.parent.GEN

class AcceptanceContract(unittest.TestCase):
    def setUp(self):
        parent.ReceiptContract.setUp(self)
        old=self.s
        service=real.AtomicAcceptService.__new__(real.AtomicAcceptService)
        service.__dict__.update(old.__dict__)
        self.s=service
        # P1C9B's tiny unit fixture had no couples table (its native
        # fixture did). Supply the exact P1C7 base fixture shape before
        # applying the SAME P1C9C test-only upgrade used by native CI.
        with closing(sqlite3.connect(self.path,isolation_level=None)) as db:
            db.execute(
                "CREATE TABLE couples (couple_id TEXT PRIMARY KEY,"
                "partner_a_id TEXT NOT NULL,partner_b_id TEXT NOT NULL,"
                "status TEXT NOT NULL)")
            db.execute(
                "INSERT INTO couples VALUES (?,?,?,'active')",
                ("33333333-3333-4333-8333-333333333333",
                 "11111111-1111-4111-8111-111111111111",
                 "22222222-2222-4222-8222-222222222222"))
            real.AtomicAcceptService._upgrade_fixture(db)

    def call(self,packet,identity=APP,pid=PID,generation=GEN):
        return self.s.dispatch(identity,pid,packet,generation)

    def enroll(self,code=real.GOOD,pid=PID,generation=GEN):
        return self.call({"op":"p1c9c_enroll","digest":_sha(code)},
                         pid=pid,generation=generation)

    def issue(self,code=real.GOOD,session=real.TOKEN_ACCEPT_F):
        return self.call({
            "op":"p1c9c_issue","digest":_sha(code),
            "auth_digest":_sha(session),
        },identity=SUP,pid=9001,generation=3741)

    def grant(self,code=real.GOOD,session=real.TOKEN_ACCEPT_F):
        self.assertEqual(self.enroll(code)["value"],"ENROLLED")
        reply=self.issue(code,session)
        self.assertTrue(reply.get("ok"),repr(reply))
        return reply["value"]

    def accept(self,token,code=real.GOOD,identity=APP,pid=PID,
               generation=GEN):
        return self.call({
            "op":"p1c9c_accept","digest":_sha(code),"auth_digest":token,
        },identity=identity,pid=pid,generation=generation)

    def receipt(self,token,code=real.GOOD,identity=SUP):
        return self.call({
            "op":"p1c9c_receipt","digest":_sha(code),
            "auth_digest":token,
        },identity=identity,pid=9001,generation=3741)

    def snapshot(self):
        return self.call({"op":"p1c9c_snapshot"},
                         identity=SUP,pid=9001,generation=3741)["value"]

    def dbrow(self,sql,params=()):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute(sql,params).fetchone()

    def mutate(self,sql,params=()):
        with closing(sqlite3.connect(self.path)) as db:
            db.execute(sql,params);db.commit()

    def status(self,code=real.GOOD):
        return self.dbrow(
            "SELECT status,accepted_by_user_id FROM couple_invites "
            "WHERE code_hash=?",(_sha(code),))

    def test_01_accept_commits_invite_two_users_couple_and_receipt(self):
        token=self.grant()
        result=self.accept(token)
        self.assertTrue(result["ok"])
        self.assertEqual(result["value"]["partner_a_id"],real.INVITER_M)
        self.assertEqual(result["value"]["partner_b_id"],real.ACCEPTOR_F)
        self.assertEqual(self.status(),("accepted",real.ACCEPTOR_F))
        self.assertEqual(self.snapshot()["accept_receipts"],1)
        self.assertEqual(self.snapshot()["linked_flags"],2)
        self.assertEqual(self.snapshot()["active_couples"],2)

    def test_02_replay_uses_exact_original_couple_id(self):
        token=self.grant()
        one=self.accept(token)
        two=self.accept(token)
        self.assertTrue(two["replayed"])
        self.assertEqual(one["value"],two["value"])
        self.assertEqual(self.snapshot()["accept_receipts"],1)

    def test_03_fault_after_invite_claim_rolls_back_all_four_tables(self):
        self._fault(real.FAIL_AFTER_INVITE,"FAULT_AFTER_INVITE_CLAIM")

    def test_04_fault_after_first_user_rolls_back_all_four_tables(self):
        self._fault(real.FAIL_AFTER_USER,"FAULT_AFTER_FIRST_USER")

    def test_05_fault_after_couple_insert_rolls_back_all_four_tables(self):
        self._fault(real.FAIL_AFTER_COUPLE,"FAULT_AFTER_COUPLE_INSERT")

    def _fault(self,code,error):
        grant=self.grant(code)
        before=self.snapshot()
        with self.assertRaisesRegex(Refused,error):
            self.accept(grant,code)
        self.assertEqual(self.snapshot(),before)
        self.assertEqual(self.status(code),("pending",None))
        with self.assertRaisesRegex(Refused,"CONSUMED_GRANT"):
            self.accept(grant,code)
        with self.assertRaisesRegex(Refused,"NO_COMMITTED_ACCEPT_RECEIPT"):
            self.receipt(grant,code)

    def test_06_second_concurrent_invite_for_same_user_is_denied(self):
        a=self.grant(real.RACE_ONE,real.TOKEN_RACE_F)
        b=self.grant(real.RACE_TWO,real.TOKEN_RACE_F)
        self.assertTrue(self.accept(a,real.RACE_ONE)["ok"])
        with self.assertRaisesRegex(Refused,"ALREADY_LINKED_FLAG"):
            self.accept(b,real.RACE_TWO)
        self.assertEqual(self.status(real.RACE_ONE)[0],"accepted")
        self.assertEqual(self.status(real.RACE_TWO)[0],"pending")
        self.assertEqual(self.snapshot()["accept_receipts"],1)

    def test_07_female_inviter_male_acceptor_has_male_partner_a(self):
        grant=self.grant(real.SWAP,real.TOKEN_ACCEPT_M)
        result=self.accept(grant,real.SWAP)["value"]
        self.assertEqual(result["partner_a_id"],real.ACCEPTOR_M)
        self.assertEqual(result["partner_b_id"],real.INVITER_F)

    def test_08_same_sex_pair_uses_inviter_partner_a(self):
        grant=self.grant(real.RACE_TWO,real.TOKEN_RACE_F)
        result=self.accept(grant,real.RACE_TWO)["value"]
        self.assertEqual(result["partner_a_id"],real.RACE_INVITER_F)
        self.assertEqual(result["partner_b_id"],real.RACE_ACCEPTOR_F)

    def test_09_expired_invite_denied_before_issue(self):
        self.enroll(real.EXPIRED)
        with self.assertRaisesRegex(Refused,"INVITE_EXPIRED_OR_UNAVAILABLE"):
            self.issue(real.EXPIRED)

    def test_10_self_acceptance_denied(self):
        self.enroll(real.SELF)
        with self.assertRaisesRegex(Refused,"SELF_INVITE_DENIED"):
            self.issue(real.SELF)

    def test_11_no_approval_for_unenrolled_worker(self):
        with self.assertRaisesRegex(Refused,"NO_UNAMBIGUOUS_WORKER_INTENT"):
            self.issue()

    def test_12_competing_enrolled_worker_intents_are_rejected(self):
        self.enroll(pid=PID)
        self.enroll(pid=PID+1)
        with self.assertRaisesRegex(Refused,"NO_UNAMBIGUOUS_WORKER_INTENT"):
            self.issue()

    def test_13_other_pid_cannot_use_valid_grant(self):
        token=self.grant()
        with self.assertRaisesRegex(Refused,"WORKER_OR_OPERATION_BINDING"):
            self.accept(token,pid=PID+1)
        self.assertEqual(self.accept(token)["value"]["status"],"active")

    def test_14_other_generation_cannot_use_valid_grant(self):
        token=self.grant()
        with self.assertRaisesRegex(Refused,"WORKER_OR_OPERATION_BINDING"):
            self.accept(token,generation=GEN+1)
        self.assertEqual(self.status(),("pending",None))

    def test_15_grant_is_strictly_target_bound(self):
        token=self.grant()
        with self.assertRaisesRegex(Refused,"WORKER_OR_OPERATION_BINDING"):
            self.accept(token,real.SWAP)
        self.assertTrue(self.accept(token)["ok"])

    def test_16_app_account_cannot_issue_token(self):
        self.enroll()
        with self.assertRaisesRegex(Refused,"ONLY_NATIVE_TRUSTED_SUPERVISOR"):
            self.call({"op":"p1c9c_issue","digest":_sha(real.GOOD),
                       "auth_digest":_sha(real.TOKEN_ACCEPT_F)})

    def test_17_untrusted_app_cannot_query_receipt(self):
        token=self.grant()
        self.accept(token)
        with self.assertRaisesRegex(Refused,"SUPERVISOR_ONLY_RECEIPT"):
            self.receipt(token,identity=APP)

    def test_18_wrong_target_receipt_denied(self):
        token=self.grant()
        self.accept(token)
        with self.assertRaisesRegex(Refused,"RECEIPT_OPERATION_TARGET_MISMATCH"):
            self.receipt(token,real.SWAP)

    def test_19_unknown_receipt_never_implies_success(self):
        with self.assertRaisesRegex(Refused,"NO_COMMITTED_ACCEPT_RECEIPT"):
            self.receipt("f"*64)

    def test_20_supervisor_can_read_receipt_during_lockout(self):
        token=self.grant()
        result=self.accept(token)
        self.s.mode="LOCKOUT"
        self.assertEqual(self.receipt(token)["value"],result["value"])
        with self.assertRaisesRegex(Refused,"FENCED_OR_LOCKOUT"):
            self.accept(token)

    def test_21_no_issue_under_lockout(self):
        self.enroll()
        self.s.mode="LOCKOUT"
        with self.assertRaisesRegex(Refused,"FENCED_OR_LOCKOUT"):
            self.issue()

    def test_22_reauth_session_revoked_between_issue_and_commit(self):
        token=self.grant()
        self.mutate(
            "UPDATE auth_sessions SET revoked_at=? WHERE token_hash=?",
            ("2026-01-01T00:00:00",_sha(real.TOKEN_ACCEPT_F)))
        with self.assertRaisesRegex(Refused,"AUTH_SESSION_NOT_LIVE"):
            self.accept(token)
        self.assertEqual(self.status(),("pending",None))
        self.assertEqual(self.snapshot()["accept_receipts"],0)

    def test_23_actor_becomes_linked_after_issue(self):
        token=self.grant()
        self.mutate("UPDATE users SET is_couple_linked=1 WHERE user_id=?",
                    (real.ACCEPTOR_F,))
        before=self.snapshot()
        with self.assertRaisesRegex(Refused,"ALREADY_LINKED_FLAG"):
            self.accept(token)
        self.assertEqual(self.snapshot(),before)

    def test_24_invite_expires_after_issue(self):
        token=self.grant()
        self.mutate(
            "UPDATE couple_invites SET expires_at='2000-01-01T00:00:00' "
            "WHERE code_hash=?",(_sha(real.GOOD),))
        with self.assertRaisesRegex(Refused,"NO_LIVE_PENDING_INVITE"):
            self.accept(token)
        self.assertEqual(self.snapshot()["accept_receipts"],0)

    def test_25_true_active_couple_cannot_accept_even_with_false_flag(self):
        token=self.grant()
        self.mutate(
            "INSERT INTO couples (couple_id,partner_a_id,partner_b_id,status) "
            "VALUES (?,?,?,'active')",
            ("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
             real.ACCEPTOR_F,real.RACE_INVITER_F))
        with self.assertRaisesRegex(Refused,"ALREADY_IN_ACTIVE_COUPLE"):
            self.accept(token)
        self.assertEqual(self.status(),("pending",None))

    def test_26_grant_expires_without_any_write(self):
        token=self.grant()
        self.s._grants[_sha(token)]["expires"]=time.monotonic()-1
        with self.assertRaisesRegex(Refused,"EXPIRED_GRANT"):
            self.accept(token)
        self.assertEqual(self.snapshot()["accept_receipts"],0)

    def test_27_extra_user_or_sql_field_never_allowed(self):
        token=self.grant()
        for extra in ({"user_id":real.ACCEPTOR_F},
                      {"sql":"DELETE FROM users"},{"role":"supervisor"}):
            with self.subTest(extra=next(iter(extra))):
                packet={"op":"p1c9c_accept","digest":_sha(real.GOOD),
                        "auth_digest":token,**extra}
                with self.assertRaisesRegex(Refused,"UNEXPECTED_IPC_FIELDS"):
                    self.call(packet)
        self.assertEqual(self.status(),("pending",None))

    def test_28_supervisor_cannot_redeem_app_grant(self):
        token=self.grant()
        with self.assertRaisesRegex(Refused,"KERNEL_APP_PID_GENERATION"):
            self.accept(token,identity=SUP)

    def test_29_corrupted_receipt_fails_closed(self):
        token=self.grant()
        self.accept(token)
        self.mutate(
            "UPDATE durable_accept_receipts SET worker_generation=0")
        with self.assertRaisesRegex(Refused,"RECEIPT_PRINCIPAL_MISMATCH"):
            self.accept(token)
        self.assertEqual(self.snapshot()["accept_receipts"],1)

    def test_30_no_old_revoke_grant_can_be_used_to_accept(self):
        # Cross-operation grant from P1C9B must fail OP binding.
        legacy_code="ABCDEFGHJKLM"
        self.call({"op":"p1c9a_enroll","digest":_sha(legacy_code)})
        old=self.call({
            "op":"p1c9a_issue","digest":_sha(legacy_code),
            "auth_digest":_sha("A"*43),
        },identity=SUP,pid=9001,generation=3741)
        self.assertTrue(old.get("ok"))
        with self.assertRaisesRegex(Refused,"WORKER_OR_OPERATION_BINDING"):
            self.accept(old["value"],code=legacy_code)
        self.assertEqual(self.snapshot()["accept_receipts"],0)

if __name__=="__main__":
    unittest.main()
