"""Offline PRI-03.2 event schema. No runtime registration, emission or storage."""
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4


class SecurityRejection(Enum):
    AUTHENTICATION_FAILED = "authentication_failed"
    ACCESS_DENIED = "access_denied"


def rejection_record(*, event: SecurityRejection, observed_at: datetime) -> dict[str, str]:
    """Build a fresh allowlisted value; never accept request or correlation text."""
    if type(event) is not SecurityRejection:
        raise ValueError("unsupported security event")
    # Require trusted UTC, without invoking caller-provided tzinfo conversions.
    if type(observed_at) is not datetime or observed_at.tzinfo is not timezone.utc:
        raise ValueError("security event time must be UTC")
    return {
        "event": event.value,
        "outcome": "rejected",
        "occurred_at": observed_at.isoformat(timespec="seconds"),
        "event_id": uuid4().hex,
    }
