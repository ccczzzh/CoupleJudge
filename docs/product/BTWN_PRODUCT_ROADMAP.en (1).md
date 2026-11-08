# BTWN · 之间 — Product Vision, Monetization and Roadmap

> **Planning draft v0.1 · October 25, 2026 (Europe/London)**  
> **Approved Chinese slogan: 让理解比输赢更重要** (*Understanding matters more than winning*).  
> **All features described below are proposals, not implemented capabilities, launch dates, or commercial commitments.** The GitHub repository remains `ccczzzh/CoupleJudge`.

[English README](../../README.en.md) · [中文路线图](./BTWN_PRODUCT_ROADMAP.md) · [Engineering backlog](../../TODOLIST.md)

## 1. Vision and scope

BTWN can evolve from a shared-decision Mini Program into a private place for partners to understand each other, break lighthearted deadlocks, and preserve shared memories.

The proposed product loop is **express → understand → decide together → playful icebreaker → shared activity/check-in → memories**.

Three long-term product pillars:

1. **Shared Decisions (existing V1 core):** Independent proposals, a server-persisted recommendation, independently confirmed outcomes, and Love Bank.
2. **Cat Court (future):** Partners voluntarily present their viewpoints, a playful cat judge gives a non-binding, reasoned “verdict,” and an optional humorous challenge helps break the deadlock.
3. **Our Space (future):** Anniversaries, shared check-ins, a private photo wall, timeline, and memory book.

A Cat Court verdict is **entertainment based on the accounts supplied**, not factual adjudication, therapy, or permission to enforce a punishment. The cat may side with either person, both, or say there is insufficient information. Suspected abuse, coercion, threats, or restrictions on autonomy must follow safety-support rules and **never** enter competitive judging or punishment flows.

## 2. What exists today versus future concepts

| Feature | Status as of Step 6.80.54 |
|---|---|
| WeChat sign-in, couple linking, invitations, independent proposals | Implemented; main device flows verified |
| Keyword/structured recommendations, safety routing, outcome confirmations and revisions | Implemented; outstanding concurrency/security/production checks |
| Basic Love Bank history and counts | Implemented and checked on both devices |
| Cat Court, challenge decks, mini-games | **Not implemented** |
| Anniversaries, couple space, check-ins, photo wall | **Not implemented** |
| Hand-drawn affection messages and double-tap quick nudges | **Not implemented** | Future couple-only micro-interactions; see idea backlog |
| Paid memberships, lifetime purchase, couple-shared entitlements, payment | **Not implemented** |
| AI communication coach and AI cat judge | **Not implemented**; current recommendations are rule-based |

Latest full backend suite: **215/215 passed (48.622 s)**, including synchronized concurrency checks. Dual-account V2 revision/reconfirmation and Love Bank total 4 (A=0/B=4) have been verified. Release blockers still remain.

## 3. Proposed commercial model: Free, Plus, and Lifetime

**A single purchase could unlock eligible features for the currently linked couple.** Purchase ownership and personal data ownership must remain separate, especially on unlinking.

| Tier | Purpose | Example feature scope |
|---|---|---|
| **Free** | Complete the essential partner decision flow | Invitations, proposals, recommendations, outcomes, confirmation/dispute, basic Love Bank, essential privacy and safety controls, basic anniversary/check-in options when built |
| **BTWN Plus — monthly or annual** | Richer communication and ongoing content | Monthly AI allowances, extended challenge decks, advanced follow-ups/reports, memory-book themes, personalization and a defined cloud-storage allocation |
| **BTWN Lifetime — one-time** | Permanent access to specifically listed features | Fixed content packs, themes and templates permanently unlocked; metered AI inference and cloud storage subject to explicit allowances or additional purchases |

**Illustrative price hypotheses only (not approved or validated):** ¥15/month, ¥128/year, ¥268 one time. Validate users' willingness to pay, payment-provider eligibility/fees, refunds, storage/egress, and AI inference costs before implementation. Never promise unlimited lifetime AI or cloud storage without a sustainable cost model. Lifetime does not mean every future major release is included.

**Never paywall:** Safety warnings, refusing/ending a discussion, own existing records and basic export/delete controls, partner consent/dispute, account deletion, unlinking, privacy rights or the basic shared-decision loop. Paying must not bias the cat's verdict or disclose one partner's private feedback to the other.

After unlinking, purchase rights should remain with the buyer; access to shared memories and individual contributions needs a separately designed, consent-based export, retention and deletion policy.

## 4. Cat Court: playful arbitration and an opt-in challenge

### Proposed journey

```text
Both partners opt in to a lighthearted Cat Court case
    ↓
Each presents a viewpoint; optional follow-up round(s)
    ↓
The cat offers an entertaining explanation:
  • A's reasoning is stronger  • B's reasoning is stronger
  • Both have a point          • Not enough information
    ↓
Both opt in to a challenge / mini-game — or skip
    ↓
Only with mutual agreement, mark the case playfully closed
```

**Number of speaking rounds is intentionally undecided.** Prototype one round, two rounds, or a judge-led follow-up. Examine length, fairness, accessibility, opt-out behavior and the possibility of aggressive exchanges before choosing.

Challenge deck ideas:

| Category | Examples | Protections |
|---|---|---|
| Mini-games | Rock–paper–scissors, dice, simple guessing games | Both opt in, can redraw or stop |
| Silly moments | Make a funny cat face, speak in a presenter voice, say “meow” for a minute | No forced public embarrassment or recording/sharing without consent |
| Housework | Loser does dishes while partner wipes the table; take turns | No forced labor or tasks that are unsafe, inaccessible or unwanted |
| Sweet reconciliation | Compliment one another, share tea, pick a song | No mandatory physical intimacy |

Every challenge requires **Swap**, **Skip**, and **Stop** controls. Custom private cards, if introduced, need suitable safeguards against humiliation, harassment, threats, coercion, privacy violations and unsafe acts.

**Candidate Cat Court line:** “本庭负责判案，快乐负责结案！” (*The court delivers its verdict; joy closes the case!*). This is not a replacement for BTWN's approved primary slogan.

## 5. Our Space: four connected modules

| Module | Potential free basics | Potential upgrades |
|---|---|---|
| **Anniversaries** | Relationship start date, birthdays, first date, custom countdowns | Custom cards/themes, richer reminders, annual reviews |
| **Couple Space home** | Days together, couple dashboard, private timeline, Love Bank shortcut | Decor, themes, flexible widgets |
| **Shared check-ins** | Joint goals, opt-in daily logs, progress calendar, ability to pause/leave | Advanced templates, friendly reviews, challenge packs |
| **Photo wall** | Voluntarily shared private photos, captions, dates, timeline | Layouts, exportable books, defined additional storage, optional AI organization |

A natural flow is **jointly agreed decision → voluntary shared goal → check-in → photo or note → anniversary/timeline/Love Bank memories**.

Check-ins must never become a surveillance or blame mechanism; no “who loves more” leaderboards. Plan fine-grained visibility and deletion controls for photos, unlinking access, data export, retention, backup, media moderation and storage costs before building a cloud gallery. Lifetime plans cannot promise infinite cloud storage.

### 5.1 Hand-drawn affection and double-tap quick nudges (new idea, Nov 8, 2026)

A future **Our Space** interaction could let one partner draw a heart, doodle, or handwritten note with a finger and send it privately to the currently linked partner. A **double-tap on a dedicated affection control** could open a set of affectionate quick messages, such as “Miss you ❤️”, “Love you 💕”, “What are you up to? 👀”, and “A little poke 🐾”.

When the recipient is active in the Mini Program, show a small dismissible in-app card. Otherwise keep the message in a private in-app inbox; **do not promise background or system-wide popups**. Any external notification must satisfy WeChat opt-in, subscription messaging, review, and platform rules. Include a single-tap accessible alternative, quiet hours/mute, anti-spam limits, validated active partner binding, access control, deletion/unlink behavior, and server-side idempotency for weak-network retries. Gesture placement, default-tap behavior, retention, and stroke-replay animation remain open design decisions.

This is **a proposed feature, not built, scheduled, or integrated with iMessage**. Preserve the existing V1 release/safety priorities.  
[Full idea backlog: affection doodles and quick nudges](../ideas/BTWN_Affection_Doodles_and_Quick_Nudges_2026-11-08.md)

## 6. Tentative phases, not delivery commitments

| Phase | Theme | Gate |
|---|---|---|
| **V1.0 pre-release** | Complete backend regression, HTTP security/IDOR/concurrency, privacy controls, production hosting and approval | **Current P0 focus** |
| **V1.1** | Couple Space homepage, anniversaries and countdowns | Privacy and data model ready |
| **V1.2** | Shared check-ins tied to mutually agreed plans | Both partners can pause, modify or leave |
| **V1.3** | Photo wall, albums, timeline | Secure object storage, quotas, retention and deletion |
| **V1.4** | Plus/Lifetime entitlements, payments, advanced templates and memory books | Pricing/payment eligibility and entitlement-policy validation; order may change |
| **V2.0** | Basic Cat Court and consensual challenge cards | Safety, consent, interaction research; early unpaid prototype can happen sooner |
| **V2.1** | AI Cat Judge, communication coach, configurable dialogue rounds | AI reliability, privacy, safety and operational cost review |
| **Exploratory / version TBD** | Affection doodles, double-tap messages, in-app gentle nudges | Validate interaction design, notification opt-in, private storage, harassment controls, and weak-network idempotency |

Treat phase numbers as placeholders. A lightweight, non-payment Cat Court prototype could be explored sooner; do not derail release-critical V1 work.

## 7. Actual next engineering steps

This document is a **future product roadmap**, not a replacement for [`TODOLIST.md`](../../TODOLIST.md).

1. **Step 6.80.56:** Assess local SQLite backup and isolated restore safety without touching live data.
2. Address remaining production readiness: POST timeout, deployment database concurrency, privacy/deletion/export, HTTPS, monitoring and WeChat approval.
3. Follow with cross-couple IDOR, concurrency/weak-network cases, real two-account revision-modal verification, privacy controls and production infrastructure.

No payment system, new feature module, database migration, or public release is performed by this planning document.

## 8. Future PRDs to write when scheduled

- `docs/product/BTWN_MONETIZATION_PRD.md` — Entitlements, one-time purchases, shared access, subscription changes, refunds, payment verification.
- `docs/product/BTWN_CAT_COURT_PRD.md` — Dialogue rounds, verdict formats, safety routing, challenge decks, user consent and acceptance tests.
- `docs/product/BTWN_COUPLE_SPACE_PRD.md` — Anniversaries, check-ins, photos, access controls, lifecycle and media storage.

---

*Planning document based on the user's future-feature ideas; it does not indicate GitHub commit or push.*
