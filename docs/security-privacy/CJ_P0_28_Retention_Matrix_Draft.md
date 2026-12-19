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

### 4.2　Cloud SQL 8.0.46 等效目标验证（离线设计候选，未实施）

**授权与边界（2026-12-19）：** Owner 仅批准最小离线设计及费用核定；没有开通、连接、运行、迁移、恢复、清理、部署或上线权限。§4.1 和既有 G02/G03、R2E/H3、FIFO 及受保护备份门禁保持原样。Cloud SQL 只能候选为独立数据库目标；其证据不可替代 Windows/WSL/Docker 引擎身份、H3 网络包或真实双账号设备验收。不新建 VM。候选环境的项目和实例身份目前均未分配。

**固定复用对象：** [PR #105 固定提交](https://github.com/ccczzzh/CoupleJudge/commit/09e8f494d2357e4eda679a99a4b1f2e5114d14b9) 的 [Alembic 入口](https://github.com/ccczzzh/CoupleJudge/blob/09e8f494d2357e4eda679a99a4b1f2e5114d14b9/backend/migrations/env.py)（Blob `fc741c7ef0853608597d567169eaf16b9f45c243`）、[0009 实现](https://github.com/ccczzzh/CoupleJudge/blob/09e8f494d2357e4eda679a99a4b1f2e5114d14b9/backend/migrations/g01_mysql_implementation.py)（`9c6e6ce5019282a2ce34960911e537ba92c59e65`）、[0010](https://github.com/ccczzzh/CoupleJudge/blob/09e8f494d2357e4eda679a99a4b1f2e5114d14b9/backend/migrations/versions/0010_g02_account_closure.py)（`7f00a1c7126afc18392075575efdff14cd8fd43a`）和账户注销/既有锁顺序；B4 恢复脚本与 [Reusable 固定副本](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/0fc3aaccfcbb502398257014559a8f62551f0d30/categories/database/candidate/CoupleJudge/B4_20261125/patches/b4_3c2a_backup_restore_r3.py) 同 Blob `f6e18341b16b2f4c234b7e9c3e6c8a698da31d13`，仅复用制品完整性、结构、有效元数据及记录比对；不照搬 Docker Exec／同容器恢复。PR #105 未合并，非主线已验收业务。保留 [独立 MySQL 入口安全锁](https://github.com/ccczzzh/CoupleJudge/blob/09e8f494d2357e4eda679a99a4b1f2e5114d14b9/backend/migrations_mysql/env.py)。

| 最小设计项 | 拟采用的等效检查（均未执行） |
|---|---|
| 环境 | 独立演练项目，伦敦 europe-west2；两个单区 Enterprise 8.0.46 实例（源、独立恢复目标），合成数据、无公网 IP、私网作业、无真实客户端。固定项目编号、VPC、实例资源名/创建身份、私网地址、服务端身份及数据库标识；恢复前后目标分别核对。控制面身份不能仅靠可复用名称，SQL 会话核验 server_uuid 等可观测标识与固定目标一致；如恢复改变身份按新目标重新核验而非继承。 |
| 最小适配面 | 现有 env.py 及 0009 内部都绑定 localhost／受控容器。后续另批代码候选时仅把目标证明提取为共享、失败关闭的检查边界（保留原本机分支及全部断言），云端显式分支必须接受经核验的真实连接上下文，而非任意布尔标记、伪造 Docker inspect 或 localhost 代理。0009/0010 DDL、预检、回填、触发器及禁止破坏性 downgrade 不变；不解锁现有生产迁移入口。未验证前所有云端分支拒绝。 |
| 一次授权与绑定 | 复用 R2E/既有一次消费原则（CJ-LL-116/117），授权绑定候选 commit/blob/镜像 digest、项目/实例/代际、数据库、操作阶段、作业执行身份、nonce、期限和具体输入备份 ID。独立持久状态原子消费、拒绝二次调用；先只读核实，写入前消费并重新核实，同一已认证 SQL 连接执行目标检查和 DDL，不允许透明重连后继承授权；预检、写入和独立证据读取均绑定同一目标代际。环境修改/重建权与运行服务账号分离，演练期间受控变更栅栏；连接失效、配置漂移、代际/权限不明、回执丢失立即停止、保留证据，只读对账且不自动重发。无法证明跨控制面和数据面身份时禁止执行。Cloud Run Job 单 task、maxRetries=0、限时、固定镜像；并发业务测试在同受控执行内用独立连接，非多次派发。 |
| MySQL 语义与权限 | [指定 8.0.46](https://docs.cloud.google.com/sql/docs/mysql/db-versions)，不接受浮动版本或维护升级后旧证据；检查 InnoDB、utf8mb4/utf8mb4_0900_bin、列级 utf8mb4_bin、STRICT_TRANS_TABLES、FK=1、READ COMMITTED、真实行锁及 schema revision。分别最小授予合成库迁移、业务读写及证据只读权限；不得给作业云项目管理员或保留全局高权限。Cloud SQL [用户限制](https://docs.cloud.google.com/sql/docs/mysql/users) 不提供 SUPER/FILE；[启用 binlog 时触发器配置](https://docs.cloud.google.com/sql/docs/mysql/diagnose-issues) 需核准 log_bin_trust_function_creators=on 的限定影响、TRIGGER 权限与 DEFINER 恢复后的有效性，不能删除四个触发器或关闭约束/日志以通过。保留原有审计不可修改触发器；涉及审计保留例外须按既有 §3 单列，不以重施删除绕过。 |
| 私网与恢复 | [Direct VPC](https://docs.cloud.google.com/run/docs/configuring/vpc-direct-vpc) 私网 egress 全路径限制为已授权 SQL/必要控制面/独立记录，不给公共服务入口；认证加密连接须同时核对实例身份（不能仅看端口/代理）。源和目标生命周期、备份标识及恢复操作独立授权；目标空/专用且不同于源，恢复前后复核无公网、TLS、网络、账号、flags、备份配置及有效元数据；[官方恢复](https://docs.cloud.google.com/sql/docs/mysql/backup-recovery/restore) 可能重设参数/用户/网络配置，禁止默认信任或覆盖源。G02 仍先验证 0009 备份独立恢复，再实际 0010、事务/回滚；G04 仅在适用 G02/G03 依赖通过后按 §4.1。 |
| 独立处置与开放 | 优先平台原生持久对象（独立于被恢复实例），合成范围内可用带 generation 条件写入的单一受控对象维护连续水位/操作 ID/恢复关闭状态；正式实现须证明持久性、最小权限、旧版本不可替换及记录保留，重复提交无额外效果。所有合成处置生产者和模拟开放入口受同一栅栏；最终核验绑定固定目标版本和连续水位，目标写入冻结，原子比较/切换；新增处置先关闭/失效原核验，纳入重施，核验失败不得开放。只读两次流水或仅对象 CAS 而没有目标写入/访问约束不算屏障；实际服务仍不开放。 |
| 新证据 | 先补仅受影响的离线正反例（错误实例/重建代际、伪造标记、版本/权限/网络偏差、过期/已消费授权、连接替换和未知回执皆拒绝）；后续专项批准的实际环境核对、0009/0010、真实 InnoDB 并发与回滚、四触发器正反断言和独立恢复；再按 §4.1 核对 A 不复活、B 保持可见、记录连续/幂等、开放前新增记录正反例及 RPO ≤24h／RTO ≤4h（计至具备安全开放条件）。保留失败和未执行，旧本机证据不作云端实测。 |

**费用预估（USD、未批准，2026-12-19）：** 候选按需单区 Enterprise，每实例 1 vCPU／3.75 GiB RAM／10 GiB SSD（两实例），不采用无 SLA 的共享核作为默认目标；不假定试用或免费额度。伦敦计算参考 [区域 MySQL 单价](https://costfluent.com/tools/databases/gcp/enterprise)（第三方，约 $0.0496/vCPU-h、$0.0084/GiB-h），存储暂按 [英国公开历史价表](https://assets.applytosupply.digitalmarketplace.service.gov.uk/g-cloud-14/documents/92315/595305538501227-pricing-document-2024-05-07-1338.pdf#page=50) $0.204/GiB-month 作估算（非当前官方报价）；[Job 公开示例价](https://cloud.google.com/run/pricing) $0.000018/vCPU-s、$0.000002/GiB-s，仅作参考。两实例各 48h：计算 $7.79、20 GiB 磁盘按 730h/月摊算 $0.27、1 vCPU/2 GiB Job 合计 4h 约 $0.32，合计约 $8.38，未含备份/PITR、对象/镜像、日志、密钥、网络、税费及费率差异；暂建议短期费用申请上限 $25（非已批准、非硬性账单封顶）。若一源保留 720h、恢复目标 48h，基础计算+磁盘+Job 约 $64.75，加备份等；两实例均持续 720h 则约 $121.12，均未计扩展支持。短期合成时间窗口不能证明 30 日真实物理到期；实际留存验证须单独核价和批准，不默认长期运行。

**费用门禁：** [版本政策](https://docs.cloud.google.com/sql/docs/mysql/db-versions) MySQL 8.0 自 2027-01-01 进入扩展支持；若跨期依伦敦当期费率另计（[官方示例](https://cloud.google.com/sql/pricing) 首两年 $0.07/vCPU-h，仅敏感性参考，两实例各48h 增约 $6.72，不是伦敦承诺价）。[备份配置](https://docs.cloud.google.com/sql/docs/mysql/backup-recovery/backup-options) 中自动、按需、PITR 留存不同；按需备份不会自动按 30 日到期，Enterprise 日志窗口最多7日与30日备份窗口不等价；必须确认采用的备份类型、位置、数量和留存实际成本。[支出上限适用服务](https://docs.cloud.google.com/billing/docs/how-to/budgets-spend-caps) 当前包含 Cloud Run 而不包含 Cloud SQL，且既有持久资源不保证被暂停；预算告警不是硬封顶。实际开通前须以 [官方定价计算器](https://cloud.google.com/products/calculator) 核定当前伦敦 SKU、账单币种/税、配额、磁盘上限、留存和到期后的专用资源处置授权及费用停止责任人；无法核实或限制时 HOLD，不开通。不得自动清理受保护对象。当前只是成本模型，未读用户账单、未取得有效精确报价或承诺价格。

**停止点：** 本次仅离线设计，独立审核 PENDING，所有云端实测 NOT EXECUTED，正式等效认可、实际费用与开通均 HOLD。后续限定设计审核后才能申请最小适配代码批准；实际开通、实机验证、一次性迁移/恢复分别审批，不改变主线运行基线。

[PR #125](https://github.com/ccczzzh/CoupleJudge/pull/125) 收录本草案与进度说明。历史区产品方向已确认，技术实现和运行验收未执行；其余期限仍待审，不是合规或上线批准。
