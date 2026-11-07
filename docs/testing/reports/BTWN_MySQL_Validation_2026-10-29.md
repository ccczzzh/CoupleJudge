# BTWN 本地 Docker / MySQL 验证记录

日期：2026-10-29（Europe/London）

## 范围与证据

依据用户在本次会话贴回的 PowerShell 输出整理。仍处于 Step 6.80.60；本记录不代表生产上线批准或 MySQL 迁移启用。

- 项目：`E:\Code\Unity Hub\Code\CoupleJudge`
- 最近一次已查看的 Git 状态：`## main...origin/main`，无文件变更。此结果比较的是本地远端跟踪引用，没有重新 fetch。
- 独立脚本：本文件同目录的 `verify-btwn-mysql.ps1`，位于项目仓库外。
- 应用镜像：`couplejudge-backend:local`
- 脚本实际解析的应用镜像标识：`sha256:ad2c9a4318cc9e6f1bc3645bee1e1dc1125a3c238cdd04d746f11787f2935413`
- MySQL 镜像：`mysql:8.0`
- 脚本实际解析的 MySQL 镜像标识：`sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b`
- 查询所得 MySQL 版本：`8.0.46`

## 已验证

1. Docker 镜像构建成功；镜像使用 `appuser`，工作目录 `/app`。
2. `pip check` 通过；FastAPI、Uvicorn、SQLAlchemy、PyMySQL、cryptography、Alembic、httpx 导入通过。
3. 应用导入通过；TestClient 请求 `/health` 返回 HTTP 200，状态 `ok`，阶段 `step22_9_7-wechat-auth`。
4. PyMySQL 及应用 `_session_factory()` 均成功连接隔离的临时 MySQL。
5. ORM 在空测试库中实际创建 11 张表；表名与模型元数据一致，各表引擎均为 InnoDB。
6. 四个身份/哈希字段实际排序规则均为 `utf8mb4_bin`：`users.wechat_openid` varchar(100)、`users.invite_code` varchar(20)、`auth_sessions.token_hash` varchar(64)、`couple_invites.code_hash` varchar(64)。
7. 三个 HTTP 并发场景在 MySQL 上通过，且每个场景均有两条请求到达同步竞争点：
   - 推荐生成：201 + 409；双方读取同一份已保存建议；无评价或爱情银行记录。
   - 首次结果提交：201 + 409；结果持久化且双方读取一致；未被标记为双方确认；无评价或爱情银行记录。
   - V1→V2 修订：200 + 409；最终版本 2；历史 1 条、旧评价归档 2 条；当前评价确认及反馈时间清空；爱情银行记录为 0。

## 独立脚本验收

- PowerShell 语法检查通过；用户实际执行通过。
- 新建断网、无端口映射的临时 MySQL 容器；数据库目录使用 tmpfs。
- 两个现有测试文件以只读方式挂载。只在内存中替换 SQLite 初始化和临时目录清理，不改仓库测试文件；保留原业务测试及断言。
- 每个测试方法使用独立空库；复用 ORM `create_all` 建表，不执行 Alembic。
- 本次明确执行 `Ran 1 test` 和 `Ran 2 tests`，均为 `OK`，最终输出 `PASS: all 3 MySQL HTTP concurrency tests passed.`。
- 本次临时容器 `btwn-mysql-probe-e5925f5c5d09` 已删除，后续 `docker ps -a` 已确认。
- 更早的修订试跑曾因 unittest 发现方式错误而显示 `NO TESTS RAN`；该次不计通过。修正后的单项测试及本独立脚本均实际运行成功。
- Starlette TestClient 弃用警告未阻断测试；未因该警告调整依赖。

## 保护边界与当前现场

- 未修改真实 SQLite、项目代码或 MySQL Alembic 安全锁。
- 未执行正式迁移、Git 提交/推送、云资源创建或部署。
- 原手动测试容器 `btwn-mysql-test` 仍运行，内有虚构测试数据；最近查看显示 `Up 19 minutes`。
- 原容器断网、无端口映射，空 root 密码仅用于此隔离测试环境；不适用于生产。
- 数据目录为 tmpfs，停止原容器会丢失测试数据。独立脚本不会清理原容器。

## 临时 MySQL 备份恢复验证

- `mysqldump` 版本为 8.0.46。
- 使用 `--single-transaction --no-tablespaces --set-gtid-purged=OFF --default-character-set=utf8mb4` 将修订测试库 `btwn_test` 导出到容器内 `/tmp/btwn_test_backup.sql`。
- 创建独立库 `btwn_test_restore`，导入该备份，未覆盖原库。
- 对原库与恢复库分别重新导出结构和数据，使用相同参数并增加 `--skip-comments --skip-dump-date --order-by-primary --hex-blob`。
- 两份导出文件的 SHA-256 均为 `9efb731f349d24b7172318fd85f76cb2878493cb20e9500eaf62162279c841e7`，结构与数据导出一致性验证通过。
- 校验过程中 `cmp` 不存在，随后尝试的 `--volumes-from` 无法读取普通 `/tmp` 文件；这两次尝试不构成内容不一致证据。最终在 MySQL 容器内通过 `sha256sum` 完成校验。
- 恢复后，通过应用 `_session_factory()` 连接 `btwn_test_restore` 并使用 ORM 只读查询：决策 1 条、版本为 2，历史/归档/爱情银行数量为 `(1, 2, 0)`；断言通过，输出 `RESTORED_ORM_READ_OK`。
- 验证范围仅为虚构测试数据在同一 MySQL 实例中的逻辑备份和独立库恢复；未验证异机灾难恢复、备份持久化、生产恢复时间或真实 SQLite 数据迁移。恢复后 ORM 读取通过，但尚未重跑业务 HTTP 接口测试。
- 备份仍位于临时容器内部，不能作为长期保存或容灾备份。

## MySQL 约束专项验证

在专用临时库 `btwn_test_constraints` 中创建 11 张模型表后，以事务和保存点执行以下测试；未改动其他库或 Alembic。

- `users.wechat_openid`、`users.invite_code`：仅大小写不同的值可以共存；完全重复的值分别被 MySQL 错误码 1062 拒绝。
- `auth_sessions.user_id`：使用合法哈希及有效时间、但引用不存在的用户，写入被外键错误码 1452 拒绝。
- `auth_sessions` 的 `expires_at > created_at`：合法时间写入成功；相等和更早的到期时间均被 CHECK 错误码 3819 拒绝。
- 所有测试数据已回滚；随后独立 SQL 查询确认 `users_remaining = 0`、`sessions_remaining = 0`。
- `auth_sessions.token_hash`：第一条合法会话写入成功；相同哈希的第二条会话被 MySQL 错误码 1062 拒绝。最终回滚后使用新会话确认用户和认证会话均为 0，输出 `TOKEN_HASH_UNIQUE_OK; ROLLBACK_OK`。
- 这仅覆盖上述具体约束，不代表全部表、全部唯一约束或外键已验证。

### 当日额外完成的小项

- 用户要求提前做少量次日任务，限定为情侣成员外键验证。
- 查询专用库的外键清单，得到 21 条外键字段引用；清单存在不代表全部经过负向测试。
- 合法的两个用户可创建情侣关系；分别令 `couples.partner_a_id` 或 `couples.partner_b_id` 指向不存在的用户，均被 MySQL 外键错误码 1452 拒绝。
- 最后回滚，并使用新会话确认用户与情侣记录均为 0；输出 `COUPLE_FOREIGN_KEYS_OK; ROLLBACK_OK`。
- 此项完成后收尾，不继续展开其他外键或迁移工作。
- 随后用户再次要求下一步，追加单项 `couples.status` CHECK 验证：`active`、`paused`、`unlinked` 均可写入，`invalid_status` 被 MySQL 错误码 3819 拒绝。最终回滚后使用新会话确认用户与情侣记录均为 0，输出 `COUPLE_STATUS_CHECK_OK; ROLLBACK_OK`。此结果仅覆盖列出的状态值。
- 用户继续要求下一步后，追加 `couples.relationship_health_score` 边界验证：`NULL`、0、50、100 均成功写入且刷新读取值一致；-1 和 101 均被 MySQL CHECK 错误码 3819 拒绝。最终回滚后使用新会话确认用户与情侣记录均为 0，输出 `COUPLE_SCORE_CHECK_OK; ROLLBACK_OK`。未因此扩大到其他模型或迁移工作。
- 用户继续要求下一步后，追加 `couple_invites.code_hash` 唯一约束验证：第一条合法邀请写入成功，相同哈希的第二条邀请被 MySQL 错误码 1062 拒绝；保存点回滚后仅保留第一条测试邀请。最终整体回滚后使用新会话确认用户与邀请记录均为 0，输出 `INVITE_HASH_UNIQUE_OK; ROLLBACK_OK`。本项不证明邀请过期、状态流转或一次性兑换业务逻辑已通过验证。
- 追加 `couple_invites.status` CHECK 验证：`pending`、`accepted`、`revoked` 均写入成功且刷新读取值一致，`invalid_status` 被 MySQL 错误码 3819 拒绝。最终整体回滚后使用新会话确认用户与邀请记录均为 0，输出 `INVITE_STATUS_CHECK_OK; ROLLBACK_OK`。本项仅验证数据库状态取值约束，不代表邀请接受、撤销或状态流转业务流程通过。
- 追加 `couple_invites` 用户外键验证：有效邀请人配合空接受人或有效接受人均可写入；不存在的 `inviter_user_id`、`accepted_by_user_id` 分别被 MySQL 错误码 1452 拒绝。最终整体回滚后使用新会话确认用户与邀请记录均为 0，输出 `INVITE_FOREIGN_KEYS_OK; ROLLBACK_OK`。此检查不代表邀请兑换业务流程已验证。
- 追加 `decisions.status` CHECK 验证：`created`、`recommended`、`awaiting_outcome`、`completed` 均写入成功且刷新读取值一致；`invalid_status` 被 MySQL 错误码 3819 拒绝。最终整体回滚后使用新会话确认用户、情侣和决策记录均为 0，输出 `DECISION_STATUS_CHECK_OK; ROLLBACK_OK`。仅验证数据库状态取值约束，不代表业务状态转换或结果上报流程通过。
- 追加 `decisions.satisfaction_score` CHECK 验证：`NULL` 及整数 1、2、3、4、5 均写入成功且刷新读取值一致；0 和 6 被 MySQL 错误码 3819 拒绝。最终整体回滚后使用新会话确认用户、情侣和决策记录均为 0，输出 `DECISION_SATISFACTION_CHECK_OK; ROLLBACK_OK`。本项仅验证所列评分取值，不验证评分权限或私人反馈可见性。
- 追加 `decisions.final_choice` CHECK 验证：`NULL`、`option_a`、`option_b`、`other`、`undecided` 均写入成功且刷新读取值一致；`invalid_choice` 被 MySQL 错误码 3819 拒绝。最终整体回滚后使用新会话确认用户、情侣和决策记录均为 0，输出 `DECISION_FINAL_CHOICE_CHECK_OK; ROLLBACK_OK`。本项仅验证字段取值，不代表结果上报或双方确认流程已验证。
- 追加 `decisions.would_repeat` CHECK 验证：`NULL`、`yes`、`no`、`maybe` 均写入成功且刷新读取值一致；`invalid_value` 被 MySQL 错误码 3819 拒绝。最终整体回滚后使用新会话确认用户、情侣和决策记录均为 0，输出 `DECISION_WOULD_REPEAT_CHECK_OK; ROLLBACK_OK`。至此，所查看决策模型列出的四项 CHECK 约束均有本轮具体取值测试证据；这不是全部输入边界、业务权限或决策外键的完整验收。
- 追加 `decisions` 三个外键验证：有效情侣及创建人配合空结果上报人或有效结果上报人均可写入；不存在的 `couple_id`、`created_by`、`outcome_reported_by` 分别被 MySQL 错误码 1452 拒绝。最终整体回滚后使用新会话确认用户、情侣和决策记录均为 0，输出 `DECISION_FOREIGN_KEYS_OK; ROLLBACK_OK`。本项仅验证引用存在性，不验证关系成员资格或操作权限。
- 追加 `outcome_reviews` 联合主键验证：同一决策的两个不同用户均可分别写入评价；重复的 `(case_id, user_id)` 被 MySQL 错误码 1062 拒绝，保存点回滚后仍为两条评价。最终整体回滚后使用新会话确认用户、情侣、决策和评价记录均为 0，输出 `OUTCOME_REVIEW_PRIMARY_KEY_OK; ROLLBACK_OK`。本项不验证评价权限或私人反馈可见性。

## 尚未验证及局限

- 未在 MySQL 上运行全部 223 项回归测试；三项并发场景不是完整业务验收或压力测试。
- 并发请求由同一 Python 进程内的 TestClient 发起，各请求使用独立会话；未验证真实 Uvicorn 网络服务、跨进程或云端多实例。
- 未验证生产账户最小权限、密钥注入、TLS、云 Serverless 休眠恢复及生产连接配置。
- 未完成完整约束负向测试、生产级备份恢复、真实 SQLite 数据迁移及历史顺序保全；临时 MySQL 同实例逻辑恢复已通过上述比对。
- 没有 MySQL Alembic migration version；ORM 测试建表不代替正式迁移设计。
- 脚本每次读取当前本地镜像标签并固定本次使用的镜像 ID；未来标签变化可能改变运行版本。测试文件来自运行时的本机仓库，而应用来自既有镜像，后续代码更新后须确认二者一致。
- 测试失败时脚本仍在 finally 中删除本次临时容器；诊断应依据终端输出，脚本未自动保存完整日志。

## 建议后续顺序

1. 临时 MySQL 同实例备份恢复及结构/数据导出比对已完成；后续仍需设计持久备份及独立实例恢复验证。
2. 补充业务约束、权限及其他 MySQL 专项验证。
3. 经明确授权后再设计独立 MySQL Alembic 迁移；保留 SQLite 历史和现有锁，禁止直接解锁上线。

以上是后续计划，不是执行数据库迁移、修改仓库或创建收费服务的授权。

## 当日收尾

- 2026-10-29 约定的本地 Docker / MySQL 基础验证及最后的 token_hash 唯一约束检查已完成，今天不再扩展测试范围或推进迁移。
- 验收记录和可重复执行的三项并发验证脚本保存在项目仓库之外；备份恢复和约束检查仍是本次会话中执行的独立命令，尚未整合为脚本。
- 原容器 `btwn-mysql-test` 暂时保留，不执行停止或删除；最后一次检查时仍运行，本轮收尾未重新查询其状态。tmpfs 数据不具有持久性，停止容器会丢失测试库数据；容器内备份不能作为长期备份。
- 当日无项目代码修改、正式迁移、提交、推送或部署；MySQL Alembic 锁保持启用。项目最近一次实际 Git 状态检查为干净，之后仅修改仓库外工具和记录。
- 下次从本记录恢复上下文，先确认现场，再选择下一项工作；不要将本地测试通过当作生产验收或解锁迁移的授权。
