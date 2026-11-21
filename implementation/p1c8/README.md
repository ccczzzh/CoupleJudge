# P1C-8 — Actual Main couple-invite revoke over atomic typed IPC

**Status: isolated implementation and CI validation candidate only. NOT a
production-ready ORM bridge, database migration, release or deployment.**

**Pinned base:** P1C-7 commit `70c7190bb35c8422737e32c9e86c1f4e857c98f1`.
Protected Main stays `527eb915b20258047a8a9d4bfec2f2ef3599db8d`.
The uncommitted G01 worktree and migration `0009` are neither read nor run.

## Exact scope

This is the first strictly typed **real business WRITE** following P1C-7's
read-only original FastAPI/auth compatibility slice. The selected operation is
`POST /api/v1/couples/invites/revoke`.

- `backend/app/api/couples.py` is copied unchanged into a disposable test
  root. The real route still calls `revoke_couple_invite(db, ...)`.
- `backend/app/services/couple_linking.py` is copied unchanged. Its original
  code checks the invite's creator, checks pending status, assigns
  `invitation.status = "revoked"`, and calls `session.flush()`.
- The isolated app-UID/SID process uses the original bearer-auth dependency,
  which recognizes synthetic tokens and resolves a distinct `auth` scope.
  Only the test's admission coordinator and `_session_factory` are patched.
- `orm_adapter.py` recognizes the **single exact** original
  `select(CoupleInvite).where(CoupleInvite.code_hash == digest)` AST, returns
  the read-only synthetic fields needed by the original business function,
  then stages precisely one `pending -> revoked` change in memory.
  `flush()` is staging only. The original `with db.begin():` success
  boundary sends a strictly typed `revoke_invite_atomic` request.
- `service_server.py` extends the genuine P1C-7/P1C-6 separate OS-service
  code. The dedicated account exclusively opens its own synthetic SQLite
  fixture. It re-checks invite existence, creator ID, and pending status,
  then executes a conditional UPDATE inside `BEGIN IMMEDIATE`.
  The service COMMITs after exactly one row changes, or ROLLBACKs on error.
  No SQL text or generic DBAPI request can be supplied by clients.
- A fixed **synthetic-only** failing code triggers an exception *after* UPDATE
  but *before* COMMIT. This tests actual SQLite rollback without introducing
  a client-controllable fault flag.

## CI acceptance checks (execution required, not assumed)

1. Real Main POST with missing/unknown bearer => 401; valid non-creator => 403.
2. Real Main POST with creator => 204; replay => 400; only one row revoked.
3. Deterministic pre-commit service error => 503; failed code remains pending.
4. Original P1C-7 read-only GET /couples/me => 200.
5. App account cannot open service SQLite; raw SQL and unknown ORM denied.
6. OS supervisor FENCE => subsequent original POST fails 503; committed row stays.
7. Simulated abrupt service death => original POST fails 503; restart enters
   LOCKOUT, retains successful commit, denies writes after restart.
8. Windows SID/Named Pipe and Ubuntu UID/SO_PEERCRED integration, plus P1C-7,
   P1C-6, P1C-1 and P1B regression suites.
9. Source audit finds exactly eight new isolated P1C-8 files plus a strictly\n   allowlisted Windows-only response-flush fix in P1C-6 native transport; Main SHA,
   original business/auth service, production default-DENY and migrations are unchanged.

CI: `.github/workflows/p1c8-isolated.yml`. A draft PR targets the isolated\nP1C-7 branch to expose both native OS matrix job results without merging.\nDuring P1C-8B Windows verification, an intermittent legacy P1C-6\n`WINDOWS_PIPE_RESPONSE_DENIED` failure was traced to immediate pipe disconnect\nfollowing the service reply. The minimal P1C-6 native transport change adds\n`FlushFileBuffers(handle)` before disconnect. It is explicitly audited as an\nadditive-only six-line change. A new full dual-OS CI run must verify it.
Standalone AST check:
`python -m unittest discover -s implementation/p1c8 -p test_write_contract.py -v`.
Native cross-account integration **must run only on ephemeral GitHub Actions**
using `python -B implementation/p1c8/run_lab.py`. Never run the privileged
cross-account harness on a developer's ordinary Windows computer.

## Security limitations that block production

- **No cryptographically bound auth/API request provenance at service level.**
  The test service validates the caller's actual app OS UID/SID and checks
  that a supplied UUID matches the invite owner, but the typed service request
  does not independently bind that UUID to the bearer session or a
  PID/generation-specific admission lease. An app-account compromise could
  forge a user_id. It would be unsafe to deploy this WRITE command as-is.
- The adapter has a purposefully narrow, session-shaped interface. It is NOT
  a remotely functional SQLAlchemy Session: generic execute/add/commit,
  nested transactions/savepoints, lazy loads, joins and multi-table flows
  remain denied. This first write tests a **single-row transaction** only.
- No production Uvicorn worker enrollment, complete pool lifecycle, real
  user records, real schema migration, actual backup/restore or power-loss
  durability certification. The service uses tiny, disposable fixture tables.
- Duplicate requests **reject** with the original API's HTTP 400; no durable
  idempotency-key/result-replay protocol exists yet. Fail-closed rejection is
  not exactly-once delivery.
- The injected failure tests rollback before commit; it does not solve
  ambiguous client response loss after a successful commit.
- The unchanged Main production startup remains default DENY; successful
  isolated CI can NEVER remove a release gate or authorize deployment.

**Gate status: all 9 production release gates OPEN. CoupleJudge V1.0 NO-GO.**
