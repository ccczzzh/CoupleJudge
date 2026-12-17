# CoupleJudge · P0-28 数据删除、匿名化与保留矩阵

2026-12-17　｜　B5.4、B5.7、B5.8 设计建议　｜　待 Owner 审定，未生效

**结论**　现有访问规则可复用。旧身份核验、共同记录拆分、备份恢复后的删除重放仍缺验收依据。保持 G02 BLOCKED、G04/G05 OPEN、V1 NO-GO。本文没有执行权限。

依据 [主清单](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/TODOLIST.md)、[访问政策](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/docs/ss/BTWN_V1_0_Step05D_Data_Access_Policy_2026-11-15.md) 与 [PRI-02.4–02.8](https://github.com/ccczzzh/CoupleJudge/blob/cfffaad50f503497db75ab7a55b2450e4402b799/docs/security-privacy/SECURITY_PRIVACY_TASK_BREAKDOWN.md#L135-L139)。主线 `cfffaad50f503497db75ab7a55b2450e4402b799`。PR #105 候选单列，不计入主线。复用上轮 153 字段盘点，不重复测试。

## 1　先确定谁有权处理哪一份数据

| 状态 | 访问和处置边界 |
|---|---|
| active | 维持双方原授权和揭示条件。私人反馈仅本人。普通登出只撤销相应会话。 |
| paused | 已授权的历史共同结果有限只读，本人反馈只读。暂停爱情银行及共同业务写入。 |
| unlinked | 旧 ID、旧会话均不得通过共享接口读旧关系。个人请求走独立身份核验。解绑不触发物理删除。 |
| rebound | 原关系、旧账号与新关系、新账号隔离。原成员再次配对也不继承历史权限。 |
| 删除申请待核 | 以下为建议。近期认证后锁定旧账号、关系、目标范围及请求编号。拒绝伪造或过期申请。申请本身不改变另一方权利，未核验不做破坏性处理。 |
| 核准处理至结案 | 限制目标访问，协调未决导出及关系变更。分别记录在线处置、例外限制和备份待到期。仅在对应证据齐全后报告该范围完成。 |

共同内容先拆分本人私有部分。无法拆分或存在保留义务时限制访问，记录理由、复核日期与责任人。不得清空伴侣数据或恢复旧关系访问。通知只披露必要的服务变化，不披露私人反馈、申请理由或安全退出细节。可通过关联键、文本或时间线重新识别的记录仍需保护，替换姓名或散列 ID 不足以证明匿名化。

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

以下数字仅供比较和审定。仓库未给出覆盖这些类别的统一生效期限。它们没有法律效力，也不授权清理现有备份。按自然日计算，核准日指针对具体对象作出处置决定的日期。普通在用数据按用途存续，目的终止或核准删除取较早触发点，不能以未提出申请为由永久保存。

| 类别 | 起算及建议上限 | 到期动作与依据 |
|---|---|---|
| 即时、凭据、设备缓存 | 授权终止立即失效。已失效摘要建议 7 日内清理 | 仅预留短期故障核查。客户端清除令牌与可控缓存，离线设备待下次启动复核。剪贴板及外部副本不承诺远程擦除。 |
| 个人内容、身份资料 | 触发后 30 日内完成或列明阻塞 | 留出跨表和副本复核时间。存在未决身份核验时限制原值，不能直接打断权利请求。 |
| 共同内容、派生数据 | 关系终止或一方请求后 30 日内完成拆分审查 | 可分离部分按个人期限处理。确需限制保留的部分每 30 日复核，必须逐项定终止条件与最晚日期，无依据不得滚动续期。 |
| 防重放 | 操作终态后暂定 30 日，须覆盖已批准的最长重复请求窗口 | 先验证旧请求不能再次生效。窗口未知或更长则暂停到期删除并修订期限。 |
| 操作日志、权利审计 | 日志产生后 30 日，权利请求结案后审计摘要 90 日 | 区分短期排障与争议追溯。禁止记录令牌、原始身份凭证、评分和反馈正文。恢复所需处置记录另按下行处理。 |
| 服务端导出副本 | 领取后即撤销访问，未领取建议生成后 24 小时失效并清理 | 对象存储、临时文件与下载链接一并核验。用户自行保存的副本不列入服务器清理成功范围。 |
| 新备份及恢复处置记录 | 新备份建议生成后 30 日到期，前提是满足批准的恢复目标。处置记录保留至最后相关副本不可恢复且核验完成 | 从在线清理前最后一份含该数据的副本单独计算。现有受保护 E/F 备份保持原样，未获批准不得改轮换或删除。恢复处置记录不得随旧快照回滚。 |

需 Owner 决定共同记录例外、各类期限与备份恢复目标。数字分别对应故障核查、跨表处理、争议追溯及恢复窗口的初始估计，尚无运行数据支持。审批前维持现有保护。G05 告知须以实测能力为准，说明保留原因、到期时间、申请渠道、例外和实际结果。

## 4　仅补缺口的验收场景

以下均未执行。将来复用现有关系与修订夹具，实际数据库、恢复和删除须单独授权。

| 场景 | 判定条件 |
|---|---|
| A 关闭后重新注册，B 仍在使用 | 仅旧 A 进入处置范围。新 A、B 及其新关系内容不变。旧凭证失效，核验失败无写入。 |
| 两轮修订，A、B 均评价 | 检查当前记录、旧版 n、修订 n+1、旧报告人副本及派生文本。B 的评分及版本归属不变。无孤儿行。 |
| 申请与导出、重绑、修订并发 | 提交前复核原身份、原关系和版本。发生变化停止并重新核对。不下发旧导出，不误删新数据。 |
| 请求重复或提交响应丢失 | 同请求返回原回执，载荷冲突拒绝。结果不明先只读核对，禁止盲重试。最小审计记录请求编号、核验结果、范围、时间、结果、例外和复核日期。 |
| 到期前、到期时及保留例外 | 在界限前保护记录，到期只处理符合条件的数据。受保护副本和仍有依据的例外保持受限。检查缓存、导出、错误日志及对象副本。 |
| 恢复旧快照 | 在隔离区核对快照时间与独立处置记录，先重施访问限制和已核准处置，再检查旧身份、历史反馈、缓存及汇总。处置记录缺失或验证失败时禁止恢复对外服务。 |

[PR #125](https://github.com/ccczzzh/CoupleJudge/pull/125) 收录本草案与进度说明。设计待审，未作实施、运行验收、合规或上线批准。
