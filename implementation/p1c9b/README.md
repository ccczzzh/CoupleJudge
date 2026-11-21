# P1C-9B — Durable idempotency receipts for one typed invite revoke (TEMP ONLY)

**Scope:** synthetic isolated OS-native database service with same-transaction
write + receipt, recoverable after response uncertainty and process crash.
**Production status:** NOT APPROVED, NO-GO.

## Immutable baseline

- P1C-9A passed full Windows + Ubuntu [CI run 44938210040](https://github.com/ccczzzh/CoupleJudge/actions/runs/44938210040).
- P1C-9A pinned parent commit:
  `2977e92f7347a1d2db8287fe201e29949f54d520`.
- Protected Main commit:
  `527eb915b20258047a8a9d4bfec2f2ef3599db8d`.
- P1C-9B adds **eight new files only**, under
  `implementation/p1c9b/` and `.github/workflows/p1c9b-isolated.yml`.
  The P1C-9A/B/C parent source, real Main backend route, OS transport,
  production admission, local G01 and migration 0009 remain untouched.
- Tests create real **disposable** Windows app/service accounts or Linux
  non-root user / nobody service account and separate SQLite fixture under
  ephemeral GitHub-runner TEMP folders. No real DB or deployment access.

## Exactly what changes

1. Inherits P1C-9A's genuine OS-kernel peer checks, trusted supervisor-only
   grant issuance and 256-bit random one-use capability tied to the
   observed live app PID, OS process generation, intended invite digest,
   service-derived owner and fixed `couple.invite.revoke` operation.
2. Disables P1C-9A's old `p1c9a_redeem` command in this derived service.
   This prevents bypassing the new durable receipt. The even older
   P1C-8C bearer-only `revoke_invite_atomic` remains DENIED.
3. The new exactly typed app command is `p1c9b_commit` carrying only
   `{op,digest,auth_digest}`. For this operation, `auth_digest` is the
   **opaque authorization grant**, not a reusable user bearer digest.
   The service rejects extra fields, SQL, other-role callers, foreign
   PID/generation, wrong targets, unknown/expired/consumed grants and
   FENCE/LOCKOUT.
4. The service consumes the in-memory grant and executes
   `BEGIN IMMEDIATE`: reauthenticate the source session from the
   service-owned DB, verify the actor and invite owner, conditionally
   update one pending invite, insert an immutable
   `durable_revoke_receipts` record keyed by the SHA-256 of the grant,
   and `COMMIT`. Any failure before COMMIT rolls back **both** the invite
   state and the receipt. Only an outcome of `REVOKED` can be recorded.
5. A retry of the same token from the same *still-live* worker within a
   bounded 20-second window reads the committed receipt and returns
   `{"ok":true,"value":"REVOKED","replayed":true}`. It does not create
   a new receipt or update the invite again. A token spent on a failed
   transaction has no receipt and cannot be rearmed.
6. The supervisor-only, strict `p1c9b_receipt` command accepts the
   same exact token and target hash and returns a typed result **only if
   the matching durable committed receipt exists**. It is read-only in
   OPEN, FENCED **and LOCKOUT**, including after an abrupt service crash.
   This never re-enables app writes or issues a new grant. All unsupervised
   receipt queries are denied. `p1c9b_receipt_count` is a supervisor-only
   test operation.
7. The new receipt table is added only to the temporary, newly created
   isolated SQLite fixture. A service restart sees the persisted table but
   resumes **LOCKOUT**, never OPEN.

### What "lost response" testing actually means

Two separate test cases deliberately model an *ambiguous* response:

- **Client-discarded reply:** the native app test sends a successful
  commit request, **deliberately discards** its first received response,
  then retries using the same worker/grant. The replay reads the unchanged
  durable record. This is a *simulated lost client reply*, **not an
  actual injected network or Windows named-pipe packet drop**.
- **Fixed post-COMMIT fault:** for the fixed synthetic `HJKLMNPQRSTU`
  invite only, the service commits both rows and then returns an explicit
  `P1C9B_SYNTHETIC_POSTCOMMIT_UNCERTAIN` **error response**, not a
  successful outcome. The app recovers on retry and the native supervisor
  independently confirms the durable receipt. After killing the actual OS
  service and restarting into LOCKOUT, only supervisor receipt recovery
  remains possible.

Precommit failure on the fixed synthetic `WXYZ23456789` invite must
leave the invite pending **and zero receipt**, with the spent grant refused.

## Required evidence (not inferred from source)

- `test_durable_receipt.py`: 24 unit contract checks on the **real**
  P1C-9B dispatch implementation and an in-memory-only P1C-9A grant
  issuer, with synthetic disposable SQLite; denies cross-worker, wrong
  target, mismatched receipt, altered session and malformed/SQL payloads.
- `run_lab.py`: native Windows OS SIDs/PIDs + Linux SO_PEERCRED
  UID/PID-generation, multiple true app/service/supervisor identities,
  FENCE and true process kill/restart/LOCKOUT with read-only recovery.
- Original pinned P1C-9A full native grant regression on both OSes.
- Original P1C-8C FastAPI/auth/rollback, P1C-7 read-only and P1C-6
  kernel transport regressions. Original P1B/P1C1 default DENY remain.
- Exact new-file source audit, tracked Main SHA verification, no synthetic
  or real DB files left in the git checkout.
- A **fresh recorded CI run at the final P1C-9B commit** on both OSes must
  show `completed / success` to claim isolated acceptance.

## Explicit limitations / unresolved release risks

- Durable idempotency is **scoped to a single issued grant and one typed
  invite revoke**. It is **not** a general exactly-once API contract;
  independent new grant IDs, duplicate user HTTP requests, multiple app
  workers, distributed DB services and reconnects are not fully modeled.
- Real production HTTP request authentication, trusted issuer and
  PID-generation-bound grant handoff are *not* implemented. P1C-9A's
  issuing supervisor remains synthetic and signals file-based.
- The 20-second same-worker replay window is experimental; outside this
  window, or after restart, the app fails closed and only the trusted
  supervisor can recover receipts. No production reconciler/API is wired.
- The real original Main FastAPI route is **not connected** to P1C-9B.
  Original Main behavior is checked only by inherited P1C-8C CI.
- No actual transport packet-drop tool or crash at the exact instruction
  boundary after commit is injected. Results demonstrate the durable
  state and recovery mechanisms under simulated ambiguity and crash,
  not exhaustive failover or exactly-once effects.
- SQLite journaling under process-crash tests is not proof of power-loss
  or storage-controller failure durability. No production backup/restore,
  data retention or DB engine upgrade certification.
- This receipt is a second synthetic table committed atomically with the
  invite UPDATE, **not** a general multi-table business operation such
  as invite acceptance with multiple user/couple mutations.
- No migration `0009` review, no production schema changes, no
  real credentials/data, no monitored staging service, no rollout.

**All 9 production release gates remain OPEN.**
**CoupleJudge V1.0=NO-GO. Do not merge or deploy this test-only PR.**
