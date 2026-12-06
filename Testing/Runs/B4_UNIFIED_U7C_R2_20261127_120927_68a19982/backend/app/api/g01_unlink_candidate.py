"""Isolated non-terminal G01 HTTP candidate. Never register in deployed main."""
from contextlib import contextmanager
from contextvars import ContextVar
unlink_response_capture = ContextVar("unlink_response_capture", default=None)
from uuid import UUID
import re
from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, SecretStr
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import get_current_user_id, require_bearer_token
from app.models import CoupleUnlinkRequest
from app.schemas.couple_unlink import UnlinkRequestCreate, UnlinkRequestResult, UnlinkRespondInput, UnlinkSafetyExitInput
from app.services.couple_access import G01MembershipConflict, G01RelationshipUnavailable, lock_g01_sqlite_transaction
from app.services.couple_unlink import G01Conflict, create_unlink_request, respond_unlink_request, cancel_unlink_request
from app.services.g01_mysql_unlink_scope_stage_v1 import mysql_unlink_write_scope, current_couple_for_unlink_write
from app.services.g01_recent_auth import exchange_g01_wechat_proof, require_g01_recent_auth

from app.services.g01_terminal_dispatch_candidate import G01ActionResult, dispatch_unlink_first_or_retry

class Safety(UnlinkSafetyExitInput):
    wechat_code: SecretStr

def terminal(db,actor,token,code,key,action,confirm,request_id=None):
    if not isinstance(key,str) or re.fullmatch(r"[A-Za-z0-9_-]{16,128}",key) is None:
        raise HTTPException(400,detail="Invalid idempotency key")
    op="unlink_safety_exit" if action=="safety_exit" else "unlink_request_accept"
    proof=exchange_g01_wechat_proof(code=code.get_secret_value(),operation=op)
    try:
        return dispatch_unlink_first_or_retry(db,actor=actor,bearer_token=token,proof=proof,action=action,idempotency_key=key,confirm=confirm,request_id=request_id)
    except G01RelationshipUnavailable as exc:
        raise HTTPException(404,detail="Unlink request unavailable") from exc
    except (G01Conflict,G01MembershipConflict) as exc:
        raise HTTPException(409,detail="Unlink state conflict") from exc
    except ValueError as exc:
        raise HTTPException(400,detail="Invalid unlink request") from exc

class SafeValidationRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()
        async def safe(request: Request):
            try:
                return await handler(request)
            except RequestValidationError:
                raise HTTPException(422, detail="Invalid unlink request") from None
        return safe

router=APIRouter(prefix="/couples",tags=["g01-unlink-candidate"],route_class=SafeValidationRoute)
class Create(UnlinkRequestCreate):
    wechat_code: SecretStr
class Respond(UnlinkRespondInput):
    wechat_code: SecretStr
class Cancel(BaseModel):
    model_config=ConfigDict(extra="forbid")
    wechat_code: SecretStr
class Receipt(BaseModel):
    status: Literal["rejected", "cancelled"]
    request_id: UUID
    replayed: bool=False

@contextmanager
def authorize(db,actor,token,code,operation,key):
    if not isinstance(key,str) or re.fullmatch(r"[A-Za-z0-9_-]{16,128}",key) is None:
        raise HTTPException(400,detail="Invalid idempotency key")
    proof=exchange_g01_wechat_proof(code=code.get_secret_value(),operation=operation)
    @contextmanager
    def sqlite_scope():
        with db.begin():
            lock_g01_sqlite_transaction(db)
            current_couple_for_unlink_write(db,actor)
            yield
    dialect=db.get_bind().dialect.name
    if dialect not in ("sqlite","mysql"):
        raise RuntimeError("Unsupported unlink dialect")
    try:
        with (sqlite_scope() if dialect=="sqlite" else mysql_unlink_write_scope(db,actor)):
            require_g01_recent_auth(db,actor=actor,bearer_token=token,proof=proof,operation=operation)
            capture = unlink_response_capture.get()
            if capture is not None: capture(db, actor)
            yield
    except G01RelationshipUnavailable as exc:
        raise HTTPException(404,detail="Unlink request unavailable") from exc
    except (G01Conflict,G01MembershipConflict) as exc:
        raise HTTPException(409,detail="Unlink state conflict") from exc
    except ValueError as exc:
        raise HTTPException(400,detail="Invalid unlink request") from exc

def create(payload:Create,key:str|None=Header(None,alias="Idempotency-Key"),actor:UUID=Depends(get_current_user_id),token:str=Depends(require_bearer_token),db:Session=Depends(get_db)):
    with authorize(db,actor,token,payload.wechat_code,"unlink_request_create",key):
        r=create_unlink_request(db,actor=actor,idempotency_key=key,confirm=payload.confirm)
        row=db.get(CoupleUnlinkRequest,r.request_id)
        # A create replay must not advertise an already-ended request as pending.
        if row is None or row.status!="pending" or row.expires_at<=datetime.now(timezone.utc).replace(tzinfo=None):
            raise G01Conflict("Request no longer pending")
        result=UnlinkRequestResult(request_id=r.request_id,status="pending",expires_at=row.expires_at,requester_is_me=True,can_respond=False)
    return result

def respond(request_id:UUID,payload:Respond,key:str|None=Header(None,alias="Idempotency-Key"),actor:UUID=Depends(get_current_user_id),token:str=Depends(require_bearer_token),db:Session=Depends(get_db)):
    if payload.action=="accept":
        return terminal(db,actor,token,payload.wechat_code,key,"accept",payload.confirm,request_id)
    with authorize(db,actor,token,payload.wechat_code,"unlink_request_reject",key):
        r=respond_unlink_request(db,actor=actor,request_id=request_id,action="reject",confirm=payload.confirm,idempotency_key=key)
        result=Receipt(status=r.status,request_id=r.request_id,replayed=r.replayed)
    return result

def cancel(request_id:UUID,payload:Cancel,key:str|None=Header(None,alias="Idempotency-Key"),actor:UUID=Depends(get_current_user_id),token:str=Depends(require_bearer_token),db:Session=Depends(get_db)):
    with authorize(db,actor,token,payload.wechat_code,"unlink_request_cancel",key):
        r=cancel_unlink_request(db,actor=actor,request_id=request_id,idempotency_key=key)
        result=Receipt(status=r.status,request_id=r.request_id,replayed=r.replayed)
    return result

def exit_safety(payload:Safety,key:str|None=Header(None,alias="Idempotency-Key"),actor:UUID=Depends(get_current_user_id),token:str=Depends(require_bearer_token),db:Session=Depends(get_db)):
    return terminal(db,actor,token,payload.wechat_code,key,"safety_exit",payload.confirm)
