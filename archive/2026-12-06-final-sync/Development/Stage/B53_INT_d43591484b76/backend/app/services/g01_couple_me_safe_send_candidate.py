"""B4.5A isolated MySQL /couples/me ASGI candidate; not production wiring.
A stuck downstream send requires external fail-stop supervision (not here).
No private response is constructed outside the relationship transaction.
"""
import asyncio
import hashlib
import time
from datetime import datetime, timezone
from uuid import UUID
from anyio import CancelScope, fail_after, from_thread, to_thread
from fastapi.responses import JSONResponse
from fastapi import HTTPException
from app.services.g01_private_get_registry_candidate import route_for, query_for, dto_for
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import AuthSession
from app.schemas.couples import CoupleResult
from app.services.couple_access import G01MembershipConflict, G01RelationshipUnavailable
from app.services.g01_mysql_read_scope_v1 import mysql_current_read_scope


def digest_bearer(scope):
    vals = [v for k, v in scope.get('headers', []) if k.lower() == b'authorization']
    if len(vals) != 1 or not vals[0].startswith(b'Bearer '):
        return None
    token = vals[0][7:]
    if len(token) != 43 or any(c not in b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_' for c in token):
        return None
    return hashlib.sha256(token).hexdigest()


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


async def managed_send(send, message, abort, seconds):
    from app.services.g01_send_supervisor_candidate import arm, disarm
    lease = arm(seconds)
    try:
        return await _managed_send_inner(send, message, abort, seconds)
    finally:
        disarm(lease)


async def _managed_send_inner(send, message, abort, seconds):
    if abort.is_set():
        raise asyncio.CancelledError()
    async def send_if_live():
        # The abort event can be set after task creation but before dispatch.
        if abort.is_set():
            raise asyncio.CancelledError()
        return await send(message)

    task = asyncio.create_task(send_if_live())
    watcher = asyncio.create_task(abort.wait())
    try:
        with fail_after(seconds):
            done, _ = await asyncio.wait((task, watcher), return_when=asyncio.FIRST_COMPLETED)
            if watcher in done or abort.is_set():
                raise asyncio.CancelledError()
            await task
    finally:
        # Never let an owned downstream send outlive the lock. This may
        # intentionally wait forever for a noncooperative sender; supervisor pending.
        for t in (task, watcher):
            if not t.done():
                t.cancel()
        with CancelScope(shield=True):
            await asyncio.gather(task, watcher, return_exceptions=True)


async def _watch_disconnect(receive, abort):
    """Observe ASGI disconnects; a request task is not always cancelled by ASGI."""
    try:
        while not abort.is_set():
            message = await receive()
            if message.get('type') == 'http.disconnect':
                abort.set()
                return
            if message.get('type') != 'http.request':
                raise RuntimeError('Unexpected ASGI receive event')
            # GET does not use the request body. Yield even on buffered frames.
            await asyncio.sleep(0)
    except asyncio.CancelledError:
        raise
    except Exception:
        abort.set()
        raise


async def run_observed_worker(worker, receive, abort, deny):
    """Own the receive watcher and worker until all protected work has exited."""
    receive_task = asyncio.create_task(_watch_disconnect(receive, abort))
    task = asyncio.create_task(worker())
    try:
        try:
            denial = await asyncio.shield(task)
        except asyncio.CancelledError:
            if (abort.is_set() and task.cancelled()
                    and not asyncio.current_task().cancelling()):
                # An observed disconnect cancelled the owned send, not this
                # request task. The worker has exited its transaction.
                denial = None
            else:
                abort.set()
                # Request cancellation is not permission to abandon a DB worker.
                while not task.done():
                    try:
                        await asyncio.shield(task)
                    except asyncio.CancelledError:
                        continue
                    except BaseException:
                        break
                if task.done():
                    try: task.result()
                    except BaseException: pass
                raise
        if denial is not None and not abort.is_set():
            await deny(denial)
    finally:
        receive_task.cancel()
        with CancelScope(shield=True):
            receive_result, = await asyncio.gather(receive_task, return_exceptions=True)
    if isinstance(receive_result, Exception):
        raise RuntimeError('ASGI receive failed') from None


from app.services.g01_relationship_headers_candidate import relation_headers

class CoupleMeSafeSendCandidate:
    def __init__(self, session_factory, *, send_window_seconds=5.0):
        if not callable(session_factory) or not 0.1 <= send_window_seconds <= 10:
            raise ValueError('Invalid candidate configuration')
        self.factory = session_factory
        self.window = float(send_window_seconds)

    def _forward(self, digest, send, abort, route, query):
        if abort.is_set():
            return None
        started = False
        try:
            with self.factory() as lookup:
                if not isinstance(lookup, Session) or lookup.get_bind().dialect.name != 'mysql':
                    return 503
                actor = lookup.scalar(select(AuthSession.user_id).where(
                    AuthSession.token_hash == digest, AuthSession.revoked_at.is_(None), AuthSession.expires_at > now()))
            if abort.is_set():
                return None
            if not isinstance(actor, UUID):
                return 401
            with self.factory() as db:
                with mysql_current_read_scope(db, actor, allow_paused=(route[0]=='unlink_pending')) as current:
                    credential = db.scalar(select(AuthSession.session_id).where(
                        AuthSession.token_hash == digest, AuthSession.user_id == actor,
                        AuthSession.revoked_at.is_(None), AuthSession.expires_at > now()).with_for_update(read=True))
                    if abort.is_set():
                        return None
                    if credential is None:
                        return 401
                    # Construct and encode the approved DTO in the same transaction.
                    dto = dto_for(db, actor, current, route, query)
                    if dto is None and route[0]!='unlink_pending':raise RuntimeError('Unexpected null private DTO')
                    response = JSONResponse(None if dto is None else dto.model_dump(mode='json'), headers=relation_headers(current))
                    deadline = time.monotonic() + self.window
                    # Deliberately use two nonempty body frames to exercise the
                    # actual multi-frame contract on this candidate. No streaming input.
                    body = response.body; half = len(body)//2
                    frames = [{'type':'http.response.start','status':200,'headers':response.raw_headers},
                              {'type':'http.response.body','body':body[:half],'more_body':True},
                              {'type':'http.response.body','body':body[half:],'more_body':False}]
                    for frame in frames:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            raise TimeoutError('Send window expired')
                        started = True
                        from_thread.run(managed_send, send, frame, abort, remaining)
            return None
        except (G01MembershipConflict, G01RelationshipUnavailable):
            if started:
                raise
            return 404

        except HTTPException as exc:
            if started:raise
            return exc.status_code if exc.status_code in (404,409,422) else 404

    async def __call__(self, scope, receive, send):
        if scope.get('type') != 'http':
            raise RuntimeError('HTTP only candidate')
        async def deny(status):
            await JSONResponse({'detail':'Unavailable'}, status_code=status,
                               headers={'Cache-Control':'no-store', **({'WWW-Authenticate':'Bearer'} if status==401 else {})})(scope,receive,send)
        route = route_for(scope)
        if route is None:
            return await deny(404)
        digest = digest_bearer(scope)
        if digest is None:
            return await deny(401)
        try:query = query_for(scope,route)
        except HTTPException as exc:return await deny(exc.status_code)
        abort = asyncio.Event()
        async def worker():
            return await to_thread.run_sync(self._forward, digest, send, abort, route, query, abandon_on_cancel=False)
        await run_observed_worker(worker, receive, abort, deny)
