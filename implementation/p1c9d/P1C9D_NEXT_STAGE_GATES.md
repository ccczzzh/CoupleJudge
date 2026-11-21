# P1C-9D — Next Isolated Stage Entry and Production Prohibitions

**Date:** 2026-11-21 UTC  
**Source-of-truth baseline:** P1C-9C commit
`2f65cf57739b165a6b6d4931c97b59ced8e64f2e`,
[Windows + Ubuntu CI run 44941444325](https://github.com/ccczzzh/CoupleJudge/actions/runs/44941444325).
This is a **proposal for staged engineering**, not approval to merge,
migrate a production DB or deploy.

## A. What has been completed

- P1C-9A: actual OS native peer PID/generation-bound, separate
  supervisor-issued single-use grant in synthetic CI.
- P1C-9B: a fixed invite-revoke and immutable receipt in one SQLite
  transaction, plus read-only recovery after crash/LOCKOUT.
- P1C-9C: a **fixed service operation** following original Main
  invite-acceptance invariants, atomically changing invitation,
  two user flags, one active couple and durable result receipt.
- Original Main FastAPI accept route and original SQLAlchemy
  `accept_couple_invite()` remain unchanged and NOT connected
  to the new P1C-9C service.

**P1C-9D itself only archives evidence.** Documentation-only green CI
does not add new product capabilities.

## B. Proposed next isolated milestone: P1C-10A original Main accept-route adapter

The next highest-value engineering hypothesis is not another synthetic
SQL path. It is testing **the unchanged real FastAPI route and original
business function** with a narrowly typed, independently authorized
IPC adapter while preserving production default DENY.

Before implementing it, explicitly scope and approve:

1. **Original method semantics.** Its `with session.begin_nested()`,
   `session.get(User,...)`, scalar `select`, conditional
   `update(...).values(...)`, `session.add(Couple)` and `flush()`
   need a *restricted* transaction state machine or a clearly
   documented, separately reviewed fixed-operation replacement.
   Do not pretend the original code ran if it did not.
2. **Request provenance.** A separate OS-trusted issuer must derive
   the acceptor from a validated original Main HTTP session and
   bind exact request intent/code hash, worker PID and generation,
   operation, expiry and revocation. No app-supplied `user_id`,
   session digest alone, SQL, file path or role may authorize writes.
3. **Transaction compatibility.** Original nested transaction intent
   must preserve atomicity across invitation, both user claims,
   relationship insert and durable result, including rollback and
   SAVEPOINT-like failure boundaries where semantically necessary.
4. **Response and idempotency.** The exact original `CoupleResult`
   tuple/couple_id must be stable on a trusted same-request retry,
   including synthetic lost response and restart/reconciliation.
   New unrelated HTTP requests must not inherit the old grant.
5. **Negative cases.** Expiry, self-acceptance, either user linked,
   existing active couple despite inconsistent flags, two competing
   invites, cross-PID stolen grant, replay after FENCE, unknown
   operations, malformed IPC, wrong target and all three injected
   transaction faults.
6. **Evidence and tools.** Only new branch, synthetic OS identities
   and temporary SQLite. Run actual unchanged original Main app
   dependency chain and route in isolated TestClient on BOTH Windows
   and Ubuntu; preserve P1C-9C/B/A, P1C-8C, P1C-7, P1C-6 and P1B/P1C1
   original deny regressions.
7. **Product role policy.** Retain existing role assignment in tests
   as source-of-truth behavior; separately seek product-owner approval
   before any public deployment or alternate UX policy.

A named and scoped P1C-10A specification, trust-boundary map, and
adverse-case test matrix are necessary before claiming the next
stage implements the original business route. The user authorizing
isolated development does not waive production release approvals.

## C. Success criteria for the next isolated implementation

- Original `POST /couples/invites/accept` gives the original response
  model under authenticated user context, with 401/400 and all original
  business constraints retained.
- The original business function **is demonstrably executed**, or an
  explicit and audited replacement is truthfully identified.
- No generic SQLAlchemy RPC tunnel or arbitrary `UPDATE` is accepted.
- The database service, not the app actor, validates principal, grant
  and pending invite, inside a transaction with exactly one business
  winner and no partial records on injected failure.
- A once-authorized different OS worker PID cannot redeem a stolen
  grant, and the same grant cannot target another invitation.
- Fresh two-OS CI at exact final SHA passes all prior regressions and
  source audit. No production DB, G01, migration 0009 or Main drift.
- Engineering acceptance explicitly distinguishes simulated response
  uncertainty from actual transport loss or power-cycle durability.

## D. Separate production GO requirements

The following are still missing: actual production trusted ingress,
worker admission, real schema/migration and constraint certification,
multi-instance concurrency/DB engine validation, true backup/restore
and storage-fault recovery, credential handling/audit, operational
rollback, product policy approval and accountable human release signoff.

**The existing nine authoritative production release gates remain OPEN.**
Do not invent their official names or mark any closed from this
document. Compare against their real source of truth only after
separate production planning authorization.

**Forbidden:** merging test-only PRs into `main`, production
credential injection, data migrations, local G01 or migration
`0009` inspection/execution, disabling original admission default DENY,
or claiming GO from a synthetic CI pass.

**P1C9_PR_MERGE=BLOCKED. P1C9_PRODUCTION_APPROVAL=DENIED.**  
**P1C9_RELEASE_GATES_OPEN=9. P1C9_V1_0=NO-GO.**

[Acceptance](P1C9D_ACCEPTANCE.md) |
[Residual risks](P1C9D_RISK_REGISTER.md).
