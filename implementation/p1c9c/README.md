# P1C-9C — Original-business-aligned multi-table invite acceptance (isolated)

**Status:** synthetic isolated implementation requiring exact-commit Windows
and Ubuntu CI. **Not production.** This stage descends from the successful
P1C-9B SHA `6f2c2cdfc8a4b32e3c53befadcabb91ac410fdfc` on a
dedicated branch, with protected Main unchanged at
`527eb915b20258047a8a9d4bfec2f2ef3599db8d`.

## Original Main source used as business authority

Original, unchanged files:
- `backend/app/services/couple_linking.py`,
  `accept_couple_invite()`, `_eligible()`, `_partner_roles()`
- `backend/app/api/couples.py`, `POST /couples/invites/accept`
- `backend/app/models/couple_invite.py`,
  `backend/app/models/user.py`, `backend/app/models/couple.py`

The original application validates an unexpired pending code, rejects
self-acceptance, checks both users are unlinked and absent from an active
couple, claims the invitation and both users conditionally, creates one
active couple and returns the couple. Its original partner role rule is:
male + female => male Partner A, female Partner B; otherwise inviter A,
invitee B. All changes belong to one original caller transaction, using
a nested transaction and conditional SQLAlchemy UPDATEs.

**P1C-9C models these invariants in a FIXED native service operation.**
It does **not** run the original `accept_couple_invite()` function over
a complete remote ORM or connect its original FastAPI endpoint to IPC.
That end-to-end adapter is future work. Claim only business-semantics-aligned
service isolation, not untouched Main accept-API integration.

## Scope and trust boundaries

1. The existing P1C-9B dedicated service, trusted supervisor kernel
   identity, OS app SID/UID, PID and process generation checks are inherited.
   P1C-9A service-side random 256-bit grants remain strict and short-lived.
2. A real app OS process enrolls a bounded intent using
   `p1c9c_enroll` with only `{op,digest}`. Enrollment is **not**
   authorization. Supervisor issues `p1c9c_issue` only after independent
   session lookup of the *acceptor* and pending invite owner, eligibility,
   expiry and self-acceptance checks.
3. Supervisor-issued opaque grant is bound to actual enrolled worker
   PID/generation, target digest, fixed `couple.invite.accept` operation,
   resolved session principal and expiry. App cannot issue or self-certify
   actor UUID; no extra SQL, role or user_id fields are accepted.
4. The app's sole new write is `p1c9c_accept` using exactly
   `{op,digest,auth_digest}`, where `auth_digest` is the grant secret,
   **not** the user's reusable bearer/session hash. The service validates
   the grant and consumes it before starting the transaction.
5. Inside the **same** SQLite `BEGIN IMMEDIATE`, the service independently
   revalidates the acceptor session, invitation owner/status/expiration,
   both user eligibility (flag and active couple), derives original role
   ordering, conditionally updates invite to accepted + used_by/used_at,
   conditionally claims **both** users, inserts one active Couple and
   inserts its immutable `durable_accept_receipts` result row. Every
   exception before COMMIT rolls back **every row in all four tables**.
6. On a successful same-worker same-grant replay within 20 seconds,
   the service rechecks durable receipt, worker identity and actual
   committed invitation/couple/linked-user business state, and returns
   the original couple_id / role result. No second couple is inserted.
7. Supervisor `p1c9c_receipt` read-only recovery is available in OPEN,
   FENCED and after restart LOCKOUT, while all app writes remain denied.
   `p1c9c_snapshot` exposes only fixture-domain counts to the supervisor.
8. All parent P1C-9B typed revoke/receipt operations remain source
   unchanged. The new operations cannot use a revoke-bound grant.

## Test-only schema clarification

The P1C-8 fixture had only `pending/revoked` status and abbreviated
users/couples. Only when the new temporary fixture is freshly initialized,
P1C-9C extends it with `accepted`, `expires_at`,
`accepted_by_user_id`, `used_at`, user sex/linked flags, couple linked date,
seven synthetic users and ten new synthetic invitations.

This is NOT a production schema or Alembic migration. The inherited P1C9B
fixture is untouched; the only new persistent test table is
`durable_accept_receipts`. The temporary table rebuild cannot be promoted
directly into a production migration.

The original P1C-7 fixture includes an unrelated active couple, retained
as a regression guard. New synthetic users are independent and unlinked;
the test refuses linked flags OR existing active couple membership.

## Acceptance evidence needed

- At least 30 direct service-dispatch unit tests in
  `test_accept_contract.py`: all four tables, three injected precommit
  failure points, one-winner acceptance of competing codes, self/expired/
  linked/active-couple denials, sex-based and fallback partner roles,
  cross PID/worker generation, same-grant replay and receipt tamper denial.
- Native OS-account integration on Windows and Ubuntu from
  `run_lab.py`: real app, service and supervisor identities, eight
  authorized intents, real same-account child PID theft, two simultaneous
  IPC requests competing for one acceptor, three rollback points,
  FENCE and actual process death/restart/LOCKOUT with immutable receipts.
- The exact P1C-9B, P1C-9A, P1C-8C, P1C-7 and P1C-6 native suites and
  default-DENY regression. Each result is meaningful only at its precise
  CI commit SHA.
- Strict source audit proving exactly eight P1C-9C-only additions,
  unchanged protected Main, untouched P1C-9B/9A sources, no G01 or
  migration 0009 and no database artifact in the checkout.

## Explicit non-goals and release blockers

- Original FastAPI `POST /couples/invites/accept` is **not** wired to
  P1C-9C and the original SQLAlchemy service method is **not** invoked
  through a remote session in this stage; only semantic invariants are
  tested against their unchanged source.
- Single dedicated service serializes SQLite transactions. This is not
  proof of PostgreSQL/MySQL distributed behavior or per-user locking
  across multiple service instances; it is not general ORM compatibility.
- The trusted issuer and secret handoff are synthetic CI artifacts, not
  production authenticated web ingress.
- Only same-grant idempotency and supervisor read-only receipt recovery
  are modeled. No general API request idempotency key, cross-worker
  replay after crash, distributed receipts or exactly-once delivery.
- Service process-crash tests are not power-loss storage durability tests.
  No true production backup/restore or credential lifecycle certification.
- No real data, migration, production admission, G01, deployment or merge
  permission. Not every real schema column or index is implemented.
- Product owner has not accepted the sex/partner-role policy for public
  use; original Main explicitly calls for confirmation.

**P1C-9C isolated acceptance must come from a recorded same-SHA
Windows+Ubuntu CI run and source audit.**
**All 9 production release gates remain OPEN; CoupleJudge V1.0 NO-GO.**
