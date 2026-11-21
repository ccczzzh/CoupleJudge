# P1C-8D — Residual Risk Register

**Review date:** 2026-11-21 UTC  
**Basis:** isolated P1C-8C commit `85a50f92127b46c3eb3528fe667777fd64e291be`,
[successful dual-OS CI run 44936492312](https://github.com/ccczzzh/CoupleJudge/actions/runs/44936492312),
and the exact code paths in this branch.

**Decision:** all entries remain **OPEN** as release-control matters. This
is a qualitative planning register, **not** an assertion that every scenario
was reproduced or that a quantified probability is known. The nine *existing*
production release gates are all still OPEN; **risk IDs below are not a
renaming or numbered replacement for those nine gates**.

## Prioritized residual risks

| ID | Priority | Observed limit / credible failure mode | Current protection demonstrated | Required closure evidence | Owner |
|---|---|---|---|---|---|
| R-01 | Critical | `auth_digest` is bearer-equivalent. Any permitted app-account process holding a victim's digest could submit their write. No signed, scoped, short-lived, single-use capability or attested request-to-worker binding. | Service rejects arbitrary `user_id` and rechecks its own live auth session. | Design and abuse-test unforgeable, audience/op/digest/actor/worker-generation-bound capability; verify no replay, cross-process theft or use after expiry. | Security lead — **unassigned** |
| R-02 | Critical | Production request/context provenance is absent; `ContextVar` binding exists only in a disposable TestClient ASGI wrapper. The real production admission coordinator still defaults DENY. | Synthetic cross-thread test and OS peer validation; production blocks DB access. | Original Main worker, real admission lease lifecycle, PID/generation and thread-hop provenance audited under supervised staging, with explicit FENCE/Drain negative tests. | Backend/security — **unassigned** |
| R-03 | High | Duplicate denial is not an exactly-once result protocol. After COMMIT but before reply, retry cannot distinguish success from failure or recover authoritative reply. | Synthetic single-winner conditional UPDATE, replay rejection, pre-commit rollback. | Service-owned durable idempotency key+request hash+commit/result record in one transaction, response-loss simulation, restart/replay and deduplication on both OSes. | Backend — **unassigned** |
| R-04 | High | Only one invitation row is updated. `accept` and `create` require multi-table writes, uniqueness checks and concurrency-sensitive claims that are not transported. | Unknown ORM shapes, generic writes, joins and nested tx all DENY. | End-to-end atomic transactions on synthetic relational schema with rollback, lock ordering, concurrent invitations and multi-user flag consistency; maintain strict operation allowlist. | Data/backend — **unassigned** |
| R-05 | High | The synthetic SQLite fixture is not the actual persistent schema or deployed database engine; no migration `0009` review or data compatibility evidence. | No production schema touched; migration gate remains open. | Separate authorized design review of migration and original schema, upgrade/rollback scripts and test data outside this protected workspace. | Data/release — **unassigned** |
| R-06 | High | Durable backup/restore and power-loss correctness are unproven. Crash test checks one synthetic SQLite service restart/LOCKOUT, **not** actual disk power failure or recovery procedure. | Synthetic crash/LOCKOUT retained commit in CI. | Documented, operator-authorized backup/restore rehearsal; checksums, consistency and negative FENCE/ACK/LOCKOUT tests including interrupted restore. | Operations/data — **unassigned** |
| R-07 | High | Native IPC identity verifies OS SID/UID/PID and nonzero generation, but does not authenticate a production registered worker/request lease. Service-account or app-account compromise is not fully modeled. | Real OS peer verification in ephemeral Windows/Ubuntu CI; strict parser rejects SQL and extra fields. | Independently proven worker enrollment, generation validity, revocation, least privilege and service restart; threat assessment for compromised app/service principal. | Security/platform — **unassigned** |
| R-08 | Medium-high | CI exercises one two-request race; no randomized high-contention, multi-process/multi-host races, long-run reconnects, or deadline/timeout fault injection. | CI confirms one successful revoke under one synthetic race and P1C-6 IPC crash regression. | Repeatable concurrency/fault campaign with fail-closed invariants and no leaked connections/claims over a defined workload; publish workload and results. | QA/backend — **unassigned** |
| R-09 | High | Logging, session digest confidentiality, key/credential rotation, session revocation latency, and operator audit trail are not production-defined. Digest exposure would be credential exposure. | Test logs generally record event codes rather than bearer values; no client-supplied SQL allowed. | Redacted audit events, sensitive-value retention controls, credential rotation and revocation tests, incident containment protocol, and verification that no bearer-equivalent hashes enter logs. | Security/operations — **unassigned** |
| R-10 | High | Unchanged Main is not migrated to production IPC service, and no release, health checks, rollout, throttling, or on-call playbook has been validated. | Main default DENY, isolated PR unmerged. | Explicit release owner approval **after** all required gates, staged deployment proof, drain/rollback drills and documented operational response. | Release owner — **unassigned** |
| R-11 | Medium-high | Windows named pipe response flush was corrected after observed intermittent failures; full transport starvation/slow peer/backpressure behavior is still not characterized. | Final Windows P1C-6 41/41 and P1C-8C 22/22 + 23/23 PASS. | Bounded timeout/backpressure tests, cancellation handling, stalled-reader attack and resource-budget assertions on both platforms. | Platform — **unassigned** |

Priority is an initial engineering judgement, not an externally
validated probability or severity score.

## Risk ownership and treatment

- **No owner was appointed by this experiment.** Roles above are suggestions;
  actual accountable names, target dates and acceptance authorities require
  explicit project authorization before promotion.
- For every proposed closure, retain a test command, exact commit and CI run,
  an adverse-case result, a code review decision and a remediation note.
- Passing a single synthetic test closes **only that tested condition**,
  not all risk under an ID.
- If service-side authorization fails open or a bypass is discovered, stop
  promotion, preserve default DENY, and require a separate security review.
- Do not classify the current request digest as a secure worker grant merely
  because it is a SHA-256 digest. It is usable as a reusable credential in
  this fixture when the underlying session remains valid.

## Evidence references

- [P1C-8D acceptance](P1C8D_ACCEPTANCE.md)
- [P1C-8D entry gates](P1C8D_NEXT_STAGE_GATES.md)
- [CI run 44936492312](https://github.com/ccczzzh/CoupleJudge/actions/runs/44936492312)
- [Draft PR #8](https://github.com/ccczzzh/CoupleJudge/pull/8)

**Residual risk disposition: NOT ACCEPTED for production.**  
**P1C8_V1_0=NO-GO; P1C8_RELEASE_GATES_OPEN=9.**
