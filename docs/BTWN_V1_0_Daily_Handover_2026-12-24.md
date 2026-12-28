# BTWN V1.0 — 2026-12-24 scoped development handover (latest candidate)

## 2026-12-28 iPhone 首发候选限定评估

2026-12-28 — Owner 批准 iPhone 首发仅可行性评估，复用11月26日既有 iOS 计划：MacBook Air/Xcode 已报告具备，本次确认 iPhone；仅实际版本待核验。固定 Main 9155c859557a5180ac4e9383446d1c9aeab0b6fe；#221 独立 Draft 不替代主基线。30/30 frontend TS/TSX/SCSS Git Blob 身份静态核对、9页面/10服务/17 Taro import；Taro RN runner旧 peer 已知维护风险，既有 SwiftUI 候选保留，增量比较现代 RN/Expo 及已有服务逻辑复用；Mac兼容性/Apple身份和市场/范围待决定。无测试、原生项目、运行或发行授权，原门禁与既有工时口径不变。[限定评估](../TODOLIST.md#2026-12-28-iphone-首发候选限定可行性评估)。

## 2026-12-28 #220 两项限定整改交接

2026-12-28 — Owner 交付 #220 原 HEAD `882dd49b1c136f3e35574183a55a3d4c583a180b` 独立报告 CHANGES_REQUIRED；保留其余适用 PASS_SCOPED，A 按 AWS 中国新账户官方注册 FAQ 修正法律实体资格表述，B 补齐固定 Main 的 31 个分派 method/path 至实际访问控制/handler 逐项映射（29 认证、2 例外）。仅文档补证，未改变源代码、Registry、测试、运行、工时预测或门禁；#220 维持 Draft 待两项限定增量复审。 [逐项映射](../TODOLIST.md#2026-12-28-220-整改-b--p0-050621-固定分派逐项证据)。

## 2026-12-27 三项现有 P0 限定交接

2026-12-27 13:03 UTC — Owner 批准连续三项现有 P0。固定 Main d71910bf9d4958b07d39d53a4603db1fc6850c2a 已合并 #219（独立限定通过，Tree 与候选一致）；P0-22 RC 待验。P0-25：大陆首发、个人主体，托管/备案/类目与实际处理依据待定；P0-23/35：大陆同地域优先评估，AWS 中国区个人注册不可行，国内云商尚未批准；P0-29/30：复用 #97/#99/#164/#132/#133，STEP-20 PARTIAL、21–23 BLOCKED，无新必须立即修复源码缺陷。此前 P0-05/06/21 31 项受限分派静态核验无新缺口。仅必要既有文档增量待审，不新增运行、源码、Registry 或测试。64–109 / 70–121h 条件预测、实际 UNKNOWN、预算 TBD；所有门禁不变。 [详情](../TODOLIST.md#2026-12-27-三项独立现有-p0-限定准备及核验)。

## 2026-12-27 P0-22 WeApp 证据和前轮合并回读

2026-12-27 — P0-22/SEC-06.9 复用 #101 和既有隔离 WeApp 构建方法。Owner 只读回查未取得当前 Main 同源 graph；R1 在源码字节守卫停止（core.autocrlf 将 LF 转 CRLF），R2 仅命令级 LF 归档修正，复用已取得 Git 对象。Owner 实际一次 production-mode WeApp 构建 exit 0；65/65 source manifest 对应固定 Git tree、1502/1502 installed lock/version/integrity metadata、56/56 dist 资产字节 SHA-256 复算一致；53 stats 资产、16 chunks、181 root module entries（177 个去重标识），16 个 JS/WXS 均有 stats asset，lodash-es 4.17.21 位于已安装依赖但此构建 graph/实际产物未发现，H5 相关标识亦未见。原始归档私有、固定身份及原件回读见报告；独立审核待定。保留 P0-22 OPEN：最终生产配置/微信发行包未验收，空 custom-wrapper chunk 未发出、关联资产过滤和未分块 WXS 有明确范围；不强改依赖、不重跑历史构建。不修改业务源码、不部署及触发 Actions，所有 G02/运行/发行门禁保持不变。 [限定证据](../Testing/Reports/P022_WeApp_Dependency_Reachability_20261227.md)。条件工时预测维持 64–109 / 70–121 h，实际 UNKNOWN、预算 TBD；不以限定构建证据机械扣减。

2026-12-26 20:44 UTC — #217、#218 独立限定复审 PASS_SCOPED，Owner 明确批准顺序合并。实际 #217 merge `b94d098c1cd536cf6e386fba9fcbde9faee7d7cd`，#218 merge / Main `b8d53c68c9a45194a1c4c27ed77fbf124dceca8f`，Tree `1624741b30444ec0b15b382b119cd491b920e311`，与已审候选完全一致；Registry 2.34/1040、原1029条完整保留。P0-24 本人反馈、共同确认/争议计数保持，消除共享反馈人数导致的伴侣提交状态泄露；父 P0-24 仍未关闭。旧“待审核”是历史状态，不重复审核测试。

## 2026-12-26 P0-24 私人反馈提交状态候选

2026-12-26 20:26:45 UTC — Owner 明确批准隐藏伴侣私人反馈提交状态及最小源码修正（#217 后续）。P0-24/PRI-01.4：共用 outcome summary 删除 `feedback_count`（GET、POST 确认、POST 反馈），保留本人 `my_feedback`、共同确认与争议计数、原评分逻辑及数据库结构；既有五份测试的响应契约断言和 DTO/前端类型/数据字典同步。复用实际固定源码及已核验 R2 依赖，新增 3 项唯一方法（隔离内存 SQLite 合成数据，实际 handler/DTO；基线两项双向隐私断言失败、路由映射通过；修正后 3/3 通过），8/8 Python AST 通过；非真实 HTTP、MySQL、CI 或完整 P0-24 验收。既有五份测试不重跑，未修改迁移/Workflow/权限，未启动 Docker/MySQL、AWS 或部署。独立复审待定，P0-24 不关闭；P0-22、P0-25 及全部门禁不变。 [定向证据](../Testing/Reports/P024_Feedback_Submission_Privacy_20261226.txt)。条件工时预测不机械扣减，实际 UNKNOWN、预算 TBD。

## 2026-12-26 三项非 G02 P0（独立 Draft）

> 2026-12-26 — Owner 批准三项现有非 G02 依赖 P0 离线核对。#216 文档限定接受，真实权威硬 HOLD；不重复模拟。P0-22/SEC-06.9：#101 依赖锁及构建配置精确复用，lodash-es 4.17.21 实际 V1 WeApp 模块图未取得；可达性未证，不强制改 pin。P0-24：feedback_count 与 my_feedback 可推断伴侣提交状态，既有政策待 Owner 决策（建议隐藏），不擅改契约。P0-25/PRI-01.5：复用 #104/#102 和153字段/30业务接口盘点，处理依据取决于真实首发、运营/托管、目的及专业核验；不增加统一同意框、不发布正式告知。三项核对完成，不关闭父 P0。 [核对详情](../TODOLIST.md#2026-12-26-非-g02-三项-p0-最小离线核对)。

## 23:12 independent review and targeted remediation (Draft)

Owner 转交 23:12 UTC 独立报告：#201 `7caf4b6a08dadd62f16c4a98327daceb9629ab10`、#202 `e499ef8016bba00988d6ef5383d98ea88461cf6f` PASS_SCOPED（不重审）；原 #203 `c7cd1a9befd6966c3f31c18119b1ef3ddba3a829`、原 #204 `cc885fc354ead8c91475d111b92622d01c8baa37` / Tree `a15937f11422703b3990dffe94fb9fd9e385ebc4` CHANGES_REQUIRED。最小修正：#203 `5ece8feb959555c2706f3326e1ca583e5085d750` / Tree `98b5c0dfb5a87fd328c44096c553b45f36342d3e` 保留已采集原始 stdout/stderr，inventory/Base64/命令失败或后续观察无法完成均显式 UNKNOWN_NO_RETRY，前缀保留专用状态，禁止包装为完整采集；#204 代码补正 `e1c18c9af01421dde0f9e25a75b7078ececebeb3` / Tree `2e2f2d9d2fea5a6554777ec97b085e18883e860d`，以 #203 原始 capture 字节、独立摘要、同 boot/window/原截止、完整 command receipt、inventory 原始解析及 helper/trigger/path/unit 比对绑定 preflight；两个组件仍无实际信任或执行授权。开发定向 11/11 + 10/10（原8+7中受影响回归15、新增6；Python 3.12.16 和本地3.13.5同一21方法，不累计）；#201/202 13项复用，不重跑，原记录和测试输出保留。仅改变两个候选，不修改历史固定运行 pin，不新建 P0。完整四步联合 HOLD，限定复审待定；实际 Main `ff4697e8afff275f50d7ef03678c7016b71ad15a` 不变。旧 AWS 已退出且实际账单待回读；不创建资源、签发/消费真实 Grant、安装/启动/加载镜像/执行SQL/迁移/恢复、触发Actions或发布。

文档同步后的最终 #204 HEAD/Tree 以远端 PR 回读及独立复审申请为准（本文件不自引用 Git 对象）。日终四项继续 PENDING，E-drive 与独立恢复未核验。

#197–200 已由独立审核限定通过（#200 R2/R4 原始归档、六包精确实际成员字节及内部版本已获补审 PASS_SCOPED），Owner 22:30 UTC 单独批准；四个实际 Merge 依次为 `1690c59345b5a946969be41d34d57215e3ee4498`、`cb1ec13db5f03ce0ec498ee539264eddbe5e213d`、`4667b09494543064606d50374c4857339590ccee`、`ff4697e8afff275f50d7ef03678c7016b71ad15a`。最终 Main Tree `6ae4286a31f9d85a87d02bcc83fd8ab79dfbeea1`，4/4 Tree 和 22/22 最终路径 Blob 与固定候选完全一致；Registry 2.31 1003 条、原986条保留。33 个历史开发自检方法复用；未重新执行，无现场安装或运行验收。

Owner 22:37 UTC 批准连续四步非激活 P0-26 最小必要候选。固定实际 Main `ff4697e8afff275f50d7ef03678c7016b71ad15a`；单一写入者，四个有实际变更的独立叠加 Draft PR，独立审核及合并待定。新增 28 个定向开发自检方法（7+6+8+7），Python 3.12.16 每组 exit 0，目标兼容本地 3.13.5 相同 28 项 exit 0（不累计）；Step3 初始7例通过后补充 partial receipt 防止把前缀误判完整，最终8例；原始两份输出保留。没有新 Guest、可信运行授权、真实消费、实际安装、服务启动、SQL 或迁移/备份恢复，也未触发 Actions。

| Step | Draft PR | 固定 HEAD | Tree/parent | 新方法 |
|---|---|---|---|---|
| 1 | [#201](https://github.com/ccczzzh/CoupleJudge/pull/201) | `7caf4b6a08dadd62f16c4a98327daceb9629ab10` | `9ac75de5baf7257c74eb61439101ba648cbcbb5c` | 7/7 |
| 2 | [#202](https://github.com/ccczzzh/CoupleJudge/pull/202) | `e499ef8016bba00988d6ef5383d98ea88461cf6f` | `5a1ec7cbf8f23d267939f6d18f3ca02fa2ef1ecf` | 6/6 |
| 3 | [#203](https://github.com/ccczzzh/CoupleJudge/pull/203) | `c7cd1a9befd6966c3f31c18119b1ef3ddba3a829` | `edb689f8354eef83530ba7a6b8e67767588faf11` | 8/8 |
| 4 | [#204](https://github.com/ccczzzh/CoupleJudge/pull/204) 历史审核对象 | `cc885fc354ead8c91475d111b92622d01c8baa37` | `a15937f11422703b3990dffe94fb9fd9e385ebc4` | 7/7（原版） |

待审后停止离线重复开发；须另行获得真实独立签发者信任锚/密钥托管、外部可验证高水位主体及唯一持久协调器（包括克隆/崩溃/回滚排除）、实际 AWS 控制面/IID/Guest 绑定、独立批准的原始限时和执行 supervisor、实际连续区间证据与六包依赖/trigger 闭包。旧双机已退出，不重开；旧账单实际回读待完成。实际 _trusted_ingress 和 _require_trusted_filesystem_ingress 保持无条件 HOLD，不以只读采集或字节匹配替代安装 NO-START 实机验收。后续独立 EC2/预算/期限/退出申请必须重新批准；旧 Hosted/B4 不变。 P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。 预测见 [唯一工时入口](../RELEASE_EFFORT_ESTIMATE.md)，实际 UNKNOWN。

## Daily closeout (CJ-STD-001 §7)
1. TODO/chronology/Registry/effort: prior actual merge reconciled in this authorized candidate; new four candidates pending independently reviewed remote integration (PENDING). Two independent findings are recorded under CJ-LL-133; all original successful outputs and remediation evidence retained.
2. Handover: current correct approved main and limits recorded in candidate; new candidate main merge pending (PENDING).
3. Reviewed source/checkpoint: prior four actual merged trees verified; new 4 Drafts pending independent review; Windows E-drive not inspected, PENDING.
4. Independent recovery and E-drive asset verification: NOT EXECUTED / PENDING, no database backup/restore. Old AWS exit accepted; pending actual cost balance. Daily closeout INCOMPLETE.

[Current canonical ledger](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-24真实信任与执行前置读回原始证据交接).

---

## Earlier same-day handover (historical only)

# BTWN V1.0 — 2026-12-24 scoped development handover (later Draft update)

2026-12-24 18:10 UTC：Owner 已接受五项固定离线候选的独立 PASS_SCOPED，并批准按 #192→#196 限定顺序合并。实际 Main `007aaf15c36ce026733c10839a829e2f0e1954a8` / Tree `6acde0c5aa454e86ad61d39e7f1d4eb9ced256d1`，5/5 合并 Tree、25/25 最终差异文件精确匹配；42 个新增定向开发自检（同一方法在不同 Python 的执行不累计），独立审核复用了有效输出并核对 17 项 Registry 引用，不声称独立重跑。未激活运行、未改变固定运行基线或使用历史 AWS 资源。

四项已授权 P0 离线增量以现有 P0-26/STEP-01–02 为范围，不新增 P0。33 个新增定向 unittest 方法通过（8+9+7+9，两种 Python 的相同方法不重复计算），安装器 AST 2/2、实际六份固定包字节经新只读入口验证 6/6。以实际 Main `007aaf15c36ce026733c10839a829e2f0e1954a8` 为固定起点，步骤依赖顺序交付；各自独立 Draft PR，统一独立复审待完成。 步骤1：Ed25519 真实密码学比较，三个不同角色的签名/外部 policy & ledger pin 与原证据 bytes 绑定，实际签发者信任及 AWS 平台验签现场未验收。步骤2：单一预指定协调器的原子目录 reservation、文件/目录 fsync、未知/重放保留 HOLD，本地候选不等于 Grant 或跨协调器防回滚保证。步骤3：复用 #196 和前两步，先验证全部计划/原始证据再单次保留离线审查记录，始终 HOLD、无执行能力。步骤4：精确六包只读原件 byte verifier、四 unit guard/固定顺序的受限安装候选，真实入口及实际根文件写入 unconditionally HOLD；仅合成 adapter 测试及本地实际原件校验，未安装或实际命令执行。

| Step | Draft | Fixed HEAD | Fixed Tree/parent | Actual developer test |
|---|---|---|---|---|
| 1 | [#197](https://github.com/ccczzzh/CoupleJudge/pull/197) | `ad2fe08b8baeb4c360daee01991a3d43c0f874e2` | `7ce7f35037ed24bf2beb1d333bb3c7a28d55a3dc` | 8/8 exit 0; same 8/8 exit 0, not cumulative |
| 2 | [#198](https://github.com/ccczzzh/CoupleJudge/pull/198) | `e4be0d8cd093ee300b1c2e9001f76b7ec012d2fe` | `31889992698fdc2314a0712a53d700788a7d7be2` | 9/9 exit 0; same 9/9 exit 0 not cumulative |
| 3 | [#199](https://github.com/ccczzzh/CoupleJudge/pull/199) | `75cc94d8591e5b1c2c3df208b91d0c4226f1ff75` | `fa41560f2abacd984e85f511dad9e143b5d62aac` | 7/7 exit 0; same 7/7 exit 0 not cumulative |
| 4 | 本批第4个 Draft | actual remote HEAD/Tree; no self-referential SHA claim | incremental parent `75cc94d8591e5b1c2c3df208b91d0c4226f1ff75` | AST 2/2, 9/9 target-specific unittest methods on Python 3.12.16 and 3.13.5 each exit 0 (same nine methods), original six actual package bytes 6/6 57,390,584 bytes exit 0 via new read-only verifier. |

真实签名信任锚/签发方可信身份、AWS 实时控制面/IID/Guest 身份、唯一权威持久协调器（包括崩溃/回滚/克隆排除与故障隔离）、安装专项授权、同 Guest 受信命令执行/全程证据与原截止、Engine 真实生命周期/独占写入、实际 MySQL build/SQL/CLI、隔离恢复和 G02 仍 HOLD。全部旧 AWS 演练资源已退出；禁止未经独立批准启动新资源、签发真实 Grant、安装、加载镜像、运行服务/数据库、迁移或恢复。旧 Hosted 和 B4 不变；实际账单额度仍待回读。 P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。 Forecast: see [canonical estimate](../RELEASE_EFFORT_ESTIMATE.md); actual hours UNKNOWN.

## Daily closeout (CJ-STD-001 §7)
- 1 TODO, chronology, registry, estimate: candidate synchronization proposed; exact prior merge state reconciled; new four Drafts not independently accepted or merged. PENDING remote main synchronization.
- 2 Latest handover: this proposed update preserves earlier dated snapshot below. PENDING independent review and authorized merge.
- 3 Reviewed source/checkpoint: prior five merged and exact remote objects verified; four new Drafts not reviewed. Separate daily approved checkpoint/Windows E-drive inventory NOT VERIFIED, PENDING.
- 4 E-drive asset recovery and isolated GitHub checkpoint restore: NOT VERIFIED, PENDING; no database backup/restore accepted, no synthetic tests substituted. Daily closeout INCOMPLETE; next step independent fixed candidate review only.

[Canonical ledger](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-24可信签名一次性消费与-no-start-执行器离线增量).

---

## Earlier same-day fixed handover snapshot (historical; superseded by verified merge above)

# BTWN V1.0 — 2026-12-24 scoped development handover (Draft)

固定原 Main `4dcfe537b687dcaf52f2f43c95d1867864861056`。当前交接是公开摘要；私有原始证据仅保留在获准私有渠道。2026-12-23～24：Owner 在获准的临时 AWS 双 Project 专用 Linux 空机中完成网络、镜像首启、身份与管理窗口限定实机验收；退出状态及退出三项过程证据均获独立 PASS_SCOPED。两台演练实例、根卷/ENI 和专用网络截至 2026-12-24 17:12:31 UTC 均已退出，未触碰账号默认资源；本次 48h 期限未延长。账单/额度实际回读仍待提供，不宣称零费用。R2 软件制品完整性、R3 防启动设计、R4 原件与限定实际预检已通过对应范围审查；未实际安装软件/启动服务/加载镜像/运行 DB。限阅证据及固定身份仅在获准私有审查渠道保存，不在公开仓复制。

## Five actual non-activating candidates

[执行台账](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-24aws-非激活五步候选及退出登记) and [canonical TODO](../TODOLIST.md).

| 步骤 | Draft | 固定 HEAD | 新增定向开发自检 |
|---|---|---|---|
| 1 | [#192](https://github.com/ccczzzh/CoupleJudge/pull/192) | `1665f936e2cbf6bc2435f2ac856c06e3ee104c06` | 8/8 exit 0 |
| 2 | [#193](https://github.com/ccczzzh/CoupleJudge/pull/193) | `ff15d235bc23a4db305eacaf8e990456c6994f82` | 7/7 exit 0 |
| 3 | [#194](https://github.com/ccczzzh/CoupleJudge/pull/194) | `c38ab0d4492739d1583ea840cfbbce3960fd2617` | 9/9 new methods exit 0 on 3.12.16; same 9/9 on target-compatible local 3.13.5 (not cumulative), AST 2/2 |
| 4 | [#195](https://github.com/ccczzzh/CoupleJudge/pull/195) | `f3892a9476d34c5af0a6dde7f80b665e0a984c8d` | 13/13 exit 0 |
| 5 | 本 Draft 的集成候选 | 以实际 HEAD/Tree 为准 | Python 3.12.16 与 3.13.5 同一五例各 5/5 exit 0，不累计 |

实际新 Guest 的独立身份、全量依赖闭包与四个 unit 初始状态、可信安装/全程 no-start 验收、独立审核及 Owner 实际一次性授权的真实来源与原子消费、双主机可信启动/同连接/独占写入/TOCTOU、实际镜像加载与 build、#105 固定源 staging/真实 Helper、可信 SQL/CLI/Exec、隔离 SFTP/备份恢复、迁移与 G02 均继续 HOLD。既有 Hosted Run/Environment 约束不能伪造为 AWS 身份；B4 历史镜像 pin 不换不绕过；主机均已退出，禁止未经单独批准创建新资源。

## Closeout controls
- Canonical documents: this draft includes proposed TODO/ledger/effort/chronology/LL/Registry sync; NOT merged, independent review pending; closeout PENDING.
- Handover: draft recorded with exact earlier candidate identities and current restrictions; main handover remains historical until authorized merge; PENDING.
- Source checkpoint/local snapshot: exact Git candidate branches generated; no approved separate E-drive/Windows checkout verification, PENDING.
- Remote recovery and backup: actual limited private exercise exit evidence preserved; not a database backup/recovery or final receipt, PENDING. Do not mark daily closeout COMPLETE or operate protected resources.

P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。 64–109 / 70–121 h 条件预测；实际 UNKNOWN、预算 TBD。新增离线候选及空机退出无可量化现场工时扣减依据，不机械扣减。

Do not re-create EC2, issue Grant, install/activate services, access protected local engine, enable/trigger Actions, run Docker/MySQL/SQL, migrate, restore, release FIFO, or deploy. Next ready action only independent incremental review of fixed draft candidates. Any fresh exercise requires a separate approved identity, cost, time and exit plan; no inheritance of old live evidence or permissions.
