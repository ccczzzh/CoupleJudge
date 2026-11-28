# CoupleJudge — Development File Storage Standard

**Standard ID:** CJ-STD-001  
**Version:** 1.0  
**Effective date:** 2026-11-25  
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

## 7. Change control / 版本管理

Changes to directory conventions, retention rules, or allowed exceptions MUST be documented in a new revision of this standard and committed to GitHub. Until superseded, version 1.0 is the default for all future CoupleJudge development scripts and test instructions.

| Version | Date | Change |
| --- | --- | --- |
| 1.0 | 2026-11-25 | Initial canonical E-drive storage, classification, evidence retention and Git safety standard. |
