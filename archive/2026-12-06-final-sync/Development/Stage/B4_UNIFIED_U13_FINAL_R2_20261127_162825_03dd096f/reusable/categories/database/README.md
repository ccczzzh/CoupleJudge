# 数据库备份、恢复与迁移

SQLite 在线备份、定时备份、Alembic 迁移、MySQL 目标校验；真实数据不入库。

**状态：** reference 为历史项目原始实现，尚未单独通用化。candidate 为隔离候选/未完成或未独立验收的实验；tools 为未来经过独立验收的通用工具。不得将 reference/candidate 当成生产批准。

## 原始参考文件（CoupleJudge）

- [backend/alembic-mysql.ini](reference/CoupleJudge/backend/alembic-mysql.ini) — MAIN reference
- [backend/alembic.ini](reference/CoupleJudge/backend/alembic.ini) — MAIN reference
- [backend/app/database.py](reference/CoupleJudge/backend/app/database.py) — MAIN reference
- [backend/backup-local-persistent.ps1](reference/CoupleJudge/backend/backup-local-persistent.ps1) — MAIN reference
- [backend/migrations_mysql/env.py](reference/CoupleJudge/backend/migrations_mysql/env.py) — MAIN reference
- [backend/migrations_mysql/README.md](reference/CoupleJudge/backend/migrations_mysql/README.md) — MAIN reference
- [backend/migrations_mysql/target_guard.py](reference/CoupleJudge/backend/migrations_mysql/target_guard.py) — MAIN reference
- [backend/migrations/env.py](reference/CoupleJudge/backend/migrations/env.py) — MAIN reference
- [backend/migrations/script.py.mako](reference/CoupleJudge/backend/migrations/script.py.mako) — MAIN reference
- [backend/migrations/versions/0001_initial_initial_six_table_schema.py](reference/CoupleJudge/backend/migrations/versions/0001_initial_initial_six_table_schema.py) — MAIN reference
- [backend/migrations/versions/0002_outcomes_add_final_choice_and_reporter.py](reference/CoupleJudge/backend/migrations/versions/0002_outcomes_add_final_choice_and_reporter.py) — MAIN reference
- [backend/migrations/versions/0003_outcome_reviews_per_partner.py](reference/CoupleJudge/backend/migrations/versions/0003_outcome_reviews_per_partner.py) — MAIN reference
- [backend/migrations/versions/0004_outcome_revisions_and_review_archives.py](reference/CoupleJudge/backend/migrations/versions/0004_outcome_revisions_and_review_archives.py) — MAIN reference
- [backend/migrations/versions/0005_love_bank_verified_support.py](reference/CoupleJudge/backend/migrations/versions/0005_love_bank_verified_support.py) — MAIN reference
- [backend/migrations/versions/0006_decision_constraints_v2.py](reference/CoupleJudge/backend/migrations/versions/0006_decision_constraints_v2.py) — MAIN reference
- [backend/migrations/versions/0007_decision_invitations.py](reference/CoupleJudge/backend/migrations/versions/0007_decision_invitations.py) — MAIN reference
- [backend/migrations/versions/0008_wechat_auth_sessions.py](reference/CoupleJudge/backend/migrations/versions/0008_wechat_auth_sessions.py) — MAIN reference
- [backend/run-scheduled-backup.ps1](reference/CoupleJudge/backend/run-scheduled-backup.ps1) — MAIN reference
- [backend/scripts/baseline_existing_db.py](reference/CoupleJudge/backend/scripts/baseline_existing_db.py) — MAIN reference

## 候选资产

[候选收录清单](../../sources/CoupleJudge/stage/README.md)（已收录历史候选，见下方文件链接）。

## 新工具收录

按 [收录规范](../../CONTRIBUTING.md) 使用 `tools/<tool-name>/<version>/`，维护本分类索引与根 [INDEX](../../INDEX.md)。

<!-- CJ-B4-IMPORT-BEGIN -->
## CoupleJudge B4 候选资产（2026-11-25）

共 19 个分类文件；均为历史候选/参考，不是独立通用工具，不执行、不声明生产批准。

- [patches/b4_3c1_revision_test.py](candidate/CoupleJudge/B4_20261125/patches/b4_3c1_revision_test.py) · candidate · `b4a6a4eab51f`
- [patches/b4_3c2a_backup_restore_r3.py](candidate/CoupleJudge/B4_20261125/patches/b4_3c2a_backup_restore_r3.py) · candidate · `53f394b30fc5`
- [patches/b4_3c2b_cli_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_3c2b_cli_r1.py) · candidate · `56322a8a9d73`
- [extracted_latest_patch_definitions/backend/app/database.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/database.py) · candidate · `4cf1b4da4c68`
- [historical_packages/CoupleJudge_B4_3B1_SQLite_R1.zip](candidate/CoupleJudge/B4_20261125/historical_packages/CoupleJudge_B4_3B1_SQLite_R1.zip) · candidate · `9061b5ebb0b0`
- [historical_packages/extracted/CoupleJudge_B4_3B1_SQLite_R1/build.py](candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B1_SQLite_R1/build.py) · candidate · `c9fba689058f`
- [historical_packages/extracted/CoupleJudge_B4_3B1_SQLite_R1/migration.py](candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B1_SQLite_R1/migration.py) · candidate · `b85b007cfba2`
- [historical_packages/extracted/CoupleJudge_B4_3B1_SQLite_R1/test.py](candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B1_SQLite_R1/test.py) · candidate · `2c55c76a3b30`
- [historical_packages/CoupleJudge_B4_3B2_MySQL_R1.zip](candidate/CoupleJudge/B4_20261125/historical_packages/CoupleJudge_B4_3B2_MySQL_R1.zip) · candidate · `102f22c17592`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/build.py](candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/build.py) · candidate · `42986d81c9ea`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/run_mysql.py](candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/run_mysql.py) · candidate · `e9ce54ada7dc`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/migration_mysql.py](candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/migration_mysql.py) · candidate · `5e7cb4eee0e7`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/baseline.json](candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/baseline.json) · candidate · `50552933acae`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/changes.json](candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/changes.json) · candidate · `5633e2ee0e8a`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/0001_initial_initial_six_table_schema.py](candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/0001_initial_initial_six_table_schema.py) · candidate · `00ab0755d536`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/0002_outcomes_add_final_choice_and_reporter.py](candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/0002_outcomes_add_final_choice_and_reporter.py) · candidate · `5d52a7a09a4e`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/0008_wechat_auth_sessions.py](candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/0008_wechat_auth_sessions.py) · candidate · `7f7ece9ff424`
<!-- CJ-B4-IMPORT-END -->

- [B4.9B6D 内部网络临时 MySQL 初始化](candidate/CoupleJudge/B4_9B6D_INTERNAL_MYSQL/VALIDATION.md)：用户实测空库、应用账号、无发布端口 PASS；数据库继续运行，迁移和清理待验收，方法参考非独立工具。

- [B4.9B6D-B6.3 内部 MySQL 迁移验收](candidate/CoupleJudge/B4_9B6D_INTERNAL_MYSQL/VALIDATION_B6_3.md)：九项候选迁移通过、15 张空表、辅助容器清理；非生产或正式 CLI 登记，数据库保留运行。

## 版本管理与历史归档（2026-11-26）
按 [RDC-STD-002](../../STANDARD.md) 仅列最新有效版本；旧版无损移入原目录 archive/，见 [归档映射](../../standards/ARCHIVE_REGISTRY.md)。历史导入 manifest 的原路径以映射为准。

## B4_UNIFIED_20261127

- [Candidate assets and historical reference runners](candidate/CoupleJudge/B4_UNIFIED_20261127/README.md) — no production or independent-tool approval.
