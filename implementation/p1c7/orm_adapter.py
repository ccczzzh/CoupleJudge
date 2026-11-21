"""Strict test-only SQLAlchemy statement *recognizer* for actual Main routes.

This does not implement generic SQLAlchemy remote ORM, no DBAPI driver,
no arbitrary SQL, no transactions, no Engine/Pool, and no migrations.

Only original read-only paths are supported:
  * get_current_user_id: select(AuthSession).where(token_hash == digest)
  * get_current_user_id: db.get(User, session.user_id)
  * GET /api/v1/couples/me: select(Couple).where(active, or_(a==uid,b==uid)).limit(1)

Original Main's get_db and get_current_user_id still execute their own
auth/lease checks; an ephemeral app actor patches _session_factory only during
one disposable CI TestClient lifetime. No production environment activation.
"""
from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.sql import operators
from sqlalchemy.sql.elements import BinaryExpression,BooleanClauseList,Grouping
from app import maintenance_admission as admission
from app.models import AuthSession,User,Couple
from native_transport import request,endpoint_for,PeerError

class UnsupportedRemoteORM(RuntimeError):pass

def _exact_equal(expr,col):
    if (not isinstance(expr,BinaryExpression) or
        expr.operator is not operators.eq or
        not expr.left.shares_lineage(col) or
        not hasattr(expr.right,"value")):
        raise UnsupportedRemoteORM("UNRECOGNIZED_SQLALCHEMY_COMPARISON")
    return expr.right.value

def _match_auth(statement):
    desc=statement.column_descriptions
    if len(desc)!=1 or desc[0].get("entity") is not AuthSession:
        raise UnsupportedRemoteORM("UNSUPPORTED_AUTH_ORM_ENTITY")
    return _exact_equal(statement.whereclause,AuthSession.__table__.c.token_hash)

def _match_couple(statement):
    desc=statement.column_descriptions
    if len(desc)!=1 or desc[0].get("entity") is not Couple:
        raise UnsupportedRemoteORM("UNSUPPORTED_API_ORM_ENTITY")
    if statement._limit_clause is None or statement._limit_clause.value!=1:
        raise UnsupportedRemoteORM("COUPLE_QUERY_MUST_LIMIT_ONE")
    where=statement.whereclause
    if not isinstance(where,BooleanClauseList) or where.operator is not operators.and_:
        raise UnsupportedRemoteORM("COUPLE_QUERY_MUST_BE_EXACT_AND")
    ands=list(where.clauses)
    if len(ands)!=2:
        raise UnsupportedRemoteORM("COUPLE_QUERY_WHERE_SHAPE")
    status=_exact_equal(ands[0],Couple.__table__.c.status)
    if status!="active":
        raise UnsupportedRemoteORM("COUPLE_STATUS_NOT_ACTIVE")
    clause=ands[1]
    # SQLAlchemy 2.x groups OR under an enclosing AND with a Grouping
    # node. Unwrap exactly one syntactic parenthesis, not arbitrary SQL.
    if isinstance(clause,Grouping):
        clause=clause.element
    if (not isinstance(clause,BooleanClauseList) or
        clause.operator is not operators.or_):
        raise UnsupportedRemoteORM("COUPLE_OR_REQUIRED")
    ors=list(clause.clauses)
    if len(ors)!=2:raise UnsupportedRemoteORM("COUPLE_2_PARTNERS_REQUIRED")
    a=_exact_equal(ors[0],Couple.__table__.c.partner_a_id)
    b=_exact_equal(ors[1],Couple.__table__.c.partner_b_id)
    if not isinstance(a,UUID) or a!=b:
        raise UnsupportedRemoteORM("COUPLE_ACTOR_ID_MISMATCH")
    return a

class RemoteReadonlySession:
    """Session-shaped *read-only* boundary. Never extends a SQLAlchemy Session."""
    def __init__(self,root,events):
        grant=admission.require_active_session_grant()
        if grant.role not in ("auth","api"):
            raise UnsupportedRemoteORM("BACKGROUND_ORM_NOT_IMPLEMENTED")
        self.role=grant.role
        self.root=root
        self.events=events
        self.events.append("session-open:"+self.role)
        self.closed=False

    def __enter__(self):return self
    def __exit__(self,*args):
        self.close()
        return False
    def close(self):
        if not self.closed:
            self.events.append("session-close:"+self.role)
            self.closed=True

    def _request(self,packet):
        if self.closed:raise UnsupportedRemoteORM("SESSION_ALREADY_CLOSED")
        try:
            response=request(endpoint_for(self.root),packet,timeout=5)
        except (PeerError,OSError,ValueError) as exc:
            raise HTTPException(status_code=503,detail="独立数据库服务不可用") from exc
        if response.get("ok") is not True:
            raise HTTPException(status_code=503,detail="数据库服务拒绝操作")
        return response["value"]

    def scalar(self,statement):
        try:
            if self.role=="auth":
                digest=_match_auth(statement)
                if type(digest) is not str or len(digest)!=64:
                    raise UnsupportedRemoteORM("BAD_AUTH_DIGEST")
                self.events.append("typed-auth-query")
                record=self._request({"op":"lookup_auth_session","digest":digest})
                if record is None:return None
                return SimpleNamespace(
                    user_id=UUID(record["user_id"]),
                    revoked_at=(None if record["revoked_at"] is None
                                else datetime.fromisoformat(record["revoked_at"])),
                    expires_at=datetime.fromisoformat(record["expires_at"]))
            if self.role=="api":
                uid=_match_couple(statement)
                self.events.append("typed-api-query")
                row=self._request({"op":"active_couple","user_id":str(uid)})
                if row is None:return None
                return SimpleNamespace(
                    couple_id=UUID(row["couple_id"]),
                    partner_a_id=UUID(row["partner_a_id"]),
                    partner_b_id=UUID(row["partner_b_id"]),
                    status=row["status"])
            raise UnsupportedRemoteORM("INVALID_ROLE")
        except (UnsupportedRemoteORM,AttributeError,KeyError,TypeError) as exc:
            raise HTTPException(status_code=503,detail="不支持的远程 ORM 查询") from exc

    def get(self,model,primary_key):
        if self.role!="auth" or model is not User or not isinstance(primary_key,UUID):
            raise HTTPException(status_code=503,detail="不支持的远程 ORM 查询")
        self.events.append("typed-user-exists")
        found=self._request({"op":"user_exists","user_id":str(primary_key)})
        return SimpleNamespace(user_id=primary_key) if found is True else None

    # No generic ORM methods, SQL strings, commits, begins or model mutations.
    def execute(self,*args,**kwargs):raise UnsupportedRemoteORM("NO_GENERAL_EXECUTE")
    def begin(self,*args,**kwargs):raise UnsupportedRemoteORM("NO_REMOTE_TRANSACTION")
    def add(self,*args,**kwargs):raise UnsupportedRemoteORM("NO_REMOTE_MUTATION")
    def flush(self,*args,**kwargs):raise UnsupportedRemoteORM("NO_REMOTE_FLUSH")
    def commit(self,*args,**kwargs):raise UnsupportedRemoteORM("NO_REMOTE_COMMIT")

def session_factory(root,events):
    return lambda:RemoteReadonlySession(root,events)
