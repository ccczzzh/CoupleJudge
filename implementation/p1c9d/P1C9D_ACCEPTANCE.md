# P1C-9D — P1C-9A/B/C Isolated Technical Acceptance

**Review date:** 2026-11-21 UTC  
**Project:** CoupleJudge / BTWN  
**Review scope:** isolated native IPC OS-account service and disposable SQLite
workbooks, NOT the deployed product.  
**Decision:** **PASS (synthetic isolated milestone only)** / **NO-GO (production)**.  
**Owner approval:** no accountable release/security owner has been designated
or asked to sign off a production release.

## 1. Reproducible evidence and frozen baseline

| Milestone | Exact tested SHA | Final Windows and Ubuntu CI |
|---|---|---|
| P1C-9A: OS worker-bound one-use grant | `2977e92f7347a1d2db8287fe201e29949f54d520` | [run 44938210040](https://github.com/ccczzzh/CoupleJudge/actions/runs/44938210040) |
| P1C-9B: same-transaction revoke and durable receipt | `6f2c2cdfc8a4b32e3c53befadcabb91ac410fdfc` | [run 44938935223](https://github.com/ccczzzh/CoupleJudge/actions/runs/44938935223) |
| P1C-9C: four-table invite acceptance | `2f65cf57739b165a6b6d4931c97b59ced8e64f2e` | [run 44941444325](https://github.com/ccczzzh/CoupleJudge/actions/runs/44941444325) |

All three runs have actual Windows and Ubuntu `completed/success`
records. P1C-9C Ubuntu job `136959314391`; Windows job `136959314655`.
P1C-9D is a documentation-only successor branch from the tested P1C-9C
commit. Its *own* workflow must pass before archive completion is claimed.

Protected repository `main` reference, verified on 2026-11-21:
`527eb915b20258047a8a9d4bfec2f2ef3599db8d`. The P1C-9D draft
PR must target only the separate accepted P1C-9C branch, **not main**.
No existing parent source, original Main FastAPI app, local G01, migration
`0009`, real credentials, production DB or deployment has been used
or modified.

## 2. Exact P1C-9C final CI matrix

| Evidence | Ubuntu | Windows |
|---|---:|---:|
| Direct service business/atomicity/abuse unit suite | 30/30 PASS | 30/30 PASS |
| Native separate-account acceptance + FENCE integration | 35 checks PASS | 35 checks PASS |
| Native actual OS service crash / LOCKOUT + receipt restore | 38 checks PASS | 37 checks PASS |
| P1C-9B native revoke+receipt FENCE | 33 PASS | 33 PASS |
| P1C-9B native crash recovery | 39 PASS | 38 PASS |
| P1C-9A worker-grant FENCE | 26 PASS | 26 PASS |
| P1C-9A crash worker grant | 30 PASS | 29 PASS |
| P1C-8C original Main revoke FENCE / crash | 22 / 23 PASS | 22 / 23 PASS |
| P1C-7 original Main read-only auth/API | 19/19 PASS | 19/19 PASS |
| P1C-6 original OS IPC/ACL/crash | 41/41 PASS | 41/41 PASS |
| Original P1C-1/P1B default-DENY regressions | PASS | PASS |
| Strict exact eight-file delta, original source audit, no escaped DB | PASS | PASS |

Counts reflect **different** unit and integration checks with overlapping
coverage. Do not combine them into a total number of unique requirements.

### Tests supporting the acceptance claim

- OS-kernel-verified app/supervisor/service identity; PID/generation-bound
  256-bit one-time opaque grants; app cannot self-approve or read service
  vault/receipt and a same-account different-PID attacker cannot redeem.
- Original-business-*aligned* `accept_couple_invite` rules: invitation
  pending/unexpired; non-self acceptance; both users unlinked and not
  already in an active couple; male/female role ordering and fallback.
- One fixed `BEGIN IMMEDIATE` contains **invitation status/used-by,
  both user link flags, one active couple row and a durable receipt**.
  Failures deliberately injected after invitation claim, after first
  user update and after couple insertion roll back all four tables.
- Two competing valid invitations for the same acceptor produce exactly
  one winner under the single serialized service and leave no losing
  receipt or partial couple.
- Successful same-worker replay returns the original couple ID; a real
  service process crash/restart retains committed state and returns to
  LOCKOUT. Trusted supervisor can inspect immutable receipt read-only.
  App write authority remains denied after FENCE, crash and LOCKOUT.
- P1C-9B's earlier **client-discarded reply** / **post-commit synthetic
  uncertainty** scenarios remain green. These are simulated ambiguity,
  not an actual transport packet-drop or power-loss test.

### Limit of the claim

The P1C-9C code directly implements the necessary business invariants in
a **new fixed typed service operation**, using the unchanged Main source
as the semantic reference. It **does not execute the original FastAPI
`POST /couples/invites/accept` endpoint or invoke the original SQLAlchemy
`accept_couple_invite()` through a remote production adapter**.
The original Main revoke API is covered separately by P1C-8C regression.

The new `accepted` invitation columns and receipt table exist solely
in the freshly initialized disposable SQLite fixture. They do not
represent a reviewed upgrade of the actual production relational schema.
One OS service's SQLite serialization is not evidence of multi-host or
external PostgreSQL/MySQL linearizability.

P1C-9D therefore accepts **isolated technical evidence and handoff**,
not deployment, promotion, product readiness or official release gates.

## 3. Defects found in P1C-9C and disposition

| Finding | Restricted correction | Final verification |
|---|---|---|
| P1C-9B's narrow unit fixture lacked P1C-7's `couples` table | Add only P1C-7-shaped baseline table inside new P1C-9C unit fixture | 30/30 two-platform unit tests |
| Git source-audit test looked for a path rather than the actual unittest `-p` pattern | Match exact CI discovery command | Final two-platform audit PASS |
| Two simultaneous Windows clients contend for one native named pipe and one may fail **before connection** | Bounded retry *only* for `WINDOWS_PIPE_UNAVAILABLE` in the test actor; never retry an ambiguous committed write | Final Windows native integration 35 + 37 PASS |

These modifications touch no parent, Main auth route or production service.
The bounded retry does not establish a production deadline/retry policy.

## 4. Formal stage disposition

- `P1C9A_ISOLATED_ACCEPTANCE=PASS`
- `P1C9B_ISOLATED_ACCEPTANCE=PASS`
- `P1C9C_ISOLATED_ACCEPTANCE=PASS`
- `P1C9D_ARCHIVE=REQUIRES_FRESH_CI_ON_DOCUMENT_SHA` (until verified)
- `P1C9_PRODUCTION_APPROVAL=DENIED`
- `P1C9_PR_MERGE=BLOCKED`
- `P1C9_RELEASE_GATES_OPEN=9`
- `P1C9_V1_0=NO-GO`

All **9 pre-existing production release gates remain OPEN**. The
provisional risk entries in
[P1C9D_RISK_REGISTER.md](P1C9D_RISK_REGISTER.md) are **not** names or
substitutes for those nine authoritative release gates.

Next-stage entry conditions are recorded in
[P1C9D_NEXT_STAGE_GATES.md](P1C9D_NEXT_STAGE_GATES.md).
No P1C-10 implementation scope or release approval is authorized here.
