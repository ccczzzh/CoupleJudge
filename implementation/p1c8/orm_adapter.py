"""P1C-8 TEMP-only adapter for the original Main invite-revoke flow.

P1C-7 read-only auth and couples lookup remain unchanged. The original
revoke_couple_invite(db, ...) function is used; its single pending->revoked
mutation is staged in memory and applied ONLY by a service-side atomic
typed command when the outer original "with db.begin()" successfully exits.

This is NOT a generic ORM transaction or production admission scheme.
"""
from __future__ import annotations

from contextvars import ContextVar
from types import SimpleNamespace

from fastapi import HTTPException
from app.models import CoupleInvite
from p1c7_orm_adapter import (
    RemoteReadonlySession, UnsupportedRemoteORM, _exact_equal,
)

# This value is set once per request by a disposable ASGI wrapper,
# BEFORE FastAPI hops between asynchronous and synchronous worker threads.
# Session captures it on creation, never relies on a mutable global user_id.
# Production workers do not import this test-only module.
request_auth_digest = ContextVar("p1c8c_request_auth_digest", default=None)


def _is_digest(value):
    return (type(value) is str and len(value) == 64
            and all(c in "0123456789abcdef" for c in value))


def _match_invite(statement):
    try:
        entities = statement.column_descriptions
        if len(entities) != 1 or entities[0].get("entity") is not CoupleInvite:
            raise UnsupportedRemoteORM("P1C8_UNEXPECTED_INVITE_ENTITY")
        if (getattr(statement, "_limit_clause", None) is not None
                or getattr(statement, "_offset_clause", None) is not None
                or getattr(statement, "_distinct", False)
                or getattr(statement, "_setup_joins", ())
                or getattr(statement, "_order_by_clauses", ())
                or getattr(statement, "_group_by_clauses", ())
                or getattr(statement, "_having_criteria", ())
                or getattr(statement, "_for_update_arg", None) is not None):
            raise UnsupportedRemoteORM("P1C8_UNEXPECTED_INVITE_QUERY_SHAPE")
        value = _exact_equal(
            statement.whereclause, CoupleInvite.__table__.c.code_hash)
    except (AttributeError, TypeError, KeyError, ValueError) as exc:
        raise UnsupportedRemoteORM("P1C8_UNEXPECTED_INVITE_SQL_AST") from exc
    if (type(value) is not str or len(value) != 64
            or any(c not in "0123456789abcdef" for c in value)):
        raise UnsupportedRemoteORM("P1C8_INVALID_INVITE_DIGEST")
    return value


class _OneWriteTransaction:
    def __init__(self, session):
        self.session = session

    def __enter__(self):
        session = self.session
        if session.closed or session.role != "api" or session._tx_active:
            raise UnsupportedRemoteORM("P1C8_NESTED_OR_INVALID_TRANSACTION")
        if not _is_digest(session._auth_digest):
            raise HTTPException(status_code=503, detail="请求认证上下文缺失")
        session._tx_active = True
        session.events.append("p1c8-begin")
        return session

    def __exit__(self, error_type, error, traceback):
        session = self.session
        try:
            if error_type is not None:
                session.events.append("p1c8-discard")
                return False
            session._commit_one_revoke()
            return False
        finally:
            session._tx_active = False
            session._staged = None
            session._flushed = False


class RemoteInviteRevokeSession(RemoteReadonlySession):
    def __init__(self, root, events):
        super().__init__(root, events)
        self._tx_active = False
        self._staged = None
        self._flushed = False
        self._auth_digest = request_auth_digest.get() if self.role == "api" else None

    def begin(self):
        return _OneWriteTransaction(self)

    def begin_nested(self, *args, **kwargs):
        raise UnsupportedRemoteORM("P1C8_NO_REMOTE_SAVEPOINTS")

    def scalar(self, statement):
        if self.role == "api":
            try:
                descriptors = statement.column_descriptions
                invite_query = (len(descriptors) == 1
                                and descriptors[0].get("entity") is CoupleInvite)
            except (AttributeError, TypeError, KeyError):
                invite_query = False
            if invite_query:
                try:
                    if not self._tx_active or self._staged is not None:
                        raise UnsupportedRemoteORM("P1C8_UNEXPECTED_INVITE_READ")
                    digest = _match_invite(statement)
                except UnsupportedRemoteORM as exc:
                    raise HTTPException(
                        status_code=503, detail="不支持的数据库事务操作") from exc
                self.events.append("p1c8-typed-invite-lookup")
                row = self._request({"op": "lookup_invite", "digest": digest})
                if row is None:
                    return None
                if (type(row) is not dict
                        or row.get("code_hash") != digest
                        or row.get("status") not in ("pending", "revoked")):
                    raise HTTPException(status_code=503, detail="数据库响应无效")
                invitation = SimpleNamespace(
                    code_hash=digest,
                    inviter_user_id=self._valid_uuid(row.get("inviter_user_id")),
                    status=row["status"],
                )
                self._staged = {
                    "invite": invitation,
                    "digest": digest,
                    "actor": str(invitation.inviter_user_id),
                    "original_status": invitation.status,
                }
                return invitation
        return super().scalar(statement)

    @staticmethod
    def _valid_uuid(value):
        from uuid import UUID
        try:
            parsed = UUID(value)
            if str(parsed) != value:
                raise ValueError("noncanonical")
            return parsed
        except (TypeError, ValueError, AttributeError) as exc:
            raise HTTPException(status_code=503, detail="数据库响应无效") from exc

    def flush(self, *args, **kwargs):
        if (args or kwargs or self.closed or not self._tx_active
                or self.role != "api" or self._staged is None):
            raise UnsupportedRemoteORM("P1C8_UNSUPPORTED_FLUSH")
        pending = self._staged
        item = pending["invite"]
        if (pending["original_status"] != "pending"
                or item.status != "revoked"
                or item.code_hash != pending["digest"]
                or str(item.inviter_user_id) != pending["actor"]
                or self._flushed):
            raise UnsupportedRemoteORM("P1C8_ONLY_PENDING_TO_REVOKED")
        self._flushed = True
        self.events.append("p1c8-flush-staged-only")

    def _commit_one_revoke(self):
        if self._staged is None and not self._flushed:
            # No successful mutation was attempted (e.g. a read-only check).
            self.events.append("p1c8-empty-transaction")
            return
        if (self._staged is None or not self._flushed
                or self._staged["invite"].status != "revoked"):
            raise UnsupportedRemoteORM("P1C8_INCOMPLETE_MUTATION_REJECTED")
        packet = {
            "op": "revoke_invite_atomic",
            "digest": self._staged["digest"],
            # Only an opaque digest of the request's original bearer is
            # transported. The service, not this process, derives user_id.
            "auth_digest": self._auth_digest,
        }
        # Retain the typed service refusal code in disposable CI events.
        # Never return backend internals to the HTTP client or print tokens.
        try:
            from p1c7_orm_adapter import request, endpoint_for, PeerError
            response = request(endpoint_for(self.root), packet, timeout=5)
        except (PeerError, OSError, ValueError) as exc:
            self.events.append("p1c8c-write-transport-unavailable")
            raise HTTPException(status_code=503,
                                detail="独立数据库服务不可用") from exc
        if response.get("ok") is not True:
            self.events.append("p1c8c-write-refused:" +
                               str(response.get("error", "unknown"))[:90])
            raise HTTPException(status_code=503,
                                detail="数据库服务拒绝操作")
        if response.get("value") != "REVOKED":
            raise HTTPException(status_code=503, detail="事务提交状态异常")
        self.events.append("p1c8-service-atomic-commit")

    def execute(self, *args, **kwargs):
        raise UnsupportedRemoteORM("P1C8_NO_GENERIC_EXECUTE")
    def add(self, *args, **kwargs):
        raise UnsupportedRemoteORM("P1C8_NO_GENERIC_ADD")
    def commit(self, *args, **kwargs):
        raise UnsupportedRemoteORM("P1C8_NO_DIRECT_COMMIT")
    def rollback(self, *args, **kwargs):
        raise UnsupportedRemoteORM("P1C8_NO_DIRECT_ROLLBACK")
    def close(self):
        if self._tx_active:
            self._tx_active = False
            self._staged = None
            self._flushed = False
        super().close()


def session_factory(root, events):
    return lambda: RemoteInviteRevokeSession(root, events)
