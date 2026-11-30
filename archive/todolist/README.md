# 历史 ToDoList 归档（CoupleJudge / 之间 · BTWN）

**归档建立：2026-11-24（Europe/London）**。此目录保存先前的任务计划与进度快照，不代表当前发布许可。**当前唯一维护的主清单**：仓库根目录 [TODOLIST.md](../../TODOLIST.md)。

本目录保留早期从 `main` 根目录迁移的 7 份历史 TODO 和多次根目录 `TODOLIST.md` 原文快照。2026-11-24 新增 `pre-G4H3E2`：它是当日已有 3G-4G-2 主版在 3G-4H 进展写入前的逐字副本。历史文件不覆盖，具体变更可通过 Git 历史追溯。可通过 Git 历史进一步审计每份版本。

| 原文件 | 归档文件 | 日期 / 版本 |
|---|---|---|
| `BTWN_Complete_Development_TODO_2026-11-07.md` | [BTWN_Complete_Development_TODO_2026-11-07.md](./BTWN_Complete_Development_TODO_2026-11-07.md) | 2026-11-07 |
| `BTWN_Complete_Development_TODO_2026-11-08_revA.md` | [BTWN_Complete_Development_TODO_2026-11-08_revA.md](./BTWN_Complete_Development_TODO_2026-11-08_revA.md) | 2026-11-08 |
| `BTWN_Complete_Development_TODO_2026-11-08_revB.md` | [BTWN_Complete_Development_TODO_2026-11-08_revB.md](./BTWN_Complete_Development_TODO_2026-11-08_revB.md) | 2026-11-08 |
| `BTWN_Complete_Development_TODO_2026-11-14_revC.md` | [BTWN_Complete_Development_TODO_2026-11-14_revC.md](./BTWN_Complete_Development_TODO_2026-11-14_revC.md) | 2026-11-14 |
| `BTWN_Complete_Development_TODO_2026-11-14_revD.md` | [BTWN_Complete_Development_TODO_2026-11-14_revD.md](./BTWN_Complete_Development_TODO_2026-11-14_revD.md) | 2026-11-14 |
| `BTWN_Complete_Development_TODO_2026-11-14_revE.md` | [BTWN_Complete_Development_TODO_2026-11-14_revE.md](./BTWN_Complete_Development_TODO_2026-11-14_revE.md) | 2026-11-14 |
| `BTWN_Complete_Development_TODO_2026-11-15_revF.md` | [BTWN_Complete_Development_TODO_2026-11-15_revF.md](./BTWN_Complete_Development_TODO_2026-11-15_revF.md) | 2026-11-15 |
| `TODOLIST.md`（更新前） | [TODOLIST_2026-11-24_pre-G4G2.md](./TODOLIST_2026-11-24_pre-G4G2.md) | 2026-11-24 / 早期工作快照 |
| `TODOLIST.md`（当日 3G-4G-2 主版，3G-4H 后更新前） | [TODOLIST_2026-11-24_pre-G4H3E2.md](./TODOLIST_2026-11-24_pre-G4H3E2.md) | 2026-11-24 / V4 全回归前快照 |

| `TODOLIST.md`（2026-11-24 收工版） | [TODOLIST_2026-11-25_pre-B4_9B6C.md](./TODOLIST_2026-11-25_pre-B4_9B6C.md) | 2026-11-25 归档 / 原文截至 3G-4H-3E1-R2 |

## 阅读与版本原则

- 历史文件中的“当前进度”“当前文件路径”“已完成百分比”“TODO”“main 分支状态”等描述，**只对该版本编写时点成立**。
- 历史 2026-11-24 收工 TODO 曾更新到 **`3G-4H-3E1-R2 V4 timeout security PASS`，`3G-4H-3E2 PENDING`**。早期快照截至 `3G-4G-2 PASS`；均不得与未来实测混淆。最新交接见 [`2026-11-24 Handover`](../../docs/BTWN_V1_0_Daily_Handover_2026-11-24.md)。
- 百分比不是自动从勾选框计算，正式发布始终需全部 P0 及 GO/NO-GO 审批。
- 历史快照保留原始 Git blob SHA，可在 GitHub 的文件历史及本次文档归档提交中核查。

- 2026-11-25 最新主 TODO：[TODOLIST.md](../../TODOLIST.md)；[当日收工交接](../../docs/BTWN_V1_0_Daily_Handover_2026-11-25.md)。截至 B4.9B6B-R1 PASS，B4.9B6C-R1 已准备、未运行。旧根 TODO 的原始 blob SHA：`8019ec3ba70a9f277df8cd8f211241c3ce2d56c8`，本次直接复用该 blob。

- 2026-11-26 归档：[11-25 收工原版 TODO](./TODOLIST_2026-11-26_pre-C3_8_parser_fix.md)，直接复用 blob `a1114e425808d155f76f8959016733a3f09ede40`，不改原文。当前 [TODOLIST](../../TODOLIST.md) 与 [11-26 handover](../../docs/BTWN_V1_0_Daily_Handover_2026-11-26.md)。

- 2026-11-27: [2026-11-26 TODO snapshot](./TODOLIST_2026-11-27_pre-B4-unified.md) preserved from base commit `1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77`. See [2026-11-27 handover](../../docs/BTWN_V1_0_Daily_Handover_2026-11-27.md).

- 2026-11-27: [Pre-main-sync-close TODO](./TODOLIST_2026-11-27_pre-main-sync-close.md) preserved byte-for-byte from `906f1381890eabad132d8f4bb9019f1788bc4d9c`; root TODO updated for scoped B4 closure, B5 progress and historical archive reconciliation. Release remains V1_NO_GO.

- 2026-11-27 晚间： [E5C 权限验收更新前主 TODO 原文](./TODOLIST_2026-11-27_pre-E5C-access-update.md)，直接复用 Git blob `59552cb9a4c655f66f7093fe6f3a1217f7bc2d15`，基线 commit `d3de80d9e684aeca6fe9805a03956e08429f4029`。最新 [主 TODO](../../TODOLIST.md) 汇总 B5.2D5–E5C 与发行路线；仅文档更新，B5 业务代码未合并，V1_NO_GO。

- 2026-11-27 21:25： [R4 闭环更新前 TODO 原文](./TODOLIST_2026-11-27_pre-device-prep-R4-close.md)，复用原 blob `e864512c2486aec87d63533fcc74a2f5cd1337c6`，基线 commit `7f55625edb98a1670055f3ca78b53e4b2b655341`。主 TODO 记录 R2 FAIL、R3-DIAG PASS、R4 PASS；真实 A/B API NOT_TESTED，V1_NO_GO。

- 2026-11-27 21:39： [R5 A/B 核心验收更新前 TODO](./TODOLIST_2026-11-27_pre-E5C-core-AB-pass.md)，复用原 blob `4b9119cbef0a1738a24539cd2cf15634b74780ed`，基线 commit `f38c3e9ae81b3cb3b9cc037cf8d6ac860089cb2d`。R4 A 首次 FAIL、契约诊断与 R5 准备 PASS、A/B 核心 GET 6/6 PASS；全量 E5C 未签核，V1_NO_GO。

- 2026-11-27：[扩展 A/B 36/36 验收更新前 TODO](./TODOLIST_2026-11-27_pre-E5C-extended-AB-pass.md)，原 blob `62027298652eee4bd35fe74dc7a71de2c850c81f`，基线 commit `c9e63df0cfd9dc1aa0e5d4bb8d7e17993be4cb85`；扩展契约、准备及双端实测 PASS，最终复核与 E5C Gate 尚未完成。

- 2026-11-27 21:54：[E5C 证据冻结更新前 TODO](./TODOLIST_2026-11-27_pre-E5C-evidence-freeze.md)，原 blob `5363c04832c6e299687d7810ad4ffda4a75be435`，基线 commit `eb1a0efd7c91fa8745189f456de843cea15cca72`；最终复核与证据冻结 PASS，剩余 UI 及正式 Gate 未完成。

- 2026-11-27 21:57：[E5C 正式签核更新前 TODO](./TODOLIST_2026-11-27_pre-E5C-final-gate.md)，原 blob `72851bacad16b8673a985a6075cefaf30fd27cee`，基线 commit `844fc4dc4dd18e553db360cefd089fdaa0e19f96`；E5C PASS_WITH_EXPLICIT_LIMITS，E5D NOT_STARTED，V1_NO_GO。

- 2026-11-27 22:02：[E5D 基线更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-baseline-pass.md)，原 blob `ed9ac9dd2e7428f73e7d2148fc927db73408474b`，基线 commit `27b13edb1a1157d92c48360b1582dabcd268d148`；E5D.1 PASS，实际重绑未执行，V1_NO_GO。

- 2026-11-27：[E5D 重绑 UI 更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-rebind-ui-pass.md)，原 blob `d266eb417f6e0049a3bb47f6afe7b730ac30e84a`，基线 commit `31ceff346e5753f368ce4b436dd5822a16c72bfd`；E5D.2 用户报告 10/10，E5D.3 待实测。

- 2026-11-27：[E5D.3 首次 DB FAIL 更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-post-rebind-db-fail.md)，原 blob `8028dc5a97ec63e2d9caacfb932d3ef802508264`；26/27，单项邀请断言待诊断。

- 2026-11-27：[E5D 邀请方向诊断更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-invite-direction-diag.md)，原 blob `87e43474d65cb49be33e07388c7ff261996dc851`；诊断取证 PASS，原断言仍 FAIL，实际方向待核实。

- 2026-11-27：[E5D 邀请方向更正前 TODO](./TODOLIST_2026-11-27_pre-E5D-direction-correction.md)，原 blob `be426fda0f0c78e097482120d9c914d75904e112`；用户确认 B→A，R2 待实测，保留原失败。

- 2026-11-27：[E5D.3 R2 PASS 更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-post-rebind-R2-pass.md)，原 blob `2144f34ae12657054327222ac99be3726fd8d1ac`；R2 27/27、E5D.4 待执行。

- 2026-11-27：[E5D ACCESS-CONTRACT 更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-access-contract-pass.md)，原 blob `f1642eb0f41c4d839474a26e8cb13f38270b0027`；契约 PASS，双端准备待执行。

- 2026-11-27：[E5D DEVICE-PREP 更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-device-prep-pass.md)，原 blob `1b9328f61590f7392b659be29c30c0970a1c1e3f`；准备 PASS，真实双端 GET 待执行。

- 2026-11-27：[E5D 双端认证 GET 更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-authenticated-AB-pass.md)，原 blob `942e2c500c6fa1add92eacc9508dbff9fd91d6de`；双端42/42已报告，待复核与冻结。

- 2026-11-27 22:27：[E5D 权限测试后数据复核更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-post-access-preservation-pass.md)，原 blob `bd5d7e1a45a83c72de1ccf1ee61fb0cdc18218e9`；复核27/27 PASS，projection 一致，证据冻结待执行。

- 2026-11-27 22:29：[E5D.4 冻结通过更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-access-freeze-pass.md)，原 blob `fb59377daf2f5eb8765919f280b3c1b1703534d2`；E5D.4 evidence freeze PASS，E5D.5 mock 待执行。

- 2026-11-27 22:32：[E5D.5A mock 通过更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-async-mock-pass.md)，原 blob `357b4855d6b882a36d148f39aa002b96ce2b700a`；14/14 mock PASS，页面与缓存待核验。

- 2026-11-27 22:37：[E5D.5B 静态扫描通过更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-page-cache-audit-pass.md)，原 blob `8f39b314b90331be56bcf998546abe186a41eee3`；6/6 PASS，Profile 差异及真机检查待核对。

- 2026-11-27 22:39：[E5D.5B Profile 差异取证更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-profile-diff-capture-pass.md)，原 blob `436c5cc7545fb52f237842881f50c88097d1fd30`；取证 PASS，三组 auth 变更待语义审阅。

- 2026-11-27：[E5D.5B Profile 前端语义审阅更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-profile-semantic-review.md)，原 blob `dae2525a12f34db62527d0b4812938ffbb96c094`；三处身份加固已审阅，冻结 logout 后端契约及真机检查待核对。

- 2026-11-27 22:42：[E5D.5B Logout 静态契约更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-logout-contract-review.md)，原 blob `583afe5ec818a10bec00b861bdff63da62685bd2`；候选身份检查调用链通过，真实 POST 与 UI/存储验收仍待执行。

- 2026-11-27：[E5D.5C 双端 UI 验收更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-page-ui-pass.md)，原 blob `36d44fd8d6e3852fac1229ca64bf6a8813cef349`；UI 16/16 已报告，存储键验收待执行。

- 2026-11-27：[E5D.5C 存储检查更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-storage-pass.md)，原 blob `416a01654e279f218e906082778b9ac7c9ae20e7`；双端存储2/2已报告，限定证据签核待执行。

- 2026-11-27 22:49：[E5D.5 限定签核更新前 TODO](./TODOLIST_2026-11-27_pre-E5D-isolation-gate-pass.md)，原 blob `e35bd8cf053aa17460c69fba0dce77e893d7f85e`；限定签核通过，E5D.6A 基线待执行。

- 2026-11-27 日终：[EOD handover 前 TODO](./TODOLIST_2026-11-27_pre-EOD-handover.md)，原 blob `e3444412ee167b27b900bf206466d76a165c3e31`；E5D.5 限定签核通过，E5D.6A 次日恢复。最新交接见 [EOD handover](../../docs/BTWN_V1_0_Daily_Handover_2026-11-27_EOD.md)。

- 2026-11-28：[每日五项交接规范更新前 TODO](./TODOLIST_2026-11-28_pre-daily-checkpoint-standard.md)，原 blob `ddf5555a07ef0a79ee28f524c6438043e5a724ed`；CJ-STD-001 v1.1 生效，首次 B5 checkpoint 与独立加密备份/恢复验证待执行。

- 2026-11-28：[E5D.6A 首次失败更新前 TODO](./TODOLIST_2026-11-28_pre-E5D-pre-case-baseline-fail.md)，原 blob `b1a5126f7f1c08806e184e7dbd5a93cfe4182043`；恢复环境后 inherited R2 FAIL，待诊断。

- 2026-11-28：[E5D.6A inherited host 诊断更新前 TODO](./TODOLIST_2026-11-28_pre-E5D-inherited-host-diag.md)，原 blob `a00a4439ecd777461645326930d5998e5ffc4061`；D5B host 阶段 FAIL，未取得 DB witness。

- 2026-11-28：[E5D tmpfs 风险更新前 TODO](./TODOLIST_2026-11-28_pre-E5D-tmpfs-risk.md)，原 blob `f84ab6480c3ef86affe1697715832b45c005589b`；Ownership db 失败，原 harness 要求 tmpfs，待只读核实实际数据与备份。

- 2026-11-28：[E5D tmpfs 重新初始化确认前 TODO](./TODOLIST_2026-11-28_pre-E5D-tmpfs-reinit-confirmed.md)，原 blob `42f8a6fb09c55643a37684fa5420618c6ffab076`；原运行状态丢失，独立备份可恢复性待查。

- 2026-11-28：[E5D 空数据库确认前 TODO](./TODOLIST_2026-11-28_pre-E5D-empty-db-confirmed.md)，原 blob `f0ea55b19c4e036d4540452a5cf46f2813c8db70`；0 非系统表，进入 RECOVERY-R0，旧备份可用性未证实。

- 2026-11-28：[RECOVERY-R0.1 存储检查更新前 TODO](./TODOLIST_2026-11-28_pre-recovery-r0-1-storage.md)，原 blob `64a0000a8c248604ede3f070dc0e5cc29bd87115`；存储容量检查通过，独立 USB F: 候选，R0.2 待执行。

- 2026-11-28：[RECOVERY-R0.2A 归档预检更新前 TODO](./TODOLIST_2026-11-28_pre-recovery-r0-2a-preflight.md)，原 blob `5c040032228b617a4a10e51306aadaa92891954d`；本地两条变更待审阅，远端领先35（更新前），加密工具与备份目标待确认。

- 2026-11-28：[备份设置确认前 TODO](./TODOLIST_2026-11-28_pre-recovery-backup-settings.md)，原 blob `828d5563fec483ea7f3c1903fe6603f27ef2b180`；用户确认 F: 和安装 7-Zip，其他旧数据库备份不确定，R0.2B 待报告。

- 2026-11-28：[RECOVERY-R0.2B 增量核验更新前 TODO](./TODOLIST_2026-11-28_pre-recovery-r0-2b-hash-audit.md)，原 blob `0c39806bc209a054626feb2e1b576f0078fab6be`；49份B5脚本21匹配/28未匹配，待本地保全及内容审核，winget可用。

- 2026-11-28：[RECOVERY-R0.2C-1 脚本保全更新前 TODO](./TODOLIST_2026-11-28_pre-recovery-r0-2c1-preservation.md)，原 blob `cec9c7eac935061067fcd99996fa551ebbd2949d`；61/61复制、3/3 pin，7-Zip 路径待核实，未上传或独立备份。

- 2026-11-28：[7-Zip 路径确认前 TODO](./TODOLIST_2026-11-28_pre-recovery-7zip-path-verified.md)，原 blob `3196d8a970a3c82fd4496e6ce6befe507d258d04`；安装在 D 盘，待合成加密恢复测试。

- 2026-11-28：[7-Zip 合成加密首次失败更新前 TODO](./TODOLIST_2026-11-28_pre-recovery-7zip-smoke-fail.md)，原 blob `be57e2bdc80a9c6df8ee6ee06c097e6f21a7f721`；创建成功，错误密码阶段提前中止，R2 待验证。

- 2026-11-28：[7-Zip 合成加密 R2 通过前 TODO](./TODOLIST_2026-11-28_pre-recovery-7zip-smoke-r2-pass.md)，原 blob `bbd6728f01bf7a92d9a45728ad59c2b163fc56e3`；合成恢复通过，优先独立加密资产快照，再内容审核与 checkpoint。

- 2026-11-28：[完整加密快照首次重解析点失败前 TODO](./TODOLIST_2026-11-28_pre-recovery-full-snapshot-reparse-fail.md)，原 blob `3d87dabe0818ca089cfb58b27597d1826147a841`；源清单安全拦截，归档尚未开始，待只读核对链接。

- 2026-11-28：[重解析点清单通过前 TODO](./TODOLIST_2026-11-28_pre-recovery-reparse-inventory-pass.md)，原 blob `f6802373541766e52e19a21afc8bd1cae8b82e1e`；唯一内部 junction 已定位，待 R2 加密快照及恢复。

- 2026-11-28：[不加密备份规范更新前 TODO](./TODOLIST_2026-11-28_pre-unencrypted-backup-policy.md)，原 blob `99b0df5c299005d4ed58789810df267cafd88691`；用户选择全部本地不加密，CJ-STD-001 v1.2，R3 实测待执行。

- 2026-11-28：[完整不加密快照 R3 通过前 TODO](./TODOLIST_2026-11-28_pre-recovery-full-snapshot-r3-pass.md)，原 blob `abed971fa73278a290b3612fb8e95fddb4f3a131`；259377 文件恢复与源核验通过，数据库未备份，待内容审核/checkpoint。

- 2026-11-28：[安全初筛完成前 TODO](./TODOLIST_2026-11-28_pre-recovery-security-prefilter-pass.md)，原 blob `0b5b47d27fe823d14021c49ac107d72974e4bff9`；202/202备份匹配、38重点审核，未授权上传。

- 2026-11-28：[B5 候选源码对比完成前 TODO](./TODOLIST_2026-11-28_pre-recovery-baseline-comparison-pass.md)，原 blob `0967623bd33618cdf15d44ae31430ccd98dad59b`；140候选中133一致/仅换行、7差异，61脚本待审。

- 2026-11-28：[七文件审阅包准备完成前 TODO](./TODOLIST_2026-11-28_pre-recovery-source-review-packet-ready.md)，原 blob `d9eb7f5729838869f563dfda309b8b0aa2e8e8ac`；7/7 pin，实际内容审核待完成。

- 2026-11-28：[七核心源码静态审核前 TODO](./TODOLIST_2026-11-28_pre-recovery-seven-source-review.md)，原 blob `80d54eb04a70bcd73357c624b2463cbdd916fa96`；七文件原始指纹匹配、仅 checkpoint 准入、61脚本待审。

- 2026-11-28：[61脚本对比完成前 TODO](./TODOLIST_2026-11-28_pre-recovery-script-comparison-complete.md)，原 blob `aef4e990744c69f3acef11ceb80d7f808ff6c50b`；61/61指纹一致，固定main树无直接匹配，内容审核待完成。

- 2026-11-28：[第一批测试脚本审阅包准备前 TODO](./TODOLIST_2026-11-28_pre-recovery-script-batch-a-packet-ready.md)，原 blob `d6faf6fc7042c8e3c8090b60c41b44b5a8523a8a`；4/4 pin，实际内容审核待完成。

- 2026-11-28：[第一批测试脚本实际审核前 TODO](./TODOLIST_2026-11-28_pre-recovery-script-batch-a-content-reviewed.md)，原 blob `69d92e167f1149b536ac79dec0eefdde1cb2faf1`；4/4原件静态审核，建议仅本地保留，B1待审。

- 2026-11-28：[B1脚本审阅包准备前 TODO](./TODOLIST_2026-11-28_pre-recovery-script-batch-b1-packet-ready.md)，原 blob `aa809a014be396ea7061a3b611477754560ec53b`；5/5 pin，实际审核待完成。

- 2026-11-28：[B1脚本实际审核前 TODO](./TODOLIST_2026-11-28_pre-recovery-script-batch-b1-content-reviewed.md)，原 blob `4e2a18b19b2b87537b1aaca0b0081d76df52fe15`；累计9/61实际审核，剩余范围待用户确认。

- 2026-11-28：[最小必要归档范围确认前 TODO](./TODOLIST_2026-11-28_pre-minimal-checkpoint-scope-approved.md)，原 blob `5d3b0bdda57c3bd1bc5daa0cc8e16d2c8fecfa42`；用户确认方案A，八文件候选准入、60脚本仅本地、52未读不作通过。

- 2026-11-28：[本地checkpoint准备完成前 TODO](./TODOLIST_2026-11-28_pre-local-checkpoint-ready.md)，原 blob `42f212d9d47cba04798fd09b0ff18e6acc7b1e4f`；68/68原件、9/9回读，本地commit固定，远端待验证。

- 2026-11-28：[远端checkpoint验收前 TODO](./TODOLIST_2026-11-28_pre-remote-checkpoint-verified.md)，原 blob `e0fcd19326fc1766b48fcb0350b8983ca5a05321`；远端独立9/9字节指纹核验PASS，增量备份待完成。

- 2026-11-28：[增量备份首次失败前 TODO](./TODOLIST_2026-11-28_pre-incremental-first-fail.md)，原 blob `344beb17aefbb728b1b8c6f6a3a14cca0fb9a73d`；7-Zip校验值拼写错误，未开始备份，R2待执行。

- 2026-11-28：[R0资产保护收尾前 TODO](./TODOLIST_2026-11-28_pre-recovery-r0-asset-closeout.md)，原 blob `11b6c3b1675743ca167bc56b0a582d6de5294588`；增量文件/Git实际恢复PASS，限定R0签核，数据库待处理。

- 2026-11-28：[R1旧备份预检结果记录前 TODO](./TODOLIST_2026-11-28_pre-r1-preflight-results.md)，原 blob `f2f399af66273e4fcc4b24d4d59e0dcf8c32a9a1`；限定扫描完成，未发现有效B5备份，设计授权待确认。

- 2026-11-28：[R1设计授权前 TODO](./TODOLIST_2026-11-28_pre-r1-design-authorized.md)，原 blob `c249d670a9fc26d1ced30eca988da71cf4f5ab1c`；用户授权设计/预检，旧B4迁移保护需独立适配，实施未授权。

- 2026-11-28：[R1.1预检审核前 TODO](./TODOLIST_2026-11-28_pre-r1-1-preflight-review.md)，原 blob `659539aa91374d4169b3908e65e40c7caeb9434c`；140源码PASS，旧容器2/6，迁移helper与容器诊断待完成。

- 2026-11-28：[R1.1诊断结果记录前 TODO](./TODOLIST_2026-11-28_pre-r1-1-diag-result.md)，原 blob `33a3f61e82f0ca6ac49a5d8607b3b49da6f50c00`；旧ID6/6、迁移链9/9及依赖8/8通过，容器详情待分字段检查。

- 2026-11-28：[R1.1设计签核前 TODO](./TODOLIST_2026-11-28_pre-r1-1-design-closeout.md)，原 blob `4e7b96607d1938d5f93b588216658f5dfc315c5e`；98/98字段、3/3镜像，设计限定PASS，DB-only实施待授权。

- 2026-11-28：[R1 D6.1 EOD更新前主TODO](./TODOLIST_2026-11-28_pre-R1-D6-1-EOD.md)，原 blob `c0ae904a07dd68c5a96b36055b575b1bde1fa7cb`；原文保留，当前状态见主TODO。

- 2026-11-30：[Lessons Learned 台账建立前 TODO](./TODOLIST_2026-11-30_pre-lessons-learned.md)，原 blob `181780e61b626acc1af8ce67de9dd16ea581ff20`；原文完整保留。

- 2026-11-30：[04A.1-D2结果登记前TODO](./TODOLIST_2026-11-30_pre-resume-04A1-D2-result.md)，原 blob `e8b1430ebc66d6acf836f75a01e74f30db6929bd`；原文保留。

- 2026-11-30：[04A.1-D3结果登记前TODO](./TODOLIST_2026-11-30_pre-resume-04A1-D3-result.md)，原 blob `f5647dea9074f3f495d17a54670aa8a40ab5d191`；原文保留。

- 2026-11-30：[冷备份实施授权前TODO](./TODOLIST_2026-11-30_pre-cold-backup-implementation-auth.md)，原 blob `3772fbdf34f1d4981d0dc58b25c17241635a8f15`；原文保留。

- 2026-11-30：[04A.2-A结果登记前TODO](./TODOLIST_2026-11-30_pre-04A2-A-result.md)，原 blob `3782ce6ec8d56efbef89b2b3e123811b9926c54c`；原文保留。

- 2026-11-30：[04A.2-A-D1结果登记前TODO](./TODOLIST_2026-11-30_pre-04A2-A-D1-result.md)，原 blob `d698970aa9bd0e328c6162281e568efed65fb189`；原文保留。

- 2026-11-30：[04A.2-A-D2结果登记前TODO](./TODOLIST_2026-11-30_pre-04A2-A-D2-result.md)，原 blob `908a74c91822c368a7575ec40f504c8f47f7d28b`；原文保留。

- 2026-11-30：[强制Lessons Learned准则及A-R2结果登记前TODO](./TODOLIST_2026-11-30_pre-mandatory-lessons-gates.md)，原 blob `938ed06da562a560c46ae160a061e0b40b37c164`；原文保留。

- 2026-11-30：[基线登记库及强制准则建立前TODO](./TODOLIST_2026-11-30_pre-baseline-registry.md)，原 blob `c600b6a7590769043963f092ec6f89c551e50319`；原文保留。

- 2026-11-30：[04A.2-A-D3结果登记前TODO](./TODOLIST_2026-11-30_pre-04A2-A-D3-result.md)，原 blob `41b6dda5e2ddc50b76b90987a08b10946faeac4d`；原文保留。

- 2026-11-30：[04A.2-A-D3限定批准前TODO](./TODOLIST_2026-11-30_pre-04A2-A-D3-gate-approval.md)，原 blob `5fcfa456a06ddf24fb1df133903e852b805a64e2`；原文保留。

- 2026-11-30：[D4登记库缺失结果登记前TODO](./TODOLIST_2026-11-30_pre-04A2-A-D4-registry-failure.md)，原 blob `16ecdb18a2914f9f731d9dd0c2176a1c4b7c9b3b`；原文保留。

- 2026-11-30：[D4-PREP结果登记前TODO](./TODOLIST_2026-11-30_pre-04A2-A-D4-PREP-result.md)，原 blob `b0a7c585e34d19160dbfa35c8d24e1e92c7f734e`；原文保留。

- 2026-11-30：[D4-R2结果登记前TODO](./TODOLIST_2026-11-30_pre-04A2-A-D4-R2-result.md)，原 blob `7320b686b6a6af9ed29ee13b48a27ebafed95c38`；原文保留。

- 2026-11-30：[D4-D1结果登记前TODO](./TODOLIST_2026-11-30_pre-04A2-A-D4-D1-result.md)，原 blob `71745cd66be5aa530f60a6a6cbef8d903565416a`；原文保留。

- 2026-11-30：[D4-D2结果登记前TODO](./TODOLIST_2026-11-30_pre-04A2-A-D4-D2-result.md)，原 blob `0b5c30dadd15b952d69898457d655d6090416fc5`；原文保留。

- 2026-11-30：[D4限定策略批准前TODO](./TODOLIST_2026-11-30_pre-D4-gate-approval.md)，原 blob `beadc7149b0b53cd34911888324130583c052742`；原文保留。

- 2026-11-30：[D4-R3登记状态失败前TODO](./TODOLIST_2026-11-30_pre-D4-R3-registry-contract-failure.md)，原 blob `bd86ad12a60dd6d4e14ee74e805fc918bef7669b`；原文保留。

- 2026-11-30：[D4-R3-R2结果登记前TODO](./TODOLIST_2026-11-30_pre-D4-R3-R2-result.md)，原 blob `a3b4f2f1010c57533073990c9044b34686d76c3b`；原文保留。

- 2026-11-30：[D4结果门禁批准前TODO](./TODOLIST_2026-11-30_pre-D4-result-gate-approval.md)，原 blob `b54e617ec26966573922ccd2d023eb64d90d89dc`；原文保留。

- 2026-11-30：[日终更新前TODO](./TODOLIST_2026-11-30_pre-EOD.md)，原 blob `5acffbcc515812d8540bf9fe55d5183cce8add20`；原文保留。
