# 之间 · BTWN / CoupleJudge — G01-B5.4 GO/NO-GO 验收与下一阶段计划

**日期：** 2026-11-21（Europe/London）  
**结论：** G01 专项合成验证达到阶段性 PASS_SCOPED；**G01 集成与 V1.0 发布均为 NO-GO**。  
**依据类型：** 用户在本会话中提交的 Windows PowerShell/Git 日志；上传的 G01 源码和测试包；固定基线 GitHub `main` 的政策及迁移规范。对用户 Windows 最新磁盘内容的核对仅限于用户发出的终端输出，不声称直接访问本机。

## 1. 精确基线与证据

- 独立分支：`review/g01-b1-recovery-20261121`；最新用户确认 `HEAD 5cacfca`，`git status --short --branch` 仅显示分支行（clean）。
- 受保护 main：此前核对 `527eb915b20258047a8a9d4bfec2f2ef3599db8d`；**此轮未重新读取用户 main 工作区状态**。两份先前未跟踪的文档可能仍位于 main/docs；不要自动删除、重置或覆盖。
- G01 B4：111 项 G01 测试 + 50 项选定旧业务回归 = **161/161**（不是全量后端）。
- B5.2B：15/15 文件 SQLite 合成迁移、事务回滚、备份/恢复，`PASS_SCOPED`；记录于 `994b043`。
- B5.2C：5/5 普通 Alembic CLI 保护测试 + 111/111 G01 + 50/50 旧业务回归 = **166/166**；临时 fail-closed `env.py` 记录于 `89af551`。
- B5.2D：15/15 Alembic `MigrationContext.run_migrations()` 合成演练，`PASS_SCOPED`，证据提交于 `7ba7ba7`。
- B5.2E 初测曾在 E02 检出 8 处 CHECK 约束命名差异，安全停止；B5.2E1 修复只调整名称，不修改约束表达式。修复提交 `f110d9a`。
- B5.2E1：E01–E09 **9/9**、D01–D15 **15/15**、CLI **5/5**、G01 **111/111**、业务回归 **50/50**；本轮合计 **190/190**，归档提交 `5cacfca`。
- **不可把 161 + 166 + 190 或历史批次简单相加**：包含重复测试；不能视为独立需求覆盖率或正式部署成功率。

## 2. G01 必要 GO/NO-GO 矩阵

| 关口 | 当前证据 | 当前判定 | 关闭所需最小证据 |
|---|---|---|---|
| G01-01 解绑服务与权限核心 | 草稿服务、当前成员映射、请求/应答/取消/安全退出；合成权限/并发/认证测试通过 | **PASS_SCOPED** | 按实际应用入口复核服务逻辑，覆盖未注册路由、拒绝副作用及异常失败 |
| G01-02 历史共享数据隔离 | 隔离策略/服务测试；已批准 `paused` 有限只读、`unlinked` 撤销旧共享资源直接访问 | **PASS_SCOPED / 部署 OPEN** | 在最终 API 接入环境，对旧 `case_id`/`couple_id`、合法旧 Token、重新绑定、私人反馈逐资源做 HTTP 拒绝及 DB 不变性测试 |
| G01-03 双方请求和安全退出 | Draft API 已设计并隔离验证；B2 pending GET 已加入分支 | **DRAFT / OPEN** | 真实 API 合同和前端 UI，发起/接受/拒绝/取消/过期/安全退出/多端缓存刷新全链 E2E |
| G01-04 近期重新认证 | 服务器校验逻辑合成验证；微信 code 交换以 Mock 替代；120 秒阈值是暂定策略 | **OPEN** | 产品/安全审核 120 秒阈值；真实双微信账号重新认证、会话撤销、失败重试和隐私日志审查 |
| G01-05 SQLite 迁移结构/ORM 对照 | 真实旧版本 `0001–0008` + 合成 `0009` 参考蓝图；B5.2E1 ORM 结构、只读查询、故障检测通过 | **PASS_SCOPED** | 若目标环境使用 SQLite，按独立授权验证真实部署级迁移入口与恢复；不能把合成验证写成生产迁移完成 |
| G01-06 SQLite 进程故障/事务/恢复 | B5.2D + E1：DDL、版本更新中断、COMMIT 后退出、WAL/DELETE、备份还原 | **PASS_SCOPED** | 真实维护窗口、文件身份/重解析点/TOCTOU、物理断电、操作系统崩溃、恢复负责人和可靠备份验证仍 OPEN |
| G01-07 公开迁移与普通 CLI | `0009.upgrade/downgrade` 均 raise-only；独立 review `env.py` 拒绝普通 Alembic CLI | **安全保护有效 / 迁移未激活** | 不简单移除 guard；独立审查授权路径、目标身份、原子事务、备份/恢复、失败停机策略。临时 CLI 总封锁不能直接作为通用生产迁移功能 |
| G01-08 生产数据库方言 | 目前 G01 `BEGIN IMMEDIATE` 明确 SQLite-only；既有规划目标为 MySQL 8.0 | **NO-GO / P0** | 先确认部署数据库方言；若使用 MySQL，另行设计对应 DDL、索引/锁、隔离级别、数据转换和真实隔离 MySQL 8.0 测试；SQLite PASS 不可替代 |
| G01-09 正式 API 与 UI 激活 | `backend/app/main.py` 尚未注册两个 G01 Draft routers；未进行正式用户可达的全流程接入 | **NO-GO / P0** | 先独立 staging/测试装配和审查；数据库迁移/方言闸口通过后才可提议正式注册和前端上线，并须再次明确授权 |
| G01-10 维护窗口/审计/监测 | 合成测试有故障注入和最小字段设计，真实服务停写/监控尚未实证 | **NO-GO / P0** | 停写/停 worker、审计最小化、密钥与日志脱敏、运维通知、回退/恢复的演练与签字 |

## 3. V1.0 跨功能发行闸口

| 发布项 | 状态 | 证据/准入标准 |
|---|---|---|
| F01–F12 核心功能 | **主要实现与历史限定测试已有证据；正式 E2E OPEN** | 全后端回归、两个真实微信账号 Android/iPhone 全链路、弱网重复 POST 与丢响应恢复、版本兼容 |
| G02 账户注销 | **OPEN / P0** | 真实注销不是 logout；撤销全部会话、重新登录限制、缓存清除、数据归属与异常恢复 |
| G03 本人数据导出 | **OPEN / P0** | 强认证、个人/共同数据字段边界、排除另一方私人评分、错误与审计 |
| G04 删除与匿名化 | **OPEN / P0** | 共同记录权利、生命周期、备份/缓存/恢复副本、法律保留与清理策略 |
| G05 隐私告知与保留 | **OPEN / P0** | 用户协议和隐私政策、微信平台规则、用途/保留时间/备份披露、合规审查 |
| 生产环境与 MySQL/数据迁移 | **OPEN / P0** | 明确数据库方言；隔离真实方言测试、受控迁移/恢复、最小权限、HTTPS/合法域名、日志监控与限流 |
| 微信审核/真实内测/发布 | **OPEN / P0** | 平台审核/备案（如适用）、双端全链、已知双 POST 风险关闭、灰度/回退和发布签核 |
| 历史 R20/九项生产联锁 | **仍 OPEN** | 按现行源文档逐项复核准确名称及签核；不能用此表代替 R20 原始验收清单 |

## 4. 下一步最有效工作：G01-B6A 源级集成缺口审查（零数据库操作）

**推荐先做 B6A，而不是马上注册正式路由。** 原因：当前最大的未知不是 SQLite 蓝图是否能跑，而是 MySQL 目标、现有 FastAPI 正式路由/身份链与 G01 草稿如何安全结合，及 `paused` 已批准的历史只读入口是否真正可达。

B6A 交付物（只读对照，不修改源码）:

1. **入口清单：** 固定 `app/main.py` 所有正式 router 与 G01 Draft 路由，列出每个 G01 endpoint 的 method/path、Bearer、角色、近期身份校验、幂等键、预期 HTTP 状态；说明新注册的危险暴露面。
2. **现存接口权限矩阵：** 逐一列出 `couples`、`decisions`、`outcomes`、`outcome_reviews`、`outcome_revisions`、`decision_constraints`、`recommendations`、`love_bank`、邀请/列表读取，在 active/paused/unlinked/new partner 状态下的服务端读写策略。尤其核对 paused 的“有限只读”是否存在受控可达入口。
3. **安全闸口：** 会话撤销与 120 秒重新认证；写锁/幂等/CAS；共享历史撤销与私人评分；日志审计中 raw code/token 不留存；旧端版本兼容。
4. **部署差异：** 明确 SQLite-only 的 `BEGIN IMMEDIATE` 和 `0009` 草稿与 MySQL 8.0 目标的技术差异。**此阶段只列出差异，不编写/运行 MySQL 迁移。**
5. **提交建议：** 形成 B6B “隔离测试应用装配”技术计划及明确前置门槛；不触碰 main、不提交、不开通任何对用户可达的端点。

**B6A 最低 PASS 条件：** 一个逐端点的真实源码差异表，指出未解决的入口/授权/迁移问题；独立分支和 main 未改变；没有对现有数据库、生产环境、微信账号执行动作。

## 5. 禁止越过的边界

- 不执行 `alembic upgrade head`、`stamp`、`create_all` 或任何对现有 SQLite 的迁移；不修改 E/F 备份和计划任务。
- 不解除 `0009.upgrade()`/`downgrade()` 的禁用，不将临时 fail-closed `env.py` 当作生产终态，不在 `main.py` 注册 Draft routers。
- 不因 190 PASS 而合并/推送/发布；不要清理旧临时 worktree、备份、用户本机未跟踪文档。
- 无新增授权时，B6A 只进行只读源码和测试文件审查。

## 6. 来源索引与证据层级

1. GitHub 固定 main：`docs/BTWN_STEP05D_7A_G01_Migration_Activation_Safety_Spec_v1.md`（早期 G01 安全规范，部分测试状态已被本会话新证据更新）。
2. GitHub 固定 main：`docs/ss/BTWN_V1_0_Step05D_Data_Access_Policy_2026-11-15.md`（已批准的 active/paused/unlinked 策略）。
3. GitHub 固定 main：`BTWN_Complete_Development_TODO_2026-11-15_revF.md` 与 `docs/BTWN_V1_0_Daily_Handover_2026-11-19.md`（历史 P0、功能范围、MySQL 目标；旧日期估算不自动刷新）。
4. 用户 2026-11-21 Windows 输出：B4、B5.1、B5.2B、B5.2C、B5.2D、B5.2E FAIL_CLOSED、B5.2E1 190 PASS、Git `5cacfca` 和 clean 工作区。
5. 本会话的 G01 恢复 ZIP、B5.2E1 修复测试 ZIP 与此前设计/审查文档。所有本机状态在未执行新脚本前以用户最后报告为准。

**最终判断：G01-B5.4 Review gate = GO（仅审查）；G01 生产激活 = NO-GO；V1.0 发布 = NO-GO。**
