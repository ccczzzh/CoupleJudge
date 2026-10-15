"""CoupleJudge Step 5: smoke test of existing SQLAlchemy models.

Run from backend/:
    python -m unittest discover -s tests -v

Creates an in-memory SQLite database only; does NOT connect to PostgreSQL.
"""

import unittest

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import configure_mappers

from app.models.base import Base
# Each model must be imported so that it is registered in Base.metadata.
from app.models.user import User  # noqa: F401
from app.models.couple import Couple  # noqa: F401
from app.models.decision import Decision  # noqa: F401
from app.models.compromise_record import CompromiseRecord  # noqa: F401
from app.models.notification import Notification  # noqa: F401
from app.models.couple_invite import CoupleInvite  # noqa: F401


class TestModels(unittest.TestCase):
    def test_mappings_and_sqlite_table_creation(self):
        configure_mappers()
        engine = create_engine("sqlite+pysqlite:///:memory:")
        try:
            Base.metadata.create_all(engine)
            actual = set(inspect(engine).get_table_names())
            expected = {"users", "couples", "decisions", "compromise_records", "notifications", "couple_invites", "outcome_reviews", "outcome_revisions", "outcome_review_archives", "decision_constraints", "auth_sessions"}
            self.assertEqual(expected, actual)
        finally:
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
