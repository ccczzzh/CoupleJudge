"""P1C-8 original Main SQLAlchemy AST allowlist and staged transaction tests.

No SQLite, OS account, production engine, or external state is opened here.
"""
from __future__ import annotations

from pathlib import Path
import sys
import unittest
from uuid import UUID

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "implementation" / "p1c6"))
sys.path.insert(0, str(ROOT / "implementation" / "p1c7"))
sys.path.insert(0, str(HERE))

from sqlalchemy import select
from app.models import CoupleInvite, Couple, User
from orm_adapter import _match_invite, UnsupportedRemoteORM, _OneWriteTransaction

HASH = "a" * 64
UID = UUID("11111111-1111-4111-8111-111111111111")


class MainInviteAST(unittest.TestCase):
    def test_01_original_invite_lookup_recognized(self):
        statement = select(CoupleInvite).where(CoupleInvite.code_hash == HASH)
        self.assertEqual(_match_invite(statement), HASH)

    def test_02_generic_user_query_rejected(self):
        with self.assertRaises(UnsupportedRemoteORM):
            _match_invite(select(User))

    def test_03_couple_entity_rejected(self):
        with self.assertRaises(UnsupportedRemoteORM):
            _match_invite(select(Couple))

    def test_04_wrong_invite_field_rejected(self):
        with self.assertRaises(UnsupportedRemoteORM):
            _match_invite(select(CoupleInvite).where(
                CoupleInvite.inviter_user_id == UID))

    def test_05_non_equal_operator_rejected(self):
        with self.assertRaises(UnsupportedRemoteORM):
            _match_invite(select(CoupleInvite).where(
                CoupleInvite.code_hash != HASH))

    def test_06_additional_predicate_rejected(self):
        with self.assertRaises(UnsupportedRemoteORM):
            _match_invite(select(CoupleInvite).where(
                CoupleInvite.code_hash == HASH,
                CoupleInvite.status == "pending"))

    def test_07_wrong_digest_rejected(self):
        for value in ("short", "Z" * 64, "A" * 64):
            with self.subTest(value=value), self.assertRaises(
                    UnsupportedRemoteORM):
                _match_invite(select(CoupleInvite).where(
                    CoupleInvite.code_hash == value))

    def test_08_unbounded_invite_limit_not_a_real_main_shape(self):
        with self.assertRaises(UnsupportedRemoteORM):
            _match_invite(select(CoupleInvite).where(
                CoupleInvite.code_hash == HASH).limit(1))

    def test_09_unknown_join_rejected(self):
        with self.assertRaises(UnsupportedRemoteORM):
            _match_invite(select(CoupleInvite).join(
                User, CoupleInvite.inviter_user_id == User.user_id
            ).where(CoupleInvite.code_hash == HASH))

    def test_10_nested_begin_denied(self):
        class Stub:
            closed = False
            role = "api"
            _tx_active = True
            events = []
        with self.assertRaises(UnsupportedRemoteORM):
            _OneWriteTransaction(Stub()).__enter__()


if __name__ == "__main__":
    unittest.main()
