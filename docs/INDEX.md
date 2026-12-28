# BTWN Documentation Index

本文件是 BTWN / CoupleJudge 的文档导航入口。它帮助开发者区分产品范围、发行门禁、开发状态、技术设计和测试证据。

**文档原则：** 本索引只负责导航，不取代各文件的状态和验收证据。当前实现进度以根目录 [TODOLIST.md](../TODOLIST.md) 为准；发行决策必须依据对应版本的实际测试证据。

## 1. 项目入口

| 文档 | 用途 |
|---|---|
| [PROJECT_CONTROL_CENTER.md — 中央项目控制中心](../PROJECT_CONTROL_CENTER.md) | 唯一开发执行入口：简短指令触发、适用预检、任务路由、复用、授权、验收及连续推进 |
| [项目 README](../README.md) | 产品介绍、技术概览、当前状态和主要入口 |
| [AGENTS.md — AI 开发总规则](../AGENTS.md) | 所有 AI 编程工具必须读取的统一规则入口 |
| [Claude Code instructions](../CLAUDE.md) · [Gemini instructions](../GEMINI.md) · [GitHub Copilot instructions](../.github/copilot-instructions.md) · [Cursor rule](../.cursor/rules/couplejudge.mdc) | 各 AI 工具的自动加载入口，均指向 AGENTS.md |
| [主开发 TODO](../TODOLIST.md) | 唯一当前 P0 开发任务与证据状态 |
| [剩余发行工时估算](../RELEASE_EFFORT_ESTIMATE.md) | 当前剩余工时预测、预算及开发进展更新规则，不替代 TODO 或验收 |
| [延迟开发内容](../DEFERRED_DEVELOPMENT.md) | P1、P2、后续版本及待分级事项唯一维护清单 |
| [Lessons Learned](LESSONS_LEARNED.md) | 故障、根因、修复、复测和预防措施 |
| [Baseline Registry](BASELINE_REGISTRY.json) | 固定基线及版本记录 |
| [Reusable README](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/README.md) · [资产 INDEX](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/INDEX.md) · [ADGF v1.0](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/categories/project-management/candidate/ADGF/v1.0/ADGF_v1.0_Workflow.md) | 公共规范及资产检索入口；完整适用规则由中央文件路由 |
| [Multi-Account AI Collaboration Policy](standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md) | 集中式 AI 团队职责、跨账号/会话协作、单一写入者、审查及交接 |

## 2. 产品范围与发行规划

[iPhone 专区](../iPhone%20App%20Development/README.md) · [开发计划](product/BTWN_iOS_Development_Plan.md) · [任务](../iPhone%20App%20Development/TODOLIST.md) · [环境](../iPhone%20App%20Development/DEVELOPMENT_ENVIRONMENT.md) · [复用](../iPhone%20App%20Development/CODE_REUSE.md) · [验收](../iPhone%20App%20Development/RELEASE_CHECKLIST.md)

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
| [2026-12-24 draft handover](BTWN_V1_0_Daily_Handover_2026-12-24.md) | AWS 资源退出及五步非激活候选；独立审核、运行门禁与 closeout 仍待核实 |
| [2026-12-20 EOD](BTWN_V1_0_Daily_Handover_2026-12-20_EOD.md) | PR145–153 离线整改、定向证据与未关闭门禁 |
| [P0-26 十步离线记录](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md) | 九个候选、复用与未完成步骤的逐项交接 |
| [2026-12-14 EOD](BTWN_V1_0_Daily_Handover_2026-12-14_EOD.md) | P0-26 / G02 latest stop, exact candidate, authorization HOLD correction, independent review and four closeout gates; no field or release authority |
| [2026-12-09 EOD](BTWN_V1_0_Daily_Handover_2026-12-09_EOD.md) | F06 R1/R2 scoped evidence, R3 resume, existing V1.0 P0 roadmap and incomplete closeout; current state in main TODO |
| [2026-12-05 EOD](BTWN_V1_0_Daily_Handover_2026-12-05_EOD.md) | R3.3 continuation with Dec 6 update; current status in main TODO; closeout incomplete |
| [2026-12-04 EOD](BTWN_V1_0_Daily_Handover_2026-12-04_EOD.md) | F1 / R2 closeout evidence; incomplete closeout |
| [Main TODO release section](../TODOLIST.md) | 当前 P0 风险和发行状态 |
| [B5.3 创建决策防重 R1 — DELIVERY_STATUS](development/B53_CREATE_IDEMPOTENCY_R1_20261205/DELIVERY_STATUS.md) | 2026-12-05 候选交付快照；限定测试与未验收风险，非正式集成或发行通过 |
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
| [Secure Development & Privacy Engineering Priority Policy](security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md) | 已批准安全隐私优先级及适用范围 |
| [Security & Privacy Engineering Task Breakdown](security-privacy/SECURITY_PRIVACY_TASK_BREAKDOWN.md) | 现有安全隐私任务分解与历史状态快照；当前状态以 TODO 为准 |
| [BTWN V1.0 Priority Classification Register](security-privacy/BTWN_V1_0_PRIORITY_CLASSIFICATION_REGISTER.md) | 中文 P0/P1/P2 任务分类汇总；仅作分类导航，当前状态以主 TODO 和最新证据为准 |

## 5. 历史和专题资料

| 目录 | 用途 |
|---|---|
| [Archive](archive/) | 已归档的历史材料 |
| [Ideas](ideas/) | 尚未承诺进入发行版本的产品想法 |
| [SS](ss/) | 范围冻结、安全、隐私及专项说明 |

## 6. 文档优先级与冲突处理

当文档内容不一致时，按以下原则判断：

1. **实际代码和当前测试证据**决定某项功能是否已实现、是否通过测试。
2. **根目录 TODOLIST.md** 是当前 P0 开发进度和任务状态的唯一主记录；非 P0 事项以延迟开发内容为准。
3. **最新 Daily Handover** 记录最近一次开发结束时的状态、风险和下一步。
4. **已批准的 Scope Freeze / Release Scope** 定义产品边界和发行门槛，不证明功能已经完成。
5. **Product Roadmap / Ideas** 是规划资料，不自动构成开发承诺。
6. 旧 handover、旧 TODO 和历史报告只能作为历史证据，不得覆盖新的失败或未验证状态。

新功能进入 V1.0 前，必须有明确的范围变更决定，并同步更新本索引、相应范围文件和主 TODO。不能仅因为某个功能出现在旧规划或代码中，就认定它是 V1.0 必需功能。

---

**Last updated:** 2026-12-20 (Europe/London)


## 项目开发历史档案

- [全项目开发历程与后续实施路线](BTWN_PROJECT_DEVELOPMENT_CHRONOLOGY.md) — 按 AGENTS.md §7 在实质交付收尾时同步维护；非当前任务状态权威来源。
