# CoupleJudge / BTWN V1.0 — 剩余开发工时估算

> 2026-12-27 13:03 UTC — Owner 批准连续三项现有 P0。固定 Main d71910bf9d4958b07d39d53a4603db1fc6850c2a 已合并 #219（独立限定通过，Tree 与候选一致）；P0-22 RC 待验。P0-25：大陆首发、个人主体，托管/备案/类目与实际处理依据待定；P0-23/35：大陆同地域优先评估，AWS 中国区个人注册不可行，国内云商尚未批准；P0-29/30：复用 #97/#99/#164/#132/#133，STEP-20 PARTIAL、21–23 BLOCKED，无新必须立即修复源码缺陷。此前 P0-05/06/21 31 项受限分派静态核验无新缺口。仅必要既有文档增量待审，不新增运行、源码、Registry 或测试。64–109 / 70–121h 条件预测、实际 UNKNOWN、预算 TBD；所有门禁不变。 [详情](TODOLIST.md#2026-12-27-三项独立现有-p0-限定准备及核验)。

> 2026-12-27 — P0-22/SEC-06.9 复用 #101 和既有隔离 WeApp 构建方法。Owner 只读回查未取得当前 Main 同源 graph；R1 在源码字节守卫停止（core.autocrlf 将 LF 转 CRLF），R2 仅命令级 LF 归档修正，复用已取得 Git 对象。Owner 实际一次 production-mode WeApp 构建 exit 0；65/65 source manifest 对应固定 Git tree、1502/1502 installed lock/version/integrity metadata、56/56 dist 资产字节 SHA-256 复算一致；53 stats 资产、16 chunks、181 root module entries（177 个去重标识），16 个 JS/WXS 均有 stats asset，lodash-es 4.17.21 位于已安装依赖但此构建 graph/实际产物未发现，H5 相关标识亦未见。原始归档私有、固定身份及原件回读见报告；独立审核待定。保留 P0-22 OPEN：最终生产配置/微信发行包未验收，空 custom-wrapper chunk 未发出、关联资产过滤和未分块 WXS 有明确范围；不强改依赖、不重跑历史构建。不修改业务源码、不部署及触发 Actions，所有 G02/运行/发行门禁保持不变。 [限定证据](Testing/Reports/P022_WeApp_Dependency_Reachability_20261227.md)。条件工时预测维持 64–109 / 70–121 h，实际 UNKNOWN、预算 TBD；不以限定构建证据机械扣减。

> 2026-12-26 20:44 UTC — #217、#218 独立限定复审 PASS_SCOPED，Owner 明确批准顺序合并。实际 #217 merge `b94d098c1cd536cf6e386fba9fcbde9faee7d7cd`，#218 merge / Main `b8d53c68c9a45194a1c4c27ed77fbf124dceca8f`，Tree `1624741b30444ec0b15b382b119cd491b920e311`，与已审候选完全一致；Registry 2.34/1040、原1029条完整保留。P0-24 本人反馈、共同确认/争议计数保持，消除共享反馈人数导致的伴侣提交状态泄露；父 P0-24 仍未关闭。旧“待审核”是历史状态，不重复审核测试。

> 2026-12-26 20:26:45 UTC — Owner 明确批准隐藏伴侣私人反馈提交状态及最小源码修正（#217 后续）。P0-24/PRI-01.4：共用 outcome summary 删除 `feedback_count`（GET、POST 确认、POST 反馈），保留本人 `my_feedback`、共同确认与争议计数、原评分逻辑及数据库结构；既有五份测试的响应契约断言和 DTO/前端类型/数据字典同步。复用实际固定源码及已核验 R2 依赖，新增 3 项唯一方法（隔离内存 SQLite 合成数据，实际 handler/DTO；基线两项双向隐私断言失败、路由映射通过；修正后 3/3 通过），8/8 Python AST 通过；非真实 HTTP、MySQL、CI 或完整 P0-24 验收。既有五份测试不重跑，未修改迁移/Workflow/权限，未启动 Docker/MySQL、AWS 或部署。独立复审待定，P0-24 不关闭；P0-22、P0-25 及全部门禁不变。 [定向证据](Testing/Reports/P024_Feedback_Submission_Privacy_20261226.txt)。条件工时预测不机械扣减，实际 UNKNOWN、预算 TBD。

> 2026-12-26 — Owner 批准三项现有非 G02 依赖 P0 离线核对。#216 文档限定接受，真实权威硬 HOLD；不重复模拟。P0-22/SEC-06.9：#101 依赖锁及构建配置精确复用，lodash-es 4.17.21 实际 V1 WeApp 模块图未取得；可达性未证，不强制改 pin。P0-24：feedback_count 与 my_feedback 可推断伴侣提交状态，既有政策待 Owner 决策（建议隐藏），不擅改契约。P0-25/PRI-01.5：复用 #104/#102 和153字段/30业务接口盘点，处理依据取决于真实首发、运营/托管、目的及专业核验；不增加统一同意框、不发布正式告知。三项核对完成，不关闭父 P0。 [核对详情](TODOLIST.md#2026-12-26-非-g02-三项-p0-最小离线核对)。

> 2026-12-24 — #201–202 限定通过，#203/204 CHANGES_REQUIRED 已提交最小离线修正待复审（21项受影响开发方法，两解释器同集合）。64–109 / 70–121 h 条件预测，实际 UNKNOWN、预算 TBD；无实机验收，不机械扣减。 [执行台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)。

> 2026-12-24 22:43 UTC — #197–200 已限定合并，后续四步只读信任/协调器/Guest/安装原件交接候选完成开发交付，28 个新定向方法通过（不同解释器不重复计数），待独立复审。64–109 / 70–121 h 条件预测，实际 UNKNOWN、预算 TBD。真实授权、Guest、持续 NO-START、MySQL/G02 验收尚缺，不机械扣减。 [本期台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-24真实信任与执行前置读回原始证据交接)。

> 2026-12-24 — #192–#196 已限定独立合并；本轮四步非激活签名/原子消费/接线/安装候选已完成开发交付，待独立复审。64–109 / 70–121 h 条件预测；实际 UNKNOWN，预算 TBD。不以离线候选自检机械扣减现场工时。 [本次固定增量及下一步](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-24可信签名一次性消费与-no-start-执行器离线增量)

> 2026-12-24 — AWS 指定双空机实际退出、R2/R3/R4 限定范围验收及五步非激活代码候选（Draft，待独立复审）。未完成实际安装或 G02/恢复验收。64–109 / 70–121 h 条件预测；实际 UNKNOWN、预算 TBD。新增离线候选及空机退出无可量化现场工时扣减依据，不机械扣减。 账单待实际回读。[执行台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-24aws-非激活五步候选及退出登记)。

> 2026-12-23 — Owner 已注册 AWS Free Plan，并以截图观察 $100 额度、London 和 `t3.small` 资格；独立 EC2 源/恢复目标仅离线候选。实际开通/费用及运行验收未执行，无量化开发工时下降，64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD 不变。[台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)。

> 2026-12-23 — P0-26 实际 Hosted 平台只读可行性核验：历史身份可读，活动 Job 权威证据、可信签发及限时闭环未通过；备选固定镜像 VM 未选定或实施，无量化时数变化，原 64–109 / 70–121 h、实际 UNKNOWN、预算 TBD 不变。[台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)。

> 2026-12-23 — 专用证据 App 配置及证据限定独立复审 PASS_SCOPED；真实交付、Runner 身份和原 Job 时限尚未验收。无新增实际工时或量化减少依据，64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD 不变。[现有台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)。

> 2026-12-22 — #185 限定合并；实际 Environment 只读核验发现专项保护环境尚未建立。五项运行前核验见[现有台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)。没有真实运行验收、无量化工时下降证据；64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD 不变。

> 2026-12-21 — 新增父端离线一致性校验，不扣减远端交付或真实验收工时；条件预测 64–109 / 70–121 h、实际 UNKNOWN、预算 TBD 不变。

> 2026-12-21 — 可信授权输入只完成本地离线候选，真实接线与验收不扣减。64–109 / 70–121 h 条件预测不变，实际 UNKNOWN、预算 TBD。

> 2026-12-21 — 专项入口仅更新未注册审阅约定；真实安装、审批、隔离与验收尚未完成。条件预测 64–109 / 70–121 h 不变，实际 UNKNOWN、预算 TBD。 [台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)

> 2026-12-20 — 仅新增 P0-26 离线启动和证据交接，不扣减与真实部署相关的剩余时数；64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD 不变。

> 2026-12-20 — P0-26 父进程级离线退出门禁补自检，真实启动及整 Job 未验收；64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD 不变。

> 2026-12-20 — #179 截止完整性定向修正完成自检，独立复审待完成；无真实验收，64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD 不变。

> 2026-12-20 — #178 基线上的专用 worker 与硬截止仅获开发方离线自检（10/10），未现场验收；原条件预测 64–109 / 70–121 h 不变，实际 UNKNOWN、预算 TBD。 [台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-20专用-worker-与硬截止候选)

> 2026-12-20 — Hosted Runner 输入锁 V2、源码 payload 绑定43/43定向离线通过，不代表完整 Runner/执行源码/真实写入验收；64–109 /70–121 h、实际 UNKNOWN、预算 TBD。

> 2026-12-20 — Hosted 直接工具锁候选29/29定向离线通过，非完整依赖/Runner 验收；64–109 /70–121 h、实际 UNKNOWN、预算 TBD。

> 2026-12-20 — allocation 回执适配候选最终相关15/15；首轮27/27（含额外 fixture 测试发现）保留，不代表真实写入/运行验收。64–109 /70–121 h、实际 UNKNOWN、预算 TBD。

> 2026-12-20 — 预运行 allocation 模板及启动后绑定候选18/18定向通过，不等于实际资源创建、写入或运行验收。64–109 /70–121 h、实际 UNKNOWN、预算 TBD。

> 2026-12-20 — Controller/Helper 只读交接候选12/12定向通过，不代表真实资源分配、写入、SQL 或运行验收；64–109 /70–121 h、实际 UNKNOWN、预算 TBD。

> 2026-12-20 — STEP-02 客户端发送边界候选24项定向最终通过（保留首轮 fixture FAIL 及单项复测）；不代表实际写入及 TOCTOU 运行验收。64–109 / 70–121 h、实际 UNKNOWN、预算 TBD。

> 2026-12-20 — STEP-02 单 Controller guard 17/17 离线定向通过，不是实际独占写入或 TOCTOU 验收；64–109 / 70–121 h，实际 UNKNOWN、预算 TBD。

> 2026-12-20 — STEP-01 启动适配候选 13/13 离线定向通过，不代表真实运行或独占写入验证。64–109 / 70–121 h 保持，实际 UNKNOWN、预算 TBD。

> 2026-12-20 — 同连接只读接线候选（14/14 定向测试）无真实运行证明，工时 64–109 / 70–121 h，实际 UNKNOWN，预算 TBD。

> 2026-12-20 — STEP-02 非激活私有端点边界候选（10/10 mock）；真实独占未验证，无量化扣减，64–109 / 70–121 h，实际 UNKNOWN，预算 TBD。

> 2026-12-20 — STEP-01 启动方同连接身份交接候选：9/9 定向模拟，无真实运行验收，STEP-02 仍阻塞；工时 64–109 / 70–121 h 条件预测不变，实际 UNKNOWN、预算 TBD。草稿，待独立审核。

> 历史候选核对（已由最近核对覆盖）：2026-12-20 — [P0-26 后续十步（同一台账）](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-20后续十步非激活接线新批次)：基于 `c12ef68`。仅 STEP-01/04/06 非激活增量和 STEP-10 受影响集成；其余复用或登记独占、真实授权/执行依赖。待统一独立审核；无新增 P0，G02 BLOCKED / V1 NO-GO。 64–109 h / 70–121 h 条件估算保持不变：没有真实运行验收，尚无足够数据重估；实际 UNKNOWN，预算 TBD。

> Owner 于 2026-12-13 明确要求单独维护本文件，并在每次开发过程中及时更新。本文件是唯一工时估算入口，不是第二份任务清单。[主 TODO](TODOLIST.md) 仍是 P0 状态及验收的唯一事实来源。本文件不新增 P0、改变优先级、批准运行、合并、部署或发行；不替代 [发行范围](docs/product/BTWN_V1_0_RELEASE_SCOPE.md)、[中央执行入口](PROJECT_CONTROL_CENTER.md) 和 [AGENTS.md](AGENTS.md)。

## 1. 当前预测

- 2026-12-20 — #177 已合入 `8707d76`；本草稿新增专项工作流消费后调用约定、受限只读 GitHub API 与 #177 的实际调用。7/7 新增离线用例，无历史重跑。不安装 Workflow；实际 supervisor、固定 bootstrap 与现场授权尚未建立。 原条件预测 64–109 / 70–121 h 不变，实际 UNKNOWN、预算 TBD。

- 2026-12-20 — #165–#176 已集成至 `18b3a5f`；本草稿仅补 P0-26 只读入口调用：以现有授权和 run 身份检查包住 #176 预检，6/6 定向自检。尚未接入任何启用工作流，`RUNTIME_AUTHORIZATION=HOLD`、`G02=BLOCKED`、`V1=NO-GO`。 无现场验收；64–109 / 70–121 h、实际 UNKNOWN、预算 TBD 不变。

- 2026-12-20 — 基于 #175 的专项预检草稿：绑定已有已消费授权、V2 工具与源码输入，不注册运行入口；7/7 定向开发自检，首次准备错误 CJ-LL-123 保留。真实 Runner 执行身份、独占与写入仍阻塞。 64–109 / 70–121 h 条件估算、实际 UNKNOWN、预算 TBD 不变。

- 历史草稿核对 2026-12-20：P0-29 仅最小事件记录离线候选，无生产日志、恢复或现场验收，保留 64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD，不扣减。详见[执行台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md).

- 初始估算日期：2026-12-13（Europe/London）。
- 最近核对：2026-12-20，[PR #164](https://github.com/ccczzzh/CoupleJudge/pull/164) 已限定合并，离线集成提交 `6431f89cefafaec8c0a876ece520349225813742`；STEP-20 PARTIAL，P0-29 OPEN，未关闭任何真实运行或发行门禁；64–109 / 70–121 h 条件预测不变，实际 UNKNOWN、预算 TBD，不机械扣减。
- 此前核对：2026-12-20，[#154–163 固定候选已合并](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)，源码集成基线 `49eef7dc49040a1095f18e31081152d60b57b18f`；真实运行缺口未解除，无新增量化证据，原条件预测 64–109 / 70–121 h，实际 UNKNOWN、预算 TBD，不机械扣减。
- 此前核对：2026-12-20，[#145–153 第四轮 PASS_SCOPED](https://github.com/ccczzzh/CoupleJudge/pull/153#issuecomment-7888097082) 后九项已按批准合并，实际源码基线 `fc885c6e8ebf002134ab0eabf092df9d49d8a8ba`；真实运行及发行门禁未解除，64–109 / 70–121 h 原条件预测不变，实际 UNKNOWN、预算 TBD，不机械扣减。
- 此前核对：2026-12-20，第三轮 HOLD 后仅修正 #145/#153 入口失败关闭，[2/2](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/TRANSCRIPT_ENTRY_FIX_RESULTS.txt) 与 [3/3](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/TRANSCRIPT_ENTRY_INTEGRATION_RESULTS.txt) 新负例，待限定复审；真实运行缺口未闭合，原条件预测和预算不变。
- 此前核对：2026-12-20，#145 Transcript 私有游标/不可逆终态修正 [8/8](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/TRANSCRIPT_STATE_FIX_RESULTS.txt)，#153 受影响集成 [3/3](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/TRANSCRIPT_STATE_INTEGRATION_RESULTS.txt)，#148 索引同步；待统一限定复审；真实运行缺口仍在，原预测及预算不变。
- 此前核对：2026-12-20，补强 Transcript 逐操作离线校验及证据记录；真实运行未验收，仍按原条件预测，实际 UNKNOWN，预算 TBD。
- 此前核对：2026-12-20 PR145–153 scoped remediation, forecast unchanged, actual UNKNOWN. Independent re-review pending.
- 此前核对：2026-12-20，PR144 已合并；新增离线 fixture recipe commitment 6/6 与受影响回归 1/1 分别通过，待独立审核；真实运行缺口未关闭，不机械扣减。
- 此前核对：2026-12-19，PR144 HOLD-01 [2/2 定向负向证据](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/ENGINE_LIFECYCLE_HOLD01_RESULTS.txt)，待限定独立复审；运行源码及条件未变，预测不扣减。
- 此前核对：2026-12-19，PR143 已合并，新增[Engine Lifecycle 离线候选](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/ENGINE_LIFECYCLE_RESULTS.txt) 11/11，待独立审核；真实连接、写入授权、源准备、真实数据库及完整清理仍未完成，不机械扣减。
- 此前核对：2026-12-19，PR142 合并后[统一离线接线候选](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/INTEGRATED_RESULTS.txt)，17/17 定向方法，待独立审核；真实运行缺口仍未解除，暂无可量化扣减。
- 此前核对：2026-12-19，[本地跨进程 IPC 候选](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/EVIDENCE.txt)；PR141 已合并，新候选 11/11 待独立审核，无量化扣减。
- 此前核对：2026-12-19，[Controller / Helper 离线候选证据](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/EVIDENCE.txt)；11/11 定向模拟方法，待独立审核，暂无可量化变化；真实 MySQL 与运行门禁未关闭。
- 此前核对：2026-12-19，[限定独立运行验收](https://github.com/ccczzzh/CoupleJudge/pull/130#issuecomment-7871024375)；Hosted Synthetic Transport 5/5 完成，真实 MySQL、H3/等效条件及 R2E/G02 未关闭；暂无可量化工时变化，保留两种情景。
- 历史核对：2026-12-18，依据 [PR127 合并基线](https://github.com/ccczzzh/CoupleJudge/commit/3513f80604077e8c03134c22b292a1ecadf31ed3) 和[主 TODO](TODOLIST.md) 的 G02 兼容性评估。迁移入口与内部网络目标存在冲突，现有追加路径情景继续保留。
- 历史核对：2026-12-16，依据 main `1dcc7ec5ffce212ecf8c76a7b78def65addc493f` 和 [R2C 失败与只读调查](https://github.com/ccczzzh/CoupleJudge/pull/111#issuecomment-7782873781)。已定位空闲缓存与唤醒时序，创建前阻塞仍在，尚无量化工时变化。
- 历史核对：2026-12-14；依据固定 main `32146f7db268c17ae3eae092d06f589a5bb813b0`、[主 TODO](TODOLIST.md)、[最新条件输入](https://github.com/ccczzzh/CoupleJudge/pull/114#issuecomment-7712407286)、[G02 源码限定独立审核](https://github.com/ccczzzh/CoupleJudge/pull/111#issuecomment-7715489916) 及 [PR120 历史证据对账审核](https://github.com/ccczzzh/CoupleJudge/pull/120#issuecomment-7715514003)。后两项仅为固定候选审核，未进入 Main。
- 初始剩余工时：**65–110 小时**；初始计划预算 **85 小时**。
- 当前条件性剩余工时：**64–109 小时（现有资源及等效证据获接受）**，或 **70–121 小时（需额外路径工作且可行）**。两者均为暂定有效工时预测，不是已批准的排期。当前单点计划预算 **TBD / 待条件确定及 Owner 核对**；原 84 小时仅保留为历史规划值，不再作为当前预算。
- 自初始估算起实际耗时：**UNKNOWN / 未记录**，不是 0；不得倒填。
- 当前发行门禁以 TODO 和实际证据为准；最近核对 **V1 NO-GO**。工时归零不等于发布授权。
- 工时口径：有效开发、必要测试、修复、独立审核及发行准备；不含外部平台审核、备案/资质处理、审批等待或无人操作时间。区分实际人时、AI 并行工作与日历历时，不重复计量。同一工作包不跨行重复计费。

## 2. 现有 P0 剩余工时分解

| 现有工作包 | 初始低值 (h) | 初始高值 (h) | 当前低值 (h) | 当前高值 (h) | 估算依据 / 限制（任务状态以 TODO 为准） |
|---|---:|---:|---:|---:|---|
| G02 H3 网络安全验收 | 4 | 8 | 1.5 | 3.5 | P0-26；已完成 caller 修复及限定源码审核，仍需精确 Main 转换、必要绑定审核、独立授权窗口及现场证据；此行为等效路径获接受时的条件预测。 |
| G02 账户注销业务验收 | 3 | 5 | 4.5 | 8.5 | P0-26 / PR105；R1.2 已完成原绑定审核，创建前因网络身份变化停止，仍待限定规则决策、必要复核和新授权，目标及备份恢复验证、实际迁移、并发与受监督业务验收；不重复计入已交付 Profile 及 caller 工作。 |
| F06、F05、F02 安全门禁及核心业务闭环 | 12 | 20 | 12 | 20 | P0-18、E5D/E5E；原生安全验证及集成未完成。 |
| B5.3 并发、弱网、幂等及剩余安全问题 | 8 | 14 | 8 | 14 | P0-21/22 等；复用已合并限定成果。 |
| B5.4 数据生命周期 | 3 | 5 | 3 | 5 | P0-24/25 等；仅必要契约与数据权利。 |
| B5.6 G03 本人数据导出 | 4 | 6 | 4 | 6 | P0-27；V1 必需实现及验收。 |
| B5.7 G04 删除、匿名化及留存 | 6 | 10 | 6 | 10 | P0-28；适用的恢复防复活等验收。 |
| B5.8 G05 隐私政策及协议 | 3 | 5 | 3 | 5 | P0-28；实现与政策一致性及必要合规。 |
| B5.9 完整集成及双设备真实测试 | 10 | 16 | 10 | 16 | 完整 V1 回归、双微信/双设备及发布候选验收。 |
| B5.10 最终候选版本准备 | 2 | 4 | 2 | 4 | 必要冻结、证据、独立审核及授权集成。 |
| 生产环境、数据库迁移及发行准备 | 10 | 17 | 10 | 17 | 含 P0-23 及适用生产/平台门禁；不含外部等待。 |
| **合计（等效路径获接受）** | **65** | **110** | **64** | **109** | 其他九行 58–97 h；G02 6–12 h；仅现有发行所需 P0，不计 P1/P2。 |

以上当前列采用 [12-14 条件输入](https://github.com/ccczzzh/CoupleJudge/pull/114#issuecomment-7712407286)：H3 1.5–3.5 h 与业务 4.5–8.5 h，合计 G02 6–12 h。若仍需额外路径工作，在同一 G02 工作包内增加 6–12 h（不新增任务或重复计费），则 G02 12–24 h、V1 70–121 h；在安全路径或等效证据未获接受前保留该情景。最新 d56 源码审核仅 PASS_SCOPED，未获得现场权限，不再凭审核通过任意扣减工时。PR120 对账为历史证据复用，未关闭父 P0，未证明其他九行剩余工时发生可量化变化，暂保留 58–97 h。未知新增缺陷与外部等待不计入。F06、MySQL、生产及平台门禁仍可能使工时超过高值；不得为满足预算放松验收。

## 3. 实时更新机制（Owner 指定）

1. 每次开始或恢复开发，与 TODO、最新 Handover、任务认领及有效证据一起读取本文件，确认预测是否仍适用。不为读取另建流程。
2. 在开发期间每次实质交付、验收结果、新阻塞/解除阻塞或剩余范围变化发生后，当前执行者提供真实证据与已记录耗时（若有）；现有单一写入者/协调者及时更新受影响行、合计、预算、最近核对日期与一条变更记录。转入下一工作包前完成同步或明确指出待同步位置及原因。无实质变化则在现有工作报告中注明，不人为生成空 commit。
3. 按尚需完成的必要工作重新估算，不机械扣减已用时。仅在具备对应验收证据时将已完成工作剩余工时归零。部分完成只调整实际减少的工作，失败或阻塞可维持/上调预测。实际工时无可信记录则标 UNKNOWN；不编造进度百分比。
4. 每次开发交付报告列明实际成果/证据、最新剩余工时范围及计划预算、变化理由和真实阻塞。仅在此文件维护估算数值，其他相关文件链接本入口；状态继续只写 TODO，运行限制与交接写 Handover，技术身份写 Baseline Registry。未来 Handover 引用本入口而不复制估算表。
5. 合并现有同步、审核与交接；沿用单一写入者和远端回读，不为每次更新新建 PR、Batch 或审批。当前 G02 固定 main 期间，在受控文档候选分支维护本文件，现有 PR/交接链接该分支；仅在安全窗口经必要独立审核及 Owner 授权合并。合并后在现有授权记录更新中维护 main 版本。遇到无权限、固定基线或强制审核时先保存受控候选或待同步记录，不绕过门禁、不改运行基线。
6. “实时”指实际开发过程中有新证据时及时更新，在本次交付前记录；不表示无人操作或外部等待期间自动后台追踪。全部 P0 完成后停止正常开发，进入必要最终验收与发行。

## 4. 估算变更记录

| 日期 | 实际进展 / 证据 | 已记录实际工时 | 剩余范围 (h) | 计划预算 (h) | 变化理由 |
|---|---|---|---:|---:|---|
| 2026-12-13 | 初始工程估算；[主 TODO](TODOLIST.md)；安装、预检与报告分析已报告通过 | UNKNOWN | 65–110 | 85 | 建立基准，未采用历史百分比 |
| 2026-12-13 | [H3 fixture 固定候选](https://github.com/ccczzzh/CoupleJudge/tree/f0de4f7a786b25a0ee3ed528d9e7cba31aec673e/Development/Review/G02_R7_20261213/egress-review/h3/fixture)；[审核请求](https://github.com/ccczzzh/CoupleJudge/pull/111#issuecomment-7678129547)；Codex 报告交叉编译 exit 0、3+1 离线方法通过，远程 6 份材料目录身份已核对，未独立重跑；真实网络 NOT_EXECUTED | UNKNOWN | 64–110 | 84 | H3 低值 4→3，预算 -1；高值保持 8，现场路径与兼容性未解，独立审核待完成 |
| 2026-12-14 | [G02 条件输入](https://github.com/ccczzzh/CoupleJudge/pull/114#issuecomment-7712407286)；[d56 源码审核](https://github.com/ccczzzh/CoupleJudge/pull/111#issuecomment-7715489916)；[历史对账审核](https://github.com/ccczzzh/CoupleJudge/pull/120#issuecomment-7715514003) | UNKNOWN | 64–109 / 70–121 | TBD | 仅替换两个 G02 当前行，保留额外路径情景、原始预测及其他九行；无新的实测耗时或父 P0 关闭，84 h 仅历史预算。 |
| 2026-12-16 | [R2B HOLD](https://github.com/ccczzzh/CoupleJudge/pull/111#issuecomment-7780375354) 与 [限定参考](https://github.com/ccczzzh/CoupleJudge/pull/111#issuecomment-7780963235) | UNKNOWN | 64–109 / 70–121 | TBD | 沿用 G02 工作包，未完成数据库验收，不重复计时。 |
| 2026-12-16 | [R2C HOLD 及 CJ-LL-015 调查](https://github.com/ccczzzh/CoupleJudge/pull/111#issuecomment-7782873781) | UNKNOWN | 64–109 / 70–121 | TBD | 根因证据未消除实际阻塞，G02 内保留原预测，不重复计费。 |
| 2026-12-18 | [G02 只读评估](TODOLIST.md) · 人工启动、目标身份、迁移入口与独立恢复 | UNKNOWN | 64–109 / 70–121 | TBD | 未取得新的现场验收证据。适配范围待定，暂无可量化增减，沿用 G02 两种情景。 |
| 2026-12-19 | [Hosted Synthetic Transport 限定独立验收](https://github.com/ccczzzh/CoupleJudge/pull/130#issuecomment-7871024375)；仅 marker fixture | UNKNOWN | 64–109 / 70–121 | TBD | 已完成限定 transport，不再重复；真实适配和运行门禁仍缺，不机械扣减、不重复计费。 |
| 2026-12-19 | [Hosted MySQL 非激活候选及增量离线证据](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/EVIDENCE.txt)；26/26 模拟方法 | UNKNOWN | 64–109 / 70–121 | TBD | 仅离线模块实现；真实接线、环境、迁移、恢复及业务门禁仍缺，暂无可量化变化，不重复计费。 |

| 2026-12-19 | [PR139 HOLD](https://github.com/ccczzzh/CoupleJudge/pull/139#issuecomment-7872030936) 后 A 项只读 fail-closed 候选；[11 项定向证据](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/A_RESULTS.txt) | UNKNOWN | 64–109 / 70–121 | TBD | 仅收紧离线操作权限；B/C、可信控制器及真实集成仍缺，未有可量化剩余范围变化；原预测仅条件情景，非上限。 |

| 2026-12-19 | [PR139 B/C 定向结果](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/BC_RESULTS.txt)；6/6 离线方法，A 11/11 复用，统一复审待定 | UNKNOWN | 64–109 / 70–121 | TBD | 迁移 callable 拒绝、Exec 非零终态的离线修正已交付；真实可信接线和完整运行验收仍缺，暂无量化工时变化。 |

| 2026-12-19 | [Controller / Helper 离线接线候选](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/EVIDENCE.txt)；11/11 新增定向方法，待独立审核 | UNKNOWN | 64–109 / 70–121 | TBD | 只验证模拟 proof/会话/阶段流程；真实可信采集、进程通道、CLI、恢复和运行门禁仍待完成，未量化扣减。 |

| 2026-12-19 | [PR141 合并及本地 IPC 候选](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/EVIDENCE.txt)；最终 11/11 方法，实际本地 IPC / 合成回执 | UNKNOWN | 64–109 / 70–121 | TBD | 真实 Engine/SQL/CLI 及运行门禁仍缺；不机械扣减或重复计费。 |

| 2026-12-19 | [统一离线候选](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/INTEGRATED_RESULTS.txt)，17/17，待独立审核 | UNKNOWN | 64–109 / 70–121 | TBD | 仅离线接线，不机械扣减；真实 Engine、SQL/CLI、恢复及运行门禁仍缺。 |

| 2026-12-19 | [Engine Lifecycle 离线候选](Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/ENGINE_LIFECYCLE_RESULTS.txt) 11/11、exit 0 | UNKNOWN | 64–109 / 70–121 | TBD | PR143 已合并，合成资源生命周期；真实连接/授权/清理等仍缺，暂无量化变化。 |

## 5. 导航

[中央执行入口](PROJECT_CONTROL_CENTER.md) · [AI 执行规则](AGENTS.md) · [主 TODO](TODOLIST.md) · [项目 README](README.md) · [文档索引](docs/INDEX.md) · [发行范围](docs/product/BTWN_V1_0_RELEASE_SCOPE.md) · [最新 Handover 所在目录](docs/)。
