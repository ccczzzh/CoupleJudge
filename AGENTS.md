# AI Development Rules — BTWN / CoupleJudge

**Canonical rule entry:** this file (repository-root AGENTS.md).  
**Rule:** Every AI assistant, coding agent, human developer, script runner and reviewer working in this repository must follow these instructions.

## 1. Mandatory preflight — read before doing work

Do not start implementation, tests, retries, database work, Docker operations, refactoring or release preparation until you have:

1. Read the current root [TODO](TODOLIST.md). It is the single source of truth for current task status; do not rely on README snapshots, chat history or memory.
2. Identified and read the newest committed Daily Handover in docs/. Determine its date, commit and active restrictions. Do not assume a historical handover is current.
3. Read the current [Lessons Learned & Error Register](docs/LESSONS_LEARNED.md), including applicable open records. Review it before every task/script/test/retry and update it when an error or material deviation occurs.
4. Read the [Baseline Registry](docs/BASELINE_REGISTRY.json). Verify applicable identities and pins against the actual environment before using them. Registry entries are recorded references, not live verification or permission.
5. Read the [Development File Storage Standard CJ-STD-001](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) and follow its current version, including mandatory prechecks, evidence preservation, script source preservation, closeout and change controls.
6. Read the [Windows + Docker Daily Operating Procedure](docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md) before any Windows/Docker lifecycle or database-related work.
7. Read the [Whole-Program Scope Policy](docs/product/BTWN_PROGRAM_SCOPE_POLICY.md) and [V1.0 Release Scope](docs/product/BTWN_V1_0_RELEASE_SCOPE.md) before proposing or implementing product features.
8. Read relevant task-specific architecture, API, database, security, privacy, deployment and test documents linked from the [Documentation Index](docs/INDEX.md).
9. When work is shared across the owner's ChatGPT accounts/devices or multiple AI contributors, read and follow the [Multi-Account AI Collaboration Policy](docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md).
10. Follow the adopted central AI team assignments in the [Multi-Account AI Collaboration Policy](docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md): paid ChatGPT coordinates; Codex is the default repository implementer; Claude Web provides design/code drafts without assumed local execution or write access; free ChatGPT independently reviews actual diffs/evidence; Meta Muse is research-only; the owner retains merge and release approval. Role assignment never grants permission to bypass any project gate.

If any required source is unavailable, stale, contradictory or cannot be verified, state the gap and stop dependent normal implementation. Do not invent a replacement baseline, infer PASS, or silently continue.

## 2. Adopted AI team operating model

- Use one central coordinator: the owner's paid ChatGPT account. It creates bounded task briefs, tracks dependencies and reconciles findings; it does not approve its own work or merge PRs.
- Codex is the default repository-level implementation agent and must work on an isolated task branch with a PR. Claude Web is a design/code-drafting assistant; never assume it is Claude Code or has shell, local filesystem, test execution or direct GitHub write access.
- The owner's free ChatGPT account is the independent QA/security reviewer and must inspect the actual diff and evidence. Meta Muse is restricted to external research and must provide sources; it receives no repository write, secrets, user-data, database, Docker or production access.
- The owner is the Product Owner and sole final approver for PR merges, scope changes, risk acceptance and release decisions. AI contributors cannot self-approve or self-merge.
- One writer per file/task at a time. No parallel edits to the same file or branch. A second opinion is not permission, and multiple AI accounts do not increase the authority granted by any existing gate.

## 3. Authority and conflict resolution

- Actual current source code and current reproducible test evidence determine what is implemented and tested.
- Root TODO.md is the sole current development-status record.
- The newest committed Daily Handover records the last known operational state, restrictions and next step.
- Current approved scope/release documents govern product boundaries and release gates.
- CJ-STD-001, Lessons Learned and Baseline Registry govern development controls, error closure and technical identity.
- This file and tool-specific AI instruction files are entry points, not substitutes for the canonical documents above.
- When instructions conflict, apply the most restrictive current approved requirement. Ask the owner before resolving ambiguity that affects data, security, scope, architecture, release or operational safety.
- A later chat message, AI suggestion, generated patch or old plan does not automatically override a repository rule or release gate. Only explicit owner approval and required document synchronization can change a controlled decision.

## 4. Non-negotiable product principles

- BTWN is a private, low-risk couples' shared decision tool. It is not a social network, therapy product or authority that decides who is right.
- Preserve equal participation, independent expression, mutual confirmation and explainable decision logic.
- Do not expand V1.0 scope merely because a feature is easy or appears in an old roadmap. Follow the approved scope and change-control process.
- Do not add unnecessary analytics or collect behavioural/emotional profiling data. Minimize personal data and protect private proposals, reasons and decision history.
- Do not expose one partner's private/unsubmitted content to the other partner. Enforce authorization on the server, not only in the UI.

## 5. Data, security and privacy

- Treat user data, credentials, tokens, session material, database contents, private proposals, logs and backups as sensitive.
- Never commit passwords, API keys, tokens, private keys, connection strings, authentication verifiers, raw database dumps, private user data or sensitive logs.
- Do not put secrets in terminal transcripts, screenshots, test reports, issues, prompts or AI-generated documentation.
- Do not weaken authentication, authorization, ownership checks, privacy boundaries, retention/deletion controls or rate limits to make a test pass.
- Database schema changes, migrations, imports, writes, restores, credential changes and data deletion require explicit task authorization and the applicable backup/recovery gate.
- A backup is not proven valid until the required independent restore and verification evidence passes. Never label a backup or restore PASS based only on file existence, exit code or hash.
- Preserve existing data and failed evidence. Never overwrite the only copy of source, reports, backups or recovery evidence.

## 6. Docker, Windows and runtime safety

- Follow [CJ-STD-001](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) and the [Windows + Docker operating procedure](docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md).
- Begin with read-only inventory and verify exact container/image/network/volume identities and mounts against the current handover and registry.
- Start only explicitly authorized services needed for the task. Do not start every stopped container or historical/recovery environment.
- Do not stop, restart, recreate, prune, reset or remove protected containers, images, networks, volumes or Docker Desktop without explicit resource-specific authorization.
- Never run destructive cleanup such as docker system prune -a --volumes, docker volume prune, docker compose down -v or Docker Desktop Factory Reset in this project.
- Windows shutdown/restart normally stops Docker Desktop and running containers. It is a lifecycle event, not a harmless workaround. If a current handover restricts stopping a protected resource, do not shut down/restart Windows while that resource is running unless an explicit approved stop/recovery instruction covers it.
- Do not run production deployment, publish, release, destructive SQL or external side effects unless explicitly authorized.

## 7. Implementation and testing discipline

- Inspect the existing architecture and code before editing. Prefer the smallest coherent change; do not rewrite or refactor unrelated areas.
- Preserve module boundaries, API contracts, database ownership rules, naming conventions and existing approved technology decisions.
- Separate production code, experiments, test fixtures, patches and evidence as required by CJ-STD-001.
- Save complete executable source before running it. Record source path, version/hash, parameters, tool versions, inputs, outputs, exit status and evidence location as required by the standard.
- Do not execute unreviewed scripts copied from chat or generated code blindly. Explain the effect and destructive potential before asking the owner to run commands.
- Run relevant positive, negative, boundary, regression and security tests. Distinguish unit, isolated integration, staging and real two-account tests. A mock or isolated test is not production acceptance.
- Report exact commands, scope, results, failures, skipped tests and limitations. Never fabricate output, test evidence, hashes or PASS.
- Preserve original failures; append new evidence rather than rewriting history.
- Do not merge draft PRs, candidate branches or isolated test code into main or deploy them unless explicitly approved.

## 8. Documentation and Git discipline

- Before editing, inspect the current main branch version and related documents. Do not overwrite newer owner changes with stale local or chat copies.
- Every material decision or change must be reflected in the appropriate canonical document(s), including TODO, Daily Handover, Lessons Learned, Baseline Registry, scope/release files and standards as applicable.
- New documents MUST be linked from docs/INDEX.md and from relevant parent/entry documents (normally root README.md and this AGENTS.md). Related documents should link back where useful. Never create an orphan document.
- For work involving multiple ChatGPT accounts/devices or concurrent AI contributors, follow the [Multi-Account AI Collaboration Policy](docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md); GitHub is the shared source of truth, not cross-account chat memory.
- Keep links relative and verify that every new or changed link resolves to the intended repository path.
- Keep commits focused and descriptive. Do not force-push, rewrite history, delete branches or overwrite evidence without explicit approval.
- Do not claim a GitHub update succeeded until the remote file is read back and the content/links are verified.

## 9. Required response format for each task

Before changing anything, state briefly:
- the task and files/resources likely to be affected;
- the latest status/restrictions checked;
- whether the planned action is read-only, documentation-only, code-changing or state-changing;
- any approval or gate required.

After work, report:
- exact files changed and links;
- commit/branch and remote verification;
- tests actually run and exact scope/results;
- untested items, open risks and required next action;
- whether runtime, database, Docker, deployment or external systems were touched.

Do not say complete, safe, tested, backed up or released beyond the evidence actually obtained.

## 10. Project navigation

Start at [docs/INDEX.md](docs/INDEX.md). Key canonical sources:

- [Main TODO](TODOLIST.md)
- [Latest Daily Handover directory](docs/) — select the newest committed dated handover.
- [Lessons Learned](docs/LESSONS_LEARNED.md)
- [Baseline Registry](docs/BASELINE_REGISTRY.json)
- [CJ-STD-001 Development File Storage Standard](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)
- [Windows + Docker Daily Operating Procedure](docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md)
- [Whole-Program Scope Policy](docs/product/BTWN_PROGRAM_SCOPE_POLICY.md)
- [V1.0 Release Scope](docs/product/BTWN_V1_0_RELEASE_SCOPE.md)
- [Multi-Account AI Collaboration Policy](docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md)

Reading this file is only the start. The mandatory preflight requires reading the current source documents and verifying their revisions before each task.
