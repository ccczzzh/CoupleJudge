"""P1C-10B strict original Main ORM adapter with durable request binding.

The original Main route/function execute UNCHANGED on a new HTTP request;
P1C10A's exact SQLAlchemy AST allowlist is reused unmodified and the only
service writes are translated to p1c10b_commit. Already-committed exact
request keys use a separate, verified request-recovery handler, not a
pretend pending invite or a generic ORM bypass.
"""
from __future__ import annotations
from p1c10a_orm_adapter import (
    StrictOriginalAcceptSession, UnsupportedRemoteORM,
    request_accept_context,
)

class HttpIdempotentAcceptSession(StrictOriginalAcceptSession):
    def _request(self,packet):
        op=packet.get("op")
        if op=="p1c10a_view":
            packet=dict(packet,op="p1c10b_view")
        elif op=="p1c10a_commit":
            packet=dict(packet,op="p1c10b_commit")
        # Original P1C7 auth and GET /couples/me typed read remain exact.
        return super()._request(packet)

def session_factory(root,events):
    return lambda:HttpIdempotentAcceptSession(root,events)
