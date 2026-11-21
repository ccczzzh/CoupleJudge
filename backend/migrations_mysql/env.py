"""BTWN MySQL migration environment.

Step 6.80.60: fail-closed safety placeholder.

No database connection or migration is permitted until
the MySQL safety gates and migration baseline are implemented
and explicitly approved.
"""
# P1C-1: enforced at the ORIGINAL entrypoint before DB/FS/migration imports.
from p1c_gate import require_entrypoint as _p1c_require_entrypoint
_p1c_require_entrypoint("mysql_alembic_env")


raise RuntimeError(
    "BTWN MySQL migrations are disabled in Step 6.80.60. "
    "Database connections and migrations are not permitted."
)
