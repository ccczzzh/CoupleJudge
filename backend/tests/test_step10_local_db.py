"""Step 10 checks: local persistence, safety and SQLite FK enforcement."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import _session_factory
from app.main import app
from app.models import Base, Couple, User
from scripts.init_local_db import initialize_local_database


class TestStep10LocalDatabase(unittest.TestCase):
    @staticmethod
    def _dispose_cached_database_engine():
        """Close pooled SQLite connections before Windows removes temporary files.

        Clearing lru_cache alone loses the sessionmaker reference but does not
        close the SQLAlchemy engine or its pooled SQLite connections.
        """
        if _session_factory.cache_info().currsize:
            factory = _session_factory()
            factory.kw["bind"].dispose()
        _session_factory.cache_clear()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        # unittest runs cleanups last-added-first: dispose connections first.
        self.addCleanup(self._dispose_cached_database_engine)
        self.db_file = Path(self.tmp.name) / "couplejudge.sqlite3"

    def _url(self):
        return f"sqlite+pysqlite:///{self.db_file.as_posix()}"

    def test_initialisation_creates_expected_tables(self):
        created, names = initialize_local_database(self.db_file)
        self.assertTrue(created)
        self.assertEqual(set(names), set(Base.metadata.tables))
        self.assertTrue(self.db_file.is_file())

    def test_records_survive_session_and_engine_restart(self):
        initialize_local_database(self.db_file)
        engine1 = create_engine(self._url())
        try:
            with Session(engine1) as session:
                person = User(user_name="本地测试用户")
                session.add(person)
                session.commit()
                uid = person.user_id
        finally:
            engine1.dispose()
        engine2 = create_engine(self._url())
        try:
            with Session(engine2) as session:
                self.assertEqual(session.get(User, uid).user_name, "本地测试用户")
        finally:
            engine2.dispose()

    def test_reinitialise_does_not_erase_existing_records(self):
        initialize_local_database(self.db_file)
        engine = create_engine(self._url())
        try:
            with Session(engine) as session:
                person = User(user_name="保留")
                session.add(person)
                session.commit()
                uid = person.user_id
        finally:
            engine.dispose()
        created, _ = initialize_local_database(self.db_file)
        self.assertFalse(created)
        engine = create_engine(self._url())
        try:
            with Session(engine) as session:
                self.assertEqual(session.get(User, uid).user_name, "保留")
        finally:
            engine.dispose()

    def test_existing_wrong_schema_rejected_without_rewrite(self):
        self.db_file.write_bytes(b"not an SQLite database")
        before = self.db_file.read_bytes()
        with self.assertRaises(Exception):
            initialize_local_database(self.db_file)
        self.assertEqual(self.db_file.read_bytes(), before)

    def test_configured_sessions_enforce_sqlite_foreign_keys(self):
        initialize_local_database(self.db_file)
        with patch.dict(os.environ, {"COUPLEJUDGE_DATABASE_URL": self._url()}):
            self._dispose_cached_database_engine()
            try:
                with _session_factory()() as session:
                    session.add(Couple(partner_a_id=uuid4(), partner_b_id=uuid4()))
                    with self.assertRaises(IntegrityError):
                        session.commit()
                    session.rollback()
            finally:
                self._dispose_cached_database_engine()

    def test_auth_remains_401_even_with_local_database(self):
        initialize_local_database(self.db_file)
        with patch.dict(os.environ, {"COUPLEJUDGE_DATABASE_URL": self._url()}):
            self._dispose_cached_database_engine()
            try:
                with TestClient(app) as client:
                    self.assertEqual(client.get("/api/v1/couples/me").status_code, 401)
                    self.assertEqual(client.post("/api/v1/couples/invites", json={}).status_code, 401)
            finally:
                self._dispose_cached_database_engine()


if __name__ == "__main__":
    unittest.main()
