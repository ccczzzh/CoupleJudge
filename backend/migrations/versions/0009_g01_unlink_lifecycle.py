"""G01: SQLite unlink lifecycle -- REVIEW DRAFT, EXECUTION DISABLED.

Revision ID: 0009_g01_unlink_lifecycle
Revises: 0008_wechat_auth_sessions

This is an intentionally non-runnable migration *draft*. The upgrade entry
point fails closed. No live/dev SQLite, MySQL, or backups are authorized for
migration by the presence of this file. Activation requires separate explicit
approval, synthetic upgrade tests, legacy-data conflict checks, and backup
review. In particular do not turn the draft into a runnable migration by
simply removing the guard without validating every schema operation.

Existing 'unlinked' couples may lack unlink timestamp/method. Never invent
those historical values. Current membership created_at is a *new mapping
creation time* rather than a reconstructed historical relationship date.
"""
from datetime import datetime, timezone
from uuid import UUID

from alembic import op
import sqlalchemy as sa

revision = "0009_g01_unlink_lifecycle"
down_revision = "0008_wechat_auth_sessions"
branch_labels = None
depends_on = None


def upgrade() -> None:
    raise RuntimeError(
        "STOP: G01 SQLite 0009 is a NON-EXECUTABLE review draft. "
        "Requires separately approved isolated synthetic migration testing."
    )


def downgrade() -> None:
    raise RuntimeError(
        "STOP: destructive rollback of G01 lifecycle and audit data is prohibited."
    )


def _review_only_validate_old_memberships(connection):
    """Proposed *read-only* preflight; never silently repair inconsistent users.

    Return (user_id, couple_id, side) for uniquely bound active/paused pairs.
    Any disagreement between the old Boolean and the authoritative couple
    membership data is an immediate STOP requiring manual review.
    """
    active = connection.execute(sa.text(
        "SELECT couple_id, partner_a_id, partner_b_id FROM couples "
        "WHERE status IN ('active','paused')"
    )).mappings().all()
    seen = {}
    for row in active:
        a, b, couple_id = row["partner_a_id"], row["partner_b_id"], row["couple_id"]
        if a == b or a in seen or b in seen:
            raise RuntimeError("STOP: duplicate/self active or paused membership")
        seen[a] = (couple_id, "A")
        seen[b] = (couple_id, "B")

    users = connection.execute(sa.text(
        "SELECT user_id, is_couple_linked FROM users"
    )).mappings().all()
    all_user_ids = set()
    for row in users:
        uid = row["user_id"]
        all_user_ids.add(uid)
        if bool(row["is_couple_linked"]) != (uid in seen):
            raise RuntimeError("STOP: existing user linked flag is inconsistent")
    if set(seen) - all_user_ids:
        raise RuntimeError("STOP: couple refers to a missing user")
    return [(uid, couple, side) for uid, (couple, side) in seen.items()]


def _review_only_upgrade_blueprint() -> None:
    """Reference-only DDL sequence; NOT invoked by upgrade().

    This routine MUST NOT be called manually. Review its schema parity with
    app.models and test only on new synthetic SQLite when separately approved.
    """
    connection = op.get_bind()
    if connection.dialect.name != "sqlite":
        raise RuntimeError("STOP: 0009 SQLite design cannot target another database")

    # Preflight before any DDL: detect ambiguous current memberships.
    members = _review_only_validate_old_memberships(connection)

    op.add_column("couples", sa.Column("unlinked_at", sa.DateTime(), nullable=True))
    op.add_column("couples", sa.Column("unlink_method", sa.String(16), nullable=True))
    op.add_column("couples", sa.Column(
        "version", sa.Integer(), nullable=False, server_default=sa.text("0")
    ))

    # SQLite ADD COLUMN cannot add table CHECK constraints in place. The
    # existing couples schema is left intact; equivalent checks for future
    # inserts/updates are placed in triggers below, avoiding a risky table
    # rebuild while old decisions reference couples via foreign keys.
    op.create_table(
        "current_couple_memberships",
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.user_id"), primary_key=True),
        sa.Column("couple_id", sa.Uuid(), sa.ForeignKey("couples.couple_id"), nullable=False),
        sa.Column("side", sa.String(1), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint("side IN ('A','B')", name=op.f("ck_current_couple_memberships_ck_current_membership_side")),
        sa.UniqueConstraint("couple_id", "side", name="uq_current_membership_couple_side"),
    )
    op.create_index(
        "ix_current_couple_memberships_couple_id", "current_couple_memberships", ["couple_id"]
    )

    op.create_table(
        "couple_unlink_requests",
        sa.Column("request_id", sa.Uuid(), primary_key=True),
        sa.Column("couple_id", sa.Uuid(), sa.ForeignKey("couples.couple_id"), nullable=False),
        sa.Column("requester_user_id", sa.Uuid(), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("responder_user_id", sa.Uuid(), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("pending_slot", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("expires_at", sa.DateTime(), nullable=False),
        sa.Column("responded_at", sa.DateTime(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "status IN ('pending','accepted','rejected','cancelled','expired','superseded')",
            name=op.f("ck_couple_unlink_requests_ck_unlink_request_status"),
        ),
        sa.CheckConstraint(
            "(status = 'pending' AND pending_slot IS NOT NULL AND pending_slot = 1) OR "
            "(status <> 'pending' AND pending_slot IS NULL)",
            name=op.f("ck_couple_unlink_requests_ck_unlink_request_pending_slot"),
        ),
        sa.CheckConstraint("requester_user_id <> responder_user_id", name=op.f("ck_couple_unlink_requests_ck_unlink_request_distinct_users")),
        sa.CheckConstraint("expires_at > created_at", name=op.f("ck_couple_unlink_requests_ck_unlink_request_expiry")),
        sa.CheckConstraint("version >= 0", name=op.f("ck_couple_unlink_requests_ck_unlink_request_version")),
        sa.UniqueConstraint("couple_id", "pending_slot", name="uq_unlink_request_one_pending"),
    )
    op.create_index("ix_couple_unlink_requests_couple_id", "couple_unlink_requests", ["couple_id"])

    op.create_table(
        "couple_lifecycle_events",
        sa.Column("event_id", sa.Uuid(), primary_key=True),
        sa.Column("couple_id", sa.Uuid(), sa.ForeignKey("couples.couple_id"), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("request_id", sa.Uuid(), sa.ForeignKey("couple_unlink_requests.request_id")),
        sa.Column("event_type", sa.String(30), nullable=False),
        sa.Column("occurred_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "event_type IN ('unlink_requested','unlink_accepted','unlink_rejected',"
            "'unlink_cancelled','unlink_expired','unlink_superseded','safety_exit')",
            name=op.f("ck_couple_lifecycle_events_ck_couple_lifecycle_event_type"),
        ),
    )
    op.create_index("ix_couple_lifecycle_events_couple_id", "couple_lifecycle_events", ["couple_id"])

    op.create_table(
        "couple_operation_idempotency",
        sa.Column("record_id", sa.Uuid(), primary_key=True),
        sa.Column("couple_id", sa.Uuid(), sa.ForeignKey("couples.couple_id"), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), sa.ForeignKey("users.user_id"), nullable=False),
        sa.Column("operation", sa.String(40), nullable=False),
        sa.Column("key_digest", sa.String(64), nullable=False),
        sa.Column("payload_digest", sa.String(64), nullable=False),
        sa.Column("result_status", sa.String(30), nullable=False),
        sa.Column("result_request_id", sa.Uuid(), sa.ForeignKey("couple_unlink_requests.request_id")),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.UniqueConstraint(
            "couple_id", "actor_user_id", "operation", "key_digest",
            name="uq_couple_operation_idempotency_scope",
        ),
        sa.CheckConstraint(
            "operation IN ('create_request','respond','cancel','safety_exit')",
            name=op.f("ck_couple_operation_idempotency_ck_couple_operation_idempotency_operation"),
        ),
    )

    # Insert only fully verified current relationship rows; never rewrite a
    # users.is_couple_linked flag or historical couples/decisions. The time is
    # when THIS membership mapping is materialised, not the original link.
    membership = sa.table(
        "current_couple_memberships",
        sa.column("user_id", sa.Uuid()), sa.column("couple_id", sa.Uuid()),
        sa.column("side", sa.String(1)), sa.column("created_at", sa.DateTime()),
    )
    created_at = datetime.now(timezone.utc).replace(tzinfo=None)
    if members:
        connection.execute(membership.insert(), [
            {"user_id": UUID(str(uid)), "couple_id": UUID(str(couple)),
             "side": side, "created_at": created_at}
            for uid, couple, side in members
        ])

    # Triggers enforce current-state integrity without rebuilding couples.
    # Existing legacy terminal rows remain NULL/NULL but cannot be revived or
    # have their terminal proof silently overwritten.
    op.execute(sa.text("""
        CREATE TRIGGER g01_couples_guard_insert
        BEFORE INSERT ON couples
        FOR EACH ROW BEGIN
          SELECT RAISE(ABORT, 'G01 invalid couple lifecycle insert')
          WHERE NEW.version IS NULL OR NEW.version < 0
             OR (NEW.status <> 'unlinked' AND
                 (NEW.unlinked_at IS NOT NULL OR NEW.unlink_method IS NOT NULL))
             OR (NEW.status = 'unlinked' AND
                 (NEW.unlinked_at IS NULL OR NEW.unlink_method NOT IN ('mutual','safety')))
             OR ((NEW.unlinked_at IS NULL) <> (NEW.unlink_method IS NULL));
        END
    """))
    op.execute(sa.text("""
        CREATE TRIGGER g01_couples_guard_update
        BEFORE UPDATE ON couples
        FOR EACH ROW BEGIN
          SELECT RAISE(ABORT, 'G01 terminal couple is immutable')
          WHERE OLD.status = 'unlinked';
          SELECT RAISE(ABORT, 'G01 invalid couple lifecycle update')
          WHERE NEW.version IS NULL OR NEW.version < 0
             OR (NEW.status <> 'unlinked' AND
                 (NEW.unlinked_at IS NOT NULL OR NEW.unlink_method IS NOT NULL))
             OR ((NEW.unlinked_at IS NULL) <> (NEW.unlink_method IS NULL))
             OR (OLD.status <> 'unlinked' AND NEW.status = 'unlinked' AND
                 (NEW.unlinked_at IS NULL
                  OR NEW.unlink_method NOT IN ('mutual','safety')
                  OR NEW.version <> OLD.version + 1));
        END
    """))
    op.execute(sa.text("""
        CREATE TRIGGER g01_lifecycle_events_immutable_update
        BEFORE UPDATE ON couple_lifecycle_events BEGIN
          SELECT RAISE(ABORT, 'G01 audit events cannot be modified');
        END
    """))
    op.execute(sa.text("""
        CREATE TRIGGER g01_lifecycle_events_immutable_delete
        BEFORE DELETE ON couple_lifecycle_events BEGIN
          SELECT RAISE(ABORT, 'G01 audit events cannot be deleted');
        END
    """))
