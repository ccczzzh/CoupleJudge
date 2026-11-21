"""P1C-8C unit-level service-owned identity and atomicity abuse cases.

Purely disposable temp SQLite, not the real native service. The native
Windows/Ubuntu integration separately exercises the OS kernel peer checks.
A stub base is used ONLY to load the P1C-8 service's real dispatch code
without instantiating the privileged OS-account transport in unit tests.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import sqlite3
from pathlib import Path
import sys
import tempfile
import types
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "implementation" / "p1c6"))
sys.path.insert(0, str(HERE))

_base = types.ModuleType("p1c7_base_server")
class _FixtureBase:
    pass
class _Denied(RuntimeError):
    pass
_base.RouteFixtureService = _FixtureBase
_base.Refused = _Denied
sys.modules["p1c7_base_server"] = _base

from service_server import (AtomicInviteService, Refused, _digest, _sha,
                            VALID_CODE, FAIL_CODE, RACE_CODE, INVITER, OTHER,
                            OTHER_TOKEN, EXPIRED_TOKEN, REVOKED_TOKEN)

OWNER_TOKEN = "A" * 43
APP_ID = 27181
SUP_ID = 27182


class AtomicServiceAuth(unittest.TestCase):
    def setUp(self):
        ctx = tempfile.TemporaryDirectory(prefix="BTWN_P1C8C_UNIT_")
        self.addCleanup(ctx.cleanup)
        self.db = Path(ctx.name) / "DISPOSABLE_ONLY.sqlite3"
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("CREATE TABLE users (user_id TEXT PRIMARY KEY)")
            db.execute("CREATE TABLE auth_sessions ("
                       "token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL,"
                       "expires_at TEXT NOT NULL, revoked_at TEXT)")
            db.execute("CREATE TABLE couple_invites ("
                       "code_hash TEXT PRIMARY KEY, inviter_user_id TEXT NOT NULL,"
                       "status TEXT NOT NULL)")
            db.executemany("INSERT INTO users VALUES (?)",
                           [(INVITER,), (OTHER,)])
            db.executemany("INSERT INTO auth_sessions VALUES (?,?,?,?)", [
                (_sha(OWNER_TOKEN), INVITER, "2099-01-01T00:00:00", None),
                (_sha(OTHER_TOKEN), OTHER, "2099-01-01T00:00:00", None),
                (_sha(EXPIRED_TOKEN), INVITER, "2000-01-01T00:00:00", None),
                (_sha(REVOKED_TOKEN), INVITER, "2099-01-01T00:00:00",
                 "2026-01-01T00:00:00"),
            ])
            db.executemany("INSERT INTO couple_invites VALUES (?,?,?)", [
                (_sha(VALID_CODE), INVITER, "pending"),
                (_sha(FAIL_CODE), INVITER, "pending"),
                (_sha(RACE_CODE), INVITER, "pending"),
            ])
            db.commit()
        # Skip privileged service initialization. Every mutation still runs
        # through the exact real P1C-8 AtomicInviteService.dispatch() code.
        service = AtomicInviteService.__new__(AtomicInviteService)
        service.db = self.db
        service.app_id = APP_ID
        service.supervisor_id = SUP_ID
        service.mode = "OPEN"
        self.service = service

    def packet(self, code=RACE_CODE, token=OWNER_TOKEN):
        return {"op": "revoke_invite_atomic",
                "digest": _sha(code), "auth_digest": _sha(token)}

    def dispatch(self, packet=None, *, identity=APP_ID, pid=101,
                 generation=123456):
        return self.service.dispatch(
            identity, pid, self.packet() if packet is None else packet,
            generation)

    def status(self, code=RACE_CODE):
        with closing(sqlite3.connect(self.db)) as db:
            return db.execute(
                "SELECT status FROM couple_invites WHERE code_hash=?",
                (_sha(code),)).fetchone()[0]

    def test_01_live_owner_can_commit(self):
        self.assertEqual(self.dispatch()["value"], "REVOKED")
        self.assertEqual(self.status(), "revoked")

    def test_02_other_user_session_denied(self):
        with self.assertRaisesRegex(Refused, "OWNER_MISMATCH"):
            self.dispatch(self.packet(token=OTHER_TOKEN))
        self.assertEqual(self.status(), "pending")

    def test_03_forged_user_id_without_auth_denied(self):
        with self.assertRaises(Refused):
            self.dispatch({"op": "revoke_invite_atomic",
                           "digest": _sha(RACE_CODE), "user_id": INVITER})
        self.assertEqual(self.status(), "pending")

    def test_04_forged_owner_uuid_with_valid_other_session_denied(self):
        packet = self.packet(token=OTHER_TOKEN)
        packet["user_id"] = INVITER
        with self.assertRaises(Refused):
            self.dispatch(packet)
        self.assertEqual(self.status(), "pending")

    def test_05_expired_token_denied(self):
        with self.assertRaisesRegex(Refused, "AUTH_SESSION_NOT_LIVE"):
            self.dispatch(self.packet(token=EXPIRED_TOKEN))
        self.assertEqual(self.status(), "pending")

    def test_06_revoked_token_denied(self):
        with self.assertRaisesRegex(Refused, "AUTH_SESSION_NOT_LIVE"):
            self.dispatch(self.packet(token=REVOKED_TOKEN))
        self.assertEqual(self.status(), "pending")

    def test_07_unknown_token_denied(self):
        with self.assertRaisesRegex(Refused, "AUTH_SESSION_NOT_LIVE"):
            self.dispatch(self.packet(token="C" * 43))
        self.assertEqual(self.status(), "pending")

    def test_08_session_for_nonexistent_user_denied(self):
        with closing(sqlite3.connect(self.db)) as db:
            db.execute("INSERT INTO auth_sessions VALUES (?,?,?,NULL)", (
                _sha("F" * 43),
                "44444444-4444-4444-8444-444444444444",
                "2099-01-01T00:00:00"))
            db.commit()
        with self.assertRaisesRegex(Refused, "AUTH_SESSION_NOT_LIVE"):
            self.dispatch(self.packet(token="F" * 43))
        self.assertEqual(self.status(), "pending")

    def test_09_extra_sql_field_denied(self):
        packet = self.packet()
        packet["sql"] = "UPDATE users SET user_id=user_id"
        with self.assertRaises(Refused):
            self.dispatch(packet)
        self.assertEqual(self.status(), "pending")

    def test_10_extra_role_denied(self):
        packet = self.packet()
        packet["role"] = "supervisor"
        with self.assertRaises(Refused):
            self.dispatch(packet)
        self.assertEqual(self.status(), "pending")

    def test_11_wrong_hash_format_denied(self):
        for bad in ("short", "Z" * 64, "A" * 64, None, 9):
            with self.subTest(bad=bad), self.assertRaises(Refused):
                packet = self.packet()
                packet["auth_digest"] = bad
                self.dispatch(packet)
        self.assertEqual(self.status(), "pending")

    def test_12_supervisor_cannot_write_as_app(self):
        with self.assertRaises(Refused):
            self.dispatch(identity=SUP_ID)
        self.assertEqual(self.status(), "pending")

    def test_13_bad_process_generation_denied(self):
        with self.assertRaises(Refused):
            self.dispatch(generation=0)
        self.assertEqual(self.status(), "pending")

    def test_14_fenced_service_denies_write(self):
        self.service.mode = "FENCED"
        with self.assertRaises(Refused):
            self.dispatch()
        self.assertEqual(self.status(), "pending")

    def test_15_transaction_rolls_back_after_update(self):
        with self.assertRaisesRegex(Refused, "PRECOMMIT_FAILURE"):
            self.dispatch(self.packet(code=FAIL_CODE))
        self.assertEqual(self.status(FAIL_CODE), "pending")

    def test_16_second_commit_rejected(self):
        self.dispatch()
        with self.assertRaisesRegex(Refused, "ALREADY_FINISHED"):
            self.dispatch()
        self.assertEqual(self.status(), "revoked")

    def test_17_same_invite_concurrent_one_winner(self):
        def attempt():
            try:
                return self.dispatch()["value"]
            except Refused:
                return "DENIED"
        with ThreadPoolExecutor(max_workers=2) as pool:
            result = list(pool.map(lambda _: attempt(), range(2)))
        self.assertEqual(sorted(result), ["DENIED", "REVOKED"])
        self.assertEqual(self.status(), "revoked")

    def test_18_missing_auth_digest_denied(self):
        with self.assertRaises(Refused):
            self.dispatch({"op": "revoke_invite_atomic",
                           "digest": _sha(RACE_CODE)})
        self.assertEqual(self.status(), "pending")

    def test_19_invalid_invite_hash_denied(self):
        packet = self.packet()
        packet["digest"] = "bad"
        with self.assertRaises(Refused):
            self.dispatch(packet)

    def test_20_wrong_ipc_op_denied_by_packet_contract(self):
        with self.assertRaises(Refused):
            _digest({"op": "revoke_invite_atomic",
                     "digest": _sha(RACE_CODE), "auth_digest": _sha(OWNER_TOKEN),
                     "user_id": INVITER}, "revoke_invite_atomic")


if __name__ == "__main__":
    unittest.main()
