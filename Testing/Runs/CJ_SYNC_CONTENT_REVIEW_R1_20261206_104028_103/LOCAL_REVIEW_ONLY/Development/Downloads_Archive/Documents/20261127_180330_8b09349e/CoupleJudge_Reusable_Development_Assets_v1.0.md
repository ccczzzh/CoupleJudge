# CoupleJudge / BTWN 可复用开发资产清单

**版本：** v1.0  
**日期：** 2026-11-26（Europe/London）  
**用途：** 将 CoupleJudge 研发中形成的工具、代码、测试方法、配置与开发标准沉淀为可跨项目使用的资产，减少未来开发、测试、部署和维护的重复劳动。  
**适用对象：** Web API、微信小程序、原生 iOS、Windows 桌面工具、游戏后台及其他采用数据库的应用。

## 1. 资产状态与使用原则

本清单基于实际读取的 GitHub `ccczzzh/CoupleJudge` main（基线 `39395970b0323886f7220c96544e9890e7a8bdd6`）、2026-11-25 交接和 TODO，以及本会话可读取的 B4 Python 补丁脚本。main 文件名已与仓库树核对；重点备份、迁移守卫、认证和测试源码已抽查；候选文件名来自实际补丁定义。没有重新运行 Windows/Docker/微信验收，也不能访问用户 E 盘确认本机最新状态。

- **M（main）**：文件已在远程 main 中存在；不表示当前可在任何新项目中安全运行。
- **S（Stage）**：B4 隔离候选或本地测试脚本，尚未合并到 main；引用历史实测范围。
- **P（Proposed）**：建议以后抽取的新通用模块，目前没有独立实现或跨项目验收。
- **复用 A**：高度通用，优先抽取；**B**：需适配框架、身份、业务模型或环境；**C**：主要复用设计和测试思路。

当前最后已知实测为 B4.9B6B-R1 PASS；B4.9B6C-R1 已交付、未收到完整运行结果。G02_S2_P0_OPEN、V1_NO_GO。不要把候选安全模块描述为已经生产验收。本文不改变原 V1 约 86% 的估算、不合并代码、不安装软件、不修改数据库。

## 2. 总览：最值得沉淀的十类资产

| 编号 | 可复用资产 | 级别 | 现状 | 典型使用场景 |
|---|---|---|---|---|
| R01 | 文件指纹、隔离副本、补丁与证据归档 | A | S + M 规范 | 所有软件、科研数据处理、游戏开发 |
| R02 | 安全启动、环境预检、Git 文件保护 | A | M/S | Windows 工具、后台、CI |
| R03 | SQLite 在线备份与定时执行 | A | M | 本地数据库、记账、桌面程序 |
| R04 | 数据库迁移、MySQL 隔离及备份恢复验证 | A/B | M/S | API、数据库应用 |
| R05 | HTTP/API 自动测试框架 | A/B | M/S | 多用户 Web、App 后端 |
| R06 | Bearer 会话、身份及权限控制 | B | M/S | 有账号、私密资料的应用 |
| R07 | 并发、幂等及响应发送安全 | B | M/S | 多人协作、订单、游戏交易、审批 |
| R08 | 前端 API Client、隐私状态与页面生命周期 | B | M/S | 微信、Web、iOS（逻辑移植） |
| R09 | Docker / Nginx / TLS 部署验收 | A/B | M/S | 后端、微服务 |
| R10 | 可解释加权算法、业务规则与文档标准 | A/B/C | M/S | 推荐工具、游戏概率、项目管理 |

## 3. 通用工具与自动化框架

### R01. SHA256、文件清单、可重复补丁、隔离开发

**现有来源（S）：** `Development/Patches/` 中的 `b4_4a_f02_r1.py`、`b4_7_regression_r1.py`、`b4_9b3a_protocol_r2.py`、`b4_9b5_unlink_ui_r1.py`、`b4_9b6a_taro_build_r1.py` 等。实际脚本包含 `digest` / `sha`、`manifest`、`need`、`load`、`patch` 等函数（不同版本命名不同）。

**可提取：**

- 单文件/目录 SHA256 与相对路径清单，校验输入、输出、原始源代码和候选是否一致。
- 唯一运行 ID、隔离 Stage、前置版本检查、精确补丁、失败即停止；不覆盖旧版本。
- 统一 JSON 报告、退出码、stdout/stderr、PASS/FAIL 标记与测试边界；在日志中记录可恢复路径。
- SHA256 校验只能证明与可信预期字节一致，不能证明程序安全。预期 hash 应来自审查过的独立基线。

**拟抽取（P）：** `file_manifest.py`、`stage_workspace.py`、`patch_verifier.py`、`test_report.py`。适用于任意语言、游戏资源、科研文件及 Project Recorder。只读扫描和记录可直接设计为独立功能；项目目录、允许文件集、排除项必须参数化。

### R02. PowerShell 安全启动与开发环境预检

**现有来源（M）：** `backend/start-dev.ps1`、`backend/start-local-persistent.ps1`；**S：** B4 各轮 PowerShell 启动器及 Python runner。

已检查 `start-local-persistent.ps1`：验证文件与 AppID、拒绝数据库重解析点、指定 localhost、只读取所需微信凭证，避免误采用 `.env` 中的 DATABASE_URL。此脚本绑定 CoupleJudge 的目录、数据库和微信配置，不能直接作为其他项目启动器。

**可提取（P）：** `preflight.ps1` / `preflight.py`：验证解释器、依赖、绝对路径、磁盘空间、端口、数据库环境变量、Docker context、Git 工作区与脚本 hash；确认候选目录未被 Git 跟踪；为 PowerShell 5.1 使用 `-LiteralPath`、参数数组及明确 `$LASTEXITCODE`，避免路径含空格时失败。Mac/Linux 使用等效的 shell/Python 实现，而非照搬 Windows 路径。

严禁自动清理不属于本次运行的 Docker 容器、无条件 reset、删除用户文件或绕过源文件差异；输出不得暴露凭证。

### R03. SQLite 在线备份与定时备份

**现有来源（M）：** `backend/backup-local-persistent.ps1`、`backend/run-scheduled-backup.ps1`。

已查看源码：备份有 `-CheckOnly` / `-Backup` 两种互斥模式；定时 runner 有 `-CheckOnly` / `-Run`、脚本 hash 验证、锁文件与未完成备份检查。使用 Python SQLite 备份方案、路径保护及完整性核查，而非随意复制正在写入的数据库文件。

**复用价值：** 本地记账数据库、库存系统、桌面软件、聊天记录整理、离线游戏存档（采用 SQLite 时）。建议抽出 `sqlite_backup.py`、`scheduled_backup.ps1`，明确输入库、目标目录、检查模式、并发锁、保留策略、恢复验证。已有脚本绑定 `CoupleJudge_local_archive`、旧虚拟环境及库文件名；不能直接运行在新项目。备份不等于可恢复，应使用独立副本进行恢复演练；备份可能含隐私数据，须限制权限、适当加密及按政策保留。不要自动删除历史备份。

### R04. 数据迁移与一次性 MySQL 测试环境

**M：** `backend/alembic.ini`、`backend/alembic-mysql.ini`、`backend/migrations/`、`backend/migrations_mysql/target_guard.py`、`backend/tests/test_mysql_target_guard.py`、`backend/tests/test_mysql_constraints_integration.py`、`backend/scripts/baseline_existing_db.py`。

**S：** `b4_3c1_revision_test.py`、`b4_3c2a_backup_restore_r3.py`、`b4_3c2b_cli_r1.py`；已上传审查包 `CoupleJudge_B4_3B1_SQLite_R1.zip` 与 `CoupleJudge_B4_3B2_MySQL_R1.zip`。后者是历史 R1 包，不能替代最新 R2 基线。

`validate_mysql_target()` 已确认是**离线** URL 验证：要求显式数据库名、主机、mysql+pymysql 与 utf8mb4；不连接数据库、不授权迁移。B4 候选验证了限定范围内的真实 MySQL 迁移、恢复及受控 CLI。main 的 MySQL migration guard 与 Stage 迁移历史必须区分。

拟抽出 `migration_preflight.py`、`owned_mysql_fixture.py`、`schema_compare.py`、`restore_drill.py`。新项目应独立选择迁移版本、约束和隔离级别；使用唯一容器名、随机凭证、loopback、合成数据、所有权核验及 finally 清理。测试数据库 DDL/备份恢复不能用于自动生产升级。

## 4. 可复用安全组件

| 资产 | 现有源码或提取入口 | 可复用设计 / 限制 |
|---|---|---|
| R06-1 Bearer 会话（M） | `backend/app/dependencies.py`、`backend/app/models/auth_session.py`、`backend/app/api/auth.py` | 随机 opaque token、服务端保存 SHA256、检查到期/撤销/真实用户；只复用机制，微信 OpenID 查找逻辑须适配；旧 token 不能成为跨端身份凭证 |
| R06-2 账号与访问控制（S） | `b4_4a_f02_r1.py` → `app/services/couple_access.py`、`g01_mysql_lock_v2.py` | 权限由服务端判定、数据库锁及 fail-closed；通用租户/资源权限须重新建模 |
| R06-3 近期身份认证（S） | `b4_4b2a_http_r1.py`、`b4_4b2b_terminal_r1.py` → `app/services/g01_recent_auth.py` | 高风险操作的 fresh proof、同 actor 校验与终态回执；微信专属，iOS 需改成 Apple/provider-neutral proof；不应把本地 Face ID 当成服务端认证 |
| R07-1 事务及版本并发（M/S） | `backend/tests/test_http_concurrency_atomic.py`、`test_step28d_expected_revision.py`；`b4_4b1_write_r1.py` → `app/services/couple_business_write.py` | 锁顺序、版本号、原子写入、过时修改拒绝；不得将情侣表结构直接用作库存或订单模型 |
| R07-2 幂等与终态（S） | `b4_4b2b_terminal_r1.py` → `g01_terminal_replay_candidate.py`、`g01_terminal_dispatch_candidate.py` | 同一 actor/操作/关系范围的重试、ACK 丢失后最小回执、重绑拒绝；新项目需明确 TTL、请求指纹、唯一约束及副作用 |
| R07-3 Safe Send（S） | `b4_5a_safe_send_r1.py`、`b4_6a_private_get_r1.py`、`b4_6b2_write_send_r1.py` → `g01_couple_me_safe_send_candidate.py`、`g01_private_get_registry_candidate.py`、`g01_business_write_safe_send_candidate.py` | 在锁保护范围内发送及失败清理；真实 MySQL/ASGI 受控验证。框架耦合高，必须重新验收线程、连接池、发送超时与事务顺序 |
| R07-4 独立进程监督（S） | `b4_8a_supervisor_r1.py`、`b4_8b_entry_r1.py` → `g01_send_supervisor_candidate.py`、`app/supervised_entry.py` | 独立 watchdog、发送租约、失控进程终止和资源回收；Linux/Windows 路径不同，禁止直接复制到多 worker 生产服务 |
| R07-5 关系版本协议（S） | `b4_9b3a_protocol_r2.py` → `g01_relationship_headers_candidate.py` | 服务端返回权威资源范围/version/status，客户端拒绝过时响应；可扩展为团队成员身份版本、文档授权版本等；Header 名称/事务边界须重新定义 |

**安全保证边界：** 服务器必须禁止解绑或权限撤销后的新授权、新写入及旧私密响应的新发送；正常客户端获知变化后清除旧内容并拒绝过时响应。不能撤回已经发出或已被复制的数据。Safe Send、Supervisor 与关系协议组合仍是候选，不能宣称通用生产认证。B4.9A 的 TCP 延迟诊断是故障复现而非安全门禁通过。

## 5. 自动化测试工具箱（优先抽取）

| 测试类别 | 已有文件 / 脚本 | 以后可复用的验证 |
|---|---|---|
| API 单元/集成 | `backend/tests/test_step09_api.py`、`test_models.py` | FastAPI TestClient、SQLAlchemy 测试会话、断言响应/数据库 |
| 越权 IDOR | `backend/tests/test_http_idor.py` | 两组互不相关的合成账户、跨资源访问拒绝；真实 Bearer 校验与 RAM SQLite |
| 会话撤销 | `backend/tests/test_logout_revocation.py` | 登出、无效及撤销凭证访问 |
| 丢失响应及重试 | `backend/tests/test_http_retry_recovery.py` | 顺序 HTTP 重试与 GET 恢复，非真实网络故障或并发 |
| 并发原子性 | `backend/tests/test_http_concurrency_atomic.py`、`test_http_concurrency_revision.py`、`test_step28c_*_race.py` | 双请求竞态、单赢家、版本保护、数据不重复；实际 DB 锁另用 MySQL |
| 版本/API 契约 | `frontend/tests/test_step28d_version_contract.cjs` | TS transpileModule、Node vm、fakeRequire、断言请求 JSON 及拒绝时无网络调用 |
| 真实 MySQL 全路由 | `b4_7_regression_r1.py` | 30 个候选路由连续操作、并发终态与重新绑定 |
| 取消/进程失效 | `b4_8a_supervisor_r1.py`、`b4_8b_entry_r1.py` | 受控发送卡死、终止、父进程死亡、恢复锁 |
| TCP 延迟诊断 | `b4_9a_network_r1.py` | 代理/缓冲延迟，证明已发送数据可能晚到 |
| 前端模拟环境 | `b4_9b3b_client_api_r1.py`、`b4_9b4_page_privacy_r1.py`、`b4_9b5_unlink_ui_r1.py` | 真实 TS 模块、模拟 Taro/React/弹窗、会话切换、页面隐藏、异步旧结果 |
| 真实构建 | `b4_9b6a_taro_build_r1.py` + `b4_9b6a_resume_r2.py` | 候选源码与资源核验、依赖复用、tsc 和构建产物清单；R1 类型失败、R2 项目源码检查和 Taro 构建通过 |
| 真实 TCP 跨端 | `b4_9b6b_wire_r1.py` | Node 真实网络 adapter + TS service + Uvicorn + MySQL；微信和 UI 仍是替身 |
| 完整 HTTPS | `b4_9b6c_https_r1.py` | Docker/Linux、Nginx、TLS 信任验证、MySQL、权限与清理；截至当前完整本机验收 PENDING |

**建议独立工具（P）：** `api_fixture.py`、`idor_matrix.py`、`race_harness.py`、`network_fault_proxy.py`、`node_http_adapter.cjs`、`build_gate.py`。测试应分层运行：纯单元 → SQLite → MySQL → ASGI → TCP/TLS → 真机/生产候选。不得以模拟平台替代真机，不能把顺序重试测试称为并发故障测试。所有测试使用合成数据；失败报告应保留。

## 6. 前端和未来 iPhone 版本

| 资产 | 位置 / 提取入口 | 复用方式 |
|---|---|---|
| API 客户端（M/S） | `frontend/src/services/api-client.ts`、`api-config.ts`；B4.9B3B 和 B5 补丁 | 统一 HTTP、错误及会话处理；Taro 版可用于同框架项目，iOS 采用 URLSession 重写 |
| 会话管理（M/S） | `frontend/src/services/auth-session.ts`、`wechat-login.ts`；B4.9B3B | session epoch、登录去重、旧 401 不清新会话；iOS Keychain/Apple 登录适配 |
| Relationship Privacy（S） | B4.9B3A-R2 的 CORE → `src/services/relationship-privacy.ts` | 状态代数、Header 验证、请求票据；可移植到其他权限型应用 |
| 页面隐私与前台轮询（S） | B4.9B4 → `src/services/page-privacy.ts`、`foreground-privacy.ts`、`src/components/privacy-page.tsx` | 页面隐藏/卸载、过时异步操作阻断；SwiftUI 用 scenePhase、actor 与 Task cancellation 移植；轮询不是实时通知 |
| 敏感操作组件（S） | B4.9B5 → `src/services/unlink-api.ts`、`src/components/unlink-panel.tsx` | 二次确认、近期认证、幂等键、最终发送前核验；UI 与领域规则耦合，不能直接通用化 |
| 构建模板（M/S） | `frontend/package.json`、`tsconfig.json`、`config/`；B4.9B6A-R2 | Taro 项目模板；显式 types/skipLibCheck 兼容配置只跳过声明内部检查，不能冒充全依赖类型验收；真实构建应重新核验 |

**iOS 复用重点：** 后端 API、数据权限协议、测试矩阵与业务 DTO，而不是小程序 `dist` 或 JSX 源码。原生实现尚未开始；参见 [iOS 开发计划](https://github.com/ccczzzh/CoupleJudge/blob/main/docs/product/BTWN_iOS_Development_Plan.md)。

## 7. 部署工具及配置

**M：** `backend/Dockerfile`、`backend/.dockerignore`、`backend/requirements.txt`、`backend/requirements-mysql.txt`、`backend/.env.example`。`.env.example` 仅为占位示例，不得把真实密钥复制到新项目。依赖和基础镜像要按发布需要锁定及审计。

**S：** `b4_8b_entry_r1.py` 中 `Dockerfile.supervised-candidate`；`b4_9b1_cache_r1.py` 全局 no-store 等策略；`b4_9b2_proxy_r1.py` 的 CONFIG（Nginx 候选配置）及独立代理 fixture；`b4_9b6c_https_r1.py` 的 `make_tls` / `build_image` / `exercise` 等。

复用策略：构建隔离镜像、检查镜像内文件、最小网络暴露、禁私密缓存/不安全代理重试、TLS 主机名/信任验证、运行时故障与清理。Nginx 中缓存和 buffering 策略针对敏感接口，不能一律套用到图片下载等公共资源。本地短期自签证书只用于隔离验收，生产使用受信 CA，不关闭证书验证。Docker 镜像实际占用由 Docker Desktop 配置决定；不要自动搬迁其数据目录。

## 8. 业务算法及可复用文档

### 8.1 业务代码（M，需适配）

- `backend/app/services/keyword_weighted_random.py`：纯规则加权选择，10 类 100 个关键词、整数计分、上限和否定/归因启发式；可用于推荐、抽奖式选择、游戏权重等。仅为字典匹配，不是 NLP、不代表客观公平或用户同意；新领域必须重新配置权重和验证规则。
- `backend/app/services/decision_recommendations_v2.py`、`decision_proposals.py`、`decision_outcomes.py`、`outcome_reviews.py`、`outcome_revisions.py`：决策/确认/修订状态机与审计模式，可用于审批、任务流；主要复用设计，不直接共享情侣领域模型。
- `backend/app/services/love_bank.py`、`backend/app/models/compromise_record.py`：事件与统计的分离思路；不等于财务记账、支付或金融账本。新项目需要独立业务规则和一致性测试。

### 8.2 文档标准（A）

| 文档 | 复用内容 |
|---|---|
| `docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md`（CJ-STD-001） | Stage/Review/Patches/Runs/Evidence/Backups 目录职责、路径管理、证据保留、敏感文件禁止提交 |
| `TODOLIST.md` + `archive/todolist/` | 唯一当前任务表、旧版原文归档、进度定义、完成条件及 P0 阻塞 |
| `docs/BTWN_V1_0_Daily_Handover_2026-11-25.md` | 每日交接：完成项、最后可恢复检查点、下一条命令/脚本 hash、失败和验收边界 |
| `docs/BTWN_G01_B54_Go_NoGo_Matrix_20261121.md` | 安全发布矩阵模板；候选通过与正式发布批准分离 |
| `docs/product/BTWN_iOS_Development_Plan.md` | 平台扩展计划：共享能力、平台差异、前置准备、独立里程碑及发行要求 |

建议形成通用 `HANDOVER_TEMPLATE.md`、`TODO_TEMPLATE.md`、`TEST_ACCEPTANCE_TEMPLATE.md`、`GO_NO_GO_TEMPLATE.md`、`PROJECT_STORAGE_STANDARD_TEMPLATE.md`，适用于任何软件项目。

## 9. 建议建立独立的 Reusable Development Toolkit（尚未创建）

```text
Reusable-Dev-Toolkit/
  README.md                     # 使用说明、版本及适用范围
  core/                         # 文件清单、工作区、补丁、报告
  launchers/                    # Windows PowerShell / Mac shell
  database/                     # SQLite backup、MySQL fixture、迁移守卫
  testing/                      # API、IDOR、并发、网络、构建工具
  security/                     # 会话、幂等、授权、进程监督（待通用化）
  deployment/                   # Docker、Nginx、TLS 测试模板
  client-patterns/              # API、会话及生命周期参考实现
  templates/                    # TODO、Handover、测试、发布标准
  examples/                     # 无真实用户数据的独立示例
  tests/                        # 通用工具自身回归测试
```

提取优先顺序（不影响当前 CoupleJudge P0）：

1. **Toolkit-01**：文件 SHA256/manifest、独立工作区、日志报告、预检与文档模板。先解决所有项目共同痛点。
2. **Toolkit-02**：SQLite 在线备份、恢复检查、MySQL 测试环境、迁移守卫。优先服务本地工具和 Web API。
3. **Toolkit-03**：API fixture、IDOR、并发、幂等、真实 TCP/TLS 测试。形成可组合测试器，而不是复制整个 B4 历史。
4. **Toolkit-04**：认证、资源授权与客户端状态模式。待 B4 最终审核后抽取，保持原工程安全约束；先验证新项目接口。
5. **Toolkit-05**：Docker/Nginx/HTTPS 和发布模板；B4.9B6C 完整验收后再选取成熟版本。
6. **Toolkit-06**：推荐算法、状态机及跨端适配示例。根据未来实际项目需求提取，不提前重构所有业务。

每个独立模块的最低验收：明确输入、输出、异常和副作用；无硬编码项目路径、无真实凭证、无真实用户数据；默认安全、参数化、测试失败即停止；独立示例和自测通过；Windows/macOS/Linux 支持范围明确；版本/依赖/许可证与来源可追溯。未审查的第三方代码、依赖或资源不要直接搬运。先复制核验、再提取，不删除历史补丁或证据，不未经批准发布新仓库。

## 10. 如何对应其他开发项目

| 项目 | 首选复用 |
|---|---|
| Windows 记账 / Bank Statement 工具 | R01、R02、R03、R04、文档模板；SQLite 仅在实际采用时 |
| Project Recorder / 文件追踪 | R01 文件清单与差异、R02 安全路径、报告；保持只读，不改原始文件 |
| Stay Stocked! / Unity 游戏 | R01 资源与版本检查、R07 存档/交易幂等设计、R10 加权随机思想；Python/FastAPI 代码不直接作为 Unity C# 模块 |
| CoupleJudge iPhone | R06/R07/R08 API 与权限协议、R05 双端测试、R09 共用后端；Swift 实现单独验收 |
| 新 SaaS / 多用户 Web App | R04–R09：迁移、身份、授权、并发、部署；换成新领域模型并重新测试 |

## 11. 源文件定位及证据索引

- [GitHub main](https://github.com/ccczzzh/CoupleJudge/tree/39395970b0323886f7220c96544e9890e7a8bdd6)（本文核验时的远程基线）。
- [TODOLIST](https://github.com/ccczzzh/CoupleJudge/blob/main/TODOLIST.md) · [2026-11-25 Handover](https://github.com/ccczzzh/CoupleJudge/blob/main/docs/BTWN_V1_0_Daily_Handover_2026-11-25.md) · [CJ-STD-001](https://github.com/ccczzzh/CoupleJudge/blob/main/docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)。
- 本机根目录：`E:\Code\Unity Hub\Code\CoupleJudge`。候选 `Development/Stage/B4_9B5_UNLINK_UI_R1_20261125_225009_f9078e24`；补丁 `Development/Patches/`；R2 真实构建证据 `Testing/Runs/B4_9B6A_TARO_BUILD_R1_20261125_225159_e49c392f/Resume_R2_20261125_231350_d17c13c2`；TCP 证据 `Testing/Runs/B4_9B6B_WIRE_R1_20261125_231645_83916462`。路径来自既有 Handover，不是本轮远程扫描用户磁盘所得。
- `Development/Patches/` 与 `Testing/Runs/` 目前属于本地隔离资产，不要把它们批量推送 main。旧 Temp 测试依赖不擅自搬迁。本文推荐保存至本地 `Documentation/`；若用户批准提交，建议 `docs/standards/COUPLEJUDGE_REUSABLE_DEVELOPMENT_ASSETS.md`。

### 附录 A：本会话实际可读取的 B4 Python 文件指纹

以下 SHA256 根据当前会话提供的文件计算，仅用于定位原始版本与核验，不代表脚本已独立通用化或重新运行。R1/R2/R3 是历史记录，不是推荐逐一重跑的列表。尤其备份恢复旧版、B3A-R1 及 B6A-R1 保留失败/修订历史；B6C 仍待完整实测。运行必须使用项目规定的匹配基线和前置验证。

| 文件名 | SHA256 |
|---|---|
| `b4_3c1_revision_test.py` | `b4a6a4eab51fe1f178312a862f99049936736fad56bb9afef843775b416ed9ee` |
| `b4_3c2a_backup_restore.py` | `41cf0ee2b2f2b6a224cd81116d2125a580354d47dd3bb45b2483e0b97be17488` |
| `b4_3c2a_backup_restore_r2.py` | `4c012f3c9c04e452b29803520a8d87072b84bc85dfd8fd422b4cb78b4cd7e3ed` |
| `b4_3c2a_backup_restore_r3.py` | `53f394b30fc51f425c7d8f52d6047f67f6c3289975eb83e6128632a22fc21455` |
| `b4_3c2b_cli_r1.py` | `56322a8a9d73a73a3d81542ea91e2c814193f8e520fb5133cf3ddefb488bb4a7` |
| `b4_4a_f02_r1.py` | `dc941bf8b9b620706c4c1f90a4c61e88334163d6bb6f65a862242bbf850c68a6` |
| `b4_4b1_write_r1.py` | `30d75fc9a9c99cf4793ad7ae2300de559a8dd6b3e1765d37a1828d56a6a26564` |
| `b4_4b2a_http_r1.py` | `43a3af934b7087ca5267a7af7ea50a2f67ec94a0d529f0938c01ea29984bffff` |
| `b4_4b2b_terminal_r1.py` | `eb534444133a319b30beb6ab2d03ebf8fd756bde29ce1250a945ccbd02100e73` |
| `b4_5a_safe_send_r1.py` | `cd53b669573bb200f2217d4ce36c0bfc829e3d489d7a44327d4cdec95ed4aa04` |
| `b4_5b_main_r1.py` | `ac458929054a60df1a01419631c77575ec02b5517b6d7aab288e86e9d1dc6d19` |
| `b4_6a_private_get_r1.py` | `6dbc50e89deccee11e5f6992802d4d1e1083845edd9e6177a56570d9e2a5b050` |
| `b4_6b1_pending_r1.py` | `786ced395d1e01ec06e55da3a36feaa3e12d8b1d53fcaf1f1f513eabe0d4904a` |
| `b4_6b2_write_send_r1.py` | `4e0f8b7a2ecf7e6159bd43becd129290cb269128dc104453277b2de4cfa432f6` |
| `b4_6c1_account_invite_r1.py` | `8c5e53b4ff8baecf06858a77fd10f0416a040ee75934c6f2fe1e1f9910d3f5c9` |
| `b4_6c2_unlink_r1.py` | `f069aba13edbfcd2cf88008e8b8425e103cd7f4e50601848d9c9f87a0a75f793` |
| `b4_7_regression_r1.py` | `6c1d5eb3f5f74a73b3e4501edbfbc6afc5d495c770b939f6ca393b4f58cdbe21` |
| `b4_8a_supervisor_r1.py` | `1dd96c2474bb58d93f69eaffdfad214fd96d0fd9e2ad24780fa1d5c05019088d` |
| `b4_8b_entry_r1.py` | `6a0f5747f5e3625d7ba87ef0c1f741aa90cf847de30f7aff9299789433c303a1` |
| `b4_9a_network_r1.py` | `2f650ed73076274dd8d7490fe3d2f67d342cf71b0f0b8b12f8c91cede695edaa` |
| `b4_9b1_cache_r1.py` | `091a8a05695a90069f20013f5e68444f3a029baa79290b23e0a6e009cdeb81c3` |
| `b4_9b2_proxy_r1.py` | `a323d929f907776f5d653fc70662c9d57fc13400960eddc0fba6a0a1ee8a5d3a` |
| `b4_9b3a_protocol_r1.py` | `1b04228e411b3416767862b1bfc14fee1311e15480127fa745bc5997e32ac1c8` |
| `b4_9b3a_protocol_r2.py` | `d489870742492f11319e2ce126c80b7c287db3db8cc126790c0c14ffcec2226e` |
| `b4_9b3b_client_api_r1.py` | `8c7d1ece1412f9abdf3e03a3cc8589307bac96d89259902d7006499a0734051a` |
| `b4_9b4_page_privacy_r1.py` | `88b0f7dfa6e711ab844de621804fc18ef97b4ffa6a0ec341f6e0f8d25f4a784e` |
| `b4_9b5_unlink_ui_r1.py` | `71f278476d7bda8bf5dc8c699beac0dab6d9b2cdc52de7011dbb4de7cd15530e` |
| `b4_9b6a_resume_r2.py` | `cc2643bff70f9b9476b73a54bd019467dd944344cc96872c15b5d9106d93c5d2` |
| `b4_9b6a_taro_build_r1.py` | `95171d7e8f2343f294ae4be8eab9a0a56799846effc37a825b428faebfaedc88` |
| `b4_9b6b_wire_r1.py` | `7b1384d27a6317059ec5605565363568b4593b6d0eaba719720376fc20adef72` |
| `b4_9b6c_https_r1.py` | `cdf7e286e4b37c9d31bfbebce8bc826028fa2056ddef8af67341ab392be9ca97` |

**结论：** 最有长期价值的是可复用工具与安全验收流程，而不是历史阶段编号本身。先沉淀通用基础工具，等当前 V1 完成审查后再提取安全及业务模块，避免把未完成验收的候选直接带入新产品。
