<p align="center">
  <img src="./frontend/src/assets/Designer_6_40-50KB.png" alt="之间 BTWN 双心 Logo" width="132" />
</p>

<h1 align="center">之间 · BTWN</h1>
<p align="center"><strong>让理解比输赢更重要</strong><br/>帮助伴侣独立表达、共同商量，并记录真正获得双方认可的日常决定。</p>
<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

> **唯一中央开发执行入口：** [PROJECT_CONTROL_CENTER.md — Project Control Center](./PROJECT_CONTROL_CENTER.md)（Owner 说“读取 GitHub 中央文件”或“继续开发”时，按 §0.1、[AGENTS.md](./AGENTS.md) 执行适用预检并推进已授权 P0；明确只读或指定范围时遵守限定。不是新增权限）。

> **开发状态：2026-11-28（Europe/London）｜开发中，未发布。**  
> **当前任务：`RECOVERY-R1.2-D6.1-A-R2` — 已准备，尚无实际备份通过证据。**  
> **发布门禁：`V1_NO_GO | G02_S2_P0_OPEN | F5C2_READ_TIMING_RISK_OPEN`。**  
> 新独立 MySQL 环境已建立，凭据整改设计限定通过，数据库备份及隔离恢复尚未验收。唯一进度依据：[主 TODOLIST](./TODOLIST.md) · [2026-11-28 历史 Handover](./docs/BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md)。

> **11 月 30 日恢复开发更新：** 所有现有容器已停止；当前为 RESUME-04A.1-D2 标签读取只读诊断，逻辑备份仍阻塞。最新任务以 [主 TODO](./TODOLIST.md) 和 [Lessons Learned 报错与经验台账](./docs/LESSONS_LEARNED.md) 为准；下方 11 月 28 日快照为历史记录。

> **iPhone App Development（未来原生 iOS 规划）：** [开发文档专区](iPhone%20App%20Development/README.md) · 尚未授权正式实施，不改变微信 V1 发布门禁。

## 1. 项目是什么

> **剩余发行工时及实时更新：** [RELEASE_EFFORT_ESTIMATE.md](RELEASE_EFFORT_ESTIMATE.md)。该文件维护预测，不替代主 TODO 或发布验收。

**「之间 · BTWN」**（仓库历史代码名 `CoupleJudge`）面向伴侣的**低风险日常共同决策**。每个人先独立提出建议、理由或限制条件，再利用关键词规则与随机推荐辅助讨论；最终结果由双方共同确认，而不是让 AI 判定谁对谁错。

产品原则：

- **平等表达：** A/B 仅表示情侣成员角色，与性别、对错、先后顺序无关。
- **独立确认：** `decision.status = completed` 仅表示有人上报结果；必须双方同意且没有异议，才可设置 `mutually_confirmed = true`。
- **隐私隔离：** 个人满意度、私人反馈原则上仅本人可见，不计入推荐权重；解除关系后旧共同数据的访问必须受控。
- **安全优先：** 识别到潜在胁迫或高风险描述时转入 `safety_support`；关键词识别有误判/漏判，不是专业安全评估。
- **范围冻结：** “猫咪法庭”、挑战、情侣空间、照片墙和订阅/买断属于 V2+ 构想，**不属于 V1.0 当前发行范围**。

## 2. V1.0 功能与交付边界

| 模块 | 当前已有的实现或限定证据 | 发布前仍需完成 |
|---|---|---|
| 微信登录、应用 Bearer Session | 历史双微信测试账号登录；会话撤销、认证/IDOR 有指定测试 | 真实凭证、过期/撤销竞态、全链真机 |
| 情侣邀请、绑定与解绑 G01 | 邀请/接受与隔离 MySQL 绑定、解绑服务测试；申请/接受/拒绝/撤销/安全退出有 Stage 候选 | **正式 G01 API、前端体验、近期身份验证、跨设备通知与恢复** |
| 双方决策与提案 | 独立方案、理由、快速与结构化条件 | 弱网、异常输入、并发写入回归 |
| 建议与安全分流 | 关键词加权随机建议仅持久化一次；`safety_support` | 规则边界与多实例一致性 |
| 结果、确认、异议、修订 | 独立确认；CAS 保护修订；旧反馈归档；爱情银行仅对当前双方确认结果计数一次 | POST 已落库但响应丢失、重试与全链 E2E |
| 私密反馈、爱情银行和历史 GET | 已有 API、权限与指定回归 | 11 条受保护 GET、暂停/解绑/重绑、旧 ID 隔离与删除/导出策略 |
| G02–G05 隐私生命周期 | 已有策略与部分设计/历史测试证据 | **注销、本人数据导出、删除/匿名化与留存、用户告知** |

历史 iPhone/Android 双账号曾覆盖修订、1/2→2/2 确认、爱情银行和中断后的 GET 恢复；**不等于**现阶段 G01/G02–G05、正式 MySQL、真实网络断连或全量发布验收已通过。

## 3. 当前开发进度与证据（2026-11-28）

| 指标 | 当前口径 |
|---|---|
| V1.0 工程整体 | 历史估算约 86%，未重新测算，不代表当前发布准备度 |
| 核心 F01–F12 | 历史估算约 93%，未重新测算 |
| E5D 子阶段 | 5/7（71.4%，等权限定验收计数）；总 Gate 未创建 |
| RECOVERY-R1 | 正式阶段 1/7，仅 R1.1 限定通过；不是全项目完成率 |
| 发布状态 | **NO-GO**；数据库恢复、隐私安全及其他 P0 门禁未关闭 |
| 下一项 | **D6.1-A-R2** 修正版逻辑备份，PREPARED / NOT_VERIFIED |

历史百分比不因新增诊断或测试次数自动增加。实测、用户报告、静态审核、已提交源码与尚未执行的计划必须区分。

### 3.1 B4/B5 业务与权限验收（历史限定证据）

| 阶段 | 实际记录 |
|---|---|
| B4 U01–U13 / B5.1 | 13/13 限定整合闭环；baseline A/B/C PASS |
| E5C 数据库与访问权限 | DB core 29/29，核心 GET 6/6，扩展 A/B 36/36 PASS；UI 8/8 为用户报告；限定 Gate |
| E5D.1–3 重绑 | 前基线 PASS，UI 10/10 用户报告；DB 首次 26/27 FAIL，R2 27/27 PASS |
| E5D.4 | A/B GET 42/42，测试后 27/27、证据冻结 PASS |
| E5D.5 | mock 14/14、静态 6/6、UI 16/16、storage 2/2，限定 PASS |
| E5D.6A / E5D.6B | 11-28 首次前置基线 FAIL，继承 R2 ownership/private routes 失败，DB witness 0；6A BLOCKED，6B 未授权 |

旧 B5 MySQL 使用 tmpfs，重启后初始化，检查发现 0 张业务表。未在已扫描范围找到验证通过的旧库备份。上述历史结果不能证明原业务数据仍存在，也不能代替新环境回归。

### 3.2 数据库恢复与资产保护（当前主线）

| 阶段 | 进度及验收范围 |
|---|---|
| R0 | 限定 PASS：259,377 文件与 33,426 目录的恢复核验，61/61 脚本保护（9 已审核、52 待审）；独立 checkpoint 9/9，增量恢复 6/6 |
| R1.1 | 限定 PASS：140/140 源码、9/9 迁移链、8/8 依赖、14/14 历史容器、98/98 字段 |
| R1.2-C | 15/15 PASS：MySQL 8.0.46、独立 Named Volume 与内部网络、无公开端口、root@localhost、空业务 Schema |
| R1.2-D4 | 补充证据收集完成；3/3 所有权标签、外键 1/1；8 条启动警告已分类、0 ERROR；凭据环境变量设计偏差待整改 |
| R1.2-D5 | 限定 PASS：客户端兼容性、无密码 root 登录拒绝（1045）、Volume 独占、Entrypoint 静态审查；实际无初始化密码启动未验证 |
| D6.1-A / D1 | 独立 USB F 盘 NTFS、ACL、写入回读 PASS；首次备份 exit 7 FAIL，SQL 为 0 字节；D1 确认 mysqldump 不支持 --connect-timeout，修正完整参数解析 PASS |
| **D6.1-A-R2** | **已准备，尚无实测结果**；备份 manifest、SHA256、源状态复核未完成 |
| D6.1-B | 已授权，待 A-R2 通过后执行独立恢复；尚未创建恢复环境 |
| D6.2–D7 / R1.2-GATE | 容器替换、密码轮换、安全回归未授权；R1.2 正式门禁 BLOCKED |
| R1.3–R1.7 | 迁移、持久性、正式备份恢复、安全回归、新业务基线均待另行审批 |

**日终交接：INCOMPLETE。** R0 文件/Git 保护已验证，后续 R1 新脚本 checkpoint、增量备份及数据库实际恢复仍待完成。见 [2026-11-28 历史交接](./docs/BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md)。

### 3.3 历史 ASGI 私密 GET 竞态证据（截至 11 月 24 日）

历史专项问题：`GET /api/v1/couples/me` 已经取得授权并构建数据，但在 ASGI 响应发送期间解绑或登出，可能发生旧私密响应继续发送。按真实 MySQL 8.0.46 一次性容器和合成身份的指定测试：

| 候选 / 检查点 | 实测结果 | 结论 |
|---|---|---|
| V1 / `3G-4H-2C1、2C2` | **6 项功能 + 7 项并发 PASS** | 随后 `2D` **复现同步 SQLAlchemy 阻塞 ASGI 事件循环** |
| V2 / `3G-4H-3B-R2` | MySQL 等锁 **1.313 s**，事件循环最大心跳间隔 **0.034 s** | worker bridge 在单次测试中避免了 V1 阻塞 |
| V2 / `3G-4H-3C1、3C2` | 功能 6/6 PASS；**`CANCEL_START` 取消后读锁清理 FAIL** | V2 不可直接采用 |
| V3 / `3G-4H-3D1～3D3` | **并发 7/7、独立锁重获 7/7、功能 6/6、等 MySQL 锁时取消 PASS** | 指定取消场景具备清理证据 |
| V3 / `3G-4H-3D4` | **SECURITY FAIL**：响应体超时后发送子任务仍在运行；解绑提交后旧私密响应体迟到发送 | V3 不可直接采用 |
| **V4 / `3G-4H-3E1-R2`** | **PASS**：发送超时后子任务终止、锁可重获、解绑后无迟到私密响应体 | 仅证明**可取消发送协程的限定测试场景** |
| **V4 / `3G-4H-3E2`** | **PENDING** | 截至该历史快照尚未重跑；不代表今日状态 |

已知的其他限定 MySQL 证据包括此前的 **21 项综合回归**、G01/F02 锁顺序和终态重放的测试专用服务验证；不可把它们与上表重复相加计算完成率。真正的客户端断连、非合作发送协程、线程池/连接池压力、多 worker、11 条 GET 与 9 类写路径正式集成在该历史快照中**尚未验收**；当前以主 TODO 及相应实测报告为准。

### 3.4 发布前仍需关闭的门禁

1. **`G02_S2_P0_OPEN` / `F5C2_READ_TIMING_RISK_OPEN`：** 全 ASGI 响应生命周期保护、慢客户端及锁资源边界，尚未正式接入；不能保证字节送达与数据库事务具有真正原子性。
2. **G01 / `3G-4G-3`：** 首次解绑及合法幂等终态重放的已有后续限定候选与真实设备证据，但正式集成、强制认证、会话撤销/重绑竞态的最终验收仍待完成；`0009` 迁移保护仍禁用、解绑 Draft 路由未注册。
3. **F02/G01 锁顺序及业务范围：** 11 条 GET、9 类业务写入、暂停/解绑/重绑/旧资源、私人反馈及跨连接竞争需要统一验收。
4. **G02–G05：** 账户注销（不同于内部问题名 `G02-S2`）、数据导出、删除/留存和隐私告知。
5. **发布工程：** 生产 MySQL 迁移与灾备、真实双微信双机 E2E、18766 双 POST/弱网、HTTPS/云/监控、合规与微信审核、RC 和正式 GO/NO-GO 签核。

历史工时 `102–175 小时` 是旧规划粗估，**本次未重新测算**；不据测试通过数量预测上线日期。

## 4. 技术栈与仓库位置

| 部分 | 已知技术 / 状态 |
|---|---|
| 微信小程序 | Taro 4、React、TypeScript，代码在 `frontend/src/`；编译输出在 `frontend/dist/`，不直接编辑 |
| FastAPI 服务 | Python、SQLAlchemy、Alembic、Bearer 应用会话，代码在 `backend/`；既有运行架构采用 Python 3.13，隔离安全测试使用 Python 3.11 |
| 开发数据 | 本地 SQLite，**不得覆盖或无确认地迁移历史数据** |
| 隔离并发验证（历史） | Python 3.11 / 一次性 MySQL **8.0.46** / Windows PowerShell 5.1 / 本机 Temp Stage |
| 当前恢复数据库 | MySQL **8.0.46** / Docker Named Volume / 独立内部网络；0 业务表；备份、隔离恢复、迁移及运行时集成尚未验收 |
| 正式部署候选 | 微信云托管 FastAPI + Serverless MySQL 8.0，**尚未获发布审批/生产验收** |
| 私有仓库 | `ccczzzh/CoupleJudge`；默认维护分支 `main` |

### 本地启动（一般开发说明，非当前恢复指令）

**恢复阶段暂停常规启动操作；请先执行第 6 节的恢复门禁。**

在 PowerShell 中启动后端：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

另开窗口构建微信小程序：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

微信开发者工具打开 `frontend` 项目。**后端测试只能在独立隔离环境和已核对目标 DB 配置后运行**；绝不能对保留开发数据或生产数据库直接使用清库/迁移命令。已知历史完整后端测试结果为 **2026-10-28 的 223/223 OK**；它是当时的快照，不得称为 2026-11-28 最新完整回归。

## 5. API 功能概览（`/api/v1`）

| 方法 | 路径 | 功能 |
|---|---|---|
| POST | `/auth/wechat/login` | 微信登录 |
| POST | `/auth/logout` | 使当前会话失效 |
| GET | `/couples/me` | 获取当前绑定情侣信息 |
| GET / POST | `/decisions` | 历史列表 / 创建决策 |
| PATCH | `/decisions/{case_id}/proposal` | 本人提案 |
| GET / POST | `/decisions/{case_id}/recommendation` | 查询 / 首次生成建议 |
| GET / POST | `/decisions/{case_id}/outcome` | 查询 / 上报结果 |
| POST | `/decisions/{case_id}/outcome/confirmation` | 独立确认 / 异议 |
| POST | `/decisions/{case_id}/outcome/revision` | 版本化修订 |
| GET | `/decisions/{case_id}/outcome/reviews` | 评价 / 聚合确认状态 |
| POST | `/decisions/{case_id}/outcome/feedback` | 本人私密反馈 |
| GET | `/couples/{couple_id}/love-bank` | 爱情银行 |

**上表是历史现有 API 摘要，不包含尚未注册的 G01 Draft API 或实验 Guard。** 具体接口以对应分支的实际源码与 OpenAPI 为准。

## 6. 下一次开发从哪里继续（2026-11-29）

**第一项：RECOVERY-R1.2-D6.1-A-R2。** 先阅读最新 Handover 与主 TODO，只读核对 Docker context、源数据库身份及 F 盘，检查 R2 的五项预期产物。

- 已有 R2 最终报告：检查状态和哈希，不重复运行。
- 已有部分产物或失败报告：保留全部文件，进行针对性断点检查，不覆盖。
- 五项均缺失：完成实际 mysqldump 8.0.46 完整参数预检后执行已准备的七步脚本；不重复 D1，不把 0 字节历史失败文件当备份。
- A-R2 通过后才进入 D6.1-B，独立容器、卷及网络实际恢复并验证业务 Schema、配置和账户权限；不直接覆盖 mysql 系统表。
- D6.2–D7、R1.3 及业务写入仍未授权。

**现阶段不要停止/重启 Docker Desktop 或任何旧数据库容器，不执行迁移、容器替换或密码轮换。** 详细命令、验收边界与证据见 [2026-11-28 EOD Handover](./docs/BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md)。

## 7. 文档、开发规范与历史归档

- **[BTWN 文档总索引](./docs/INDEX.md)**：产品范围、V1.0 发行门禁、开发规范、技术资料与历史归档的统一导航。
- [整个程序范围政策](./docs/product/BTWN_PROGRAM_SCOPE_POLICY.md) · [V1.0 发行范围与 GO/NO-GO 清单](./docs/product/BTWN_V1_0_RELEASE_SCOPE.md)。

- [Lessons Learned 报错与经验台账](./docs/LESSONS_LEARNED.md)：每次报错及时登记，修复后补根因、修复方式、实际复测证据及预防措施。 

- [主 TODOLIST](./TODOLIST.md) · [2026-11-28 历史 Handover](./docs/BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md) · [GO/NO-GO 矩阵](./docs/BTWN_G01_B54_Go_NoGo_Matrix_20261121.md) · [持久化 MySQL 设计 v1.1](./docs/BTWN_Recovery_R1_Persistent_MySQL_Design_v1.1.md)。
- [CJ-STD-001 开发文件与日终规范](./docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)：唯一主 TODO、每日 Handover 与原文归档、经审核 Git checkpoint、独立备份及实际恢复验证。
- [可复用资产库](https://github.com/ccczzzh/Reusable-tools-and-code-files)：RA-001–036 为候选记录，按 RDC-STD-001/002/003 查重、脱敏、独立测试后收录；尚未全部审核或上传。
- [历史 Handover](./archive/handover/README.md) · [历史 TODO](./archive/todolist/README.md) · [README 归档](./archive/readme/README.md) · [本次更新前中文原文](./archive/readme/README_2026-11-28_pre-recovery-EOD-refresh.md) · [英文原文](./archive/readme/README.en_2026-11-28_pre-recovery-EOD-refresh.md)。
- **安全线：** 不自动修改 Review、业务候选、生产数据库或旧容器；不解除 `0009` 迁移保护、不启用未批准的 G01 Draft 路由；不上传凭据、Token、私密数据、SQL 或敏感日志；不自动部署或发布。

**截至 2026-11-28：`D6_1_A_R2_PREPARED_NOT_VERIFIED | DAILY_CLOSEOUT_INCOMPLETE | R1_2_FORMAL_GATE_BLOCKED | G02_S2_P0_OPEN | F5C2_READ_TIMING_RISK_OPEN | V1_NO_GO`。**


## Windows + Docker 日常操作

- [Windows + Docker Daily Operating Procedure](./docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md)：Windows 开发前检查、Docker Desktop 启动边界、开发期间安全规则、Windows 关机/重启停止条件，以及重启后的只读核验。
- [CJ-STD-001 Development File Storage Standard](./docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)：该操作手册所遵循的正式开发标准。若两者或最新 Handover 存在冲突，以最严格、最新的已批准限制为准。

**重要：** 当前数据库备份/恢复风险和受保护 Docker 资源的限制不会因本操作手册发布而解除。执行前必须读取 [主 TODO](./TODOLIST.md)、[2026-12-01 历史 Daily Handover](./docs/BTWN_V1_0_Daily_Handover_2026-12-01_EOD.md) 、[Lessons Learned](./docs/LESSONS_LEARNED.md) 和 [Baseline Registry](./docs/BASELINE_REGISTRY.json)。


## AI coding assistants — mandatory project rules

Any AI assistant or coding agent working on this repository (including ChatGPT/Codex, Claude Code, Gemini, Cursor and GitHub Copilot) must follow the repository-wide [AGENTS.md](./AGENTS.md) before making changes. Tool-specific instruction entry points are also provided:

- [AGENTS.md — canonical rules for all AI tools](./AGENTS.md)
- [Claude Code](./CLAUDE.md)
- [Gemini](./GEMINI.md)
- [GitHub Copilot](./.github/copilot-instructions.md)
- [Cursor](./.cursor/rules/couplejudge.mdc)

These entry points require the AI to read the current [main TODO](./TODOLIST.md), newest committed [Daily Handover](./docs/), [Lessons Learned](./docs/LESSONS_LEARNED.md), [Baseline Registry](./docs/BASELINE_REGISTRY.json), [CJ-STD-001](./docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md), [Windows + Docker procedure](./docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md), [whole-program scope](./docs/product/BTWN_PROGRAM_SCOPE_POLICY.md) and [V1.0 release scope](./docs/product/BTWN_V1_0_RELEASE_SCOPE.md), plus task-specific technical documents.

**Important limitation:** repository instruction files improve automatic discovery but cannot force every third-party AI product or custom agent to load them. If an AI tool does not automatically read repository instructions, explicitly ask it to read the root AGENTS.md and all mandatory linked documents before it inspects, edits, runs or deploys anything.

For work across AI accounts, devices and separate conversations/workspaces, follow the [Multi-Account AI Collaboration Policy](./docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md) for the Owner-selected central team roles and single-writer coordination. GitHub is the canonical shared project workspace, not chat memory. The [Secure Development & Privacy Engineering Priority Policy](./docs/security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md) and [security/privacy task breakdown](./docs/security-privacy/SECURITY_PRIVACY_TASK_BREAKDOWN.md) govern applicable approved security work; use the main TODO for current status. The [BTWN V1.0 P0/P1/P2 Priority Classification Register](./docs/security-privacy/BTWN_V1_0_PRIORITY_CLASSIFICATION_REGISTER.md) provides the consolidated Chinese task classification.


**2026-12-14 EOD:** [Daily Handover](./docs/BTWN_V1_0_Daily_Handover_2026-12-14_EOD.md) — G02 remains BLOCKED; d56 source review PASS_SCOPED, exact transition review/approval pending; V1 NO-GO.

**Current development entry:** [Project Control Center](./PROJECT_CONTROL_CENTER.md), [main TODO](./TODOLIST.md) and the [handover directory](./docs/) (select the newest committed dated file, then check later TODO evidence). The [2026-12-05 EOD handover](./docs/BTWN_V1_0_Daily_Handover_2026-12-05_EOD.md) is historical evidence only. No release or shutdown authorization is implied.

**任务清单分工（2026-12-12）：** [主 TODO](./TODOLIST.md) 仅维护 P0；[延迟开发内容](./DEFERRED_DEVELOPMENT.md) 统一维护非 P0 事项，未经适用授权不得恢复实施。


### 项目开发历史 / Development chronology

[全项目开发历程与后续实施路线](docs/BTWN_PROJECT_DEVELOPMENT_CHRONOLOGY.md) — 历史证据与后续路线导航，按 AGENTS.md §7 同步维护；当前状态以 TODOLIST.md 为准。
