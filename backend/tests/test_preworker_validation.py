"""P0-21: exercise real restricted boundaries before any worker or I/O."""
import json
import unittest
from unittest.mock import Mock, patch

from fastapi import HTTPException

from app.schemas.decisions import ProposalInput
from app.services.g01_account_invite_boundary_candidate import AccountInviteBoundary
from app.services.g01_business_write_safe_send_candidate import BusinessWriteSafeSend, parse_payload
from app.services.g01_couple_me_safe_send_candidate import CoupleMeSafeSendCandidate
from app.services.g01_private_get_registry_candidate import query_for, route_for
from app.services.g01_unlink_boundary_candidate import UnlinkBoundary


DECISIONS = "/api/v1/decisions"
PROPOSAL = DECISIONS + "/00000000-0000-4000-8000-000000000001/proposal"
LOGIN = "/api/v1/auth/wechat/login"
UNLINK = "/api/v1/couples/unlink/requests"


class PreworkerValidation(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.factory = Mock(side_effect=AssertionError("unexpected database factory"))
        self.addCleanup(self.factory.assert_not_called)
        for name in ("anyio.to_thread.run_sync", "app.database._session_factory",
                     "app.database.create_engine", "httpx.get", "socket.getaddrinfo",
                     "socket.socket.connect", "socket.socket.connect_ex"):
            guard = self.enterContext(patch(name, side_effect=AssertionError(name)))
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

    async def denied(self, boundary, method, path, body=b"", *, query=b"", status=422):
        headers = [(b"content-type", b"application/json")]
        if path != LOGIN:
            headers.append((b"authorization", b"Bearer " + b"x" * 43))
        if path == UNLINK:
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

    async def test_account_and_invite_denials(self):
        for raw in (b'{"code":"probe","code":"again"}', b'{"code":"probe","openid":"other"}',
                    b'{"code":"probe"', b'{"code":123}'):
            await self.denied(AccountInviteBoundary, "POST", LOGIN, raw)
        await self.denied(AccountInviteBoundary, "POST", "/api/v1/couples/invites",
                          b'{"ttl_minutes":30,"inviter_id":"probe"}')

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
