# P1C-10B — HTTP request-bound authorization and durable acceptance reconciliation

**Scope:** a new **isolated GitHub CI-only** extension of accepted P1C-10A
SHA `1b555e86080aa74ddb9db1483b2bf5122f21553c`, dual-platform
[run 44943668715](https://github.com/ccczzzh/CoupleJudge/actions/runs/44943668715).
No changes to original protected Main code, original FastAPI endpoint or
business function, previous P1C stages, real DB, G01 or migration `0009`.

## Why

P1C-10A verified the real original FastAPI
`POST /api/v1/couples/invites/accept` and unchanged
`accept_couple_invite()`, but a consumed invitation normally rejects
another HTTP request—even one representing a retry after a successful
commit whose HTTP reply was lost. Its opaque grant was bound to one
worker PID and only stored an operation-specific result receipt.

P1C-10B adds a **request identity** to make the accepted result
reconcilable. A client-provided `Idempotency-Key` (canonical UUID v4)
is **not an authorization credential**. In the isolated test, a
trusted OS supervisor receives the exact request key, target invitation
hash and independently validated bearer session hash, then binds
the `SHA256(key)` request identity to a new short-lived worker grant.
The app process cannot issue this grant itself.

## First request (unchanged original Main business method)

1. Real separate OS app process enrolls a target invite via native IPC;
   trusted OS supervisor binds `SHA256(Idempotency-Key)` to that target
   and issues a distinct 256-bit capability bound to the actual
   kernel-observed worker PID/generation, target, live authenticated
   session and request identity.
2. Disposable ASGI ingress supplies the original HTTP bearer digest,
   invitation hash and grant to a request-local ContextVar.
3. Original `get_current_user_id`, original FastAPI accept route,
   original `accept_couple_invite()` and `CoupleResult` execute.
   The **unchanged P1C-10A strict SQLAlchemy AST interpreter** stages
   the original business function's exact `begin_nested`,
   `scalar`, `get`, conditional `UPDATE`, `add`, and `flush`
   calls. This is not a generic SQL driver or distributed SAVEPOINT.
4. Only successful original outer transaction completion triggers
   `p1c10b_commit` (three exact native IPC packet fields).
   The service re-authenticates the current session, validates
   target and both users, and under one SQLite `BEGIN IMMEDIATE`
   updates the invite, both user flags, inserts one active Couple,
   **inserts the original durable accept receipt AND the new durable
   HTTP request receipt**, then commits. Every pre-COMMIT error
   rolls back all records. The response UUID is reserved by the
   service, not chosen by the app.

## Same-request recovery from a new app PID

1. A first real OS app worker completes the unchanged original API
   accept, but the **test client deliberately discards its HTTP reply**.
   The actor exits; no privileged replay secret is carried into the
   new process. This simulates a missing response, **not** an actual
   TCP packet drop.
2. A new native app process with a different actual kernel PID
   enrolls the same target. The trusted supervisor binds the **same**
   canonical `Idempotency-Key` and live original bearer session.
   The service reads its durable HTTP receipt, verifies its exact
   request hash, invitation, actor, bearer hash and four-table business
   state, and issues a **fresh PID/generation-bound one-use REPLAY
   capability**. An old grant cannot be transferred to the new PID.
3. The isolated ASGI replay handler (NOT an original Main code edit)
   first runs the **unchanged original Main authentication dependency**
   `get_current_user_id` against the current bearer. It then sends
   the same current bearer hash and its fresh replay capability in
   three native packet fields. The service rechecks the live session,
   real OS peer PID/generation, exact committed request, unchanged
   actor and linked business state; only on success does the handler
   return **HTTP 200 with the original CoupleResult**. This is an
   explicitly separate read-only recovery branch; it does NOT re-run
   the original accept business function for an already-committed
   invitation and cannot perform a database write.
4. Any unrelated new HTTP key, changed target, other live bearer
   principal, unknown key, reused grant, cross-PID stolen grant or
   raw SQL is rejected. The server enforces conflict/expiry, not
   merely a client-side key comparison.

## Crash / LOCKOUT

- Native service crash/restart enters LOCKOUT. Original application
  reads/writes and replay requests are denied; the supervisor can
  query `p1c10b_read` for existing immutable receipts **read-only**
  while the bearer session is still valid. This does not reactivate
  issuance or make a production HTTP response available in LOCKOUT.
- FENCE behaves analogously. The exact original committed couple ID,
  accepted invitation, two linked user flags, legacy durable accept
  receipt and new HTTP-request receipt survive without an extra link.

## Test evidence / acceptance conditions

- New dual-OS runner uses **two real OS app worker processes, different
  observed PIDs**, a separate dedicated service identity and a
  separate supervisor OS identity, all on disposable CI runners.
- Original Main HTTP success 200, bearer 401, Pydantic extra field
  422, wrong bearer 503, missing key 503 and three distinct
  precommit failure paths 503. The result is committed once only.
- New worker reauthenticates the bearer via original Main and obtains
  the **identical** JSON `CoupleResult` and UUID (200) using a
  fresh trusted grant, with no new database rows.
- Key+session+target conflict, wrong bearer, wrong request key,
  reuse of already consumed grant, cross-PID stolen grant, app
  receipt access and unscoped legacy writes denied.
- Trusted supervisor can inspect COMMITTED or ABSENT without app
  read permission. Crash and FENCE deny app replay; after restart
  the supervisor read-only result remains verifiable in LOCKOUT.
- P1C-10A, P1C-9C/9B/9A, P1C-8C, P1C-7, P1C-6 and P1B/P1C1
  previous security/regression suites run unchanged on both OSes.
  Strict delta audit rejects any parent/Main file changes.

## Explicit production limits

This is **not a production authenticated HTTP ingress**: the
supervisor-to-app request-key/grant handoff is synthetic; the
disposable ASGI replay handler is not installed in Main.
The original unchanged FastAPI route runs for NEW accepts; duplicate
replay is handled by a different explicitly test-only recovery branch.
Original nested transactions are staged by a strict interpreter,
not a distributed SQLAlchemy SAVEPOINT. There is no external real DB
migration, production load/transaction audit, multi-node lock
coordination, true network-response fault injection, physical
power-loss, backup/restore, credential rotation, expiration of
persisted request IDs, retention policy, or product-owner
confirmation of role rules. HTTP client-supplied request keys are
never elevated to independent authority.

A new active grant is deliberately required for a repeated request;
the service cannot simply restart from LOCKOUT and accept a write.
The old service cannot guarantee HTTP exactly-once semantics against
a malicious or compromised production issuer or external database.
This stage tests narrow exactly-once **committed result retrieval**
under the trusted synthetic lab assumptions.

**All nine authoritative production gates remain OPEN.
CoupleJudge V1.0 NO-GO. Draft PR unmerged; no deploy.**
