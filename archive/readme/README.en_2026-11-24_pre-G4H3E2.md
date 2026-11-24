<p align="center">
  <img src="./frontend/src/assets/Designer_6_40-50KB.png" alt="BTWN two-hand neon heart logo" width="132" />
</p>

<h1 align="center">之间 · BTWN</h1>
<p align="center"><strong>Understanding matters more than winning.</strong><br/>Helping partners express themselves independently, decide together, and remember the decisions they both genuinely support.</p>
<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

> **Snapshot: 29 October 2026 (Europe/London), Step 6.80.60. Step 6.80.61 has not started.**
> Local Docker and scoped MySQL 8.0.46 checks passed. Production migration, deployment and public release remain incomplete.
> Latest full backend regression remains **223/223 OK, 49.109s, 28 October**; today's checks are not a full MySQL regression run.
> Before this documentation edit: clean `main`, HEAD `f50a6b5`, matching the local `origin/main` tracking reference. No new fetch, commit or push was performed.

## 1. What BTWN is — and what it is not

- **Product:** 之间 · BTWN. **Chinese slogan:** 让理解比输赢更重要 (*Understanding matters more than winning*). The historical code/repository name remains `CoupleJudge`; the private GitHub repository is [`ccczzzh/CoupleJudge`](https://github.com/ccczzzh/CoupleJudge).
- BTWN supports **low-risk, everyday decisions between partners**. Each partner can present a proposal and rationale independently; a rule-based, keyword-weighted random recommendation helps start a discussion. The partners—not the system—make and confirm the final choice.
- A decision with `status = completed` only means someone **reported an outcome**. `mutually_confirmed = true` requires both partners' confirmations with no outstanding disagreement. Only the mutually confirmed current outcome contributes once to the **Love Bank**.
- Partner **A/B** labels indicate membership roles, not gender, who was correct, or who initiated the decision. Individual satisfaction scores and private feedback are not disclosed to the other partner or used to weight recommendations.
- Potential coercion, threats, and other safety signals should be routed to `safety_support` instead of an ordinary playful draw. The current keyword/rule detection is limited and can produce both false positives and false negatives; it is not professional safety assessment.
- **Not V1.0 features:** Cat Court, optional playful challenges, Couple Space, Plus subscriptions, lifetime purchase, anniversaries, and photo walls remain future product concepts. Do not describe them as implemented or launched.

## 2. Current functionality and acceptance boundaries

| Area | Implemented behavior / evidence | Outstanding limitations |
|---|---|---|
| WeChat login and couple binding | Two real WeChat test accounts previously completed login and binding; session revocation has regression coverage | Production secret handling, account deletion, unlinking, session edge cases |
| Decision invitations and proposals | Accept/decline invitations; independent proposals and reasons; quick and structured constraints | Weak-network transitions, input extremes, removing constraints |
| Recommendations | One persisted keyword-weighted suggestion per eligible decision; safety signals use `safety_support` | Multi-instance concurrency; rule misclassification |
| Outcome and joint confirmation | Explicit outcome report; independent approval/disagreement; stored outcome recoverable via GET | Real-device case where a POST is committed but its response is lost |
| V1 → V2 revision | Original reporter may revise after the partner objects; old feedback archived and current confirmations reset; compare-and-swap (CAS) protects concurrent revisions | Local InnoDB races passed; multi-instance validation remains |
| Love Bank | Counts a current mutually confirmed decision once; archived revisions do not double-count | Data ownership, export, deletion, unlinking |
| Authorization and privacy | Existing coverage for 401/409, IDOR scenarios, and private-feedback access | Complete pre-release endpoint-by-endpoint audit |
| Decision history | New records follow an application-level UTC convention; legacy `created_at = NULL` is preserved; stable pagination | Preserving original SQLite `rowid` order when migrating to MySQL |

**Real-device evidence is limited:** prior iPhone/Android two-account testing covered revision flows, confirmation moving from 1/2 to 2/2, Love Bank counting, and recovery of an existing GET result after a network interruption. It **does not** establish a production MySQL deployment or a successful end-to-end test of a committed POST whose response was lost.

## Evidence added on 29 October

- Docker image build, non-root configuration, dependency consistency/imports and application import passed. `/health` returned HTTP 200 through TestClient; real Uvicorn network serving has not been accepted.
- PyMySQL and the application's SQLAlchemy session connected to isolated MySQL **8.0.46**. ORM creation produced **11 InnoDB tables**; all four identity/hash fields had the intended `utf8mb4_bin` collation.
- Three MySQL HTTP races passed: recommendation **201+409**, first outcome **201+409**, revision **200+409**. Revision persisted version 2, one history row, two archives and zero Love Bank rows. The standalone runner actually ran 1+2 tests successfully.
- A logical dump was restored into a separate database in the same instance. Stable schema/data exports had matching SHA-256 hashes, and application ORM reads matched expected counts. This is not durable backup or disaster recovery.
- Sample constraint checks passed for user identifiers, auth-session token/FK/expiry, couple FKs/status/score, invitation hash/status/FKs, decision status/score/choice/repeat/FKs, and the outcome-review composite primary key. Every constraint probe rolled back and checked the affected tables were empty.
- The FK listing contains 21 field references, not 21 completed negative tests. Detailed sample values and limits are in the latest handover.
- No application code, real SQLite data or Alembic lock was changed. No deployment or Git commit/push occurred in this session. Only documentation is now being updated.

## Designed and implemented versus still to design

| Area | Established design / implementation | Remaining design or acceptance |
|---|---|---|
| Product semantics | Independent proposals; one persisted suggestion; A/B are membership labels; reporting differs from mutual confirmation | Weak-network and edge-case UX, release review |
| Revision and Love Bank | Versioned reporter correction after disagreement, CAS, archived reviews, reset confirmations, count once | Multi-process failures, deadlocks, safe retries and lost responses |
| Privacy and safety | Private feedback excluded from recommendation weights; safety_support; existing authorization regressions | Account deletion/unlinking, ownership, export/retention/deletion, endpoint audit and platform privacy configuration |
| Database compatibility | Dialect-specific types and identifier collation; offline target guard | Preserve SQLite rowid history in a stable mapping, never invent timestamps or treat UUID order as history |
| Migration | Independent MySQL Alembic skeleton with active execution lock | No migration versions: design initial/incremental chain, approvals, recovery and reconciliation; create_all is only test setup |
| Hosting | Non-root Python container; WeChat Cloud Hosting + Serverless MySQL 8.0 is the current candidate | Region/platform eligibility, credentials, networking, budgets, observability and production capacity |
| Recovery | Historical isolated SQLite restore and today's same-instance MySQL logical restore | Durable encrypted backups, retention, separate-instance restore and measured RPO/RTO |
| V2 ideas | Cat Court, challenges, Couple Space, photos and monetization concepts | Separate product/privacy/storage/payment design; excluded from V1 estimates |

The older production architecture plan mentioning PostgreSQL is a historical candidate, not a current execution instruction. No production architecture has been approved for launch. Current platform and legal requirements still need verification before implementation.

## Progress and remaining effort

**Subjective V1.0 completion: approximately 80–83% (working midpoint 82%).** This retains the conversation's earlier estimate; individual constraint probes do not increase it mechanically. It is not test coverage, elapsed-effort accounting, or launch readiness. There is no complete time ledger.

Assume one developer familiar with this project, AI assistance, unchanged V1 scope and no major architectural rework. Estimates include design, implementation, debugging and verification:

| Remaining work package | Engineering hours |
|---|---:|
| Repeatable tests, remaining constraints and compatibility regression | 8–14 |
| Independent migrations, preserved historical ordering and rehearsal | 14–24 |
| Container runtime and cloud test environment, secrets and network | 12–20 |
| Multi-instance reliability, durable recovery, monitoring and rollback | 12–20 |
| Privacy and account lifecycle, export/deletion and access checks | 16–28 |
| Frontend, lost POST responses and two-device acceptance | 10–18 |
| Release preparation, defect fixes, final regression and documentation | 10–16 |
| **Subtotal** | **82–140** |
| Risk allowance | 20–35 |
| **Planning total** | **102–175 (approximately 100–175)** |

At 3 productive hours/day this is about 34–59 development days; at 6 hours/day, 17–30. Filing/review queues, user-supplied documents, provisioning waits and external legal review are excluded and may extend calendar time. New features or unknown defects may exceed this range. Re-estimate after migration design and the first cloud trial; do not infer hours from the completion percentage.

## Release gates and next session

- Profile/category approval is historical evidence, not filing or release approval. Earlier filing was missing acceptable ID photographs; the platform account was not rechecked today.
- Production migration, cloud resources, minimum-privilege credentials, real network service, persistent recovery, privacy lifecycle and final dual-device/lost-response tests remain open.
- The standalone PowerShell runner is outside the repository at `C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\verify-btwn-mysql.ps1`. It adapts existing SQLite test setup in memory and runs three MySQL races; manual recovery/constraint probes are not yet integrated. Runtime image tags may change between runs; align the image and mounted tests before reuse.
- Original `btwn-mysql-test` was last observed running with isolated networking and tmpfs data. Restart/shutdown may lose the databases. Do not treat container-local dumps as long-term backups.
- Next unfinished small check: outcome-review confirmation/score/repeat constraints and its two FKs; only its composite key has been checked. Prefer consolidating probes into repeatable tests before expanding further.
- Keep the real SQLite database and MySQL Alembic execution lock intact. No automatic commits, pushes, migrations or paid cloud resources. Today's work is finished; resume only when requested, one PowerShell command at a time.

First read-only command next session:

```powershell
git -C "E:\Code\Unity Hub\Code\CoupleJudge" status --short --branch --untracked-files=all
```

The original 13 backend changes were previously verified in `fa66d8d`; do not repeat that commit procedure. Never commit secrets, private data, database files/backups or raw logs. The compressed README icon is tracked; actual mini-program use still needs checking.

[TODO list](./TODOLIST.md) · [Latest handover and detailed evidence](./docs/ss/CoupleJudge_DEV_HANDOFF_20261029.md) · [Historical 28 October handover](./docs/ss/CoupleJudge_DEV_HANDOFF_20261028.md)

## 4. Technical architecture and data protection

| Layer | Technology / status |
|---|---|
| Mini-program frontend | **Taro 4**, React, TypeScript, WeChat Developer Tools; edit source in `frontend/src/` |
| API/backend | **Python 3.13**, FastAPI, SQLAlchemy ORM, Alembic, bearer-token application sessions |
| Development database | **SQLite**, `backend/instance/couplejudge_dev.sqlite3`; contains retained development data—**do not reset, overwrite, or casually migrate** |
| Production candidate | WeChat Cloud Hosting custom FastAPI container + Serverless **MySQL 8.0**; **no production resource has been provisioned** |
| Local OS/project root | Windows PowerShell; `E:\Code\Unity Hub\Code\CoupleJudge` |
| Source repository | Private GitHub `ccczzzh/CoupleJudge`; pre-edit branch `main`, HEAD `f50a6b5`; no new fetch |

### Backups

On **26 October 2026**, the SQLite backup API was used to create a snapshot **outside the repository** under `CoupleJudge_local_archive/database_backups/`. An isolated restore outside the repository was checked for integrity, foreign keys, and row counts. The **historical** snapshot contained **12 tables, 74 rows, and a 167,936-byte database file**. These figures are *not* live statistics for 28 October. MySQL production backup and recovery require their **own** design and restore test.

### Local development

Start the backend from the project root:

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

Start the mini-program compiler in a separate terminal:

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

Open `frontend` in WeChat Developer Tools (the project configuration points to the compiled `dist/` directory). **Do not hand-edit `frontend/dist/`**. Keep local development `.env` files and application credentials out of Git.

For backend regression tests, use the established **isolated test setup**, never the retained development database. The last accepted full run used a guard against a configured `COUPLEJUDGE_DATABASE_URL` and a temporary `COUPLEJUDGE_MIGRATION_SQLITE_PATH`, then executed:

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\backend"
& "..\.venv\Scripts\python.exe" -m unittest discover -s tests -p "test_*.py"
```

Do not run the test command against a configured real database. The latest accepted suite result was **223 tests, OK, 49.109 seconds**.

## 5. API overview (`/api/v1`)

| Method | Route | Purpose |
|---|---|---|
| POST | `/auth/wechat/login` | WeChat sign-in and application session |
| POST | `/auth/logout` | Revoke current token |
| GET | `/couples/me` | Resolve current couple and partner role |
| GET / POST | `/decisions` | List or create decisions |
| PATCH | `/decisions/{case_id}/proposal` | Submit one's own proposal |
| GET / POST | `/decisions/{case_id}/recommendation` | Retrieve or generate the one stored recommendation |
| GET / POST | `/decisions/{case_id}/outcome` | Retrieve or report the final outcome |
| POST | `/decisions/{case_id}/outcome/confirmation` | Independently confirm or dispute |
| POST | `/decisions/{case_id}/outcome/revision` | Version-checked outcome revision |
| GET | `/decisions/{case_id}/outcome/reviews` | Private feedback / aggregate review state |
| POST | `/decisions/{case_id}/outcome/feedback` | Save one's own feedback |
| GET | `/couples/{couple_id}/love-bank` | Joint Love Bank count |

This table summarizes known routes; **the latest local code and generated OpenAPI specification** are authoritative for exact signatures and payloads.
