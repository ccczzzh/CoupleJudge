<p align="center">
  <img src="./frontend/src/assets/Designer_6_40-50KB.png" alt="BTWN two-heart logo" width="132" />
</p>

<h1 align="center">之间 · BTWN</h1>
<p align="center"><strong>Understanding matters more than winning.</strong><br/>Helping partners express themselves independently, decide together, and remember decisions they both genuinely support.</p>
<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

> **Development snapshot: 24 November 2026 (Europe/London) — in development; not released.**  
> **Checkpoint: `3G4H3E1_R2_PASS | 3G4H3E2_PENDING`. Release gates: `G02_S2_P0_OPEN | V1_NO_GO`.**  
> The current ASGI safety candidate, **V4**, exists **only in a disposable Windows Temp staging tree**, not in the application installed on GitHub `main`. See the [master TODO](./TODOLIST.md) and [24 November daily handover](./docs/BTWN_V1_0_Daily_Handover_2026-11-24.md) for the detailed status and next exact step.

## 1. Product vision and principles

**之间 · BTWN** (historical repository/code name: `CoupleJudge`) helps partners navigate **low-risk everyday decisions**. Each person can independently describe a proposal, reasons, and constraints. A keyword-weighted random recommendation is a prompt for discussion, **not an AI verdict on who is right**. The partners themselves report and confirm the final outcome.

- **Equal voice:** Partner labels **A/B** denote membership roles, not gender, correctness, or who spoke first.
- **Independent consent:** `decision.status = completed` only means an outcome was reported. `mutually_confirmed = true` requires agreement from both partners with no outstanding dispute.
- **Privacy by design:** Satisfaction scores and private feedback are for their respective owners, not recommendation weights. Former shared data must not remain accessible after unlinking.
- **Safety first:** Potential coercion and high-risk signals take the `safety_support` path. Rule/keyword detection can miss or incorrectly flag risks; it is not a professional assessment.
- **Frozen V1.0 scope:** Cat Court, challenges, Couple Space, photo walls, and subscriptions/lifetime purchases are **V2+ concepts**, not implemented or launched V1.0 functionality.

## 2. V1.0 functionality and acceptance boundary

| Area | Existing implementation or bounded evidence | Still required before release |
|---|---|---|
| WeChat login and bearer sessions | Historical testing with two WeChat accounts; specific authentication, revocation and IDOR checks | Real credentials, expiry/revocation races, complete real-device flow |
| Invitations, binding and G01 unlink | Isolated MySQL Stage tests for invitation, acceptance, binding/unlink services and request/accept/reject/revoke/safety exit flows | **Integrated G01 routes, UI, recent re-authentication, cross-device refresh and recovery** |
| Independent decision proposals | Reasons, quick/structured constraints and independent input | Weak-network, unusual input and concurrent write regressions |
| Recommendation and safety support | A keyword-weighted suggestion persisted once; `safety_support` for identified risks | Rule boundaries and multiple-instance consistency |
| Outcomes, confirmations, disputes and revisions | Independent confirmations; CAS-protected revisions; review archival; Love Bank counts the current mutually confirmed outcome once | Committed POST with a lost response, safe retries, complete E2E |
| Private feedback, Love Bank and history GET | Existing API and scoped privacy/authorization tests | Eleven protected GETs, paused/unlinked/rebound accounts, stale IDs, export/deletion rules |
| G02–G05 privacy lifecycle | Approved policy material and some historical design/test evidence | **Account deletion, personal-data export, erasure/anonymization and retention, user-facing notices** |

Prior Android/iPhone testing with two accounts covered revisions, the transition from one to two confirmations, Love Bank counts, and retrieving a GET result after an interruption. **It does not prove** today's unlink/account lifecycle, production MySQL operation, real network disconnect handling, or full release readiness.

## 3. Current progress and evidence — 24 November 2026

| Dimension | Status and definition |
|---|---|
| Overall V1.0 release-engineering progress | **~82%**, a conservative *historical subjective estimate* |
| Core F01–F12 product functionality | **~91%**, midpoint of the historical 90–92% estimate |
| External-release preparedness | **~75% historical reference only; not approval** |
| Public/production launch | **NO-GO:** several P0 gates remain unresolved |
| **Next action** | **`3G-4H-3E2` — rerun V4's six functional and seven concurrency cases; not yet executed** |

**Evidence must not be conflated.** Committed `main` code/docs, user-supplied Windows logs from a disposable Stage with synthetic users and MySQL, and unexecuted plans have different evidentiary status. Passing a scoped Docker/MySQL test **does not mean** a guard has been merged, official endpoints are registered, a production migration is complete, or a client has received any bytes.

### 3.1 ASGI protected GET versus unlink: safety progression

The issue under investigation is a private `GET /api/v1/couples/me` that was authenticated and rendered but might still deliver stale shared data while an unlink or logout occurs during ASGI response transmission. The following results concern specific test cases using isolated **MySQL 8.0.46**, synthetic users and an ASGI test sender:

| Candidate / checkpoint | Observed result | Consequence |
|---|---|---|
| V1 / `3G-4H-2C1, 2C2` | **6 functional and 7 concurrency cases PASS** | `2D` subsequently **reproduced ASGI event-loop blocking** from synchronous SQLAlchemy in an async path |
| V2 / `3G-4H-3B-R2` | Real MySQL lock wait **1.313 s**; maximum event-loop heartbeat gap **0.034 s** | Worker bridge avoided the V1 blocking symptom in this one controlled test |
| V2 / `3G-4H-3C1, 3C2` | 6/6 functional PASS; **`CANCEL_START` lock cleanup FAIL** | V2 is not safe to integrate as-is |
| V3 / `3G-4H-3D1–3D3` | **7/7 concurrency and 7/7 independent lock reacquisitions, 6/6 functional, and cancellation while waiting on a MySQL lock PASS** | Demonstrates cleanup only under tested cancellation conditions |
| V3 / `3G-4H-3D4` | **SECURITY FAIL:** downstream body task remained pending after timeout; after unlink committed, an old private body was forwarded | V3 cannot be used as-is |
| **V4 / `3G-4H-3E1-R2`** | **PASS:** send task finished on timeout, MySQL locks were released, unlink committed, and no late private response body was observed | **Only** the bounded case with a cancellation-cooperative send was validated |
| **V4 / `3G-4H-3E2`** | **PENDING** | V4's six functional and seven concurrency cases have **not** been rerun |

Earlier bounded evidence includes a **21-case real-MySQL regression batch**, lock-order experiments and test-only G01/F02/terminal-replay entry points. These test counts must not be added together as a percentage of system completion. **Real client disconnects, cancellation-resistant send tasks, thread/connection pool exhaustion, multi-worker deployment, all 11 protected GETs and 9 write categories are not yet accepted.**

### 3.2 Open P0 release gates

1. **`G02_S2_P0_OPEN` / `F5C2_READ_TIMING_RISK_OPEN`:** Complete ASGI response-lifecycle safeguards, slow-client behavior and bounded lock ownership have not been integrated. ASGI send completion is **not** inherently atomic with database commit or actual client receipt.
2. **G01 / `3G-4G-3`:** A unified HTTP path for initial unlink and authenticated terminal idempotent replay, including revocation/rebinding races, is outstanding. Migration `0009` remains intentionally disabled; draft unlink routes remain unregistered.
3. **F02/G01 consistency:** Align lock protocols for eleven protected GETs, nine write categories, paused/unlinked/rebound cases, stale identifiers, private reviews and concurrent requests.
4. **G02–G05:** Account deletion (distinct from the internal bug label `G02-S2`), export of one's own data, erasure/retention and privacy notices.
5. **Release engineering:** Production MySQL migration/recovery, end-to-end testing with two real WeChat accounts and devices, known `18766` weak-network/double-POST behavior, HTTPS/hosting/monitoring, platform compliance/review, RC and formal GO/NO-GO approval.

The old **102–175 engineering-hour** range is an unrefreshed planning estimate, not a delivery commitment. Scoped test PASS counts do not determine a launch date.

## 4. Technical stack and repository layout

| Layer | Known technology / state |
|---|---|
| WeChat mini-program | Taro 4, React, TypeScript; source in `frontend/src/`, generated output in `frontend/dist/` (do not edit generated files) |
| FastAPI backend | Python, SQLAlchemy, Alembic and application bearer sessions in `backend/`; historical application runtime based on Python 3.13; isolated safety tests use Python 3.11 |
| Local retained data | SQLite development database; **must not be reset, overwritten or migrated without explicit review** |
| Isolated concurrency testing | Python 3.11, disposable **MySQL 8.0.46**, Windows PowerShell 5.1 and temporary Stage copies |
| Hosting candidate | WeChat Cloud Hosting with FastAPI and Serverless MySQL 8.0; **not authorized or accepted for production** |
| Private source repo | `ccczzzh/CoupleJudge`, maintained documentation on `main` |

### Start local development

Backend, in PowerShell from the repository root:

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

Mini-program compiler in a separate terminal:

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

Open the `frontend` project in WeChat Developer Tools. **Only run backend tests against a verified, isolated test environment**; never run reset or migration commands against retained development or production data. The historically documented full backend regression was **223/223 OK on 28 October 2026**. That dated result must **not** be relabelled as a fresh full-suite run on 24 November.

## 5. API overview (`/api/v1`)

| Method | Route | Purpose |
|---|---|---|
| POST | `/auth/wechat/login` | WeChat login |
| POST | `/auth/logout` | Revoke the application session |
| GET | `/couples/me` | Resolve current relationship |
| GET / POST | `/decisions` | List or create decisions |
| PATCH | `/decisions/{case_id}/proposal` | Submit one's proposal |
| GET / POST | `/decisions/{case_id}/recommendation` | Read / first generate a recommendation |
| GET / POST | `/decisions/{case_id}/outcome` | Read / report an outcome |
| POST | `/decisions/{case_id}/outcome/confirmation` | Independently confirm or disagree |
| POST | `/decisions/{case_id}/outcome/revision` | Version-checked revision |
| GET | `/decisions/{case_id}/outcome/reviews` | Review and aggregate confirmation state |
| POST | `/decisions/{case_id}/outcome/feedback` | Private personal feedback |
| GET | `/couples/{couple_id}/love-bank` | Joint Love Bank |

This is an overview of historically implemented endpoints, **not** a declaration that the draft G01 endpoints or experimental ASGI Guard are registered. Inspect the applicable branch's source and OpenAPI for exact contracts.

## 6. First action next session

**On 25 November 2026, start with `3G-4H-3E2`.** Read-only check the Review commit/branch/clean status, V4 Stage inventory (**182 files**), input SHA256 values and absence of real database environment variables. Run the previously prepared **PowerShell 5.1** package against disposable MySQL for **V4 six functional and seven concurrent failure/cancellation/unlink/logout lock-cleanup scenarios**.

**PASS requires** zero exit codes from both runs, every security marker, removal of disposable test containers and `P8_F6I_3G4H3E2_V4_FULL_REGRESSION_PASS`. It remains **PENDING today**. Follow with V4-specific MySQL-lock-wait cancellation, event-loop responsiveness, cancellation-resistant send and real-network disconnect checks. Never weaken safety assertions to obtain a green result.

See the [24 November handover](./docs/BTWN_V1_0_Daily_Handover_2026-11-24.md) and [current master TODO](./TODOLIST.md) for the exact local paths and acceptance conditions.

## 7. Documentation, archives and safety boundaries

- [Current TODO](./TODOLIST.md) · [Latest handover](./docs/BTWN_V1_0_Daily_Handover_2026-11-24.md) · [G01 GO/NO-GO matrix](./docs/BTWN_G01_B54_Go_NoGo_Matrix_20261121.md).
- [Exact pre-update Chinese README](./archive/readme/README_2026-11-24_pre-G4H3E2.md) · [Exact pre-update English README](./archive/readme/README.en_2026-11-24_pre-G4H3E2.md). Historical snapshots are for audit, not current execution instructions.
- **Safety:** Do not silently modify Review/production code or data, enable migration `0009` or G01 draft routes, commit `.env`, credentials, tokens, private content, database files or sensitive raw logs, or deploy/release without separate approval.

**End-of-day checkpoint (24 November 2026): `3G4H3E1_R2_PASS | 3G4H3E2_PENDING | G02_S2_P0_OPEN | V1_NO_GO`.**
