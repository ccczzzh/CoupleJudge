# CoupleJudge · P0-28 数据删除、匿名化与保留矩阵

2026-12-17 初稿；2026-12-19 补入个人历史区规则　｜　B5.4、B5.7、B5.8　｜　历史区产品方向已确认，未实施或验收；其余期限与例外待审

**结论**　现有访问规则可复用。旧身份核验、共同记录拆分、备份恢复后的删除重放仍缺验收依据。保持 G02 BLOCKED、G04/G05 OPEN、V1 NO-GO。本文没有执行权限。

依据 [主清单](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/TODOLIST.md)、[访问政策](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/docs/ss/BTWN_V1_0_Step05D_Data_Access_Policy_2026-11-15.md) 与 [PRI-02.4–02.8](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/docs/security-privacy/SECURITY_PRIVACY_TASK_BREAKDOWN.md#L135-L139)。主线 `cfffaad50f503497db75ab7a55b2450e4402b799`。PR #105 候选单列，不计入主线。复用上轮 153 字段盘点，不重复测试。

## 1　先确定谁有权处理哪一份数据

| 状态 | 访问和处置边界 |
|---|---|
| active | 维持双方原授权和揭示条件。私人反馈仅本人。普通登出只撤销相应会话。 |
| paused | 已授权的历史共同结果有限只读，本人反馈只读。暂停爱情银行及共同业务写入。 |
| unlinked | 旧 ID、旧会话均不得通过共享接口读旧关系。本人仅通过独立身份核验的个人历史区读取获准详情。解绑本身不触发物理删除。 |
| rebound | 原关系、旧账号与新关系、新账号隔离。原成员再次配对也不继承历史权限。 |
| 删除申请待核 | 以下为建议。近期认证后锁定旧账号、关系、目标范围及请求编号。拒绝伪造或过期申请。申请本身不改变另一方权利，未核验不做破坏性处理。 |
| 核准处理至结案 | 限制目标访问，协调未决导出及关系变更。分别记录在线处置、例外限制和备份待到期。仅在对应证据齐全后报告该范围完成。 |

共同内容先拆分本人私有部分。无法拆分或存在保留义务时限制访问，记录理由、复核日期与责任人。不得清空伴侣数据或恢复旧关系访问。通知只披露必要的服务变化，不披露私人反馈、申请理由或安全退出细节。可通过关联键、文本或时间线重新识别的记录仍需保护，替换姓名或散列 ID 不足以证明匿名化。

### 1.1　解绑后的个人历史区（Owner 已确认产品方向；未实施）

依据 [Owner 审核记录固定版本](https://github.com/ccczzzh/CoupleJudge/blob/7f43e22b8f2c2506fc9036504e901cd28a9347fa/%E9%9C%80%E8%A6%81owner%E5%AE%A1%E6%A0%B8%E8%AE%B0%E5%BD%95.md)。复用原 [STEP 05D.2 访问规则](../ss/BTWN_V1_0_Step05D_Data_Access_Policy_2026-11-15.md)；不恢复旧共享接口，也不让新关系或新伴侣继承访问。

- **解绑成功后提示。** “旧关系记录已移至历史记录。连续 30 天未打开这段关系的历史，系统会自动清空你这边的记录。你也可以提前清空。清空后不可恢复，不影响对方的历史。”按钮：“知道了”／“查看历史”。
- **按本人、原关系分别计时。** 从解绑成功起算；本人成功打开该段关系的历史详情后重新计 30 天。只打开 App、浏览历史列表、请求失败或对方打开不重置。到期执行前复核最后一次有效访问，不能按过时的到期判断误清空。此计时和并发口径待验收。
- **只读、按原揭示范围返回。** 可显示双方原本可见的标题、描述、结果及当时已揭示的提案、理由和条件；排除私人反馈、未揭示草稿、无法证明曾共同可见的旧修订。沿用服务端身份与字段校验，不把旧详情响应直接搬进历史区。
- **主动或到期均只清空本人。** 删除本人的可删除私人历史并撤销本人对共同历史的访问，不整条删除影响另一方的记录，不改变对方的计时和权限。主动清空前提示不可撤销；取消无写入。同一处置重复触发不产生第二次操作。
- **清空后不能从备份复活。** 旧备份恢复须在隔离区先重新落实已核准的清空、访问撤销并核验；处置记录缺失或核验失败不得恢复对外访问。30 天是用户历史区的不访问期限，**不是日志、审计记录或者备份的物理保留期限**，也不授权更改受保护备份。

## 2　按原记录归属处理

表名链接到主线模型。数字是映射列数。下面是处置建议，不描述线上已实现能力。

| 表及列数 | 定位依据 | 建议动作与例外 | 期限类别 |
|---|---|---|---|
| [users](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/user.py#L18) · 17 | 旧 user_id | 撤销会话。处理旧账号资料与身份关联，禁止用 OpenID 批量匹配。身份核验、重放和未决导出仍依赖原值时先限制访问，待替代核验通过。 | 个人 |
| [notifications](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/notification.py#L23) · 7 | user_id | 删除本人通知及可控副本。含他人转述的通知按共同内容复核，已送达外部的消息单列。 | 个人 |
| [auth_sessions](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/auth_session.py#L14) · 6 | user_id、session_id | 立即撤销全部旧会话，验证失效后清理摘要。令牌过期不证明行已删除。 | 凭据 |
| [couple_invites](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/couple_invite.py#L18) · 8 | inviter_user_id、accepted_by_user_id | 本人发出的未决邀请失效，清理摘要。已接受记录仅处理本人关联，保留另一方必要凭证。 | 凭据／共同 |
| [couples](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/couple.py#L26) · 10 | 历史 partner_a_id、partner_b_id | 冻结原双方与角色映射。完成下游定位后才可去关联。伴侣账号不受牵连。 | 共同 |
| [current_couple_memberships](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/current_couple_membership.py#L19) · 4 | user_id、couple_id、side | 沿已批准的关系终止流程撤销原映射。若已重绑，保护新关系，禁止按用户单键清空。 | 即时／共同 |
| [couple_unlink_requests](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/couple_unlink_request.py#L23) · 10 | requester_user_id、responder_user_id | 先协调未决请求与终态，避免悬空待办。只保留必要的状态、时间与审计依据。 | 审计 |
| [couple_lifecycle_events](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/couple_lifecycle_event.py#L19) · 6 | actor_user_id、request_id | 限制查阅，去除非必要关联，保留最小事件证据。 | 审计 |
| [couple_operation_idempotency](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/couple_operation_idempotency.py#L21) · 9 | actor_user_id、operation、key_digest | 保留必要的防重放摘要至安全窗口结束。删除前证明旧键无法重新触发。 | 防重放 |
| [decisions](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/decision.py#L26) · 28 | 历史成员侧、created_by、outcome_reported_by | 按原 A/B 侧处理本人方案及理由。按报告人处理 satisfaction_score、would_repeat、resolved。标题、说明、最终决定和推荐理由检查复制内容。 | 个人／共同 |
| [decision_constraints](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/decision_constraints.py#L11) · 11 | submitted_by、side、case_id | 核对旧关系侧别后处理本人约束，检查推荐解释中的预算、时间等派生值。 | 个人 |
| [outcome_reviews](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/outcome_review.py#L18) · 8 | user_id、case_id | 单独处理本人评分、意愿、解决状态和时间。确认／异议对共同结果的影响另核，禁止改写伴侣评价。 | 个人／共同 |
| [outcome_revisions](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/outcome_revision.py#L17) · 14 | old_reported_by、revised_by、revision | 按旧报告人处理 old_reporter_*。按作者及内容复核修订理由、前后决定文本，保留必要版本链。 | 个人／共同 |
| [outcome_review_archives](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/outcome_review_archive.py#L16) · 9 | user_id、case_id、revision | 跨全部历史版本处理本人评价及时间信息，保留另一方内容隔离。 | 个人／共同 |
| [compromise_records](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/models/compromise_record.py#L23) · 6 | compromising_user_id、supported_user_id、confirmed_revision | 从旧关系汇总和历史视图隔离，检查双方关联。不能安全拆分时限制整条记录，禁止把原贡献转记给新账号。 | 共同 |

**版本错位风险**　[修订服务](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/backend/app/services/outcome_revisions.py#L69-L102)将旧版 n 的个人反馈归档为 n，同时将旧报告人快照保存到修订 n+1。只按相同版本号关联会漏查。应分别枚举两个表，再按原案件、原作者及版本关系核对。若作者或版本链不一致，暂停受影响记录。

**重新注册风险**　[PR #105 身份校验](https://github.com/ccczzzh/CoupleJudge/blob/09e8f494d2357e4eda679a99a4b1f2e5114d14b9/backend/app/services/g02_account_closure_candidate.py#L35-L59)仍依赖原身份。关闭后未重注册时查旧账号 wechat_openid，重注册后核对旧账号 closed_wechat_openid 和 closed_at。先核实替代凭证、旧请求回执和 G03 权利路径，再处置旧身份值。两列均缺少可用身份时不得推断核验成功。新账号即使 OpenID 相同也不得被处理。

## 3　建议期限与例外

下表为后台期限建议，仍待审。第 1.1 节的历史区 30 天不访问规则不代表后台期限已经批准。它们没有法律效力，也不授权清理现有备份。按自然日计算，核准日指针对具体对象作出处置决定的日期。普通在用数据按用途存续，目的终止或核准删除取较早触发点，不能以未提出申请为由永久保存。

| 类别 | 起算及建议上限 | 到期动作与依据 |
|---|---|---|
| 即时、凭据、设备缓存 | 授权终止立即失效。已失效摘要建议 7 日内清理 | 仅预留短期故障核查。客户端清除令牌与可控缓存，离线设备待下次启动复核。剪贴板及外部副本不承诺远程擦除。 |
| 个人内容、身份资料 | 触发后 30 日内完成或列明阻塞 | 留出跨表和副本复核时间。存在未决身份核验时限制原值，不能直接打断权利请求。 |
| 共同内容、派生数据 | 关系终止或一方请求后 30 日内完成拆分审查 | 可分离部分按个人期限处理。确需限制保留的部分每 30 日复核，必须逐项定终止条件与最晚日期，无依据不得滚动续期。 |
| 防重放 | 操作终态后暂定 30 日，须覆盖已批准的最长重复请求窗口 | 先验证旧请求不能再次生效。窗口未知或更长则暂停到期删除并修订期限。 |
| 操作日志、权利审计 | 日志产生后 30 日，权利请求结案后审计摘要 90 日 | 区分短期排障与争议追溯。禁止记录令牌、原始身份凭证、评分和反馈正文。恢复所需处置记录另按下行处理。 |
| 服务端导出副本 | 领取后即撤销访问，未领取建议生成后 24 小时失效并清理 | 对象存储、临时文件与下载链接一并核验。用户自行保存的副本不列入服务器清理成功范围。 |
| 新备份及恢复处置记录 | 新备份建议生成后 30 日到期，前提是满足批准的恢复目标。处置记录保留至最后相关副本不可恢复且核验完成 | 从在线清理前最后一份含该数据的副本单独计算。现有受保护 E/F 备份保持原样，未获批准不得改轮换或删除。恢复处置记录不得随旧快照回滚。 |

**2026-12-19 Owner 同意作为待验证方案（未生效）。** 复用上表原值：操作日志自生成起 30 日；用户数据权利请求的审计摘要自结案起 90 日；新备份自生成起暂按 30 日设计，须先核实恢复目标并通过隔离恢复验收。防止已清空数据重新出现的独立处置记录，保留到最后一份含相关数据的备份不可恢复、且完成核验为止；不能把它与 90 日审计摘要混用，也不能随旧快照回滚。上述期限与历史区的 30 天未访问规则互不替代。

其余期限与共同记录例外仍待审。验证时复用第 4 节：分别核对日志、审计和备份的起算/到期边界；确认短期日志不保留多余隐私信息；先证明可恢复，并在隔离恢复中证明已清空内容和旧权限不会重新可见。若证据缺失或核验失败，停止启用清理并保留受保护副本。此方案不授权调整现有备份、开启自动清理或执行任何删除。G05 告知须以实测能力为准。

## 4　仅补缺口的验收场景

以下均未执行。将来复用现有关系与修订夹具，实际数据库、恢复和删除须单独授权。

| 场景 | 判定条件 |
|---|---|
| A 关闭后重新注册，B 仍在使用 | 仅旧 A 进入处置范围。新 A、B 及其新关系内容不变。旧凭证失效，核验失败无写入。 |
| 两轮修订，A、B 均评价 | 检查当前记录、旧版 n、修订 n+1、旧报告人副本及派生文本。B 的评分及版本归属不变。无孤儿行。 |
| 申请与导出、重绑、修订并发 | 提交前复核原身份、原关系和版本。发生变化停止并重新核对。不下发旧导出，不误删新数据。 |
| 请求重复或提交响应丢失 | 同请求返回原回执，载荷冲突拒绝。结果不明先只读核对，禁止盲重试。最小审计记录请求编号、核验结果、范围、时间、结果、例外和复核日期。 |
| 历史区到期、主动清空与后台例外 | 解绑成功后提示；未到 30 天不清空，有效访问才重置。到期与访问并发时复核最后访问；取消不写入，主动/自动清空都只影响本人且不可重复。受保护副本和仍有依据的例外保持受限，核对缓存、导出及日志。 |
| 恢复旧快照 | 在隔离区核对快照时间与独立处置记录，先重施访问限制和已核准处置，再检查旧身份、历史反馈、缓存及汇总。处置记录缺失或验证失败时禁止恢复对外服务。 |

### 4.1　恢复旧快照：P0-28 隔离验收合同（设计候选，未执行）

本节只细化上表“恢复旧快照”的证据和停止点，不重复开户、修订、解绑、迁移或普通备份测试。复用 [现有备份/恢复候选 `b4_3c2a_backup_restore_r3.py`](https://github.com/ccczzzh/CoupleJudge/blob/669271d46ab7630f2bbee81f6e466d2b7c84598c/Testing/Scripts/b4_3c2a_backup_restore_r3.py) 的制品校验、结构与记录比对方法；原候选在自身范围内的结果不能证明独立目标恢复或隐私处置重放。原样保留 §1.1、§3、现有 E/F 副本及 G02/G03 前置条件。

**试验前（Owner 另批）：** 固定代码、schema、备份清单和试验输入，确认独立的合成源及恢复目标、独立处置记录的来源及可读性，以及恢复目标（最大可接受数据损失 RPO、最大可接受恢复耗时 RTO）。沿用[生产架构草案](../deployment/BTWN_Step6_80_58_Production_Architecture_Plan.md)的指标定义，不把草案值当作已批准目标。恢复耗时按获批的起点计至满足开放条件，处置重施及验证均计入，不以导入完成作为终点。隔离环境不对外，不连接真实客户端，不读或修改旧库、历史数据和受保护备份。

| 场景 | 必须提交的证据及通过条件 |
|---|---|
| 恢复点与 30 日候选窗口 | 记录已批准的目标、备份生成时间、可恢复时间点、恢复开始和达到开放条件的时间。在合成窗口内覆盖最旧仍可选恢复点及将到期／临界样本，证明仍有满足目标的恢复点，恢复结果满足批准的损失与耗时上限。单次导入成功、哈希相等或单个快照可读都不足以批准 30 日。 |
| 旧快照包含之后已清空的记录与之后已撤销的访问 | 用原关系 A/B 合成夹具：先建立两类可见对象并冻结旧快照，再记录 A 的清空与撤权；保留 B 仍应可见的对照片段。隔离恢复后，在任何对外暴露之前应用已核准处置；用原成员 A 的有效验证身份和旧会话分别检查详情、列表、适用缓存／导出及派生汇总，均不得恢复已移除的内容或权限。B 应保留的内容与未受影响对照保持不变，不把“所有人都读不了”当作通过。 |
| 回滚不会丢失独立记录 | 核对该记录并非来自被恢复的快照；固定快照与处置流水覆盖的区间，并在恢复时确认快照之后至拟开放前的适用处置均已纳入、核验无缺口。相同处置再次核对不得改变归属或重复产生处置效果。只有最后一份含相关数据的备份已不可恢复，且完成核验后，才可结束该记录的保留；不套用 90 日审计摘要。 |
| 停止演练 | 以至少一份缺记录／覆盖不全的样本，以及一份校验不符或恢复失败的样本，确认流程拒绝对外开放、不启用清理、不改现有备份。留下故障点与脱敏证据，隔离目标继续保持关闭；未知结果只读核对，不盲重试。 |

**交付与判定：** 执行人记录候选版本、备份与恢复目标标识、制品校验值、时间及抽样断言，只提交脱敏摘要；审核人对照固定输入核验。缺记录、目标、隔离证明或任一断言时不得登记范围通过。方案文档可先审核，不构成执行许可、期限启用或 G04/G05 验收。操作日志及权利审计摘要的最小化与到期验证仍按 §3 单列，不借恢复结果关闭。

[PR #125](https://github.com/ccczzzh/CoupleJudge/pull/125) 收录本草案与进度说明。历史区产品方向已确认，技术实现和运行验收未执行；其余期限仍待审，不是合规或上线批准。
