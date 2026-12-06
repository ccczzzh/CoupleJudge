"""Restricted MySQL business write response boundary. Not a release entrypoint."""
import asyncio
import json
import re
import time
from uuid import UUID, uuid5
from anyio import to_thread, from_thread
from fastapi import HTTPException
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import AuthSession
from app.api import decisions, decision_constraints, decision_invitations, outcomes, outcome_reviews, outcome_revisions, recommendations
from app.services.couple_business_write import response_capture, write_abort_check
from app.services.couple_access import G01MembershipConflict, G01RelationshipUnavailable
from app.services.g01_mysql_read_scope_v1 import mysql_current_read_scope
from app.services.g01_couple_me_safe_send_candidate import digest_bearer, now, managed_send, run_observed_worker

# Exact allowlist; keep all other writes closed until separately protected.
CREATE = (decisions.create_decision, decisions.DecisionCreate, 201)
RECOVER_CREATE = (decisions.recover_created_decision, decisions.DecisionCreateRecovery, 200)
ROUTES = {
 ('PATCH','proposal'):(decisions.submit_proposal,decisions.ProposalInput,200),
 ('PATCH','constraints'):(decision_constraints.update_own_constraints,decision_constraints.ConstraintInput,200),
 ('POST','invitation/respond'):(decision_invitations.respond_to_invitation,decision_invitations.InvitationRespond,200),
 ('POST','outcome'):(outcomes.submit_outcome,outcomes.OutcomeInput,201),
 ('POST','outcome/confirmation'):(outcome_reviews.confirm_reported_outcome,outcome_reviews.ConfirmationInput,201),
 ('POST','outcome/feedback'):(outcome_reviews.submit_personal_feedback,outcome_reviews.FeedbackInput,201),
 ('POST','outcome/revision'):(outcome_revisions.revise_outcome,outcome_revisions.RevisionInput,200),
 ('POST','recommendation'):(recommendations.create_recommendation,None,201),
}
# Stable, operation-specific namespace. This ID is not an authentication secret.
_CREATE_REQUEST_NAMESPACE = UUID('4b9dfb79-1d7b-456b-8c4d-837ad58c7fa3')

def create_request_key(scope):
    values = [v for k,v in scope.get('headers', []) if k.lower() == b'idempotency-key']
    if len(values) != 1 or re.fullmatch(rb'[A-Za-z0-9_-]{16,128}', values[0]) is None:
        raise ValueError('Exactly one valid request key required')
    return values[0].decode('ascii')

def recovery_mode(scope):
    values = [v for k,v in scope.get('headers', []) if k.lower() == b'idempotency-recovery']
    if not values:return False
    if values != [b'1']:raise ValueError('Invalid recovery mode')
    return True

def stable_create_case_id(actor, key):
    if not isinstance(actor, UUID) or not isinstance(key, str) or re.fullmatch(r'[A-Za-z0-9_-]{16,128}', key) is None:
        raise ValueError('Invalid authenticated request identity')
    return uuid5(_CREATE_REQUEST_NAMESPACE, f'{actor.hex}:{key}')

ID=r'[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}'
def write_route(scope):
    p=scope.get('path'); m=scope.get('method')
    if scope.get('type')!='http' or scope.get('root_path') or not isinstance(p,str) or not p.isascii() or scope.get('raw_path') not in (None,p.encode()):return None
    if (m,p)==('POST','/api/v1/decisions'):return CREATE,None
    match=re.fullmatch('/api/v1/decisions/('+ID+')/(.+)',p)
    if match and (m,match[2]) in ROUTES:return ROUTES[m,match[2]],UUID(match[1])
    return None

def reject_duplicates(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('duplicate JSON key')
        result[key]=value
    return result

def parse_payload(raw,model):
    value=json.loads(raw,object_pairs_hook=reject_duplicates,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('invalid JSON constant'))) if raw else None
    if model is None:
        if value is not None:raise ValueError('unexpected body')
        return None
    if not isinstance(value,dict):raise ValueError('object required')
    if set(value)-set(model.model_fields):raise ValueError('unexpected fields')
    return model.model_validate(value)

from app.services.g01_relationship_headers_candidate import relation_headers

class BusinessWriteSafeSend:
    def __init__(self,factory,window=8):self.factory=factory;self.window=window
    def _deliver(self,actor,digest,cid,result,status,send,abort):
        if abort.is_set():return None
        started=False
        try:
            with self.factory() as db:
                with mysql_current_read_scope(db,actor,requested_couple_id=cid) as current:
                    credential=db.scalar(select(AuthSession.session_id).where(AuthSession.user_id==actor,AuthSession.token_hash==digest,AuthSession.revoked_at.is_(None),AuthSession.expires_at>now()).with_for_update(read=True))
                    if abort.is_set():return None
                    if credential is None:return 401
                    response=JSONResponse(result.model_dump(mode='json'),status_code=status,headers=relation_headers(current))
                    body=response.body;half=len(body)//2;deadline=time.monotonic()+self.window
                    for frame in ({'type':'http.response.start','status':status,'headers':response.raw_headers},{'type':'http.response.body','body':body[:half],'more_body':True},{'type':'http.response.body','body':body[half:],'more_body':False}):
                        remaining=deadline-time.monotonic()
                        if remaining<=0:raise TimeoutError('send window expired')
                        started=True;from_thread.run(managed_send,send,frame,abort,remaining)
            return None
        except (G01MembershipConflict,G01RelationshipUnavailable):
            if started:raise
            return 404
        except HTTPException as exc:
            if started:raise
            return 404
    def _forward(self,digest,route,payload,send,abort,create_key=None):
        if abort.is_set():return None
        with self.factory() as lookup:
            if not isinstance(lookup,Session) or lookup.get_bind().dialect.name!='mysql':return 503
            actor=lookup.scalar(select(AuthSession.user_id).where(AuthSession.token_hash==digest,AuthSession.revoked_at.is_(None),AuthSession.expires_at>now()))
        if abort.is_set():return None
        if not isinstance(actor,UUID):return 401
        captured=[]
        def check_abort():
            if abort.is_set():raise HTTPException(503,'Unavailable')
        def capture(db,actual_actor,current):
            if actual_actor!=actor or captured:raise RuntimeError('unexpected write scope')
            credential=db.scalar(select(AuthSession.session_id).where(AuthSession.user_id==actor,AuthSession.token_hash==digest,AuthSession.revoked_at.is_(None),AuthSession.expires_at>now()).with_for_update(read=True))
            if credential is None:raise HTTPException(401,'Unavailable')
            check_abort()
            captured.append(current.couple_id)
        # Bind the client uniqueness key to the server-authenticated actor.
        # The restricted CREATE entry never accepts an unkeyed write.
        create_token = None
        if route[0] is CREATE or route[0] is RECOVER_CREATE:
            if create_key is None:return 400
            create_token = decisions.create_request_case_id.set(stable_create_case_id(actor,create_key))
        token=response_capture.set(capture)
        abort_token=write_abort_check.set(check_abort)
        try:
            (fn,model,status),case=route
            with self.factory() as db:
                check_abort()
                args=dict(actor=actor,db=db,payload=payload)
                if case is not None:args['case_id']=case
                result=fn(**args)
            if len(captured)!=1:raise RuntimeError('write scope missing')
        except HTTPException as exc:return exc.status_code if exc.status_code in (400,401,403,404,409,422) else 503
        finally:
            write_abort_check.reset(abort_token)
            response_capture.reset(token)
            if create_token is not None:decisions.create_request_case_id.reset(create_token)
        # Commit already completed. Never send the old DTO unless the exact
        # relationship and credential are authorized again in a fresh read scope.
        # A completed commit cannot be undone by a transport disconnect.
        # Do not retry it here; durable request recovery is a separate gate.
        if abort.is_set():return None
        return self._deliver(actor,digest,captured[0],result,status,send,abort)
    async def __call__(self,scope,receive,send):
        async def deny(status):
            await JSONResponse({'detail':'Unavailable'},status_code=status,headers={'Cache-Control':'no-store',**({'WWW-Authenticate':'Bearer'} if status==401 else {})})(scope,receive,send)
        route=write_route(scope)
        if route is None:return await deny(404)
        digest=digest_bearer(scope)
        if digest is None:return await deny(401)
        if scope.get('query_string',b''):return await deny(422)
        create_key = None
        try:recover=recovery_mode(scope)
        except ValueError:return await deny(400)
        if route[0] is CREATE:
            try:create_key=create_request_key(scope)
            except ValueError:return await deny(400)
            if recover:route=(RECOVER_CREATE,None)
        elif recover:return await deny(400)
        raw=bytearray();types=[v for k,v in scope.get('headers',[]) if k.lower()==b'content-type']
        if len(types)>1:return await deny(415)
        while True:
            msg=await receive()
            if msg.get('type')=='http.disconnect':return
            if msg.get('type')!='http.request':return await deny(400)
            raw.extend(msg.get('body',b''))
            if len(raw)>65536:return await deny(413)
            if not msg.get('more_body'):break
        if raw and (not types or types[0].split(b';',1)[0].strip().lower()!=b'application/json'):return await deny(415)
        try:payload=parse_payload(bytes(raw),route[0][1])
        except (ValueError,UnicodeError,RecursionError,ValidationError):return await deny(422)
        abort=asyncio.Event()
        async def worker():return await to_thread.run_sync(self._forward,digest,route,payload,send,abort,create_key,abandon_on_cancel=False)
        # Request body is fully consumed before the sole receive watcher starts.
        await run_observed_worker(worker, receive, abort, deny)
