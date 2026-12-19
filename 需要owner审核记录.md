# 需要 Owner 审核记录

记录时间：2026-12-18（UTC）。范围：从当前 P0‑26 到 V1.0 发行前 GO / NO‑GO（路线图第 1–20 步）；步骤号仅用于本次汇总，不是新 P0 编号。发行后第 21–23 步不在本轮范围。

- 依据：[主 TODO 恢复点](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/TODOLIST.md#L8-L17) · [G02 依赖](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/TODOLIST.md#L62-L72) · [其余发行门禁](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/TODOLIST.md#L1482-L1554) · [当前工时预测](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/RELEASE_EFFORT_ESTIMATE.md#L5-L15) · [复用规范与资产索引](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/INDEX.md)。
- 先核 P0，再查 CoupleJudge 与公共复用资产；只补当前缺口。不把旧版本/环境、隔离测试或源码审查当成发行证据。P1/P2 不执行，不新增 P0 或 Batch。
- 当前结论保持 **P0‑26 OPEN / G02 BLOCKED / R2E HOLD / FIFO NOT_RELEASED / V1 NO‑GO**。以下区分「开发方离线通过」「独立审核通过」「未执行」；三者不互相替代。

## 已做且成功

1. 核实 [linux-transport-fixture](https://github.com/ccczzzh/linux-transport-fixture) 是公开空仓；本轮未向它上传任何内容。复核 [PR #130](https://github.com/ccczzzh/CoupleJudge/pull/130) 仍为草稿，Base `9c352c865d5eef19e5cb978d57e4609956bb2b89`，固定 HEAD `803444ad37ef6447ff3f2ae3577d797ae205e993`，既有独立结论为 **PASS_SCOPED（源码增量）**。
2. 完成 P0‑26 独立仓库的离线适配，复用 [PR #130 固定源码](https://github.com/ccczzzh/CoupleJudge/blob/803444ad37ef6447ff3f2ae3577d797ae205e993/Development/Review/Persistent_MySQL_R1_20261215/HostedLinuxTransport/p026-hosted-transport.review.yml) 的四项断言：防意外唤醒、同引擎的检查/写入/独立 Exec、不同私有 socket 换代后的旧请求拒绝、注入丢回执后的不重发。只改仓库身份、环境/授权和合成命名，以及合成标记按实际字节长度写入。未复制 CoupleJudge 业务源码、历史、数据或凭证到新仓库。
3. 离线适配文件 `linux-transport-fixture.review.yml`（私下随交付消息提供，不是已上传的 Workflow）。字节 SHA‑256：`4172378954f0c7037bc9fc664090580b5667e71a7c93fc3146bac59ce7cb966a`。开发方检查：YAML/Bash/Python 语法通过；授权边界 7/7，HTTP Exec 帧离线用例 3/3，合成标记编译与字节核对通过。未实际运行 Docker 或 systemd，也没有生成新的独立审核结论。
4. 已完成的复用核查：保留主 TODO 中现有 R2E 严格资源绑定/一次授权/未知结果停止；G02 复用 PR #105 的服务、事务和迁移候选；F06 复用 PR #94 的隔离源码及限定证据；其余按原 TODO 的历史证据地图只补缺口。建议后续只在 TODO 第 15–16 行补 PR #130 的四项复用和独立空仓去向，不另起清单。本轮未改主 TODO。预测值不扣减。

## 做过但未成功

- 初次离线授权矩阵在「新 run ID」用例报错；定位到临时测试脚本未传入变更后的测试环境变量。修正测试脚本后 7/7 通过。这不是 GitHub Actions 运行失败，也不是对真实部署规则的验证。
- 之前在个人私有仓库上核实强制独立审阅门禁的方案不可用；不要把公开主仓库当作绕过手段。独立空仓虽已就绪，**审批环境、独立审阅者及实际保护设置仍未配置或验证**。本轮无失败的实机运行，也没有进行运行重试。

## 发行前逐步状态（按依赖，不是批准顺序）

| 步骤 | 现有 P0 范围 | 状态及下一缺口 |
|---|---|---|
| 01 | P0‑26：复用与离线适配 | **离线已通过，待独立增量审核**；PR #130 原四项复用，无实机结果。 |
| 02 | P0‑26：候选/公开范围/运行门禁 | **部分完成**：字节已固定和离线自查；独立增量审核、Owner 公开批准、保护规则及零超额条件均未完成，不启用。 |
| 03 | P0‑26：托管 Linux 单次合成试验 | **未执行**：等待 #02 及单独运行授权，无 Actions。 |
| 04 | P0‑26：独立判定传输证据 | **未执行**：缺 #03 实际日志；Linux 不等于 Windows，不等于真实断网。 |
| 05 | P0‑26：H3 网络安全 | **未执行**：沿用有限历史证据；缺受支持路径、精确基线和独立批准。 |
| 06 | G02：MySQL 0009、备份与独立恢复 | **未执行**：H3/传输及唯一目标未放行；不得接历史卷。 |
| 07 | G02：0009→0010、并发及回滚 | **未执行**：复用 PR #105，缺 #06 和专项运行审批。 |
| 08 | G02：真实双账号、双设备注销 | **未执行**：待隔离迁移、业务候选和现场授权。 |
| 09 | P0‑18 / F06、F05、F02 | **未执行**：已有隔离源码及有限历史证据；原生信任/执行及集成缺口未授权。 |
| 10 | B5.2：E5D/E5E、G01 关系闭环 | **未执行**：复用已有解绑/重绑证据；真实终态和新旧关系隔离依赖适用基线。 |
| 11 | B5.3：真实弱网、并发、幂等 | **未执行**：复用已有 CAS/去重；缺当前候选真实链路与数据库证据。 |
| 12 | B5.4 / P0‑24：数据目录和生命周期 | **未执行正式签核**：复用现有目录和 PR #125 保留矩阵草案；期限、共同记录及例外未获批准。 |
| 13 | B5.6 / P0‑27：本人数据导出 | **未执行**：遵循 G02→G03 顺序，先确认字段/授权契约。 |
| 14 | B5.7 / P0‑28：删除与匿名化 | **未执行**：复用已有归档/幂等机制；缺 G02/G03 和共同记录契约。 |
| 15 | P0‑28：留存到期、备份及恢复防复活 | **未执行**：缺批准期限、目标和独立处置记录，不做实库演练。 |
| 16 | B5.8 / P0‑28：协议、隐私告知 | **未执行**：正式文案须对应真实实现与平台条件。 |
| 17 | B5.9：完整集成及真实双微信双设备 | **未执行**：缺前置验收和当前完整候选，不拼接不同版本的通过记录。 |
| 18 | B5.10：发行候选/证据冻结及独立审核 | **未执行正式发行冻结**：本文件和 P0‑26 候选不是 RC。 |
| 19 | 生产等效验收、回滚及平台准备 | **未执行**：缺正式 RC、环境和专项授权，不碰生产库。 |
| 20 | 发行 GO / NO‑GO | **未执行最终签核**：当前结论仍为 NO‑GO；不发布。 |

## 明早集中审核：请区分审源码、发布素材和实际运行

- [ ] **独立增量源码审核**：用本页的原固定 HEAD 和离线文件 SHA‑256 对账；核查差异只有仓库/授权绑定、合成命名与标记长度；四项断言、不升级的 HTTP 200 Exec、对端核验、丢回执限定结论和无敏感内容均保留。输出 PASS_SCOPED 或 HOLD 与证据。
- [ ] **Owner 公开范围决策**：只允许合成文件和预期可公开的日志；审查通过后另行确认是否向独立空仓发布。不要公开或复制主仓库业务源码、密钥、数据、历史或真实证据。
- [ ] **Owner 启用与运行分别确认**：先核查固定执行 SHA、独立审阅人及禁止自批、仅环境级授权、run ID / attempt 1、标准 `ubuntu-24.04`、费用上限和日志范围。再单批启用、单次运行；批准离线材料不等于这两项授权。
- [ ] **运行后独立证据审核（尚无结果）**：只评估已批准的实测范围；若失败或结果未知，保留证据并停止，不重跑、不放开 R2E，也不推进 G02–G05。

本轮仅提交本文件作为候选审核记录；不合并 `main`，不更新运行基线、不触发 Actions、不操作 Docker / WSL / 数据库、不执行发布。

## 同晚补充：不用等运行门禁的工作已完成

**新增通过（开发方离线，候选字节不变）。** 用同一 SHA‑256 的公开版候选补查 8 个边界：引擎不活跃、目标路径不同和 socket 节点变化均在拨号前拒绝（3/3）；对端 PID 不符、UID 不符、连接期间代际失效均拒绝并关连接（3/3）；通过连接的实际返回 PID/UID/GID 被记录、注入丢回执后只发生一次模拟发送调用；模拟时钟覆盖完整 5 秒安静窗口并能识别窗口内活动（后两项各 1）。8/8，本轮无新增失败；这是替身/模拟测试，不是实际系统激活、Docker/网络报文或独立增量审核。它不改变 01 和 02 的审批状态。

**可独立完成的复用预检（只读，不把下列步骤标为验收通过）：**

| 对应步骤 | 已对账可复用成果 | 真正缺口 / 停在哪里 |
|---|---|---|
| 06–08 · G02 | [PR #105 账户关闭候选](https://github.com/ccczzzh/CoupleJudge/blob/09e8f494d2357e4eda679a99a4b1f2e5114d14b9/backend/app/services/g02_account_closure_candidate.py)已有近期身份复验、事务及结果回执；[现有迁移入口](https://github.com/ccczzzh/CoupleJudge/blob/09e8f494d2357e4eda679a99a4b1f2e5114d14b9/backend/migrations/env.py)继续复用。 | 现行入口绑定的环境与 R2E 目标不一致，不能靠换连接串套用；缺目标及实际授权，不生成新迁移、不碰数据库。 |
| 09 · P0‑18 | [PR #94 固定 Linux 测试](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/Development/Review/B53_F06_Linux/test_linux_boundary.py)已有重复消费、并发预留、身份和清理失败的隔离测试。 | 缺独立真实角色/受保护授权存储及原生运行证据。不同于 P0‑26，仍有自己的审批与写入者限制，不重跑隔离用例或抢占写入。 |
| 12、14–15 · P0‑24/28 | [现有保留矩阵](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/docs/security-privacy/CJ_P0_28_Retention_Matrix_Draft.md)已有共享/本人记录分类和缺口表。[反馈测试](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/backend/tests/test_step13_outcome_reviews.py)与[修订测试](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/backend/tests/test_step14_revisions.py)已有本人评分隔离、归档及版本链、旧版本/重复提交拒绝。 | 可复用定位和断言；归档不是删除。共同记录例外、期限、备份恢复规则仍须明确。未把草案当政策，不启动删除、不实测恢复。 |

**其余未执行项的复核结果。** 10–11 的重绑和真实弱网仍缺精确运行基线/授权；13 及 16–20 仍需上游契约、验收或发布证据。没有找到一个既不依赖这些门禁、又已有授权且确实需要重新开发的 P0；已完成的历史工作不再重做。此补充只写同一审核文件，不改 TODO、源码、用例或公开空仓。

**Owner 可分项给决定：**（A）复审通过后是否批准发布脱敏合成候选；（B）是否确认具体独立审阅人及保护规则，只做受控启用准备；（C）是否审核 P0‑28 草案里的共享记录例外、期限与恢复原则（审核不是实施授权）。托管单次实际运行需在 A/B 及精确运行门禁验证后另批；G02/MySQL、删除和上线不得提前授权为“已通过”。

## 当晚最终执行决定：独立审核先跳过，不登记为通过

Owner 指示：今晚先不发起独立审核；继续所有不依赖待审结果且已有授权的 P0。开发前查 CoupleJudge 和 Reusable-tools-and-code-files；已有成果复用并登记，跳过重复开发。此决定适用于今晚的执行安排；不是独立审核通过的证据，也没有增加公开上传、启用、单次运行、迁移、合并或发行授权。

- **已跳过并记录**：步骤 02 的公开版独立增量源码审核，以及步骤 04/05 的独立实测/等效证据审核、步骤 09/10/16–20 的适用独立签核，今晚均不发起。01 仍是开发方离线通过；PR #130 原固定候选的既有 PASS_SCOPED 不变，不套用给适配版。
- **已复用、跳过重做**：PR #130 四项合成传输断言及停止逻辑；PR #105 现有账户关闭及迁移候选；PR #94 既有隔离测试；既有隐私矩阵和反馈/修订测试。复核主 TODO 和复用索引后，未找到可免除实际 Runner/目标环境、真实迁移或隐私政策签核的同口径证据。前文离线检查不重复跑。
- **可无门禁推进的部分已完成**：离线适配、检查、证据对账和本页汇总。当前独立仓库仍为空，PR #130 固定候选未移动。未把“尚未运行”写成失败，也未把“暂不审核”写成通过。
- **下一道真阻塞**：即使今晚跳过独立审核，仍未取得**公开上传适配文件**的授权。公开与启用是两项不同决策，启用后运行又是单独授权。G02/MySQL 及发行均未放行，不把本轮指示解释为批准执行。

**Owner 审核时可先决定是否仅批准公开合成候选。** 若批准，先核对文件 SHA‑256 和目标仓库，只发布明确获准的范围；不自动启用、派发或合并。若不批准，候选继续只保留在聊天附件。其余审批可集中回复，但各门禁仍按条件生效。

## 2026-12-19：适配版独立审核 HOLD，三处最小修正待复审

Owner 转交的独立只读审核确认，旧适配版 SHA‑256 `4172378954f0c7037bc9fc664090580b5667e71a7c93fc3146bac59ce7cb966a` 的授权边界和四项行为仅在源码范围内通过，但因三处非必要差异，整体结论 **HOLD**。本轮只修该三处，并按完整文件字节验证新旧差异：

| 旧行号 | 新行号 | 修订 |
|---|---|---|
| 5 | 5 | 恢复 P0‑26/G02 归属及明确的 `not R2E runtime acceptance` 注释。 |
| 78 | 已删除 | 移除 `(void)argv;`，保留 `sizeof marker - 1`。 |
| 500 | 499 | 恢复成功输出的 `(not R2E release)` 限定。 |

新候选随聊天附件交付：`linux-transport-fixture.review.yml`，509 行、26,530 字节，SHA‑256 `5725bdb6b30ba3aee25c006242e1ece43c15b55927400799af77f15466a6102e`。其余文件字节未改。不重复执行历史离线测试。待独立审核人只读核对该三处及完整哈希后出具新结论。候选未公开上传；未配置/启用 Workflow、未触发 Actions、未进行实机或数据库验证，未修改 PR #130 或主线。**新候选待复审，R2E HOLD、实机 NOT EXECUTED、公开上传 NOT GRANTED。**

## 2026-12-19：第二次限定增量复审 PASS_SCOPED

Owner 转交独立只读复审报告。仅针对聊天附件 `linux-transport-fixture.review(1).yml`（509 行、26,530 字节，SHA‑256 `5725bdb6b30ba3aee25c006242e1ece43c15b55927400799af77f15466a6102e`）：审阅人核验完整文件哈希、逐字节确认只改上轮三处，并复核授权边界、四项合成传输行为与公开内容范围。**固定候选源码 PASS_SCOPED**，前次适配版 HOLD 原因已修复；原 PR #130 结论不变。结论不得移用于其他文件版本或当作 Runner、Docker、systemd 或真实网络实测。

**下一项 Owner 决策仅为是否将这个固定文件公开上传到独立仓库的非 Workflow 路径。** 截至本次回读，该仓库大小为 0；未获上传授权。即使批准上传，也不授权配置 Environment/Secret、启用 Workflow、派发运行、合并或发布应用。P0‑26 实机 **NOT EXECUTED**，R2E **HOLD**、G02 **BLOCKED**。注入丢回执结果只限模拟，不是实际断网证据。

## 2026-12-19：Owner 批准仅公开上传，已完成远端回读

按 Owner 的「批准仅公开上传」，在独立公开仓库仅提交 [固定合成候选](https://github.com/ccczzzh/linux-transport-fixture/blob/ecf9b83d21957438eb3b58aa4c335d675d3595bf/review/linux-transport-fixture.review.yml)：提交 `ecf9b83d21957438eb3b58aa4c335d675d3595bf`，路径 `review/linux-transport-fixture.review.yml`，SHA‑256 `5725bdb6b30ba3aee25c006242e1ece43c15b55927400799af77f15466a6102e`。上传前核对 509 行、26,530 字节，远端回读逐字节一致。候选位于非 Workflow 路径，该提交的 Actions 运行记录为 0。未配置 Environment 或 Secret，未启用、未派发任何 Workflow；PR #130 保留草稿、不合并，CoupleJudge 主线不变。P0‑26 实机 NOT EXECUTED，R2E HOLD、G02 BLOCKED。下一步若继续，需另行批准审批环境和 Workflow 启用准备；一次实际运行继续单独审批。

## 2026-12-19：不建 Ubuntu 虚拟机；Linux 实测证据范围对照

Owner 明确不走单独 Ubuntu 虚拟机路线。不建机器、不花费、不启用 Workflow、不运行。复用 [已审核固定候选](https://github.com/ccczzzh/linux-transport-fixture/blob/ecf9b83d21957438eb3b58aa4c335d675d3595bf/review/linux-transport-fixture.review.yml)，不重写。候选当前仍在非 Workflow 路径，远端该提交 Actions 运行数为 0。

- **如果未来有经授权的 Linux 实测且通过**，只可补 P0‑26 第 03–04 步的 Linux 合成传输证据：私有 socket/marker 的不唤醒窗口；检查、写入和独立 Exec 的同 daemon 核验；A 退役、B 使用不同私有 socket 后拒绝旧请求；注入式丢回执后该客户端不重发。
- **不能覆盖**同路径接管、真实断网或服务端请求计数、Windows Docker Desktop / R2E 目标路径、H3 实际网络边界、MySQL 0009/备份/恢复/0010、G02 注销业务、F06 原生运行或发行签核。其他平台上的 Linux 实测也不能冒充 GitHub Hosted Runner 实测。
- **目前实际完成**仅源码 PASS_SCOPED、离线检查及公开文件回读，没有新的实机 P0 缺口被关闭。不改项目 TODO、运行基线或门禁。P0‑26 OPEN、R2E HOLD、G02 BLOCKED。

## 2026-12-19：P0‑28 Owner 产品决定｜解绑后的历史记录

- 解绑后保留独立「历史记录」区。用户未主动选择删除时默认留在其历史区；这不等于所有后台副本永久保留，也不重新授予前伴侣访问私人内容的权限。
- 用户主动选择「全部删除」只清空**申请人自己的历史**：处理申请人可删除的私人记录、移除其对共同历史的访问；不整条删除影响另一方的共享记录，不清空另一方的历史，不向另一方暴露申请人的私人内容。产品提示应明确「清空我的历史」，避免被理解为双方同步删除。
- **仅确认产品范围。** 分类保留期限、不能立即清除的例外、恢复时如何防止重新可见仍待审；未授权实现、部署、执行删除、清理备份或恢复操作。P0‑28 仍 OPEN，G04/G05 不变。

## 2026-12-19：P0‑28 Owner 补充决定｜历史默认保留，清空不可恢复

1. **历史区不自动到期**：用户不主动清空，历史继续显示；不设按天自动清空规则。这是历史区产品规则，不等于操作日志、审计记录和后台备份永久保留，也没有替代尚待审核的账号注销及数据处置规则。
2. **清空只影响申请人且不可撤销**：沿用上一节范围。删除前必须明确提示：自己的私人内容会被删除，自己将不能再访问共同历史，对方的历史不受影响。取消不执行，不把清空当作双方共同记录的物理删除。
3. **恢复旧备份不能使其重新可见**：申请人的已清空历史和已移除的共同历史访问权限在任何备份恢复后都不得重新出现；恢复时在隔离区重新落实已确认的处置、验证通过后才可恢复对外服务。恢复失败应停，不声称备份已经清理。备份实际到期及实施门禁另审。

建议确认文案：「清空后不可撤销，也无法恢复。你的私人历史将被删除，你将不能再查看共同历史。对方的历史不受影响。」按钮：「取消」／「清空我的历史」。

仅记录产品决定。未改代码、未开 Docker、未执行删除或恢复；P0‑28 仍 OPEN。

## 2026-12-19：P0‑28 历史区验收预检｜产品方向已确认，访问范围待定

**Owner 产品方向已确认**：解绑后历史区默认不自动到期；只清空本人；清空前告知不可撤销；旧备份恢复也不能使已清空历史重新可见。不是实现或验收 PASS，也不改变 G02/G04/G05 门禁。

- **复用，不重写。** 保留 [现有反馈私密性与去重测试](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/backend/tests/test_step13_outcome_reviews.py#L104-L159)、[修订归档与版本链测试](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/backend/tests/test_step14_revisions.py#L81-L163)，并沿用 [保留矩阵既有六个验收场景](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/docs/security-privacy/CJ_P0_28_Retention_Matrix_Draft.md#L64-L75)中的并发、未知结果停止与恢复隔离。复用索引中的旧归档/恢复资产不是新历史区的验收证据。
- **只补四个可判定缺口（NOT EXECUTED）。** ① 解绑后，新历史入口只显示核准范围，旧共同详情接口和新伴侣始终不得读旧关系。② 不操作不会自动清空；取消确认不会写入。③ 确认清空仅移除当前用户的记录/访问，对方历史不变；旧会话或重新绑定不会恢复权限。④ 在隔离恢复旧备份时，已清空历史不得再出现，复核失败不得恢复服务。日志/备份留存另待决定。
- **具体阻塞。** [已批准 STEP 05D.2](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/docs/ss/BTWN_V1_0_Step05D_Data_Access_Policy_2026-11-15.md#L10-L22)禁止解绑后直接读取旧共同记录。个人历史区不能重开旧接口，也不能默认展现完整共同详情。建议 Owner 明确选择：A 只展示双方原已确认的共同结果摘要及本人允许保留的记录；B 展示双方此前已获准可见的共同详情，但仅走新的个人只读入口并单独审批字段契约。两案都不得显示对方私人反馈，不给新伴侣继承权限。未获选择前不实施。

## 2026-12-19：P0‑28 Owner 决定｜个人历史区可显示原本双方可见的共同详情

Owner 选择方案 B：解绑后，在各自经身份核验的个人历史区，允许只读查看原关系下原本双方已获准可见的共同详情，不限于结果摘要。不是重新开放旧关系的共享接口或旧 ID 详情，也不授予新伴侣任何历史权限。原本未揭示的内容、个人草稿与对方私人反馈仍不得显示；具体可见字段和测试须对照既有揭示规则。清空我的历史后，申请人失去该入口的历史访问，对另一方无影响，旧备份也不得使权限恢复。

这是对个人历史入口的限定产品决定，不是现有 STEP 05D.2 旧共享访问规则的全面撤销；不改主线、不执行删除、不运行 Docker 或数据库。下一步把允许字段、排除字段与清空/重绑验收条件对照现有权限契约固定，P0‑28 仍 OPEN。

## 2026-12-19：P0‑28 个人历史区字段清单与验收条件（候选）

**状态：** 共同详情可见范围的产品决定已通过；以下是按现有代码核查得出的字段合同候选，尚未实施或验收。复用现有揭示规则与双账号关系夹具，不能直接把旧详情接口的完整响应搬进历史区。

| 字段或条件 | 历史区候选规则 / 复用证据 |
|---|---|
| 标题、描述、建立/完成时间、结果状态 | 只取已确认属于原关系且原本双方可见的内容；[决策列表/详情](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/backend/app/api/decisions.py#L35-L54)与[结果返回](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/backend/app/api/outcomes.py#L28-L42)提供字段依据。不暴露内部用户/关系 ID 或未公开的标题描述。 |
| 双方提案及理由；结构化条件 | 仅在当时确实已向双方揭示时保留对应字段。复用 [提案揭示规则](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/backend/app/services/decision_proposals.py#L19-L32)和[条件揭示规则](https://github.com/ccczzzh/CoupleJudge/blob/9c352c865d5eef19e5cb978d57e4609956bb2b89/backend/app/api/decision_constraints.py#L41-L59)。缺揭示证据时省略，不能用当前状态推断过去已揭示。 |
| 共同结果 | 原本共同可读时可显示最终选项、结果文字、完成时间和「双方均确认」状态；区分「已上报」与「双方确认」。只读，不展示或开放编辑、重报或重复确认。更早修订版本和修订理由不因后端有档案就开放，未确认共同可见则不返回。 |
| 必须排除 | 对方未揭示的草稿、私人评分/反馈/再次选择意愿、私密归档和内部标识；暂不搬用可推断对方是否提交私人反馈的人数类字段。本人私人内容的展示只限现有独立授权范围，不作为共享字段。 |
| 授权与清空 | 仅原成员本人通过独立个人历史入口由服务端授权；不复活旧共享详情，不向当前新伴侣泄露。默认不自动到期；取消清空不写入；确认只影响本人；旧备份恢复也不恢复已清空的内容和访问。 |

**最小增量验收，不重复历史用例：** ① 原成员能读核准的完整共同字段，但读不到未揭示字段和对方私人反馈；② 古旧共享入口、旧会话和新伴侣均不能恢复访问；③ 取消后原样不变，确认后申请人清空、另一方历史不变；④ 恢复旧备份后，已清空历史仍不可见，恢复检查失败不对外启用。其余并发、回执与留存场景沿用现有矩阵，不在本轮运行。日志与备份实际期限另审。

**停止点：** 已完成候选字段对账。待确认该字段清单（特别是提案/条件只限已揭示、未证实共同可见的旧修订不展示），才进入后续授权的实施与验收；本轮无代码、Docker、数据库或删除操作。

## 2026-12-19：Owner 确认个人历史区字段清单

Owner 确认 [字段清单和验收条件固定版本](https://github.com/ccczzzh/CoupleJudge/blob/646be7afff5bed94e194bf8a2e4b9578665ec9ae/%E9%9C%80%E8%A6%81owner%E5%AE%A1%E6%A0%B8%E8%AE%B0%E5%BD%95.md)的显示范围。允许原本对双方可见的标题、描述、结果及当时已揭示的提案、理由和条件；私人反馈、未揭示草稿、无法证明已对双方公开的旧修订等不得显示。旧共享入口与新伴侣继续禁止访问。字段产品决策：**OWNER_CONFIRMED**；代码实施及验收：**NOT EXECUTED**。不授权执行删除、恢复、修改生产环境或发布，P0‑28 仍 OPEN。

## 2026-12-19：Owner 指定后续交付方式｜一步一 PR，统一审核记录

- 后续每个可独立交付、实际产生改动的 P0 步骤单独开 PR，不将多个步骤混在一个 PR 内。准备、开发、自检、修正和复审属于同一步骤时沿用该 PR，不再为同一步骤开重复 PR。已有 PR 不倒拆。
- 推进过程中持续更新本文件（`review/owner-release-audit-20261218`）供集中审核。每步记录现有 P0 编号和范围、复用依据、PR 及固定 SHA（如有）、成功/失败/未执行、原因、待 Owner 决策。纯复用、只读核对、受阻或未执行的步骤在此注明；不伪造产出、不为无改动步骤开空 PR。
- 本记录更新不等于业务 PR、合并、实机、删除或发布授权。既有 R2E/G02 门禁和 P0‑28 实施/验收状态不变。

## 2026-12-19：P0‑28 Owner 最新决定｜解绑提示及连续 30 天未访问自动清空

本节取代之前「历史区不自动到期／不主动清空就一直保留」的决定，其余规则不变。

- 解绑**成功后**提示：旧关系记录已移至「历史记录」；连续 30 天未访问将自动清空，用户也可以在到期前主动清空。
- 待验证口径：首次从解绑成功起算；之后以本人成功打开**该段关系的历史**的最后时间重算。打开 App 或浏览历史列表不算访问该段历史；双方和各段关系独立计时。Owner 未单独指定起算及重置细节，此口径供确认，不视为已经验收。
- 手动与到期自动清空均只影响本人：删除属于本人的可删除私人历史并移除本人对共同历史的访问；对方历史与计时不受影响。手动清空前提示不可撤销；旧备份恢复不得使已清空历史重新出现。不改变已批准的共同详情字段范围或旧共享入口限制。
- 新增待验证边界：未满 30 天不清空；成功访问后重算；到期只处理该用户该关系且不误伤对方；主动清空和自动到期重复触发不产生第二次处置；到期与访问并发时复核最后访问时间后再处理。30 天是用户历史区的不访问阈值，不是日志、审计记录或备份的物理保留期限。
- 行为规则已记录，未改业务代码、未启动自动清空、未操作历史备份或实机。该步骤的政策或实现改动后续独立 PR，不与其他步骤混合。

## 2026-12-19：P0‑28 个人历史规则文档已单独提交

- [草稿 PR #131](https://github.com/ccczzzh/CoupleJudge/pull/131)｜Base `9c352c865d5eef19e5cb978d57e4609956bb2b89`｜HEAD `b5bc92f0899ee68393531b84321186263de5529d`｜1 个提交、1 个[现有保留矩阵文件](https://github.com/ccczzzh/CoupleJudge/blob/b5bc92f0899ee68393531b84321186263de5529d/docs/security-privacy/CJ_P0_28_Retention_Matrix_Draft.md)，+15/-5。复用既有 STEP 05D.2 权限及已审字段和测试范围，不另起矩阵、不重写现有实现。
- **已完成：** 记录解绑提示、按本人/原关系的 30 天未访问规则、主动/自动清空的同一范围以及恢复旧备份后不得复活。成功回读并对账文件范围及草稿状态；候选 Actions 运行数 0。
- **未执行：** 无代码实现、Docker、数据库、删除任务、备份清理、合并或运行验收。本 PR 的限定文档审核尚未发起。普通日志、权利审计摘要及新备份物理保留期限保持原提议和待审状态，不以历史区 30 天规则代替。P0‑28 仍 OPEN，发行工时预测不扣减。

## 2026-12-19：PR #131 独立只读增量审核 PASS_SCOPED

Owner 转交独立审核报告，结论 **PASS_SCOPED（固定文档增量）**。已回读 [草稿 PR #131](https://github.com/ccczzzh/CoupleJudge/pull/131)：Base `9c352c865d5eef19e5cb978d57e4609956bb2b89`、HEAD `b5bc92f0899ee68393531b84321186263de5529d`、HEAD Blob `42e39165548925d54d1b165fc8d05203c05e2703`。仅 1 个提交、1 个保留矩阵文档，+15/-5。审核覆盖变更边界、解绑提示和 30 天有效访问计时、个人历史字段隔离、仅本人可清空与失败停止、旧备份防复活和各类期限边界。独立审核未执行实机或修改；现有证据直接复用，不重跑历史测试。

**仍未执行**：30 天计时及并发、字段隔离、清空幂等、备份恢复防复活的技术实现和实机验收。PR #131 仍草稿，未批准合并；日志、审计及备份实际期限待审。状态保持 P0‑28 OPEN / G02 BLOCKED / G04/G05 OPEN / R2E HOLD / V1 NO‑GO。

## 2026-12-19：PR #131 已按 Owner 授权仅合并规则文档

Owner 批准仅合并 [PR #131](https://github.com/ccczzzh/CoupleJudge/pull/131) 的固定候选 `b5bc92f0899ee68393531b84321186263de5529d`，Base `9c352c865d5eef19e5cb978d57e4609956bb2b89`。已合并至 [main 提交 `80f47c881b3db34b1e7f2f49df271bfdfca5fb99`](https://github.com/ccczzzh/CoupleJudge/commit/80f47c881b3db34b1e7f2f49df271bfdfca5fb99) 并回读。实际只改[保留矩阵文档](https://github.com/ccczzzh/CoupleJudge/blob/80f47c881b3db34b1e7f2f49df271bfdfca5fb99/docs/security-privacy/CJ_P0_28_Retention_Matrix_Draft.md)一份，+15/-5，主线 Blob `42e39165548925d54d1b165fc8d05203c05e2703` 与已审候选逐字节一致，合并提交 Actions 运行数 0。没有源码、配置、迁移、数据库、备份或历史数据操作，未跑测试或执行清空。P0‑28 仍 OPEN，G02 BLOCKED、G04/G05 OPEN、R2E HOLD、V1 NO‑GO；日志、审计和备份物理期限仍待确认。

## 2026-12-19：P0‑28 后台保留待验证方案独立文档 PR

Owner 同意复用草案：操作日志自生成 30 日、权利请求审计摘要结案后 90 日、新备份暂按 30 日（须先验证满足恢复目标）；防复活的独立处置记录保留至最后相关旧备份不可恢复并完成核验。仅作为待验证方案，不改变历史区 30 天未访问规则或旧备份保护。

[草稿 PR #132](https://github.com/ccczzzh/CoupleJudge/pull/132)，Base `80f47c881b3db34b1e7f2f49df271bfdfca5fb99`，HEAD `2d35553aad653c22fa872c62c0572dd8a1f501b2`，1 个提交、1 个保留矩阵文档，+3/-1。范围及远端字节已回读；Actions 运行数 0。未独立审核或合并；未改代码、启用清理或操作备份，无 Docker / 数据库或恢复验证。P0‑28 OPEN，R2E HOLD，工时预测不变。

## 2026-12-19：PR #132 独立文档审核 PASS_SCOPED

- **已完成：** Owner 转交独立审核结论，并确认仅在本记录登记。独立审核人对 [PR #132 固定文档增量](https://github.com/ccczzzh/CoupleJudge/compare/80f47c881b3db34b1e7f2f49df271bfdfca5fb99...2d35553aad653c22fa872c62c0572dd8a1f501b2)给出 **PASS_SCOPED（仅文档）**。Base `80f47c881b3db34b1e7f2f49df271bfdfca5fb99`，HEAD `2d35553aad653c22fa872c62c0572dd8a1f501b2`，文档 Blob `4b9c2504f5e8d615e769cc27e1ae913dadf3e06e`。只改既有保留矩阵第 3 节，1 个提交、1 个 Markdown 文件（+3/-1）。本条复用 Owner 转交的独立审核结果，不是主开发签发的独立审核或 GitHub Review。
- **通过范围：** 操作日志与权利请求审计摘要的暂定期限、以恢复目标及隔离恢复验收为前提的新备份暂定期限，以及独立防复活处置记录的保留与防回滚边界，仅获文档确认。个人历史区 30 天未访问规则及现有受保护备份不变。
- **未执行／仍待验证：** 未获合并授权，未合并、未启用清理、未运行测试或触发 Actions，未操作 Docker、数据库或备份。实际起算及到期、日志最小化、恢复目标、隔离恢复防复活及处置记录生命周期仍待技术验证。P0‑28 OPEN / G04/G05 OPEN / G02 BLOCKED / R2E HOLD / V1 NO‑GO。文档通过不关闭任何实施、合规或发布门禁。

## 2026-12-19：Owner 批准继续不受门禁约束的 P0｜PR #133 集中待审

- **本批执行边界：** 仅推进已有授权、无需等待未审结果且不触及运行门禁的 P0。以 [main `669271d46ab7630f2bbee81f6e466d2b7c84598c`](https://github.com/ccczzzh/CoupleJudge/commit/669271d46ab7630f2bbee81f6e466d2b7c84598c) 复核主 TODO、当前开放 PR、历史基线、项目及公共复用资产。独立审核本批暂不发起，登记为待审；不得记为 PASS、关闭门禁或自动合并。Owner 逐项审阅后，按各自门禁办理。
- **已完成并交审：** [PR #132](https://github.com/ccczzzh/CoupleJudge/pull/132) 此前已按单独授权，仅合并文档至 `669271d46ab7630f2bbee81f6e466d2b7c84598c`，远端 Blob 与已审候选一致，不重审。新交付仅 [草稿 PR #133](https://github.com/ccczzzh/CoupleJudge/pull/133)，P0-28／G04 的隔离恢复验收设计。Base `669271d46ab7630f2bbee81f6e466d2b7c84598c`、HEAD `275fb8aaa0cff5690b70adf50409ec399d535746`、文档 Blob `4b461cc2336123f1ed07c3e9c2c519ba7895ceb3`；仅 1 个提交、1 份既有保留矩阵，新增 §4.1（+15/-0），原文未改。开发方核对固定远端字节和差异；独立审核 **DEFERRED / PENDING**，Owner 待审，未合并。候选 Actions 运行数 0。
- **复用并跳过重做：** P0-28 复用 #131/#132、原六项场景、反馈私密性及修订归档测试、B4 恢复制品/结构/记录比对（公共库候选与主仓同 Blob）；只补隔离恢复与防复活的目标、判据和证据，不用历史恢复作新环境证据。P0-24 复用既有 15 模型／153 字段及 #102/#103 的限定证据，仍 PARTIAL。P0-26 保留 #130 与独立合成候选、一次授权与未知即停；G02 复用 #105，P0-18 复用 #94/#75 各自限定成果。上述只复用或核对的步骤不开空 PR，不重跑历史测试。
- **真阻塞／未执行：** P0-28 实机隔离恢复等已批准的恢复目标、独立处置记录、精确隔离目标和专项运行授权；个人历史区、分类到期、G03 导出及 G05 正式告知依现行产品/实现和验收门禁，不提前实施或发布。P0-26/H3 缺合规受支持的传输与现场证据，R2E HOLD、FIFO NOT_RELEASED；G02 仍卡在迁移入口与隔离目标的兼容及正式恢复前置。F06 原生、E5D/E5E、真实弱网、集成／RC 均保留原门禁。不启用或派发工作流，不操作 Docker、数据库、受保护备份，不删除或恢复数据。无本批失败的运行测试，因为未执行；静态差异和回读已核对。P0-28/G04/G05 OPEN，G02 BLOCKED，V1 NO-GO；[工时预测](https://github.com/ccczzzh/CoupleJudge/blob/669271d46ab7630f2bbee81f6e466d2b7c84598c/RELEASE_EFFORT_ESTIMATE.md)不变。

## 2026-12-19：PR #133 独立 HOLD 修正｜Open Gate 待增量复审

- **原独立结论：HOLD**（仅适用原 HEAD `275fb8aaa0cff5690b70adf50409ec399d535746`，原文档 Blob `4b461cc2336123f1ed07c3e9c2c519ba7895ceb3`）。唯一阻塞：最后处置核验与实际开放之间可能漏掉新增清空或撤权。Owner 批准只修现有 §4.1 并登记，不另开 PR。
- **开发方已修并回读：** [草稿 PR #133](https://github.com/ccczzzh/CoupleJudge/pull/133) 的 Base `669271d46ab7630f2bbee81f6e466d2b7c84598c`，新 HEAD `8ee1f275ea248884133a233ca275b1d68b466385`，唯一父提交 `275fb8aaa0cff5690b70adf50409ec399d535746`，新文档 Blob `645f933e8bba45b061d59bb67fe1a5ebfa397fd0`。[本轮固定增量](https://github.com/ccczzzh/CoupleJudge/compare/275fb8aaa0cff5690b70adf50409ec399d535746...8ee1f275ea248884133a233ca275b1d68b466385) 1 个提交、1 个既有 Markdown 文件、+3/−1；相对 PR Base 共 2 个提交、1 个文件、+17/−0。远端文件全文与候选一致。
- **待复审焦点：** [§4.1 第 99–101 行](https://github.com/ccczzzh/CoupleJudge/blob/8ee1f275ea248884133a233ca275b1d68b466385/docs/security-privacy/CJ_P0_28_Retention_Matrix_Draft.md#L99-L101)：独立流水连续边界与重复重施幂等；最后核验和实际开放须无盲区并绑定核验过的目标状态；新增处置必须重施和核验，否则目标保持关闭；同一 A/B 合成夹具补正例及无法确认／重施的失败样本。§1.1、§3、其他既有场景、受保护备份和 G02/G03 前置条件不变。
- **新 HEAD：独立增量复审 PENDING。** 不继承原 HOLD 以外的签核，也不以开发方自检代替独立审核。未运行测试或 Actions（新 HEAD Actions 记录 0），未解除草稿、提交 GitHub Review、合并、操作 Docker／数据库／备份或执行恢复、删除、轮换及清理。P0-28 / G04 / G05 OPEN，G02 BLOCKED，R2E HOLD，V1 NO-GO；main 未变。

## 2026-12-19：PR #133 独立增量复审 PASS_SCOPED（仅文档）

- **Owner 转交的独立复审结论：PASS_SCOPED（文档增量）；原 HOLD 已解除。** 结论绑定 [草稿 PR #133](https://github.com/ccczzzh/CoupleJudge/pull/133) 的 Base `669271d46ab7630f2bbee81f6e466d2b7c84598c`、上轮 HOLD HEAD／唯一父提交 `275fb8aaa0cff5690b70adf50409ec399d535746`、本轮 HEAD `8ee1f275ea248884133a233ca275b1d68b466385` 及文档 Blob `645f933e8bba45b061d59bb67fe1a5ebfa397fd0`。[本轮固定增量](https://github.com/ccczzzh/CoupleJudge/compare/275fb8aaa0cff5690b70adf50409ec399d535746...8ee1f275ea248884133a233ca275b1d68b466385) 仅 1 个提交、1 个 Markdown 文件（+3/−1）；相对 PR Base 累计 +17/−0。项目记录仅转录独立报告的结论，不是开发方签发或 GitHub Review。
- **解除范围：** [§4.1 第 99–101 行](https://github.com/ccczzzh/CoupleJudge/blob/8ee1f275ea248884133a233ca275b1d68b466385/docs/security-privacy/CJ_P0_28_Retention_Matrix_Draft.md#L99-L101) 对独立流水连续覆盖、重施幂等、开放屏障与新增处置的正反合成验收要求已通过文档复审，无新增文档阻塞。不改变个人历史规则、后台期限或受保护备份，不重复修改已通过文档。
- **仍未执行／未授权：** PR 保持草稿、未合并；未实施或实测 Open Gate、隔离恢复、RPO/RTO、30 日备份窗口或清理，未操作数据库或备份。P0-28 / G04 / G05 OPEN，G02 BLOCKED，R2E HOLD，V1 NO-GO。Owner 的合并或运行决定须按各自现行门禁处理。

## 2026-12-19：PR #133 已按 Owner 单独授权仅合并文档

Owner 批准将 [PR #133](https://github.com/ccczzzh/CoupleJudge/pull/133) 已独立审核的固定文档候选 `8ee1f275ea248884133a233ca275b1d68b466385` 合并到 main。已合并并回读 [main `3dd065abd47d74170bee3e6d1dba4a9e32dcc5d4`](https://github.com/ccczzzh/CoupleJudge/commit/3dd065abd47d74170bee3e6d1dba4a9e32dcc5d4)；父提交顺序为原 main `669271d46ab7630f2bbee81f6e466d2b7c84598c`、已审 HEAD `8ee1f275ea248884133a233ca275b1d68b466385`。相对原 main 只改一份保留矩阵 Markdown（+17/−0），Blob `645f933e8bba45b061d59bb67fe1a5ebfa397fd0` 与独立审核版本一致。未授权或执行隔离恢复、数据库／备份操作、删除、轮换、清理或发布；不把文档通过视作 Open Gate 实现或验收。P0-28 / G04 / G05 OPEN，G02 BLOCKED，R2E HOLD，V1 NO-GO。

## 2026-12-19：Owner 确认 P0-28 隔离演练验收目标

Owner 选定 **RPO ≤24 小时／RTO ≤4 小时**，作为 [PR #133 合并后的 §4.1](https://github.com/ccczzzh/CoupleJudge/blob/3dd065abd47d74170bee3e6d1dba4a9e32dcc5d4/docs/security-privacy/CJ_P0_28_Retention_Matrix_Draft.md#L89-L104) 后续隔离演练的验收目标。RPO 是允许的数据损失上限；RTO 从演练前固定的计时起点到达到可安全开放条件，包含重施已核准的清空、撤权和验证，不在导入结束时提前停止计时。目标已确认，尚无实测，不等于达标或授权实际开放。

本批准只确认验收目标，不启用暂定 30 日备份保留，不授权执行演练、访问或修改受保护备份、数据库或真实数据，不批准轮换、清理、恢复或发布。隔离目标身份、适用 G02/G03 前置条件和专项运行授权仍待落实；P0-28 / G04 / G05 OPEN，G02 BLOCKED，R2E HOLD，V1 NO-GO。

## 2026-12-19：P0-26 Windows Docker 官方连接方式只读核对

- 复核 [Docker Desktop 官方连接说明](https://docs.docker.com/desktop/troubleshoot-and-support/faqs/general/)、[WSL 2 接入](https://docs.docker.com/desktop/features/wsl/)和 [Resource Saver](https://docs.docker.com/desktop/use-desktop/resource-saver/)。命名管道、符合条件的 WSL 2 Unix socket 是可用的接入类型；文档未证明它们同时满足本项目要求的不意外唤醒，以及检查、写入、独立 Exec 对同一已核验引擎代际的绑定。Desktop 运行状态不是绑定证据。不启用无 TLS 的 TCP 端点。
- [Docker Engine 守护进程文档](https://docs.docker.com/engine/daemon/)中的 Windows `dockerd` Unix socket 说明，不能直接套用于当前 Docker Desktop Linux 引擎；[Desktop 故障排查说明](https://docs.docker.com/engine/daemon/troubleshoot/)也不支持在 Windows Docker Desktop 用 `daemon.json` 的 `hosts` 设置改监听。没有连接受保护引擎或实测这些路线，不把文档证据扩大为现场结论。
- **结论：仍无足以放行的证据。** 复用 [PR #130](https://github.com/ccczzzh/CoupleJudge/pull/130) 的固定 Linux 合成候选与既有测试，不开发重复传输、不改变支持范围。仅当收到当前目标的等效绑定证据或另有经 Owner 批准的新环境时恢复单独预检。此次只读，无实际改动步骤，不开空 PR；未启动或连接 Docker、未改设置或操作数据库／备份。P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 OPEN / V1 NO-GO。


## 2026-12-19：Owner 批准 Cloud SQL 最小离线设计及费用核定｜PR #134 待审

- **授权及认领：** 主开发本会话，现有 P0-28/G04 隔离恢复的必要前置子步骤；只准离线设计与费用核定，未批准开通、运行、迁移、恢复、清理或生产修改。以 main `3dd065abd47d74170bee3e6d1dba4a9e32dcc5d4` 固定基线，核查开放 PR，无同范围在写候选；不接管 #105、#130 或其他写入者。仅改既有保留矩阵一份文件，不新增 P0。
- **已交付：** [草稿 PR #134](https://github.com/ccczzzh/CoupleJudge/pull/134)，Base `3dd065abd47d74170bee3e6d1dba4a9e32dcc5d4`，HEAD `4cd2b64e9dc418d5618992fa54779b7c4c96d59b`，唯一文档 Blob `5577624e6ee818be88d0dee1cb51c4b2d3b2677d`，[固定增量](https://github.com/ccczzzh/CoupleJudge/compare/3dd065abd47d74170bee3e6d1dba4a9e32dcc5d4...4cd2b64e9dc418d5618992fa54779b7c4c96d59b) 1 提交／1 个 Markdown 文件（+22/-0），只加 §4.2；远端全文与交付字节一致，候选 push/pull_request Actions 记录均为 0。PR 保持草稿，独立增量设计审核 PENDING，未合并；不重审 #133。
- **复用/缺口：** 固定 #105 0009/0010、账户注销及锁顺序、B4 与 Reusable 同 Blob 和 A/B 夹具；不删除现有 Docker 目标验证或 0009 内部保护，保持独立 MySQL 入口禁用。云端目标证明、一次授权、同一代际/连接、最小权限、四触发器、隔离目标重核及独立流水/Open Gate 只形成失败关闭的设计，未实现、未测试，不能代替 H3 或 G02/G03。RPO 24h／RTO 4h 不变。
- **费用：** 候选均为按需单区 Enterprise 1 vCPU/3.75 GiB/10 GiB SSD，两实例各48h与 Job 4h 基础估算约 USD 8.38，另含备份/存储/日志/网络/税等差额待核；建议 USD 25 仅为待批短期申请上限而非硬账单上限。伦敦计算为区域第三方参考，存储为历史公开价，Job 为公开参考价；未取得当期官方伦敦精确报价。30日真实留存、跨 2027-01-01 扩展支持费用另核；Google 当前支出上限不覆盖 Cloud SQL，告警不能保证封顶。开通 HOLD，未产生云费用或预订资源。详见固定候选 §4.2。
- **停止点：** 下一步为限定设计独立审核及实际官方报价/成本限制核定，后续最小实现、开通、环境等效认可、专项运行均另批。不执行 Docker、数据库、Actions、删除、恢复、部署或发布；本轮实际测试 NOT EXECUTED（非失败）。P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 G04/G05 OPEN / V1 NO-GO；[剩余工时预测](https://github.com/ccczzzh/CoupleJudge/blob/main/RELEASE_EFFORT_ESTIMATE.md) 暂不变，未获得可量化运行证据，不扣减或重复计费。


## 2026-12-19：Owner 暂缓 Cloud SQL，优先 GitHub Actions £0 目标｜PR #135 待审

- **授权/认领：** 主开发本会话，仅既有 P0-26/P0-28 的最小离线等效目标设计。Owner 暂缓付费 #134，原草稿不改、不合并、不重复建设；不接管 #105/#130。固定 main `3dd065abd47d74170bee3e6d1dba4a9e32dcc5d4`。未授权启用或触发工作流、下载镜像、创建/操作数据库、迁移、恢复、清理、部署或修改生产。
- **交付：** [草稿 PR #135](https://github.com/ccczzzh/CoupleJudge/pull/135)，Base `3dd065abd47d74170bee3e6d1dba4a9e32dcc5d4`，HEAD `afda6a142b00456281729e4a887568380d284b55`，唯一文档 Blob `76f507097c6cd8899ac2371aeb84c0ee41838811`，[固定增量](https://github.com/ccczzzh/CoupleJudge/compare/3dd065abd47d74170bee3e6d1dba4a9e32dcc5d4...afda6a142b00456281729e4a887568380d284b55) 1 提交/1 个既有保留矩阵（+19/−0），只增加 §4.2。开发方远端文件全文与候选一致、PR metadata 及文件名核对；本 HEAD 的 push/pull_request Actions 查询均 0。独立设计审核 PENDING，未合并，不重审 §4.1/#133。
- **复用/实际发现：** #130 与独立夹具只支持限定 transport/marker，daemon 禁 bridge/iptables，不可直接跑 MySQL 或套用 Exec 解析；B6.3 的 helper 网络命名空间可复用方法，非实际 CLI 证明。#105 固定 env.py、0009 的 localhost 与本机端口/ownership proof 冲突，设计最小独立 proof 分支，保留全部本机及 SQL 安全约束、0010 DDL、B4 比对、A/B 历史夹具。不绕开 R2E/H3、FIFO 或 G02/G03；长期持久记录和真实 30 日保留不能由单次临时 Runner 证明。只设计阶段门禁、同代际连接、双独立容器、独立流水、Open Gate 及 RPO≤24h/RTO≤4h，未实现测试。
- **费用：** GitHub 元数据确认两仓 public；[公开标准 Runner 计费](https://docs.github.com/en/billing/concepts/product-billing/github-actions) 支持计算新增 £0，ubuntu-24.04 标准 x64 4核/16GB/14GB、单 job 上限 6h；禁止 Larger Runner/付费存储或云服务，保全脱敏证据须先核实免费留存。尚未核验账户账单、实际保护环境/审批账号或 Runner/镜像身份；£0 非已出账，实际运行 NOT EXECUTED。主仓 main 和本审核分支的现有两个工作流均仅 manual dispatch，未改工作流。
- **停止点：** #135 独立设计审核及项目等效认可，后续限定适配另批；先落实 #130 的独立环境/单次授权，随后各运行阶段仍需单独批准。P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 G04/G05 OPEN / V1 NO-GO；[工时预测](https://github.com/ccczzzh/CoupleJudge/blob/main/RELEASE_EFFORT_ESTIMATE.md) 条件范围不变，无运行证据或可量化工时变化，不新建任务或 Batch。


## 2026-12-19：PR #135 独立限定设计审核 PASS_SCOPED（仅 §4.2）

- **来源与绑定：** Owner 转交独立技术/安全/QA 审核报告；审核会话声明未参与候选编写、修改或提交。转交签核为 `PR #135 | PASS_SCOPED（仅离线设计）| HEAD afda6a142b00456281729e4a887568380d284b55`，绑定 Base `3dd065abd47d74170bee3e6d1dba4a9e32dcc5d4`、文档 Blob `76f507097c6cd8899ac2371aeb84c0ee41838811`。开发方本轮重新读取 [PR #135](https://github.com/ccczzzh/CoupleJudge/pull/135)、[固定文档](https://github.com/ccczzzh/CoupleJudge/blob/afda6a142b00456281729e4a887568380d284b55/docs/security-privacy/CJ_P0_28_Retention_Matrix_Draft.md)、main 及 #134，身份一致；#135 为 open/draft、1 文件 +19/−0、未合并，#134 保持原草稿 HEAD `4cd2b64e9dc418d5618992fa54779b7c4c96d59b`。这里是开发方转录 Owner 转交的独立报告，不是本会话代签或 GitHub Review。
- **审核通过范围：** 报告确认仅 §4.2 离线设计，无阻塞性设计缺陷；保留 §4.1/#133、#130 限定传输、B6.3 方法、#105 固定迁移及 B4/A/B 复用边界，不因历史证据通过而放行新环境。不扩大至实际 MySQL、H3 或生产长期保留。
- **实施前必要条件：** 账户账单、免费证据保留、protected environment/独立 GitHub 审批身份和禁止管理员绕过尚未核实；同一账号多 AI 会话不满足平台独立审批身份，不能降低保护。未来 workflow_dispatch 还须固定默认分支存在的受审 workflow 定义、选定 execution ref/SHA 与业务源码 SHA，不能只核对单个 SHA。实际 Runner、dockerd/peer/网络、8.0.46 完整平台 digest/config ID、hosted proof 与限长 Exec 适配、真实 CLI/独立恢复均待另批。不使用私有 Reusable 仓库作为未经批准的运行依赖。
- **结论边界：** DESIGN_REVIEW = PASS_SCOPED；RUNTIME_VERIFICATION = NOT_EXECUTED；BILLING_VERIFICATION = NOT_EXECUTED；ENVIRONMENT_EQUIVALENCE = NOT_APPROVED。未获合并授权，#135 仍草稿；不修改候选或 main，不签发 EXECUTABLE_REVIEW_PASS/Owner Grant，不启用或触发工作流、不操作 Docker/数据库/备份。后续单独取得文档合并批准、项目等效认可、最小适配开发及各次运行授权。P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 G04/G05 OPEN / V1 NO-GO；既有工时预测不变。


## 2026-12-19：Owner 批准 #135 仅文档合并｜£0 与独立审批只读核查

- **合并及回读：** Owner 单独批准已独立审核的 #135 固定文档候选 `afda6a142b00456281729e4a887568380d284b55`。核对原 main `3dd065abd47d74170bee3e6d1dba4a9e32dcc5d4`、候选唯一父提交、单文件 +19/−0、Blob `76f507097c6cd8899ac2371aeb84c0ee41838811`、无候选状态/check runs、main 无 branch protection、仓库 rulesets 空，不改任何规则；两处现有 workflow Blob 一致，均仅手动触发。退出草稿并按固定 HEAD 合并，实际 [main `c10214a0179200ccb8b1df6333212d5a7d643512`](https://github.com/ccczzzh/CoupleJudge/commit/c10214a0179200ccb8b1df6333212d5a7d643512)，有序父提交为原 main、已审 HEAD，Tree `03f912db67fcab18a014c923c3a47ca15f3ac3f4` 与候选一致。[实际增量](https://github.com/ccczzzh/CoupleJudge/compare/3dd065abd47d74170bee3e6d1dba4a9e32dcc5d4...c10214a0179200ccb8b1df6333212d5a7d643512) 唯一保留矩阵 +19/−0，远端全文及 Blob 与候选一致；push/pull_request/workflow_dispatch 查询均 0。#134 保留 open/draft、HEAD `4cd2b64e9dc418d5618992fa54779b7c4c96d59b`，未合并。
- **零费用只读核查：** GitHub 实际元数据再次确认 CoupleJudge 和 linux-transport-fixture 均 public、Owner ccczzzh；标准公开 Runner 计算免费 ([官方规则](https://docs.github.com/en/actions/concepts/billing-and-usage))，不使用 Larger Runner/付费云或额外服务。Actions artifact API 当前主仓 5 项共 3138 bytes，独立仓 0 项；为当前制品清单，非账户月累计/账单、cache/Packages 或未来保留可行性证明。账户 Billing Dashboard、预算硬停止及账单未读，不能宣称实际整体 £0 已核实。
- **审批只读核查：** 连接账号 ccczzzh，已安装 GitHub app 的可见账号仅此一个；不证明不存在其他未连接的账号或协作者。公开仓库按[官方 required reviewers 规则](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) 可使用必要审核人、禁止自审与管理员旁路；同账号不同 AI 会话不能完成平台独立审核。连接器拒绝 environments/collaborators/actions permissions 读取；只读浏览器查看独立仓环境设置返回未登录 404，未取得实际环境规则或协作者清单，未修改任何配置。不能认定环境不存在或已经正确配置。若仅一个可用平台身份，保持 HOLD；推荐独立可信审核人最小 read 权限、Owner 单次 grant 分离，未经单独批准不邀请或授予权限。后续须实读项目指定环境、允许 ref、Required reviewers、Prevent self-review、禁止 admin bypass，核验身份/权限与真实计费和证据留存。
- **停止点：** 文档合并完成；平台技术计算费用可行，账户级费用及独立审批实际配置 NOT VERIFIED，运行 HOLD。未启用或触发 Actions、下载镜像、创建/操作数据库或恢复，不签发 Grant、不放行 FIFO/R2E。P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 G04/G05 OPEN / V1 NO-GO。当前无运行或可量化工时变化，[原工时预测](https://github.com/ccczzzh/CoupleJudge/blob/main/RELEASE_EFFORT_ESTIMATE.md) 不变；不新建 P0 或 PR。

## 2026-12-19：Owner 接受单账号 £0 授权离线独立审核｜身份阻塞停止重复研究

- **独立审核与 Owner 决定：** Owner 转交《P0-26 / G02 零费用等效运行授权独立审核报告》（2026-12-19，审核会话声明独立、未参与候选开发），并明确接受 `OFFLINE_FEASIBILITY_REVIEW = PASS_SCOPED`、`RUNTIME_AUTHORIZATION = HOLD`。A01/A06 PASS，A02/A04/A05/A07 PASS_SCOPED；A03 严格单身份不能满足平台非自审，真正独立外部审批人路线仅条件可行；`INDEPENDENT_APPROVAL_VERIFICATION = NOT_VERIFIED`，公开标准 Runner 计算费用 £0，整体费用/证据留存仍不能签核。此处为开发方登记 Owner 转交报告及决定，非本会话代签独立审核或运行批准。
- **固定范围与复用：** main `c10214a0179200ccb8b1df6333212d5a7d643512`、[PR130](https://github.com/ccczzzh/CoupleJudge/pull/130) HEAD `803444ad37ef6447ff3f2ae3577d797ae205e993` / Blob `0058126a58a23b564fe1d2eaeee5b0ee8e4f70ed`；[独立 Fixture](https://github.com/ccczzzh/linux-transport-fixture/blob/ecf9b83d21957438eb3b58aa4c335d675d3595bf/review/linux-transport-fixture.review.yml) Commit `ecf9b83d21957438eb3b58aa4c335d675d3595bf` / Blob `63d639f109fd9c5ea5350a83d3b161f9dd19573d`；[R2E 源码](https://github.com/ccczzzh/CoupleJudge/blob/79bff74c035ce0f5ac035a9cd8ff3030efef1bbc/Development/Review/Persistent_MySQL_R1_20261215/R2E-readable/CJ_Persistent_MySQL_Create_R2E.py) Commit `79bff74c035ce0f5ac035a9cd8ff3030efef1bbc` / Blob `1d86a4b7a3540ff85ff3f40b3e2e6416bf770eab`；CJ-LL-116/117、[PR135](https://github.com/ccczzzh/CoupleJudge/pull/135) §4.2 Blob `76f507097c6cd8899ac2371aeb84c0ee41838811`。复用固定候选、Run ID/attempt、期限、原子消费设计和 UNKNOWN_NO_RETRY；Hosted 原子消费/目标身份及实际保护仍待证，旧通过不得自动扩为运行认可。不重写授权系统，不重复已有效测试/审核。
- **只读权限补核及限定修正：** GitHub 实际元数据确认独立仓 `ccczzzh/linux-transport-fixture` 为个人（User）所有的 public 仓库，当前连接 admin。[官方 Environment 规则](https://docs.github.com/en/actions/reference/workflows-and-actions/deployments-and-environments) 要求 reviewer 至少 read，禁止发起者自审；[官方个人仓库权限](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/permission-levels-for-a-personal-account-repository) 说明个人仓库协作者可读写，不提供独立 read-only 协作者角色。不能把公开可读或邀请 collaborator 等同于已证明的 read-only Required reviewer 可选资格；无新增候选审批人，未尝试设置或邀请，实际资格 NOT VERIFIED。报告中的外部 read-only 路线保留条件式结论，不自动视为当前个人仓已可配置。不扩大到组织迁移、额外账号或服务建设。
- **Owner 身份确认与处置：** Owner 明确目前没有其他合伙人或独立真实 GitHub 账号，故不存在已确认的独立运行审批主体；同账号不同 AI 会话、Owner Grant 和 secret 均不能替代平台强制非自审。严格单身份条件不成立，`SINGLE_ACCOUNT_AUTHORIZATION_EQUIVALENCE = HOLD`。按 Owner 决定停止对此身份阻塞做重复方案研究、测试或审核；仅在真实独立主体/获批等效证据出现时重开必要增量。其他工作只转向既有已经授权、无阻塞 P0，不将本条视为新的运行或开发授权。
- **执行边界及状态：** 本轮仅只读权限核查、集中审核记录登记；未更改 main、候选、GitHub 安全设置、协作者、Environment、Secret；未启用/触发 Actions、签发 Grant、执行 Docker/WSL/SQL/迁移/备份/恢复、部署或清理。P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 G04/G05 OPEN / V1 NO-GO；#134 Cloud SQL 保留备选，未开通。现有 [发行估算](https://github.com/ccczzzh/CoupleJudge/blob/main/RELEASE_EFFORT_ESTIMATE.md) 64–109 / 70–121 小时条件范围不变，无运行证据或可量化扣减。不新增 P0、Batch 或空 PR。

## 2026-12-19：Owner 调整单账号审批规则｜PR #136 最小文档候选待审

- **Owner 决定（限定取代前条的第二独立 GitHub 身份要求）：** 不再强制第二个独立 GitHub 账号审批；采用未参与候选开发的独立 AI 会话限定审核 + Owner 一次性运行授权；明确不具备原平台级身份隔离能力，不能阻止 Owner 自行改变配置，不声称原技术控制等效。其余既有安全门禁不变；仅批准必要文档与草稿 PR，未授权配置、启用/触发 Actions、数据库或其他运行操作。保留前条历史 HOLD 和独立审核证据，不将其回溯改为运行 PASS。
- **固定候选：** [草稿 PR #136](https://github.com/ccczzzh/CoupleJudge/pull/136)，Base `c10214a0179200ccb8b1df6333212d5a7d643512`，HEAD `f94135dec1456ba6b1ef0698914529221ad14008`，文档 Blob `3ce3af0d94998e18bcba88ccd94de6341d1eac28`，[实际差异](https://github.com/ccczzzh/CoupleJudge/compare/c10214a0179200ccb8b1df6333212d5a7d643512...f94135dec1456ba6b1ef0698914529221ad14008) 1 commit/1 文件 +1/−1，仅保留矩阵 §4.2 一次授权表格行。候选远端回读全文一致，PR metadata/文件清单核实 open/draft、未合并；push/pull_request/workflow_dispatch 查询均 0。复用 #130、Fixture、R2E、CJ-LL-116/117、#135 原有效设计，不修改任何运行候选，不重测或新增治理任务。
- **必要等待门禁（候选设计、非实际设置）：** 保留 Protected Environment 启动前等待与凭据释放、分支保护/固定 ref、禁止管理员旁路；候选为 Owner 唯一 required reviewer，限定环境允许正常批准本人发起的 Run，独立 AI 审核不等于平台审批；先独立审核及另批 dispatch，核对待批准实际 Run ID/精确 SHA/审核 hash/范围、再签发绑定短期 Owner Grant，最后由 Owner 正常释放。[官方环境规则](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) 支持普通 required reviewer、可选 Prevent self-review、禁止管理员旁路及审批后 Secret 释放；真实账户、候选设置与时序均待另批证明。不能取得先授权后 job 启动和 Secret 释放证据时 HOLD；不依赖先启动 job 后补 Grant，不允许异常重发。保留原子消费、失回执停止、精确目标/零费用及 §4.1 所有其他要求。新机制待限定独立设计审核，不视为已获运行等效认可。
- **状态及下一步：** DESIGN_DELTA_REVIEW=PENDING / RUNTIME_AUTHORIZATION=HOLD。限定审核只审 #136 的 1 行替换及其他门禁保全；不开新 P0/Batch，审核后还须 Owner 合并批准、必要最小候选适配及分别配置/运行授权。P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 G04/G05 OPEN / V1 NO-GO。#134 仍 open/draft 原 HEAD `4cd2b64e9dc418d5618992fa54779b7c4c96d59b`；无实测或可量化工时变化，[原估算](https://github.com/ccczzzh/CoupleJudge/blob/main/RELEASE_EFFORT_ESTIMATE.md) 保持 64–109 / 70–121 小时。未修改设置、协作者或 Secret、触发 Actions、签发 Grant、运行 Docker/数据库、迁移/恢复或部署；不合并。

## 2026-12-19：PR #136 Workflow SHA 绑定单项增量｜待独立复审

- **来源与范围：** Owner 转交 PR136 首轮独立只读技术/安全审核 `CHANGES_REQUIRED`，Base `c10214a0179200ccb8b1df6333212d5a7d643512`、旧 HEAD `f94135dec1456ba6b1ef0698914529221ad14008`、Blob `3ce3af0d94998e18bcba88ccd94de6341d1eac28`；主开发重新核实旧差异 1 commit/1 文件 +1/−1，仅 §4.2 一次授权行。Owner 仅批准修复 Workflow 路径及实际 Workflow SHA 三阶段一致性绑定缺口，其他独立审核成果复用，不重新引入第二账号强制审批。此为 Owner 转交审核结论的登记，非本会话代签独立审核。
- **固定交付：** [原草稿 PR #136](https://github.com/ccczzzh/CoupleJudge/pull/136) 新 HEAD `6bf1325888a062fa2b6bd72c3c983a2f2a8cbf66` / Blob `7d4c618b3776745699e494f226e1675b5e3f813c`。[限定增量](https://github.com/ccczzzh/CoupleJudge/compare/f94135dec1456ba6b1ef0698914529221ad14008...6bf1325888a062fa2b6bd72c3c983a2f2a8cbf66) 1 commit/1 文件 +1/−1；[累计差异](https://github.com/ccczzzh/CoupleJudge/compare/c10214a0179200ccb8b1df6333212d5a7d643512...6bf1325888a062fa2b6bd72c3c983a2f2a8cbf66) 2 commits/1 文件 +1/−1。仅 [第 117 行](https://github.com/ccczzzh/CoupleJudge/blob/6bf1325888a062fa2b6bd72c3c983a2f2a8cbf66/docs/security-privacy/CJ_P0_28_Retention_Matrix_Draft.md#L117) 变化；远端全文与候选一致，其他行与 Base、旧 HEAD 均逐行相同。PR 正文刷新固定入口并保留旧候选历史，open/draft。push/pull_request/workflow_dispatch 查询均 0。
- **修正要点：** 独立审核、Owner Grant、Job 写入/资源创建前分别核验 Workflow path/ref/SHA 与执行 ref/SHA，业务 SHA、镜像、身份、审核 hash、授权范围等同时绑定；[官方 contexts](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts) 区分 github.sha 与 github.workflow_sha。待批准阶段若不能可信实核实际 Workflow 身份则 HOLD，不猜测 SHA；先核对 Run 后签短期 Grant/专用环境 Secret，再由 Owner 正常放行，专用环境候选仅关闭 Prevent self-review，管理员旁路仍关闭、其他设置不放宽。实际 Required reviewer/Prevent self-review/旁路/Secret/分支保护/允许 ref/账单未完整实证（此前 public、rulesets 空、branch protection 403，不能推断不存在或通过）。明确 run_id 重跑不变，必须 attempt=1；Secret 不自动消费，复用 R2E 的受控独占原子消费；失败或未知保留证据停止、不重发，UNKNOWN_NO_RETRY。§4.1、其他 §4.2 行与原门禁原样保留。
- **停止点：** DESIGN_DELTA_REVIEW=PENDING，旧 CHANGES_REQUIRED 等独立增量复审，不由开发方解除。RUNTIME_AUTHORIZATION=HOLD。未运行测试、未更改安全设置/Secret、未签发 Grant、未启用/触发 Actions、未操作 Docker/数据库/恢复或上线；未合并。P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 OPEN / G04/G05 OPEN / V1 NO-GO；不新增 P0 或 PR，旧 #130、Fixture、R2E、CJ-LL-116/117、#135 复用。原发行估算 64–109 / 70–121 小时无可量化变化。

## 2026-12-19：PR #136 Workflow 身份绑定独立增量复审 PASS_SCOPED｜待 Owner 合并决定

- **来源及签核：** Owner 转交最新独立只读技术/安全增量复审完整结论 `PASS_SCOPED`（仅原 Workflow 身份绑定缺口的文档设计修正）；原 `CHANGES_REQUIRED` 在本固定候选范围内解除，未重审未变内容、未重跑历史测试。此为主开发登记转交的审核结论，不是本会话代签独立审核或 GitHub Review；未获合并授权。
- **固定证据及主开发回读：** [PR #136](https://github.com/ccczzzh/CoupleJudge/pull/136) Base `c10214a0179200ccb8b1df6333212d5a7d643512`、旧 HEAD `f94135dec1456ba6b1ef0698914529221ad14008`、通过复审的固定 HEAD `6bf1325888a062fa2b6bd72c3c983a2f2a8cbf66`、Blob `7d4c618b3776745699e494f226e1675b5e3f813c`；[增量](https://github.com/ccczzzh/CoupleJudge/compare/f94135dec1456ba6b1ef0698914529221ad14008...6bf1325888a062fa2b6bd72c3c983a2f2a8cbf66) 1 commit/1 文件 +1/−1，[累计差异](https://github.com/ccczzzh/CoupleJudge/compare/c10214a0179200ccb8b1df6333212d5a7d643512...6bf1325888a062fa2b6bd72c3c983a2f2a8cbf66) 2 commits/1 文件 +1/−1。主开发独立于转交结论重新回读 PR metadata、三个固定文件及 compare：均为同一行数（按换行拆分含末尾空项 126 项），仅第 117 行变化；其余行与 Base、旧 HEAD 逐行相同。当前 main 仍为 Base；PR open/draft/unmerged。
- **通过边界：** 精确 Workflow 路径/ref/SHA、执行 ref/SHA、审核/Owner Grant/Job 写入前核验三阶段绑定，待批准阶段缺可信证据即 HOLD；受保护环境等待与 Secret 释放顺序、专用环境 Owner 正常审批例外、禁止管理员旁路、精确候选/目标、attempt=1、R2E 独占原子消费、UNKNOWN_NO_RETRY 均获限定设计复审通过。Owner 单账号 + 独立 AI 会话不具备原平台级身份隔离；保留 #130、Fixture、R2E、CJ-LL-116/117、#135 复用及全部 H3/FIFO/G02/G03/§4.1/G04/G05/零费用门禁，不把设计 PASS 视为运行证据。
- **待证与停止点：** `DESIGN_DELTA_REVIEW=PASS_SCOPED`；实际待批准 Run 的 Workflow 身份证据来源、Required reviewer/Prevent self-review/管理员旁路/Secret、分支保护/允许 ref、完整费用及配置均未验证；此前 public、Rulesets 空、branch protection 403 不推定保护不存在或通过。`RUNTIME_AUTHORIZATION=HOLD`，等待 Owner 对此精确文档候选单独合并决定；不需要再修改或重复审核本条款。主开发本轮仅回读及记录，未修改候选/PR、未合并、未提交 Review/评论、未修改 GitHub 安全设置、未触发 Actions、未测试、未签发 Grant 或操作 Docker/数据库/恢复环境。P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 OPEN / G04/G05 OPEN / V1 NO-GO；工时仍 64–109 / 70–121 小时，无可量化扣减。不新增 P0、Batch 或 PR。

## 2026-12-19：Owner 批准 #136 仅文档合并｜待批准 Run Workflow 身份只读取证核查

- **合并与回读：** Owner 明确接受独立复审 PASS_SCOPED，限定批准 [PR #136](https://github.com/ccczzzh/CoupleJudge/pull/136) HEAD `6bf1325888a062fa2b6bd72c3c983a2f2a8cbf66` / Blob `7d4c618b3776745699e494f226e1675b5e3f813c`。合并前 main `c10214a0179200ccb8b1df6333212d5a7d643512`，累计 2 commits/1 既有文档 +1/−1，仅第 117 行；候选 statuses/check runs 均空，rulesets 空，branch metadata protected=false，branch protection 详细查询 403（不认证运行配置）；两个现存 workflow 文件与 base 同 Blob、均仅 workflow_dispatch。按固定 HEAD 退出草稿并 merge，实际 [main `c22168806a2e02ac3ab1a0c58a5d540db4644dbc`](https://github.com/ccczzzh/CoupleJudge/commit/c22168806a2e02ac3ab1a0c58a5d540db4644dbc)，有序父提交为原 main、已审 HEAD，Tree `dfea63cb7fc0a9a68dd5bc7acd2c39b9eb4b57d2` 与候选一致。[实际增量](https://github.com/ccczzzh/CoupleJudge/compare/c10214a0179200ccb8b1df6333212d5a7d643512...c22168806a2e02ac3ab1a0c58a5d540db4644dbc) 仅该文档 +1/−1，全文及 Blob 一致，PR merged；push/pull_request/workflow_dispatch 查询均 0。不是运行基线批准。
- **只读取证实际结果（复用历史 Run，不重新执行）：** 主仓历史 workflow_dispatch 列表有 6 项，`status=waiting` 返回 0；独立 fixture 仓 Run 总数 0。历史 [Run 48768412987](https://github.com/ccczzzh/CoupleJudge/actions/runs/48768412987) 已完成/失败、attempt=1。实际 REST GET Run 及 attempt 1 回读返回 path `.github/workflows/f06-native-validation.yml`、head_sha `a468e686055fa1af1d8c577a403dc5e401d66e24`、workflow_id 447500396、head_branch main、actor/triggering_actor、run_attempt、referenced_workflows=[]；无独立 workflow_sha/workflow_ref 字段。GET workflow 仅元数据/path；该历史 Run 的 GET pending_deployments 为空（非待批准状态）。[官方 pending deployments](https://docs.github.com/en/rest/actions/workflow-runs#get-pending-deployments-for-a-workflow-run) 可核实等待环境和审批主体，不证明 Workflow 文件 SHA；不使用 head_sha 推定 workflow_sha。GitHub [contexts](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts) 明确两个字段的含义不同；[workflow_dispatch 规则](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch) 说明默认分支存在要求与所选 ref 的执行 SHA，不能替代实际 Workflow 文件身份。
- **找到最小取证路线（历史页面可见，待批准未证明）：** 登录态仅只读访问上述既有历史 Run 的 [Workflow file for this run](https://github.com/ccczzzh/CoupleJudge/actions/runs/48768412987/workflow)，页面实际提供 [该次 Workflow 文件的完整提交 permalink](https://github.com/ccczzzh/CoupleJudge/blob/a468e686055fa1af1d8c577a403dc5e401d66e24/.github/workflows/f06-native-validation.yml)，独立读取对应文件 Blob `95e9bcabf47ef0fa3c7fe7de1281716a2f86b2c4`。这是服务器提供的历史 run-scoped 文件链接，不是根据 REST head_sha 自行拼接；历史两值恰好相同也不能普遍等同。[官方 GraphQL Actions](https://docs.github.com/en/graphql/reference/actions#workflowrunfile) 另有 WorkflowRun.file / WorkflowRunFile.repositoryFileUrl/path/run 的候选只读关联途径，但无显式 workflow_sha 字段、当前连接器未提供 GraphQL 查询，未实查该途径在 waiting 时的返回/不可变性。历史 UI 证明存在潜在免费取证入口，不证明 pending 状态、当前专用 Environment 或 SHA 绑定能力已验收。
- **复用及最小后续条件：** 回读 #130 / fixture 固定 Blob `0058126a58a23b564fe1d2eaeee5b0ee8e4f70ed` / `63d639f109fd9c5ea5350a83d3b161f9dd19573d`，保留非工作流路径、现有 Run ID/SHA/attempt 绑定及限定传输；尚需按 #136 最小增量绑定 Workflow path/ref/SHA、审核/Grant 与运行时校验，不在本轮修改。R2E Blob `1d86a4b7a3540ff85ff3f40b3e2e6416bf770eab` 的原子消费/强制 HOLD、CJ-LL-116/117 原样复用。后续只在另批候选适配、独立审核、实际保护/计费及一次性待批准 Run 授权具备时，先查询 Run ID/attempt/等待环境、run-scoped Workflow file 链接的完整 commit/path 与固定审核逐项比对（不能取到则 HOLD，不写 Secret、不批准 Job），待证明可靠再另按独立运行许可签 Grant/正常释放；运行时仍核对 github.workflow_ref/sha、github.sha 等。若只验证 pending 入口，必须另批且不释放 Job、不签 Grant、事前明确停止/取消权限和证据范围。未出现新实证前不重复研究、不改写 #136 已通过条款，也不新建授权系统。
- **结论：** 文档合并完成；`PRE_APPROVAL_WORKFLOW_IDENTITY = PROMISING_HISTORICAL_SOURCE_ONLY / PENDING_NOT_VERIFIED`，`RUNTIME_AUTHORIZATION = HOLD`。本轮仅只读查询历史元数据/源码/页面及既有集中记录，未修改安全设置、配置 Secret 或签发 Grant、未启用/触发 Actions、未运行测试、未操作 Docker/数据库/恢复/生产。P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 OPEN / G04/G05 OPEN / V1 NO-GO；原两种工时估算 64–109 / 70–121 小时无可量化扣减。不新增 P0、PR 或治理任务；等待下一次专项授权。


## 2026-12-19 UTC — P0-26/G02 [PR #130](https://github.com/ccczzzh/CoupleJudge/pull/130) 授权适配候选 / 待独立增量审核
- 文档依据：main `c22168806a2e02ac3ab1a0c58a5d540db4644dbc`，保留矩阵 Blob `7d4c618b3776745699e494f226e1675b5e3f813c`，§4.2。原固定候选 `803444ad37ef6447ff3f2ae3577d797ae205e993`；新固定候选 `00d37e3ffad4ae5222cb27feace83322d9bac4ca`；Blob `bf9795309fae85703f7c5dcce4b7c768ee04434f`。[实际增量](https://github.com/ccczzzh/CoupleJudge/compare/803444ad37ef6447ff3f2ae3577d797ae205e993...00d37e3ffad4ae5222cb27feace83322d9bac4ca)；[固定文件](https://github.com/ccczzzh/CoupleJudge/blob/00d37e3ffad4ae5222cb27feace83322d9bac4ca/Development/Review/Persistent_MySQL_R1_20261215/HostedLinuxTransport/p026-hosted-transport.review.yml)。固定旧 Base `9c352c865d5eef19e5cb978d57e4609956bb2b89`；增量 1 commit / 1 modified inert file / +264 −14；本 PR 累计 3 commits / 1 file。远端全文逐字回读一致；仍 Draft。
- 仅改授权前置：L1–61 固定入口与 ref；L113–308 固定 Workflow path/ref/SHA 与独立 execution SHA、实际 Run/attempt/actor、immutable GitHub comment 审核/Owner 摘要回执、审核时间/hash、scope/target、nonce/时效及 R2E 式受控独占持久消费；L694–758 先以非特权进程验 Secret，再传非秘密摘要给同一固定脚本的 privileged 阶段，原子消费成功后才进入原 fixture。L309–693 既有传输函数逐字相同；独立 fixture、R2E require_bound_transport() HOLD、CJ-LL-116/117、B4、迁移、G02/G03 及 P0-28 独立恢复不修改。
- 实现选择供独立审核：未来专用路径仅 `.github/workflows/p026-hosted-transport.yml@refs/heads/main`（尚未创建），PR130 顶层且必须保持未编辑的同 Owner 账号 review comment 记录固定 pins；另一个 Owner comment 仅绑定规范 JSON 的 SHA256 摘要；真实 Grant 仅 Environment Secret。无 token API GET 验固定文件、实际 Run 与两条记录。单 job 内部验证/消费交接，不是跨 VM 持久账本或平台独立身份隔离。原子标记在 runner 私有 /run，拒绝重复/不明并保留标记，不能跨 VM 证明持久；平台 attempt=1 和不重跑仍是必需前提。合成来源嵌入 Workflow、故 source_sha 明示等于该 Workflow SHA（不等于业务源码身份）；固定 synthetic local-import image policy 不代表实际 MySQL digest/config ID 已验收。
- 仅新增授权代码的本地离线验证：YAML 解析/Bash -n/Python compile 三项通过；28/28 定向 mock cases（合法且两 SHA 不同 1；八项 pins 漂移、六项 Grant 字段、三项环境身份、三项远端 Run 身份、两项审核编辑/内容、Owner 摘要错误、已过期且摘要匹配、重复 JSON key，共25项拒绝；原子标记重复消费、模拟 fsync 失败保留标记并拒绝再消费两项）。合成测试暂存 /tmp，不是正式平台或真实传输证据；无真实 Grant、无网络调用；未重跑历史7项。远端该新 SHA 的 push / pull_request / workflow_dispatch runs 查询结果均 0。
- 未实证待批准 Run 的 run-scoped Workflow permalink、Environment reviewer、自审设置、管理员旁路、分支保护/ref、计费；外部前置 Owner 核验必须成功，否则 HOLD，不可签 Grant。未来若获单独激活授权，还需对实际激活后固定身份独立审核、另批发起等待 Run、先核实再签发、正常审批。当前源码审核不等于该运行审核。不得视公开 Runner 为整个过程 £0。
- 本次未配置/激活/触发 Actions、未修改 GitHub 安全设置、未签发 Grant、未操作 Docker/数据库/恢复/生产；未合并或退出 Draft。请独立审核仅此授权增量，包括 pending 证明与同账号限制、API 字段实际可用性、Secret 不泄漏、receipt 信任边界、消费持久和 attempt/retry fence、时效及原夹具不变；PASS_SCOPED（仅源码候选）或 CHANGES_REQUIRED/HOLD。禁止将本轮审核写成运行 Grant 或运行 PASS。
- 状态：P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 OPEN / G04-G05 OPEN / V1 NO-GO / RUNTIME_AUTHORIZATION HOLD。无新增 P0、无新 PR、无可量化工时扣减。


## 2026-12-19 UTC — #130 Environment 证据限定修正 / 待独立增量复审

Owner 接受原 HEAD `00d37e3ffad4ae5222cb27feace83322d9bac4ca` 的独立 `CHANGES_REQUIRED`，唯一实质缺口为 Environment 真实审批证据；批准的修正为审批前 pending、审批后 approvals，不在获 Secret 后强制仍 pending。其余已通过审核不重审。
- 固定旧 Base `9c352c865d5eef19e5cb978d57e4609956bb2b89`；增量起点 `00d37e3ffad4ae5222cb27feace83322d9bac4ca`；新 HEAD `29baba41123502457866e0ce99734ba676638105`；[实际增量](https://github.com/ccczzzh/CoupleJudge/compare/00d37e3ffad4ae5222cb27feace83322d9bac4ca...29baba41123502457866e0ce99734ba676638105)。2 commits / 2 files：唯一候选源码 [p026-hosted-transport.review.yml](https://github.com/ccczzzh/CoupleJudge/blob/29baba41123502457866e0ce99734ba676638105/Development/Review/Persistent_MySQL_R1_20261215/HostedLinuxTransport/p026-hosted-transport.review.yml) Blob `f736148c820f0e1a5af4fd5a5cc3020f7dbb9195` +96/-10；新增仅定向离线测试 [test_pending_evidence.py](https://github.com/ccczzzh/CoupleJudge/blob/29baba41123502457866e0ce99734ba676638105/Development/Review/Persistent_MySQL_R1_20261215/HostedLinuxTransport/test_pending_evidence.py) Blob `92bf7b4801e6659eb3cffb8b68bd09f78cc96827` +174/-0。已远端全文回读一致，仍 Draft。保留候选源码位于惰性 Development/Review 路径，未激活。原传输核心（bounded_until 到 main 结束）及 sync_dir/consume_once 逐字比较一致。
- 审批前：经另批发起 Run 后，Owner 从固定审核源码提取嵌入 Python，在外部仅运行 `--pending-evidence RUN_ID EXECUTION_SHA`（不运行 Bash Workflow、不写 Secret、不签 Grant、不审批）。复用 GET，核验 Run/attempt + execution SHA、唯一预期 pending Environment 的 ID/name、唯一 Owner reviewer、无既往 approvals，再核验 Run。将输出内的 Run、attempt、execution SHA、observed_at、实际 deployments 数组内容作为 `payload.pending_evidence` 纳入原有 canonical payload hash；时间须在 Run 创建后及 Grant 记录创建前，最长 5 分钟间隔。Owner 仍须人工核验 run-scoped Workflow permalink、实际配置、费用。此记录是 Owner 捕获的 API 响应，并非 GitHub 签名的历史凭证；同账号不能阻止 Owner 自行改变配置或伪造自报快照。匿名查询不证明 Owner 当前 can_approve。不能证明则 HOLD。
- 审批后：Owner 正常 Environment 审批时使用公开、非秘密的精确评论格式 `CJ_P026_APPROVE_GRANT <grant_id> <grant_hash>`（原 Grant receipt ID、canonical payload SHA256，不包含 nonce 或原始 Secret）。获 Secret 后 authorize() 在消费前重新核验绑定的 pending 快照，再 GET 该 Run 的 /approvals，要求恰好一条 approved、一个与快照相同 ID/name 的环境、精确 Owner ID/login、精确 Grant 评论。空/额外/错误/拒绝/API 或解析异常均 HOLD；不查询当前 pending，不要求已放行 Run 仍在等待。官方审批列表未公开独立审批时间字段，不伪称能据此严格证明审批时间；评论关联精确 receipt/hash、原 chronology + attempt=1，保留真实时序实证门禁。
- 依据：[pending_deployments API](https://docs.github.com/en/rest/actions/workflow-runs#get-pending-deployments-for-a-workflow-run)、[approvals API](https://docs.github.com/en/rest/actions/workflow-runs#get-the-review-history-for-a-workflow-run)、[Environment Secret 释放](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/review-deployments)。API 文档是候选依据，不是该项目实际配置或 waiting Run 的实证。
- 本地检查：YAML parse / Bash -n / embedded Python compile PASS。仅运行新增测试，命令 `python3 -B test_pending_evidence.py`（在两份固定文件同目录）。原始标准输出摘要：`test_after_release_success_without_pending ... ok; test_api_array_parsing ... ok; test_approval_api_failure ... ok; test_approval_reject ... ok; test_bound_pending_evidence_reject ... ok; test_pending_api_failure ... ok; test_pending_reject ... ok; test_pending_run_drift ... ok; test_pending_success ... ok; test_prior_approval ... ok; Ran 10 tests in 0.009s; OK`。多个异常子场景包含空/多环境、错误环境、reviewer、审批状态/人/Grant 绑定、陈旧/偏移证据、API 失败和 JSON 格式/重复键。全部 synthetic mocks；无真实 GitHub API 请求、Grant、Docker、数据库或传输。历史28项未重复执行。独立复审可回读测试脚本及复现，仅在独立审核方自选复现后才能宣称独立复现。
- 两个新 commit 各 push/pull_request/workflow_dispatch 查询均 0。无新 P0/PR，无合并/退出 Draft，无 GitHub 安全设置修改、Actions 激活或触发、真实 Grant、Docker/数据库/恢复。复用 PR130/R2E/CJ-LL-116/117、fixture、PR135/136，不解除原 R2E 强制 HOLD。未实际证明 protected Environment、允许 ref、管理员旁路、pending Run 固定 Workflow SHA、账单及真实审批记录；零费用仍未验收。独立审核仅限本增量与测试证据，不重复审核原已通过内容。结论待独立：PASS_SCOPED（仅源候选）或 CHANGES_REQUIRED/HOLD；不构成运行授权。
- 状态：P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 OPEN / G04-G05 OPEN / V1 NO-GO / RUNTIME_AUTHORIZATION HOLD。原工时估算不扣减。

## 2026-12-19 UTC — PR #130 Environment 审批证据独立增量复审结果登记

- **用户转交独立复审最终结论：`PASS_SCOPED`（仅源码与定向测试增量）；`RUNTIME_AUTHORIZATION = HOLD`。** 复审起始阶段的“审核进行中”已被同份报告最终结论覆盖。上轮 `CHANGES_REQUIRED` 的唯一 Environment 审批证据源码缺口已关闭；无新增 P0 源码修正项。此条记录是主开发登记用户转交的独立审核结论，不是主开发自审放行、Owner 合并或运行授权。
- 固定原 Base `9c352c865d5eef19e5cb978d57e4609956bb2b89`；上轮 HEAD `00d37e3ffad4ae5222cb27feace83322d9bac4ca`；本轮 HEAD `29baba41123502457866e0ce99734ba676638105`；Workflow Blob `f736148c820f0e1a5af4fd5a5cc3020f7dbb9195`；测试 Blob `92bf7b4801e6659eb3cffb8b68bd09f78cc96827`。主开发本轮只读回读 [PR #130](https://github.com/ccczzzh/CoupleJudge/pull/130) 及两固定 Blob，身份一致，PR 仍 Open/Draft/未合并。独立复审核实 2 commits / 2 files（候选 +96/-10；测试 +174/-0）和惰性路径。
- 复用独立复审通过项：审批前 pending_deployments、唯一 Environment ID/name 和 Owner reviewer、Run/attempt/execution SHA、观察时间和 Grant canonical hash；审批后 approvals 唯一 approved 记录、Owner、环境及精确 Grant 评论；获 Secret 后不再要求 pending；异常 fail-closed。原 workflow_sha / execution SHA 分离、人工 permalink 核验、Secret 边界、R2E 消费、传输核心及 CJ-LL-116/117 门禁保留。不重复开发与已覆盖历史测试。
- 测试证据区分：主开发原10个方法本地 mock 通过（含 subTest）；独立复审回读源码和测试脚本但未实际执行，不能写为独立运行复现；历史28项未重跑。真实 GitHub 配置、审批、传输、Docker/MySQL、恢复均无新实证。
- 未签名 pending 快照及本地 observed_at 不等同平台签名/时间戳；approvals 无文档化独立审批事件时间字段；同账号不具备原平台独立审批隔离。源码范围 PASS 不解除 runtime HOLD。待另行 Owner 决策：是否仅合并固定惰性候选；实际配置与账单只读取证、未来 Workflow 激活/待批准 Run 均按现有单独门禁授权；不能把 PR 合并作为激活或运行许可。若真实前置不能证明，保持 HOLD，不重复研究或开发。
- 本轮只登记审核结果，不修改候选/PR 状态，不合并，不修改安全设置，不启用/触发 Actions，不签发 Grant，不执行测试、Docker/数据库/恢复。不新增 P0 或 PR。项目状态 `P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 OPEN / G04-G05 OPEN / V1 NO-GO`；工时估算不扣减。

## 2026-12-19 UTC — PR #130 仅合并惰性候选及 GitHub 运行前置只读核验

Owner 接受固定 `29baba41123502457866e0ce99734ba676638105` 的独立 PASS_SCOPED，仅批准合并惰性候选并进行只读配置/费用核验。合并前通过 GitHub 回读固定 HEAD、可合并状态、实际 main `c22168806a2e02ac3ab1a0c58a5d540db4644dbc` 的差异为两新增 Development/Review 文件（+844/+174）；旧两份已启用工作流在主线及候选均仅 workflow_dispatch 且 Blob 相同，未增启用入口。GitHub combined status 列表空，不声称有实际 CI PASS。退出 Draft 后固定 expected_head_sha 采用正常 merge；实际 [合并/main](https://github.com/ccczzzh/CoupleJudge/commit/7c9cdb69aac61564fdacf522f5c936747676754f) `7c9cdb69aac61564fdacf522f5c936747676754f`，PR merged=true。远端 compare 合并 SHA vs main identical，较前 main 仅两个惰性新增文件 +1018/-0；回读源码 Blob `f736148c820f0e1a5af4fd5a5cc3020f7dbb9195`、测试 Blob `92bf7b4801e6659eb3cffb8b68bd09f78cc96827` 与固定候选一致。候选/合并 SHA 的 push、pull_request、workflow_dispatch runs 查询均为 0。不建立新运行基线。
- **真实平台配置（实际 Owner 登录态 UI 只读；非历史推测）：** [Environments](https://github.com/ccczzzh/CoupleJudge/settings/environments) 显示没有任何 Environment，故专用 `p026-hosted-transport-review` 尚不存在，Required reviewer、Prevent self-review、管理员旁路、allowed ref、审批资格及 Secret 释放时序尚未配置或实证。 [Branches](https://github.com/ccczzzh/CoupleJudge/settings/branches) 仅显示添加分支保护的入口，没有现有 classic rule；[Rulesets](https://github.com/ccczzzh/CoupleJudge/settings/rules) 明示没有 rulesets。此前 403 不可推断的缺口由本轮实际 UI 观察补充；当前 main 缺所需保护。 [Actions secrets](https://github.com/ccczzzh/CoupleJudge/settings/secrets/actions) 显示无 Environment 或 repo Secrets，没有读取任何值或创建 Grant。 [Actions settings](https://github.com/ccczzzh/CoupleJudge/settings/actions) 显示 allow all actions/reusable workflows、full SHA pinning 未启用、默认 token read contents/packages、Actions 创建/批准 PR 关、首次贡献者需审批、保留 90 天；旧全仓范围配置保持不变，固定惰性候选 permissions:{}、单 job、workflow_dispatch、标准 ubuntu-24.04、5 分钟超时、attempt=1，无 action/cache/artifact 上传或 registry/MySQL；不据此推断其他工作流安全或实际 runner 验收。
- **费用：** GitHub connector 确认 Public、Owner personal；实际登录态账单页面显示 GitHub Free，Actions 及 Packages 现有零超额预算显示 Usage blocked、included usage alerts on，当前 Actions billable usage 为零且 included compute/storage 有余量。仅登记项目相关 gate 结论，不公开无关账单或支付资料。官方 [GitHub Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage) 明确 public 标准 hosted runner compute 免费，大型 runner 不适用免计费；[详细费用](https://docs.github.com/en/billing/concepts/product-billing/github-actions) 区分 artifact/cache/package 存储及共享额度。现候选没有付费第三方执行服务、不上传 artifact/cache/package；保留 £0 门禁，未开通资源、未修改预算、未运行，不能宣称整个演练费用或真实 MySQL 已验证。使用前重新确认仓库可见性、标准 runner、预算 hard stop 与所有相关存储费用；如不满足 HOLD。
- **下一步只待 Owner 决策：** 限定配置专用 Environment（唯 Owner Required reviewer，启用正常审批、仅该环境关闭 Prevent self-review，禁止管理员旁路、限定 main、Grant Secret 仍不签发），另核定最小 main 分支保护方案及对既有流程影响。配置变动需单独授权并实证；不启用 Workflow，不发起 Run，不增加其他安全平台；实际 pending Run 的 Workflow permalink、approved 证据、运行安全/费用仍待另外授权验证。未满足则 HOLD；不重做 PR130/R2E/fixture/CJ-LL-116/117 已审核代码或测试。
- 本轮仅合并固定非激活候选、只读核查及本集中记录登记。未改 GitHub 安全/计费设置、未启用或触发 Actions、未签发 Grant、未执行测试、Docker/数据库/恢复。P0-26 OPEN / R2E HOLD / FIFO NOT_RELEASED / G02 BLOCKED / P0-28 OPEN / G04-G05 OPEN / V1 NO-GO / RUNTIME_AUTHORIZATION HOLD。无新增 P0/PR；发行估算条件范围 64–109 / 70–121 小时不扣减（未验收）。

## 2026-12-19 — PR #139：A/B/C 独立复审已登记，合并覆盖待补

- [PR #139](https://github.com/ccczzzh/CoupleJudge/pull/139) 固定 HEAD `7cb4b8454a7bd7b5cfcafdb357ee661a6690cb31`、Tree `7474bf699b8056b52cfe907240cbc0de0360bd68`；[相对 Base `93729004af75421fa84c9fcada77d15da619044e` 的完整差异](https://github.com/ccczzzh/CoupleJudge/compare/93729004af75421fa84c9fcada77d15da619044e...7cb4b8454a7bd7b5cfcafdb357ee661a6690cb31)为 3 个提交、11 个文件；登记前回读 PR 为 Open / Draft / Unmerged。
- **独立结论：`PASS_SCOPED`，仅限 A/B/C 离线增量及其证据。** A：仅保留绑定槽的只读观察，阻断 Exec 和资源写入；B：迁移 callable 无条件 HOLD；C：非零 Exec 在离线分类器中保留证据并关闭 transport，公共 Exec 仍 HOLD。基于[原始 HOLD](https://github.com/ccczzzh/CoupleJudge/pull/139#issuecomment-7872030936)、[A 项交付](https://github.com/ccczzzh/CoupleJudge/pull/139#issuecomment-7872326761)、[A/B/C 交接](https://github.com/ccczzzh/CoupleJudge/pull/139#issuecomment-7872480564)和固定源码及原始字节证据，A 11/11、B/C 6/6、历史 26/26 分别按原版本和范围复用，未重跑。结论来自本次独立只读复审，在此登记，未提交 GitHub Review。
- **合并覆盖：尚未核实全量通过。** 原 HOLD 到固定 HEAD 的复审是 2 个提交／8 个文件的差异，不应替代完整 PR 的审核。未找到 GitHub 中覆盖其余差异的独立通过记录；应优先确认贯穿全 PR 的覆盖，最少补核首版未被 A/B/C 重审的 `authorization.py`、`targets.py`，及 `test_offline.py`、`EVIDENCE.txt`、TODO、工时记录内尚未被独立结论覆盖的首版改动（如有）。已通过的 A/B/C 及仍有效历史证据不重复审核或测试。全量覆盖、退出 Draft、必需检查和适用合并条件未核实前，不合并。
- 本次只更新集中审核记录，未改 PR 分支、main、草稿状态或运行配置。禁止把此记录当成执行授权；`RUNTIME_AUTHORIZATION=HOLD / P0-26=OPEN / R2E=HOLD / G02=BLOCKED / FIFO=NOT_RELEASED / V1=NO-GO`，无新增 P0。

### PR #139 — 同一固定 HEAD 的剩余范围补审：`HOLD`（完整 PR）

- 对 HEAD `7cb4b8454a7bd7b5cfcafdb357ee661a6690cb31` 补审此前未覆盖的授权、目标校验及相关首版测试和文档。**A/B/C 离线 `PASS_SCOPED` 不变，完整 PR 不建议合并。**
- **必须修正：** [`targets.py:170–201`](https://github.com/ccczzzh/CoupleJudge/blob/7cb4b8454a7bd7b5cfcafdb357ee661a6690cb31/Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/targets.py#L170-L201) 的 `HostedSyntheticProof.verify_and_mark()` 仍可接收调用方提供的连接，在未接入可信 controller/helper 的候选中执行 SQL 探测、回滚并设置供迁移使用的连接标记。主迁移 callable 的无条件 HOLD 不覆盖该独立入口；这不是生产迁移已被绕过的证据，也不撤销 B 项针对主 callable 的通过。最小修正是在可信集成获批前将纯校验与数据库副作用拆开，默认禁止该候选触碰连接或设置 marker。增加一个离线负例，证明直接调用在访问连接之前即 HOLD；沿用原草稿。
- **不扩大修复：** 授权逻辑与 S/T 证据验证仍是注入输入的离线候选；同账号审批、模拟 Grant 消费、目标观察及恢复证据不构成现场授权。保留历史 26/26、A 11/11、B/C 6/6 的原范围，未重跑。不新增 P0、不触发运行、不合并。


## 2026-12-19 — PR #139 最终独立审核接收及合并前门禁核验

- Owner 接受用户转交的最终独立报告：`REMAINING_DELTA_REVIEW=PASS_SCOPED` / `FULL_PR_REVIEW_COVERAGE=COMPLETE`，仅限非激活离线候选；首版剩余、A/B/C、SQL session entry 均覆盖。保留原 HOLD 历史，非主开发自审或平台 Review Approval。
- 实际远端 Main/Base `93729004af75421fa84c9fcada77d15da619044e`，HEAD `3eaf9afa86a82b87c88ba9643e5bf9755bc81aae`，Tree `110995daff1ee2c28f95a8de40a4f72d112e273b`；[固定差异](https://github.com/ccczzzh/CoupleJudge/compare/93729004af75421fa84c9fcada77d15da619044e...3eaf9afa86a82b87c88ba9643e5bf9755bc81aae)。PR 文件列表 12/12 Blob 与报告所列身份一致，mergeable=true/clean，Draft=true，merged=false。历史 26/26、11/11、6/6、3/3 分别复用，不累加、不重跑。
- 实际 branches/main API protected=true、protection.enabled=true、required_status_checks.enforcement_level=off、contexts=[]、checks=[]；rulesets=[]；固定 HEAD check-runs=0。完整 branches/main/protection API 403，管理员旁路、强推及删除等详细配置本轮无法回读，需 Owner UI 只读确认。CI_PASS=NOT_ESTABLISHED；不得将无 required checks 等同 CI PASS。合并门禁尚未完整确认，等待 Owner UI 核验及独立最终合并授权，不退出 Draft、不合并。
- RUNTIME_AUTHORIZATION=HOLD / P0-26=OPEN / R2E=HOLD / G02=BLOCKED / FIFO=NOT_RELEASED / P0-28=OPEN / G04-G05=OPEN / V1=NO-GO。工时条件预测不扣减。仅更新现有集中记录分支，不改 main 或候选，不触发 Actions、不签 Grant、不建 Secret、不操作 Docker/MySQL。


### PR #139 — Owner 分支保护确认及最终合并审批待定

Owner 确认 Main 保护规则：Require status checks 未勾选、Do not allow bypassing 已勾选、Allow force pushes 未勾选、Allow deletions 未勾选。证据类型 OWNER_ATTESTED，非独立 UI/API 验证；完整保护 API 403 限制保留。结合前次 API 证据及本次 PR HEAD/Base/Draft/mergeable 回读一致，限定非激活候选可提交 Owner 最终合并审批。CI_PASS=NOT_ESTABLISHED；尚未授权合并，保持 Draft，所有运行及发行门禁不变。


### PR #139 — Owner 最终批准及实际合并回读

Owner 正式批准固定 HEAD `3eaf9afa86a82b87c88ba9643e5bf9755bc81aae` 合并非激活离线候选。实际 Main/Merge `0446196ddc44b57003d0f0ec1e06bbabf1bad289`，Tree `110995daff1ee2c28f95a8de40a4f72d112e273b`，父提交顺序 `93729004af75421fa84c9fcada77d15da619044e` → `3eaf9afa86a82b87c88ba9643e5bf9755bc81aae`；PR merged=true，12/12 文件 Blob 与已审核候选一致，三个现有工作流合并前均仅 workflow_dispatch 且候选 Blob 不变；合并 SHA Actions runs 查询 0。CI_PASS=NOT_ESTABLISHED。无新运行授权，RUNTIME_AUTHORIZATION=HOLD / P0-26=OPEN / R2E=HOLD / G02=BLOCKED / FIFO=NOT_RELEASED / P0-28=OPEN / G04-G05=OPEN / V1=NO-GO。下一步可信 Controller/Helper 最小必要集成，须另行开发授权；不重复已通过离线审核和测试。工时条件预测不扣减。未签 Grant、未操作 Docker/MySQL。
