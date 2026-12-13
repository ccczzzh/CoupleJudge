# CoupleJudge — Security & Privacy Engineering Task Breakdown

**Document ID:** CJ-SEC-DEV-002  
**Version:** 1.1  
**Date:** 2026-12-04 (implementation-status update)  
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

## 16. Implementation status register — snapshot 2026-12-04

This section records the implementation status of **every classified subtask**, including P0, P1 and P2. It supplements (does not replace) the priority and acceptance criteria in Sections 2–15.

### 16.1 Status definitions and evidence rules

| Status | Meaning |
|---|---|
| **IMPLEMENTED** | The required implementation is present and the available evidence supports that the defined scope is complete. This label does not by itself mean release acceptance. |
| **PARTIAL** | Some relevant implementation or tests exist, but one or more required behaviours, routes, environments or acceptance checks remain outstanding. |
| **NOT IMPLEMENTED** | Available project records explicitly identify the required implementation as outstanding, deferred or not integrated. |
| **NOT VERIFIED** | Available evidence is insufficient to determine whether the task is complete. Treat as open; do not assume it is implemented. |
| **P1 — NOT STARTED** | Not implemented; exact-item Owner approval is required before any development. |
| **P2 — EXCLUDED** | Not implemented by policy and must not be developed under the current V1.0 scope. |

**Important interpretation:** No subtask is promoted to IMPLEMENTED merely because a similarly named function, draft route, candidate guard, design document or historical test exists. A complete P0 requires the acceptance criteria in its original row plus current, relevant evidence. Historical or mock-identity tests are not equivalent to live WeChat or production acceptance.

**Evidence baseline:** repository `main` and the source/docs available on 2026-12-04, including [Main TODO](../../TODOLIST.md), [README release status](../../README.md), [Step 09 API & Security Status](../technical/STEP09_API_SECURITY.md), relevant API/service source and prior scoped test records. The README's detailed engineering snapshot is dated 2026-11-28; it is used only where its limitations are explicit. The 2026-12-04 Main TODO continues to state V1_NO_GO. This is a bounded documentation/source review, not a fresh full-repository security audit, test execution, production inspection or independent restore exercise.

### 16.2 SEC-01 — WeChat identity and session security

| ID | Priority | Implementation status | Evidence / remaining work |
|---|---|---|---|
| SEC-01.1 | P0 | **PARTIAL** | Server-side `jscode2session` exchange exists in `backend/app/services/wechat_auth.py`; Step 09 still records verified login/session integration as outstanding. Verify the exact registered HTTP route and real mini-program flow. |
| SEC-01.2 | P0 | **PARTIAL** | `get_current_user_id` derives the actor from a server-side session and decision APIs do not use body-supplied user IDs as identity. Live trusted login is not yet accepted, and complete endpoint coverage is unverified. |
| SEC-01.3 | P0 | **PARTIAL** | AppID/AppSecret are read from server environment variables and the exchange function avoids returning/persisting session_key. Repository-wide secret exposure, runtime secret injection, rotation and all-log verification remain open. |
| SEC-01.4 | P0 | **PARTIAL** | Random bearer tokens, token-hash storage, expiry and user binding exist in auth source. Live login route integration, production HTTPS and full issuance/rejection acceptance remain open. |
| SEC-01.5 | P0 | **PARTIAL** | Expiry checks and current-session logout/revocation code exist. Full restoration, multi-session behaviour, revocation races and real-account tests are not accepted. |
| SEC-01.6 | P0 | **PARTIAL** | Several protected routers use `get_current_user_id`; complete inventory and proof that every protected route fails closed are outstanding. |
| SEC-01.7 | P0 | **NOT VERIFIED** | Step 09 says integration tests override authentication with synthetic principals. No complete current negative-test evidence for real, expired, revoked, forged and reused credentials was established in this review. |
| SEC-01.8 | P1 | **P1 — NOT STARTED** | No approved implementation identified. Owner approval required before development. |
| SEC-01.9 | P2 | **P2 — EXCLUDED** | Custom independent MFA is excluded from V1.0. |

### 16.3 SEC-02 — Server-side API authorisation

| ID | Priority | Implementation status | Evidence / remaining work |
|---|---|---|---|
| SEC-02.1 | P0 | **PARTIAL** | Existing route summaries and API routers provide a starting inventory; a complete current protected-endpoint/field-permission matrix has not been accepted. |
| SEC-02.2 | P0 | **PARTIAL** | Decision reads check couple membership and writes use current-membership business-write guards. All endpoints and all object types still require verification. |
| SEC-02.3 | P0 | **PARTIAL** | Current active membership is checked in the business-write service. Complete PAUSED/UNLINKED read and write behaviour across every dependent endpoint remains open. |
| SEC-02.4 | P0 | **PARTIAL** | Cross-couple checks exist in core decision paths; complete isolation for invitations, outcomes, feedback, Love Bank, history and all IDs is not yet evidenced. |
| SEC-02.5 | P0 | **PARTIAL** | Some explicit response schemas and private-field filtering exist. Full field-level policy and mass-assignment coverage across all request schemas are unverified. |
| SEC-02.6 | P0 | **PARTIAL** | Core decision access uses non-disclosing 404 behaviour and business writes fail closed for several relationship errors. Full endpoint side-effect and ambiguity tests remain open. |
| SEC-02.7 | P0 | **NOT VERIFIED** | Historical scoped authorisation tests exist, but a current complete wrong-user/IDOR matrix for all methods and resources was not established. |
| SEC-02.8 | P1 | **P1 — NOT STARTED** | No separate general-purpose policy engine approved or required. Do not begin without exact Owner approval. |
| SEC-02.9 | P2 | **P2 — EXCLUDED** | Enterprise gateway/service mesh is excluded absent a separately approved measured need. |

### 16.4 SEC-03 — Private proposal and feedback isolation

| ID | Priority | Implementation status | Evidence / remaining work |
|---|---|---|---|
| SEC-03.1 | P0 | **PARTIAL** | A/B proposal ownership and reporter-owned legacy feedback handling exist in source. A complete field-by-field ownership register aligned to every schema/API is not evidenced. |
| SEC-03.2 | P0 | **PARTIAL** | Some decision and feedback responses filter private fields; the current release summary still lists eleven protected GETs and paused/unlinked/rebound access as outstanding verification. |
| SEC-03.3 | P0 | **PARTIAL** | Proposal writes use the authenticated actor and business-write guard. All nested, patch and alternate write paths require complete negative testing. |
| SEC-03.4 | P0 | **PARTIAL** | Explicit response construction exists in core decision/outcome APIs. Complete serializer, history, recommendation and export-path filtering is not verified. |
| SEC-03.5 | P0 | **NOT VERIFIED** | The WeChat exchange code avoids logging its secret-bearing request URL, but a repository-wide log/exception/analytics/test-artifact review has not been evidenced. |
| SEC-03.6 | P0 | **PARTIAL** | Historical two-account and privacy regression evidence exists, but it does not cover the complete current endpoint/state matrix or current release candidate. |
| SEC-03.7 | P1 | **P1 — NOT STARTED** | No field-level application encryption implementation approved. Owner approval and threat-model justification required. |
| SEC-03.8 | P2 | **P2 — EXCLUDED** | E2EE redesign is excluded from the current server-mediated V1.0 workflow. |

### 16.5 SEC-04 — Pause, unlink, rebind and stale access

| ID | Priority | Implementation status | Evidence / remaining work |
|---|---|---|---|
| SEC-04.1 | P0 | **PARTIAL** | G01 unlink candidate/service work and historical scoped tests exist. Main release notes state the unified authenticated HTTP path is not finally integrated; draft unlink routes remain unregistered and migration 0009 remains disabled. |
| SEC-04.2 | P0 | **NOT IMPLEMENTED** | Immediate revocation across old shared resources is still an explicit release gate; complete integrated enforcement is not evidenced. |
| SEC-04.3 | P0 | **NOT VERIFIED** | Approved PAUSED policy exists, but complete enforcement across all reads/writes, private feedback and Love Bank is not accepted. |
| SEC-04.4 | P0 | **NOT IMPLEMENTED** | Main release notes retain stale-ID and UNLINKED access as open integration/acceptance work. |
| SEC-04.5 | P0 | **PARTIAL** | Historical rebind and scoped database tests exist. Complete current route, cache, history and cross-relationship isolation acceptance remains open. |
| SEC-04.6 | P0 | **NOT IMPLEMENTED** | G03 personal-data export remains an open release gate; no accepted separate authenticated post-unlink export flow was evidenced. |
| SEC-04.7 | P0 | **NOT VERIFIED** | The policy distinguishes unlink from account deletion. A complete implemented account lifecycle and proof that unlink never triggers unintended deletion were not established. |
| SEC-04.8 | P0 | **NOT VERIFIED** | Historical race tests exist, but current unified route/session-revocation/rebind race acceptance remains outstanding. |
| SEC-04.9 | P1 | **P1 — NOT STARTED** | Additional history UI is not evidenced or approved. |
| SEC-04.10 | P2 | **P2 — EXCLUDED** | Automatic destructive deletion on unlink is expressly excluded by the approved policy. |

### 16.6 SEC-05 — ASGI lifecycle, concurrency and consistency

| ID | Priority | Implementation status | Evidence / remaining work |
|---|---|---|---|
| SEC-05.1 | P0 | **NOT IMPLEMENTED** | `F5C2_READ_TIMING_RISK_OPEN` remains a release gate. Candidate safeguards and historical scoped experiments do not establish complete formal integration. |
| SEC-05.2 | P0 | **PARTIAL** | Request-context mechanisms such as `ContextVar` and candidate send guards exist. Complete multi-request/multi-worker isolation and integrated acceptance remain open. |
| SEC-05.3 | P0 | **PARTIAL** | Current membership checks and candidate response-boundary guards exist. Full eleven-GET/nine-write path coverage and stale-permission race proof remain open. |
| SEC-05.4 | P0 | **PARTIAL** | Transaction scopes and database-specific locking code exist. Complete MySQL migration/transaction integration and unlink-versus-write consistency acceptance remain open. |
| SEC-05.5 | P0 | **PARTIAL** | Several historical targeted concurrency tests passed in bounded scenarios. Current complete workflow, slow-client, cancellation, retry and lost-response matrix is not accepted. |
| SEC-05.6 | P1 | **P1 — NOT STARTED** | Broad load/soak testing has not been approved or evidenced. Owner approval required. |
| SEC-05.7 | P2 | **P2 — EXCLUDED** | A separate distributed-lock platform is excluded without a measured architecture requirement. |

### 16.7 SEC-06 — Input, API and deployment security

| ID | Priority | Implementation status | Evidence / remaining work |
|---|---|---|---|
| SEC-06.1 | P0 | **PARTIAL** | Pydantic request schemas and field constraints exist in core APIs. Complete untrusted-input and state-transition coverage across all endpoints is not verified. |
| SEC-06.2 | P0 | **NOT VERIFIED** | SQLAlchemy/ORM usage exists, but no complete review of raw SQL, dynamic query construction and injection-negative tests was established. |
| SEC-06.3 | P0 | **PARTIAL** | Explicit request schemas and server-derived actor IDs exist in core paths. Complete allowlist/mass-assignment audit is outstanding. |
| SEC-06.4 | P0 | **PARTIAL** | Several APIs return controlled client errors and the WeChat exchange suppresses secret-bearing exception details. A complete error-path/stack-trace disclosure review is not evidenced. |
| SEC-06.5 | P0 | **PARTIAL** | WeChat secrets are read from environment variables and a credential-remediation design is recorded. Production secret injection, rotation, least privilege and complete leak checks are not accepted. |
| SEC-06.6 | P0 | **NOT VERIFIED** | HTTPS is a release requirement, but no accepted live production endpoint, certificate and WeChat request-domain verification is available. |
| SEC-06.7 | P0 | **PARTIAL** | An isolated MySQL environment and internal-network restrictions are described in recovery records. Production database topology, credentials and access controls are not approved/accepted. |
| SEC-06.8 | P0 | **NOT IMPLEMENTED** | Step 09 explicitly defers rate limiting and abuse controls. Implement proportionate limits on login and invitation-sensitive endpoints. |
| SEC-06.9 | P0 | **NOT VERIFIED** | No current deployed-dependency inventory plus critical/high vulnerability disposition was established in this review. |
| SEC-06.10 | P1 | **P1 — NOT STARTED** | Expanded scanning/static-analysis pipeline is not approved. |
| SEC-06.11 | P1 | **P1 — NOT STARTED** | Advanced WAF/bot-management is not approved or evidenced. |
| SEC-06.12 | P2 | **P2 — EXCLUDED** | Kubernetes/microservices/service mesh/multi-region infrastructure is excluded from V1.0 absent a measured need. |

### 16.8 PRI-01 — Data minimisation and privacy transparency

| ID | Priority | Implementation status | Evidence / remaining work |
|---|---|---|---|
| PRI-01.1 | P0 | **PARTIAL** | Product scope and privacy policies identify key data categories, but a complete current schema/API-to-purpose/access/retention/deletion inventory is not evidenced. |
| PRI-01.2 | P0 | **PARTIAL** | V1.0 scope excludes several unnecessary product features and analytics. Verify actual schema, logs, telemetry and deployed dependencies against the minimisation rule. |
| PRI-01.3 | P0 | **NOT VERIFIED** | No evidence establishes that the current in-product privacy notice fully matches actual data flows, retention and partner visibility. |
| PRI-01.4 | P0 | **PARTIAL** | Private proposal/feedback boundaries exist in design and some API responses. Complete independent partner privacy enforcement remains open. |
| PRI-01.5 | P0 conditional | **NOT VERIFIED — CONDITIONAL** | No blanket consent implementation should be assumed. First document the applicable processing basis; add consent evidence only if consent is the selected/required basis. |
| PRI-01.6 | P0 conditional | **NOT VERIFIED — CONDITIONAL** | 18+ is the approved product scope, but evidence of a deployed minimal age declaration gate was not established. Do not collect ID or full DOB by default. |
| PRI-01.7 | P2 | **P2 — EXCLUDED** | Behavioural tracking, clickstream profiling and relationship scoring are excluded. |
| PRI-01.8 | P1 | **P1 — NOT STARTED** | Advanced privacy dashboard is not approved; required user-rights handling remains P0 and cannot be deferred. |

### 16.9 PRI-02 — User rights, account lifecycle, retention and deletion

| ID | Priority | Implementation status | Evidence / remaining work |
|---|---|---|---|
| PRI-02.1 | P0 | **NOT IMPLEMENTED** | Account deletion remains an explicit G02–G05 release gap. No accepted end-to-end account deletion flow was evidenced. |
| PRI-02.2 | P0 | **PARTIAL** | Logout and unlink have distinct code/policy paths. Account deletion is not yet implemented as a complete separate lifecycle. |
| PRI-02.3 | P0 | **NOT IMPLEMENTED** | Personal-data access/export remains an explicit release gap; no accepted authenticated export workflow was evidenced. |
| PRI-02.4 | P0 | **NOT IMPLEMENTED** | Complete deletion/anonymisation across dependent records, caches and derived data remains open. |
| PRI-02.5 | P0 | **NOT VERIFIED** | Approved policy establishes privacy boundaries, but implemented shared-record rights-conflict handling is not accepted. |
| PRI-02.6 | P0 | **NOT IMPLEMENTED** | A complete approved and implemented data-category retention schedule was not evidenced. |
| PRI-02.7 | P0 | **PARTIAL** | Backup/recovery design and isolated MySQL preparation exist. Successful independent restore, backup expiry and deletion propagation are not accepted. |
| PRI-02.8 | P0 | **NOT IMPLEMENTED** | No complete authenticated deletion/export request audit trail was evidenced. |
| PRI-02.9 | P1 | **P1 — NOT STARTED** | Extra export formats/scheduled exports are not approved. |
| PRI-02.10 | P1 | **P1 — NOT STARTED** | Crypto-shredding is not approved and is not a default V1.0 requirement. |

### 16.10 PRI-03 — Logging, backup and recovery

| ID | Priority | Implementation status | Evidence / remaining work |
|---|---|---|---|
| PRI-03.1 | P0 | **PARTIAL** | Some code paths deliberately avoid logging secret-bearing request URLs. Repository-wide exclusion of all private content, tokens and secrets is not verified. |
| PRI-03.2 | P0 | **NOT IMPLEMENTED** | Step 09 lists audit logging as deferred. Implement the minimum safe security-event records without private content. |
| PRI-03.3 | P0 | **NOT VERIFIED** | Log access controls, retention and tamper/exposure protection have not been accepted. |
| PRI-03.4 | P0 | **PARTIAL** | Isolated backup target and access-protection design work are recorded. Production backup encryption, permissions and operational verification remain open. |
| PRI-03.5 | P0 | **NOT IMPLEMENTED** | Latest project release records still state that successful independent backup/restore evidence is absent or not accepted. |
| PRI-03.6 | P0 | **NOT VERIFIED** | Restore/rollback design exists in recovery work, but an accepted executable application-and-database rollback procedure has not been demonstrated. |
| PRI-03.7 | P0 | **PARTIAL** | A simple `/health` endpoint exists, but it explicitly does not prove database readiness. Critical failure detection and production monitoring are not accepted. |
| PRI-03.8 | P2 | **P2 — EXCLUDED** | Enterprise SIEM/SOC and 24/7 operations are excluded from V1.0. |
| PRI-03.9 | P1 | **P1 — NOT STARTED** | Advanced dashboard/alert correlation is not approved. |

### 16.11 QA-01 to QA-03 — Verification, independent review and release evidence

| ID | Priority | Implementation status | Evidence / remaining work |
|---|---|---|---|
| QA-01.1 | P0 | **PARTIAL** | Auth/authorisation regression tests exist, but Step 09 notes synthetic dependency overrides and no complete real-auth negative suite acceptance. |
| QA-01.2 | P0 | **PARTIAL** | Historical private-field regression tests exist; current all-endpoint/two-real-account coverage is not accepted. |
| QA-01.3 | P0 | **PARTIAL** | Historical pause/unlink/rebind tests exist, but latest release notes retain G01 and stale-resource access as open gates. |
| QA-01.4 | P0 | **PARTIAL** | Targeted concurrency/idempotency tests have passed in limited historical scenarios; F5C2 and weak-network/double-POST acceptance remain open. |
| QA-01.5 | P0 | **NOT IMPLEMENTED** | G02–G05 deletion/export/retention lifecycle tests cannot be accepted while the underlying lifecycle is incomplete. |
| QA-01.6 | P0 | **NOT IMPLEMENTED** | Production-equivalent versioned migration and clean-database acceptance remain open. |
| QA-01.7 | P0 | **NOT IMPLEMENTED** | Real two-WeChat-account/device release E2E is explicitly outstanding; synthetic auth tests are not equivalent. |
| QA-01.8 | P0 | **NOT IMPLEMENTED** | Independent successful backup restore and integrity acceptance remain outstanding. |
| QA-02.1 | P0 | **NOT VERIFIED** | No accepted exact V1.0 release-candidate commit/build/config plus complete current test-evidence package was established. |
| QA-02.2 | P0 | **NOT VERIFIED** | Governance reviews of documentation/other work do not substitute for independent review of the exact critical security/privacy implementation diff and its tests. |
| QA-02.3 | P0 | **NOT VERIFIED** | Release-blocking issues remain open; no exact release candidate with all confirmed vulnerabilities fixed and retested is accepted. |
| QA-02.4 | P1 | **P1 — NOT STARTED** | Broad DAST/fuzzing/external penetration test is not approved. A confirmed vulnerability found by any route still requires P0 remediation. |
| QA-02.5 | P1 | **P1 — NOT STARTED** | Broad scale/soak certification is not approved. |
| QA-02.6 | P2 | **P2 — EXCLUDED** | Formal enterprise certification programme is excluded absent a concrete requirement. |

### 16.12 Additional production safety requirements

| Production control | Priority | Implementation status | Evidence / remaining work |
|---|---|---|---|
| Persistent supported production database; no ephemeral system of record | P0 | **NOT IMPLEMENTED** | A separate MySQL environment has been prepared, but production business schema, migration and accepted persistent production operation are not established. |
| Versioned/reviewed production schema migrations | P0 | **NOT IMPLEMENTED** | Migration chain and production-equivalent migration acceptance remain open; migration 0009 is explicitly disabled in the release notes. |
| Protected production secrets and least privilege | P0 | **PARTIAL** | Environment-based secret handling exists; production secret injection, rotation and full least-privilege acceptance remain open. |
| HTTPS and valid production request-domain | P0 | **NOT VERIFIED** | No accepted live production HTTPS/request-domain verification was established. |
| Basic health/error monitoring and critical failure detection | P0 | **PARTIAL** | Simple health endpoint exists; it is not database readiness and does not demonstrate production critical-failure monitoring. |
| Exact production commit/build/config record | P0 | **NOT VERIFIED** | No accepted production release build/config evidence was established. |
| Application/database rollback path | P0 | **NOT VERIFIED** | Recovery design exists, but an accepted end-to-end rollback exercise is not evidenced. |
| Basic incident handling and support/contact route | P0 | **NOT VERIFIED** | No accepted V1.0 operational incident/support route was established. |
| Safe duplicate requests/retries/uncertain network outcomes | P0 | **PARTIAL** | Some CAS/idempotency mechanisms and scoped tests exist; weak-network/double-POST and lost-response acceptance remain open. |

### 16.13 Status summary and release interpretation

- **No P0 subtask is marked IMPLEMENTED in this snapshot.** Several P0 tasks are PARTIAL because code and scoped tests exist, but the complete acceptance criteria have not been demonstrated.
- P0 items marked NOT VERIFIED must be treated as open until evidence is supplied; they are not presumed complete.
- P1 items are NOT STARTED unless an exact item has separately documented Owner approval. No such approval was identified in this snapshot.
- P2 items remain EXCLUDED and must not be developed under the current V1.0 policy.
- The current release remains **V1_NO_GO**. This register does not authorise code changes, database operations, Docker actions, deployment, migration activation or release.
- Status changes require an evidence reference: exact commit/path, test identifier and actual result, environment, limitations, and (where relevant) independent review. Update the status only after the acceptance criteria for that specific row are met.

---

## 17. Related canonical documents

- [Parent Secure Development & Privacy Engineering Priority Policy](SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md)
- [Main TODO — implementation status and open blockers](../../TODOLIST.md)
- [V1.0 Release Scope and Go/No-Go Checklist](../product/BTWN_V1_0_RELEASE_SCOPE.md)
- [Step 09 API & Security Status](../technical/STEP09_API_SECURITY.md)
- [Approved pause/unlink data-access policy](../ss/BTWN_V1_0_Step05D_Data_Access_Policy_2026-11-15.md)
- [AI Development Rules](../../AGENTS.md)
- [Documentation Index](../INDEX.md)

---

**Owner priority rule:** P0 first. Ask the Owner before each P1. Do not develop P2.  
**Status disclaimer:** This document contains a dated, bounded implementation-status snapshot. Status labels are evidence-qualified and do not replace the task-specific acceptance criteria or formal release acceptance. Reassess against the exact current main/release-candidate commit before changing any status.


## 17. Consolidated BTWN V1.0 priority register

For the Chinese consolidated list of outstanding/relevant V1.0 work grouped into P0 (required), P1 (Owner approval required) and P2 (do not develop), see the [BTWN V1.0 Priority Classification Register](BTWN_V1_0_PRIORITY_CLASSIFICATION_REGISTER.md).

The register is a classification and navigation aid. It does not replace the priority definitions or task acceptance criteria in this document, does not create implementation authority, and does not replace the [Main TODO](../../TODOLIST.md) as the single source of truth for current implementation status. Where status differs, use the latest Main TODO and exact current code/test evidence.

**Task-record routing (2026-12-12):** The task breakdown and its historical status snapshot remain technical references, not a second live task list. Current P0 status is maintained in [Main TODO](../../TODOLIST.md); non-P0 items and their disposition are maintained in [Deferred Development](../../DEFERRED_DEVELOPMENT.md). Existing acceptance criteria and approval gates are unchanged.
