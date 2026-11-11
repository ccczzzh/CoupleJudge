# 之间 · BTWN — 开发交接（2026-10-29 收尾）

用户已明确今天结束。本次授权更新本地 README、README.en、TODOLIST 和交接文档；不代表授权提交、推送、部署或解锁迁移。旧 2026-10-28 交接保留历史事实，以本文件更新的现状为准。

## 接手必须知道

- 项目路径：`E:\Code\Unity Hub\Code\CoupleJudge`；私有仓库 `ccczzzh/CoupleJudge`。
- 文档编辑前读取到 `main` / `f50a6b5`，工作区干净，`main...origin/main` 无 ahead/behind。没有 fetch，不声称实时远端一致。
- 本次文档修改后工作区应有 README.md、README.en.md、TODOLIST.md、旧交接索引提示和新交接；未 Git add/commit/push。
- 仍为 Step 6.80.60，不因本轮通过自动进入 6.80.61；MySQL Alembic 顶层安全锁保留，versions 无执行版本。
- 最新完整回归是 10 月 28 日 223/223，不是今天执行，也不是 MySQL 全量测试。
- 不重复旧交接的“13 文件尚未提交”流程；这些已在历史 fa66d8d 中核验。当前文档旧写法中的 648201f/文档分支不再代表最新 HEAD。
- 一次一条 PowerShell 命令，用户贴回输出后再继续；不把多条待执行步骤一起交给用户。
- 真实 SQLite `backend/instance/couplejudge_dev.sqlite3` 及备份禁改，不把它挂进容器。真实秘密/用户内容/数据库不进 Git。

## 当前临时现场

原容器 `btwn-mysql-test` 最后观察仍运行，断网、无端口映射、tmpfs 数据；空 root 密码仅限此隔离测试。没有停止/清理原容器。若 Docker/电脑重启，不假定库仍在。

测试库：`btwn_test`（修订虚构数据）、`btwn_test_recommendation`、`btwn_test_outcome`、`btwn_test_restore`（修订库恢复副本）、`btwn_test_constraints`（11 表；每次约束探针已回滚其数据）。没有真实情侣数据。容器 `/tmp` 中的备份/校验文件不是持久备份。

仓库外脚本 `C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\verify-btwn-mysql.ps1` 创建自己的随机命名容器和三个独立库；完成后删除该容器，不触碰原容器。复跑脚本只覆盖三个并发场景，不含手动恢复和约束探针。原 SQLite 测试文件只读挂载、内存替换初始化；未来源码变更后必须重新审查替换边界。

## 已设计的核心语义不可误改

两人独立提案；建议只生成并持久化一次。A/B 不是性别或胜负。completed 表示结果已上报，不是双方同意。mutually_confirmed 必须双方认可且无异议。异议后只有原上报人可按 expected_revision 修订；旧评价归档、当前确认和评分重置，爱情银行只按有效共同确认计一次。私人反馈仅本人可见，不影响建议概率。风险走 safety_support。旧 created_at=NULL 不造日期；UUID 排序不是 SQLite 原始行序。

## 2026-10-29 新增实测证据

- Docker build、非 root 配置、依赖一致性和导入检查通过；TestClient 的 `/health` 返回 HTTP 200。尚未做实际 Uvicorn 对外网络服务验收。
- MySQL **8.0.46**：PyMySQL 和应用会话均连接成功；实际创建 **11 张 InnoDB 表**，四个身份/哈希字段实际 `utf8mb4_bin` 检查通过。
- 三项 MySQL 并发测试：推荐 **201+409**、首次结果 **201+409**、修订 **200+409**；修订 V2、历史 1、归档 2、爱情银行 0。复跑脚本实际执行 1+2 项测试，均 OK。
- 临时库逻辑备份恢复到同实例独立库；结构/数据稳定导出 SHA-256 一致；恢复后应用 ORM 读取通过。不是持久备份或异机容灾。
- `users` 两个身份字段大小写区分及唯一约束；认证会话 token 唯一、用户外键和过期时间 CHECK；情侣双方外键、状态和健康分数；邀请哈希唯一、状态及两个用户外键；决策四项 CHECK 和三个外键；评价 `(case_id,user_id)` 联合主键均完成所列样例验证。
- 约束测试使用专用 `btwn_test_constraints`，每次事务回滚后以新会话确认涉及表为空。外键清单共 21 条字段引用，仅上述部分已做负向测试。
- 最新**完整**后端回归仍是 **2026-10-28 的 223/223 OK（49.109 秒）**，今天未在 MySQL 上重跑全套，不把手动测试项追加到 223 中。
- 本轮验证未改业务代码、真实 SQLite、Alembic 锁，未部署、提交或推送。此次收尾仅更新文档。

## 已设计、已实现与仍需设计

| 领域 | 已形成的设计/实现 | 尚需设计或验收 |
|---|---|---|
| 产品语义 | A/B 为成员角色；独立方案；关键词加权建议仅持久化一次；completed 只表示已上报；双方认可且无异议才共同确认 | 弱网与异常反馈体验、发布前产品边界审查 |
| 修订与爱情银行 | 异议后原上报人按版本修订；CAS、旧评价归档、确认重置；当前有效共同确认只计一次 | 多实例、失败重试、真实网络中响应丢失 |
| 私密反馈与安全 | 私人评分仅本人可见、不参与推荐权重；风险场景走 safety_support；已有鉴权回归 | 全端点权限审计、注销解绑、数据保留/导出/删除、用户告知与平台配置 |
| 数据兼容 | SQLite 保留原类型；MySQL 方言类型和四个身份字段二进制排序；独立目标 URL 守卫 | 不用 UUID 冒充历史顺序；从只读 SQLite 副本保全 rowid，设计稳定顺序与校验清单 |
| 数据库迁移 | 独立 MySQL Alembic 目录及禁止执行的安全锁已实现 | 没有迁移版本；需设计初始/增量迁移、失败恢复、审批点；测试 create_all 不是迁移 |
| 容器/架构 | Python 3.13 slim、非 root、环境变量端口；微信云托管 FastAPI + Serverless MySQL 8.0 是当前候选 | 地域、主体和服务准入仍待核验；网络、凭证、预算、运维、生产容量和部署方案待落实 |
| 备份恢复 | 开发 SQLite 有历史隔离恢复记录；本轮临时 MySQL 同实例导出/恢复已验证 | 持久备份位置、加密、保留、独立实例恢复、RPO/RTO 实测；没有生产容灾验收 |
| V2 产品 | 猫咪法庭、挑战、情侣空间、照片墙、会员/买断等为想法 | 单独产品/隐私/支付/存储设计；不纳入 V1 工时或已实现功能 |

历史 `docs/deployment/BTWN_Step6_80_58_Production_Architecture_Plan.md` 中 PostgreSQL/地域内容为旧候选草案，不是当前执行指令；生产候选以较新的交接和个人主体架构评审为准。最终架构尚未批准上线，涉及平台或法律要求须实施前核验，不能引用历史文档替代核验。

## 进度与剩余工时估算

**V1.0 整体主观完成度约 80%–83%（沟通中值约 82%）**；沿用本次会话估算，不因后续逐字段验证上调。不是测试覆盖率、已消耗工时比例或上线资格。没有累计工时台账，无法给出精确完成百分比。今天约定的本地验证及追加项目已完成，但整个 Step 6.80.60 和生产验收尚未完成。

以一名熟悉项目的开发者使用 AI 辅助、保持 V1 范围、无重大架构返工为前提，按以下尚未完成的工作估算有效工程工时（包含设计、实现、调试与验证）：

| 剩余工作包 | 需要设计/实施的内容与完成条件 | 工时 |
|---|---|---:|
| 测试工程化与数据库兼容 | 将手动约束/恢复检查整理为可复跑测试；剩余表约束、字符集、时区、权限和回归差异有证据 | 8–14 |
| 独立迁移链与历史数据 | MySQL Alembic 初始及增量方案、目标防护、rowid 顺序映射、脱敏副本演练、失败恢复及核对 | 14–24 |
| 容器与云测试环境 | 真实 Uvicorn 网络启动、PORT/故障、版本固定、最小权限与密钥注入、网络和测试部署 | 12–20 |
| 并发与运维可靠性 | 多 worker/多实例、死锁与安全重试、Serverless 重连、持久备份和独立实例恢复、监控回滚 | 12–20 |
| 隐私与账户生命周期 | 注销解绑、数据归属/导出/删除、保留期限、授权边界、隐私提示及安全回归 | 16–28 |
| 前端与双机体验 | POST 已落库但响应丢失、弱网/重复操作、跨端会话、图标、输入边界、完整双机流程 | 10–18 |
| 发布准备与缺陷修复 | 平台资料和配置核对、发布清单、灰度/回滚演练、最终回归及文档 | 10–16 |
| **小计** | 七个工作包，不含未来 V2 功能 | **82–140** |
| 风险预留 | 环境配置、兼容问题和返工，避免视为固定交付承诺 | **20–35** |
| **规划总量** | 约 **100–175 小时**（精确加总为 102–175） | **102–175** |

每日有效投入 3 小时约需 34–59 个开发日；每日 6 小时约需 17–30 个开发日。备案/平台审核、用户提供资料、云服务开通等待及外部法律专业审查不计入工程工时，可能延长日历周期。未知缺陷或新增功能可能突破上限。完成迁移方案和首轮云测试后应重新估算；82% 不能用于反推剩余小时。

## 下一次接续与边界

1. 先查看 Git 状态，识别本次未提交的文档；不要重复历史 13 文件提交，不自动 Commit/Push。
2. 若继续数据库检查，再查看容器状态。原 `btwn-mysql-test` 最后一次观察仍运行；数据目录是 tmpfs，关机/停止后可能丢失，不默认现场仍存在。
3. 下一个未完成的小项：`outcome_reviews` 的 confirmation/score/would_repeat CHECK 及两个外键；当前只验证了联合主键。不要重跑已完成的同项测试来堆进度。
4. 更优先的工程整理是将手动约束/恢复检查纳入可重复测试，再审查迁移方案与历史顺序设计；不得仅因测试通过而解锁 Alembic。
5. 今天已经结束，不自动开启下一轮开发、不创建付费资源；用户明确继续后仍按一次一条 PowerShell 命令等待输出。

下次第一条只读命令：

```powershell
git -C "E:\Code\Unity Hub\Code\CoupleJudge" status --short --branch --untracked-files=all
```

## 详细验证记录（会话证据归档）

日期：2026-10-29（Europe/London）

## 范围与证据

依据用户在本次会话贴回的 PowerShell 输出整理。仍处于 Step 6.80.60；本记录不代表生产上线批准或 MySQL 迁移启用。

- 项目：`E:\Code\Unity Hub\Code\CoupleJudge`
- 最近一次已查看的 Git 状态：`## main...origin/main`，无文件变更。此结果比较的是本地远端跟踪引用，没有重新 fetch。
- 独立脚本位于仓库外：`C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\verify-btwn-mysql.ps1`；未复制到项目。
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
- 原手动测试容器 `btwn-mysql-test` 最后一次观察时仍运行，内有虚构测试数据；最近查看显示 `Up 19 minutes`。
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



## 相关文档

[中文 README](../README.md) · [English README](../README.en.md) · [TODOLIST](../TODOLIST.md) · [历史交接](./CoupleJudge_DEV_HANDOFF_20261028.md)
