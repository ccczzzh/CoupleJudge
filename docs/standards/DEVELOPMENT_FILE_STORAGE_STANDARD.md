# CoupleJudge — Development File Storage Standard

**Standard ID:** CJ-STD-001  
**Version:** 1.10  
**Effective date:** 2026-12-05  
**Status:** Active  
**Scope:** All CoupleJudge / BTWN development, testing, security review and release-preparation work, including B4, B5 and subsequent stages.

## 1. Purpose / 目的

统一开发成果、测试证据、补丁、备份及文档的保存位置，避免重要文件分散在 Windows Temp、Desktop 或 Downloads 中，确保开发过程可追溯、可恢复，且隔离实验不会意外修改正式代码。

## 2. Canonical project root / 默认项目根目录

The default Windows working root is:

```text
E:\Code\Unity Hub\Code\CoupleJudge
```

All new PowerShell development and test scripts MUST use the following canonical variables by default:

```powershell
$ProjectRoot = "E:\Code\Unity Hub\Code\CoupleJudge"

$StageDir   = Join-Path $ProjectRoot "Development\Stage"
$ReviewDir  = Join-Path $ProjectRoot "Development\Review"
$PatchDir   = Join-Path $ProjectRoot "Development\Patches"
$TestDir    = Join-Path $ProjectRoot "Testing"
$BackupDir  = Join-Path $ProjectRoot "Backups"
$ReportDir  = Join-Path $ProjectRoot "Testing\Reports"
$DocDir     = Join-Path $ProjectRoot "Documentation"

$ScriptDir  = Join-Path $TestDir "Scripts"
$RunDir     = Join-Path $TestDir "Runs"
$EvidenceDir = Join-Path $TestDir "Evidence"
$ArchiveDir = Join-Path $DocDir "Archive"
$ToolsDir   = Join-Path $ProjectRoot "Tools"
```

Scripts MUST validate the project root before writing files, use path-safe APIs (such as Join-Path and -LiteralPath), and create only the required output directories. An alternate root may be used only through an explicit, validated override for another machine or CI environment; repository-relative paths remain portable. Do not silently fall back to C: or Temp if the configured root is unavailable.

## 3. Directory classification / 文件分类

| Relative directory | Required purpose |
| --- | --- |
| `backend/` | 正式后端工作树；实验代码不得直接覆盖 |
| `Development/Stage/` | 隔离开发、实验代码、候选整合版本 |
| `Development/Review/` | 源码审查包、审查 ZIP、代码差异清单 |
| `Development/Patches/` | 候选补丁及补丁生成工具 |
| `Testing/Scripts/` | 可复用测试脚本、启动器、诊断探针 |
| `Testing/Runs/` | 每次独立测试运行的完整目录、stdout、stderr、result JSON |
| `Testing/Reports/` | 测试总结、回归报告、验收报告 |
| `Testing/Evidence/` | 安全证据、事件追踪、脱敏日志 |
| `Backups/` | 修改前备份及可恢复快照 |
| `Documentation/` | 本地开发文档、架构、进度及安全规范 |
| `Documentation/Archive/` | 归档清单、文件来源与目标位置、SHA256 校验记录 |
| `Tools/` | 测试辅助工具与受控依赖文件 |

Repository-controlled documentation remains in the repository's established `docs/` structure; this standard is maintained at `docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md`. Local working documentation and archive outputs use the directories above.

## 4. Naming and preservation / 命名与保留

- Use a milestone, revision and unique run identifier, e.g. `B4_Review_20261125_205338` or `B5_R1_20261125_210000_a1b2c3`.
- R1, R2, R3, R4 and later revisions MUST remain separate. Never overwrite previous evidence, reports or stage baselines.
- Each test run MUST have its own directory under Testing/Runs; preserve the internal directory structure and relevant script/version references.
- Important deliverables MUST be saved to their designated project directories. Temp, Desktop and Downloads MUST NOT be the final storage location. Temp is allowed only for disposable scratch files; required evidence must be retained before cleanup.
- For recovery of existing Temp/Desktop/Downloads artifacts, copy first, verify source and destination SHA256 and size, record failures and exclusions, and retain originals until integrity is verified and deletion is separately authorized.
- Do not move active virtual environments or dependency directories without checking their path dependencies and reproducibility.

## 5. Test evidence and security / 测试证据与安全

Each security test run SHOULD retain, where applicable: script and source baseline hashes, dependency versions, execution parameters (without secrets), stdout/stderr, exit code, result JSON, test limitations, cleanup results and the final diagnostic or release-gate status.

- Isolate experiments from production code, databases and real user data. No automatic production deployment or production database changes.
- Record diagnostic success separately from production acceptance. Preserve OPEN / NO-GO release blockers until the applicable formal acceptance criteria are met.
- Never commit credentials, private keys, .env files containing secrets, raw user data, database dumps, virtual environments or unreviewed archives. File-name filters alone are not proof that a file is safe to commit.
- Keep bulky or sensitive local runs, backups, archives and dependency binaries outside Git tracking; use appropriate .gitignore rules or local Git exclusions, and verify that they are not staged or already tracked. Review and redact evidence before sharing.
- Commit reviewed standards, source code, necessary reproducible test scripts and approved documentation through the normal repository workflow. Do not automatically upload local archive contents to GitHub.

## 6. Implementation and acceptance / 执行与验收

For every new development or security stage (B4, B5 and later), the mandatory Lessons Learned review and error lifecycle in §9 apply before and throughout work:

1. Identify the project root, output category, revision and unique run directory.
2. Create outputs in the designated project directory; do not overwrite earlier revisions.
3. Preserve the original production working tree unless an explicitly approved integration task requires a change.
4. Record the generated paths, test result, limitations, and relevant SHA256 verification.
5. Update the milestone progress and acceptance record; report incomplete work honestly.
6. Verify that no sensitive or unapproved local artifacts are staged for Git.

This standard defines the required workflow. It does not itself create local directories, migrate existing files, modify Git exclusions, change application code, or enforce compliance automatically.

### 6.1 Delivery-first execution and strict process minimization / 源码交付优先与严格流程最小化

Owner instruction, 2026-12-05. Apply the latest effective [ADGF and reusable development rules](https://github.com/ccczzzh/Reusable-tools-and-code-files) with the current approved project rules. These controls apply to development and governance themselves.

1. **Source delivery first / 源码开发优先：** Prioritize implementation of approved, necessary P0 functionality, root-cause bug fixes and required tests. Spend execution time and token budget on actual deliverables rather than avoidable coordination. Use Ponytail (minimum complete change) and Reuse First; do not develop optional improvements or introduce unnecessary dependencies or refactors.
2. **Strict process minimization / 治理流程最小化：** Cancel unnecessary steps first; combine necessary preflight, deduplication, authorization, review, evidence and record updates where the approved rules allow. Reuse still-applicable prior checks, tests, approvals, code and evidence with explicit scope and validity; verify only the affected delta and any mandatory fresh checks. Do not invent extra steps, batches, approvals, reports or files. Any proposed addition must identify the mandatory P0 need, omission impact, scope and authority before execution.
3. **Anti-recursion / 禁止治理递归：** Governance serves delivery. Do not turn routine governance, error recording, handover, baseline comparison or efficiency improvements into separate development projects or recursive governance tasks. Reuse existing canonical records and workflows. No new governance standard, management file or batch merely to implement this efficiency instruction.
4. **Blocker discipline / 区分阻塞与非阻塞：** Pause dependent work only for a real blocker affecting current P0, core functionality, safety/privacy/data integrity, permissions or mandatory acceptance. Record non-blocking findings in existing records as applicable; defer them without interrupting authorized work. Independently ready, non-conflicting authorized P0 work may proceed if applicable project gates permit. Never relabel a mandatory gate as non-blocking to bypass it.
5. **Continuous authorized execution / 连续自动推进：** Follow the established dependency order. After a task satisfies its required gates, proceed directly to the next ready, already authorized P0 without duplicate approval or a forced status-only stop. Stop at real blockers, new authority requirements or mandatory independent review/approval; do not extend scope or self-approve. Avoid unnecessary repeated summaries while preserving required records and evidence.
6. **Completion and progress / 及时终止与真实进度：** When all approved P0 work is complete, stop normal development and enter final acceptance; do not automatically start P1/P2 or create work to use remaining tokens. Measure progress by implemented and verified core functionality, resolved defects and remaining mandatory release gaps, not by counts of batches, PRs, documents, approvals or tests. Report actual outcomes and untested/blocked items separately.

All six controls preserve existing mandatory CJ-STD-001 §§7, 9–12, approved security/privacy/data-protection, independent review, authorization, baseline, testing, integration and release requirements. This documentation amendment does not authorize any runtime operation or new development scope, change any technical/operational baseline, accept prior missing reviews, or create an additional R3.3 prerequisite; apply it after required document review and authorized merge/readback, without repeating still-valid technical evidence merely because governance text changed.

## 7. Mandatory daily closeout / 每日开发结束强制交接

Effective 2026-12-01, as confirmed by the project owner, every development day MUST complete and record the following four items before marking daily closeout complete. This is a development workflow requirement, not an automatic scheduled service and not release authorization.

| No. | Required action | Acceptance evidence |
| --- | --- | --- |
| 1 | 更新主 TODOLIST（仅 P0；非 P0 事项变化同步 [延迟开发内容](../../DEFERRED_DEVELOPMENT.md)） | 当日完成/失败/待办、实际验收范围、未关闭风险及下一步；核对 main 回读内容和 commit |
| 2 | 生成 Daily Handover | 日期、阶段、实际结果、重要文件/证据索引、精确恢复入口、下一条命令及必要环境条件；提交并回读，保留旧交接 |
| 3 | 将通过审核的新增开发源码和脚本保存到 GitHub 独立 checkpoint 分支 | 本地增量清单、逐文件内容审阅、秘密及隐私检查、明确排除清单、分支/commit、远端内容核验；未审核项不得上传 |
| 4 | Verify E-drive assets and GitHub checkpoint recovery | Reviewed file inventory, size and SHA256 verification, remote commit and isolated restore results; local-only assets and recovery limitations explicitly recorded |

### 7.1 Git checkpoint safety

- Start with a read-only inventory of Development/Stage, Development/Review, Development/Patches, Testing/Scripts and any relevant untracked or Downloads deliverables. Distinguish already tracked, new or changed, local-only, excluded and missing files. Preserve original paths and active dependencies.
- Review changes against the actual frozen candidate, not main alone. Use a dedicated checkpoint branch (suggested naming: checkpoint/YYYY-MM-DD-<milestone>, with a unique revision if needed); do not merge main, force-push, rewrite existing history, or deploy production as part of daily closeout.
- Commit only reviewed source, reproducible scripts, approved documents and redacted indexes. Inspect staged content, including binary/archive exclusions. Never upload credentials, raw user data, private logs, database dumps, unreviewed ZIP files, or backups to GitHub. A private repository is not a substitute for encryption or review.
- Verify remote branch head, intended file list and content fingerprints after push. If review or push is incomplete, record it as PENDING or FAIL, not PASS. If there are no eligible changes, record verified NO_CHANGE with the prior checkpoint reference and reasons.

### 7.2 E-drive storage and GitHub recovery

- The owner-approved storage policy effective 2026-12-01 uses the canonical E-drive project root and GitHub only. Mandatory F-drive daily backups are discontinued.
- Existing F-drive backups remain historical evidence. Do not delete, overwrite or modify them.
- Preserve required development assets, test evidence, documentation, dependencies, local snapshots and consistent database backups in their designated E-drive directories.
- Preserve important pre-change snapshots and unique revisions. Copy and verify recovered files before any separately authorized cleanup.
- Upload only reviewed source, reproducible scripts, approved documentation and redacted indexes to GitHub. All existing confidentiality and checkpoint rules in section 7.1 remain mandatory.
- Never upload credentials, private keys, database dumps, raw user data, private logs or unreviewed archives.
- Record relative paths, sizes, SHA256 fingerprints, exclusions and verification errors for approved checkpoint assets.
- Verify remote checkpoint commit, file contents and actual recovery into an isolated E-drive directory. Do not overwrite the active working tree.
- Local-only assets are not independently protected against E-drive failure. Record this limitation explicitly.
- Consistent database backups and isolated database recovery remain mandatory before relevant risky operations, especially stopping volatile databases. Store these locally on E. Do not copy live database files without a verified consistency mechanism.
- GitHub source recovery does not constitute database recovery or runtime acceptance.
- Retain historical evidence and failed reports. No destructive cleanup is authorized.


### 7.3 Daily status and recovery record

Each daily handover must identify the four items individually as PASS, PENDING, FAIL or justified NO_CHANGE/N/A (only where genuinely applicable), with evidence references and next action. Daily closeout is COMPLETE only if all four required actions have verified results or a justified non-applicability; a normal shutdown may still occur with a recorded INCOMPLETE closeout. Do not label unexecuted work PASS. Record the checkpoint commit and local snapshot/manifest and remote recovery references without exposing private paths/keys where inappropriate. The next session starts by checking the current main TODO, latest handover, active standards, latest Lessons Learned register (§9) and baseline registry (§10), then addresses outstanding backup risks before further business mutations as applicable. Item 1 must also verify that all failures and repair/retest evidence for the day are reflected in the register; an incomplete register means item 1 is not PASS.

Initial adoption: 2026-11-27 TODO/handover exist, but checkpoint and verified independent backup were not completed. On 2026-11-28 the old B5 tmpfs database was confirmed reinitialized with no business tables; no verified old backup was found in the scanned scope. Preserve historical evidence, complete RECOVERY-R0 asset protection, and separately approve a new persistent test epoch if no valid old backup is found. A volatile database requires a consistent backup and verified recovery BEFORE stopping it. Do not infer persistence from container ID or health. No backup or checkpoint is implied by this standard update.

## 8. Change control / 版本管理

Changes to directory conventions, retention rules, or allowed exceptions MUST be documented in a new revision of this standard and committed to GitHub. The latest approved revision on main is the default for all future CoupleJudge development scripts and test instructions; retain exact historical revision references for reproducibility.

| Version | Date | Change |
| --- | --- | --- |
| 1.0 | 2026-11-25 | Initial canonical E-drive storage, classification, evidence retention and Git safety standard. [Original revision](archive/DEVELOPMENT_FILE_STORAGE_STANDARD_v1.0.md) |
| 1.1 | 2026-11-28 | Mandatory five-item daily closeout with encrypted backup. [Original revision](archive/DEVELOPMENT_FILE_STORAGE_STANDARD_v1.1.md) |
| 1.2 | 2026-11-28 | Owner-selected unencrypted local development backups on independent F: USB disk; retain integrity, recovery and Git confidentiality gates; clarify volatile DB pre-stop protection. [Original revision](archive/DEVELOPMENT_FILE_STORAGE_STANDARD_v1.2.md) |
| 1.3 | 2026-11-30 | Owner-mandated pre-development Lessons Learned review and immediate error recording, repair/retest update, verification and daily reconciliation (§9); existing five-item closeout preserved. [Original revision](archive/DEVELOPMENT_FILE_STORAGE_STANDARD_v1.3.md) |
| 1.4 | 2026-11-30 | Mandatory canonical baseline registry lookup, update, retirement and evidence-based verification (§10). |
| 1.5 | 2026-12-01 | Owner-approved E-drive and GitHub storage policy; discontinue mandatory F-drive backups; four-item daily closeout; preserve checkpoint, SHA256, recovery, confidentiality, Lessons Learned and baseline gates. |

| 1.6 | 2026-12-01 | Owner-approved mandatory source-before-execution, reproducible algorithm provenance, final report and daily traceability (§11); prior v1.5 policy retained. [Exact v1.5 revision](https://github.com/ccczzzh/CoupleJudge/blob/9257d27308fbdb87d2987addc25b0f3dcaa04482/docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) |
| 1.7 | 2026-12-02 | Owner-approved Docker/Windows daily lifecycle: pre-start checks, controlled container startup, database protection before Windows shutdown/restart, and post-reboot verification (§12). No Docker execution or database mutation is authorized by this documentation change. |
| 1.8 | 2026-12-02 | Expand Docker daily operating instructions with explicit Windows shutdown/restart steps, read-only inspection, volume protection and precedence of active recovery restrictions. |
| 1.9 | 2026-12-02 | Add a linked Windows + Docker operator procedure with explicit stop conditions for Windows shutdown/restart while protected resources or unresolved database recovery risks remain; no runtime operation authorized. |
| 1.10 | 2026-12-05 | Owner-directed delivery-first execution and six strict process-minimization controls (§6.1); preserve all mandatory safety, evidence, review and release gates. Documentation only. |

## 9. Mandatory Lessons Learned gates / 强制经验复用与报错闭环

Effective 2026-11-30, explicitly required by the owner. These are mandatory workflow gates for human and AI-assisted work, not optional recommendations or automated enforcement. Canonical register: [LESSONS_LEARNED.md](../LESSONS_LEARNED.md) on main. Applies to every development session and every new task/subtask, script draft/revision, test, retry, diagnostic, integration, environment or database operation, even when no business code is changed.

### 9.1 Lessons Learned Pre-development Review (CJ-STD-001 §9.1)

Before preparing or executing work, MUST retrieve the current main TODO, active applicable standards, current Lessons Learned register and baseline registry (§10) from the repository, confirm branch revision/content, and review relevant historical failure records, confirmed fixes, prevention rules and open risks. Do not rely solely on memory, an old handover or a stale local copy. For each new step/retry, repeat or verify the current revision and review applicability to the changed scope. Record the review before implementation with evidence, not just a claim of having read it:

- Reviewed register revision and main commit; task/stage; applicable CJ-LL IDs and preventive controls, or an explicit reason no prior issue applies.
- Which verified helpers/fixes will be reused, which open risks block or constrain work, and which dependency/version, full command/argv, positive/negative/boundary and regression checks are required before side effects. Reuse within its proven scope only; never silently weaken an assertion or bypass an unresolved gate.
- Preserve exact resource baseline identities and before/after differences, separate stdout/stderr, primary/final failures and actual exit codes where relevant. Verify actual executable availability and required tool/options, not assumptions based on an image or similar command. Test new helpers on synthetic data before touching source assets where feasible. A paper/static check is not runtime acceptance.

If required records cannot be retrieved or relevant controls cannot be satisfied, mark the review BLOCKED or PENDING and stop normal implementation. Immediate protective actions needed to prevent harm remain within existing authorization and must be documented; this exception is not permission for destructive changes, new implementation or bypassing release gates. A review is not itself test execution or approval to expand scope.

### 9.2 Mandatory Error Recording and Closure (CJ-STD-001 §9.2)

Every observed error, test failure, unexpected exit, resource/configuration deviation, failed safety gate or important evidence deficiency MUST be recorded in the canonical register immediately in the current development workflow, before another implementation or retry. Preserve original evidence, actual stage/command/exit code, impact, known facts versus hypotheses, limitations and status. Repeated occurrence of the same problem appends a dated event to its existing ID; independent issues receive distinct IDs. Do not delete or rewrite original failures to appear successful. Record even script/assistant-generated failures, false-positive candidates and failed fixes.

After each diagnostic or attempted fix, MUST update the same record with cause (confirmed, suspected or unknown), how diagnosed, what changed and why, actual retest evidence (including failed tests), remaining risks and concrete prevention controls. Mark RESOLVED_SCOPED only when verified by actual appropriate retest; NOT_REPRODUCED is not root-cause confirmation or closure. Update TODO/handover and reusable-asset candidates where applicable; do not represent candidate assets as independently verified.

Publish reviewed, redacted register updates to main via the approved documentation workflow and verify exact remote commit/content. If synchronization fails, explicitly record PENDING_SYNC, preserve evidence locally or in the current report, and do not claim the record was updated or proceed with a normal retry until it is reconciled. No secrets, raw authentication data, private logs or database contents may be uploaded. Git documentation changes do not authorize source, Docker, database or deployment changes.

### 9.3 Review and closure evidence / 最低记录格式

Every development instruction or result should expose the applicable gate state in a compact block (or equivalent structured report):

| Gate | Required evidence |
| --- | --- |
| LL_PRECHECK | PASS/BLOCKED/PENDING, register version + commit, relevant IDs, prevention applied and remaining risks |
| LL_ERROR_RECORD | UPDATED / NO_NEW_ERROR / PENDING_SYNC, issue ID(s), actual report and remote commit if updated |
| LL_RETEST | PASS_SCOPED / FAIL / NOT_REPRODUCED / NOT_EXECUTED as applicable, cause evidence, corrective action and residual risks |

At daily closeout reconcile every reported failure and repair against the register, master TODO and daily handover as part of existing item 1 (no silent change to the four-item requirement). The register is a living project knowledge base and does not replace raw local test evidence. Compliance is checked per task; no scheduled background process or automatic enforcement is implied.

## 10. Mandatory Baseline Registry / 强制基线信息集中管理

Effective 2026-11-30, explicitly required by the owner. Canonical machine-readable source: [docs/BASELINE_REGISTRY.json](../BASELINE_REGISTRY.json), registry ID CJ-BASELINE-001. This is the single maintained lookup for reusable non-secret technical reference values: gate/report/script/file/manifest/archive/tool SHA256; Git commit/tree/blob/branch references; Docker container, image, network and volume identities; required names, paths and other explicitly evidenced runtime references. The registry does not replace original evidence, master TODO, Lessons Learned or authorization gates. Initial backfill scope and counts are recorded in the JSON; incomplete historical coverage must remain explicit.

### 10.1 Mandatory lookup before use (BASELINE_PRECHECK)

- Before preparing each task, script, test, diagnostic, retry or implementation that needs a fixed value, retrieve the latest main registry at a verified commit, with §9 review. Resolve the stable key, expected type, object, status, source evidence and applicable stage. Do not copy values from an old chat, old script, memory or a superseded record when the registry is available. Prefer machine parsing (PowerShell ConvertFrom-Json / Python json), not manual transcription. Pin the reviewed registry revision and source commit in each run/report; do not silently refresh pins mid-run.
- Validate exact format (64 hex for SHA256, full container/network IDs; image ID retains sha256: prefix; Git object IDs are separately typed), correct object and namespace. Recompute file hashes or inspect actual resource identity, state and expected configuration before dependent operations. A registry entry is recorded evidence, not a fresh runtime verification, permission to start a container, or proof of restorability. Discover mutable branch heads live. Historical gate pins do not authorize a new epoch or release.
- Missing, ambiguous, inconsistent, unapproved, invalid or stale entries MUST block dependent normal implementation. Do not guess or replace a pin simply to get PASS. Read-only diagnostics and protective actions within existing authorization may use separately labeled historical/observed candidate values to investigate; never use a candidate as an approved execution baseline. Explicitly preserve previous and observed values, scope and open risk. The current bridge ID difference (CJ-LL-015) is an example; no replacement baseline is approved by registry creation.

### 10.2 Mandatory update and retirement (BASELINE_UPDATE)

- As soon as a new relevant reference is obtained or a registered value changes, record it with stable key, type, object/path (where established), source evidence/run/date/commit, status and verification scope. Do this before the next dependent normal development step. When a change is merely observed, mark it OBSERVED_UNAPPROVED; when an approved operational pin changes, require evidence of identity, applicable authorization and an explicit transition. A new hash for a distinct artifact/version is not automatically a replacement for an immutable historical report.
- When an existing value is no longer required or is superseded, remove it from the active lookup by status/active-key transition; retain its prior value, date, source, reason and successor in the registry history or exact archived prior revision. Do not destroy old evidence or silently overwrite an earlier baseline. Keep current and historical values distinguishable. Update dependent scripts/references deliberately and revalidate. Do not publish passwords, tokens, authentication verifiers, private keys, raw DB contents, private logs, personal IDs or secrets disguised as hashes. A private repo does not waive confidentiality review.
- Version the registry, update counts, review the exact change, publish through the approved main documentation workflow (non-force), verify remote commit and content, and synchronize TODO/Lessons Learned if the change relates to a failure, correction or gate. If sync fails, record PENDING_SYNC; block dependent normal implementation. Daily closeout item 1 also reconciles new, changed and retired references; the four-item closeout in section 7 applies. No scheduled or automatic enforcement is implied.

### 10.3 Required run/report evidence

| Gate | Required evidence |
| --- | --- |
| BASELINE_PRECHECK | PASS / BLOCKED / PENDING / N/A (reason); registry version and commit; keys/types used; actual recheck scope; historical/observed restrictions |
| BASELINE_UPDATE | UPDATED / NO_CHANGE / PENDING_SYNC; new/changed/retired keys, evidence and remote commit when updated |

For a new task, record these alongside LL_PRECHECK, LL_ERROR_RECORD and LL_RETEST. A document-only update is not an actual Docker or file verification. Original failure records and release gates remain unchanged unless independently accepted.

## 11. Mandatory executable-source preservation and reproducibility / 强制源码留存与可复现性

Effective 2026-12-01, explicitly approved by the owner. Applies to all new human- or AI-generated development, diagnostic, test, repair, migration, backup and verification scripts, including PowerShell pasted from chat, helpers, generators, launchers and revised scripts.

### 11.1 Save before execution / 先保存后执行

- MUST save complete executable source to the designated E-drive project directory (§§2–4), with a unique version/path, before running it. Preserve the launcher and all relevant local helpers, templates, fixtures and dependency/version references. Do not rely on chat history, clipboard, console history, a hash alone, or a console-only report as source preservation. A minimal file-creation/bootstrap instruction may save an exact candidate without executing it; preserve that instruction and its provenance in the run record before dependent execution.
- Validate the project root and destination, reject unexpected links/overwrites, calculate actual source SHA256 and size, record version, source revision and applicable review/authorization; verify the same bytes immediately before execution. New revisions get separate files; never overwrite prior failure evidence. A draft, source hash or static review is not runtime PASS.
- Clearly separate executable commands from illustrative text, expected output and status fields; provide an explicit execution boundary. Do not present examples as runnable commands.

### 11.2 Run records and final report / 运行记录与末尾汇总

- Every run MUST preserve its source reference/hash, exact non-secret parameters, reviewed commit/registry/LL revisions, tool and algorithm versions, inputs/fixtures or safe references, result JSON, exit status, relevant stdout/stderr, limitations, and actual test results in its unique Testing/Runs directory. Sensitive inputs and raw logs remain local with appropriate access controls; do not copy secrets into reports. Preserve original failures and separate primary from cleanup/reporting failures.
- Output a consolidated FINAL REPORT at the end on success or handled failure, including status, evidence location/hash, applicable §9/§10 gates and safety scope. Record missing/unwritable evidence as failure or PENDING, never fabricate a report/hash or PASS. Unexpected process termination may prevent final output; retain available evidence and record the gap.
- Prefer offline positive/negative/boundary fixtures and validated reusable tools before side effects. Do not execute a historical runner merely to recover a function.

### 11.3 Algorithm provenance and baseline registry / 算法追溯与基线登记

- For reproducible computed baselines, registry entries MUST link the method identifier/version, exact source path and SHA256, source commit or local provenance, parameters/projection/encoding and test/input evidence references sufficient to reproduce the result. For local-only sensitive evidence, use safe relative references and scoped limitations; do not upload secrets. Record missing historical provenance explicitly; no retroactive PASS or invented source.
- A replacement method has its own version and independently verified fixtures. Preserve historical values and algorithm labels. A fresh baseline using a different method is not proof of equality to historical hashes; require explicit owner approval of any new operational baseline and applicable risk limits under §10. No automatic promotion or weakening of resource guards.

### 11.4 Daily traceability and reuse / 日终追溯与复用

- Within existing four-item daily closeout (§7), item 1 reconciles every new run with executable source path/hash and report/evidence; item 3 reviews eligible source and helpers for checkpoint storage; item 4 verifies approved remote recovery and local-only evidence. Missing required source or evidence is PENDING/FAIL unless a documented, justified non-applicability applies. Record exceptions and recovery plan. Preserve v1.5 historical closeouts as dated scope, not retroactive acceptance under v1.6.
- Independently review reproducible tools before reusable-asset publication. All §5 confidentiality, §7 checkpoint, §9 error lifecycle and §10 baseline gates remain in force. No new F-drive requirement, automatic deployment, database mutation, or authorization for Docker execution is introduced.


## 12. Docker and Windows daily lifecycle / Docker 与 Windows 日常启停规范

Effective 2026-12-02, as confirmed by the project owner. Applies to all CoupleJudge development machines using Docker Desktop on Windows. The owner normally shuts down or restarts Windows directly. This section defines a safe operating procedure; it is not permission to start, stop, recreate, migrate, prune or otherwise mutate any specific container, volume or database. Existing stage-specific authorizations, recovery gates and baseline checks remain controlling.

For the step-by-step owner workflow, including explicit Windows shutdown/restart stop conditions, see the companion [Windows + Docker Daily Operating Procedure](WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md). This procedure supplements, and does not override, this standard.

### 12.1 Core principles

- Docker Desktop / Docker Engine is the runtime for containerized services; closing Windows or Docker Desktop normally stops running containers. It does not by itself imply that images, containers or named volumes have been deleted.
- Container state and database persistence are separate. A container may stop while a correctly mounted named volume remains; data stored only in a container writable layer, tmpfs, or an unverified mount may not survive container replacement or shutdown.
- Never infer persistence from a container name, container ID, healthy status, successful restart, or the mere presence of a volume. Confirm the actual database data mount and approved baseline/evidence.
- Do not add unnecessary daily stop/start cycles. Do not recreate containers to solve a routine startup issue. Start only the exact approved services needed for the current task.
- A documentation update or a successful Docker Desktop launch does not constitute database backup, recovery validation, runtime acceptance or release approval.

### 12.2 Before development / 每日启动前

1. Open Docker Desktop and wait until Docker Engine reports that it is running. If it fails to start, stop and record the actual error; do not reset Docker Desktop or reinstall it as a first response.
2. Confirm the intended local repository root and current Git branch/commit. Review the latest main TODO, this active standard, Lessons Learned and Baseline Registry as required by §§9–10.
3. Perform read-only inventory first. Suitable inspection commands include `docker info`, `docker ps -a` and `docker volume ls`. From the approved project directory, `docker compose ps` may be used only if that Compose project and file are already established and authorized.
4. Compare container, image, network and volume identities with the current approved registry entries and task handover. Record unexpected resources, missing resources, changed IDs, mount differences or ambiguous states. Do not guess a replacement baseline.
5. Start only the specifically authorized services required for the task. Do not run a broad `docker compose up`, start every stopped container, or start historical/recovery environments merely because they are listed.
6. Confirm the required service is actually ready using the approved health/readiness check. A running container alone is not proof that MySQL is ready or that the API can safely use it.

### 12.3 During development / 开发中

- Keep Docker running only while the task needs containerized services. Editors, Git operations and work on files that do not depend on Docker may continue without Docker Engine.
- Avoid simultaneous database migrations, backup/restore, schema changes and container lifecycle operations. Complete and verify one controlled operation before starting another.
- Before any database write, migration, restore, container replacement or other state-changing action, confirm the target database/container/volume identity, current task authorization and required consistent backup/recovery gate.
- Do not use `docker system prune`, `docker volume prune`, `docker container prune`, `docker image prune`, `docker compose down -v`, or any command that removes volumes or data as routine maintenance. In particular, never run `docker system prune -a --volumes` on the CoupleJudge development environment.
- If a service unexpectedly exits, preserve the error and relevant logs, record the failure under §9.2 before a normal retry, and diagnose the exact resource. Do not repeatedly restart it or change resource configuration speculatively.

### 12.4 Before Windows shutdown or restart / Windows 关机或重启前

Because Windows shutdown stops Docker Desktop and its running containers, complete this checklist before selecting Shut down or Restart:

1. Save source files and test evidence to their designated project locations; preserve the exact script/source and run record required by §11.
2. Confirm no test, migration, restore, backup, bulk write or other database operation is still running. Wait for an approved operation to finish; do not interrupt it.
3. Identify whether any MySQL instance contains data that must survive the shutdown. Confirm its actual data mount is persistent and matches the approved baseline; do not assume this from the container name or configuration template.
4. If the database is volatile, its persistence is unknown, or the required backup/recovery gate is not satisfied, do not intentionally stop/recreate the container or proceed with database mutations. First follow the separately authorized recovery procedure to create a transactionally consistent backup and verify its integrity/recovery as required. If that cannot be completed, record the blocked state and do not claim the data is protected. A Windows shutdown will still stop Docker; do not treat forced OS shutdown as a safe database-stop method.
5. Once the database protection gate is satisfied and no state-changing operation remains active, Windows may be shut down or restarted normally. There is no need to remove containers or volumes first.
6. Record any incomplete closeout as PENDING/FAIL under the existing daily closeout rules; do not mark an unverified backup or shutdown condition PASS.

### 12.5 After Windows starts again / 重启后恢复

1. Open Docker Desktop and wait for Docker Engine readiness.
2. Before starting anything, perform read-only checks of the current container and volume inventory, and compare them with the approved registry and latest handover. Do not assume all containers auto-started or that every stopped container should be started.
3. Start only the authorized services required for the next task. Use the established project-specific startup procedure; do not recreate containers or volumes to make the screen appear healthy.
4. Verify MySQL readiness and the expected database/schema using the approved non-destructive checks. Verify the API health/readiness endpoint and one appropriately scoped authenticated read-only check if authorized.
5. If a container, volume, mount, database/schema, network, image or data state differs from the recorded baseline, stop dependent work. Preserve outputs and register the discrepancy/error under §9 before any repair or retry. Do not reset Docker Desktop, prune resources, restore over the current database or switch to a historical container without explicit approval.
6. Resume normal development only after the relevant environment and data-protection gates are verified. Docker startup success is not evidence that a database backup can be restored.

### 12.6 Safe-command boundary / 命令边界

The inspection commands listed in this section are examples of read-only inventory. Any command that starts/stops/restarts containers, runs Compose lifecycle actions, changes configuration, executes SQL writes, migrates/restores a database, removes resources or changes Docker Desktop settings is a state-changing operation and requires the existing task authorization and baseline precheck. Do not copy illustrative commands into a terminal without first confirming the exact project, target resource and approved procedure.

This section does not declare any currently stopped CoupleJudge container safe to start, any current MySQL data persistent, or any backup/recovery gate complete. The latest TODO and evidence remain authoritative for those facts.


## 12. Docker daily development routine / Docker 日常开发习惯

Effective 2026-12-02, as confirmed by the project owner. This is the normal routine for a stable, explicitly approved development environment. It does not override the latest TODO, Daily Handover, recovery instruction, resource baseline or any explicit restriction on starting/stopping/restarting a container or Docker Desktop. The most restrictive current instruction takes precedence.

### 12.1 Before development / 开始开发前

1. Open Docker Desktop only when the task needs a Docker-hosted service. Wait until Docker Engine reports that it is running.
2. Review the latest main TODO, Daily Handover, this active standard, Lessons Learned (§9) and Baseline Registry (§10) before Docker operations.
3. Start with read-only inventory. Examples: `docker ps -a` lists containers and their states; `docker volume ls` lists volumes. These commands do not start or stop containers.
4. Match the exact container, image, network and volume identities against the current approved baseline and handover. Do not guess resource names or start historical, recovery, retired or protected databases.
5. Start only the specific services authorized and required for the task. Do not start every stopped container.
6. Verify the expected container identity, mounted data volume and service readiness before using it. A running/healthy status alone does not prove that database contents are correct, persistent or recoverable.

### 12.2 During development / 开发过程中

- Keep Docker Desktop running only while the task depends on containerized services. It is not necessary for editing files or Git work that does not depend on Docker.
- Do not remove containers, images, networks or volumes as routine cleanup.
- Never run `docker system prune -a --volumes`, `docker volume prune`, `docker compose down -v` or Docker Desktop Factory Reset on the CoupleJudge development environment.
- Do not perform migrations, database resets, volume changes, credential rotation, container replacement or database recovery unless separately authorized and all applicable backup/recovery gates have passed.
- Container lifecycle and database data lifecycle are separate. Data survives container replacement only when stored in correctly configured persistent storage. A volume's existence is not proof of a valid backup.
- If a service unexpectedly exits, preserve the actual error and relevant evidence, record it under §9.2 before a normal retry, and diagnose the exact resource. Do not repeatedly restart it or change settings speculatively.

### 12.3 Before closing Docker or shutting down Windows / 结束开发或关闭 Windows 前

1. Save source files and required test evidence in their designated project directories.
2. Confirm no migration, backup, restore, import/export, database write or other state-changing operation is still running.
3. Identify whether MySQL contains data that must survive the shutdown. Verify its actual data mount and approved baseline; do not infer persistence from a container name or configuration template.
4. If the database is volatile, its persistence is unknown, or the required backup/recovery gate is incomplete, do not intentionally stop/recreate its container or perform database mutations. Follow the separately authorized recovery procedure. Do not claim data is protected without a consistent backup and required verification.
5. For a stable environment whose shutdown is explicitly permitted, close Docker Desktop normally or shut down/restart Windows normally. There is no need to remove containers or volumes first.
6. Record incomplete closeout as PENDING/FAIL under the existing daily closeout rules; never mark an unverified backup or recovery condition PASS.

### 12.4 After reopening Docker or restarting Windows / 重新打开后

1. Open Docker Desktop and wait for Docker Engine readiness.
2. Re-run read-only inventory and compare container/volume identities and states with the approved baseline and latest handover.
3. Do not assume all containers auto-start, and do not start every stopped container. Start only the services authorized and needed for the next task.
4. Verify MySQL readiness and the expected database/schema using approved non-destructive checks; verify API readiness before continuing.
5. If a container, volume, mount, database/schema, network, image or data state differs from the recorded baseline, stop dependent work. Preserve evidence and record the discrepancy before any repair or retry. Do not prune, reset Docker Desktop, recreate volumes or restore over the current database as an improvised fix.
6. Resume development only after the relevant environment and data-protection gates are verified. Successful Docker startup is not proof that a database backup can be restored.

### 12.5 Current CoupleJudge recovery restriction / 当前项目特别限制

At the time this section was added, CoupleJudge still has unresolved database backup/recovery risks and an active handover restriction against stopping/restarting Docker Desktop or historical database containers. Therefore, this general daily routine is NOT permission to stop/restart the currently protected environment. Follow the latest handover and approved resource baseline. Until that restriction is explicitly lifted with verified evidence, do not stop/restart Docker Desktop or protected database containers merely to follow a routine.

This standard update changes documentation only. It does not inspect or alter the local Docker environment, start/stop containers, modify MySQL, create a backup, or establish that any database is persistent or recoverable.
