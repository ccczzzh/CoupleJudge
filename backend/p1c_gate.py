"""P1C-1 original-entrypoint maintenance admission: ALWAYS DENY (staging).

This is the real import used at the top of the original CLI/Alembic and
container start entrypoints on a protected isolated branch, not a simulation
that pretends maintenance has been authorized.

No provider, environment flag, token, file, dynamic import, or production
coordinator is connected. Only an independently reviewed replacement using
OS-authenticated admission and true process/DBAPI ownership may ever allow
execution. NEVER delete this barrier or merge the staging branch to Main.
"""
from __future__ import annotations

ENTRYPOINTS = frozenset((
    "init_local_db", "baseline_existing_db",
    "upgrade_step12", "upgrade_step13", "upgrade_step14",
    "upgrade_step15", "upgrade_step18", "upgrade_step22_8",
    "upgrade_step22_9_7", "sqlite_alembic_env", "mysql_alembic_env",
    "container_startup",
))
DENIAL = "BTWN_P1C_ENTRYPOINT_DENIED_NO_APPROVED_COORDINATOR"


class EntrypointDenied(RuntimeError):
    pass


def require_entrypoint(entrypoint: str) -> None:
    """Fail closed before any SQLAlchemy, sqlite3, Alembic or path side effect.

    Strict identity is used for auditing which original entrypoint hit the
    barrier. Every caller is denied, including unknown labels. NO bypass.
    """
    if type(entrypoint) is not str or entrypoint not in ENTRYPOINTS:
        raise EntrypointDenied(DENIAL + ": UNKNOWN_ENTRYPOINT")
    # P1C-3: isolated TEMP runner can exercise the REAL original
    # scripts.baseline_existing_db entrypoint under a supervisor-installed
    # in-memory test bridge. This is NOT an environment / CLI allow flag:
    # bridge is absent in ordinary processes and the original entrypoint
    # still denies before touching any persistent database.
    # The bridge must NEVER return normally; it exits the module before
    # its legacy initialization, baseline, or migration code can run.
    if entrypoint == "baseline_existing_db":
        import sys
        bridge = sys.modules.get("_p1c3_lab_bridge")
        if bridge is not None:
            bridge.run_from_original_entrypoint(entrypoint)
            raise EntrypointDenied(DENIAL + ": BRIDGE_RETURNED_UNSAFE")
    raise EntrypointDenied(DENIAL + ": " + entrypoint)
