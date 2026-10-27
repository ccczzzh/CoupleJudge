<p align="center">
  <img src="./frontend/src/assets/couplejudge-logo.png" alt="BTWN two-heart logo" width="132" />
</p>

<h1 align="center">之间 · BTWN</h1>
<p align="center"><strong>Understanding matters more than winning.</strong><br/>A WeChat mini program for independent expression, shared decisions, and genuinely mutual confirmation.</p>
<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

> **Development snapshot: 27 October 2026 (Europe/London). Active workstream: Step 6.80.60; local fixes and regression checks accepted, production migration pending.**  
> **Latest backend suite: 216/216 OK in 48.943 seconds (27 Oct, after final SQLAlchemy type-variant corrections).**  
> Two real WeChat accounts have completed important development acceptance flows. **The mini program is not publicly launched.** Local Git changes are not confirmed committed or pushed.

## 1. Purpose, brand, and trust boundaries

- Product name: **之间 · BTWN**. Chinese slogan: **让理解比输赢更重要** (“Understanding matters more than winning”). The private code repository and directory remain `ccczzzh/CoupleJudge` / `CoupleJudge` for continuity.
- Built for **low-risk** everyday decisions between partners. Each person independently submits a proposal and rationale; the system stores one discussion aid; partners choose and confirm outcomes themselves.
- A persisted `completed` outcome **is not mutual consent**. Only two valid confirmations and zero disputes produce `mutually_confirmed=true`, after which the outcome counts towards the Love Bank.
- Partner A/B identifies linked membership, **not** gender, correctness, or initiative. Private individual ratings are not revealed to the other partner or used to weight draws.
- Safety/risk signals must go through `safety_support` instead of a playful lottery; keyword detection is fallible and is not professional safety triage.
- Cat Court, optional challenges, subscriptions, Lifetime purchase, Couple Space, photo walls, and anniversaries are **ideas for later versions, not implemented or paid features**. Keep existing product-roadmap documents unless deliberately updated.

## 2. Implemented behavior and limitations

| Area | Verified behavior | Outstanding work |
|---|---|---|
| Sign-in & binding | Two WeChat test accounts; session revocation and role resolution | Production secret handling, deletion, unlinking |
| Decisions | Invitations, independent proposals, quick/structured conditions | Background polling, input edge cases |
| Recommendations | One persisted keyword-weighted suggestion; safety routing | Production DB/multi-instance validation |
| Outcomes | Explicit reporting, per-partner confirmation/dispute; persisted GET retrieval | True lost-response POST test |
| Revision history | V1→V2 correction restricted to original reporter following partner dispute; old reviews archived and current confirmations reset | Production MySQL race/rollback tests |
| Love Bank | Counts mutually confirmed cases once; previous live-device A=0, B=4, total 4 | Data export/deletion/unlink policy |
| Access control | Prior isolated IDOR/private-feedback/401/409 tests | Endpoint-by-endpoint review in production |
| History ordering | UTC timestamps for new records, NULL legacy timestamps left untouched | Migration of old SQLite rowid insertion order |

Development real-device checks already covered revisions and 1/2→2/2 mutual confirmation. Offline/online **GET recovery**, not genuine interrupted POST completion, was observed.

## 3. Work completed on 27 October 2026

1. Reproduced a real revision race on isolated file-backed SQLite: two same-actor requests attempting V1→V2 yielded **HTTP 200 + 500**. Diagnostic mode showed an `IntegrityError` on `outcome_review_archives`' composite primary key.
2. Added a database-level **compare-and-swap (CAS)** in `backend/app/services/outcome_revisions.py`. A stale revision loses the claim and is reported as HTTP **409**, preserving one transactional archive/reset/revision operation. Repaired the UTF-8 Chinese conflict message.
3. Added permanent `backend/tests/test_http_concurrency_revision.py` to force two concurrent HTTP requests using isolated sessions/temporary SQLite. Observed **200 + 409**, revision 2, one revision-history row, two archived reviews and zero new Love Bank records.
4. Reconfirmed older concurrent recommendation and initial-outcome tests: **201 + 409** for each.
5. Replaced unsupported MySQL `DESC NULLS LAST` in `backend/app/api/decisions.py` with portable `DESC`; SQLite retains `rowid DESC` for legacy NULL timestamps and MySQL compiles with `case_id DESC` as a stable tie breaker, **not a creation timestamp**.
6. Made nine unbounded `User` string columns MySQL-compatible using dialect-specific SQLAlchemy `with_variant` declarations. SQLite retains legacy `VARCHAR` metadata so old Alembic baseline checks are not invalidated. An intermediate edit caused 11 regression failures; final variant changes fixed those failures.
7. **Final full backend regression:** `Ran 216 tests in 48.943s` → `OK` (27 October 2026, after final corrections). A previous MySQL DDL static compilation passed **11 tables and 2 indexes** prior to the last type-variant edits; full final-schema compilation should still be rerun.

Last observed local Git working tree:

```text
 M backend/app/api/decisions.py
 M backend/app/models/user.py
 M backend/app/services/outcome_revisions.py
?? backend/tests/test_http_concurrency_revision.py
```

No commit or push was confirmed.

## 4. Architecture and development data

| Component | Technology |
|---|---|
| Frontend | Taro 4 / React / TypeScript, WeChat Developer Tools |
| API | Python FastAPI, SQLAlchemy, Alembic, opaque bearer sessions |
| Development DB | SQLite: `backend/instance/couplejudge_dev.sqlite3` — contains retained development data; **never casually overwrite, delete or migrate** |
| Production candidate | WeChat Cloud Hosting for a FastAPI container + WeChat Serverless MySQL 8.0; **not provisioned or tested yet** |
| Repository | Private `ccczzzh/CoupleJudge`; Windows root `E:\Code\Unity Hub\Code\CoupleJudge` |

A SQLite backup and isolated restore were previously performed on 26 October in **directories outside the repository** (`CoupleJudge_local_archive/database_backups/` and `database_restore_tests/`). The 26 October snapshot had 12 tables, 74 rows and a 167,936-byte SQLite file. These figures are historical; they are not live current-state claims. MySQL backup/restore must be independently designed and tested.

### Development commands

```powershell
# Backend, from project root
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"

# Frontend, separate terminal
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp

# Full backend regression, from backend directory
cd "E:\Code\Unity Hub\Code\CoupleJudge\backend"
& "..\.venv\Scripts\python.exe" -m unittest discover -s tests -q
```

The frontend source is `frontend/src/`; don't hand-edit generated `frontend/dist/`. Frontend development `.env` is private and must stay uncommitted. The Starlette/httpx deprecation warning is currently nonfatal technical debt.

## 5. API overview (`/api/v1` prefix)

| Method | Path | Description |
|---|---|---|
| POST | `/auth/wechat/login` | WeChat sign-in |
| POST | `/auth/logout` | Token revocation |
| GET | `/couples/me` | Current couple identity |
| GET/POST | `/decisions` | List/create decisions |
| PATCH | `/decisions/{case_id}/proposal` | Submit own proposal |
| GET/POST | `/decisions/{case_id}/recommendation` | Fetch/create stored suggestion |
| GET/POST | `/decisions/{case_id}/outcome` | Fetch/submit reported outcome |
| POST | `/decisions/{case_id}/outcome/confirmation` | Confirm or dispute |
| POST | `/decisions/{case_id}/outcome/revision` | Version-checked correction |
| GET | `/decisions/{case_id}/outcome/reviews` | Own private status + aggregate counts |
| POST | `/decisions/{case_id}/outcome/feedback` | Private feedback |
| GET | `/couples/{couple_id}/love-bank` | Joint Love Bank tally |

Refer to the **latest local source and `/openapi.json`** for exact request/response definitions.

## 6. WeChat/production readiness

- Mini-program name **之间 BTWN**, icon, and description have been approved; Tools → Memo (工具→备忘录) was approved as primary category. Local AppID had been matched.
- **Mini-program filing (备案) is still pending**; the user needs suitable photos of their current Chinese ID. Do not mistake profile approval for filing or launch authorization.
- WeChat Cloud Hosting custom deployment UI was inspected, then **cancelled before any environment or paid resource was created**.
- Production planning must cover Docker, PyMySQL/driver compatibility, Alembic, Serverless MySQL pause/resume, multi-instance CAS, offsite backups and restore drill, domain/HTTPS and WeChat review, secrets and privacy lifecycle.
- The 216 tests are isolated SQLite regression evidence, **not** MySQL InnoDB or publicly deployed acceptance.

## 7. Next work / handover

Remain on **Step 6.80.60** until production readiness tasks are actually accepted. In order:

1. Review local diffs and stage a reviewed commit; do not assume GitHub remote reflects the latest local fixes.
2. Recompile all 11 tables/indexes after the final `with_variant` edits and review the target MySQL DDL/migration plan.
3. Plan faithful migration of SQLite legacy NULL timestamps and original `rowid` order without fabricating dates.
4. Test real isolated MySQL 8.0 transactions, constraints, races, cold-start behavior, data migration, and backup/restore before cloud rollout.
5. Plan Docker/WeChat deployment with credentials, rollbacks, monitoring, release gates, privacy policy, actual lost-response POST, account deletion and unlinking.

Never commit `backend/.env`, `frontend/.env.development`, tokens, AppSecrets, `backend/instance/` SQLite databases, WAL/SHM, backups, `.venv`, logs, `frontend/dist/`, or users' private content. This documentation ZIP contains no code, database or secrets.

See [`TODOLIST.md`](./TODOLIST.md), [`docs/CoupleJudge_DEV_HANDOFF.md`](./docs/CoupleJudge_DEV_HANDOFF.md), and [`docs/BTWN_2026-10-27_DONE_NEXT.md`](./docs/BTWN_2026-10-27_DONE_NEXT.md).
