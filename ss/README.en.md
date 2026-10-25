<p align="center">
  <img src="./frontend/src/assets/couplejudge-logo.png" alt="BTWN multicolor heart logo" width="132" />
</p>

<h1 align="center">BTWN · 之间</h1>
<p align="center"><strong>Understanding matters more than winning.</strong><br/>A WeChat Mini Program that helps partners express themselves independently, make shared choices, and remember what they both agreed to.</p>
<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

> **Development snapshot: October 24, 2026 (Europe/London). Last completed: Step 6.80.38 (scoped verification). Next: Step 6.80.39.**  
> **Status: development preview. Not publicly released and not production ready.**  
> **Test evidence:** Latest **full backend suite: 195/195 OK (47.662 s)**. The newly added logout-revocation API tests passed **3/3 (0.142 s)** separately afterward. The expected **198-test combined suite has NOT yet been run**; do not claim 198/198 passed.  
> This document reflects user-confirmed local builds, screenshots, uploaded source files, and PowerShell output. It does **not** establish that the newest local code has been committed or pushed to GitHub.  
> **Future-product planning update (not implemented):** Plus subscriptions, a clearly scoped Lifetime purchase, Cat Court and playful challenge cards, a private Couple Space, anniversaries, shared check-ins and a photo wall. See the [English Product Roadmap](./docs/product/BTWN_PRODUCT_ROADMAP.en.md).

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

| Area | What has been verified locally | Remaining work |
|---|---|---|
| Sign-in and couple linking | Two separate WeChat accounts on Android/iPhone; couple linking and session recovery | Production identity security, account deletion and unlinking |
| Logout revocation | **Step 6.80.38:** 3/3 isolated real FastAPI `TestClient` checks: old token returns 401, another session stays valid, repeated logout returns 401 | Run 198-test integrated suite and broader production session lifecycle review |
| Invitations | App-level foreground invitation popup, accept/decline, decline confirmation, jump to own proposal page | Network handling, duplicate/concurrent invites, polling efficiency; **not** background system push |
| Independent proposals | Quick form (proposal + reason) and optional expanded advanced conditions | Draft retention, keyboard/long-text UX |
| Structured constraints | Budget/currency/cost, time/duration and features; both devices confirmed random selection with constraint warnings | One-sided constraints, withdrawal, invalid input boundaries |
| Saved recommendations | Keyword-weighted random and structured random; both clients read the **same server-persisted** result | Concurrency, weak connections, duplicate POST |
| Recommendation and safety UI | Prominent proposal body, “mine/partner's” source, simplified explanation; separate safety display | HTTP-layer safety bypass and unauthorized-case checks |
| Outcome and joint confirmation | Submission, partner confirmation/dispute, revision, independent private feedback | Concurrent revisions/confirmations and real-world weak-network tests |
| Accidental-submit guards | No preselected outcome; submit confirmation and cancel tested in the app; revision confirmation mock checks 3/3 | Real two-user test of revision confirmation modal not yet completed |
| Love Bank | Historical snapshot: **2 jointly confirmed decisions**, A=0 / B=2, same on both devices | Retention, deletion, backups, privacy policy |
| Decision history | Compact three-column list, “Details” expansion, backend-derived confirmation labels, newest first | Large histories, long names, accessibility |
| Creation dates & legacy ordering | New decisions store UTC timestamps; 8 existing local SQLite rows had NULL dates and are ordered by SQLite `rowid DESC`; 3/3 isolated date tests | No invented historical dates; portable migration ordering before production DB switch |

### October 24 milestone log

| Step | Change | Evidence / status |
|---|---|---|
| **6.80.28** | Prominent proposal text + “my/partner's option” in recommendation/outcome UI | Dual-device identity views correctly inverted and verified |
| **6.80.29** | Explicit selection required; pre-submit confirmation modal | Manual UI test: disabled by default; “check again” cancels without submission |
| **6.80.30** | Revision confirmation modal with submission lock | Taro build passed; **real dispute flow not yet tested** |
| **6.80.31** | Decision status labels reflect server-side review summary | Correctly displays mutual confirmation, waiting, etc. |
| **6.80.32** | Compact newest-first list + detail expansion; backend UTC timestamps and legacy SQLite ordering | Eight history rows visibly ordered; isolated date tests passed |
| **6.80.33** | Details to saved recommendation/outcome and historical state views | Read-only verification includes V2 outcome, 2/2 confirmation, private feedback, declined invitation |
| **6.80.34** | Full backend run | **192/192 OK (49.289 s)** |
| **6.80.35** | Date/order/pagination isolation checks | **3/3 OK (0.059 s)** |
| **6.80.36** | Full suite including date tests | **195/195 OK (47.662 s)** |
| **6.80.37** | Mocked JS revision modal test | **3/3 PASS**, not real WeChat end-to-end acceptance |
| **6.80.38** | FastAPI logout token-revocation isolated integration tests | **3/3 OK (0.142 s)**, most recent completed step |

Earlier accepted milestones include safety routing and server-side protection (6.80.19/21), foreground invitation popups (6.80.20), advanced and quick decision entry (6.80.22–25), two-device persisted random recommendations (6.80.26), and read-only A/B mapping verification (6.80.27).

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

**Next Step 6.80.39 — full backend suite with all 198 currently expected tests:**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
$env:PYTHONPATH = (Resolve-Path ".\backend").Path
& ".\.venv\Scripts\python.exe" -m unittest discover -s ".\backend\tests" -p "test_*.py" -v
```

Verified results, in order: full suite **192/192 OK (49.289 s)**; isolated dates **3/3 OK (0.059 s)**; updated full suite **195/195 OK (47.662 s)**; revision-modal mock **3/3 PASS** (Node); logout-revocation isolated integration **3/3 OK (0.142 s)**. The combined **198-test full suite has not been executed**. A `httpx` / Starlette deprecation warning appeared but did not fail the isolated tests; review dependencies separately rather than forcing unsafe upgrades.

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

**Next: Step 6.80.39 (P0) — run the combined full backend regression with the three new logout tests; expect 198 cases, verify the real output.** Then prioritize an isolated HTTP-layer `safety_support` test (409 and no persisted outcome), cross-couple authorization/IDOR, concurrency and weak connections, and real dual-device revision-modal acceptance. One-sided advanced constraints and input edge cases remain open.

**Production blockers:** HTTPS and approved WeChat domains; production DB/migrations/backups/restore drill; account deletion/unlinking and data erasure/export; privacy policy and user consents; API rate limits and monitoring; security review and release audit; beta/device testing and WeChat approval. No public launch readiness is claimed.

See [`TODOLIST.md`](./TODOLIST.md) and [`docs/CoupleJudge_DEV_HANDOFF.md`](./docs/CoupleJudge_DEV_HANDOFF.md) for an actionable continuation plan.

<a id="security"></a>
## 11. Security and GitHub workflow

Never commit secrets, `backend/.env`, `frontend/.env.development`, access tokens, real partner text, `backend/instance/` SQLite files or backups, `.venv`, oversized logo source backups, unreviewed logs or generated `frontend/dist` artifacts.

Use the **locally verified source code** when preparing a commit. Do not overwrite newer local code with an old `main` branch copy. A Git **commit** is not the same as a remote **push**. These documentation files have been generated locally for the user; they have not been committed or pushed by this action.

The suggested GitHub summary/description is in [`GITHUB_COMMIT_MESSAGE_2026-10-24.md`](./GITHUB_COMMIT_MESSAGE_2026-10-24.md).
