# BTWN V1.0 — P0 / P1 / P2 优先级分类登记表

**Document ID:** BTWN-PRI-REG-001  
**Version:** 1.0  
**Date:** 2026-12-08 (Europe/London)  
**Status:** Owner-requested classification register  
**Applies to:** CoupleJudge / BTWN V1.0  
**Parent policy:** [CJ-SEC-DEV-001 — Secure Development & Privacy Engineering Priority Policy](SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md)  
**Task breakdown:** [CJ-SEC-DEV-002 — Security & Privacy Engineering Task Breakdown](SECURITY_PRIVACY_TASK_BREAKDOWN.md)

> 本文件将此前周度进度复核中识别的未完成事项和风险，按仓库已批准的 P0/P1/P2 规则进行归类。它是分类导航和执行范围登记，不取代主 TODO、产品发行范围、技术设计或测试证据。

## 1. 权威规则与状态管理

优先级必须遵守 [CJ-SEC-DEV-001](SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md)：

- **P0 — Required:** 属于已批准 V1.0 MUST、已识别的发布阻塞安全/隐私缺陷，或防止重大未授权访问、数据泄露、身份伪造、数据损坏及不可恢复数据丢失所需的最低控制；适用时必须在 V1.0 发布前实现并验证。
- **P1 — Owner approval required:** AI 和开发人员可以分析、估算和提出建议，但未获得 Owner 对具体条目的明确批准前，不得编码、原型开发、增加依赖或建设基础设施。
- **P2 — Do not develop:** 当前 V1.0 范围内禁止实现、脚手架、原型、增加依赖或投入开发/测试资源；除非 Owner 明确修改分类。

**状态与优先级必须分开：** P0 不代表已完成。每项当前实施状态、测试结果和发布门禁，以 [根目录 TODOLIST.md](../../TODOLIST.md)、精确代码、当前测试输出及固定发布候选证据为准。本登记表不创建新的完成声明，也不授权数据库、Docker、部署或生产操作。

### 1.1 状态判定

- `IMPLEMENTED` 不自动等于发布验收通过。
- `PARTIAL` 表示有部分实现或测试，但验收范围未闭合。
- `NOT IMPLEMENTED` 表示当前证据明确指出尚未实现/集成。
- `NOT VERIFIED` 表示证据不足；必须作为开放项处理。
- `BLOCKED` 表示前置条件或未解决风险阻止安全推进。
- `PASS — SCOPED` 仅限明确记载的测试范围，不可扩大解释为真实设备或生产通过。

本文件中的状态列是此前周报整理时的**管理快照**，不是对 2026-12-08 当前 main 全部源码、测试和生产环境重新审计的结论。若与最新 TODO 冲突，以 TODO 和更近的固定证据为准；不要依据本文件旧状态覆盖新失败或未验证结果。

## 2. P0 — V1.0 必须完成并验证

以下条目按工作主题归并。编号用于跨文档沟通；不得将一个编号的局部 PASS 推广为整个父工作包完成。

| ID | 任务 / 验收目标 | 对应规范 | 快照状态 / 注意事项 |
|---|---|---|---|
| P0-01 | 真实微信登录码由服务端验证，并绑定可信 Provider 身份 | SEC-01.1 | 未完成；须有真实凭证链证据 |
| P0-02 | 客户端不得自报 user_id、openid、role、couple membership 或 ownership 作为身份凭证 | SEC-01.2 | 需要完整端到端验证 |
| P0-03 | AppSecret、session_key、登录码及 Provider 凭据仅在受保护服务端处理 | SEC-01.3 | 需要重新验证部署与日志边界 |
| P0-04 | 服务端签发安全 Session；验证有效性、过期、注销及撤销 | SEC-01.4–01.5 | 未完成 / 需要真实链路验收 |
| P0-05 | 每个受保护 API 都执行服务端认证；认证失败必须 fail closed | SEC-01.6–01.7 | 未完成；需覆盖所有受保护路由 |
| P0-06 | 建立 V1.0 受保护端点清单及对象权限规则 | SEC-02.1 | 需要重新验证清单完整性 |
| P0-07 | 每次读写均验证当前用户对目标对象的所有权和访问权 | SEC-02.2–02.3 | 未完成 |
| P0-08 | 跨 Couple / 跨用户资源隔离，拒绝 IDOR 和伪造对象 ID | SEC-02.4–02.7 | 未完成；真实双账号负向证据缺失 |
| P0-09 | 私人提案、理由、偏好、限制条件和反馈的字段级读写隔离 | SEC-03.1–03.4 | 未完成 |
| P0-10 | 日志、异常、分析和测试报告不得泄露私人内容或 Token | SEC-03.5 | 需要重新验证 |
| P0-11 | 使用两个独立账号验证私人字段允许/拒绝访问矩阵 | SEC-03.6 | 未完成；不能以 Mock 替代 |
| P0-12 | 实现经批准的用户主动解绑状态转换（G01） | SEC-04.1 | 未完成 / 正式集成待验收 |
| P0-13 | 解绑提交后立即撤销旧 couple_id / case_id 的共享资源访问 | SEC-04.2 | 未完成 |
| P0-14 | PAUSED 状态按批准政策只读访问允许的历史，禁止写入及越权私人反馈访问 | SEC-04.3 | 未完成 |
| P0-15 | UNLINKED 状态拒绝旧共享资源直接访问，包括已知 UUID 和历史 Session | SEC-04.4 | 未完成 |
| P0-16 | 重新绑定不得继承前一关系的数据、缓存或历史资源权限 | SEC-04.5–04.7 | 未完成 |
| P0-17 | 解绑与读写、重复请求、暂停/重绑并发竞争测试 | SEC-04.8 | 未完成 |
| P0-18 | 关闭已识别 F5C2 / ASGI 响应时序、请求状态隔离及授权边界风险 | SEC-05.1–05.3 | BLOCKED；PR75 等候项不得误认为已关闭此项 |
| P0-19 | 关系状态变更使用必要事务/约束/锁，避免并发状态不一致 | SEC-05.4 | 需要真实数据库集成验证 |
| P0-20 | 核心流程重复提交、重试、超时/响应丢失及并发写入具备一致、幂等结果 | SEC-05.5；Release §12 | 部分完成；合成测试不等于完整业务集成 |
| P0-21 | 输入 Schema、SQL 注入、Mass Assignment 和安全错误处理 | SEC-06.1–06.4 | 需要按所有相关 API 重新验证 |
| P0-22 | Secrets 安全、最小权限、基本滥用限流及已知严重依赖漏洞处理 | SEC-06.5、06.8–06.9 | 需要重新验证 |
| P0-23 | 生产 HTTPS、有效请求域名配置及数据库网络/访问限制 | SEC-06.6–06.7；Release §12 | 未完成生产等效验收 |
| P0-24 | V1.0 数据目录、数据最小化、伙伴隐私边界及准确隐私披露 | PRI-01.1–01.4 | 部分完成；须与实际代码/API/Schema 对齐 |
| P0-25 | 适用的同意记录及冻结范围内 18+ 入口要求 | PRI-01.5–01.6 | 条件适用；按已批准产品范围和法律依据判断 |
| P0-26 | 账户关闭/注销、身份核验和可执行处理流程（G02） | PRI-02.1–02.2 | 未完成 |
| P0-27 | 用户个人数据访问/导出（G03），并实施字段级隔离 | PRI-02.3 | 未完成 |
| P0-28 | 删除/匿名化、共同记录权利冲突、留存计划及备份到期生命周期（G04/G05） | PRI-02.4–02.8 | 未完成 |
| P0-29 | 安全日志、访问控制、保留期限、备份保护及敏感信息排除 | PRI-03.1–03.4 | 需要重新验证 |
| P0-30 | 正式数据库迁移、版本化 Schema、独立备份恢复、应用/数据库回滚、基本监控及发布运行准备 | QA-01.6、QA-01.8、PRI-03.5–03.7、Release §12 | 未完成；迁移/备份/恢复分别验收，不可合并为一个笼统 PASS |
| P0-31 | 真实双微信账号完整业务 E2E，覆盖登录、邀请/绑定、决策、私人提案、结果确认、解绑和 Session 生命周期 | QA-01.7 | 未完成；历史双设备测试不等于当前完整发布验收 |
| P0-32 | 认证/授权、私人字段、解绑/重绑、并发/幂等、数据生命周期回归测试 | QA-01.1–01.5 | 部分完成；按冻结 V1.0 流程逐项核验 |
| P0-33 | 精确发布候选的 Commit/Build/Config、测试范围、失败/跳过项和限制记录 | QA-02.1 | 部分完成；PR75 局部证据不可代替整体 RC |
| P0-34 | 关键安全/隐私变更独立审查，修复发布阻塞漏洞并对精确候选复测 | QA-02.2–02.3 | 部分完成；PR75 当前审查状态以 TODO 和 PR 最新评论为准 |
| P0-35 | V1.0 生产部署与平台上线门禁：稳定持久化服务/数据库、HTTPS、适用的备案/合法域名及微信平台审核 | Release Scope / Release §12 | 未完成；备案要求须按实际部署方式确认适用性 |
| P0-36 | 回滚/灾难恢复操作流程及独立恢复演练 | PRI-03.5–03.6；Release §12 | 未完成；不得用备份文件存在代替恢复验证 |
| P0-37 | 真实用户内测、缺陷处理、最终发布候选冻结和 GO/NO-GO 验收 | V1.0 Release Scope | 未完成；真实用户验收是发布门禁，不是安全任务 breakdown 中的单一 SEC 子任务 |

**P0 重要说明：**

1. P0-30 将数据库迁移、备份、恢复和监控放在同一发布准备主题中便于管理，但它们必须分别保留独立验收证据。
2. P0-35 的备案、合法域名和微信审核按实际部署形态及平台适用要求执行；不能把不适用的手续错误地当作产品技术任务。
3. P0-37 的真实用户内测/最终 GO 门禁来自 V1.0 Release Scope，不是新增安全/隐私开发范围。
4. 本登记表没有授权任何数据库恢复、Docker 资源变更、生产部署、微信平台提交或真实用户数据操作。

## 3. P1 — 必须获得 Owner 单项批准

以下项目不是当前默认 V1.0 最低发布要求。未取得 Owner 对**具体条目和范围**的明确批准前，不得实施。

| ID | 事项 | 对应规范 | 当前处理 |
|---|---|---|---|
| P1-01 | 高级设备/Session 管理中心、多设备清单和逐设备远程注销 | SEC-01.8 | OWNER APPROVAL REQUIRED |
| P1-02 | 独立通用 Policy Engine / 复杂 ABAC 框架 | SEC-02.8 | OWNER APPROVAL REQUIRED |
| P1-03 | 超出基线平台/数据库/备份保护的应用字段级加密 | SEC-03.7 | OWNER APPROVAL REQUIRED |
| P1-04 | 超出批准解绑政策范围的高级关系历史管理 UI | SEC-04.9 | OWNER APPROVAL REQUIRED |
| P1-05 | 大规模负载、长时间 Soak 和容量基准测试 | SEC-05.6 / QA-02.5 | OWNER APPROVAL REQUIRED |
| P1-06 | 扩展静态分析、依赖扫描平台或 CI Dashboard | SEC-06.10 | OWNER APPROVAL REQUIRED |
| P1-07 | 高级 WAF / Bot Management 订阅 | SEC-06.11 | OWNER APPROVAL REQUIRED |
| P1-08 | 超出必要用户权利流程的高级 Privacy Dashboard | PRI-01.8 | OWNER APPROVAL REQUIRED |
| P1-09 | 额外导出格式、定时/周期性导出 | PRI-02.9 | OWNER APPROVAL REQUIRED |
| P1-10 | Crypto-shredding / 每记录独立密钥销毁架构 | PRI-02.10 | OWNER APPROVAL REQUIRED |
| P1-11 | 高级安全仪表盘、告警关联和集中式日志分析 | PRI-03.9 | OWNER APPROVAL REQUIRED |
| P1-12 | 超出最低发布范围的 DAST、Fuzzing、第三方渗透测试 | QA-02.4 | OWNER APPROVAL REQUIRED |

**P1 升级规则：** 如果 P1 检查发现具体、可利用且影响 V1.0 的漏洞，漏洞修复和必要验证应按已批准政策重新评估为 P0；这不代表可以自动批准整个 P1 工具或平台建设。

## 4. P2 — V1.0 禁止开发

除非 Owner 明确在相关项目文件中修改分类，否则不得实施、搭建原型、预留脚手架或增加依赖。

| ID | 排除事项 | 对应规范 |
|---|---|---|
| P2-01 | 无实测需求的微服务架构 | SEC-06.12 |
| P2-02 | Kubernetes 集群 | SEC-06.12 |
| P2-03 | Service Mesh | SEC-06.12 |
| P2-04 | 无明确需求的多区域编排/部署 | SEC-06.12 |
| P2-05 | 企业级 SIEM / SOC | PRI-03.8 |
| P2-06 | 24/7 专业安全运营中心 | PRI-03.8 |
| P2-07 | 无明确密钥管理需求的 HSM/专用密码硬件 | SEC-DEV-001 §6 |
| P2-08 | 改变当前服务端决策工作流的全面 E2EE 重构 | SEC-03.8 |
| P2-09 | 无威胁依据的所有数据库字段逐字段加密 | SEC-DEV-001 §6 |
| P2-10 | 推测性规模需求下的 Kafka / Elasticsearch | SEC-DEV-001 §6 |
| P2-11 | 推测性规模需求下的 Redis 集群/独立数据仓库 | SEC-DEV-001 §6 |
| P2-12 | 自建 AI 安全/隐私分析平台 | SEC-DEV-001 §6 |
| P2-13 | 无明确威胁依据、重复微信身份模型的自定义用户 MFA | SEC-01.9 |
| P2-14 | 行为追踪、点击流画像及情侣关系评分 | PRI-01.7 |
| P2-15 | 解绑时自动删除全部共同记录 | SEC-04.10 |
| P2-16 | 无具体要求的企业级认证和合规工具链 | QA-02.6 / SEC-DEV-001 §6 |
| P2-17 | 无测量需求的企业级分布式安全/基础设施扩展及重复性平台建设 | SEC-DEV-001 §6 |

P2 排除不取消基本控制：HTTPS、安全 Session、数据库访问限制、受保护备份、最小化日志及用户数据权利仍按适用 P0 要求执行。

## 5. 与现有 GitHub 文件的关系

| 文件 | 权责 |
|---|---|
| [Secure Development & Privacy Engineering Priority Policy](SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md) | P0/P1/P2 的最高层安全隐私优先级规则 |
| [Security & Privacy Engineering Task Breakdown](SECURITY_PRIVACY_TASK_BREAKDOWN.md) | 具体 SEC/PRI/QA 子任务、验收标准和历史实施状态快照 |
| [V1.0 Release Scope](../product/BTWN_V1_0_RELEASE_SCOPE.md) | 产品 MUST/SHOULD/OPTIONAL/OUT OF SCOPE 和最终发布门禁 |
| [Main TODO](../../TODOLIST.md) | 唯一当前任务状态、阻塞项和证据入口 |
| [Documentation Index](../INDEX.md) | 仓库文档导航 |
| [Latest Daily Handover](../BTWN_V1_0_Daily_Handover_2026-12-05_EOD.md) | 最近交接快照；更新状态时应选择 main 上日期最新的已提交交接 |

## 6. 开发和复核执行规则

1. 开始任务前读取 [AGENTS.md](../../AGENTS.md)、最新 [Main TODO](../../TODOLIST.md)、最新 Handover、[Lessons Learned](../LESSONS_LEARNED.md)、[Baseline Registry](../BASELINE_REGISTRY.json)、[CJ-STD-001](../standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)、[V1.0 Release Scope](../product/BTWN_V1_0_RELEASE_SCOPE.md) 及相关技术设计。
2. 先查当前代码、测试和证据，避免重复开发或重复执行已经有效的测试。
3. P0 按已批准范围优先处理；被阻塞时转向其他独立 P0，不以 P1/P2 填补。
4. P1 停止在分析/提案阶段，等待 Owner 对精确项目批准。
5. P2 不开发。
6. 每次周度复核分别记录 Priority、Implementation Status、Verification Status、精确 Commit/PR、测试范围和 Evidence URL。
7. 只有精确发布候选上的必要验收证据齐全，才可关闭适用 P0；代码存在、文档声明、Mock 测试、合成测试和历史 PASS 不自动等于真实设备或生产验收。
8. 当适用 P0 和其他 MUST 门禁全部完成后，停止常规开发并进入最终验收；不得自动开始 P1。

---

**Owner direction:** P0 first; ask before any P1 implementation; do not develop P2.  
**Document role:** Priority classification register only; Main TODO remains the single source of truth for current status.

## 7. 新增任务与额外 Step 的醒目标记规范

为避免后续审查、开发交接和多 AI 协作时把新增工作误认为原有范围，**从本节生效后，凡在本登记表中新增任务、补充 Step 或调整既有任务范围，必须在对应条目开头使用玫红色符号和粗体标签，并明确标出优先级。**

GitHub Markdown 对文字颜色的渲染支持不完全统一，因此采用稳定可见的玫红色心形符号（🩷）配合粗体标签；不得只依赖可能被 GitHub 过滤的 HTML 颜色样式。

### 7.1 统一标签格式

- 🩷 **[NEW · P0]** — 新增的 P0 任务；属于 V1.0 必须完成并验证的范围。
- 🩷 **[NEW · P1]** — 新增的 P1 候选事项；必须等待 Owner 对该具体事项明确批准。
- 🩷 **[NEW · P2]** — 新增的 P2 排除事项；当前 V1.0 禁止开发。
- 🩷 **[EXTRA STEP · P0]** — 在既有 P0 任务下新增的执行步骤或验收步骤。
- 🩷 **[EXTRA STEP · P1]** — 在既有 P1 事项下新增的分析/提案步骤；不得借此开始实施。
- 🩷 **[EXTRA STEP · P2]** — 对 P2 排除事项新增的说明步骤；不得形成开发工作。
- 🩷 **[UPDATED · P0/P1/P2]** — 对既有条目的范围、验收标准或分级作出实质性修改；必须说明修改原因，不得静默覆盖旧要求。

### 7.2 使用要求

1. 新增独立任务时，必须分配新的唯一 ID，并在任务名称前添加对应的 `🩷 **[NEW · P等级]**` 标签。
2. 为现有任务增加子步骤时，保留父任务 ID，并给新增子步骤添加 `🩷 **[EXTRA STEP · P等级]**`；子步骤应有可追踪编号，例如 `P0-08-S1`。
3. 调整现有任务的验收范围或优先级时，添加 `🩷 **[UPDATED · P等级]**`，并记录变更原因、日期及 Owner 决策依据（如适用）。
4. 每个新增或额外步骤必须明确写出：**所属父任务/新 ID、优先级、具体动作、可验证的完成标准、所需证据及当前状态**。不得只写“完成安全检查”等不可验证描述。
5. 新增标签只表示该条目是本次新增/变更，不代表任务已经批准、已经实施或已经通过验收。尤其是 P1 仍需 Owner 单项批准，P2 仍禁止开发。
6. 后续更新本登记表时，新增/变更条目必须保留上述标签；不得为了排版整洁而移除。既有未变更条目不需要追溯添加标签。
7. 如果新增步骤导致原任务分级变化，必须同时更新父任务分级及相关政策/任务分解文件，并记录依据；不得仅通过子步骤标签绕过 P1/P2 管控。

### 7.3 条目示例（格式示范，不代表新增真实任务）

| ID | 任务 / 验收目标 | 分级 / 变更标记 | 状态 |
|---|---|---|---|
| P0-08-S1 | 🩷 **[EXTRA STEP · P0]** 使用两个独立账号验证对方资源 ID 的拒绝访问结果 | P0 | NOT VERIFIED |
| P0-38 | 🩷 **[NEW · P0]** 新增任务示例：描述明确的安全控制及可复现验收标准 | P0 | NOT STARTED |
| P1-13 | 🩷 **[NEW · P1]** 新增事项示例：仅分析并提交方案，等待 Owner 单项批准 | P1 | OWNER APPROVAL REQUIRED |

> 示例仅说明标签、编号和状态的写法，不构成实际任务、批准或当前项目状态声明。
