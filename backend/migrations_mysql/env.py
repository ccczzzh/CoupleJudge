"""BTWN MySQL migration environment.

Step 6.80.60: fail-closed safety placeholder.

No database connection or migration is permitted until
the MySQL safety gates and migration baseline are implemented
and explicitly approved.
"""

raise RuntimeError(
    "BTWN MySQL migrations are disabled in Step 6.80.60. "
    "Database connections and migrations are not permitted."
)
