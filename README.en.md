<p align="center">
  <a href="https://github.com/ccczzzh/CoupleJudge/blob/main/frontend/src/assets/couplejudge-logo.png">
    <img src="frontend/src/assets/couplejudge-logo.png" alt="CoupleJudge / 更连接 app icon" width="148" />
  </a>
</p>

<h1 align="center">CoupleJudge · 更连接</h1>

<p align="center">
  <strong>Every choice brings us a little closer.</strong><br />
  A WeChat Mini Program that helps couples listen, express their needs, and make decisions together.
</p>

<p align="center">
  <strong>🌐 Language / 语言：</strong>
  <a href="./README.md">简体中文（默认）</a> ·
  <a href="./README.en.md"><strong>English</strong></a>
</p>

<p align="center">
  <a href="https://github.com/ccczzzh/CoupleJudge">GitHub repository</a> ·
  <a href="https://github.com/ccczzzh/CoupleJudge/blob/main/frontend/src/assets/couplejudge-logo.png">View app icon</a> ·
  <a href="./README.md">中文版 README</a>
</p>

> **Under development / Development preview**  
> **Status snapshot: October 16, 2026 · Step 6.70.** This project is in local development and on-device debugging; it has **not been publicly released**. This README distinguishes between implemented backend features, successfully compiled frontend components, and functionality verified using two real devices. These are different levels of readiness.

## Contents

- [Overview](#overview) · [Development status](#status) · [Product principles](#principles) · [Architecture](#architecture)
- [Windows quick start](#quick-start) · [API reference](#api) · [V1/V2 recommendation rules](#recommendations)
- [Testing and verification](#testing) · [Roadmap](#roadmap) · [Pre-release checklist](#release) · [Development notes](#contributing)
- [中文版 / Read in Simplified Chinese](./README.md)

<a id="overview"></a>

## Overview

**CoupleJudge (更连接)** is a WeChat Mini Program for partners making everyday decisions together—from dates and schedules to spending and shared plans. When partners have different preferences, the app gives each person space to express their own proposal and reasoning before offering a shared, explainable starting point for discussion.

**The fundamental principle: do not decide who is right or wrong, and do not declare a winner. Help two people understand one another.**

### Typical decision journey

```text
WeChat sign-in (two separate accounts)
          ↓
Create and accept an invitation to link the couple
          ↓
One partner starts a decision; the other accepts
          ↓
Each partner independently writes a proposal and a reason
          ↓
Generate and share an explainable recommendation
          ↓
One partner records a proposed outcome:
Option A / Option B / Another option / Undecided
          ↓
Each partner independently confirms or disputes that outcome
          ↓
Mutually confirmed history, reviews, and Love Bank
```

The first five stages of the main journey have been verified with two real accounts on Android and iOS. **The final-outcome frontend flow and mutual confirmation still need integration and end-to-end verification.**

<a id="status"></a>

## Development status

Snapshot: **October 16, 2026 · Step 6.70**.

| Area | Readiness | Verified scope |
| --- | --- | --- |
| WeChat sign-in | ✅ Verified on devices | Two real accounts can authenticate and access authorized backend endpoints |
| Couple linking | ✅ Verified on devices | A OnePlus Android phone created an invite; an iPhone accepted and joined the couple |
| Decision invitations | ✅ Main flow verified | Invite creation and acceptance; decline is implemented but the full branch is not yet device-verified |
| Independent proposals | ✅ Verified on both devices | Each partner submitted their own proposal and reason |
| My Decisions list | ✅ Verified on devices | Reads persisted decision summaries from the server and supports refresh |
| Rule recommendation V1 | ✅ Verified on both devices | Android generated a `rules-v1` recommendation; iPhone retrieved the exact saved recommendation |
| Structured constraints V2 | 🟡 Implemented in backend | Budget, duration, and required-condition checks; complete frontend input flow still pending |
| Outcome reporting API | 🟡 Backend exists; frontend API compiles | Submitting a final outcome has not yet been tested on devices |
| Independent confirmation / dispute | 🟡 Backend exists | Frontend integration and two-device end-to-end test are pending |
| Final-outcome screen | 🟠 File created | `decision-outcome/index.tsx` exists but is **not yet registered in the Mini Program route list** |
| Revision after dispute | 🟡 Backend exists | Needs frontend integration and reconfirmation testing |
| Love Bank / personal feedback | 🟡 Related backend logic exists | Complete user experience and full flow still need verification |
| Production deployment | ⬜ Not complete | HTTPS, approved WeChat domains, production storage, security and privacy work remain |

> **Subjective milestone estimates, not test coverage:** Approximately **75%** toward a local, two-person MVP prototype; approximately **45%** toward a stable public release. These are planning estimates rather than percentages calculated from code or tests.

<a id="principles"></a>

## Product principles and privacy boundaries

1. **Independent participation.** A and B identify the two partners, not gender or who is right. The backend determines each user's identity from their authenticated session; a user cannot submit on behalf of the other partner.
2. **Understanding over judging.** Recommendations facilitate discussion. They are not votes, verdicts, or rankings of whose reasons are more persuasive.
3. **Reported outcome is not mutual consent.** `mutually_confirmed = true` only when both distinct members explicitly submit `confirmed` and neither submits `disputed`.
4. **No score-based pressure.** Love Bank and past compromises must not decide which partner should give way in the current decision.
5. **Prioritize safety.** Rules avoid prescribing compromise for text mentioning threats, violence, or coercion. Keyword detection is not a professional safety assessment.
6. **Be precise about AI capabilities.** V1 and V2 are **explainable rule-based systems**. They do not yet use an LLM to understand the meaning of both partners' free-text reasons.
7. **Protect private data.** Proposals, reasons, and personal feedback should be available only to authorized parties. Account deletion, retention, authorization and privacy compliance require additional review before release.

<a id="architecture"></a>

## Technology and architecture

| Layer | Technology |
| --- | --- |
| Mini Program frontend | Taro, React, TypeScript, SCSS, WeChat Developer Tools |
| Backend API | Python, FastAPI, Pydantic, SQLAlchemy |
| Development database | SQLite persisted under `backend/instance/` |
| Database migrations | Alembic |
| Authentication | WeChat login code verified by backend; app-level authenticated sessions for protected requests |
| Local tooling | Windows, PowerShell / CMD, Node.js/npm, Python virtual environment |
| Testing | Python `unittest`, FastAPI tests and manual Android / iOS end-to-end checks |

### Main repository layout

```text
CoupleJudge/
├── README.md                       # Chinese — default GitHub landing page
├── README.en.md                    # English translation
├── frontend/
│   ├── package.json
│   ├── project.config.json         # AppID and dist/ configuration
│   ├── .env.development            # Local API URL; never put secrets here
│   ├── babel.config.js
│   ├── src/
│   │   ├── app.config.ts           # Page routes and four tab bar items
│   │   ├── assets/
│   │   │   └── couplejudge-logo.png
│   │   ├── services/
│   │   │   ├── api-config.ts
│   │   │   ├── api-client.ts
│   │   │   ├── wechat-login.ts
│   │   │   ├── couple-api.ts
│   │   │   └── decision-api.ts
│   │   └── pages/
│   │       ├── index/                # Home
│   │       ├── decisions/            # Invitations and decision list
│   │       ├── love-bank/
│   │       ├── profile/
│   │       ├── couple-link/
│   │       ├── decision-invite/      # Demo
│   │       ├── my-proposal/
│   │       ├── decision-recommendation/
│   │       └── decision-outcome/     # Created; route registration pending
│   └── dist/                       # Generated by Taro: do not edit
├── backend/
│   ├── start-dev.ps1
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── .env                         # Local secrets: do not commit
│   ├── instance/                    # SQLite DB and backups: do not commit
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── services/
│   │   ├── schemas/
│   │   ├── models/
│   │   └── dependencies.py
│   ├── migrations/
│   └── tests/
└── docs/                           # If maintained in this repo
```

This is a practical overview of identified modules, **not** a complete or remotely verified listing of every file.

Useful source links: [App icon](https://github.com/ccczzzh/CoupleJudge/blob/main/frontend/src/assets/couplejudge-logo.png) · [Frontend configuration](./frontend/src/app.config.ts) · [Decision API client](./frontend/src/services/decision-api.ts) · [Recommendation page](./frontend/src/pages/decision-recommendation/index.tsx) · [Final-outcome page](./frontend/src/pages/decision-outcome/index.tsx) · [Backend entry point](./backend/app/main.py).

<a id="quick-start"></a>

## Windows development quick start

For existing developers resuming this project. On first setup, install compatible Python, Node.js/npm, and WeChat Developer Tools, then install dependencies from the repository's lock files and requirements.

### 1. Clone and install dependencies

```powershell
# Clone into your preferred coding folder (if you do not have the repo yet)
git clone https://github.com/ccczzzh/CoupleJudge.git
cd CoupleJudge

# Frontend dependencies
cd frontend
npm.cmd install
cd ..

# Backend virtual environment (first setup only)
py -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r ".\backend\requirements.txt"
```

If `.venv`, `node_modules`, and a local development SQLite database already exist, do not recreate them at every startup. Private repositories require authorization to clone.

### 2. Configure local development

The backend startup script [`backend/start-dev.ps1`](./backend/start-dev.ps1) reads `backend/.env`. Configure the actual WeChat Mini Program AppID and AppSecret and the local database connection. **Never commit AppSecret, tokens, or database credentials.**

```dotenv
# Variable names only; not real credentials
COUPLEJUDGE_WECHAT_APP_ID=your_wechat_mini_program_appid
COUPLEJUDGE_WECHAT_APP_SECRET=your_local_secret
COUPLEJUDGE_DATABASE_URL=sqlite:///YOUR_LOCAL_DATABASE_PATH
```

Frontend environment settings (`frontend/.env.development`):

```dotenv
# 127.0.0.1 can work for the desktop simulator.
# On-device LAN debugging requires your computer's local IPv4 address.
TARO_APP_API_BASE_URL=http://YOUR_COMPUTER_LAN_IP:8000
```

Use `ipconfig` to find the current computer IPv4 address. If the address changes, update the file and **restart Taro** so its build-time environment settings are reloaded. `0.0.0.0` is a bind address for the backend; it is not the address a client should request.

> ⚠️ **Plain HTTP on a local LAN is for controlled development debugging only.** A real WeChat experience/production release needs an HTTPS API, approved request domains, and a securely accessible backend. Do not expose your home router's port 8000 to the public internet or treat disabling domain checks as a production solution.

### 3. Start FastAPI — PowerShell window A

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

Expected: `Uvicorn running on http://0.0.0.0:8000` and `Application startup complete.` Change the `cd` command if your project is located elsewhere.

Quick checks:

- Desktop health check: `http://127.0.0.1:8000/health`
- Same-LAN device health check: `http://<computer-LAN-IPv4>:8000/health`
- Local API schema and interactive docs: `http://127.0.0.1:8000/docs`

`401` from protected endpoints without credentials is expected. `404` from `/api/v1/couples/me` may simply mean the user has not linked a partner yet.

### 4. Start Taro — separate terminal window B

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

Wait for `Webpack Compiled successfully` followed by `Watching...`; keep this terminal open. Changes to `.env.development` require restarting the Taro process.

### 5. WeChat Developer Tools and physical devices

1. Open the existing `frontend/` project in WeChat Developer Tools with a valid **Mini Program** AppID.
2. Ensure `project.config.json` uses `miniprogramRoot: "dist/"`. Do **not** edit generated files in `frontend/dist/`.
3. Click **Compile** and inspect the simulator. For physical devices use **Real Device Debugging**, selecting Android or iOS as appropriate.
4. The observed workflow supports one debug-connected phone at a time. Complete an operation on **OnePlus Android**, switch to **iPhone**, then verify the shared, persisted record. Switching devices does not delete database-backed links or recommendations.
5. The debugging overlay's “Connected” status indicates a **debug connection**, not that the couple accounts are linked. Validate API connectivity in the FastAPI log and in application state.

To stop: press `Ctrl + C` in Taro's terminal (confirm `Y` if CMD asks to terminate the batch job), then `Ctrl + C` in the FastAPI terminal. Normally stopping services does not erase saved code or SQLite data.

<a id="api"></a>

## Core API overview (`/api/v1`)

Endpoints that expose couple data require an authenticated and authorized user. Exact payloads and schemas are defined under [`backend/app/schemas/`](./backend/app/schemas/) and available through the local `/docs` endpoint when the backend is running.

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/auth/wechat/login` | Exchange a WeChat login code for an app session |
| `GET` | `/couples/me` | Read the current couple membership |
| `POST` | `/couples/invites` | Create a couple invitation code |
| `POST` | `/couples/invites/accept` | Accept a couple invitation |
| `POST` | `/decisions` | Create a shared decision invitation |
| `GET` | `/decisions?limit=20&offset=0` | Paginated My Decisions summary |
| `GET` | `/decisions/{case_id}` | Read decision details |
| `GET` | `/decisions/invitations/pending` | Read pending decision invitations |
| `POST` | `/decisions/{case_id}/invitation/respond` | Accept or decline an invitation |
| `PATCH` | `/decisions/{case_id}/proposal` | Submit the current user's own proposal and reason |
| `GET / POST` | `/decisions/{case_id}/recommendation` | Read or generate and persist the recommendation |
| `GET / PATCH` | `/decisions/{case_id}/constraints` | Read or submit V2 structured constraints |
| `GET / POST` | `/decisions/{case_id}/outcome` | Read or report an outcome |
| `GET` | `/decisions/{case_id}/outcome/reviews` | Read user's confirmation and aggregate review counts |
| `POST` | `/decisions/{case_id}/outcome/confirmation` | Confirm or dispute on behalf of the logged-in user only |
| `POST` | `/decisions/{case_id}/outcome/feedback` | Submit individual feedback |
| `POST` | `/decisions/{case_id}/outcome/revision` | Revise a disputed outcome subject to backend rules |

### Outcome versus mutual confirmation

- `final_choice` accepts `option_a`, `option_b`, `other`, or `undecided`. Only `other` requires nonempty `other_detail`.
- In the current backend, reporting an outcome can immediately set `decision.status = "completed"`. **This is not proof that both partners approved it.**
- The UI must use `mutually_confirmed` from the review summary. It becomes true only when two distinct accounts explicitly confirm and nobody disputes.
- When a dispute occurs, only an authorized reporter can revise the outcome under the documented conditions. A new revision requires fresh confirmations.
- Subjective individual ratings are private feedback; the other partner's raw score should not be disclosed in the shared summary.

<a id="recommendations"></a>

## Explainable recommendations: V1 and V2

### V1 — Rule templates (tested on Android and iOS)

V1 selects a discussion template using the topic/category, whether both proposed options match, and certain safety markers. Both partners must provide a nonempty proposal **and** reason before a recommendation can be generated. **V1 does not semantically interpret the deeper meaning of the partners' written reasons.**

### V2 — Structured two-sided constraints (backend implemented)

When both people provide complete structured conditions, V2 checks each option against **both** partners' budget, available time, estimated cost/duration and required features. Missing information or inconsistent currencies cause validation failures rather than fabricated conclusions. Supported feature labels include indoor/outdoor, quiet, vegetarian options, wheelchair accessibility, public transport and pet friendliness.

The V2 rules do not consult gender, previous sacrifices, Love Bank history, or personal ratings to assign a winner.

### Potential future AI capability — not implemented

Deeper natural-language analysis of each partner's needs could be researched as a separate version. Using an external AI service would require deliberate privacy, billing, safety and error-handling decisions. **Do not describe the current implementation as an LLM-powered relationship counselor.**

<a id="testing"></a>

## Testing and verification

### Backend automated tests

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\backend"
& "..\.venv\Scripts\python.exe" -m unittest discover -s tests -v
```

An earlier development note (October 14, 2026) reported **129 passing tests**. Since work has continued, this number **must not be presented as the latest verified test count** without rerunning the suite.

To inspect the active migration version without altering data:

```powershell
& "..\.venv\Scripts\python.exe" -m alembic -c alembic.ini current
```

Do **not** reset the real development SQLite database merely to follow the README or run exploratory scripts.

### Two real phones: main scenario already verified

The following steps were completed using **OnePlus Android and iPhone**, each signed into a different real WeChat account:

- Create and accept a couple invite; query the linked account's authorized backend resources.
- Invite and accept a decision, then independently submit both proposals and reasons.
- Receive two separate, successful authenticated proposal requests; see both submissions reflected in the decision list.
- Generate one `rules-v1` recommendation on Android and retrieve **the same persisted recommendation** on iPhone.

Still unverified end to end: final outcome reporting, two independent confirmations, UI for disputes/revisions, individual feedback, and production deployment.

<a id="roadmap"></a>

## Next steps — resume from Step 6.71

1. **Step 6.71 — Register the final-outcome page.** Add `'pages/decision-outcome/index'` to the `pages` array in [`frontend/src/app.config.ts`](./frontend/src/app.config.ts). Keep the existing four tab bar items unchanged.
2. **Step 6.72 — Link the pages.** Add an entry from the verified [recommendation page](./frontend/src/pages/decision-recommendation/index.tsx) to the [final-outcome page](./frontend/src/pages/decision-outcome/index.tsx), available only for a decision with a saved recommendation.
3. **Step 6.73 — Compile and check navigation.** Verify Taro succeeds, the generated `dist/app.json` includes the route, and the screen opens in the emulator.
4. **Steps 6.74–6.75 — Test mutual outcome confirmation.** Have one partner submit a clearly understood test outcome; the two accounts confirm independently. Verify the progression from `1/2` to `2/2` and show mutual approval **only** when `mutually_confirmed = true`.
5. **Afterwards —** Dispute/revision UI, personal feedback, full Love Bank and historical-record experience, error handling and privacy testing, then secure HTTPS hosting and real-world testing.

> **Important:** Reporting an outcome may be irreversible through the ordinary submission endpoint. Confirm both test participants understand the proposed choice before submitting it; do not accidentally mark an existing shared decision as reported just to test navigation.

<a id="release"></a>

## Pre-release checklist — not complete

- HTTPS API hosting, approved WeChat request domain, production database, backup and restoration procedures.
- Secure session lifecycle; tests against unauthorized cross-couple access, accidental double submission and request retries.
- Privacy policy and user controls for stored data, retention, unlinking, account closure and deletion.
- Android and iOS interoperability, slow connections, network recovery, helpful failure messages, and app package size.
- Correct handling of reported outcomes versus truly mutual consent, and revision/version conflicts.
- Real beta feedback and usability assessment before deciding whether deeper AI features are justified.

<a id="contributing"></a>

## Development and collaboration notes

- Edit source under `frontend/src/` and `backend/app/`; **do not edit `frontend/dist/` manually**.
- `backend/app/models/decision.py` is the **SQLAlchemy model**; `backend/app/api/decisions.py` is the **API routes module**. They are not interchangeable files.
- Never commit `.env` files, databases, secrets, access tokens or real private couple data. Review `.gitignore` before pushing.
- If GitHub Desktop reports newer commits on the remote, **Fetch** first, inspect differences, and merge/pull safely. Avoid force-pushes and overwriting remote history.
- The project is a development preview, not a promise of a production-ready, legally compliant, or professionally therapeutic service.
- Licensing and contribution policy depend on what is **actually** in the repository. In the absence of a `LICENSE` file, do not assume unrestricted reuse rights.

---

**Maintainer note:** This English README describes the **October 16, 2026 / Step 6.70 development snapshot**. The default repository README is [Simplified Chinese](./README.md). Both versions should be updated together when project milestones change.
