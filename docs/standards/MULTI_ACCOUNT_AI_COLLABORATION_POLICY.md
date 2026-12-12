# Multi-Account AI Collaboration Policy

**Policy ID:** CJ-AI-COLLAB-001  
**Version:** 1.1  
**Effective date:** 2026-12-02  
**Status:** Active  
**Applies to:** The project owner’s multiple ChatGPT accounts and devices, separate conversations/projects/workspaces within one account, other AI assistants, coding agents, human contributors and reviewers.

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
2. Root [TODOLIST.md](../../TODOLIST.md) for current P0 task status; [Deferred Development](../../DEFERRED_DEVELOPMENT.md) for non-P0 classification and status when relevant.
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

Documentation and test-planning are bounded responsibilities within these assignments; preserve historical records, and never present planned tests as executed. A separate account/session independently inspects actual diff/evidence; a reviewer does not approve its own patch. Role labels are not GitHub identities or permissions. Reuse the existing task workflow below, rather than imposing a second lifecycle. The Owner retains final merge/release and risk/scope decisions; any explicitly delegated execution remains subject to Owner approval and existing gates.

## 5. Task assignment and Git workflow

1. The owner or coordinator defines one bounded task, acceptance criteria, relevant files and prohibited actions.
2. The assigned account reads current `main`, [AGENTS.md](../../AGENTS.md), this policy and all mandatory preflight documents.
3. Before editing, it checks the current branch, latest `main` commit and working-tree status. It does not assume another device has no uncommitted work.
4. Each independent implementation task uses its own clearly named branch, for example `ai/account-a/<task>` or `ai/account-b/<task>`. Branch names identify the task/device role, not private account credentials.
5. Do not have two accounts edit the same file or branch concurrently. Assign one writer per file/task. If work overlaps, coordinate first and divide the files or sequence the changes.
6. Push changes and open a Pull Request to `main`. Include purpose, changed files, acceptance criteria, tests/evidence, risks and any deferred work.
7. A reviewer independently reads the PR diff and relevant source files, checks conflicts and evaluates evidence. CI success alone does not prove product acceptance.
8. Only the owner or an explicitly authorised maintainer approves and merges. Do not self-merge, force-push, rewrite history or bypass required checks unless separately authorised.
9. After merge, each active device/account synchronizes from the new `main` before starting dependent work. If a branch is behind, update it using the approved non-destructive Git workflow; do not overwrite newer work.

For a tiny owner-approved documentation correction, a direct commit may be explicitly authorised. That exception must not become the default for application code, database, security, deployment or release changes.

## 6. Conflict and duplicate-work control

- Before starting a task, search TODO, open PRs, recent commits and the latest Handover for work already assigned or completed.
- Treat the latest committed `main` as the shared baseline. Local branches and unmerged PRs are proposals, not current project state.
- If two accounts produce competing implementations or decisions, do not combine them automatically. Compare requirements, diffs, tests and risks; ask the owner to decide unresolved architectural or product conflicts.
- If a file changes after it was read, fetch it again and reconcile before writing. Never overwrite a newer blob using stale content.
- If an account discovers that another account has changed the same area, pause and coordinate rather than racing to commit.
- Record rejected alternatives only when they materially affect future work; maintain non-P0 alternatives in Deferred Development, not TODO. Do not clutter TODO with duplicate or speculative tasks.
- Apply the same one-writer and conflict-check rules to separate conversations/workspaces within one account. Use the existing TODO or approved claim/PR record with task, session/role label, branch/base, permitted file paths and status; record handover/reassignment when needed. These records are coordination metadata, not a technical lock or authorization. Do not invent workspace identities or maintain a duplicate task/file registry. The optional CJ-AIMS registry proposal in [PR56](https://github.com/ccczzzh/CoupleJudge/pull/56) remains a deferred candidate, not an active requirement.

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

**Initial adoption:** approved by the project owner on 2026-12-02. The initial policy and navigation updates are documentation-only; they do not authorise application-code, database, Docker, deployment or release activity.
