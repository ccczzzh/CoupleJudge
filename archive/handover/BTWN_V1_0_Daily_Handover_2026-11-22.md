# 之间 · BTWN / CoupleJudge — 2026-11-22 开发交接（Daily Handover）

**记录时间：** 2026-11-22（Europe/London，今日收工）  
**代码仓库：** `ccczzzh/CoupleJudge`（私有；GitHub 文档目录 `docs/`）  
**本次最新阶段：** **G02-M5P PASS；G02-M5Q NOT STARTED**  
**发行判断：** **G02-S2 P0 OPEN；G01 解绑仍未激活；V1.0 NO-GO**  
**执行环境：** Windows 11 / PowerShell 5.1 / Python 3.11；尚未正式部署，只有本地开发和隔离测试。  
**证据来源：** 今日用户提供的 Windows 测试日志、M5N/M5O JSON、经连接 GitHub 读取的主 TODO revF、历史交接及功能冻结。文件中的 PASS 只表示该项**特定测试范围**通过，不等于项目正式发布批准。本文档不包含数据库 URL、微信密钥、真实 Token 或个人隐私记录。

> **开工第一句话：** 继续「之间」V1.0，先按本交接进行**只读预检**，然后运行 **G02-M5Q** 的 Recovery-Only 原生 M5L 业务回归。**M5Q 截至 2026-11-22 收工尚未运行，绝不可标记 PASS。** 不修改生产/Review，不启用 0009，不注册 Draft 解绑 API，不提交/合并业务源码。必须由用户提供完整 Windows 日志后再判定结果。

## 1. 当前完成度：82%（估算，不是验收通过率）

| 指标 | 截至今日 | 说明 |
|---|---:|---|
| **V1.0 整体可发行工程进度** | **约 82%** | 沿用主 TODO revF 与 11-19 Daily Handover 的 **80%–83% 区间、82% 工作中值**；今天主要提高安全验证证据质量，未关闭发布级 P0，因此**暂不提高百分比**。 |
| **V1 核心 F01–F12 功能实现** | **约 90%–92%** | 双人决策主流程已有较多实现和指定测试证据；仍不等同于全链真机/生产验收。 |
| **发布许可** | **0 次批准 / NO-GO** | 百分比绝非上线许可；P0 风险和多个发布门禁仍开放。 |
| **剩余工时** | **历史规划约 102–175 小时** | 主 TODO revF/11-19 粗估，尚未以今天成果重估；不含外部微信审核等待，不能当作准确倒计时。 |

**为什么不是 90% 或 100%？** 安全隔离测试通过 ≠ 修复已合并、解绑 API 已开放、G02–G05 数据权利已完成、MySQL/生产部署/微信审核/双机 E2E 已验收。这里的 82% 是有主 TODO 来源的**主观里程碑进度**，不是测试通过个数除以全部测试数、Git commit 数或代码覆盖率。正式关闭里程碑后再重估。

## 2. 今日做了什么：按时间/任务分组的证据

### 2.1 G01/G02 基础安全与迁移准备（当前已具备的前置证据）

- **G01-P1：** 隐私 HTTP 105/105、单元 28/28、游客界面与前端构建指定测试通过。
- **G02-S1：** 修复“绑定/解绑后旧 pending 邀请仍有效”的边界；Review 中已按受控方式修改 `backend/app/services/couple_linking.py` 和 `backend/app/services/couple_unlink.py`，92/92 相关回归 PASS；**这不等于整份 Review 已合并或可发布**。
- **G02-M1～M4：** 0009 迁移链、只用于审查的内部 blueprint、故障注入/原子回滚、一次性 SQLite 文件升级及备份恢复在各自合成范围通过；**0009 的公开 `upgrade()`/`downgrade()` 仍禁用，不得运行 Alembic CLI。**
- **G02-M5A/B/C：** 9 类写入的锁/授权检查与原始 Bearer 集成；M5C 16/16 PASS；认证读取使用独立短会话。
- **G02-M5D：** 成功**复现 P0 G02-S2 在途读取风险**：读请求在解绑提交前获得授权，随后在解绑提交后仍返回旧私密标记；新发起的解绑后访问已被拒绝。风险仍须正式修复。

### 2.2 M5E～M5P：从风险复现到原生隔离候选

| 阶段 | 最终状态 | 具体结论 / 局限 |
|---|---|---|
| **M5E V3** | **PASS** | 测试专用优先路由成功阻止单个 GET 响应构建期间解绑提交；早期 V1/V2 因 FastAPI 嵌套路由/测试包装未真正生效而 STOP，不能记成成功。 |
| **M5F** | **PASS（Stage-Only）** | 生成 11 条 GET / 8 份 API 的 SQLite 读取写锁候选，只落 Recovery；未应用 Review。 |
| **M5G V3** | **PASS** | 11 GET 原始 Bearer、双方可见、外部 9×404+2×空列表、Paused、写锁与解绑竞态、注销 Token、文件 SQLite 重开。早期 V1/V2 测试权限预期错误已纠正。 |
| **M5H** | **诊断完成** | M5F GET 写锁在 4/8 线程显著增加 P95；不据此批准发布。 |
| **M5I V2** | **PASS** | DELETE 模式普通读事务会阻止写事务**提交**；WAL 下写事务可与读事务同时提交。V1 曾因 Windows SQLite 文件句柄未关闭而 STOP。 |
| **M5J V2** | **PASS（原型）** | DELETE + 实际 `BEGIN DEFERRED`：4 个读者并行；11/11 响应构建与提交顺序、真实合成解绑竞争通过；WAL 必须 fail closed。V1 错将回滚结束当成写入提交，已修正断言。 |
| **M5K** | **诊断完成** | 8 线程时 M5J P95 大体接近原始 GET、明显低于 M5F 写锁方案；这是本地 TestClient 合成负载，不是生产性能保证。 |
| **M5L** | **PASS（Stage-Only）** | 将 M5J 整理为独立的 **SQLite DELETE-only** 候选；8 份 API 沿用 M5F，仅重做守卫模块，生成 Patch/Manifest/Helper 哈希，不应用补丁。 |
| **M5M** | **PASS** | **直接加载未经替换的 M5L 原生候选**，11 GET 认证/权限、11/11 真实提交顺序、4 读者并行、合成解绑、WAL/MEMORY/read_uncommitted 不支持状态 fail closed、SQLite 重开全部通过。 |
| **M5N** | **PASS（只读）** | 扫描 580 个跟踪文件、177 个指定源码配置，19 个敏感名称文件未打开；**实际数据库类型、Journal Mode、Worker/Replica 均 UNKNOWN**。JSON 与哈希已记录。 |
| **M5O** | **PASS（只读）** | 仅读 `database.py`、`start-dev.ps1`、`start-local-persistent.ps1` 的预定义信号及行号；未运行启动脚本、未读取 `.env`、未连接数据库；报告已核验。 |
| **M5P** | **PASS（Windows）** | Recovery-Only FastAPI ASGI 初始化/关闭；无数据库时 `/health`、OpenAPI 正常，私密请求 401，无法校验的有效格式 Bearer 503；新建 SQLite DELETE 时 M5L 原生 GET 2/2、原始 Bearer、两次启动/关闭及文件句柄清理通过。 |
| **M5Q** | **NOT STARTED** | 仅**生成并 SHA256 验证了脚本文件的准备工作**，未在 Windows 运行 M5Q，不存在 M5Q HTTP/回归 PASS 证据。**明天第一项。** |

**注意：** `StarletteDeprecationWarning`（`httpx`/`TestClient`）为当前已知的依赖警告，不能误当安全测试失败，也不能因此擅自更新依赖。

## 3. 精确现场、隔离边界与 SHA256（下次以此接续）

### 3.1 绝对不能混用的目录

```text
生产/主工作树（不得修改）:
E:\Code\Unity Hub\Code\CoupleJudge

Review 工作树（不得未经单独批准修改/commit/push/merge）:
E:\Code\Unity Hub\Code\CoupleJudge_G01_B1_Review
branch: review/g01-b1-recovery-20261121

测试脚本、报告和一次性数据库专用目录:
E:\CoupleJudge_G01_Recovery

Python 3.11:
E:\CoupleJudge_G01_Recovery\venvs\G01_B1_Py311\Scripts\python.exe

M5L 原生候选（仅 Recovery，不在 Review）:
E:\CoupleJudge_G01_Recovery\G02_S2_M5L_Deferred_DELETE_StageOnly_20261122_215513_096486_5fe92c

M5O 脱敏报告（Recovery）:
E:\CoupleJudge_G01_Recovery\G02_M5O_Local_Startup_Inventory_20261122_221650_609566_97d0ac\G02_M5O_Local_Startup_Inventory.json
```

**每轮 Windows 日志均返回 `REVIEW_GIT_STATUS_UNCHANGED`，以用户提交的最后一次日志为准；交接文件本身不代表能实时访问 Windows。** 生产环境尚未部署；不能以开发脚本存在推断任何数据库或云服务已在运行。

### 3.2 固定候选/证据哈希

| 对象 | SHA256 |
|---|---|
| M5L `PATCH` | `9E7B3F1586E1333945EA977312363CDB34A7BEE619C7DC9B14AD887554D122B4` |
| M5L `MANIFEST` | `D7FF6880390A0F72AAF470E81E775C6BD050B0984B129DBADB3E1A53A197F585` |
| M5L `g01_shared_read_guard.py` | `8B24F9ED23754324E3A7A372D3C2A22EAF5FF0AB6ED30B1127023E4BD17E1862` |
| M5O JSON 报告 | `D092A14F9F8FF2C007ABDCE0B9C07035DCDF3AD3286768EE30F2223FE3AD8B0A` |
| M5P Python 脚本 | `4414E7C9DC788CD26A6D57E2776CFD8C3BFBDEE00ACC61126EEBF27857D2DE6A` |
| **M5Q Python 脚本（未运行）** | **`A5FE9F36CFCE7C4017445E31B0B36F829E7D66C1A7766D8DF33992D67043378A`** |

**主 TODO（GitHub）：** `BTWN_Complete_Development_TODO_2026-11-15_revF.md`；阶段交接 `docs/BTWN_V1_0_Daily_Handover_2026-11-19.md`；功能冻结 `docs/ss/BTWN_V1_0_Function_Scope_Freeze_2026-11-15.md`；隐私策略 `docs/ss/BTWN_V1_0_Step05D_Data_Access_Policy_2026-11-15.md`。老文档是历史时点，不得覆盖这次更晚的 M5P 证据。

## 4. 还没有做什么（必须保持 OPEN）

1. **G02-M5Q：未运行**。M5L 原生 11 GET 与 **9 类业务写入**的联动业务回归尚无 Windows 实测；不能宣称 PASS。
2. **G02-S2 P0：未关闭**。M5L 仍只是 Recovery 中的候选；尚未受控应用到 Review，也未完成应用后全套回归。保护的是响应构建/数据库提交顺序，**不是 HTTP 字节送达的原子性保证**。
3. **数据库适用性：未确定正式部署目标。** M5L **仅适用 SQLite DELETE**；WAL、内存库、read_uncommitted=1 或 MySQL 不能拿该实现直接放行。未来如选 MySQL 8.0，需另设计对应隔离/锁与迁移验证，不能擅自修改真实数据库 Journal Mode。
4. **G01 解绑正式链路：未上线。** `backend/migrations/versions/0009_g01_unlink_lifecycle.py` 公开 upgrade/downgrade 继续禁用；`g01_unlink_draft`、`g01_unlink_actions_draft` 不在正式路由；近期重认证、确认、前端 UI、通知/双方缓存刷新与端到端验收仍需独立闭环。
5. **G02（账户注销）～G05（导出、删除/匿名化、隐私告知）**：均是 V1 冻结范围内的发布必需项，不能与内部命名的 **G02-S2 并发读取缺陷**混淆。
6. **P0-A～G 发布门禁**：全后端回归、两台真机双微信账号 E2E、弱网和双 POST、MySQL 8.0 迁移/回滚、生产 HTTPS/监控/灾备/密钥、微信资质/审核、受控内测及 RC 发布签核，均尚未整体关闭。
7. **严禁将合成 PASS 冒充真实用户、正式数据库、部署或微信审核验收。**

## 5. 明天第一步：只运行 G02-M5Q（明确的操作顺序）

**先决条件：** 用户已下载 `G02_M5Q_RecoveryOnly_Native_M5L_Business_Regression_20261122.py` 并放在 `E:\CoupleJudge_G01_Recovery`。**截止本交接尚未运行**。

**执行次序：**

1. PowerShell 5.1 只读确认 Review 路径与分支 `review/g01-b1-recovery-20261121`；保存原 Git porcelain 状态。不要假设 clean，也不要 reset。
2. 确认进程没有 `DATABASE_URL`、`COUPLEJUDGE_DATABASE_URL`、`SQLALCHEMY_DATABASE_URL`；不要读取本地 `.env`。只核对 M5L Stage、M5O JSON 和 M5Q Python 脚本的存在与 SHA256。
3. **运行完整的已交付 M5Q PowerShell 包装命令**（2026-11-22 交付的 G02-M5Q 步骤）。核心 Python 命令如下，**仅在前置 guard 均 PASS 后**执行：

   ```powershell
   & 'E:\CoupleJudge_G01_Recovery\venvs\G01_B1_Py311\Scripts\python.exe' -I -B `
     'E:\CoupleJudge_G01_Recovery\G02_M5Q_RecoveryOnly_Native_M5L_Business_Regression_20261122.py' `
     'E:\Code\Unity Hub\Code\CoupleJudge_G01_B1_Review' `
     'E:\CoupleJudge_G01_Recovery' `
     'E:\CoupleJudge_G01_Recovery\G02_S2_M5L_Deferred_DELETE_StageOnly_20261122_215513_096486_5fe92c' `
     'E:\CoupleJudge_G01_Recovery\G02_M5O_Local_Startup_Inventory_20261122_221650_609566_97d0ac\G02_M5O_Local_Startup_Inventory.json'
   ```

4. 测试应只使用 Recovery 中的**新建临时 SQLite DELETE**，原始 Bearer 依赖、原生 M5L，覆盖 9 类业务写入、11 GET、外部用户/Paused/注销拒绝、数据持久化与重开。留意候选依赖 `M5P`、`M5C` 脚本及锁定的来源哈希；不能跳过 STOP。
5. 测试后确认 `REVIEW_GIT_STATUS_UNCHANGED`，保留完整 stdout/stderr；**只有**看到 `G02_M5Q_NATIVE_BUSINESS_REGRESSION_PASS`、`G02_M5Q_TARGETED_RECOVERY_ONLY_REGRESSION_PASS`、`G02_M5Q_WINDOWS_TARGETED_REGRESSION_PASS` 和退出码 0，才能把 M5Q 标记为**限定业务回归 PASS**。否则维持 STOP/FAILED，定位问题，不随意放宽断言。
6. 不要接着自动应用任何补丁。分析 M5Q 结果后，才准备**M5R 发布前风险/回归门禁清单**，并决定是否单独申请对 Review 的受控最小修改。应用 M5L、进行新迁移、启用 Draft 路由、提交/推送源码都需独立授权。

### 明天的开场提示词（直接复制到新对话）

> 继续「之间 · BTWN / CoupleJudge」开发，先读取 `docs/BTWN_V1_0_Daily_Handover_2026-11-22.md`。**最新：M5P Windows PASS，M5Q 尚未开始；M5L 仍为 Recovery Stage-Only；G02-S2 P0 OPEN；V1 NO-GO；整体工程进度仍按主 TODO 估算约 82%。** 先做 G02-M5Q：严格核对 Review 分支/Git 状态、M5L Stage、M5O JSON、M5P/M5C/M5Q SHA256 和无真实 DB 环境变量，运行已交付的 Recovery-only Windows PowerShell 5.1 包装；不启用 0009/Alembic，不修改任何生产/Review 源码，不注册解绑 Draft 路由。用户贴完整 Windows 日志后再判断 PASS/STOP；不自动推进到 M5R 或应用补丁。

## 6. 本交接的 GitHub 归档范围

本次用户**仅授权上传这一份 Handover 文档**到私有仓库的已有 `docs/` 目录。此操作可能在 GitHub 目标分支产生一个**仅含 Markdown 文档的提交**，但**不**修改用户 Windows 生产/Review 工作树，不更新源码、测试、数据库或迁移；不创建 PR、合并业务分支或触发实际部署。若 GitHub 版本与本地工作树不同，不得据此推断本机代码已同步。

**收工最终标签：** `G02_M5P_WINDOWS_VALIDATION_PASS | G02_M5Q_NOT_STARTED | M5L_STAGE_ONLY | SQLITE_DELETE_ONLY | G02_S2_P0_OPEN | G01_0009_DISABLED | DRAFT_UNLINK_UNREGISTERED | V1_NO_GO | EST_V1_ENGINEERING_82_PERCENT`
