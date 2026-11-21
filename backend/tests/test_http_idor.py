"""Step 6.80.42 -- isolated HTTP authorization / IDOR regression tests.

Install as backend/tests/test_http_idor.py (NEW FILE).
Uses FastAPI TestClient with real opaque Bearer-token verification, two
synthetic couples, and an independent in-memory SQLite database per test.
Never contacts WeChat or the running dev server and never touches the local
backend/instance SQLite database, .env, or saved decisions.
"""

import secrets
import unittest
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.main import app
from app.models import (
    AuthSession,
    Base,
    CompromiseRecord,
    Couple,
    CurrentCoupleMembership,
    Decision,
    OutcomeReview,
    User,
)


class TestHttpIdor(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _):
            cursor = connection.cursor()
            try:
                cursor.execute("PRAGMA foreign_keys=ON")
            finally:
                cursor.close()

        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(
            bind=self.engine, autoflush=False, expire_on_commit=False
        )
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        self.tokens = {name: secrets.token_urlsafe(32) for name in "ABCD"}

        with self.session_factory.begin() as db:
            users = {name: User(user_name=f"Isolated tester {name}") for name in "ABCD"}
            db.add_all(users.values())
            db.flush()
            # This synthetic pair is linked; preserve G01 fail-closed checks.
            for user in users.values():
                user.is_couple_linked = True
            self.user_ids = {name: user.user_id for name, user in users.items()}

            first = Couple(
                partner_a_id=users["A"].user_id,
                partner_b_id=users["B"].user_id,
                status="active",
            )
            second = Couple(
                partner_a_id=users["C"].user_id,
                partner_b_id=users["D"].user_id,
                status="active",
            )
            db.add_all([first, second])
            db.flush()
            self.couple_one_id = first.couple_id
            self.couple_two_id = second.couple_id

            # Two authoritative members for each of two isolated couples.
            db.add_all([
                CurrentCoupleMembership(
                    user_id=users["A"].user_id, couple_id=first.couple_id,
                    side="A", created_at=now,
                ),
                CurrentCoupleMembership(
                    user_id=users["B"].user_id, couple_id=first.couple_id,
                    side="B", created_at=now,
                ),
                CurrentCoupleMembership(
                    user_id=users["C"].user_id, couple_id=second.couple_id,
                    side="A", created_at=now,
                ),
                CurrentCoupleMembership(
                    user_id=users["D"].user_id, couple_id=second.couple_id,
                    side="B", created_at=now,
                ),
            ])

            completed = Decision(
                couple_id=first.couple_id,
                created_by=users["A"].user_id,
                title="PRIVATE-COUPLE-ONE-COMPLETED",
                option_a="公园散步",
                reason_a="想运动",
                option_b="在家看电影",
                reason_b="想休息",
                invitation_status="accepted",
                status="completed",
                recommendation="供双方讨论的已保存建议",
                recommendation_reason="不代表双方同意",
                recommendation_category="general",
                recommendation_strategy="keyword_weighted_random",
                recommendation_rule_version="test-rules-v1",
                outcome_submitted=True,
                final_choice="option_a",
                final_decision="公园散步",
                outcome_reported_by=users["A"].user_id,
                completed_at=now,
                outcome_revision=1,
            )
            pending = Decision(
                couple_id=first.couple_id,
                created_by=users["A"].user_id,
                title="PRIVATE-COUPLE-ONE-PENDING",
                option_a="吃饭",
                reason_a="方便",
                option_b="做饭",
                reason_b="省钱",
                invitation_status="accepted",
                status="created",
                outcome_submitted=False,
            )
            other = Decision(
                couple_id=second.couple_id,
                created_by=users["C"].user_id,
                title="PRIVATE-COUPLE-TWO",
                invitation_status="accepted",
                status="created",
            )
            db.add_all([completed, pending, other])
            db.flush()
            self.completed_id = completed.case_id
            self.pending_id = pending.case_id
            self.other_id = other.case_id

            # Confirmed joint outcome is visible to the first couple only.
            # Private feedback is different for A and B, allowing us to detect
            # accidental disclosure of the other partner's raw rating.
            db.add_all([
                OutcomeReview(
                    case_id=completed.case_id,
                    user_id=users["A"].user_id,
                    confirmation="confirmed",
                    confirmation_at=now,
                    satisfaction_score=5,
                    would_repeat="yes",
                    resolved=True,
                    feedback_at=now,
                ),
                OutcomeReview(
                    case_id=completed.case_id,
                    user_id=users["B"].user_id,
                    confirmation="confirmed",
                    confirmation_at=now,
                    satisfaction_score=1,
                    would_repeat="no",
                    resolved=False,
                    feedback_at=now,
                ),
                CompromiseRecord(
                    case_id=completed.case_id,
                    compromising_user_id=users["B"].user_id,
                    supported_user_id=users["A"].user_id,
                    confirmed_revision=1,
                    created_at=now,
                ),
            ])
            for name, token in self.tokens.items():
                db.add(AuthSession(
                    user_id=users[name].user_id,
                    token_hash=sha256(token.encode("ascii")).hexdigest(),
                    created_at=now,
                    expires_at=now + timedelta(hours=2),
                    revoked_at=None,
                ))

        self.old_overrides = dict(app.dependency_overrides)

        def isolated_get_db():
            with self.session_factory() as db:
                yield db

        # Override only DB wiring, NOT get_current_user_id; every HTTP request
        # must pass the actual hashed-token authentication dependency.
        app.dependency_overrides[get_db] = isolated_get_db
        self.auth_patch = patch(
            "app.dependencies._session_factory", return_value=self.session_factory
        )
        self.auth_patch.start()
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        self.auth_patch.stop()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.old_overrides)
        self.engine.dispose()

    def headers(self, member):
        return {"Authorization": f"Bearer {self.tokens[member]}"}

    def get_as(self, member, path):
        return self.client.get(path, headers=self.headers(member))

    def assert_status(self, response, expected):
        self.assertEqual(response.status_code, expected, response.text)

    def test_legitimate_couple_can_read_own_records(self):
        base = f"/api/v1/decisions/{self.completed_id}"
        for member in ("A", "B"):
            self.assert_status(self.get_as(member, base), 200)
            self.assert_status(self.get_as(member, base + "/outcome"), 200)
            self.assert_status(self.get_as(member, base + "/recommendation"), 200)
            self.assert_status(self.get_as(member, base + "/outcome/reviews"), 200)
            bank = self.get_as(member, f"/api/v1/couples/{self.couple_one_id}/love-bank")
            self.assert_status(bank, 200)
            self.assertEqual(bank.json()["verified_decisions"], 1)

    def test_foreign_couple_cannot_read_decisions_outcome_or_love_bank(self):
        # User C has a valid token, but is linked to a DIFFERENT couple.
        paths = [
            f"/api/v1/decisions/{self.completed_id}",
            f"/api/v1/decisions/{self.pending_id}",
            f"/api/v1/decisions/{self.completed_id}/recommendation",
            f"/api/v1/decisions/{self.completed_id}/outcome",
            f"/api/v1/decisions/{self.completed_id}/outcome/reviews",
            f"/api/v1/couples/{self.couple_one_id}/love-bank",
            f"/api/v1/couples/{self.couple_one_id}/love-bank/history",
            f"/api/v1/couples/{self.couple_one_id}/love-bank/insights",
        ]
        for path in paths:
            with self.subTest(path=path):
                self.assert_status(self.get_as("C", path), 404)

    def test_foreign_couple_cannot_write_or_mutate_decisions(self):
        pending = f"/api/v1/decisions/{self.pending_id}"
        completed = f"/api/v1/decisions/{self.completed_id}"
        requests = [
            ("patch", pending + "/proposal", {"option": "FORGED", "reason": "FORGED"}),
            ("post", pending + "/outcome", {"final_choice": "option_a"}),
            ("post", pending + "/recommendation", None),
            ("post", pending + "/invitation/respond", {"action": "decline"}),
            ("post", completed + "/outcome/confirmation", {"confirmation": "disputed"}),
            ("post", completed + "/outcome/feedback", {
                "satisfaction_score": 1, "would_repeat": "no", "resolved": False,
            }),
        ]
        for method, path, payload in requests:
            with self.subTest(method=method, path=path):
                args = {"headers": self.headers("C")}
                if payload is not None:
                    args["json"] = payload
                response = getattr(self.client, method)(path, **args)
                self.assert_status(response, 404)

        # Read actual rows after the unauthorized POST/PATCH attempts.
        with self.session_factory() as db:
            pending_row = db.get(Decision, self.pending_id)
            completed_row = db.get(Decision, self.completed_id)
            self.assertEqual(pending_row.option_a, "吃饭")
            self.assertEqual(pending_row.option_b, "做饭")
            self.assertEqual(pending_row.status, "created")
            self.assertFalse(pending_row.outcome_submitted)
            self.assertIsNone(pending_row.final_choice)
            self.assertIsNone(pending_row.recommendation)
            self.assertEqual(completed_row.final_choice, "option_a")
            self.assertEqual(completed_row.status, "completed")
            self.assertEqual(db.scalar(select(func.count()).select_from(OutcomeReview)), 2)
            self.assertEqual(db.scalar(select(func.count()).select_from(CompromiseRecord)), 1)

    def test_foreign_couple_cannot_create_decision_with_stolen_couple_id(self):
        with self.session_factory() as db:
            before = db.scalar(select(func.count()).select_from(Decision))
        response = self.client.post(
            "/api/v1/decisions",
            headers=self.headers("C"),
            json={"couple_id": str(self.couple_one_id), "title": "FORGED DECISION"},
        )
        self.assert_status(response, 404)
        with self.session_factory() as db:
            after = db.scalar(select(func.count()).select_from(Decision))
        self.assertEqual(after, before)

    def test_my_decision_list_never_contains_other_couples(self):
        a = self.get_as("A", "/api/v1/decisions?limit=20")
        c = self.get_as("C", "/api/v1/decisions?limit=20")
        self.assert_status(a, 200)
        self.assert_status(c, 200)
        a_ids = {row["case_id"] for row in a.json()["decisions"]}
        c_ids = {row["case_id"] for row in c.json()["decisions"]}
        self.assertEqual(a_ids, {str(self.completed_id), str(self.pending_id)})
        self.assertEqual(c_ids, {str(self.other_id)})

    def test_partner_feedback_is_private_to_its_author(self):
        path = f"/api/v1/decisions/{self.completed_id}/outcome/reviews"
        a = self.get_as("A", path)
        b = self.get_as("B", path)
        self.assert_status(a, 200)
        self.assert_status(b, 200)
        self.assertEqual(a.json()["my_feedback"]["satisfaction_score"], 5)
        self.assertEqual(b.json()["my_feedback"]["satisfaction_score"], 1)
        self.assertEqual(a.json()["my_feedback"]["would_repeat"], "yes")
        self.assertEqual(b.json()["my_feedback"]["would_repeat"], "no")
        # Explicitly restrict the response schema so a future accidental
        # partner-rating field is caught instead of silently leaking data.
        allowed_keys = {
            "outcome_revision", "case_id", "final_choice", "reported_by",
            "my_confirmation", "my_feedback", "confirmation_count",
            "disputed_count", "feedback_count", "mutually_confirmed",
        }
        self.assertEqual(set(a.json()), allowed_keys)
        self.assertEqual(set(b.json()), allowed_keys)
        self.assertEqual(a.json()["feedback_count"], 2)
        self.assertEqual(b.json()["feedback_count"], 2)
        self.assert_status(self.get_as("C", path), 404)

    def test_anonymous_requests_to_private_endpoints_are_401(self):
        paths = [
            f"/api/v1/decisions/{self.completed_id}",
            f"/api/v1/decisions/{self.completed_id}/outcome/reviews",
            f"/api/v1/couples/{self.couple_one_id}/love-bank",
        ]
        for path in paths:
            with self.subTest(path=path):
                self.assert_status(self.client.get(path), 401)



    def _report_legacy_feedback(self, reporter):
        with self.session_factory.begin() as db:
            row = Decision(
                couple_id=self.couple_one_id,
                created_by=self.user_ids['A'],
                title='Legacy feedback privacy regression',
                option_a='Walk', reason_a='Exercise',
                option_b='Movie', reason_b='Rest',
                invitation_status='accepted', status='created',
                outcome_submitted=False,
            )
            db.add(row)
            db.flush()
            case_id = row.case_id
        private = dict(satisfaction_score=5, would_repeat='yes', resolved=True)
        if reporter == 'B':
            private = dict(satisfaction_score=1, would_repeat='no', resolved=False)
        path = f'/api/v1/decisions/{case_id}/outcome'
        response = self.client.post(
            path, headers=self.headers(reporter),
            json=dict(final_choice='option_a', **private),
        )
        self.assert_status(response, 201)
        for key, value in private.items():
            self.assertEqual(response.json()[key], value)
        return case_id, path, private

    def test_legacy_outcome_feedback_visible_only_to_reporter(self):
        for reporter, partner in [('A', 'B'), ('B', 'A')]:
            with self.subTest(reporter=reporter):
                case_id, path, private = self._report_legacy_feedback(reporter)
                with self.session_factory() as db:
                    row = db.get(Decision, case_id)
                    before = {c.name: getattr(row, c.name) for c in Decision.__table__.columns}
                own = self.get_as(reporter, path)
                other = self.get_as(partner, path)
                self.assert_status(own, 200)
                self.assert_status(other, 200)
                self.assertEqual(set(own.json()), set(other.json()))
                for key, value in own.json().items():
                    if key in private:
                        self.assertEqual(value, private[key])
                        self.assertIsNone(other.json()[key])
                    else:
                        self.assertEqual(value, other.json()[key])
                self.assert_status(self.get_as('C', path), 404)
                self.assert_status(self.client.get(path), 401)
                with self.session_factory() as db:
                    row = db.get(Decision, case_id)
                    after = {c.name: getattr(row, c.name) for c in Decision.__table__.columns}
                    self.assertEqual(before, after, 'GET must preserve stored legacy feedback')

    def test_legacy_outcome_and_personal_review_feedback_stay_separate(self):
        case_id, path, legacy = self._report_legacy_feedback('A')
        feedback = {
            'A': dict(satisfaction_score=2, would_repeat='maybe', resolved=False),
            'B': dict(satisfaction_score=4, would_repeat='no', resolved=True),
        }
        for actor, payload in feedback.items():
            response = self.client.post(
                path + '/feedback', headers=self.headers(actor), json=payload,
            )
            self.assert_status(response, 201)
        for actor, payload in feedback.items():
            review = self.get_as(actor, path + '/reviews')
            self.assert_status(review, 200)
            for key, value in payload.items():
                self.assertEqual(review.json()['my_feedback'][key], value)
            outcome = self.get_as(actor, path)
            self.assert_status(outcome, 200)
            for key, value in legacy.items():
                self.assertEqual(outcome.json()[key], value if actor == 'A' else None)
        self.assert_status(self.get_as('C', path + '/reviews'), 404)
        with self.session_factory() as db:
            row = db.get(Decision, case_id)
            for key, value in legacy.items():
                self.assertEqual(getattr(row, key), value)

    def test_revision_response_clears_legacy_feedback_without_losing_history(self):
        from app.models import OutcomeRevision
        case_id, path, legacy = self._report_legacy_feedback('A')
        disputed = self.client.post(
            path + '/confirmation', headers=self.headers('B'),
            json={'confirmation': 'disputed'},
        )
        self.assert_status(disputed, 201)
        payload = dict(expected_revision=1, final_choice='option_b', reason='Changed plan')
        denied = self.client.post(path + '/revision', headers=self.headers('B'), json=payload)
        self.assert_status(denied, 409)
        response = self.client.post(path + '/revision', headers=self.headers('A'), json=payload)
        self.assert_status(response, 200)
        self.assertEqual(response.json()['outcome_revision'], 2)
        for key in legacy:
            self.assertIsNone(response.json()[key])
        for actor in ('A', 'B'):
            result = self.get_as(actor, path)
            self.assert_status(result, 200)
            self.assertEqual(result.json()['final_choice'], 'option_b')
            for key in legacy:
                self.assertIsNone(result.json()[key])
        self.assert_status(self.get_as('C', path), 404)
        with self.session_factory() as db:
            history = db.query(OutcomeRevision).filter_by(case_id=case_id).one()
            self.assertEqual(history.old_reporter_score, legacy['satisfaction_score'])
            self.assertEqual(history.old_reporter_repeat, legacy['would_repeat'])
            self.assertEqual(history.old_reporter_resolved, legacy['resolved'])




    def _assert_invalid_session_cannot_read_or_submit(self, state):
        with self.session_factory.begin() as db:
            row = Decision(
                couple_id=self.couple_one_id, created_by=self.user_ids['A'],
                title='Invalid session write regression',
                option_a='Walk', reason_a='Exercise',
                option_b='Movie', reason_b='Rest',
                invitation_status='accepted', status='created',
                outcome_submitted=False,
            )
            db.add(row)
            db.flush()
            case_id = row.case_id
        path = f'/api/v1/decisions/{case_id}'
        self.assert_status(self.get_as('A', path), 200)
        digest = sha256(self.tokens['A'].encode('ascii')).hexdigest()
        with self.session_factory.begin() as db:
            session = db.scalar(select(AuthSession).where(AuthSession.token_hash == digest))
            original = (session.created_at, session.expires_at, session.revoked_at)
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            if state == 'expired':
                session.created_at = now - timedelta(days=2)
                session.expires_at = now - timedelta(days=1)
            elif state == 'revoked':
                session.revoked_at = now
            else:
                self.fail('Unknown session state')

        def snapshot():
            with self.engine.connect() as conn:
                return {
                    table.name: sorted(repr(tuple(row)) for row in conn.execute(select(table)))
                    for table in Base.metadata.sorted_tables
                }

        before = snapshot()
        try:
            requests = [
                ('get', path, {}),
                ('post', path + '/outcome', {'json': {'final_choice': 'option_a'}}),
            ]
            for method, target, kwargs in requests:
                with self.subTest(state=state, method=method):
                    response = getattr(self.client, method)(
                        target, headers=self.headers('A'), **kwargs,
                    )
                    self.assert_status(response, 401)
                    self.assertEqual(response.headers.get('www-authenticate'), 'Bearer')
                    self.assertNotIn('Invalid session write regression', response.text)
                    self.assertEqual(snapshot(), before, 'Rejected requests must not mutate any table')
        finally:
            with self.session_factory.begin() as db:
                session = db.scalar(select(AuthSession).where(AuthSession.token_hash == digest))
                session.created_at, session.expires_at, session.revoked_at = original

        # Restoring only the session must make the same valid request succeed.
        self.assert_status(self.get_as('A', path), 200)
        accepted = self.client.post(
            path + '/outcome', headers=self.headers('A'), json={'final_choice': 'option_a'},
        )
        self.assert_status(accepted, 201)
        with self.session_factory() as db:
            row = db.get(Decision, case_id)
            self.assertTrue(row.outcome_submitted)
            self.assertEqual(row.outcome_reported_by, self.user_ids['A'])

    def test_expired_session_cannot_read_or_submit_outcome(self):
        self._assert_invalid_session_cannot_read_or_submit('expired')

    def test_revoked_session_cannot_read_or_submit_outcome(self):
        self._assert_invalid_session_cannot_read_or_submit('revoked')




    def _permission_db_snapshot(self):
        with self.engine.connect() as conn:
            return {
                table.name: sorted(repr(tuple(row)) for row in conn.execute(select(table)))
                for table in Base.metadata.sorted_tables
            }

    def test_constraints_real_bearer_blocks_foreign_couple_and_preserves_sides(self):
        path = f'/api/v1/decisions/{self.pending_id}/constraints'
        for actor, amount in [('A', 1000), ('B', 2000)]:
            response = self.client.patch(
                path, headers=self.headers(actor),
                json={'budget_max_minor': amount, 'currency': 'CNY'},
            )
            self.assert_status(response, 200)
            self.assertEqual(response.json()['side'], actor)
            self.assertEqual(response.json()['submitted_by'], str(self.user_ids[actor]))

        before = self._permission_db_snapshot()
        for outsider in ('C', 'D'):
            for method, kwargs in [
                ('get', {}),
                ('patch', {'json': {'budget_max_minor': 3000, 'currency': 'CNY'}}),
            ]:
                with self.subTest(actor=outsider, method=method):
                    response = getattr(self.client, method)(
                        path, headers=self.headers(outsider), **kwargs,
                    )
                    self.assert_status(response, 404)
                    self.assertNotIn(str(self.pending_id), response.text)
                    self.assertEqual(self._permission_db_snapshot(), before)

        changed = self.client.patch(
            path, headers=self.headers('A'),
            json={'budget_max_minor': 1500, 'currency': 'CNY'},
        )
        self.assert_status(changed, 200)
        for actor in ('A', 'B'):
            overview = self.get_as(actor, path)
            self.assert_status(overview, 200)
            self.assertEqual(overview.json()['partner_a']['budget_max_minor'], 1500)
            self.assertEqual(overview.json()['partner_b']['budget_max_minor'], 2000)
            self.assertEqual(overview.json()['partner_a']['submitted_by'], str(self.user_ids['A']))
            self.assertEqual(overview.json()['partner_b']['submitted_by'], str(self.user_ids['B']))

    def test_revision_real_bearer_blocks_foreign_couple_without_mutations(self):
        from app.models import OutcomeRevision
        case_id, path, _ = self._report_legacy_feedback('A')
        disputed = self.client.post(
            path + '/confirmation', headers=self.headers('B'),
            json={'confirmation': 'disputed'},
        )
        self.assert_status(disputed, 201)
        payload = dict(expected_revision=1, final_choice='option_b', reason='Valid correction')
        before = self._permission_db_snapshot()
        for actor, status in [('C', 404), ('D', 404), ('B', 409)]:
            with self.subTest(actor=actor):
                response = self.client.post(
                    path + '/revision', headers=self.headers(actor), json=payload,
                )
                self.assert_status(response, status)
                if status == 404:
                    self.assertNotIn(str(case_id), response.text)
                self.assertEqual(self._permission_db_snapshot(), before)

        accepted = self.client.post(
            path + '/revision', headers=self.headers('A'), json=payload,
        )
        self.assert_status(accepted, 200)
        self.assertEqual(accepted.json()['outcome_revision'], 2)
        with self.session_factory() as db:
            history = db.query(OutcomeRevision).filter_by(case_id=case_id).one()
            self.assertEqual(history.revised_by, self.user_ids['A'])
            self.assertEqual(history.revision, 2)
        after = self._permission_db_snapshot()
        stale = self.client.post(
            path + '/revision', headers=self.headers('A'), json=payload,
        )
        self.assert_status(stale, 409)
        self.assertEqual(self._permission_db_snapshot(), after)



if __name__ == "__main__":
    unittest.main(verbosity=2)
