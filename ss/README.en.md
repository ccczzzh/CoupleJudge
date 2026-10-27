<p align="center">
  <img src="./frontend/src/assets/couplejudge-logo.png" alt="BTWN multicolor heart logo" width="132" />
</p>

<h1 align="center">BTWN · 之间</h1>
<p align="center"><strong>Understanding matters more than winning.</strong><br/>A WeChat Mini Program that helps partners express themselves independently, make shared choices, and remember what they both agreed to.</p>
<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

> **Development snapshot: 25 October 2026 (Europe/London) | Latest accepted: Step 6.80.54 | Documentation closeout: Step 6.80.55.**  
> **Status:** two-account WeChat development preview; not publicly released.  
> **Latest full backend suite: 215/215 OK (48.622 s)**, including synchronized two-account concurrency checks. This is not a production multi-worker load test.  
> **Device acceptance:** actual V1→V2 revision flow, “check again” cancellation without a new revision, both independent approvals (2/2), and Love Bank total **4** (A=0, B=4), matching on both accounts with no duplicate for a revised case.  
> **Version-control boundary:** based on local test screenshots, uploaded source and user-confirmed behavior; **Git commit/push status has not been verified**.  
> **Future planning only:** subscriptions, bounded Lifetime purchase, Cat Court and voluntary icebreaker challenges, anniversaries, couple check-ins and a private photo wall. See [Product Roadmap](./docs/product/BTWN_PRODUCT_ROADMAP.en.md).

## Contents

[Overview](#overview) · [Feature status](#features) · [End-to-end flow](#flow) · [Rules and ordering](#rules) · [Architecture](#tech) · [Windows setup](#run) · [Verification](#tests) · [API](#api) · [Future product concepts](#future) · [Engineering roadmap](#roadmap) · [Security / GitHub](#security)

<a id="overview"></a>
## 1. Product, identity, and design principles

- **Customer-facing brand:** **BTWN / 之间**. The approved original Chinese slogan is **「让理解比输赢更重要」** (*Understanding matters more than winning*). The English rendering is explanatory, not a separately approved replacement slogan.
- **Internal names remain unchanged:** Private repository `ccczzzh/CoupleJudge`, source paths, backend modules, and database identifiers retain the legacy `CoupleJudge` name. Some older package descriptions and technical strings may still say “更连接”; any user-visible rebrand should be handled deliberately, without renaming runtime identifiers.
- **Visual identity:** Existing multicolor heart logo, soft blue/lavender/pink palette, original UI font, and left-aligned “之间 / BTWN” home header. The optimized PNG is approximately **28.8 KB**, helping resolve a previous WeChat debug-package size error.
- **Use case:** Everyday, **low-risk** decisions between partners. Each person submits their own proposal and reasons. The app draws **one saved discussion suggestion**; the partners decide and confirm independently. Only `mutually_confirmed=true` belongs in Love Bank.
- **A/B means membership, not authorship:** A/B are the identities established when the couple is linked. The person who starts a decision is **not necessarily Partner A**. The UI therefore says “my proposal / my partner's proposal” where possible.
- **Today’s shared-decision mode is not factual adjudication or therapy:** It cannot establish who is correct, whether allegations are true, or what anyone must do. It does not use history, gender, satisfaction or past concessions to manipulate random weights. A **future, separate Cat Court mode** may deliver consensual, playful, non-binding verdicts, not factual or enforceable judgments.
- **Safety first:** Potential coercion, threats, or violence route to `safety_support`, not an entertainment-style lottery. Text rules can produce false positives or false negatives; they are not professional safety assessment.

<a id="features"></a>
## 2. Implemented features and verified scope

| Area | Verified as of 25 October 2026 | Remaining boundary |
|---|---|---|
| Login and couple linking | Independent WeChat users on Android/iPhone/DevTools; pairing and session use | Account deletion, unlinking, data lifecycle and production controls |
| Logout/token revocation | 3/3 isolated FastAPI tests: revoked bearer returns 401; second session remains valid | Production lifecycle and expiry review |
| Invitations and proposals | Accept/decline flows; separate partner proposals; quick mode and optional structured constraints | Invitation polling, background/network handling, edge cases |
| Recommendations and safety | Single persisted keyword/structured draw, safety-support route; 4/4 HTTP rejection/no-write checks | Keyword screening is imperfect and needs release review |
| Authorization | 7/7 isolated cross-couple IDOR and private-feedback tests | Other endpoints and production auth review |
| Concurrency and retries | Two simultaneous requests originally returned 201/201; database compare-and-swap fix now passes synchronized 2/2 checks within full suite | Production multi-worker/target-DB behavior unverified |
| Outcomes, confirmation and revision | Real two-account V1→V2 revision, 1/2 then 2/2 independent approval; reported outcome is not mutual approval | True lost-POST-response/timeout E2E still open |
| Revision cancellation | Physical device: modal V1→V2, “check again,” refresh still V1 | Not tested on every supported device |
| Offline read recovery | DevTools Offline error/reload; back Online, saved outcome and 2/2 state reloaded via HTTP GET | Not a POST timeout injection test |
| Love Bank | Both accounts display 4 agreed decisions, A=0 / B=4; revised test appears once; history opens correct V2 detail | Production backup, deletion, export, unlinking |
| Decision history | Compact newest-first rows; details; UTC for new records and SQLite rowid ordering for old NULL-dated entries | Large histories and DB portability |

### Verified milestone log (25 October)

| Step | Scope | Result |
|---|---|---|
| 6.80.28–38 | Partner labels, explicit outcome confirmation, history and timestamps, logout revocation | Accepted within prior scoped tests; see Handover |
| **6.80.39** | Full backend suite | **198/198 OK (60.072 s)** |
| **6.80.40–41** | Unsafe outcome POST rejected with HTTP 409 and no persisted change; merged suite | **4/4; 202/202 full OK (51.247 s)** |
| **6.80.42–43** | Cross-couple IDOR and private feedback; merged suite | **7/7; 209/209 full OK (51.586 s)** |
| **6.80.44–44.1** | Sequential retries, response-loss simulation, safe GET recovery | **4/4; 213/213 full OK (51.850 s)** |
| **6.80.45–46** | Exposed 201/201 races, patched CAS atomic writes, adjusted legacy test doubles | **2/2 concurrent; 29/29 legacy tests; 213/213 post-fix OK (51.482 s)** |
| **6.80.47** | Concurrency tests added to standard suite | **215/215 full OK (48.622 s)** |
| **6.80.48** | Frontend weak-read-network handling | Offline→error→Online→GET success; **actual POST timeout not tested** |
| **6.80.49–51** | Dual-account outcome, Love Bank history and detail navigation | V2/2-of-2 and correct mine/partner labels |
| **6.80.52** | Real revision-modal cancellation | Modal V1→V2, “check again” leaves result at V1 |
| **6.80.53** | Real V2 revision and reconfirmation | V2 persisted; independent 1/2 then 2/2 confirmed |
| **6.80.54** | Love Bank non-duplication and shared state | Both accounts: **4 total**, A=0 / B=4, revised test once |
| **6.80.55** | Documentation closeout | Files generated; not yet installed or pushed |

<a id="flow"></a>
## 3. End-to-end partner journey

```text
Two independent WeChat accounts → active couple relationship
   ↓
A partner starts a decision; the other accepts or declines
   ↓
Both independently submit a proposal + reason (constraints optional)
   ↓
Backend persists exactly one recommendation
   ├── Potential coercion/violence → safety support, no regular lottery
   ├── Identical proposals → shared choice, no artificial winner
   └── Normal/structured disagreement → keyword-weighted draw + optional warnings
   ↓
Discuss → one partner deliberately proposes an outcome
   ↓
Other partner confirms or disputes
   ├── Dispute → reporting partner revises; confirmation resets for new revision
   └── Two confirmations → mutually_confirmed=true
   ↓
Love Bank history + independent private feedback
```

`decision.status == 'completed'` means that an outcome has been reported; it **does not** mean both partners approved it. Use `mutually_confirmed` for that. The user's “my/partner's” labels must be resolved through authenticated membership (`couple.partner_a_id` and `partner_b_id`), never inferred from `created_by`. Reopening a suggestion uses GET; no rerolling an existing recommendation.

<a id="rules"></a>
## 4. Recommendation rules and chronological order

**Keyword lottery:** Each option starts at weight 10, with +0.1 per distinct matched term and +0.5 per matched category; keyword rewards are capped at +5. If none match, weight is 10.01. `P(A)=S_A/(S_A+S_B)` describes the lottery, **not** merit, fairness, or relationship success. The end-user recommendation UI hides detailed weights but the backend retains explanatory metadata.

**Structured random guidance:** Constraint violations produce warnings rather than automatically excluding either option. `safety_support` takes precedence. Identical choices should never be presented as a forced A/B winner.

**Time/order semantics:** Newly created records now receive a UTC timestamp in the existing timezone-naive `created_at` field (interpreted by application convention as UTC). Eight legacy development records have `created_at=NULL`. Their actual historical creation dates are unknown and are **not backfilled**; in local SQLite they are ordered by `decisions.rowid DESC`. The backend orders before pagination; the frontend preserves API order rather than sorting random UUIDs. SQLite rowid cannot be assumed portable to PostgreSQL.

<a id="tech"></a>
## 5. Stack and repository layout

| Layer | Implementation |
|---|---|
| Frontend | Taro 4, React 18, TypeScript, SCSS, WeChat DevTools; compiled to `frontend/dist/` |
| Backend | FastAPI, Pydantic, SQLAlchemy; server-side opaque bearer sessions |
| Local data | SQLite, `backend/instance/couplejudge_dev.sqlite3` (real local data; never reset casually) |
| Development | Windows/PowerShell, Python virtualenv, `unittest`, Node.js isolated checks |
| Source control | Private GitHub repository `ccczzzh/CoupleJudge` |

```text
CoupleJudge/
├── README.md                       # Chinese primary README
├── README.en.md                    # This English README
├── TODOLIST.md                     # Priority backlog
├── docs/CoupleJudge_DEV_HANDOFF.md # Detailed continuation notes
├── frontend/src/
│   ├── app.ts                      # Foreground invitation checks
│   ├── app.config.ts               # Routing and tabs
│   ├── pages/index/                # BTWN home
│   ├── pages/decisions/            # Compact history list
│   ├── pages/my-proposal/          # Quick / structured form
│   ├── pages/decision-recommendation/
│   ├── pages/decision-outcome/
│   └── services/
├── backend/app/
│   ├── api/auth.py                 # Logout
│   ├── api/decisions.py            # Create timestamps and history ordering
│   ├── dependencies.py            # Bearer authentication
│   └── services/                   # Random, constraint and safety logic
└── backend/tests/
    ├── test_decisions_dates.py
    └── test_logout_revocation.py
```

<a id="run"></a>
## 6. Windows local setup

The local project root is `E:\Code\Unity Hub\Code\CoupleJudge`. Verify that port 8000 is not already occupied by a duplicate Uvicorn instance (a previous dual-server issue produced misleading 503 responses):

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
  Select-Object LocalAddress, LocalPort, OwningProcess
```

**Terminal A — FastAPI:**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

**Terminal B — Taro:**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

Expected: `Application startup complete.` and `Webpack Compiled successfully` / `Watching...`. In WeChat DevTools, use the existing frontend project and `miniprogramRoot = dist/`. Edit `frontend/src`, **never** generated `dist/`. Stop each process with `Ctrl+C`.

For physical devices, `frontend/.env.development` should point `TARO_APP_API_BASE_URL` to the Windows host's **current** LAN IP on port 8000. A previous example was `http://192.168.1.126:8000`; this is **not** a fixed address. A production WeChat release needs HTTPS and a registered allowed request domain.

<a id="tests"></a>
## 7. Verification and regression commands

**Full backend suite (last locally verified: 215 tests):**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
$env:PYTHONPATH = (Resolve-Path ".\backend").Path
& ".\.venv\Scripts\python.exe" -m unittest discover -s ".\backend\tests" -p "test_*.py" -v
```

**Last verified output:** `Ran 215 tests in 48.622s` followed by `OK` on 25 October 2026, **after** applying the atomic CAS concurrency fix and making the legacy mocked tests compatible. These tests use isolation for the newly added integration scenarios and must not reset the real SQLite database.

**Scope limits:** The race tests synchronize two requests on isolated SQLite/TestClient, not production multiprocess infrastructure. The tested offline/online UI recovery concerns GET requests, **not** true lost-response POST behavior. Starlette / `httpx` deprecation warnings remain a non-failing technical-debt item.

<a id="api"></a>
## 8. API reference (prefix `/api/v1`)

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/wechat/login` | Exchange WeChat code and issue new app session |
| POST | `/auth/logout` | Revoke presented bearer token |
| GET | `/couples/me` | Resolve active couple membership and A/B mapping |
| POST | `/decisions` | Create decision invitation and UTC timestamp |
| GET | `/decisions` | Newest-first authorized list, paginated |
| GET | `/decisions/{case_id}` | Authorized details |
| PATCH | `/decisions/{case_id}/proposal` | Submit own proposal and reason |
| GET/POST | `/decisions/{case_id}/recommendation` | Read persisted suggestion / create once |
| GET/POST | `/decisions/{case_id}/outcome` | Read / submit outcome |
| POST | `/decisions/{case_id}/outcome/confirmation` | Independently confirm or dispute |
| POST | `/decisions/{case_id}/outcome/revision` | Revise with version check |
| GET | `/decisions/{case_id}/outcome/reviews` | Own review status and aggregate counts |
| POST | `/decisions/{case_id}/outcome/feedback` | Private feedback |
| GET | `/couples/{couple_id}/love-bank` | Mutually agreed history/stats |

Refer to the **current local** OpenAPI schema and source for complete request bodies and errors. Never accept a client-supplied arbitrary `user_id` as authority to act on behalf of another person.

<a id="future"></a>
## 9. Future product concepts — planned, not implemented

The longer-term vision is to **help partners make choices, diffuse everyday tension with humor, and preserve memories privately**. Release-critical V1.0 safety, reliability and production preparation remain the immediate priority. The following concepts have **no committed launch dates**.

| Concept | Possible experience | Key boundary |
|---|---|---|
| **BTWN Plus** | Monthly/annual subscription, optional AI communication allowances, expanded challenge decks, reviews/reports, themes, memory-book templates | Proposed **one purchaser, two linked partners benefit**; usage caps and prices need validation |
| **BTWN Lifetime** | One-off purchase permanently unlocking a defined set of features, themes and content packs | **Not unlimited lifetime AI or cloud storage**; ongoing costs require stated limits |
| **Cat Court** | Both opt in and present their views over a configurable number of rounds; a cat judge may side with either, both, or say evidence is insufficient | Playful, non-binding interpretation, **not** factual adjudication; coercion and danger are safety-routed |
| **Icebreaker challenges** | Rock–paper–scissors, silly faces, mutually agreed chores, compliments, mini-games | Always consensual, skippable, swappable and stoppable; no forced public embarrassment |
| **Couple Space** | Private couple dashboard, days together, timeline, Love Bank shortcut | Respect ownership, access control and privacy after unlinking |
| **Anniversaries, check-ins and photo wall** | Important dates, voluntary shared goals, private media and memory timeline | No surveillance-style check-ins; photo consent, storage, deletion and export controls first |

**Proposed model:** a complete basic shared-decision experience for free, optional Plus membership, and a tightly defined one-time Lifetime purchase. This is **not a live paid offering**. No payment integration or AI judge exists today; the current core recommendation engine is keyword/rule-based. A buyer's paid plan must not grant access to their partner's private feedback. Safety, ending a discussion and baseline privacy controls must not be paywalled.

Read the [full English product roadmap](./docs/product/BTWN_PRODUCT_ROADMAP.en.md) or [中文产品路线图](./docs/product/BTWN_PRODUCT_ROADMAP.md) for the consent framework, example challenge decks, monetization boundaries and tentative phases. Detailed PRDs should be created before building these features.

<a id="roadmap"></a>
## 10. Next priorities and release blockers

**Next Step 6.80.56 (P0):** design and safely verify a local SQLite backup and **isolated** restore procedure. First check current local paths, exclusions and intended backup destination; do not overwrite the working database, rerun migrations or reroll saved recommendations.

Still open: real frontend POST timeout/lost response, production multi-worker concurrency with the deployment database, remaining auth/invitation and advanced-constraints edge cases; account deletion/unlinking, export/erasure, privacy policy and consent; HTTPS and permitted WeChat domains; backups/restore drill, monitoring/rate limits and WeChat approval. These are **not yet publicly release-ready**.

Subscriptions, Lifetime purchase, Cat Court, voluntary challenge cards and Couple Space features remain **future plans only**. See [`TODOLIST.md`](./TODOLIST.md), [Developer Handover](./docs/CoupleJudge_DEV_HANDOFF.md) and [Product Roadmap](./docs/product/BTWN_PRODUCT_ROADMAP.en.md).

<a id="security"></a>
## 11. Security and GitHub workflow

Never commit secrets, `backend/.env`, `frontend/.env.development`, access tokens, real partner text, `backend/instance/` SQLite files or backups, `.venv`, oversized logo source backups, unreviewed logs or generated `frontend/dist` artifacts.

Use the **locally verified source code** when preparing a commit. Do not overwrite newer local code with an old `main` branch copy. A Git **commit** is not the same as a remote **push**. These documentation files have been generated locally for the user; they have not been committed or pushed by this action.

The suggested GitHub commit notes are in [`GITHUB_COMMIT_MESSAGE_2026-10-25.md`](./GITHUB_COMMIT_MESSAGE_2026-10-25.md).
