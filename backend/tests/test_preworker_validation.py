"""Restricted ASGI boundaries with no database or network I/O."""
from concurrent.futures import ThreadPoolExecutor
import json
import unittest
from threading import Barrier
from unittest.mock import AsyncMock, MagicMock, Mock, patch
from uuid import UUID

from fastapi import HTTPException

from app.schemas.decisions import ProposalInput
from app.services import g01_account_invite_boundary_candidate as account
from app.services.g01_account_invite_boundary_candidate import AccountInviteBoundary
from app.services.g01_business_write_safe_send_candidate import BusinessWriteSafeSend, parse_payload
from app.services.g01_couple_me_safe_send_candidate import CoupleMeSafeSendCandidate
from app.services.g01_private_get_registry_candidate import query_for, route_for
from app.services.g01_unlink_boundary_candidate import UnlinkBoundary


DECISIONS = "/api/v1/decisions"
PROPOSAL = DECISIONS + "/00000000-0000-4000-8000-000000000001/proposal"
LOGIN = "/api/v1/auth/wechat/login"
UNLINK = "/api/v1/couples/unlink/requests"
EXIT = "/api/v1/couples/unlink/safety-exit"
CREATE = "/api/v1/couples/invites"
ACCEPT = CREATE + "/accept"
CODE = b'{"code":"ABCDEFGHIJKL"}'
LOGIN_CODE = b'{"code":"ABCDEFGHIJKL","adult_confirmed":true}'


class _BoundaryCase(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        for name in ("app.database._session_factory",
                     "app.database.create_engine", "httpx.get", "socket.getaddrinfo",
                     "socket.socket.connect", "socket.socket.connect_ex"):
            guard = self.enterContext(patch(name, side_effect=AssertionError(name)))
            self.addCleanup(guard.assert_not_called)

    async def denied(self, boundary, method, path, body=b"", *, query=b"", status=422,
                     token=b"x" * 43, extra=()):
        headers = [(b"content-type", b"application/json"), *extra]
        if path != LOGIN:
            headers.append((b"authorization", b"Bearer " + token))
        if path in (UNLINK, EXIT):
            headers.append((b"idempotency-key", b"k" * 16))
        scope = dict(type="http", method=method, path=path, raw_path=path.encode(),
                     headers=headers, query_string=query)
        chunks = iter(((body[:8], True), (body[8:], False)))
        messages = []

        async def receive():
            chunk, more = next(chunks)
            return {"type": "http.request", "body": chunk, "more_body": more}

        async def send(message):
            messages.append(message)

        await boundary(self.factory)(scope, receive, send)
        start, response = messages
        self.assertEqual(start["type"], "http.response.start")
        self.assertEqual(start["status"], status)
        self.assertIn((b"cache-control", b"no-store"), start["headers"])
        self.assertEqual(response["type"], "http.response.body")
        self.assertEqual(json.loads(response["body"]), {"detail": "Unavailable"})


class PreworkerValidation(_BoundaryCase):
    def setUp(self):
        super().setUp()
        self.factory = Mock(side_effect=AssertionError("unexpected database factory"))
        self.addCleanup(self.factory.assert_not_called)
        guard = self.enterContext(patch("anyio.to_thread.run_sync", side_effect=AssertionError("worker")))
        self.addCleanup(guard.assert_not_called)

    def test_payload_parser(self):
        self.assertEqual(parse_payload(b'{"option":"ok"}', ProposalInput).option, "ok")
        self.assertIsNone(parse_payload(b"", None))
        for raw in (b"null", b"[]", b'{"option":"ok",}', b'{"option":true}',
                    b'{"option":"a","option":"b"}', b'{"option":"a","actor":"probe"}',
                    b'{"option":NaN}', b'{"option":"\xff"}'):
            with self.subTest(index=len(raw)), self.assertRaises(ValueError):
                parse_payload(raw, ProposalInput)

    def test_query_parser(self):
        scope = dict(type="http", method="GET", path=DECISIONS)
        route = route_for(scope)
        self.assertEqual(query_for(scope, route), {"limit": 20, "offset": 0})
        scope["query_string"] = b"limit=100&offset=0"
        self.assertEqual(query_for(scope, route), {"limit": 100, "offset": 0})
        for raw in (b"limit=1&%6cimit=2", b"actor=probe", b"limit=%", b"limit=%FF",
                    b"limit=101", b"offset=-1", b"limit=1" + b"&" * 2042):
            scope["query_string"] = raw
            with self.subTest(query=raw[:20]):
                with self.assertRaises(HTTPException) as caught:
                    query_for(scope, route)
                self.assertEqual(caught.exception.status_code, 422)

    async def test_account_and_invite_denials(self):
        for raw in (b'{"code":"probe","code":"again"}', b'{"code":"probe","openid":"other"}',
                    b'{"code":"probe"', b'{"code":123}'):
            await self.denied(AccountInviteBoundary, "POST", LOGIN, raw)
        await self.denied(AccountInviteBoundary, "POST", "/api/v1/couples/invites",
                          b'{"ttl_minutes":30,"inviter_id":"probe"}')

    async def test_login_requires_explicit_adult_declaration_before_worker(self):
        # The same parser/model is used by the real restricted login boundary.
        model = account.ROUTES[LOGIN][1]
        self.assertIs(parse_payload(LOGIN_CODE, model).adult_confirmed, True)
        for raw in (b'{"code":"probe"}',
                    b'{"code":"probe","adult_confirmed":false}',
                    b'{"code":"probe","adult_confirmed":null}',
                    b'{"code":"probe","adult_confirmed":1}',
                    b'{"code":"probe","adult_confirmed":"true"}',
                    b'{"code":"probe","adult_confirmed":true,"adult_confirmed":false}',
                    b'{"code":"probe","adult_confirmed":true,"birth_date":"2000-01-01"}'):
            with self.subTest(body=raw):
                await self.denied(AccountInviteBoundary, "POST", LOGIN, raw)

    async def test_business_and_unlink_denials(self):
        await self.denied(BusinessWriteSafeSend, "PATCH", PROPOSAL,
                          b'{"option":"probe","created_by":"other"}')
        await self.denied(BusinessWriteSafeSend, "PATCH", PROPOSAL, b'{"option":1}')
        await self.denied(UnlinkBoundary, "POST", UNLINK, b'{"confirm":1,"wechat_code":"probe"}')
        await self.denied(UnlinkBoundary, "POST", UNLINK,
                          b'{"confirm":true,"wechat_code":"probe","requester_id":"other"}')

    async def test_chunked_body_limits(self):
        for boundary, method, path in ((AccountInviteBoundary, "POST", LOGIN),
                                       (BusinessWriteSafeSend, "PATCH", PROPOSAL),
                                       (UnlinkBoundary, "POST", UNLINK)):
            with self.subTest(path=path):
                await self.denied(boundary, method, path, b" " * 65536)
                await self.denied(boundary, method, path, b" " * 65537, status=413)

    async def test_private_read_denials(self):
        for query in (b"limit=1&limit=2", b"token=probe", b"limit=%ZZ", b"limit=0",
                      b"offset=9223372036854775701", b"x" * 2049):
            await self.denied(CoupleMeSafeSendCandidate, "GET", DECISIONS, query=query)


class AttemptLimits(_BoundaryCase):
    def setUp(self):
        super().setUp()
        self.now = 100.0
        self.limits = account._AttemptLimits(lambda: self.now)
        self.enterContext(patch.object(account, "_attempts", self.limits))
        # Only stand in for the session context and the authenticated lookup.
        self.factory = MagicMock()
        self.session = self.factory.return_value.__enter__.return_value
        self.session.get_bind.return_value.dialect.name = "mysql"
        self.actor = UUID(int=1)
        self.session.scalar.return_value = self.actor

    async def test_login_shared_across_requests_before_exchange(self):
        with patch.object(account.auth, "exchange_wechat_code",
                          side_effect=HTTPException(401, "private")) as exchange:
            with self.assertNoLogs(level="INFO"):
                for i in range(10):
                    await self.denied(AccountInviteBoundary, "POST", LOGIN,
                                      json.dumps({"code": f"fixture-{i}", "adult_confirmed": True}).encode(), status=401,
                                      extra=[(b"x-forwarded-for", str(i).encode())])
                self.now += 9.99
                with patch("anyio.to_thread.run_sync", side_effect=AssertionError("worker")):
                    await self.denied(AccountInviteBoundary, "POST", LOGIN, LOGIN_CODE, status=429,
                                      extra=[(b"forwarded", b"invalid"), (b"x-real-ip", b"other")])
                self.assertEqual(exchange.call_count, 10)
                self.now = 110.0
                await self.denied(AccountInviteBoundary, "POST", LOGIN, LOGIN_CODE, status=401)
                self.assertEqual(exchange.call_count, 11)

    async def test_verified_actor_not_token_or_forwarded_identity(self):
        for path, operation, limit, body in ((CREATE, "create_invite", 3, b"{}"),
                                            (ACCEPT, "accept_invite", 6, CODE)):
            self.session.scalar.return_value = self.actor
            with patch.object(account.couples, operation,
                              side_effect=HTTPException(409, "private")) as mutation:
                with self.assertNoLogs(level="INFO"):
                    for i in range(limit + 1):
                        await self.denied(AccountInviteBoundary, "POST", path, body,
                                          token=bytes([65 + i]) * 43,
                                          extra=[(b"x-real-ip", str(i).encode()),
                                                 (b"x-user-id", str(i).encode())],
                                          status=409 if i < limit else 429)
                self.assertEqual(mutation.call_count, limit)
                self.session.scalar.return_value = UUID(int=2)
                await self.denied(AccountInviteBoundary, "POST", path, body, status=409)
                self.assertEqual(mutation.call_count, limit + 1)
                self.assertEqual(mutation.call_args.kwargs["actor"], UUID(int=2))
        # Only timestamps and verified UUIDs can reach the attempt queues.
        for queue in (*self.limits._requests.values(), *self.limits._actors.values()):
            for timestamp, actor in queue:
                self.assertIsInstance(timestamp, float)
                self.assertTrue(actor is None or isinstance(actor, UUID))
        self.now += 60
        self.assertTrue(self.limits.admit("create", self.actor))
        self.assertTrue(self.limits.admit("accept", self.actor))

    async def test_bogus_bearers_bounded_without_charging_an_actor(self):
        self.session.scalar.return_value = None
        await self.denied(AccountInviteBoundary, "POST", ACCEPT, CODE, token=b"bad", status=401)
        await self.denied(AccountInviteBoundary, "POST", ACCEPT, CODE,
                          extra=[(b"authorization", b"duplicate")], status=401)
        self.factory.assert_not_called()
        for i in range(20):
            await self.denied(AccountInviteBoundary, "POST", ACCEPT, CODE,
                              token=bytes([65 + i]) * 43, status=401)
        with patch("anyio.to_thread.run_sync", side_effect=AssertionError("worker")):
            await self.denied(AccountInviteBoundary, "POST", ACCEPT, CODE, status=429)
        self.assertEqual(self.factory.call_count, 20)
        self.assertFalse(self.limits._actors["accept"])
        await self.denied(AccountInviteBoundary, "POST", CREATE, b"{}", status=401)

    async def test_exhaustion_does_not_block_logout_revoke_or_safety_exit(self):
        for mode in ("login", "create", "accept"):
            for _ in range(21):
                self.limits.admit(mode)
                if mode != "login":
                    self.limits.admit(mode, self.actor)
            self.assertFalse(self.limits.admit(mode))
        self.session.execute.return_value.rowcount = 1
        scope = dict(type="http", method="POST", path="/api/v1/auth/logout",
                     headers=[(b"authorization", b"Bearer " + b"x" * 43)])
        receive = AsyncMock(return_value={"type": "http.request", "body": b""})
        with patch.object(AccountInviteBoundary, "_send") as deliver:
            await AccountInviteBoundary(self.factory)(scope, receive, AsyncMock())
            deliver.assert_called_once()
            self.assertEqual(deliver.call_args.args[1], 204)
        with patch.object(account.couples, "revoke_invite", side_effect=HTTPException(409)) as revoke:
            await self.denied(AccountInviteBoundary, "POST", CREATE + "/revoke", CODE, status=409)
            revoke.assert_called_once()
        with patch.object(UnlinkBoundary, "_unlink", return_value=409) as unlink:
            await self.denied(UnlinkBoundary, "POST", EXIT,
                              b'{"confirm":true,"wechat_code":"fixture"}', status=409)
            unlink.assert_called_once()

    def test_concurrent_admission(self):
        for mode, actor, expected in (("login", None, 10), ("accept", self.actor, 6)):
            gate = Barrier(16, timeout=10)

            def attempt(_):
                gate.wait()
                return self.limits.admit(mode, actor)

            with ThreadPoolExecutor(max_workers=16) as pool:
                self.assertEqual(sum(pool.map(attempt, range(16))), expected)

    def test_many_delayed_lookups_cannot_evict_live_actor(self):
        for _ in range(3):
            self.assertTrue(self.limits.admit("create", self.actor))
        for i in range(2, 1002):
            self.limits.admit("create", UUID(int=i))
        self.assertEqual(len(self.limits._actors["create"]), 256)
        self.assertFalse(self.limits.admit("create", self.actor))
        self.now += 60
        self.assertTrue(self.limits.admit("create", self.actor))
        self.assertEqual(len(self.limits._actors["create"]), 1)
