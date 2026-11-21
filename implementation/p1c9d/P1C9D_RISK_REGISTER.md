# P1C-9D — Residual Engineering Risks (OPEN)

**Evidence reviewed:** P1C-9A, P1C-9B, P1C-9C green CI records
[44938210040](https://github.com/ccczzzh/CoupleJudge/actions/runs/44938210040),
[44938935223](https://github.com/ccczzzh/CoupleJudge/actions/runs/44938935223),
[44941444325](https://github.com/ccczzzh/CoupleJudge/actions/runs/44941444325).

**Status:** no entry here has passed production closure review. This
is a proposed engineering priority list; no person or deadline is
assigned. It is **not** a restatement or replacement of the nine
authoritative production release gates. All 9 production gates remain OPEN.

| ID | Priority | Unresolved limitation / failure mode | What isolated CI established | Evidence required before responsible closure |
|---|---|---|---|---|
| C9-R01 | Critical | Original Main `POST /couples/invites/accept` is not routed through the new IPC. Original `accept_couple_invite` ORM business method does not run via the remote adapter. | Source-aligned fixed native service operation; original Main unchanged. | End-to-end original FastAPI auth, request-scoped grant, original business service or explicitly reviewed faithful replacement, and single audited write authority in supervised non-production staging |
| C9-R02 | Critical | Synthetic trusted supervisor approves tests, not a production verified HTTP request. Session hash and TEMP grant handoff are not production authority provenance. | OS supervisor-only issuance; app cannot mint; PID/generation, scope and TTL checked. | Independent authenticated issuer bound to verified user request and worker enrollment/lease, with issuance/revocation/compromise negatives |
| C9-R03 | High | One SQLite service serializes writers. A single two-invitation race cannot prove multi-worker, multi-host, database-engine or distributed correctness. | Two different invitions claiming one acceptor show one winner with atomic rollback under the single service. | High-contention multi-worker tests on intended deployment database, uniqueness and lock-order analysis, failures/retry/restart matrix |
| C9-R04 | Critical | Disposable schema adds `accepted`, user flags, couple timestamp and receipt but does not match full production schema. No `0009` or real schema migration review. | Fresh isolated fixture upgraded without touching source parent or real DB. | Approved explicit production migration design and rollback, constraints/indexes/FK checks, upgrade from known valid backups in staging |
| C9-R05 | High | Durable receipt covers a single grant and a single fixed transaction, not all duplicate HTTP requests or lost responses after worker/service restart. | Same-worker bounded replay and read-only supervisor recovery in LOCKOUT. | Stable request ID across trusted admission, durable result reconciliation, expiry/revocation policy, crash-after-commit and lost pipe response injection |
| C9-R06 | High | Test-only service-crash restart is not physical power-loss or storage fault assurance. WAL/journal, backup restore and data consistency remain unreviewed. | Separate OS account service crash, committed-state persistence and LOCKOUT. | Operator-authorized backup/restore rehearsals, power-loss fault campaign, checksums and abort/rollback proof on deployment storage |
| C9-R07 | High | Credential/token lifecycle, rotation, replay-window exhaustion, account compromise and audit confidentiality are not production specified. | 256-bit random service grant, session re-auth, same-account other-PID denial, strict packet fields. | Credential vault/rotation, grant issuance rate limits and encrypted/redacted audit logs; malicious issuer/app/service threat analysis |
| C9-R08 | Medium-high | Windows single-instance named pipe cannot accept simultaneous clients without pre-connection transient failure. Test-only bounded retry does not define safe API behavior. | Concurrent test ultimately confirms one business winner on Windows and Ubuntu. | Bounded production IPC queue/backpressure/cancellation semantics; no blind retry after ambiguous COMMIT; resource exhaustion campaign |
| C9-R09 | High | Original partner-role policy is sex-driven with fallback; the original source states product-owner confirmation is needed before public use. | Isolated male/female, reversed-role and same-sex fallback cases pass. | Explicit product owner and legal/privacy review, inclusive behavior/edge-case specification, localized UX and acceptance criteria |
| C9-R10 | High | P1C-9C has only invited-acceptance semantics in a fixed service; cancellation, creation, conflict with active sessions and general ORM transaction handling are not deployed. | P1C-9B revoke regression passes separately, deny-by-default prevents generic SQL. | Define exactly which original operations and constraints are supported; verify changes to create/revoke/accept do not create inconsistent state |
| C9-R11 | High | No production release configuration, telemetry, incident playbook, rollback or qualified security owner. | Protected Main unchanged, no real DB, default DENY, Draft PRs unmerged. | Human signoff and all nine authoritative release gates, least-privilege deploy plan, staged rollback and monitoring proof |
| C9-R12 | Medium-high | Temporary fixture tests cannot prove large datasets, long-running sessions, time-of-check/use skew, timezone drift or realistic transport latency. | UTC-coded expiry checks, conditional updates, deterministic rollback, short-lived grants. | Date/time and concurrency stress, randomized fault campaign, service-version compatibility and max-load tests on intended platform |

Priorities are engineering judgments rather than known probabilities.
The proposed team roles (security, backend, database, product, QA, release)
are not appointed owners. No tested negative case is generalized to
untested attacker or failure models.

**Risk treatment:** keep test-only implementation isolated. For each risk
closure require exact SHA, independently reviewable code change,
Windows and Ubuntu adverse-case CI, explicit scope, owner approval and
reconciliation against authoritative production release gates.
A passing P1C-9D documentation CI cannot by itself close these risks.

[Formal acceptance](P1C9D_ACCEPTANCE.md) |
[Next-stage gates](P1C9D_NEXT_STAGE_GATES.md) |
[Draft PR #11](https://github.com/ccczzzh/CoupleJudge/pull/11).

**P1C9_PRODUCTION_APPROVAL=DENIED.**  
**P1C9_RELEASE_GATES_OPEN=9. P1C9_V1_0=NO-GO.**
