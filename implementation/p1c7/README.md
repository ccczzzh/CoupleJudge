# P1C-7 — Real Main FastAPI auth/API read-only typed IPC compatibility slice

**Status: isolated TEST integration, not a production API/SQLAlchemy migration.**

Base: verified P1C-6 `f2e42a3f3a0298e223a586d3459f392760b6e578`. Protected Main SHA remains `527eb915b20258047a8a9d4bfec2f2ef3599db8d`. The local G01 detached worktree and `0009` were neither read nor executed.

## Directly inspected pinned Main contracts

- `backend/app/database.py`: real FastAPI `get_db` begins an `api` coordinator scope and obtains a SQLAlchemy Session from a cached `_session_factory`, using physical-connection Pool hooks. It is not a generic remote-ORM client.
- `backend/app/dependencies.py`: `get_current_user_id` uses a separately admitted **auth** scope, `select(AuthSession).where(AuthSession.token_hash == digest)`, plus `db.get(User, session.user_id)`. It checks SHA256 bearer token hashes, expiration, revocation and existing users, and independently returns HTTP 401 for unknown sessions.
- `backend/app/api/couples.py`: the original `GET /api/v1/couples/me` requires that auth principal and executes `select(Couple).where(Couple.status == 'active', or_(Couple.partner_a_id == actor, Couple.partner_b_id == actor)).limit(1)`, returning the actual `CoupleResult` schema.
- `backend/app/main.py` calls `maintenance_admission.readiness()` before starting the real app; it **must remain denied** without a real approved coordinator.

## What P1C-7 implements

- `orm_adapter.py` recognizes **only three exact actual ORM AST shapes** for the above query paths; no raw SQL text, table name or database URL is sent to the service. Unrecognized statements, generic `execute`, `begin`, `commit`, `flush`, `add`, and unapproved roles fail immediately, rather than opening an Engine or falling back to direct sqlite3.
- `service_server.py` derives from the actual P1C-6 **independent service-account OS-native IPC daemon**. It adds only three strictly typed read operations (`lookup_auth_session` with a 64-character lowercase SHA256 digest, `user_exists` with UUID, and `active_couple` with UUID). The automatically-created fixture has a **synthetic minimal auth/user/couple schema**; it is NOT the real application schema, not an Alembic migration, and never uses genuine user records, WeChat codes or tokens.
- `app_actor.py` runs a copy of the **unchanged original backend/app source** in an OS-app-account subprocess. It invokes a real FastAPI `TestClient` against the original `/api/v1/couples/me` route and original `get_current_user_id`/`get_db`. Only within this isolated process, `unittest.mock.patch` substitutes a typed Session factory, a temporary in-memory test grant issuer and readiness; production imports outside this actor stay default DENY. The service nevertheless checks the actual connecting operating-system UID/SID on every IPC request.
- The test verifies original route 200 with the synthetic valid bearer token, missing/unknown bearer 401, distinct `auth` and `api` session open/close lifecycles, rejection of unsupported SQLAlchemy expressions, application-account direct SQLite access denied by OS, and HTTP 503 for the original route after the real service supervisor FENCE. The original Engine constructor is patched to throw if called.
- The only P1C-6 protocol modification is allowing the two **typed** JSON keys `digest`/`user_id` in the bounded native transport parser. The new service still forbids unrecognized operations, SQL text, migration requests and role spoofing; the original P1C-6 service remains separately tested.

## Explicit missing compatibility / production work

1. **No transparent remote SQLAlchemy ORM.** A real app's ORM transactions, `with db.begin()`, `add`, `flush`, lazy relationships, multi-entity joins, `select`/`update`, and atomic business flows are intentionally unsupported. Converting them into an arbitrary-SQL proxy would defeat the access-control design; each business operation needs an independently reviewed typed service command and transaction semantics.
2. **No approved real app worker enrollment.** Test-only patching of the `_session_factory` and coordinator grants is not a production deployment mechanism. P1B independent auth/API/Worker leases, all physical DBAPI topology and real Uvicorn workers have not been registered with the P1C-6 daemon. The real Main startup remains default DENY.
3. **No authentic production data.** The fixture's `auth_sessions`, `users`, `couples` tables contain synthetic UUIDs and a fixed synthetic 43-character test token; they are not full SQLAlchemy models or a production migration.
4. **No actual production scheduled backup, CLI, Alembic, Docker, G01 dirty files, real backup/restore durability or physical power-loss test.** The staged code leaves Main and all original external entrypoints untouched.
5. A process with the approved app SID/UID can call read-only typed IPC methods, because the current lab still lacks an attested per-worker PID/generation roster and separate long-lived auth/API leases. The scenario proves network endpoint OS identity for an isolated app process, not full production provenance.

**Result meaning:** A passing Windows/Ubuntu CI run establishes an exact **read-only compatibility slice of the real Main route/auth source** over a dedicated OS account's native IPC. It does not establish that the complete CoupleJudge app can run on the service. All 9 production release gates remain OPEN, V1.0 **NO-GO**, historical development planning estimate still 82%.

## CI

`python -m unittest discover -s implementation/p1c7 -p test_orm_mapping.py -v` validates the exact SQLAlchemy statement allowlist; `python -B implementation/p1c7/run_lab.py` executes the actual original FastAPI/auth source with the separate OS service account and native IPC on hosted Windows and Ubuntu. CI also retains P1C-6 crash LOCKOUT, P1C-5 OS ACL, and P1B-1 original default-deny regressions.
