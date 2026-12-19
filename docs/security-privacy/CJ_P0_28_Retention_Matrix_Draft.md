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
| 回滚不会丢失独立记录 | 处置流水独立于被恢复的快照，固定快照版本、流水起点和已核验水位（或等效连续边界），证明覆盖不中断。重复重施须与首次成功后的状态一致：本人及原关系归属、处置范围和 B 应保留内容不变，不重复删除、不产生额外副作用或重复业务审计。只有最后一份含相关数据的备份已不可恢复，且完成核验后，才可结束该记录的保留；不套用 90 日审计摘要。 |
| 最终开放屏障（Open Gate） | 恢复目标始终隔离关闭。以可验证的原子切换、写入栅栏或等效机制，使最终核验与开放之间没有盲区：开放必须与已核验的目标版本、截至实际切换的连续处置水位一致，且所有适用处置已重施并校验，无未处理记录。首次核验后新增的处置必须纳入、重施并重新核验，旧通过结果不得用于开放；仅再读取一次流水不算屏障。若无法证明覆盖连续、最终水位与目标版本一致，或新增处置未处理、重施或校验失败，保持关闭，不启用清理、不改受保护备份；结果不明只读核对，不盲重试。 |
| 最终核验与开放之间新增处置（合成验收，未执行） | 沿用上面的 A/B 夹具，首次重施及核验通过后、开放前新增 A 的清空或撤权，并覆盖贴近切换的时序。正例须证明屏障捕获新增记录、完成重施和复核，且仅在通过后才允许开放；用 A 的有效验证身份及旧会话复核详情、列表、适用缓存／导出和派生汇总均不复活，同时保留 B 和未受影响的正向对照。负例使新增记录不可确认或无法重施，必须继续关闭，首次核验通过也不能授权开放。 |
| 停止演练 | 以至少一份缺记录／覆盖不全的样本，以及一份校验不符或恢复失败的样本，确认流程拒绝对外开放、不启用清理、不改现有备份。留下故障点与脱敏证据，隔离目标继续保持关闭；未知结果只读核对，不盲重试。 |

**交付与判定：** 执行人记录候选版本、备份与恢复目标标识、制品校验值、时间及抽样断言，只提交脱敏摘要；审核人对照固定输入核验。缺记录、目标、隔离证明或任一断言时不得登记范围通过。方案文档可先审核，不构成执行许可、期限启用或 G04/G05 验收。操作日志及权利审计摘要的最小化与到期验证仍按 §3 单列，不借恢复结果关闭。

### 4.2　GitHub Actions £0 独立 MySQL 等效目标（优先离线设计候选，未实施）

**Owner 决定（2026-12-19）：** 暂缓付费 [Cloud SQL 候选 #134](https://github.com/ccczzzh/CoupleJudge/blob/4cd2b64e9dc418d5618992fa54779b7c4c96d59b/docs/security-privacy/CJ_P0_28_Retention_Matrix_Draft.md)，原候选保持草稿备选，不并行建设；本节基于已合并 §4.1，仅设计既有 P0-26/G02 与 P0-28/G04 的共同隔离目标，不新增 P0，不授权启用/触发 Actions、创建资源、下载镜像、迁移、恢复或发布。R2E/H3、FIFO、G02/G03、受保护库及备份原门禁不变。两条环境候选不同时进入实施。

**复用、非通过：** [#130 固定源码](https://github.com/ccczzzh/CoupleJudge/blob/803444ad37ef6447ff3f2ae3577d797ae205e993/Development/Review/Persistent_MySQL_R1_20261215/HostedLinuxTransport/p026-hosted-transport.review.yml) 和 [公开合成夹具](https://github.com/ccczzzh/linux-transport-fixture/blob/ecf9b83d21957438eb3b58aa4c335d675d3595bf/review/linux-transport-fixture.review.yml)（Blob `63d639f109fd9c5ea5350a83d3b161f9dd19573d`）保持非工作流路径、原五分钟适用范围；仅复用 peer/PID 代际绑定、不同端点拒绝、失回执即停及单次授权设计。现有夹具只测合成 marker，禁 bridge/iptables，Exec 解析器只认固定 marker；不能直接用于 MySQL、一般 Exec 输出或 H3。 [B6.3 方法记录](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/categories/database/candidate/CoupleJudge/B4_9B6D_INTERNAL_MYSQL/VALIDATION_B6_3.md)（Blob `f1f22764d60d8e2f4899145adde1b39a73f726d2`）复用网络命名空间 helper/固定源/空库校验，历史直接 upgrade 不证明 CLI revision。 [#105 固定候选](https://github.com/ccczzzh/CoupleJudge/commit/09e8f494d2357e4eda679a99a4b1f2e5114d14b9) 的 env.py `fc741c7ef0853608597d567169eaf16b9f45c243`、0009 实现 `9c6e6ce5019282a2ce34960911e537ba92c59e65`、0010 `7f00a1c7126afc18392075575efdff14cd8fd43a`、注销业务及测试原样复用。§4.1 B4 与 [Reusable 副本](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/0fc3aaccfcbb502398257014559a8f62551f0d30/categories/database/candidate/CoupleJudge/B4_20261125/patches/b4_3c2a_backup_restore_r3.py) 同 Blob `f6e18341b16b2f4c234b7e9c3e6c8a698da31d13`，只复用制品完整性、schema/有效元数据/行比较及 A/B 原夹具，不复用同容器恢复或旧验收结论。

| 最小设计项 | 候选等效条件（全部待实现、实测及独立审核） |
|---|---|
| 独立目标 | 公开主仓库标准 github-hosted ubuntu-24.04，单 job、非 self-hosted。单独受控 daemon（不使用默认 socket、独立 data/exec root、无生产挂载），源 S 与恢复目标 T 独立容器 ID/创建代际、数据目录/卷 ID、MySQL server_uuid、唯一运行标签；相同库名也不得共用资源/身份。优先评估 B6.3 的每目标无外联网络命名空间 + 单目标只读源码 helper（network container:已核验完整 ID），保留 localhost SQL 语义但无发布端口、无 host network、无 socket 挂载、无跨 S/T 路由。可评估更严格的 network none + loopback，仅在项目认可其等效及实际隔离证据后采用；如确需内部 bridge，受控 daemon 新网络配置必须单独审查，不能照搬 #130 禁 iptables 设置或仅凭 internal 标签。下载/依赖准备须经审批在隔离写入前完成；验证实际 IPv4/IPv6、DNS、host/LAN/外部及目标间拒绝与授权本地 SQL 的正向路径；此非 Windows H3 验收。 |
| 绑定、迁移入口 | env.py 当前要求 B4 inspect、发布 127.0.0.1 端口映射、固定 image config ID `sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b`、库/用户/charset、proof/nonce 与 backend 路径；0009 内部重复验证 localhost、库/用户和 marker。不得伪造 inspect、直接设 marker、使用代理或仅改 URL。后续另批最小适配：独立 hosted 合成 proof 分支，由受信控制器使用 #130 绑定传输核验 daemon 代际、容器/镜像/网络/挂载/命名空间身份，再向已绑定的一次性非特权 helper 交付不可替换的限定证明（不暴露 Docker socket）；helper 检查自身网络命名空间与真实 SQL 会话及 server_uuid 对应、目标代际和授权有效，严格保留原本机分支、0009 内部校验与 0010 DDL/禁止 downgrade。用真实 Alembic CLI，不调用 upgrade 或 stamp 冒充 revision。控制器及独立 Exec 必须同一核验 daemon、连接前验证 peer，新的 Exec 输出协议需限长、完整退出状态及独立审核；连接、目标或 proof 不可证明即拒绝。保持独立 MySQL 生产迁移入口禁用。 |
| 镜像/SQL | Docker [官方 8.0.46 标签](https://hub.docker.com/_/mysql/tags?name=8.0) 仅证明发行存在；固定 linux/amd64 完整 manifest 平台 digest 并实核 image config ID 与历史 pin（不把 tag、短 digest 当 config ID）。若不匹配，必须另批精确基线及受影响验证，禁止浮动标签。核实 runner image、依赖锁、磁盘余量、实际 VERSION()=批准的 8.0.46 构建、InnoDB、utf8mb4/utf8mb4_0900_bin、列级 utf8mb4_bin、STRICT_TRANS_TABLES、FK=1、READ COMMITTED；最小库级迁移/业务/只读账号权限及四个 G01 触发器（含 DEFINER、不可变审计、正负断言）保持，不为通过关闭约束/日志/触发器。凭据仅在内存/受控临时文件中，禁止出现在日志/制品。 |
| 一次授权 | 先另批 #130 原限定传输实测（不重复开发），其 PASS 也不能自动释放 R2E。再对真实 MySQL 候选源码、目标差异及零费用条件独立审核。只允许 workflow_dispatch、固定 repository/ref/execution SHA+业务 source SHA+精确镜像 digest/config ID、actor/triggering_actor、run_id、run_attempt=1、单 job、并发门禁、标准 GitHub-hosted ubuntu-24.04；Protected Environment 的专用短期 Grant 仅作为 Environment Secret（非 workflow_dispatch 输入），批准前禁止 job 执行或读取 Secret。`github.sha` 是本 workflow_dispatch 所选运行 ref 对应的提交，`github.workflow_sha` 是实际 Workflow 文件对应的提交，`github.workflow_ref` 包含仓库、Workflow 文件路径及其 ref；各字段分别固定、分别核验，不用 execution SHA 推定 Workflow SHA，也不把二者当同一字段。独立 AI 审核与 Owner 单次运行授权分开：先由未参与本次候选开发/修改的独立 AI 会话固定并记录 repository、`workflow_path`（仓库内 Workflow 文件路径）、`workflow_ref`、`workflow_sha`、执行 ref、`github.sha`（execution SHA）、业务 source SHA、精确镜像 digest/config ID、适用目标、审核记录 ID/内容 hash、审核时间、授权范围及对应证据，签发限定 PASS_SCOPED（复用 R2E 的审核身份声明、精确审核内容 hash/时间及后续 Grant 绑定）；同一 GitHub 账号可承载独立会话审核记录，但不具备原平台级身份隔离、不能阻止 Owner 自行改变配置，不声称技术安全等效于原独立平台审批。Owner 已决定仅取消第二个 GitHub 身份的强制运行审批；保留 Protected Environment 的启动前等待和凭据释放门禁，候选配置为 Owner 唯一 Required reviewer，仅在该专用 Environment 关闭 `Prevent self-review` 以允许其正常批准本人发起的 Run，同时保持 `Allow administrators to bypass configured protection rules` 关闭，不放宽其他环境或仓库的审批设置，不把 Owner 的环境释放当独立 AI 审核。另批配置及实核前仍 HOLD：独立审核与零费用等前置条件满足、经 Owner 另批发起的 Run 进入待批准状态后，先由 Owner 核对该待批准 Run 的实际 Run ID、Workflow 路径/ref/SHA、执行 ref/`github.sha`、审核记录 ID/hash 及范围，确认与固定审核完全一致，不能取得待批准状态下可信 Workflow 身份证据即 HOLD（不通过 `github.sha` 猜测 `workflow_sha`）。再签发短期一次性 Owner Grant，精确绑定 repository、`workflow_path`、`workflow_ref`、`workflow_sha`、运行 ref/`github.sha`、业务 source SHA、精确镜像 digest/config ID、actor/triggering_actor、实际 `run_id`、`run_attempt=1`、审核记录 ID/hash/时间、目标资源、执行阶段、范围、nonce 和有效期；写入该 Environment 专用短期 Secret 后，才由 Owner 通过正常 Environment 审批释放 Job；未取得 Grant、配置不符、审批/授权漂移、无法证明 job 在释放前不能开始或读取 Secret，均 HOLD，已启动异常不自动重发。Job 获得 Environment Secret 后，在任何写入或资源创建前实核 repository、`github.workflow_ref`（含路径）、`github.workflow_sha`、运行 ref、`github.sha`、业务 source SHA、镜像 digest/config ID、实际 Run ID、attempt、actor/triggering_actor、目标/阶段/范围、审核记录 ID/hash、nonce 及有效期等与审核和 Grant 完全一致；不一致、缺失、漂移或任何身份无法证明立即 HOLD。保留实际分支保护、允许 ref/branch、禁止管理员旁路及所有其余既有安全门禁。Required reviewer、`Prevent self-review`、管理员旁路、Environment Secret、分支保护、允许 ref 和账单配置均未获得完整实证（此前只读：仓库 Public，Rulesets API 返回空数组，main branch protection 查询 403，Environment 配置及实际账单未核实；不据此推断分支保护不存在或已通过）；配置及释放时序实际证明前保持 HOLD。预先授权仅限定资源创建和阶段、范围、时间/nonce；新资源完整身份在写入前实核并与具体阶段/备份绑定、复用 R2E 的原子消费（运行内受控独占状态及持久提交，绑定唯一 run ID 与 `run_attempt=1`，Environment Secret 本身不会自动原子消费）；消费成功并再核实后才执行。`run_id` 在重跑时保持不变，必须同时强制 `run_attempt=1`，不可只用 Run ID 防重放。消费失败或结果不明保留证据、停止且不重新发送授权；不同 run ID、rerun、重复消费、漂移、断连、失回执、连接重建全部停止；不重发/自动重试，结果不明标记 `UNKNOWN_NO_RETRY` 并仅经另批只读核对。 |
| 顺序/恢复 | 实际环境与等效认可须先于写入。G02 先实际 CLI 0001–0009、核验 revision/四触发器、源一致性备份及独立 T 恢复（备份 hash/清单、schema/元数据/记录对照、目标身份前后确认，不覆盖 S），再真实 CLI 0010、InnoDB 事务锁顺序/并发/回滚。MySQL DDL 隐式提交，部分失败不得盲目重跑或破坏性降级。G02/G03 相应业务门禁未满足不得执行 G04 正式验收；不把合成业务当真实双账号双设备。若 G04 另次作业，前次 Runner 不保留数据库；只允许另批从固定合成输入重建必要前置，不将旧通过伪装为本次实例。 |
| 独立流水/Open Gate | 针对单次合成演练，使用受控 Runner 上独立于 S/T 数据目录及备份/restore 操作权限的持久文件（仅本 job 生命周期；写入者和恢复 helper 权限分离、独占锁、原子持久提交及连续序号/请求 ID、hash/覆盖边界），禁止由恢复工具修改或用备份覆盖。原 A/B 私人反馈和修订夹具；首次重施后保持关闭，所有处置写入者和模拟开放入口共用栅栏，冻结核验目标写入，连续水位/目标版本/已处理状态原子比较切换；开放后状态变更须先失效旧核验。按 §4.1 正反例核实新增处置被重施/复核、A 不复活、B 不误伤及幂等，失败关闭。该文件随 VM 消失，不能证明跨 VM/灾难持久性或保留至最后相关备份不可恢复；如正式等效要求跨运行独立记录或真实长期备份，须另批持久性目标，否则仅合成演练限定结论，G04/G05 不关闭；不使用公开 Actions artifact 作为生产处置流水。 |
| RPO/RTO | 已批准目标 RPO ≤24h / RTO ≤4h。固定可恢复点、独立合成事件时间和故障截点，按实际恢复完整性对账允许损失，不把删除已重施误作数据损失；用单调时钟从预先确认恢复起点至全部重施与 Open Gate 核验完成（非导入完成、非单纯任务计时），超过阈值 HOLD。GitHub [job 最长 6h](https://docs.github.com/en/actions/reference/limits)，单 job 总预算必须为准备、4h RTO、失败证据/结束留余量；不能分 job 重置计时或靠虚拟时间证明真实 30 日保留。用合成临界时间样本验证策略逻辑，不当实际长期保留实证。 |
| 零费用/证据 | 两仓当前 public；[官方标准 Runner 计费](https://docs.github.com/en/billing/concepts/product-billing/github-actions) 与 [规格](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) 支持 public 标准 Ubuntu x64 4 vCPU/16 GB/14 GB，计算新增 £0（非实付账单）。不使用 Larger Runner、付费存储/外部云资源、包发布、持久缓存或额外服务；默认仅输出限量脱敏原始判据/时间/ID/hash/结果及失败阶段到运行日志，保全必要的合成证据是否可在现有免费存储/留存内取得须预先核实，否则 HOLD，不丢证据换免费；不上载原始数据库、秘密、真实用户数据、全量环境或原始敏感日志。预检 public 可见性、runner 类型、计划/计费与硬停止配置、可用存储、证据保留/访问、保护环境及无其他收费依赖；用户账户计费/环境设置尚未实读。仓库改为 private 或保护不满足则暂停，不公开额外源码或降级审批。 |

**必须补的最小证据：** 对改变的 transport/连接身份/授权/网络/镜像检查做限定离线正反例（错误 peer、代际替换、跨目标/错 namespace、伪造 proof、旧 grant、重复/未知回执、版本及权限不符均拒绝），不重测历史未变化部分；后续另批实际 #130 合成 transport、真实目标/权限及 CLI、独立恢复/业务并发、§4.1 全部适用 A/B/流水/Open Gate/计时判据。正式验收方案须独立复核阶段权限与可持久保留证据，未获项目等效认可不得推进运行。P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 G04/G05 OPEN / V1 NO-GO。独立设计审核 PENDING，运行及费用实测 NOT EXECUTED，无工时扣减。

[PR #125](https://github.com/ccczzzh/CoupleJudge/pull/125) 收录本草案与进度说明。历史区产品方向已确认，技术实现和运行验收未执行；其余期限仍待审，不是合规或上线批准。
