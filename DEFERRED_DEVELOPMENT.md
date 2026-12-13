# CoupleJudge / 之间 · BTWN — 延迟开发内容 (Deferred Development)

**Owner decision:** 2026-12-12. **唯一维护的非 P0 事项清单。** 不属于当前 P0 执行计划。P1 默认延期，单项 Owner 明确批准后方可实施；P2 禁止开发，未经明确改级不得恢复。后续版本及未分类事项仅记录，不自动排期。适用的 MUST、SHOULD 风险签核、正式安全和发布门禁不改变。只有证据支持且经适用批准的优先级变更才可将事项移入主 P0 TODO。不得因执行阻塞或成本高而降级 P0。

来源：[优先级政策](docs/security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md)、[分类规则](docs/security-privacy/BTWN_V1_0_PRIORITY_CLASSIFICATION_REGISTER.md)、[V1.0 发行范围](docs/product/BTWN_V1_0_RELEASE_SCOPE.md)、[全程序范围](docs/product/BTWN_PROGRAM_SCOPE_POLICY.md)。迁移前完整原文：[TODOLIST 固定版本](https://github.com/ccczzzh/CoupleJudge/blob/d2882d0caa37cc48f76c111695dda35129f9d0c8/TODOLIST.md)、[分类登记表固定版本](https://github.com/ccczzzh/CoupleJudge/blob/d2882d0caa37cc48f76c111695dda35129f9d0c8/docs/security-privacy/BTWN_V1_0_PRIORITY_CLASSIFICATION_REGISTER.md)。原任务 ID、状态、审批和历史证据保留。

## 1. 已明确延期的既有方案

### 2026-12-12 — Owner decision: defer optional Windows VM construction (existing F06 / P0-18)

🩷 **[UPDATED · P1]** VMware Workstation Pro installation and a dedicated Windows x64 VM are an optional environment route, not a standalone P0 product requirement. Owner directs recording and skipping this route for now. Status: **DEFERRED — NOT AUTHORIZED TO CONTINUE**. Do not download/install VMware or a guest OS for this route, create a VM, purchase hardware, or repeat its installation preflight unless later specifically approved and necessity established. No new task ID, P0, Batch, or dependency; the existing P0-18 classification is unchanged.

Codex-reported read-only assessment: local main synchronized at `35826df8e87e99b887f95c11a645cf344debf4ae`; Windows 11 Home x64 Build 26300.10248, 15.93 GiB physical RAM, 3.24/3.72 GiB available, no qualified existing Windows VM found in inspected locations, exact VMware/Hypervisor/VBS compatibility and installer/ISO integrity not established. Stopped before installation; no VM, account/key/ACL changes, reboot or fees. Local observations are developer-reported, not independently remeasured by the coordinator. Prior host ACL risk and Native acceptance gaps remain open under CJ-LL-070/073. No new install/test failure or operational baseline claimed.

Preserve [PR75](https://github.com/ccczzzh/CoupleJudge/pull/75) fixed HEAD `3402b8bdf365e2fcfb18b7312d307a09b1279229`, its fixed technical governance snapshot, [PR94](https://github.com/ccczzzh/CoupleJudge/pull/94) and independently verified scoped evidence, and [PR95](https://github.com/ccczzzh/CoupleJudge/pull/95) canonical synchronization. LL 4.11 / Registry 2.06 (753 records) unchanged. F06 PASS_WITH_LIMITS; Native NOT_EXECUTED; SEC-05.1–05.3 / P0-18 OPEN; F05/F02/FULL_INTEGRATION BLOCKED; R1.2 PAUSED; V1 NO-GO. Deferral applies only to the optional VM route, not any mandatory safety or acceptance requirement.

**Next action:** Codex remains the sole source writer. Skip optional VM work; proceed directly with the next already-authorized independent P0 if one is genuinely ready under current dependency/safety gates. Reuse existing PR75/PR94 and historical evidence; do not initiate another repeated environment comparison, candidate rewrite or Hosted Issuer retry. If no independent ready P0 exists, report the exact remaining F06 acceptance blocker and stop affected implementation. No formal gate substitution, privileged configuration, runtime wiring, database/Docker, hosted dispatch, deployment or release without applicable authority. No claim of formal or daily closeout acceptance.

### CJ-AIMS 可选治理提案

[PR56](https://github.com/ccczzzh/CoupleJudge/pull/56) — Closed / unmerged, deferred candidate per [CJ-AI-COLLAB-001](docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md); 不作为当前必需开发要求，不新增独立任务 ID。

## 2. 原分类登记表迁移（12 项 P1、17 项 P2）

### 2.1 P1 — 必须获得 Owner 单项批准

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

### 2.2 P2 — V1.0 禁止开发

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

## 3. 产品质量、后续版本与排除范围（现有政策分类）

以下保留现有范围分类和验收限制；同一能力与上表重叠时按同一事项理解，不新增任务、不自动细分或改级。范围政策本身仍是权威，不在这里维护第二套范围定义。所有非 P0 候选均默认不排期，原有 SHOULD 风险签核要求不变。

### 原 Release Scope §7 — SHOULD: release quality improvements

These are desirable, but must be prioritised after all MUST gates:

- [ ] **[P1]** Clear onboarding and concise explanation of how a shared decision works.
- [ ] **[P1]** Accessible typography, colour contrast, and touch targets.
- [ ] **[P1]** Helpful empty states and actionable error messages.
- [ ] **[P1]** Basic performance checks on supported devices.
- [ ] **[P1]** Minimal support diagnostics that do not expose private content.
- [ ] **[P1]** A concise user guide or FAQ.
- [ ] **[P1]** A small controlled beta before broad public promotion.

A SHOULD item may be deferred only if it does not undermine core usability, privacy, security, data integrity, platform compliance, or service recovery.

### 原 Release Scope §8 — OPTIONAL: explicitly deferred after V1.0

Do not make these release blockers:

- Couple space / shared home.
- Anniversaries and milestone calendar.
- Shared goals, daily check-ins, and habit tracking.
- Photo wall and relationship timeline.
- Cat Judge / 猫咪法庭.
- Challenge cards and playful competitions.
- Drawing and advanced interactive animations.
- Advanced Love Bank statistics, levels, rewards, or redemption.
- Double-tap nudges and richer reminder settings.
- Premium themes, avatars, and decorative items.
- AI judge, AI relationship adviser, or AI-generated relationship analysis.
- Plus membership, lifetime purchase, WeChat Pay, and subscription management.
- Public feeds, social discovery, and leaderboards.
- Additional native clients or additional market/language support.

These may be considered for V1.1/V2.0 after the core release has real usage evidence and an explicit product decision.

### 原 Release Scope §9 — OUT OF SCOPE for V1.0

Do not build these for the first release by default:

- Clickstream, page dwell-time, and detailed navigation tracking.
- Couple argument frequency, emotional scoring, relationship health scoring, or behavioural profiling.
- Advertising SDKs, third-party ad targeting, or sale/sharing of intimate user data.
- A behavioural data warehouse or big-data analytics platform.
- Kafka, Elasticsearch, Kubernetes, multi-region orchestration, or microservices without a measured requirement.
- Multiple database engines or Redis solely for speculative scale.
- A standalone AI recommendation infrastructure.
- Complex points economy, virtual goods store, or loyalty marketplace.
- Any feature that presents BTWN as a therapist, emergency service, or authority that decides which partner is right.

### 全程序范围补充（原 Program Scope §§5–6）

在已有条目之外，保留 Program Scope 中按需配置通知、AI 辅助措辞或摘要（须隐私、准确性、成本、安全审查）、与无关模型训练相关的数据采集（默认不做）、无实测需求的消息中间件、过早的企业多租户、复杂功能开关及实验平台、施压用户披露私人信息或继续关系的功能（默认不做）。详见[全程序范围 §5–6](docs/product/BTWN_PROGRAM_SCOPE_POLICY.md#5-optional-capabilities)。与 Release Scope 或 P2 表重复的能力不另设事项或重新编号。

### 旧 TODO 的范围描述（历史原文）

P1 产品体验、文案、无障碍、运维和可维护性按最终风险签核安排。猫咪法庭、挑战、情侣空间、照片墙、订阅/买断均 V2+，不为 V1 追加范围。

## 4. 待分级事项

本次迁移不新增待分级任务。未来事项按现有优先级政策及分类规则记录，不另设流程。未获明确分类和授权，不开始实施。
