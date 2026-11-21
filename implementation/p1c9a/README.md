# P1C-9A — Supervisor-issued, OS worker-bound one-use write grants (TEMP ONLY)

**Status: isolated implementation candidate. Not production authorization.**

This phase derives *only* from the audited P1C-8D handoff commit
`9c145236d042075686b43ec7b9287c8f3193e213`; protected Main remains
`527eb915b20258047a8a9d4bfec2f2ef3599db8d`. No existing source,
Main API/auth route, migration, G01 file, production DB, or production
deployment is altered. No runtime secret or customer token is involved.

## Security objective

P1C-8C rejected untrusted `user_id` claims and used a service-owned lookup
of `auth_sessions`, but the `auth_digest` itself was a **reusable
bearer-equivalent credential** from any permitted app-account process.

P1C-9A experimentally separates **trusted issuance** from **worker execution**:

1. A real app OS process enrolls a *pending* intent for an invite-code digest.
   The service observes actual kernel OS SID/UID, PID and process generation;
   no client-chosen PID, `user_id` or `role` is accepted. Enrollment is
   **not approval**; it is bounded in time and in count.
2. A separate trusted **supervisor OS principal** supplies the user's
   synthetic valid session hash and target invite. Only its kernel-confirmed
   identity is allowed to invoke `p1c9a_issue`. The service revalidates the
   session against its own DB, confirms the authenticated actor is the
   *pending invitation owner*, and requires exactly one enrolled worker
   for that target. Wrong user, missing intent, duplicates or ambiguous
   multiple workers are denied.
3. The **service** creates a fresh 256-bit unpredictable opaque capability
   using `secrets.token_hex(32)`, keeps only its SHA-256 index, and binds the
   grant to the observed worker PID/generation, actor UUID, exact invite
   digest, fixed `couple.invite.revoke` operation and expiry. The grant is
   returned only to the supervisor OS principal.
4. The disposable CI supervisor gives the random secret to the intended
   app process through a test-only TEMP signal file (NOT a production handoff).
   The app uses `p1c9a_redeem` to submit it. The service independently
   verifies exact operation/target and live worker PID/generation and marks
   the capability used **before** invoking the unchanged P1C-8C
   service-owned auth + atomic conditional revoke operation. Any failure
   permanently consumes that grant until a trusted new issuance.
5. In this prototype, P1C-6 native transport already permits exactly the
   three wire fields `op`, `digest`, `auth_digest`. For
   `p1c9a_redeem` **only**, `auth_digest` carries an opaque capability
   token, not the original bearer hash; the real token is never sent
   by the app on the grant redemption path. There is no parser change
   and no generic RPC/SQL tunnel.
6. `revoke_invite_atomic` **without a grant** is explicitly denied in this
   P1C-9A service, despite being supported by P1C-8C's separate isolated
   test harness. The P1C-8C native regression still tests its historical
   milestone independently.
7. After restart, P1C-6/P1C-8C fail-closed **LOCKOUT** still applies.
   Grants are deliberately in service process memory and not durable;
   stable/replayable operation results after a lost response are
   deferred to P1C-9B.

## Verified/required negative tests

- App principal cannot issue its own approval or spoof supervisor role.
- Supervisor cannot issue a grant for another user's invite.
- Legacy bearer-only write and arbitrary random capability both denied.
- Real second app-account child process (same UID/SID, **different PID**),
  given a valid stolen capability over stdin, is denied.
- Changing target invite digest or process generation denies redemption.
- Short-lived grants expire and cannot be replayed; successful grant can
  revoke exactly one pending invite and cannot be used a second time.
- Expired/revoked user session, corrupted/extra IPC fields, unknown grants,
  raw SQLite access and service FENCE all deny.
- Unused pending grant cannot be used after abrupt OS process death;
  service restart persists the committed **test** invitation but remains
  LOCKOUT, preventing both issuance and redemption.
- Test accounts, private service vault and signal files are removed by
  ephemeral CI cleanup, not retained as production artifacts.

**Proof split:** `test_grant_contract.py` unit-tests the *real* new dispatch
method with mocked OS identities and disposable SQLite. `run_lab.py`
executes the IPC transport with **real distinct Linux UIDs / Windows
account SIDs and OS kernel-observed PIDs**. The existing P1C-8C, P1C-7,
P1C-6 and original default-DENY suites run as regressions.

## Explicit non-goals and remaining blockers

- No new Main FastAPI endpoint is patched or converted to use the grant
  protocol in P1C-9A. **The protocol's new issuer/broker is a synthetic CI
  supervisor, not a production authenticated web ingress.** The unchanged
  Main API is covered separately by inherited P1C-8C regression. Therefore
  these results cannot yet prove end-to-end trusted production HTTP intent.
- A supervisor that is itself malicious, or the test TEMP file grant
  handoff being attacked, is not modeled as a trusted production workflow.
  A live production request-to-worker grant transport and trusted issuer
  enrollment/admission proof remain to be designed and independently audited.
- A bearer-equivalent `auth_digest` is supplied to the *trusted supervisor*
  in this synthetic test. A real issuer must prove authentic request intent
  independently, not merely trust an application's claimed digest.
- App workers can enroll arbitrary invite digests, but **cannot mint** a
  capability. Trusted issuer policy must independently decide whether
  any enrolled intent deserves authorization.
- No signed portable token, key rotation, persistent token registry,
  authenticated client transport, stable durable idempotency result,
  guaranteed response after COMMIT, distributed recovery or audit trail.
- Single-worker capability consumption is in-memory, protected by the
  single-threaded IPC service loop; there is no multi-service leader/lock.
- No changes to production migrations/DB topology, no more general ORM,
  no user account data, no multi-row business transaction, no backup/restore
  certification, no real deployment authorization.

**P1C-9A isolated acceptance requires an exact-SHA green Windows + Ubuntu CI
run and strict source audit; passing that does NOT release the system.**

All 9 production release gates remain OPEN. CoupleJudge V1.0 **NO-GO**.
