"""Offline validation for a future BTWN MySQL migration target.

This module never opens a database connection.
Validation does not authorize migration execution.
The Alembic env.py safety lock must remain active.
"""

from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


def validate_mysql_target(
    raw_url: str,
    expected_database: str,
) -> None:
    """Validate target identity and charset without connecting."""

    if not raw_url or not raw_url.strip():
        raise ValueError("Explicit MySQL migration URL is required")

    if not expected_database or not expected_database.strip():
        raise ValueError("Explicit expected database name is required")

    try:
        url = make_url(raw_url)
    except (ArgumentError, TypeError) as exc:
        raise ValueError("Invalid MySQL migration URL") from exc

    if url.drivername != "mysql+pymysql":
        raise ValueError("Only mysql+pymysql is permitted")

    if not url.host:
        raise ValueError("MySQL host must be explicit")

    if not url.database or url.database != expected_database:
        raise ValueError("MySQL database name does not match")

    if url.query.get("charset") != "utf8mb4":
        raise ValueError("MySQL charset must be utf8mb4")
