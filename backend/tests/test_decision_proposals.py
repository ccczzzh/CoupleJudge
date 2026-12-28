r"""Step 7 corrected: Partner A authors Option A, Partner B authors Option B."""
import unittest
from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, configure_mappers

from app.models.base import Base
from app.models.user import User
from app.models.couple import Couple
from app.models.decision import Decision
from app.models.current_couple_membership import CurrentCoupleMembership
from app.models.compromise_record import CompromiseRecord  # noqa: F401
from app.models.notification import Notification  # noqa: F401
from app.services.decision_proposals import submit_partner_proposal, proposals_revealed
from app.api.decisions import list_my_decisions, read_decision
from app.api.decision_invitations import get_pending_invitations
from app.api.decision_constraints import get_constraints
from app.api.recommendations import create_recommendation, get_recommendation
from app.services.decision_constraints import submit_constraints
from app.services.decision_outcomes import report_outcome
from app.services.outcome_revisions import revise_disputed_outcome
from app.schemas.decision_constraints import ConstraintInput
from app.schemas.outcomes import OutcomeInput
from app.schemas.outcome_revisions import RevisionInput
from fastapi import HTTPException


class TestPartnerProposals(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine('sqlite+pysqlite:///:memory:')
        @event.listens_for(self.engine, 'connect')
        def fk_on(connection, _record):
            connection.execute('PRAGMA foreign_keys=ON')
        configure_mappers()
        Base.metadata.create_all(self.engine)

    def tearDown(self):
        self.engine.dispose()

    def new_case(self, s):
        a, b, stranger = User(user_name='甲'), User(user_name='乙'), User(user_name='其他人')
        s.add_all([a, b, stranger]); s.flush()
        couple = Couple(partner_a_id=a.user_id, partner_b_id=b.user_id, status='active')
        s.add(couple); s.flush()
        decision = Decision(created_by=a.user_id, couple_id=couple.couple_id, title='晚餐')
        s.add(decision); s.flush()
        return a, b, stranger, couple, decision

    def test_partner_b_proposes_first_and_a_owns_only_a(self):
        with Session(self.engine) as s:
            a, b, _, _, d = self.new_case(s)
            self.assertEqual(submit_partner_proposal(s, case_id=d.case_id, actor_user_id=b.user_id,
                option='烧烤', reason='想吃肉'), 'B')
            self.assertEqual(submit_partner_proposal(s, case_id=d.case_id, actor_user_id=a.user_id,
                option='火锅', reason='想吃辣'), 'A')
            s.commit()
            stored=s.scalar(select(Decision).where(Decision.case_id==d.case_id))
            self.assertEqual((stored.option_a, stored.reason_a), ('火锅', '想吃辣'))
            self.assertEqual((stored.option_b, stored.reason_b), ('烧烤', '想吃肉'))
            self.assertEqual(len(stored.compromise_records), 0)

    def test_partner_a_updates_a_without_overwriting_b(self):
        with Session(self.engine) as s:
            a, b, _, _, d = self.new_case(s)
            submit_partner_proposal(s, case_id=d.case_id, actor_user_id=b.user_id, option='烧烤')
            submit_partner_proposal(s, case_id=d.case_id, actor_user_id=a.user_id, option='火锅')
            submit_partner_proposal(s, case_id=d.case_id, actor_user_id=a.user_id, option='面条')
            self.assertEqual(d.option_a, '面条')
            self.assertEqual(d.option_b, '烧烤')

    def test_outsider_rejected(self):
        with Session(self.engine) as s:
            a, b, outsider, _, d = self.new_case(s)
            with self.assertRaises(PermissionError):
                submit_partner_proposal(s, case_id=d.case_id, actor_user_id=outsider.user_id, option='其他')
            self.assertIsNone(d.option_a)
            self.assertIsNone(d.option_b)

    def test_empty_proposal_and_non_existing_case_rejected(self):
        with Session(self.engine) as s:
            a, _, _, _, d = self.new_case(s)
            with self.assertRaises(ValueError):
                submit_partner_proposal(s, case_id=d.case_id, actor_user_id=a.user_id, option='  ')
            with self.assertRaises(ValueError):
                submit_partner_proposal(s, case_id=uuid4(), actor_user_id=a.user_id, option='火锅')

    def test_no_proposal_changes_after_recommendation_or_unlinked(self):
        with Session(self.engine) as s:
            a, _, _, couple, d = self.new_case(s)
            d.status='recommended';s.flush()
            with self.assertRaises(ValueError):
                submit_partner_proposal(s, case_id=d.case_id, actor_user_id=a.user_id, option='火锅')
            d.status='created'; couple.status='unlinked';s.flush()
            with self.assertRaises(ValueError):
                submit_partner_proposal(s, case_id=d.case_id, actor_user_id=a.user_id, option='火锅')


    def test_blind_proposal_both_submission_orders_and_edit(self):
        for first_side in ("A", "B"):
            with self.subTest(first_side=first_side), Session(self.engine) as s:
                a, b, stranger, _, d = self.new_case(s)
                d.invitation_status = "accepted"
                first, second = (a, b) if first_side == "A" else (b, a)
                first_key, second_key = first_side.lower(), "b" if first_side == "A" else "a"
                submit_partner_proposal(s, case_id=d.case_id, actor_user_id=first.user_id,
                                        option="first", reason="first reason")
                own = read_decision(d.case_id, first.user_id, s).model_dump()
                other = read_decision(d.case_id, second.user_id, s).model_dump()
                self.assertEqual(own["option_" + first_key], "first")
                self.assertEqual(own["reason_" + first_key], "first reason")
                self.assertTrue(own["my_proposal_submitted"])
                self.assertFalse(own["partner_proposal_submitted"])
                self.assertIsNone(other["option_" + first_key])
                self.assertIsNone(other["reason_" + first_key])
                self.assertTrue(other["partner_proposal_submitted"])
                self.assertFalse(other["my_proposal_submitted"])
                with self.assertRaises(HTTPException) as error:
                    read_decision(d.case_id, stranger.user_id, s)
                self.assertEqual(error.exception.status_code, 404)
                submit_partner_proposal(s, case_id=d.case_id, actor_user_id=second.user_id,
                                        option="second", reason="second reason")
                for member in (a, b):
                    view = read_decision(d.case_id, member.user_id, s).model_dump()
                    self.assertEqual(view["option_" + first_key], "first")
                    self.assertEqual(view["reason_" + second_key], "second reason")
                    self.assertTrue(view["my_proposal_submitted"])
                    self.assertTrue(view["partner_proposal_submitted"])
                submit_partner_proposal(s, case_id=d.case_id, actor_user_id=first.user_id,
                                        option="edited", reason="edited reason")
                self.assertEqual(read_decision(d.case_id, second.user_id, s).model_dump()
                                 ["option_" + first_key], "edited")
                self.assertEqual(getattr(d, "option_" + second_key), "second")
                d.status = "recommended"
                with self.assertRaises(ValueError):
                    submit_partner_proposal(s, case_id=d.case_id, actor_user_id=first.user_id,
                                            option="locked", reason="locked")

    def test_pending_declined_and_incomplete_legacy_hide_text(self):
        with Session(self.engine) as s:
            a, b, _, couple, d = self.new_case(s)
            d.option_a, d.reason_a = "private", "reason"
            d.option_b, d.reason_b = "own", "own reason"
            for status in ("pending", "declined"):
                d.invitation_status = status
                s.flush()
                self.assertFalse(proposals_revealed(d))
                self.assertIsNone(read_decision(d.case_id, b.user_id, s).option_a)
                self.assertEqual(read_decision(d.case_id, b.user_id, s).option_b, "own")
                if status == "pending":
                    pending = get_pending_invitations(b.user_id, s, locked_couple_id=couple.couple_id)
                    self.assertEqual(len(pending.invitations), 1)
                    self.assertIsNone(pending.invitations[0].option_a)
                    self.assertIsNone(pending.invitations[0].reason_a)
            d.invitation_status, d.reason_b = None, "  "
            self.assertFalse(proposals_revealed(d))
            self.assertIsNone(read_decision(d.case_id, b.user_id, s).option_a)
            self.assertEqual(read_decision(d.case_id, a.user_id, s).option_a, "private")
            self.assertFalse(read_decision(d.case_id, a.user_id, s).partner_proposal_submitted)

    def test_invitee_detail_and_history_agree_across_invitation_states(self):
        for side in ("a", "b"):
            with self.subTest(inviter=side), Session(self.engine) as s:
                a, b, _, couple, decision = self.new_case(s)
                inviter, invitee = (a, b) if side == "a" else (b, a)
                decision.created_by = inviter.user_id
                # Legacy rows may already contain text while the invitation is pending.
                setattr(decision, "option_" + side, "private option")
                setattr(decision, "reason_" + side, "private reason")
                other = "b" if side == "a" else "a"
                setattr(decision, "option_" + other, "own option")
                for state, complete in (("pending", True), ("declined", True),
                                        ("accepted", False), ("accepted", True)):
                    decision.invitation_status = state
                    setattr(decision, "reason_" + other, "own reason" if complete else " ")
                    s.flush()
                    detail = read_decision(decision.case_id, invitee.user_id, s)
                    pending = get_pending_invitations(invitee.user_id, s, locked_couple_id=couple.couple_id)
                    self.assertEqual(pending.invitations, [detail] if state == "pending" else [])
                    visible = state == "accepted" and complete
                    self.assertEqual(getattr(detail, "option_" + side), "private option" if visible else None)
                    self.assertEqual(getattr(detail, "reason_" + side), "private reason" if visible else None)
                    page = list_my_decisions(limit=1, offset=0, actor=invitee.user_id,
                                             db=s, locked_couple_id=couple.couple_id)
                    item, = page.decisions
                    self.assertEqual(item.case_id, detail.case_id)
                    self.assertEqual(item.invitation_status, state)
                    self.assertEqual(item.my_proposal_submitted, complete)
                    self.assertEqual(item.my_proposal_submitted, detail.my_proposal_submitted)
                    self.assertTrue(item.partner_proposal_submitted)
                    self.assertEqual(item.partner_proposal_submitted, detail.partner_proposal_submitted)
                    self.assertNotIn("private option", item.model_dump_json())
                    self.assertNotIn("private reason", item.model_dump_json())

    def test_conditions_reveal_only_after_both_condition_saves(self):
        for first_side in ("A", "B"):
            with self.subTest(first_side=first_side), Session(self.engine) as s:
                a, b, stranger, _, d = self.new_case(s)
                d.invitation_status = "accepted"
                for member in (a, b):
                    submit_partner_proposal(s, case_id=d.case_id, actor_user_id=member.user_id,
                                            option="option", reason="reason")
                first, second = (a, b) if first_side == "A" else (b, a)
                first_key = "partner_" + first_side.lower()
                second_key = "partner_b" if first_side == "A" else "partner_a"
                submit_constraints(s, case_id=d.case_id, actor=first.user_id,
                                   payload=ConstraintInput(currency="GBP", budget_max_minor=100))
                own = get_constraints(d.case_id, first.user_id, s).model_dump()
                other = get_constraints(d.case_id, second.user_id, s).model_dump()
                self.assertEqual(own[first_key]["budget_max_minor"], 100)
                self.assertIsNone(other[first_key])
                self.assertTrue(other[first_key + "_saved"])
                self.assertFalse(other[second_key + "_saved"])
                with self.assertRaises(HTTPException) as error:
                    get_constraints(d.case_id, stranger.user_id, s)
                self.assertEqual(error.exception.status_code, 404)
                submit_constraints(s, case_id=d.case_id, actor=second.user_id,
                                   payload=ConstraintInput(currency="GBP", budget_max_minor=200))
                for member in (a, b):
                    view = get_constraints(d.case_id, member.user_id, s).model_dump()
                    self.assertEqual(view[first_key]["budget_max_minor"], 100)
                    self.assertEqual(view[second_key]["budget_max_minor"], 200)
                    self.assertTrue(view[first_key + "_saved"])
                    self.assertTrue(view[second_key + "_saved"])
                submit_constraints(s, case_id=d.case_id, actor=first.user_id,
                                   payload=ConstraintInput(currency="GBP", budget_max_minor=300))
                self.assertEqual(get_constraints(d.case_id, second.user_id, s).model_dump()
                                 [first_key]["budget_max_minor"], 300)

    def test_incomplete_legacy_derived_responses_fail_closed(self):
        with Session(self.engine) as s:
            a, b, _, _, d = self.new_case(s)
            d.option_a, d.reason_a = "hidden", "private reason"
            d.option_b, d.reason_b = "other", None
            d.recommendation, d.recommendation_reason = "hidden", "private reason"
            s.flush()
            with self.assertRaises(HTTPException) as error:
                get_recommendation(d.case_id, b.user_id, s)
            self.assertEqual(error.exception.status_code, 404)
            with self.assertRaises(ValueError):
                report_outcome(s, case_id=d.case_id, actor=b.user_id,
                               data=OutcomeInput(final_choice="option_a"))
            self.assertFalse(d.outcome_submitted)
            # Already shared historical outcome is not rewritten or deleted.
            d.outcome_submitted, d.final_choice = True, "other"
            d.final_decision, d.outcome_reported_by = "old shared result", b.user_id
            d.status = "completed"
            s.flush()
            with self.assertRaises(ValueError):
                revise_disputed_outcome(s, case_id=d.case_id, actor=b.user_id,
                    data=RevisionInput(expected_revision=d.outcome_revision,
                                       final_choice="option_a", reason="correction"))
            self.assertEqual(d.final_decision, "old shared result")


    def test_recommendation_post_reveal_gate(self):
        # The supervised HTTP entrypoint requires MySQL. Exercise its actual
        # POST handler with the real SQLite write scope and current membership,
        # not an unrestricted alternate production route or a mocked service.
        for invitation_status in ("unknown", "pending", "declined", None, "accepted"):
            with self.subTest(invitation_status=invitation_status):
                with Session(self.engine) as s:
                    a, b, _, couple, d = self.new_case(s)
                    a.is_couple_linked = b.is_couple_linked = True
                    now = datetime.now(timezone.utc).replace(tzinfo=None)
                    s.add_all([
                        CurrentCoupleMembership(user_id=a.user_id, couple_id=couple.couple_id,
                                                side="A", created_at=now),
                        CurrentCoupleMembership(user_id=b.user_id, couple_id=couple.couple_id,
                                                side="B", created_at=now),
                    ])
                    d.invitation_status = invitation_status
                    d.option_a, d.reason_a = "A private sentinel", "A reason"
                    d.option_b, d.reason_b = "B option", "B reason"
                    case_id, actor = d.case_id, b.user_id
                    s.commit()
                allowed = invitation_status in (None, "accepted")
                with Session(self.engine) as s:
                    if allowed:
                        result = create_recommendation(case_id, actor=actor, db=s, payload=None)
                        self.assertEqual(result.status, "recommended")
                        self.assertTrue(result.recommendation)
                    else:
                        with self.assertRaises(HTTPException) as error:
                            create_recommendation(case_id, actor=actor, db=s, payload=None)
                        self.assertEqual(error.exception.status_code, 409)
                        self.assertNotIn("A private sentinel", str(error.exception.detail))
                with Session(self.engine) as s:
                    stored = s.get(Decision, case_id)
                    if allowed:
                        self.assertEqual(stored.status, "recommended")
                        self.assertEqual(stored.recommendation, result.recommendation)
                    else:
                        self.assertEqual(stored.status, "created")
                        for field in ("recommendation", "recommendation_reason",
                                      "recommendation_rule_version", "recommendation_strategy",
                                      "recommendation_category"):
                            self.assertIsNone(getattr(stored, field), field)


if __name__ == '__main__':
    unittest.main()
