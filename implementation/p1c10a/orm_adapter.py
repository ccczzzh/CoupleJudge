"""P1C-10A strict TEMP-only SQLAlchemy recognizer for ORIGINAL accept_couple_invite.

The unchanged original Main function executes, including begin_nested,
scalar(select(CoupleInvite)), get(User), scalar(select(Couple.couple_id)),
conditional update(CoupleInvite/User), add(Couple), flush and original
CoupleResult construction. Those method calls are validated and STAGED,
not sent as SQL. ONLY the typed service-side p1c10a_commit performs a
real, independent revalidated atomic DB transaction on outer success.

No full SQLAlchemy Session, generic SELECT/UPDATE, raw SQL, DBAPI, production
admission, migration, or local filesystem DB access. Disposable CI only.
"""
from __future__ import annotations

from contextvars import ContextVar
from datetime import datetime
from types import SimpleNamespace
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.sql import operators
from sqlalchemy.sql.elements import BinaryExpression,BooleanClauseList,Grouping,False_
from app.models import Couple, CoupleInvite, User
from p1c7_orm_adapter import RemoteReadonlySession, UnsupportedRemoteORM

# Only the disposable ASGI wrapper sets these per-request values.
# They are never production globals and are copied across AnyIO thread hops.
request_accept_context=ContextVar("p1c10a_request_context",default=None)

def refused(reason):
    raise UnsupportedRemoteORM("P1C10A_"+reason)

def _eq(expr,column):
    if (not isinstance(expr,BinaryExpression) or
            expr.operator is not operators.eq or
            not expr.left.shares_lineage(column) or
            not hasattr(expr.right,"value")):
        refused("UNRECOGNIZED_EXACT_COLUMN_COMPARISON")
    return expr.right.value

def _gt(expr,column):
    if (not isinstance(expr,BinaryExpression) or
            expr.operator is not operators.gt or
            not expr.left.shares_lineage(column) or
            not hasattr(expr.right,"value")):
        refused("UNRECOGNIZED_EXPIRY_PREDICATE")
    return expr.right.value

def _date(value):
    if type(value) is not datetime or value.tzinfo is not None:
        refused("EXPECTED_NAIVE_UTC_DATE")
    return value

def _uuid(value):
    if not isinstance(value,UUID):
        refused("EXPECTED_TYPED_UUID")
    return value

def _column_values(statement,allowed):
    if (getattr(statement,"_returning",()) or
            getattr(statement,"_return_defaults",False) or
            getattr(statement,"_ordered_values",None)):
        refused("UPDATE_WITH_RETURNING_OR_DEFAULTS")
    result={}
    for key,bind in statement._values.items():
        if (not hasattr(key,"key") or key.key not in allowed or
                not hasattr(bind,"value") or key.key in result):
            refused("UPDATE_UNEXPECTED_COLUMN_OR_BIND")
        result[key.key]=bind.value
    if set(result)!=allowed:
        refused("UPDATE_EXACT_COLUMNS_REQUIRED")
    return result

def _criteria(statement,n):
    clauses=list(getattr(statement,"_where_criteria",()))
    if len(clauses)!=n:
        refused("UPDATE_EXACT_WHERE_CRITERIA_REQUIRED")
    return clauses

def _invite_select(statement):
    try:
        desc=statement.column_descriptions
        if len(desc)!=1 or desc[0].get("entity") is not CoupleInvite:
            refused("INVITE_ENTITY_NOT_MAIN")
        if (getattr(statement,"_limit_clause",None) is not None or
                getattr(statement,"_offset_clause",None) is not None or
                getattr(statement,"_setup_joins",()) or
                getattr(statement,"_order_by_clauses",()) or
                getattr(statement,"_group_by_clauses",()) or
                getattr(statement,"_distinct",False)):
            refused("INVITE_SELECT_UNEXPECTED_SHAPE")
        digest=_eq(statement.whereclause,
                   CoupleInvite.__table__.c.code_hash)
        if (type(digest) is not str or len(digest)!=64 or
                any(c not in "0123456789abcdef" for c in digest)):
            refused("INVALID_INVITE_DIGEST")
        return digest
    except (AttributeError,KeyError,TypeError,ValueError) as exc:
        raise UnsupportedRemoteORM("P1C10A_BAD_INVITE_SQLALCHEMY_AST") from exc

def _couple_id_lookup(statement):
    try:
        desc=statement.column_descriptions
        if (len(desc)!=1 or desc[0].get("entity") is not Couple or
                len(list(statement.selected_columns))!=1 or
                not list(statement.selected_columns)[0].shares_lineage(
                    Couple.__table__.c.couple_id) or
                statement._limit_clause is None or
                statement._limit_clause.value!=1 or
                getattr(statement,"_offset_clause",None) is not None or
                getattr(statement,"_order_by_clauses",()) or
                getattr(statement,"_setup_joins",())):
            refused("UNSUPPORTED_ACTIVE_COUPLE_LOOKUP")
        where=statement.whereclause
        if (not isinstance(where,BooleanClauseList) or
                where.operator is not operators.and_):
            refused("COUPLE_LOOKUP_AND_REQUIRED")
        clauses=list(where.clauses)
        if len(clauses)!=2 or _eq(clauses[0],Couple.__table__.c.status)!="active":
            refused("ACTIVE_COUPLE_STATUS_QUERY_REQUIRED")
        clause=clauses[1]
        if isinstance(clause,Grouping):
            clause=clause.element
        if (not isinstance(clause,BooleanClauseList) or
                clause.operator is not operators.or_):
            refused("COUPLE_LOOKUP_OR_REQUIRED")
        ors=list(clause.clauses)
        if len(ors)!=2:
            refused("COUPLE_LOOKUP_TWO_PARTNERS_REQUIRED")
        first=_uuid(_eq(ors[0],Couple.__table__.c.partner_a_id))
        second=_uuid(_eq(ors[1],Couple.__table__.c.partner_b_id))
        if first!=second:
            refused("COUPLE_LOOKUP_SAME_USER_REQUIRED")
        return first
    except (AttributeError,KeyError,TypeError,ValueError) as exc:
        raise UnsupportedRemoteORM("P1C10A_BAD_COUPLE_SQLALCHEMY_AST") from exc

class _Nested:
    def __init__(self,s):self.s=s
    def __enter__(self):
        s=self.s
        if not s._outer or s._nested or s._view is not None:
            refused("NESTED_SAVEPOINT_ONLY_ONCE")
        s._nested=True
        s.events.append("p1c10a-original-begin-nested")
        return s
    def __exit__(self,exc_type,exc,tb):
        s=self.s
        s._nested=False
        if exc_type is not None:
            s._staged=[]
            s._couple=None
            s._flushed=False
            s.events.append("p1c10a-nested-rollback")
        else:
            if not s._flushed or s._couple is None:
                refused("INCOMPLETE_ORIGINAL_NESTED_WRITE")
            s.events.append("p1c10a-original-nested-success")
        return False

class _Outer:
    def __init__(self,s):self.s=s
    def __enter__(self):
        s=self.s
        if s.closed or s.role!="api" or s._outer:
            refused("ORIGINAL_ACCEPT_OUTER_TRANSACTION_REQUIRED")
        if not isinstance(s._context,dict):
            raise HTTPException(status_code=503,detail="缺少可信授权上下文")
        if (set(s._context)!={"digest","auth_digest","grant"} or
                any(type(s._context[k]) is not str or
                    len(s._context[k])!=64 for k in s._context) or
                any(ch not in "0123456789abcdef"
                    for k in s._context for ch in s._context[k])):
            raise HTTPException(status_code=503,detail="可信授权上下文无效")
        s._outer=True
        s.events.append("p1c10a-original-outer-begin")
        return s
    def __exit__(self,exc_type,exc,tb):
        s=self.s
        try:
            if exc_type is not None:
                s.events.append("p1c10a-original-outer-rollback")
                return False
            if (s._nested or not s._flushed or s._couple is None or
                    s._staged!=["invite","user","user"]):
                refused("ORIGINAL_BUSINESS_FUNCTION_NOT_FULLY_EXECUTED")
            ctx=s._context
            packet={"op":"p1c10a_commit","digest":ctx["digest"],
                    "auth_digest":ctx["grant"]}
            result=s._request(packet)
            expected={
                "couple_id":str(s._couple.couple_id),
                "partner_a_id":str(s._couple.partner_a_id),
                "partner_b_id":str(s._couple.partner_b_id),
                "status":"active",
            }
            if result!=expected:
                raise HTTPException(status_code=503,
                                    detail="已提交数据与原始 API 响应不一致")
            s.events.append("p1c10a-original-outer-service-atomic-commit")
            return False
        finally:
            s._outer=False
            s._nested=False
            s._view=None
            s._staged=[]
            s._couple=None
            s._flushed=False

class StrictOriginalAcceptSession(RemoteReadonlySession):
    def __init__(self,root,events):
        super().__init__(root,events)
        self._context=(request_accept_context.get()
                       if self.role=="api" else None)
        self._outer=False
        self._nested=False
        self._view=None
        self._staged=[]
        self._couple=None
        self._flushed=False

    def begin(self):return _Outer(self)
    def begin_nested(self):return _Nested(self)

    def scalar(self,statement):
        if self.role!="api":
            return super().scalar(statement)
        if not self._outer:
            # Preserve P1C7's precise read-only active-couple query for
            # unchanged GET /couples/me. Unknown ORM still fails closed.
            return super().scalar(statement)
        if not self._nested:
            refused("SELECT_OUTSIDE_ORIGINAL_NESTED")
        try:
            desc=statement.column_descriptions
            entity=desc[0].get("entity") if len(desc)==1 else None
            if entity is CoupleInvite:
                digest=_invite_select(statement)
                ctx=self._context
                if self._view is not None or digest!=ctx["digest"]:
                    refused("INVITE_WRONG_REQUEST_OR_REPEAT")
                view=self._request({
                    "op":"p1c10a_view","digest":digest,
                    "auth_digest":ctx["grant"],
                })
                if (view.get("digest")!=digest or
                        view.get("authorized_bearer_digest")!=ctx["auth_digest"] or
                        type(view.get("users")) is not dict or
                        type(view.get("invite")) is not dict):
                    refused("SERVICE_VIEW_INVALID")
                self._view=view
                item=view["invite"]
                self.events.append("p1c10a-original-invite-select")
                return SimpleNamespace(
                    invite_id=UUID(item["invite_id"]),
                    code_hash=digest,
                    inviter_user_id=UUID(item["inviter_user_id"]),
                    status=item["status"],
                    expires_at=datetime.fromisoformat(item["expires_at"]),
                    accepted_by_user_id=(None if item["accepted_by_user_id"]
                                        is None else
                                        UUID(item["accepted_by_user_id"])),
                )
            if entity is Couple:
                uid=_couple_id_lookup(statement)
                if self._view is None or str(uid) not in self._view["users"]:
                    refused("COUPLE_ELIGIBILITY_QUERY_NOT_FOR_PAIR")
                self.events.append("p1c10a-original-active-couple-select")
                cid=self._view["users"][str(uid)]["active_couple_id"]
                return None if cid is None else UUID(cid)
            refused("UNSUPPORTED_MAIN_ACCEPT_SELECT")
        except (UnsupportedRemoteORM,AttributeError,KeyError,TypeError,
                ValueError) as exc:
            raise HTTPException(status_code=503,detail="不支持的远程 ORM 查询") from exc

    def get(self,model,primary_key):
        if self.role=="auth":
            return super().get(model,primary_key)
        if (self.role!="api" or not self._outer or not self._nested or
                model is not User or not isinstance(primary_key,UUID) or
                self._view is None or
                str(primary_key) not in self._view["users"]):
            refused("USER_GET_RESTRICTED_TO_ACTUAL_PAIR")
        row=self._view["users"][str(primary_key)]
        self.events.append("p1c10a-original-user-get")
        return SimpleNamespace(
            user_id=primary_key,sex=row["sex"],
            is_couple_linked=row["is_couple_linked"],
        )

    def execute(self,statement,*args,**kwargs):
        if (args or kwargs or self.role!="api" or
                not self._outer or not self._nested or
                self._view is None):
            refused("NO_GENERIC_EXECUTE")
        try:
            view=self._view
            clauses=list(getattr(statement,"_where_criteria",()))
            if statement.table.compare(CoupleInvite.__table__):
                if self._staged:
                    refused("INVITE_UPDATE_OUT_OF_ORDER")
                if len(clauses)!=3:
                    refused("INVITE_UPDATE_THREE_CONDITIONS")
                invite=view["invite"]
                expected_id=UUID(invite["invite_id"])
                if (_uuid(_eq(clauses[0],CoupleInvite.__table__.c.invite_id))!=
                        expected_id or
                        _eq(clauses[1],CoupleInvite.__table__.c.status)!="pending"):
                    refused("INVITE_UPDATE_INVALID_PREDICATE")
                current=_date(_gt(clauses[2],CoupleInvite.__table__.c.expires_at))
                values=_column_values(statement,{
                    "status","accepted_by_user_id","used_at"})
                if (values["status"]!="accepted" or
                        values["accepted_by_user_id"]!=UUID(view["actor"]) or
                        _date(values["used_at"])!=current):
                    refused("INVITE_UPDATE_VALUES_NOT_ORIGINAL")
                self._staged.append("invite")
                self.events.append("p1c10a-original-invite-conditional-update")
                return SimpleNamespace(rowcount=1)
            if statement.table.compare(User.__table__):
                if self._staged not in (["invite"],["invite","user"]):
                    refused("USER_CLAIM_OUT_OF_ORDER")
                if len(clauses)!=2:
                    refused("USER_UPDATE_TWO_CONDITIONS")
                uid=_uuid(_eq(clauses[0],User.__table__.c.user_id))
                flag=clauses[1]
                if (not isinstance(flag,BinaryExpression) or
                        flag.operator is not operators.eq or
                        not flag.left.shares_lineage(
                            User.__table__.c.is_couple_linked) or
                        not isinstance(flag.right,False_)):
                    refused("USER_CLAIM_MUST_REQUIRE_FALSE")
                vals=_column_values(statement,{"is_couple_linked"})
                if vals["is_couple_linked"] is not True:
                    refused("USER_CLAIM_REQUIRES_TRUE")
                inviter=view["invite"]["inviter_user_id"]
                actor=view["actor"]
                users=view["users"]
                inviter_sex=(users[inviter]["sex"] or "").strip().lower()
                actor_sex=(users[actor]["sex"] or "").strip().lower()
                males={"male","m","男","男生","男性"}
                females={"female","f","女","女生","女性"}
                a,b=(actor,inviter) if (inviter_sex in females and
                                       actor_sex in males) else (inviter,actor)
                expected_uid=(a,b)[len(self._staged)-1]
                if str(uid)!=expected_uid:
                    refused("USER_UPDATE_WRONG_ROLE_OR_ORDER")
                self._staged.append("user")
                self.events.append("p1c10a-original-user-conditional-update")
                return SimpleNamespace(rowcount=1)
            refused("ONLY_EXACT_TWO_DOMAIN_UPDATES_ALLOWED")
        except (UnsupportedRemoteORM,AttributeError,KeyError,TypeError,
                ValueError) as exc:
            raise HTTPException(status_code=503,detail="不支持的数据库更新操作") from exc

    def add(self,object_):
        if (self.role!="api" or not self._nested or
                not self._outer or self._view is None or
                self._staged!=["invite","user","user"] or
                type(object_) is not Couple or self._couple is not None or
                object_.status!="active" or
                not isinstance(object_.partner_a_id,UUID) or
                not isinstance(object_.partner_b_id,UUID) or
                not isinstance(object_.linked_date,datetime)):
            refused("NO_GENERIC_ADD")
        v=self._view
        inviter=v["invite"]["inviter_user_id"]
        actor=v["actor"]
        invsex=(v["users"][inviter]["sex"] or "").strip().lower()
        actsex=(v["users"][actor]["sex"] or "").strip().lower()
        if (invsex in {"female","f","女","女生","女性"} and
                actsex in {"male","m","男","男生","男性"}):
            a,b=actor,inviter
        else:
            a,b=inviter,actor
        if (str(object_.partner_a_id)!=a or
                str(object_.partner_b_id)!=b):
            refused("MAIN_ROLE_ASSIGNMENT_DIFFERS_FROM_SERVICE")
        self._couple=object_
        self.events.append("p1c10a-original-couple-add")

    def flush(self,*args,**kwargs):
        if (args or kwargs or self.role!="api" or
                not self._outer or not self._nested or
                self._staged!=["invite","user","user"] or
                self._couple is None or self._flushed):
            refused("UNSUPPORTED_OR_EARLY_FLUSH")
        # Original SQLAlchemy would populate the default UUID during
        # insert+flush. Here the service's signed-off reserved UUID is
        # attached in-memory, never an app-chosen authoritative DB ID.
        cid=UUID(self._view["reserved_couple_id"])
        if self._couple.couple_id is not None:
            refused("COUPLE_ID_MUST_BE_SERVICE_RESERVED")
        self._couple.couple_id=cid
        self._flushed=True
        self.events.append("p1c10a-original-couple-flush")

    def commit(self,*a,**kw):refused("NO_DIRECT_COMMIT")
    def rollback(self,*a,**kw):refused("NO_DIRECT_ROLLBACK")
    def close(self):
        self._outer=False
        self._nested=False
        self._view=None
        self._staged=[]
        self._couple=None
        self._flushed=False
        super().close()

def session_factory(root,events):
    return lambda:StrictOriginalAcceptSession(root,events)
