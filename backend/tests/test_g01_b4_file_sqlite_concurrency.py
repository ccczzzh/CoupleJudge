"""G01-B4: file-backed, separate-connection SQLite concurrency/rollback checks.

Test-only. Does not import/start original production app or execute Alembic.
Every test creates a unique temporary SQLite database from ORM metadata.
No real user/production database or network. Local threads + NullPool are NOT
proof of separate OS workers, durable power-loss, or MySQL correctness.
"""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier, Event
import unittest

from fastapi import HTTPException
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from app.models import (
    Base, Couple, CoupleLifecycleEvent, CoupleOperationIdempotency,
    CoupleUnlinkRequest, CurrentCoupleMembership, Decision, User,
)
from app.services.couple_access import (
    G01RelationshipUnavailable, lock_g01_sqlite_transaction,
)
from app.services.couple_business_write import require_g01_business_write
from app.services.couple_unlink import (
    G01Conflict, cancel_unlink_request, create_unlink_request,
    respond_unlink_request, safety_exit,
)


class G01B4FileSQLiteConcurrencyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory(prefix="g01_b4_disposable_")
        self.addCleanup(self.tmp.cleanup)
        self.db_file = Path(self.tmp.name) / "g01-b4-test-only.sqlite"
        self.engine = self._new_engine()
        self.addCleanup(self._dispose_engine)
        Base.metadata.create_all(self.engine)  # Fresh temporary DB; NEVER Alembic.
        self.now = datetime.now(timezone.utc).replace(tzinfo=None)
        with Session(self.engine) as db:
            with db.begin():
                a = User(user_name="B4 A", is_couple_linked=True)
                b = User(user_name="B4 B", is_couple_linked=True)
                db.add_all([a, b])
                db.flush()
                self.a, self.b = a.user_id, b.user_id
                pair = Couple(partner_a_id=self.a, partner_b_id=self.b, status="active")
                db.add(pair)
                db.flush()
                self.cid = pair.couple_id
                db.add_all([
                    CurrentCoupleMembership(user_id=self.a, couple_id=self.cid,
                                            side="A", created_at=self.now),
                    CurrentCoupleMembership(user_id=self.b, couple_id=self.cid,
                                            side="B", created_at=self.now),
                ])
                decision = Decision(couple_id=self.cid, created_by=self.a,
                                    title="B4 old decision", status="created")
                db.add(decision)
                db.flush()
                self.case_id = decision.case_id

    def _new_engine(self):
        engine = create_engine(
            "sqlite+pysqlite:///" + self.db_file.as_posix(),
            connect_args={"timeout": 15.0, "check_same_thread": False},
            poolclass=NullPool,  # Every worker has a physically separate connection.
        )

        @event.listens_for(engine, "connect")
        def _sqlite_settings(raw, _record):
            raw.execute("PRAGMA foreign_keys=ON")
            raw.execute("PRAGMA busy_timeout=15000")

        return engine

    def _dispose_engine(self):
        self.engine.dispose()

    def _restart_engine(self):
        self.engine.dispose()
        self.engine = self._new_engine()  # Reopen previously committed on-disk DB.

    def invoke(self, function, **kw):
        with Session(self.engine) as db:
            with db.begin():
                lock_g01_sqlite_transaction(db)  # FIRST transaction DB action.
                return function(db, **kw)

    def request(self, key="B4_REQUEST_" + "a" * 24):
        return self.invoke(create_unlink_request, actor=self.a, confirm=True,
                           idempotency_key=key, now=self.now)

    def accept(self, request_id, key="B4_ACCEPT_" + "b" * 24):
        return self.invoke(respond_unlink_request, actor=self.b,
                           request_id=request_id, action="accept", confirm=True,
                           idempotency_key=key, now=self.now + timedelta(seconds=5))

    def cancel(self, request_id, key="B4_CANCEL_" + "c" * 24):
        return self.invoke(cancel_unlink_request, actor=self.a,
                           request_id=request_id, idempotency_key=key,
                           now=self.now + timedelta(seconds=5))

    def exit(self, key="B4_EXIT_" + "d" * 24):
        return self.invoke(safety_exit, actor=self.a, idempotency_key=key,
                           confirm=True, now=self.now + timedelta(seconds=5))

    def snapshot(self):
        with Session(self.engine) as db:
            couple = db.get(Couple, self.cid)
            reqs = db.scalars(select(CoupleUnlinkRequest)).all()
            members = db.scalars(select(CurrentCoupleMembership)).all()
            events = db.scalars(select(CoupleLifecycleEvent)).all()
            return {
                "status": couple.status,
                "version": couple.version,
                "method": couple.unlink_method,
                "members": len(members),
                "linked": (db.get(User, self.a).is_couple_linked,
                           db.get(User, self.b).is_couple_linked),
                "request_statuses": [r.status for r in reqs],
                "request_slots": [r.pending_slot for r in reqs],
                "event_types": [r.event_type for r in events],
                "ledgers": db.scalar(select(func.count()).select_from(CoupleOperationIdempotency)),
                "decision_title": db.get(Decision, self.case_id).title,
            }

    def race(self, first, second):
        barrier = Barrier(3, timeout=10)

        def launch(op):
            barrier.wait()
            try:
                return ("ok", op())
            except (G01Conflict, G01RelationshipUnavailable) as exc:
                return ("denied", type(exc).__name__)

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(launch, first)
            f2 = pool.submit(launch, second)
            barrier.wait()
            return f1.result(timeout=25), f2.result(timeout=25)

    def test_simultaneous_request_creation_creates_single_pending(self):
        result = self.race(
            lambda: self.request("B4_CREATE_A_" + "a" * 24),
            lambda: self.request("B4_CREATE_B_" + "b" * 24),
        )
        self.assertCountEqual([x[0] for x in result], ["ok", "denied"])
        snap = self.snapshot()
        self.assertEqual(snap["request_statuses"], ["pending"])
        self.assertEqual(snap["ledgers"], 1)
        self.assertEqual(snap["event_types"], ["unlink_requested"])
        self.assertEqual(snap["members"], 2)
        self.assertEqual(snap["status"], "active")

    def test_accept_vs_safety_exit_only_one_finalizes(self):
        pending = self.request()
        result = self.race(lambda: self.accept(pending.request_id), self.exit)
        self.assertCountEqual([x[0] for x in result], ["ok", "denied"])
        snap = self.snapshot()
        self.assertEqual(snap["status"], "unlinked")
        self.assertEqual(snap["version"], 1)
        self.assertEqual(snap["members"], 0)
        self.assertEqual(snap["linked"], (False, False))
        self.assertEqual(snap["ledgers"], 2)  # Initial create + ONE terminal op.
        self.assertEqual(sum(e in ("unlink_accepted", "safety_exit")
                             for e in snap["event_types"]), 1)
        self.assertEqual(snap["request_statuses"],
                         ["accepted"] if snap["method"] == "mutual" else ["superseded"])

    def test_accept_vs_cancel_cannot_both_win(self):
        pending = self.request()
        result = self.race(lambda: self.accept(pending.request_id),
                           lambda: self.cancel(pending.request_id))
        self.assertCountEqual([x[0] for x in result], ["ok", "denied"])
        snap = self.snapshot()
        self.assertEqual(snap["ledgers"], 2)
        self.assertEqual(snap["request_slots"], [None])
        if snap["status"] == "unlinked":
            self.assertEqual(snap["request_statuses"], ["accepted"])
            self.assertEqual(snap["members"], 0)
            self.assertEqual(snap["version"], 1)
        else:
            self.assertEqual(snap["status"], "active")
            self.assertEqual(snap["request_statuses"], ["cancelled"])
            self.assertEqual(snap["members"], 2)
            self.assertEqual(snap["version"], 0)

    def test_response_loss_recovered_after_close_and_reopen_database(self):
        first = self.request()
        self._restart_engine()  # No in-memory state retained, committed file survives.
        replay = self.request()
        self.assertTrue(replay.replayed)
        self.assertEqual(replay.request_id, first.request_id)
        self.assertEqual(self.snapshot()["ledgers"], 1)
        self.accept(first.request_id)
        self._restart_engine()
        accepted_again = self.accept(first.request_id)
        self.assertTrue(accepted_again.replayed)
        self.assertEqual(accepted_again.status, "unlinked")
        self.assertEqual(self.snapshot()["ledgers"], 2)
        self.assertEqual(self.snapshot()["members"], 0)

    def test_injected_error_after_finalize_rolls_back_entire_transaction(self):
        pending = self.request()
        with self.assertRaisesRegex(RuntimeError, "B4 injected failure"):
            with Session(self.engine) as db:
                with db.begin():
                    lock_g01_sqlite_transaction(db)
                    respond_unlink_request(
                        db, actor=self.b, request_id=pending.request_id,
                        action="accept", confirm=True,
                        idempotency_key="B4_ABORT_" + "e" * 24,
                        now=self.now + timedelta(seconds=5),
                    )
                    raise RuntimeError("B4 injected failure before commit")
        snap = self.snapshot()
        self.assertEqual(snap["status"], "active")
        self.assertEqual(snap["version"], 0)
        self.assertEqual(snap["request_statuses"], ["pending"])
        self.assertEqual(snap["request_slots"], [1])
        self.assertEqual(snap["members"], 2)
        self.assertEqual(snap["linked"], (True, True))
        self.assertEqual(snap["ledgers"], 1)
        self.assertEqual(snap["event_types"], ["unlink_requested"])
        # Key written during rolled-back transaction must not be poisoned.
        self.assertEqual(self.accept(pending.request_id,
                                     key="B4_ABORT_" + "e" * 24).status, "unlinked")

    def test_queued_old_case_writer_cannot_write_after_unlink_commit(self):
        unlink_has_lock = Event()
        writer_attempted = Event()
        release_unlink = Event()

        def unlink_and_hold():
            with Session(self.engine) as db:
                with db.begin():
                    lock_g01_sqlite_transaction(db)
                    safety_exit(db, actor=self.a,
                                idempotency_key="B4_HOLD_EXIT_" + "h" * 24,
                                confirm=True, now=self.now + timedelta(seconds=5))
                    unlink_has_lock.set()
                    if not release_unlink.wait(timeout=10):
                        raise RuntimeError("B4 test coordination failed")
            return "committed"

        def queued_business_write():
            writer_attempted.set()
            with Session(self.engine) as db:
                with db.begin():
                    lock_g01_sqlite_transaction(db)
                    try:
                        require_g01_business_write(db, self.a, case_id=self.case_id)
                    except HTTPException as exc:
                        return exc.status_code
                    # Reaching this mutation would be a security failure.
                    db.get(Decision, self.case_id).title = "UNAUTHORIZED MODIFICATION"
                    return 200

        with ThreadPoolExecutor(max_workers=2) as pool:
            first = pool.submit(unlink_and_hold)
            try:
                self.assertTrue(unlink_has_lock.wait(timeout=10))
                second = pool.submit(queued_business_write)
                self.assertTrue(writer_attempted.wait(timeout=10))
                self.assertFalse(second.done(), "writer unexpectedly crossed held lock")
            finally:
                release_unlink.set()
            self.assertEqual(first.result(timeout=20), "committed")
            self.assertEqual(second.result(timeout=20), 404)

        snap = self.snapshot()
        self.assertEqual(snap["status"], "unlinked")
        self.assertEqual(snap["members"], 0)
        self.assertEqual(snap["decision_title"], "B4 old decision")


if __name__ == "__main__":
    unittest.main()
