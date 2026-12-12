# CoupleJudge — Secure Development & Privacy Engineering Priority Policy

**Document ID:** CJ-SEC-DEV-001  
**Version:** 1.0  
**Date:** 2026-12-04 (Europe/London)  
**Status:** Owner-directed development policy  
**Applies to:** All CoupleJudge / BTWN V1.0 implementation, testing, code review and release preparation  
**Scope:** Software engineering security, application security, data protection and privacy-by-design only. This policy does not cover company formation, commercial operations or business-entity decisions.

## 1. Purpose

This document defines the minimum security and privacy engineering work required by CoupleJudge and establishes the owner's development priority rule:

1. **P0 — implement first.** P0 work has priority over all P1 work and is required for the approved V1.0 security/privacy baseline.
2. **P1 — ask the Owner before implementation.** AI agents and developers may identify, explain and estimate P1 work, but MUST NOT start coding, adding dependencies, building infrastructure or running implementation work until the Owner explicitly approves that specific item.
3. **P2 — do not develop.** Do not implement, scaffold, prototype, add dependencies or spend development/testing effort on P2 items. Reconsideration requires an explicit Owner decision changing the classification.

When all currently approved P0 work is complete, stop normal development and enter final acceptance. Do not automatically move on to P1; any later optional P1 implementation requires separate item-specific Owner approval.

## 2. Relationship to existing project controls

This policy is a security/privacy engineering companion, not a replacement for product scope, TODO status, technical designs or release evidence.

- [AI Development Rules — AGENTS.md](../../AGENTS.md) is the mandatory instruction entry point for all contributors.
- [Documentation Index](../INDEX.md) is the repository navigation entry point.
- [Main TODO](../../TODOLIST.md) remains the single source of truth for P0 implementation status and open tasks. [Deferred Development](../../DEFERRED_DEVELOPMENT.md) maintains non-P0 items; classification and approval rules remain unchanged.
- [V1.0 Release Scope](../product/BTWN_V1_0_RELEASE_SCOPE.md) defines release MUST/SHOULD/OPTIONAL/OUT OF SCOPE gates.
- [Whole-Program Scope Policy](../product/BTWN_PROGRAM_SCOPE_POLICY.md) defines enduring product scope and default exclusions.
- [Step 09 API & Security Status](../technical/STEP09_API_SECURITY.md) records the current API/authentication implementation status.
- [Approved pause/unlink data-access policy](../ss/BTWN_V1_0_Step05D_Data_Access_Policy_2026-11-15.md) defines the approved historical-data access rules; its code status and open gaps must be checked separately.
- [Security & Privacy Engineering Task Breakdown](SECURITY_PRIVACY_TASK_BREAKDOWN.md) — task-level P0/P1/P2 classification and acceptance criteria.
- [BTWN V1.0 Priority Classification Register](BTWN_V1_0_PRIORITY_CLASSIFICATION_REGISTER.md) — consolidated Chinese P0/P1/P2 register derived from the weekly progress review; navigation/classification only, with current status still governed by Main TODO.
- [CJ-STD-001 Development File Storage Standard](../standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) governs development evidence, repository workflow and change controls.
- [Lessons Learned](../LESSONS_LEARNED.md) and the [Baseline Registry](../BASELINE_REGISTRY.json) remain mandatory pre-development references.

If this policy conflicts with an existing approved V1.0 MUST requirement, the MUST requirement remains a P0 and cannot be downgraded by this document. Any proposed scope or priority change requires explicit Owner approval and updates to the relevant canonical documents. The internal sequence labels in the V1.0 Release Scope do not change MUST obligations. This policy and its dated breakdown do not create new authorized P0 tasks or promote old snapshot status; apply only existing approved scope and actual release blockers. Specific approved storage/recovery decisions and more restrictive current operational gates remain in force, including any approved backup encryption exceptions. Do not infer new operational authority.

## 3. Priority definitions and mandatory decision rule

| Priority | Meaning | Required action |
|---|---|---|
| **P0 — Required** | A security, privacy, identity, authorisation, data-integrity or recovery control necessary for the approved product and V1.0 release gate. | Prioritise and implement before P1, within the approved scope and normal repository safety controls. |
| **P1 — Owner approval required** | Valuable hardening or quality improvement that is not currently a release-blocking minimum. | Explain value, risk, effort and dependencies; ask the Owner; do not implement without explicit approval. |
| **P2 — Do not develop** | Disproportionate, speculative, unnecessary or out-of-scope infrastructure/features for the current product. | No implementation, prototype, scaffolding, dependency addition or development work. |

### 3.1 Classification safeguards

- Existing V1.0 Release Scope items marked MUST, or existing security/privacy release blockers, are P0.
- A control explicitly required by an approved security/privacy decision or release gate cannot be moved to P1/P2 by an AI agent or developer.
- If classification is uncertain, do not assume that the item is P0 to bypass approval. Present the risk and ask the Owner.
- A new vulnerability or newly discovered material threat may justify proposing an urgent P0 reclassification; record the evidence and notify the Owner. Do not use this exception to introduce unrelated scope.
- P1 approval is item-specific. Approval of one P1 task does not authorise other P1 tasks.
- P2 remains excluded unless the Owner explicitly changes its classification in the relevant project document.
- Priority controls implementation order; they do not replace mandatory preflight, testing, review, backup/recovery, evidence or release gates.

## 3.2 Task-level breakdown

The implementable subtask classification and acceptance criteria are maintained in the companion [Security & Privacy Engineering Task Breakdown](SECURITY_PRIVACY_TASK_BREAKDOWN.md). Contributors must classify each subtask individually; a parent work package may contain P0, P1 and P2 items. The companion document is subordinate to this policy and the approved [V1.0 Release Scope](../product/BTWN_V1_0_RELEASE_SCOPE.md).

## 4. P0 — minimum security and privacy engineering baseline

All applicable P0 controls below must be implemented and verified for the exact release candidate. A design or document alone is not implementation evidence.

### 4.1 Identity and session security

- Server-side verification of the real supported WeChat login identity; never trust a client-supplied user ID as proof of identity.
- Secure server-issued sessions with appropriate entropy, expiry, validation, logout and revocation.
- Authentication on every protected API request.
- Fail closed when authentication, session state or identity verification is missing, invalid or ambiguous.
- Do not expose session tokens, login codes, secrets or credential material in source code, client responses, logs or test evidence.

### 4.2 Server-side authorisation and relationship boundaries

- Every protected read and write performs server-side object ownership, user membership and relationship-state checks.
- Enforce couple-level separation: one couple must not access another couple's records.
- Enforce field-level privacy for each partner's private proposal, reason, feedback and other private fields.
- Never rely on front-end visibility, hidden buttons, unguessable IDs or client-side checks as authorisation.
- Reject unauthorised requests without unintended database writes or information disclosure.
- Apply the approved [pause/unlink data-access policy](../ss/BTWN_V1_0_Step05D_Data_Access_Policy_2026-11-15.md), including old resource IDs, historical records, re-binding and private feedback boundaries.

### 4.3 Unbinding, stale access and concurrency

- Unbinding and relationship-state changes must immediately affect server-side access decisions.
- Old couple IDs, case IDs and previously valid sessions must not restore access that has been revoked.
- Rebinding to a new partner must not grant access to the former partner's private or shared resources.
- Check authorisation against current state at the point where protected data is read or returned; avoid stale permission decisions.
- Protect concurrent requests and ASGI response lifecycles so that permission revocation cannot be bypassed by timing, shared mutable request state or late response generation.
- Test duplicate requests, retries, concurrent writes and unbind/read races for consistent outcomes.

### 4.4 Input, API and infrastructure security

- Validate type, length, format, range and allowed state transitions on all untrusted inputs.
- Use parameterised database access/ORM patterns; prevent SQL injection and unsafe dynamic query construction.
- Apply targeted rate limits and abuse controls to authentication, invitation and other sensitive/high-impact endpoints.
- Return safe errors; do not expose stack traces, SQL, internal paths, secrets or unnecessary record-existence information.
- Use HTTPS for production traffic and restrict database access to authorised application/administrative paths; do not expose the production database publicly.
- Keep secrets in protected runtime configuration/secret storage, outside source control and client bundles; use least privilege.
- Use supported dependencies and runtime versions; do not silently bypass dependency or security failures.

### 4.5 Privacy by design and data lifecycle

- Collect only data necessary for the approved V1.0 user journey; do not add unnecessary analytics, profiling or unrelated identifiers.
- User-facing privacy information must accurately describe actual collection, use, sharing, storage and retention.
- Keep each partner's private content private; consent by one partner does not authorise access to the other's private content.
- Implement the approved user-data access/export, account closure/deletion, retention and unbinding behaviour applicable to V1.0.
- Distinguish logout, relationship unbinding, access revocation, account deletion, anonymisation and backup expiry; do not treat them as interchangeable.
- Do not send private proposals or feedback to third-party AI, analytics or diagnostic services unless a separate Owner-approved product/privacy decision explicitly authorises it.
- Do not claim data has been physically erased from backups unless the backup lifecycle and evidence support that claim.

### 4.6 Logs, backups and operational data

- Never log passwords, authentication codes, access tokens, secrets, raw private proposals, private feedback or unnecessary personal data.
- Keep security/operational logs minimal, access-controlled, purpose-limited and subject to a defined retention period.
- Protect backups against unauthorised access and alteration; use appropriate encryption and access restrictions.
- Verify backup restoration and business-data integrity in an independent environment before treating recovery as proven.
- Do not upload raw user data, production database dumps, private logs or secrets to GitHub or AI tools.

### 4.7 P0 verification evidence

P0 is not complete until relevant evidence exists for the exact code/release candidate:

- Positive, negative, boundary and regression tests for authentication and authorisation.
- Cross-user, cross-couple and private-field isolation tests.
- Old-ID, unbind, rebind, expired-session and revoked-session tests.
- Data-lifecycle tests for the applicable access, export, deletion and retention flows.
- Injection/input validation and targeted abuse-control tests.
- Concurrency and ASGI lifecycle tests for identified timing risks.
- Real two-account end-to-end verification where required by the [V1.0 Release Scope](../product/BTWN_V1_0_RELEASE_SCOPE.md).
- Evidence records identifying exact commit/build, test scope, actual result, failures, skipped tests and limitations.
- Independent review of critical security/privacy changes before release acceptance.

A mock identity, unit test, static review or historical PASS does not by itself prove production or real-account acceptance.

## 5. P1 — ask the Owner before implementation

P1 items may be proposed and assessed, but no implementation starts without the Owner's explicit approval of the specific task.

Potential P1 examples, subject to the current threat model and release scope:

- Additional static-analysis or dependency-scanning automation beyond existing mandatory checks.
- Expanded dynamic application security testing or fuzz testing.
- An independent external penetration test beyond the release verification already required.
- More advanced security dashboards, alert routing or centralised log analysis.
- Additional administrative MFA or stronger operator access workflows, if an administrative interface is introduced.
- Additional field-level encryption or key-management enhancements where a documented threat justifies them.
- Broader performance, resilience and stress-testing automation beyond the specific P0 concurrency/reliability tests.

**Important:** These examples are not a blanket declaration that every item is optional. If the current approved V1.0 Release Scope, a confirmed vulnerability or an existing Owner-approved decision already requires an item, it remains P0. The Owner must approve any P1 implementation before work begins.

A P1 proposal should state: user/security problem, threat addressed, affected data/assets, expected risk reduction, implementation effort, operational cost, test/maintenance burden, dependencies and whether it affects V1.0 release.

## 6. P2 — explicitly do not develop

The following are not part of the current CoupleJudge V1.0 security baseline and must not be built by default:

- Microservices, Kubernetes, service mesh or multi-region orchestration without a measured requirement.
- Enterprise SIEM/SOC or 24/7 security operations infrastructure.
- Hardware Security Modules (HSM) or dedicated cryptographic infrastructure without a specific key-management requirement.
- Full end-to-end encryption that prevents the current server-side decision workflow from processing its required data, unless the product architecture is explicitly redesigned and approved.
- Encrypting every database field individually without a documented threat and design need.
- Kafka, Elasticsearch, Redis clusters or a separate data warehouse solely for speculative scale.
- A self-built AI security/privacy analysis platform.
- Full user-facing MFA that duplicates the supported WeChat authentication model without a documented threat or product requirement.
- Behavioural surveillance, clickstream tracking, relationship scoring or analytics unrelated to the approved product purpose.
- Complex enterprise compliance tooling or security ceremony with no identifiable CoupleJudge threat or release requirement.

P2 means **do not implement**. Do not create placeholder modules, add dependencies, build proof-of-concepts or quietly introduce the infrastructure as part of unrelated work.

## 7. Required development workflow

Before each task, all contributors must still follow [AGENTS.md](../../AGENTS.md), [CJ-STD-001](../standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md), the current [Main TODO](../../TODOLIST.md), [Lessons Learned](../LESSONS_LEARNED.md), the [Baseline Registry](../BASELINE_REGISTRY.json) and the latest handover.

For every proposed task:

1. Identify the exact security/privacy requirement and affected code/data boundary.
2. Map it to P0, P1 or P2 and cite the relevant approved scope/policy.
3. Check the current TODO and existing implementation/tests before proposing duplicate work.
4. **P0:** prioritise ahead of all P1 work; make the smallest coherent change within approved scope; add relevant tests and evidence.
5. **P1:** stop before implementation and ask the Owner for explicit item-specific approval.
6. **P2:** do not develop.
7. Review failures and open Lessons Learned records before any retry; preserve original evidence.
8. Obtain independent review for critical security/privacy changes and verify the exact remote result through the normal repository workflow.
9. Update the TODO and relevant evidence records; never infer completion from documentation alone.

### 7.1 Status vocabulary

- **NOT STARTED:** no implementation work has begun.
- **IN PROGRESS:** implementation is underway; not accepted.
- **IMPLEMENTED / NOT VERIFIED:** code exists, required tests/evidence are incomplete.
- **PASS — SCOPED:** only the stated test scope passed; limitations must be recorded.
- **BLOCKED:** a prerequisite or unresolved risk prevents safe progress.
- **OWNER APPROVAL REQUIRED:** P1 proposed but not authorised for implementation.
- **NOT TO BE DEVELOPED:** P2 exclusion.

## 8. Release rule

V1.0 remains NO-GO while any applicable P0 security/privacy requirement or other MUST release gate is unimplemented, unverified or blocked.

P1 work is not automatically a release blocker unless an existing approved release requirement says otherwise. Deferring a SHOULD item must follow the Owner approval and risk-handling rules in the [V1.0 Release Scope](../product/BTWN_V1_0_RELEASE_SCOPE.md).

P2 work must not delay or expand V1.0.

This document establishes a development priority rule; it does not claim that any P0 item is already implemented, tested or accepted. Current status must be taken from the [Main TODO](../../TODOLIST.md) and exact current code/test evidence.

---

**Owner direction:** P0 first; ask before any P1 implementation; do not develop P2.  
**Document change:** This policy does not itself authorise application-code changes, database operations, Docker operations, production deployment or release.
