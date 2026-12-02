# Multi-Account AI Collaboration Policy

**Policy ID:** CJ-AI-COLLAB-001  
**Version:** 1.1  
**Effective date:** 2026-12-02  
**Status:** Active  
**Applies to:** The project owner’s multiple ChatGPT accounts and devices, other AI assistants, coding agents, human contributors and reviewers.

## 1. Purpose

This policy defines how multiple independent ChatGPT accounts, used on different phones and computers, can contribute to one CoupleJudge / BTWN project without relying on shared chat history or shared ChatGPT memory.

**GitHub is the canonical shared project workspace.** The repository's current committed files—not any individual account's conversation, memory, local notes or generated summary—are the source of truth.

This policy supplements and does not replace the repository-root [AGENTS.md](../../AGENTS.md), current [TODOLIST](../../TODOLIST.md), latest committed Daily Handover, [Lessons Learned](../LESSONS_LEARNED.md), [Baseline Registry](../BASELINE_REGISTRY.json), development standards, product scope or release gates.

## 2. Important account boundaries

- Separate ChatGPT accounts do not automatically share conversations, memory, uploaded chat files, tasks, connected apps, subscriptions or permissions.
- Signing into the same GitHub repository from different ChatGPT accounts does not synchronize their ChatGPT chat histories.
- An assistant must not claim it knows another account's decisions unless those decisions are present in the current repository or explicitly supplied in the current task.
- Each account must independently read the current repository instructions and applicable project documents before work.
- A free or paid ChatGPT plan does not change project authority, acceptance criteria or safety requirements. Feature availability may differ by account and device.
- Never share ChatGPT passwords, one-time codes, recovery codes, personal access tokens, API keys or other credentials between accounts or in prompts. Each account must use its own authorised GitHub connection or the owner's approved workflow.

## 3. Canonical sources and synchronization

Use the following priority:

1. Current source code and reproducible test evidence for implementation facts.
2. Root [TODOLIST.md](../../TODOLIST.md) for current task status.
3. The newest committed dated Daily Handover for last-known operational state, active restrictions and next steps.
4. [AGENTS.md](../../AGENTS.md), this policy and applicable development/security standards for working rules.
5. Approved product scope and release documents for product boundaries and release decisions.
6. Chat conversations and personal memory only as non-authoritative context.

Before starting, every account must independently complete the mandatory preflight in [AGENTS.md](../../AGENTS.md). If it cannot access a required file, it must stop dependent work and ask the owner to provide access or the exact document. It must not infer missing decisions from another account's likely conversation.

At task closeout, the contributing account must update the appropriate repository records, including TODO and Daily Handover when applicable. Record the task, changed paths, branch and commit/PR, tests actually run, evidence, unresolved risks and the next action. Never put secrets or private user data in these records.

## 4. Adopted central AI team and responsibilities

**Operating model:** Centralised. The project owner remains the Product Owner and final approver. The paid ChatGPT account is the single coordination point. The assignments below are the adopted default for this project; they do not grant repository, runtime or production permissions.

| Contributor | Adopted role | Primary responsibilities | Explicit boundaries |
|---|---|---|---|
| Project owner | Product Owner / Final Approver | Product priorities, scope decisions, risk acceptance, approval of PRs and release decisions | Retains final authority; AI recommendations are not approval |
| ChatGPT paid account | AI Project Manager / Technical Coordinator | Read current project state; define bounded task packets and acceptance criteria; assign work; reconcile competing proposals; maintain TODO/handover; monitor dependencies and release gates | Does not self-approve or self-merge; cannot waive scope, security, operational or release gates |
| Codex | Repository Coding Agent / Primary Implementer | Execute assigned code changes in an isolated branch; inspect repository; implement fixes; run authorised tests; prepare commits and PRs with evidence | One bounded task at a time; no direct main edits, self-merge, unapproved Docker/database/deployment actions or release decisions |
| Claude Web | Technical Design & Code-Drafting Assistant | Analyse architecture; propose implementation designs; draft code, patches, test plans and review responses; explain trade-offs | Treat as a web assistant, not Claude Code. Do not assume local filesystem, shell, test execution or direct repository write access. Any patch must be applied through the owner's approved workflow or an assigned coding agent |
| ChatGPT free account | Independent QA / Security Reviewer | Independently inspect actual diffs and source; review authentication, authorisation, relationship isolation, privacy, idempotency, failure paths, test coverage and acceptance evidence | Must inspect the actual branch/PR and evidence, not only a developer summary. Does not approve or merge |
| Meta Muse | Research Assistant (research-only) | Research official WeChat platform rules, privacy/deployment requirements, authoritative technical documentation and competitor/reference material; return source links, dates and concise findings | No code implementation, repository write, secrets, user data, database, Docker, deployment or production access |

**Codex is the default implementation executor** because the selected Claude mode is Claude Web, not Claude Code. Claude Web remains a strong design and code-drafting contributor. If Claude's product capabilities change, do not silently expand its permissions; the owner must approve a policy update first.

### 4.1 Task routing

- Architecture, priorities, task decomposition, dependency decisions and project status → ChatGPT paid coordinator.
- Repository-level implementation and authorised test execution → Codex.
- Complex design alternatives, code drafting, patch proposals and technical explanation → Claude Web.
- Independent diff, security, privacy and test-evidence review → ChatGPT free.
- External facts, official platform guidance and technical/market research → Meta Muse.
- Product scope, risk acceptance, PR merge and release approval → project owner only.

The coordinator may ask Claude Web for a design or patch before Codex implements it, but must identify which output is authoritative. Do not let both contributors independently edit the same files for one task.

### 4.2 Standard task lifecycle

1. **Coordinator brief:** ChatGPT paid records task ID, purpose, scope, acceptance criteria, source documents, permitted files/actions, prohibited actions, owner and expected evidence.
2. **Implementation:** Codex works in a dedicated branch. Claude Web may provide a design/patch proposal, but does not become a second concurrent writer.
3. **Evidence:** the implementer reports exact changed paths, commit/PR, commands actually run, test results, evidence locations, limitations and open risks. PREPARED is not PASS.
4. **Independent review:** ChatGPT free fetches the actual PR diff and relevant files, checks the acceptance criteria and evidence, and records findings as blocking/non-blocking.
5. **Coordinator reconciliation:** ChatGPT paid resolves comments, checks scope and current TODO/handover/gates, and presents a concise decision pack.
6. **Owner decision:** only the owner approves merge and any separately controlled side effect. After merge, the coordinator records the resulting commit and updates applicable project records.
7. **Research lane:** Muse may run in parallel only for non-sensitive research tasks; findings must include source URLs, publication/update dates where available, and a distinction between official facts and interpretation.

### 4.3 Independence and disagreement

- The QA reviewer must not rely solely on the implementer's summary. It must inspect the actual diff and the test evidence.
- Claude Web may challenge Codex's design, and Codex may identify flaws in a Claude proposal; neither proposal is authoritative until reconciled against repository rules and owner decisions.
- For security, data integrity, architecture, product scope or release-gate disagreements, stop the affected work and ask the owner. Do not average conflicting opinions.
- Do not assign two AI contributors to edit the same file or branch concurrently. Use one writer and separate reviewers.
- An AI role is a task responsibility, not a GitHub identity or proof of a human reviewer. Do not invent GitHub usernames or assign PR reviewers unless the owner has confirmed the actual account identity.

## 5. Task assignment and Git workflow

1. ChatGPT paid creates a bounded task packet with task ID, owner, contributor role, current main commit, relevant documents, exact scope, acceptance criteria, allowed actions, prohibited actions and required evidence.
2. Before work, the assigned contributor independently reads current `main`, [AGENTS.md](../../AGENTS.md), this policy and every applicable mandatory preflight document.
3. Codex is the default repository writer and uses one dedicated task branch, for example `ai/codex/<task-id>`. Do not use account email addresses or credentials in branch names.
4. Claude Web may prepare a patch or implementation proposal. Unless the owner has separately verified and authorised a specific repository integration, treat its output as a proposal to be reviewed/applied by Codex or the owner—not as a committed change.
5. ChatGPT free performs an independent review of the actual diff and evidence. It must not be the sole reviewer of a patch it authored.
6. Meta Muse research tasks use a separate research brief and deliver source links, dates, findings, confidence and unresolved questions. Research findings do not alter product scope or technical baselines automatically.
7. Open a PR to `main` for repository changes. Include purpose, changed files, task ID, acceptance criteria, tests actually run, evidence, limitations, risks and deferred work.
8. The coordinator reconciles review findings and checks current TODO, latest Handover and release gates. Only the owner approves and merges. No AI may self-approve, self-merge, force-push, rewrite history or bypass required checks.
9. After merge, record the merge commit and update applicable TODO/Daily Handover/standards. Every contributor must refresh from the new `main` before dependent work.
10. Do not let two contributors edit the same file or branch concurrently. If overlap or a changed blob is detected, stop, refetch and reconcile rather than overwriting newer work.

A direct documentation commit is permitted only when the owner explicitly authorises that specific exception. It is not the default workflow.

## 6. Conflict and duplicate-work control

- Before starting a task, search TODO, open PRs, recent commits and the latest Handover for work already assigned or completed.
- Treat the latest committed `main` as the shared baseline. Local branches and unmerged PRs are proposals, not current project state.
- If two accounts produce competing implementations or decisions, do not combine them automatically. Compare requirements, diffs, tests and risks; ask the owner to decide unresolved architectural or product conflicts.
- If a file changes after it was read, fetch it again and reconcile before writing. Never overwrite a newer blob using stale content.
- If an account discovers that another account has changed the same area, pause and coordinate rather than racing to commit.
- Record rejected alternatives only when they materially affect future work; do not clutter TODO with duplicate or speculative tasks.

## 7. Safety and permission boundaries

Multiple accounts do not collectively gain additional authority. The strictest current restriction applies to every account.

No account may independently perform any of the following without explicit owner approval and the required project gate:

- Docker or Windows lifecycle actions affecting protected resources;
- database writes, schema changes, migrations, imports, restores, credential changes or deletion;
- production deployment, publishing, release or external side effects;
- merging draft/candidate business code or changing release status;
- accessing, exporting or uploading secrets, private user data, raw database dumps or sensitive logs.

Do not use one account to bypass a restriction given to another account. A second opinion is not an approval. A task instruction must identify the permitted resources and action scope where stateful operations are involved.

## 8. Cross-account handoff template

Use this compact handoff when moving work between devices or ChatGPT accounts:

```text
Project: CoupleJudge / BTWN
Task:
Assigned role/account label:
Current main commit:
Working branch / PR:
Required source documents read:
Files changed:
Acceptance criteria:
Tests actually run and results:
Evidence locations:
Not tested / limitations:
Open risks or blockers:
Actions explicitly not authorised:
Next owner action:
```

Do not include account email addresses, passwords, tokens, private conversation exports or personal information in the handoff.

## 9. Startup prompt for another ChatGPT account

Paste this into a new ChatGPT conversation when beginning work on another phone or computer:

```text
I am continuing work on the CoupleJudge / BTWN GitHub repository using a separate ChatGPT account/device.

Before doing anything, read the repository-root AGENTS.md and the Multi-Account AI Collaboration Policy. Then complete every mandatory preflight item in AGENTS.md, including the current TODO, newest committed Daily Handover, Lessons Learned, Baseline Registry, applicable development standards, product scope and task-specific technical documents.

Treat the current committed GitHub repository as the only shared project source of truth. Do not assume this account shares chat history or memory with my other ChatGPT accounts. Check the latest main commit, existing branches and open PRs before proposing changes.

My assigned role is: [Coordinator / Codex Implementer / Claude Web Design & Code Drafting / ChatGPT QA / Muse Research].
My assigned task is: [describe one bounded task].
My permitted scope is: [state files/actions allowed].
Do not edit the same file or branch concurrently with another account. Use an isolated branch and PR unless I explicitly authorise a small direct documentation commit.

Do not perform Docker lifecycle actions, database state changes, migrations, restore, deletion, deployment, release or other external side effects unless I explicitly authorise the exact action and all project gates pass. Report missing access, uncertainty and blockers rather than guessing.
```

## 10. Maintenance

- This policy is a project governance document, not a technical integration that synchronizes ChatGPT accounts automatically.
- Update it only through an owner-approved documentation change.
- Keep its links discoverable from [AGENTS.md](../../AGENTS.md), [docs/INDEX.md](../INDEX.md) and the root [README](../../README.md).
- If this policy conflicts with a newer approved safety restriction or the current handover, apply the stricter restriction and ask the owner before proceeding.

---

**Team configuration adopted:** approved by the project owner on 2026-12-02 (centralised coordination; Codex implementation; Claude Web design/code drafting; ChatGPT free independent QA; Meta Muse research-only). This policy update is documentation-only; it does not authorise application-code, database, Docker, deployment or release activity.
