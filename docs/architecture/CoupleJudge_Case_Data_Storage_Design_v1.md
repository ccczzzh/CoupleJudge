# CoupleJudge「更连接」Case 数据存储设计草案 v1

> 状态：需求已记录，**暂不改动现有 1.0 代码**。设计依据：2026-10-17 用户提供的 Case 表格及此前已经验证的 1.0 双手机决策流程。此文件是产品/数据架构设计备忘，不代表已经完成所有功能。
>
> 开发继续位置：**Step 6.71——注册 `pages/decision-outcome/index` 路由**。不要因为本文件重新做已通过的情侣绑定、提案、建议共享测试。

## 1. 目标

以 `CaseID` 为中心，保留一宗共同决策的生命周期：谁发起、关系或参与者、问题、各自方案与理由、系统建议及其解释、最终提出的结果、双方独立确认、可能的让步以及个人回顾。

- 1.0：双人情侣共同决策，A/B 各自独立输入；两人提交前保持独立，权限由登录态与后端验证。
- 2.0：温柔水豚法官，可引入独立陈述、娱乐性建议；不把娱乐性责任百分比当成客观证据。
- 3.0：多人模式、临时模式、匿名广场。保留可扩展的参与者模型，但**私人 Case 默认不公开**。

## 2. 存储平台决策

| 平台 | 是否作为权威数据库 | 用途 |
|---|---|---|
| 当前 FastAPI + SQLite | **是：本地开发** | 已在使用，继续保留；不要清空已有 `backend/instance/couplejudge_dev.sqlite3` |
| 托管 PostgreSQL | **推荐：正式上线** | 多用户并发、事务、索引、备份与权限；实际托管商待选 |
| Google Drive / Google Sheets | **否** | 可选的后台管理报表、经批准的脱敏导出及聚合分析；不能替代业务数据库 |
| GitHub | **否** | 代码、数据字典、迁移脚本和虚构测试样例；**禁止提交真实 Case、私密文本、数据库文件和访问密钥** |

数据路径建议：**微信小程序 → FastAPI（身份鉴权）→ SQLite / 将来的 PostgreSQL**。Google Sheets 可从后端的受控、脱敏报表导出，不能让手机前端直接写共享表格。

## 3. 用户提出的 Case 数据字段（保留）

| 字段 | 推荐类型 | 含义 / 约束 |
|---|---|---|
| `CaseID` | UUID / 主键 | 唯一案件编号，修改结果仍维持同一个 CaseID |
| `CreatedBy` | UUID / 外键 | 创建者用户 ID，不能由客户端任意伪造 |
| `CoupleID` | UUID / 可空外键 | 1.0 情侣关系；3.0 可以改用 `GroupID` / 参与者关联表 |
| `Category` | enum / string | `food`、`travel`、`finance`、`family`、`entertainment`、`time_management`、`shopping`、`relationship`、`others`；命名需要与当前后端 `detect_category` 做映射 |
| `Title` | text | 决策题目 / 争论问题 |
| `OptionA` | text | A 提出的方案 |
| `ReasonA` | text | A 提出该方案的理由 |
| `OptionB` | text | B 提出的方案 |
| `ReasonB` | text | B 提出该方案的理由 |
| `Recommendation` | text / 可空 | 系统给出的建议（当前已有规则 V1/V2） |
| `RecommendationReason` | text / 可空 | 解释建议依据 |
| `FinalDecision` | text / 可空 | 一方提交的最终结果；**尚不等于双方认可** |
| `ConcedingParty` | enum / 可空 | `A`、`B`、`both`、`none`、`undetermined`；**默认 `undetermined`** |
| `Status` | enum | `created`、`recommended`、`awaiting_outcome`、`completed`；注意下划线 |
| `SatisfactionScore` | 1–5 / 可空 | 为兼容旧接口保留；**优先在每位参与者的私人反馈表中独立储存** |
| `Resolved` | boolean / 可空 | 是否已解决；未知和否不同 |
| `WouldRepeat` | `yes`/`no`/`maybe`/null | 主观评价，建议每人一份 |
| `CreatedAt` | datetime | UTC 时间 |
| `CompletedAt` | datetime / 可空 | 结果上报时间；不自动代表双方确认完成 |

补充的必要字段：

- `InvitationStatus`：`pending` / `accepted` / `declined`（兼容历史记录可能为 null）。
- `FinalChoice`：`option_a` / `option_b` / `other` / `undecided`。
- `OutcomeReportedBy`：哪位真实用户提出最终结果。
- `OutcomeRevision`：结果版本；修订时递增，旧版确认归档。
- `MutuallyConfirmed`：从双方**本次有效版本**的个人确认记录得出，不能凭 `Status` 推断。
- `RecommendationRuleVersion`、`RecommendationStrategy`、`RecommendationCategory`：保存生成建议时的版本与策略，以支持解释和追溯。

## 4. 建议的数据模型：源表与导出视图分离

### 4.1 核心业务表（规范化存储）

- `users`：用户标识、微信身份映射（微信敏感标识不暴露在公开报表）。
- `couples`：`CoupleID`、`PartnerAID`、`PartnerBID`、状态。
- `decisions`：每个 `CaseID` 一条核心决策记录；当前 1.0 的 A/B 方案、建议和最终结果已经有相应模型基础。
- `outcome_reviews`：`CaseID` + `UserID` 的个人确认（`confirmed` / `disputed`）和私人反馈；禁止一方替另一方确认。
- `outcome_revisions` / `outcome_review_archives`：发生异议并修订后的版本历史和旧确认记录。
- 后续 3.0：可引入 `case_participants`、`case_proposals`，以支持 3 人及以上；不建议无限增加 `OptionC`、`OptionD` 这样的固定列。

### 4.2 管理员 Case 视图（你给出的扁平表）

可提供一个只供授权后台使用的 `CaseSummary` 视图，列顺序保持为：

```text
CaseID,CreatedBy,CoupleID,Category,Title,OptionA,ReasonA,OptionB,ReasonB,Recommendation,RecommendationReason,FinalDecision,ConcedingParty,Status,SatisfactionScore,Resolved,WouldRepeat,CreatedAt,CompletedAt
```

这个视图是**查阅/导出格式**，不代表所有字段必须存同一张实体表。尤其 `SatisfactionScore`、`Resolved`、`WouldRepeat` 是每个人可能不同的主观反馈：在扁平视图中应明确 `FeedbackUserID` 或分别用 `ScoreA`/`ScoreB` 等授权字段，不能随意合并或公开给另一半。

推荐给后台再补充 `InvitationStatus`、`FinalChoice`、`OutcomeReportedBy`、`OutcomeRevision`、`MutuallyConfirmed`、`RecommendationRuleVersion`、`CreatedAtUTC` 等清晰标记。

## 5. “谁妥协了”必须特别谨慎

- **不能简单用最终选择为 `option_a` 就推断 B 妥协**：B 可能自愿赞同、两个选项可能实质相近；`other` 也不自动代表双方都妥协。
- `CompromisingUserID` 是**单人**字段，不能完整表达 `both`、`none`、`undetermined`。优先 `ConcedingParty`（枚举）加可选的 `ConcessionEvidence` / `ConcessionConfirmation`（双方确认状态）；3.0 可用参与者关联表。
- 若以后希望“系统计算”，必须把结果标记为 **AI 推测 / 待双方认可**；缺少足够信息时写 `undetermined`，不能强行分配让步。
- 尤其不要根据文字长短、性别、历史妥协次数、爱情银行分数来推断责任或迫使一方让步；不将让步作为道德评分或奖惩。
- **爱心银行/妥协记录应在双方明确确认后才记账**，并支持异议更正和版本追溯。

## 6. 生命周期与状态语义

1. `created`：已创建 Case；单独查询 `InvitationStatus` 判断邀请是否被接受。
2. 双方各自提交 `Option/Reason`；另一半不可代填。
3. `recommended`：系统建议生成并持久化；当前 V1/V2 为规则引擎，不是 LLM 语义理解。
4. `awaiting_outcome`：若未来使用此状态，应由具体后端规则定义；不以它代替双方确认。
5. `completed`：**当前现有代码在一方报告最终结果时就会标记**；因此 UI 必须单独显示 `MutuallyConfirmed`。
6. `MutuallyConfirmed=true`：两位真实参与者对**当前版本**分别提交 `confirmed` 且无人 `disputed`。
7. 有争议时：只有满足后端修订条件的原结果报告人可修订；旧个人确认归档、新版本重新确认。

## 7. 隐私、合规、权限（上线前必做）

- `OptionA`/`ReasonA`/`OptionB`/`ReasonB` 等为**私人内容**；只有参与该 Case 的授权用户可以访问，后台也遵循最小权限。
- 双方独立填写时，应明确产品规则：何时可以互相查看原始方案与理由；不要因管理报表而提前泄露。
- 若日后调用外部 LLM，需要明确告知数据会发送给哪家服务、用途与保存政策，并征得适当授权。
- 传输使用 HTTPS；生产数据库访问控制、加密/备份、密钥隔离、审计访问、保留期限和删除/导出功能都应设计。
- Google Sheets 导出必须控制访问范围；**建议默认只导出聚合统计，不导出私人的全文争论内容**。
- GitHub 仓库（包括私有仓库）都不作为用户私人案件的存储后端。
- 3.0 匿名广场必须**用户主动选择发布，且经适当去标识化和必要的参与者同意**；绝不能自动从私人 Case 同步全文到公开广场。
- 如主要面向英国用户，还需评估 UK GDPR 及适用的数据保护义务。

## 8. 当前项目进度与下一步

**已经有基础**：FastAPI + SQLite、Couple/Decision、微信验证、A/B 独立提案、规则建议、Outcome/OutcomeReview/Revision 等；两个真实微信账号分别使用一加 Android 和 iPhone 验证了绑定、双人提案及建议跨账号查看。

**尚未完成**：最终决定前端的路由和双方确认的端到端真机测试；`ConcedingParty` 的产品定义与确认机制；正式托管数据库、线上 HTTPS、隐私治理、多人和匿名广场。

**当前立即要做的开发步骤**：Step 6.71——注册 `frontend/src/pages/decision-outcome/index.tsx` 到 `frontend/src/app.config.ts`，随后从建议页链接进入、验证最终结果和双方确认。**本设计文档仅归档需求；暂不更改任何代码和数据库。**

## 9. 将来要确认的产品问题

- 最终选择是 A/B/新方案/未决定；谁有权提出初始结果，是否应强制建议已生成？
- 双方对“谁让步了”的理解是否一致？若不同意，是否只记录双方各自的主观说法？
- 是否需要让步类型：`preference_change`、`cost_share`、`time_adjustment`、`none`？
- 私密数据的保留时长、删除流程和匿名广场发布授权方式是什么？
- Google Sheets 若要生成运营报告，是否只放汇总计数、类别分布、完成率和匿名化趋势？

> 原则：**保存对话是为了帮助双方理解和回顾，而不是追踪谁输谁赢。**
