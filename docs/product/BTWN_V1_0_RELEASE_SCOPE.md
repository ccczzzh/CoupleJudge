# BTWN V1.0 Release Scope and Go / No-Go Checklist

**Document ID:** BTWN-REL-001  
**Version:** 1.0  
**Date:** 2026-12-01 (Europe/London)  
**Status:** Release scope baseline — V1.0 currently NO-GO  
**Applies to:** First public release of 之间 · BTWN

---

## 1. Release objective

V1.0 is a small, dependable product that allows two real users in a couple relationship to complete and revisit a low-risk shared decision.

V1.0 is not intended to be a complete couples social platform. Its success criterion is a secure and understandable end-to-end decision workflow, not the number of features.

**Release rule:** a feature marked essential must be implemented and supported by appropriate evidence before release. A document, design, candidate branch, mock test, or historical test result is not proof that the current production release passes.

**Security/privacy implementation priority:** follow the [Secure Development & Privacy Engineering Priority Policy](../security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md). All existing MUST requirements remain mandatory P0 work for governance; the internal P0/P1/P2 and PP0/PP1/PP2 sequence labels below do not downgrade, defer or remove any MUST. Optional P1 implementation requires item-specific Owner approval; optional P2 is excluded.

## 2. Scope classifications

- **MUST — Release blocker:** required for V1.0. If not implemented or not adequately verified, release remains NO-GO.
- **SHOULD — Release quality:** strongly recommended; may only be deferred with a documented risk assessment and explicit owner approval. It must not conceal a security, privacy, data-loss, or platform blocker.
- **OPTIONAL — Post-launch:** can be deferred to V1.1 or later.
- **OUT OF SCOPE — Do not build for V1.0:** explicitly excluded unless the product owner approves a scope change.


### 2.1 Internal priority tiers for MUST items

The original MUST classification remains unchanged: every item in Sections 3–6 remains within the V1.0 release scope. The following P0/P1/P2 labels are a second-level execution and verification priority; they do **not** silently remove an item from scope or convert it into OPTIONAL.

- **P0 — Critical release gate:** core identity/relationship correctness, private-data isolation, core decision lifecycle, persistent business data, migration/recovery, and the minimum real-account evidence. Any P0 item not implemented and evidenced means **NO-GO**.
- **P1 — High-priority release readiness:** important supporting behaviour, operational controls, failure handling, platform configuration, and broader regression evidence. Complete before release unless the release owner records a specific, justified exception and residual-risk acceptance. A P1 label is not an automatic waiver.
- **P2 — Lower-sequence MUST:** necessary completeness, maintainability, support, or release-administration work that can follow P0/P1 in the implementation sequence. It remains a V1.0 MUST and must be completed before GO unless the release owner formally changes the scope baseline.

Priority is not implementation status. Track status separately as **IMPLEMENTED / PARTIAL / NOT IMPLEMENTED / NOT VERIFIED**, with evidence and acceptance criteria. Do not infer completion from a priority label.


### 2.2 Internal priority tiers for P0 items

All 41 items labelled **P0** retain their original critical release-blocker status. The PP0/PP1/PP2 labels only sequence work within that P0 set; none of these items may be deferred beyond V1.0 or treated as a waiver.

- **PP0 — Foundational trust and access gates:** authentication/session integrity, current relationship ownership, server-side authorisation, private proposal isolation, and safe unbinding/rebinding. Complete and independently verify these first.
- **PP1 — Core workflow and data-reliability gates:** invitation and decision lifecycle, outcome/reconfirmation, Love Bank correctness, persistent database, migrations, backup/restore, rollback, idempotency, and concurrency. Complete after PP0 and before release.
- **PP2 — P0 verification and failure-path evidence:** end-to-end, negative-access, weak-network, retry, and production-equivalent test evidence for the above requirements. These remain mandatory release gates; PP2 means later execution sequence, not optional scope.

Track implementation status separately from PP priority. A PP label is not evidence of implementation or test completion. Every item needs an acceptance result and evidence tied to the release candidate.

## 3. MUST: core user journey

### 3.1 Account and relationship

- [ ] **[PP0]** A user can authenticate using the supported WeChat login flow.
- [ ] **[PP0]** Session creation, restoration, expiry, logout, and revocation behave correctly.
- [ ] **[PP1]** A user can create and share a couple invitation.
- [ ] **[PP1]** The invited partner can accept or reject it; pending and terminal states are clear.
- [ ] **[PP0]** The application represents the current couple membership accurately.
- [ ] **[PP0]** Unbinding is controlled, authenticated, and has clearly defined effects on old shared data.
- [ ] **[PP0]** A user cannot bind into an invalid or conflicting relationship state.

### 3.2 Decision workflow

- [ ] **[PP1]** Either partner can create a decision case.
- [ ] **[PP1]** Both partners can submit their own proposal, reasons, preferences, and constraints.
- [ ] **[PP0]** One partner cannot read the other's private proposal before the workflow makes it available.
- [ ] **[PP1]** The recommendation is explainable and generated/persisted consistently for the decision cycle.
- [ ] **[PP1]** A user can submit an outcome.
- [ ] **[PP1]** Each partner can independently confirm or raise an objection.
- [ ] **[PP1]** The system distinguishes an outcome being submitted from a mutually confirmed decision.
- [ ] **[PP1]** A revision creates a controlled new decision state and requires the appropriate reconfirmation.
- [ ] **[P2]** Users can view permitted decision history and details.
- [ ] **[P2]** Core actions provide clear success, pending, and failure feedback.

### 3.3 Existing supporting capabilities

- [ ] **[PP1]** Basic Love Bank totals are correct and do not double-count a decision.
- [ ] **[P2]** Private feedback, if retained in the frozen V1.0 product scope, is visible only to its author and is excluded from recommendation weighting unless an explicitly approved design says otherwise.
- [ ] **[P2]** Safety-support routing is limited to the product's stated low-risk boundary. It must not claim to diagnose danger or replace emergency/professional support.

The authoritative functional baseline remains the approved V1.0 scope freeze and the current main TODO. This document does not silently add new functionality to that frozen baseline.

## 4. MUST: security, privacy, and data integrity

### 4.1 Authentication and authorisation

- [ ] **[PP0]** The backend validates the real authenticated identity on every protected request.
- [ ] **[PP0]** Client-supplied user IDs are never accepted as proof of identity.
- [ ] **[PP0]** Every protected read and write performs server-side ownership and relationship checks.
- [ ] **[PP0]** Cross-couple access is denied for cases, proposals, outcomes, feedback, Love Bank data, and relationship information.
- [ ] **[P1]** Session expiry, logout, revocation, unbinding, rebinding, and concurrent requests do not leave stale private access.
- [ ] **[P1]** Private responses are not sent after access has been invalidated, within the supported request/response lifecycle.
- [ ] **[P1]** Negative tests prove that unauthorised and wrong-couple access is rejected.

### 4.2 Data lifecycle

- [ ] **[PP0]** Unbinding rules define access to historical shared records and are enforced by the backend.
- [ ] **[P2]** Account closure/deletion has a user-accessible and operationally executable process.
- [ ] **[P2]** Data access/export and deletion requests are handled where applicable under the law and platform requirements.
- [ ] **[P2]** Retention, anonymisation/deletion, and backup expiry rules are documented.
- [ ] **[P2]** Privacy notice and user-facing disclosures match actual application behaviour.
- [ ] **[P2]** The product collects no behavioural analytics by default.
- [ ] **[P2]** Logs do not contain passwords, tokens, raw private proposals, private feedback, or unnecessary personal data.

### 4.3 Persistence and recovery

- [ ] **[PP1]** Production uses a persistent, supported database; temporary container storage or ephemeral SQLite is not the production system of record.
- [ ] **[PP1]** Production schema migrations are versioned, reviewed, and tested against the intended database engine/version.
- [ ] **[P2]** Backup jobs and backup destinations are defined and access-controlled.
- [ ] **[PP1]** A backup has been restored into an independent environment and the restored business data has been checked.
- [ ] **[PP1]** Restore and rollback instructions are documented and executable.
- [ ] **[PP1]** Duplicate requests, retries, concurrent writes, and uncertain network outcomes cannot silently create duplicate or inconsistent business records.
- [ ] **[P2]** Critical database and service failures can be detected.

A named database engine is not itself a release requirement. MySQL is the current project direction; a verified persistent production database and tested recovery capability are the requirements.

## 5. MUST: production and platform readiness

- [ ] **[P1]** Production backend and database are deployed in the intended hosting environment.
- [ ] **[P2]** HTTPS is enabled and certificate renewal/expiry is managed.
- [ ] **[P2]** Secrets and production credentials are stored outside source control and protected by least privilege.
- [ ] **[P1]** WeChat mini-program request domains and required platform settings are configured.
- [ ] **[P1]** Required filing, qualification, privacy, security, and platform review obligations for the actual deployment and launch market are checked and completed.
- [ ] **[P2]** The production build is reproducible and its exact commit/build/configuration are recorded.
- [ ] **[P2]** A health check and basic service/error monitoring are operational.
- [ ] **[P2]** A rollback path exists for application and database changes.
- [ ] **[P2]** A support/contact route and basic incident handling process exist.
- [ ] **[P2]** Release notes and version identification are prepared.

Do not infer that a service is production-ready merely because it starts locally or passes a mock test.

## 6. MUST: release verification evidence

The following evidence must be tied to the exact release candidate:

### 6.1 Real two-account end-to-end test

Use two independent, real WeChat accounts and separate devices or independently controlled sessions.

- [ ] **[PP0]** Login and session restoration for both accounts.
- [ ] **[PP2]** Invitation creation and acceptance.
- [ ] **[PP2]** Decision creation.
- [ ] **[PP2]** Independent proposal submission.
- [ ] **[PP2]** Recommendation generation and retrieval.
- [ ] **[PP2]** Outcome submission and two-person confirmation.
- [ ] **[PP2]** Objection and revision/reconfirmation.
- [ ] **[P1]** History and Love Bank consistency.
- [ ] **[P1]** Unbinding and the defined historical-data behaviour.
- [ ] **[P2]** Logout, re-login, and session revocation behaviour.

### 6.2 Security and failure-path tests

- [ ] **[PP0]** Anonymous request rejection.
- [ ] **[PP0]** Wrong-user and wrong-couple access rejection.
- [ ] **[PP0]** Attempts to access old case IDs after unbinding/rebinding.
- [ ] **[P2]** Private feedback isolation.
- [ ] **[PP2]** Duplicate POST and idempotent retry behaviour.
- [ ] **[PP2]** Slow network, timeout, client retry, and lost-response handling.
- [ ] **[PP2]** Concurrent proposal, confirmation, revision, and unbinding interactions.
- [ ] **[PP2]** Database migration on a clean production-equivalent database.
- [ ] **[PP2]** Independent backup restoration and business-data integrity check.

### 6.3 Evidence quality

Every result must be labelled accurately:
- **PASS:** the exact test was executed and passed.
- **PASS WITH LIMITS:** only the stated scope passed; list the limits.
- **USER REPORTED:** user observed the result; do not call it automated test evidence.
- **PREPARED:** ready to run, not executed.
- **BLOCKED:** prerequisite prevents execution.
- **FAIL:** execution failed; preserve the failure and record remediation/retest.
- **NOT TESTED:** no valid evidence.

A passing mock, synthetic identity test, static review, or historical test does not replace real-account, real-database, or production-equivalent verification where those are required.

## 7. SHOULD: release quality improvements

These are desirable, but must be prioritised after all MUST gates:

- [ ] **[P1]** Clear onboarding and concise explanation of how a shared decision works.
- [ ] **[P1]** Accessible typography, colour contrast, and touch targets.
- [ ] **[P1]** Helpful empty states and actionable error messages.
- [ ] **[P1]** Basic performance checks on supported devices.
- [ ] **[P1]** Minimal support diagnostics that do not expose private content.
- [ ] **[P1]** A concise user guide or FAQ.
- [ ] **[P1]** A small controlled beta before broad public promotion.

A SHOULD item may be deferred only if it does not undermine core usability, privacy, security, data integrity, platform compliance, or service recovery.

## 8. OPTIONAL: explicitly deferred after V1.0

Do not make these release blockers:

- Couple space / shared home.
- Anniversaries and milestone calendar.
- Shared goals, daily check-ins, and habit tracking.
- Photo wall and relationship timeline.
- Cat Judge / 猫咪法庭.
- Challenge cards and playful competitions.
- Drawing and advanced interactive animations.
- Advanced Love Bank statistics, levels, rewards, or redemption.
- Double-tap nudges and richer reminder settings.
- Premium themes, avatars, and decorative items.
- AI judge, AI relationship adviser, or AI-generated relationship analysis.
- Plus membership, lifetime purchase, WeChat Pay, and subscription management.
- Public feeds, social discovery, and leaderboards.
- Additional native clients or additional market/language support.

These may be considered for V1.1/V2.0 after the core release has real usage evidence and an explicit product decision.

## 9. OUT OF SCOPE for V1.0

Do not build these for the first release by default:

- Clickstream, page dwell-time, and detailed navigation tracking.
- Couple argument frequency, emotional scoring, relationship health scoring, or behavioural profiling.
- Advertising SDKs, third-party ad targeting, or sale/sharing of intimate user data.
- A behavioural data warehouse or big-data analytics platform.
- Kafka, Elasticsearch, Kubernetes, multi-region orchestration, or microservices without a measured requirement.
- Multiple database engines or Redis solely for speculative scale.
- A standalone AI recommendation infrastructure.
- Complex points economy, virtual goods store, or loyalty marketplace.
- Any feature that presents BTWN as a therapist, emergency service, or authority that decides which partner is right.

## 10. Minimal V1.0 architecture

Preferred default:

**WeChat Mini Program → Modular FastAPI Backend → One Persistent Production Database**

With:
- server-side authentication and authorisation;
- versioned schema migrations;
- HTTPS and managed secrets;
- minimal operational/security logging;
- backup and independently tested restore;
- health checks, error monitoring, and rollback instructions.

Do not add Redis, Kafka, Elasticsearch, microservices, or Kubernetes unless a measured requirement and an approved design justify the extra operational burden.

## 11. Release decision

V1.0 can be marked **GO** only when:

1. All MUST items are implemented and evidenced for the exact release candidate.
2. No unresolved P0 security, privacy, data-loss, migration, restore, or platform blocker remains.
3. The real two-account end-to-end workflow passes.
4. Production backup restoration and rollback are demonstrated.
5. Remaining risks are documented and explicitly accepted by the release owner.
6. The release owner records the exact commit, build, database migration, configuration, test evidence, and approval.

If any MUST gate is unverified, the status remains **NO-GO**. Do not use a percentage-complete estimate as a substitute for release gates.

## 12. Current project status at document creation

At the time this document was created (2026-12-01), the repository's latest main TODO and 2026-11-30 handover recorded:

- V1.0 release status: **NO-GO**.
- G02_S2_P0_OPEN and F5C2_READ_TIMING_RISK_OPEN.
- Recovery and database backup/restore work still had pending or blocked stages.
- E5D.6A was blocked and E5D.6B had not been authorised in the recorded handover.
- The daily closeout was incomplete.

These are dated repository records, not a fresh execution or independent retest performed by this document. Re-read the [main TODO](../../TODOLIST.md) and latest [handover directory](../) before making any release decision.

## 13. Related documents

- [Secure Development & Privacy Engineering Priority Policy](../security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md)
- [Security & Privacy Engineering Task Breakdown](../security-privacy/SECURITY_PRIVACY_TASK_BREAKDOWN.md)
- [Step 09 API & Security Status](../technical/STEP09_API_SECURITY.md)
- [Whole-Program Scope Policy](BTWN_PROGRAM_SCOPE_POLICY.md)
- [Main TODO](../../TODOLIST.md)
- [Repository README](../../README.md)
- [Product Roadmap](BTWN_PRODUCT_ROADMAP%20(1).md)
- [V1.0 Function Scope Freeze](../ss/BTWN_V1_0_Function_Scope_Freeze_2026-11-15.md)

---

**Release principle:** V1.0 should be small in features, but strict in identity security, privacy, data integrity, recoverability, and evidence.

**Task-record routing (2026-12-12):** The scope classifications and release-quality risk approval requirements above remain authoritative. Maintain current non-P0 tasks in [Deferred Development](../../DEFERRED_DEVELOPMENT.md), and P0 execution in [Main TODO](../../TODOLIST.md). This routing does not reclassify MUST items, waive SHOULD risk signoff, or authorize post-launch work.
