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
        user_a = User(user_name="isolated-test-user-A")
        user_b = User(user_name="isolated-test-user-B")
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
        # The old fixture created a Couple row without its G01 authoritative
        # membership mapping. Keep the production fail-closed guard intact.
        user_a.is_couple_linked = True
        user_b.is_couple_linked = True
        linked_at = datetime.now(timezone.utc).replace(tzinfo=None)
        self.db.add_all((
            CurrentCoupleMembership(
                user_id=user_a.user_id, couple_id=self.couple.couple_id,
                side="A", created_at=linked_at,
            ),
            CurrentCoupleMembership(
                user_id=user_b.user_id, couple_id=self.couple.couple_id,
                side="B", created_at=linked_at,
            ),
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
            limit=limit, offset=offset, actor=self.actor_id, db=self.db
        )
        return [item.title for item in page.decisions], page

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
