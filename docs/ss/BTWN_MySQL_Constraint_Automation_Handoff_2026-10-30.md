# BTWN MySQL Constraint Automation — Development Handoff

Date: 2026-10-30
Project: CoupleJudge / BTWN
Development stage: Step 6.80.60

## Git State

Branch: test/mysql-constraints-integration-20261030
Commit: 10c5391
Commit message: test: add opt-in MySQL constraint integration tests

The working tree was confirmed clean after the commit.
No push or merge has been performed.

## Automated Test Results

Test file:
backend/tests/test_mysql_constraints_integration.py

Five top-level unittest methods passed.

- FOREIGN KEY: 21/21 references tested.
- UNIQUE: 6/6 constraints tested.
- CHECK: 16/16 constraints tested.
- Intentional Python exception rollback: passed.
- MySQL server UUID verification: passed.
- Default opt-out behavior: passed.
- Missing and incorrect UUID rejection: verified.

Total constraint sample coverage: 43/43.

This is sample-based constraint coverage, not complete
database behavioral or application security coverage.

## Isolation and Data Safety

Isolated Docker MySQL container: btwn-mysql-test
Dedicated database: btwn_test_constraints
Expected table count: 11
Database engine: InnoDB
Expected server UUID:
e0b7bb8e-d47f-11f1-b55a-4f1ea9f7da5f

The server UUID must be verified again if the isolated
MySQL container is recreated.

The integration tests require explicit opt-in and an
expected server UUID.

Tests use transactions and rollback.
All 11 test tables were independently verified empty
after the final successful test run.

The isolated MySQL container uses tmpfs storage.
Do not restart or remove it casually.

## Safety Restrictions

Do not modify the real development SQLite database.
Do not remove the MySQL Alembic migration safety lock.
Do not automatically run migrations.
Do not automatically commit, push, merge, or deploy.
Do not advance beyond Step 6.80.60 without an explicit decision.

## Outstanding Work

- Primary key constraint testing.
- Foreign key DELETE and UPDATE behavior testing.
- MySQL migration validation.
- Application-level API authorization testing.
- Final integration test code quality review.
- Decision on whether and when to push or merge this branch.

The historical complete backend regression result was
223/223 passed on 2026-10-28; this suite was not rerun
as part of the current MySQL constraint work.