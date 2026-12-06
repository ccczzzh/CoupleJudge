"""B4.6A candidate private GET registry; no writes; includes pending unlink GET."""
import re
from urllib.parse import parse_qsl
from uuid import UUID
from typing import Annotated
from pydantic import TypeAdapter, Field, ValidationError
from fastapi import HTTPException
from datetime import datetime, timezone
from app.models import Decision, CoupleUnlinkRequest
from app.schemas.couple_unlink import UnlinkRequestResult
from app.services.couple_access import G01MembershipConflict
from sqlalchemy import select
from app.schemas.couples import CoupleResult
from app.services.g01_mysql_read_scope_v1 import require_locked_target
from app.api import decisions, decision_invitations, decision_constraints, outcomes, outcome_reviews, recommendations, love_bank

ID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"
STATIC = {'/api/v1/couples/me':'me','/api/v1/decisions':'list','/api/v1/decisions/invitations/pending':'invitations','/api/v1/couples/unlink/requests/pending':'unlink_pending'}
CASES = {'':'detail','/constraints':'constraints','/outcome':'outcome','/outcome/reviews':'reviews','/recommendation':'recommendation'}
BANKS = {'':'bank','/insights':'insights','/history':'history'}

def route_for(scope):
    path=scope.get('path')
    if scope.get('type')!='http' or scope.get('method')!='GET' or scope.get('root_path') or not isinstance(path,str) or not path.isascii():return None
    if scope.get('raw_path') not in (None,path.encode('ascii')):return None
    if path in STATIC:return (STATIC[path],None)
    match=re.fullmatch(r'/api/v1/decisions/('+ID+r')(.*)',path)
    if match and match[2] in CASES:return (CASES[match[2]],UUID(match[1]))
    match=re.fullmatch(r'/api/v1/couples/('+ID+r')/love-bank(.*)',path)
    if match and match[2] in BANKS:return (BANKS[match[2]],UUID(match[1]))
    return None

QUERY = {'list':{'limit':(20,Annotated[int,Field(ge=1,le=100)]),'offset':(0,Annotated[int,Field(ge=0,le=9223372036854775700)])},'insights':{'days':(30,Annotated[int,Field(ge=7,le=90)]),'include_message':(True,bool)},'history':{'limit':(10,Annotated[int,Field(ge=1,le=20)])}}
def query_for(scope,route):
    raw=scope.get('query_string',b'')
    try:
        if not isinstance(raw,bytes) or len(raw)>2048:raise ValueError()
        text=raw.decode('ascii');pairs=parse_qsl(text,keep_blank_values=True,strict_parsing=True,encoding='utf-8',errors='strict',max_num_fields=4)
        if re.search(r'%(?![0-9a-fA-F]{2})',text):raise ValueError()
        specs=QUERY.get(route[0],{}); supplied=dict(pairs)
        if len(pairs)!=len(supplied) or set(supplied)-set(specs):raise ValueError()
        return {k:TypeAdapter(t).validate_python(supplied[k]) if k in supplied else default for k,(default,t) in specs.items()}
    except (ValueError,UnicodeError,ValidationError):raise HTTPException(422,'Invalid query') from None

def dto_for(db,actor,current,route,query):
    name,target=route
    require_locked_target(db,current,current.couple_id)
    if name=='me':return CoupleResult(couple_id=current.couple_id,partner_a_id=current.partner_a_id,partner_b_id=current.partner_b_id,status=current.status)
    if name=='unlink_pending':
        row=db.execute(select(CoupleUnlinkRequest).where(
            CoupleUnlinkRequest.couple_id==current.couple_id,
            CoupleUnlinkRequest.status=='pending')).scalar_one_or_none()
        if row is None:return None
        if row.pending_slot!=1 or {row.requester_user_id,row.responder_user_id}!={current.partner_a_id,current.partner_b_id} or actor not in (current.partner_a_id,current.partner_b_id):
            raise G01MembershipConflict('Invalid pending request membership')
        if row.expires_at<=datetime.now(timezone.utc).replace(tzinfo=None):return None
        own=row.requester_user_id==actor
        return UnlinkRequestResult(request_id=row.request_id,status='pending',expires_at=row.expires_at,requester_is_me=own,can_respond=not own)
    if name=='list':return decisions.list_my_decisions(actor=actor,db=db,locked_couple_id=current.couple_id,**query)
    if name=='invitations':return decision_invitations.get_pending_invitations(actor=actor,db=db,locked_couple_id=current.couple_id)
    if name in CASES.values():
        d=db.scalar(select(Decision).where(Decision.case_id==target,Decision.couple_id==current.couple_id))
        if d is None:raise HTTPException(404,'Unavailable')
        require_locked_target(db,current,d.couple_id)
        handler={'detail':decisions.read_decision,'constraints':decision_constraints.get_constraints,'outcome':outcomes.read_outcome,'reviews':outcome_reviews.get_review_summary,'recommendation':recommendations.get_recommendation}[name]
        return handler(case_id=target,actor=actor,db=db)
    require_locked_target(db,current,target)
    handler={'bank':love_bank.get_love_bank,'insights':love_bank.get_love_bank_insights,'history':love_bank.get_love_bank_history}[name]
    return handler(couple_id=target,actor=actor,db=db,**query)
