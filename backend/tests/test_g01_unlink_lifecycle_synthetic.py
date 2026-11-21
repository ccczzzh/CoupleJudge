"""G01 lifecycle regression probes, entirely synthetic in-memory SQLite.

No network, migration, production FastAPI router, real user database, or files.
Tests call the already-written couple_unlink service under its documented
outer transaction / BEGIN IMMEDIATE contract. Do not enable any endpoints.
"""
from datetime import datetime, timedelta
from uuid import uuid4
import unittest

from fastapi import HTTPException
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import (
    Base, Couple, CoupleLifecycleEvent, CoupleOperationIdempotency,
    CoupleUnlinkRequest, CurrentCoupleMembership, Decision, User,
)
from app.services.couple_access import (
    G01MembershipConflict, G01RelationshipUnavailable,
    lock_g01_sqlite_transaction,
)
from app.services.couple_business_write import require_g01_business_write
from app.services.couple_unlink import (
    G01Conflict, cancel_unlink_request, create_unlink_request,
    read_pending_unlink_request, respond_unlink_request, safety_exit,
)


class G01UnlinkLifecycleSyntheticTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite://",
            poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )

        @event.listens_for(self.engine, "connect")
        def foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

        # Synthetic model-based schema ONLY; the disabled 0009 draft is not run.
        Base.metadata.create_all(self.engine)
        self.now = datetime(2026, 11, 19, 12, 0, 0)
        with Session(self.engine) as db:
            with db.begin():
                alice = User(user_name="Synthetic A", is_couple_linked=True)
                bob = User(user_name="Synthetic B", is_couple_linked=True)
                outsider = User(user_name="Synthetic outsider", is_couple_linked=False)
                db.add_all((alice, bob, outsider))
                db.flush()
                couple = Couple(
                    partner_a_id=alice.user_id,
                    partner_b_id=bob.user_id,
                    status="active",
                )
                db.add(couple)
                db.flush()
                self.a, self.b, self.outsider = alice.user_id, bob.user_id, outsider.user_id
                self.cid = couple.couple_id
                db.add_all((
                    CurrentCoupleMembership(
                        user_id=self.a, couple_id=self.cid,
                        side="A", created_at=self.now,
                    ),
                    CurrentCoupleMembership(
                        user_id=self.b, couple_id=self.cid,
                        side="B", created_at=self.now,
                    ),
                ))

    def tearDown(self):
        self.engine.dispose()

    def execute(self, function, **kwargs):
        """Invoke one service operation with the required first-operation lock."""
        with Session(self.engine) as db:
            with db.begin():
                lock_g01_sqlite_transaction(db)
                return function(db, **kwargs)

    def request(self, *, actor=None, key=None, when=None):
        return self.execute(
            create_unlink_request,
            actor=self.a if actor is None else actor,
            idempotency_key=key or "CREATE_" + "a" * 28,
            confirm=True,
            now=when or self.now,
        )

    def respond(self, request_id, action="accept", *, actor=None, key=None, when=None):
        return self.execute(
            respond_unlink_request,
            actor=self.b if actor is None else actor,
            request_id=request_id, action=action,
            confirm=(action == "accept"),
            idempotency_key=key or "RESPOND_" + "b" * 28,
            now=when or self.now + timedelta(minutes=1),
        )

    def cancel(self, request_id, *, actor=None, key=None):
        return self.execute(
            cancel_unlink_request,
            actor=self.a if actor is None else actor,
            request_id=request_id,
            idempotency_key=key or "CANCEL_" + "c" * 28,
            now=self.now + timedelta(minutes=1),
        )

    def exit(self, *, actor=None, key=None):
        return self.execute(
            safety_exit,
            actor=self.a if actor is None else actor,
            idempotency_key=key or "SAFETY_" + "d" * 28,
            confirm=True,
            now=self.now + timedelta(minutes=2),
        )

    def snapshot(self):
        with Session(self.engine) as db:
            couple = db.get(Couple, self.cid)
            users = {user.user_id: user.is_couple_linked for user in
                     db.scalars(select(User)).all()}
            memberships = db.scalars(select(CurrentCoupleMembership)).all()
            requests = db.scalars(select(CoupleUnlinkRequest)).all()
            events = db.scalars(select(CoupleLifecycleEvent)).all()
            ledger = db.scalars(select(CoupleOperationIdempotency)).all()
            return {
                "status": couple.status,
                "version": couple.version,
                "unlinked_at": couple.unlinked_at,
                "method": couple.unlink_method,
                "users": users,
                "memberships": [(r.user_id, r.couple_id, r.side) for r in memberships],
                "requests": [(r.request_id, r.status, r.pending_slot) for r in requests],
                "events": [r.event_type for r in events],
                "ledger_count": len(ledger),
            }

    def assert_original_pair_active(self):
        snap = self.snapshot()
        self.assertEqual(snap["status"], "active")
        self.assertEqual(len(snap["memberships"]), 2)
        self.assertTrue(snap["users"][self.a])
        self.assertTrue(snap["users"][self.b])

    def assert_unlinked(self, method):
        snap = self.snapshot()
        self.assertEqual(snap["status"], "unlinked")
        self.assertEqual(snap["version"], 1)
        self.assertEqual(snap["method"], method)
        self.assertIsNotNone(snap["unlinked_at"])
        self.assertEqual(snap["memberships"], [])
        self.assertFalse(snap["users"][self.a])
        self.assertFalse(snap["users"][self.b])

    def test_create_is_pending_and_does_not_unlink(self):
        result = self.request()
        self.assertEqual(result.status, "pending")
        self.assertIsNotNone(result.request_id)
        self.assertEqual(result.expires_at, self.now + timedelta(hours=72))
        self.assertEqual(self.snapshot()["requests"][0][1:], ("pending", 1))
        self.assert_original_pair_active()

    def test_request_replay_is_idempotent(self):
        a = self.request()
        b = self.request()
        self.assertTrue(b.replayed)
        self.assertEqual(a.request_id, b.request_id)
        self.assertEqual(len(self.snapshot()["requests"]), 1)

    def test_second_live_pending_request_is_rejected(self):
        self.request()
        with self.assertRaises(G01Conflict):
            self.request(key="OTHER_" + "a" * 28)
        self.assertEqual(len(self.snapshot()["requests"]), 1)

    def test_accept_unlinks_both_members_atomically(self):
        pending = self.request()
        result = self.respond(pending.request_id)
        self.assertEqual((result.status, result.method), ("unlinked", "mutual"))
        self.assert_unlinked("mutual")
        snap = self.snapshot()
        self.assertEqual(snap["requests"][0][1:], ("accepted", None))
        self.assertCountEqual(snap["events"], ["unlink_requested", "unlink_accepted"])

    def test_accept_replay_after_unlink_is_minimal_and_idempotent(self):
        pending = self.request()
        self.respond(pending.request_id)
        replay = self.respond(pending.request_id)
        self.assertTrue(replay.replayed)
        self.assertEqual(replay.status, "unlinked")
        self.assertEqual(self.snapshot()["ledger_count"], 2)
        self.assert_unlinked("mutual")

    def test_wrong_actor_cannot_accept_request(self):
        pending = self.request()
        with self.assertRaises(G01RelationshipUnavailable):
            self.respond(pending.request_id, actor=self.a)
        self.assert_original_pair_active()

    def test_outsider_cannot_create_request(self):
        with self.assertRaises(G01RelationshipUnavailable):
            self.request(actor=self.outsider)
        self.assertEqual(self.snapshot()["requests"], [])

    def test_reject_does_not_unlink_and_frees_pending_slot(self):
        pending = self.request()
        result = self.respond(pending.request_id, action="reject")
        self.assertEqual(result.status, "rejected")
        self.assertEqual(self.snapshot()["requests"][0][1:], ("rejected", None))
        self.assert_original_pair_active()
        self.request(key="NEW_" + "e" * 28)
        self.assertEqual(len(self.snapshot()["requests"]), 2)

    def test_cancel_requires_original_requester(self):
        pending = self.request()
        with self.assertRaises(G01RelationshipUnavailable):
            self.cancel(pending.request_id, actor=self.b)
        self.assertEqual(self.snapshot()["requests"][0][1], "pending")
        self.cancel(pending.request_id)
        self.assertEqual(self.snapshot()["requests"][0][1:], ("cancelled", None))
        self.assert_original_pair_active()

    def test_expired_request_cannot_be_accepted(self):
        pending = self.request()
        with self.assertRaises(G01Conflict):
            self.respond(pending.request_id, when=self.now + timedelta(hours=72))
        self.assert_original_pair_active()
        self.assertEqual(self.snapshot()["requests"][0][1], "pending")

    def test_expired_pending_is_retired_when_new_request_created(self):
        old = self.request()
        new = self.request(key="NEW_" + "f" * 28,
                           when=self.now + timedelta(hours=73))
        self.assertNotEqual(new.request_id, old.request_id)
        statuses = [row[1] for row in self.snapshot()["requests"]]
        self.assertCountEqual(statuses, ["expired", "pending"])
        self.assert_original_pair_active()

    def test_pending_read_only_returns_current_valid_pending(self):
        pending = self.request()
        result = self.execute(read_pending_unlink_request, actor=self.b, now=self.now)
        self.assertEqual(result.request_id, pending.request_id)
        expired = self.execute(read_pending_unlink_request,
                               actor=self.b, now=self.now + timedelta(hours=72))
        self.assertIsNone(expired)

    def test_safety_exit_without_request_unlinks_both_users(self):
        result = self.exit()
        self.assertEqual((result.status, result.method), ("unlinked", "safety"))
        self.assertEqual(self.snapshot()["events"], ["safety_exit"])
        self.assert_unlinked("safety")

    def test_safety_exit_supersedes_pending(self):
        self.request()
        self.exit(actor=self.b)
        self.assert_unlinked("safety")
        snap = self.snapshot()
        self.assertEqual(snap["requests"][0][1:], ("superseded", None))
        self.assertCountEqual(snap["events"], [
            "unlink_requested", "unlink_superseded", "safety_exit",
        ])

    def test_safety_exit_replay_after_unlink_is_idempotent(self):
        self.exit()
        second = self.exit()
        self.assertTrue(second.replayed)
        self.assertEqual(second.method, "safety")
        self.assertEqual(self.snapshot()["ledger_count"], 1)

    def test_paused_couple_may_use_safety_exit(self):
        with Session(self.engine) as db:
            with db.begin():
                db.get(Couple, self.cid).status = "paused"
        self.exit()
        self.assert_unlinked("safety")

    def test_wrong_response_key_reuse_is_rejected(self):
        pending = self.request()
        self.respond(pending.request_id, action="reject")
        with self.assertRaises(G01Conflict):
            self.respond(pending.request_id, action="accept")
        self.assert_original_pair_active()

    def test_missing_membership_fails_closed_without_change(self):
        with Session(self.engine) as db:
            with db.begin():
                db.delete(db.get(CurrentCoupleMembership, self.a))
        with self.assertRaises((G01MembershipConflict, G01RelationshipUnavailable)):
            self.request()
        self.assertEqual(self.snapshot()["requests"], [])
        self.assertEqual(self.snapshot()["status"], "active")

    def test_rollback_after_unlink_restores_both_members(self):
        pending = self.request()
        with self.assertRaisesRegex(RuntimeError, "synthetic injected abort"):
            with Session(self.engine) as db:
                with db.begin():
                    lock_g01_sqlite_transaction(db)
                    respond_unlink_request(
                        db, actor=self.b, request_id=pending.request_id,
                        action="accept", confirm=True,
                        idempotency_key="ROLLBACK_" + "g" * 28,
                        now=self.now + timedelta(minutes=1),
                    )
                    raise RuntimeError("synthetic injected abort")
        self.assert_original_pair_active()
        self.assertEqual(self.snapshot()["requests"][0][1:], ("pending", 1))
        self.assertEqual(self.snapshot()["events"], ["unlink_requested"])
        self.assertEqual(self.snapshot()["ledger_count"], 1)

    def test_old_case_denied_after_unlink_and_new_relation(self):
        with Session(self.engine) as db:
            with db.begin():
                d = Decision(
                    created_by=self.a, couple_id=self.cid,
                    title="Synthetic historical decision", status="created",
                )
                db.add(d)
                db.flush()
                old_case_id = d.case_id
        self.exit()
        with Session(self.engine) as db:
            with db.begin():
                # Emulate a separately completed new relationship, not F02 API.
                new_couple = Couple(
                    partner_a_id=self.a,
                    partner_b_id=self.outsider,
                    status="active",
                )
                db.add(new_couple)
                db.flush()
                new_couple_id = new_couple.couple_id
                db.get(User, self.a).is_couple_linked = True
                db.get(User, self.outsider).is_couple_linked = True
                db.add_all((
                    CurrentCoupleMembership(
                        user_id=self.a, couple_id=new_couple.couple_id,
                        side="A", created_at=self.now + timedelta(days=1),
                    ),
                    CurrentCoupleMembership(
                        user_id=self.outsider, couple_id=new_couple.couple_id,
                        side="B", created_at=self.now + timedelta(days=1),
                    ),
                ))
        with Session(self.engine) as db:
            with db.begin():
                lock_g01_sqlite_transaction(db)
                with self.assertRaises(HTTPException) as caught:
                    require_g01_business_write(db, self.a, case_id=old_case_id)
                self.assertEqual(caught.exception.status_code, 404)
                self.assertIsNotNone(db.get(Decision, old_case_id))  # historical row retained
                context = require_g01_business_write(db, self.a, couple_id=new_couple_id)
                self.assertEqual(context.couple_id, new_couple_id)


if __name__ == "__main__":
    unittest.main()
