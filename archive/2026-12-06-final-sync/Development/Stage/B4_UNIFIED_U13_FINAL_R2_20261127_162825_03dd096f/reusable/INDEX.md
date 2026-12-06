# 工具与代码总索引 / Asset Index

更新：2026-11-26 · 原始来源：CoupleJudge @ 39395970b0323886f7220c96544e9890e7a8bdd6 · 83 个 MAIN 参考文件；B4 候选已收录，详见下方清单。

- [收录规范](CONTRIBUTING.md) · [资产清单](CoupleJudge_Reusable_Development_Assets_v1.0.md) · [原始源码快照](sources/CoupleJudge/main/)
- **MAIN reference** = 原项目原样副本（不能直接运行在其他项目）；**candidate** = 隔离候选、未通用化；**tool** = 独立验收的可复用工具，需有说明/测试/版本。原始快照保持不变，分类副本由 Git blob 校验；新工具不要修改原始副本。
- 候选索引：本机收集脚本完成后见 `sources/CoupleJudge/stage/IMPORT_MANIFEST.json` 及对应分类的 `candidate/`，详见下方已导入候选清单。

| 分类 | 已归档 MAIN 参考文件 | 入口 |
|---|---:|---|
| 文件完整性与版本管理 | 0 | [浏览](categories/file-integrity/README.md) |
| 启动器与环境预检 | 2 | [浏览](categories/environment/README.md) |
| 数据库备份、恢复与迁移 | 19 | [浏览](categories/database/README.md) |
| 自动化测试与故障注入 | 19 | [浏览](categories/testing/README.md) |
| 认证、授权与并发安全 | 4 | [浏览](categories/security/README.md) |
| 前端与客户端框架 | 9 | [浏览](categories/client/README.md) |
| 部署、网络与 HTTPS | 5 | [浏览](categories/deployment/README.md) |
| 算法与随机选择 | 3 | [浏览](categories/algorithms/README.md) |
| 业务状态机与事件记录 | 6 | [浏览](categories/workflows/README.md) |
| 开发规范与项目管理 | 16 | [浏览](categories/project-management/README.md) |

## 文件完整性与版本管理

SHA256、manifest、差异、隔离工作区与补丁；现阶段待提取通用工具。

- 尚未提取独立工具。

## 启动器与环境预检

PowerShell、开发环境检查、启动与安全路径。

- [backend/start-dev.ps1](categories/environment/reference/CoupleJudge/backend/start-dev.ps1) · MAIN · [原始快照](sources/CoupleJudge/main/backend/start-dev.ps1)
- [backend/start-local-persistent.ps1](categories/environment/reference/CoupleJudge/backend/start-local-persistent.ps1) · MAIN · [原始快照](sources/CoupleJudge/main/backend/start-local-persistent.ps1)

## 数据库备份、恢复与迁移

SQLite 在线备份、定时备份、Alembic 迁移、MySQL 目标校验；真实数据不入库。

- [backend/alembic-mysql.ini](categories/database/reference/CoupleJudge/backend/alembic-mysql.ini) · MAIN · [原始快照](sources/CoupleJudge/main/backend/alembic-mysql.ini)
- [backend/alembic.ini](categories/database/reference/CoupleJudge/backend/alembic.ini) · MAIN · [原始快照](sources/CoupleJudge/main/backend/alembic.ini)
- [backend/app/database.py](categories/database/reference/CoupleJudge/backend/app/database.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/app/database.py)
- [backend/backup-local-persistent.ps1](categories/database/reference/CoupleJudge/backend/backup-local-persistent.ps1) · MAIN · [原始快照](sources/CoupleJudge/main/backend/backup-local-persistent.ps1)
- [backend/migrations_mysql/env.py](categories/database/reference/CoupleJudge/backend/migrations_mysql/env.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/migrations_mysql/env.py)
- [backend/migrations_mysql/README.md](categories/database/reference/CoupleJudge/backend/migrations_mysql/README.md) · MAIN · [原始快照](sources/CoupleJudge/main/backend/migrations_mysql/README.md)
- [backend/migrations_mysql/target_guard.py](categories/database/reference/CoupleJudge/backend/migrations_mysql/target_guard.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/migrations_mysql/target_guard.py)
- [backend/migrations/env.py](categories/database/reference/CoupleJudge/backend/migrations/env.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/migrations/env.py)
- [backend/migrations/script.py.mako](categories/database/reference/CoupleJudge/backend/migrations/script.py.mako) · MAIN · [原始快照](sources/CoupleJudge/main/backend/migrations/script.py.mako)
- [backend/migrations/versions/0001_initial_initial_six_table_schema.py](categories/database/reference/CoupleJudge/backend/migrations/versions/0001_initial_initial_six_table_schema.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/migrations/versions/0001_initial_initial_six_table_schema.py)
- [backend/migrations/versions/0002_outcomes_add_final_choice_and_reporter.py](categories/database/reference/CoupleJudge/backend/migrations/versions/0002_outcomes_add_final_choice_and_reporter.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/migrations/versions/0002_outcomes_add_final_choice_and_reporter.py)
- [backend/migrations/versions/0003_outcome_reviews_per_partner.py](categories/database/reference/CoupleJudge/backend/migrations/versions/0003_outcome_reviews_per_partner.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/migrations/versions/0003_outcome_reviews_per_partner.py)
- [backend/migrations/versions/0004_outcome_revisions_and_review_archives.py](categories/database/reference/CoupleJudge/backend/migrations/versions/0004_outcome_revisions_and_review_archives.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/migrations/versions/0004_outcome_revisions_and_review_archives.py)
- [backend/migrations/versions/0005_love_bank_verified_support.py](categories/database/reference/CoupleJudge/backend/migrations/versions/0005_love_bank_verified_support.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/migrations/versions/0005_love_bank_verified_support.py)
- [backend/migrations/versions/0006_decision_constraints_v2.py](categories/database/reference/CoupleJudge/backend/migrations/versions/0006_decision_constraints_v2.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/migrations/versions/0006_decision_constraints_v2.py)
- [backend/migrations/versions/0007_decision_invitations.py](categories/database/reference/CoupleJudge/backend/migrations/versions/0007_decision_invitations.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/migrations/versions/0007_decision_invitations.py)
- [backend/migrations/versions/0008_wechat_auth_sessions.py](categories/database/reference/CoupleJudge/backend/migrations/versions/0008_wechat_auth_sessions.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/migrations/versions/0008_wechat_auth_sessions.py)
- [backend/run-scheduled-backup.ps1](categories/database/reference/CoupleJudge/backend/run-scheduled-backup.ps1) · MAIN · [原始快照](sources/CoupleJudge/main/backend/run-scheduled-backup.ps1)
- [backend/scripts/baseline_existing_db.py](categories/database/reference/CoupleJudge/backend/scripts/baseline_existing_db.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/scripts/baseline_existing_db.py)

## 自动化测试与故障注入

API、IDOR、并发、弱网、重试、数据库集成及客户端契约。

- [backend/tests/test_http_concurrency_atomic.py](categories/testing/reference/CoupleJudge/backend/tests/test_http_concurrency_atomic.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_http_concurrency_atomic.py)
- [backend/tests/test_http_concurrency_revision.py](categories/testing/reference/CoupleJudge/backend/tests/test_http_concurrency_revision.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_http_concurrency_revision.py)
- [backend/tests/test_http_idor.py](categories/testing/reference/CoupleJudge/backend/tests/test_http_idor.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_http_idor.py)
- [backend/tests/test_http_retry_recovery.py](categories/testing/reference/CoupleJudge/backend/tests/test_http_retry_recovery.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_http_retry_recovery.py)
- [backend/tests/test_logout_revocation.py](categories/testing/reference/CoupleJudge/backend/tests/test_logout_revocation.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_logout_revocation.py)
- [backend/tests/test_models.py](categories/testing/reference/CoupleJudge/backend/tests/test_models.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_models.py)
- [backend/tests/test_mysql_constraints_integration.py](categories/testing/reference/CoupleJudge/backend/tests/test_mysql_constraints_integration.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_mysql_constraints_integration.py)
- [backend/tests/test_mysql_target_guard.py](categories/testing/reference/CoupleJudge/backend/tests/test_mysql_target_guard.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_mysql_target_guard.py)
- [backend/tests/test_step09_api.py](categories/testing/reference/CoupleJudge/backend/tests/test_step09_api.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_step09_api.py)
- [backend/tests/test_step11_migrations.py](categories/testing/reference/CoupleJudge/backend/tests/test_step11_migrations.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_step11_migrations.py)
- [backend/tests/test_step22_9_7_wechat_auth.py](categories/testing/reference/CoupleJudge/backend/tests/test_step22_9_7_wechat_auth.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_step22_9_7_wechat_auth.py)
- [backend/tests/test_step28c_confirmation_race.py](categories/testing/reference/CoupleJudge/backend/tests/test_step28c_confirmation_race.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_step28c_confirmation_race.py)
- [backend/tests/test_step28c_feedback_race.py](categories/testing/reference/CoupleJudge/backend/tests/test_step28c_feedback_race.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_step28c_feedback_race.py)
- [backend/tests/test_step28c_mixed_operation_race.py](categories/testing/reference/CoupleJudge/backend/tests/test_step28c_mixed_operation_race.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_step28c_mixed_operation_race.py)
- [backend/tests/test_step28c_revision_archive_race.py](categories/testing/reference/CoupleJudge/backend/tests/test_step28c_revision_archive_race.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_step28c_revision_archive_race.py)
- [backend/tests/test_step28c_revision_submission_race.py](categories/testing/reference/CoupleJudge/backend/tests/test_step28c_revision_submission_race.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_step28c_revision_submission_race.py)
- [backend/tests/test_step28c_two_partner_confirmation_race.py](categories/testing/reference/CoupleJudge/backend/tests/test_step28c_two_partner_confirmation_race.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_step28c_two_partner_confirmation_race.py)
- [backend/tests/test_step28d_expected_revision.py](categories/testing/reference/CoupleJudge/backend/tests/test_step28d_expected_revision.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_step28d_expected_revision.py)
- [frontend/tests/test_step28d_version_contract.cjs](categories/testing/reference/CoupleJudge/frontend/tests/test_step28d_version_contract.cjs) · MAIN · [原始快照](sources/CoupleJudge/main/frontend/tests/test_step28d_version_contract.cjs)

## 认证、授权与并发安全

Bearer、会话撤销、授权、幂等、Safe Send、进程监督；候选不等于生产通过。

- [backend/app/api/auth.py](categories/security/reference/CoupleJudge/backend/app/api/auth.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/app/api/auth.py)
- [backend/app/dependencies.py](categories/security/reference/CoupleJudge/backend/app/dependencies.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/app/dependencies.py)
- [backend/app/models/auth_session.py](categories/security/reference/CoupleJudge/backend/app/models/auth_session.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/app/models/auth_session.py)
- [backend/app/services/wechat_auth.py](categories/security/reference/CoupleJudge/backend/app/services/wechat_auth.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/app/services/wechat_auth.py)

## 前端与客户端框架

Taro、React、TypeScript、客户端 API、状态管理、生命周期与构建配置。

- [frontend/config/dev.ts](categories/client/reference/CoupleJudge/frontend/config/dev.ts) · MAIN · [原始快照](sources/CoupleJudge/main/frontend/config/dev.ts)
- [frontend/config/index.ts](categories/client/reference/CoupleJudge/frontend/config/index.ts) · MAIN · [原始快照](sources/CoupleJudge/main/frontend/config/index.ts)
- [frontend/config/prod.ts](categories/client/reference/CoupleJudge/frontend/config/prod.ts) · MAIN · [原始快照](sources/CoupleJudge/main/frontend/config/prod.ts)
- [frontend/package.json](categories/client/reference/CoupleJudge/frontend/package.json) · MAIN · [原始快照](sources/CoupleJudge/main/frontend/package.json)
- [frontend/src/services/api-client.ts](categories/client/reference/CoupleJudge/frontend/src/services/api-client.ts) · MAIN · [原始快照](sources/CoupleJudge/main/frontend/src/services/api-client.ts)
- [frontend/src/services/api-config.ts](categories/client/reference/CoupleJudge/frontend/src/services/api-config.ts) · MAIN · [原始快照](sources/CoupleJudge/main/frontend/src/services/api-config.ts)
- [frontend/src/services/auth-session.ts](categories/client/reference/CoupleJudge/frontend/src/services/auth-session.ts) · MAIN · [原始快照](sources/CoupleJudge/main/frontend/src/services/auth-session.ts)
- [frontend/src/services/wechat-login.ts](categories/client/reference/CoupleJudge/frontend/src/services/wechat-login.ts) · MAIN · [原始快照](sources/CoupleJudge/main/frontend/src/services/wechat-login.ts)
- [frontend/tsconfig.json](categories/client/reference/CoupleJudge/frontend/tsconfig.json) · MAIN · [原始快照](sources/CoupleJudge/main/frontend/tsconfig.json)

## 部署、网络与 HTTPS

Docker、Nginx、TLS、依赖配置；生产凭据不入库。

- [backend/.dockerignore](categories/deployment/reference/CoupleJudge/backend/.dockerignore) · MAIN · [原始快照](sources/CoupleJudge/main/backend/.dockerignore)
- [backend/.env.example](categories/deployment/reference/CoupleJudge/backend/.env.example) · MAIN · [原始快照](sources/CoupleJudge/main/backend/.env.example)
- [backend/Dockerfile](categories/deployment/reference/CoupleJudge/backend/Dockerfile) · MAIN · [原始快照](sources/CoupleJudge/main/backend/Dockerfile)
- [backend/requirements-mysql.txt](categories/deployment/reference/CoupleJudge/backend/requirements-mysql.txt) · MAIN · [原始快照](sources/CoupleJudge/main/backend/requirements-mysql.txt)
- [backend/requirements.txt](categories/deployment/reference/CoupleJudge/backend/requirements.txt) · MAIN · [原始快照](sources/CoupleJudge/main/backend/requirements.txt)

## 算法与随机选择

加权随机、推荐算法及规则测试。

- [backend/app/services/decision_recommendations_v2.py](categories/algorithms/reference/CoupleJudge/backend/app/services/decision_recommendations_v2.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/app/services/decision_recommendations_v2.py)
- [backend/app/services/keyword_weighted_random.py](categories/algorithms/reference/CoupleJudge/backend/app/services/keyword_weighted_random.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/app/services/keyword_weighted_random.py)
- [backend/tests/test_structured_random_advice.py](categories/algorithms/reference/CoupleJudge/backend/tests/test_structured_random_advice.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/tests/test_structured_random_advice.py)

## 业务状态机与事件记录

决策、确认、修订、事件/统计；领域逻辑只作参考。

- [backend/app/models/compromise_record.py](categories/workflows/reference/CoupleJudge/backend/app/models/compromise_record.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/app/models/compromise_record.py)
- [backend/app/services/decision_outcomes.py](categories/workflows/reference/CoupleJudge/backend/app/services/decision_outcomes.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/app/services/decision_outcomes.py)
- [backend/app/services/decision_proposals.py](categories/workflows/reference/CoupleJudge/backend/app/services/decision_proposals.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/app/services/decision_proposals.py)
- [backend/app/services/love_bank.py](categories/workflows/reference/CoupleJudge/backend/app/services/love_bank.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/app/services/love_bank.py)
- [backend/app/services/outcome_reviews.py](categories/workflows/reference/CoupleJudge/backend/app/services/outcome_reviews.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/app/services/outcome_reviews.py)
- [backend/app/services/outcome_revisions.py](categories/workflows/reference/CoupleJudge/backend/app/services/outcome_revisions.py) · MAIN · [原始快照](sources/CoupleJudge/main/backend/app/services/outcome_revisions.py)

## 开发规范与项目管理

TODO、Handover、归档、发布标准、路线图。

- [archive/todolist/BTWN_Complete_Development_TODO_2026-11-07.md](categories/project-management/reference/CoupleJudge/archive/todolist/BTWN_Complete_Development_TODO_2026-11-07.md) · MAIN · [原始快照](sources/CoupleJudge/main/archive/todolist/BTWN_Complete_Development_TODO_2026-11-07.md)
- [archive/todolist/BTWN_Complete_Development_TODO_2026-11-08_revA.md](categories/project-management/reference/CoupleJudge/archive/todolist/BTWN_Complete_Development_TODO_2026-11-08_revA.md) · MAIN · [原始快照](sources/CoupleJudge/main/archive/todolist/BTWN_Complete_Development_TODO_2026-11-08_revA.md)
- [archive/todolist/BTWN_Complete_Development_TODO_2026-11-08_revB.md](categories/project-management/reference/CoupleJudge/archive/todolist/BTWN_Complete_Development_TODO_2026-11-08_revB.md) · MAIN · [原始快照](sources/CoupleJudge/main/archive/todolist/BTWN_Complete_Development_TODO_2026-11-08_revB.md)
- [archive/todolist/BTWN_Complete_Development_TODO_2026-11-14_revC.md](categories/project-management/reference/CoupleJudge/archive/todolist/BTWN_Complete_Development_TODO_2026-11-14_revC.md) · MAIN · [原始快照](sources/CoupleJudge/main/archive/todolist/BTWN_Complete_Development_TODO_2026-11-14_revC.md)
- [archive/todolist/BTWN_Complete_Development_TODO_2026-11-14_revD.md](categories/project-management/reference/CoupleJudge/archive/todolist/BTWN_Complete_Development_TODO_2026-11-14_revD.md) · MAIN · [原始快照](sources/CoupleJudge/main/archive/todolist/BTWN_Complete_Development_TODO_2026-11-14_revD.md)
- [archive/todolist/BTWN_Complete_Development_TODO_2026-11-14_revE.md](categories/project-management/reference/CoupleJudge/archive/todolist/BTWN_Complete_Development_TODO_2026-11-14_revE.md) · MAIN · [原始快照](sources/CoupleJudge/main/archive/todolist/BTWN_Complete_Development_TODO_2026-11-14_revE.md)
- [archive/todolist/BTWN_Complete_Development_TODO_2026-11-15_revF.md](categories/project-management/reference/CoupleJudge/archive/todolist/BTWN_Complete_Development_TODO_2026-11-15_revF.md) · MAIN · [原始快照](sources/CoupleJudge/main/archive/todolist/BTWN_Complete_Development_TODO_2026-11-15_revF.md)
- [archive/todolist/README.md](categories/project-management/reference/CoupleJudge/archive/todolist/README.md) · MAIN · [原始快照](sources/CoupleJudge/main/archive/todolist/README.md)
- [archive/todolist/TODOLIST_2026-11-24_pre-G4G2.md](categories/project-management/reference/CoupleJudge/archive/todolist/TODOLIST_2026-11-24_pre-G4G2.md) · MAIN · [原始快照](sources/CoupleJudge/main/archive/todolist/TODOLIST_2026-11-24_pre-G4G2.md)
- [archive/todolist/TODOLIST_2026-11-24_pre-G4H3E2.md](categories/project-management/reference/CoupleJudge/archive/todolist/TODOLIST_2026-11-24_pre-G4H3E2.md) · MAIN · [原始快照](sources/CoupleJudge/main/archive/todolist/TODOLIST_2026-11-24_pre-G4H3E2.md)
- [archive/todolist/TODOLIST_2026-11-25_pre-B4_9B6C.md](categories/project-management/reference/CoupleJudge/archive/todolist/TODOLIST_2026-11-25_pre-B4_9B6C.md) · MAIN · [原始快照](sources/CoupleJudge/main/archive/todolist/TODOLIST_2026-11-25_pre-B4_9B6C.md)
- [docs/BTWN_G01_B54_Go_NoGo_Matrix_20261121.md](categories/project-management/reference/CoupleJudge/docs/BTWN_G01_B54_Go_NoGo_Matrix_20261121.md) · MAIN · [原始快照](sources/CoupleJudge/main/docs/BTWN_G01_B54_Go_NoGo_Matrix_20261121.md)
- [docs/BTWN_V1_0_Daily_Handover_2026-11-25.md](categories/project-management/reference/CoupleJudge/docs/BTWN_V1_0_Daily_Handover_2026-11-25.md) · MAIN · [原始快照](sources/CoupleJudge/main/docs/BTWN_V1_0_Daily_Handover_2026-11-25.md)
- [docs/product/BTWN_iOS_Development_Plan.md](categories/project-management/reference/CoupleJudge/docs/product/BTWN_iOS_Development_Plan.md) · MAIN · [原始快照](sources/CoupleJudge/main/docs/product/BTWN_iOS_Development_Plan.md)
- [docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md](categories/project-management/reference/CoupleJudge/docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) · MAIN · [原始快照](sources/CoupleJudge/main/docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)
- [TODOLIST.md](categories/project-management/reference/CoupleJudge/TODOLIST.md) · MAIN · [原始快照](sources/CoupleJudge/main/TODOLIST.md)

<!-- CJ-B4-IMPORT-BEGIN -->
## CoupleJudge B4 候选资产（2026-11-25）

共 99 个分类文件；均为历史候选/参考，不是独立通用工具，不执行、不声明生产批准。

- [patches/b4_3c1_revision_test.py](categories/database/candidate/CoupleJudge/B4_20261125/patches/b4_3c1_revision_test.py) · candidate · `b4a6a4eab51f`
- [patches/b4_3c2a_backup_restore_r3.py](categories/database/candidate/CoupleJudge/B4_20261125/patches/b4_3c2a_backup_restore_r3.py) · candidate · `53f394b30fc5`
- [patches/b4_3c2b_cli_r1.py](categories/database/candidate/CoupleJudge/B4_20261125/patches/b4_3c2b_cli_r1.py) · candidate · `56322a8a9d73`
- [patches/b4_4a_f02_r1.py](categories/security/candidate/CoupleJudge/B4_20261125/patches/b4_4a_f02_r1.py) · candidate · `dc941bf8b9b6`
- [patches/b4_4b1_write_r1.py](categories/security/candidate/CoupleJudge/B4_20261125/patches/b4_4b1_write_r1.py) · candidate · `30d75fc9a9c9`
- [patches/b4_4b2a_http_r1.py](categories/security/candidate/CoupleJudge/B4_20261125/patches/b4_4b2a_http_r1.py) · candidate · `43a3af934b70`
- [patches/b4_4b2b_terminal_r1.py](categories/security/candidate/CoupleJudge/B4_20261125/patches/b4_4b2b_terminal_r1.py) · candidate · `eb534444133a`
- [patches/b4_5a_safe_send_r1.py](categories/security/candidate/CoupleJudge/B4_20261125/patches/b4_5a_safe_send_r1.py) · candidate · `cd53b669573b`
- [patches/b4_5b_main_r1.py](categories/security/candidate/CoupleJudge/B4_20261125/patches/b4_5b_main_r1.py) · candidate · `ac458929054a`
- [patches/b4_6a_private_get_r1.py](categories/security/candidate/CoupleJudge/B4_20261125/patches/b4_6a_private_get_r1.py) · candidate · `6dbc50e89dec`
- [patches/b4_6b1_pending_r1.py](categories/security/candidate/CoupleJudge/B4_20261125/patches/b4_6b1_pending_r1.py) · candidate · `786ced395d1e`
- [patches/b4_6b2_write_send_r1.py](categories/security/candidate/CoupleJudge/B4_20261125/patches/b4_6b2_write_send_r1.py) · candidate · `4e0f8b7a2ecf`
- [patches/b4_6c1_account_invite_r1.py](categories/security/candidate/CoupleJudge/B4_20261125/patches/b4_6c1_account_invite_r1.py) · candidate · `8c5e53b4ff8b`
- [patches/b4_6c2_unlink_r1.py](categories/security/candidate/CoupleJudge/B4_20261125/patches/b4_6c2_unlink_r1.py) · candidate · `f069aba13edb`
- [patches/b4_7_regression_r1.py](categories/testing/candidate/CoupleJudge/B4_20261125/patches/b4_7_regression_r1.py) · candidate · `6c1d5eb3f5f7`
- [patches/b4_8a_supervisor_r1.py](categories/security/candidate/CoupleJudge/B4_20261125/patches/b4_8a_supervisor_r1.py) · candidate · `1dd96c2474bb`
- [patches/b4_8b_entry_r1.py](categories/deployment/candidate/CoupleJudge/B4_20261125/patches/b4_8b_entry_r1.py) · candidate · `6a0f5747f5e3`
- [patches/b4_9a_network_r1.py](categories/testing/candidate/CoupleJudge/B4_20261125/patches/b4_9a_network_r1.py) · candidate · `2f650ed73076`
- [patches/b4_9b1_cache_r1.py](categories/deployment/candidate/CoupleJudge/B4_20261125/patches/b4_9b1_cache_r1.py) · candidate · `091a8a05695a`
- [patches/b4_9b2_proxy_r1.py](categories/deployment/candidate/CoupleJudge/B4_20261125/patches/b4_9b2_proxy_r1.py) · candidate · `a323d929f907`
- [patches/b4_9b3a_protocol_r2.py](categories/security/candidate/CoupleJudge/B4_20261125/patches/b4_9b3a_protocol_r2.py) · candidate · `d48987074249`
- [patches/b4_9b3b_client_api_r1.py](categories/client/candidate/CoupleJudge/B4_20261125/patches/b4_9b3b_client_api_r1.py) · candidate · `8c7d1ece1412`
- [patches/b4_9b4_page_privacy_r1.py](categories/client/candidate/CoupleJudge/B4_20261125/patches/b4_9b4_page_privacy_r1.py) · candidate · `88b0f7dfa6e7`
- [patches/b4_9b5_unlink_ui_r1.py](categories/client/candidate/CoupleJudge/B4_20261125/patches/b4_9b5_unlink_ui_r1.py) · candidate · `71f278476d7b`
- [patches/b4_9b6a_resume_r2.py](categories/client/candidate/CoupleJudge/B4_20261125/patches/b4_9b6a_resume_r2.py) · candidate · `cc2643bff70f`
- [patches/b4_9b6a_taro_build_r1.py](categories/client/candidate/CoupleJudge/B4_20261125/patches/b4_9b6a_taro_build_r1.py) · candidate · `95171d7e8f23`
- [patches/b4_9b6b_wire_r1.py](categories/testing/candidate/CoupleJudge/B4_20261125/patches/b4_9b6b_wire_r1.py) · candidate · `7b1384d27a63`
- [patches/b4_9b6c_https_r1.py](categories/deployment/candidate/CoupleJudge/B4_20261125/patches/b4_9b6c_https_r1.py) · candidate · `cdf7e286e4b3`
- [extracted_latest_patch_definitions/backend/Dockerfile.supervised-candidate](categories/deployment/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/Dockerfile.supervised-candidate) · candidate · `d5600a634110`
- [extracted_latest_patch_definitions/backend/app/api/auth.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/auth.py) · candidate · `e08a449d4f8a`
- [extracted_latest_patch_definitions/backend/app/api/couples.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/couples.py) · candidate · `c3eb19e7f943`
- [extracted_latest_patch_definitions/backend/app/api/decision_constraints.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/decision_constraints.py) · candidate · `9e818c4bc061`
- [extracted_latest_patch_definitions/backend/app/api/decision_invitations.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/decision_invitations.py) · candidate · `623008ef5dec`
- [extracted_latest_patch_definitions/backend/app/api/decisions.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/decisions.py) · candidate · `a08d46910f99`
- [extracted_latest_patch_definitions/backend/app/api/g01_unlink_candidate.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/g01_unlink_candidate.py) · candidate · `d1d52640103d`
- [extracted_latest_patch_definitions/backend/app/api/love_bank.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/love_bank.py) · candidate · `a825a5ee377c`
- [extracted_latest_patch_definitions/backend/app/api/outcome_reviews.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/outcome_reviews.py) · candidate · `1592f2cab1ba`
- [extracted_latest_patch_definitions/backend/app/api/outcome_revisions.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/outcome_revisions.py) · candidate · `6b79b4f502a3`
- [extracted_latest_patch_definitions/backend/app/api/outcomes.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/outcomes.py) · candidate · `93d51f6e29b7`
- [extracted_latest_patch_definitions/backend/app/api/recommendations.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/recommendations.py) · candidate · `8bdcd8eeaf22`
- [extracted_latest_patch_definitions/backend/app/database.py](categories/database/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/database.py) · candidate · `4cf1b4da4c68`
- [extracted_latest_patch_definitions/backend/app/main.py](categories/deployment/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/main.py) · candidate · `712147ee381a`
- [extracted_latest_patch_definitions/backend/app/schemas/couple_unlink.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/schemas/couple_unlink.py) · candidate · `b0e9e4aeb720`
- [extracted_latest_patch_definitions/backend/app/services/couple_access.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/couple_access.py) · candidate · `bd8928062bde`
- [extracted_latest_patch_definitions/backend/app/services/couple_business_write.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/couple_business_write.py) · candidate · `120e5f43aea3`
- [extracted_latest_patch_definitions/backend/app/services/couple_linking.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/couple_linking.py) · candidate · `a19bda6deb42`
- [extracted_latest_patch_definitions/backend/app/services/couple_unlink.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/couple_unlink.py) · candidate · `487ab4c8cc36`
- [extracted_latest_patch_definitions/backend/app/services/g01_account_invite_boundary_candidate.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_account_invite_boundary_candidate.py) · candidate · `a018d48a142b`
- [extracted_latest_patch_definitions/backend/app/services/g01_business_write_safe_send_candidate.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_business_write_safe_send_candidate.py) · candidate · `292cc73a31ef`
- [extracted_latest_patch_definitions/backend/app/services/g01_couple_me_safe_send_candidate.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_couple_me_safe_send_candidate.py) · candidate · `32d27f357b18`
- [extracted_latest_patch_definitions/backend/app/services/g01_mysql_f02_stage_v1.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_mysql_f02_stage_v1.py) · candidate · `fd121743a50f`
- [extracted_latest_patch_definitions/backend/app/services/g01_mysql_lock_v2.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_mysql_lock_v2.py) · candidate · `09a58b5b08f1`
- [extracted_latest_patch_definitions/backend/app/services/g01_mysql_read_scope_v1.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_mysql_read_scope_v1.py) · candidate · `64ff47d6b663`
- [extracted_latest_patch_definitions/backend/app/services/g01_mysql_unlink_scope_stage_v1.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_mysql_unlink_scope_stage_v1.py) · candidate · `453d8e757ce3`
- [extracted_latest_patch_definitions/backend/app/services/g01_private_get_registry_candidate.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_private_get_registry_candidate.py) · candidate · `82e8cc04fba4`
- [extracted_latest_patch_definitions/backend/app/services/g01_recent_auth.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_recent_auth.py) · candidate · `e0ee47937058`
- [extracted_latest_patch_definitions/backend/app/services/g01_relationship_headers_candidate.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_relationship_headers_candidate.py) · candidate · `faaba1671fe1`
- [extracted_latest_patch_definitions/backend/app/services/g01_send_supervisor_candidate.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_send_supervisor_candidate.py) · candidate · `480ecb2fb050`
- [extracted_latest_patch_definitions/backend/app/services/g01_terminal_dispatch_candidate.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_terminal_dispatch_candidate.py) · candidate · `b352100b08da`
- [extracted_latest_patch_definitions/backend/app/services/g01_terminal_replay_candidate.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_terminal_replay_candidate.py) · candidate · `40db5f3bc474`
- [extracted_latest_patch_definitions/backend/app/services/g01_unlink_boundary_candidate.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_unlink_boundary_candidate.py) · candidate · `91cc69aabd21`
- [extracted_latest_patch_definitions/backend/app/services/outcome_reviews.py](categories/security/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/outcome_reviews.py) · candidate · `f60c2d6ba15e`
- [extracted_latest_patch_definitions/backend/app/supervised_entry.py](categories/deployment/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/supervised_entry.py) · candidate · `bbbabe88862b`
- [extracted_latest_patch_definitions/deployment/nginx.conf](categories/deployment/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/deployment/nginx.conf) · candidate · `f17dae99ba7b`
- [extracted_latest_patch_definitions/frontend/src/app.ts](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/app.ts) · candidate · `abea2df61f12`
- [extracted_latest_patch_definitions/frontend/src/components/privacy-page.tsx](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/components/privacy-page.tsx) · candidate · `ac3ff6f898b8`
- [extracted_latest_patch_definitions/frontend/src/components/unlink-panel.tsx](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/components/unlink-panel.tsx) · candidate · `85c88dd7486d`
- [extracted_latest_patch_definitions/frontend/src/pages/couple-link/index.tsx](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/couple-link/index.tsx) · candidate · `bee0fe1ba10f`
- [extracted_latest_patch_definitions/frontend/src/pages/decision-outcome/index.tsx](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/decision-outcome/index.tsx) · candidate · `3ccbae2244ec`
- [extracted_latest_patch_definitions/frontend/src/pages/decision-recommendation/index.tsx](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/decision-recommendation/index.tsx) · candidate · `4ffe5d770981`
- [extracted_latest_patch_definitions/frontend/src/pages/decisions/index.tsx](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/decisions/index.tsx) · candidate · `9768da6e850f`
- [extracted_latest_patch_definitions/frontend/src/pages/index/index.tsx](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/index/index.tsx) · candidate · `b1dc9ac14aea`
- [extracted_latest_patch_definitions/frontend/src/pages/love-bank/index.tsx](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/love-bank/index.tsx) · candidate · `2cb513fd1378`
- [extracted_latest_patch_definitions/frontend/src/pages/my-proposal/index.tsx](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/my-proposal/index.tsx) · candidate · `3836132cdeb5`
- [extracted_latest_patch_definitions/frontend/src/pages/profile/index.tsx](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/profile/index.tsx) · candidate · `3407b245ddd5`
- [extracted_latest_patch_definitions/frontend/src/services/api-client.ts](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/api-client.ts) · candidate · `d7e03221bcf6`
- [extracted_latest_patch_definitions/frontend/src/services/auth-session.ts](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/auth-session.ts) · candidate · `eee34b859f85`
- [extracted_latest_patch_definitions/frontend/src/services/decision-api.ts](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/decision-api.ts) · candidate · `66b807e3622b`
- [extracted_latest_patch_definitions/frontend/src/services/foreground-privacy.ts](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/foreground-privacy.ts) · candidate · `a87895e84745`
- [extracted_latest_patch_definitions/frontend/src/services/page-privacy.ts](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/page-privacy.ts) · candidate · `3f8ba154f4c4`
- [extracted_latest_patch_definitions/frontend/src/services/relationship-privacy.ts](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/relationship-privacy.ts) · candidate · `029449d707ed`
- [extracted_latest_patch_definitions/frontend/src/services/unlink-api.ts](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/unlink-api.ts) · candidate · `e2eb980c66e6`
- [extracted_latest_patch_definitions/frontend/src/services/wechat-login.ts](categories/client/candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/wechat-login.ts) · candidate · `aa90594c4643`
- [historical_packages/CoupleJudge_B4_3B1_SQLite_R1.zip](categories/database/candidate/CoupleJudge/B4_20261125/historical_packages/CoupleJudge_B4_3B1_SQLite_R1.zip) · candidate · `9061b5ebb0b0`
- [historical_packages/extracted/CoupleJudge_B4_3B1_SQLite_R1/build.py](categories/database/candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B1_SQLite_R1/build.py) · candidate · `c9fba689058f`
- [historical_packages/extracted/CoupleJudge_B4_3B1_SQLite_R1/migration.py](categories/database/candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B1_SQLite_R1/migration.py) · candidate · `b85b007cfba2`
- [historical_packages/extracted/CoupleJudge_B4_3B1_SQLite_R1/test.py](categories/database/candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B1_SQLite_R1/test.py) · candidate · `2c55c76a3b30`
- [historical_packages/CoupleJudge_B4_3B2_MySQL_R1.zip](categories/database/candidate/CoupleJudge/B4_20261125/historical_packages/CoupleJudge_B4_3B2_MySQL_R1.zip) · candidate · `102f22c17592`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/build.py](categories/database/candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/build.py) · candidate · `42986d81c9ea`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/run_mysql.py](categories/database/candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/run_mysql.py) · candidate · `e9ce54ada7dc`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/migration_mysql.py](categories/database/candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/migration_mysql.py) · candidate · `5e7cb4eee0e7`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/baseline.json](categories/database/candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/baseline.json) · candidate · `50552933acae`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/changes.json](categories/database/candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/changes.json) · candidate · `5633e2ee0e8a`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/0001_initial_initial_six_table_schema.py](categories/database/candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/0001_initial_initial_six_table_schema.py) · candidate · `00ab0755d536`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/0002_outcomes_add_final_choice_and_reporter.py](categories/database/candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/0002_outcomes_add_final_choice_and_reporter.py) · candidate · `5d52a7a09a4e`
- [historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/0008_wechat_auth_sessions.py](categories/database/candidate/CoupleJudge/B4_20261125/historical_packages/extracted/CoupleJudge_B4_3B2_MySQL_R1/0008_wechat_auth_sessions.py) · candidate · `7f7ece9ff424`
<!-- CJ-B4-IMPORT-END -->

## 最新候选验收记录（2026-11-26）

- [B4.9B6C-R1 本地 HTTPS 联合验收 PASS](categories/deployment/candidate/CoupleJudge/B4_20261125/VALIDATION_B4_9B6C_R1_20261126.md)：Docker/Linux/MySQL/Nginx/TLS 隔离实测；真机、外网和生产未验收，仍为 candidate。

## 双设备局域网诊断（2026-11-26）

- [R3 验收及脱敏 PowerShell 参考](categories/environment/candidate/CoupleJudge/B4_9B6D_LAN_R3/VALIDATION.md)：两台手机真实微信 HTTP GET PASS，清理通过；参数化参考尚未独立验收。
- [微信 wx.request 诊断项目](categories/testing/candidate/CoupleJudge/B4_9B6D_WX_PROBE/README.md)：无身份或私密数据；HTTPS、真实登录和生产仍未验收。

- [B4.9B6D 临时 CA 与双设备 HTTPS 诊断候选](categories/deployment/candidate/CoupleJudge/B4_9B6D_TLS_R1/VALIDATION.md)（2026-11-26）：证书及双手机 TLS 请求通过；Android 有证书拒绝记录，微信 HTTPS 未验收。参数化参考未独立验证。

- [B4.9B6D Tailscale 私有 HTTPS 双真机微信诊断](categories/deployment/candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION.md)（2026-11-26）：双真机 PASS（用户报告），保留合法域名及 TLS 校验要求；后台诊断清理、访问策略与真实登录待验收。脱敏参考，非独立正式工具。

- [B4.9B6D 内部网络临时 MySQL 初始化](categories/database/candidate/CoupleJudge/B4_9B6D_INTERNAL_MYSQL/VALIDATION.md)：用户实测空库、应用账号、无发布端口 PASS；数据库继续运行，迁移和清理待验收，方法参考非独立工具。

- [B4.9B6D-B6.3 内部 MySQL 迁移验收](categories/database/candidate/CoupleJudge/B4_9B6D_INTERNAL_MYSQL/VALIDATION_B6_3.md)：九项候选迁移通过、15 张空表、辅助容器清理；非生产或正式 CLI 登记，数据库保留运行。

- [B4.9B6D-B6.4 本机双网络业务栈验收](categories/deployment/candidate/CoupleJudge/B4_9B6D_BUSINESS_LOCAL/VALIDATION_B6_4.md)：精确镜像、15 张空表、监督进程、loopback Nginx、未认证拒绝与隔离通过；真实身份及远程业务接入未验收，方法参考非独立工具。

- [B4.9B6D-B6.5 Tailscale 真实健康接口验收](categories/deployment/candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION_B6_5.md)：后台私有 HTTPS、Windows 与双手机返回实际 Backend JSON、未配置业务路径 404；完整路由与共享范围审查、真实认证待验收。

- [B4.9B6D 微信认证网络及凭证预检](categories/security/candidate/CoupleJudge/B4_9B6D_WECHAT_PREFLIGHT/VALIDATION.md)：官方 HTTPS、凭证格式、Git 忽略及 AppID 一致性用户实测通过；未注入或真实认证，设备共享仍待确认。

- [B4.9B6D-B6.8 微信凭证安全注入与 Backend 受控替换](categories/security/candidate/CoupleJudge/B4_9B6D_WECHAT_PREFLIGHT/VALIDATION_B6_8.md)：用户实测替换成功、健康检查及业务路径拒绝通过，旧容器保留停止；回退分支、真实登录及设备共享未验收。

- [B4.9B6D-B6.8 Backend 凭证注入验收](categories/security/candidate/CoupleJudge/B4_9B6D_WECHAT_PREFLIGHT/VALIDATION_B6_8.md)：用户实测替换、健康检查及隔离通过；回退路径未执行，真实登录和访问范围待确认。

- [B4.9B6D-B7.1 独立微信真机候选构建验收](categories/client/candidate/CoupleJudge/B4_9B6D_REAL_DEVICE_BUILD/VALIDATION.md)：用户实测 TypeScript、Taro、9 页及 HTTPS 配置通过，历史候选未修改；真实登录、设备权限及业务验收待完成。脱敏方法参考。

- [B4.9B6D-B7.2 受控微信认证接口验收](categories/deployment/candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION_B7_2.md)：私有网络授权确认、有限路径及拒绝探测通过；真实认证、完整业务、回退故障实测尚未完成。

- [C1 双真机真实微信登录及只读审计](categories/testing/candidate/CoupleJudge/C1_REAL_WECHAT_LOGIN/VALIDATION.md)：两个独立身份、三个有效会话、零情侣关系，用户实测；附参数化审计参考，包装版本尚未独立实测。

- [C2.1 情侣邀请接口受控接入验收](categories/deployment/candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION_C2_1.md)：三个邀请路径授权拦截及未开放路径探测用户实测通过，真实绑定和故障回退待验收。

- [C2 真实情侣绑定前后审计](categories/testing/candidate/CoupleJudge/C2_REAL_COUPLE_BINDING/VALIDATION.md)：两用户、一有效情侣关系、两成员记录、一已接受邀请；用户实测通过，附参数化只读审计参考，包装版本未独立实测。

- [C3.1 动态决策路径与授权检查](categories/deployment/candidate/CoupleJudge/B4_9B6D_TAILSCALE/VALIDATION_C3_1.md)：用户实测 16 项本地及远程授权探测、动态转发与范围外拒绝通过；真实业务及故障回退待验收。

- [C2.4/C3.2 双真机绑定状态与决策邀请验收](categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_2.md)：用户确认九项 UI 检查通过；数据库决策核对、刷新延迟、异常流程待测。

- [C3.3 双真机独立方案提交验收](categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_3.md)：用户确认九项 UI 检查通过，双方提交及待生成状态一致；数据库专项及推荐验收待完成。

- [C3.4 双真机快速决策推荐验收](categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_4.md)：用户确认十项 UI 检查通过；双端读取一致、重进结果不变，数据库元数据及并发保护待测。

- [C3.5 双真机最终选择与独立确认](categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_5.md)：用户确认十三项 UI 检查通过，从 1/2 独立确认到 2/2 共同认可；数据库专项、异议及修订待测。

- [C3.6 双真机个人反馈 UI 隔离验收](categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_6.md)：用户确认十二项检查通过，独立测试评分保持，最终结果不变；API 隐私及数据库专项待验收。

- [C3.7 双真机高级条件输入与保存验收](categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_7.md)：用户确认十五项 UI 检查通过；结构化推荐与数据库字段专项核对待完成。

- [C3.8 结构化推荐部分验收与待排查缺陷](categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_8_OPEN.md)：10 PASS、1 N/A、1 FAIL；条件提醒一致性未通过，源代码提取规则存在兼容性风险，实际根因待核对。

## 2026-11-26 晚间：Parser、构建及分层验收通用参考（candidate v0.1）
- [无损结果展示 / Parser 兼容与 JS 示例、自测](categories/client/candidate/CoupleJudge/20261126_PARSER_RUNTIME/PARSER_COMPATIBILITY.md) — 游戏存档、随机奖励、历史 UI；新编示例未执行测试。
- [显式构建模式与 Runtime 预检](categories/environment/candidate/CoupleJudge/20261126_PARSER_RUNTIME/BUILD_AND_RUNTIME_PREFLIGHT.md) — Taro/Webpack、Unity 构建原则；未独立验收。
- [Windows 网络诊断脚本及说明](categories/environment/candidate/CoupleJudge/20261126_PARSER_RUNTIME/NETWORK_DIAGNOSTIC_README.md) — 原命令实测，参数化包装未独立测试。
- [分层回归与验收模板](categories/testing/candidate/CoupleJudge/20261126_PARSER_RUNTIME/LAYERED_ACCEPTANCE.md) — 单测到真机及发布门禁。
- [日终交接与 TODO 归档模板](categories/project-management/candidate/CoupleJudge/20261126_PARSER_RUNTIME/DAILY_HANDOVER_TEMPLATE.md) — 版本证据及归档。
- 原项目本机修复未提交，不冒充原源码快照；C3.8 旧双真机 FAIL 保留，修复后同版本双真机待验证。所有新增均为 candidate，不改变 MAIN reference 数量。

## 版本管理与历史归档（2026-11-26）
按 [RDC-STD-002](STANDARD.md) 仅列最新有效版本；旧版无损移入原目录 archive/，见 [归档映射](standards/ARCHIVE_REGISTRY.md)。历史导入 manifest 的原路径以映射为准。
[数据库旧版归档](categories/database/candidate/CoupleJudge/B4_20261125/patches/archive/README.md) · [协议旧版归档](categories/security/candidate/CoupleJudge/B4_20261125/patches/archive/README.md)；R2 resume 依赖 R1 build，两者仍保留。

## B4_UNIFIED_20261127 — reviewed candidate and provenance

- [Import manifest](sources/CoupleJudge/B4_UNIFIED_20261127/IMPORT_MANIFEST.json): 73 technical assets (50 identical, 8 EOL-only, 15 new/updated); 16 original historical runner texts.
- [Review and acceptance boundaries](categories/project-management/candidate/CoupleJudge/B4_UNIFIED_20261127/REVIEW.md)
- [RDC-STD-003 test runner standard](standards/TEST_RUNNER_STANDARD.md)
- Source: `2629a28217bb3ff14bc64809ac3908a7afe1f718`; previous B4 baselines retained for historical reproduction. No active duplicate for the 58 reused assets. No independent tool or release approval.

- [client](categories/client/candidate/CoupleJudge/B4_UNIFIED_20261127/README.md)
- [database](categories/database/candidate/CoupleJudge/B4_UNIFIED_20261127/README.md)
- [deployment](categories/deployment/candidate/CoupleJudge/B4_UNIFIED_20261127/README.md)
- [environment](categories/environment/candidate/CoupleJudge/B4_UNIFIED_20261127/README.md)
- [file-integrity](categories/file-integrity/candidate/CoupleJudge/B4_UNIFIED_20261127/README.md)
- [project-management](categories/project-management/candidate/CoupleJudge/B4_UNIFIED_20261127/README.md)
- [testing](categories/testing/candidate/CoupleJudge/B4_UNIFIED_20261127/README.md)
