# BTWN Documentation Index

本文件是 BTWN / CoupleJudge 的文档导航入口。它帮助开发者区分产品范围、发行门禁、开发状态、技术设计和测试证据。

**文档原则：** 本索引只负责导航，不取代各文件的状态和验收证据。当前实现进度以根目录 [TODOLIST.md](../TODOLIST.md) 为准；发行决策必须依据对应版本的实际测试证据。

## 1. 项目入口

| 文档 | 用途 |
|---|---|
| [项目 README](../README.md) | 产品介绍、技术概览、当前状态和主要入口 |
| [AGENTS.md — AI 开发总规则](../AGENTS.md) | 所有 AI 编程工具必须读取的统一规则入口 |
| [Claude Code instructions](../CLAUDE.md) · [Gemini instructions](../GEMINI.md) · [GitHub Copilot instructions](../.github/copilot-instructions.md) · [Cursor rule](../.cursor/rules/couplejudge.mdc) | 各 AI 工具的自动加载入口，均指向 AGENTS.md |
| [主开发 TODO](../TODOLIST.md) | 唯一当前开发任务与证据状态 |
| [Lessons Learned](LESSONS_LEARNED.md) | 故障、根因、修复、复测和预防措施 |
| [Baseline Registry](BASELINE_REGISTRY.json) | 固定基线及版本记录 |
| [Multi-Account AI Collaboration Policy](standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md) | 多个 ChatGPT 账号/设备及其他 AI 协作者之间的任务分配、Git 分支、审查和交接规则 |

## 2. 产品范围与发行规划

| 文档 | 用途 |
|---|---|
| [Whole-Program Scope Policy](product/BTWN_PROGRAM_SCOPE_POLICY.md) | 整个程序的必需、可选和默认不做范围 |
| [V1.0 Release Scope](product/BTWN_V1_0_RELEASE_SCOPE.md) | V1.0 必须完成、可延后、不做及 GO/NO-GO 门槛 |
| [Product Roadmap](product/BTWN_PRODUCT_ROADMAP%20(1).md) | 产品后续演进规划 |
| [V1.0 Function Scope Freeze](ss/BTWN_V1_0_Function_Scope_Freeze_2026-11-15.md) | 已冻结的 V1.0 功能边界 |
| [Product planning brief](../情侣决策广场产品规划书_CN_v2.md) | 早期产品规划参考；如与当前范围文件冲突，以已批准的当前范围为准 |

## 3. 发行、风险与验收

| 文档 | 用途 |
|---|---|
| [G01 / B54 Go-NoGo Matrix](BTWN_G01_B54_Go_NoGo_Matrix_20261121.md) | 指定 G01/B54 范围的发布门禁矩阵 |
| [Latest Daily Handover](.) | 最新日终交接目录；选择日期最新且已提交的文件 |
| [Main TODO release section](../TODOLIST.md) | 当前 P0/P1 风险和发行状态 |
| [V1.0 Release Scope](product/BTWN_V1_0_RELEASE_SCOPE.md) | V1.0 总体发行验收清单 |

## 4. 技术与开发规范

| 文档 / 目录 | 用途 |
|---|---|
| [Architecture](architecture/) | 系统架构设计 |
| [Database](database/) | 数据库设计和迁移资料 |
| [Deployment](deployment/) | 部署设计和运行资料 |
| [Development](development/) | 开发过程与实施资料 |
| [Technical](technical/) | 技术说明和专题资料 |
| [Standards](standards/) | 项目开发、文件管理和交接标准 |
| [Windows + Docker Daily Operating Procedure](standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md) | Windows 日常开机、Docker 检查、开发期间边界、关机/重启前停止条件及重启后核验 |
| [Multi-Account AI Collaboration Policy](standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md) | 多 ChatGPT 账号跨设备协作、共享项目基线、分支隔离、PR 审查及交接 |

## 5. 安全与隐私工程

| 文档 | 用途 |
|---|---|
| [Secure Development & Privacy Engineering Priority Policy](security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md) | CoupleJudge 软件安全编码、身份认证、权限隔离、隐私数据生命周期，以及 P0 优先、P1 需 Owner 批准、P2 不开发的强制规则 |
| [Security & Privacy Engineering Task Breakdown](security-privacy/SECURITY_PRIVACY_TASK_BREAKDOWN.md) | 将安全开发工作包拆成可执行子任务，逐项标注 P0/P1/P2 和验收标准 |
| [Step 09 API & Security Status](technical/STEP09_API_SECURITY.md) | 当前 API 身份认证、服务端授权及安全实现状态 |
| [Approved pause/unlink data-access policy](ss/BTWN_V1_0_Step05D_Data_Access_Policy_2026-11-15.md) | 暂停、解绑后历史数据及私人反馈访问边界 |

## 6. 历史和专题资料

| 目录 | 用途 |
|---|---|
| [Archive](archive/) | 已归档的历史材料 |
| [Ideas](ideas/) | 尚未承诺进入发行版本的产品想法 |
| [SS](ss/) | 范围冻结、安全、隐私及专项说明 |

## 7. 文档优先级与冲突处理

当文档内容不一致时，按以下原则判断：

1. **实际代码和当前测试证据**决定某项功能是否已实现、是否通过测试。
2. **根目录 TODOLIST.md** 是当前开发进度和任务状态的唯一主记录。
3. **最新 Daily Handover** 记录最近一次开发结束时的状态、风险和下一步。
4. **已批准的 Scope Freeze / Release Scope** 定义产品边界和发行门槛，不证明功能已经完成。
5. **Product Roadmap / Ideas** 是规划资料，不自动构成开发承诺。
6. 旧 handover、旧 TODO 和历史报告只能作为历史证据，不得覆盖新的失败或未验证状态。

新功能进入 V1.0 前，必须有明确的范围变更决定，并同步更新本索引、相应范围文件和主 TODO。不能仅因为某个功能出现在旧规划或代码中，就认定它是 V1.0 必需功能。

---

**Last updated:** 2026-12-02 (Europe/London)
