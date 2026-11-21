# P1C-8 — Isolated authenticated invite-revoke milestone (B/C/D)

**P1C-8B** reached verified Windows and Ubuntu CI PASS in run
`44935465172` (2026-11-21). **P1C-8C** passed both operating systems in
[run 44936492312](https://github.com/ccczzzh/CoupleJudge/actions/runs/44936492312)
on pinned commit `85a50f92127b46c3eb3528fe667777fd64e291be`.
**P1C-8D** archives the evidence, residual risks and next-stage entry rules
without deployment or relaxation of any production safety gate.

### P1C-8D evidence handoff

- [Formal isolated acceptance and evidence matrix](P1C8D_ACCEPTANCE.md)
- [Open risk register with proposed closure proof](P1C8D_RISK_REGISTER.md)
- [Next-stage entry and production NO-GO contract](P1C8D_NEXT_STAGE_GATES.md)

**Stage outcome:** B/C technical isolated acceptance **PASS**. D archival
requires a fresh two-OS CI pass at its own final commit before being marked
complete. **Production remains NO-GO.**
This remains a **synthetic temporary-lab implementation only**. P1C-8C cannot
enable a production release, a production auth worker, or a SQLAlchemy gateway.

Protected Main is pinned at `527eb915b20258047a8a9d4bfec2f2ef3599db8d`.
The base P1C-7 commit is `70c7190bb35c8422737e32c9e86c1f4e857c98f1`.
Local G01 and migration `0009` are not accessed. The PR targets the isolated
P1C-7 branch, not Main, and is deliberately DRAFT.

## Scope: original Main invite revoke, no generalized ORM

The original `POST /api/v1/couples/invites/revoke` route, original
`get_current_user_id` bearer-auth dependency, and original
`revoke_couple_invite()` business method run unchanged inside the disposable
app-account actor's FastAPI TestClient. Only its temporary admission provider
and DB session factory are injected. The app process cannot directly open the
service-account-owned synthetic SQLite vault.

The original business function must still authorize the invite's creator,
require a pending code and call `flush()`. The strict P1C-8 adapter only stages
this **one pending -> revoked row** until `with db.begin()` completes. No
other write statement, arbitrary SQL, transaction nesting, or raw DBAPI is
implemented.

### P1C-8C principal authorization redesign

**P1C-8B defect:** the native service checked app-supplied `user_id` against
the invitation owner, but did not independently prove that this UUID belonged
to the authenticated request. Any app-account client could forge that UUID.

**P1C-8C fix:**

1. A **disposable test-only ASGI request wrapper** hashes each original Bearer
   token and assigns an isolated `ContextVar` **before** FastAPI transfers
   execution between async and sync worker threads. An API session captures
   its own request digest; a missing context fails closed.
2. The original FastAPI authentication dependency still executes its own
   `auth` scope and verifies the session. This is not bypassed or replaced.
3. `revoke_invite_atomic` IPC now accepts **exactly** `op`, `digest`
   (invitation-code hash), and `auth_digest` (opaque bearer-token hash).
   It rejects all `user_id`, `role`, `sql` or unknown fields.
4. The **service** opens `BEGIN IMMEDIATE`, queries its **service-only**
   `auth_sessions` joined to `users`, requires an existing, unrevoked,
   unexpired session, **derives actor UUID from the database** and compares
   it to the inviter UUID. Only then does it conditionally update one pending
   invite, verify rowcount 1 and COMMIT.
5. Every failure before COMMIT performs ROLLBACK, including a deterministic
   synthetic post-UPDATE/pre-COMMIT failure. Service FENCE/LOCKOUT always
   denies application operations. Any duplicate/replay of an already revoked
   invite fails; there is no automatic result replay.

The digest is **bearer-equivalent authority**: possession of a valid digest
from a real session can authorize a write on the test-only service. It is not
a bound, signed, one-time service capability. Compromised app processes that
possess another user's valid digest can impersonate them. This fix removes
**UUID-only spoofing**, not every form of app compromise.

### Explicitly tested threats

- Forged owner `user_id` with/without a real different-user session.
- Other-user, unknown, expired, revoked and non-existent-user sessions.
- Missing, malformed and extra IPC fields, claimed supervisor role, and SQL.
- Direct service calls from a non-app OS principal and missing PID generation.
- Two concurrent original FastAPI POST requests against the **same** invite:
  exactly one committed revocation, with the loser denied.
- Replay after the first commit, FENCE denial, service crash & LOCKOUT.
- P1C-7 and P1C-6 original native-transport regressions, preserved
  production default-DENY, and no database outside the ephemeral TEMP roots.

Unit evidence: `test_write_contract.py` (10 ORM cases) plus
`test_service_auth.py` (20 direct service authorization/atomicity cases,
using a disposable, separate SQLite fixture without the native transport).

Native integration: `python -B implementation/p1c8/run_lab.py` on ephemeral
GitHub Actions Windows and Ubuntu runners only. **Do not run it on a developer
workstation**: it creates/removes real local test OS accounts. CI workflow:
`.github/workflows/p1c8-isolated.yml`.

## Deliberately open risks / production blockers

- The service independently checks token-hash ownership, but **does not
  cryptographically bind** the session to a signed worker generation,
  per-request admission grant, immutable IPC peer identity, or expiring
  one-time write capability. Any process already running as the permitted
  app OS principal can send a valid stolen digest.
- The temporary ASGI wrapper exists only inside the app actor. There is **no
  production request-context propagation / attested token issuance**.
  Real production Main startup and admission remain default DENY.
- No production-grade policy for credential hashing/rotation, one-time
  capability revocation, IPC sender compromise, key lifecycle or audit logs.
- One conditional invite UPDATE is atomic, but there are no tested multi-table
  transactions, full SQLAlchemy identity map, lazy loads, general ORM writes,
  distributed concurrency, or retry-safe durable idempotency keys.
- A response lost **after COMMIT** still produces an ambiguous client result.
  No exactly-once or automatic replay of success is claimed.
- No real data, full schema, migration, backup/restore certification,
  long-lived production worker admission, or deployable service binary.
- The P1C-8B native Windows pipe fix in
  `implementation/p1c6/native_transport.py` is preserved and strictly
  allowlisted by `implementation/p1c8/audit.py`.

**B/C acceptance evidence:** 10+20 unit cases, Windows/Ubuntu OS-native
FENCE and crash integration, and all previous regressions passed in run
`44936492312`. That passing tested commit is separately identified above.
The P1C-8D document-only commit must also pass its source audit and CI
before archival closure; a previous green run does not validate a new SHA.

**All nine production release gates OPEN. CoupleJudge V1.0 remains NO-GO.**
