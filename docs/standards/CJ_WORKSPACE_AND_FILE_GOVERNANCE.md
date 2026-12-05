# CoupleJudge — Workspace and File Governance Standard

**Standard ID:** CJ-AIMS-STD-001  
**Version:** 1.0  
**Date:** 2026-12-05 (Europe/London)  
**Status:** Candidate — Owner review required  
**Applies to:** All CoupleJudge / BTWN projects, AI assistants, accounts, conversations, workspaces, coding agents, reviewers and human contributors.

## 1. Purpose

This standard extends the [Multi-Account AI Collaboration Policy](MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md) to cover multiple independent workspaces and files, including multiple conversations under the **same AI account**.

It establishes a lightweight coordination model for:

- multiple AI platforms and contributors;
- multiple accounts on the same platform;
- multiple conversations, projects or task workspaces within one account;
- task-to-workspace and workspace-to-file traceability;
- single-writer file assignment, review separation and conflict avoidance;
- consistent handover between accounts, devices and AI systems.

The standard does not create an automatic synchronisation service, a technical file lock, a new task tracker or a replacement for existing project controls.

## 2. Authority and canonical records

The following authority model is mandatory:

| Record | Authority |
|---|---|
| Owner | Final authority for product decisions, scope, risk acceptance, PR approval/merge and release |
| Current committed GitHub `main` | Canonical shared project state |
| Pull Request | Proposed change; not canonical until merged |
| `TODOLIST.md` | Sole current development task and implementation-status record |
| Newest committed Daily Handover | Last-recorded operational state, restrictions and handover; it does not override newer verified evidence |
| `docs/LESSONS_LEARNED.md` | Error, root-cause, correction and retest lifecycle |
| `docs/BASELINE_REGISTRY.json` | Versioned identities and baseline references; not live verification or permission |
| `docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md` | Account-level AI roles, authority boundaries and cross-account Git workflow |
| This standard | Workspace identity, workspace lifecycle, file assignment and cross-workspace coordination |
| `docs/management/CJ_WORKSPACE_REGISTRY.json` | Compact index of configured contributors and active workspace/file assignments |

Conversation history, AI Memory, local notes, generated summaries and unmerged branch contents are not independent sources of project truth. Use them only as supporting context and reconcile them against the canonical repository records.

Do not duplicate TODO items, full handover narratives, lesson records, baseline data or source-code inventories in the workspace registry.

## 3. Definitions

- **Account:** A distinct user account on an AI platform. Two ChatGPT accounts remain separate even when used by the same owner.
- **Contributor:** An AI system or human role performing a bounded project function. A contributor may operate through an account.
- **Workspace:** One independently managed working context, such as a single ChatGPT conversation, a Claude project/conversation, a Codex task or a dedicated research context. A single account may own many workspaces.
- **Task:** A bounded unit of work recorded in the root TODO or another Owner-approved canonical task system. The registry stores a task reference, not a second copy of its status.
- **File assignment:** A declared access responsibility for a repository path within a workspace.
- **Primary writer:** The one contributor/workspace authorised to make the proposed change to a particular file in a given task/PR.

A workspace ID identifies a managed working context; it is not an account ID, a conversation transcript, a Git branch or a permission token.

## 4. Identity and naming rules

1. Assign each account a stable, non-personal label such as `ACC-CHATGPT-PAID` or `ACC-CHATGPT-FREE`.
2. Assign each contributor a stable ID such as `AI-CODEX` or `AI-CLAUDE-WEB`.
3. Assign each managed conversation/workspace a unique ID such as `CJ-WS-001`, `CJ-WS-002` and so on. Never reuse an ID for a different workspace.
4. Keep account identity and workspace identity separate. Several workspace records may reference the same `account_id`.
5. Workspace names should describe the purpose, for example `Project Coordination`, `Independent QA`, `V1.0 Documentation` or `Security Review`.
6. Do not store email addresses, passwords, access tokens, API keys, login codes, recovery details, private conversation exports or sensitive personal information in the registry.
7. Do not treat a platform subscription or account type as a grant of project authority. Roles and permissions come from the Owner-approved collaboration policy and the current task assignment.

## 5. Workspace registry

The canonical registry is [`CJ_WORKSPACE_REGISTRY.json`](../management/CJ_WORKSPACE_REGISTRY.json).

Each workspace record should contain only the metadata needed to coordinate work:

| Field | Purpose |
|---|---|
| `workspace_id` | Stable unique workspace identifier |
| `account_id` | Account label; multiple workspaces may share it |
| `contributor_id` | AI/human contributor performing the role |
| `workspace_name` / `workspace_type` | Human-readable purpose and context type |
| `role` | Assigned function for this workspace |
| `status` | Current workspace lifecycle state |
| `task_refs` | References to canonical TODO task IDs/headings |
| `branch` / `base_ref` / `base_commit` | Exact Git working baseline |
| `active_pr` | Open PR number/URL when applicable |
| `file_assignments` | Only the paths actively assigned to this workspace |
| `last_handover` | Reference to the latest relevant handover |

Register active workspaces and files that are being worked on, reviewed or handed over. **Do not enumerate every repository file.** Closed historical work is retained in Git commit/PR history; the registry is not an archive of every past conversation.

The registry may be empty for workspaces when none have been formally registered. Do not invent conversation titles, workspace URLs or assignments merely to populate it.

## 6. File assignment and conflict control

### 6.1 One primary writer per file

- A file may have **one primary writer** for a given active change.
- Other workspaces may be assigned `READ` or `REVIEW` access, but must not edit the same file concurrently.
- `WRITE` means the assigned workspace is the sole proposed editor on its task branch; it does not grant permission to alter `main`, merge a PR or bypass scope/release gates.
- A reviewer must independently inspect the actual diff and evidence. Review access is read-only; requested corrections must be routed to the assigned writer or explicitly reassigned.
- If work overlaps, pause and agree the file split or sequential order before editing.

### 6.2 Pre-edit conflict check

Before editing any assigned file, the contributor MUST:

1. fetch the latest `main` and identify its exact commit;
2. inspect open PRs and their changed filenames for overlapping work;
3. read the current file from the intended base branch;
4. check the workspace registry and any relevant active workspace/PR handovers;
5. confirm there is no other active primary writer for the same file;
6. create or use an isolated task branch from the verified baseline.

An `ACTIVE` registry entry is a coordination declaration only. It is **not** a GitHub lock, cannot prevent another contributor from writing, and cannot prove another AI has read the file. Open PR inspection, branch isolation, exact diffs and Owner review remain mandatory.

### 6.3 Pending and merged changes

- An unmerged PR is a proposal. Its changes do not become canonical merely because they appear in a workspace branch or registry candidate.
- Other workspaces MUST inspect open PR diffs when checking for conflicts; the committed registry alone may not show unmerged assignments.
- When a PR is merged, all dependent workspaces must fetch the new `main` and re-check their baseline before continuing.
- Do not resolve a conflict by overwriting another contributor's changes, force-pushing, deleting a branch or silently changing the PR base.

## 7. Standard workflow

### Start a task

1. The Owner or coordinator assigns a bounded task, objective, acceptance criteria, prohibited actions and intended reviewer.
2. The workspace completes the mandatory preflight in [`AGENTS.md`](../../AGENTS.md), including the current TODO, newest committed Daily Handover, Lessons Learned, Baseline Registry and applicable standards.
3. The contributor reads this standard and the registry when work spans multiple accounts, conversations, workspaces or files.
4. The workspace is registered with a unique ID. Add only relevant active file assignments.
5. Confirm the latest `main` commit and open-PR overlap before editing.

### Implement and review

1. Use one isolated branch per bounded task or coherent change.
2. Keep the changed-file set within the assigned scope.
3. Preserve the source, prior evidence and historical records. Do not include secrets, private user data, raw databases or unreviewed archives.
4. Open a PR with the task reference, baseline commit, changed paths, acceptance criteria, tests actually run, evidence, limitations and next action.
5. An independent reviewer inspects the exact PR head and relevant source/evidence; the implementer must not approve their own work.
6. Only the Owner or explicitly authorised maintainer may approve and merge. Draft, candidate or test-only PRs remain unmerged unless explicitly authorised.

### Close and hand over

Before a workspace is marked `CLOSED` or `ARCHIVED`:

- update the canonical TODO where task status or evidence changed;
- record branch, commit, PR and exact changed paths;
- distinguish tests run from tests proposed or not executed;
- record unresolved risks, blockers and actions not authorised;
- update the registry assignment status and handover reference in the same reviewed change where practical;
- ensure the next workspace starts from the latest verified `main`.

Do not mark a task complete just because a conversation ended or a PR was opened.

## 8. Workspace lifecycle values

Use these values consistently:

| Status | Meaning |
|---|---|
| `PLANNED` | Assigned but not yet started |
| `ACTIVE` | Currently working within an authorised task scope |
| `PAUSED` | Deliberately stopped; handover/baseline must be recorded |
| `BLOCKED` | Cannot proceed because a dependency, evidence or approval is missing |
| `CLOSED` | Task/workspace closeout is recorded |
| `ARCHIVED` | Retained for reference; no active assignment |

For file assignments, use `READ`, `WRITE` or `REVIEW` as the access value, and `PROPOSED`, `IN_PROGRESS`, `COMPLETED`, `BLOCKED` or `RELEASED` as the assignment status.

Do not use `ACTIVE` to imply that a task has passed review, tests or release gates.

## 9. Data minimisation and security

- Store identifiers, labels, task references, repository-relative paths, branch names, commit SHAs, PR references and status only where needed.
- Never store secrets, session credentials, private user content, raw chat transcripts, personal account identifiers or user-data exports.
- Do not paste private project data into an AI workspace that is not authorised for it.
- Apply the existing security, privacy, access-control, backup, retention and release requirements unchanged.
- This governance system does not authorise database access, Docker operations, production deployment, credential changes, destructive actions or release.
- If a workspace cannot access a required source or cannot verify the baseline, it must report the gap and stop dependent work rather than reconstructing state from memory.

## 10. Limitations and maintenance

This is a human/AI operating standard backed by GitHub records. It does not technically synchronise conversations, memories, files or permissions across AI platforms. It cannot enforce a file lock or guarantee that an AI tool has loaded every instruction. Contributors must explicitly read the required files and use GitHub branches/PRs to make changes reviewable.

Keep this standard lightweight. Reuse the existing TODO, Lessons Learned, Baseline Registry, Daily Handover and multi-account policy. Add automation or dashboards only after a separately approved need and acceptance criteria exist.

New workspace/file-governance rules require Owner approval and a reviewed PR. The Owner remains the final authority for changes to this standard and the registry.

---

**Owner approval:** Pending. This candidate does not change application implementation status, V1.0 scope or release gates.
