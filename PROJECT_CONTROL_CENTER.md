# BTWN / CoupleJudge — Project Control Center

> **唯一中央开发执行入口 / Single Project Execution Gateway**  
> 仓库：`ccczzzh/CoupleJudge` · 默认分支：`main`  
> 本文件负责告诉所有 AI、开发人员、测试人员和独立审查员：先看什么、按任务类型再看什么、每份文件的权责是什么，以及如何避免重复工作。

## 0. 使用规则：先读本文件，再按任务路由

1. 每次开始新任务、接手交接、执行测试、审查 PR 或开展发布工作，首先读取本文件的最新 `main` 版本。
2. 随后必须读取 [AGENTS.md — 强制 AI/开发总规则](AGENTS.md)。本文件是**中央导航与路由目录**，AGENTS.md 是**强制执行规则**；本文件不取代它。
3. 按第 4 节的任务路由，只读取与当前任务有关的权威文件；如果规则要求完整读取，则不得跳过。
4. 执行前检查 [TODOLIST.md](TODOLIST.md)、最新 Daily Handover、[LESSONS_LEARNED.md](docs/LESSONS_LEARNED.md) 和 [BASELINE_REGISTRY.json](docs/BASELINE_REGISTRY.json)，确认当前状态、已知失败、禁止事项和精确基线。
5. 如果链接目标不存在、内容过期、来源冲突或无法验证，明确报告缺口并停止依赖该信息的正常实施；不得自行编造替代规则。
6. 完成任务后，按 AGENTS.md 和对应标准更新权威文件及交接记录；不得只更新本中央导航文件来代替真实状态记录。
   - 每次实质开发、测试、修复、审核、合并或发行决定完成时，按 AGENTS.md §7 同步更新[项目开发历史档案](docs/BTWN_PROJECT_DEVELOPMENT_CHRONOLOGY.md)，作为现有收尾步骤的一部分；TODO 仍是当前 P0 状态唯一权威来源。
7. **读取过程中或执行过程中一旦发现权威信息有变化，必须及时同步更新对应文件**（例如新经验写入 Lessons Learned、任务状态变化写入 TODO、基线变化写入 Baseline Registry）；不得只在聊天中提及或留待下次处理。若当前任务明确限定为只读、没有写入授权或缺少必要证据，则不得越权修改，应在交付报告中列出待更新文件、建议内容和阻塞原因。

**最小读取原则：** 本文件提供一站式入口，但不意味着所有任务只需读一个文件。执行数据库恢复、安全审查、部署或发布时，必须继续读取相应的具体规范、任务条款和证据。

### 0.1 Owner 简短指令与三阶段执行

Owner 发出“读取 GitHub 中央文件”“读取中央文件，继续开发”“继续开发”或等效指令时，从本文件最新已提交的 main 开始，按 [AGENTS.md](AGENTS.md) 和 [CJ-STD-001](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)（尤其 §6.1、§9–11）执行当前已授权工作，而非只读后汇报。明确要求只读、进度查询、独立审查或指定范围时，遵守该限定及角色边界。此触发是对现有授权的执行指令，不是新增任务、操作权限、审批、自动后台运行或发布授权。

- **PREPARE / 准备：** 合并 §3、§4、§5 的必要检查；确认当前 P0、范围、验收、停止条件、任务认领、实际源码/依赖、分支/PR、证据和基线。每次开发主动检索公共资产索引与相似错误，而不只是打开链接。
- **EXECUTE / 执行：** 依 AGENTS §6 复用现有成果，最小完整改动，必要增量测试；保留失败、根因及所有适用强制门禁。
- **COMPLETE / 完成：** 依 §8 更新实际受影响的既有记录，核验远程内容及链接；按 CJ-STD-001 §6.1 自动推进下一项无阻塞且已授权的 P0。全部 P0 完成即最终验收，停止正常开发。独立审查、合并、运行、数据、部署、发布等需另行授权的事项仍按现行规则停止等待。

合并检查并复用仍有效的证据；不因进入新聊天而重复实施，不新增专用管理文件、治理 Batch 或为效率规则再创建治理项目。无法读取必要来源、权限不清、实际风险或必要门禁未通过时，仅暂停受影响工作；独立已授权 P0 仅在现行限制允许时继续。

## 1. 权威文件与职责边界

| 文件 / 入口 | 唯一职责 / 权威范围 | 不负责什么 |
|---|---|---|
| [AGENTS.md](AGENTS.md) | 所有 AI/开发人员必须遵守的执行规则、预检、权限和安全边界 | 不记录当前任务完成状态 |
| [TODOLIST.md](TODOLIST.md) | **当前 P0 开发状态唯一事实来源**：任务、状态、阻塞、证据和下一步 | 不替代技术规范或发布范围 |
| [剩余发行工时估算](RELEASE_EFFORT_ESTIMATE.md) | 唯一工时预测入口；与 TODO 同步读取，实质开发进展/验收/阻塞变化时及时更新并报告 | 仅估算，不替代 TODO 或授权；与现有同步合并，保留固定运行基线 |
| [延迟开发内容](DEFERRED_DEVELOPMENT.md) | 非 P0 事项唯一维护清单：P1 延期、P2 禁止、后续版本及待分级事项 | 不自动授权开发，不在主 TODO 引用 |
| [最新 Daily Handover](docs/) | 最近一次交接时的状态、限制、精确基线和下一步；必须选择 main 上日期最新的已提交文件 | 旧交接不覆盖新 TODO/证据 |
| [LESSONS_LEARNED.md](docs/LESSONS_LEARNED.md) | 错误、根因、修复、复测和防止重复犯错的记录 | 不作为当前任务状态总表 |
| [BASELINE_REGISTRY.json](docs/BASELINE_REGISTRY.json) | 环境、代码、工具、资源等基线身份与固定版本登记 | 登记不代表现场实时验证或操作授权 |
| [CJ-STD-001 文件存储与开发标准](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) | 文件/脚本/evidence 保存、命名、校验、交付和变更控制 | 不决定产品范围 |
| [Windows + Docker 日常操作规程](docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md) | Windows、Docker、容器和相关数据库操作安全 | 不授予具体资源操作权限 |
| [V1.0 Release Scope](docs/product/BTWN_V1_0_RELEASE_SCOPE.md) | V1.0 产品范围、MUST/可延后/排除项和 GO/NO-GO 门禁 | 不证明实现或测试已通过 |
| [Whole-Program Scope Policy](docs/product/BTWN_PROGRAM_SCOPE_POLICY.md) | 全项目范围和长期范围边界 | 不替代当前 V1.0 Release Scope |
| [安全隐私优先级政策](docs/security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md) | 安全/隐私 P0、P1、P2 的政策定义和授权边界 | 不记录每项当前状态 |
| [安全隐私任务分解](docs/security-privacy/SECURITY_PRIVACY_TASK_BREAKDOWN.md) | SEC/PRI/QA 安全隐私子任务与验收细节 | 不替代 TODO 状态 |
| [V1.0 P0/P1/P2 分类登记表](docs/security-privacy/BTWN_V1_0_PRIORITY_CLASSIFICATION_REGISTER.md) | 任务分级目录、新增任务标签、额外 Step 和强制分级流程 | 不自动批准任务或改变状态 |
| [Multi-Account AI Collaboration Policy](docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md) | 多账号/多设备/多 AI 协作、角色、claim、单一写入者和交接 | 不替代 Owner 对范围/风险的批准 |
| [Documentation Index](docs/INDEX.md) | 全仓库文档分类索引 | 不替代本中央入口和各文件权责 |
| [Reusable README](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/README.md) · [资产 INDEX](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/INDEX.md) · [CONTRIBUTING / RDC-STD-001](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/CONTRIBUTING.md) · [STANDARD / RDC-STD-002](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/STANDARD.md) · [ADGF v1.0](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/categories/project-management/candidate/ADGF/v1.0/ADGF_v1.0_Workflow.md) · [RDC-STD-003](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/standards/TEST_RUNNER_STANDARD.md) | 公共开发规范、ADGF 与可复用资产的当前入口 | 不替代项目批准范围、资产适用性检查或独立验收 |

## 2. 任务状态、优先级和审批原则

- 当前 P0 任务状态只以 [TODOLIST.md](TODOLIST.md) 和对应精确证据为准；README、聊天记录、历史周报和旧 Handover 不得覆盖。
- P0/P1/P2 定义以 [安全隐私优先级政策](docs/security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md)、[分类登记表](docs/security-privacy/BTWN_V1_0_PRIORITY_CLASSIFICATION_REGISTER.md) 及已批准 Release Scope 为准。
- 发现新增任务时，先按分类登记表 §7.4 完成证据化分级；只将 P0 写入 TODO，其他事项写入延迟开发内容；未完成判断标记为 `UNCLASSIFIED — OWNER REVIEW REQUIRED`，不得开始实施。
- 新增任务/额外步骤/范围变更必须使用玫红色粗体标签：`🩷 **[NEW · P0/P1/P2]**`、`🩷 **[EXTRA STEP · P0/P1/P2]**` 或 `🩷 **[UPDATED · P等级]**`。
- P1 必须得到 Owner 对具体任务和范围的单项批准；P2 未经 Owner 正式改级不得开发；不得把 P1/P2 拆分伪装成 P0。
- 优先级不等于完成状态。代码存在、局部测试 PASS、Mock/合成测试 PASS、历史 PASS 均不得扩大解释为完整集成或生产验收。

## 3. 开始任何工作前的共同预检

以下是导航摘要，具体强制要求以 [AGENTS.md](AGENTS.md) 为准：

- [ ] 阅读本文件和 AGENTS.md。
- [ ] 阅读 [TODOLIST.md](TODOLIST.md)，确认当前任务、状态、阻塞和证据。
- [ ] 找出并阅读 docs/ 中日期最新且已提交的 Daily Handover。
- [ ] 阅读 [LESSONS_LEARNED.md](docs/LESSONS_LEARNED.md) 中相关开放记录，避免重复错误/重复测试。
- [ ] 阅读 [BASELINE_REGISTRY.json](docs/BASELINE_REGISTRY.json)，并对适用环境身份/版本进行现场核验。
- [ ] 阅读 [CJ-STD-001](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)；涉及 Windows/Docker/数据库时额外阅读 [操作规程](docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md)。
- [ ] 涉及产品功能时阅读 [Whole-Program Scope Policy](docs/product/BTWN_PROGRAM_SCOPE_POLICY.md) 和 [V1.0 Release Scope](docs/product/BTWN_V1_0_RELEASE_SCOPE.md)。
- [ ] 涉及多 AI/账号/设备/会话协作时阅读 [Multi-Account AI Collaboration Policy](docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md)。
- [ ] 涉及安全/隐私任务时阅读 [优先级政策](docs/security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md)、[任务分解](docs/security-privacy/SECURITY_PRIVACY_TASK_BREAKDOWN.md) 和 [分类登记表](docs/security-privacy/BTWN_V1_0_PRIORITY_CLASSIFICATION_REGISTER.md)。
- [ ] 读取 [Reusable README](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/README.md) · [资产 INDEX](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/INDEX.md) · [CONTRIBUTING / RDC-STD-001](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/CONTRIBUTING.md) · [STANDARD / RDC-STD-002](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/STANDARD.md) · [ADGF v1.0](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/categories/project-management/candidate/ADGF/v1.0/ADGF_v1.0_Workflow.md) · [RDC-STD-003](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/standards/TEST_RUNNER_STANDARD.md) 的当前有效内容；按 §5 主动查找可复用代码、工具、算法、测试及经验，检查来源、版本、许可、安全、兼容性和验收范围。ADGF v1.0 原件仍为候选；执行 Owner 已采用的原则和现行项目规范，不推定自动化已安装或运行验收通过。
- [ ] 识别权限边界：只读、文档修改、代码修改、测试执行、数据库/Docker/部署/外部副作用；未获明确授权不得扩大范围。

## 4. 按任务类型快速路由

| 当前任务 | 必须继续读取的文件 / 目录 |
|---|---|
| 新 AI / 新开发者接手项目 | [AGENTS.md](AGENTS.md)、[TODO](TODOLIST.md)、最新 [Handover](docs/)、[Lessons Learned](docs/LESSONS_LEARNED.md)、[Baseline Registry](docs/BASELINE_REGISTRY.json)、[Multi-Account Policy](docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md) |
| 新增需求 / 新增 Step / 优先级评估 | [Release Scope](docs/product/BTWN_V1_0_RELEASE_SCOPE.md)、[Program Scope Policy](docs/product/BTWN_PROGRAM_SCOPE_POLICY.md)、[Priority Policy](docs/security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md)、[Priority Register §7](docs/security-privacy/BTWN_V1_0_PRIORITY_CLASSIFICATION_REGISTER.md) |
| 前端 / 微信小程序功能 | [Release Scope](docs/product/BTWN_V1_0_RELEASE_SCOPE.md)、[Architecture](docs/architecture/)、[API/技术设计](docs/technical/)、[TODO](TODOLIST.md) 中对应任务和证据 |
| 后端 / API / 身份认证 / 授权 | [Architecture](docs/architecture/)、[API 设计](docs/technical/)、[安全隐私任务分解](docs/security-privacy/SECURITY_PRIVACY_TASK_BREAKDOWN.md)、对应测试/证据目录 |
| 数据库 / Schema / Migration | [Database](docs/database/)、[CJ-STD-001](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)、[Windows + Docker Procedure](docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md)、最新 Handover、Baseline Registry；先确认备份/恢复门禁与操作授权 |
| 安全 / 隐私 / IDOR / Session / 解绑重绑 | [Priority Policy](docs/security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md)、[Task Breakdown](docs/security-privacy/SECURITY_PRIVACY_TASK_BREAKDOWN.md)、[Priority Register](docs/security-privacy/BTWN_V1_0_PRIORITY_CLASSIFICATION_REGISTER.md)、[Release Scope](docs/product/BTWN_V1_0_RELEASE_SCOPE.md)、相关实现与测试证据 |
| QA / 测试 / 独立审查 / PR 审查 | [TODO](TODOLIST.md)、最新 Handover、[Lessons Learned](docs/LESSONS_LEARNED.md)、[CJ-STD-001](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)、相关测试方案/结果/PR 固定 Commit；严格区分测试层级 |
| Docker / Windows 本地运行 | [Windows + Docker Procedure](docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md)、[CJ-STD-001](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)、最新 Handover、Baseline Registry；只执行明确授权的资源操作 |
| 部署 / 服务器 / HTTPS / 微信平台审核 | [Deployment](docs/deployment/)、[Release Scope](docs/product/BTWN_V1_0_RELEASE_SCOPE.md)、安全/隐私任务分解、平台官方适用要求、TODO；部署/提交需单独授权 |
| 发布准备 / GO-NO-GO | [Release Scope](docs/product/BTWN_V1_0_RELEASE_SCOPE.md)、[TODO](TODOLIST.md)、最新 Handover、固定候选 Commit/Build/Config、全套验收证据及 [G01/B54 Go-NoGo Matrix](docs/BTWN_G01_B54_Go_NoGo_Matrix_20261121.md) |
| 文档维护 / 文件归档 | [CJ-STD-001](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)、[Documentation Index](docs/INDEX.md)、相关父文件和交叉链接；禁止创建孤立文档 |
| 多 AI 并行 / 跨账号协作 | [Multi-Account AI Collaboration Policy](docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md)、当前 claim/task 记录、AGENTS.md；遵守单一写入者和独立审查边界 |

## 5. 防止重复工作：必须先查的来源

每次开发任务开始或恢复、以及故障诊断/复测前，按相关性主动检索（只读审查按其范围适用）：

1. [LESSONS_LEARNED.md](docs/LESSONS_LEARNED.md)：相同/相似错误是否已有根因、修复、限制或禁止重试记录。
2. [TODOLIST.md](TODOLIST.md)：任务是否已完成、部分完成、阻塞、取消或等待证据。
3. 最新 [Daily Handover](docs/)：上一位执行者实际做到了哪一步、哪些资源仍在运行、哪些动作被禁止。
4. [BASELINE_REGISTRY.json](docs/BASELINE_REGISTRY.json)：是否存在精确 Commit、环境、容器、镜像、Volume、数据库或工具版本基线。
5. 相关 PR、Commit、测试报告、证据文件：核实范围、输入、输出、失败、跳过项和 SHA；不能只看总结。
6. 检查 [Multi-Account Policy](docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md) 及现有 claim/PR/任务认领、相关源码、调用关系、依赖与配置；确认单一写入者及无冲突。
7. [Reusable 资产 INDEX](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/INDEX.md)：按任务 ID、功能/模块、技术、平台和错误关键词检索，并打开命中资产实际内容/来源/验证证据。优先复用项目已有成果，其次经适用性核验的公共资产、平台原生功能/标准库及已装依赖，再考虑最小新代码。没有合适结果则简记原因；不可读取不等于无结果。
8. 测试证据只在需求、受影响源码/依赖/配置/环境、输入与验收条件仍适用且没有强制新测试时复用；仅验证变化和必需门禁，不能将历史或合成 PASS 扩大为当前实际验收。

**禁止：** 不查历史记录就重新跑同一脚本/测试；覆盖旧失败证据；把聊天摘要当成仓库事实；把“计划执行”写成“已执行”；没有新假设/新输入/修复依据时重复尝试。

## 6. 文件、证据与链接管理

- 新增文档必须进入 [docs/INDEX.md](docs/INDEX.md)，并从相关父文件链接；必要时在 README/AGENTS 增加入口。
- 保持一个事实来源：P0 状态只写 TODO；非 P0 状态只写延迟开发内容；交接只写 Handover；错误/防重复经验写 Lessons Learned；环境身份写 Baseline Registry；范围写 Release Scope；分级规则写 Priority Policy/Register。
- 新增或额外 Step 按 Priority Register §7 标记，并记录 ID、分级理由、验收标准、证据来源、状态及 Owner 审批要求。
- 同仓库使用相对链接；跨仓库使用完整 GitHub URL。现行规则指向有效入口，历史证据使用固定 Commit/Run ID；最新 Handover 通过目录识别日期最新且已提交文件，不以旧固定链接冒充当前。新增/修改链接回读验证目标仓库、路径、必要章节锚点及引用范围；需要时更新父级及返回入口。不要猜测路径或复用未经核验的链接。
- 不能只因本文件列出链接就声称已经阅读、验证或获准操作目标文件。

## 7. 冲突、授权与停止条件

1. 实际源码和当前可复现测试证据决定实现/测试事实。
2. TODO 决定当前任务状态；最新 Handover 补充最近运行状态和限制。
3. 已批准 Scope/Release 文件决定产品范围和发布门禁。
4. AGENTS.md、CJ-STD-001、Windows/Docker Procedure 和相关专项政策决定执行控制。
5. 冲突时采用当前最严格且已批准的要求；涉及安全、数据、范围、架构、发布或运行安全的歧义必须询问 Owner。
6. 聊天消息、AI 建议、历史文档和自动生成内容不自动构成授权。
7. 数据库写入/迁移/恢复、Docker 资源变更、凭据更改、数据删除、生产部署、发布和外部平台提交，必须有明确且具体的 Owner 授权。
8. 无法验证必要文件、基线、授权或前置门禁时，停止依赖该条件的操作并报告阻塞。

## 8. 结束工作时的同步要求

根据任务类型更新相应权威文件，不要把所有信息堆入本文件：

- 当前状态、阻塞、下一步和证据 → [TODOLIST.md](TODOLIST.md)
- 日终状态、资源状态、精确交接 → docs/ 中新的 dated Daily Handover
- 错误、根因、修复、预防和禁止重复操作 → [LESSONS_LEARNED.md](docs/LESSONS_LEARNED.md)
- 精确环境/代码/工具/资源基线 → [BASELINE_REGISTRY.json](docs/BASELINE_REGISTRY.json)
- 产品范围或发行门禁变更 → 对应 Scope/Release 文件
- 优先级/新增任务分类变更 → Priority Policy/Register
- 新增文档 → [docs/INDEX.md](docs/INDEX.md) 和相关父文件
- 需要跨 AI 协作的任务 → Multi-Account Policy 对应 claim/coordination 记录

### 8.1 持续同步规则：读取即检查，变化即更新

本规则适用于所有 AI、开发者、测试人员和审查人员；不仅适用于开发任务，也适用于接手、阅读、诊断、测试、审查和发布准备。

- **读取时检查更新：** 每次读取 TODO、Lessons Learned、Baseline Registry、Daily Handover、Scope、标准或其他权威文件时，检查本次工作是否发现其中的信息已变化、遗漏、过期或需要补充。
- **发现即分类：** 判断变化属于哪个事实来源，更新对应文件，不把所有变化集中写进 TODO 或本中央文件。
  - 新的可复用经验、错误、根因、修复、防复发措施、重复工作教训 → `docs/LESSONS_LEARNED.md`。
  - P0 任务开始、进展、完成、验收、阻塞、取消、状态纠正及下一步 → `TODOLIST.md`；非 P0 事项 → `DEFERRED_DEVELOPMENT.md`；完成状态必须有对应验收证据，不得仅凭口头声称或代码已提交标记完成。
  - 代码/环境/工具/容器/数据库/测试基线的精确身份或版本变化 → `docs/BASELINE_REGISTRY.json`，并附可核验依据。
  - 新的操作规则、开发标准、审批门禁或安全要求 → 对应标准/政策文件。
  - 产品范围、优先级或发布门禁变化 → 对应 Scope、Priority Register/Policy 或 Release 文件，并遵循 Owner 审批要求。
  - 新建/移动/重命名文档或链接变化 → 同步 `docs/INDEX.md`、相关父文件及必要的中央导航入口。
- **及时维护：** 能在当前任务权限内更新的，应在发现变化后或当前任务结束前完成，不得无故积压到下一轮；更新后回读验证内容、链接和 Commit。
- **禁止虚假状态：** 不得为了让 TODO 看起来完整而推断完成；不得将未验证的经验写成已证实根因；不确定的内容应标记为待核实，并记录来源、日期/Commit、责任人或验证条件。
- **尊重只读边界：** 如果任务明确要求只读审查、用户未授权文档写入、权限不足，或更新需要 Owner 决策，则不得修改文件。必须在交付报告中指出发现、目标权威文件、建议更新内容和未更新原因；不得把建议说成已经登记。
- **更新范围受控：** 不得借同步文档之名扩大开发范围、改变 P0/P1/P2、关闭任务、批准风险或修改 Release Gate。需要 Owner 决策的事项保持待批准状态。
- **完成后复核：** 检查相关文件之间是否一致；若 TODO、Lessons Learned、Handover、Baseline Registry 或政策文件之间存在冲突，明确报告并按第 7 节停止/升级处理。

## 9. 仓库导航

- [README — 项目主页](README.md)
- [AGENTS — 强制开发规则](AGENTS.md)
- [Documentation Index — 文档分类索引](docs/INDEX.md)
- [Main TODO — 当前状态唯一来源](TODOLIST.md)
- [Latest handover directory](docs/)
- [Security & Privacy Priority Register](docs/security-privacy/BTWN_V1_0_PRIORITY_CLASSIFICATION_REGISTER.md)
- [Release Scope](docs/product/BTWN_V1_0_RELEASE_SCOPE.md)

**维护原则：** 本文件只维护导航、职责、路由和流程入口。具体规则与状态仍由对应权威文件管理，避免多份副本漂移。

**Last updated:** 2026-12-11 (Europe/London)
