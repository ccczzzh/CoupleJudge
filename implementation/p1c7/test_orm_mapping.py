"""P1C-7 exact real SQLAlchemy query recognizer: unknown ORM must fail closed.

No database or service is opened. The actual pinned Main model classes and
route-generated SQLAlchemy expressions are passed to the typed recognizer.
"""
from __future__ import annotations
import sys
from pathlib import Path
import unittest
from uuid import UUID

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"backend"))
sys.path.insert(0,str(ROOT/"implementation"/"p1c6"))
sys.path.insert(0,str(HERE))
from sqlalchemy import select,or_
from app.models import AuthSession,User,Couple
from orm_adapter import _match_auth,_match_couple,UnsupportedRemoteORM

UID=UUID("11111111-1111-4111-8111-111111111111")
HASH="a"*64

class OriginalSQLAlchemyAST(unittest.TestCase):
    def test_01_original_session_hash_lookup(self):
        s=select(AuthSession).where(AuthSession.token_hash==HASH)
        self.assertEqual(_match_auth(s),HASH)
    def test_02_cannot_resolve_general_select(self):
        with self.assertRaises(UnsupportedRemoteORM):
            _match_auth(select(User))
    def test_03_cannot_query_other_auth_column(self):
        with self.assertRaises(UnsupportedRemoteORM):
            _match_auth(select(AuthSession).where(AuthSession.user_id==UID))
    def test_04_cannot_apply_unrecognized_auth_operator(self):
        with self.assertRaises(UnsupportedRemoteORM):
            _match_auth(select(AuthSession).where(AuthSession.token_hash!=HASH))
    def test_05_original_active_couple_lookup(self):
        sql=select(Couple).where(
            Couple.status=="active",
            or_(Couple.partner_a_id==UID,Couple.partner_b_id==UID)).limit(1)
        self.assertEqual(_match_couple(sql),UID)
    def test_06_cannot_query_paused_relationship(self):
        sql=select(Couple).where(
            Couple.status=="paused",
            or_(Couple.partner_a_id==UID,Couple.partner_b_id==UID)).limit(1)
        with self.assertRaises(UnsupportedRemoteORM):_match_couple(sql)
    def test_07_cannot_lookup_other_actor(self):
        other=UUID("22222222-2222-4222-8222-222222222222")
        sql=select(Couple).where(
            Couple.status=="active",
            or_(Couple.partner_a_id==UID,Couple.partner_b_id==other)).limit(1)
        with self.assertRaises(UnsupportedRemoteORM):_match_couple(sql)
    def test_08_limit_is_mandatory(self):
        sql=select(Couple).where(
            Couple.status=="active",
            or_(Couple.partner_a_id==UID,Couple.partner_b_id==UID))
        with self.assertRaises(UnsupportedRemoteORM):_match_couple(sql)
    def test_09_cannot_lookup_different_relationship(self):
        with self.assertRaises(UnsupportedRemoteORM):
            _match_couple(select(User))
    def test_10_no_unbounded_couple_query(self):
        sql=select(Couple).where(
            Couple.status=="active",
            or_(Couple.partner_a_id==UID,Couple.partner_b_id==UID)).limit(2)
        with self.assertRaises(UnsupportedRemoteORM):_match_couple(sql)
    def test_11_other_sql_boolean_shape_denied(self):
        sql=select(Couple).where(Couple.partner_a_id==UID).limit(1)
        with self.assertRaises(UnsupportedRemoteORM):_match_couple(sql)
    def test_12_couple_query_cannot_use_wrong_column(self):
        sql=select(Couple).where(
            Couple.status=="active",
            or_(Couple.couple_id==UID,Couple.partner_b_id==UID)).limit(1)
        with self.assertRaises(UnsupportedRemoteORM):_match_couple(sql)

if __name__=="__main__":unittest.main()
