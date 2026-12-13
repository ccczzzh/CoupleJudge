# BTWN Program Scope Policy — Whole-Program Requirements

**Document ID:** BTWN-PRODUCT-SCOPE-001  
**Version:** 1.0  
**Date:** 2026-12-01 (Europe/London)  
**Status:** Product scope baseline — proposed operating policy  
**Applies to:** The complete BTWN / CoupleJudge product, including V1.0 and later releases

---

## 1. Purpose

This document defines what the BTWN product genuinely needs, what may be added when justified, and what should not be built without a clear product or operational reason.

It is a scope-control document. It does not claim that any listed capability is implemented, tested, accepted, or released.

The current implementation and delivery status remain governed by the main [TODOLIST](../../TODOLIST.md), the latest [Daily Handover](../), and the relevant test and release evidence. A scope item marked “essential” is a requirement, not evidence of completion.

## 2. Product definition

BTWN is a private, low-risk everyday joint-decision tool for couples.

Its core value is to help two partners:
1. express their own preferences independently;
2. explain reasons and constraints;
3. consider a neutral, explainable suggestion;
4. discuss and agree on an outcome; and
5. retain a useful record of the decision.

BTWN is not intended to decide who is right, resolve abuse or coercion, provide therapy, diagnose relationship health, or replace emergency or professional support.

Product principles:
- **Equal participation:** member labels do not imply gender, seniority, or correctness.
- **Independent expression:** one partner's private proposal or feedback must not be exposed prematurely to the other.
- **Mutual agreement:** a submitted outcome is not automatically a mutually confirmed decision.
- **Privacy by design:** collect and retain only information needed for the stated product functions, security, and legal/platform obligations.
- **Small, maintainable system:** prefer a simple architecture and explicit rules over speculative infrastructure.
- **Evidence-based delivery:** distinguish implementation, automated tests, real-device tests, production readiness, and release approval.

## 3. Classification definitions

| Classification | Meaning | Delivery treatment |
|---|---|---|
| **Essential** | Required for the product to deliver its core value safely and reliably, or required for lawful/platform-compliant operation. | Build and verify before the relevant release or operational use. |
| **Optional** | Adds convenience, engagement, differentiation, or monetisation, but is not necessary for the core product to work. | Add only after user demand, cost, privacy, and maintenance impact are understood. |
| **Not required / Out of scope** | Does not support the current product purpose, is disproportionate, or introduces unnecessary risk and complexity. | Do not build by default. Reconsider only with an explicit product decision and rationale. |

An item can be essential to a later capability without being essential to V1.0. For example, payment infrastructure is not needed until the product has an approved paid offering.

## 4. Essential across the whole program

### 4.1 Core product capabilities

These capabilities form the product's enduring foundation:

- Reliable user identity and session lifecycle.
- Couple invitation, acceptance, rejection, cancellation where supported, binding, and safe unbinding.
- Clear representation of the current couple relationship and membership state.
- Creation and retrieval of a shared decision case.
- Separate proposals, reasons, preferences, and constraints for each participant.
- A transparent recommendation mechanism, with deterministic persistence of the generated recommendation for a given decision cycle.
- Outcome submission, mutual confirmation, objection, and controlled revision.
- Decision history and detail retrieval, subject to access policy.
- Clear status and error messages so users can distinguish saved, pending, failed, and confirmed actions.
- Appropriate handling of low-risk use boundaries and safety-support routing where relevant.

The product must not imply that an algorithm or AI has authority to decide what a couple should do.

### 4.2 Identity, permissions, and privacy

- The backend must authenticate the caller; it must not trust a user ID supplied only by the client.
- Every private read and write must enforce server-side ownership and relationship permissions.
- One couple must not be able to access another couple's cases, proposals, feedback, or relationship data.
- Private feedback must remain private to its author unless the product explicitly and transparently changes that design.
- Unbinding, account closure, and deletion must have defined and tested effects on historical data and access.
- Session expiry, logout, revocation, re-login, and account changes must not leave stale access paths.
- Secrets, access tokens, passwords, and private decision content must not be written to ordinary logs.
- Privacy notices and user-facing explanations must accurately describe actual data handling.
- Data collection, access, retention, export, and deletion must be proportionate and documented.
- Applicable law and platform requirements must be checked for the actual launch market and deployment model. This document is not legal advice.

### 4.3 Data integrity and reliability

- Business records must be persisted in a production-suitable database.
- Writes that may be retried must be idempotent or otherwise protected against duplicate effects.
- Concurrent changes must not silently overwrite or corrupt another participant's state.
- The application must handle network interruption and uncertain request outcomes safely.
- Database schema changes must be versioned and tested against the intended production database.
- Backups must be created and protected.
- Restore must be demonstrated in an independent environment; the existence of a backup file alone is insufficient.
- A recovery and rollback procedure must exist for production changes.
- Monitoring must reveal service failure, critical application errors, and database availability problems.

The specific database brand is an implementation choice. MySQL is the current project direction, but the essential requirement is a supported, persistent, secured, backed-up, and restorable production data store. Do not add a second database merely for architectural fashion.

### 4.4 Maintainability and delivery governance

- Keep a clear source of truth for product scope, current TODO, release gates, and evidence.
- Keep implementation, test evidence, and production acceptance status distinct.
- Use a documented and reproducible build and deployment process.
- Keep dependencies and runtime configuration understandable and maintainable.
- Protect production credentials and user data.
- Maintain a practical incident response, support, and rollback route.
- Review new features against product value, implementation effort, privacy impact, security impact, and ongoing maintenance cost.

## 5. Optional capabilities

These may be considered when core usage and user feedback justify them. They are not automatic commitments or promised release dates.

| Capability | Potential value | Suggested timing |
|---|---|---|
| Couple space / shared home | A central place for the couple | V1.1+ |
| Anniversaries and reminders | Relationship milestones | V1.1+ |
| Shared goals and check-ins | Repeat engagement | V1.1+ |
| Photo wall or relationship timeline | Shared memories | V1.1+ |
| Challenge cards and light-hearted activities | Engagement and discovery | V1.1+ |
| Cat Judge / playful decision presentation | Product personality | V1.1 or V2.0 |
| Drawing and richer interactive experiences | Differentiation | V2.0+ |
| Advanced Love Bank statistics | Deeper usage insights for the couple | V1.1+ |
| Themes, avatars, decorative items | Personalisation | V2.0+ |
| Push reminders and configurable notifications | Convenience | When user need and platform permissions justify |
| AI-assisted wording or optional summaries | Reduced writing effort | Only after privacy, accuracy, cost, and safety review |
| Subscription, lifetime purchase, and payment | Monetisation | Only after demand and commercial model validation |
| Additional languages and markets | Wider reach | When supported markets are selected |
| iOS / Android native clients | Platform expansion | Based on product strategy and reuse feasibility |

Optional features must not delay fixing security, data integrity, or operational release blockers.

## 6. Not required by default

The following are explicitly outside the default product scope. They should not be added without a written decision explaining the user problem, expected benefit, data impact, cost, and maintenance owner.

### 6.1 Unnecessary user surveillance and analytics

- Recording every tap, page view, page dwell time, or navigation path.
- Tracking how frequently a couple argues or how often a particular partner disagrees.
- Inferring emotional state, relationship quality, or likelihood of separation.
- Building user profiles for advertising or third-party targeting.
- Selling or sharing intimate decision data for advertising or profiling.
- Collecting proposal or feedback content for unrelated model training.

This does not prohibit essential operational telemetry or security records. Keep those minimal, access-controlled, purpose-limited, and subject to a retention policy.

### 6.2 Disproportionate technical infrastructure

- Microservices for a product that can be maintained as a modular monolith.
- Kubernetes or multi-region orchestration without a demonstrated availability or scale requirement.
- Kafka or a separate event-streaming platform without a real event-processing requirement.
- Elasticsearch or a dedicated search cluster when ordinary database queries are sufficient.
- A data warehouse or big-data platform without a defined analytical purpose.
- Redis, a message broker, or multiple database engines without a measured need.
- A separate AI recommendation service when transparent rules meet the product requirement.
- Premature multi-tenant enterprise infrastructure, complex feature-flag platforms, or elaborate experimentation systems.

A simple architecture is preferred: mini-program client → modular backend → one production database, with independent backup, monitoring, and deployment controls.

### 6.3 Unrelated product directions

- Public social feeds or stranger matching.
- Public relationship rankings or comparison leaderboards.
- Advertising SDKs and behavioural ad targeting.
- Automated relationship diagnosis or claims to provide therapy.
- Features that pressure users to disclose private information or continue a relationship.

## 7. Data policy: three distinct data categories

Do not confuse “no behavioural tracking” with “no data storage”.

| Data category | Examples | Policy |
|---|---|---|
| **Business data** | User identity, couple membership, invitations, decision cases, proposals, outcomes, confirmations, necessary feedback | Store only what is needed for product operation; enforce permissions, retention, and deletion rules. |
| **Operational and security data** | Request ID, timestamp, endpoint, status code, latency, exception category, security event | Keep the minimum needed to operate and secure the service; redact secrets and private content; define access and retention. |
| **Behavioural analytics data** | Click trails, dwell time, relationship frequency metrics, emotional profiling | Do not collect by default. Add only after a specific, justified, privacy-reviewed decision. |

Account logout is not account deletion. Account deletion is not necessarily immediate physical erasure from every protected backup copy; the user-facing policy and backup lifecycle must explain the actual process and applicable requirements.

## 8. Architecture guardrails

Default architecture for the current scale:
- One mini-program frontend.
- One modular FastAPI backend.
- One production relational database.
- Explicit authentication and authorisation.
- Versioned database migrations.
- Minimal operational/security logging.
- Automated backup plus independently tested restore.
- HTTPS and managed secrets.
- Basic health checks, error monitoring, and a rollback procedure.

Introduce another component only when a measurable requirement cannot reasonably be met by the current architecture. Record the reason and operational owner before adoption.

## 9. Change control

A new feature or infrastructure proposal must answer:

1. What user problem does it solve?
2. Is it required for core value, safety, compliance, or reliability?
3. Can the current system solve the problem more simply?
4. What new personal data will it collect or expose?
5. What are the implementation, hosting, and maintenance costs?
6. How will it be tested and supported?
7. Which release should contain it, and what existing work will it displace?

Do not silently move optional features into a release commitment. Update the relevant scope document, roadmap, and TODO only after an explicit product decision.

## 10. Relationship to other project documents

- [V1.0 Release Scope](BTWN_V1_0_RELEASE_SCOPE.md) defines the first public release gate.
- [Product Roadmap](BTWN_PRODUCT_ROADMAP%20(1).md) records planned product evolution; this policy controls scope classification.
- [Main TODO](../../TODOLIST.md) is the current implementation and evidence tracker.
- [README](../../README.md) is the repository overview and navigation entry point.

If documents disagree about current implementation status, use the latest verified code and evidence recorded in the main TODO and current handover. This policy defines intended scope, not implementation status.

---

**Policy summary:** Build the smallest complete, private, reliable joint-decision product. Store necessary business data and minimal operational/security records. Do not build behavioural surveillance or disproportionate infrastructure by default.

**Task-record routing (2026-12-12):** Optional capabilities and exclusions above are scope policy, not an execution backlog. [Deferred Development](../../DEFERRED_DEVELOPMENT.md) is the sole maintained non-P0 task list. Scope and approval requirements remain unchanged.
