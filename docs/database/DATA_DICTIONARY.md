
## 7. 第 12 步补充：结果追踪（v0.4）

> 第 11 步后本地数据库版本为 `0001_initial`；运行第 12 步迁移后为 `0002_outcomes`。不新增独立数据表，仍为六张业务表。

`decisions` 新增字段：

| 字段 | 类型 | 含义 |
|---|---|---|
| `final_choice` | `String(20)` / NULL | `option_a`、`option_b`、`other`、`undecided` 之一 |
| `outcome_reported_by` | 可空 UUID 外键 → `users.user_id` | 由哪个**已验证的情侣成员**报告结果 |

继续复用已有的 `decisions` 字段：

- `final_decision`：实际最终选择的文字快照。如果是 A 或 B，保存该方案的文字；如果选其他，保存自填文字；未决定时为 NULL。
- `outcome_submitted`：是否存在结果报告；一旦报告成功即为 True。
- `satisfaction_score`：本次**报告者提交的** 1–5 分评分（可选）；不代表双方共同评价。
- `would_repeat`：报告者填写的 `yes/no/maybe`（可选）。
- `resolved`：报告者认为争议是否解决（可选）。
- `completed_at`：提交时间（现有 SQLite 模型沿用无时区 UTC 约定）。
- `status`：成功提交后为 `completed`；同一决策只允许提交一次。修改/双方确认流程未来再设计。

API：

- `POST /api/v1/decisions/{case_id}/outcome`：创建最终结果，HTTP 201。
- `GET /api/v1/decisions/{case_id}/outcome`：查询现有最终结果，HTTP 200。尚无结果返回 404。
- 所有业务 API 在微信登录尚未接入时默认 HTTP 401；测试仅通过依赖注入模拟已验证用户。
- 非情侣成员无权提交或查看，返回 404；提交重复结果返回 409。
- A/B 始终是**提出**各自方案的人，不是投票给 A 或 B 的另一个身份。

**重要边界：** 第 12 步的结果由情侣**其中一人上报**，并不等于另一人认可。接口返回 `mutually_confirmed: false`，不会在此时自动新增 `compromise_records` 或计算“让步/爱情银行”。历史结果不会参与推荐。真实微信登录、双方确认与每人分别反馈仍待开发。

## 8. 第 13 步补充：双方独立确认与反馈（v0.5）

本地 Alembic 版本由 `0002_outcomes` 升级至 `0003_outcome_reviews`。新增第七张表：`outcome_reviews`（原六张业务表及历史记录均保留）。

| 字段 | 类型 | 用途 |
|---|---|---|
| `case_id` | UUID FK → `decisions.case_id` | 对应某次决策；与 user_id 联合作主键 |
| `user_id` | UUID FK → `users.user_id` | 属于哪一位情侣成员；与 case_id 联合作主键 |
| `confirmation` | `confirmed` / `disputed` / NULL | 用户是否明确认同当前上报结果 |
| `confirmation_at` | DateTime / NULL | 提交确认时间，当前 SQLite 按无时区 UTC 保存 |
| `satisfaction_score` | 1–5 / NULL | 此用户自己的满意度 |
| `would_repeat` | `yes/no/maybe` / NULL | 此用户自己的再次选择意愿 |
| `resolved` | bool / NULL | 此用户认为是否已解决 |
| `feedback_at` | DateTime / NULL | 此用户是否提交过独立反馈 |

本版本约束：必须先存在上报结果且情侣关系 active，才能提交确认或反馈；每个成员的确认/反馈分别只能提交一次（后续纠错机制另设），且身份由已验证的服务端会话提供，不能由请求体指定。两个成员均确认才算双方已确认。

`GET /outcome/reviews` 及个人确认/反馈提交的摘要只返回当前访问者本人的原始反馈，以及双方确认/异议人数；不返回共享反馈人数、伴侣是否提交或伴侣的私密反馈内容（不含任何可由人数与自身提交状态组合推断伴侣是否提交的字段）。`decisions.satisfaction_score` 属于历史结果上报者评分，不迁移成自动双人反馈。**本阶段不会产生爱情银行记录。**

## 9. 第 14 步结果纠错与历史快照（v0.6）

从 `0003_outcome_reviews` 迁移到 `0004_outcome_revisions`（增量，不清空原有七张业务表）。

- `decisions.outcome_revision`：int，不允许为空，首次结果上报默认 1，每次成功更正递增 1。
- `outcome_revisions`：复合主键 `(case_id, revision)`；revision 是**更正后的版本号**。保存原结果、新结果、原上报人、修订人、修订理由、修订时间及原报告者旧版反馈快照；只在后端使用。
- `outcome_review_archives`：复合主键 `(case_id, revision, user_id)`；revision 是**被替换的旧版本号**。保存每位伴侣的旧版确认和旧版私密反馈；当前版本的 `outcome_reviews` 必须重置供双方重新确认。
- 更正权限：只有原上报人可以更正，必须存在**另一位伴侣**对当前版本的 `disputed`，且情侣关系 active。请求要求 `expected_revision` 匹配当前版本，防止通常情况下的重复及过期修订请求。
- 没有双方明确重新确认之前不能把更正后的结果视作双方共同同意。历史让步记录不影响结果推荐；**本版本不会新建爱情银行记录**。
- 历史私密反馈没有对外查询 API；上线前需制定用户访问、导出及删除要求。

---

## Step 15 — 0005_love_bank：有验证来源的支持记录

在 `compromise_records` 表中新增：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `confirmed_revision` | INTEGER NULL | 双方明确确认的最终结果版本；NULL 表示旧数据，**不计入新统计** |

新增 `UNIQUE(case_id)`，保证一条决策最多有一条自动支持记录。升级前检查历史重复行，如发现重复即拒绝自动修改。

记录生成条件：活跃情侣；本次结果已经上报；两个真实伴侣都对同一结果版本 `confirmed`；最终结果为 `option_a` 或 `option_b`。记录是在第二位伴侣确认时生成的。

| 结果 | `compromising_user_id`（本项目用作“支持方”） | `supported_user_id` |
| --- | --- | --- |
| Option A | Partner B | Partner A |
| Option B | Partner A | Partner B |
| Other / Undecided / Disputed | 不生成 | 不生成 |

**名称历史遗留说明**：`compromising_user_id` 沿用早期模型字段名，但在产品上应该表述为“支持另一方方案”，不能未经事实核实宣称“对方被迫妥协”。私密满意度保留在 `outcome_reviews` 中，爱情银行不对另一方公开这些分数。

新 API `GET /api/v1/couples/{couple_id}/love-bank` 返回两个成员各自支持对方方案的次数、总计有效记录和最近相同支持方的连续次数（该“连续”仅按已验证、选定 A/B 的支持事件计算，不包括 other/undecided）。

未来所有规则引擎/生成式 AI 推荐**不得**以 Love Bank 历史记录决定本次选谁。

## Step 16 — 爱情银行只读统计（不改变数据库）

此阶段**没有新建数据表或新增列**，沿用 `0005_love_bank`。基于现有
`compromise_records`、`decisions`、`outcome_reviews` 读取：

- 只纳入双方都明确确认、`confirmed_revision` 匹配当前决策版本、A/B支持方向一致的记录。
- 历史未验证的支持记录（`confirmed_revision IS NULL`）与有异议/已修订失效的记录均不计入。
- 读取最近 N 天（7–90 天）的合计；默认最近 30 天，采用记录确认时的 UTC 时间。
- 近 N 天“连续支持”是指**连续有明确支持方向且已双方确认的记录**，不是连续日历天，也不是所有发起过的决策。
- 新增只读 `insights` 和 `history` API，不保存提醒、不会推送通知。
- 两人都可看到共同决策的支持方向，**个人满意度、再次选择意愿和私密反馈不随统计返回**。
- 任何当前爱情银行指标都不得成为推荐引擎的输入变量或“关系质量得分”。


## Step 17 — 规则推荐引擎 V1（无数据库迁移）

- 继续使用 `decisions.recommendation`（推荐/折中方案文本）和 `decisions.recommendation_reason`（推荐依据与局限）两个既有字段，成功生成后 `decisions.status = 'recommended'`。
- `decision_type` 作为类别输入，必要时从题目里的明确词语进行有限规则识别；不使用爱情银行、个人满意度或历史结果来决定推荐。
- 条件未齐全、已推荐或已完成的决策不允许重复生成。
- 第17步没有修改表、列、主键、外键、约束，也没有新增 Alembic 版本：当前仍是 `0005_love_bank`。
- **当前 V1 是规则和模板，不是外部 AI 分析。** 推荐结果不同于最终实际结果，仍通过第12–14步的结果与双方确认流程记录。

## Step18：决策结构化条件（`0006_decision_constraints`）

`decision_constraints`：按 `(case_id, side)` 唯一存储 Partner A/B 各自提交的条件及自己方案的估计。

- `constraint_id` UUID PK；`case_id` UUID FK → `decisions.case_id`；`submitted_by` UUID FK → `users.user_id`；`side` A/B。
- `budget_max_minor` 可空非负整数（预算最高可承担金额，货币最小单位）；`available_minutes` 可空正整数（可用分钟）。
- `required_features` JSON 数组（必需标签，空数组代表本次没有声明）；`offered_features` JSON 数组（本人提交的方案具有的标签）。
- `option_cost_minor` 可空非负整数（本人方案费用估计）；`option_minutes` 可空正整数（本人方案时长估计）；`currency` 可空 CNY/GBP/USD/EUR 代码。
- `decisions` 新增 `recommendation_rule_version`、`recommendation_strategy`、`recommendation_category` 三个可空列，保存未来推荐的规则元数据。历史记录保留原值，不补写未经核实的数据。

仅该情侣双方可以查看两份条件；仅所属伴侣可以修改自己的记录，生成推荐后全部冻结。爱情银行记录不会参与此表的推荐计算。
