"""BTWN G01 migration environment -- ordinary Alembic CLI is DISABLED.

G01-B5.2C safety hold (review branch only).

Do not accept a database URL, path override, command-line flag, or environment
variable as permission to run migrations. Any future controlled migration
entrypoint must be reviewed independently, use an explicitly verified database
connection and authorization, and pass the separately approved safety gates.

This module deliberately fails before opening or creating any database file.
It also blocks Alembic commands such as `stamp` and `current` that would
otherwise enter this environment. No public `0009` migration is enabled.
"""

raise RuntimeError(
    "STOP: BTWN G01 Alembic environment is disabled for ordinary CLI use; "
    "no database connection or revision stamping is authorized."
)
