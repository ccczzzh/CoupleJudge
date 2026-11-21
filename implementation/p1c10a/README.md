# P1C-10A — Real unchanged Main accept API and original business function, isolated

**Purpose.** Bridge the **actual unchanged** FastAPI
`POST /api/v1/couples/invites/accept` and `accept_couple_invite()`
through a strict, statement-recognizing temporary Session to the typed,
independently authenticated native P1C-9C four-table service. This
addresses the specifically documented P1C-9D gap that P1C-9C only
executed a new **business-semantics-aligned** service implementation,
not the original Main route or original SQLAlchemy business function.

**Baseline:** P1C-9D archival SHA
`e5ffbf8bcaddb0928727043fe1abea77f459d7f5`, exact-commit
[Windows and Ubuntu success CI 44941898364](https://github.com/ccczzzh/CoupleJudge/actions/runs/44941898364).
Protected `main` stayed
`527eb915b20258047a8a9d4bfec2f2ef3599db8d`.
Only new files inside `implementation/p1c10a/` and the matching
isolated GitHub Actions workflow are authorized.

## What actually executes

- The original `backend/app/dependencies.py::get_current_user_id`
  runs unmodified, performing a real code-path bearer check and
  `AuthSession`/User lookups via P1C-7 narrow auth adapter; HTTP
  authorization failures remain 401.
- The original `backend/app/api/couples.py::accept_invite()` runs
  unmodified; FastAPI validates `InviteCode` with extra fields forbidden.
- The original `backend/app/services/couple_linking.py::
  accept_couple_invite()` **itself** executes unchanged, including
  `with session.begin_nested()`, pending/expiration checks, both
  `_eligible()` user/active-couple lookups, `_partner_roles()`,
  conditional invitation `update`, two conditional User `update`
  statements, `session.add(Couple)`, `flush()`, and return.
- The original API constructs `CoupleResult` **before exiting its
  outer transaction**. The OS-trusted synthetic supervisor first
  issues the PID/generation-bound 256-bit capability and the dedicated
  service reserves a random immutable couple UUID. The strict Session
  sets that **service-chosen** ID at its simulated `flush()` so the
  response model and final DB receipt are identical.
- The strict app-side Session deliberately does **not execute SQL**.
  It parses and allowlists the exact original SQLAlchemy AST shapes,
  checks the exact expected query/update order and staged values,
  and only on successful original outer transaction exit sends
  `{op:"p1c10a_commit",digest,auth_digest:one_use_grant}`.
  The dedicated service validates actual OS UID/SID, kernel PID and
  process generation, grant, bearer session owner/expiry and current
  database state, then atomically changes **all four tables**:
  invitation status/accepted_by/used_at, two user link flags,
  one active couple with reserved service-generated ID, and durable
  result receipt.
- Original nested `begin_nested` is an *in-memory staging boundary*
  in the remote adapter, **not a network-distributed SQL SAVEPOINT**.
  Real authoritative transactions, conditional writes and rollback
  occur exclusively in the dedicated service. Other ORM methods,
  SQL strings, arbitrary IDs, queries or updates fail closed.
- The test-only ASGI wrapper parses the exact HTTP bearer/code and
  binds their digests plus the supervisor-supplied grant using a
  request-local `ContextVar`. The service requires a match to the
  bearer digest recorded when the supervisor independently issued
  the grant. This wrapper is **not** a production coordinator or
  independently trusted web ingress. No Main middleware was edited.
- The original production admission broker is **not enabled**; only
  the CI actor patches its coordinator and session-factory functions
  for one disposable `TestClient` lifespan, as in P1C-7/8.
  The protected `main` remains unchanged and default DENY.

## What is tested

1. Real Windows/Ubuntu separate OS service, app and supervisor
   identities; service-owned temporary SQLite only; strict one-use
   PID/generation binding (different app process, same account denied).
2. Actual original FastAPI 200 / structured UUID result, original
   bearer 401, unknown token 401, schema extra-field 422,
   original Main 400/503 handling, role ordering, active couple GET 200.
3. No app-provided user UUID; wrong bearer for trusted grant, invented
   grant, SQL, cross-target and legacy unreserved P1C-9C writes denied.
4. Both original Main requests competing for one acceptor yield one
   successful couple; service is final authority.
5. Three deterministic server precommit faults roll back all four
   tables and reject the original Main route (503); no receipt is
   persisted for failed attempts.
6. Native FENCE and real service crash/restart into LOCKOUT deny
   original Main API while supervisor retains read-only persisted
   exact couple receipt; no silently re-enabled write authority.
7. Direct original business function/AST parser unit test suite
   and complete inherited P1C-9C/D, 9B, 9A, 8C, 7, 6, P1B/P1C1
   security regression on both OSes.
8. Exact source-delta audit with unchanged Main and migrations.
   No production DB, G01, migration 0009, production credentials,
   production release, or test source changes in parent stage.

## Scope limits — do not overclaim

- **Not production ingress or a generic SQLAlchemy-over-IPC driver.**
  The original function runs against a specialized test-only,
  shape-recognizing Session, not a real distributed SQLAlchemy
  transaction. Cross-transaction isolation and SAVEPOINT semantics
  on a production DB engine are not proved.
- Supervisor issuance and handoff are CI-synthetic, not a real web
  admission trust chain. A fake local admission grant remains limited
  to disposable TestClient patching. The actual Main Uvicorn
  startup remains default-denied.
- An HTTP success with a stable reserved couple UUID proves local
  non-ambiguous success only. A second fresh HTTP call to the already
  accepted code is still rejected by the original business function.
  The native service's same-grant idempotency and supervisor-only
  durable receipt are not an HTTP-wide exactly-once contract.
- Failure after a real successful database COMMIT but before an
  original HTTP response is not fully reconciled by this adapter.
  No real transport loss, power-loss, backup/restore, multi-host DB
  engine, external session issuer, load test or data migration.
- The original Main source chooses sex-based Partner A/B roles;
  source author notes product owner confirmation is needed before
  any public deployment.
- Test-only before-commit response is a preview; it is not durable
  until the final service ACK. If the final acknowledgement is
  ambiguous, the original HTTP response must fail closed and the
  trusted supervisor must reconcile. Production workflow is open.

**Exact-CI acceptance:** New stage claims PASS only with *final SHA*
two-platform completed/success logs; no skipped regressions.

**Nine authoritative production gates OPEN. CoupleJudge V1.0 NO-GO.
PR Draft, unmerged. No deployment.**
