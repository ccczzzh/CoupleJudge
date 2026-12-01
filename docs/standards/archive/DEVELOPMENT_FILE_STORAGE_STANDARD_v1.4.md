# CoupleJudge — Development File Storage Standard

**Standard ID:** CJ-STD-001  
**Version:** 1.4  
**Effective date:** 2026-11-30  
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

## 7. Mandatory daily closeout / 每日开发结束强制交接

Effective 2026-11-28, as confirmed by the project owner, every development day MUST complete and record the following five items before marking daily closeout complete. This is a development workflow requirement, not an automatic scheduled service and not release authorization.

| No. | Required action | Acceptance evidence |
| --- | --- | --- |
| 1 | 更新主 TODOLIST | 当日完成/失败/待办、实际验收范围、未关闭风险及下一步；核对 main 回读内容和 commit |
| 2 | 生成 Daily Handover | 日期、阶段、实际结果、重要文件/证据索引、精确恢复入口、下一条命令及必要环境条件；提交并回读，保留旧交接 |
| 3 | 将通过审核的新增开发源码和脚本保存到 GitHub 独立 checkpoint 分支 | 本地增量清单、逐文件内容审阅、秘密及隐私检查、明确排除清单、分支/commit、远端内容核验；未审核项不得上传 |
| 4 | 对本地开发目录、测试证据及必要数据库备份进行独立本地不加密备份 | 确认独立于源 E 盘的 F: 目标、备份范围、时间、清单、数据库一致性/备份方法和结果；记录未加密风险 |
| 5 | 核对文件清单及 SHA256，确保能够恢复 | 源与备份恢复副本清单/大小/SHA256 一致，远端 checkpoint 复核，隔离恢复验证结果；未验证项及原因明确记录 |

### 7.1 Git checkpoint safety

- Start with a read-only inventory of Development/Stage, Development/Review, Development/Patches, Testing/Scripts and any relevant untracked or Downloads deliverables. Distinguish already tracked, new or changed, local-only, excluded and missing files. Preserve original paths and active dependencies.
- Review changes against the actual frozen candidate, not main alone. Use a dedicated checkpoint branch (suggested naming: checkpoint/YYYY-MM-DD-<milestone>, with a unique revision if needed); do not merge main, force-push, rewrite existing history, or deploy production as part of daily closeout.
- Commit only reviewed source, reproducible scripts, approved documents and redacted indexes. Inspect staged content, including binary/archive exclusions. Never upload credentials, raw user data, private logs, database dumps, unreviewed ZIP files, or backups to GitHub. A private repository is not a substitute for encryption or review.
- Verify remote branch head, intended file list and content fingerprints after push. If review or push is incomplete, record it as PENDING or FAIL, not PASS. If there are no eligible changes, record verified NO_CHANGE with the prior checkpoint reference and reasons.

### 7.2 Independent local backup and recovery

- Back up required Development, Testing, local documentation, source/patch/script dependencies, pinned evidence and necessary consistent database backups. Identify any critical files outside the project root (including Downloads), and copy rather than move active files until verification.
- Use the owner-approved independent USB physical disk F:, root `F:\CoupleJudge_Backups`, verifying disk identity and free space before each run. A second folder on the same physical source disk is not independent. Use unique date/run directories; no automatic deletion or overwrites.
- The owner explicitly selected ALL_UNENCRYPTED for local development backups on 2026-11-28, superseding the earlier encryption decision. No archive password is required, including for local test database backups. Anyone with access to the disk may read sensitive files. Keep F: physically secure and disconnected when not in use; no public sharing or cloud upload. Minimize secrets and real personal data in test environments; never store secrets in a Git checkpoint. This local development choice does not waive production, legal, or third-party data protection requirements.
- Database backup MUST use an appropriate consistent backup mechanism for the actual isolated database and preserve relevant schema/version metadata; copying live database files without a verified consistency mechanism is not sufficient. Do not access production or alter the frozen test database. Verify any restore using a separate isolated location/database, never overwrite the current live test stack.
- Keep a protected file manifest with relative paths, size and SHA256, included/excluded items and errors, archive hash, and source-to-restored file verification. Record the database restore/check result separately. Validate archive integrity (if an archive is used) and restoration of the required artifacts; password/decryption checks are N/A for unencrypted backups. Hash equality alone does not establish database consistency or complete restorability. Do not claim recovery PASS if restore was not performed.
- Retain prior backups and failed reports until the owner approves retention/cleanup. No destructive cleanup is implicit in daily closeout.

### 7.3 Daily status and recovery record

Each daily handover must identify the five items individually as PASS, PENDING, FAIL or justified NO_CHANGE/N/A (only where genuinely applicable), with evidence references and next action. Daily closeout is COMPLETE only if all five required actions have verified results or a justified non-applicability; a normal shutdown may still occur with a recorded INCOMPLETE closeout. Do not label unexecuted work PASS. Record the checkpoint commit and protected backup/manifest references without exposing private paths/keys where inappropriate. The next session starts by checking the current main TODO, latest handover, active standards, latest Lessons Learned register (§9) and baseline registry (§10), then addresses outstanding backup risks before further business mutations as applicable. Item 1 must also verify that all failures and repair/retest evidence for the day are reflected in the register; an incomplete register means item 1 is not PASS.

Initial adoption: 2026-11-27 TODO/handover exist, but checkpoint and verified independent backup were not completed. On 2026-11-28 the old B5 tmpfs database was confirmed reinitialized with no business tables; no verified old backup was found in the scanned scope. Preserve historical evidence, complete RECOVERY-R0 asset protection, and separately approve a new persistent test epoch if no valid old backup is found. A volatile database requires a consistent backup and verified recovery BEFORE stopping it. Do not infer persistence from container ID or health. No backup or checkpoint is implied by this standard update.

## 8. Change control / 版本管理

Changes to directory conventions, retention rules, or allowed exceptions MUST be documented in a new revision of this standard and committed to GitHub. Until superseded, version 1.4 is the default for all future CoupleJudge development scripts and test instructions.

| Version | Date | Change |
| --- | --- | --- |
| 1.0 | 2026-11-25 | Initial canonical E-drive storage, classification, evidence retention and Git safety standard. [Original revision](archive/DEVELOPMENT_FILE_STORAGE_STANDARD_v1.0.md) |
| 1.1 | 2026-11-28 | Mandatory five-item daily closeout with encrypted backup. [Original revision](archive/DEVELOPMENT_FILE_STORAGE_STANDARD_v1.1.md) |
| 1.2 | 2026-11-28 | Owner-selected unencrypted local development backups on independent F: USB disk; retain integrity, recovery and Git confidentiality gates; clarify volatile DB pre-stop protection. [Original revision](archive/DEVELOPMENT_FILE_STORAGE_STANDARD_v1.2.md) |
| 1.3 | 2026-11-30 | Owner-mandated pre-development Lessons Learned review and immediate error recording, repair/retest update, verification and daily reconciliation (§9); existing five-item closeout preserved. [Original revision](archive/DEVELOPMENT_FILE_STORAGE_STANDARD_v1.3.md) |
| 1.4 | 2026-11-30 | Mandatory canonical baseline registry lookup, update, retirement and evidence-based verification (§10). |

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

At daily closeout reconcile every reported failure and repair against the register, master TODO and daily handover as part of existing item 1 (no silent change to the five-item requirement). The register is a living project knowledge base and does not replace raw local test evidence. Compliance is checked per task; no scheduled background process or automatic enforcement is implied.

## 10. Mandatory Baseline Registry / 强制基线信息集中管理

Effective 2026-11-30, explicitly required by the owner. Canonical machine-readable source: [docs/BASELINE_REGISTRY.json](../BASELINE_REGISTRY.json), registry ID CJ-BASELINE-001. This is the single maintained lookup for reusable non-secret technical reference values: gate/report/script/file/manifest/archive/tool SHA256; Git commit/tree/blob/branch references; Docker container, image, network and volume identities; required names, paths and other explicitly evidenced runtime references. The registry does not replace original evidence, master TODO, Lessons Learned or authorization gates. Initial backfill scope and counts are recorded in the JSON; incomplete historical coverage must remain explicit.

### 10.1 Mandatory lookup before use (BASELINE_PRECHECK)

- Before preparing each task, script, test, diagnostic, retry or implementation that needs a fixed value, retrieve the latest main registry at a verified commit, with §9 review. Resolve the stable key, expected type, object, status, source evidence and applicable stage. Do not copy values from an old chat, old script, memory or a superseded record when the registry is available. Prefer machine parsing (PowerShell ConvertFrom-Json / Python json), not manual transcription. Pin the reviewed registry revision and source commit in each run/report; do not silently refresh pins mid-run.
- Validate exact format (64 hex for SHA256, full container/network IDs; image ID retains sha256: prefix; Git object IDs are separately typed), correct object and namespace. Recompute file hashes or inspect actual resource identity, state and expected configuration before dependent operations. A registry entry is recorded evidence, not a fresh runtime verification, permission to start a container, or proof of restorability. Discover mutable branch heads live. Historical gate pins do not authorize a new epoch or release.
- Missing, ambiguous, inconsistent, unapproved, invalid or stale entries MUST block dependent normal implementation. Do not guess or replace a pin simply to get PASS. Read-only diagnostics and protective actions within existing authorization may use separately labeled historical/observed candidate values to investigate; never use a candidate as an approved execution baseline. Explicitly preserve previous and observed values, scope and open risk. The current bridge ID difference (CJ-LL-015) is an example; no replacement baseline is approved by registry creation.

### 10.2 Mandatory update and retirement (BASELINE_UPDATE)

- As soon as a new relevant reference is obtained or a registered value changes, record it with stable key, type, object/path (where established), source evidence/run/date/commit, status and verification scope. Do this before the next dependent normal development step. When a change is merely observed, mark it OBSERVED_UNAPPROVED; when an approved operational pin changes, require evidence of identity, applicable authorization and an explicit transition. A new hash for a distinct artifact/version is not automatically a replacement for an immutable historical report.
- When an existing value is no longer required or is superseded, remove it from the active lookup by status/active-key transition; retain its prior value, date, source, reason and successor in the registry history or exact archived prior revision. Do not destroy old evidence or silently overwrite an earlier baseline. Keep current and historical values distinguishable. Update dependent scripts/references deliberately and revalidate. Do not publish passwords, tokens, authentication verifiers, private keys, raw DB contents, private logs, personal IDs or secrets disguised as hashes. A private repo does not waive confidentiality review.
- Version the registry, update counts, review the exact change, publish through the approved main documentation workflow (non-force), verify remote commit and content, and synchronize TODO/Lessons Learned if the change relates to a failure, correction or gate. If sync fails, record PENDING_SYNC; block dependent normal implementation. Daily closeout item 1 also reconciles new, changed and retired references; existing five-item closeout is preserved. No scheduled or automatic enforcement is implied.

### 10.3 Required run/report evidence

| Gate | Required evidence |
| --- | --- |
| BASELINE_PRECHECK | PASS / BLOCKED / PENDING / N/A (reason); registry version and commit; keys/types used; actual recheck scope; historical/observed restrictions |
| BASELINE_UPDATE | UPDATED / NO_CHANGE / PENDING_SYNC; new/changed/retired keys, evidence and remote commit when updated |

For a new task, record these alongside LL_PRECHECK, LL_ERROR_RECORD and LL_RETEST. A document-only update is not an actual Docker or file verification. Original failure records and release gates remain unchanged unless independently accepted.
