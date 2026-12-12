"""B4.6C1: isolated account and invitation boundary, not a release entrypoint."""
import asyncio
import time
from collections import deque
from hashlib import sha256
from threading import Lock
from uuid import UUID
from anyio import from_thread, to_thread
from fastapi import HTTPException
from fastapi.responses import JSONResponse, Response
from pydantic import ValidationError
from sqlalchemy import select, update
from app.api import auth, couples
from app.models import AuthSession, User, CoupleInvite
from app.services.couple_linking import _eligible
from app.schemas.auth import AccountIdentityInput, AccountCloseInput
from app.services.g02_account_closure_candidate import closure_target, close_account
from app.services.couple_access import G01MembershipConflict, G01RelationshipUnavailable
from app.services.couple_unlink import G01Conflict
from app.services.g01_business_write_safe_send_candidate import BusinessWriteSafeSend, parse_payload
from app.services.g01_couple_me_safe_send_candidate import digest_bearer, now, managed_send

ROUTES={
 '/api/v1/auth/wechat/login':('login',auth.WechatLoginInput,200),
 '/api/v1/auth/logout':('logout',None,204),
 '/api/v1/auth/account/closure-target':('closure_target',AccountIdentityInput,200),
 '/api/v1/auth/account/close':('close_account',AccountCloseInput,200),
 '/api/v1/couples/invites':('create',couples.InviteCreate,201),
 '/api/v1/couples/invites/accept':('accept',couples.InviteCode,200),
 '/api/v1/couples/invites/revoke':('revoke',couples.InviteCode,204),
}


class _AttemptLimits:
    """One process, shared by ASGI and worker threads. No credential or IP keys."""

    # Separate ten-second windows bound bursts before provider / session work.
    # Login has a five-second upstream timeout; allow less backlog than invites.
    _service = {"login": 10, "rights": 10, "create": 20, "accept": 20}
    # Creation replaces a long-lived invitation. Allow more retries for typing a code.
    _per_minute = {"create": 3, "accept": 6}

    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._lock = Lock()
        self._requests = {mode: deque() for mode in self._service}
        self._actors = {mode: deque() for mode in self._per_minute}

    def admit(self, mode, actor=None):
        rules = self._service if actor is None else self._per_minute
        if mode not in rules:
            return True  # Logout and revocation must remain available.
        if actor is not None and not isinstance(actor, UUID):
            return False
        events = (self._requests if actor is None else self._actors)[mode]
        with self._lock:
            now = self._clock()
            cutoff = now - (10 if actor is None else 60)
            while events and events[0][0] <= cutoff:
                events.popleft()
            # 20 admissions per 10s normally yield at most 120 per minute.
            # Bound delayed lookups too, without evicting a live actor's history.
            if len(events) >= 256:
                return False
            count = len(events) if actor is None else sum(who == actor for _, who in events)
            if count >= rules[mode]:
                return False
            events.append((now, actor))
            return True


_attempts = _AttemptLimits()


def account_route(scope):
    p=scope.get('path')
    if scope.get('type')!='http' or scope.get('method')!='POST' or scope.get('root_path') or not isinstance(p,str) or not p.isascii() or scope.get('raw_path') not in (None,p.encode()):return None
    return ROUTES.get(p)

def credential(db,actor,digest):
    return db.scalar(select(AuthSession.session_id).where(AuthSession.user_id==actor,AuthSession.token_hash==digest,AuthSession.revoked_at.is_(None),AuthSession.expires_at>now()).with_for_update(read=True)) is not None

class AccountInviteBoundary:
    def __init__(self,factory,window=8):
        self.factory=factory;self.window=window;self.business=BusinessWriteSafeSend(factory,window)
    def _send(self,result,status,send,abort,*,headers=None):
        response_headers = {'Cache-Control':'no-store'} if headers is None else headers
        response=Response(status_code=204,headers=response_headers) if status==204 else JSONResponse(result.model_dump(mode='json'),status_code=status,headers=response_headers)
        body=response.body;half=len(body)//2;deadline=time.monotonic()+self.window
        frames=[{'type':'http.response.start','status':status,'headers':response.raw_headers}]
        if body:frames.append({'type':'http.response.body','body':body[:half],'more_body':True})
        frames.append({'type':'http.response.body','body':body[half:] if body else b'','more_body':False})
        for frame in frames:
            remain=deadline-time.monotonic()
            if remain<=0:raise TimeoutError('send window expired')
            from_thread.run(managed_send,send,frame,abort,remain)
    def _deliver_invite(self,actor,digest,result,send,abort):
        with self.factory() as db,db.begin():
            # F02 mutations acquire the same user row exclusively before invite mutations.
            user=db.scalar(select(User.user_id).where(User.user_id==actor).with_for_update(read=True))
            if user is None:return 401
            if not credential(db,actor,digest):return 401
            try:_eligible(db,actor)
            except ValueError:return 404
            inv=db.scalar(select(CoupleInvite.invite_id).where(CoupleInvite.inviter_user_id==actor,CoupleInvite.code_hash==sha256(result.code.encode('ascii')).hexdigest(),CoupleInvite.status=='pending',CoupleInvite.expires_at>now()).with_for_update(read=True))
            if inv is None:return 404
            self._send(result,201,send,abort,headers={'Cache-Control':'no-store','X-CJ-Relationship-Status':'unbound'})
    def _forward(self,route,digest,payload,send,abort):
        mode,model,status=route
        with self.factory() as db:
            if db.get_bind().dialect.name!='mysql':return 503
            if abort.is_set():return 503
            if mode in ('closure_target','close_account'):
                try:
                    fn = closure_target if mode == 'closure_target' else close_account
                    result = fn(payload, db)
                except HTTPException as exc:
                    return exc.status_code if exc.status_code in (401,404,409,422,502,503) else 503
                except (G01MembershipConflict, G01RelationshipUnavailable, G01Conflict):
                    return 409
                if abort.is_set():return 503
                # Minimal owner-only receipt, no bearer or partner content.
                self._send(result,status,send,abort)
                return None
            if mode=='login':
                try:result=auth.wechat_login(payload=payload,db=db)
                except HTTPException as exc:return exc.status_code if exc.status_code in (401,409,502,503) else 503
                actor=result.user_id;issued=sha256(result.access_token.encode('ascii')).hexdigest()
                with db.begin():
                    if not credential(db,actor,issued):return 401
                    self._send(result,status,send,abort)
                return None
            actor=db.scalar(select(AuthSession.user_id).where(AuthSession.token_hash==digest,AuthSession.revoked_at.is_(None),AuthSession.expires_at>now()))
        if not isinstance(actor,UUID):return 401
        if not _attempts.admit(mode, actor):return 429
        if mode=='logout':
            with self.factory() as db,db.begin():
                updated=db.execute(update(AuthSession).where(AuthSession.user_id==actor,AuthSession.token_hash==digest,AuthSession.revoked_at.is_(None),AuthSession.expires_at>now()).values(revoked_at=now()))
                if updated.rowcount!=1:return 401
            self._send(None,204,send,abort);return None
        called=[]
        def check(db,actual_actor):
            if actual_actor!=actor or called:raise RuntimeError('unexpected F02 actor')
            if abort.is_set():raise HTTPException(503,'Unavailable')
            if not credential(db,actor,digest):raise HTTPException(401,'Unavailable')
            called.append(True)
        marker=couples.invite_auth_check.set(check)
        try:
            with self.factory() as db:
                fn={'create':couples.create_invite,'accept':couples.accept_invite,'revoke':couples.revoke_invite}[mode]
                result=fn(payload=payload,actor=actor,db=db)
            if len(called)!=1:raise RuntimeError('missing F02 authorization')
        except HTTPException as exc:return exc.status_code if exc.status_code in (400,401,403,404,409,422) else 503
        finally:couples.invite_auth_check.reset(marker)
        if mode=='accept':return self.business._deliver(actor,digest,result.couple_id,result,status,send,abort)
        if mode=='create':return self._deliver_invite(actor,digest,result,send,abort)
        self._send(None,204,send,abort)
    async def __call__(self,scope,receive,send):
        async def deny(status):
            await JSONResponse({'detail':'Unavailable'},status_code=status,headers={'Cache-Control':'no-store',**({'WWW-Authenticate':'Bearer'} if status==401 else {})})(scope,receive,send)
        route=account_route(scope)
        if route is None:return await deny(404)
        digest=digest_bearer(scope)
        proof_only = route[0] in ('login','closure_target','close_account')
        if not proof_only and digest is None:return await deny(401)
        if scope.get('query_string',b''):return await deny(422)
        if proof_only and any(k.lower()==b'authorization' for k,v in scope.get('headers',[])):return await deny(400)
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
        try:payload=parse_payload(bytes(raw),route[1])
        except (ValueError,UnicodeError,RecursionError,ValidationError):return await deny(422)
        mode = 'rights' if route[0] in ('closure_target','close_account') else route[0]
        if not _attempts.admit(mode):return await deny(429)
        abort=asyncio.Event()
        async def worker():return await to_thread.run_sync(self._forward,route,digest,payload,send,abort,abandon_on_cancel=False)
        task=asyncio.create_task(worker())
        try:denial=await asyncio.shield(task)
        except asyncio.CancelledError:
            abort.set()
            while not task.done():
                try:await asyncio.shield(task)
                except asyncio.CancelledError:continue
                except BaseException:break
            if task.done():
                try:task.result()
                except BaseException:pass
            raise
        if denial is not None:await deny(denial)
