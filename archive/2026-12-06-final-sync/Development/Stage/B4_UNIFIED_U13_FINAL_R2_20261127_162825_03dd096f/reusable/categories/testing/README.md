# 自动化测试与故障注入

API、IDOR、并发、弱网、重试、数据库集成及客户端契约。

**状态：** reference 为历史项目原始实现，尚未单独通用化。candidate 为隔离候选/未完成或未独立验收的实验；tools 为未来经过独立验收的通用工具。不得将 reference/candidate 当成生产批准。

## 原始参考文件（CoupleJudge）

- [backend/tests/test_http_concurrency_atomic.py](reference/CoupleJudge/backend/tests/test_http_concurrency_atomic.py) — MAIN reference
- [backend/tests/test_http_concurrency_revision.py](reference/CoupleJudge/backend/tests/test_http_concurrency_revision.py) — MAIN reference
- [backend/tests/test_http_idor.py](reference/CoupleJudge/backend/tests/test_http_idor.py) — MAIN reference
- [backend/tests/test_http_retry_recovery.py](reference/CoupleJudge/backend/tests/test_http_retry_recovery.py) — MAIN reference
- [backend/tests/test_logout_revocation.py](reference/CoupleJudge/backend/tests/test_logout_revocation.py) — MAIN reference
- [backend/tests/test_models.py](reference/CoupleJudge/backend/tests/test_models.py) — MAIN reference
- [backend/tests/test_mysql_constraints_integration.py](reference/CoupleJudge/backend/tests/test_mysql_constraints_integration.py) — MAIN reference
- [backend/tests/test_mysql_target_guard.py](reference/CoupleJudge/backend/tests/test_mysql_target_guard.py) — MAIN reference
- [backend/tests/test_step09_api.py](reference/CoupleJudge/backend/tests/test_step09_api.py) — MAIN reference
- [backend/tests/test_step11_migrations.py](reference/CoupleJudge/backend/tests/test_step11_migrations.py) — MAIN reference
- [backend/tests/test_step22_9_7_wechat_auth.py](reference/CoupleJudge/backend/tests/test_step22_9_7_wechat_auth.py) — MAIN reference
- [backend/tests/test_step28c_confirmation_race.py](reference/CoupleJudge/backend/tests/test_step28c_confirmation_race.py) — MAIN reference
- [backend/tests/test_step28c_feedback_race.py](reference/CoupleJudge/backend/tests/test_step28c_feedback_race.py) — MAIN reference
- [backend/tests/test_step28c_mixed_operation_race.py](reference/CoupleJudge/backend/tests/test_step28c_mixed_operation_race.py) — MAIN reference
- [backend/tests/test_step28c_revision_archive_race.py](reference/CoupleJudge/backend/tests/test_step28c_revision_archive_race.py) — MAIN reference
- [backend/tests/test_step28c_revision_submission_race.py](reference/CoupleJudge/backend/tests/test_step28c_revision_submission_race.py) — MAIN reference
- [backend/tests/test_step28c_two_partner_confirmation_race.py](reference/CoupleJudge/backend/tests/test_step28c_two_partner_confirmation_race.py) — MAIN reference
- [backend/tests/test_step28d_expected_revision.py](reference/CoupleJudge/backend/tests/test_step28d_expected_revision.py) — MAIN reference
- [frontend/tests/test_step28d_version_contract.cjs](reference/CoupleJudge/frontend/tests/test_step28d_version_contract.cjs) — MAIN reference

## 候选资产

[候选收录清单](../../sources/CoupleJudge/stage/README.md)（已收录历史候选，见下方文件链接）。

## 新工具收录

按 [收录规范](../../CONTRIBUTING.md) 使用 `tools/<tool-name>/<version>/`，维护本分类索引与根 [INDEX](../../INDEX.md)。

<!-- CJ-B4-IMPORT-BEGIN -->
## CoupleJudge B4 候选资产（2026-11-25）

共 3 个分类文件；均为历史候选/参考，不是独立通用工具，不执行、不声明生产批准。

- [patches/b4_7_regression_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_7_regression_r1.py) · candidate · `6c1d5eb3f5f7`
- [patches/b4_9a_network_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_9a_network_r1.py) · candidate · `2f650ed73076`
- [patches/b4_9b6b_wire_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_9b6b_wire_r1.py) · candidate · `7b1384d27a63`
<!-- CJ-B4-IMPORT-END -->

## 双设备局域网诊断（2026-11-26）

- [R3 验收及脱敏 PowerShell 参考](../../categories/environment/candidate/CoupleJudge/B4_9B6D_LAN_R3/VALIDATION.md)：两台手机真实微信 HTTP GET PASS，清理通过；参数化参考尚未独立验收。
- [微信 wx.request 诊断项目](../../categories/testing/candidate/CoupleJudge/B4_9B6D_WX_PROBE/README.md)：无身份或私密数据；HTTPS、真实登录和生产仍未验收。

- [C1 双真机真实微信登录及只读审计](candidate/CoupleJudge/C1_REAL_WECHAT_LOGIN/VALIDATION.md)：两个独立身份、三个有效会话、零情侣关系，用户实测；附参数化审计参考，包装版本尚未独立实测。

- [C2 真实情侣绑定前后审计](candidate/CoupleJudge/C2_REAL_COUPLE_BINDING/VALIDATION.md)：两用户、一有效情侣关系、两成员记录、一已接受邀请；用户实测通过，附参数化只读审计参考，包装版本未独立实测。

- [C2.4/C3.2 双真机绑定状态与决策邀请验收](candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_2.md)：用户确认九项 UI 检查通过；数据库决策核对、刷新延迟、异常流程待测。

- [C3.3 双真机独立方案提交验收](candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_3.md)：用户确认九项 UI 检查通过，双方提交及待生成状态一致；数据库专项及推荐验收待完成。

- [C3.4 双真机快速决策推荐验收](candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_4.md)：用户确认十项 UI 检查通过；双端读取一致、重进结果不变，数据库元数据及并发保护待测。

- [C3.5 双真机最终选择与独立确认](candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_5.md)：用户确认十三项 UI 检查通过，从 1/2 独立确认到 2/2 共同认可；数据库专项、异议及修订待测。

- [C3.6 双真机个人反馈 UI 隔离验收](candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_6.md)：用户确认十二项检查通过，独立测试评分保持，最终结果不变；API 隐私及数据库专项待验收。

- [C3.7 双真机高级条件输入与保存验收](candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_7.md)：用户确认十五项 UI 检查通过；结构化推荐与数据库字段专项核对待完成。

- [C3.8 结构化推荐部分验收与待排查缺陷](candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_8_OPEN.md)：10 PASS、1 N/A、1 FAIL；条件提醒一致性未通过，源代码提取规则存在兼容性风险，实际根因待核对。

- [2026-11-26 分层验收模板](candidate/CoupleJudge/20261126_PARSER_RUNTIME/LAYERED_ACCEPTANCE.md) — candidate；不覆盖 C3.8 OPEN 证据。

## B4_UNIFIED_20261127

- [Candidate assets and historical reference runners](candidate/CoupleJudge/B4_UNIFIED_20261127/README.md) — no production or independent-tool approval.
