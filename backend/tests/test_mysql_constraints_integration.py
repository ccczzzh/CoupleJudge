"""Opt-in integration tests against the isolated BTWN MySQL database.

Never runs by default. No migrations, schema creation or database cleanup.
Run only inside the dedicated Docker test environment.
"""

import os
import unittest
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import create_engine, insert, text
from sqlalchemy.exc import IntegrityError

from app.models import Notification, User
from migrations_mysql.target_guard import validate_mysql_target


TEST_DATABASE = "btwn_test_constraints"
TEST_URL = (
    "mysql+pymysql://root@127.0.0.1/"
    "btwn_test_constraints?charset=utf8mb4"
)

OPT_IN = "BTWN_MYSQL_CONSTRAINT_TEST"
OPT_IN_VALUE = "I_CONFIRM_ISOLATED_MYSQL"
EXPECTED_UUID_ENV = "BTWN_MYSQL_EXPECTED_SERVER_UUID"


def _require_expected_server_uuid():
    supplied = os.environ.get(EXPECTED_UUID_ENV, "").strip()

    if not supplied:
        raise AssertionError(
            "Explicit BTWN_MYSQL_EXPECTED_SERVER_UUID is required"
        )

    try:
        parsed = UUID(supplied)
    except ValueError as exc:
        raise AssertionError("Invalid expected MySQL server UUID") from exc

    if str(parsed) != supplied.lower():
        raise AssertionError("MySQL server UUID must use canonical format")

    return str(parsed)


@unittest.skipUnless(
    os.environ.get(OPT_IN) == OPT_IN_VALUE,
    "MySQL integration test requires explicit opt-in",
)
class TestMySQLConstraintsIntegration(unittest.TestCase):

    def test_notifications_user_foreign_key(self):
        self.assertTrue(
            Path("/.dockerenv").exists(),
            "Test must run inside a Docker container",
        )

        validate_mysql_target(TEST_URL, TEST_DATABASE)
        expected_server_uuid = _require_expected_server_uuid()

        engine = create_engine(
            TEST_URL,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 5},
        )

        try:
            with engine.connect() as conn:
                transaction = conn.begin()

                try:
                    database = conn.execute(
                        text("SELECT DATABASE()")
                    ).scalar_one()

                    self.assertEqual(database, TEST_DATABASE)

                    self.assertEqual(
                        str(conn.execute(text("SELECT @@server_uuid")).scalar_one()).lower(),
                        expected_server_uuid,
                        "Unexpected MySQL server UUID; refusing writes",
                    )

                    table_count = conn.execute(text(
                        "SELECT COUNT(*) "
                        "FROM information_schema.TABLES "
                        "WHERE TABLE_SCHEMA = DATABASE() "
                        "AND TABLE_TYPE = 'BASE TABLE'"
                    )).scalar_one()

                    self.assertEqual(table_count, 11)

                    fk_count = conn.execute(text(
                        "SELECT COUNT(*) "
                        "FROM information_schema.KEY_COLUMN_USAGE "
                        "WHERE TABLE_SCHEMA = DATABASE() "
                        "AND TABLE_NAME = 'notifications' "
                        "AND COLUMN_NAME = 'user_id' "
                        "AND REFERENCED_TABLE_SCHEMA = DATABASE() "
                        "AND REFERENCED_TABLE_NAME = 'users' "
                        "AND REFERENCED_COLUMN_NAME = 'user_id'"
                    )).scalar_one()

                    self.assertEqual(fk_count, 1)

                    before = conn.execute(text(
                        "SELECT "
                        "(SELECT COUNT(*) FROM users), "
                        "(SELECT COUNT(*) FROM notifications)"
                    )).one()

                    self.assertEqual(tuple(before), (0, 0))

                    valid_user = uuid4()
                    invalid_user = uuid4()

                    while invalid_user == valid_user:
                        invalid_user = uuid4()

                    conn.execute(insert(User).values(
                        user_id=valid_user,
                        user_name="BTWN automated FK test",
                        role="user",
                        is_couple_linked=False,
                        long_distance=False,
                    ))

                    conn.execute(insert(Notification).values(
                        notification_id=uuid4(),
                        user_id=valid_user,
                        type="fk_test",
                        title="Valid reference",
                        is_read=False,
                    ))

                    savepoint = conn.begin_nested()

                    try:
                        with self.assertRaises(IntegrityError) as error:
                            conn.execute(insert(Notification).values(
                                notification_id=uuid4(),
                                user_id=invalid_user,
                                type="fk_test",
                                title="Invalid reference",
                                is_read=False,
                            ))

                        self.assertEqual(error.exception.orig.args[0], 1452)

                    finally:
                        if savepoint.is_active:
                            savepoint.rollback()

                finally:
                    if transaction.is_active:
                        transaction.rollback()

        finally:
            try:
                with engine.connect() as verify:
                    after = verify.execute(text(
                        "SELECT "
                        "(SELECT COUNT(*) FROM users), "
                        "(SELECT COUNT(*) FROM notifications)"
                    )).one()

                    self.assertEqual(
                        tuple(after),
                        (0, 0),
                        "Test records remain after rollback",
                    )
            finally:
                engine.dispose()


    def test_injected_exception_rolls_back(self):
        self.assertTrue(Path("/.dockerenv").exists())
        validate_mysql_target(TEST_URL, TEST_DATABASE)
        expected_server_uuid = _require_expected_server_uuid()

        engine = create_engine(
            TEST_URL,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 5},
        )

        try:
            with self.assertRaisesRegex(
                RuntimeError, "BTWN_INTENTIONAL_FAILURE"
            ):
                with engine.connect() as conn:
                    transaction = conn.begin()
                    try:
                        self.assertEqual(
                            conn.execute(
                                text("SELECT DATABASE()")
                            ).scalar_one(),
                            TEST_DATABASE,
                        )

                        self.assertEqual(
                            str(conn.execute(text("SELECT @@server_uuid")).scalar_one()).lower(),
                            expected_server_uuid,
                            "Unexpected MySQL server UUID; refusing writes",
                        )

                        before = conn.execute(text(
                            "SELECT "
                            "(SELECT COUNT(*) FROM users), "
                            "(SELECT COUNT(*) FROM notifications)"
                        )).one()
                        self.assertEqual(tuple(before), (0, 0))

                        conn.execute(insert(User).values(
                            user_id=uuid4(),
                            user_name="BTWN injected failure test",
                            role="user",
                            is_couple_linked=False,
                            long_distance=False,
                        ))

                        raise RuntimeError("BTWN_INTENTIONAL_FAILURE")

                    finally:
                        if transaction.is_active:
                            transaction.rollback()

        finally:
            try:
                with engine.connect() as verify:
                    after = verify.execute(text(
                        "SELECT "
                        "(SELECT COUNT(*) FROM users), "
                        "(SELECT COUNT(*) FROM notifications)"
                    )).one()

                    self.assertEqual(
                        tuple(after),
                        (0, 0),
                        "Injected failure left database records",
                    )
            finally:
                engine.dispose()

    def test_remaining_twenty_foreign_keys(self):
        """Positive control and MySQL 1452 negative check for 20 FKs."""
        from datetime import datetime, timedelta
        from app.models import Base

        self.assertTrue(Path("/.dockerenv").exists())
        validate_mysql_target(TEST_URL, TEST_DATABASE)
        expected_uuid = _require_expected_server_uuid()

        cases = [
            ("auth_sessions", "user_id", "users"),
            ("compromise_records", "case_id", "decisions"),
            ("compromise_records", "compromising_user_id", "users"),
            ("compromise_records", "supported_user_id", "users"),
            ("couple_invites", "accepted_by_user_id", "users"),
            ("couple_invites", "inviter_user_id", "users"),
            ("couples", "partner_a_id", "users"),
            ("couples", "partner_b_id", "users"),
            ("decision_constraints", "case_id", "decisions"),
            ("decision_constraints", "submitted_by", "users"),
            ("decisions", "couple_id", "couples"),
            ("decisions", "created_by", "users"),
            ("decisions", "outcome_reported_by", "users"),
            ("outcome_review_archives", "case_id", "decisions"),
            ("outcome_review_archives", "user_id", "users"),
            ("outcome_reviews", "case_id", "decisions"),
            ("outcome_reviews", "user_id", "users"),
            ("outcome_revisions", "case_id", "decisions"),
            ("outcome_revisions", "old_reported_by", "users"),
            ("outcome_revisions", "revised_by", "users"),
        ]

        expected_fks = set(cases)
        expected_fks.add(("notifications", "user_id", "users"))
        self.assertEqual(len(cases), 20)
        self.assertEqual(len(expected_fks), 21)

        tables = Base.metadata.tables
        self.assertEqual(len(tables), 11)

        def require_empty(connection):
            for table_name in sorted(tables):
                count = connection.execute(
                    text(f"SELECT COUNT(*) FROM `{table_name}`")
                ).scalar_one()
                self.assertEqual(
                    count, 0,
                    f"Unexpected rows in {table_name}",
                )

        engine = create_engine(
            TEST_URL,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 5},
        )
        identity_verified = False

        try:
            with engine.connect() as conn:
                transaction = conn.begin()

                try:
                    self.assertEqual(
                        conn.execute(text("SELECT DATABASE()")).scalar_one(),
                        TEST_DATABASE,
                    )

                    self.assertEqual(
                        str(conn.execute(
                            text("SELECT @@server_uuid")
                        ).scalar_one()).lower(),
                        expected_uuid,
                        "Unexpected MySQL server UUID; refusing writes",
                    )

                    identity_verified = True

                    db_tables = conn.execute(text(
                        "SELECT TABLE_NAME, ENGINE "
                        "FROM information_schema.TABLES "
                        "WHERE TABLE_SCHEMA = DATABASE() "
                        "AND TABLE_TYPE = 'BASE TABLE'"
                    )).all()

                    self.assertEqual(
                        {row[0] for row in db_tables},
                        set(tables),
                    )
                    self.assertTrue(
                        all(row[1] == "InnoDB" for row in db_tables),
                        "All test tables must use InnoDB",
                    )

                    db_fks = conn.execute(text(
                        "SELECT TABLE_NAME, COLUMN_NAME, "
                        "REFERENCED_TABLE_NAME "
                        "FROM information_schema.KEY_COLUMN_USAGE "
                        "WHERE TABLE_SCHEMA = DATABASE() "
                        "AND REFERENCED_TABLE_SCHEMA = DATABASE() "
                        "AND REFERENCED_TABLE_NAME IS NOT NULL"
                    )).all()

                    self.assertEqual(
                        {tuple(row) for row in db_fks},
                        expected_fks,
                    )

                    require_empty(conn)

                    user_a = uuid4()
                    user_b = uuid4()
                    couple_id = uuid4()
                    case_id = uuid4()

                    conn.execute(insert(User), [
                        {
                            "user_id": user_a,
                            "user_name": "FK test user A",
                            "role": "user",
                            "is_couple_linked": False,
                            "long_distance": False,
                        },
                        {
                            "user_id": user_b,
                            "user_name": "FK test user B",
                            "role": "user",
                            "is_couple_linked": False,
                            "long_distance": False,
                        },
                    ])

                    conn.execute(insert(tables["couples"]).values(
                        couple_id=couple_id,
                        partner_a_id=user_a,
                        partner_b_id=user_b,
                        status="active",
                    ))

                    conn.execute(insert(tables["decisions"]).values(
                        case_id=case_id,
                        couple_id=couple_id,
                        created_by=user_a,
                        title="FK integration fixture",
                        status="created",
                        outcome_revision=1,
                        outcome_submitted=False,
                    ))

                    now = datetime(2026, 10, 30, 12, 0, 0)

                    payloads = {
                        "auth_sessions": {
                            "session_id": uuid4(),
                            "user_id": user_a,
                            "token_hash": uuid4().hex * 2,
                            "created_at": now,
                            "expires_at": now + timedelta(hours=1),
                        },
                        "compromise_records": {
                            "compromise_id": uuid4(),
                            "case_id": case_id,
                            "compromising_user_id": user_a,
                            "supported_user_id": user_b,
                        },
                        "couple_invites": {
                            "invite_id": uuid4(),
                            "inviter_user_id": user_a,
                            "accepted_by_user_id": user_b,
                            "code_hash": uuid4().hex * 2,
                            "status": "pending",
                            "created_at": now,
                            "expires_at": now + timedelta(hours=1),
                        },
                        "couples": {
                            "couple_id": uuid4(),
                            "partner_a_id": user_a,
                            "partner_b_id": user_b,
                            "status": "active",
                        },
                        "decision_constraints": {
                            "constraint_id": uuid4(),
                            "case_id": case_id,
                            "submitted_by": user_a,
                            "side": "A",
                            "required_features": [],
                            "offered_features": [],
                        },
                        "decisions": {
                            "case_id": uuid4(),
                            "couple_id": couple_id,
                            "created_by": user_a,
                            "outcome_reported_by": user_b,
                            "title": "FK child test",
                            "status": "created",
                            "outcome_revision": 1,
                            "outcome_submitted": False,
                        },
                        "outcome_review_archives": {
                            "case_id": case_id,
                            "revision": 1,
                            "user_id": user_a,
                        },
                        "outcome_reviews": {
                            "case_id": case_id,
                            "user_id": user_a,
                        },
                        "outcome_revisions": {
                            "case_id": case_id,
                            "revision": 2,
                            "old_choice": "option_a",
                            "old_reported_by": user_a,
                            "new_choice": "option_b",
                            "revised_by": user_b,
                            "reason": "FK integration test",
                            "revised_at": now,
                        },
                    }

                    valid_ids = {user_a, user_b, couple_id, case_id}

                    for table_name, column_name, _ in cases:
                        with self.subTest(
                            table=table_name,
                            foreign_key=column_name,
                        ):
                            table = tables[table_name]
                            valid_payload = payloads[table_name]

                            positive_savepoint = conn.begin_nested()
                            try:
                                conn.execute(
                                    insert(table).values(**valid_payload)
                                )
                            finally:
                                if positive_savepoint.is_active:
                                    positive_savepoint.rollback()

                            invalid_id = uuid4()
                            while invalid_id in valid_ids:
                                invalid_id = uuid4()

                            invalid_payload = dict(valid_payload)
                            invalid_payload[column_name] = invalid_id

                            negative_savepoint = conn.begin_nested()
                            try:
                                with self.assertRaises(
                                    IntegrityError
                                ) as error:
                                    conn.execute(
                                        insert(table).values(
                                            **invalid_payload
                                        )
                                    )

                                self.assertEqual(
                                    error.exception.orig.args[0],
                                    1452,
                                    "Expected MySQL foreign-key error 1452",
                                )
                            finally:
                                if negative_savepoint.is_active:
                                    negative_savepoint.rollback()

                finally:
                    if transaction.is_active:
                        transaction.rollback()

        finally:
            try:
                if identity_verified:
                    with engine.connect() as verify:
                        self.assertEqual(
                            str(verify.execute(
                                text("SELECT @@server_uuid")
                            ).scalar_one()).lower(),
                            expected_uuid,
                        )
                        require_empty(verify)
            finally:
                engine.dispose()

    def test_six_unique_constraints(self):
        """Verify six MySQL UNIQUE constraints reject duplicate non-NULL values."""
        from datetime import datetime, timedelta
        from app.models import Base

        self.assertTrue(Path("/.dockerenv").exists())
        validate_mysql_target(TEST_URL, TEST_DATABASE)
        expected_uuid = _require_expected_server_uuid()

        expected_unique = {
            ("auth_sessions", "uq_auth_sessions_token_hash"),
            ("compromise_records", "uq_compromise_records_case_id"),
            ("couple_invites", "uq_couple_invites_code_hash"),
            ("decision_constraints", "uq_decision_constraints_case_side"),
            ("users", "uq_users_invite_code"),
            ("users", "uq_users_wechat_openid"),
        }

        tables = Base.metadata.tables
        self.assertEqual(len(tables), 11)

        engine = create_engine(
            TEST_URL,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 5},
        )
        identity_verified = False

        def require_empty(connection):
            for table_name in sorted(tables):
                count = connection.execute(
                    text(f"SELECT COUNT(*) FROM `{table_name}`")
                ).scalar_one()
                self.assertEqual(
                    count, 0,
                    f"Unexpected records in {table_name}",
                )

        try:
            with engine.connect() as conn:
                transaction = conn.begin()

                try:
                    self.assertEqual(
                        conn.execute(text("SELECT DATABASE()")).scalar_one(),
                        TEST_DATABASE,
                    )

                    self.assertEqual(
                        str(conn.execute(
                            text("SELECT @@server_uuid")
                        ).scalar_one()).lower(),
                        expected_uuid,
                        "Unexpected MySQL server UUID; refusing writes",
                    )
                    identity_verified = True

                    db_tables = conn.execute(text(
                        "SELECT TABLE_NAME, ENGINE "
                        "FROM information_schema.TABLES "
                        "WHERE TABLE_SCHEMA = DATABASE() "
                        "AND TABLE_TYPE = 'BASE TABLE'"
                    )).all()

                    self.assertEqual(
                        {row[0] for row in db_tables},
                        set(tables),
                    )
                    self.assertTrue(
                        all(row[1] == "InnoDB" for row in db_tables),
                        "Every test table must use InnoDB",
                    )

                    actual_unique = conn.execute(text(
                        "SELECT TABLE_NAME, CONSTRAINT_NAME "
                        "FROM information_schema.TABLE_CONSTRAINTS "
                        "WHERE TABLE_SCHEMA = DATABASE() "
                        "AND CONSTRAINT_TYPE = 'UNIQUE'"
                    )).all()

                    self.assertEqual(
                        {tuple(row) for row in actual_unique},
                        expected_unique,
                    )

                    require_empty(conn)

                    user_a = uuid4()
                    user_b = uuid4()
                    couple_id = uuid4()
                    case_id = uuid4()
                    now = datetime(2026, 10, 30, 12, 0, 0)

                    conn.execute(insert(User), [
                        {
                            "user_id": user_a,
                            "user_name": "Unique fixture A",
                            "role": "user",
                            "is_couple_linked": False,
                            "long_distance": False,
                        },
                        {
                            "user_id": user_b,
                            "user_name": "Unique fixture B",
                            "role": "user",
                            "is_couple_linked": False,
                            "long_distance": False,
                        },
                    ])

                    conn.execute(insert(tables["couples"]).values(
                        couple_id=couple_id,
                        partner_a_id=user_a,
                        partner_b_id=user_b,
                        status="active",
                    ))

                    conn.execute(insert(tables["decisions"]).values(
                        case_id=case_id,
                        couple_id=couple_id,
                        created_by=user_a,
                        title="Unique constraint fixture",
                        status="created",
                        outcome_revision=1,
                        outcome_submitted=False,
                    ))

                    cases = [
                        (
                            "auth_sessions",
                            "session_id",
                            {
                                "session_id": uuid4(),
                                "user_id": user_a,
                                "token_hash": uuid4().hex * 2,
                                "created_at": now,
                                "expires_at": now + timedelta(hours=1),
                            },
                        ),
                        (
                            "compromise_records",
                            "compromise_id",
                            {
                                "compromise_id": uuid4(),
                                "case_id": case_id,
                                "compromising_user_id": user_a,
                                "supported_user_id": user_b,
                            },
                        ),
                        (
                            "couple_invites",
                            "invite_id",
                            {
                                "invite_id": uuid4(),
                                "inviter_user_id": user_a,
                                "code_hash": uuid4().hex * 2,
                                "status": "pending",
                                "created_at": now,
                                "expires_at": now + timedelta(hours=1),
                            },
                        ),
                        (
                            "decision_constraints",
                            "constraint_id",
                            {
                                "constraint_id": uuid4(),
                                "case_id": case_id,
                                "submitted_by": user_a,
                                "side": "A",
                                "required_features": [],
                                "offered_features": [],
                            },
                        ),
                        (
                            "users",
                            "user_id",
                            {
                                "user_id": uuid4(),
                                "user_name": "Duplicate invite code",
                                "invite_code": "u" + uuid4().hex[:19],
                                "role": "user",
                                "is_couple_linked": False,
                                "long_distance": False,
                            },
                        ),
                        (
                            "users",
                            "user_id",
                            {
                                "user_id": uuid4(),
                                "user_name": "Duplicate openid",
                                "wechat_openid": "wx_test_" + uuid4().hex,
                                "role": "user",
                                "is_couple_linked": False,
                                "long_distance": False,
                            },
                        ),
                    ]

                    self.assertEqual(len(cases), 6)

                    for table_name, pk_name, payload in cases:
                        with self.subTest(
                            table=table_name,
                            primary_key=pk_name,
                            unique_value=(
                                "invite_code"
                                if "invite_code" in payload
                                else "wechat_openid"
                                if "wechat_openid" in payload
                                else table_name
                            ),
                        ):
                            table = tables[table_name]
                            outer_savepoint = conn.begin_nested()

                            try:
                                # First row must be valid.
                                conn.execute(
                                    insert(table).values(**payload)
                                )

                                # Duplicate all UNIQUE values, but use a
                                # different primary key to isolate error 1062.
                                duplicate = dict(payload)
                                duplicate[pk_name] = uuid4()

                                inner_savepoint = conn.begin_nested()
                                try:
                                    with self.assertRaises(
                                        IntegrityError
                                    ) as error:
                                        conn.execute(
                                            insert(table).values(
                                                **duplicate
                                            )
                                        )

                                    self.assertEqual(
                                        error.exception.orig.args[0],
                                        1062,
                                        "Expected MySQL duplicate-key error 1062",
                                    )
                                finally:
                                    if inner_savepoint.is_active:
                                        inner_savepoint.rollback()
                            finally:
                                if outer_savepoint.is_active:
                                    outer_savepoint.rollback()

                finally:
                    if transaction.is_active:
                        transaction.rollback()

        finally:
            try:
                if identity_verified:
                    with engine.connect() as verify:
                        self.assertEqual(
                            verify.execute(
                                text("SELECT DATABASE()")
                            ).scalar_one(),
                            TEST_DATABASE,
                        )
                        self.assertEqual(
                            str(verify.execute(
                                text("SELECT @@server_uuid")
                            ).scalar_one()).lower(),
                            expected_uuid,
                        )
                        require_empty(verify)
            finally:
                engine.dispose()

    def test_sixteen_check_constraints(self):
        """Verify valid values and 3819 violations for all 16 CHECK constraints."""
        from datetime import datetime, timedelta
        from sqlalchemy.exc import DBAPIError
        from app.models import Base

        self.assertTrue(Path("/.dockerenv").exists())
        validate_mysql_target(TEST_URL, TEST_DATABASE)
        expected_uuid = _require_expected_server_uuid()

        now = datetime(2026, 10, 30, 12, 0, 0)

        checks = [
            ("auth_sessions", "expires_at", now - timedelta(seconds=1),
             "ck_auth_sessions_expires_after_created"),
            ("couple_invites", "status", "invalid",
             "ck_couple_invites_ck_invite_status"),
            ("couples", "status", "invalid",
             "ck_couples_ck_couple_status"),
            ("couples", "relationship_health_score", 101,
             "ck_couples_ck_relationship_health_score"),
            ("decision_constraints", "available_minutes", 0,
             "ck_decision_constraints_ck_dc_availability_positive"),
            ("decision_constraints", "budget_max_minor", -1,
             "ck_decision_constraints_ck_dc_budget_positive"),
            ("decision_constraints", "option_cost_minor", -1,
             "ck_decision_constraints_ck_dc_cost_positive"),
            ("decision_constraints", "option_minutes", 0,
             "ck_decision_constraints_ck_dc_duration_positive"),
            ("decision_constraints", "side", "Z",
             "ck_decision_constraints_ck_decision_constraint_side"),
            ("decisions", "status", "invalid",
             "ck_decisions_ck_decision_status"),
            ("decisions", "final_choice", "invalid",
             "ck_decisions_ck_final_choice"),
            ("decisions", "satisfaction_score", 6,
             "ck_decisions_ck_satisfaction_score"),
            ("decisions", "would_repeat", "invalid",
             "ck_decisions_ck_would_repeat"),
            ("outcome_reviews", "confirmation", "invalid",
             "ck_outcome_reviews_ck_confirmation"),
            ("outcome_reviews", "would_repeat", "invalid",
             "ck_outcome_reviews_ck_repeat"),
            ("outcome_reviews", "satisfaction_score", 6,
             "ck_outcome_reviews_ck_score"),
        ]

        self.assertEqual(len(checks), 16)

        tables = Base.metadata.tables
        self.assertEqual(len(tables), 11)

        def require_empty(connection):
            for table_name in sorted(tables):
                count = connection.execute(
                    text(f"SELECT COUNT(*) FROM `{table_name}`")
                ).scalar_one()
                self.assertEqual(
                    count, 0,
                    f"Unexpected records in {table_name}",
                )

        engine = create_engine(
            TEST_URL,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 5},
        )
        identity_verified = False

        try:
            with engine.connect() as conn:
                transaction = conn.begin()

                try:
                    self.assertEqual(
                        conn.execute(text("SELECT DATABASE()")).scalar_one(),
                        TEST_DATABASE,
                    )

                    self.assertEqual(
                        str(conn.execute(
                            text("SELECT @@server_uuid")
                        ).scalar_one()).lower(),
                        expected_uuid,
                        "Unexpected MySQL server UUID; refusing writes",
                    )
                    identity_verified = True

                    db_tables = conn.execute(text(
                        "SELECT TABLE_NAME, ENGINE "
                        "FROM information_schema.TABLES "
                        "WHERE TABLE_SCHEMA = DATABASE() "
                        "AND TABLE_TYPE = 'BASE TABLE'"
                    )).all()

                    self.assertEqual(
                        {row[0] for row in db_tables},
                        set(tables),
                    )
                    self.assertTrue(
                        all(row[1] == "InnoDB" for row in db_tables),
                        "All test tables must use InnoDB",
                    )

                    actual_checks = conn.execute(text(
                        "SELECT TABLE_NAME, CONSTRAINT_NAME "
                        "FROM information_schema.TABLE_CONSTRAINTS "
                        "WHERE TABLE_SCHEMA = DATABASE() "
                        "AND CONSTRAINT_TYPE = 'CHECK'"
                    )).all()

                    self.assertEqual(
                        {tuple(row) for row in actual_checks},
                        {(item[0], item[3]) for item in checks},
                        "Actual MySQL CHECK definitions differ from expected",
                    )

                    require_empty(conn)

                    user_a = uuid4()
                    user_b = uuid4()
                    couple_id = uuid4()
                    case_id = uuid4()

                    conn.execute(insert(User), [
                        {
                            "user_id": user_a,
                            "user_name": "CHECK test user A",
                            "role": "user",
                            "is_couple_linked": False,
                            "long_distance": False,
                        },
                        {
                            "user_id": user_b,
                            "user_name": "CHECK test user B",
                            "role": "user",
                            "is_couple_linked": False,
                            "long_distance": False,
                        },
                    ])

                    conn.execute(insert(tables["couples"]).values(
                        couple_id=couple_id,
                        partner_a_id=user_a,
                        partner_b_id=user_b,
                        status="active",
                        relationship_health_score=50,
                    ))

                    conn.execute(insert(tables["decisions"]).values(
                        case_id=case_id,
                        couple_id=couple_id,
                        created_by=user_a,
                        title="CHECK integration fixture",
                        status="created",
                        outcome_revision=1,
                        outcome_submitted=False,
                    ))

                    payloads = {
                        "auth_sessions": {
                            "session_id": uuid4(),
                            "user_id": user_a,
                            "token_hash": uuid4().hex * 2,
                            "created_at": now,
                            "expires_at": now + timedelta(hours=1),
                        },
                        "couple_invites": {
                            "invite_id": uuid4(),
                            "inviter_user_id": user_a,
                            "code_hash": uuid4().hex * 2,
                            "status": "pending",
                            "created_at": now,
                            "expires_at": now + timedelta(hours=1),
                        },
                        "couples": {
                            "couple_id": uuid4(),
                            "partner_a_id": user_a,
                            "partner_b_id": user_b,
                            "status": "active",
                            "relationship_health_score": 50,
                        },
                        "decision_constraints": {
                            "constraint_id": uuid4(),
                            "case_id": case_id,
                            "submitted_by": user_a,
                            "side": "A",
                            "budget_max_minor": 100,
                            "available_minutes": 30,
                            "option_cost_minor": 50,
                            "option_minutes": 20,
                            "required_features": [],
                            "offered_features": [],
                        },
                        "decisions": {
                            "case_id": uuid4(),
                            "couple_id": couple_id,
                            "created_by": user_a,
                            "title": "CHECK child fixture",
                            "status": "created",
                            "final_choice": "option_a",
                            "satisfaction_score": 3,
                            "would_repeat": "yes",
                            "outcome_revision": 1,
                            "outcome_submitted": False,
                        },
                        "outcome_reviews": {
                            "case_id": case_id,
                            "user_id": user_a,
                            "confirmation": "confirmed",
                            "satisfaction_score": 3,
                            "would_repeat": "yes",
                        },
                    }

                    for table_name, column_name, bad_value, check_name in checks:
                        with self.subTest(
                            table=table_name,
                            constraint=check_name,
                        ):
                            table = tables[table_name]
                            valid_payload = payloads[table_name]

                            # Positive control: the same row must be valid
                            # before changing the targeted CHECK field.
                            positive_savepoint = conn.begin_nested()
                            try:
                                conn.execute(
                                    insert(table).values(**valid_payload)
                                )
                            finally:
                                if positive_savepoint.is_active:
                                    positive_savepoint.rollback()

                            invalid_payload = dict(valid_payload)
                            invalid_payload[column_name] = bad_value

                            negative_savepoint = conn.begin_nested()
                            try:
                                with self.assertRaises(
                                    DBAPIError
                                ) as error:
                                    conn.execute(
                                        insert(table).values(
                                            **invalid_payload
                                        )
                                    )

                                self.assertEqual(
                                    error.exception.orig.args[0],
                                    3819,
                                    "Expected MySQL CHECK error 3819",
                                )

                                self.assertIn(
                                    check_name,
                                    str(error.exception.orig),
                                    "Wrong CHECK constraint was violated",
                                )
                            finally:
                                if negative_savepoint.is_active:
                                    negative_savepoint.rollback()

                finally:
                    if transaction.is_active:
                        transaction.rollback()

        finally:
            try:
                if identity_verified:
                    with engine.connect() as verify:
                        self.assertEqual(
                            verify.execute(
                                text("SELECT DATABASE()")
                            ).scalar_one(),
                            TEST_DATABASE,
                        )
                        self.assertEqual(
                            str(verify.execute(
                                text("SELECT @@server_uuid")
                            ).scalar_one()).lower(),
                            expected_uuid,
                        )
                        require_empty(verify)
            finally:
                engine.dispose()

if __name__ == "__main__":
    unittest.main(verbosity=2)