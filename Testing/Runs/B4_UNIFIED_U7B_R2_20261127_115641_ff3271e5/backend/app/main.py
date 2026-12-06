"""B4.5B restricted full application candidate. NOT a release entrypoint."""
from fastapi import FastAPI
from app.services.g01_send_supervisor_candidate import installed
from fastapi.responses import JSONResponse
from app.database import _session_factory
from app.services.g01_unlink_boundary_candidate import UnlinkBoundary, unlink_route
from app.services.g01_account_invite_boundary_candidate import AccountInviteBoundary, account_route
from app.services.g01_business_write_safe_send_candidate import BusinessWriteSafeSend, write_route
from app.services.g01_private_get_registry_candidate import route_for
from app.services.g01_couple_me_safe_send_candidate import CoupleMeSafeSendCandidate
from app.api.auth import router as auth_router
from app.api.couples import router as couples_router
from app.api.decisions import router as decisions_router
from app.api.outcomes import router as outcomes_router
from app.api.outcome_reviews import router as outcome_reviews_router
from app.api.outcome_revisions import router as outcome_revisions_router
from app.api.love_bank import router as love_bank_router
from app.api.recommendations import router as recommendations_router
from app.api.decision_constraints import router as constraint_router
from app.api.decision_invitations import router as invitation_router
from app.api.g01_unlink_candidate import router as unlink_router

class RestrictedSafeSendBoundary:
    def __init__(self, app):
        self.app = app
        self.unlink_guard = UnlinkBoundary(lambda: _session_factory()())
        self.account_guard = AccountInviteBoundary(lambda: _session_factory()())
        self.write_guard = BusinessWriteSafeSend(lambda: _session_factory()())
        self.guard = CoupleMeSafeSendCandidate(lambda: _session_factory()(), send_window_seconds=8)

    async def __call__(self, scope, receive, send):
        kind = scope.get('type')
        if not installed():
            if kind == 'lifespan':
                event = await receive()
                if event['type'] == 'lifespan.startup':
                    return await send({'type':'lifespan.startup.failed','message':'Supervisor required'})
                raise RuntimeError('Supervisor required')
            if kind == 'http':
                return await JSONResponse({'detail':'Unavailable'},status_code=503,headers={'Cache-Control':'no-store'})(scope,receive,send)
            if kind == 'websocket':
                return await send({'type':'websocket.close','code':1008})
            raise RuntimeError('Supervisor required')
        if kind == 'lifespan':
            return await self.app(scope, receive, send)
        if kind == 'websocket':
            return await send({'type':'websocket.close','code':1008})
        if kind != 'http':
            raise RuntimeError('Unsupported scope')
        path = scope.get('path')
        raw = scope.get('raw_path')
        exact = not scope.get('root_path') and scope.get('method') == 'GET'
        if unlink_route(scope) is not None:
            return await self.unlink_guard(scope, receive, send)
        if account_route(scope) is not None:
            return await self.account_guard(scope, receive, send)
        if write_route(scope) is not None:
            return await self.write_guard(scope, receive, send)
        if route_for(scope) is not None:
            return await self.guard(scope, receive, send)
        if exact and path == '/health' and raw in (None,b'/health'):
            return await self.app(scope, receive, send)
        return await JSONResponse({'detail':'Unavailable'},status_code=404,headers={'Cache-Control':'no-store'})(scope,receive,send)

class NoStoreFastAPI(FastAPI):
    """Outermost HTTP policy, including Starlette-generated error responses.

    Do not modify response bodies, await ordering, or the Safe Send lock scope.
    Proxy hints are advisory, not proof of proxy configuration.
    """
    async def __call__(self, scope, receive, send):
        if scope.get('type') != 'http':
            return await super().__call__(scope, receive, send)
        async def policy_send(message):
            if message.get('type') == 'http.response.start':
                message = dict(message)
                policy = {b'cache-control': b'private, no-store, max-age=0',
                          b'pragma': b'no-cache', b'expires': b'0',
                          b'surrogate-control': b'no-store', b'x-accel-buffering': b'no'}
                message['headers'] = [(k,v) for k,v in message.get('headers', [])
                                      if k.lower() not in policy] + list(policy.items())
            return await send(message)
        return await super().__call__(scope, receive, policy_send)

app = NoStoreFastAPI(title='CoupleJudge restricted B4.5B candidate',docs_url=None,redoc_url=None,openapi_url=None)
for router in (auth_router,couples_router,decisions_router,outcomes_router,outcome_reviews_router,outcome_revisions_router,love_bank_router,recommendations_router,constraint_router,invitation_router,unlink_router):
    app.include_router(router,prefix='/api/v1')

@app.get('/health')
def health():
    return {'status':'ok','phase':'B4.8B-supervised','release_ready':False}

# Never route a private request through the regular FastAPI serializer.
app.add_middleware(RestrictedSafeSendBoundary)
