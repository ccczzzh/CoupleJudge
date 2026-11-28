"""B4.6C2 isolated unlink response boundary; production not approved."""
import asyncio
import re
from uuid import UUID
from anyio import to_thread
from fastapi import HTTPException
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy import select
from app.api import g01_unlink_candidate as api
from app.models import AuthSession, User, CoupleUnlinkRequest
from app.services.couple_access import G01RelationshipUnavailable, G01MembershipConflict
from app.services.couple_linking import _eligible
from app.services.g01_mysql_read_scope_v1 import mysql_current_read_scope
from app.services.g01_account_invite_boundary_candidate import AccountInviteBoundary, credential
from app.services.g01_business_write_safe_send_candidate import parse_payload, ID
from app.services.g01_couple_me_safe_send_candidate import digest_bearer, now, expected_user_header, expected_actor_matches

from app.services.g01_relationship_headers_candidate import relation_headers

BASE='/api/v1/couples/unlink'
def unlink_route(scope):
    p=scope.get('path')
    if scope.get('type')!='http' or scope.get('method')!='POST' or scope.get('root_path') or not isinstance(p,str) or not p.isascii() or scope.get('raw_path') not in (None,p.encode()):return None
    if p==BASE+'/requests':return 'create',api.Create,201,None
    if p==BASE+'/safety-exit':return 'exit',api.Safety,200,None
    match=re.fullmatch(BASE+'/requests/('+ID+')/(respond|cancel)',p)
    if match:return match[2],api.Respond if match[2]=='respond' else api.Cancel,200,UUID(match[1])
    return None

class UnlinkBoundary(AccountInviteBoundary):
    def deliver_current(self,actor,digest,cid,result,status,send,abort):
        started=False
        try:
            with self.factory() as db:
                with mysql_current_read_scope(db,actor,requested_couple_id=cid,allow_paused=True) as current:
                    if not credential(db,actor,digest):return 401
                    row=db.get(CoupleUnlinkRequest,result.request_id)
                    if row is None or row.couple_id!=cid or actor not in (row.requester_user_id,row.responder_user_id) or row.status!=result.status:return 404
                    if result.status=='pending' and (row.requester_user_id!=actor or row.expires_at<=now()):return 404
                    if result.status=='pending':result=result.model_copy(update={'expires_at':row.expires_at})
                    started=True;self._send(result,status,send,abort,headers=relation_headers(current))
        except (G01RelationshipUnavailable,G01MembershipConflict):
            if started:raise
            return 404
    def deliver_terminal(self,actor,digest,result,send,abort):
        # The terminal dispatcher already verified the receipt's historical
        # ledger, operation and ownership (or created it atomically).
        # Hold the authoritative user row against F02 rebind through send.
        with self.factory() as db,db.begin():
            user=db.scalar(select(User).where(User.user_id==actor).with_for_update(read=True))
            if user is None or not credential(db,actor,digest):return 401
            try:_eligible(db,actor)
            except ValueError:return 404
            if user.is_couple_linked is not False:return 404
            self._send(result,200,send,abort,headers={'Cache-Control':'no-store','X-CJ-Relationship-Status':'unbound'})
    def _unlink(self,route,digest,token,key,payload,send,abort,expected=()):
        with self.factory() as db:
            if db.get_bind().dialect.name!='mysql':return 503
            actor=db.scalar(select(AuthSession.user_id).where(AuthSession.token_hash==digest,AuthSession.revoked_at.is_(None),AuthSession.expires_at>now()))
        if not expected_actor_matches(actor,expected):return 401
        if abort.is_set():return 503
        mode,model,status,rid=route
        terminal=mode=='exit' or (mode=='respond' and payload.action=='accept')
        captured=[]
        def capture(db,who):
            if who!=actor or captured:raise RuntimeError('unexpected unlink scope')
            if abort.is_set():raise HTTPException(503,'Unavailable')
            captured.append(api.current_couple_for_unlink_write(db,actor).couple_id)
        marker=api.unlink_response_capture.set(capture)
        try:
            with self.factory() as db:
                args=dict(payload=payload,key=key,actor=actor,token=token,db=db)
                if rid is not None:args['request_id']=rid
                result={'create':api.create,'respond':api.respond,'cancel':api.cancel,'exit':api.exit_safety}[mode](**args)
        except HTTPException as exc:return exc.status_code if exc.status_code in (400,401,403,404,409,422,502,503) else 503
        finally:api.unlink_response_capture.reset(marker)
        if terminal:
            if not isinstance(result,api.G01ActionResult) or captured:raise RuntimeError('unexpected terminal receipt')
            return self.deliver_terminal(actor,digest,result,send,abort)
        if len(captured)!=1:raise RuntimeError('missing unlink response authorization')
        return self.deliver_current(actor,digest,captured[0],result,status,send,abort)
    async def __call__(self,scope,receive,send):
        async def deny(status):
            await JSONResponse({'detail':'Unavailable'},status_code=status,headers={'Cache-Control':'no-store',**({'WWW-Authenticate':'Bearer'} if status==401 else {})})(scope,receive,send)
        route=unlink_route(scope)
        if route is None:return await deny(404)
        digest=digest_bearer(scope)
        if digest is None:return await deny(401)
        token=next(v[7:].decode('ascii') for k,v in scope.get('headers',[]) if k.lower()==b'authorization')
        keys=[v for k,v in scope.get('headers',[]) if k.lower()==b'idempotency-key']
        if len(keys)!=1 or re.fullmatch(rb'[A-Za-z0-9_-]{16,128}',keys[0]) is None:return await deny(400)
        key=keys[0].decode('ascii')
        if scope.get('query_string',b''):return await deny(422)
        raw=bytearray();types=[v for k,v in scope.get('headers',[]) if k.lower()==b'content-type']
        if len(types)!=1 or types[0].split(b';',1)[0].strip().lower()!=b'application/json':return await deny(415)
        while True:
            msg=await receive()
            if msg.get('type')=='http.disconnect':return
            if msg.get('type')!='http.request':return await deny(400)
            raw.extend(msg.get('body',b''))
            if len(raw)>65536:return await deny(413)
            if not msg.get('more_body'):break
        try:payload=parse_payload(bytes(raw),route[1])
        except (ValueError,UnicodeError,RecursionError,ValidationError):return await deny(422)
        abort=asyncio.Event()
        async def worker():return await to_thread.run_sync(self._unlink,route,digest,token,key,payload,send,abort,expected_user_header(scope),abandon_on_cancel=False)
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
