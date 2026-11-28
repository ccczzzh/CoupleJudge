# CoupleJudge — Development File Storage Standard

**Standard ID:** CJ-STD-001  
**Version:** 1.2  
**Effective date:** 2026-11-28  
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

For every new development or security stage (B4, B5 and later):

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

Each daily handover must identify the five items individually as PASS, PENDING, FAIL or justified NO_CHANGE/N/A (only where genuinely applicable), with evidence references and next action. Daily closeout is COMPLETE only if all five required actions have verified results or a justified non-applicability; a normal shutdown may still occur with a recorded INCOMPLETE closeout. Do not label unexecuted work PASS. Record the checkpoint commit and protected backup/manifest references without exposing private paths/keys where inappropriate. The next session starts by checking the current main TODO and latest handover, then addresses outstanding backup risks before further business mutations as applicable.

Initial adoption: 2026-11-27 TODO/handover exist, but checkpoint and verified independent backup were not completed. On 2026-11-28 the old B5 tmpfs database was confirmed reinitialized with no business tables; no verified old backup was found in the scanned scope. Preserve historical evidence, complete RECOVERY-R0 asset protection, and separately approve a new persistent test epoch if no valid old backup is found. A volatile database requires a consistent backup and verified recovery BEFORE stopping it. Do not infer persistence from container ID or health. No backup or checkpoint is implied by this standard update.

## 8. Change control / 版本管理

Changes to directory conventions, retention rules, or allowed exceptions MUST be documented in a new revision of this standard and committed to GitHub. Until superseded, version 1.2 is the default for all future CoupleJudge development scripts and test instructions.

| Version | Date | Change |
| --- | --- | --- |
| 1.0 | 2026-11-25 | Initial canonical E-drive storage, classification, evidence retention and Git safety standard. [Original revision](archive/DEVELOPMENT_FILE_STORAGE_STANDARD_v1.0.md) |
| 1.1 | 2026-11-28 | Mandatory five-item daily closeout with encrypted backup. [Original revision](archive/DEVELOPMENT_FILE_STORAGE_STANDARD_v1.1.md) |
| 1.2 | 2026-11-28 | Owner-selected unencrypted local development backups on independent F: USB disk; retain integrity, recovery and Git confidentiality gates; clarify volatile DB pre-stop protection. |
