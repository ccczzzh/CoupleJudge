"""Step 6.80.35: isolated creation-time and history-order regression tests.

Only an in-memory SQLite database is used. No app .env, local SQLite files,
WeChat sessions, real decisions or production data are read or modified.

Copy to backend/tests/test_decisions_dates.py and run this test module alone.
"""

import unittest
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.decisions import create_decision, list_my_decisions
from app.models import Base, Couple, CurrentCoupleMembership, Decision, User
from app.schemas.decisions import DecisionCreate


class TestDecisionCreationDates(unittest.TestCase):
    def setUp(self):
        # Entirely separate from the development database: SQLite in RAM only.
        self.engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )

        @event.listens_for(self.engine, "connect")
        def enforce_fks(connection, _):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        Base.metadata.create_all(self.engine)
        self.db = Session(bind=self.engine, expire_on_commit=False)
        user_a = User(user_name="isolated-test-user-A", is_couple_linked=True)
        user_b = User(user_name="isolated-test-user-B", is_couple_linked=True)
        self.db.add_all((user_a, user_b))
        self.db.flush()
        self.actor_id = user_a.user_id
        self.couple = Couple(
            partner_a_id=user_a.user_id,
            partner_b_id=user_b.user_id,
            status="active",
        )
        self.db.add(self.couple)
        self.db.flush()
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        for side, user in (("A", user_a), ("B", user_b)):
            self.db.add(CurrentCoupleMembership(
                user_id=user.user_id, couple_id=self.couple.couple_id, side=side, created_at=now,
            ))
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def _legacy(self, title):
        # Simulates an old row without inventing any historical timestamp.
        record = Decision(
            couple_id=self.couple.couple_id,
            created_by=self.actor_id,
            title=title,
            created_at=None,
            invitation_status="accepted",
            status="created",
        )
        self.db.add(record)
        self.db.commit()
        return record

    def _create_via_real_endpoint(self, title):
        return create_decision(
            DecisionCreate(couple_id=self.couple.couple_id, title=title),
            actor=self.actor_id,
            db=self.db,
        )

    def _titles(self, limit=20, offset=0):
        page = list_my_decisions(
            limit=limit, offset=offset, actor=self.actor_id, db=self.db,
            locked_couple_id=self.couple.couple_id,
        )
        return [item.title for item in page.decisions], page

    def test_current_history_filters_before_pagination_and_only_shares_flags(self):
        a, b = self.actor_id, self.couple.partner_b_id
        first = self._legacy("first")
        first.option_a, first.reason_a = "private A", "reason A"
        outsider = User(user_name="other")
        self.db.add(outsider)
        self.db.flush()
        # Even an active legacy row sharing one actor is outside the locked relation.
        other = Couple(partner_a_id=a, partner_b_id=outsider.user_id, status="active")
        self.db.add(other)
        self.db.flush()
        self.db.add(Decision(couple_id=other.couple_id, created_by=a, title="excluded"))
        self.db.flush()
        second = self._legacy("second")
        second.option_b, second.reason_b = "private B", "reason B"
        self.db.flush()

        def page(actor, offset):
            return list_my_decisions(limit=1, offset=offset, actor=actor, db=self.db,
                                     locked_couple_id=self.couple.couple_id)

        self.assertEqual(page(outsider.user_id, 0).decisions, [])
        for actor in (a, b):
            for offset, (record, author) in enumerate(((second, b), (first, a))):
                with self.subTest(actor=actor, offset=offset):
                    result = page(actor, offset)
                    self.assertEqual(result.has_more, offset == 0)
                    self.assertEqual(result.next_offset, 1 if offset == 0 else None)
                    self.assertEqual(result.model_dump()["decisions"], [{
                        "case_id": record.case_id, "title": record.title, "created_at": None,
                        "status": "created", "invitation_status": "accepted",
                        "created_by_me": actor == a, "my_proposal_submitted": actor == author,
                        "partner_proposal_submitted": actor != author,
                    }])
            self.assertEqual(page(actor, 2).decisions, [])

    def test_new_decision_has_actual_utc_creation_time(self):
        before = datetime.now(timezone.utc).replace(tzinfo=None)
        result = self._create_via_real_endpoint("new-timestamp-test")
        after = datetime.now(timezone.utc).replace(tzinfo=None)

        row = self.db.get(Decision, result.case_id)
        self.assertIsNotNone(row)
        self.assertIsInstance(row.created_at, datetime)
        self.assertIsNone(row.created_at.tzinfo)
        self.assertLessEqual(before, row.created_at)
        self.assertLessEqual(row.created_at, after)
        self.assertEqual(result.invitation_status, "pending")

    def test_new_record_precedes_null_date_history_in_insertion_order(self):
        self._legacy("old-first")
        self._legacy("old-second")
        self._create_via_real_endpoint("newest-with-timestamp")

        titles, page = self._titles()
        self.assertEqual(
            titles,
            ["newest-with-timestamp", "old-second", "old-first"],
        )
        self.assertIsNone(page.decisions[1].created_at)
        self.assertIsNone(page.decisions[2].created_at)
        self.assertFalse(page.has_more)

    def test_pagination_keeps_same_order_for_legacy_rows(self):
        for i in range(5):
            self._legacy(f"old-{i}")
        self._create_via_real_endpoint("newest")

        first, first_page = self._titles(limit=2, offset=0)
        second, second_page = self._titles(limit=2, offset=2)
        third, third_page = self._titles(limit=2, offset=4)

        self.assertEqual(first + second + third, [
            "newest", "old-4", "old-3", "old-2", "old-1", "old-0"
        ])
        self.assertTrue(first_page.has_more)
        self.assertEqual(first_page.next_offset, 2)
        self.assertTrue(second_page.has_more)
        self.assertEqual(second_page.next_offset, 4)
        self.assertFalse(third_page.has_more)
        self.assertIsNone(third_page.next_offset)


if __name__ == "__main__":
    unittest.main()
