# BTWN 本地 MySQL 验证记录 — 2026-10-30

日期按 Europe/London。证据来自用户本次贴回的 PowerShell 输出。仍在 Step 6.80.60；不解除 MySQL Alembic 锁，不操作真实 SQLite。

## 环境恢复

- Git 状态为 `## main...origin/main`，工作区干净；未重新 fetch，不表示已核实远端实时状态或具体提交内容。
- Docker Desktop 起初不可连接，启动后原 `btwn-mysql-test` 显示退出；用户执行 docker start。
- MySQL 查询返回 8.0.46，只看到初始化库 btwn_test；原专用约束测试库不存在，符合 tmpfs 不持久的限制。
- 创建 btwn_test_constraints。首次建表未见输出，退出码为 0，但随后明确查询得到 CHECK_OK 0，未计为建表成功。
- 独立 Python 输出检查返回 PYTHON_EXEC_OK。重新执行带进度输出的建表命令，实际返回 Models: 11、Tables before: 0、Tables after: 11、CONSTRAINT_TEST_SCHEMA_OK。
- 建表只在专用临时库执行 ORM create_all，不是正式迁移。

## outcome_reviews.confirmation CHECK

- NULL、confirmed、disputed 均成功写入，刷新后的读取值与输入一致。
- invalid_value 被 MySQL CHECK 错误码 3819 拒绝。
- 整体事务回滚后，新会话确认 User、Couple、Decision、OutcomeReview 均为 0 条。
- 最终输出 REVIEW_CONFIRMATION_CHECK_OK; ROLLBACK_OK。
- 仅验证数据库取值约束，不验证确认权限、关系成员资格或双方共同确认业务逻辑。

## outcome_reviews.satisfaction_score CHECK

- NULL 及整数 1、2、3、4、5 均成功写入，刷新读取值与输入一致。
- 0、6 均被 MySQL CHECK 错误码 3819 拒绝。
- 整体事务回滚后，新会话确认 User、Couple、Decision、OutcomeReview 均为 0 条。
- 最终输出 REVIEW_SCORE_CHECK_OK; ROLLBACK_OK。
- 本项只验证所列评分取值，不验证评分权限或私人反馈可见性。

## outcome_reviews.would_repeat CHECK

- NULL、yes、no、maybe 均成功写入，刷新读取值与输入一致。
- invalid_value 被 MySQL CHECK 错误码 3819 拒绝。
- 整体回滚后，新会话确认 User、Couple、Decision、OutcomeReview 均为 0 条。
- 最终输出 REVIEW_WOULD_REPEAT_CHECK_OK; ROLLBACK_OK。

## outcome_reviews 外键

- 有效决策和用户可以写入评价。
- 不存在的 case_id 和 user_id 分别被 MySQL 外键错误码 1452 拒绝。
- 整体回滚后，新会话确认 User、Couple、Decision、OutcomeReview 均为 0 条。
- 最终输出 REVIEW_FOREIGN_KEYS_OK; ROLLBACK_OK。
- 本项仅验证引用存在性，不验证用户是否属于该情侣关系或是否有评价权限。

## 首轮收尾（随后用户授权继续）

- 今天约定的结果评价表约束验证已完成：confirmation、satisfaction_score、would_repeat 三项 CHECK，以及 case_id、user_id 两个外键的所列样例均通过。
- 联合主键已于 2026-10-29 验证，今天未重复执行。不能把本组通过表述为全部数据库或业务验收通过。
- 所有测试事务已回滚；今日记录已整理，不再扩展到其他表。
- 本次仅更新仓库外的验证记录，未同步改写项目 README、TODOLIST 或仓库内交接文件。
- 原 btwn-mysql-test 容器未执行停止或删除；tmpfs 数据不持久，下次先确认现场再继续。

本文件在项目仓库之外。本轮未修改项目代码、真实 SQLite 或 Alembic 锁，未提交、推送或部署。最新完整后端回归证据仍为 2026-10-28 的 223/223，今天没有重跑全套。

## 继续开发：outcome_revisions 联合主键

- 用户要求继续工作至其界面额度剩余约 20%；助手无法读取该额度，由用户接近阈值时提醒。此前收尾不是今天最终结束。
- 同一 case_id 的 revision=2 和 revision=3 可同时写入；重复的 (case_id, revision=2) 被 MySQL 错误码 1062 拒绝。
- 保存点回滚后仍保留两条测试历史；整体回滚后，新会话确认 User、Couple、Decision、OutcomeRevision 均为 0 条。
- 最终输出 REVISION_PRIMARY_KEY_OK; ROLLBACK_OK。
- 本项只验证联合主键，不验证版本连续递增、审计不可修改或修订权限。

## outcome_revisions 外键

- 有效决策和修订人配合空旧上报人或有效旧上报人均可写入。
- 不存在的 case_id、old_reported_by、revised_by 分别被 MySQL 外键错误码 1452 拒绝。
- 整体事务回滚后，新会话确认 User、Couple、Decision、OutcomeRevision 均为 0 条。
- 最终输出 REVISION_FOREIGN_KEYS_OK; ROLLBACK_OK。
- 本项验证引用存在性，不验证用户成员资格或修订权限。

## outcome_review_archives 联合主键

- 同一决策下不同用户的同版本归档、同一用户的不同版本归档均可共存，共写入三条测试记录。
- 重复的 (case_id, revision, user_id) 被 MySQL 错误码 1062 拒绝；保存点回滚后仍为三条记录。
- 整体回滚后，新会话确认 User、Couple、Decision、OutcomeReviewArchive 均为 0 条。
- 最终输出 ARCHIVE_PRIMARY_KEY_OK; ROLLBACK_OK。
- 本项只验证联合主键所列组合，不验证归档访问权限、版本合法性或不可修改规则。

## outcome_review_archives 外键

- 有效决策和用户引用可写入归档；不存在的 case_id、user_id 分别被 MySQL 错误码 1452 拒绝。
- 整体回滚后，新会话确认 User、Couple、Decision、OutcomeReviewArchive 均为 0 条。
- 最终输出 ARCHIVE_FOREIGN_KEYS_OK; ROLLBACK_OK。
- 本项只验证引用存在性，不验证归档访问权限或用户是否属于相关情侣关系。

## decision_constraints 唯一约束

- 同一决策的 A、B 条件记录可共存；分别重复 A、B 均被 MySQL 错误码 1062 拒绝，并确认错误指向 uq_decision_constraints_case_side。
- 保存点回滚后仍为两条条件记录；整体回滚后新会话确认 User、Couple、Decision、DecisionConstraint 均为 0 条。
- 最终输出 DECISION_CONSTRAINT_UNIQUE_OK; ROLLBACK_OK。
- 本项不验证用户是否有权提交对应侧的条件。

## decision_constraints.side CHECK

- A、B 均写入成功且刷新读取一致；单字符 X 被 MySQL 错误码 3819 拒绝，并确认错误指向 ck_decision_constraint_side。
- 整体回滚后，新会话确认 User、Couple、Decision、DecisionConstraint 均为 0 条。
- 最终输出 DECISION_CONSTRAINT_SIDE_OK; ROLLBACK_OK。
- 此测试未覆盖大小写变体或空白字符，不宣称数据库按大小写严格限定 A/B。

## decision_constraints 数值 CHECK

- budget_max_minor、option_cost_minor 分别接受 NULL、0、10，分别拒绝 -1。
- available_minutes、option_minutes 分别接受 NULL、1、11，分别拒绝 0。
- 合法值刷新读取一致；非法值均产生 MySQL 3819，并逐项匹配对应 CHECK 名称。
- 整体回滚后，新会话确认 User、Couple、Decision、DecisionConstraint 均为 0 条。
- 最终输出 DECISION_CONSTRAINT_NUMERIC_CHECKS_OK; ROLLBACK_OK。
- 仅验证所列下限样例，不涵盖整数上限、货币单位换算或 API 输入校验。

## decision_constraints 外键

- 有效决策和提交人可以写入条件记录；不存在的 case_id、submitted_by 分别被 MySQL 错误码 1452 拒绝。
- 整体回滚后，新会话确认 User、Couple、Decision、DecisionConstraint 均为 0 条。
- 最终输出 DECISION_CONSTRAINT_FOREIGN_KEYS_OK; ROLLBACK_OK。
- 本项只验证引用存在性，不验证提交人的成员资格或对应侧操作权限。

## compromise_records 唯一约束

- 两个不同决策可以分别写入记录，共两条。
- 同一决策即使 confirmed_revision 从 1 改为 2，重复插入仍被 MySQL 1062 拒绝，错误匹配 uq_compromise_records_case_id。
- 保存点回滚后仍为两条；整体回滚后新会话确认 User、Couple、Decision、CompromiseRecord 均为 0 条。
- 最终输出 COMPROMISE_UNIQUE_OK; ROLLBACK_OK。
- 本项验证数据库去重，不验证双方确认后才计入爱情银行或旧版记录排除规则。

## compromise_records 外键

- 有效决策配合两个用户都为空、任一为空、两个均存在的四种组合均可写入。
- 不存在的 case_id、compromising_user_id、supported_user_id 分别被 MySQL 1452 拒绝。
- 整体回滚后，新会话确认 User、Couple、Decision、CompromiseRecord 均为 0 条。
- 最终输出 COMPROMISE_FOREIGN_KEYS_OK; ROLLBACK_OK。
- 本项只验证引用存在性及用户字段可空性，不验证成员权限、双方确认或爱情银行实际计数规则。

## 最终收尾

- 用户在读取 notification.py 后明确要求今天结束并生成 handover，此指令取代此前额度阈值安排。
- notifications.user_id 外键尚未执行测试。累计外键清单 21 条中 20 条有负向样例证据，不代表全量数据库或权限验收。
- 已生成同目录 CoupleJudge_DEV_HANDOFF_20261030.md，记录环境、已完成事项及下一步。未自动写入 E: 盘项目文档。
- 今日不再执行测试，未停止/删除原临时容器；下次先核对现场，不假设 tmpfs 数据保留。
