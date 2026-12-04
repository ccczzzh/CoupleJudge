# CoupleJudge — Security & Privacy Engineering Task Breakdown

**Document ID:** CJ-SEC-DEV-002  
**Version:** 1.0  
**Date:** 2026-12-04  
**Parent policy:** [CJ-SEC-DEV-001 — Secure Development & Privacy Engineering Priority Policy](SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md)  
**Applies to:** CoupleJudge / BTWN V1.0 software implementation, verification and release preparation  
**Scope:** Application security, secure coding, access control, data protection, privacy engineering and release verification. Excludes company formation and commercial operations.

## 1. How to use this breakdown

This document decomposes each security/privacy workstream into implementable tasks. The priority applies to the **individual task**, not automatically to the entire parent workstream.

- **P0 — Required:** implement and verify before V1.0 release when applicable to the frozen V1.0 scope.
- **P1 — Owner approval required:** do not code, prototype, add dependencies or build infrastructure until the Owner explicitly approves that exact item.
- **P2 — Do not develop:** no implementation, scaffolding, prototype, dependency or development effort unless the Owner later changes the classification.

P0 is not a statement that the task is currently complete. Use the [Main TODO](../../TODOLIST.md), exact code, test output and release-candidate evidence for status.

### Classification rule

A task is P0 if it is explicitly a V1.0 MUST, closes an already identified release-blocking security/privacy defect, or is the minimum control necessary to prevent a material unauthorised access, disclosure, identity spoofing, data corruption or unrecoverable data-loss path in an approved V1.0 feature.

A useful improvement is not automatically P0. If the product has no relevant feature, data asset or credible threat, it is not to be added just because it is a recognised enterprise security practice.

## 2. SEC-01 — WeChat identity and session security

| Subtask | Priority | Required scope / acceptance |
|---|---|---|
| SEC-01.1 Server-side WeChat login-code exchange | **P0** | Exchange the real wx.login code on the server with the supported WeChat endpoint; validate success/error responses and bind the verified provider identity to the internal user record. |
| SEC-01.2 Client identity cannot be self-asserted | **P0** | Never accept client-submitted user_id, openid, role, couple membership or ownership as proof of identity. Derive the actor from the verified server-side principal. |
| SEC-01.3 Safe handling of WeChat credentials | **P0** | Keep AppSecret and provider credentials server-side; never expose session_key, AppSecret, login code or provider credential material to the client, logs or repository. |
| SEC-01.4 Secure session issuance | **P0** | Issue an unpredictable server-controlled session credential over HTTPS; bind it to the authenticated internal user; reject malformed, expired, revoked or unknown sessions. Store/handle session material so a database read does not trivially disclose reusable bearer credentials. |
| SEC-01.5 Session lifecycle | **P0** | Implement and test session creation, restoration, expiry, logout and server-side revocation. Revocation must take effect on subsequent protected requests. |
| SEC-01.6 Authentication on every protected API | **P0** | Every protected route must use the verified principal/session dependency; missing or invalid authentication fails closed. Public health endpoints must expose no private data. |
| SEC-01.7 Authentication negative tests | **P0** | Test missing, malformed, expired, revoked and forged credentials; client-supplied identity substitution; invalid/expired/reused login codes where supported. |
| SEC-01.8 Advanced device/session centre | **P1** | Multiple-device inventory, user-visible session management, device naming and remote per-device logout beyond the required logout/revocation flow. Ask the Owner first. |
| SEC-01.9 User-facing MFA independent of WeChat | **P2** | Do not add a second user authentication platform or custom MFA flow to V1.0 without a new threat and product decision. |

**Current known gap:** [Step 09 API & Security Status](../technical/STEP09_API_SECURITY.md) records that real WeChat login verification and secure session issuance are not implemented. Treat SEC-01 as P0 / release-blocking until current evidence proves otherwise.

## 3. SEC-02 — Server-side API authorisation

| Subtask | Priority | Required scope / acceptance |
|---|---|---|
| SEC-02.1 Protected endpoint inventory | **P0** | Enumerate every V1.0 protected read/write endpoint and identify its user, couple, case and field-level access rules. Do not omit supporting endpoints. |
| SEC-02.2 Server-side object ownership | **P0** | On every protected read and write, verify the authenticated user is authorised for the exact requested object. Never rely on an unguessable UUID or client-side route visibility. |
| SEC-02.3 Current relationship-state validation | **P0** | Check the current couple relationship state and membership for every operation that depends on an active or paused relationship. Do not trust stale client state. |
| SEC-02.4 Cross-couple isolation | **P0** | Deny access to another couple's invitations, decisions, proposals, outcomes, feedback, Love Bank and relationship information. |
| SEC-02.5 Field-level authorisation | **P0** | Enforce field-level permissions for partner-private fields; prevent mass assignment and over-posting from changing another user's fields. |
| SEC-02.6 Fail-closed denial behaviour | **P0** | Missing, ambiguous or inconsistent ownership/membership state must deny access without database write side effects or sensitive existence disclosure. Use the approved non-disclosing response behaviour where appropriate. |
| SEC-02.7 IDOR / wrong-user negative tests | **P0** | Test altered user IDs, couple IDs, case IDs, invitation IDs and other resource identifiers across users and couples for GET, POST, PATCH and DELETE operations. |
| SEC-02.8 Formal policy-engine framework | **P1** | A separate general-purpose policy engine or complex ABAC framework is not required if a small, centralised and tested application authorisation service meets the rules. Ask before adding one. |
| SEC-02.9 Enterprise API gateway / service mesh | **P2** | Do not introduce gateway or service-mesh infrastructure solely to duplicate application-level authorisation. |

## 4. SEC-03 — Private proposal and feedback isolation

| Subtask | Priority | Required scope / acceptance |
|---|---|---|
| SEC-03.1 Private-field ownership model | **P0** | Define the author/owner of every private proposal, reason, preference, constraint and private feedback field in the V1.0 schema and service layer. |
| SEC-03.2 Read isolation | **P0** | Partner A cannot read B's private fields and vice versa until the frozen workflow explicitly makes a field available. Apply the same rule to list, detail, export and history endpoints. |
| SEC-03.3 Write isolation | **P0** | A cannot create, overwrite, patch or delete B's private content by changing request IDs, body fields or nested objects. |
| SEC-03.4 Response and serializer filtering | **P0** | Ensure response schemas, nested objects, ORM serialization, recommendation inputs and history responses do not accidentally include another user's private fields. |
| SEC-03.5 No private content in diagnostics | **P0** | Do not put raw proposals, private feedback, reasons or tokens in application logs, exception messages, analytics or test reports. |
| SEC-03.6 Two-account privacy matrix | **P0** | With two independently authenticated accounts, verify allowed owner reads and denied partner reads across every relevant API and workflow state. |
| SEC-03.7 Application-level encryption of selected fields | **P1** | Consider only if a documented threat model shows database/operator access risk not adequately addressed by platform/database encryption and strict access controls. Owner approval required. |
| SEC-03.8 End-to-end encryption redesign | **P2** | Do not introduce E2EE into the current server-mediated decision workflow; it changes the product and server processing model. |

## 5. SEC-04 — Relationship pause, unbinding, rebinding and stale access

The authoritative behaviour is the approved [STEP 05D.2 pause/unlink data-access policy](../ss/BTWN_V1_0_Step05D_Data_Access_Policy_2026-11-15.md). Do not redefine it in implementation.

| Subtask | Priority | Required scope / acceptance |
|---|---|---|
| SEC-04.1 Authenticated unbinding operation (G01) | **P0** | Implement the approved user-triggered unbinding state transition, including authorisation, confirmation, clear outcome and safe handling of repeated requests. Revoking an invitation is not unbinding. |
| SEC-04.2 Immediate shared-resource access revocation | **P0** | Once unbinding is committed, old couple_id and case_id cannot be used by either former partner to directly read or write old shared resources. |
| SEC-04.3 PAUSED behaviour | **P0** | Enforce limited read-only access to permitted shared history for the original members; deny writes; deny access to the other partner's private feedback; suspend Love Bank access as specified by the approved policy. |
| SEC-04.4 UNLINKED behaviour | **P0** | Deny direct access to old shared records, even with a valid historical session or known UUID. Do not expose old shared records through lists or detail endpoints. |
| SEC-04.5 Rebinding isolation | **P0** | A new relationship must not inherit old couple resources. A new partner must not access the previous relationship's data through IDs, history, cache or relationship joins. |
| SEC-04.6 Own-data export path after unlink | **P0** | If a former member is entitled to obtain their own personal data, provide it only through a separately authenticated and field-scoped export process; never reopen shared endpoints to deliver it. |
| SEC-04.7 Unlink is not account deletion | **P0** | Do not automatically delete the user's account or all historical data merely because the relationship is unlinked. Keep access revocation, retention and deletion as distinct operations. |
| SEC-04.8 Unbind/read and unbind/write race tests | **P0** | Test concurrent unbinding against old-resource GET/POST/PATCH, repeated unbind, pause/unlink transitions and rebind. Verify no unauthorised response or write occurs after the defined revocation point. |
| SEC-04.9 User-facing relationship history controls beyond approved scope | **P1** | Additional history filters, archive UI or advanced relationship-history management not required by the approved policy. Ask first. |
| SEC-04.10 Automatic destructive deletion on unlink | **P2** | Do not delete shared records automatically on unbinding; this conflicts with the approved distinction between access revocation and deletion. |

## 6. SEC-05 — ASGI lifecycle, concurrency and consistency

| Subtask | Priority | Required scope / acceptance |
|---|---|---|
| SEC-05.1 Resolve the identified F5C2 read-timing risk | **P0** | Reproduce or otherwise bound the known risk from evidence, inspect the exact affected code path, implement the smallest safe correction and preserve before/after evidence. Do not mark closed from a design note alone. |
| SEC-05.2 Request-scoped state | **P0** | Do not store per-user, per-request identity or authorisation decisions in unsafe global mutable state. Ensure concurrent requests cannot share or overwrite another request's principal/context. |
| SEC-05.3 Authorisation at the data access/response boundary | **P0** | Ensure current permission and relationship state are checked at the defined point where protected data is read and returned. Avoid stale cached permission decisions. |
| SEC-05.4 Transactional relationship/state changes | **P0** | Use database transactions and appropriate constraints/locking where necessary so unbinding, membership changes and protected writes have deterministic outcomes. |
| SEC-05.5 Targeted concurrency tests | **P0** | Test concurrent GET/POST/PATCH, duplicate requests, retries, unbind/read, unbind/write, proposal/confirmation/revision and timeout/lost-response cases required by the frozen workflow. |
| SEC-05.6 Broad load and soak testing | **P1** | Large-scale performance, endurance, multi-hour soak and capacity benchmarking beyond the targeted correctness/concurrency gates. Ask first. |
| SEC-05.7 Distributed locking platform | **P2** | Do not add distributed lock infrastructure unless the architecture has a measured multi-instance coordination requirement that cannot be met with the selected database. |

## 7. SEC-06 — Input validation, API and deployment security

| Subtask | Priority | Required scope / acceptance |
|---|---|---|
| SEC-06.1 Input schema validation | **P0** | Validate type, required/optional fields, length, format, range, enum and legal state transition for every untrusted input. Reject malformed input safely. |
| SEC-06.2 SQL injection prevention | **P0** | Use parameterised queries/ORM safely; prohibit unsafe string-concatenated SQL and unreviewed dynamic query construction. |
| SEC-06.3 Mass-assignment protection | **P0** | Use explicit request/update schemas and allowlists; clients cannot set owner IDs, couple membership, roles, approval state or protected fields. |
| SEC-06.4 Safe error handling | **P0** | Do not return stack traces, SQL, filesystem paths, internal configuration, secrets or unnecessary record-existence information to clients. |
| SEC-06.5 Secret handling | **P0** | Keep production credentials and WeChat secrets outside Git, client bundles and ordinary logs; use least-privilege runtime configuration and rotate exposed credentials. |
| SEC-06.6 HTTPS production transport | **P0** | Require HTTPS for production API traffic and ensure platform request-domain configuration uses the approved secure endpoint. |
| SEC-06.7 Database network/access restriction | **P0** | Do not expose the production database publicly; limit access to required application and explicitly authorised administrative paths. |
| SEC-06.8 Basic abuse controls | **P0** | Apply proportionate rate/attempt limits to login-code exchange and invitation creation/acceptance or other endpoints where automated abuse could compromise accounts or disrupt the core service. Test that controls do not leak secrets. |
| SEC-06.9 Fix known critical/high exploitable dependency vulnerabilities | **P0** | Do not release with a known critical/high exploitable vulnerability affecting the deployed dependency path; record version, exposure analysis and remediation evidence. |
| SEC-06.10 Automated dependency and static-analysis pipeline expansion | **P1** | Add new scanning services, CI dashboards or broad rule packs beyond checks already required by the repository. Ask first. |
| SEC-06.11 Advanced WAF/bot-management subscription | **P1** | Consider only if observed abuse or deployment threat justifies the operational complexity and cost. |
| SEC-06.12 Kubernetes, microservices, service mesh, multi-region infrastructure | **P2** | Do not build for V1.0 without a separately approved, measured architecture requirement. |

## 8. PRI-01 — Data minimisation and privacy transparency

| Subtask | Priority | Required scope / acceptance |
|---|---|---|
| PRI-01.1 V1.0 data inventory | **P0** | Identify each collected/stored data category, purpose, source, access roles, recipients, retention and deletion path. Keep it aligned with the actual schema and API. |
| PRI-01.2 Data minimisation | **P0** | Collect only information necessary for the frozen V1.0 workflow. Do not add unrelated identifiers, location, contacts, behavioural profiles or analytics. |
| PRI-01.3 Accurate privacy notice and in-product disclosure | **P0** | Disclosures must match actual code behaviour: data collected, purposes, visibility between partners, storage/retention, sharing, rights and contact route. |
| PRI-01.4 Separate partner privacy boundaries | **P0** | Each partner's action/consent applies only to that partner and must not authorise access to the other's private content. |
| PRI-01.5 Record legally required consent where consent is the selected legal basis | **P0 — conditional** | Record policy version, user, consent type, timestamp and evidence only where consent is actually required/selected. Do not add a blanket checkbox as a substitute for determining the correct processing basis. |
| PRI-01.6 18+ product gate | **P0 — conditional on frozen scope** | If 18+ is part of the approved V1.0 product scope, enforce the agreed minimal age declaration at the appropriate entry point. Do not collect ID documents or full date of birth merely to prove age unless a separate necessity assessment requires it. |
| PRI-01.7 Behavioural analytics / relationship scoring | **P2** | Do not add behavioural tracking, clickstream profiling or relationship scoring. V1.0 default is no behavioural analytics. |
| PRI-01.8 Privacy dashboard beyond necessary user rights | **P1** | A sophisticated self-service privacy centre is optional if the required access/deletion requests can be handled securely through a simpler process. Ask first. |

## 9. PRI-02 — User rights, account lifecycle, retention and deletion (G02–G05)

| Subtask | Priority | Required scope / acceptance |
|---|---|---|
| PRI-02.1 Account closure/deletion process (G02) | **P0** | Provide a user-accessible and operationally executable account closure/deletion process with identity checks, clear outcomes and audit evidence. |
| PRI-02.2 Distinguish logout, unlink and account deletion | **P0** | Each action has separate semantics and code paths. Logging out does not delete; unbinding does not delete; deleting an account does not silently grant the other partner access. |
| PRI-02.3 Personal data access/export (G03) | **P0** | Implement the applicable user data access/export process with strong identity verification, bounded scope and field-level filtering. Do not disclose another partner's private content or unauthorised shared data. |
| PRI-02.4 Deletion/anonymisation workflow (G04) | **P0** | Define and implement what is deleted, anonymised, retained or restricted; handle relational records, dependent records, caches and derived data consistently. |
| PRI-02.5 Shared-record rights conflict handling | **P0** | Where data concerns both partners, apply the approved access and deletion policy; do not allow one user to erase or expose the other user's private data by manipulating shared-record endpoints. |
| PRI-02.6 Retention schedule (G05) | **P0** | Define retention periods by data category and purpose; ensure application records and logs are not kept indefinitely without a documented reason. |
| PRI-02.7 Backup expiry and deletion lifecycle | **P0** | Define backup retention and expiry; ensure deletion/anonymisation requests are reflected in the documented backup lifecycle. Do not claim immediate physical erasure from immutable backups if only expiry-based removal is implemented. |
| PRI-02.8 Deletion/export audit evidence | **P0** | Record that a request was authenticated, processed, completed/partially completed or refused, without logging the private content itself. |
| PRI-02.9 Advanced self-service export formats and scheduled exports | **P1** | Additional formats, scheduled recurring exports or bulk migration tooling beyond the necessary user-rights flow. Ask first. |
| PRI-02.10 Crypto-shredding of per-record encryption keys | **P1** | Consider only if a documented threat/retention design requires it; not a default prerequisite. |

**Dependency:** G02–G05 are release-blocking requirements in the approved project history. Their precise implementation must follow the approved data-access policy and current TODO; this table does not authorise destructive database or backup operations.

## 10. PRI-03 — Logging, backup and recovery protection

| Subtask | Priority | Required scope / acceptance |
|---|---|---|
| PRI-03.1 Sensitive-log exclusion | **P0** | Logs must not contain passwords, login codes, tokens, secrets, raw proposals, private feedback or unnecessary personal data. |
| PRI-03.2 Minimal security event logs | **P0** | Record only necessary security events (e.g. authentication failures, access denials, unbinding and account lifecycle outcomes) with time, outcome and safe correlation identifiers. |
| PRI-03.3 Log access and retention controls | **P0** | Restrict who can read logs; define purpose and retention; protect against unauthorised alteration and accidental public exposure. |
| PRI-03.4 Backup access protection | **P0** | Restrict backup access and protect backup confidentiality/integrity with appropriate encryption and permissions. |
| PRI-03.5 Independent restore verification | **P0** | Restore a backup into an independent environment and verify schema, record integrity and essential business relationships. A backup job success message alone is insufficient. |
| PRI-03.6 Restore and rollback procedure | **P0** | Document and verify executable restore/rollback steps for application and database changes. |
| PRI-03.7 Production failure detection and basic monitoring | **P0** | Detect critical service/database failures and provide basic operational health/error monitoring without exposing private content. |
| PRI-03.8 Centralised SIEM/SOC and 24/7 monitoring | **P2** | Do not build enterprise monitoring operations for V1.0. |
| PRI-03.9 Advanced security dashboard and alert correlation | **P1** | Ask the Owner before adding dashboards, alerting platforms or centralised log analytics beyond the minimum operational controls. |

## 11. QA-01 to QA-03 — Verification, independent review and release evidence

| Subtask | Priority | Required scope / acceptance |
|---|---|---|
| QA-01.1 Authentication/authorisation negative tests | **P0** | Test anonymous, wrong-user, wrong-couple, forged ID, expired/revoked session and object-ID manipulation cases. |
| QA-01.2 Private-field isolation tests | **P0** | Test both partners independently across create, read, update, list, history, export and response serialization. |
| QA-01.3 Pause/unlink/rebind regression tests | **P0** | Test ACTIVE, PAUSED and UNLINKED policy states, old IDs, new relationship, private feedback and no-write-on-denial. |
| QA-01.4 Concurrency and idempotency tests | **P0** | Test the approved core workflow's duplicate requests, retries, concurrent changes, unbind races and lost-response behaviour. |
| QA-01.5 Data lifecycle tests | **P0** | Test account closure, export, deletion/anonymisation, retention and backup-expiry rules within the approved scope. |
| QA-01.6 Production-equivalent database migration | **P0** | Run and verify versioned migrations on a clean database matching the intended production engine/version. |
| QA-01.7 Real two-WeChat-account end-to-end verification | **P0** | Use two independent real WeChat accounts/sessions for the release-critical login, invitation, decision, private proposal, outcome, unbinding and session lifecycle flows. |
| QA-01.8 Independent backup restore and integrity check | **P0** | Independently verify a restore and key business-data relationships. |
| QA-02.1 Exact release-candidate evidence | **P0** | Record exact commit/build/config, test scope, actual result, failures, skipped tests, environment and limitations. No status promotion from mock or historical tests. |
| QA-02.2 Independent review of critical security/privacy changes | **P0** | A reviewer other than the implementing agent checks the exact diff, relevant tests and residual risks before release acceptance. |
| QA-02.3 Fix and retest confirmed release-blocking vulnerabilities | **P0** | Preserve failure evidence, correct root cause and rerun the relevant regression suite on the exact candidate. |
| QA-02.4 Broad fuzzing, DAST and external penetration test | **P1** | Valuable hardening beyond the minimum scoped release tests; ask the Owner before arranging or implementing. If a concrete vulnerability is found, its remediation becomes P0. |
| QA-02.5 Broad performance, soak and scale certification | **P1** | Ask before investing in large-scale test infrastructure beyond targeted P0 concurrency and correctness tests. |
| QA-02.6 Formal certification programme | **P2** | Do not pursue enterprise certification or build compliance tooling without a concrete requirement. |

## 12. Production safety requirements that are P0

The approved V1.0 Release Scope also makes the following software/release controls P0, even though they are not all part of the original 12 security work packages:

- Persistent supported production database; no ephemeral container storage as the system of record.
- Versioned and reviewed production schema migrations.
- Protected production secrets and least-privilege access.
- HTTPS and valid production request-domain configuration.
- Basic health/error monitoring and critical failure detection.
- Reproducible production build with exact commit/build/config recorded.
- Application/database rollback path.
- Basic incident handling and a support/contact route.
- Duplicate requests, retries and uncertain network outcomes cannot silently create duplicate/inconsistent records.

The selected database vendor, additional observability platform or orchestration product is not prescribed by this document.

## 13. Consolidated P1 list — Owner approval required

The following are P1 only when not already required by an approved V1.0 MUST or needed to remediate a confirmed vulnerability:

1. Advanced device/session management centre.
2. New general-purpose policy-engine framework.
3. Application-level field encryption beyond baseline platform/database/backup protection.
4. Additional privacy dashboard and enhanced export UX beyond required rights handling.
5. Additional export formats and scheduled exports.
6. Crypto-shredding architecture.
7. Expanded static-analysis/dependency scanning pipeline.
8. DAST, fuzzing and an external penetration test beyond the mandatory scoped review.
9. Advanced WAF/bot-management subscription.
10. Broad load, stress, soak and scale testing.
11. Centralised security dashboards, alert correlation and advanced log analytics.
12. Advanced security features for an administrative interface, if one is later introduced.

**Approval rule:** each item requires a separate explicit Owner approval before implementation. Approval must identify the exact item and scope. No blanket P1 approval is implied.

## 14. Consolidated P2 list — do not develop for V1.0

- Microservices, Kubernetes, service mesh and multi-region orchestration without a measured requirement.
- Enterprise SIEM/SOC or 24/7 security operations.
- HSM or dedicated cryptographic appliances without a specific key-management requirement.
- Full E2EE redesign of the current server-mediated decision workflow.
- Encrypting every database field individually without a threat-based requirement.
- Kafka, Elasticsearch, Redis clusters or a separate data warehouse for speculative scale.
- Self-built AI security/privacy analysis platform.
- Custom user-facing MFA that duplicates the current WeChat identity model without a documented need.
- Behavioural tracking, clickstream profiling, relationship scoring or unnecessary analytics.
- Automatic deletion of all shared records upon unbinding.
- Enterprise certification and compliance tooling without a concrete requirement.

P2 exclusions do not remove baseline controls such as HTTPS, secure sessions, database access restrictions, encrypted backups, safe logging or user data rights.

## 15. Recommended implementation sequence

1. **SEC-01:** real WeChat identity and secure session lifecycle.
2. **SEC-02 + SEC-03:** server-side authorisation and private-field isolation.
3. **SEC-04:** approved pause/unlink/rebind semantics and immediate access revocation.
4. **SEC-05:** close the identified ASGI/F5C2 timing and concurrency risk.
5. **SEC-06:** input/API/secret/transport/database protections.
6. **PRI-01:** data inventory, minimisation and accurate privacy disclosures.
7. **PRI-02:** G02–G05 account lifecycle, access/export, deletion/anonymisation and retention.
8. **PRI-03:** safe logs, protected backups, independent restore and rollback.
9. **QA-01 to QA-03:** regression, real two-account, production-equivalent database, independent review and release evidence.

Dependencies may require limited parallel work, but no P1 task may jump ahead of P0 without explicit Owner approval. If a P0 task is blocked, report the blocker and continue only with independent P0 tasks; do not fill the gap with P1/P2 scope.

## 16. Related canonical documents

- [Parent Secure Development & Privacy Engineering Priority Policy](SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md)
- [Main TODO — implementation status and open blockers](../../TODOLIST.md)
- [V1.0 Release Scope and Go/No-Go Checklist](../product/BTWN_V1_0_RELEASE_SCOPE.md)
- [Step 09 API & Security Status](../technical/STEP09_API_SECURITY.md)
- [Approved pause/unlink data-access policy](../ss/BTWN_V1_0_Step05D_Data_Access_Policy_2026-11-15.md)
- [AI Development Rules](../../AGENTS.md)
- [Documentation Index](../INDEX.md)

---

**Owner priority rule:** P0 first. Ask the Owner before each P1. Do not develop P2.  
**Status disclaimer:** This is a task classification and acceptance plan, not evidence that any task is implemented, tested or accepted.
