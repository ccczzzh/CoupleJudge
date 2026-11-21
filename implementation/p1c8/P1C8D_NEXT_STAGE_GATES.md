# P1C-8D — Next-Stage Entry & Release Gate Contract

**Date:** 2026-11-21 UTC  
**Purpose:** define a *proposal* for the next isolated research milestone,
not authorize implementation of production capabilities.  
**Authoritative stage decision:** [P1C8D_ACCEPTANCE.md](P1C8D_ACCEPTANCE.md)  
**Open risk register:** [P1C8D_RISK_REGISTER.md](P1C8D_RISK_REGISTER.md)

## A. What P1C-8D permits

P1C-8D **closes documentation and isolated technical acceptance only**.
It permits a successor project to be scoped and implemented **on a new
feature branch descended from an explicitly pinned verified P1C-8 commit**,
provided these constraints remain true:

1. No write to `main`, no merge of Draft PR #8, and no production release.
2. No inspection or use of the local uncommitted G01 workspace or migration
   `0009` without a separate explicit authorization and independent review.
3. No customer or production credentials, production database connections,
   migration or backup jobs; only fresh synthetic data in ephemeral CI roots.
4. No weakening or replacing real Main default DENY or its existing
   maintenance/admission interlocks.
5. All native IPC operations continue to verify actual OS peer identities,
   use an exact typed allowlist, and reject SQL, unregistered methods and
   cross-role maintenance commands.
6. Every newly claimed capability needs a Windows **and** Ubuntu recorded
   passing run, including P1C-8C/P1C-7/P1C-6 and original default-DENY
   regression suites. A run for an earlier commit does not validate a later
   commit.

**P1C-8D documentation can be accepted with 9 production gates still OPEN.**
This is explicitly separate from any production go-live approval.

## B. Recommended successor workstreams — not a mandated P1C-9 definition

The repository sources do not establish an authorized P1C-9 specification.
The following order is a **proposed engineering plan** to review before any
P1C-9 scope is accepted.

| Proposed order | Workstream | Minimal acceptance evidence |
|---|---|---|
| 1 | Request/worker provenance | Service verifies an audience-, operation-, invite-, actor-, PID/generation- and expiry-bound unforgeable grant issued by a trusted separate authority; reject a valid grant replayed by another worker or after revocation. |
| 2 | Unambiguous single-write outcomes | Store a durable idempotency record and operation result in the same database commit; simulate dropped reply, retry, crash after COMMIT and replay; prove exactly one committed mutation with stable response. |
| 3 | Multi-row business transaction adaptation | Choose one original business operation requiring multiple writes (e.g., invite acceptance); implement fixed typed service operation with atomic claims and referential consistency. No general ORM tunneling. |
| 4 | Stress and resource safety | Two-OS multi-process contention, slow/stalled IPC peers, deadline/cancellation, FENCE during active work, process crash and restart; no stale authority, leaked DB handles or duplicate commits. |
| 5 | Actual schema/recovery review | Separate, explicit review of migration, data models, grants, backups and restore; no promotion from a synthetic fixture directly to a real DB. |

## C. Mandatory preconditions for the *next isolated implementation*

A successor may start isolated development **only after** documenting:
- Approved goal, narrowed route(s), exact typed operations and non-goals.
- Fresh fork point: commit SHA of an audited P1C-8D artifact revision,
  with `main` pinned and unrelated local files untouched.
- Trust boundary and threat model: stolen digest, compromised app process,
  service process, request-to-worker handoff, supervisor impersonation,
  concurrent calls and reply loss.
- Clear proof that write principal is derived from a separately verified
  session **and** that a write grant is bound to the initiating trusted request
  and authorized worker, not merely to a bearer-equivalent hash.
- No network or secret injection into ephemeral CI that could reach
  production. A passing synthetic CI cannot authorize real credentials.
- Review/approval of new test-only file allowlist and native transport
  changes before modifying them.

Missing a precondition is **BLOCKED for next-stage implementation**, not an
invitation to silently relax it.

## D. Proposed next-stage acceptance cases

Minimum negative scenarios to fail closed:

1. Reuse a valid grant from a different OS PID/UID/SID or worker generation.
2. Change intended operation, invite digest or actor ID after grant issuance.
3. Use expired, revoked, already-used, duplicate or unknown grant.
4. Crash after the DB COMMIT but before IPC response; retry yields the
   original durable result, never a second write.
5. Two different valid requests contend for the same invite/user; both
   cannot succeed if business invariant allows one.
6. Request hits FENCE/Drain while an operation is in flight; persistence
   and grant state follow a documented ordering.
7. Failure after the first update in a multi-table operation rolls back
   *every* participating row.
8. A partial/stale SQLite or future supported DB restart never silently
   reacquires OPEN, backup or migration authority.
9. An unauthorized principal cannot read storage directly or convert an
   app's typed IPC request into raw SQL or a privileged maintenance op.
10. Windows/Ubuntu independent runners demonstrate exact code SHA, signed
    evidence/provenance as applicable, and unchanged prior deny suites.

Claims about these scenarios are **future requirements**. P1C-8D did not
execute or prove them.

## E. Production GO/NO-GO is a separate decision

The existing **nine production release gates remain OPEN**, as they did
through P1C-7/8B/8C. This document **does not invent their official names,
change their criteria, or deem any one closed**. Reconcile each gate against
its current authoritative source-of-truth specification when production
promotion is deliberately considered.

A production GO decision requires all of the following, in addition to
the actual authoritative gate checklist:
- Explicit accountable human release and security approval.
- Real Main worker/auth admission implementation verified in a supervised
  non-production staging system, not temporary monkeypatching.
- Strict least-privilege DB topology, audited migration and restore path.
- Recovery, durable operation audit and incident / rollback playbook.
- Evidence of load, failover, adversarial and lifecycle coverage across
  supported operating systems and database backends.
- A new production-specific CI/staging run against the exact proposed
  release commit, with no unreviewed source or external data drift.

**Until every applicable gate is independently closed and approved:**
`P1C8_PR8_MERGE=BLOCKED`; `P1C8_PRODUCTION_APPROVAL=DENIED`;
`P1C8_RELEASE_GATES_OPEN=9`; `P1C8_V1_0=NO-GO`.

## F. Handoff record

- Baseline evidence: [CI 44936492312](https://github.com/ccczzzh/CoupleJudge/actions/runs/44936492312)
  at `85a50f92127b46c3eb3528fe667777fd64e291be`.
- P1C-8D final documentation commit and its two-OS CI evidence must be
  recorded on [Draft PR #8](https://github.com/ccczzzh/CoupleJudge/pull/8).
- Official P1C-9 scope, owner and release acceptance are **not yet approved**.

**Decision: P1C-8 isolated milestone handoff permitted, production GO denied.**
