"""P1C-9A unit abuse checks for the ACTUAL grant dispatch code.

A small disposable SQLite fixture and fake OS peer values isolate policy
from native transport. The cross-account GitHub Actions lab separately
tests real Windows SID/PID and Linux UID/PID SO_PEERCRED observations.
"""
from __future__ import annotations

from contextlib import closing
import importlib.util
from pathlib import Path
import sqlite3
import sys
import tempfile
import time
import types
import unittest

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"implementation"/"p1c6"))
sys.path.insert(0,str(HERE))

# Load the pinned real P1C8 service under its TEMP-only alias; its
# legacy fixture base is inert in this unit test (no OS service boot).
parent=types.ModuleType("p1c7_base_server")
class Refused(RuntimeError):
    pass
parent.Refused=Refused
parent.RouteFixtureService=type("NoNativeService",(object,),{})
sys.modules["p1c7_base_server"]=parent
spec=importlib.util.spec_from_file_location(
    "p1c8_base_server",ROOT/"implementation"/"p1c8"/"service_server.py")
if spec is None or spec.loader is None:
    raise RuntimeError("P1C9A_MISSING_PINNED_P1C8_SERVICE")
base=importlib.util.module_from_spec(spec)
sys.modules["p1c8_base_server"]=base
spec.loader.exec_module(base)
from service_server import WorkerBoundGrantService, _sha, Refused

OWNER="11111111-1111-4111-8111-111111111111"
OTHER="22222222-2222-4222-8222-222222222222"
GOOD="ABCDEFGHJKLM"
RACE="HJKLMNPQRSTU"
FAIL="WXYZ23456789"
APP=4211
SUP=4511
PID=8001
GEN=92713
TOKEN="A"*43
OTHER_TOKEN="B"*43


class GrantContract(unittest.TestCase):
    def setUp(self):
        ctx=tempfile.TemporaryDirectory(prefix="BTWN_P1C9A_UNIT_")
        self.addCleanup(ctx.cleanup)
        dbpath=Path(ctx.name)/"SYNTHETIC_GRANTS_ONLY.sqlite3"
        with closing(sqlite3.connect(dbpath)) as db:
            db.execute("CREATE TABLE users (user_id TEXT PRIMARY KEY)")
            db.execute("CREATE TABLE auth_sessions (token_hash TEXT PRIMARY KEY,"
                       "user_id TEXT NOT NULL, expires_at TEXT, revoked_at TEXT)")
            db.execute("CREATE TABLE couple_invites (code_hash TEXT PRIMARY KEY,"
                       "inviter_user_id TEXT NOT NULL,status TEXT NOT NULL)")
            db.executemany("INSERT INTO users VALUES (?)",[(OWNER,),(OTHER,)])
            db.executemany("INSERT INTO auth_sessions VALUES (?,?,?,?)",[
                (_sha(TOKEN),OWNER,"2099-01-01T00:00:00",None),
                (_sha(OTHER_TOKEN),OTHER,"2099-01-01T00:00:00",None),
                (_sha("D"*43),OWNER,"2000-01-01T00:00:00",None),
                (_sha("E"*43),OWNER,"2099-01-01T00:00:00",
                 "2026-01-01T00:00:00"),
            ])
            db.executemany("INSERT INTO couple_invites VALUES (?,?,?)",[
                (_sha(GOOD),OWNER,"pending"),(_sha(RACE),OWNER,"pending"),
                (_sha(FAIL),OWNER,"pending"),
            ])
            db.commit()
        s=WorkerBoundGrantService.__new__(WorkerBoundGrantService)
        s.db=dbpath
        s.app_id=APP
        s.supervisor_id=SUP
        s.mode="OPEN"
        s._pending={}
        s._grants={}
        s._consumed=set()
        self.s=s
        self.path=dbpath

    def dispatch(self,packet,identity=APP,pid=PID,generation=GEN):
        return self.s.dispatch(identity,pid,packet,generation)

    def enroll(self,code=GOOD,pid=PID,generation=GEN):
        return self.dispatch({"op":"p1c9a_enroll","digest":_sha(code)},
                             pid=pid,generation=generation)

    def issue(self,code=GOOD,token=TOKEN,short=False):
        return self.dispatch({
            "op":"p1c9a_issue_short" if short else "p1c9a_issue",
            "digest":_sha(code),"auth_digest":_sha(token),
        },identity=SUP,pid=9001,generation=3741)

    def grant(self,code=GOOD):
        self.enroll(code)
        result=self.issue(code)
        self.assertTrue(result["ok"])
        return result["value"]

    def use(self,token,code=GOOD,pid=PID,generation=GEN,identity=APP):
        return self.dispatch({
            "op":"p1c9a_redeem","digest":_sha(code),
            "auth_digest":token,
        },identity=identity,pid=pid,generation=generation)

    def invite_status(self,code=GOOD):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT status FROM couple_invites WHERE code_hash=?",
                              (_sha(code),)).fetchone()[0]

    def test_01_valid_single_commit(self):
        token=self.grant()
        self.assertEqual(self.use(token),{"ok":True,"value":"REVOKED"})
        self.assertEqual(self.invite_status(),"revoked")

    def test_02_replay_denied(self):
        token=self.grant()
        self.use(token)
        with self.assertRaisesRegex(Refused,"UNKNOWN_OR_USED"):
            self.use(token)

    def test_03_app_cannot_mint(self):
        self.enroll()
        with self.assertRaisesRegex(Refused,"ONLY_NATIVE_TRUSTED_SUPERVISOR"):
            self.dispatch({"op":"p1c9a_issue","digest":_sha(GOOD),
                           "auth_digest":_sha(TOKEN)})

    def test_04_app_cannot_use_legacy_session_hash_write(self):
        with self.assertRaisesRegex(Refused,"NO_LEGACY_BEARER_ONLY_WRITE"):
            self.dispatch({"op":"revoke_invite_atomic","digest":_sha(GOOD),
                           "auth_digest":_sha(TOKEN)})

    def test_05_other_user_cannot_be_approved(self):
        self.enroll()
        with self.assertRaisesRegex(Refused,"NOT_PENDING_INVITER"):
            self.issue(token=OTHER_TOKEN)

    def test_06_expired_and_revoked_sessions_deny_issue(self):
        for token in ("D"*43,"E"*43):
            with self.subTest(token=token[0]):
                self.setUp()
                self.enroll()
                with self.assertRaisesRegex(Refused,"AUTH_SESSION_NOT_LIVE"):
                    self.issue(token=token)

    def test_07_unenrolled_target_denied(self):
        with self.assertRaisesRegex(Refused,"NO_UNAMBIGUOUS_LIVE_WORKER_INTENT"):
            self.issue()

    def test_08_other_pid_denied_without_consuming(self):
        grant=self.grant()
        with self.assertRaisesRegex(Refused,"WORKER_OR_TARGET_BINDING_MISMATCH"):
            self.use(grant,pid=PID+1)
        self.assertEqual(self.use(grant)["value"],"REVOKED")

    def test_09_other_generation_denied_without_consuming(self):
        grant=self.grant()
        with self.assertRaisesRegex(Refused,"WORKER_OR_TARGET_BINDING_MISMATCH"):
            self.use(grant,generation=GEN+1)
        self.assertEqual(self.use(grant)["value"],"REVOKED")

    def test_10_wrong_target_denied_without_consuming(self):
        grant=self.grant()
        with self.assertRaisesRegex(Refused,"WORKER_OR_TARGET_BINDING_MISMATCH"):
            self.use(grant,code=RACE)
        self.assertEqual(self.use(grant)["value"],"REVOKED")

    def test_11_expired_grant_denied_and_consumed(self):
        grant=self.grant()
        self.s._grants[_sha(grant)]["expires"]=time.monotonic()-1
        with self.assertRaisesRegex(Refused,"CAPABILITY_EXPIRED"):
            self.use(grant)
        with self.assertRaisesRegex(Refused,"UNKNOWN_OR_USED"):
            self.use(grant)
        self.assertEqual(self.invite_status(),"pending")

    def test_12_token_forgery_denied(self):
        self.grant()
        with self.assertRaisesRegex(Refused,"UNKNOWN_OR_USED"):
            self.use("0"*64)
        self.assertEqual(self.invite_status(),"pending")

    def test_13_duplicate_enrollment_denied(self):
        self.enroll()
        with self.assertRaisesRegex(Refused,"ENROLL_REPLAY_OR_LIMIT"):
            self.enroll()

    def test_14_ambiguous_two_worker_enroll_denied(self):
        self.enroll(pid=PID)
        self.enroll(pid=PID+1)
        with self.assertRaisesRegex(Refused,"NO_UNAMBIGUOUS_LIVE_WORKER_INTENT"):
            self.issue()

    def test_15_service_fence_invalidates_grant(self):
        token=self.grant()
        self.s.mode="FENCED"
        with self.assertRaisesRegex(Refused,"FENCED_OR_LOCKOUT"):
            self.use(token)
        self.assertEqual(self.invite_status(),"pending")

    def test_16_wrong_os_identity_denied(self):
        token=self.grant()
        with self.assertRaisesRegex(Refused,"KERNEL_APP_PID_GENERATION_REQUIRED"):
            self.use(token,identity=SUP)

    def test_17_zero_generation_denied(self):
        token=self.grant()
        with self.assertRaisesRegex(Refused,"KERNEL_APP_PID_GENERATION_REQUIRED"):
            self.use(token,generation=0)

    def test_18_precommit_rollback_and_grant_consumption(self):
        token=self.grant(code=FAIL)
        with self.assertRaisesRegex(Refused,"PRECOMMIT_FAILURE"):
            self.use(token,code=FAIL)
        self.assertEqual(self.invite_status(FAIL),"pending")
        with self.assertRaisesRegex(Refused,"UNKNOWN_OR_USED"):
            self.use(token,code=FAIL)

    def test_19_session_revocation_between_issue_and_use_denied(self):
        token=self.grant()
        with closing(sqlite3.connect(self.path)) as db:
            db.execute("UPDATE auth_sessions SET revoked_at=? WHERE token_hash=?",
                       ("2026-01-01T00:00:00",_sha(TOKEN)))
            db.commit()
        with self.assertRaisesRegex(Refused,"AUTH_SESSION_NOT_LIVE"):
            self.use(token)
        self.assertEqual(self.invite_status(),"pending")

    def test_20_unknown_ipc_fields_fail_closed(self):
        token=self.grant()
        for extra in ({"role":"supervisor"},{"sql":"DROP TABLE users"},
                      {"user_id":OWNER}):
            with self.subTest(extra=next(iter(extra))):
                payload={"op":"p1c9a_redeem","digest":_sha(GOOD),
                         "auth_digest":token,**extra}
                with self.assertRaisesRegex(Refused,"UNEXPECTED_IPC_FIELDS"):
                    self.dispatch(payload)
        self.assertEqual(self.invite_status(),"pending")

    def test_21_supervisor_cannot_redeem(self):
        token=self.grant()
        with self.assertRaisesRegex(Refused,"KERNEL_APP_PID_GENERATION_REQUIRED"):
            self.use(token,identity=SUP)

    def test_22_no_app_access_to_grant_status(self):
        with self.assertRaisesRegex(Refused,"ONLY_NATIVE_TRUSTED_SUPERVISOR"):
            self.dispatch({"op":"p1c9a_grant_status"})

    def test_23_valid_credentials_do_not_bypass_lockout(self):
        self.enroll()
        self.s.mode="LOCKOUT"
        with self.assertRaisesRegex(Refused,"FENCED_OR_LOCKOUT"):
            self.issue()

    def test_24_issue_requires_exact_fields(self):
        self.enroll()
        with self.assertRaisesRegex(Refused,"UNEXPECTED_IPC_FIELDS"):
            self.dispatch({"op":"p1c9a_issue","digest":_sha(GOOD),
                           "auth_digest":_sha(TOKEN),
                           "user_id":OWNER},identity=SUP)

if __name__=="__main__":
    unittest.main()
