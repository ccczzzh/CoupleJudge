"""Staging-only admission boundary for CoupleJudge database sessions.

SECURITY NOTE (P1B): there is NO operational production coordinator here.
Every attempted lease fails closed. This module must not be merged or deployed
until an independently reviewed OS-authenticated owner/epoch coordinator, hard
entrypoint interlocks and all other release gates are implemented and approved.

The optional replacement of private functions in unit tests is TEST injection,
not production authorization. There is deliberately NO environment toggle,
shared secret, localhost bypass, or default-allow path.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
import os
from typing import Iterator

from fastapi import HTTPException, status


_VALID_ROLES = frozenset(("api", "auth", "background"))
_CURRENT: ContextVar[AdmissionGrant | None] = ContextVar(
    "btwn_p1b_active_session_grant", default=None
)


@dataclass(frozen=True)
class AdmissionGrant:
    role: str
    worker_pid: int
    worker_epoch: str
    lease_id: str


def _unavailable() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="维护安全协调器未就绪；拒绝数据库操作",
    )


def _acquire_from_coordinator(role: str) -> AdmissionGrant:
    """Intentionally unimplemented. No production broker has been approved."""
    raise _unavailable()


def _release_to_coordinator(grant: AdmissionGrant) -> None:
    """Intentionally unimplemented. No release protocol is approved."""
    raise _unavailable()


def _verify_with_coordinator(grant: AdmissionGrant) -> None:
    """Only a separately authenticated coordinator may validate a live lease.

    This function remains default-DENY. P1B-2's TEMP process harness
    temporarily injects an isolated test broker; no production opt-in exists.
    """
    raise _unavailable()


def _checkout_to_coordinator(grant: AdmissionGrant, record_id: str) -> None:
    raise _unavailable()


def _checkin_to_coordinator(grant: AdmissionGrant, record_id: str) -> None:
    raise _unavailable()


def _physical_open_to_coordinator(grant: AdmissionGrant, record_id: str) -> str:
    """Register a new physical DBAPI connection independently of a Session.

    Remains default-DENY outside TEMP test injection.
    """
    raise _unavailable()


def _physical_close_to_coordinator(record_id: str, proof: str) -> None:
    """Close a physical pooled DBAPI connection without using thread context."""
    raise _unavailable()


def _validate_grant(grant: AdmissionGrant, role: str) -> None:
    if (
        not isinstance(grant, AdmissionGrant)
        or grant.role != role
        or grant.worker_pid != os.getpid()
        or type(grant.worker_epoch) is not str
        or len(grant.worker_epoch) < 16
        or type(grant.lease_id) is not str
        or len(grant.lease_id) < 16
    ):
        raise _unavailable()


def require_active_session_grant() -> AdmissionGrant:
    """Fail closed for cached Session factory and every Engine pool checkout."""
    grant = _CURRENT.get()
    if grant is None:
        raise _unavailable()
    _validate_grant(grant, grant.role)
    if grant.role not in _VALID_ROLES:
        raise _unavailable()
    # Structural grant fields are NOT sufficient for authorization.
    # The broker must still confirm current lease / epoch on every use.
    _verify_with_coordinator(grant)
    return grant


def begin_session(role: str) -> AdmissionGrant:
    """Open a standalone lease not bound to a particular thread's ContextVar.

    FastAPI sync generator dependencies may enter and leave on different
    threads. A lease is retained by the guarded Session object, not a
    ContextVar token spanning its entire generator yield.
    """
    if role not in _VALID_ROLES:
        raise _unavailable()
    grant = _acquire_from_coordinator(role)
    _validate_grant(grant, role)
    return grant


def end_session(grant: AdmissionGrant) -> None:
    _validate_grant(grant, grant.role)
    _release_to_coordinator(grant)


@contextmanager
def grant_context(grant: AdmissionGrant) -> Iterator[AdmissionGrant]:
    """Activate a lease only for a single synchronous operation/call stack.

    ContextVar.set/reset happen in the SAME executing thread/context, even
    when a generator is resumed in a different FastAPI thread later.
    """
    _validate_grant(grant, grant.role)
    active = _CURRENT.get()
    if active is not None and active != grant:
        raise _unavailable()
    _verify_with_coordinator(grant)
    if active == grant:
        # Same-lease re-entry during SQLAlchemy's call stack is safe.
        yield grant
        return
    marker = _CURRENT.set(grant)
    try:
        yield grant
    finally:
        _CURRENT.reset(marker)


@contextmanager
def admitted_session(role: str) -> Iterator[AdmissionGrant]:
    """Separates API, auth and background scopes, holding lease through close.

    In production this currently ALWAYS fails. Test code may monkeypatch the
    private broker functions to test lifecycle wiring, but those injected
    grants are not valid evidence of production worker attestation.
    """
    if role not in _VALID_ROLES:
        raise _unavailable()
    if _CURRENT.get() is not None:
        # Nested independent auth/business sessions must never silently share
        # an owner token; a future broker needs an explicit nesting protocol.
        raise _unavailable()
    grant = _acquire_from_coordinator(role)
    _validate_grant(grant, role)
    token = _CURRENT.set(grant)
    try:
        yield grant
    finally:
        try:
            _release_to_coordinator(grant)
        finally:
            _CURRENT.reset(token)


def readiness() -> None:
    """An app without an OS-authenticated coordinator must not claim healthy."""
    raise _unavailable()
