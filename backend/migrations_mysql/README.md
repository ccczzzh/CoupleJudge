# BTWN MySQL Migration Environment

Status: DISABLED
Project step: 6.80.60

## Purpose

This directory is reserved for an independent MySQL 8.0
migration environment.

It must not reuse the existing SQLite migration history.

## Safety Rules

1. Keep backend/migrations/ and backend/alembic.ini unchanged.
2. Never store database credentials in repository files.
3. Do not enable migrations without explicit approval.
4. Require a separate MySQL connection configuration.
5. Reject SQLite URLs in the MySQL migration environment.
6. Never automatically execute migrations during app startup.
7. Verify backup and restore before modifying existing data.
8. Preserve historical decision ordering during data migration.
9. Validate MySQL constraints and concurrent HTTP operations.
10. Do not treat static DDL compilation as a live MySQL test.

## Current State

- MySQL DDL static compilation: 11/11 PASS.
- Identifier collation verification: 4/4 PASS.
- Backend regression: 223/223 OK (49.109s).
- Alembic safety lock: PASS.
- MySQL migration versions: NONE.
- Live MySQL verification: NOT PERFORMED.
- Docker image build: NOT PERFORMED.
- Production deployment: NOT PERFORMED.

## Activation

The migration environment remains disabled until its
implementation, safety tests, and activation are explicitly approved.
