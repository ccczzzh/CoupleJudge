# 之间 · BTWN（CoupleJudge）— Repository Floorplan

> **Snapshot:** 2026-11-27 · **Branch:** `main`  
> **Scope:** Static source-grounded floorplan of the repository. This is not a live Floorplan/AST scan and does not claim runtime deployment or release approval.  
> **Release warning:** The repository README marks V1.0 as **NO-GO**. `backend/app/main.py` identifies itself as a restricted B4.5B candidate and explicitly says it is **not a release entrypoint**.

## How to read this floorplan

- **L1 — System map:** users, mini-program, API, persistence and trust boundaries.
- **L2 — Module map:** concrete frontend routes/services and backend API/service/model packages.
- **L3 — Critical paths:** source-level request and business flows.
- Solid boxes represent modules/files present on `main`; dashed boxes are candidate or not-yet-enabled components. Presence in the repository is not proof of production activation.

## L1. System map

```mermaid
flowchart TB
  A["Partner A"] --> WX["WeChat Mini Program"]
  B["Partner B"] --> WX
  subgraph CLIENT["Frontend · frontend/"]
    APP["Taro 4 · React 18 · TypeScript"]
    PAGES["Pages + shared components"]
    CLIENT_SVC["Services: auth · privacy · API clients"]
    APP --> PAGES --> CLIENT_SVC
  end
  WX --> APP
  CLIENT_SVC <-->|"HTTPS · JSON · Bearer token"| API["FastAPI · /api/v1"]
  subgraph SERVER["Backend · backend/app/"]
    ROUTERS["API routers"]
    GUARDS["Authentication · couple membership · write scopes"]
    DOMAIN["Business services"]
    SCHEMAS["Pydantic schemas"]
    ROUTERS --> GUARDS
    GUARDS --> DOMAIN
    DOMAIN --> SCHEMAS
  end
  API --> ROUTERS
  DOMAIN --> ORM["SQLAlchemy models / ORM"]
  ORM --> DB[("Configured database URL")]
  MIG["Alembic migrations"] -. "schema lifecycle" .-> DB
  DB -. "local development / historical validation" .-> SQLITE[("SQLite")]
  DB -. "target / stage only; not production sign-off" .-> MYSQL[("MySQL 8")]
```

**Runtime boundary:** the database module requires an explicit `COUPLEJUDGE_DATABASE_URL`; application startup does not create or migrate schemas. The repository's candidate entrypoint has a restricted Safe Send boundary and must not be presented as a production-ready deployment.

## L2. Frontend floorplan

### App shell and navigation

Source: `frontend/src/app.config.ts`, `frontend/src/app.ts`.

| Route | Screen / responsibility | Source |
|---|---|---|
| `pages/index/index` | Home; checks current couple status and routes to core areas | `pages/index/index.tsx` |
| `pages/decisions/index` | Decision list, invitation response and progress summary | `pages/decisions/index.tsx` |
| `pages/love-bank/index` | Verified support history, summary and optional insights | `pages/love-bank/index.tsx` |
| `pages/profile/index` | Account/session and relationship status; unlink panel | `pages/profile/index.tsx` |
| `pages/couple-link/index` | Create or accept a couple invite code | `pages/couple-link/index.tsx` |
| `pages/decision-invite/index` | **Demo-only screen**; current buttons report that real login integration is unavailable | `pages/decision-invite/index.tsx` |
| `pages/my-proposal/index` | Submit the current user's proposal and constraints | `pages/my-proposal/index.tsx` |
| `pages/decision-recommendation/index` | Read/generate server-side recommendation | `pages/decision-recommendation/index.tsx` |
| `pages/decision-outcome/index` | Report result, independent confirmation, feedback and dispute revision | `pages/decision-outcome/index.tsx` |

### Frontend service map

```mermaid
flowchart TB
  subgraph ROUTES["Pages"]
    HOME["home"]
    LIST["decisions"]
    LINK["couple-link"]
    PROPOSAL["my-proposal"]
    RECOMMEND["decision-recommendation"]
    OUTCOME["decision-outcome"]
    BANK["love-bank"]
    PROFILE["profile"]
  end
  subgraph SHARED["Shared UI / service layer"]
    PRIVPAGE["components/privacy-page"]
    UNLINKUI["components/unlink-panel"]
    APICLIENT["services/api-client"]
    DECAPI["services/decision-api"]
    COUPLEAPI["services/couple-api"]
    UNLINKAPI["services/unlink-api"]
    LOGIN["services/wechat-login"]
    SESSION["services/auth-session"]
    REL["services/relationship-privacy"]
    LEASE["services/page-privacy"]
    FORE["services/foreground-privacy"]
  end
  HOME --> COUPLEAPI
  LIST --> DECAPI
  LINK --> COUPLEAPI
  PROPOSAL --> DECAPI
  RECOMMEND --> DECAPI
  OUTCOME --> DECAPI
  BANK --> APICLIENT
  PROFILE --> COUPLEAPI
  PROFILE --> UNLINKAPI
  ROUTES --> PRIVPAGE
  PRIVPAGE --> LEASE
  PRIVPAGE --> REL
  APICLIENT --> SESSION
  APICLIENT --> LOGIN
  APICLIENT --> REL
  DECAPI --> APICLIENT
  COUPLEAPI --> APICLIENT
  UNLINKAPI --> APICLIENT
  FORE --> REL
```

**Privacy lifecycle:** `privacy-page.tsx` wraps protected pages with a `PagePrivacyLease`. Hide/show and relationship/session changes invalidate the lease; stale page instances must not continue using previously loaded relationship context. `api-client.ts` attaches the Bearer token, checks the current session and relationship ticket, and treats failed/ambiguous writes as unconfirmed rather than silently retrying a POST.

## L2. Backend floorplan

### API routers

All listed routers are imported by the current candidate entrypoint; this does not mean the candidate is an approved release entrypoint.

| API module | Main responsibility | Domain service |
|---|---|---|
| `api/auth.py` | App session / authentication | `services/wechat_auth.py` and session dependencies |
| `api/couples.py` | Couple status and invite/link lifecycle | `couple_linking.py`, `couple_access.py` |
| `api/decisions.py` | Decision create/read/list and partner proposal | `decision_proposals.py` |
| `api/decision_invitations.py` | Decision invitation inbox and response | invitation/business logic |
| `api/decision_constraints.py` | Partner constraints | `decision_constraints.py` |
| `api/recommendations.py` | Persisted recommendation | `decision_recommendations.py` |
| `api/outcomes.py` | Final outcome report/read | `decision_outcomes.py` |
| `api/outcome_reviews.py` | Independent confirmation and private feedback | `outcome_reviews.py` |
| `api/outcome_revisions.py` | Revision after dispute | `outcome_revisions.py` |
| `api/love_bank.py` | Verified support records, history and insights | `love_bank.py` |
| `api/g01_unlink_candidate.py` | Candidate unlink endpoint | candidate lifecycle services |

### Backend layers

```mermaid
flowchart TB
  ROUTE["FastAPI routers · app/api/"]
  DEP["dependencies.py · authenticated actor"]
  SCOPE["couple_business_write.py · scoped write boundary"]
  SERVICE["Domain services · app/services/"]
  SCHEMA["Pydantic schemas · app/schemas/"]
  MODEL["SQLAlchemy models · app/models/"]
  DB["database.py · session factory"]
  ROUTE --> DEP
  ROUTE --> SCOPE
  ROUTE --> SERVICE
  SERVICE --> SCHEMA
  SERVICE --> MODEL
  MODEL --> DB
```

**Model groups found in `backend/app/models/`:**
- Identity/session: `User`, `AuthSession`.
- Relationship: `Couple`, `CoupleInvite`, current membership and lifecycle/unlink records.
- Decision: `Decision`, `DecisionConstraint`, `Notification`.
- Outcome integrity: `OutcomeReview`, `OutcomeRevision`, `OutcomeReviewArchive`.
- Verified support: `CompromiseRecord`.

The model package itself comments that the G01 lifecycle/idempotency models are additive and that their migrations/endpoints are not yet enabled. Treat these as candidate scope until migration, route and deployment evidence says otherwise.

## L3. Critical business flow

```mermaid
sequenceDiagram
  participant A as Partner A
  participant B as Partner B
  participant UI as Mini-program
  participant API as FastAPI
  participant DB as Database
  A->>UI: Create decision invitation
  UI->>API: POST /decisions
  API->>DB: Create decision (pending)
  B->>UI: Accept invitation
  UI->>API: POST invitation/respond
  A->>UI: Submit own proposal + reason
  UI->>API: PATCH proposal (actor determines A/B)
  B->>UI: Submit own proposal + reason
  UI->>API: PATCH proposal
  API->>DB: Persist both proposals / constraints
  UI->>API: POST recommendation
  API->>DB: Generate and persist server-side recommendation
  A->>UI: Report final outcome
  UI->>API: POST outcome
  B->>UI: Independently confirm or dispute
  UI->>API: POST outcome review
  alt Both confirm same revision
    API->>DB: Record verified support event when eligible
  else Dispute
    A->>UI: Submit revision
    UI->>API: POST outcome revision
    B->>UI: Independently review revised outcome
  end
```

### Non-negotiable domain invariants

1. **A/B are fixed couple-member roles**, not gender, inviter/invitee, or winner/loser.
2. Proposal text is independently submitted. A list/status response must not expose the partner's private proposal text.
3. A reported outcome is not the same as mutual agreement. Only two explicit confirmations for the same current revision establish mutual confirmation.
4. Private satisfaction/feedback is visible only to its owner; it must not leak to the partner through outcome or Love Bank endpoints.
5. A Love Bank event is recorded only for an eligible A/B outcome after both members confirm; it is not a scoring mechanism and must not feed back into recommendation generation.
6. Authorization and couple scoping are server-side responsibilities. Hiding a button in the frontend is not access control.
7. An uncertain network result is not proof that a write failed or succeeded. Refresh/read the server state before any manual retry.

## Repository map (high-signal paths)

```text
frontend/
  src/
    app.ts
    app.config.ts
    components/
      privacy-page.tsx
      unlink-panel.tsx
    pages/
      index/ · decisions/ · love-bank/ · profile/
      couple-link/ · decision-invite/ · my-proposal/
      decision-recommendation/ · decision-outcome/
    services/
      api-client.ts · auth-session.ts · wechat-login.ts
      relationship-privacy.ts · foreground-privacy.ts · page-privacy.ts
      couple-api.ts · decision-api.ts · unlink-api.ts
backend/
  app/
    main.py · supervised_entry.py · database.py · dependencies.py
    api/ · schemas/ · models/ · services/
docs/
  architecture/
    FLOORPLAN_ARCHITECTURE.md
    CoupleJudge_Case_Data_Storage_Design_v1.md
```

## What this floorplan does not claim

- It does not claim that the restricted candidate entrypoint is production deployed or release-approved.
- It does not claim that the MySQL target is production-ready; the database URL must be configured and migrations/operational gates must be separately verified.
- It does not treat `decision-invite` demo UI, G01 candidate files, archived snapshots, backups or experimental recommendation variants as active production paths.
- It is a manually compiled source map from the current GitHub tree and selected source files. For an actual interactive Floorplan dependency graph, run the Floorplan tool in a local coding-agent environment against a checked-out repository and compare its discovered imports/call graph with this baseline.

## Suggested next scan

Run the Floorplan command from the repository root in the supported local coding agent, then validate:
1. Actual imports and call edges for every page → service → API router → domain service → model.
2. Dead/duplicate code, especially backup and candidate modules.
3. Route registration and the effective ASGI entrypoint.
4. Migration coverage against the model package.
5. Test coverage and release gates for each critical business path.
