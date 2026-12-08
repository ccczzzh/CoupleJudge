# AI Development Rules — BTWN / CoupleJudge

**Central navigation entry:** [PROJECT_CONTROL_CENTER.md](PROJECT_CONTROL_CENTER.md) — read this first for project-wide routing and canonical links.  
**Canonical execution rule entry:** this file (repository-root AGENTS.md); read it immediately after the Control Center.  
**Rule:** Every AI assistant, coding agent, human developer, script runner and reviewer working in this repository must follow these instructions.

## 1. Mandatory preflight — read before doing work

Before any task, first read the repository-root [PROJECT_CONTROL_CENTER.md](PROJECT_CONTROL_CENTER.md), then read this AGENTS.md in full. Use the Control Center to route to the relevant canonical sources; it does not replace the mandatory requirements below.

Do not start implementation, tests, retries, database work, Docker operations, refactoring or release preparation until you have:

1. Read the current root [TODO](TODOLIST.md). It is the single source of truth for current task status; do not rely on README snapshots, chat history or memory.
2. Identified and read the newest committed Daily Handover in docs/. Determine its date, commit and active restrictions. Do not assume a historical handover is current.
3. Read the current [Lessons Learned & Error Register](docs/LESSONS_LEARNED.md), including applicable open records. Review it before every task/script/test/retry and update it when an error or material deviation occurs.
4. Read the [Baseline Registry](docs/BASELINE_REGISTRY.json). Verify applicable identities and pins against the actual environment before using them. Registry entries are recorded references, not live verification or permission.
5. Read the [Development File Storage Standard CJ-STD-001](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) and follow its current version, including mandatory prechecks, evidence preservation, script source preservation, closeout and change controls.
6. Read the [Windows + Docker Daily Operating Procedure](docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md) before any Windows/Docker lifecycle or database-related work.
7. Read the [Whole-Program Scope Policy](docs/product/BTWN_PROGRAM_SCOPE_POLICY.md) and [V1.0 Release Scope](docs/product/BTWN_V1_0_RELEASE_SCOPE.md) before proposing or implementing product features.
8. Read relevant task-specific architecture, API, database, security, privacy, deployment and test documents linked from the [Documentation Index](docs/INDEX.md).
9. When work spans accounts, devices, AI contributors or separate conversations/workspaces of the same account, read the [Multi-Account AI Collaboration Policy](docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md); use its existing task/claim records and default role assignments.
10. Read the latest effective [shared development rules and ADGF](https://github.com/ccczzzh/Reusable-tools-and-code-files) (README, INDEX, CONTRIBUTING, STANDARD and applicable ADGF/assets) and the [Secure Development & Privacy Engineering Priority Policy](docs/security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md). Apply approved P0-only scope, delivery-first execution and minimum necessary workflow; retain all project-specific mandatory gates.

If any required source is unavailable, stale, contradictory or cannot be verified, state the gap and stop dependent normal implementation. Do not invent a replacement baseline, infer PASS, or silently continue.

## 2. Authority and conflict resolution

- Actual current source code and current reproducible test evidence determine what is implemented and tested.
- Root TODOLIST.md is the sole current development-status record.
- The newest committed Daily Handover records the last known operational state, restrictions and next step.
- Current approved scope/release documents govern product boundaries and release gates.
- CJ-STD-001, Lessons Learned and Baseline Registry govern development controls, error closure and technical identity.
- This file and tool-specific AI instruction files are entry points, not substitutes for the canonical documents above.
- When instructions conflict, apply the most restrictive current approved requirement. Ask the owner before resolving ambiguity that affects data, security, scope, architecture, release or operational safety.
- A later chat message, AI suggestion, generated patch or old plan does not automatically override a repository rule or release gate. Only explicit owner approval and required document synchronization can change a controlled decision.

## 3. Non-negotiable product principles

- BTWN is a private, low-risk couples' shared decision tool. It is not a social network, therapy product or authority that decides who is right.
- Preserve equal participation, independent expression, mutual confirmation and explainable decision logic.
- Do not expand V1.0 scope merely because a feature is easy or appears in an old roadmap. Follow the approved scope and change-control process.
- Do not add unnecessary analytics or collect behavioural/emotional profiling data. Minimize personal data and protect private proposals, reasons and decision history.
- Do not expose one partner's private/unsubmitted content to the other partner. Enforce authorization on the server, not only in the UI.

## 4. Data, security and privacy

- Treat user data, credentials, tokens, session material, database contents, private proposals, logs and backups as sensitive.
- Never commit passwords, API keys, tokens, private keys, connection strings, authentication verifiers, raw database dumps, private user data or sensitive logs.
- Do not put secrets in terminal transcripts, screenshots, test reports, issues, prompts or AI-generated documentation.
- Do not weaken authentication, authorization, ownership checks, privacy boundaries, retention/deletion controls or rate limits to make a test pass.
- Database schema changes, migrations, imports, writes, restores, credential changes and data deletion require explicit task authorization and the applicable backup/recovery gate.
- A backup is not proven valid until the required independent restore and verification evidence passes. Never label a backup or restore PASS based only on file existence, exit code or hash.
- Preserve existing data and failed evidence. Never overwrite the only copy of source, reports, backups or recovery evidence.

## 5. Docker, Windows and runtime safety

- Follow [CJ-STD-001](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) and the [Windows + Docker operating procedure](docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md).
- Begin with read-only inventory and verify exact container/image/network/volume identities and mounts against the current handover and registry.
- Start only explicitly authorized services needed for the task. Do not start every stopped container or historical/recovery environment.
- Do not stop, restart, recreate, prune, reset or remove protected containers, images, networks, volumes or Docker Desktop without explicit resource-specific authorization.
- Never run destructive cleanup such as docker system prune -a --volumes, docker volume prune, docker compose down -v or Docker Desktop Factory Reset in this project.
- Windows shutdown/restart normally stops Docker Desktop and running containers. It is a lifecycle event, not a harmless workaround. If a current handover restricts stopping a protected resource, do not shut down/restart Windows while that resource is running unless an explicit approved stop/recovery instruction covers it.
- Do not run production deployment, publish, release, destructive SQL or external side effects unless explicitly authorized.

## 6. Implementation and testing discipline

- Inspect the existing architecture and code before editing. Prefer the smallest coherent change; do not rewrite or refactor unrelated areas.
- Preserve module boundaries, API contracts, database ownership rules, naming conventions and existing approved technology decisions.
- Separate production code, experiments, test fixtures, patches and evidence as required by CJ-STD-001.
- Save complete executable source before running it. Record source path, version/hash, parameters, tool versions, inputs, outputs, exit status and evidence location as required by the standard.
- Do not execute unreviewed scripts copied from chat or generated code blindly. Explain the effect and destructive potential before asking the owner to run commands.
- Run relevant positive, negative, boundary, regression and security tests. Distinguish unit, isolated integration, staging and real two-account tests. A mock or isolated test is not production acceptance.
- Report exact commands, scope, results, failures, skipped tests and limitations. Never fabricate output, test evidence, hashes or PASS.
- Preserve original failures; append new evidence rather than rewriting history.
- Do not merge draft PRs, candidate branches or isolated test code into main or deploy them unless explicitly approved.

## 7. Documentation and Git discipline

- Before editing, inspect the current main branch version and related documents. Do not overwrite newer owner changes with stale local or chat copies.
- Every material decision or change must be reflected in the appropriate canonical document(s), including TODO, Daily Handover, Lessons Learned, Baseline Registry, scope/release files and standards as applicable.
- **Continuous documentation synchronization is mandatory during reading as well as execution.** Whenever you discover a material status change, completed/blocked task, new lesson/error/root cause/prevention, changed baseline, missing or stale rule, or documentation/link change, update the appropriate canonical file within the current authorized scope; do not leave it only in chat or defer it without reason.
- Route updates to the correct source: task status and evidence to `TODOLIST.md`; reusable lessons and error/root-cause/prevention records to `docs/LESSONS_LEARNED.md`; exact technical/environment identities to `docs/BASELINE_REGISTRY.json`; rules to the relevant standards/policies; scope and priority changes to the approved scope/priority documents; new or moved documents to `docs/INDEX.md` and relevant parent links.
- Mark a task complete only when its defined acceptance criteria are met and the required evidence is recorded. Do not infer completion from code being present, a commit existing, or a partial test passing.
- If the task is explicitly read-only, documentation writes are not authorized, evidence is insufficient, or an Owner decision is required, do not write or change status. Report the exact target file, proposed update, evidence gap/approval needed, and why it remains pending. This rule does not override scope, priority, approval, or least-privilege controls.
- After each authorized update, read the remote file back and verify content, links, and resulting commit; check cross-document consistency before closeout.
- New documents MUST be linked from docs/INDEX.md and from relevant parent/entry documents (normally root README.md and this AGENTS.md). Related documents should link back where useful. Never create an orphan document.
- For work involving multiple accounts, devices, conversations/workspaces or concurrent AI contributors, follow the [Multi-Account AI Collaboration Policy](docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md); use one writer per task/file and the current canonical coordination record. GitHub is the shared source of truth, not chat memory.
- Keep links relative and verify that every new or changed link resolves to the intended repository path.
- Keep commits focused and descriptive. Do not force-push, rewrite history, delete branches or overwrite evidence without explicit approval.
- Do not claim a GitHub update succeeded until the remote file is read back and the content/links are verified.

## 8. Required response format for each task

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

## 9. Project navigation

Start at the repository-root [PROJECT_CONTROL_CENTER.md](PROJECT_CONTROL_CENTER.md), then use [docs/INDEX.md](docs/INDEX.md) for the full document catalogue. Key canonical sources:

- [Main TODO](TODOLIST.md)
- [Latest Daily Handover directory](docs/) — select the newest committed dated handover.
- [2026-12-05 EOD handover](docs/BTWN_V1_0_Daily_Handover_2026-12-05_EOD.md) — R3.3 continuation; verify approval and latest main before use.
- [Lessons Learned](docs/LESSONS_LEARNED.md)
- [Baseline Registry](docs/BASELINE_REGISTRY.json)
- [CJ-STD-001 Development File Storage Standard](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)
- [Windows + Docker Daily Operating Procedure](docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md)
- [Whole-Program Scope Policy](docs/product/BTWN_PROGRAM_SCOPE_POLICY.md)
- [V1.0 Release Scope](docs/product/BTWN_V1_0_RELEASE_SCOPE.md)
- [Secure Development & Privacy Engineering Priority Policy](docs/security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md)
- [Multi-Account AI Collaboration Policy](docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md)

Reading this file is only the start. The mandatory preflight requires reading the current source documents and verifying their revisions before each task.
