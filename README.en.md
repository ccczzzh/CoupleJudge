<p align="center">
  <img src="./frontend/src/assets/Designer_6_40-50KB.png" alt="BTWN two-hand neon heart logo" width="132" />
</p>

<h1 align="center">之间 · BTWN</h1>
<p align="center"><strong>Understanding matters more than winning.</strong><br/>Helping partners express themselves independently, decide together, and remember the decisions they both genuinely support.</p>
<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

> **Development snapshot: 28 October 2026 (Europe/London).** Step **6.80.60** has passed its local preparation and static-review checks; **Step 6.80.61 has not started**.  
> **Latest full backend regression:** **223/223 tests passed in 49.109 seconds**, `TEST_EXIT_CODE: 0` (28 October 2026).  
> **Release status:** Selected development and real-device flows have been validated. Live MySQL acceptance, a Docker image build, production deployment, mini-program filing, and public release **have not been completed**.  
> **Source-control snapshot:** Exactly **13 backend changes were staged locally** (10 additions, 3 modifications); no local commit, pull, or push had been executed at the last confirmed checkpoint. The local tracking comparison reported `main...origin/main [behind 3]`. A newly compressed PNG was copied into the local frontend assets folder later, but its Git status has not yet been checked.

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
| Recommendations | One persisted keyword-weighted suggestion per eligible decision; safety signals use `safety_support` | Real MySQL concurrency; rule misclassification |
| Outcome and joint confirmation | Explicit outcome report; independent approval/disagreement; stored outcome recoverable via GET | Real-device case where a POST is committed but its response is lost |
| V1 → V2 revision | Original reporter may revise after the partner objects; old feedback archived and current confirmations reset; compare-and-swap (CAS) protects concurrent revisions | MySQL/InnoDB and multi-instance transaction validation |
| Love Bank | Counts a current mutually confirmed decision once; archived revisions do not double-count | Data ownership, export, deletion, unlinking |
| Authorization and privacy | Existing coverage for 401/409, IDOR scenarios, and private-feedback access | Complete pre-release endpoint-by-endpoint audit |
| Decision history | New records follow an application-level UTC convention; legacy `created_at = NULL` is preserved; stable pagination | Preserving original SQLite `rowid` order when migrating to MySQL |

**Real-device evidence is limited:** prior iPhone/Android two-account testing covered revision flows, confirmation moving from 1/2 to 2/2, Love Bank counting, and recovery of an existing GET result after a network interruption. It **does not** establish a production MySQL deployment or a successful end-to-end test of a committed POST whose response was lost.

## 3. Work completed on 27–28 October 2026

### 3.1 Concurrency fixes and cross-database compatibility

1. **Revision race reproduced and fixed:** two simultaneous V1 → V2 HTTP revision requests previously returned **200 + 500** due to a duplicate archival-key integrity error. Database CAS protection now yields **200 + 409**, allowing just one revision to claim the old version.
2. **Persistence validated in isolated SQLite tests:** final revision 2, **one revision-history row**, **two archived feedback rows**, and **zero additional Love Bank entries**. Existing concurrency tests also show **201 + 409** for recommendation generation and first outcome submission.
3. **MySQL-compatible history query:** `backend/app/api/decisions.py` no longer relies on MySQL-unsupported `.nulls_last()`. SQLite uses its `rowid` as a historical tie-breaker; MySQL uses a UUID/case-ID tie-breaker for stable ordering. **UUID order cannot reconstruct historical insertion order**.
4. **User model:** nine previously unbounded `User` string fields use SQLAlchemy dialect-specific `with_variant` types to retain the original SQLite `VARCHAR` metadata while compiling valid MySQL types.
5. **MySQL-specific identifier collation:** four identity/hash fields use `utf8mb4_bin` **only in the MySQL type variant**, leaving SQLite types unchanged: `users.wechat_openid`, `users.invite_code`, `auth_sessions.token_hash`, and `couple_invites.code_hash`.

### 3.2 MySQL and container preparation — Step 6.80.60

- **Static ORM DDL compilation:** all **11 tables** and **2 indexes** compiled for the target MySQL dialect; identifier-collation checks passed **4/4**. **This was not a live MySQL schema installation.**
- **Deployment skeleton added locally:** `backend/requirements-mysql.txt` (`PyMySQL`, `cryptography`), `backend/Dockerfile` (Python 3.13 slim, non-root application user), `backend/.dockerignore`, and `backend/.env.example`. Static file review passed; **no Docker image has been built**.
- **Independent migration skeleton:** `backend/alembic-mysql.ini` and `backend/migrations_mysql/` contain `env.py`, `target_guard.py`, `README.md`, and `versions/.gitkeep`. The existing SQLite Alembic history remains separate.
- **Fail-closed migration lock:** `backend/migrations_mysql/env.py` intentionally raises `RuntimeError` before performing any migration operation. An Alembic `current` invocation was verified to trigger this lock. **There are no executable MySQL migration versions, and MySQL migrations must not be enabled without a separate design and explicit approval.**
- **Offline target validation:** `target_guard.py` checks the URL format, selected MySQL driver, explicit host, expected database name, and `utf8mb4` charset without establishing a connection. Its permanent test file, `backend/tests/test_mysql_target_guard.py`, passed **7/7**; validation alone does not authorize migrations.
- **Full local backend regression:** **223/223 OK in 49.109 seconds**, exit code `0` on **28 October 2026**, incorporating the seven new guard tests into the previous set of 216. A Starlette/httpx deprecation warning was nonfatal. The suite is **not** a live MySQL/InnoDB or cloud acceptance test.

### 3.3 Brand assets and newly compressed icon

- A compressed **384 × 384 PNG**, named `Designer_6_40-50KB.png`, was created at **49,723 bytes (~48.6 KiB)** and, according to the user's Windows Explorer screenshot, copied into `frontend/src/assets/`.
- The remote repository already contained `frontend/src/assets/Designer (6).png` (the larger original), `CoupleJudge_50KB.png`, and `couplejudge-logo.png`. The new compressed file's **staging, commit, push, and actual frontend usage have not been verified**.
- This README deliberately **keeps the existing `Designer (6).png` image reference** so that its header works against the currently confirmed remote repository. Switch the image path to `Designer_6_40-50KB.png` only after committing the new asset and checking its appearance in GitHub and the mini program.

## 4. Technical architecture and data protection

| Layer | Technology / status |
|---|---|
| Mini-program frontend | **Taro 4**, React, TypeScript, WeChat Developer Tools; edit source in `frontend/src/` |
| API/backend | **Python 3.13**, FastAPI, SQLAlchemy ORM, Alembic, bearer-token application sessions |
| Development database | **SQLite**, `backend/instance/couplejudge_dev.sqlite3`; contains retained development data—**do not reset, overwrite, or casually migrate** |
| Production candidate | WeChat Cloud Hosting custom FastAPI container + Serverless **MySQL 8.0**; **no production resource has been provisioned** |
| Local OS/project root | Windows PowerShell; `E:\Code\Unity Hub\Code\CoupleJudge` |
| Source repository | Private GitHub `ccczzzh/CoupleJudge`; local `main` was three known logo/README commits behind its `origin/main` tracking ref |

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

## 6. Git state and commit safety

At the last confirmed checkpoint on **28 October 2026**, the user's `git diff --cached --name-status` listed **exactly 13 staged backend changes (10 added, 3 modified)**:

```text
A  backend/.dockerignore
A  backend/.env.example
A  backend/Dockerfile
A  backend/alembic-mysql.ini
M  backend/app/models/auth_session.py
M  backend/app/models/couple_invite.py
M  backend/app/models/user.py
A  backend/migrations_mysql/README.md
A  backend/migrations_mysql/env.py
A  backend/migrations_mysql/target_guard.py
A  backend/migrations_mysql/versions/.gitkeep
A  backend/requirements-mysql.txt
A  backend/tests/test_mysql_target_guard.py
```

- The proposed final `git diff --cached --check` was **not** run before the session ended.
- **No Git commit, pull, or push was observed** after this checkpoint. The local `origin/main` tracking ref was **three commits ahead**, involving logo image additions and the root README: `109dd36`, `9c3e38a`, and `b36a60f`. Refresh that status when work resumes.
- The newly copied compressed PNG arrived **after** the 13-file staging check; **do not count it among those 13 staged files**. This English README and the latest Chinese handover documents were generated separately and likewise must not be assumed committed.
- Never commit `.env` files, WeChat AppSecrets, bearer tokens, private couple information, `backend/instance/`, SQLite/WAL/SHM databases or backups, `.venv/`, compiled frontend files, or sensitive logs. Avoid `git reset --hard`, unreviewed merges/pulls, and unauthorized pushes.

## 7. WeChat filing, deployment and release gates

- The mini-program's **name, profile icon, description, and main Tools → Memo category** previously passed their respective profile/category reviews. The AppID was compared against local project configuration.
- **Mainland China mini-program filing (备案) is still pending.** Earlier processing was blocked by the absence of acceptable Chinese ID document photographs. Profile approval **is not** filing or public-release approval.
- No confirmed **live MySQL** acceptance, **Docker build**, **WeChat Cloud Hosting deployment**, or production-resource creation has occurred.
- Before a public launch, verify MySQL transactions and migrations, historical row-order preservation, image/container startup, backup and restore, secrets, HTTPS or supported cloud-call routing, logging/redaction and rate limits, account deletion/unlinking and data access, privacy requirements, lost-response POST recovery, and end-to-end dual-device acceptance.

## 8. Resume development — Step 6.80.60

**Continue at Step 6.80.60; do not skip to 6.80.61.** The working method is **one PowerShell command per step → inspect the user's output → proceed only after verification**.

Start with a read-only status check (the compressed icon and documentation may add new untracked files):

```powershell
git -C "E:\Code\Unity Hub\Code\CoupleJudge" status --short --branch --untracked-files=all
```

Then verify the existing 13-file staged diff with `git diff --cached --check` before an **explicitly approved local commit**. Decide separately whether to add the compressed icon and new documentation, then separately coordinate the three logo commits from `origin/main` and any eventual push. **Keep the MySQL Alembic execution lock active** and do not touch the real development SQLite database or create cloud resources without a specific plan and approval.

**Related documents:** [Chinese README](./README.md) · [TODO list](./TODOLIST.md) · [28 October development handover](./docs/CoupleJudge_DEV_HANDOFF_20261028.md) · [27 October handover archive](./docs/CoupleJudge_DEV_HANDOFF_20261027.md).
