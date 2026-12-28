<p align="center">
  <img src="./frontend/src/assets/Designer_6_40-50KB.png" alt="BTWN two-heart logo" width="132" />
</p>

<h1 align="center">之间 · BTWN</h1>
<p align="center"><strong>Understanding matters more than winning.</strong><br/>Helping partners express themselves independently, decide together, and remember decisions they both genuinely support.</p>
<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

> **Development snapshot: 28 November 2026 (Europe/London) — in development; not released.**  
> **Current task: `RECOVERY-R1.2-D6.1-A-R2` — prepared; no successful backup execution evidence yet.**  
> **Release gates: `V1_NO_GO | G02_S2_P0_OPEN | F5C2_READ_TIMING_RISK_OPEN`.**  
> A new isolated MySQL environment exists; credential-remediation design has bounded approval; backup and isolated restore are not accepted. Canonical status: [master TODO](./TODOLIST.md) · [latest handover](./docs/BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md).

> **30 November recovery update:** all existing containers were found stopped. Current action: read-only RESUME-04A.1-D2 label inspection diagnostics; logical backup remains blocked. See the [master TODO](./TODOLIST.md) and [Lessons Learned & Error Register](./docs/LESSONS_LEARNED.md) for live task status; the 28 November snapshot below remains historical.

> **iPhone App Development (future native iOS planning):** [Documentation hub](iPhone%20App%20Development/README.md) · implementation not authorized; no change to the WeChat V1 release gates.

## 1. Product vision and principles

> **Remaining release effort and updates:** [RELEASE_EFFORT_ESTIMATE.md](RELEASE_EFFORT_ESTIMATE.md). Forecast only; the master TODO and acceptance evidence remain authoritative.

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

## 3. Current progress and evidence — 28 November 2026

| Dimension | Status and definition |
|---|---|
| Overall V1.0 engineering | Historical estimate ~86%; not recalculated and not current release readiness |
| Core F01–F12 | Historical estimate ~93%; not recalculated |
| E5D sub-stages | 5/7 (71.4%, equal-weight bounded acceptance count); no overall gate |
| RECOVERY-R1 | 1/7 formal stages; only R1.1 has bounded approval; not whole-project completion |
| Release status | **NO-GO:** database recovery, privacy/security and other P0 gates remain open |
| Next action | **D6.1-A-R2** corrected logical backup, PREPARED / NOT_VERIFIED |

Historical percentages do not increase automatically with additional tests or diagnostics. Distinguish executed tests, user reports, static reviews, committed source and unexecuted plans.

### 3.1 B4/B5 business and authorization evidence (historical, bounded)

| Stage | Recorded result |
|---|---|
| B4 U01–U13 / B5.1 | 13/13 bounded integration; baseline A/B/C PASS |
| E5C database/access | DB core 29/29, core GET 6/6, extended A/B 36/36 PASS; UI 8/8 user-reported; bounded gate |
| E5D.1–3 rebinding | Pre-baseline PASS; UI 10/10 user-reported; DB first 26/27 FAIL, R2 27/27 PASS |
| E5D.4 | A/B GET 42/42, post-test 27/27 and evidence freeze PASS |
| E5D.5 | Mock 14/14, static 6/6, UI 16/16, storage 2/2; bounded PASS |
| E5D.6A / E5D.6B | First pre-case baseline failed on 28 November at inherited R2 ownership/private routes; DB witnesses 0; 6A BLOCKED, 6B not authorized |

The old B5 MySQL datadir used tmpfs and was reinitialized after restart; inspection found zero business tables. No validated old database backup was found in the scanned scope. Historical evidence neither proves the old business data survived nor replaces regression testing in the new environment.

### 3.2 Database recovery and asset protection (current workstream)

| Stage | Progress and acceptance scope |
|---|---|
| R0 | Bounded PASS: restore verified for 259,377 files and 33,426 directories; 61/61 scripts protected (9 reviewed, 52 pending review); independent checkpoint 9/9 and incremental restore 6/6 |
| R1.1 | Bounded PASS: 140/140 source files, 9/9 migration chain, 8/8 dependencies, 14/14 historical containers, 98/98 fields |
| R1.2-C | 15/15 PASS: MySQL 8.0.46, named volume, internal network, no published ports, root@localhost, empty business schema |
| R1.2-D4 | Supplementary evidence collected: 3/3 ownership labels, foreign-key checks 1/1; eight classified startup warnings, zero errors; environment-variable credential deviation remains |
| R1.2-D5 | Bounded PASS: client compatibility, passwordless root denial (1045), exclusive volume reference and static Entrypoint review; actual secret-free startup not verified |
| D6.1-A / D1 | Independent USB F drive, NTFS ACL and write/read PASS; first dump failed with exit 7, zero-byte SQL; D1 confirmed unsupported mysqldump --connect-timeout; corrected full option parsing PASS |
| **D6.1-A-R2** | **Prepared, not execution-verified**; backup manifest, SHA256 and source-state recheck outstanding |
| D6.1-B | Authorized after A-R2 passes; isolated restore environment not yet created |
| D6.2–D7 / R1.2-GATE | Replacement, password rotation and security regression not authorized; formal R1.2 gate BLOCKED |
| R1.3–R1.7 | Migration, persistence testing, formal backup/restore, security regression and new business baseline await separate approval |

**Daily closeout: INCOMPLETE.** R0 file/Git protection was verified; R1 script checkpoint, incremental backup and actual database restore remain outstanding. See the [latest handover](./docs/BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md).

### 3.3 Historical ASGI protected GET versus unlink evidence (24 November snapshot)

The historical investigation concerned a private `GET /api/v1/couples/me` that was authenticated and rendered but might still deliver stale shared data while an unlink or logout occurs during ASGI response transmission. The following results concern specific test cases using isolated **MySQL 8.0.46**, synthetic users and an ASGI test sender:

| Candidate / checkpoint | Observed result | Consequence |
|---|---|---|
| V1 / `3G-4H-2C1, 2C2` | **6 functional and 7 concurrency cases PASS** | `2D` subsequently **reproduced ASGI event-loop blocking** from synchronous SQLAlchemy in an async path |
| V2 / `3G-4H-3B-R2` | Real MySQL lock wait **1.313 s**; maximum event-loop heartbeat gap **0.034 s** | Worker bridge avoided the V1 blocking symptom in this one controlled test |
| V2 / `3G-4H-3C1, 3C2` | 6/6 functional PASS; **`CANCEL_START` lock cleanup FAIL** | V2 is not safe to integrate as-is |
| V3 / `3G-4H-3D1–3D3` | **7/7 concurrency and 7/7 independent lock reacquisitions, 6/6 functional, and cancellation while waiting on a MySQL lock PASS** | Demonstrates cleanup only under tested cancellation conditions |
| V3 / `3G-4H-3D4` | **SECURITY FAIL:** downstream body task remained pending after timeout; after unlink committed, an old private body was forwarded | V3 cannot be used as-is |
| **V4 / `3G-4H-3E1-R2`** | **PASS:** send task finished on timeout, MySQL locks were released, unlink committed, and no late private response body was observed | **Only** the bounded case with a cancellation-cooperative send was validated |
| **V4 / `3G-4H-3E2`** | **PENDING** | Not rerun as of this historical snapshot; not a current task status |

Earlier bounded evidence includes a **21-case real-MySQL regression batch**, lock-order experiments and test-only G01/F02/terminal-replay entry points. These test counts must not be added together as a percentage of system completion. **Real client disconnects, cancellation-resistant send tasks, thread/connection pool exhaustion, multi-worker deployment, all 11 protected GETs and 9 write categories were not accepted in this snapshot.** Consult the master TODO and subsequent evidence for current scope.

### 3.4 Outstanding release gates

1. **`G02_S2_P0_OPEN` / `F5C2_READ_TIMING_RISK_OPEN`:** Complete ASGI response-lifecycle safeguards, slow-client behavior and bounded lock ownership have not been integrated. ASGI send completion is **not** inherently atomic with database commit or actual client receipt.
2. **G01 / `3G-4G-3`:** A unified HTTP path for initial unlink and authenticated terminal idempotent replay, including revocation/rebinding races, still requires final integration and acceptance; subsequent bounded candidate and device evidence is recorded separately. Migration `0009` remains intentionally disabled; draft unlink routes remain unregistered.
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
| Historical isolated concurrency testing | Python 3.11, disposable **MySQL 8.0.46**, Windows PowerShell 5.1 and temporary Stage copies |
| Current recovery database | MySQL **8.0.46**, Docker named volume, separate internal network; zero business tables; backup, isolated restore, migrations and runtime integration not yet accepted |
| Hosting candidate | WeChat Cloud Hosting with FastAPI and Serverless MySQL 8.0; **not authorized or accepted for production** |
| Private source repo | `ccczzzh/CoupleJudge`, maintained documentation on `main` |

### Start local development (general instructions, not the current recovery procedure)

**Routine startup is paused during recovery; follow the gates in section 6 first.**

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

Open the `frontend` project in WeChat Developer Tools. **Only run backend tests against a verified, isolated test environment**; never run reset or migration commands against retained development or production data. The historically documented full backend regression was **223/223 OK on 28 October 2026**. That dated result must **not** be relabelled as a fresh full-suite run on 28 November.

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

## 6. First action next session (29 November 2026)

**Start with RECOVERY-R1.2-D6.1-A-R2.** Read the latest handover and master TODO, verify the Docker context, source database identity and F drive read-only, then check the five expected R2 output files.

- If an R2 final report exists, verify its status and hashes; do not rerun.
- If partial outputs or a failure report exist, preserve them and perform targeted resume diagnostics without overwriting.
- If all five outputs are absent, verify actual mysqldump 8.0.46 and the complete corrected argument set, then run the prepared seven-step backup script. Do not repeat D1 or use the zero-byte historical failed dump as a backup.
- Only after A-R2 passes, perform D6.1-B isolated restore using a distinct container, volume and network; verify the business schema, configuration and account grants. Do not blindly overwrite the target mysql system tables.
- D6.2–D7, R1.3 and business writes remain unauthorized.

**Do not stop/restart Docker Desktop or historical database containers, run migrations, replace the source container or rotate passwords.** See the [28 November EOD handover](./docs/BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md) for exact execution boundaries and evidence.

## 7. Documentation, workflow standards and archives

- [Lessons Learned & Error Register](./docs/LESSONS_LEARNED.md): record every failure, confirmed cause, fix, actual retest and prevention; do not close an issue on speculation. 

- [Master TODO](./TODOLIST.md) · [Latest handover](./docs/BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md) · [GO/NO-GO matrix](./docs/BTWN_G01_B54_Go_NoGo_Matrix_20261121.md) · [Persistent MySQL design v1.1](./docs/BTWN_Recovery_R1_Persistent_MySQL_Design_v1.1.md).
- [CJ-STD-001 development storage and closeout standard](./docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md): one master TODO, daily handover and exact historical archive, reviewed Git checkpoint, independent backup and actual restore verification.
- [Reusable asset repository](https://github.com/ccczzzh/Reusable-tools-and-code-files): RA-001–036 are candidates; deduplicate, sanitize and independently test under RDC-STD-001/002/003 before admission. Review and upload remain incomplete.
- [Handover archive](./archive/handover/README.md) · [TODO archive](./archive/todolist/README.md) · [README archive](./archive/readme/README.md) · [Exact pre-update Chinese README](./archive/readme/README_2026-11-28_pre-recovery-EOD-refresh.md) · [English README](./archive/readme/README.en_2026-11-28_pre-recovery-EOD-refresh.md).
- **Safety:** No unapproved modifications to Review, business candidates, production data or historical containers; no unlocking migration `0009`, enabling unapproved G01 draft routes, committing credentials, tokens, private content, SQL or sensitive logs, or deploying/releasing.

**As of 28 November 2026: `D6_1_A_R2_PREPARED_NOT_VERIFIED | DAILY_CLOSEOUT_INCOMPLETE | R1_2_FORMAL_GATE_BLOCKED | G02_S2_P0_OPEN | F5C2_READ_TIMING_RISK_OPEN | V1_NO_GO`.**

**Task record routing (2026-12-12):** [Main TODO](./TODOLIST.md) tracks P0 only. [Deferred Development](./DEFERRED_DEVELOPMENT.md) is the sole maintained list for non-P0 items; no automatic implementation authority.
