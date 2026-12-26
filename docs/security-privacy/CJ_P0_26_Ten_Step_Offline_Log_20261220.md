# P0-26/G02：十步离线开发与待审记录

日期：2026-12-20 UTC。基线是未合并草稿 [PR #145](https://github.com/ccczzzh/CoupleJudge/pull/145) 的固定 HEAD `b05363f43c93c668c62b16bf33709c963e319c44`。本批每个有实际改动的步骤只开一个堆叠 Draft PR；无改动的阻塞步骤记录于下，不开空 PR。每个 PR 的 “Files changed” 只比较它与前一支。#145 是前置，不视为已审/已合并；不得自动合并本批。

| 步骤 | 本批结果 | 测试与真实阻塞 |
|---|---|---|
| 01 Engine 身份 | [#146](https://github.com/ccczzzh/CoupleJudge/pull/146)：复用 PR139/144，连接前后核对私有目录、socket、PID/start 与 peer | 4/4；只注入假连接，可信真实 Daemon 身份与同一存续实例未验收 |
| 02 独占与 TOCTOU | [#147](https://github.com/ccczzzh/CoupleJudge/pull/147)：复用 PR144/R2E/B4，精确所有权回执核对、单实例不重入、不重试 | 4/4；无跨进程、跨运行或 Engine 原子独占保证。不能消除真实检查/写入间的竞争 |
| 03 动态分配与 Mutation Recipe | **复用，未新增 PR。** PR139 已有符号槽位解析，#145 已将合成操作序列、来源及 generation 绑定到既有合成 Grant/Lease | 动态 ID 需要可信同代资源创建/采集与真实独占证明；#145 仍是草稿，不能将预先已知的 fixture ID 当作实际动态分配。待真实安全边界具备再接线，不再加一套模拟 |
| 04 Source Staging | [#148](https://github.com/ccczzzh/CoupleJudge/pull/148)：源读一次、限制大小、双 pin 核对并传递不可变字节 | 4/4；真实源文件采集、打包到 Helper 或卷未连。测试前首次 shell 参数过长，没有测试启动；随后拆批准备 |
| 05 Volume 数据来源/隔离 | [#149](https://github.com/ccczzzh/CoupleJudge/pull/149)：复用 PR144/B4，验证假卷创建回执、源内容摘要、S/T 单独空卷、只读 Helper 挂载 | 4/4；所有卷保留，真实内容采集、独占和删除不授权 |
| 06 凭据 | [#150](https://github.com/ccczzzh/CoupleJudge/pull/150)：按 B6.3 的进程内、无落日志原则，验证后一次性匿名 FD 传递与释放 | 4/4；无真实账号、秘密或进程身份认证；内存清零仅限该缓冲区，未证明数据库撤销 |
| 07 Helper 隔离 | [#151](https://github.com/ccczzzh/CoupleJudge/pull/151)：复用 PR141–143 /proc starttime，校验独立 UID/GID、权限上界和不同 namespace | 5/5；真实自进程仅只读，异 UID/隔离均是合成证据。尚未建立生产启动器、稳定生命周期和 OS 隔离 |
| 08 SQL Session | [#152](https://github.com/ccczzzh/CoupleJudge/pull/152)：复用 PR143 固定 SQL 与 Helper 绑定；对精确 revision 读取前后检查同一 Session | 6/6 假驱动；首次集成发现 starttime 类型与真实本地 IPC 不一致，步骤 10 最小修正并重测。真实数据库/可信连接、首次空库与表不存在的判定未接入 |
| 09 CLI / Exec / migration | **复用，未新增 PR。** 既有 phase_command、Helper proof、固定参数与退出码终止已覆盖离线逻辑；不另写假执行器 | 真实同代 Exec、Helper 身份与 SQL/revision 证据、独立恢复、受控执行授权未具备；实际 Alembic 入口仍无条件 HOLD |
| 10 离线集成 | 本 PR：在现有离线 Controller/Helper 入口串接已验证源字节与阶段 SQL 回执。保留现有本地 IPC、顺序和清理逻辑 | 首轮正例 1 ERROR、其余 2 pass；据开发记录，先在本地登记后修正 Helper starttime 类型（远端先后顺序 NOT_VERIFIED）；最终新集成 3/3 加受影响 SQL 方法 6/6 通过；不与历史相加。1/2/5/6/7 是单独候选，不宣称已在同一生产调用中接全 |

## Owner 审核顺序

先看 PR #145，再按实际 PR 依赖链逐项核对独立审查与保护门禁。先解决反例或需要更正之处，不以草稿造出 CI 通过。审第 08 步时一并查看最后 PR 的最小类型修复。完整真实运行候选不成立前，继续保持 `RUNTIME_AUTHORIZATION=HOLD`、`P0-26=OPEN`、`R2E=HOLD/NOT_ACCEPTED`、`FIFO=NOT_RELEASED`、`G02=BLOCKED`、`P0-28=OPEN`、`G04/G05=OPEN`、`V1=NO-GO`。

未手动触发 Actions，未写 main，未签发 Grant、创建 Secret、操作 Docker/MySQL 或执行 Alembic/Exec、迁移或恢复。原清单工时相加 **19–33 小时**，是任务初估，不是本批实际耗时，也不能作为 V1 剩余工时扣减。按 [项目估算入口](/RELEASE_EFFORT_ESTIMATE.md) 单独持续管理。

本轮整改、历史命令能否核实及后续恢复点见[当天交接](../BTWN_V1_0_Daily_Handover_2026-12-20_EOD.md)。运行及发行门禁不变。

## 2026-12-20：后续十步非激活接线（新批次）

固定 main `c12ef685c913947597abe2ae9f9b4e4c070275b6`，源码合并点 `fc885c6e8ebf002134ab0eabf092df9d49d8a8ba`，Owner 已授权连续离线开发与十个草稿 PR。历史批次内容保留。复用 [第四轮审核](https://github.com/ccczzzh/CoupleJudge/pull/153#issuecomment-7888097082)、[合并归档](https://github.com/ccczzzh/CoupleJudge/pull/153#issuecomment-7888251048)、[Reusable INDEX](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/INDEX.md) 的 B4 参考项（未据此复制/发布新工具）。PR 说明是固定 Base、HEAD、Tree 与变更 Blob 的登记入口；文件正文不能自指本提交 SHA。

权限：RUNTIME_AUTHORIZATION=HOLD；CI_PASS=NOT_ESTABLISHED；P0-26=OPEN；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28=OPEN；G04/G05=OPEN；V1=NO-GO。

### STEP-01 — Engine trusted identity adapter

- **P0_ID / STATUS:** P0-26/G02 / `PARTIAL_BLOCKED`。
- **PR / 固定候选:** 当前步骤草稿 PR 正文记录固定 Base、HEAD、Tree 和各 Blob；前置 `main @ c12ef685c913947597abe2ae9f9b4e4c070275b6`。
- **REUSED_ASSETS:** 复用 #139 的 `transport.open_peer` 与 #146 的 `engine_identity.observe_endpoint/bind_fixture`；Generation 仍必须预先批准。
- **ACTUAL_CHANGES:** 加只读 Linux pidfd 生存期观察，仍要求预批准 Generation；不拨号。
- **TEST_EVIDENCE:** 6/6；首次有 6 个加载错误，隔离后只改运行器，不改候选；见 CJ-LL-122。 [STEP01_INITIAL_RESULTS.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/STEP01_INITIAL_RESULTS.txt)、[STEP01_RESULTS.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/STEP01_RESULTS.txt)
- **BLOCKER / REMAINING_WORK:** 真实 Daemon 启动来源、受批准 Generation 和同一连接的现场验证缺失。
- **BLOCKER_DEPENDENCY / RESUME_CONDITION:** 在另获授权的独立环境由可信启动方提供固定 socket/PID 启动身份，核对生命周期与绑定；不信任首次观察。
- **CONTINUATION_DECISION:** 记录本步缺口，不运行真实资源；继续下一步独立、允许的部分。
- **INDEPENDENT_REVIEW / RUNTIME_AUTHORIZATION / MERGE_STATUS:** `PENDING_BATCH_REVIEW / HOLD / NOT_MERGED`。

### STEP-02 — Exclusive resource ownership

- **P0_ID / STATUS:** P0-26/G02 / `BLOCKED`。
- **PR / 固定候选:** 当前步骤草稿 PR 正文记录固定 Base、HEAD、Tree 和各 Blob；前置 [#154](https://github.com/ccczzzh/CoupleJudge/pull/154)。
- **REUSED_ASSETS:** 复用 #147 `ownership_fence.OfflineOwnershipFence`、#144 `engine_lifecycle.Lifecycle` 与 B4/R2E 资源出处、租约及拒绝策略。
- **ACTUAL_CHANGES:** 仅登记复用/阻塞；无源码或工作流改动。
- **TEST_EVIDENCE:** 无新增执行；原有效离线范围复用，不重跑。
- **BLOCKER / REMAINING_WORK:** 现有锁只约束本 Controller；操作前后比对不能提供跨进程 Engine 原子独占。
- **BLOCKER_DEPENDENCY / RESUME_CONDITION:** 先证明专用 Daemon/专用权限且没有其他写入方，或提供受审查的 Engine 端原子机制；另批后验证冲突、存续和未知结果。
- **CONTINUATION_DECISION:** 记录本步缺口，不运行真实资源；继续下一步独立、允许的部分。
- **INDEPENDENT_REVIEW / RUNTIME_AUTHORIZATION / MERGE_STATUS:** `PENDING_BATCH_REVIEW / HOLD / NOT_MERGED`。

### STEP-03 — Dynamic mutation recipe binding

- **P0_ID / STATUS:** P0-26/G02 / `BLOCKED`。
- **PR / 固定候选:** 当前步骤草稿 PR 正文记录固定 Base、HEAD、Tree 和各 Blob；前置 [#155](https://github.com/ccczzzh/CoupleJudge/pull/155)。
- **REUSED_ASSETS:** 复用 #145 `MutationRecipe`、#139 `transport.IdentitySlots/resolve_operation` 和 `trusted_helper.AllocationReceipts`。
- **ACTUAL_CHANGES:** 仅登记复用/阻塞；无源码或工作流改动。
- **TEST_EVIDENCE:** 无新增执行；原有效离线范围复用，不重跑。
- **BLOCKER / REMAINING_WORK:** 固定离线配方/符号槽位不能证明动态 ID 来自同一授权且独占的创建操作。
- **BLOCKER_DEPENDENCY / RESUME_CONDITION:** STEP-01/02 达标后，确定真实创建回执的来源/资源不可转用约束，再核对 grant/run/attempt/generation、已消费授权和逐条操作序列。
- **CONTINUATION_DECISION:** 记录本步缺口，不运行真实资源；继续下一步独立、允许的部分。
- **INDEPENDENT_REVIEW / RUNTIME_AUTHORIZATION / MERGE_STATUS:** `PENDING_BATCH_REVIEW / HOLD / NOT_MERGED`。

### STEP-04 — Source staging and volume provenance

- **P0_ID / STATUS:** P0-26/G02 / `PARTIAL_BLOCKED`。
- **PR / 固定候选:** 当前步骤草稿 PR 正文记录固定 Base、HEAD、Tree 和各 Blob；前置 [#156](https://github.com/ccczzzh/CoupleJudge/pull/156)。
- **REUSED_ASSETS:** 复用 #148 `source_staging.stage_source` 的双重摘要、单次有界读取，及 #149 `volume_provenance.verify_fixture_volumes`。
- **ACTUAL_CHANGES:** 新同目录 FD basename 适配，复用原 staging 的双 pin；不执行目标 Volume staging。
- **TEST_EVIDENCE:** 4/4，exit 0。 [SOURCE_INPUT_RESULTS.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/SOURCE_INPUT_RESULTS.txt)
- **BLOCKER / REMAINING_WORK:** 真实安装来源、目标 Volume、独立存储、只读挂载及所有权的现场证据不存在。
- **BLOCKER_DEPENDENCY / RESUME_CONDITION:** 单独授权后证明 approved source directory 的归属、同代 S/T/source provenance 及预期读写角色，再绑定 staged bytes。
- **CONTINUATION_DECISION:** 记录本步缺口，不运行真实资源；继续下一步独立、允许的部分。
- **INDEPENDENT_REVIEW / RUNTIME_AUTHORIZATION / MERGE_STATUS:** `PENDING_BATCH_REVIEW / HOLD / NOT_MERGED`。

### STEP-05 — Credential injection and helper isolation

- **P0_ID / STATUS:** P0-26/G02 / `BLOCKED`。
- **PR / 固定候选:** 当前步骤草稿 PR 正文记录固定 Base、HEAD、Tree 和各 Blob；前置 [#157](https://github.com/ccczzzh/CoupleJudge/pull/157)。
- **REUSED_ASSETS:** 复用 #150 `OfflineCredentialHandoff`、#151 `helper_isolation` 及 #141–143 `LocalHelperChannel` 和 B6.3。
- **ACTUAL_CHANGES:** 仅登记复用/阻塞；无源码或工作流改动。
- **TEST_EVIDENCE:** 无新增执行；原有效离线范围复用，不重跑。
- **BLOCKER / REMAINING_WORK:** 本地匿名 FD 与同 UID IPC 并不授权实际进程身份、Secret、DB principal 及可核验撤销。
- **BLOCKER_DEPENDENCY / RESUME_CONDITION:** 批准最小 UID/GID、namespace、FD 生命周期、临时 principal、撤销和失败处置方案；存在授权前不创建 Secret、账号或实际进程。
- **CONTINUATION_DECISION:** 记录本步缺口，不运行真实资源；继续下一步独立、允许的部分。
- **INDEPENDENT_REVIEW / RUNTIME_AUTHORIZATION / MERGE_STATUS:** `PENDING_BATCH_REVIEW / HOLD / NOT_MERGED`。

### STEP-06 — SQL session acquisition

- **P0_ID / STATUS:** P0-26/G02 / `PARTIAL_BLOCKED`。
- **PR / 固定候选:** 当前步骤草稿 PR 正文记录固定 Base、HEAD、Tree 和各 Blob；前置 [#158](https://github.com/ccczzzh/CoupleJudge/pull/158)。
- **REUSED_ASSETS:** 复用 #152 `ReadOnlySessionCapture`、#143 `bound_session` 以及 #105 固定目标与迁移范围。
- **ACTUAL_CHANGES:** 固定读查询序列、有界 DB-API fixture cursor 行转换；不打开/拥有/重连连接，Cursor 来源仍未认证。
- **TEST_EVIDENCE:** 5/5，exit 0。 [SQL_CURSOR_FIXTURE_RESULTS.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/SQL_CURSOR_FIXTURE_RESULTS.txt)
- **BLOCKER / REMAINING_WORK:** 没有与经核验 Helper/容器绑定的真实 DB-API cursor；空版本表不等于表不存在。
- **BLOCKER_DEPENDENCY / RESUME_CONDITION:** 另批后固定驱动、游标所有者、session/server/revision；单独审查 bootstrap 表缺失预期与真实错误分类。
- **CONTINUATION_DECISION:** 记录本步缺口，不运行真实资源；继续下一步独立、允许的部分。
- **INDEPENDENT_REVIEW / RUNTIME_AUTHORIZATION / MERGE_STATUS:** `PENDING_BATCH_REVIEW / HOLD / NOT_MERGED`。

### STEP-07 — Fixed CLI and Exec entry

- **P0_ID / STATUS:** P0-26/G02 / `REUSED_NO_NEW_IMPLEMENTATION`。
- **PR / 固定候选:** 当前步骤草稿 PR 正文记录固定 Base、HEAD、Tree 和各 Blob；前置 [#159](https://github.com/ccczzzh/CoupleJudge/pull/159)。
- **REUSED_ASSETS:** 复用 `trusted_helper.phase_command/validate_exec`、`transport.BoundTransport` 的回执和非零退出终止，`migration_branch.activate_live` 保持 HOLD。
- **ACTUAL_CHANGES:** 仅登记复用/阻塞；无源码或工作流改动。
- **TEST_EVIDENCE:** 无新增执行；原有效离线范围复用，不重跑。
- **BLOCKER / REMAINING_WORK:** 真实工具链、已审 MySQL 配置与 exec 对象归属未绑定；离线命令使用 fixture 参数，不能直接用于现场。
- **BLOCKER_DEPENDENCY / RESUME_CONDITION:** 使用实际已审配置核对 argv/镜像/phase/Helper 与 Exec 前后回执，加固定校验后另行取得执行授权。
- **CONTINUATION_DECISION:** 记录本步缺口，不运行真实资源；继续下一步独立、允许的部分。
- **INDEPENDENT_REVIEW / RUNTIME_AUTHORIZATION / MERGE_STATUS:** `PENDING_BATCH_REVIEW / HOLD / NOT_MERGED`。

### STEP-08 — Controller and Helper wiring

- **P0_ID / STATUS:** P0-26/G02 / `NOT_EXECUTED_DEPENDENCY_BLOCKED`。
- **PR / 固定候选:** 当前步骤草稿 PR 正文记录固定 Base、HEAD、Tree 和各 Blob；前置 [#160](https://github.com/ccczzzh/CoupleJudge/pull/160)。
- **REUSED_ASSETS:** 复用 #142–153 的 `OfflineController`、`LocalHelperChannel`、`run_staged_fixture`，无重复 Controller/Helper。
- **ACTUAL_CHANGES:** 仅登记复用/阻塞；无源码或工作流改动。
- **TEST_EVIDENCE:** 无新增执行；原有效离线范围复用，不重跑。
- **BLOCKER / REMAINING_WORK:** 真实上游身份、独占、分配、凭据及命令未闭合；不能以合成回执替代。
- **BLOCKER_DEPENDENCY / RESUME_CONDITION:** 只有受审查的 STEP-01–07 入口均符合预期后，接入既有 Controller；未受影响的 fixture 证据继续复用。
- **CONTINUATION_DECISION:** 记录本步缺口，不运行真实资源；继续下一步独立、允许的部分。
- **INDEPENDENT_REVIEW / RUNTIME_AUTHORIZATION / MERGE_STATUS:** `PENDING_BATCH_REVIEW / HOLD / NOT_MERGED`。

### STEP-09 — Cleanup and unknown outcomes

- **P0_ID / STATUS:** P0-26/G02 / `REUSED_NO_NEW_IMPLEMENTATION`。
- **PR / 固定候选:** 当前步骤草稿 PR 正文记录固定 Base、HEAD、Tree 和各 Blob；前置 [#161](https://github.com/ccczzzh/CoupleJudge/pull/161)。
- **REUSED_ASSETS:** 复用 #144 `Lifecycle` 逆序的已有离线 stop/inspect/delete/404 门禁、#145 `UNKNOWN_NO_RETRY` 及 #149 保留 Volume。
- **ACTUAL_CHANGES:** 仅登记复用/阻塞；无源码或工作流改动。
- **TEST_EVIDENCE:** 无新增执行；原有效离线范围复用，不重跑。
- **BLOCKER / REMAINING_WORK:** 无获准清理的真实资源、原子所有权、静默期和现场结果证明；不得重试未知变更。
- **BLOCKER_DEPENDENCY / RESUME_CONDITION:** 仅在 STEP-01/02 完成、Owner 按具体资源授权、身份及结果可确认时执行；未知结果保留资源并人工对账。
- **CONTINUATION_DECISION:** 记录本步缺口，不运行真实资源；继续下一步独立、允许的部分。
- **INDEPENDENT_REVIEW / RUNTIME_AUTHORIZATION / MERGE_STATUS:** `PENDING_BATCH_REVIEW / HOLD / NOT_MERGED`。

### STEP-10 — Integrated offline acceptance handoff

- **P0_ID / STATUS:** P0-26/G02 / `PARTIAL_BLOCKED`。
- **PR / 固定候选:** 当前步骤草稿 PR 正文记录固定 Base、HEAD、Tree 和各 Blob；前置 [#162](https://github.com/ccczzzh/CoupleJudge/pull/162)。
- **REUSED_ASSETS:** 复用 #153 现有 fixture、#7888097082 和本批前三个增量；保持历史结果与新命令分离。
- **ACTUAL_CHANGES:** 复用原 Controller，新增针对 STEP-04/06 的合成集成测试与收口；不绕过 STEP-01/02 等依赖。
- **TEST_EVIDENCE:** 2/2，exit 0。 [FOLLOWON_INTEGRATION_RESULTS.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/FOLLOWON_INTEGRATION_RESULTS.txt)
- **BLOCKER / REMAINING_WORK:** 离线合成不证明真实 Engine 或账号注销验收；所有上述真实依赖保持原门禁。
- **BLOCKER_DEPENDENCY / RESUME_CONDITION:** 独立复审本批固定差异；Owner 单独批准后才能推进真实环境与验收。
- **CONTINUATION_DECISION:** 提交统一限定独立审查；保持草稿和运行门禁。
- **INDEPENDENT_REVIEW / RUNTIME_AUTHORIZATION / MERGE_STATUS:** `PENDING_BATCH_REVIEW / HOLD / NOT_MERGED`。


## 本批统一独立审核委托

请由未参与上述修改的会话，只读复核十个固定候选。先固定实际 Base、HEAD、Tree、父链及 PR 净差异，逐个回读 Blob；未变化的 #145–#153 范围复用。仅复核 STEP-01 生命周期采样与准备失败记录、STEP-04 有界单文件读取、STEP-06 固定只读查询和有界行解析、STEP-10 两项合成集成；检查各步骤真实尚未实施项和不降级门禁。不要重跑现有有效测试，不签发 Grant，不写设置、不操作 Docker/MySQL，不触发 Actions，不合并。给出逐 PR `PASS_SCOPED` 或 `HOLD`、范围、遗留门禁及建议。全部为开发方离线证据，不能授予真实运行或发行许可。

- [STEP-01 / #154](https://github.com/ccczzzh/CoupleJudge/pull/154): Base `c12ef685c913947597abe2ae9f9b4e4c070275b6` / HEAD `3e1970b66b7ac52b82363505535ffb0262b373fd` / Tree `67b7ad3edbd4b11e04a981f1f0f252a11dd6f6a8`。
- [STEP-02 / #155](https://github.com/ccczzzh/CoupleJudge/pull/155): Base `3e1970b66b7ac52b82363505535ffb0262b373fd` / HEAD `7c9866e6d151c1d2f99abbe8be4a489b2e3345e4` / Tree `c75f6c2cb54142b3d666e7dfe4beb2d9bef5c33e`。
- [STEP-03 / #156](https://github.com/ccczzzh/CoupleJudge/pull/156): Base `7c9866e6d151c1d2f99abbe8be4a489b2e3345e4` / HEAD `1aef830da2a0e9b003ebcb2d327db80a4c4ac866` / Tree `b44985c5d18b1fe20d21c396ddd848c5b82c9539`。
- [STEP-04 / #157](https://github.com/ccczzzh/CoupleJudge/pull/157): Base `1aef830da2a0e9b003ebcb2d327db80a4c4ac866` / HEAD `3ab6a16e015366c39057a9a3e5900b4baaacdc7c` / Tree `5cabeda76afa818e0c80e1fc960b6b9e3072f3bb`。
- [STEP-05 / #158](https://github.com/ccczzzh/CoupleJudge/pull/158): Base `3ab6a16e015366c39057a9a3e5900b4baaacdc7c` / HEAD `598c14de8f4fa93a074d4ee5ad33774abb1fa3fd` / Tree `6da56a27d3a1e3e188790022891cc8a74ba8387f`。
- [STEP-06 / #159](https://github.com/ccczzzh/CoupleJudge/pull/159): Base `598c14de8f4fa93a074d4ee5ad33774abb1fa3fd` / HEAD `244a8440cc8655971ff4952fe106f4b22e657261` / Tree `9543bdccdf08c747b92bbaa6061f5a37dff5ae6e`。
- [STEP-07 / #160](https://github.com/ccczzzh/CoupleJudge/pull/160): Base `244a8440cc8655971ff4952fe106f4b22e657261` / HEAD `bc063c330b26e93e6d88ce12bf6cba3c4fadce30` / Tree `4837af05165a5380a78c2d1a8a37a1b37d5976f9`。
- [STEP-08 / #161](https://github.com/ccczzzh/CoupleJudge/pull/161): Base `bc063c330b26e93e6d88ce12bf6cba3c4fadce30` / HEAD `17904beee7142e3b6822d0b288fce5b172d0efdb` / Tree `95bdd4aa84fbcbc573162a41e9b7e5284e99552a`。
- [STEP-09 / #162](https://github.com/ccczzzh/CoupleJudge/pull/162): Base `17904beee7142e3b6822d0b288fce5b172d0efdb` / HEAD `c490cfa57a4bd25fb9d327f6ef47d0192ca7e3a5` / Tree `7de3ed960237d418e61f411ab9b510db4307eea6`。
- STEP-10：见本草稿 PR 正文固定对象表。


## 2026-12-20 — #154–#163 限定合并回读

2026-12-20 — Owner 接受 [#154–163 合并预检及独立审核登记](https://github.com/ccczzzh/CoupleJudge/pull/154#issuecomment-7888874921)，十个固定 HEAD 已按依赖顺序通过普通 PR Merge Commit 合并，实际源码集成基线 `49eef7dc49040a1095f18e31081152d60b57b18f`，Tree `ebfb6c73970d800ea5bd88b78e38b8d972cefa65`。10/10 父链与 Tree、29/29 项净差异 Blob 匹配；未发现新增 Actions Run。#154 旁支证据 `993d1ec0de5aa3b02bab7d88bbd6feab4dfb3219` 未纳入合并。复用 #154 证据限定复审及 #155–163 九项 PASS_SCOPED，未重复测试。仅离线范围，不构成真实运行或发行验收。RUNTIME_AUTHORIZATION=HOLD；P0-26=OPEN；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28=OPEN；G04/G05=OPEN；V1=NO-GO；CI_PASS=NOT_ESTABLISHED。

原固定台账中的 PENDING_BATCH_REVIEW / NOT_MERGED 等为历史候选状态，以本节记录覆盖；各 STEP 的实际运行 BLOCKED/PARTIAL_BLOCKED 等限制不变。初始 Main `c12ef685c913947597abe2ae9f9b4e4c070275b6`，逐项实际 Main 的 Tree 与上游获审 Tree 比较，Base 转换后净差异路径及 Blob 一致。合并前管理页面回读 main 规则 #88110871（禁止绕过、force push、删除；未要求状态检查或审批），之后逐项只读检查公开保护摘要、Rulesets、Workflow Blob 和 Actions，未改变设置；管理接口 403 的限制保留，非每次独立回读完整管理表单。三份既有 Workflow 均仅 workflow_dispatch，未触发。签名未额外核验。不重跑有效测试，CI 不成立。

| PR | 实际 Merge SHA | 第一父提交 | 第二父提交（固定 HEAD） | Tree | 增量文件 |
|---|---|---|---|---|---:|
| [#154](https://github.com/ccczzzh/CoupleJudge/pull/154) | [`51f8700498e3c05c3c3dabd1281ad66437a603aa`](https://github.com/ccczzzh/CoupleJudge/commit/51f8700498e3c05c3c3dabd1281ad66437a603aa) | `c12ef685c913947597abe2ae9f9b4e4c070275b6` | `3e1970b66b7ac52b82363505535ffb0262b373fd` | `67b7ad3edbd4b11e04a981f1f0f252a11dd6f6a8` | 8 |
| [#155](https://github.com/ccczzzh/CoupleJudge/pull/155) | [`5f6727545da31aa7487328393f4d200ebc8d05e3`](https://github.com/ccczzzh/CoupleJudge/commit/5f6727545da31aa7487328393f4d200ebc8d05e3) | `51f8700498e3c05c3c3dabd1281ad66437a603aa` | `7c9866e6d151c1d2f99abbe8be4a489b2e3345e4` | `c75f6c2cb54142b3d666e7dfe4beb2d9bef5c33e` | 1 |
| [#156](https://github.com/ccczzzh/CoupleJudge/pull/156) | [`fc7ec20c3ff0b1341f2a01cc777dba514d1e0f00`](https://github.com/ccczzzh/CoupleJudge/commit/fc7ec20c3ff0b1341f2a01cc777dba514d1e0f00) | `5f6727545da31aa7487328393f4d200ebc8d05e3` | `1aef830da2a0e9b003ebcb2d327db80a4c4ac866` | `b44985c5d18b1fe20d21c396ddd848c5b82c9539` | 1 |
| [#157](https://github.com/ccczzzh/CoupleJudge/pull/157) | [`738dc433db79f8e29b9d5a17a1fb264243f3cba1`](https://github.com/ccczzzh/CoupleJudge/commit/738dc433db79f8e29b9d5a17a1fb264243f3cba1) | `fc7ec20c3ff0b1341f2a01cc777dba514d1e0f00` | `3ab6a16e015366c39057a9a3e5900b4baaacdc7c` | `5cabeda76afa818e0c80e1fc960b6b9e3072f3bb` | 4 |
| [#158](https://github.com/ccczzzh/CoupleJudge/pull/158) | [`b196d1627f78bdb0d256701cce85b8c39e8aaa87`](https://github.com/ccczzzh/CoupleJudge/commit/b196d1627f78bdb0d256701cce85b8c39e8aaa87) | `738dc433db79f8e29b9d5a17a1fb264243f3cba1` | `598c14de8f4fa93a074d4ee5ad33774abb1fa3fd` | `6da56a27d3a1e3e188790022891cc8a74ba8387f` | 1 |
| [#159](https://github.com/ccczzzh/CoupleJudge/pull/159) | [`4b648978be29b30a7a500abf8e6c337281499a23`](https://github.com/ccczzzh/CoupleJudge/commit/4b648978be29b30a7a500abf8e6c337281499a23) | `b196d1627f78bdb0d256701cce85b8c39e8aaa87` | `244a8440cc8655971ff4952fe106f4b22e657261` | `9543bdccdf08c747b92bbaa6061f5a37dff5ae6e` | 4 |
| [#160](https://github.com/ccczzzh/CoupleJudge/pull/160) | [`22fe3f67b524f98cde9e6e87cfa07bf21bbfb8cf`](https://github.com/ccczzzh/CoupleJudge/commit/22fe3f67b524f98cde9e6e87cfa07bf21bbfb8cf) | `4b648978be29b30a7a500abf8e6c337281499a23` | `bc063c330b26e93e6d88ce12bf6cba3c4fadce30` | `4837af05165a5380a78c2d1a8a37a1b37d5976f9` | 1 |
| [#161](https://github.com/ccczzzh/CoupleJudge/pull/161) | [`c039f75a1ada70ce5acbaa041c33b7c077756a6a`](https://github.com/ccczzzh/CoupleJudge/commit/c039f75a1ada70ce5acbaa041c33b7c077756a6a) | `22fe3f67b524f98cde9e6e87cfa07bf21bbfb8cf` | `17904beee7142e3b6822d0b288fce5b172d0efdb` | `95bdd4aa84fbcbc573162a41e9b7e5284e99552a` | 1 |
| [#162](https://github.com/ccczzzh/CoupleJudge/pull/162) | [`026895185e5e9fcf3920baa6189c8ca502b10031`](https://github.com/ccczzzh/CoupleJudge/commit/026895185e5e9fcf3920baa6189c8ca502b10031) | `c039f75a1ada70ce5acbaa041c33b7c077756a6a` | `c490cfa57a4bd25fb9d327f6ef47d0192ca7e3a5` | `7de3ed960237d418e61f411ab9b510db4307eea6` | 1 |
| [#163](https://github.com/ccczzzh/CoupleJudge/pull/163) | [`49eef7dc49040a1095f18e31081152d60b57b18f`](https://github.com/ccczzzh/CoupleJudge/commit/49eef7dc49040a1095f18e31081152d60b57b18f) | `026895185e5e9fcf3920baa6189c8ca502b10031` | `a188672ec61921c879137a73ed8cc6aeffd8ed1e` | `ebfb6c73970d800ea5bd88b78e38b8d972cefa65` | 7 |

剩余 P0-26 依赖：可信实际 Daemon/Generation 与同连接身份、独占写入方/TOCTOU 原子边界、真实分配动态 ID 和一次性授权绑定、源与独立 Volume 出处、独立 Helper 及凭据生命周期、可信 SQL Session / CLI / Exec、真实迁移、独立恢复、H3/完整 G02 验收。下一步先确认可信独占 Engine 的最小可行路径及授权边界；未经另行授权不得连接、执行或部署，不再新增仅重复模拟的组件。

工时继续为 64–109 / 70–121 h 条件预测；实际 UNKNOWN、预算 TBD，无机械扣减。Baseline Registry 未提升运行 pin。

## 后续 30 步授权：统一执行台账及独立审核交接（2026-12-20）

**结论：** 按真实技术依赖核对 26 个现有缺口或验收步骤；只完成 1 项独立、非激活的源码增量。以下不是 26 个新任务，也不把可复用资产、缺少证据或运行工作计算为完成。没有为了凑 30 步新增模拟实现。固定参考 Main `1d83290ccb5e9e41d0ccb47330e4e7311b7f2cc3`，Tree `1915ce2e480e61381c9b1340c57aa03e79050727`；既有源码集成点保持 `49eef7dc49040a1095f18e31081152d60b57b18f`。

复用核对：[固定 TODO](https://github.com/ccczzzh/CoupleJudge/blob/1d83290ccb5e9e41d0ccb47330e4e7311b7f2cc3/TODOLIST.md)、[V1.0 范围](../product/BTWN_V1_0_RELEASE_SCOPE.md)、[优先级登记](BTWN_V1_0_PRIORITY_CLASSIFICATION_REGISTER.md)、[任务分解 §16](SECURITY_PRIVACY_TASK_BREAKDOWN.md)、[Reusable INDEX](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/INDEX.md)（本轮返回 Blob `6b7fb835f5aaee37946a221ad36ea98d35616f54`）、Main 实际源码/测试、既有待审 PR 和上批审核记录对账。Reusable 的备份、迁移、精确目标守卫及 G01 读/解绑样例有局部复用价值；无已验收可直接启用的可信运行适配、导出、生命周期/留存实现或安全事件输出工具。未向 Reusable 发布未独立验收的项目候选。

| 步骤／现有 P0 | 实际进展／复用与证据 | 停止原因 → 恢复条件／影响 |
|---|---|---|
| 01 P0-26 可信 Engine 生命周期 | BLOCKED：#139/#146/#154 已覆盖限定 peer/Generation/pidfd 观察。 | 无可信启动方交付稳定身份、连接绑定及获准独占目标；需明确可信运行路径与单独授权。阻塞 02–11 与后续 G03–G05 实施。 |
| 02 P0-26 Engine 独占与 TOCTOU | BLOCKED：复用 #147 ownership fence、R2E/B4 既有标记与检查，不扩大单协调器锁。 | 实际独占与原子写入边界未建立；待 01 和受控写入条件，阻塞动态分配。 |
| 03 P0-26 动态分配／授权绑定 | BLOCKED：#144–#145/#156 已有 fixture Recipe/Transcript。 | 缺同一已核验 Engine 的实时分配回执、固定批准范围及一次性授权；待 01–02。 |
| 04 P0-26 实际源制备 | BLOCKED：#148/#157 单文件有界读取与不可变快照复用。 | 缺安装来源及真实只读交付身份；不把单文件读取视为可信 Volume。 |
| 05 P0-26 Volume 归属／清理 | BLOCKED：#149/#162、B4 与 #153 已有限定检查及终态证据。 | 缺真实独立存储、所有权与清理授权；未知结果不重试。影响真实 SQL/迁移。 |
| 06 P0-26 Helper 进程隔离 | BLOCKED：#141–#143/#151 复用 IPC/只读身份判定。 | 缺可信启动器绑定、独立 UID/Namespace、实际存续保证。阻塞实际凭据注入、SQL 与 Exec。 |
| 07 P0-26 凭据生命周期 | BLOCKED：#150/#158、B6.3 匿名 FD 仅限定 handoff。 | 无真实受控发放、收件人身份与撤销证据；不得创建 Secret，待 06 与单独授权。 |
| 08 P0-26 可信 SQL Session | BLOCKED：#152/#159 固定查询/单行/身份重新采集。 | 无真实已认证连接、Revision 绑定及空库/缺表区分；待 01–07 与单独 MySQL 授权。 |
| 09 P0-26 CLI/Exec 与 Controller | BLOCKED：#139 #142–#145 #160/#161/#163，复用非零退出及离线集成。 | 无同代可信执行回执及 01–08；不搭建第二套执行路径。 |
| 10 P0-26/G02 迁移、并发、回滚 | BLOCKED：复用 #105 账户注销候选、R2E/B4 与既有迁移守卫。 | 隔离目标、独立恢复锚点、实际 0009→0010 和 InnoDB 证据需授权；G01 共享安全前置仍适用。 |
| 11 P0-26/G02 H3 与双端注销 | BLOCKED：复用 #130 合成传输与 #105 历史证据；没有重复实跑。 | H3 或获认可的等效证据、受控窗口、双账号双设备与旧会话撤销未关闭；不可释放 FIFO。 |
| 12 P0-27/G03 可导出权利与字段边界 | HOLD：复用 [Step05D 权限契约](../ss/BTWN_V1_0_Step05D_Data_Access_Policy_2026-11-15.md) 与既有只读 DTO。 | 当前 TODO 仍禁止进入后续 G03–G05 实施；需先关闭所述可信端点及适用前置，明确本人字段、重新认证、伴侣私人字段排除。 |
| 13 P0-27/G03 生成、下载与销毁 | HOLD：Main 受限应用未注册本人导出入口；现有权限检查不能代替导出。 | 12 及受控下载生命周期未满足；暂不建后台、临时文件、路由或实机导出。 |
| 14 P0-27/G03 交叉导出与重绑验证 | HOLD：复用 G01 历史双方和重绑证据、既有 [修订服务](../../backend/app/services/outcome_revisions.py) 测试。 | 历史隔离证据不是导出验收；待 12–13、当前固定候选和授权测试环境。 |
| 15 P0-28/G04 解绑历史区访问与 30 天规则 | HOLD：复用 #131 文档；访问计时不等同备份周期。 | G02 前置、旧权限/清空边界与记录级策略未满足；不接使用统计、清理调度和真实删除。 |
| 16 P0-28/G04 删除、匿名化与共享记录冲突 | HOLD：复用已有权限/历史所有权规则；未找到可直接用的删除生命周期、共享伴侣权利冲突实现。 | 先完成相应父门禁与记录/衍生副本契约，另批 Schema、删除和审计行为。 |
| 17 P0-28/G04 到期／后台分类留存 | HOLD：沿用 [#132/#133 固定保留矩阵](CJ_P0_28_Retention_Matrix_Draft.md)，不把 30/90/30 候选当成有效期。 | 等期限依据、最小数据访问、恢复结果和授权；不启用日志、审计、备份自动到期。此技术项不能代替 G05。 |
| 18 P0-28/G04 恢复防复活和权限复核 | BLOCKED：复用 #133 最终 Open Gate 与 B4 一致性检查。 | 需要获准的隔离目标、独立处置记录、旧快照及重新检查，RPO≤24h / RTO≤4h 仍待实证。无恢复或备份操作。 |
| 19 P0-28/G05 正式政策、协议及告知 | HOLD：保留 #102/#103 及后续测试版告知限定证据；G05 以 B5.8 为准。 | 真实权利、实现、第三方及保留事实未验证，按实际功能核实后才更新正式对外声明。 |
| 20 P0-29 PRI-03.2 最小拒绝事件字段 | PARTIAL：新增两个固定事件及 UTC、结果、生成的无业务含义事件 ID；无请求文本或用户字段。P0-29 仍开放。 | 纯离线源码/5 项自检见下。仍需独立审核，正式写入、告警、日志权限单独核验；不代替 G01 生命周期记录。 |
| 21 P0-29 PRI-03.1/.3/.4 日志权限、留存、备份保护 | BLOCKED：复用现有 WeChat 专项过滤与 G01 生命周期审计，不重做。 | 缺当前目标中的实际日志出口、访问权限、留存和备份保护验证；不得读取真实用户数据、日志或备份。 |
| 22 P0-30 QA/PRI 迁移、独立恢复及回滚 | BLOCKED：复用 Alembic、`target_guard.py`、B4、R2E；相同工作不与 10 或 18 重复计时。 | 需独立隔离目标、安全范围、真实备份恢复与应用/数据库回滚对账。 |
| 23 P0-30 PRI-03.7 就绪与监控 | BLOCKED：受限应用现有 `/health` 保持进程检查语义；未建第二个模拟探针。 | 可信部署环境及正式只读就绪信号未定，DB 监控/告警必须经批准实际验证。 |
| 24 G01／B5.2–B5.3 剩余核心闭环 | BLOCKED：复用 PR75/94、E5D/E5E、F02/F05/F06 及历史弱网/幂等候选。 | 需适用原生安全运行授权、冻结身份和当前真实账号/受控写入；不拼接历史证据为当前 PASS，不重复凑模拟。 |
| 25 P0-31／B5.9 RC 双账号双设备 | BLOCKED：H21–H29、C3.2–7 为历史子场景证据。 | 待 G01–G05 和冻结 RC，真实回归不能用离线测试代替。 |
| 26 B5.10／生产及发布收口 | BLOCKED：复用现有冻结、评估、备份保护及发布制度。 | 需适用 P0 验收、生产/平台/费用授权，禁止部署、迁移、发行或向主分支写入。 |

### 统一独立审核：只审 STEP-20 可验证增量

- 认领：主开发会话，仅 `Development/Review/P0_29_Security_Event_20261220/` 和既有中央记录的候选同步。无前置 PR 依赖，直接以所列 Main 为 Base。PR 说明给出固定 HEAD、Tree 和实际 Blob 清单，按 GitHub 回读为准；步骤 01–19／21–26 不开空 PR。
- [候选实现](../../Development/Review/P0_29_Security_Event_20261220/security_rejection_record.py)、[定向测试](../../Development/Review/P0_29_Security_Event_20261220/test_security_rejection_record.py)、[带命令、环境、两个 SHA-256 和退出码的完整输出](../../Development/Review/P0_29_Security_Event_20261220/SECURITY_REJECTION_RESULTS.txt)。Python 3.12.16，5/5，exit 0，无历史重跑。
- 已复用且不改 [WeChat 日志过滤测试](../../backend/tests/test_wechat_log_privacy.py)、[解绑审计模型](../../backend/app/models/couple_lifecycle_event.py)及其原范围。新增组件无日志 handler、存储、路由、I/O 或运行 wiring；生成的只为事件级 ID，不声称可跨请求关联。请核验固定枚举、失败文本、无额外字段、UTC 与输出原始记录，及无 App/Workflow/数据库接线。
- 本候选没有发现项目实现或测试错误；Lessons Learned 与基线 Registry 不改。TODO、工时估算、Chronology 与本日 Handover 仅在同一草稿同步，索引未新增导航。当前预测 64–109 / 70–121 小时，实际 UNKNOWN，预算 TBD。待 Owner 安排独立复审，**不得自动合并**。
- 作业限制：不发布、不合并、不操作 Docker、MySQL、SQL、CLI/Exec、迁移或恢复，不签发真实 Grant、不创建 Secret、不释放 FIFO、不启动 Actions。保持 `RUNTIME_AUTHORIZATION=HOLD`、`P0-26=OPEN`、`R2E=HOLD/NOT_ACCEPTED`、`FIFO=NOT_RELEASED`、`G02=BLOCKED`、`P0-28=OPEN`、`G04/G05=OPEN`、`V1=NO-GO`、`CI_PASS=NOT_ESTABLISHED`。

## 2026-12-20 — PR #164 限定合并回读及连续开发停止点

2026-12-20 — [PR #164](https://github.com/ccczzzh/CoupleJudge/pull/164) Owner 接受独立会话 PASS_SCOPED 并[限定批准](https://github.com/ccczzzh/CoupleJudge/pull/164#issuecomment-7889622293)，已按普通 Merge Commit 合并。固定 HEAD `304615f4171de337648cf71d4d71f6043644245b`，实际离线集成提交 `6431f89cefafaec8c0a876ece520349225813742`，Tree `21ea6f34c330191998767e6c4bf1e2661132b000`；父提交依次为 `1d83290ccb5e9e41d0ccb47330e4e7311b7f2cc3` 和固定 HEAD，8/8 Blob 匹配，候选与合并结果 Compare 0 文件，GitHub 签名验证 true，三类 Actions Runs=0。复用开发方离线 5/5 及独立审核，不重跑；仅 STEP-20 最小拒绝事件记录，STEP-20=PARTIAL、P0-29=OPEN，正式日志出口、读取权限、留存、备份保护仍未完成。CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；P0-26=OPEN；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28=OPEN；G04/G05=OPEN；V1=NO-GO。

完整管理保护接口 403，复用同日 #154–163 记录的规则 #88110871 与当前公开保护摘要；Rulesets 空，现有三份 Workflow 均仅 workflow_dispatch，PR clean，经普通 Merge Commit。未修改设置。连续开发恢复核对：原台账 26 项中其余 25 项均无当前可实施的独立增量；不重复合成组件、不新开空 PR。优先恢复 STEP-01/02：先由 Owner 确认可可信启动且独占写入的实际 Engine 路径及受控验证授权（固定启动身份/Generation、同连接身份、独占写入与 TOCTOU 边界）；待证据成立才推进动态分配与真实 Helper/SQL/CLI/Exec。G03–G05 仍受既有前置门禁限制，STEP-21 日志出口/权限/留存/备份及 STEP-22–26 真实环境验收仍阻塞。未连接/操作真实 Engine、Docker、MySQL、SQL、CLI、Exec、迁移、备份或恢复，未签发 Grant、创建 Secret、释放 FIFO 或触发 Actions。

历史台账 STEP-20 的 PENDING / NOT_MERGED 由本节覆盖，其余步骤状态及恢复条件不变。工时 64–109 / 70–121 h；实际 UNKNOWN，预算 TBD。无新增 P0、无新的运行 pin。

## 2026-12-20 — STEP-01/02 优先开发：启动方同连接交接候选

2026-12-20 — Owner 优先授权 STEP-01/02：基于 Main `04a10ddc217e5600042ff1128c6bb7d374c0ba8f`，本次 STEP-01 仅增加可信启动方已连接 Unix socket 的非激活实际对象交接候选（原 child、连接前取得的 Generation、root 私有端点、fd inode、SO_PEERCRED、pidfd 存续、deadline、退出关闭）。9/9 定向模拟方法通过，未调用真实 Engine；不改原 activation HOLD。STEP-01 PARTIAL_BLOCKED，STEP-02 BLOCKED；未证明独占写入/跨进程 TOCTOU，未接 Controller 或改变运行基线。候选待独立审核、Owner 另批合并。

- 认领：主开发单一写入会话，基于固定 Main，范围 `engine_identity.py`、新定向测试/结果及五份既有中央记录。检查现有 Open PR，无同范围候选；Reusable INDEX Blob `6b7fb835f5aaee37946a221ad36ea98d35616f54`，未发现直接适用已验收独占 Engine 适配。复用 PR139/146/154 的 Generation、observe_endpoint/pidfd、PR147 ownership fence（仅单进程范围）、PR130 真实合成传输、R2E/B4 原有守卫；不重写 launcher、不变更 workflow。参考 CJ-LL-122，隔离目录提取五个依赖并在测试前按 Git Blob 对账；初次工具落盘额外换行在测试前校正，加载来源全部为隔离候选目录，没有重复历史测试。
- [实际候选](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/engine_identity.py) · [定向测试](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_launched_peer_binding.py) · [原始输出](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/LAUNCHED_PEER_RESULTS.txt)：Python 3.12.16，9/9、exit 0。测试以 mock 输入检查新增控制流，不是 kernel/真实 Docker 验收；原有函数及 activation HOLD 不改。候选仅接收已建立的 socket，不创建、连接或发送，拒绝非 root、错误 child、非私有端点、FD/peer 漂移、失效及过期；上下文退出关闭连接。调用者必须在同一 scope 使用同一连接且在实际请求前后检查，真实调用方未接线。无默认 socket、无新执行入口、无 actual Grant。
- 恢复点：复用已真实验收的 Hosted Synthetic Transport [PR #130](https://github.com/ccczzzh/CoupleJudge/pull/130)，固定 workflow Blob `f736148c820f0e1a5af4fd5a5cc3020f7dbb9195` 内 Engine/Transport（原范围仅合成传输）。现有 `/tmp/cjp026-…/a/e.sock` 路径与 Generation `/run/cj-p026-…/*.sock` 约束不同，socket 必须满足 0600，父目录 0700；待批准可信专用 Engine 启动路径、root/host 管理域可信边界，证明无其他 API 写入主体、无默认有效 socket/备用 listener/FD 外泄，结合实际 launcher 原始 PID/start/cookies 与同一连接入口。PID/peer/模式、两次检查或普通锁不能证明独占/操作原子性；若可信域无法证明则继续 HOLD，评估 Engine 端原子机制，禁止重复模拟。当前执行环境 Linux UID 1000，无 docker/dockerd；现场授权及资源身份未建立。
- RUNTIME_AUTHORIZATION=HOLD；P0-26=OPEN；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28=OPEN；G04/G05=OPEN；P0-29=OPEN；V1=NO-GO；CI_PASS=NOT_ESTABLISHED。 未触发 Actions、运行 Docker、MySQL、SQL、CLI/Exec、迁移、备份、恢复、Grant、Secret 或释放 FIFO。工时条件预测 64–109 / 70–121 h，实际 UNKNOWN、预算 TBD。后续17项依赖不能视为立即解锁。

## 2026-12-20 — STEP-02 私有 API 端点边界候选

2026-12-20 — Owner 确认 Hosted Linux 优先路径；在未审/未合并 PR165 固定 HEAD `3dc11882fc617902305970069764bd68f1eacc5e` 上追加 STEP-02 私有 API 端点边界非激活候选：复用 consume_verified 已消费记录、pidfd 和原 Hosted Engine 启动路径；仅在已独立建立的私有 mount namespace 内由单一可信 root supervisor 创建新 run 专用 tmpfs，核验传播、mount 标识、root 0700、外层 namespace 空目录及授权期限；不连接 Engine。10/10 定向 mock 测试，未实际 mount。STEP-01/02 分别 PARTIAL_BLOCKED / PARTIAL_BLOCKED，独占 API 写入和 TOCTOU 尚未运行验收。

- 单一写入主开发，依赖 #165 固定 HEAD；复用 #130/#136 私有 Engine 启动及实际合成传输、#139/#154/#165 endpoint/pidfd、#147 单协调器 fence、`authorization.consume_verified` 原有 job-local 记录；Reusable INDEX Blob `6b7fb835f5aaee37946a221ad36ea98d35616f54` 无直接命中。无第二套授权或 launcher。
- [候选](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/hosted_engine_scope.py) · [定向测试](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_hosted_engine_scope.py) · [原始输出](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_ENGINE_SCOPE_RESULTS.txt)。Python 3.12.16，10/10，exit 0；mock 所有特权文件/挂载动作，未调用真实 mount/unshare 或 Docker。既有依赖 Blob 与加载目录实际核对，未重复已有测试。
- 边界为专用 Hosted VM 的可信 root/host/kernel 与受审单一 supervisor，不防恶意 root；root 目录及 mount 隔离本身不能证明无其他特权 API 写入方，也不将私有路径等同于 Engine 端事务原子性。后续必须：在已审特定 runner 用外层可信父进程建立私有 mount namespace、既有授权从外层可验证消费、真实启动器只绑定该端点、目标 socket 0600、同连接 guard 与固定 Controller/Helper 请求序列接线；验证外部/非授权主体不可连接、default/备用 listener 无、未知状态停止。未实现自动清理，未知 mount/daemon 结果保持并等待获准处置；正式运行前明确外层 runner 清理及超时。
- CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；P0-26=OPEN；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28=OPEN；G04/G05=OPEN；P0-29=OPEN；V1=NO-GO。 未启动 Actions、Docker、MySQL、SQL、CLI/Exec、迁移、签发 Grant、创建 Secret 或释放 FIFO。工时 64–109 / 70–121 h，实际 UNKNOWN、预算 TBD。先独立核验 PR165 及本候选，不得自动合并或认为已解锁后续17项。

## 2026-12-20 — STEP-01/02 同连接只读传输接线候选

2026-12-20 — 在 #166 固定 HEAD `a3569209c51404d53592c33505674fe779ba0343` 上完成 STEP-01/02 同连接只读传输接线候选：复用 BoundTransport 原固定 GET allowlist 与 IdentitySlots、PR165 launch child/pidfd peer guard、PR166 私有端点 scope，真实 socket 工厂接线源仅非激活。响应须通过同一连接 scope 退出/关闭和期限检查后才可推进游标；最终校验失败或响应不完整 terminal UNKNOWN_NO_RETRY，不返回结果/不重试。14/14（8项新测试、6项实际受影响的既有 Transport 定向回归）通过，未重复未受影响测试。STEP-01/02 PARTIAL_BLOCKED；真实启动入口、专用 VM 可信域与独占写入实证、实际分配/Helper/SQL/CLI/Exec 未闭合。

- 单一主开发认领；依赖 #166（及 #165）固定 HEAD。仅接现有 `BoundTransport` scope route，仍拒绝实际 POST/DELETE/Exec。候选 `hosted_engine_scope._hosted_observations` 仅可信内部 root caller 适配器；接现有 marker/lease 与精确 run socket，不授予权限或建立恶意 root 防御，不建立第二套 Controller。实际 launcher、真实 slot 分配/Helper 与 runtime gate 均未接。
- [传输](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/transport.py) · [边界适配](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/hosted_engine_scope.py) · [定向测试](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_scoped_observation.py) · [原始证据](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/SCOPED_OBSERVATION_RESULTS.txt)；Python 3.12.16，14/14，exit 0。复用 PR130/139/146/154/165/166，现有授权和 GET allowlist 不改变；测试全部 mock/fixture，未创建真实 socket 或 namespace，未执行未受影响的历史测试。
- CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；P0-26=OPEN；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28=OPEN；G04/G05=OPEN；P0-29=OPEN；V1=NO-GO。 未操作真实 Docker、MySQL、SQL、CLI/Exec、Actions、迁移、备份、恢复、Grant、Secret 或 FIFO。原工时 64–109 / 70–121 h；实际 UNKNOWN、预算 TBD。不能解锁后续17项；待审与专项运行授权。

## 2026-12-20 — STEP-01 真实启动适配候选

2026-12-20 — 在 #167 固定 HEAD `8f741b93af2fc4ef7905f3f1a5b25fb08495854b` 上新增 STEP-01 真实启动适配非激活候选：复用 #130/#136 固定独立 dockerd 启动参数、#165 pidfd/peer、#166 私有 scope、#167 同连接 GET 观察；固定 `/usr/bin/dockerd` 的预审 SHA-256 输入、进程 executable/mount namespace、独占新工作目录、private Socket 0600 与单次 peer-proof 连接相接，最终 scope 与 existing BoundTransport 组合。13/13 新增定向 mock 测试，exit 0；未启动 Engine/连接真实 Socket/实际挂载，未重跑历史有效测试。尚未确立 runner 工具 pin 审核及 grant pin 接线、外层 namespace 与实际运行入口、独占 API 写入及 TOCTOU 原子边界、Controller/Helper 实际写入。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；RUNTIME_AUTHORIZATION=HOLD；CI_PASS=NOT_ESTABLISHED；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28/P0-29=OPEN；STEP-20=PARTIAL；G04/G05=OPEN；V1=NO-GO。草稿未合并，不解锁后续17项。

- 只复用现有 Hosted 启动参数及实际子进程/marker/GET transport 逻辑，不重造 Engine、授权或模拟 Controller；新适配只在未来受审 root supervisor 建立私有 mount namespace 后使用。`dockerd_sha256` 必须来自另行审查的固定 runner 配置，本候选不自行认定其可信、不重新解释既有 dependency lock、不签发 Grant；本适配还未完成 exact grant/tool identity binding。已有默认 daemon/socket 拒绝，不主动停止服务；新 run 工作目录为一次尝试 fence，未知结果不重试/不自动清理，须由独立审核的 disposable runner 完成退役；不对恶意 host root 作安全保证。真实写入不由本候选开放。
- [源码](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/hosted_engine_scope.py) · [定向测试](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_hosted_launch.py) · [原始结果](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_LAUNCH_RESULTS.txt)。Python 3.12.16，13/13，所有 Popen、特权操作和 peer 连接 mock；既有代码/历史证据不重复执行。无 Actions、Docker、MySQL、SQL、CLI/Exec、迁移、备份、恢复、Grant、Secret 或 FIFO 操作。现有工时 64–109 / 70–121 h，实际 UNKNOWN，预算 TBD。继续沿用 PR167 的单次专项运行授权申请，不单独发起新运行。

## 2026-12-20 — STEP-02 单一 API Controller 候选

2026-12-20 — 在 #168 固定 HEAD `134633a9359e461cbe7774b706e7e61690b5902e` 上新增 STEP-02 单一 API Controller 非激活候选：复用现有 OfflineController 单次锁及 MutationRecipe/Engine 生命周期的历史职责，沿 #166–168 私有端点、启动子进程、marker、pidfd 和同连接 GET 路径，以 launch-scoped `_HostedWriter` 限定一个 supervisor 进程/线程、一次 Controller claim、一个在途连接，直至最终 peer/scope 关闭；重复 claim、非 owner 线程、重入、异常和未知结果 terminal/no retry，fork 继承 guard 不可用，退出退役。17/17 定向离线（13新增、4受影响回归），未真实连接 Engine。GET-only allowlist 不变，POST/DELETE/Exec 仍 HOLD。此为受审可信 root supervisor 内的合作式独占边界，不能证明其他特权主体不可写或 Engine 端检查到变更原子性；真实独占写入及 TOCTOU、真实 grant/tool pin、Controller/Helper 接线、现场验收仍未完成。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；RUNTIME_AUTHORIZATION=HOLD；CI_PASS=NOT_ESTABLISHED；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；STEP-20=PARTIAL；P0-28/P0-29=OPEN；G04/G05=OPEN；V1=NO-GO。未合并，不解锁后续17项。

- Reuse First：#130/#136 已有启动/实际合成传输，#165–168 启动/peer/私有 scope/GET 接线，Base `engine_lifecycle.py` Blob `ced01d8f73b8f6890d07c0b8905040a2cc47211d` 与 `mutation_recipe.py` Blob `ac8700bee3914be6c3c2abde03bcbd5272ca5be2` 的固定生命周期/离线 recipe 不重复实现或提升为实际写入授权；仅复用单次 Controller/Lock 思路。现有 root socket 假设不变，boot peer-proof 不发 API 字节；本 guard 不防恶意 host root，不声称消除跨调用竞态。先完成可绑定的真实写入及原子边界设计，再统一审核及沿用 #167 单次专项运行申请。
- [源码](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/hosted_engine_scope.py) · [新增测试](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_hosted_writer.py) · [受影响既有测试](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_scoped_observation.py) · [执行证据](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_WRITER_RESULTS.txt)。Python 3.12.16、exit 0；原执行 stdout 复制保存，并记录候选源码/测试 SHA256；mock Engine/特权操作，普通线程合成并发，无真实 Engine 请求、Actions、Docker、MySQL、SQL、CLI/Exec、迁移、备份恢复、Grant、Secret 或 FIFO 操作。现有工时 64–109 / 70–121 h，实际 UNKNOWN，预算 TBD。

## 2026-12-20 — STEP-02 TOCTOU 客户端发送边界候选

2026-12-20 — 在 #169 固定 HEAD `962d9a6f3a0f33cc9ee9462479a8f92f1683486f` 上提交 STEP-02 TOCTOU 客户端发送边界非激活候选：复用独占 `_HostedWriter`、同连接 pidfd/peer、marker、IdentitySlots、固定 GET plan 和 Reader，统一原 observation wire 编码；在已连接的同一 peer 发出唯一请求前复核 peer/lease/plan/slot/游标/实际 wire，结束响应及关闭后复核，漂移终止且不返回结果、不推进游标、不重试；启动 probe 不允许发送 API 字节。24项不同定向用例最终均通过（13新增、11受影响回归；首轮23 PASS/1 FAIL，旧 fixture 期待原始 socket，保留失败原始结果，仅更新该测试并单项复测 PASS）。实际 POST/DELETE/Exec 仍拒绝。此为客户端 pre-send/response 边界，不能将多次 Engine API 调用变为服务端原子 compare-and-mutate，不证明真实写入独占或授权。实际 grant/tool pin、资源写入原子边界、Controller/Helper 真实执行和现场验收仍 HOLD。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；STEP-20=PARTIAL；P0-28/P0-29=OPEN；G04/G05=OPEN；V1=NO-GO。未合并，不解锁后续17项。

- Reuse First：#165–169 的 launch/peer/private scope/worker guard 和 Base `transport.py` 固定模板、IdentitySlots/Reader；仅提取共同 wire 序列化并在实际 Hosted 观察路径中复核，未重复建立 lifecycle、MutationRecipe、Engine 或通用日志框架。失败后 `UNKNOWN_NO_RETRY` 为保守分类，即使 fixture 验证有些拒绝实际未发送任何字节，也不得据此重试。原子写入须真实可验证的独占资源域及固定的同一目标操作/服务端保证；无法证明则保留写入 HOLD，不以客户端前后检查替代。仍使用 #167 单次专项运行申请。
- [边界源码](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/hosted_engine_scope.py) · [传输源码](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/transport.py) · [新增测试](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_hosted_send_boundary.py) · [既有测试适配](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_scoped_observation.py) · [原始两轮结果](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_SEND_BOUNDARY_RESULTS.txt)。Python 3.12.16；初次退出1、单项复测退出0，源码 hash 未改变，fixture hash 按两轮分别保留；普通 mock/fixture，无实际 Engine/Socket/mount/Actions/Docker/MySQL/SQL/CLI/Exec/迁移/备份恢复/Grant/Secret/FIFO 操作。64–109 / 70–121 h、实际 UNKNOWN、预算 TBD 不变。

## 2026-12-20 — Controller/Helper 只读交接候选

2026-12-20 — 在 #170 固定 HEAD `1bd20794f6f46ae6390586f8eb1487053f7441bc` 上提交 STEP-01/02 Controller/Helper 只读交接非激活候选：复用原 `PLAN` 四个固定容器 GET、IdentitySlots、AllocationReceipts.collect、#165–170 launch/peer/独占 Controller/同连接发送边界；核对 consumed lease/pins_hash、workflow/execution/plan/recipe 及既有分配对象、slots 与实际返回 ID；采集后关闭 transport，仅输出观察哈希及 `allocation_provenance=NOT_ESTABLISHED`、`phase=NOT_EXECUTED`、`runtime_authorization=HOLD`。Hosted contextual transport 禁止进入模拟 LocalPhase 或模拟 Exec 结果分类，不新建 allocation witness、Grant、Engine、Helper 或 SQL 执行器。12/12 定向离线（8新增、4受影响回归）通过，既有 fixture 使用原本地 IPC，未进行真正 Engine/SQL/Exec。真实分配/源 staging/工具及 grant pin、实际唯一写入、Engine 端原子边界与可信 SQL/CLI/Exec、独立运行验收仍未完成。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；RUNTIME_AUTHORIZATION=HOLD；CI_PASS=NOT_ESTABLISHED；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；STEP-20=PARTIAL；P0-28/P0-29=OPEN；G04/G05=OPEN；V1=NO-GO。未合并，不解锁后续17项。

- Reuse First：#130/#136 Hosted 合成传输、#141–#170 候选；Base `engine_lifecycle.py` Blob `ced01d8f73b8f6890d07c0b8905040a2cc47211d` 与 `mutation_recipe.py` Blob `ac8700bee3914be6c3c2abde03bcbd5272ca5be2` 维持 fixture 边界，MutationRecipe 现有 SHA 绑定实际 generation/完整 op，不能将预先批准的 fixture generation 当作未来进程身份。下一真实缺口是按现有授权机制绑定预审固定资源操作和运行后创建的实际 ID/生成代、工具 manifest 到已批准 run；未确立前不添加真实写入通路或模拟分配器。实际数据及 Helper SQL/CLI/Exec 不得启用，延续 #167 的单次专项运行申请。已有 Controller/Harness 原源和证据不重造，避免把 read-only 观察证实成实际所有权或写入许可。
- [Controller](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/controller_helper.py) · [Helper](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/trusted_helper.py) · [Transport](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/transport.py) · [新增测试](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_hosted_controller.py) · [原始结果](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_CONTROLLER_RESULTS.txt)。Python 3.12.16，exit 0；实际 fixture 仅普通本地 Python IPC（受影响原回归），其余 Engine 连接和特权操作 mock，无 Actions/Docker/MySQL/SQL/CLI/Engine Exec/迁移/备份恢复/Grant/Secret/FIFO 操作。工时64–109 /70–121 h、实际 UNKNOWN、预算 TBD 不变。

## 2026-12-20 — 预运行 allocation 模板及绑定候选

2026-12-20 — 在 #171 固定 HEAD `205038302b9fccab11cabba1290d8096163e0372` 上提交 P0-26 STEP-01/02 预运行资源分配模板/启动后绑定非激活候选：复用原 `engine_lifecycle` 31项分配 prefix/create/start/inspect 操作及 `allocation_intent` renderer，不改变既有 synthetic 操作和旧 MutationRecipe SHA domain。新 `CJ_P026_HOSTED_ALLOCATION_TEMPLATE_V1` 固定 pins（排除自引用 recipe 字段）、backend SHA 与符号操作模板；通过既有 `mutation_recipe_sha256` 字段精确绑定新域，旧 fixture digest 不可冒用。启动后核对原 consumed marker、pins/lease、workflow/execution、source、实际 run/Generation 及 launch writer，单次绑定，仅替换经验证 run ID，容器 ID 保留符号，返回不可变规划证据；带 recipe 的 Hosted observation claim 必须先绑定。18/18 定向离线（11新增、7受影响回归），旧 fixture 流程复用、无真实写入。该绑定不是 grant/工具 manifest 的现场验收、实际资源所有权或同 peer 认证创建回执；真实 ID 解析、可信 allocation/source staging、exclusive mutation、Engine 服务端原子边界、SQL/CLI/Exec、运行验收尚未完成。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；STEP-20=PARTIAL；P0-28/P0-29=OPEN；G04/G05=OPEN；V1=NO-GO。未合并，不解锁后续17项。

- Reuse First：复用 #130/#136 Hosted 合成传输、#141–#171 已有源码；`engine_lifecycle.py` 原 Blob ced01d8f73b8f6890d07c0b8905040a2cc47211d 与 `mutation_recipe.py` 原 Blob ac8700bee3914be6c3c2abde03bcbd5272ca5be2。抽取共同固定生成函数，旧 fixture 的完整正向路径/异常拒绝和既有 recipe 绑定回归仍通过。预运行模板只覆盖 allocation 的31项，不授权 cleanup/Exec/SQL/迁移，不提供实际 ID 填充方法；测试中的已知 ID 仅用于离线比对全部31项与历史 transcript 相同。真实创建回执必须来自经审核的同 Engine/同连接固定 create 操作并有明确独占写入证据，不能凭模板/用户提供 ID 或旧 fixture 证明写入许可。工具依赖锁哈希绑定不等于真实工具 manifest 已校验，继续沿用 #167 单次专项运行申请。
- [模板/绑定](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/mutation_recipe.py) · [复用生命周期](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/engine_lifecycle.py) · [Helper renderer](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/trusted_helper.py) · [writer](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/hosted_engine_scope.py) · [定向测试](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_hosted_allocation_recipe.py) · [原始结果](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_ALLOCATION_RECIPE_RESULTS.txt)。Python 3.12.16，exit 0；fixture/mock、已有效原本地 Python IPC 回归，未执行真实 Actions/Docker/Engine 请求/MySQL/SQL/CLI/Engine Exec/迁移/备份恢复/Grant/Secret/FIFO。工时64–109 /70–121 h，实际 UNKNOWN、预算 TBD。

## 2026-12-20 — 动态资源回执/ID 绑定候选

2026-12-20 — 在 #172 固定 HEAD `76c19065af9b9419ed754f9c711ac0915d25760f` 上提交 STEP-01/02 allocation 同连接回执/动态 ID 非激活候选：复用 `Lifecycle.prepare/allocate`、`AllocationReceipts.accept`、31项模板及 #165–172 writer/peer/Reader，绑定原始不可变计划对象、单一 allocation session/游标及已收回执快照；仅从同一绑定连接的完整响应和最终 peer scope 关闭后解析 create ID，按序解析后续固定操作；原生命周期检查 image/absence/volume、created/start/running 身份，未全完成不得认领观察 Controller。拒绝替换计划、注入 ID、重复/跨 session 及未知结果；不输出真实 ownership witness。实际 `_require_hosted_mutation_acceptance()` 无条件 HOLD，未开放 POST/DELETE/Exec。首轮27项通过（含 fixture TestCase 导入导致额外发现/重复的已有测试）；收紧实际候选后改为模块导入，最终13新增定向用例及2受影响 recipe 回归 15/15，通过；两轮原始输出及 SHA 保留。31步正向仅在完全 mock peer 且测试局部 mock 写入门禁时验证，未真实创建资源。真实工具/Grant、写入独占及服务端原子边界、资源所有权、SQL/CLI/Exec、实际运行验收仍未建立。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；STEP-20=PARTIAL；P0-28/P0-29=OPEN；G04/G05=OPEN；V1=NO-GO。未合并，不解锁后续17项。

- Reuse First：复用原 synthetic lifecycle 和已验收 fixture 证据；仅增加 Hosted 同连接响应适配/原生命周期 subtype，不修改旧 fixture 的权限含义，不新增模拟 Engine。原始 recipe 绑定具体不可变 rendered plan，动态 ID 从自有 response parser 收入，不接受调用方 raw receipt 或 ID 以替代真实 provenance。新增测试验证保留实际 gate 时9个只读 preflight 后第一 POST 前停止；正向31项仅为 mock 流程，不得据此解除源中无条件 HOLD 或签发 Grant。真实 runner/source staging/credential/tool pin、Engine 独占与 TOCTOU 条件、迁移/退役仍需固定候选和独立验收。继续使用 #167 单次专项运行申请。
- [生命周期/适配](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/engine_lifecycle.py) · [绑定](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/mutation_recipe.py) · [writer](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/hosted_engine_scope.py) · [新增测试](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_hosted_allocation_receipts.py) · [受影响旧测试](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_hosted_allocation_recipe.py) · [两轮原始输出](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_ALLOCATION_RECEIPTS_RESULTS.txt)。Python 3.12.16，两轮 exit 0；普通既有本地 Python IPC、mock peer；未操作真正 Actions/Docker/Engine Socket/MySQL/SQL/CLI/Engine Exec/迁移/备份恢复/Grant/Secret/FIFO。64–109 /70–121 h、实际 UNKNOWN、预算 TBD 不变。

## 2026-12-20 — Hosted 直接工具锁及授权绑定候选

2026-12-20 — 在 #173 固定 HEAD `081a112bd939cab967ac2661446d982e97ec9099` 上提交 STEP-01/02 Hosted 直接工具锁与现有授权绑定非激活候选。复用现有 PINS、canonical、digest、unique_object、consumed marker 和 dockerd 文件身份检查；通过 pins_hash 和 dependency_lock_sha256 固定规范 JSON 域 CJ_P026_HOSTED_DIRECT_TOOLS_V1，锁定 /usr/bin/mount 与 /usr/bin/dockerd 两项直接调用工具，拒绝旧不透明 digest、错误路径/字段、非规范 JSON、替换 pin/receipt；mount 前及前后检测工具身份，dockerd launch 从授权绑定清单取值而非调用方单独传入 SHA。29/29 定向离线通过（9新增、20既有，含一项未改变的 lease 边界回归）；全部特权操作 mock，未读取真实工具哈希，未生成实际 Runner 清单/Grant。该锁不包含 containerd/runc、动态加载器/库、完整 Runner 镜像、可信 source staging；root 信任、检查至 exec 间隙、真实独占写入及服务端原子边界仍未验收；现有无条件写入 HOLD 保留，不开放实际 POST/DELETE/Exec。真实运行仍走 #167 既有专项申请。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；STEP-20=PARTIAL；P0-28/P0-29=OPEN；G04/G05=OPEN；V1=NO-GO。未合并，不解锁后续17项。

- Reuse First：没有可直接用于该 Hosted 直接工具的既有规范锁；仅新增离线绑定及已存在入口的必要检查，未新增模拟 Engine、通用框架或治理任务。原始证据 `Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_DIRECT_TOOL_LOCK_RESULTS.txt`；Python 3.12.16，exit 0。真实 Runner 工具/传递依赖、source staging、独占写入和 TOCTOU/SQL/CLI/Exec 仍须独立审核及实际授权验证。未操作 Actions/Docker/MySQL/迁移/Grant/Secret/FIFO。64–109 /70–121 h、实际 UNKNOWN、预算 TBD。

## 2026-12-20 — Hosted Runner 输入锁 V2 与源码 payload 绑定候选

2026-12-20 — 在 #174 固定 HEAD `50afd1b6af5515c15af84425c78076c8b7466f34` 上提交 STEP-01/02 Hosted Runner 输入锁 V2 与源码 payload 绑定非激活候选。复用 #174 canonical 锁、既有 consumed pins/marker、工具文件身份核验、#148 source_staging、#157 source_input 目录 FD、#172 HostedAllocationRecipe。V2 固定候选 /usr/bin 下 mount/dockerd/containerd/containerd-shim-runc-v2/runc 五项文件及 reviewed source commit、payload SHA256；拒绝 V1/缺项/路径替换/源 commit 或不可变 bytes 不匹配。mount 与 launch 入口验证同一锁和 payload，启动前及启动后核对传递工具文件身份；source_input 复用原有有界单次 FD 读取和双 pin，核对 recipe/lease/marker，返回 immutable bytes，不写卷、不加载执行源码。43/43 定向离线通过（11新增、32受影响回归）；普通临时合成文件与 mock 运行。未取得实际 Runner 文件、实际 checkout 或加载执行证据；五路径是候选约束而非实际 Runner 调查结论，未证明 daemon 实际选择的子进程、loader/库、镜像、root trust、check-to-exec 原子性、挂载后 payload 和 Python 实际执行身份。仍保留无条件 mutation HOLD；真实可信源码包、Helper/Volume staging、独占 writer/Engine 原子边界、SQL/CLI/Exec 与现场验证须按 #167 同一专项授权。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；STEP-20=PARTIAL；P0-28/P0-29=OPEN；G04/G05=OPEN；V1=NO-GO。未合并，不解锁后续17项。

- Reuse First：实际回读 Reusable INDEX（Blob 6b7fb835f5aaee37946a221ad36ea98d35616f54），未找到可直接复用的这一固定 Hosted 工具布局/源输入的独立验收资产；复用项目原有源码和历史测试，未重写原 staging/FD 实现，未新增模拟 Engine 或治理任务。原始输出 `Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_RUNNER_INPUTS_RESULTS.txt`（Python 3.12.16，exit 0）。未启动 Actions/Docker/MySQL/SQL/CLI/Exec/迁移/Grant/Secret/FIFO。64–109 /70–121 h、实际 UNKNOWN、预算 TBD。

## 2026-12-20 — 专项入口接线：只读输入预检候选

在 #175 固定 HEAD `fae3452778a3f54b36a9f3aa46dd9bab0b8928ca` 上新增未注册内部入口。沿用已消费 lease、marker 和 V2 锁，复用批准目录 FD 的单次源码读取与现有五个文件身份校验；在同一调用范围核对 deadline、出参前文件身份与 marker，不匹配即 HOLD。只返回不可变证据（run/attempt、workflow/execution/source、锁和载荷摘要、工具），不持有执行凭据，不发起实际 runner 探测、启动、挂载、API 请求或加载源码。输出 `NOT_EXECUTED`，不认为锁住了已加载的 Python、实际进程/loader、镜像或执行身份。未改变现有 workflow 或连接运行入口；沿用 #167 申请，真正运行须固定新入口及实际 Runner 探针，经单独独立审核和 Owner 批准。

[定向原始证据](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_SPECIALTY_PREFLIGHT_RESULTS.txt)：7/7，Python 3.12.16，exit 0。首次装载因候选文件尚未拉取完整而失败，见 CJ-LL-123；登记后核对 47 个既有 Python 文件 Git Blob 再复测。源码和测试未为准备错误而改动。未重跑历史测试。保持 P0-26 OPEN、STEP-01/02 PARTIAL_BLOCKED、RUNTIME_AUTHORIZATION HOLD、CI_PASS NOT_ESTABLISHED、G02 BLOCKED、V1 NO-GO。现有工时不扣减。

## 2026-12-20 — Hosted 专项入口调用（未激活候选）

固定 Base `18b3a5f839410d25614b2bae700c45873fc25856`。复用 #130/#136 的运行及一次性授权边界、现有 `authorization.runtime_pins` 与 `verify_run`、#175 V2 锁及 #176 `verify_specialty_inputs`。不复用旧 marker-only 已消费授权。此处新增可调用的内部适配器，不是可 dispatch 的 Workflow。其调用顺序是：可信 supervisor 提供已消费 lease、已审 pins、仅 GET 的 API 读取器、批准的输入目录 FD；按既有规则核对 run/attempt、workflow bytes 和 execution SHA、锁及同一消耗凭证；第一次 run 核对通过才调用 #176；预检后再核对同一 run、marker 和期限，才返回 `NOT_EXECUTED` 的只读输入证据，不作为运行凭证。任何身份漂移、远程 run 终止或证据错误均不返回通过结果。无 API 客户端、无新增权限/Grant、无启动、挂载、写入或 SQL。

[原始 6/6 结果](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_SPECIALTY_ENTRY_RESULTS.txt)，Python 3.12.16、exit 0；49 个既有 Python Blob 与固定 `main` 核对后加载。第一次新测试均停在夹具准备；使用现成 Controller PLAN 身份后只复测这六项。原失败及 CJ-LL-124 保留，没重跑历史测试。审核重点：固定对象、两次 run 观察及中间预检、输出不扩权、旧 workflow 不变、首次和最终证据。真实 Runner 镜像/加载身份、Engine 跨进程独占写入与实际运行仍未验收；复用 #167 专项申请，必须再独立审核固定入口并由 Owner 对单次运行明确批准。

## 2026-12-20 — Hosted 专项工作流消费后接线（未激活，待独立审核）

固定基线 `8707d76375b07f25a2050156389b8d00fcb0125e`，#177 已合并。完成当前三个小步骤：① 审阅专用工作流调用约定和消费授权后同进程调用代码；② 定向离线自检；③ 固定证据及独立审核交接。在已审核 supervisor 内，仅当具备既有 consumed lease、marker、已审 pins、V2 锁及批准 source FD 时，使用不可安装的 [review 描述](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/p026-hosted-specialty-post-consumption.review.yml) 调用 [post_consumption_specialty_step](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/hosted_specialty_workflow_step.py)，再实际调用 #177。作用域仅限两个 GitHub HTTPS GET 路径：固定 Workflow SHA 的文件与同一数字 Run ID。拒绝额外路径、重定向、非 200、超时、超量及无效响应；不提供 token，也不代替既有 GitHub 权限或授权流程。沿用 #130/#136 的只读核验与单次审批边界，不复用旧合成授权。

[完整定向结果](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_SPECIALTY_WORKFLOW_STEP_RESULTS.txt)：Python 3.12.16，7/7，退出 0，51 个现有 Python 输入 Blob 比对；模拟 GitHub HTTP，含真实 #177/#176 函数级只读夹具组合。不重复历史测试，不是 CI 证据。

独立审核范围：固定候选身份、精确 GET/拒绝边界、已有授权和预检是否保持原样、只输出 NOT_EXECUTED、未改活跃 Workflow、7 项证据及调用约定是否如实。审完仍必须补验由哪个固定 supervisor 提供消费后调用和可信 bootstrap；不得将 review 描述原样安装。实际 Runner/Engine、运行授权、写入、数据库及发行门禁不变。保留 #167 的单次专项申请；本批不触发 Actions、操作 Docker 或签发 Grant。工时条件预测不扣减。

## 2026-12-20｜专用 worker 与硬截止候选

- 台账第 1 项：固定 `daf6b7b508170ad5edf10c1b5e68c23fc227a9f0`，新增专用 Linux worker 内的调用入口，先调用现有 authorize / consume，再调用 #178；不接受外来 consumed lease。不提供 CLI、后台启动、安装机制或自动续跑。第 2 项仅补阶段超时边界；Engine 跨进程独占写入和运行时 TOCTOU 仍未验收。第 3 项不在范围。
- 在同一进程从入口计时，30 秒为审阅候选上限。Linux 默认 SIGALRM 负责终止专用试验 worker，不用 Python 回调作为硬停止；检查入口、授权后、消费后、证据返回前的期限。处理器或时钟不满足约束则 HOLD。真实宿主、外部 watchdog、对不可中断内核等待和整个 job 提交的防护不由本候选证明。
- 复用 #136、#174–#178 已有组件。核对 Reusable INDEX（`6b7fb835f5aaee37946a221ad36ea98d35616f54`）及 B4 supervisor 候选；B4 包含不同场景的 Docker/MySQL 执行，不适用于本只读入口。未发布 Reusable 资产。
- [依赖清单](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_SPECIALTY_BOOTSTRAP_DEPENDENCIES.json)：固定 Git Blob 14/14。[准备拒绝](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_SPECIALTY_BOOTSTRAP_INITIAL_RESULTS.txt)属 CJ-LL-119 同根因再次发生，未启动测试；文件分批并核验后执行[最终原始输出](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_SPECIALTY_BOOTSTRAP_RESULTS.txt)：`python3 -I -S -B ./run_hosted_specialty_bootstrap_tests.py`，Python 3.12.16、Linux x86_64，新增 10/10、退出 0，未重跑历史 7 项。真实定时器只在合成子进程中验证；授权、消费和入口调用使用测试替身。
- **开发方自检完成；独立审核待送。** 审核固定源码、定时器所有权/禁用条件、授权链、原始输出及未变更工作流。待真实 Runner 镜像和 Python/模块加载身份、外部整 Job 防护及固定受保护入口核验；安装、激活及单次运行分别审批。保留 P0-26 OPEN、STEP-01/02 PARTIAL_BLOCKED、RUNTIME_AUTHORIZATION HOLD、CI_PASS NOT_ESTABLISHED、R2E HOLD/NOT_ACCEPTED、FIFO NOT_RELEASED、G02 BLOCKED、V1 NO-GO。

## 2026-12-20｜#179 硬截止限定补正

- 初版独立结论：HOLD，固定 HEAD `7531afbbb8022e3d0a1b0ae2e3d5e60bd2ee0f01`，唯一阻塞为 `ITIMER_REAL` 未验证仍受原始 30 秒截止约束。记录 CJ-LL-125。
- 仅修改 bootstrap 计时边界：计时器提前 5 ms 设置以提供采样余量，不延长截止；先读取计时器，再读取单调时钟，按 Linux timeval 1 μs 精度保守计算剩余时间上界。授权后与消费后测得计时器不能证实受原截止约束时，不进入下一阶段。此检查不宣称隔离恶意同进程代码，也不替代外部 Job watchdog。
- [本轮定向原始输出](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_SPECIALTY_DEADLINE_DELTA_RESULTS.txt)；4 个新增离线用例（授权后、消费后、清除或周期计时、精度边界），1 个受影响 Linux 内核终止回归，5/5、退出 0。保留初次准备拒绝、原始 10/10 和 14 个固定依赖；不累计为新的全套 PASS。
- 限定复审待完成。保留原处于 HOLD 的审核结论，不改 GitHub Workflow，不签发授权，不合并或实跑；P0-26 OPEN、G02 BLOCKED、运行 HOLD、V1 NO-GO。

## 2026-12-20｜可信启动约定与外部父进程退出门禁

- P0-26 / STEP-01/02；固定基线 `9878dcb3c444bcc38e59b2d2dc2c289453646bc6`。#179 阶段内计时原样保留。复用 #174–#175 输入锁及 #178–#179 只读调用。对照 Reusable INDEX 与 B4.8A，B4 的发送 IPC、数据库练习及进程模型不适用于此入口；保留其父进程独立计时和迟到不接收原则，不搬套件。
- [启动约定](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/p026-hosted-specialty-post-consumption.review.yml)仅供审核；父进程建立绝对期限，应在启动前计时，只接受及时的零退出，仍不是可发布证据。超时终止由父进程持有的单个进程句柄，并有界回收；无法确认终止也 HOLD。不控管后代、不证明整个 Job 停止、不接受 child 自报时间。
- [新增自检原始输出](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_WORKER_DEADLINE_RESULTS.txt)：5/5、退出 0，Linux x86_64／Python 3.12.16，本地惰性子进程与定向模拟，未运行 #179 历史测试。预检首次文件 GET 的额外参数被接口校验拒绝，未读取或写入；按实际 schema 移除后回读成功，不计作测试失败。
- 真实 Runner 镜像来源、解释器和加载模块的独立身份、受信任的启动者、父进程死亡/进程树控制、私有证据交付与可受审的 Job 级超时仍无验收。不存在真实 pins 时不得填占位值冒充；保持 `STEP-01/02=PARTIAL_BLOCKED`、`P0-26=OPEN`、`CI_PASS=NOT_ESTABLISHED`、`RUNTIME_AUTHORIZATION=HOLD`、`R2E=HOLD/NOT_ACCEPTED`、`FIFO=NOT_RELEASED`、`G02=BLOCKED`、`V1=NO-GO`。草稿独立审核待完成；不改真实工作流或启动 Runner。

## 后续连续开发｜P0-26 固定 worker 启动

2026-12-20｜固定 worker 启动候选：复用 #180 父进程期限和退出门禁。打开并校验解释器 FD，运行固定入口字节，禁止继承环境及 stdin/stderr；真 Runner、stdlib 与模块闭包、可信 pin/安装目录和进程树依然未验收。离线自检保留原 3 PASS/1 FAIL、定向修正 1/1，CLI 仅用于惰性本地夹具。 参见 CJ-LL-126 与同目录原始输出；不触发 Actions，不解除运行门禁。

## 2026-12-20｜持续开发停止点与统一独立审核交接

本轮主线只受理现有 P0。固定 Main `cce88be15738efd921e6521c025d24e278d143fb`，保留 #180 合并后的离线范围、同日 Owner 连续开发授权以及既有安全门禁。只把实际源码、测试和必要同步放进 Draft PR；独立审核延后集中进行，无空 PR。以下状态覆盖本台账同编号的旧开发描述，不覆盖真实验收。

| 台账项 | 本轮状态和复用 | 停止原因及恢复条件 |
|---|---|---|
| 01 P0-26 可信启动/Engine | **PARTIAL**：[#181](https://github.com/ccczzzh/CoupleJudge/pull/181) + 紧随的证据交接草稿。复用 #174–#180；新候选在本地封闭入口，以只读 FD 核验解释器，亲测惰性子进程和私有回执。 | 无可信 Hosted 启动方、固定并可独立核验的 Runtime/stdlib/module、保护环境或整 Job 取消验收。需要分别审固定候选、取得一次性批准。在 Runner Job 自己的 setup 日志中读到镜像属于调度后证据；不把统称 ubuntu-24.04 当作预批准精确身份。 |
| 02 Engine 独占/TOCTOU | **BLOCKED**：复用 #147、#165–#173 的进程内边界和只读观察。 | 缺真实 Engine 侧独占和可验收写入边界；需 01 与单独受控写入授权。 |
| 03 动态分配/授权 | **BLOCKED**：复用 #145、#172、#173 回执规则。 | 待同代真实 Engine、固定授权和实际分配回执。 |
| 04 真实源码制备 | **BLOCKED**：复用 #148/#157/#175 的 staging、payload 和固定读；本轮入口脚本不等于数据库/Volume 源交付。 | 待独立可信安装来源及只读交付路径。 |
| 05 Volume 归属/清理 | **BLOCKED**：#149/#162、B4 继续复用。 | 待真实独立存储身份及清理授权，未知结果禁止重试。 |
| 06 Helper 隔离 | **BLOCKED**：复用 #141–#143/#151。 | 待可信启动、独立 UID/Namespace 及进程存续保证。 |
| 07 凭据生命周期 | **BLOCKED**：复用 #150/#158/B6.3 的离线匿名 FD。 | 待实际 Helper 身份、受控凭据及撤销证明；不创建 Secret。 |
| 08 SQL Session | **BLOCKED**：复用 #152/#159。 | 待可信数据库会话、Revision 与真实隔离目标。 |
| 09 CLI/Exec/Controller | **BLOCKED**：复用 #139/#142–#145/#160–#163。 | 待实际目标和受控执行回执，禁止接通活跃执行入口。 |
| 10 迁移并发回滚；11 H3/双端注销 | **BLOCKED**：复用 #105/#130、R2E 与 B4；#130 既有 [Run Job 样例](https://github.com/ccczzzh/CoupleJudge/actions/runs/50512367362/job/155859284894) 仅说明镜像字段证据形态。 | 待受控运行授权、独立 MySQL 恢复锚点、真实网络和双账号/双端证明；FIFO 保持未释放。 |
| 12–14 P0-27/G03 | **HOLD**：复用 Step05D、#105 和现有双方/重绑测试，不重复实现。 | TODO 明确限制在可信端点建立前不得进入 G03–G05 实施；待 G02 对应前置和本人权限/字段合同。 |
| 15–19 P0-28/G04/G05 | **HOLD**：复用 #131–#133、B4 和测试版告知；#134 备选设计不重复。 | 待相应前置、正式权利合同、隔离恢复授权及 RPO≤24h/RTO≤4h 证据。不得删除、清理或启动保留策略。 |
| 20 P0-29 最小拒绝日志 | **PARTIAL / REUSE**：#164 已合并，其单独记录和定向证据继续复用；不重写或重跑。 | 正式日志出口仍待建立，不把离线事件标成生产日志。 |
| 21 P0-29 日志权限等 | **BLOCKED**：#97 WeChat 过滤、#99 SQL 参数隐藏、既有日志安全测试可复用。 | 未找到第二套 logger 的必要缺口；待授权日志出口、访问、留存及备份保护实证。 |
| 22–23 P0-30 | **BLOCKED**：复用 B4/R2E、Alembic 及现有仅进程语义的 /health；22 与 10/18 有共享前置。 | 待隔离目标、批准的迁移与恢复、正式就绪信号和监控/告警环境。 |
| 24–26 G01、冻结 RC 和发行 | **BLOCKED**：复用 #75/#94、历史双端场景及发行检查。 | 待适用原生运行授权、固定身份、G01–G05 和冻结候选，最后另批生产/发行。P1 仪表板、P2 SIEM 和其他非 P0 跳过。 |

### 定向自检与集中审核

- A 固定 worker 启动：PR #181。保留首次 3 通过 / 1 夹具失败、exit 1；CJ-LL-126 记录 Python 在空传入环境内自行创建 locale 的差异。仅纠正断言，单项 1/1；三项原有效结果不重跑，不把两个结果伪称为同一次全量运行。
- B 私有证据交接：在 #181 固定提交之上，检查及时零退出后是否收到一份有界、与父进程独立预期完全一致的 `NOT_EXECUTED` 帧，拒绝空证据、迟到、写端仍开、超限、额外数据及 Run/版本不匹配。[本轮原始结果](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_WORKER_EVIDENCE_RESULTS.txt) 6/6、退出 0，真实本地父子进程，内部授权入口使用合成夹具；没有真正消费授权，不是现实 Runner 或 CI 验收。
- A → B 堆叠顺序；各 PR 正文记录 Base、HEAD、Tree、Blob 与原始证据。独立审核本批统一留到 Owner 安排，不给出 PASS、不解除草稿。真实启动、Job 级 timeout、进程树隔离和发布能力没有接通；本轮没有任何工作流变更、Actions、Grant、Secret、Docker、数据库、迁移或发布操作。
- 继续维持 CI_PASS=NOT_ESTABLISHED、RUNTIME_AUTHORIZATION=HOLD、P0-26=OPEN、G02=BLOCKED、R2E=HOLD/NOT_ACCEPTED、FIFO=NOT_RELEASED、P0-28/P0-29=OPEN、G04/G05=OPEN、V1=NO-GO。


## 2026-12-21｜Hosted Runner 独立审核 HOLD 与未注册入口整改

- 固定 Main `d1e69dc1a568ee5b3d90ad2d45bae07c7d026724` / Tree `c834cae47b5a913cc71ae1d1f69961b246212d14`。#181/#182 已合入；只继承已审离线源码与原始证据。
- 只读独立审核判定 HOLD；旧 active Workflow Blob `f736148c820f0e1a5af4fd5a5cc3020f7dbb9195` 是合成 Docker 传输，不能运行本专项。
- 完成：在原审阅 YAML 明确五段关口（发起前、Environment 放行前、实际分配后、父子私有回执、独立验收）。当前只读失败关闭，不新增已注册配置。
- 复用：#136 Run/Environment 授权机制、#175 固定 lock、#179 既有授权/消费、#180 时钟、#181 已核验 FD 启动、#182 私有管道。查阅 Reusable INDEX 和源码搜索，未发现能证明实际 Hosted 平台信任或受保护输入交付的适用资产。复用 CJ-LL-123 固定加载依赖、CJ-LL-126 区分启动传参和解释器运行环境，未发现本次新增运行错误。
- 真正停止点：#181 现有 stdin=DEVNULL、env={}，仅显式保留解释器 FD 和输出；#179 仍需来自可信调用方的授权数据、受信 API、私有 marker root 与已批准目录 FD。静态约定不添加模拟授权或拿 argv/环境输送这些数据。待采纳可信供给方式并完成单独审查，再开发最小输入扩展。实际 Environment 配置未核验；真实 Runner 来源、进程树终止/清理、受控远端证据交付同为独立阻塞。
- 恢复：确定独立 Runner 信任方案和权威证据来源，核实实际 Environment 规则，补齐上述接口及清理证据，审核实际入口，再由 Owner 分别批准注册与特定单次运行。缺任何条件继续 HOLD；禁止借旧入口替代。
- 检查：文档与固定源码接口静态对照，未执行代码、旧测试或实机。开发状态 STEP-01/02=PARTIAL_BLOCKED、RUNTIME_AUTHORIZATION=HOLD、G02=BLOCKED、CI_PASS=NOT_ESTABLISHED、V1=NO-GO。

### 私有授权输入离线整改

P0-26 专项私有输入：复用 #179 授权消费、#181 启动和 #182 私有输出。离线父子进程以独立的密封匿名 stdin FD 传递合成授权字节，父端只接收原截止内完全匹配的私有证据。真实授权来源、真实 Runtime/Environment 身份、进程树清理和受控远端交付仍 HOLD。

- 已完成：严格大小、所有权、完整 seals、父子专用 stdin、读取后关闭、继续由原 bootstrap 核验/消费；默认无输入仍为 DEVNULL。不使用 argv/env/文件路径传递授权值。
- 已完成：5 个不同用例分别取得有效本地证据，保留两次非零退出和定向复测。见 [原始输出](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_WORKER_PRIVATE_INPUT_RESULTS.txt) 及 CJ-LL-127/128。未测试真实或已授权 Grant。
- 测试能力边界：系统 Python 3.13.5 支持 seal 常量，初次 PATH Python 3.12.16 缺失。未硬编码常量或做不安全降级；目标 Hosted 安装须固定并另验能力。
- 尚未完成：可信输入的上游来源与目录 FD 的真实交付；权威 Runner/Environment 证据；完整进程树与 parent-death 清理；现场私有证据交付。需先固定运行设施、审批和证据通道才有可验对象。未新增模拟生产信任或误把本地证明扩大到现场。


## 2026-12-21｜父端授权入参检查与远端私有交付停点

- **步骤 1｜离线实现待审。** P0-26 父端离线上游接线：以同一 Run/Attempt、独立 pins 及授权剩余期限做交付前一致性检查，复用 #184 密封输入、#179 真正授权检查及 #182 私有回执。远端私有交付尚无经核实的获准渠道，继续 HOLD。 固定 Base `42d961b63b3e026411dff02a761fe0b4bdefd04d`；仅对已交给父端的 bytes 做拒绝式一致性检查；不发现、签发或获取授权，不替代子进程真正核验与一次性消费。 [6 项新增定向测试原始证据](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_WORKER_ADMISSION_RESULTS.txt)（被调用 Worker 使用合成替代，不重跑 #184 测试）。复用 CJ-LL-123/127 的固定依赖与解释器选择；测试无新失败。
- **步骤 2｜BLOCKED，不新建空 PR。** #182 只解决同机私有传输；没有已获准且已核实的远端接收者、目的地及访问控制。公开仓库日志、PR 评论和 Actions artifacts 不合格；[GitHub 说明](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts)显示仓库读取者可下载 artifacts。未发送、配置或上传任何材料。恢复条件：Owner 指定并批准目的地及人员，独立只读核验访问边界、最小字段、保留/删除规则，再以合成证据做最小接线。
- **并行只读核对。** 旧传输和拟议专项 Environment 的实际审批规则不可从当前 GitHub 接口核实，不认定为已配置。真实受信来源、运行器身份、整棵进程树收口及实际运行仍 HOLD。未新增或修改已注册 Workflow。

## 2026-12-22｜Hosted Runner 五项前置条件核验（公开状态摘要；候选待独立审核）

- 固定 Main `9250a70c0239f966d198873f49d3fcf899b7adb9`，Tree `b224abd44530195e33e05760266f320b4784ecde`。#185 已由独立审核解除唯一 Git 对象身份 HOLD，并经 Owner 批准正常合并；合并后 8/8 Blob 与固定 HEAD `8654321d6d77a551fba570621a08f76a8d6da8c6` 一致，另两项既有 Main 文档提交保留；三个注册 Workflow Blob 未改变、该合并 SHA Actions Runs=0。6/6 定向测试与 18/18 依赖身份仅复用，未重跑。
- 本轮 P0-26 / STEP-01/02 属现有任务，不新增 P0；查阅 Main、既有审阅约定、授权/启动/退出/回执源码及 Reusable INDEX（Blob `6b7fb835f5aaee37946a221ad36ea98d35616f54`），无能直接提供实际 Hosted 环境信任和远端私有交付证明的独立工具。复用原 #130/#136、#174–#185；不创建第二套 Mock。CJ-LL-123/125/126/127/128 历史证据与边界继续有效。
- **01／PARTIAL — Environment 实际配置。** 初次只读 API 不支持 Environment 端点；后通过已登录的 GitHub repository Settings → Environments 只读核验。旧合成传输 Environment 存在且设置了保护规则；实际专项授权源码要求的 `p026-hosted-mysql-review` 未建立（本次列表仅有旧 Environment）。旧保护不能替代新环境。具体管理配置回读与证据仅交付 Owner，不在公开仓库复制。恢复条件：Owner 明确批准创建专项 Environment、复用 #136 的单 Owner 审批模型、限制 main、禁止管理员绕过；重新只读核验最终配置及同一具体 Run 的 pending/approval 证据。此处不创建或修改 Environment、工作流、Secret 或权限。
- **02／BLOCKED — Runner 和安装身份。** 复用 #174/#175 输入锁、#176 预检、#181 解释器 FD 固定。现有已接受 [历史 transport Run](https://github.com/ccczzzh/CoupleJudge/actions/runs/50512367362) 是旧范围，不是本次专项的已分配 Runner。GitHub [Environment 规则](https://docs.github.com/en/actions/concepts/workflows-and-actions/deployment-environments)须先放行再分配 Runner；[Runner 镜像说明](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners)指出准确映像工具信息在 Job Setup 日志。仅 ubuntu-24.04 标签或历史映像不能作为本次实际身份。恢复：另审分配后、任何授权消费/操作前的可信来源与独立固定清单，包括映像、解释器、入口、stdlib/实际 imports、包来源、immutable source；不填假 pins，不以分配后自报替代预批准证明，不启动 Job。
- **03／BLOCKED — 完整进程树。** 实际 #179/#180 保留原 30 秒期限及直接子进程有界终止；#181 明确子进程不得派生后代，但并没有内核级保证。不能将直接 Popen kill/wait 或平台 Job timeout 当整树证明。仅作为待审技术方向：非特权、独占且不可逃逸的 Linux 进程约束，结合内核 [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html) 或可证明无后代的受控启动机制、外部 watchdog/父死亡后终止与有界回收；须先确认真实 Runner 的可用能力、权限、进程归属及目标路径，再固定最小实现与失败/清理证据。未在 Dot 云电脑模拟为 Hosted 验收、未操作 cgroup 或真实进程。
- **04／BLOCKED — 可信授权与远端私有证据。** #179 授权仍校验固定 Run/Attempt、独立 review、Owner 摘要回执及 approval、期限并消费一次；#184/#185 已完成被提供的原始 bytes 的输入传输/一致性检查，#182 私有管道只在同机。没有可信上游供给部署或经批准的远端接收者、目的地、访问控制、最小字段及保留清理要求。Public 仓库不得用明文日志、公开评论/公开 artifacts 交付限阅数据（[GitHub artifact 可访问性](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts)）；没有发送材料或创建凭据。恢复：Owner 批准具体私有渠道与接收者，独立核验访问/留存，合成最小回执测试，随后另审真实供给与交付。
- **05／BLOCKED — 实际入口。** 复用 #177–#185 的非激活链与现有 review YAML，保持 `registered=false`。三份已注册 Workflow 均未变化，旧 transport 不得作为专项；专项保护环境仍缺，真实可信输入/安装、身份、清理和交付尚未建立。待 01–04 前置满足后固定最小实际入口，独立审核后由 Owner 分别批准注册/激活及具体单次尝试；禁止自动创建无保护环境、真实 Grant、Runner 或触发 Actions。
- 本轮仅新获得 Environment 只读状态及上述五项的停止/恢复条件，集中在既有台账和中央摘要创建一份文档候选，不为阻塞项创建空 PR，不复制限阅配置或私有证据，不改运行源码、Workflow、保护规则或 Main；无新测试/无有效历史测试重跑。RUNTIME_AUTHORIZATION=HOLD、STEP-01/02=PARTIAL_BLOCKED、P0-26=OPEN、R2E=HOLD/NOT_ACCEPTED、FIFO=NOT_RELEASED、G02=BLOCKED、CI_PASS=NOT_ESTABLISHED、G04/G05=OPEN、V1=NO-GO。条件工时预测不变，实际 UNKNOWN、预算 TBD。


## 2026-12-22｜专项 Environment 限定通过与实际 Runner 身份恢复条件（公开状态摘要）

- 01：2026-12-22 20:31 UTC Owner 转交独立限定复审结论 `PASS_SCOPED`。专项 Environment 已建立，保存后设置的主开发实际回读证据由独立审核员交叉核对通过，原 #186 历史文档审核继续有效；不宣称审核员亲自登录设置页。仅解除本项配置及证据 HOLD。私有原始材料及管理设置详情不复制到本公开仓库。
- 02：`BLOCKED_REAL_ASSIGNMENT`。在固定 Main `cc4fb0abc39f2c3e2674454d0e9e7e6fd67e34de` 上复核 #174/#175 工具与 source payload 锁、#176 `verify_specialty_inputs`、#181 `run_pinned_worker`、#185 `evaluate_bound_input`；Reuse First：现有代码可复用，但只校验已给定的期望值及本地输入，不建立真实运行设施的信任来源。Reusable INDEX 未发现可直接证明实际 Hosted Runner 身份的成熟资产。CJ-LL-123/125–128 继续适用，无新测试失败或历史重跑。
- 平台边界：[GitHub-hosted runners](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners) 将实际映像工具说明绑定 Job Setup 日志；[OIDC claims](https://docs.github.com/en/actions/reference/security/oidc) 可证明平台签发的 repository/workflow/run/attempt/environment 与 runner 类别等身份，但不包含精确 VM 映像摘要、解释器或实际加载依赖的指纹，不能用 OIDC 或 ImageVersion 自报代替它们。标准免费 runner 标签不是固定映像承诺；另一 Job 或下一次 Run 的观测不能证明目标 Job 身份。
- 最小待审方案：在同一获准专项 Job 的分配后、读取任何真实授权或启动 Worker 之前建立只读预操作核验合同。可信外部审核侧从 GitHub API/Job Setup 取得与固定 workflow、execution、Run/Attempt、Job 一致的映像报告；以独立可验证的可信发布来源匹配解释器、入口、stdlib/实际模块及原生加载依赖的预期完整清单（包括安装来源和不可变源码 tree）；现场观察不得反过来成为自身期望值。现有 #174–176/#181/#185 只消费已经独立建立的可信 pins。必须证明后续执行仍属于同一 Job 和不可变安装，无法获得权威映像身份或完整独立 digest 则停止；历史 Job 不可补证。GitHub 平台日志报告与密码学映像证明必须区分，现阶段没有证据支持后者，也未批准以前者替代现有验收标准。先由独立审核判断该证据链是否满足现行信任要求以及同一 Job 的有界停点是否可实现；不满足则保留 HOLD 并另审可固定映像的可信执行设施。禁止为了继续运行放宽要求、填假 pins 或增设重复 Mock。
- 03–05：仍缺实际不可逃逸进程树/父死亡约束与有界清理、可信真实授权来源和远端限阅证据交付，以及固定专项入口；既有组件继续复用。当前没有可验证的实际 Runner/安装对象，不能完成运行身份验收，不启动 Job，不改变现有 workflow 或注册新入口。待方案独立通过并取得明确的单次受控验证授权后才进行实物核验；没有权限即停。本轮只更新既有管理记录，未提交运行代码、未运行测试、未触发 Actions、未签发 Grant / Secret、未操作 Docker/MySQL。
- `STEP-01/02=PARTIAL_BLOCKED`、`P0-26=OPEN`、`RUNTIME_AUTHORIZATION=HOLD`、`R2E=HOLD/NOT_ACCEPTED`、`FIFO=NOT_RELEASED`、`G02=BLOCKED`、`CI_PASS=NOT_ESTABLISHED`、`P0-28/P0-29=OPEN`、`G04/G05=OPEN`、`V1=NO-GO` 不变；真实工时无新增实测，64–109 / 70–121 h 条件估算保持，实际 UNKNOWN，预算 TBD。


### 2026-12-22 20:41 UTC｜#187 限定 HOLD 整改：同一 Job 身份核验与闭环合同（仅待审规范，不是运行实现）

Owner 转交独立审核：原固定 HEAD `63450cf8c3d3fd6c4e712b38aa420981eb2ce2d0` 的 Git 身份、三份文档差异、Environment 限定 PASS_SCOPED 登记与复用边界均通过；HOLD 仅针对外部核验、返回同一 Job 及安装不变性的闭环。以下补充沿用既有专项审阅约定、#136 单账号独立会话审批、#179 `authorize/consume_verified`、#181 固定 FD 解释器启动、#182 私有回执及 #185 父端一致性校验；不改既有授权 JSON、审批时序、一次性消费或源码。

**A. 初始信任与停点。** 另行审核并批准实际入口后，仍须通过受保护 Environment、#136 原 pending-Run Grant/审批及同一 Run Attempt=1 约束；Environment 放行只允许进入专项只读预操作停点，不自动允许消费 Grant 或启动 Worker。必须有已经独立审核的可信 supervisor/只读安装与获取平台身份的方式；其可信性不能由它自身自报建立。固定上下文包含 repository ID、workflow path/SHA/Blob、execution ref/SHA、source SHA/Tree、Environment ID、Run ID、Attempt、Job ID 与独立生成的一次性 challenge，绑定该次待消费 Grant 的非秘密 receipt ID/hash、原审阅 ID/hash，绝不输出原 Grant/nonce。Job ID 由独立平台 API 核验，不能仅信任 runner 环境变量。其他 Run、Attempt 或 Job 一律拒绝；不复用历史采样。进入停点后不运行任何业务/Engine/SQL/迁移，不启动 Worker，不读取或消费真实 Grant 内容，不向未获准渠道交付材料。

**B. 观测及独立核验。** Supervisor 在不启动业务或受审 Worker 的前提下采集有界 canonical manifest；每项记录独立路径、类型、大小、SHA-256、来源及必要文件身份（目录/挂载与 inode），包括平台映像身份报告、解释器、动态加载器/原生共享库、入口、stdlib、所有可达项目模块/第三方包、实际 import 解析范围、源码 Tree/payload、dependency-lock、immutable installation ID。禁止未登记文件、动态下载、可变 import 路径、路径逃逸和未知加载来源。独立审核员通过单独的授权会话直接读取 GitHub Run/Attempt/Job/Workflow 身份、同次 Job 的平台 Setup 证据及独立发布来源的预期哈希/完整清单；再与该 manifest 比对。观测值不可作为自己的预期值。OIDC/平台日志不是 VM 精确映像或安装内容的密码学证明；若平台不在等待期间提供所需权威证明、可信发布来源没有完整预期值或不能独立确认安装，直接 HOLD，不等待 Job 结束再倒认此前已获批。此合同不以平台日志替代尚未满足的映像证明标准。

**C. 回传同一 Job（候选合同，不声称通道已实现）。** 仅在 Owner 另批指定的私有证据目的地、审阅身份、访问控制和最小权限后，沿用 GitHub 固定对象/独立会话回读机制：候选是现有私有证据仓库的本次限制访问入口。只允许受审 supervisor 通过批准的仅证据通道提交上述有界 manifest，外部审核员独立取得固定 bytes/commit、计算 SHA-256 后交叉核验并提交一次不可变的审阅回执，Owner 按 #136 认可该独立会话结论；禁止公开仓库评论、Actions 日志/artifacts、普通工作区、任意 callback 或未审批目的地。回执至少包含合同版本/限定用途、明确 PASS 或 HOLD、独立审核身份与审阅记录 ID、Owner 确认记录 ID、完整 A 项上下文、manifest SHA-256、独立期望清单 SHA-256、immutable installation ID、签发时刻、绝对到期时刻及上述 Grant receipt/hash；封装采用已有 canonical/digest 和固定 Git 对象身份校验思想，不将摘要本身当授权。可信 supervisor 只从事先独立批准的固定私有仓库/API 身份与固定审阅/确认记录取得回执，并通过平台权威作者、未编辑审阅记录、完整固定对象和摘要回读校验 #136 的单账号独立会话约束；唯一完整 PASS 且所有字段与本 Job 内存保留的挑战、原始 manifest、预期清单和安装身份逐项一致才准继续。缺字段、非 PASS、追加或替换回执、过期、重放、跨 Job、重复消费、审核人与目的地权限不符、API 不可用/身份不可确认均 terminal HOLD。回执是分配后的附加只读身份门禁，不替代 #179 原 Grant，不重签或修改已绑定 pending Environment 的 Grant，不重新请求 Environment 审批。产品仓库的默认 Job token 不应被假定可访问另一私有仓库；本次私有仓库仅获准保存此前 Environment 证据，现场双向交付权限/真实可信凭据仍未建立，不能直接投用。未能在现有安全边界内证明该通道及 reviewer/Owner 可完成及时响应前，保持 `UNIMPLEMENTED_BLOCKING`；本次不创建 Secret、仓库权限或新服务。

**D. 不变性与执行前核验。** 具体实现另审，必须由可信外层 supervisor 在采集前建立独占、只读、对 worker 及其他非可信进程不可写/不可替换的安装与 mount namespace；绑定目录 FD、挂载身份、设备/inode、不可变内容及来源，锁定解释器、入口、stdlib/source、动态库和全部允许解析的模块。单纯 chmod、检查前后两次哈希、同一 PID 或 #181 解释器 FD 均不证明整套安装不可变；若其他有权写入/重新挂载主体无法排除，则 HOLD。等待回执期间只能保留同一固定安装和 supervisor，禁止重新 checkout、安装包、变更 PATH/sys.path/动态加载器、重开不可信目录或重新生成 pins。收到回执后立即复核平台同 Job、原 deadline、原 challenge、挂载/目录身份、全部固定字节与已审核预期清单；复用 #181 在已核验 FD 上启动固定入口，以已审核的隔离解释器参数、固定导入根、只读依赖闭包执行，保证实际解析/加载只能来自该闭包。可信外层启动与首次加载前的约束本身也必须经过审核，不允许先加载任意模块再补验证。既有 #179 入口开始授权核验及消费前必须证明该门禁已经通过、实际加载身份与原固定对象一致，并持续约束至最终退出/回执及有界清理；#182 的本地回执仍以既有私有管道校验，不能替代外部回传。安装漂移、懒加载来自未知路径、身份变化或进程边界不可证明，立即失败关闭，不启动或继续 Worker、不消费未消费 Grant、不撤销已消费 marker、不接受成功证据，不重试。

**E. 时间和恢复合同。** 同一 Job 只能一次（Attempt=1），分配后 supervisor 启动即设定不可延长绝对单调 deadline；须在原拟议 2 分钟 Job backstop 内为采集、外部核验/Owner 确认、回执、安全启动、原有 30 秒 Worker 截止与完整清理预留经审核的时间（#185 原 900 秒 Grant 剩余期限要求持续成立）。任何等待/轮询或网络读取均受同一原 deadline 控制，平台 timeout 仅兜底，不等于进程树终止。若外部审核无法在分配后的原预算内完成、平台日志只在 Job 结束后可读、现场交付权限未具备、或不能证明全程不可变安装和完整清理，终止此次候选路径，保留 HOLD；禁止重启、刷新期限、换 Job 或自动重试来补证。此方案只是最小可审验收合同，未证明真实 GitHub 平台有这些能力。不得以文档通过代替真实执行闭环；本轮只要求限定复审上述三项合同，真正实现/注册/实际只读 Run 必须分别另审另批，若实际设施不满足要求则另行评估可固定映像的可信执行方案。原运行及发行门禁原样维持，无新增测试或运行实现。


## 2026-12-22｜P0-26 私有交付三步核验（公开状态摘要，候选待审）

基线 `772dd7d25be8be9c36cc62d269e7dacbdcd4630f`，#187 合同设计已独立 PASS_SCOPED 并按 Owner 固定版本授权合并，实际运行未解锁。复用 #136 独立会话/Owner 审批、#179 固定授权验证、#182 本地私有回执、#184/185 父子输入与 #187 A–E 合同。无可直接复用的真实跨仓库现场授权通道，不新造 Mock；没有新增测试失败。

1. **已完成可做部分／ACL_PENDING**：既有私有证据目的地经实际 API 与浏览器回读为 Private；已有配置审核证据可由 Owner 授权连接读取，证明人工交付可行，不证明 Runner 有权读写。完整协作者及受信应用权限的独立管理页核验需要重新认证，连接器无管理端点权限；未修改访问控制、未新增协作者、未查看或创建凭据。该个人私有仓库当前不具备可依赖的受保护分支证明，固定 SHA 能检测内容替换，不能证明不可删除或长期保留。真实现场证据使用范围、ACL、接收方和保留期仍须独立核验与 Owner 单独批准；限阅事实及原始设置不公开。
2. **候选已筛选／CREDENTIAL_AND_CHANNEL_HOLD**：[GitHub 官方跨仓库认证](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/making-authenticated-api-requests-with-a-github-app-in-a-github-actions-workflow) 明确默认 Job token 仅服务于所在仓库；产品仓库为 Public，不向其中的日志、artifacts、评论或代码输送限阅数据。优选不增加仓库或业务框架，在原私有目的地内复用 Issue/非编辑回执模式作仅证据交换候选（不得改变已固定的证据验收合同）：发行时另审仅授权该私有仓库的独立 GitHub App 安装 token，`Issues:write` 用于受限采集清单、`Issues:read` 用于固定审阅回执，最低 `Metadata:read`；不授产品仓权限、历史证据文件 Contents 写/读、Actions、Administration、Secrets 或其它权限，不将 Owner 身份 PAT 交给 Worker（可冒用 Owner 审批）。[Issue API](https://docs.github.com/en/rest/issues/issues)、[comment API](https://docs.github.com/en/rest/issues/comments) 支持该权限分类，但 Issues 写权限是仓库级而非一个 Issue 的追加专用权限，能改变/删除记录；因此身份不同的可信签发方、固定 ID/内容摘要/时间/未编辑记录校验、受控保留与 #187 的固定 bytes/Commit 证据证明仍须独立批准，否则拒绝以此替代正式证据。仅使用最小脱敏且有界的 manifest，不上传任何 Grant、原始用户数据或凭据。App 身份不能签发 Owner/AI 审核回执，外部独立审核会话及 Owner 以已批准身份分别确认；实际通道需保证接收者从固定来源核对记录与完整内容。若无法在现有私有仓库做到可信保留及隔离，保持 HOLD，不开通更宽权限。
3. **平台与时间可行性核验完成／SAME_JOB_BLOCKED**：[App 安装令牌](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app) 可以限制仓库及权限，通常一小时过期，仍必须在受信任外部签发/控制端生成、仅向已建立信任的 supervisor 交付，及时撤销（[官方 revoke](https://docs.github.com/en/rest/apps/installations#revoke-an-installation-access-token)）；不将长效 App 私钥或 Owner token 放在未验证 Runner、普通环境或公开日志中。[无私钥的 GitHub App OIDC 联合身份](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/workload-federation-in-github-apps) 属公开预览且仅组织拥有的私有 App 适用，现有个人账户不能直接使用；不为绕开限制创建组织、升级付费或引入额外服务。若不能建立受信签发与交付，候选通道停止。#187 的 120 秒 Job 后备上限需涵盖采集/外部核验/Owner 确认/回执以及 30 秒 Worker 原上限和有界清理；保守预留 Worker 原 30 秒后，自同一 Job 原始绝对截止计时起，所有非 Worker 时间（包括 supervisor 启动、证据采集、外部独立审核、Owner 确认、回执传递与验证、Grant 核验及消费前预检、安全启动、完整进程树及资源清理）合计必须少于 90 秒；#179 实际 Worker 内的正式授权核验与一次性消费仍计入其原 30 秒上限，绝不因外部预检另获时间。不得因任何阶段结束较快而重新分配预留、启动独立计时或延长原 Job deadline；任一阶段逾期或剩余时间不足以覆盖后续安全启动/执行/清理即安全终止、维持 HOLD、不重试。实际审核响应与平台同 Job 运行中的 Setup 证据可取性尚无有界证明；[平台日志文档](https://docs.github.com/en/actions/how-tos/monitor-workflows/use-workflow-run-logs) 不承诺运行中完整日志或响应 SLA。没有真实凭据、可信 supervisor 和可行时间窗，不能执行受控现场验收。不得自动重试/换 Job 或延长时限，不得以历史 Run 或模拟往返替代。
- 恢复条件：先由 Owner 重新验证只读 ACL/实际应用权限并指定接收者、保留期与私有现场通道审批；独立审核接受具体最小许可与固定记录方式，并确认受信签发、原时限与可信安装；只有取得专项权限与正式入口/单次运行授权才实地验证。上述三步仅完成可做的权限观察、方案筛选与预算核对；所有无法证明的能力保持 BLOCKED。仅更新既有台账，不涉及运行源码、Workflow、真实 Grant、Secret、App 安装、权限变更、Docker/MySQL 或 Actions，不重复测试。P0-26 OPEN、RUNTIME_AUTHORIZATION HOLD、G02 BLOCKED、CI_PASS NOT_ESTABLISHED、V1 NO-GO；R2E、FIFO、G04/G05 等门禁与条件工时预测不变。


## 2026-12-23 13:03 UTC｜P0-26 专用证据交付 App 配置独立复审 PASS_SCOPED（公开状态摘要）

- Owner 转交独立审核最终结论：原八份固定私有证据均已读取，六张原始 JPG 已解码并逐张目视核对保存后管理实录，六张 JPG 加一份实录的原始字节 SHA-256 与清单 7/7 MATCH；配置及证据完整性范围 PASS_SCOPED。此前审核端受限未完成视觉/哈希检查的 HOLD 保留为历史，不认作配置错误；本次仅解除该证据范围 HOLD。真实配置结论依据原始保存后回读，而非独立审核人实时访问管理页。精确 App/Installation 标识、固定证据对象、页面及哈希清单均保留在 Owner 已批准的私有证据渠道，不复制至 Public。
- 复用 #136、#187/#188 的最小权限和回执合同、既有八份原件；没有重新制作、上传或重复运行历史测试。专用 App 已审配置不等于可信外部签发、可撤销真实令牌交付、访问控制和保留/回执不可替换验收；未签发实际凭据。由于未建立实际同 Job 独立 Runner/安装身份、实际加载模块闭包及原 120 秒绝对 deadline 内不足 90 秒的全部非 Worker 往返与清理证据，真实交付继续 BLOCKED，不开发第二套 Mock。
- 下一步只做 #187/#188 既定现场可行性核验，优先复用 #130/#174–185，任何真实启动、入口注册、凭据、Grant、专项运行均须适用独立审核及 Owner 另批。此轮仅登记，保留 STEP-01/02=PARTIAL_BLOCKED、P0-26=OPEN、RUNTIME_AUTHORIZATION=HOLD、G02=BLOCKED、CI_PASS=NOT_ESTABLISHED、R2E=HOLD/NOT_ACCEPTED、FIFO=NOT_RELEASED、P0-28/P0-29=OPEN、G04/G05=OPEN、V1=NO-GO；无新增运行实测或工时扣减，实际 UNKNOWN，预算 TBD。


## 2026-12-23｜P0-26 STEP-01 Hosted Runner 实际平台可行性只读核验（不运行）

基线 `6147b330e477658731b9d76e086e92d7f0b476ac`（#189 已按 Owner 固定版本授权合入，Tree `95d20e9a8cf1d75146bea7fdb44f98e7933569b6`）。复用 #130/#136、#174–185、#187/#188 已有真实传输历史、启动/输入/回执设计及原 120 秒 Job deadline／保留 30 秒 Worker、不足 90 秒全部非 Worker 的合同；#189 App 配置及证据审核通过仅限配置。Reusable INDEX 同前固定 Blob `6b7fb835f5aaee37946a221ad36ea98d35616f54`，未发现可直接建立真实 Hosted 平台身份及同 Job 有界外部回执的新现成资产。无实现变化，无历史测试重跑。

1. **历史平台证据可复用，活动身份仍 BLOCKED。** GitHub 只读回读完成的 [Run 50512367362 / Job 155859284894](https://github.com/ccczzzh/CoupleJudge/actions/runs/50512367362/job/155859284894)，Attempt=1、Workflow ID 460512141，Step 1 为 Set up job；整 Job 日志取得历史 Ubuntu 24.04.5 LTS、`ubuntu-24.04`、版本 `20261129.29.1` 与 [image release](https://github.com/actions/runner-images/releases/tag/ubuntu24%2F20261129.29)。仅证明旧合成传输 Job 已结束后的平台历史记录，不固定未来 Job、解释器/实际模块或独占安装。对相同已结束 Job 的 `GET /repos/ccczzzh/CoupleJudge/actions/jobs/155859284894/steps/1/logs` 只读尝试，连接器本地不支持该 URL（HTTP 400），公共浏览检索工具也不能读取；不归咎 GitHub 平台 404，也不反复重试。GitHub [官方 workflow jobs API](https://docs.github.com/en/rest/actions/workflow-jobs#download-step-logs-for-a-workflow-run-job) 描述步级及整 Job 下载，公开资源可匿名读，不必扩大证据 App 权限；[Hosted runner 日志说明](https://docs.github.com/en/actions/how-tos/monitor-workflows/use-workflow-run-logs) 使用 Setup step 报告所选镜像，未承诺活动 Job 所需证据的可取性和时限。查当前本仓 in_progress Run=0，无同 Job 现场验证对象。本轮 `ACTIVE_JOB_SETUP_EVIDENCE=NOT_ESTABLISHED`，不能将历史值作未来运行 pin。
2. **OIDC 只支持上下文绑定，不能替代受信测量。** GitHub [OIDC discovery](https://token.actions.githubusercontent.com/.well-known/openid-configuration) 公布 `repository_id`、`run_id`、`run_attempt`、`workflow_sha`、`check_run_id`、`runner_environment` 等 claims；[OIDC 文档](https://docs.github.com/en/actions/reference/security/oidc) 解释 runner_environment 分类，未提供实际 VM 镜像摘要、解释器、已安装及实际加载模块闭包。不可据此解除 #187 B/D 或证明受信 supervisor。无运行 token 请求、无延长原 deadline；实际外部独立审核及 Owner 响应、回执传输与验证、安全启动和完整清理共用不足 90 秒预算，尚无有界实测或保证。`SAME_JOB_BOUND=NOT_ESTABLISHED`。
3. **可信凭据供给仍 BLOCKED。** 复核 [GitHub App workload federation 约束](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/creating-a-workload-federation-policy-for-a-github-app)：无私钥联合身份仅适用于组织拥有的私有 App，当前项目 Owner 为个人用户；不得以新组织、付费升级或宽权限替代；[短期 installation token](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/generating-an-installation-access-token-for-a-github-app) 仍需真实受信外部签发和安全、及时交付及撤销，不证明接收主体可信，亦不能充当独立审核回执。未创建 Private Key、Token、Secret、Grant；不把 Owner PAT、长期 App 私钥或限阅数据交付给未验证 Runner/公开日志。`TRUSTED_ISSUER_AND_DELIVERY=NOT_ESTABLISHED`。
4. **止损与分支选择（只读筛选，不是实施授权）。** 标准 Hosted 路径没有可核实的活动 Job 镜像权威测量/有界现场往返证明；不能认定平台永久不可能，也不以再次模拟替代。若继续该路径，只在 Owner 另批、独立审核的单次无秘密/无业务/无 Docker/MySQL 的真实预操作探测中，尝试从外部获得同一 Run/Attempt/Job Setup 身份和时间戳，明确原绝对截止内取得或 fail-closed，不重试/延期；即使取得也不等于完整画像、安装不变性、正式回执或运行通过。GitHub [固定版本 custom images](https://docs.github.com/en/actions/how-tos/manage-runners/larger-runners/use-custom-images) 依赖 [组织/企业较大型 Runner](https://docs.github.com/en/actions/how-tos/manage-runners/larger-runners/manage-larger-runners)，本轮排除未经批准的付费/组织方案。[GitHub 安全建议](https://docs.github.com/en/actions/reference/security/secure-use) 不建议在 Public 仓使用常驻 self-hosted runner。零新增云费用的备选方向：Owner 既有硬件上的专用一次性隔离 Linux VM（不注册公共仓自托管 Runner、不接触原 Docker/受保护卷）；先只读核对系统、硬件及受保护资源限制。[Hyper-V 平台要求](https://learn.microsoft.com/windows-server/virtualization/hyper-v/system-requirements-for-hyper-v-on-windows)、[Ubuntu 原始镜像签名校验](https://documentation.ubuntu.com/security/software-integrity/image-verification/) 可支持前置候选评估，但实际宿主可信、固定不可变安装、网络隔离、独占 Engine、清理及离线回执核验仍须独立设计和实测，不能直接转用旧授权。当前仅连接服务列出云电脑，未连接 Owner Windows，主机版本/虚拟化/资源未知；不得开启功能、重启或创建 VM。由 Owner 决定是否另行开展受控探测或本机固定镜像候选的只读硬件与隔离预检。未满足则 HOLD，不启动任何实际操作。

仅登记平台观察与恢复条件；无新代码、无工作流修改/注册、无实际授权或运行，无新增测试或工时量化依据。`STEP-01/02=PARTIAL_BLOCKED`、`P0-26=OPEN`、`RUNTIME_AUTHORIZATION=HOLD`、`G02=BLOCKED`、`CI_PASS=NOT_ESTABLISHED`、`R2E=HOLD/NOT_ACCEPTED`、`FIFO=NOT_RELEASED`、`P0-28/P0-29=OPEN`、`G04/G05=OPEN`、`V1=NO-GO`；64–109 / 70–121 h 条件预测不变，实际 UNKNOWN、预算 TBD。


## 2026-12-23｜P0-26/G02 独立 MySQL 执行环境切换候选：AWS Free Plan EC2（未实施）

基线 `dac8a2e6eaaab3f5cd614d9b7649597ea4259021`（合入 #190，Tree `527b37b4654d78a13cb9c42bea118931897358f5`）。Owner 请求更简单且独立的真实 MySQL 环境。优先已有 #105 候选 0009/0010 及迁移安全入口、#130/#136 一次性受控执行、#139/#165–185 已有 Engine/Helper/SQL/CLI/Exec 接线候选、#133 P0-28 恢复合同与 B4；#134 仅作为等效验证设计候选（未获审核及合并），不照搬其 GCP 资源和费率。不新增 P0、第二套 Mock 或业务代码。

**只读事实（Owner 页面/命令观察，不冒称独立实时回读）：** Windows `docker context ls` 仅 default、desktop-linux 两连接配置；Owner 对已运行 Engine 执行两个 context 的 `docker info --format`，Engine ID 完全相同、名称 docker-desktop、Linux。没有第二个已证实的独立 Engine；不得将不同管道名当隔离。宿主 OS 报告 Windows 10 Home、64-bit、HyperVisorPresent=True，`Get-VM` 未发现，RAM 约16 GB；[Microsoft 文档](https://learn.microsoft.com/windows-server/virtualization/hyper-v/get-started/install-hyper-v) 明确 Home 不支持完整 Hyper-V role，不关闭虚拟化、不重启。Owner 报告 Oracle 免费注册网络错误；[Oracle Always Free HeatWave](https://docs.oracle.com/en-us/iaas/mysql-database/doc/features-mysql-heatwave-service.html) 单实例、浮动版本、一天备份且无按需备份，不能直接覆盖独立源/恢复；[Aiven 免费 MySQL](https://aiven.io/free-mysql-database-retired) 已退役。Owner 成功注册 AWS，页面显示 Free Plan 不收费、$100 credit、0 项 Free Tier offers 使用、到期 2027-06-23、项目区域 Europe (London) `eu-west-2`；EC2 Instance types 页面显示 `t3.small` eligible=true、2 vCPU、2 GiB、x86_64、Linux 标价 $0.0236/h。未核实实际容量、实例配额、账单明细、所有服务用量或 AMI；账户、项目标识及截图只在 Owner 私有渠道，不复制至 Public。

**最小候选与恢复顺序（仅设计，不授权创建）：**
1. 仅现有 Free Plan 项目、London、合成数据；使用两台专用 `t3.small` x86_64 Linux EC2（先源、仅当独立恢复阶段需要且单次批准后创建第二台）；各 20 GiB 加密 gp3 默认性能，固定 VPC/子网/安全组、各自实例/卷/数据库标识，禁止共享数据卷及挂载 Windows/原 Docker、既有用户数据或备份。资源标识与可用性尚未分配；不预承诺 2 GiB 内存足以完成真实并发，资源不足或 CPU 限流影响断言即 HOLD，不擅自调大实例。仅选择 Free Plan eligible 规格/AMI/卷。[EC2 免费可选资源](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-free-tier-usage.html)。
2. 采用官方 Canonical Ubuntu 24.04 LTS amd64（固定地区 AMI ID、Owner 及版本/源，参考 [Canonical AMI 来源](https://documentation.ubuntu.com/aws/en/latest/aws-how-to/instances/find-ubuntu-images/)；具体 ID 未读、不使用浮动 latest 作为 pin）；固定合成验证所需 MySQL 8.0.46 镜像架构、manifest/实际 digest 与工具链，原 #105/0009/0010 版本和约束不降级。8.0.46 为 [MySQL 8.0 EOL](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/) 历史兼容验证版本，仅隔离合成演练，不作为 V1 生产安全版本批准；正式版本及迁移兼容需适用现有发布门禁单独核验，不偷偷更换固定版本。利用 [EC2 签名实例身份文档](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/verify-iid.html) 与 Owner 独立控制面实际回读交叉绑定 AMI、账户/region/instance/启动代际、卷/网络；签名是实例属性来源证据而非运行中内容的不可变或新鲜性证明，须结合受信 supervisor、独占启动、不可变安装、实际加载/连接验证及批准期限。未核实 host/Engine/Helper/SQL/CLI/Exec，仍 HOLD。
3. 区分初次资源准备与正式一次性运行。准备阶段只允许经另批的最窄管理通道（如临时 SSH 22 对 Owner 的经核验单一 /32），公网上不暴露 SQL 3306、Docker API、应用端口；不得开放 0.0.0.0/0 入站，不复用 SSH 密钥或长期凭据到运行域。优先无 IAM instance profile；AWS 新账户 [项目默认安全模式](https://docs.aws.amazon.com/accounts/latest/reference/sign-up-for-aws.html) 可能有项目级默认权限，必须实查实际 profile、policy、IMDSv2、metadata hop limit 1，并对工作负载明确拒绝 metadata、host/LAN、未批准 egress，不能假定 SG 等价 H3。若默认授予广泛权限且现有模式不能最小化、或 IAM/网络隔离不可核实，即 HOLD；不激活 advanced features、加入新组织、扩大权限或创建付费网络服务。隔离后复用 #130/#136/#139–185 的真实 Engine 一次性约束、连接/身份固定、写入独占、TOCTOU、迁移及日志合同；独立审核确认真实 Docker/SQL 证据后才有资格申请 G02 单次合成执行，不能只凭开机/SSH/实例签名通过。新设施不使用原 Hosted Job 的 GitHub App 私钥；不得擅自删减 #187/#188 的期限、安全合同或变更已批准的 Hosted 路径状态，EC2 等效运行方案须独立审核及 Owner 确认其适用时限、独立审批、可信回执及清理。
4. G02 依既有顺序先独立 0009 源备份/不同目标恢复与校验、0010 迁移、InnoDB 实际并发/回滚、H3 和双账号/设备验收；G03/G04/G05 依原前置与 #133 证据规则，恢复后防复活、RPO≤24h/RTO≤4h、无真实数据。控制面不得覆盖源，恢复目标不同实例及卷，固定原始备份身份和独立处置记录等必要边界保留，任何目标、连接、授权及证明失配停止。既有源码以及受控运行入口未改、未重跑历史测试。

**费用与停止条件：** [AWS Free Plan](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html) 在额度耗尽或六个月到期结束，不能升级、加入触发升级的服务/组织或启用付费功能；不以免费资格等同永久运行。按 Owner 页面标价 x2 实例 x48h = $2.2656 计算额度；若两 public IPv4 管理地址各 48h，按 [官方 VPC 价表](https://aws.amazon.com/vpc/pricing/) $0.005/h 另约 $0.48；[EBS](https://aws.amazon.com/ebs/pricing/) 按实际地区、时长、卷及快照计算，不假定旧 30GB 免费月额，当前合计仅参考、未核实全部 SKU/税/其他控制面或 egress。候选使用 per-instance [Standard CPU credit mode](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/burstable-performance-instances-standard-mode-concepts.html)，不启用 Unlimited、NAT Gateway、负载均衡、Elastic IP、额外 IOPS/吞吐或未核定服务；申请原 48h 上限及最多 $10 credit 总预算（不是已批准开通或硬性账单封顶），先确认真实 Free Plan、精确 London SKU 和额度停止机制，任一不明即不创建。仅合成数据；到期/额度耗尽可能关闭账户且丢失资源，输出安全保留到原获准私有渠道，不假设云资源自动清理或保留。完成后按另行资源级批准处置仅这次专用资源，严禁删除保护资源。

本次仅文档候选待独立审核；随后只能以最小首台空白 EC2 资源创建专项申请、实际身份/隔离/费用验收为下一步。未创建 EC2/RDS/VPC/凭据/Grant，未触发 Actions、未操作 Docker/MySQL 或任何环境。`STEP-01/02=PARTIAL_BLOCKED`、`P0-26=OPEN`、`RUNTIME_AUTHORIZATION=HOLD`、`G02=BLOCKED`、`CI_PASS=NOT_ESTABLISHED`、`R2E=HOLD/NOT_ACCEPTED`、`FIFO=NOT_RELEASED`、`P0-28/P0-29=OPEN`、`G04/G05=OPEN`、`V1=NO-GO` 保持；工时预测 64–109 / 70–121 h，实际 UNKNOWN，预算 TBD 不变。


### 2026-12-23｜#191 首轮 HOLD 的限定整改：跨 Project 权限边界、网络、费用退出合同（待独立复审）

Owner 转交 #191 固定 HEAD `fa768f897cb6e1e3aab71810cc76bff0cd47accf` / Tree `58db6d4958342d4414bb33625451a125703cef56` 的独立审核：Git 对象及 4 Markdown 增量通过，实际 AWS 权限、网络及费用闭环设计 HOLD。本节仅修正设计缺口；前述观察仍为 Owner 原始页面观察，而非独立实时回读；不更改业务、既有一次性授权与运行基线，不重跑已有效验证。

**1｜实际注册模式与双项目控制面隔离（候选约束）。** Owner 页面显示 AWS Settings Projects、新体验单个 Active Project、1 个团队成员、Free Plan 183 天（至 2027-06-23）、$100 credit；Instance types 显示 London `t3.small` eligible=true、Linux $0.0236/h；不是实时独立回读或精确报价。[AWS 新体验权限说明](https://docs.aws.amazon.com/accounts/latest/reference/sign-up-for-aws.html) 明确同 Project 应用默认具有宽资源访问，而不同 Project 是不同 AWS 账户，默认不跨项目访问；[Free Plan 项目配额](https://docs.aws.amazon.com/accounts/latest/reference/quotas.html) 允许多个 Project，[创建 Project](https://docs.aws.amazon.com/accounts/latest/reference/create-project.html) 是在既有 AWS Settings 内进行的资源组织方式。因此把上节“仅现有 Free Plan 项目”细化为：保留既有空 Project 作为源候选，另行申请同一现有 Free Plan 内专用恢复 Project（第二个隔离账户，不新增 AWS 注册账户、不加入其他 Organization、不启用 advanced features，不创建跨项目访问）；两者分别在 London 核对 Region、实际项目账户 ID、Owner 访问及团队、Free Plan 共享额度、实际资源资格/配额、空资源状态及真实受控配置。第二 Project 必须在独立设计审批后才另行申请，页面若要求升级或真实项目隔离不可核验即 HOLD。无需扩大/改写既有管理政策；[AWS 管理的 SCP/RCP](https://docs.aws.amazon.com/accounts/latest/reference/scps-and-rcps-for-projects.html) 不得绕过或把组织级拒绝冒充项目间完全隔离证明。真实账户标识与证明只存 Owner 获准私有渠道。

- 独立威胁模型：即使源 guest root、工作负载、容器或源 Project 默认应用权限全部失陷，也不能取得恢复 Project 权限、管理目标/卷/快照、修改安全组与路由、挂载/覆盖/删除独立恢复目标或已移交备份。Owner 的独立管理会话（源和恢复项目分别进入、固定作用域）与受信审阅会话只在受保护控制端；两台独立 SSH key 对、公钥分别只在对应该机器，Owner 私钥、管理 token、AWS CLI/Builder ID 会话、SSH agent、跨 Project 凭据均禁止进入 guest 或转发；不在源/目标之间共享 IAM role/trust、资源策略、KMS grant、S3/快照共享、实例 profile、非 Owner 管理成员或控制通道。Owner 自身仍是共同管理权威，不声称防 Owner 管理账号失陷。
- 前置只读评审：读取两个实际 Project/account 的 Owner、团队、SCP/RCP、所有相关角色/信任/内联及附加权限、默认应用角色及可用实例 profile、跨账号关联和资源策略；缺读取权限即 HOLD。启动设置必须无 instance profile；不能因为 profile 缺失就认为没有控制面身份，[EC2 instance identity roles](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/iam-roles-for-amazon-ec2.html) 会自动生成有限服务身份。初次只读受审 supervisor 通过 IMDSv2 取得签名实例文档时 hop limit=1、IPv6 metadata 禁用、禁止 tags in metadata；之后由 Owner 在控制面关闭两台 IMDS HTTP endpoint（[AWS 官方说明](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-IMDS-existing-instances.html)），回读状态并从受批准 runtime 身份核验无 metadata/云凭据，必要时独立配合宿主 OUTPUT/FORWARD 拒绝 link-local。确认无隐式 SSM 管理通道/默认 broad role、无 session cache/环境变量/token 文件、无可用 AWS 调用身份和转发。因 guest root 可修改本机规则，最终以控制面无跨项目授权、metadata 关闭及外部网络边界为必要证据，不能仅凭 guest 自报。对任何仍存在的源可用 principal 以独立权限审阅及适用的非变更 DryRun/政策模拟证明目标 EC2 Stop/Terminate/Modify、EBS Attach/Detach/Delete/Modify/Snapshot、SG/route 变更、IAM AssumeRole/PassRole、S3/备份删除或覆盖均无权；不执行真实目标操作来证明拒绝。未知身份、跨项目授权、无法固定拨号身份/拒绝证据或需扩大权限则 HOLD。

**2｜双实例网络与备份路径（两 VPC / 两 SG，逐阶段闭合）。** 源 Project 与恢复 Project 各建独立新 VPC、专用 subnet/route/SG（名称仅为候选，实际 ID、地址及归属未分配）；VPC CIDR 不重叠且与 Owner LAN 无重叠，不 peering、VPN、共享子网、共享网关、Transit Gateway 或 cross-Project endpoint。仅各自专用新 SG-S/SG-T 关联对应 ENI，无默认 SG 或自身/对方 SG 引用；按 [AWS SG rules](https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html) 核对实际聚合规则，不保留默认全出站。无 NAT Gateway、负载均衡、弹性 IP 或付费端点。准备阶段若需临时 public IPv4 只用于 Owner 管理来源，禁止公网 MySQL、Docker API、应用端口；源/恢复均无任何对方入站或出站（包括公开地址和私网地址）。

| 阶段 | SG-S 与 SG-T 入站（分别实施） | 出站与备份路径 |
|---|---|---|
| 受控空机身份/软件准备 | TCP 22 仅经核验 Owner 公网单一 /32；分别限定 Owner 公钥、禁止密码登录、禁止 agent/X11/port forwarding；无其他入站和 IPv6 公网规则 | 默认无主动出站；SG stateful 允许已授权入站管理会话的返回。经 Owner 私下 staging 后仅通过其分别发起 SFTP/SSH 22 投递固定已审核软件、源码和镜像制品，避免 guest 任意下载。若不可避免的准备阶段出站，必须另批具体目标 IP/CIDR、协议及期限，只准核准的必要 TLS 443（不准 0.0.0.0/0、不含目标 Project 或控制面），提前固定并验证制品 digest；完成后删除临时规则、核对有效连接终止，不得沿用到演练。 |
| 已批准演练 | 所有外部 SSH 管理入口关闭，连同既有会话退出；DB 绑定专用本机 Unix socket/loopback 或已审独立内部 Docker network，绝不发布 3306/33060、Docker API、HTTP | SG 无主动出站、无 East-West；各 VPC 独立，仅允许既定本机 Engine/Helper 通道。VPC 有效路由仅必需 local/经批准管理 IGW，管理完成可关闭公网地址/路由或停用其关联前置资源；结合独立 SG、NACL 路径、guest INPUT/OUTPUT/FORWARD、Docker bridge/namespace 实际规则和 H3 负向证据核验。 |
| 已授权备份移交 | Owner 临时 /32 分别发起短时 SFTP 22：先源后目标，不同时开放；源限只读取固定合成 backup artifact，不授源任何目标凭据；恢复目标暂存区只接受 Owner 单独上传 | 源 → Owner 获准受限私有临时 staging（Owner 发起读取、固定路径/长度/哈希，不执行源提供的内容）→ Owner 独立核验并保留原件 → Owner 发起向目标单向 SFTP 上传固定制品；两 host 从不直接通信，目标不访问源，源无恢复 host 私钥/地址授权及 staging 写权限。不得把源提供的任意 SQL 当成可信输入：依据原 #133/B4 固定 schema/合成数据和期望 artifact、允许操作、边界及摘要检查，拒绝路径逃逸、附加脚本、未知 DDL/账号/工作流、与期望不合的制品；恢复只用无管理/云权限的目标专用最小 DB 角色，仅在分配的目标空 schema 下按独立批准执行。Owner 关闭源入站规则与会话后才开目标上传窗口，结束后关闭目标入站及所有传输会话，外部回读 SG/ENI/账户/制品后再申请恢复。 |

SG 无出站不意味着所有平台路径消失：AWS 明示 AmazonProvidedDNS 等平台保留路径不受 SG 完全控制。候选各专用 VPC 在演练前由 Owner 单独批准并外部核对 enableDnsSupport=false、无其它解析器/IPv6 egress、无自定义 DHCP/连接逃逸；[DNS 属性](https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_ModifyVpcAttribute.html) 及 [SG 例外](https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html) 需与 guest 规则及实际受控负向证明合用；IMDS 禁用而非仅 hop limit。平台 DHCP/时间同步必要路径单列，不冒称所有链路均 deny；任何未批准外部路径、可访问对方私网/公网、metadata、Host/LAN、Docker API/3306、可调用源身份控制恢复资源或可通过备份任意执行的结果均 HOLD。仅在另批实际环境阶段从独立控制面回读两 Project VPC、subnets、routes、ENI、public IPv4、SG ingress/egress、关联规则、profile、metadata 与资源策略，保留原始脱敏正反断言；不以内层防火墙或臆测填洞。不得通过扩大网络/权限使 H3 通过。

**3｜预计消耗、明确生命周期及资源退出。** 保留已核实 Owner 页面 $0.0236/h：两实例各 48h 上限 = $2.2656；若临时 public IPv4 各 48h 按 [AWS VPC 价表](https://aws.amazon.com/vpc/pricing/) $0.005/h，最多 $0.48，共 $2.7456（计算和地址的参考合计，非总价）。实例费用由实际 London 控制台并独立公开价表复核，不用其他区域代替。每台 20 GiB 加密 gp3 默认基线（默认 EBS 托管密钥，不新建付费自管 KMS key）；t3.small 固定 Standard CPU credit mode，禁用 Unlimited 附加 CPU credit 费用；EBS 按实际 London $/GiB-month × 40 GiB × 实际保留时长/当月小时数，含运行后仍保留的卷，额外 IOPS/吞吐不批准；不计划创建快照，若后续必须另行批准，先核定实际快照增量 GiB-month、生命周期及恢复新卷，不能无费用证明而创建。数据传输计入各自实际 软件包投递、SFTP 入/出及日志导出：每份合成备份/恢复制品设上限 256 MiB，日志/其他流量有界且无真实数据；具体网络费用、区域有效免费额度/各方向单价、存储、加密、税费及实际活动资源待完整预检，不默认免费。无 NAT Gateway、EIP、Load Balancer、VPC endpoint、跨区、Marketplace、额外监控、日志长期保留、Paid Plan 自动升级触发操作等非必要资源；若页面要求创建额外计费组件或无法列明成本即停。核对 AWS [EBS 费用](https://aws.amazon.com/ebs/pricing/)、[Free Plan 及自动升级触发条件](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html)；禁止加入其他 Organization、Control Tower、Partner Network、Professional Services、Enterprise Agreement、Skill Builder Team、HIPAA/SEC designation，以及 advanced features/Upgrade、Marketplace/预留容量/其他付费服务。AWS 新体验内正常创建一个额外免费 Project 与加入别的组织不同，仍须 Owner 实际确认未发生升级。拟 $10 credit 是两 Project 合计预算决策线，不是硬封顶、AWS 自动止损或已批准额度；实时时间/配额与账单可能滞后，[AWS Billing 数据刷新](https://docs.aws.amazon.com/accounts/latest/reference/view-billing-information.html) 不代替实时资源库存。预创建检查计划仍 Free、实际余额/到期、两 Project 跨区/配额/容量、AMI、EBS、网络费率与动态成本明细、无其它计费资源；不能覆盖估算或缺退出权限即不创建。

生命周期候选要求 Owner 在首个资源创建前签署具体审批 (Project/Region/资源种类、最大规模、唯一演练标识、核验真 ID 的执行人、费用停止和处置责任人)。从第一个演练云资源**创建 UTC T0 起绝对 48 小时**，两台总 compute≤96 instance-hours，后一台尽量延迟到恢复阶段，禁续期/重启动延长；这是环境资源生命周期，不替代任何 #179/#187/#188 Worker/Job 原截止，实际 EC2 单次运行授权仍分别审核。Owner/主开发于 T0+24h、T0+36h、预计 credit 触及 $8、余额异常或资格漂移前立即核算，停止新增与后续演练；T0+48h 或达到批准资源预算（较早者）前停止两台确切实例，检查状态与所有持久资源，提前保全已批准的脱敏证据。Owner 是费用停止责任人；在创建前必须有独立可达的控制端、针对资源级 stop/处置的明确许可、到期时提醒及时及备份保全方案，缺一即不创建。停止 EC2 不意味着停止 EBS/快照/地址的计费；仅对经过 Owner 单独明确批准的真实固定演练实例 ID/卷 ID/快照 ID/临时 IP/所建 SG/VPC/网络资源安全处置，禁止批量清理/自动删除任何受保护物或原数据。逐项回读两 Project region 资源清单：运行/停止实例、ENI/公网 IPv4、EBS attached/unattached volumes、snapshots/备份、SG/VPC/路由/网关、日志保留及其它计费资源，证明实际无遗留计费资源或有明确保留期限与费用审批。未取得删除许可时不得删除，需前置解决保留成本和后续处置；按次日账单回读/credit 差额记录实际费用及残留，若仍未确认则 KEEP HOLD。不开长期常驻服务或生产库。

**4｜身份补证与验收对象。** Owner 2026-12-23 14:06 UTC 的 EC2 Launch 配置页面（未提交启动）明确显示 Ubuntu Server 24.04 LTS (HVM), SSD Volume Type，Canonical Ubuntu 24.04 amd64 noble，64-bit (x86)，AMI `ami-0d1eb264ab4a6d9b2`、Creation Date `2026-12-18`、Canonical Verified provider、Free tier eligible、EBS root、HVM、ENA；候选固定该 London x86 AMI ID，不采用界面同时列出的 ARM 镜像。依据 [Canonical 官方 AMI 指南](https://documentation.ubuntu.com/aws/en/latest/aws-how-to/instances/find-ubuntu-images/) 核对预期公共 Owner `099720109477`；截图未展示完整原始 AMI name、Owner ID 或 ProductCodes，因此仍须在两个实际 Project 启动前只读回读 DescribeImages 对应的 Name、OwnerId、CreationDate、Architecture、RootDeviceType、ProductCodes、State 与地区及资格，核实确系同一官方无收费产品码镜像；不得以未读的原始 Name/OwnerId 臆作实际证据。当前页面默认 t3.micro、8 GiB 未加密及 SSH 0.0.0.0/0 均非批准配置，不能启动；Enable default AWS service access 未勾选仅为页面观察，最终必须显式禁用并核验控制面实际 profile 和默认角色。原始截图仅限 Owner 私有渠道。实际账户中须只读核实 EC2 Launch 页面 AMI Free Tier eligibility/无收费产品码、Canonical owner、架构、版本/创建时间、根卷；不能靠 t3.small eligible 推定 AMI 资格。Docker 官方 `mysql:8.0.46` 平台列表显示 `linux/amd64` manifest digest `sha256:62fb722c78b24245ddff1796a0fcee4a49cc5b87e0aaaf20c92d1da9e0a2497b`，[对应官方镜像层页面](https://hub.docker.com/layers/library/mysql/8.0.46/images/sha256-62fb722c78b24245ddff1796a0fcee4a49cc5b87e0aaaf20c92d1da9e0a2497b) 声明 MYSQL_VERSION=8.0.46-1.el9；此为公开发布候选身份，并非任何已拉取/执行/registry 锁或对历史镜像的替代批准。后续必须独立核实原固定要求相容后固定平台 manifest、实际拉取 digest/config Image ID、mysqld --version/Server build、实际工具链与加载依赖，并结合实例控制面与 [AWS 签名 IID](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/verify-iid.html) 绑定实际实例/AMI/代际/卷/网络、可信 supervisor，不用签名代替运行环境不变性；不创建新 pin 假冒实际验收。未分配实例及安全配置、实际配额/容量、两项目 AMI 最终资格及完整 DescribeImages 回读、实际身份、网络、权限、预算退出和全部 G02/G04/G05 尚未完成；所有运行及发行门禁维持上节，无测试/资源操作、工时预测不变。


### 2026-12-23｜#191 二轮 HOLD 的最小补正：Region 前置、IID 临时身份窗口、SFTP 服务端约束（待独立复审）

仅针对初次修订 HEAD `535c203fdbe033a16e30ba76643ae0ab3043886a` / Tree `5e14063a021723436909b707921d21edbf30ea07` 的三项审核发现。承接上节已认可的双账户、双网络、Owner 移交、费用退出及候选身份约束；下列更严格条款优先。未实配资源、未重跑历史测试。

**A｜P0：Region 分配证据与前置决策（不创建第二 Project 来试错）。**
- Owner 2026-12-23 13:35 UTC 的 AWS Settings → Projects → Overview → Additional Info 原页面明确显示 Europe (London) `eu-west-2`，同一页面 1 Project、1 member、Free Plan 183 天至 2027-06-23、$100 credit。这是现实账户级配置观察，不是 EC2 Region selector，也不是审核员实时回读；实际源 Project account ID 尚需对应回读，第二 Project 不存在、其实际分配必为 UNKNOWN，不捏造第二个页面或账户。
- 2026-12-23 只读查阅 AWS 官方 [Project Regions 更新版本](https://docs.aws.amazon.com/ja_ja/accounts/latest/reference/project-regions.html)：英国 GB 对应 London eu-west-2；该页说明同一账户的所有 Project 使用 AWS Settings 所示选定 Region，按联系地址分配，后改地址不改变已选 Region。此返回版本列 London、Ireland 等七个 Region；同日 [英文 Project Regions](https://docs.aws.amazon.com/accounts/latest/reference/project-regions.html) 与 [Create project](https://docs.aws.amazon.com/accounts/latest/reference/create-project.html) 可读取的较早版本仍列 Ohio、Stockholm、Sydney 三个 Region，不能把旧三地列表当作现账户无法使用 London，也不能凭新列表推定任何历史账户均能 London。官方明确新增支持地区影响新注册账户。现有 Owner 账户级 London 观察与七地区规则相符；据同一账户所有 Project 的规则，Free Plan 在设计上可于选定 London 下容纳两个独立项目（[项目配额](https://docs.aws.amazon.com/accounts/latest/reference/quotas.html)），无需改变 Region 或启用 Advanced Features。这是文档与账户观察支持的可行性判断，不是第二个实际 Project 已被分配的证明。
- 创建申请前的必要条件：在 AWS Settings 只读重新核对当前账户 Overview/Additional Info、源 Project 选择/账号归属、Free Plan 与 Region、剩余额度、配额；独立审核核对上述新版地区映射及同账户所有项目适用规则，必要时取得 AWS 对当前账户新增项目地区的权威说明（另行批准联络方式，不因补证自行联系或新建资源）。若规则冲突仍无法排除、实际设置不是 London 或新增项目需升级，则 `REGION_FEASIBILITY=HOLD`、不申请 Project/EC2。本轮仅提交设计复审；之后若设计通过且上述预创建证据充分，另行取得 Owner 具体资源批准，才可能创建空的独立恢复 Project。创建后而非创建前能够回读尚不存在的项目 ID；届时先于任何 EC2 操作分别从已选中的两个 Project 在 AWS Settings → Project → Overview → Additional Info 核对实际归属、Region 和不同账户标识、当前 Free Plan，并独立验明同为 London；未取得两个实际对象的一致证据绝不开 EC2。若独立审核要求在新 Project 存在前取得该对象实际页面，须维持 HOLD 直至有合法预创建证明/单独受控空项目授权，不允许虚构。身份、截图、实际账号仅使用私有渠道。
- 地区失配退出分支（非获准方案）：若 AWS 权威证据表明此账户无法保持两个 London Project，立即搁置 London AMI ID、$0.0236/h、London VPC/配额及价格，不得跨区套用。依真实允许分配重新评估同一获准欧洲地区（例如 Stockholm eu-north-1，仅在账户规则确认支持时）的双独立 Project，同等 Ubuntu 24.04 LTS amd64 的该区 Canonical AMI/Owner/Name/创建日与实际资格、该区 t3.small/加密 gp3/容量和全部 SKU 重新固定并核算；Docker 官方 amd64 manifest 作为原版本候选不变，但实际安装和执行身份须重核。若源与目标仅能处于不同地区，不采用新体验不支持的 AWS 原生跨区功能（[服务支持边界](https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html)），只能另行评审 Owner 私有离线合成制品中转、实际两区入出流量及费用、数据位置/时延对 RPO≤24h/RTO≤4h 及原期限合同的影响、各自网络隔离和清理。所有非 London 方案须先固定完整地区参数与费用，再独立审核及 Owner 批准；无合格地区即继续 HOLD，不改联系地址、组织关系、Free/Paid Plan 或 Advanced Features。

**B｜P0：IID 临时身份窗口与无 metadata 运行阶段。**
- [EC2 Instance Identity Role 官方说明](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/iam-roles-for-amazon-ec2.html) 区分普通 Instance Profile（承载可附加给应用的 IAM role）与实例启动自动具备的 instance identity role；即使无 profile 且未启用使用它的功能，IMDS 的 `/identity-credentials/ec2/security-credentials/ec2-instance` 仍可供有访问权限的进程读到临时 key/session token。后者无普通 role trust/附加策略，仅能用于 AWS 集成识别接口（如 STS GetCallerIdentity、EC2 Instance Connect、SSM Default Host Management Configuration、GuardDuty、Bedrock AgentCore 和 Lambda 的特定集成功能），并非任意 EC2/EBS/S3 管理 API 的授权；SSM 默认主机管理可另行下发角色，必须明确排除。不能写成无 profile 即无 AWS 身份，也不能因为身份权限有限就允许泄露。
- 阶段 I（未来另批空机准备）：在独立控制面先核对选定 AMI、无 profile、Enable default AWS service access=off、无隐式 SSM/EC2 Instance Connect 或其他身份消费通道。仅受信、固定源码及执行身份的 supervisor 可在受限空机引导阶段以 IMDSv2 读取 IID 及其签名；launch 明确 HttpTokens=required、HopLimit=1、HttpProtocolIpv6=disabled、InstanceMetadataTags=disabled；无出站云 API 通道、无业务/第三方 agent、Docker、MySQL、普通 shell 用户或任何业务负载。实际开机的最早引导、cloud-init、系统服务和 supervisor 的专用 UID/cgroup/权限及 host OUTPUT/FORWARD/网络 namespace 策略均须核验，仅 supervisor 允许 link-local IID 读取，任何其他进程不得读取 metadata；仅获取签名 IID 本身，不请求、显示、保存或转发身份凭据，不传出 IMDS token；对普通工作负载的拒绝必须有身份隔离和后续控制面证据，不能声称过滤 URL 或 guest root 防火墙能阻止具特权的进程读到全部 metadata。若无法证明最早阶段无不受信访问，立即终止空机准备；保留 HOLD。
- 阶段 II（身份窗口闭合）：Owner 独立控制面按精确账户/Region/实例 ID 执行另行授权的 HttpEndpoint=disabled；依据 [ModifyInstanceMetadataOptions](https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_ModifyInstanceMetadataOptions.html) / [MetadataOptionsResponse](https://docs.aws.amazon.com/AWSEC2/latest/APIReference/API_InstanceMetadataOptionsResponse.html) 等待状态 applied 而非 pending，回读 DescribeInstances 的 HttpEndpoint=disabled、IPv6 disabled、无 profile 及实际身份对应。退出 supervisor 临时 metadata 会话，证明无缓存 token/凭据、无人取得临时身份、无已建立云会话；禁用端点不等同撤销已泄露的 STS 凭据，一旦发现读取/外传/缓存迹象立即 HOLD 并另批安全处置，不能通过重试冒称无泄露。独立 Owner 回读后，仅以待审核的固定只读探针验证从 guest 及预定普通执行身份无法获取 IMDSv2 token、IID 或身份凭据（不打印敏感值；IPv4/IPv6 皆验证不可达/拒绝）；记录实际失败结果与控制面证据、时钟、进程及 generation。只有外部 applied 回读 + 本地拒绝 + 无凭据会话证据均满足，才能进入独立审批的阶段 III（无 metadata 的安装/运行）；直到退出保持关闭，复核无 drift，禁止 re-enable/替代凭据/重复申请延长期限；失配即停止。现有 #179/#187/#188 原合同与一次性授权不变，无实际验证完成。

**C｜P1：P0 独立恢复必要的 SFTP 服务端权限收口（不另增任务）。**
- 使用已有 OpenSSH 标准机制而非新增传输框架；参考 [sshd_config](https://man.openbsd.org/sshd_config.5) 与 [sftp-server](https://man.openbsd.org/sftp-server.8)。源只读出口和目标上传入口各使用专用无 sudo/无共享组权限的 SFTP UID、单独 Owner 密钥、根拥有且不可由该 UID 修改的 authorized_keys/配置、固定 host key，Match User 强制 internal-sftp、ChrootDirectory（root 拥有、路径各级非普通用户可写）、DisableForwarding=yes、PermitTTY=no、PermitUserRC=no、PermitTunnel=no、PasswordAuthentication=no、KbdInteractiveAuthentication=no，仅公钥；显式禁止 shell/远程 exec、agent/X11、TCP/Unix socket/隧道转发。管理/制品准备的 Owner 单独受控入口绝不赋予传输账户；以实际安装版本的 sshd 有效配置和 sftp-server 支持请求清单核验，不以配置注释当安全证明。
- 源：专用 chroot 只呈现由受信输出端冻结的一个合成导出文件；无共享路径、用户可写目录、设备、链接或其他备份。目录/文件由 root 或独立受信 supervisor 管理，传输 UID 仅遍历/读固定文件且无写权；ForceCommand internal-sftp -R，并限制请求为必要的 open/read/close/stat/fstat/lstat/realpath 等只读集合（按固定 OpenSSH 版本验证），拒绝 write/rename/delete/link 等状态变更。普通源工作负载不共享导出 UID，不持有目标地址、SSH 私钥、目标授权或 staging 写权限。源若已失陷，仍将输出视为不可信字节，不能由源声明授权恢复。
- 目标：单独 chroot 只含隔离上传暂存区，父目录 root 所有且仅目标上传组可遍历而不可列出/增删，预创建一次性唯一文件槽（root:专属上传组，0620，上传 UID 只可写不可读），无其它制品或替代路径；ForceCommand internal-sftp 使用最小请求 allowlist（open/write/close 及客户端必要的 stat/fstat/lstat/realpath，可选经核验 fsync），拒绝 read/readdir/remove/rename/mkdir/setstat/fsetstat/link/copy-data/exec 等。禁止目录写权，约束文件大小、时间和单次会话；服务端文件权限 + 请求限制共同禁止下载、访问其它文件、创建新路径、替换/删除受保护文件，不宣称 open 本身能判断所有写入标志或阻止对暂存槽重复覆盖。上传完成后 Owner 关闭该账户入口/SG 与全部会话，验证无剩余上传者 FD，root 撤销组写权并在同一受控 inode 上核验后转入只读受保护 staging，再交独立恢复角色；不得直接向 MySQL 数据目录、正式备份或可执行路径上传。
- 移交链以固定原始路径/文件类型/长度≤256 MiB、SHA-256、schema/version/合成样本标识及 #105/#133/B4 已审核允许操作清单为独立验收输入。Owner 只读从源拉取到独立私有 staging，拒绝 symlink、路径逃逸、非预期文件与 SQL 操作（包括未知 DDL、账户/权限指令、文件/外部命令、脚本、非预期数据）；通过结构与白名单校验而非只凭源哈希；固定接收字节及 SHA-256，源端退出并关闭会话后才由 Owner 单向上传同一文件，独立比对目标长度/摘要及 schema/授权范围。核验前不得上传，目标封存再核验后才允许申请恢复。未来仅对新传输控制做定向正反证据：固定文件读取/唯一槽上传成功、越界/读写反向/额外文件/链接/重命名/exec/转发/错误 key/过期会话拒绝及封存后无写；实际有效配置、UID/GID、目录 mode、FD 关闭、sha/size 和控制面会话/SG 记录可复核。任何能力不足保持 HOLD，不替换为共享卷或放宽权限。
- 具体费用流量设计上限：两台软件/源码准备每台≤2 GiB（合计≤4 GiB）；合成备份及同一制品的目标上传分别≤256 MiB（两程≤512 MiB）；日志及证据每台≤64 MiB（合计≤128 MiB）；SFTP/SSH 握手、控制、重传及其他允许流量预留≤1.375 GiB（合计拟计≤6 GiB，对源与目标各方向实际 ingress/egress 分列，禁止未知额外传输）。Owner 限制固定文件长度、文件数、总传输窗口与速率，独立管理端实测字节、控制面 NetworkIn/NetworkOut 计量对照并关闭入口、退出会话，异常即提前停止；云计量可能延迟，6 GiB 和 $10 credit 同为规划停止阈值，不冒称网络/账单硬封顶。无已核验的传输限额实施能力或地区报价不明则不创建。承接原 T0+48h、≤96 instance-hours、T0+24h/+36h 检查、预算/时间较早停止、资源级 EC2/ENI/IP/卷/快照/网络与后续费用回读；停止实例不等于全部费用终止。

| 复审项 | 现有专项台账位置 | 本次设计控制 | 后续证据/停止条件 |
|---|---|---|---|
| A / Region（P0） | 本节 A | 官方新版/旧版差异与 Owner 账户级实读；不可自由选择；备选重新定价 | 当前账户预创建证据+独立复核后单独批准空项目；两实际账号/地区回读在 EC2 前；不可核实 HOLD |
| B / IMDS（P0） | 本节 B | 自动实例身份、受信有限窗口、Owner 外部关闭、applied 与无凭据运行阶段 | 固定启动/进程身份、控制面状态、双栈拒绝、无缓存证据；未知 HOLD |
| C / SFTP（P1，P0 实际恢复依赖） | 本节 C | 专用账号/key/chroot/internal-sftp 只读及唯一只写槽、服务端限权、封存校验、定量流量 | 实际配置/权限/FD、正反例、哈希长度/结构、独立传输计量；未知 HOLD |

本轮仅设计文档修订，未创建 Project/EC2 等任何资源、无云配置变更、无凭据、无运行/测试、无保留合同变更、无公开敏感材料；真实 AMI/MySQL/Region/权限/网络/成本资格等门禁仍未关闭。保留 STEP-01/02=PARTIAL_BLOCKED、P0-26=OPEN、RUNTIME_AUTHORIZATION=HOLD、G02=BLOCKED、CI_PASS=NOT_ESTABLISHED、R2E=HOLD/NOT_ACCEPTED、FIFO=NOT_RELEASED、P0-28/P0-29=OPEN、G04/G05=OPEN、V1=NO-GO；64–109 / 70–121 h，实际 UNKNOWN、预算 TBD。


## 2026-12-24｜AWS 非激活五步候选及退出登记

2026-12-23～24：Owner 在获准的临时 AWS 双 Project 专用 Linux 空机中完成网络、镜像首启、身份与管理窗口限定实机验收；退出状态及退出三项过程证据均获独立 PASS_SCOPED。两台演练实例、根卷/ENI 和专用网络截至 2026-12-24 17:12:31 UTC 均已退出，未触碰账号默认资源；本次 48h 期限未延长。账单/额度实际回读仍待提供，不宣称零费用。R2 软件制品完整性、R3 防启动设计、R4 原件与限定实际预检已通过对应范围审查；未实际安装软件/启动服务/加载镜像/运行 DB。限阅证据及固定身份仅在获准私有审查渠道保存，不在公开仓复制。

当前固定 Main `4dcfe537b687dcaf52f2f43c95d1867864861056` / Tree `860044e8ac6c60024c9660b8ab76e73759e1410e`。Owner 17:43 UTC 授权五步连续离线开发、每个实际变更独立 Draft PR，沿已有 P0-26 STEP-01/02 和后续依赖，不增新 P0/P1 范围。已有 #105、#130、#136、#139、#145–185、#191 的适用源码和独立审核仅按原范围复用。预检实际回读中央入口/AGENTS、TODO、工时、最新已提交 dated Handover（2026-12-21 EOD）、Lessons Learned v4.47、Registry 2.29、CJ-STD-001、运行规程、范围及安全优先级、协作规则；读取 Reusable 现行 README/INDEX/标准/ADGF 与 RDC-STD-003，按 AWS/EC2、Docker、MySQL、迁移、到授权及源身份、恢复检索，既有 B4/MySQL/迁移守卫可作参考，未找到兼容的 AWS 专用可信授权/六包 no-start/新 OCI 实机验收可直接采用资产。26 个 R2 非测试核心模块的实际 Git Blob 与固定 Main 逐一核对一致。复用 CJ-LL-111/116/117/118/119/121–125/127–128 的交付、原子性、身份、时限、依赖及装载控制；无历史测试重跑。单一协调写入者创建叠加分支，任务候选文件不交叉修改。

| 步骤 | 草稿 PR | 固定候选 HEAD | 开发方新增定向自检（非独立审查） |
|---|---|---|---|
| 1 | [#192](https://github.com/ccczzzh/CoupleJudge/pull/192) | `1665f936e2cbf6bc2435f2ac856c06e3ee104c06` | 8/8 exit 0 |
| 2 | [#193](https://github.com/ccczzzh/CoupleJudge/pull/193) | `ff15d235bc23a4db305eacaf8e990456c6994f82` | 7/7 exit 0 |
| 3 | [#194](https://github.com/ccczzzh/CoupleJudge/pull/194) | `c38ab0d4492739d1583ea840cfbbce3960fd2617` | 9/9 new methods exit 0 on 3.12.16; same 9/9 on target-compatible local 3.13.5 (not cumulative), AST 2/2 |
| 4 | [#195](https://github.com/ccczzzh/CoupleJudge/pull/195) | `f3892a9476d34c5af0a6dde7f80b665e0a984c8d` | 13/13 exit 0 |
| 5 | 本固定最后草稿 | 以实际 PR HEAD/Tree 与远程回读为准 | 5/5 Python 3.12.16；同一五项 Python 3.13.5 5/5，均 exit 0，不累计 |

- 步骤1: AWS 独立域、两账户/实例身份与制品/预审记录 pin、期限、原一次性 exercise key。结构匹配不构成签名/真实审批或已消费能力；旧 Hosted authorization 不改变。
- 步骤2: 复用已有 Controller GET PLAN、Generation、Helper session/query 与 revision，将两个主机的 slot 分开并绑定 backend bytes、原截止及请求；并非真实双主机 live Engine/Helper wiring，无法把旧同-daemon四 slot collector 或 GitHub Run 当 AWS 授权。
- 步骤3: 六份固定 deb（总 57,390,584 bytes），静态 manifest SHA256 `e55f13a3c03cf97e7917e81a7a34e47cb0d676bd50813c0ed9e98557132e2c6c`；R2/R3/R4 原件与实际维护脚本设计范围复用。三层守卫及 nftables 第四 unit 的初始、守卫、安装后数据形状核对；Reference-only deb / Python 四包不在范围；不含可执行安装入口、不调用 dpkg/systemctl/nft。实际新 Guest 原件、依赖、工具/trigger、interval no-start 证据与独立批准继续阻塞。禁止把 --no-start 当 --no-enable，禁止盲目 stop/reload nftables。
- 步骤4: R2 公开 OCI 原始 metadata 精确 bytes（manifest 与 config/Image ID 不互换、11层有序关系、archive pin、声明 build）。复用 #105 0009→0010 固定源码与旧守卫；新 branch plan 不接入业务 migrations/env.py，旧 pin 不换、旧迁移绝对 HOLD 不变；实际加载、正式 build 及 SQL 仍未知。
- 步骤5: 纯离线总接线检查入口 `aws_offline_integration.assemble_review`；同一请求里两个独立安装 plan digest、固定 manifest、Engine 每主机身份与 source bytes、MySQL manifest/config/archive 与 role/revision 一致才输出 canonical HOLD 证据。无 fake lease、执行权限、可调用真实变更入口。验证已审 #105 source tar 精确 bytes 和公共 OCI metadata，其余为合成 fixture；[新增集成原始结果](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_OFFLINE_INTEGRATION_RESULTS.txt)。3.12 与目标兼容本地 3.13 的相同五例，不累计；不是实际 Guest 验收。

**原始公开候选测试输出：** [授权](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_AUTHORIZATION_RESULTS.txt)、[Engine](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_ENGINE_ADAPTER_RESULTS.txt)、[安装计划](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_INSTALL_NO_START_RESULTS.txt)、[MySQL](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_MYSQL_IDENTITY_RESULTS.txt)、[集成](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_OFFLINE_INTEGRATION_RESULTS.txt)。初次合成结果与 pin 调整后的受影响测试分别保留，不把两轮累计；代码与运行环境均未变为现场验收。

实际新 Guest 的独立身份、全量依赖闭包与四个 unit 初始状态、可信安装/全程 no-start 验收、独立审核及 Owner 实际一次性授权的真实来源与原子消费、双主机可信启动/同连接/独占写入/TOCTOU、实际镜像加载与 build、#105 固定源 staging/真实 Helper、可信 SQL/CLI/Exec、隔离 SFTP/备份恢复、迁移与 G02 均继续 HOLD。既有 Hosted Run/Environment 约束不能伪造为 AWS 身份；B4 历史镜像 pin 不换不绕过；主机均已退出，禁止未经单独批准创建新资源。 P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。 64–109 / 70–121 h 条件预测；实际 UNKNOWN、预算 TBD。新增离线候选及空机退出无可量化现场工时扣减依据，不机械扣减。 非部署、非安装、非真实运行、非合并授权；待固定完整差异独立复审，实际同源/恢复主机阶段仍须重新满足身份与经批准生命周期门禁。


## 2026-12-24｜可信签名、一次性消费与 NO-START 执行器离线增量

2026-12-24 18:10 UTC：Owner 已接受五项固定离线候选的独立 PASS_SCOPED，并批准按 #192→#196 限定顺序合并。实际 Main `007aaf15c36ce026733c10839a829e2f0e1954a8` / Tree `6acde0c5aa454e86ad61d39e7f1d4eb9ced256d1`，5/5 合并 Tree、25/25 最终差异文件精确匹配；42 个新增定向开发自检（同一方法在不同 Python 的执行不累计），独立审核复用了有效输出并核对 17 项 Registry 引用，不声称独立重跑。未激活运行、未改变固定运行基线或使用历史 AWS 资源。

| PR | 固定审核 Head | 实际 Merge | UTC |
|---|---|---|---|
| [#192](https://github.com/ccczzzh/CoupleJudge/pull/192) | `1665f936e2cbf6bc2435f2ac856c06e3ee104c06` | `0378e2e5dc7ae38a3864aff0677ac55be33830ef` | 2026-12-24T18:08:51Z |
| [#193](https://github.com/ccczzzh/CoupleJudge/pull/193) | `ff15d235bc23a4db305eacaf8e990456c6994f82` | `2f3cef3f55fe348f2cf940f932369aa06949d350` | 2026-12-24T18:09:32Z |
| [#194](https://github.com/ccczzzh/CoupleJudge/pull/194) | `c38ab0d4492739d1583ea840cfbbce3960fd2617` | `89cc355b523348598f5898d7f7b993eafed1f260` | 2026-12-24T18:09:45Z |
| [#195](https://github.com/ccczzzh/CoupleJudge/pull/195) | `f3892a9476d34c5af0a6dde7f80b665e0a984c8d` | `614248e42324f2df41ad02fdd8d70d6aa80aa55f` | 2026-12-24T18:09:56Z |
| [#196](https://github.com/ccczzzh/CoupleJudge/pull/196) | `3b1200214345595bdbf55e35fe628c041083f35d` | `007aaf15c36ce026733c10839a829e2f0e1954a8` | 2026-12-24T18:10:09Z |

四项已授权 P0 离线增量以现有 P0-26/STEP-01–02 为范围，不新增 P0。33 个新增定向 unittest 方法通过（8+9+7+9，两种 Python 的相同方法不重复计算），安装器 AST 2/2、实际六份固定包字节经新只读入口验证 6/6。以实际 Main `007aaf15c36ce026733c10839a829e2f0e1954a8` 为固定起点，步骤依赖顺序交付；各自独立 Draft PR，统一独立复审待完成。 步骤1：Ed25519 真实密码学比较，三个不同角色的签名/外部 policy & ledger pin 与原证据 bytes 绑定，实际签发者信任及 AWS 平台验签现场未验收。步骤2：单一预指定协调器的原子目录 reservation、文件/目录 fsync、未知/重放保留 HOLD，本地候选不等于 Grant 或跨协调器防回滚保证。步骤3：复用 #196 和前两步，先验证全部计划/原始证据再单次保留离线审查记录，始终 HOLD、无执行能力。步骤4：精确六包只读原件 byte verifier、四 unit guard/固定顺序的受限安装候选，真实入口及实际根文件写入 unconditionally HOLD；仅合成 adapter 测试及本地实际原件校验，未安装或实际命令执行。

预检实际回读最新 Main 中央入口、AGENTS、TODO、预测、最新 dated Handover、LL 4.48、Registry 2.30、CJ-STD-001、Windows/Docker、Multi-Account、产品及安全优先级/分类与任务分解、相关实际 #192–196 源码，以及 Reusable 固定 Main `0fc3aaccfcbb502398257014559a8f62551f0d30` README/INDEX/CONTRIBUTING/STANDARD/ADGF/RDC-STD-003。历史 SQL Replay/G01 与 OS worker-bound P1 草稿非 AWS 授权或独占协调器，不能引入为运行基线；复用 #192、#179 原子消费模式、#184 封装原则、#193–196、R2/R3/R4；详见实际候选说明。单一协调写入者，按增量交付指定文件，已有 open Draft 未重写。

| Step | Draft | 固定 HEAD | 固定 Tree/parent | 新开发自检 |
|---|---|---|---|---|
| 1 | [#197](https://github.com/ccczzzh/CoupleJudge/pull/197) | `ad2fe08b8baeb4c360daee01991a3d43c0f874e2` | `7ce7f35037ed24bf2beb1d333bb3c7a28d55a3dc` | 8/8 exit 0; same 8/8 exit 0, not cumulative |
| 2 | [#198](https://github.com/ccczzzh/CoupleJudge/pull/198) | `e4be0d8cd093ee300b1c2e9001f76b7ec012d2fe` | `31889992698fdc2314a0712a53d700788a7d7be2` | 9/9 exit 0; same 9/9 exit 0 not cumulative |
| 3 | [#199](https://github.com/ccczzzh/CoupleJudge/pull/199) | `75cc94d8591e5b1c2c3df208b91d0c4226f1ff75` | `fa41560f2abacd984e85f511dad9e143b5d62aac` | 7/7 exit 0; same 7/7 exit 0 not cumulative |
| 4 | 本批第4个 Draft | actual remote HEAD/Tree; no self-referential SHA claim | incremental parent `75cc94d8591e5b1c2c3df208b91d0c4226f1ff75` | AST 2/2, 9/9 target-specific unittest methods on Python 3.12.16 and 3.13.5 each exit 0 (same nine methods), original six actual package bytes 6/6 57,390,584 bytes exit 0 via new read-only verifier. |

- Step 1: Candidate Ed25519 verification: separate request/reviewer/Owner role policy and supplied evidence digest validation, pinned external policy/ledger anchor, no actual authority；复用 AWS pinned canonical shape/evidence domain/receipt chronology #192 and R2 reviewed cryptography wheel exact SHA da039a0be9bf0d9f45d9993dc73335791f254049fb0acedf83b8af86d6dd99d4; no custom crypto. Existing Hosted authorization untouched. New tests only, no old suites. Verified current main base modules from 39 matching Git Blobs.；8/8 exit 0; same 8/8 exit 0, not cumulative。限制：Actual externally anchored signer enrollment, proof of identity and trust, actual AWS platform IID signature verification and verified live observations, signature delivery, authoritative coordinator, durable consumption all HOLD. Ed25519 signature comparison against caller-supplied externally pinned policy proves byte binding only, does not authenticate human identity absent trusted distribution. No live calls, no private key serialization or real Grant.
- Step 2: Actual local atomic one-use reservation candidate on externally designated single coordinator ledger, exact policy-bound anchor and once key; fsync and readback, unknown terminal, no retry；复用 Existing authorization.consume_once pattern exclusive mkdir, exclusive file write, fsync file/directories, preserve failed marker. Separate #192 AWS exercise+scope+stage once key, no numeric Run ID/fake Hosted marker. Step1 reproves signature input at boundary. The first 8/8 test run before adding terminal post-attempt readback and close-error classification is retained locally in initial source and raw logs; final 9/9 are only current tests, not cumulative.；9/9 exit 0; same 9/9 exit 0 not cumulative。限制：No production ledger initialization, reset, cleanup or rollback. No actual enrolled trust anchor. Externally pinned durable coordinator ledger on trusted filesystem assumed; actual storage power-loss durability, unclean coordinator quarantine, administrator or cloned/rolled back storage, cross-coordinator exclusion, real receipt consumption and runtime acceptance remain HOLD. Even durable marker receipt cannot execute anything. Unknown/partial markers preserved; if fsync uncertain no guarantee across power loss and no retry/reprovision. No actual AWS, Docker, DB, credentials, Grant.
- Step 3: Minimal signature/ledger composition with actual #196 assembly; verify signature and existing plans before marker; exact integration context bound to reserved offline receipt; no executable lease；复用 Actual #196 aws_offline_integration.assemble_review; existing fixed backend tar length 450560 SHA 3134bfe26107f88be70e4d2489d0dc29d580e9069d026307ef1a2cc65a405597 and actual AWS_MYSQL_MANIFEST.json/AWS_MYSQL_CONFIG.json current main Git Blob-verified; existing #193–195 candidate contracts and explicit HOLD; unchanged prior files. Reverify step1 signature at step2 marker boundary with exact same immutable raw bytes, context digest and signed ledger pin. The first 6/6 versions both interpreters before adding strict reservation result status check are preserved locally; final 7/7 current tests only.；7/7 exit 0; same 7/7 exit 0 not cumulative。限制：Only local synthetic signer/ledger preflight/marker candidate, no actual trust or enrollment or runtime authorization. All actual AWS IID/guest/install/launcher/Engine/Helper/ownership/TOCTOU, SQL migration/restore/G02, trusted durable coordinator rollback/power-loss and cross-coordinator acceptance remain HOLD. No executable Grant/lease returned; no actual AWS, Docker, DB, credentials, workflow. No historical tests rerun.
- Step 4: Actual fixed six-deb bundle verification and gated NO-START installer candidate: root-exclusive staging/guard primitives, fixed 65-command workflow and preflight/simulate/authorized/interval/post-install checks, no live dispatcher.；复用 #194 aws_install_no_start.py Blob 170a413a4758f0265e1a05a6ed7969cd1e4bac1e and exact manifest e55f13a3c03cf97e7917e81a7a34e47cb0d676bd50813c0ed9e98557132e2c6c unchanged R2/R3/R4 fixed six deb, helpers, trigger pins, all four guard units, no nft stop/restart/reload; previous review and tests not rerun. authorization.py Hold/need/digest unchanged; prior fixture functions reused only in synthetic tests.；AST 2/2, 9/9 target-specific unittest methods on Python 3.12.16 and 3.13.5 each exit 0 (same nine methods), original six actual package bytes 6/6 57,390,584 bytes exit 0 via new read-only verifier.。限制：Public installation entry unconditionally HOLD before filesystem access; real root file primitives independently always HOLD. Concrete fixed command orchestration only tested with inert fake host; no actual process launch adapter, no caller-supplied authority, no subprocess fallback. Trusted same-guest independent fresh capture/dependency/trigger/guard/service/process/journal/network interval, approved original deadline, root-only ancestry/priviliged writer exclusion, installation-specific one-time Owner approval and trusted bounded command output/loader/config identity remain unimplemented. No package installed, no dpkg/systemctl/nft/policy calls, no AWS/API/Docker/MySQL/Grant, no actual execution.



公开原始定向输出：[签名](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_SIGNATURE_VERIFIER_RESULTS.txt) · [签名 3.13](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_SIGNATURE_VERIFIER_RESULTS_PY313.txt) · [原子保留](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_ONCE_LEDGER_RESULTS.txt) · [原子保留 3.13](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_ONCE_LEDGER_RESULTS_PY313.txt) · [接线](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_SIGNED_COMPOSITION_RESULTS.txt) · [接线 3.13](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_SIGNED_COMPOSITION_RESULTS_PY313.txt) · [安装器](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_INSTALL_EXECUTOR_RESULTS.txt) · [原件 input preparation 实际源码](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/verify_aws_install_executor_originals.py)。初次较小成功测试集保留本地、不累计；本轮无新增实际测试失败/重大偏差，LL 4.48 保留不改。

真实签名信任锚/签发方可信身份、AWS 实时控制面/IID/Guest 身份、唯一权威持久协调器（包括崩溃/回滚/克隆排除与故障隔离）、安装专项授权、同 Guest 受信命令执行/全程证据与原截止、Engine 真实生命周期/独占写入、实际 MySQL build/SQL/CLI、隔离恢复和 G02 仍 HOLD。全部旧 AWS 演练资源已退出；禁止未经独立批准启动新资源、签发真实 Grant、安装、加载镜像、运行服务/数据库、迁移或恢复。旧 Hosted 和 B4 不变；实际账单额度仍待回读。 P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。 64–109 / 70–121 h 条件预测；实际 UNKNOWN，预算 TBD。不以离线候选自检机械扣减现场工时。


## 2026-12-24｜真实信任与执行前置读回、原始证据交接

#197–200 已由独立审核限定通过（#200 R2/R4 原始归档、六包精确实际成员字节及内部版本已获补审 PASS_SCOPED），Owner 22:30 UTC 单独批准；四个实际 Merge 依次为 `1690c59345b5a946969be41d34d57215e3ee4498`、`cb1ec13db5f03ce0ec498ee539264eddbe5e213d`、`4667b09494543064606d50374c4857339590ccee`、`ff4697e8afff275f50d7ef03678c7016b71ad15a`。最终 Main Tree `6ae4286a31f9d85a87d02bcc83fd8ab79dfbeea1`，4/4 Tree 和 22/22 最终路径 Blob 与固定候选完全一致；Registry 2.31 1003 条、原986条保留。33 个历史开发自检方法复用；未重新执行，无现场安装或运行验收。

Owner 22:37 UTC 批准连续四步非激活 P0-26 最小必要候选。固定实际 Main `ff4697e8afff275f50d7ef03678c7016b71ad15a`；单一写入者，四个有实际变更的独立叠加 Draft PR，独立审核及合并待定。新增 28 个定向开发自检方法（7+6+8+7），Python 3.12.16 每组 exit 0，目标兼容本地 3.13.5 相同 28 项 exit 0（不累计）；Step3 初始7例通过后补充 partial receipt 防止把前缀误判完整，最终8例；原始两份输出保留。没有新 Guest、可信运行授权、真实消费、实际安装、服务启动、SQL 或迁移/备份恢复，也未触发 Actions。

实际预检复用本轮固定 main 最新中央入口/AGENTS、TODO、最新 Handover、LL、Registry、CJ-STD-001、协作规则及安全优先级；读取 Reusable 现行 README/INDEX/CONTRIBUTING/STANDARD/ADGF/RDC-STD-003，按 trust/ledger/Guest/supervisor/NO-START 查找，B4.8A G01 专用 supervisor 草稿（实际 Blob 7ed611b1457e9e20c4aae7a79c7b27a60f98b7a2）与 AWS 安装隔离、信任与实际命令合同不兼容；不假借历史 Hosted Run/Environment；复用 #192–200、R2/R3/R4、#179/#184 的相应证据与原始时限原则。

| Step | Draft PR | 固定 HEAD | Tree/parent | 新方法 |
|---|---|---|---|---|
| 1 | [#201](https://github.com/ccczzzh/CoupleJudge/pull/201) | `7caf4b6a08dadd62f16c4a98327daceb9629ab10` | `9ac75de5baf7257c74eb61439101ba648cbcbb5c` | 7/7 |
| 2 | [#202](https://github.com/ccczzzh/CoupleJudge/pull/202) | `e499ef8016bba00988d6ef5383d98ea88461cf6f` | `5a1ec7cbf8f23d267939f6d18f3ca02fa2ef1ecf` | 6/6 |
| 3 | [#203](https://github.com/ccczzzh/CoupleJudge/pull/203) | `c7cd1a9befd6966c3f31c18119b1ef3ddba3a829` | `edb689f8354eef83530ba7a6b8e67767588faf11` | 8/8 |
| 4 | [#204](https://github.com/ccczzzh/CoupleJudge/pull/204) 历史审核对象 | `cc885fc354ead8c91475d111b92622d01c8baa37` | `a15937f11422703b3990dffe94fb9fd9e385ebc4` | 7/7（原版） |

- Step 1：Root-owned literal trust directory, exact external enrollment digest, policy/ledger/expected-pins bytes, per-role evidence IDs and expiry/metadata/ancestry; reuses #192/#197 actual Ed25519. No enrollment/real signer trust or Grant.
- Step 2：Read-only pinned single coordinator ledger inspection and external boot/challenge/expiry/high-water digest comparison; preserve torn marker and stop; reused #198/#199. No external witness authentication, real rollback exclusion or actual consumption.
- Step 3：Bounded fixed read-only Guest command set, exact Debian13/PID1/boot/original time pin, raw inventory/audit/systemd results, path/trigger/helper observations and explicit partial prefix on collection failure. Actual capture not performed; no supervisor, installation or network actions.
- Step 4：Original transcript intake using #200 fixed 65-command order, exact environment/expected exits, monotonic original deadline, original stdout/stderr lengths and SHA, six trace source originals, n.preflight/guard/post comparator; no continuity proof or live dispatch. Both ingress stops remain unchanged.

原始开发证据（仅公开代码和合成输出，无私有记录）：
- [AWS_TRUST_INGRESS_RESULTS.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_TRUST_INGRESS_RESULTS.txt)
- [AWS_TRUST_INGRESS_RESULTS_PY313.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_TRUST_INGRESS_RESULTS_PY313.txt)
- [AWS_COORDINATOR_READBACK_RESULTS.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_COORDINATOR_READBACK_RESULTS.txt)
- [AWS_COORDINATOR_READBACK_RESULTS_PY313.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_COORDINATOR_READBACK_RESULTS_PY313.txt)
- [AWS_GUEST_READBACK_INITIAL_RESULTS.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_GUEST_READBACK_INITIAL_RESULTS.txt)
- [AWS_GUEST_READBACK_RESULTS.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_GUEST_READBACK_RESULTS.txt)
- [AWS_GUEST_READBACK_RESULTS_PY313.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_GUEST_READBACK_RESULTS_PY313.txt)
- [AWS_INSTALL_HANDOFF_RESULTS.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_INSTALL_HANDOFF_RESULTS.txt)
- [AWS_INSTALL_HANDOFF_RESULTS_PY313.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_INSTALL_HANDOFF_RESULTS_PY313.txt)

### 实机准备及停止门禁

1. Owner 单独批准具体真实信任来源、独立签发者三角色实际身份/密钥托管，生成固定 enrolled policy/pins/anchor 和受信外部 enrollment hash；禁止在公开仓保存私钥/secret/真实 AWS 标识；未获取真实独立角色时保持 HOLD，不以 AI 内容或自签描述代替实际信任。只读代码默认不登记/签发。
2. 外部选定唯一持久协调器、实际隔离/持久介质/高水位见证绑定、独立保全；比对新观察的同一 ledger/snapshot/boot/challenge，不能证明未来无管理员回滚或克隆。必须在消费前有外部仲裁及异常隔离实证；未知保留、禁止重试/复制/自动重建。旧离线 reservation 不作为真正授权消费。
3. 重新评估独立 AWS 空机演练必要性，Owner 单独批准当前 Free Plan/实际余额/资源 ID 及新绝对生命周期，重新绑定新 Source/Recovery 真实 IID、Guest 身份、密钥、控制面/IMDS、Guest 当前包 inventory、helper/trigger、unit/nftables/网络/路径等全部读回。只在单独批准的时间窗运行固定只读采集；任何未知或额外权限/工具/状态漂移 HOLD，关闭窗口。不从已退出双机继承运行身份。
4. 先独立审核实际同 Guest supervisor 的进程树、固定命令/文件 ingress、原始时限、真实安装专用授权及一次性消费、全程 guard/进程/socket/journal/网络/trigger 记录。当前字节匹配只表示原始资料对应，未判定完整连续 NO-START；仅在所有实际前置、Owner 协同授权通过才可能提交独立安装申请；安装后的实际 NO-START 再由独立审核方按全部实机原件确认。禁启动 Engine、镜像加载、迁移及恢复；未知结果禁止自动清理、停止 nftables 或重跑。

待审后停止离线重复开发；须另行获得真实独立签发者信任锚/密钥托管、外部可验证高水位主体及唯一持久协调器（包括克隆/崩溃/回滚排除）、实际 AWS 控制面/IID/Guest 绑定、独立批准的原始限时和执行 supervisor、实际连续区间证据与六包依赖/trigger 闭包。旧双机已退出，不重开；旧账单实际回读待完成。实际 _trusted_ingress 和 _require_trusted_filesystem_ingress 保持无条件 HOLD，不以只读采集或字节匹配替代安装 NO-START 实机验收。后续独立 EC2/预算/期限/退出申请必须重新批准；旧 Hosted/B4 不变。 P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。


### 2026-12-24｜#203–204 原始证据限定补正

Owner 转交 23:12 UTC 独立报告：#201 `7caf4b6a08dadd62f16c4a98327daceb9629ab10`、#202 `e499ef8016bba00988d6ef5383d98ea88461cf6f` PASS_SCOPED（不重审）；原 #203 `c7cd1a9befd6966c3f31c18119b1ef3ddba3a829`、原 #204 `cc885fc354ead8c91475d111b92622d01c8baa37` / Tree `a15937f11422703b3990dffe94fb9fd9e385ebc4` CHANGES_REQUIRED。最小修正：#203 `5ece8feb959555c2706f3326e1ca583e5085d750` / Tree `98b5c0dfb5a87fd328c44096c553b45f36342d3e` 保留已采集原始 stdout/stderr，inventory/Base64/命令失败或后续观察无法完成均显式 UNKNOWN_NO_RETRY，前缀保留专用状态，禁止包装为完整采集；#204 代码补正 `e1c18c9af01421dde0f9e25a75b7078ececebeb3` / Tree `2e2f2d9d2fea5a6554777ec97b085e18883e860d`，以 #203 原始 capture 字节、独立摘要、同 boot/window/原截止、完整 command receipt、inventory 原始解析及 helper/trigger/path/unit 比对绑定 preflight；两个组件仍无实际信任或执行授权。开发定向 11/11 + 10/10（原8+7中受影响回归15、新增6；Python 3.12.16 和本地3.13.5同一21方法，不累计）；#201/202 13项复用，不重跑，原记录和测试输出保留。仅改变两个候选，不修改历史固定运行 pin，不新建 P0。完整四步联合 HOLD，限定复审待定；实际 Main `ff4697e8afff275f50d7ef03678c7016b71ad15a` 不变。旧 AWS 已退出且实际账单待回读；不创建资源、签发/消费真实 Grant、安装/启动/加载镜像/执行SQL/迁移/恢复、触发Actions或发布。

原 #203/#204 测试证据保持不变。代码补正 HEAD/Tree 如上；最终文档同步提交以远端 PR 实际 HEAD/Tree 为准，不自引用。新增证据：
- [AWS_GUEST_READBACK_REMEDIATION_RESULTS.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_GUEST_READBACK_REMEDIATION_RESULTS.txt)
- [AWS_GUEST_READBACK_REMEDIATION_RESULTS_PY313.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_GUEST_READBACK_REMEDIATION_RESULTS_PY313.txt)
- [AWS_INSTALL_HANDOFF_REMEDIATION_RESULTS.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_INSTALL_HANDOFF_REMEDIATION_RESULTS.txt)
- [AWS_INSTALL_HANDOFF_REMEDIATION_RESULTS_PY313.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/AWS_INSTALL_HANDOFF_REMEDIATION_RESULTS_PY313.txt)


## 2026-12-24｜P0-26 四项真实运行前置准备与最小决策

#201–204 修正后联合限定独立复审 PASS_SCOPED；Owner 23:25:11 UTC 明确批准固定顺序合并。实际 Main `a988f145cf3979b29fd6849c43645053ffb9574f` / Tree `19b6e7be3df6bc99424ca58fa715511b6867ab0e`，4/4 合并 Tree 与 28/28 最终变更路径 Blob 真实回读匹配；Registry 2.33 为1029条，既有1021项逐条保留。21项受影响方法为开发方测试（同一集合两个 Python 版本，不累计），#201/202 13项历史方法复用。独立复审为固定源码与证据范围，不声称独立测试运行或 CI PASS。

| 已合并 PR | 固定审查 HEAD | 实际 Merge SHA | 实际 Tree |
|---|---|---|---|
| [#201](https://github.com/ccczzzh/CoupleJudge/pull/201) | `7caf4b6a08dadd62f16c4a98327daceb9629ab10` | `54e542b0e6edf09c3754be4cd935da2b93d2786e` | `9ac75de5baf7257c74eb61439101ba648cbcbb5c` |
| [#202](https://github.com/ccczzzh/CoupleJudge/pull/202) | `e499ef8016bba00988d6ef5383d98ea88461cf6f` | `40498527731da371fedbc66979cf38a4c4022910` | `5a1ec7cbf8f23d267939f6d18f3ca02fa2ef1ecf` |
| [#203](https://github.com/ccczzzh/CoupleJudge/pull/203) | `5ece8feb959555c2706f3326e1ca583e5085d750` | `c26a2d1a2bfb15db0c9c266b675a81eade51923c` | `98b5c0dfb5a87fd328c44096c553b45f36342d3e` |
| [#204](https://github.com/ccczzzh/CoupleJudge/pull/204) | `0a5a1f2acd24660d45368163f13e55bcb37ca6fe` | `a988f145cf3979b29fd6849c43645053ffb9574f` | `19b6e7be3df6bc99424ca58fa715511b6867ab0e` |

Owner 23:35 UTC 批准连续完成四项 P0-26 真实运行准备（仅方案/准备，不授权实施）：(1) 三角色真实信任/单 Owner 例外决策；(2) 持久协调器与外部防重放见证；(3) 同 Guest supervisor 及安装分阶段准入合同；(4) 新双机成本、身份、限时与退出审批草案。四项准备已交付同一限定文档候选，尚未独立复审、未获实际配置或运行授权；无新源码、无新 P0、无重复测试。真实签发者/外部权威账本/实机执行 ingress 与新 AWS 前置 HOLD。

### 0. 准备范围与复用决定

固定基线 Main `a988f145cf3979b29fd6849c43645053ffb9574f`。按中央入口、AGENTS、TODO、最新 2026-12-24 Handover、LL 4.49、Registry 2.33、CJ-STD-001 v1.10、协作政策、Windows/Docker 规程、安全优先级和发行范围执行只读预检。公共资产库 README/INDEX/CONTRIBUTING/STANDARD、ADGF v1.0、RDC-STD-003 已读取；INDEX 按 supervisor、ledger、witness、signature、NO-START 等检索。历史 B4.8A supervisor 草稿（Blob `7ed611b1457e9e20c4aae7a79c7b27a60f98b7a2`）是 G01/应用业务 worker，不能充当 Debian 安装 supervisor；复用原始时限、父子进程、失败保留原则（#179/#184、CJ-LL-116/117/118/125），不改旧逻辑。现有签名、ledger、NO-START、镜像及证据 intake 直接复用；仅登记现有不能由模拟通过解决的实际依赖。无需重跑 R2/R3/R4、旧空机、#192–204。当前开放 Draft #105、#134 等不修改。单一协调写入者，四项准备相互依赖，合成一份实质方案增量和中央同步，非四个空 PR。无凭据、私有证据链接、AWS 真实账号/资源/网络值、私钥、实际 Grant 内容进入公开仓。

### 1. 真实签名信任与单 Owner 身份决策（P0，准备完成／真实信任 HOLD）

**复用：** #136（适用的既有 Hosted 单账号独立 AI 审核例外，仅其原范围）、#192、#197、#199、#201。现行 `aws_signature_verifier.py` 要求 role=request_authority/independent_reviewer/owner 三个互异 Ed25519 公钥及三个精确文档签名；`aws_trust_ingress.py` 要求外部选定的 enrollment SHA，身份引用各自不同、policy/ledger/expected-pins 实际 bytes 绑定、绝对根控路径 `/etc/couplejudge/p026-authority` 0700、四份文件0400、到期约束及前后回读。互异公钥或摘要并不能证明互异人或独立权限。现行单 Owner 协作安排未建立可独立签名的第二实际权威；未证明真实 Reviewer 签名能力，不能生成或假造该角色，不能用同一个人的三套密钥宣称独立。

**决策 A（原合同不变，优先安全）：** Owner 提供真实可独立持有 reviewer 签名密钥的审核者/可信签发服务及身份确认渠道；request 由指定协调者独立构造规范请求、Owner 独立最终批准，实际 key custody/角色重叠必须披露并符合现行政策。任何角色无法独立认证则 HOLD。分别生成适用 signing keys（不复用 SSH host/Owner SSH keys），秘密不交给 AI/GitHub/Guest；只记录 public key、fingerprint、challenge 签名原件、身份绑定记录及证据 SHA，交独立审核；外部 coordinator 自可靠来源取得 enrollment pin。任一角色替换、撤销、expiry、错误 key、同 key/同证据、请求或 review 修改均拒绝；真实 custody 未验收前不创建 policy、不签发 Grant。

**决策 B（单 Owner 现实备选，建议先让独立审查评估其可行性）：** 若确无可签名的独立审核主体，提出 *另行* 审核的 AWS 专项单 Owner 例外：独立 AI 会话真实核对固定 candidate 与原始证据，Owner 从本人已认证的交付渠道接收独立 review 原件并亲自对精确请求+review SHA+受限 scope 一次性签名。可保留 request coordinator 单独身份/机器密钥；Owner 确认 review 原件只证明 Owner 收取/确认事实，**不能假称 independent_reviewer 的真实独立数字签名**。与现行三签名合同不兼容，在原 guard 下仍必须 HOLD；需要 Owner 明确风险取舍、独立审查确认替代控制满足已有释放条件并批准最小合同/源码增量后才可实施。若独立签发是不可放弃的要求，B 不可用，不降级；不得直接绕过 verifier 或把 #136 例外扩展到 AWS。此方案不改变任何门禁、不生成真实 key。现阶段只要求 Owner 选择 A，或允许 B 进入限定合同评估（不等于批准 B 激活）。

**真实交付条目：** 固定信任材料与原始签名/角色身份、外部 enrollment hash、同一 exercise/challenge/expiry、签发权撤销与可信 verifier 的实际来源；独立审核覆盖复用 #197/#201 拒绝路径，而非重复已通过本地测试。严格私有证据渠道。

### 2. 唯一持久协调器、原子保留与外部 witness（P0，技术选型准备完成／真实外部权威 HOLD）

**复用：** #198/#199/#202、CJ-LL-116/117/118。现有 `aws_once_ledger.py` 原子独占 marker/record、fsync；#202 root-owned ledger snapshot、外部锚 SHA 与 boot/challenge、snapshot、observed_at/expiry（最长300秒）比对。只证明本机受限 fence 和同一外部输入，不排除快照回滚、克隆或被管理员重置。历史私有 GitHub 审计仓保存独立证据，**不**作为实际 Grant 原子消费数据库，不从当前分支不存在推断从未消费。

**选择：** 不新增常驻协调 EC2。推荐 Owner 控制面的一台明确指定的独占协调进程/设备（非 Source/Recovery），以外部条件写入证据存储作为唯一消费 authority 候选，Guest 无 AWS/私有仓凭据、IMDS 仍关闭；精确 authority account/region/资源 ID/权限/外部证据私有登记，尚未选定可用账户，不默认组织管理账户可写。比较：
- **DynamoDB 单区单表**：按唯一 `exercise_id/stage/scope`（hash 由固定 once 合同导出）原子条件创建；`attribute_not_exists` 只能为第一次成功，使用表主键强一致回读，不以 GSI、缓存或流代替。此为最小事务候选，但可以被无条件 Put/管理权限覆盖、删除/重建，此条件并非 IAM 自动强制；必须只有受审 coordinator 能发请求，拒绝其他写入者，外部独立保全实际 table/ARN/创建身份、挑战、记录 hash 和历史高水位，验证不可用/删表/恢复克隆/rollback 均 fail-closed；销毁原 table 不使旧授权重新可用。管理权限隔离和见证独立性无法证明则不选。官方：[条件写](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.ConditionExpressions.html) · [强一致回读](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.ReadConsistency.html) · [PutItem](https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_PutItem.html)。
- **S3 版本化条件写+Object Lock compliance**：若必须排除管理员直接删除已消费记录，评估只写一次的原始短记录版本，`If-None-Match: *` 及 bucket policy 强制条件写、拒绝删除及 delete marker，锁定版本、独立 pin bucket/account/version-id，检查全部相关版本和 retention；不是只用 current object（删除标记可令条件再成功），不是治理模式或普通版本控制。Compliance 模式不可提前删除/缩短，可能与48h全退出冲突，且账户删除或权限问题仍可能致不可访问。仅在 Owner 单独接受精确保留期限、费用、审批、验证及退出安排后可选；不得创建锁对象后才发现无法及时退出。官方：[条件写](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html) · [强制策略](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes-enforce.html) · [Object Lock 与删除标记](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-managing.html) · [Compliance 模式](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html)。
- 推荐优先**评估 DynamoDB**与独立外部见证是否可满足已批准威胁模型；若做不到管理员隔离/高水位防回滚，则 S3 stronger candidate 需另立确切保留/退出授权，或者 HOLD。不在本轮创建任何新服务，不将服务提供商能力文档当成当前账号已验证功能；不因为已有 AWS 就降低安全要求。

**最小一次性协议（设计，非上线代码）：** 前置签名及完整 pin 全部通过，绑定原始绝对时限、独占 coordinator 身份及同 Guest boot/会话挑战；在任何被授权 mutation dispatch 前，以服务端条件操作写不可复用的消费 marker，绑定原请求、review、Owner、计划、stage、资源、nonce、证据哈希、明确 expiry；同 exercise/stage 不能换 nonce/host 或另建表重新获得一次机会。独立 witness 从不同受信通道接收实际权威记录及高水位；核验后才允许同一不可克隆会话的单次发送；Guest 端还须在同一 generation 上原子拒绝重复，并绑定实际 command sequence、PID/cgroup 和原截止。不得从本地文件/旧 witness 重新获得执行资格。两台安装如分 Source/Recovery 授权需新独立 installation scope/once-domain 明确定义并审查；旧 G02 once-key 不可用作安装或替代切换 host 重新消费。历史 marker 保留为本地限定证据。
- 响应成功必须直接回读对应记录、验证独立 witness 而非仅凭 HTTP；条件冲突、timeout、断连、未知应答、权限漂移、读回与原件不符、clock/boot/identity 变化均立刻 `UNKNOWN_NO_RETRY`；读回只作证据，不重新 dispatch，包括成功写入但尚未发送的失败状态。选择 SDK 时核实 *实际* retry 配置（单次尝试，禁隐式重试；官方[SDK retries](https://docs.aws.amazon.com/sdkref/latest/guide/feature-retry-behavior.html)）。独立读回失败保留，不能自动 cleanup/重置，账户/表/证据版本不可自动替换。
- 真实验收：两个并发请求至多一个保留有效；抢占/重复/替代 nonce/跨主机 clone、重启、磁盘回滚、服务端记录不可读/删除/改名/版本 drift、网络 response lost、落盘后不可达、coordinator Crash 后 resume 等最小增量负向案例均无第二次写/dispatch。外部 witness/账本自身完整性必须被独立核实；无可信 witness 或 root 可静默回滚时仍 HOLD。测试仅用新精确获准 synthetic challenge 和不发生写业务的专用 ledger，另批；本次不执行任何一项。

### 3. 实际同 Guest supervisor 与 NO-START 阶段准入（P0，最小接线合同准备完成／代码和实际执行 HOLD）

**复用：** #194 R3/R4 guards、#200 `aws_install_executor.py`、#203 `aws_guest_readback.py`、#204 `aws_install_evidence_handoff.py`；#179/#184 原期限与私有有界传递，#105 固定源码、#195 OCI 及 R2/R4 实际字节 6包57,390,584B 证据。#200 的两处 `_trusted_ingress` 与 `_require_trusted_filesystem_ingress` 当前均 unconditional HOLD，不允许任意 host callback、uid=0、Python fixture、env flag 或开一个 SSH shell 当作 live authority；#203 只读收集本身不是 supervisor，#204 原始字节绑定不是连续无启动证明。

**真实实现前最小设计选择：** 采用独立的、实际新 Debian Guest 上由 Owner 另行批准的单一 root-controlled supervisor，利用现有 native systemd/cgroup 与固定进程/FD 边界（不得先起长期 Docker/额外 daemon）；外部 coordinator 仅给一次有明确角色和窗口的密封受限请求，通过经核实的固定传输入口送达，不能让 Guest 使用 IAM 密钥。必须有受信 root-only 入口、同一 root-only 文件写 ingress、独占所有权、无任意调用者、进程树/运行组及 PID starttime/boot/clock 绑定、命令 argv/executable/loader/interpreter/config/path ancestry pin、固定 env、cap、流式原始 stdout/stderr/exit（异常也保留）、绝对截止外部 watchdog；同一次 supervisor 上下文所有入口共用已验证授权、不能靠标志或 patch 私有函数解锁。系统服务由 PID1 启动可能不在 installer cgroup 内，故只核对 installer 进程树不等于系统无启动。确认原生完整事件来源可用且受信、预先测 recorder 不漏失/overflow、不被安装维护脚本控制；无法证明完整则 HOLD，不能只用轮询或最终状态替代事件。无原始事件来源、可信 supervisor 或合适工具时不为通过而临时安装未审依赖。
- **授权分层（必要缺口）：** 当前 #192 `STAGE=G02_SYNTHETIC_0009_RESTORE_0010`，`evaluate_candidate` 绑定签发后 ≤1800秒且≤新 T0+48h，仅是非激活 G02 计划，不是安装批准。实际准备只读窗口/固定软件交付须有 Owner 授权；创建 staging、policy、marker、drop-in、mask 及模拟也会改变 Guest，须另有精确 guard+simulation 专项批准和一次性边界；看到实际 guard+simulation 完全符合后才允许提交单独的安装 authority。#200 现有流程在 `consume_install_approval` 前先准备 guards/模拟；不可将一个晚到的 install 批准追认为前面所有 mutation 的授权。需在独立审核后仅做必要的专用 ingress、前后分段和时限接线；真实 install 及后续 workload 的 scope/consume 不互换，不能提前签发可能依赖安装结果的完整 G02 Grant。上层完整 deadline 不因子步骤/窗口/重试重置。
- **连续记录覆盖：** 外层监督/原始 interval 必须从 *第一项 staging/guard 写入之前* 开始，覆盖 #200 全部65条固定命令及写入前后观察，到最后 mask/回读、完整 transcript 密封止；现有 `begin_interval_capture` 位于实际 dpkg install 前，不能覆盖早期 guard 写入，故必须由真实外层 recorder 提供完整证据，#204 manifest 验证整个真实 interval。60秒单命令 cap ×65 只是各自上限，并非总时限预算（3900秒 > 原30分钟级别），实际批准前须明确按剩余单调时钟扣除真实采集/传输/停止预留，不能逐命令增加窗口；可用时间不足则不开始，未知停止不自动重跑。批准前离线完成 supervisor 代码最小增量的独立审核，再在有独立授权的新空机做只读 capability 与故障隔离验证。
- **预检与制品：** 新两台完整 #203 capture，Source 历史缺失的 libgmp10/libmnl0/libnftnl11/libxtables12/libedit2 及全库存闭包要现场实核，Recovery 337项历史库存只参考。确认六包、四 unit、helpers、全部 maintainer/trigger、libc-bin/man-db reference-only 不安装、Python 四候选独立授权。SFTP transfer-only server-side restriction、无 shell/跨目录写、专用上传目录与短时 Owner /32 管理通道须另审；实际交付文件逐字节读回，不能仅信任 SHA 文本。禁止从公网拉包或启用宽 egress。
- **guard+simulation 审核：** policy-rc.d 返回101，四 unit 持久/运行时 mask+独立 ConditionPathExists marker/drop-in；安装脚本可能尝试 unmask/enable/start，预先证明 helper 路径、masked-state、触发器、维护脚本、原始网络/nftables ruleset 和所有四 unit/pending jobs/process/socket/alias 初始状态。#200 精确六包装载/顺序，模拟输出实际变更集合（无额外升级/移除/包、无自动依赖下载安装）与固定 plan 完全对应。模拟/guard 只在自身审批内；任何异常保留原件和 guards、退出隔离，不 blind stop/restart/reload nftables（ExecStop 会 flush ruleset）、不删路径或重试。
- **实际安装验收：** 与 #204 原始 capture 的外部摘要及同 boot/window/deadline 一致；实际六 trace originals（dpkg trigger、systemd journal、process/socket、guard path、network rule/route、supervisor）完整、无遗漏/截断/接收失序，原始 stdout/stderr/hash、实际 argv/exec receipt、空 job/无 daemon/no socket/no default Engine，整个区间 guard+marker 无禁区启动，结束后重施精确 masks/disable，读取实际 package inventory、工具 bytes、Group/GID、triggers、网络未漂移；独立审核原件后只签 installation NO-START PASS_SCOPED。任意丢失/超时/进程逃逸/不可确认均 HOLD，保留现场，禁止自动停止其他服务或清理。未验收实际 supervisor、守卫、最小安装入口；本次不执行命令，不安装任何软件。
- NO-START 后还须 separate Engine generation/独占写入/TOCTOU、OCI manifest/config/Image ID/layers 实际 build、B4 历史 pin 不换不绕过、Helper/SQL/0009→0010、H3/G02、备份恢复授权；不提前跨门禁。旧 Hosted Run 不冒充 AWS。

### 4. 新 Source / Recovery AWS 空机与费用/期限/退出申请草案（P0，申请准备完成／尚未授权创建）

**复用：** #191 设计，已经通过的历史独立 Source/Recovery 首启和隔离管理窗口及退出证明。历史 T0 2026-12-23 16:05:44 UTC / 原截止2026-12-25 16:05:44 UTC 已关闭，指定实例/卷/ENI/VPC 退出 PASS_SCOPED，默认 VPC 保留；实际计费/credit 尚待回读。旧资源、IID、boot ID、地址和授权不能复用，旧截止不可重置。
- **先于任何创建**：Owner 重新回读两个 Project Account、Billing/Free Plan 未启用 Advanced/Paid，余额建议≥$10，当前 SKU/region prices、Free Plan eligibility、剩余期限、只读 quota/现存资源/路由冲突。当前没有实际新账单、可用 quota、第三服务或可用性证据；若 Free Plan 受限不可升级绕过。官方 [AWS Free Tier plans](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier-plans.html) · [FAQ](https://aws.amazon.com/free/free-tier-faqs/)。若 coordinator 采用新增服务，必须先分别核对其 Free Plan、实际费率、限制、保留/退出及具体授权；不在基础双机费用内默认免费。先完成1–3项架构、真实信任可行性和实际 supervisor 候选独立审核，避免机器启动后继续耗费等待开发。
- **候选资源上限：** 仅两 Project 各一台 t3.small Debian 13 amd64（官方 Debian AMI Owner、FreeTierEligible、product code、当前可用及独立历史审查仍须按实际 AMI 和 SKU 重新读回），London eu-west-2 两不同 physical AZ ID；每台20GiB encrypted gp3、baseline 3000 IOPS/125 MiB/s、CPU standard、DeleteOnTermination 及主 ENI DeleteOnTermination、IMDSv2 first boot only 后按已验收设计关闭 IPv4/IPv6 与 tags，SSM auto-management disabled 需新读回。专用不重叠 CIDR/VPC、SG 初始 inbound/egress empty、route local-only；默认 VPC/IAM/KMS 不修改，无 NAT/EIP/公网 DB/广域 egress。管理窗口仅 Owner 当时 /32、短时临时 IGW/route/SSH、严格 pin host key，结束退出会话→撤销 ingress→删除精确 /32 route→释放公网 IPv4→核对 VPC 无公网 IPv4/EIP→detach/delete IGW；不得保留开放窗口。新 AMI 若仍为旧精确固定 candidate 可复用旧设计与 MIME 结构审核，实际 MIME、signed IID、签名证书、boot/host key、EBS/ENI/AZ/SG/SSM/IMDS 仍须按新实例验证；[AWS IID 验签说明](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/verify-iid.html) · [区域证书](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/regions-certs.html)。仅审批必要变化，不盲重跑历史已关闭资源。Guest 两次不得同时开启管理窗口。
- **预算计算（仅历史12-23 Owner price观察，非实时报价）：** EC2 $0.0236/台小时×2×48=$2.2656；gp3 $0.0928/GiB-month×40×48/720≈$0.2475（30日估计）；公开 IPv4 定价 [AWS VPC pricing](https://aws.amazon.com/vpc/pricing/) $0.005/IP-hour，保守双台48h 上界 $0.48，实际只在短窗可能更低。基础保守合计约 **$2.99**（未扣 credits 未含实际流量、税或其他服务；[EBS pricing](https://aws.amazon.com/ebs/pricing/) 仅支持按 provisioned capacity 计价方式，地域具体单价必须重新回读）。建议本次双机 credits 消耗预算≤$5，证实余额≥$10，不是自动费用硬限；账号/流量/新服务预计超过批准额、较快消耗、价格未知均不开始，预算提醒不是强制关机。实际最终账单单独读回，绝不宣称零费用。
- **新时间界限（仅建议）：** 所有前置通过且 Owner 明确批准才定新 exercise T0=第一笔实际新专用资源创建的时间（从含网络资源的最早时间保守计）；绝对 ≤T0+48h，不继承/延长历史截止。新资源阶段设置 T0+24h 继续/退出评估、T0+36h 不再开启新的变更阶段，预留最多12h完整退出证据；如不能按时完成则停止新工作并取得/执行精确退出授权，不运行工作负载。外部协调账本保留不得与批准的退出期限冲突，若确需独立持久证据资源须提前单独批准精确保留/退出策略和成本；无授权不保留计费资源。每次批准管理窗口 ≤30分钟（读回窗口建议20分钟），真实 guard/安装/测量分别有原始时限及单次批准，不把新开窗当作全局时限重置。
- **提交新资源批准时必须给 Owner**：账单 readback/eligibility/报价、目标账户与 physical AZ、精确资源配置与上限、拟采集的证据和拟写 API 授权清单、开始/停止/退出时间、管理公网 & no egress、Owner-only key custody、IAM 部分不可确认时 HOLD、异常处理和终止风险（空机、永久删除根盘须明确）。实际创建后先 exact resource IDs / tags 绑定、两账户分开 CloudShell、只创建批准范围；安装/Grant/SQL/数据库/迁移不包含于此空机批准。退出先签具体 instance/volume/ENI/VPC 等精确删除和不保留盘数据许可；错误 target/account 在写 API 前 fail-close；最终回读 terminated、卷/ENI gone、专用资源0，默认 VPC 保留；归档原始 stdout/CloudShell transcript、IDs、hash与账单分开跟踪。不得自动触发资源、创建付费项目或延长旧期限。

### 5. 本轮结束与 Owner / 独立审查决策

| 准备步骤 | 准备状态 | 真实验收状态 / 下一门禁 |
|---|---|---|
| 1 角色信任 | 方案A/B、证据清单完成 | 真实独立签发者 HOLD；Owner 决定维持A或仅评估B，独立合同审查 |
| 2 外部协调 | 条件写/外部 witness 最小方案及反例矩阵完成 | 权威主体/实际服务可用性、独占/anti-rollback HOLD；选型及授权另批 |
| 3 supervisor | 最小接线、命令阶段与原始覆盖要求完成 | 受信双 ingress、stage 专用授权合同、实际 watcher/capability HOLD，先做必要真实接线审查，不重复 Mock |
| 4 双机申请 | 成本计算/新 T0/配置/退出草案完成 | 新账单/额度、当期价格、实际资源批准/身份均 HOLD；先不启动机器 |

**本轮建议先批准评估真实授权 A/B 和外部 authority，而不是先租机器。** 联合独立只读审核此文档范围，明确是否认可可行性与最小实施路径；不签发执行门禁，不创建任何真实资源或密钥，未改变现行代码，未测试/重跑任何历史测试（只读资料/源码与此前固定证据核对）。每项必须有实际证明后才可申请下一具体操作。工时 64–109 / 70–121 h 条件预测不变（实际 UNKNOWN、预算 TBD；以上费用是独立基础双机情景非实际支出）；不以计划完成虚减现场工时。日终前置仍 PENDING，E-drive、独立恢复未实测。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。


## 2026-12-25｜单 Owner B 合同限定评估与外部 authority 选型停点

Owner 于 2026-12-25 00:07:21 UTC 仅批准评估 B（不批准替代合同生效、源码/策略修改、实际密钥或 Grant）。此前独立复审固定 [PR #205](https://github.com/ccczzzh/CoupleJudge/pull/205) HEAD `04f73edf988989156ebee59d3aa70f8ccb6087a3` / Tree `5ba8d427bd2ed46aea1a604629b14c16e02fc5be`：方案1、3、4及六份中央文件/Registry 2.34 PASS_SCOPED；方案2 HOLD（外部实际 authority/witness 尚未建立）。保持 Draft 并复用已通过结论，只提出 B 的最小独立合同评估及外部权威选择缺口。实际 Main `a988f145cf3979b29fd6849c43645053ffb9574f` 不变。

### 1. 最小必要性、历史复用及不可等效之处

前置核对实际 Main/AGENTS/中央入口/TODO/Registry/LL/最新 Handover/协作政策及现有 verifier、ledger、trust ingress、install executor。沿用上一固定候选的 Reusable 检索及 CJ-LL-111/116/117/118/125/133，未发现可直接复用的 AWS 单 Owner 真实签名执行合同。复用 [#136](https://github.com/ccczzzh/CoupleJudge/pull/136) 的独立 AI 会话＋Owner 一次授权理念；实际 #136 固定合并改动是 Hosted Protected Environment 取消第二个 GitHub 身份强制审批，保留可信 Workflow/Run/Environment 和平台 secret 释放，**不**构成 AWS reviewer 数字签名的替代权限。复用 #192、#197/#199/#201 的 canonical bytes、精确 pins、Ed25519 verifier、role policy、root-owned trust loader、expiry、历史一次性合同；#198/#202 local marker 与 witness 比对只作本机证据，#203/204 原始 capture 和安装 handoff 只作实际原件可验证要求。不得把 GitHub 审核评论、AI 文本、普通 SHA 或同 Owner 控制的不同密钥声明为 independently signed review。

现有 A 实际 SOURCE：`aws_signature_verifier.py` Blob `c9e9d865fd02f5f7d9434df3d37f25400736ee2c`，`aws_authorization.py` Blob `965fc11d4aa405aabb9c33d61a646f91c97b29b2`、`aws_trust_ingress.py` Blob `f7d40d5ea947df35d438030f3b0da054bdb3c5e4`。A 严格三角色、公钥互异、签名及原始 evidence bytes 验证；`STAGE=G02_SYNTHETIC_0009_RESTORE_0010` 和已签 review/owner scope、原时限吻合。B 不能以生成第三个自控 key、Owner 代签 reviewer 或将 review hash 当签名的方式通过现有 A。Owner 授权此次是**评估**，不批准例外本身。

### 2. B 的限定替代合同（提案，不修改 A、不激活任何入口）

**风险差异与可行性结论：** B 可形成受限合成安装场景的 Owner-attested-review 方案。保留实际未参与开发/修改的独立 AI 会话审查、Owner 从实际获准渠道收到完整原件并逐项确认、进程/代码/云资源隔离、一次性外部权威、原截止和真实连续记录。机器可验证 Owner 签名及其对明确原件的确认，而**不能自行证明独立审核者真实身份、独立私钥或报告作者的密码学签名**。Owner 签名不能证明他未制作/修改报告。与 A 不技术等效；如果项目要求独立审核者的数字签名或防恶意 Owner，这个方案不可接受，继续 HOLD，不能降级。只有 Owner 单独明确接受这项差异、独立评估人确认剩余风险在隔离合成 scope 内可接受并准予最小合同整改后，才可起新的实施候选。用户真实/生产数据、发布和 G02 正式业务执行继续适用原规则，不自动推广 B。

| 输入/主体 | 最小拟议要求（非实际 key 或授权） | verifier 可断言 / 不可断言 |
|---|---|---|
| 固定 Request 原件 | 由选定的独立协调进程构造，保留 `attempt=1`、exercise、明确 stage、固定 Source/Recovery 真实 pins、精确代码/制品/plan、host boot/challenge、绝对截止、policy/enrollment/authority anchor；request coordinator 专用签名 key，根控不外传，Owner 另外持有 final key。 | 数字签名来自复核过的 key；不证明两台设备或两个人独立，私钥泄漏/身份不明即 HOLD。 |
| Independent AI Review 原件 | 未参与候选编写的另外会话基于实际固定对象检验；保留其从既有授权渠道获得的原始完整报告的不可替换 hash、source reference（隐私证据只入私有）、reviewed_at、精确 request_sha256 与实际 review 批准的 stage/pins/scope；报告要求明确该阶段执行边界，既有 offline PASS_SCOPED 不能当作真实执行审核。 | 可比较原件、hash、时序、字段；不声明 AI 真实签名/身份或独立控制账号。缺实际独立报告、不符、模糊或审查范围不足即 HOLD。 |
| Owner 最终确认 | Owner 本地独占最终 signing key（非 SSH key，非代理保存、不得入 Guest/GitHub/chat；未创建）。在回读版本、真实身份、原件、剩余时间、阶段及外部 authority 后，以新隔离 domain 的规范 Ed25519 预映像签署 request hash、review 原件 hash、review receipt hash、角色+policy/enrollment/authority pin、scope/stage、challenge、expires，显式记录 `OWNER_ATTESTED_REVIEW_NOT_REVIEWER_SIGNATURE` 并准确声明审批内容。Owner 仍须独立具体批准允许的变更与风险；本次未签名。 | 证明经认证 Owner 对这些具体 bytes 签名，不证明原审核者签名或报告真实性；真实身份/custody/撤销要另审。 |

**最小源码合同边界（尚未批准开发）：** 为 B 使用显式新 version/domain/policy 指定的窄 scope，明确不同于 A、不可回退、不可通过把签名角色删减使旧 A 接受 B。新物件可复用 canonical/strict duplicate-key rejection、`hex64`/签名比较/真实 evidence byte-bound、原时钟、path/ledger 检查，但保留 A 的三个 roles、原 G02 入口和两个 install ingress 的无条件 HOLD。外部 policy pin 不能来自请求方，根控独占材料、key lifecycle、正向 revoke/drift/expiry 需实证；不得向公开仓或 provider 服务传私钥、凭据、账户身份、真实报告或数据。发布新合同之前须由独立审查明确最小影响，并由 Owner 单独决定是否实施（本次只评估）。

**范围与顺序：** 优先评估限定于新空 Guest 的 6包 NO-START 合成安装前置（非生产、无业务数据），把只读/传输、guard+simulation 写入、正式 install 分成三个不可互换的 scope，前两阶段验收原件齐备后才签下一阶段请求；每一阶段精确 host pair/target role、attempt、immutable plan 和一次性域需在新合同定义，不用旧 `G02_SYNTHETIC_0009_RESTORE_0010` 当安装许可。一次性 key 由独立选定 authority 与 exercise/stage/target-slot 固定绑定；同一 slot 不因任意新 nonce、重新发 request、换 host/boot、重开窗而拿到第二次资格。Source 与 Recovery 如分开安装应分别预先固定 slot、授权和身份，源通过后才提出恢复；未知时仍封存且禁止自动恢复。新原始期限不超过获准短窗口和新外部生命周期，时钟/队列/recorder 等预留超限不进入；系统启动和后置实际 NO-START 另独立审查，不能由 B 审批本身替代。

**最小独立验收矩阵（计划，未执行）：** 正向仅证明 approved B contract 原件与两个真实签名匹配；拒绝缺报告或未覆盖真实 stage、来源不清或 same-developer review、review/raw/Owner/request/key/policy/enrollment/authority pin 篡改、错版本/角色/域、过期/未来或时钟倒退、scope drift、重放、改 challenge/host/plan、A/B 混用、私钥/签名来源不可确认、旧 G02 grant/sample/mock 替代及任何失败后重试。对于报告实际独立性不能自动验证的分支，记录明确证据等级，依赖真实 independent session review 及 Owner 原件确认，不设计一条永远 PASS 的布尔捷径。B 仍然依赖外部真实见证、真实安装 supervisor/最小权限和 continuous NO-START 原件、真实 Guest 身份，均未建立。

### 3. 继续限定评估外部 authority（步骤2 HOLD 原因：单 Owner 不是独立控制主体）

当前只读依据：[DynamoDB Write condition](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.ConditionExpressions.html)、[IAM supported actions/condition keys](https://docs.aws.amazon.com/service-authorization/latest/reference/list_dynamodb.html)、[strongly consistent read](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.ReadConsistency.html)。DynamoDB 的 PutItem 授权允许创建或替换 item，公布的 PutItem IAM condition keys 中没有强制请求具备 `attribute_not_exists` 的通用表达式键；能够调用 PutItem 的非受控程序可能不使用条件写。限制 key prefix/attributes 和删除权限还不能防 administrator 改策略、重建/restore table；独立高水位原件若也由同一个可变 authority 控制，仍可能一起回滚。此前 #205 HOLD 不能凭同 Owner 管理 GitHub/本机两个存储即解除。若 Owner 能提供不同控制主体的真实 witness、可信外部根/限制策略、有独立持久 proof，可另选单区 DynamoDB+该 witness；现无 such actual evidence。

**在当前单 Owner 情况下的优先评估建议（不是选型授权）：** 考虑用 *一个* 独立于两台 Guest 及其本地磁盘的 S3 conditional-create/versioned WORM service 作为权威 marker 及高水位来源，避免 DynamoDB 再叠加一个没有独立性的见证存储。只有实际独立评审接受由 AWS provider enforcement 提供不可删除旧版本的边界、并确定符合当前 privileged rollback 威胁模型，才能继续。公开官方文档证实 [If-None-Match conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)、[policy enforcement](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes-enforce.html)、[Lock compliance](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html)、[delete marker/retention caveats](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-managing.html)；不证明具体 Free Plan、Account、bucket 或权限已有。Compliance 保护指定 version、不可提前删改或缩短，普通 delete marker/新版本仍可能出现，不能仅检查 current HEAD。Guest 无 AWS 凭据，Owner approval key offline，真正 authority and restricted coordinator actor must be verified independently of request/Guest. 不允许自动 rollover 到新 bucket/account 或取得另一 version 替代旧记录。保留条目最小只含摘要/范围/sequence/receipt 元数据，不放用户数据、私钥、完整 review 或敏感原件；有具体隐私与费用约束后再审。

**如获批准评估 S3，最小协议边界：** 预先外部固定 account/bucket/region/key namespace、versioning/lock config 和 policy bytes、principal/retention/cutoff。仅受信独占协调器单次条件创建固定 stage/slot key（要求 `If-None-Match: *`，checksum、明确 compliance retention，验证 provider response 和 version ID、全部历史版本及 delete marker、实际 retention 等），拒绝权限漂移/多 version/marker/任何历史消费；原版本在保留期内不可删除提供外部历史见证，但不能把只有本地保存的 expected bucket ID 或当前 object 存在当真权限证明。写前/写后强一致实际 readback 和独立高水位保全（来源/认证方式须另核实）、拒绝任何不完整 inventory、SDK retry=1 与未知停止。测试并发冲突、恶意缺条件写、delete marker 后条件成功的反例、版本覆盖/复用、权限改变、锁配置撤销/缩短失败、全历史不可读、coordinator reboot/clone/rollback、网络响应丢失、权威重建、clock expiry，均不准再次 dispatch。对于可任意编辑 policy 或控制 coordinator/Guest root 的敌手，云存储锁不能阻止其直接 bypass verifier/发送操作；必须明确实际权限边界及外部验证方式，不得悄悄放宽此前管理员/rollback 排除条件。若需要抗恶意 Owner、独立账号管理者未取得或 provider WORM 不足，仍 HOLD，而非通过单 Owner B 自行移除该要求。

**保留/退出冲突：** 不实际开通 Object Lock 或写锁版本。需先核验当前 Free Plan 服务/价格与 IAM 能力，明确最晚 grant+receipt expiry 必须早于 retention 截止，且 retention 期满后留足独立核对/完整删除的时间；例如设计评估候选新 48h 生命周期，全部授权截止≤T0+36h，短记录不可删除保留至所有授权过期并可完成末端核验的已批准时刻，且能在新绝对退出前完成专项保留资源退出。无可行 retention 窗口、不接受不可提前解锁/费用风险或不能取得实际版本证据则不选 S3。严禁把历史已退出 AWS 的 T0 延长；新 authority/bucket 创建先于双机时须明确其自身独立生命周期，不通过先创建 coordinator 绕过整体费用/退出门禁。只有另行授权具体非生产合成 authority capability 验证后才可能实测；此次无 AWS 操作。

### 4. 停止点与下一项 Owner 决策

1. 按此次授权，B 已完成限定技术可行性讨论，待独立审查 B 的差异、stage 及最小合同边界；本次未批准未来实施。若独立审查坚持三数字签名/独立账号控制，B 保持 HOLD。不得将 Owner 此次选择用于 key/signing/Grant。
2. 外部协调仍 HOLD。需 Owner **另行选择仅评估** S3 合规版本锁是否满足现有威胁模型（推荐，尚不创建），或提供 DynamoDB 的真实独立 witness/权限主体与绑定证据。若没有可独立保全的真实权威且 provider WORM 不足，停止本路线，复用上述分析，不再加 Mock。
3. 原 #205 方案3/4 PASS_SCOPED 保留、不重审；真实 supervisor 与新 Guest 入口仍须单独授权，机器不提前启动。当前只更新现有 Draft 的必要文档范围，Registry 2.34 无技术身份变化，保留原1030项；历史独立报告固定对象保留。无新源码、无密钥、无测试、无云服务读写、无运行或合并。工时64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD 不变。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

## 2026-12-25 S3 外部协调器限定可行性评估

Owner 2026-12-25 00:37:08 UTC 仅批准评估 S3 方案，不批准任何 AWS 读取、资源创建、Object Lock 启用、写入/锁定对象、权限或密钥配置、费用承诺及真实运行。固定前一 Draft HEAD `ec653a1bd128b7bc4bcd9f1d5a50e3653a208fc0` / Tree `841cf1f84760fdaf89a932e0a69e2856332f6cd2`；实际 Main `a988f145cf3979b29fd6849c43645053ffb9574f`。本轮仅针对 #205 方案2 的外部权威选择及前轮 B 的依赖边界，不重复方案1/3/4 PASS_SCOPED、#192–204、R2/R3/R4 或 AWS 退出审查。

### 1. 技术选择及威胁边界

**结论：CONDITIONAL_DESIGN_ONLY / ACTUAL_AUTHORITY_HOLD。** 推荐将单个专用 S3 general-purpose bucket（versioning enabled、Object Lock COMPLIANCE）作为优先候选，替代独立 DynamoDB + 第二 witness 的组合，而非再引入两个服务。AWS 有条件写、版本锁和服务端保留日期策略使该设计优于只有条件表达式的 DynamoDB 单表。但 S3 不是独立 reviewer、授权签发者或可信执行器，也不是万能分布式锁。

- [条件写与并发](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)：同 key 当前存在时条件创建失败；当前若是 delete marker 可再创建。故只保护 current key 不够。
- [Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) / [配置](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-configure.html)：COMPLIANCE 保护已锁的具体 version，保留期结束前不可删除或缩短（AWS 说明删除关联账户是例外）；新版本及 delete marker 仍能出现。启用后该 bucket 无法关闭 Object Lock/暂停 versioning；严禁在默认或已有业务 bucket 上试验。
- [Bucket policy root 例外](https://docs.aws.amazon.com/AmazonS3/latest/API/API_DeleteBucketPolicy.html)：bucket owner root 可对 policy 执行 Get/Put/Delete，即使本 bucket policy 明示拒绝；AWS Organizations 或 VPC endpoint policy 的额外真实控制边界需另证。历史组织 SCP 查询 AccessDenied，不能假定 SCP 存在或保护已实施。S3 WORM 提供实际服务端历史保全边界，不能替代外部信任锚或排除完全控制 authority 与执行器的恶意 Owner。
- 需独立审查确认适用的威胁模型：防 Guest / 本地账本克隆、崩溃、重启、回滚与受限协调器重复请求；受信顶层账户/控制面、外部授权来源及可信 supervisor 尚需实际核验。若原合同要求防恶意共同 Owner/账号管理员或拒绝非独立信任根，则没有足够依据选择 B+S3 激活，维持 HOLD。不得把“Owner 同意”替代该安全论证。

### 2. 最小 authority/protocol 合同（非执行稿）

| 边界 | 候选要求 / 待证 |
|---|---|
| Authority enrollment | 外部固定 account/region/bucket owner/名称、唯一 exercise ID 和预先批准 slot 集合、authority epoch、固定 anchor 原始摘要、version ID、retention 与绝对时限、策略/role/SDK identity hash；真实 enrollment 必须由被审请求及两台 Guest 之外的可信来源保全。anchor 未建立前禁止消费；anchor 不存在/换桶/换账户/换角色、无法回读时不从空状态自动初始化。不能由同一份被回滚的磁盘或用户输入证明 epoch。 |
| 单次 reservation | canonical domain-separated slot key = SHA-256(canonical authority epoch + exercise + stage + target slot)，独立预订而非调用方随意生成。原始 request/review/Owner、policy/plan/Guest/window/expiry 摘要放入最小 canonical receipt，改变 nonce/boot/request 不获得第二个 slot。禁止向云存储写入私钥、凭据、报告正文或用户数据。 |
| 读前检查 | 使用真实受信 coordinator 的短时凭据，明确区域和 ExpectedBucketOwner，验证固定 anchor/version 及配置/权限、时间、完整历史。ListObjectVersions 遍历 Version 与 DeleteMarker，使用两个 continuation marker 直至 IsTruncated=false，精确匹配 key（Prefix 不作等值判断）；空历史仅表示当前观察到未消费，仍须固定 enrollment。发现任何版本/marker、权限漂移、页不全或无法证明身份，一律停止；多个分页不是跨请求事务快照。 |
| 原子操作 | 只允许一次单体小 PutObject（SigV4、If-None-Match: *、显式 COMPLIANCE、固定 UTC RetainUntilDate、SSE-S3、SHA256 校验）。[PutObject](https://docs.aws.amazon.com/AmazonS3/latest/API/API_PutObject.html) 对锁对象还要求 Content-MD5 或 SDK checksum algorithm header；候选采用 SHA256 算法+对应 checksum，不能只用 ETag。禁止 multipart/copy/无条件覆盖/自动重试。所有前置先于 reservation；409、412、403、404、网络断开、超时、结果不完整均退出 HOLD/UNKNOWN_NO_RETRY，不重发、不换 key、不自动回滚。 |
| 读后检查 | 只有该次成功响应、非空非 null version ID、原始 response/request IDs、exact-version GET 原件 SHA256 和字段、GetObjectRetention 的 COMPLIANCE 与固定时间、完整历史唯一版本且无 marker、配置/anchor 仍一致，及原始时限余量均成立才可能产生当次限定 dispatch 资格。不是 S3 服务签署的业务 Grant。进程崩溃、ack 丢失或此前已有成功记录，不得 resume dispatch；标记保留到 expiry 且人工只读复核，不删除。 |
| 权限 & TOCTOU | [Enforce conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes-enforce.html) / [S3 IAM keys](https://docs.aws.amazon.com/service-authorization/latest/reference/list_s3.html) 提供 s3:if-none-match（String）、s3:object-lock-mode（String）、s3:object-lock-retain-until-date（Date）、remaining-retention-days（Numeric），候选必须用显式 Deny 拒绝缺条件、非 *、非 COMPLIANCE、缺失或不等于固定绝对 retention；注意 PutObjectRetention 授权也涉及单独 retention 操作，实际 policy 需同时限制其日期/模式并证明不能延长或改写出窗。只允许固定 key/role，禁止 DeleteObject/DeleteObjectVersion、合法/事件 hold、ACL/标签/配置/复制/生命周期/多部分上传、任意 S3 其他写入给 coordinator；无 multipart exemption，不把 allow 示例误当全局 deny。管理角色和最终退出角色分离、只在另批窗口；Guest 与 Owner offline signer 均不获存储写权限。政策不能防拥有策略管理权限的对手，检查前后配置也非原子 fencing。真实执行 ingress 必须只接受受信 coordinator 的适用阶段授权并绑定同一实际 Guest/window；否则不能宣称抗 TOCTOU 或 exactly-once effect。 |
| 生命周期 | [AWS S3 consistency](https://docs.aws.amazon.com/AmazonS3/latest/userguide/) 说明对象 PUT/DELETE 读后强一致，初次启用 versioning 有传播建议等待；[ListObjectVersions](https://docs.aws.amazon.com/AmazonS3/latest/API/API_ListObjectVersions.html) 给出 owner 检查与分页；真实相同配置上的能力测试是必要条件。短时凭据、配置和 anchor 失效、clock drift、provider/网络不可用即 HOLD。过期前不允许同 slot 重发，过期后所有入口绝对拒绝旧 exercise，即使锁后删除或 bucket 同名重建也不能恢复资格。 |

### 3. 时间、隐私与费用可行性

历史 Source/Recovery 已退出，旧 T0/期限不得重置；本轮没有新 T0。若日后单独批准新整体48h试验，必须把包括 authority 创建的最早已授权资源变更定为新 T0（不为 EC2/新 window 滚动重置）。仅供评审的上限示例：T0+24h 检查、T0+36h 全部操作及 Grant/receipt dispatch 资格最迟到期、T0+40h 固定 retention 截止（非滚动按天保留），T0+48h 精确退出绝对期限，保留至少4h核查和8h解锁后退出空间。任何更早的阶段/Guest deadline 优先；新操作不得挤占退出时间。候选必须实际确认短至小时的 timestamp 及 Date 条件生效（不依赖按天取整的 remaining-days），避免默认 retention、legal/event hold 或无上限 PutObjectRetention。若只能选超过退出期限的锁期、费用边界不能接受、lock 后无法按时退出或未知是否成功，必须保持 HOLD。提前退出不能提前删除仍在锁期内的版本，停止写入并保全证据；不可承诺云服务故障下保证准时删除，另设 Owner 决策与异常残留跟踪，不自动延长原时限。

只有合成目录及少量短摘要对象，专用 bucket 不含业务数据，不跨区域复制，不启用付费附加功能、KMS 自有密钥、NAT、额外账号或其他服务；优先 SSE-S3 以避免自有 KMS key 丢失导致不可读（[AWS Object Lock 注意事项](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-managing.html)）。实际 Free Plan、London 对应服务权限、S3 Standard 每 GB-month/请求/传输费率和剩余额度未核实；[官方价格](https://aws.amazon.com/s3/pricing/) / [Free Tier](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier.html) 仅供评估，不能证明具体账户可用或无费用。按预先确切 slot 数、对象上限、最大分页/请求数与最长保留计算独立成本上限，含失败请求及超期残留风险；不满足已批准整体预算时不实施。无费用承诺。

### 4. 仅待限定独立审核与后续真实验证（未运行测试）

| 风险 | 最小实际验收（须后续具体授权） |
|---|---|
| 单次/重放 | 同一个固定新 slot 并行条件请求只获一个成功、读取可见该唯一锁定版本；复用旧 epoch、改 nonce/boot、丢 ACK、重启/克隆/回滚后不再 dispatch。负向测试使用专用合成测试 slot，不能消费正式 Grant。 |
| 政策与锁 | 实际受限 role 无条件写、wrong mode/date、缺日期、multipart/copy、DeleteObject/Version、配置变更、hold/延长应被拒；固定 COMPLIANCE version 在锁期中不可删/缩短。用单独经核准的测试对象验证，不对实际 ledger 造成 marker 或不可退出状态。核对配置原件、实际权限、权限漂移、完整版本历史、checksum/retention/readback，拒绝额外 version/marker 与分页不全。 |
| 外部根与时限 | 独立固定 authority anchor、真实 actor/scope/session 和 supervisor 的接线证据；不存在独立根、权限无法确认或管理员威胁无法满足均 HOLD；验证48h约束及保留截止后的 exact-version/marker/专用 bucket 退出，回读所有批准资源和费用；不扩大为运行安全验收。 |

**停止点：** 本轮只交付 S3 方案与明确可行条件。独立审查仅核对 #205 B 合同增量与 S3 增量（前轮方案1/3/4 既有范围不重审），首先判断是否接受上述威胁模型以及固定 retention/限时设计；如不接受，不创建资源且不继续叠加 Mock。如接受，仍需 Owner 单独批准最小非生产合成 capability 验证、风险/实际账户/费用/绝对期限/退出协议，再进入后续真实测试；实际安装、Grant、G02 另行申请。保持原 A 或 G02 verifier、ledger 及 install ingress，未改任何代码/Workflow、未签发密钥、未执行测试、未访问 AWS 账户、未合并或修改运行授权。Registry 2.34 原1030项保留，无新技术身份。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD 不变。

## 2026-12-25 B 最小实施合同草案

**授权与基线：** Owner 于 11:58 UTC 转交独立审核（固定 [#205](https://github.com/ccczzzh/CoupleJudge/pull/205) HEAD `59bb0acc0b94b9020a06bc029c0d6f4479d8fd5b` / Tree `d33a1ff9cc369b405874182c805b3d52da675139`），B 设计 PASS_SCOPED、S3 外部 authority HOLD。实际 Main `a988f145cf3979b29fd6849c43645053ffb9574f`。11:59:25 UTC Owner 明确接受限定差异，并仅批准准备最小实施合同设计供独立审核：Owner 对真实独立 AI 审核原件的确认不是 reviewer 数字签名，也不证明 reviewer 密钥或独立人类控制。只考虑非生产、合成安装前置；不将该差异推广至正式 G02、生产或发布，也不接受由同一 AI 开发并自审。尚须独立审核确认风险/实施合同可接受及后续实际独立授权。不是源码、密钥、Grant、S3 或运行批准。S3 保持 HOLD。

### 1. 复用边界及最小改动计划（本轮不实施）

固定 Main 的有效组件均保留；不再重写旧授权或安装流程：

| 已有组件（固定 Main 路径；Blob） | 复用与保留 |
|---|---|
| `HostedMySQLOffline/aws_authorization.py` `965fc11d4aa405aabb9c33d61a646f91c97b29b2` | 复用严格 canonical evidence、适用 AWS host identity 形状、chronology 与原时限 helper；现有 STAGE 为 G02，不能直接将其 `evaluate_candidate()` 的成功转换为 B 安装许可。 |
| `aws_signature_verifier.py` `c9e9d865fd02f5f7d9434df3d37f25400736ee2c` | 复用已审 `cryptography` Ed25519 verify/byte digest 机制和异常拒绝，不修改三角色 ROLES、旧签名域或旧 verifier；不可用 B 角色调用旧接口。 |
| `aws_trust_ingress.py` `f7d40d5ea947df35d438030f3b0da054bdb3c5e4`、#198/#202 | 复用 root-only O_NOFOLLOW / fstat / readback 和既有 ledger / witness 比较；旧三角色 enrollment 不替换；根控目录、当地时钟、外部 authority 未证明，本地原子 marker 不等于持久外部消费。 |
| `aws_install_no_start.py` `170a413a4758f0265e1a05a6ed7969cd1e4bac1e`、`aws_install_executor.py` `3d05e7924e8ccab24d444bda30e470fd3174eb9e` | 复用六包实际 byte pins/计划、完整依赖/guard/simulation/NO-START 比较器和固定命令；当前 `_execute` 在 `consume_install_approval` 之前已经执行 staging/guard/simulation，不能简单把 B 检查插入该消费点便授权全部前序写入。两个 trusted-ingress 入口和 live HOLD 保留。 |
| #203 `aws_guest_readback.py`、#204 `aws_install_evidence_handoff.py` `e2b062b6d2b204aa9f5d915b4bebe801d76d94e0` | 复用已受审原始 capture、同源绑定、partial/UNKNOWN_NO_RETRY 证据及 install 验收；不把来自调用者的哈希、prepared plan 或通过的离线比较当作真实 supervisor receipt。 |

未来经另行审批实施时，仅新增显式 B 非激活合同比较与必要受影响定向测试，优先一个小模块（候选名称 `aws_owner_attested_install_authorization.py`）；已有通用严格解析、字节校验、Ed25519 验证、路径与证据检查直接复用，必要提取纯 helper 需证明 A 行为不变，不复制整个旧 verifier 或扩大依赖。后续真实受信阶段执行接线另审，本轮既不改 `_execute`、也不提供 live dispatch、key generator、签发工具、默认配置、模拟 authority 或可执行命令。以设计验收后再批准源码实施为停点。

### 2. 候选 B V1 精确合同（待独立审核，不是现有代码）

静态 scope `AWS_SYNTHETIC_SIX_DEB_NO_START_INSTALL_PREPARATION_ONLY`，evidence grade `OWNER_ATTESTED_REVIEW_NOT_REVIEWER_SIGNATURE`。schema 常量分别为 `CJ_P026_B_INSTALL_POLICY_V1`、`CJ_P026_B_INSTALL_ENROLLMENT_V1`、`CJ_P026_B_INSTALL_EXPECTED_PINS_V1`、`CJ_P026_B_INSTALL_REQUEST_V1`、`CJ_P026_B_INSTALL_REVIEW_RECEIPT_V1`、`CJ_P026_B_INSTALL_OWNER_ATTESTATION_V1`、`CJ_P026_B_INSTALL_ED25519_V1`、`CJ_P026_B_INSTALL_SLOT_V1`。所有结构均严格 exact-field canonical UTF-8 JSON（既有 `canonical` / `json_object` / `digest` 约定，拒绝 duplicate keys、额外/缺失字段、错误类型及非规范字节；摘要为 lowercase hex SHA256，时间整数 UTC epoch；无浮点/隐式 cast/宽松 alias）。结构化记录使用现有 MAX_GRANT/适用 enrollment 上限；原始 report/Owner 原件单份≤既有 MAX_EVIDENCE_BYTES（4 MiB）；较大的 #203/204 原始 capture/trace 使用其已审独立字节上限及固定 manifest，不套用小 Grant 限额、不截断原件。固定非空二进制签名为 64 bytes；两枚 Ed25519 公钥为不同 32 bytes，角色仅 `request_authority` / `owner`，不设置 reviewer key、假签名、伪 role 或 `reviewer_verified=true`。

| 原始对象 | 精确顶层字段（候选）及约束 |
|---|---|
| Policy | schema, scope, evidence_grade, risk_acceptance_sha256, ledger_anchor_sha256, slot_manifest_sha256, role_keys。role_keys 仅两角色固定 key；risk acceptance 绑定经独立审核的 B 限定风险合同及 Owner 原始确认，不是本次设计通过即生效；实际批准范围不得由请求选择。 |
| Enrollment | schema, scope, policy_sha256, ledger_anchor_sha256, slot_manifest_sha256, expected_pins_sha256, role_identity_evidence, review_channel_binding_sha256, not_before, expires。两个不同 role identity 原始摘要，review channel/source 原件另有可验证固定 pin（不等同 reviewer public key）；trusted coordinator 在 request 之外固定本 enrollment digest，不能从前置请求任意选择；根控路径复用 read-only 检查，不覆盖 A 目录内旧合同。 |
| Expected pins | schema, scope, exercise_id, authority_epoch_sha256, slot_manifest_sha256, source_host, recovery_host, target_role, stage, boot_id_sha256, window_binding_sha256, installation_manifest_sha256, exact_stage_plan_sha256, previous_stage_evidence_sha256。host 复用既有 HOST fields，只允许两个获批的不同账户/物理 AZ/实例/根卷/ENI/独立 Host Key；真实控制面、IID、Guest/Boot 证据必须原始校验并与独立 enrollment 一致。slot_manifest 原件列出此次 exercise 预先批准的 target+stage 全部允许组合及依赖，禁止由 request 或重新开窗增加 slot。所有阶段使用同一批准的真实 host pair 和绑定 source/recovery，禁止历史退出身份。READBACK 所需身份原件是此前已验收的新空机 bootstrap/Guest 身份，不要求尚未采集的安装前 inventory；其 previous_stage_evidence_sha256 指该实际首启身份验收，而非空值/虚构 preflight。其他两阶段指经独立通过的前一阶段原始证据和固定真实性 receipt。各阶段可有单独新 enrollment/expected pins 以绑定真实 evidence/window，但 external epoch/slot_manifest/固定 host 均不得因此更换；单一 exercise 权威在本地磁盘外。 |
| Request | schema, scope, evidence_grade, exercise_id, authority_epoch_sha256, stage, target_role, attempt, challenge_sha256, policy_sha256, enrollment_sha256, expected_pins_sha256, slot_manifest_sha256, requested_at, expires。attempt 精确整数1；nonce/challenge 仅用于同次证明，不构成新 slot；固定 stage/window/evidence/plan/host 全部通过 expected pins 摘要绑定。请求先经真实 request authority 签名，再交独立审核。 |
| Review receipt（无 reviewer 签名） | schema, scope, evidence_grade, request_sha256, policy_sha256, enrollment_sha256, stage, target_role, decision, reviewed_at, review_evidence_sha256, review_channel_binding_sha256。decision 仅 `PASS_SCOPED_B_INSTALL_STAGE_PLAN`；真实独立 reviewer 对当前 request、固定原件、stage/target/风险和适用前置进行审核。receipt 是报告交付与范围结构化记录，不是数字签名；必须保留真实私有报告原件和经 Owner 核认的独立会话/交付证据。不能由 developer 自填 PASS 替代，也不能从聊天中猜测原文真实性。 |
| Owner attestation | schema, scope, evidence_grade, request_sha256, review_receipt_sha256, review_evidence_sha256, owner_decision_evidence_sha256, policy_sha256, enrollment_sha256, authority_epoch_sha256, stage, target_role, challenge_sha256, decision, issued_at, expires。decision 仅 `AUTHORIZE_B_STAGE_ONCE_OWNER_ATTESTED_REVIEW`；实际 Owner 原始决策单独留存，须明确同一 request/receipt/report 原件及阶段、窗口、风险、截止，摘要匹配且 distinct from review evidence；Owner 离线 key 在该原件确认后签署 attestation。不得把本次选择“批准实施合同设计”或此前一般管理窗口授权当作真实 stage approval。 |

签名 preimage（候选）：canonical JSON 精确字段 `schema=CJ_P026_B_INSTALL_ED25519_V1, role, document_schema, document_sha256, policy_sha256, enrollment_sha256`。request role 只签 request schema、owner role 只签 owner-attestation schema；各自原始文档 SHA256 与被核验 raw bytes、外部 policy/enrollment pin 对齐。receipt 与 report 由 Owner attestation hash 同时绑定，不产生第三签名。B schema 不被 A 接受，A 不被 B 接受；不存在自动 fallback、版本转换或 common role omission。校验先进行外部材料与实际字节读取、exact schema/fields、固定 scope、role/key/enrollment/authority distinctness、完整实际 evidence 比对、严格前后顺序，再进行两个签名验证及同一阶段资格比较；任何异常、缺原件、权限不明、来源不明即 HOLD。只返回不可执行 immutable comparison，`runtime_authorization=HOLD, grant_consumed=false, installation_acceptance=HOLD`，没有真实消费或 lease 属性。

### 3. 阶段、时钟及防重复

| 固定 stage | 仅允许的未来范围 | 前置和明确禁止 |
|---|---|---|
| `READBACK` | 新空机、同 Guest 的既有 #203 只读前置检查/原始 evidence 采集；SFTP 另有独立 transfer-only 服务端验收和专项批准 | 已批准实际 bootstrap 身份/window，原始 host/boot identity，独立审核与 Owner 单次授权；无 guard 写入、无 dpkg/安装、无软件启动、无任意 shell 扩权。 |
| `GUARD_SIMULATION` | 六包已验证的专用 staging、四个 unit 的 policy/marker/mask/condition、限定检查和固定 package-manager simulation | 同一真实 host 与完整 READBACK PASS_SCOPED、准确包库存/依赖闭包、SFTP 单独验收、原始 evidence/new current readback；在第一个 staging/guard 写入之前消费独立阶段授权；外部 recorder 必须早于首写启动。明确不调用实际安装命令、不加载镜像或启动服务。 |
| `INSTALL_NO_START` | 单个固定 target 的六包限定离线 NO-START 安装及已批准必要 post-readback；不含 Python 四包 | 前一阶段完整 guard/simulation 原件独立验收通过，复核实际状态、staged bytes、guard、helper/trigger 及原始 supervisor/时限连续性；在实际安装前单次消费本阶段授权。仅使用受信同 Guest 执行 ingress。不得重复前一阶段写入或通过重建 guard/重试恢复未知安装；不得启动 Docker/containerd/MySQL 或 G02。 |

每次只能使用当时批准的一项 stage 和一个 target slot；Source 先于 Recovery，Recovery 安装阶段须取得 Source 安装实机限定通过原件。两组不因重新登录、启动、修改 boot/nonce/challenge、重新签发或换 scope 获得第二次资格。当前 #200 的 _execute 把 guard 与安装同一函数内连续执行；真正实施必须先设计一个受审的窄阶段 checkpoint（已有 command/guard/post comparator 优先复用），不能在第二阶段重新调用从 pristine 状态开始的整个 _execute。任何跨窗口转换需同实际 Boot、保留现有 guard/continuous capture 原件、重新核验 live state 和独立授权；不能通过重开窗口重置截止。若固定计划与已装 guard 状态无法复用，则 HOLD，不清理/重装。

`slot key = SHA256(canonical({schema: CJ_P026_B_INSTALL_SLOT_V1, authority_epoch_sha256, exercise_id, stage, target_role}))`，由独立固定 authority / slot_manifest 限制；不得加入可变的 nonce/boot/enrollment/window 改变同一 slot。外部 authority 未成立时仅能离线比较，不能仅凭 #198 本地 marker 推进真实操作。未来唯一协调器在全部 stage 前置验证后、首个对应副作用前，仅进行一次受信 reservation，并绑定实际 receipt/host/window/exact plan/authority version；已消费、冲突、响应未知、超时、崩溃、部分结果、所有权/身份漂移一律 HOLD/UNKNOWN_NO_RETRY。S3 方案2仍 HOLD，不能由 B 通过替代其信任或实际并发验收；真实 execution ingress 必须拒绝无有效原始 reservation 的调用，原始 receipt 丢失不恢复 dispatch。日志只保存最小摘要与状态，私有证据留获准渠道。

时间要求：外部 exercise 以最早批准新 authority/资源变更为原始 T0；新 T0 尚未生成，本次历史48h不复用。请求起始、独立 reviewer 报告时间、Owner 原始确认/签署按严格顺序，`T0 <= enrollment.not_before <= requested_at <= reviewed_at < issued_at <= now < expires <= min(issued_at+1800, enrollment.expires, approved stage/window deadline, exercise operation cutoff)`；request 与 Owner expiry 必须精确一致，并预留既有 JOB_RESERVE，禁止未来 timestamp/过期、clock rollback、modification 或以本地时间漂移放宽边界。以可信原始 wall-clock 与单调 deadline 同时限界，重读 enrollment/authority/actual Guest/window；不能把 per-command 60s 当作重新计时，外层总 deadline（含 recorder、证据读回与撤离余量）不足即拒绝。原 #205 候选 +36h 操作截止/+40h retention/+48h full exit 仅方案，不是已批准实际时限。任一早期限优先。

### 4. 最小实施验收计划（仅设计，未运行）

独立 reviewer 优先复用 #197–204 已通过的严格解析/原件/签名/ledger/NO-START 设计与历史证据，不做全量重跑。未来经批准的最小新测试：单个 valid synthetic B comparison（不同两角色公钥/签名及 unsigned authentic-report-shaped fixture 只作形状，不证明独立实际来源）；role/key/域/版本/旧 A↔B 拒绝；非规范/dup/错 shape/长度/bytes；原件或 policy/enrollment/authority/receipt/expected pins/签名替换；无 report/Owner approval、错 review grade/decision、两角色证据相同、错 stage/target/window/slot/attempt/host/boot/prior proof；future/expired/drift/deadline reserve；stage scope 与 mutation ordering（guard 首写前授权、真实安装前不同授权）；same slot 改 nonce/重开窗/重新签发/未知结果不得重复；返回结构始终 HOLD 且无 live ingress；仅受影响旧 A verifier regression（若纯 helper 有实质改动）。先由独立审核确认这个小范围足够，再决定具体源码与测试清单，未运行或改变任何当前测试。

**S3 独立事项不关闭：** [AWS Projects 账户模式](https://docs.aws.amazon.com/accounts/latest/reference/sign-up-for-aws.html) 区分 Builder ID Owner/实际 administrator role 与通常所述 bucket-account root；AWS 管理的组织策略及两个 project 不证明独立人类控制或具体 S3 权限。[AWS Settings Spend Limit](https://docs.aws.amazon.com/accounts/latest/reference/create-spend-limit.html) 需要 Paid Plan；[Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/bcm-lite-use-budget.html) 数据通常有8–12h滞后，不是8h清理窗口的强制成本上限。未来单独评估时须实际核查 account/role/policy/feature/Free Plan，固定资源、请求/字节数量及外部计时、实际费率；RetainUntil 仅代表版本可以删除，须指定 exit actor 在获准窗口实际删除 exact versions、markers、bucket 并原始回读；不依赖 Lifecycle 到点完成。不启用 Advanced Features 或 Paid Plan。当前不创建连接或资源，不批准进一步 S3 实施，也不把 Owner 接受 B 的签名差异当作接受恶意管理员威胁。

**停止点：** 将本次 B 最小合同草案提交独立审核，判断 schema/角色/原件/阶段消费、与既有 A/G02/执行器隔离及风险接受是否合适；只有独立设计 PASS_SCOPED 后 Owner 再决定是否批准最小非激活源码实施。实际 trust enrollment、独立报告来源、S3 external authority、真实 supervisor 和 Guest 安装前置保持 HOLD，不开启新资源。旧审核及 #192–204 等复用。无新源码/Workflow、无测试、无 AWS 或运行操作、无密钥/Grant、无合并。Registry 2.34 原1030项保留。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD。

## 2026-12-25 B 非激活比较候选

Owner 于 12:24 UTC 转交 #205 固定 HEAD `fc75fcf975f9ee238d13e9f45d1f3dd31a589203` / Tree `67f0d0cabe49805b284fa27e8dac74a1e5259a49` 的独立报告：PASS_SCOPED — B MINIMAL IMPLEMENTATION CONTRACT DESIGN ONLY；追加三项实施验收要求（同 slot 并发/响应丢失不重复；缺失/无效/过期/已消费阶段授权零相应副作用；完整原始 reservation 绑定）。S3 外部权威仍 HOLD，#205 保持 Draft。12:31:12 UTC Owner 单独批准仅 B 最小非激活比较模块及必要定向测试，不实施真实 reservation/dispatch、安装或 AWS。实际 Main `a988f145cf3979b29fd6849c43645053ffb9574f` 不变。本候选单独叠加 Draft（基于 #205 固定设计 HEAD，而不是提升 #205 状态），保留旧 A/G02、trusted ingress、旧执行器、Workflow 和历史证据。

### 实际交付

仅新增一个非激活比较模块、一份测试、三份原始测试输出；复用固定 Main 的 `authorization.py`、`aws_authorization.py`、`aws_signature_verifier.py`、`aws_install_no_start.py` 实际源码，固定 Blob 独立回算一致。未编辑这些源文件。新增 B 独立 schema、scope/grade、两角色 Ed25519 验证、精确原始证据及 enrollment/policy/slot/window/host/plan/previous proof pin、Recovery 所需 Source acceptance reference、original deadline/chronology 与固定 slot key、完整 reservation reference 字节比较（重新验证原始 inputs，不信任伪造 dataclass）、不可执行冻结 comparison；`activate_live()` 无条件 HOLD。未配置任何真实密钥或信任源，测试使用公开的固定合成种子仅在进程内生成 fixture 签名；不含真实账户、凭据、私钥或真实审核原件。附加 anchor、window、slot manifest、prior reference、Source acceptance reference 和 reservation reference 的 exact-field 子结构明确为离线参考，不证明其外部来源/真实内容；本轮不实现 actual authority/provider 或 consume。

| 文件 | 实际长度 (B) | SHA-256 | Git Blob |
|---|---:|---|---|
| [`aws_owner_attested_install_authorization.py`](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/aws_owner_attested_install_authorization.py) | 18428 | `f72082df2404831e45427aaac7f249d07125f316b1e1097f955ac367b74d593d` | `1b204b9123a167f5f10490eb8d3307385f0e675d` |
| [`test_aws_owner_attested_install_authorization.py`](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_aws_owner_attested_install_authorization.py) | 16975 | `fa2e86a9e3e634d8caea22d0cb7c25d78dd747f466f7a1b60cdabd567bad2665` | `1b3b2b33e8c0aca4c055d7e7637cbc20842be61d` |
| [`B_OWNER_ATTESTED_INITIAL_RESULTS.txt`](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/B_OWNER_ATTESTED_INITIAL_RESULTS.txt) | 2449 | `069a0e188af8f0fe661f0e01876b1ac5c8d82113ac728a91d517086f742df879` | `cd1f4a9b379997abb65db98b6fbbc57266c732f1` |
| [`B_OWNER_ATTESTED_RESULTS.txt`](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/B_OWNER_ATTESTED_RESULTS.txt) | 2660 | `1c95089ae3f64d002db80a09b972c20e23d5c1f79ec87f1b47e64cc71d2398c0` | `60754e73cc4e14d204aa51c02602f9847fb1f08b` |
| [`B_OWNER_ATTESTED_RESULTS_PY313.txt`](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/B_OWNER_ATTESTED_RESULTS_PY313.txt) | 2659 | `ce3276aad7aadc7e2592bb00edf8042d208c6d7bc23311b25555fe561d6afea8` | `05c650e27a3a0de33ff922365c2e2341a6ca2e72` |

Python 3.12.16 / cryptography 50.0.0、Python 3.13.5 / cryptography 43.0.0：最终相同 15/15 个定向 unittest 方法均 exit 0，不累计为30；新增模块和测试 AST 2/2。保留首轮14/14原始结果（开发方本地 3.12.16），后续新增 role evidence/review receipt 拒绝方法、扩充缺失、过期授权及 live-effect call 断言再执行最终15项。无 GitHub CI 运行、无重新执行历史已审测试、无真实环境/安装操作。

### 三项未来验收的真实边界

1. 离线固定 slot 证明同一 exercise/stage/target 更换 challenge 与签名得到相同 slot；不实现原子写入，不证明并发双消费、响应丢失、崩溃/回滚后 exactly-once。复用 #198 已审本地单协调器证据；真实 S3 同 slot 并发及故障需要独立 authority 和实际授权，不为此添加新的假账本或重写旧 A ledger。
2. 纯比较模块无 staging/file/command/dispatch 实现；测试在 DENY、缺原件、过期、缺签名等情况下确认观察到零 open/mkdir/subprocess.run，并证明即使给 `activate_live` 匹配 reference 也拒绝。实际旧执行器副作用未测，已消费需要真实 authority；未来 guard 首写前和实际安装前的两个独立 checkpoint 不可跳过。
3. reservation reference 比较精确绑定 request、Owner attestation、review receipt、review 原件、host/window/exact plan/previous proof、policy/enrollment、authority anchor/epoch/version、两个签名及 expiry。测试逐字段替换并以攻击者重新计算的 reference SHA 仍拒绝，且重核原始 Owner 原件。仅是离线原件/字段绑定；不能验证 S3 真实 version/写入、history 或 consumption。

所有返回仅 HOLD、grant_consumed=false，不提供可执行 lease。实际主体身份、独立 reviewer 原件来源、真实外部 Enrollment、S3 外部 authority/原子 reservation、受信 supervisor 与 Guest ingress、SFTP 服务端、实际依赖/trigger/四 guard/NO-START 全程证据仍未成立。不得激活或以局部通过替代正式 G02。Registry 2.35 仅追加5个 OBSERVED_UNAPPROVED 文件引用，原1030逐条保留；日终与 E-drive 恢复仍 PENDING，实际工时 UNKNOWN、64–109 / 70–121 h 条件预测、预算 TBD。下一步仅独立固定源码及测试增量审查；#205/本候选均未合并，未改变既有门禁：P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

## 2026-12-26 S3 单次消费与 Supervisor 绑定合同补正

### 范围与证据等级

2026-12-26 — Owner 转交限定可信 Owner / S3 设计独立审核 CHANGES_REQUIRED（仅设计）：限定非生产可信 Owner 方向获认可，但 reservation 单次创建不等于单次消费、真实 Supervisor 身份绑定未闭合。Owner 10:32 UTC 仅批准两项最小合同补正。双 Project 先前 Owner 只读回读 FREE ACTIVE、36/36 模拟 allowed，额度原值及账户身份仅留私有渠道，未独立复算原件；模拟不覆盖 RCP，不证明实际最小权限或账单结清。现仅提交叠加 Draft 文档增量供独立复审，#205/#206 固定候选保持；不修改源码、测试、Workflow、Registry 或运行门禁，不执行 AWS、Grant、安装/启动、SQL、迁移、恢复。

固定基线 [实际 Main](https://github.com/ccczzzh/CoupleJudge/commit/a988f145cf3979b29fd6849c43645053ffb9574f)、[#205](https://github.com/ccczzzh/CoupleJudge/pull/205) HEAD `fc75fcf975f9ee238d13e9f45d1f3dd31a589203` / Tree `67f0d0cabe49805b284fa27e8dac74a1e5259a49`、[#206](https://github.com/ccczzzh/CoupleJudge/pull/206) HEAD `026a3a0fe269e3c32b2526395799d7212bebe3fb` / Tree `4792829a62c9fdd595dfe73ed606be252f62642a`。前轮 B 的设计及非激活比较 PASS_SCOPED 继续有效；本轮仅处理审核的 P0-01、P0-02，编号是既有 P0-26 内审核检查点，不新增全局 P0。P0-03 权限/marker 和 P0-04 退出/未知状态是既定现场验收，不重复设计。

仅适用无真实用户数据、非生产六包 NO-START 前置合成演练；可信 Owner/管理面、可信实际 supervisor 是待独立复审的假设，而非已批准执行条件。外置 anchor 由 Owner 在 Guest、协调器和可回滚磁盘之外保全；不冒充独立第三方信任锚或 reviewer 数字签名；保留 `OWNER_ATTESTED_REVIEW_NOT_REVIEWER_SIGNATURE`。不防恶意 Owner / 顶层管理面被攻陷、目标 Guest root 或可信 supervisor 被完全控制而直接造成任意本机效果。风险正式接受、实际认证机制、权限与现场能力仍须单独通过；不变更旧 A 或正式 G02 合同。

复用 [#198](https://github.com/ccczzzh/CoupleJudge/pull/198) `aws_once_ledger.py`（本地独占与未知后不可重试，不作为真实外部消费），[#201/202](https://github.com/ccczzzh/CoupleJudge/pull/202) `aws_trust_ingress.py` / `aws_coordinator_readback.py`（固定外置 pin、路径身份/只读快照），[#203](https://github.com/ccczzzh/CoupleJudge/pull/203) `aws_guest_readback.py`（固定 Guest/boot 与原始 command receipts，拒绝 partial），[#204](https://github.com/ccczzzh/CoupleJudge/pull/204) `aws_install_evidence_handoff.py`（capture 同源原件、`expected_supervisor_sha256` / trace / deadline），#205 固定 slot 与 S3 条件写，#206 `compare_candidate` / `compare_reservation_reference`（重新验证 B 原件后精确比较，仍 HOLD）。已检查这些实际接口；#204 的 expected supervisor digest 不是身份认证，#206 binding_raw 不是 S3 写入或消费凭证。R2–R4、旧空机/退出证据仅复用固定范围；无新源码、测试、数据库、Mock 或运行。公开资产索引未发现可代替本合同的已验收 S3 authority/supervisor。

### P0-01：同固定 slot 的不可重复创建、认领及准入

本节仅作为设计增量取代 #205 中 R 写入即可产生 dispatch 资格的表述，其他固定约束继续有效；#205/#206 原文及源码不修改。

只用原单一专用 versioned general-purpose bucket。原 B slot_key 不改：`SHA256(canonical({schema:CJ_P026_B_INSTALL_SLOT_V1, authority_epoch_sha256, exercise_id, stage, target_role}))`。在预登记 manifest 的固定前缀内为每个 slot 确定且仅能使用两把 key：`reservation/<slot_key>` (R)、`consumption/<slot_key>` (C)。不得把 attempt、nonce、Boot、window、supervisor 或 request/change ID 加到 key；不得选择备用 key 或重新初始化。两类记录各自有新 domain/版本、严格 canonical JSON、字段集合/类型及固定上限；旧 B comparison 原件/域/输出保持不变。字段的原始字节与外部 pin 必须可重新核验；设计不提供可执行 lease。

| 转换 | 唯一授权主体与实际边界 |
|---|---|
| 无记录 → R | 受限 coordinator 只可在 R 前缀创建。全部 stage 前置及实际 identity enrollment、B 原件、scope/expiry/host、supervisor pin/decision 原件、exact stage plan/manifest 均核验通过后，单次 PutObject；不能写 C、执行阶段、改策略或删除。R 绑定原 #206 binding 原件摘要、固定 slot/authority、已审核 supervisor enrollment + 身份证据摘要、原始窗口/绝对 deadline；不虚构 S3 尚未返回的 version ID。 |
| R → C | 指定的单一可信 supervisor（不是 coordinator、Guest 或 workload）以其经过真实外置认证绑定的专用短时会话核对 R 的 actual bucket/owner、key、version ID、bytes/hash、固定保留时间、不可变完整历史、同一 stage 批准与真实身份/原件；C 固定 key 只允许该 supervisor 角色条件创建。认领前验证没有任何既存 C、额外 version 或 marker，所有配置和 pins 有效、原始总时限含退出余量充足。必须通过受信交接获得并核实由该次 coordinator 直接取得的 R 成功 ACK 原件；只发现 R 存在或收到重建的 ACK 不足以进入认领，丢失/未知时终止。C 原件绑定 R 完整 actual readback、B 原件摘要、同一 supervisor identity/session、Guest/Boot/Window、stage/target/plan/manifest、previous evidence/expiry；先成功认领和实际完整回读，再允许任何对应阶段副作用。 |
| C → 本次 dispatch | 仅本次发出 C 请求、**直接得到唯一成功 ACK**、在同一仍存活且未替换的已认证进程/会话中完成 C 指定版本 SHA、retention、唯一历史及期限/身份读回的 supervisor 可以走一次本地不可复制、原子单向 dispatch latch。latch 先标记不可再次 dispatch，再调用唯一固定执行入口；无通用 bearer token、无可重放 API、禁止外部读取 C 后恢复资格；接收端如跨进程，必须实现与同一活的 supervisor/会话绑定的原生一次性 ingress，且在其首副作用前拒绝重复/越权；若该边界无法证明则 HOLD，不允许通过可复制的 receipt 直接调用旧执行器。直接执行路径亦不得有自动 retry 或 fallback。 |
| 任一不确定/拒绝/已存在 | `HOLD/UNKNOWN_NO_RETRY`，保留 R/C、原始输出、实际已有副作用，终止该 slot；不得重新消费、修改记录、覆盖、重启后 dispatch、回滚、重开窗、换 key 或清理后重来。只读调查不恢复资格。 |

精确 R/C 每次写入均须单一 PutObject、`If-None-Match: *`、显式 COMPLIANCE、固定绝对 RetainUntilDate（不给滚动保留/hold）、SSE-S3、SHA256 算法及 checksum；禁止 SDK 自动重试、multipart/copy、无条件覆盖及任何阶段相关动作重试。取得实际 version ID（非空、非 null），指定版本 GET 原件精确 bytes/hash、GetObjectRetention、原始响应/请求 ID、完整 ListObjectVersions 到 IsTruncated=false 并检查该 key 唯一版本、无 DeleteMarker。C 的直接 ACK 不能由后来 GET 或别人签名替代；ACK 丢失即消耗资格并 HOLD（可能零效果）。真实迟到/未知 R 或 C 写入不得自动重开 slot；R 成功但 C 未认领或原始证据/时间无法满足时也停止，不补发或恢复已抛弃的阶段。

两角色分别仅可触达固定前缀/获批 keys；coordinator 不可 C、supervisor 不可 R 写入；活动阶段禁止删除/marker/额外版本、retention 改写、变更 Versioning/Policy/Lifecycle/Legal Hold、角色升级和绕过条件写，禁止 Guest 取得任何 coordinator/supervisor 权威存储写凭据。管理/退出权限不与活动 actor 混用，管理面在活动期间固定且可信，policy/hash/role/anchor/IAM 证据漂移停止；完整多页读取不是原子全局快照，依赖固定同 key 不可改写的实际权限/条件写及前后读回；实机并发/TOCTOU 证据未通过不激活。若受限角色无法强制、RCP/权限/退出不可证实，退回 HOLD；不以全权限角色临时代替。

**保证边界：** 这是 at-most-once admission 候选；R 条件创建与 C 条件认领分别一次，读取 R/C 不授予消费权，进程内 latch/唯一真实入口单射约束一次 dispatch 和阶段首次效果准入。可能零次、部分成功或不可知，S3 与目标操作没有跨系统原子事务；不宣称 exactly-once effect。即使协调器遭滥用，supervisor 必须独立验证真实原件而非信任其自报 R；错误抢占只导致拒绝或拒绝服务，不能授予额外效果。Supervisor/可信管理面假设受损不在已限定安全声明内。

### P0-02：Supervisor 外部认证与完整 R/C/dispatch 绑定

使用既有 B compare/reference 原件作为输入，不变更 #206。另设独立域的 supervisor enrollment/实际身份原件、R/C 扩展封套及非可重放 dispatch 证据；全部使用 canonical exact-field、固定上限、SHA256 及受信来源，拒绝任何调用方自报、宽松字段、跨证据拼接。

| 记录 | 最小必要绑定和验证来源 |
|---|---|
| 外置 Supervisor enrollment + 真实 identity original | Owner 保全的独立于执行 Guest/协调器的固定 policy/epoch/slot manifest、实际 supervisor role/principal/经认证短时 session ID 及批准的运行位置/不可替换进程身份（启动来源/二进制或配置 pin、boot/generation、会话/通道与截止）。必须通过真实控制面、可信外部保全的原始 enrollment 和运行时身份/会话证据认证该主体；本地 PID、用户名、调用者参数或仅 hash 一致不证明实际认证。会话凭据只在指定 supervisor 的受信边界可用；不交给 Guest/协调器；既有 request_authority 和 owner 签名角色仍按 B 严格分离。实际认证方法/受信凭据发放及通道尚待独立证明，缺一即 HOLD。 |
| 预 R：B original binding + 外部 supervisor pin | 复用 #206 rederive 原始 request、review/receipt、Owner attestation、签名、policy/enrollment、authority/slot manifest、target/host pair、Boot/window、prior evidence 与 exact plan/expiry。额外的 supervisor enrollment 和实际认证 evidence、Guest/Boot/window/plan/manifest 原件 digest 必须由该次独立 review 的明确原始范围及 Owner 签署的原件 attestation 一并批准；不得使用仅附加未签封套偷换 supervisor。候选接入需证明真实 review/Owner 签名所绑定的原始 report/decision 明确固定此 pin、阶段和原件（且重新验证原件摘要）；如当前 B 无法表达或强制该精确批准，拒绝，不改旧 B 以放宽验证。 |
| 实际 R locator/readback | 精确 bucket owner/account、region、bucket、object key、实际 VersionId、原始 bytes SHA256/checksum、COMPLIANCE RetainUntilDate 与实际 request/response 证据；完成直接成功及完整历史检查后获得，VersionId 不预猜、不作为 R 自身循环输入。 |
| C 原件及实际 readback | 固定 consumption key、原 #206 binding bytes digest、R locator/actual readback 原件 SHA256、外部 supervisor enrollment/identity/session 原件 digest、真实 AWS control-plane/IID/Guest与 Boot/Window、stage/target、exact plan/manifest、prior originals、authority policy/epoch、expiry。实际 C 成功 ACK 与读回再追加 C VersionId/bytes SHA256/retention/完整历史到 dispatch 证据。 |
| Dispatch / 原始执行回执 | 同一活 supervisor 的直接 C ACK、实际 R 和 C readback、全部上述绑定、原始单调 deadline/外置 UTC 限界、同一认证 process/session/通道、唯一入口本地 latch 消费结果、固定 plan 和前置阶段证据。只在对应活会话使用，回执是事后审计证据，不是可复制的授权令牌。#204 expected_supervisor_sha256 必须来自上述独立固定并认证的实际 supervisor 原件而非调用者任意输入，和其 supervisor_original trace、捕集同源 manifest、完整时序共同比较；旧 #204 纯字节核验仍 HOLD。 |

所有必须一致的绑定在 R 前、C 前、C 成功后至 first effect 前核验；到期、身份/role/session/进程/Guest/boot/window/version/manifest 更替、输入或回执不全、不可建立实际来源，立即 HOLD，无任何首副作用。阶段 READBACK / GUARD_SIMULATION / INSTALL_NO_START 各自独立 slot/真实批准与前阶段实际验收；特别是 guard 首次 staging/mask/marker 等写入前、安装首命令前需要各自新阶段的 C 准入；真实安装 #200 既有 ingress 不得直接开放或提前写入。保留 #206 A/B domain separation、原始 cutoff 及更早 stage deadline、可信时间和完整过程覆盖；不以盘内状态、固定 step 预算或重连恢复原时限。

### 后续专项验收与停止点（均未执行）

- 同一 slot 的多个并发 R 及多个实际 supervisor 消费请求，证明 R 唯一、C 至多一个直接 ACK、dispatch/首效果准入至多一次；负向含重复 GET、重复 dispatch、ACK 丢失、超时、进程退出、克隆/回滚与过期后重试。未知/部分结果保留，零恢复资格；只使用经另行批准的合成 capability witness，不执行安装。
- 同源、实测 supervisor role/session + Guest/Boot/Window、stage/plan/manifest/ref 与 actual VersionId/retention/originals 替换、伪造 caller、错误/未知 R/C 应拒绝；无有效消费或身份绑定时对目标阶段副作用为零；同一真实入口的 latch/命令传输/进程树与 continuous NO-START 另行真实验收。
- 复用 #205 原 S3 IAM 权限/marker、原 R2–R4、#198/#202/203/204、#206 历史自检证据；真实 least privilege、完整 version pagination/TOCTOU、固定小时级保留、成本上限与退出必须由 Owner 另行批准、独立验收。实际可用 RCP/权限不能用模拟替代。新 T0 尚未产生，若未来批准新48h演练，最早获批资源变更为 T0，+24h 检查，+36h 所有操作/dispatch截止，+40h 固定保留截止，+48h 真实退出，较早期限优先。保留到期许可删除而非自动删除，退出者精确版本/marker/bucket 回读；不可滚动延期；旧历史 T0/资源不恢复。
- 本次仅设计，需独立限定复审两项补正；风险正式接受及精确 capability 申请、实际身份/角色/费用与权益、实施/运行各自单独授权。没有新 Registry 技术身份，2.35 原1035条保持。无源代码、Workflow、测试、实机/云资源、真实签发/消费、合并或发行变更。实际 UNKNOWN、64–109 / 70–121 h 条件预测、预算 TBD，不机械扣减。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

## 2026-12-26 S3 最小能力验收申请

2026-12-26 — Owner 转交 #207 固定 HEAD 的独立报告：P0-01/P0-02 合同设计 PASS_SCOPED；10:41 UTC 正式接受仅非生产合成演练的可信 Owner 管理面风险，批准准备而非执行 S3 最小能力验收申请。实际 IAM/RCP、可信 Supervisor/真实阶段准入、S3 能力与退出未验收。Owner 只读回读当前 Free Plan 有效和伦敦 S3 价格；拟预算抵扣前不超过 $0.10（操作限额，不是 AWS 硬性封顶）。仅文档候选，保留 #205–207 固定 Draft；不修改源码/Workflow/Registry/实际运行门禁。

### 1. 固定依据、授权与能力范围

固定实际 Main [`a988f145cf3979b29fd6849c43645053ffb9574f`](https://github.com/ccczzzh/CoupleJudge/commit/a988f145cf3979b29fd6849c43645053ffb9574f)；[#207](https://github.com/ccczzzh/CoupleJudge/pull/207) HEAD `0ef8306c059fe555b9ca39a69952e52c953a6c94` / Tree `4b30f6c6f1a582ad874fd86df8730680aee1af2c`：Owner 转交联合 `PASS_SCOPED — P0-01 + P0-02 CONTRACT DESIGN ONLY`，原 #205/#206 固定通过范围继续复用。10:41 UTC Owner 正式确认风险假设：仅非生产、无真实用户数据的合成演练，可信 Owner/顶层账户管理面、经认证可信 supervisor；不抵御恶意/被攻陷的管理员、完全控制目标 root/supervisor 者；第三方 reviewer 数字签名和独立于 Owner 人类控制并未成立。Owner 只批准准备申请，不批准创建或修改任何资源、真实消费或实际执行。不合并 #205–207、不改变旧 A/B/G02 入口。

本轮只拟定 **S3-A 受控 capability witness**：最小真实 AWS 数据面（S3 + 专用 IAM/STS），验证条件创建、固定锁定、实际身份和角色授权、读回及退出，包括可信测试进程内一次性合成 latch；不创建 EC2，不使用历史已退出 Guest，不运行真实安装步骤或业务数据。实际 Supervisor 与目标 Guest/Boot/window/真实安装入口是另一层 S3-B / stage ingress 验收，尚 HOLD；不能以同一 Owner 受控的合成 witness 证明真正 Guest 上的零副作用、完全隔离的独立 Supervisor 或正式 G02。若 Reviewer 要求实际受信部署主体后才允许 S3-A，先停并处理该 blocker，不以模拟/低范围通过替代。实际脚本、policy 全部固定字节与原始证据保全/交付，须在写操作审批之前提交限定复审；本申请不包含可执行资源创建命令。

### 2. 申请资源与角色清单（拟固定名，尚未创建）

| 项目 | 唯一范围 |
|---|---|
| AWS 项目 / 区域 | 仅既有 Recovery Project，London `eu-west-2`，不对 Source 做 AWS 写入；实际 Account ID、Owner 角色 ARN、会话原件、额度及测试原件只留获准私有渠道。 |
| Bucket | `cj-p026-s3cap-20261226-7d83b6a1`，全球名称如非确认为新建/冲突或归属不明，一律 HOLD，不复用、不换名重试。仅一个 general-purpose bucket，创建时 Object Lock、Versioning、Block Public Access 全开、BucketOwnerEnforced、S3 Standard、SSE-S3，拒绝非 TLS；无默认保留（只每个版本固定 UTC COMPLIANCE timestamp），无 ACL/公开访问/跨区域复制/生命周期/事件或 legal hold/自有 KMS/访问加速/付费日志或监控。仅在实际验收短时保留可用且权限/预算成立后写入对象。 |
| 既有可信管理面 | Recovery `AccountFullAccessRole`，仅最初创建/固定配置、签发受限短会话以及最后删除本次精确角色；不作为 R/C 执行身份，不改变现有 role 或权限/高级功能。活动期不变更 policy、role 或 anchor；不能声称防止可信管理面恶意改权限，Owner 已明确接受该限定风险。 |
| Coordinator role | `/cj-p026-s3cap/cj-p026-s3cap-coordinator-20261226`；限定 R keys 条件创建、R 指定版本/retention 与有界历史读回。不能 C 写、DeleteObject/Version、配置/role 变更、持有 Supervisor 凭据或进行 stage dispatch。 |
| Supervisor witness role | `/cj-p026-s3cap/cj-p026-s3cap-supervisor-20261226`；仅对固定 C keys 条件创建，R/C 指定版本与 retention/完整历史 readback；不能写 R、删除、修改配置或获得 Coordinator/Owner 身份。仅证明实际 STS 角色及可信 witness 会话，未证明未来生产/真实 Guest Supervisor。 |
| Exit role | `/cj-p026-s3cap/cj-p026-s3cap-exit-20261226`；只在保留截止后的授权退出窗口读取精确版本/marker/配置并删除获批 exact version IDs 和本 bucket，不能创建对象、修改 retention/role 或作 R/C。管理面最后删除三份本次新增 inline policy 及 role，禁止删其他资源。 |
| 身份 / 外置锚 | 独立于两个 Guest/可回滚磁盘/协调器的 Owner 保全固定 SHA-256 manifest + exercise epoch、上述实际 role trust/policy/身份和原始时间，真实阶段 supervisor 未建立。三种 role trust 分别固定实际既有管理 principal、对应 `sts:SourceIdentity` 与短时会话、允许的时间条件，禁止 role chaining 到其他角色、禁止任意新身份/长期 access key；管理面可因可信假设发放，SourceIdentity 不独立证明进程身份。 |

受控 witness 拟在既有 Recovery CloudShell + 经审核的固定小型 harness 执行。AWS CloudShell 将控制面凭据转发到环境，因此共享管理员 Shell/简单切换环境变量不是隔离认证边界。管理程序仅发放三个明确短时 STS session（每次最长 1h / 本阶段更早期限优先），不把 admin credential 交给测试 actor、Guest 或聊天，不保存或输出 session token、密码、私钥；每个操作采用固定显式 credential provider、禁止 fallback/自动刷新/自动 retry，固定实际 STS `GetCallerIdentity`、SourceIdentity/trust policy 原件、请求/响应 ID、启动/进程/会话和原始时间回执。所有程序由 Owner 信任且仅运行固定无业务数据操作；不在拥有管理凭据的 Shell 中运行不可信 guest/攻方代码。若无法建立实际不同角色受限会话及安全凭据保全则 HOLD；用全权限身份代替测试不合格，角色 ARN/可变 session name 也不是实际 Supervisor 认证。实际独立运行主体、凭据发放、one-shot ingress 需要独立另行验证。

依据：[CloudShell 凭据](https://docs.aws.amazon.com/cloudshell/latest/userguide/working-with-aws-cli.html)、[STS SourceIdentity](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_temp_control-access_monitor.html)。未来角色和策略材料必须证明三者不同权限及实际身份，不仅是命名；同 Owner 并不等于独立人类控制。

### 3. 固定 witness 数据与请求预算

一份外置、Owner 固定的合成 manifest，域 `CJ_P026_S3_CAPABILITY_WITNESS_V1`（禁止用于旧 B/A/正式 Grant）；四个固定 probe slots A/B/C/P，键 `capability/<exercise>/reservation/<slot_sha256>` 与 `capability/<exercise>/consumption/<slot_sha256>`，每个 slot 的 hash 由 canonical {domain,exercise,authority_epoch,stage,synthetic_target} 固定且无 nonce/Boot 等动态字段。固定八把 key，仅 A/B/C 为一次性创建/认领场景，P 为受限负向探针；C 的 consumption key 预登记但应始终不存在。实际 exercise ID、authority epoch、slot 八把 key、测试输入原件和 SHA、policy/harness SHA、UTC 截止在实施前固定、外置保全并独立复审。不得写任何其他 key 或真实证据/Grant/用户数据，版本内容每份≤4096 B，最多20次 PUT 尝试（每次最多产生一个版本，含失败意外成功；若任意未预期写成功即停止，不再写）、最坏20个普通版本/81920 B；无 multipart，异常 marker 仅可能来自规定的 P probe 一次 DeleteObject 且若成功马上停止。总 S3 请求≤200（含所有配置、失败、list/get、退出：活动≤140，专留退出≤60）；IAM/STS≤100（活动≤50，退出≤50），STS 最短实用会话逐次用完即弃；测试数据传输≤1 MiB，S3 仅在同一 London AWS 环境端点访问，不使用外部 S3 下载或跨区域传输。统计以实际请求（非命令数）计算；无自动 SDK/CLI 重试、分页循环上限及停止。固定单次总尝试（含初次）：CLI `AWS_MAX_ATTEMPTS=1`，若使用 Botocore 则实际 `total_max_attempts=1`；固定 endpoint/SDK/CLI 版本及生效配置，确认无 wrapper、redirect 或自动再发送，按真实 HTTP 请求/响应原件计数，不能把单次顶层调用当作一次请求。不得记录包含认证 header 或 session token 的 debug 原件；使用经审核的有界不含凭据的请求计数/回执。参见 [AWS CLI retry](https://docs.aws.amazon.com/cli/latest/userguide/cli-configure-retries.html) / [Botocore 配置](https://docs.aws.amazon.com/botocore/latest/reference/config.html)。若固定计划+退出预留超限或时限不足，拒绝开始；调用次数或大小不是 AWS 服务端绝对硬限额，必须有受信外部计数/原件和人工停止。

**固定计划矩阵（实际尚未执行）：**

| 场景 | 定向准入 / 拒绝，最多请求说明 |
|---|---|
| 基线与权限 | 先只读确认 Recovery、Free Plan ACTIVE、同一 London pricing、桶名空闲与三角色不存在、STS/IAM/S3 权限精确模拟（不证明 RCP）。批准后只建立本表资源，实际配置读回，从首次启用 Versioning 的实际 UTC 起等待至少15分钟再进行对象 PUT/DELETE，等待计入原 T0 时钟、不延长截止（[AWS PutBucketVersioning](https://docs.aws.amazon.com/AmazonS3/latest/API/API_PutBucketVersioning.html)），固定 anchor、policy 及 role trust SHA。完整 manifest、对已创建 bucket 的所有支持该参数的 S3 操作以 expected-bucket-owner 核验；不支持的调用先直接核实受信账号身份（CreateBucket 后立即归属回读），不得以缺参数为由放弃身份约束。IAM 实际 ARN/role ID 私有记录。配置漂移、读回不足/未知 即 HOLD。 |
| A — R/C 真实同 key 竞争 | 2 个同步 contender 对 R/A 相同条件 PUT，各只1次；只准1个直接 200/ACK、另一个 412（409/未知即 HOLD，不追求机械“正向”）；读回唯一版本、checksum、COMPLIANCE、固定 expiry、无 marker。C/A 用指定 supervisor role 两次并发条件认领（测试同一信任边界内），只准1个直接 ACK；由唯一拥有 ACK 的活测试程序进行原子 latch 后增加一个**合成 witness 计数**（不是安装）；重复读取和重复 dispatch 尝试应拒绝/计数仍1。R/C 各自原始请求/响应、指定版本/retention 完整回读。 |
| B — C ACK 被抑制 | R/B 和 C/B 各发1次；以受控故障注入隔离输出 ACK，不将成功响应交给 dispatch gate，保留测试原件唯用于审核。禁止第二次 C 请求、读后恢复、退出/重启后重放；实际合成效果=0；仅证明受控丢 ACK 分支，不声称网络层真实故障或 crash 已验收。 |
| C — R ACK 被抑制 | R/C 发1次，受控屏蔽直接 ACK，完整保留原始外部证据；后续只读调查发现 R 也不得创建 consumption/C，实际合成效果=0。B/C 明确预先隔离的故障 witness slots，不改变 A 资格；若实际请求超时或事故不确定，整轮活动写停止，不以计划故障注入下一个 slot 继续。 |
| P — 有界负向 | 仅在预定探针 key 范围，先保证 R/P 与 C/P 均无历史，再对未占用 P keys 检验错误角色跨前缀（Coordinator 写 C/P、Supervisor 写 R/P）及其他负向；最多12次负向 PutObject 尝试：错误角色跨前缀、缺/非星号条件（非覆盖已有 R/C）、缺 mode/date、错误 mode、错保留时间（**只用早于固定 T0+40h 的安全时间**，禁止试探超期或 legal hold）、SSE/身份不符合等按实际策略/服务支持固定例组。不得改真实 R/C；任一预期拒绝实际成功即全轮活动停止，保留该精确版本至获批期限，禁止盲删。全部负向 PUT 按预期拒绝且 P keys 仍无历史后，才在 R/P 进行一次与固定政策一致的正向 probe PUT。用该已存在获批版本测试角色 DeleteObject/Version 拒绝，区分实际 IAM 拒绝和仅受 Object Lock 保护的服务端拒绝；若意外 marker/删除则立即 HOLD 并记录，绝不对 R/C 进行删除攻击。没有安全探针时不进行该写测试，保留该验收门禁。禁止设置 legal hold ON、延长保留至截止之后、删除/放宽 bucket policy、暂停 versioning、制造可能不可退出资源；管理路径拒绝以实际冻结策略/信任读取和安全无副作用等价测试为据，不能用未做的破坏性调用当作 PASS。 |
| 退出复核 | T0+40h 后在固定退出窗口专用 Exit role 核对归属、完整历史与 lock 已到期，逐个精确 version ID / marker 删除获批范围，非版本删除禁止；列表必须完全分页到 `IsTruncated=false` 且余量允许、无未识别资源；bucket 精确删除与读回。管理面核验并删除仅3个本轮角色及 inline policies，相关 STS 资格到期，最终记录 plan/credit/账单（未结算须说明），保全私有原件。 |

此矩阵最多 20 次 PUT 尝试（A4+B2+C1+P正向1+P负向≤12）。任何实际 R/C 未知、额外版本/marker、策略/身份漂移、分页不全、超预算/期限均停止对应操作及按合同要求停止活动；未知只读核查不复用资格。预留退出不等于保证可删或在服务故障下必然准时，若出现未知锁期或出口关闭，通知 Owner，保留实际剩余资源证据，不改变截止、不盲目重试、不承诺零费用。跨页列表不是原子快照，依赖实际可验证前缀隔离、固定策略及相应写保护；真实 TOCTOU/抗回滚必须严格限定实际验证范围。

### 4. 策略最小合同与现场拒绝语义

桶级固定拒绝非 TLS、非固定 actor/前缀/keys、无条件或非 `*` 条件写、缺失或不等于固定 COMPLIANCE mode/date 的对象写，拒绝 multipart/copy/ACL/标签/LegalHold/复制/lifecycle/额外版本路径、活动角色 DeleteObject 和 DeleteObjectVersion；实际权限必须检查全套 policy、role、trust 与条件键支持，不以 IAM Simulator 代替 AWS 数据面（特别是 RCP 未评估）。R/C 创建都采用单次 PUT、显式 `ChecksumAlgorithm=SHA256` 与对应校验、预期 owner、确定原件上限、直接 ACK 及 exact-version GET、GetObjectRetention、完整 ListObjectVersions。S3 写入附 retention 可能需要 `s3:PutObjectRetention`；策略必须约束实际可用日期/mode，排除额外延长期限的独立调用；若初始写所需权限无法和危险改写有效分隔，应证明任何有效调用仅同一固定 mode/date、不可能延长/改写，独立评审同日同模式幂等例外后才可继续；缺少该证明 HOLD。锁期限之外、可改变策略的管理主体防护不在可信 Owner 威胁模型内。Object Lock 不能阻止 DeleteMarker 或不同版本；条件创建可能在当前为 marker 时成功，因此活动中禁止 marker 并检查整个历史，而非 current/ETag-only。

依据：[S3 条件写与并发](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)、[条件写策略](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes-enforce.html)、[PutObject](https://docs.aws.amazon.com/AmazonS3/latest/API/API_PutObject.html)、[Object Lock 配置](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock-configure.html)、[IAM Policy Simulator](https://docs.aws.amazon.com/IAM/latest/UserGuide/access_policies_testing-policies.html)、[Projects SCP/RCP](https://docs.aws.amazon.com/accounts/latest/reference/scps-and-rcps-for-projects.html)。实际生成的 exact policy、bucket names/object keys 白名单、实际角色 ID 与哈希/信任和 SDK 配置在实施前需固定另审，当前没有现成 live trusted ingress。

### 5. 费率、成本约束及绝对时间

Owner 2026-12-26 只读 AWS Pricing API 对 London 的 S3 Standard 三个 usage type 回读（原始终端保留在私有渠道，未独立核原件）：first 50TB 存储 USD 0.024/GB-month；Tier1 PUT/COPY/POST/LIST USD 0.0053/1000（0.0000053/request），Tier2 GET/other USD 0.0042/10000（0.00000042/request）。使用首档保守计算：最多81920 B 存储即使按整月、十进制 GB 计 ≤USD 0.000001967；200 次全部按较高 Tier1 计 ≤USD 0.00106，合计约 USD 0.001062（抵扣前、仅明确 S3 基础用量）；实际48h会更低，但费用结算以服务为准。同一区域内、不跨境传输且不新增计费附加服务；计费项目或实际 fee/transfer 不明确时 HOLD。[AWS S3 官方定价](https://aws.amazon.com/s3/pricing/)；精确价格仅来自 Owner 实际只读回读。先核当前 Free Plan ACTIVE、余额仍≥USD10，价格无漂移、S3与角色实际支持；不得升级 Paid Plan 或启用 Advanced Features。拟总操作费用预算 USD0.10（抵扣前、包含保守余量，不承诺零费用、不是 AWS 硬性实时扣费封顶）；不创建 Budget/收费服务，任何不在上述价格覆盖范围的服务或未知费用不得启动。未知残留/异常账单必须另报 Owner，不滚动延长、不擅自购买。

新 exercise T0 = 最早获批资源变更（发出首个写请求前即固定 UTC 起点并保全请求/响应；若结果未知从该时间开始计时），未启动，旧 T0 和已退出资源不恢复。T0+24h 实际检查；T0+36h 停止全部活动操作/dispatch 及资格（拒绝续期/重放）；T0+40h 精确固定锁截止，之前不尝试退出删除锁版本；T0+48h 绝对退出。每个 slot、role session、实际阶段提前截止优先；若无足够余量不开始；所有时刻在批准 exact policy/harness 前计算并固定相同 timestamp/epoch，禁止滚动。管理/Exit 只在批准退出窗口执行指定清理，保留原始 readback；不得用 Object Lock 到期替代退出执行。另行授权实际新演练时须安排 T0+24/T0+36/T0+40/T0+48 定时核查和 Owner 可用的退出处理，不依赖自动清理。

### 6. 后续独立证据、审批及停止点

现仅申请与风险限定，实际代码/脚本、IAM/bucket policy/identity/harness/runtime exact source/hash+测试计划及实际 STS/role trust/权限必须由独立审核确认；需 Owner 批准精确资源计划及保留/费用/退出，之后方可在受信真实角色会话中开展 S3-A。独立审核核对原始 IAM/STS/实际 S3 请求/响应 ID、版本/hash/retention、完整 list/actor/权限、正负向原始结果和 UTC、锁后退出与相关费用；Owner 实际只读转录应私有交付，不假称独立登录；未经批准禁止公开原件、账户 ID 或凭据。缺任一必要来源、脚本、安全凭据寿命、原始身份或时限，保持 HOLD。真实 Supervisor 进程及真实 Guest ingress/真实 plan/phase 先决证据未建，不发实际 B Grant、不调用 `activate_live()`、不声称 S3-A 等于实际安装 at-most-once 或完全真实身份。后续只复用通过范围，不重复 #205–207/R2–R4 等证据或重写 Mock。正式 G02/生产/发行信任要求保持不变。实际 UNKNOWN，64–109 / 70–121 h 条件预测不变，拟申请 USD0.10 不视为已经批准预算。Registry 2.35 原1035项保持。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

## 2026-12-26 S3 单跳 STS 与删除证据补正

2026-12-26 — Owner 转交 #208 限定申请独立审核：资源、数学预算、并发、ACK/未知及生命周期 PASS_SCOPED；身份链及删除拒绝证据 CHANGES_REQUIRED。Owner 10:57 UTC 仅批准两项申请合同澄清。保留资源及原预算，选既有管理角色允许向三个专用角色单跳，禁止三个角色继续链式切换；P 探针分别验证简单 DELETE 拒绝及锁版本服务端拒绝，IAM 证据使用精确有效策略和完整授权链，不加未锁控制对象。只改现有文档、待独立复审；不改 AWS/IAM/源码/Workflow/Registry，不执行测试或合并。

固定 [实际 Main](https://github.com/ccczzzh/CoupleJudge/commit/a988f145cf3979b29fd6849c43645053ffb9574f)、[#208](https://github.com/ccczzzh/CoupleJudge/pull/208) HEAD `7994bd092b65fc84322f0138946f028693b9d96c` / Tree `18c87ba1c4cc36d9d4814fd672349ff04e9d6ee8`。本增量只澄清 #208 的 STS 和 P 删除证明条款，取代其相关歧义，不修改固定 #208 或 #205–207，复用已审资源、B #206、R/C #207、价格、预算、退出及其他 #208 通过项。旧 A/G02、实际 Supervisor 认证、运行/安装及发行无变化。Owner 已接受仅非生产无真实数据 S3-A 可信管理面风险；不宣称独立人类控制、恶意管理员或被完全控制的目标 root/supervisor 抵抗能力。本轮没有实际 IAM、账户、S3 调用或代码操作。

### 1. 选定方案 A：仅允许固定管理主体单跳至三种专用角色

明确修正 #208 “禁止 role chaining 到其他角色”措辞：Recovery CloudShell 当前管理身份已经是 `AccountFullAccessRole` 的临时 assumed-role session，从这个 session 取得下列三种专用 role session **本身就是 role chaining**，只允许这一跳；不选择额外 IdP、IAM user、长期 access key 或新增管理角色的方案 B。源身份以实际 AWS 控制面及 IAM GetRole 原件确认的 Recovery 既有 `role/managed/AccountFullAccessRole`（完整实际 account/role ARN、RoleId 及实际 STS caller/session 原件留私有渠道）为唯一可接受的初始角色，不用 session ARN、账号 root 或通配 principal 作为 trust。实际 IAM 资源使用 #208 固定 `/cj-p026-s3cap/` 路径，不改管理角色本身。

| 单跳目标（原 #208） | 固定 proposed RoleSessionName | SourceIdentity | 可使用期间 |
|---|---|---|---|
| cj-p026-s3cap-coordinator-20261226 | cj-p026-cap-coordinator | cj-p026-s3cap-20261226-owner | 活动窗口，早于 T0+36h |
| cj-p026-s3cap-supervisor-20261226 | cj-p026-cap-supervisor | cj-p026-s3cap-20261226-owner | 活动窗口，早于 T0+36h |
| cj-p026-s3cap-exit-20261226 | cj-p026-cap-exit | cj-p026-s3cap-20261226-owner | T0+40h 到 T0+48h 之前 |

以上会话名是固定的一跳测试标签，不是进程身份证明，也不证明新会话等于旧会话。禁止专用角色自我 AssumeRole、各角色横向切换、再次链式假设/颁发会话、`iam:PassRole` 或提升权限。三种角色的实际身份策略必须无条件显式拒绝向任意 Resource 的 `sts:AssumeRole` / `sts:AssumeRoleWithSAML` / `sts:AssumeRoleWithWebIdentity` / `sts:SetSourceIdentity` / `sts:TagSession` 和 `iam:*`；不得发放持久凭据或通过其他操作绕行。只保留必要 `GetCallerIdentity` 和原 #208 对应 R/C/Exit 范围；目标角色 trust 不允许这些专用 role 作为 principal。上述限制不修改 AWS 既有管理角色的全局能力，可信管理面仅在本次获批资源范围内发放；管理面仍不能宣称被技术上禁止越权。

**SourceIdentity 两端授权合同（实际 policy 待生成/复审）：**

- 调用方既有管理角色的实际 identity-based permissions、boundary/session policy 和适用 SCP/RCP 必须允许对**各自精确目标 ARN**的 `sts:AssumeRole` 与权限型 `sts:SetSourceIdentity`。逐项以正确请求上下文及真实原件核验（模拟不覆盖 RCP，模拟允许也不证明实机）。现有账号角色 historically 有 AdministratorAccess 不等于本次实际双动作确认；未获批准不修改其策略、解除边界或升级权限。若缺任一 permission/原件，HOLD。
- 每个目标 trust policy 仅信任固定 Recovery 管理 role ARN / RoleId；实际语义允许该 principal 的 `sts:AssumeRole` 和 `sts:SetSourceIdentity` 两项，`StringEquals sts:SourceIdentity` 为表中相同固定值，`sts:RoleSessionName` 为该角色固定名，施加相应原 UTC 时间区间（Exit 仅在锁截止之后）。禁止账号 root、`Principal:*`、其他 role、替代 IdP、会话 tags/fallback；角色内数据面 permission 另核实际 `aws:PrincipalArn` 与 `aws:SourceIdentity`、阶段 UTC 截止，缺失/不一致应显式拒绝。实际准确的 IAM condition 运算和受限 API 支持需在固定 policy 及实际负向验收复核。
- 当前管理 session 的 SourceIdentity 可能已由上游设置且不可改变。必须先从可信外部签发/实际 STS/可用 CloudTrail 原始会话资料核实它**未设置或已精确等于固定值**；只有未设置时才按本合同指定该值，若已设置同值则验证保留（不尝试重写）。不能仅由 GetCallerIdentity 中未出现 SourceIdentity 推断其为空。若已设置为不同值、不能核实、目标 trust 无法在真实请求上下文强制同一 pin 或 AssumeRole 拒绝，HOLD，不能尝试猜测、重命名、替换身份或放松信任策略。
- `SourceIdentity` 是可信管理面发放并被 STS 保留的关联字符串，不等于真实进程/人类或独立第三方认证；`GetCallerIdentity`/role session name 也不足。真实角色会话须核实实际 ARN、RoleId、AssumedRoleId、Expiration、发放请求/响应的非敏感摘要与实际 SourceIdentity（可取得的原始认证及 CloudTrail 记录），并与固定 Owner 外置 enrollment/可信 witness 启动原件、同一实际进程/会话绑定。拒绝无法验证、过期、凭据来源或 actor 漂移。原 #208 显式短时 credential provider、不 fallback/refresh/日志泄漏、可信测试 harness 的限制保留；不得运行不可信代码于管理 CloudShell。实际 S3-B / Guest supervisor 来源尚未验收。

**STS 期限（含签发延迟）：** 三个新角色的 MaxSessionDuration 均固定3600秒；role chaining 本身最多3600秒，STS AssumeRole 的 DurationSeconds 最低900秒。实际签发前在可信 UTC 计算 `floor(min(3600, stage_deadline - now - conservative issuance/skew reserve, absolute_exit - now - same reserve))`，余量不足900秒不签发、不补发；任何未知/失败不重试。活动角色的 stage_deadline 不得晚于 T0+36h；Exit role 的签发不得早于 T0+40h、stage_deadline 不得晚于 T0+48h。实际 STS 响应 Expiration 必须回读验证不越过任何适用截止且有执行/处置余量，否则不交付/使用 session、记录并停止；在 role 身份权限及 bucket policy 上独立时间条件确保服务端截止后无法访问，不能靠客户端 clock 或只限制 trust 创建时间。外层绝对时限、原 +24/+36/+40/+48 不变；无活跃角色会话可跨越 T0+48h，不在最后阶段盲目发行一小时会话。若实际管理 session 自身有效期/必要身份资料不足，HOLD，不用切换身份来绕过旧 pin；不在已有 R/C slot 后重新发放以恢复执行资格。

官方依据：[STS Role / SourceIdentity](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_temp_control-access_monitor.html)、[AssumeRole 参数/角色链时限](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html)、[IAM/STS condition keys](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_iam-condition-keys.html)。下一阶段为 exact policy/harness 实际原件复审，非在本轮部署 IAM。

### 2. P 探针矩阵补正：区分 IAM 拒绝与 Object Lock 服务端拒绝

选择审核给出的 **精确有效权限策略回读 + 完整授权链分析** 路径，不新增未锁定控制对象、bucket、key、角色、PUT 或预算。仅限 #208 已预登记 P 合成 key，实际 R/A、C/A 等非 P 对象不作删除探针。P 正向 probe 仍在错前缀、错误头及其他负向全部拒绝且 R/P C/P 都无历史后，才对 R/P 进行一个固定 COMPLIANCE 正向 PUT；使用真实指定版本和实际 retention 检查，保留 P 直到原 T0+40h 固定期限。两类删除是独立证据项：

| 检查 | 操作和判定 |
|---|---|
| IAM_DENY_REQUIRED（两 action、两个活动角色） | 在实施前固定，配置完成后、P probe 前、probe 后及退出前，以真实管理主体只读回读 Coordinator/Supervisor 各自完整 inline/attached policies（每个实际版本）、role/RoleId/trust、permissions boundary、确切签发的 session policy、有无额外 provider/ACL/access point、bucket policy/owner、网络 endpoint/适用 SCP/RCP 等授权链上下文；版本/原始 SHA 和 principal/session/资源 ARN/fixed key/UTC 一一绑定。实际两个角色身份策略对 `s3:DeleteObject`、`s3:DeleteObjectVersion` 设置无条件显式 Deny（Resource: "*", 不给白名单例外）；bucket policy 同时对实际这两个角色 principal（精确 role ARN / aws:PrincipalArn，涵盖其合法 role sessions）在整个专用 bucket object ARN 明示拒绝这两个动作，不影响独立 Exit 在截止后的获批删除。确认有效请求上下文的 Deny 真实匹配两 action、两身份、固定资源；IAM 的有效 explicit Deny 优先于 Allow，另一路 role/resource policy 无权覆盖。保留 policy 原件及分析矩阵，缺完整必要回读、固定身份、policy 漂移或无法实证适用 Deny 时标记 IAM_DENY HOLD；仅凭 Simulator（不评估 RCP）、摘要或 403 不通过。既有受管 RCP 不另修改；若服务阻止某层直接列表，明确源/限制并交独立审核判断是否已有充分适用显式拒绝及实际身份链，不能虚称完整回读。 |
| DeleteObject 单独拒绝探针 | 在 P 正向锁版本读回且无 marker 后，从各实际受限角色分别只进行一次预定不带 VersionId 的简单 DELETE 请求，保留原始 HTTP/请求 ID/actual role 与当前历史前后完整读回。预期服务拒绝且无新 version/marker；若实际 200 或存在新 marker，即停止整个活动测试、保留证据，不自动清理/重试。Object Lock 本身并不阻挡 marker，故该探针是实际有效删除拒绝证据；具体 IAM 拒绝成因还以匹配的明示 Deny 原件及可用 AWS enhanced error（有就记录，不强求格式）归因。 |
| DeleteObjectVersion 独立探针 | 从各实际受限角色仅一次针对 R/P 实际锁定 VersionId 的精确请求，原始 403、前后同一指定版本/retention/唯一历史无变化仅能证明实际受保护对象拒绝（Object Lock 与 IAM 均可造成拒绝），标为 `LOCKED_VERSION_DELETE_REJECTED`。**不得单独认定 IAM_DENY PASS。** IAM Deny 结论须由第一行有效策略原件/权限链证明，enhanced error 明确显示对应 policy 时只作额外归因佐证。若 policy 链不满足则 IAM_DELETE_VERSION_HOLD，哪怕锁定版本返回403也不通过权限项。实际意外删除或漂移立即 HOLD，不重试或尝试恢复。 |
| Exit | P 与其他批准的 exact versions/意外 marker 在固定 +40h 后由唯一 Exit role 依批准清单精确删除及完整回读。禁止活动角色清理、提前移除锁版本或在测试后延长期限。实际退出验收独立，不把 P 的负向拒绝视为 Exit 能力。 |

两角色、两 action 至多4个预定 P 删除请求，已计入 #208 原活动 S3≤140 的预算及其余 S3 读回，不增加4096B/20 PUT/20普通版本/200 S3/100 IAM-STS 或退出60/50的既定上限（单对象4096B、总81920B；最多一个意外 marker 且异常立即停止）。所有负向请求实际计数，完整权限/版本链多页读取也计数；实施前固定 worst-case 请求矩阵及强制外部计数，预留退出，若无法在原限额内取得完整必要证据则 HOLD，不增资源、不静默扩预算或删减证据。无未锁控制对象方案；若 reviewer 要求直接隔离服务端保护的未锁实际探针，则回到 Owner 新决策，本轮不创建或增加例组。参考 [AWS IAM policy evaluation](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html) 及 [S3 403 / Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/troubleshoot-403-errors.html#troubleshoot-403-object-lock)。两种 403 来源不得混为一谈；AWS enhanced denial 信息并非所有环境可见，不可据空缺推定 IAM 或 lock 层通过。

### 停止点

本次仅两项申请合同澄清待独立增量复审，资源数、名前缀、数据/请求限制、London 费率估算约 USD0.001062、拟 USD0.10（非硬封顶）及退出时间不变；实际预算、原件价格及角色权限独立验收仍待。后续才固定精确策略/脚本和证据原件受信实施申请；任何 AWS 写操作、测试、角色创建、Grant、执行器、安装、Docker/MySQL、SQL/迁移/恢复、Actions、合并均未执行/未批准。Registry 2.35 原1035条保留；64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD，不机械扣减。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

## 2026-12-26 S3-A 精确离线验收材料

2026-12-26 — Owner 转交 #209 联合申请层 PASS_SCOPED（独立报告的 Tree 单独回读仍待；开发方已回读一致），11:08 UTC 批准仅精确材料编写和离线检查。交付参数化 IAM/Trust/Bucket policy、身份前置/配置/STS 请求材料、合成 R/C/P witness、禁用实际 ingress 的 SDK wire 候选及精确退出序列。两解释器相同41项定向方法 exit0（不累计），AST10/10；5份源码、5份测试、2份原始输出，Registry 2.36 新12条 OBSERVED_UNAPPROVED；用户回传的真实 Recovery 管理角色身份部分核对，Boundary/SourceIdentity 原始链待核，私有身份不提交公开仓。实际 SDK、HTTP、授权、策略服务端支持、真实退出与阶段执行均 HOLD。

### 1. 审批、范围与复用

固定实际 [Main](https://github.com/ccczzzh/CoupleJudge/commit/a988f145cf3979b29fd6849c43645053ffb9574f)、[#209](https://github.com/ccczzzh/CoupleJudge/pull/209) HEAD `c027d8b47b834f7a9e5cae0ffe6bb058a9fdbf78` / Tree `43f2c564b3cb5cc077045b606d44373b08b5df6a`，前序 #205–208 仍固定 Draft。#209 原独立报告联合申请层 PASS_SCOPED，Git Tree 项由报告明确要求独立另核；开发方实际 Git 对象回读只能证明该交付一致，不冒称独立 Tree 复审。Owner 只批准材料/必要离线检查；不批准任何 AWS 写操作、资源、正式执行器激活或合并。仅 S3-A 非生产、合成 witness，非真实 Guest supervisor 或 NO-START 实机验证。复用 #198/#201–204、#205–209、R2–R4 和既有 AWS 退出成果；复用既有 `authorization.py` canonical/digest/Hold/strict JSON 中适用的纯函数，通过远端固定 Blob `3be51616ed775171d4bf86f1235ef64e1ec44c3a` 回读与本地实际 Git blob 对齐。不重跑历史15项或其他已通过测试；不改 A/B/G02、旧执行器、历史代码或 Workflow。不增加实际数据库/EC2/额外 S3 资源或角色。所有 fixture 使用假账号/假角色，不含实际账户识别信息或秘密。

### 2. 固定候选与原始输出

| 文件 | B | SHA-256 | Git Blob |
|---|---:|---|---|
| [cap_exit.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/cap_exit.py) | 21946 | `d51f25e8833c912bb2615ca9c0c35cd3fbf67d61fe7acb5f7cfdec041f114da9` | `fa0049e593a288d013e4138a32463370b2055c64` |
| [cap_policy.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/cap_policy.py) | 18336 | `d334eeb978380e05b596336d34ef3259a8a03ee4b7514b834dccfa3bd3acb116` | `c95ad9a1b93443422a3a561e8be052ddc90d0bfa` |
| [cap_preflight.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/cap_preflight.py) | 15258 | `fddee8165105a357c6c9757371bb3b95b9def20e62f3b3041e367225ef640d5c` | `c0713da42a35b5c145d5f09ea9b20b1245af0f1f` |
| [cap_wire.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/cap_wire.py) | 10253 | `d6ed6204443b4a9aa275641aa9a8b037a09dbd1f7bb07aaa1599c9c505efd35d` | `1c0d6ebef2272615c98fdf7e5c292d309a05dbda` |
| [cap_witness.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/cap_witness.py) | 20831 | `22d2c1b0fe8e491d613a59dfc158ac7eb1695d81760acf7862817b331c195bd6` | `ed1d0ef733d457de8d924d5fd5538209af65b557` |
| [test_cap_exit.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_cap_exit.py) | 10006 | `fde833434ee8c1ab4a1bf58d29215e005309dd1aeb454146a30d2a374b7e478b` | `7f534bfc84303c50b1fe07b7842dc621bbb78736` |
| [test_cap_policy.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_cap_policy.py) | 6329 | `b065ee1f22762f75b3b6c47dc970789b305bf93a1a4d54bd1e939ff40b4ca36c` | `e012dd66733a215ee3af75e96cb46333f3653867` |
| [test_cap_preflight.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_cap_preflight.py) | 6704 | `1182e8cf131fb4177d8e771b3cb4a7b7982f990c621b9aa44e6f90c85be5dd3e` | `08aedc1a22b998841501642b57454ef641ca8328` |
| [test_cap_wire.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_cap_wire.py) | 2254 | `3204e04785686d74c4da0870672e685f4e415ba6427aef2cc2589e780f4c7ce5` | `1a71c229e5fb9636d24341cbd1740fb9b597c613` |
| [test_cap_witness.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_cap_witness.py) | 7970 | `0d3123a4278a7e40ce7f468f241a3b064fecf7acf22008a430a0850f3d086397` | `8c9735caf07d3dc64e44f730498086cd2b481e07` |
| [S3CAP_OFFLINE_RESULTS.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/S3CAP_OFFLINE_RESULTS.txt) | 5608 | `edb6c813ca7a936ef0e0a370f95dda0a732610410378e7fa80fcb44e388e2fbd` | `94a25cd009ce6fcb83a24ed98ee13a7eb6ca62b5` |
| [S3CAP_OFFLINE_RESULTS_PY313.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/S3CAP_OFFLINE_RESULTS_PY313.txt) | 4905 | `c5b666ba930b26267ac22b9266a390ce0691e5c20617a3642cc5fc4d35104f99` | `103cc20fd421a60226a6b13de9277be805a6a962` |

- `cap_policy.py`：根据外置私有实际账号/管理角色 ARN、RoleId、固定 exercise、epoch 和**拟定** T0（实际开始仍由获批首写前外部记录固定）生成三角色精确身份/信任和 bucket policy、固定8把 key、原窗口与锁期。固定单跳、SourceIdentity、固定 ARN/RoleId、两类删除显式 Deny、时间/region/TLS/条件写/COMPLIANCE 控制。管理角色所需既有权限仅列验证需求，不是修改管理角色指令。真实策略接受、RCP、有条件同值 PutObjectRetention 及外部身份真实性尚未实测。真实参数输入及实际渲染输出只在获准私有位置保全；公布的是参数化源码及假 fixture，不在公开仓填真实账户。
- `cap_preflight.py`：实际管理角色/STS original bytes 与独立提供 digest 对齐、严格 ARN/RoleId/session 比对；可选精确成功 GetCallerIdentity CloudTrail request ID+原始事件验证，缺 source identity 字段不是“已证实未设置”。单跳身份/SourceIdentity 必须来自获准可信原件；未验证即 HOLD。固定实际 API 请求材料（读取账户、角色、计划、精确 sts 仿真，以及创建 bucket/三 role/policy 的待审参数及有界 AssumeRole；Exit 由专用脚本构造）。`--render-offline` 仅读取明确指定的私有 input + SHA256、独占新建0600本地输出，不执行 AWS，不打印账户/策略。任何 live 入口无条件 HOLD。
- `cap_wire.py`：具体 SDK 客户端候选仅在无条件 HOLD 守卫**之后**定义路径；固定 London HTTPS path endpoint、显式临时三字段凭据（仅未来获授权可信 supplier，不从聊天/默认链/日志取得）、单总尝试、拒绝第二 before-send/endpoint 漂移、严格 witness 操作/固定 key、指定版本与安全保留。实际 network observer 必须提供同一次真实 HTTP send、transfer、直接 ACK、原始响应摘要及身份；本地 SDK hook 不能单独证明 wire。当前未安装 boto3/botocore，未实例化 SDK client，未对真实 AWS 模型/服务调用验证此候选。真实 ingress/adapter 认证、provider版本固定、真实 SDK HTTP 计数仍 HOLD，不能直接使用 private 函数绕过守卫。Setup/Exit 目前仅固定请求序列与原件比较，真实受信管理/Exit adapter 同样未建立。
- `cap_witness.py`：固定 A/B/C/P 请求材料、R/C 并发、直接 ACK/指定版本/SHA及完整历史校验，活动请求预留140/退出60、IAM/STS活动50/退出50、20 PUT/4096 B/1MiB。每次实际候选必须经身份及原件验证并预留请求；合成计数不是实际 wire count。A/B/C 按 slot 独立 latch，B/C 受控屏蔽 ACK，仅用于验证分支而非实际丢包；A=1,B=0,C=0；P 简单删除和受锁版本拒绝区分，IAM policy proof 仍 HOLD；未知/漂移/超限不重试。单页合成 fixture 90个活动 S3 request reservations、17个 PUT attempts（不含实际配置、身份/退出、分页与失败原件），与总活动140上限对照，但不是实际 HTTP 成本/能力证明。
- `cap_exit.py`：固定外置获批 version/marker 清单与原件 digest，完整版本历史、bucket policy/ownership/BlockPublicAccess、无 multipart、指定版本 COMPLIANCE/合法 hold OFF（Head 字段缺则需独立 GetObjectLegalHold 明确 OFF）、退出 role 及管理 RoleId 的实际原件绑定；只提供下一条确定请求材料，读取已记录的规范化 JSON 原件与真实来源的摘要应由受信 recorder 保全。预留 exit S3≤60/IAM-STS≤50，先全范围历史确认，后精确版本、bucket、三个角色及唯一 inline policy 逐项获批清理和读回；未知不得缩短原始证据前缀恢复资格。退出需要实际身份及独立真实录制/manifest 接线，未调用 API。

### 3. 新增离线检查与发现（非现场）

Python 3.12.16 41/41，Python 3.13.5 相同41/41，均 exit 0（唯一41方法，7 policy +10 preflight +4 wire +10 witness +10 exit），原始日志固定于上表。AST 10/10；同一候选本地 synthetic budget 路径 A/B/C/P 仅计算 request reservations。整合时发现若全局 latch 已锁，B/C 的拒绝测试可能由 A 的 latch 遮蔽；最小修正为 per-slot latch/admission、B 审计 ACK 重新读取/尝试仍无法准入、C 的 R ACK 不能消费。实际退出 inline session policy 2048 字符限制：初版用逐项 read permissions 时六个典型32字符合成 version ID 的精确策略超过上限，报 `Hold exact STS session policy does not fit; HOLD`（离线构造非 AWS 服务错误）；改为精确 role policy 交集下紧凑的只读 allow 部分，保留每个 key + 版本独立 DeleteObjectVersion 条件。六个典型32字符 fixture 已测可装入、超长版本明确拒绝。**实际 provider 的 opaque VersionId 未知，仍可能超过 2048 或退出60请求预算；不得先锁定对象赌实际 ID 足够短。** 实机前独立确定有界、已批准的完整安全退出可行性；若实际 exact policy 无法容纳或预验证无法确保可退出，保持 HOLD，不临时改宽策略、增加资源预算或反复签发。真实 SDK 版本/条件键/服务端语义、SourceIdentity/actor custody 和实际受信 request observer 仍未验收，不得把41项离线检查替代实际能力。见 [CJ-LL-134](../LESSONS_LEARNED.md#cj-ll-134-s3-a-离线材料的-slot-latch-与退出策略尺寸-2026-12-26)。

### 4. 下一步只审固定材料，实际门禁不动

1. 独立复审本轮全部新增材料及41项定向方法原始输出、policy 语义/条件键与角色交集、退出预算/未知VersionId安全性、真实入口/记录器仍 HOLD；复用已审设计，不扩大 Mock，不宣称实际 API 模型通过。
2. 在获准私有证据渠道补齐实际 Recovery 管理角色 Boundary、签发源/当前 SourceIdentity（缺字段不可推定未设置）、实际完整会话/策略权限原件；已有双账户额度/价格/36项模拟复用范围明确。实际 T0 未产生、实际私有渲染 policy/harness 的字节与 SHA、角色/会话/SDK 版本及最小权限需独立审查，不能仅用模板替代现场。
3. 真实 AWS 写操作/锁定/角色创建必须另行获批；需要经独立审核明确安全的执行入口及 HTTP recorder 和可退出证明。本轮只有非激活候选，不直接运行 setup、witness、exit。正式 G02 不使用 B 打开；既有 1 bucket/3 role/200 S3 +100 IAM/STS/20 PUT/4096B、拟 USD0.10 操作预算及新 T0+24h/+36h/+40h/+48h 不变，不算已批费用。无新 AWS 写、真实 Grant 消费/签发、安装/启动、SQL/迁移/恢复、Actions 或合并。64–109 / 70–121h 条件预测、实际 UNKNOWN、预算 TBD。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

## 2026-12-26 S3-A 三项离线整改与预写入 HOLD

2026-12-26 — Owner 转交 [#210](https://github.com/ccczzzh/CoupleJudge/pull/210) 的限定独立复审：固定 HEAD/Tree、12/12 原始字节、Policy/Witness、7份中央文件 PASS_SCOPED；Preflight CHANGES_REQUIRED，Wire/Exit/联合 HOLD；#209 Tree 独立补核一致。Owner 11:58 UTC 仅批准三项离线最小整改。交付 A 结构化来源及权限链原件校验、Exit 复用身份及会话证据；B UTF-8 字节/策略尺寸/预算预写入检查（原合同最坏 S3 78>60、逐版本拆分 IAM/STS 下限74>50，未知 opaque VersionId 不保证单项可装入2048字符），因此不启动 S3-A，生成的 Setup 材料仅提案，公开会话/退出请求路径拒绝。C 固定供应器/SDK/独立 HTTP 原件合同，仅文档补正，Wire 不变且 HOLD。两解释器相同19项受影响方法 exit0，AST4/4，原41项证据按适用范围复用，不重新执行未改变 Policy/Witness/Wire。候选 Registry 2.37 新6条 OBSERVED_UNAPPROVED、原1047条保留；真实身份/证据保全/有效权限、S3 SDK/HTTP、全部退出可行性仍 HOLD；不存在实际新 T0、未访问 AWS/签发Grant/安装/启动/迁移/恢复/Actions/合并。

### 1. 固定审核与边界

固定 [实际 Main](https://github.com/ccczzzh/CoupleJudge/commit/a988f145cf3979b29fd6849c43645053ffb9574f)，前轮 [#210](https://github.com/ccczzzh/CoupleJudge/pull/210) HEAD `913cb28070f6f02310bf790f2ef151e1972abd13` / Tree `5e97291cfee424bd5ae0e71b7513c7ef6116f4fc`，#209 HEAD `c027d8b47b834f7a9e5cae0ffe6bb058a9fdbf78` / Tree `43f2c564b3cb5cc077045b606d44373b08b5df6a` 已由 Owner 转交独立审核核对。独立报告的12/12原件、19文件/7中央文档及 Policy/Witness PASS_SCOPED 为本轮复用结论，不称开发者独立复审。Wire/Exit/联合 HOLD，Preflight CHANGES_REQUIRED。仅 #210 相邻增量，前序合成 evidence、Policy、Witness、Wire 及旧 A/G02、NON-ACTIVATING B、原 R2–R4 pin 不变。复用 `authorization.py` 固定 Git Blob `3be51616ed775171d4bf86f1235ef64e1ec44c3a`（已本地回读）。公共 Reusable INDEX 当前 Blob `6b7fb835f5aaee37946a221ad36ea98d35616f54`，检索 IAM/STS/CloudTrail、Object Lock、HTTP/receipt/identity，没有可直接替代实际 AWS 可信 recorder/权限原件或保证预退出的已验收工具；优先复用本项目已有纯比较与原件处理。实际 AWS 未再读取、创建或写入；假账户与 seed/pin 是合成 fixture，不上传真实账户、credentials 或独立报告原文。

### A. 管理 SourceIdentity/授权链与 Exit 身份结构化比较

`cap_preflight.py` rederive from `CJ_P026_CAP_SOURCE_EVIDENCE_V2`: exact pinned canonical envelope, each source-redacted projection Base64/SHA-256 plus origin SHA/custody; management IAM role ARN/path/RoleId/Boundary; caller ARN/UserId; same successful GetCallerIdentity exact requestID/EventID/UTC; actual upstream AssumeRole target, session, issued/expiration, corresponding caller/issuance key-ID digest and explicit independently pinned complete upstream assertion for source identity unset or exact same. Missing identity field is not proof of absence. Source status is derived and bound, not free `ATTESTED_UNSET`/`ATTESTED_SAME`; reject expiry or conflicting/cross-session original. SDK/provider credentials never return into safe projection; origin digest/custody pins cannot authenticate external source on their own. Unsupported issuance APIs/encoding or unavailable full originals remain HOLD. `CJ_P026_CAP_AUTHORIZATION_CHAIN_V2` validates full paginated inline/managed inventories, every version/default, Boundary/session policy bound to issuer, managed session policy, parent hierarchy and SCP/RCP per-target policy inventory/projections, exact both STS actions and role target/role-name/source/identity/time contexts. Reject missing/duplicate page, wrong default/target/context, absent org/policy/session evidence. Static comparison plus simulation-only evidence **does not** establish effective policy/IAM/RCP, authentic issuer/custody or actual role. `prepare_offline_material/setup_request_material` returns proposed descriptions only with `prewrite_feasibility=HOLD`; `assume_role_material` refuses before emitting an AssumeRole request under infeasible fixed contract.

`cap_exit.py` reuses management original/authorization comparison, verifies same source policy binding and exact approved version policy bytes, actual Exit AssumeRole request/direct non-secret response projection & requestID, corresponding CloudTrail issuer/region/account/role/session/expiration/SourceIdentity, target GetRole identity/trust, actual GetCallerIdentity and matching event/key-ID digest, safe source-custody pins, expiry/approved manifest and receipt session evidence pin. Public `exit_session_request` and `next_material` refuse due prewrite feasibility; private offline prefix comparison only for existing test methods, not a driver. Actual management authorization, external custody, credential/transport identity and full role/IAM service enforcement remain unverified; fake projections do not authenticate actual AWS.

### B. 预写入退出可行性：固定合同不满足，必须停止

[AWS S3 Versioning](https://docs.aws.amazon.com/AmazonS3/latest/userguide/versioning-workflows.html) documents opaque UTF-8 VersionId, maximum 1024 bytes, not a known short alphabet. [AWS STS AssumeRole](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html) session policy plaintext limit 2048 chars, additionally packed limit. New pure `valid_version_id` checks UTF-8 byte length (including surrogate rejection), exact policy renderer rejects IAM variable interpolation pattern and oversized exact policies. Hypothetical serialization stress (not a returned AWS ID): 1024 bytes of U+0100 in canonical ASCII JSON can expand to 3072 chars for ID alone; synthetic fixed key policy full size 3548 chars vs 2048 cap. No provider alphabet, exact representability or packed-size guarantee; splitting by one version still not a sufficient guarantee. Short historical fixture six IDs fit remains applicable to that fixture only.

Conservative worst-case cleanup from existing permitted maximum 20 ordinary versions +1 marker: seven config/guard reads + four pre/post history pages + four account list pages + two HEAD/LegalHold per ordinary version + 21 exact deletions + two bucket delete/head reads = **78 > fixed 60** (18 over; no pre-used requests counted). Even one page each pre/post and one account inventory with explicit LegalHold GET on all 20 is 73 >60. Thus budget proof fails independently of hypothetical string example. Per-version partition option at ceiling requires 21 AssumeRole and 21 GetCallerIdentity plus 32 existing management IAM/STS calls = **74 > fixed 50**, before extra source/authorization/readback and already-used counts; 120s issuance reserve ×21=2520s, 900–3600s session duration bounds and 28800s exit window do not guarantee real completion. Actual request count was zero, not a claim AWS service would issue these counts. No partition authorization, no change to resource/role/budget/retention or cutoff.

`assess_exit_feasibility(bundle)` recomputes original maxima and yields deterministic HOLD/`prewrite_feasible=False`; `require_prewrite_exit_feasible` gates prospective write/session materials using recomputation, not caller-provided success, before executing anything. Actual Setup/Active/Exit cannot be activated. Do not create empty bucket, write COMPLIANCE version, attempt actual role issuance or deletion to diagnose this prewrite blocker. Existing fixed 1 bucket/3 roles, 200/100 requests, 20 PUT, 4096B, 1MiB and proposed USD0.10 not changed or approved for spending; no T0 generated. Re-scope/alternative exact authorization mechanics or independent P0 branch would require fresh Owner decision and independent review, not implicit relaxation.

### C. 可信凭据、固定 SDK 和独立真实 HTTP 原件合同（仅设计）

保留 `cap_wire.py` 及对应测试字节不变，构造、调用、CLI/activate_live 继续无条件 HOLD，不再堆叠 Mock。复用已读的 [固定实际 Main 的 HostedMySQLOffline](https://github.com/ccczzzh/CoupleJudge/tree/a988f145cf3979b29fd6849c43645053ffb9574f/Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline) 适用机制：#184 `hosted_worker_input.py` (Blob `bfe7de3f8619f18f7b8ed2b4dd6eb6d35a1ac3a6`) 的有界 sealed descriptor，不等于 AWS 凭据交付或跨进程认证；`authorization.py` (`3be51616ed775171d4bf86f1235ef64e1ec44c3a`) canonical/digest/Hold、#198 `aws_once_ledger.py` (`f8b8da4ec8723ef4a0e09ae65c0edb66f9fdfa9a`) 独占一次性保留、UNKNOWN_NO_RETRY；#201 `aws_trust_ingress.py` (`f7d40d5ea947df35d438030f3b0da054bdb3c5e4`) 和 #202 `aws_coordinator_readback.py` (`652231cc14ea43b67dae04f35cf82ff2d61743a8`) 固定外置 enrollment、owned-path 与 witness snapshot；#203 `aws_guest_readback.py` (`6f5dfb0f41cb4726ec2aed7141b334b53952f43a`) / #204 `aws_install_evidence_handoff.py` (`e2b062b6d2b204aa9f5d915b4bebe801d76d94e0`) 原件回执、失败前缀与同一 capture 字节绑定；[#206 B 非激活比较](https://github.com/ccczzzh/CoupleJudge/blob/026a3a0fe269e3c32b2526395799d7212bebe3fb/Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/aws_owner_attested_install_authorization.py) (`1b204b9123a167f5f10490eb8d3307385f0e675d`) 精确阶段/slot/scope/原件比较。以上不是已建立的真实 S3 HTTP recorder、可信签发者、真实角色/进程或新 Grant。

最小后续真实实现/独立验收合同（未批准执行）：

1. **受信边界。** 在首个写入前由批准的 Owner 独立固定 private manifest：账户/角色 ARN 与 RoleId/session/epoch/各时限、精确 policy、key/plan/build、SDK 依赖、匹配批准原件、supplier/recorder enrollment、退出预证明。采用一个受信管理边界下按角色隔离的供应器与客户机，以及一个独立于 witness 生产者和 SDK callback 的已认证计数/原件 recorder；此独立性仅指受信管理假设下 actor 无法自行伪造、覆写、绕过其证据，并非独立人类或独立 AWS 管理主体。不声称抵抗恶意 Owner/admin。无法在现有 CloudShell/其他获批环境建立真实进程、通道及 egress 隔离则 HOLD。Actor label、共同 shell/profile、调用方自报 SHA 不是认证。
2. **短时凭据 custodial binding。** 仅 #209 既有管理 role 单跳至三指定角色。真实供应器必须以实际上游签发证据和请求/响应/CloudTrail 对应项验证管理 SourceIdentity，目标 STS 发行时精确 ARN/RoleId/AssumedRoleId、session name、SourceIdentity、真实到期、同一客户端 `GetCallerIdentity`、绑定版本和计划/窗口，签发用与实际 HTTP 签名所用凭据同一受信 session handle。使用非秘密唯一 enrollment/session reference，禁止默认 credential chain、env/argv/profile/日志/转录、长期凭据、自动 refresh/重签来恢复未知 slot。复用 900–3600 秒、提前保留量及绝对截止的约束。原始 STS 返回含密钥，只在受信内存校验并持久化明确标注 **source-redacted projection** 的非秘密原件和可信原始出处/摘要/保全记录，不上传完整 secret-bearing 原件或把 projection 说成原始完整响应。不得向聊天、公开仓或脚本日志输出任何凭据。
3. **固定 SDK 和实际路径。** 实际 Python/boto3/botocore/transport/全部依赖版本、原件 SHA、来源、完整锁闭包、实际 installed/import 文件和 service model、TLS/CA、启动进程和配置需单独固定；当前未安装 SDK。验证最终签名请求实际 HTTPS 主机/区域/方法、精确编码 path/query（VersionId/子资源/分页）、非秘密条件/保留/校验/SSE/ExpectedBucketOwner 头、body size/digest 与批准语义一致；不得只检查 host/path prefix。无环境配置 fallback、代理/重定向/region correction 或隐含额外请求。逐角色固定通道，仅批准请求可至真实 egress。同一外部可信 recorder 须能观察真实 transport 发送与匹配接收，local before-send、SDK RetryAttempts、CloudTrail 计数、TLS 加密包长度仅辅助，不能替代实际发送及原件证明。
4. **实际发送与直接 ACK。** 在真正 egress 前为每次可能发送独占预留 non-reusable attempt ID、原计数和最坏传输保留量；未知不释放预算。真实 outbound/inbound 发送/响应、实际次数、失败/负向、字节、原始 HTTPS 来源及同 session 强制关联。原计数 S3 140+60=200、IAM/STS 50+50=100、PUT≤20/4096B、transfer≤1MiB，实际传输定义/执行可行性待验收；超限、失配、迟到、缺失、未知全部 HOLD/UNKNOWN_NO_RETRY，不恢复资格。每个原件 receipt 绑定 exercise/epoch/phase/plan、role/session/进程/认证通道、唯一 attempt/前序 ledger anchor、UTC+单调时钟/截止、service/action、原参数 hash 与实际安全序列化请求、实际 TLS stream、对应状态/RequestId/响应原件 digest、实际 send/TX/RX、ACK 状态。严格来源认证、digest 和 canonical/raw body 重新核对，完整拒绝也计费；受控 ACK 屏蔽与真实网络丢失明确区分。两个相同语义 hash 并发者仍须不同 attempt 和直接响应来源，不接受 replay 或依据 GET 还原 direct ACK。记录 exact VersionId/Checksum/完整分页/retention、受控合成对象响应 body（不含 secret），错误原件只保留安全 code/ID；未知保留有界前缀，不伪造完成。不能把现有 `Counter.reserve`、`Reply`、caller observer 或本地 latch 当真实 HTTP 证明或真实安装 exactly-once。B/C 审计 ACK 不恢复 dispatch 能力。
5. **同一约束覆盖 Setup/Active/Exit。** 现有 wire 仅 Active S3 data plane，Setup/Exit 仅 inert request material。后续三条路径分别固定 actor/operation/account/key/version/审批/原时限，全部使用同一独立 recorder 和原预算，不用不受限 CLI/SDK 或管理主体旁路。退出另批并明确安全预算；当前 B 的预写 proof HOLD 时整个路径禁止写入。不能证明实际认证、真实 recorder/egress、原件 custody、完整计数、预算/退出或实际依赖时停，不引入另一组 mock。新合同只供独立审查，未写实际供应器/recorders、未下载安装 SDK、未调用任何 AWS 服务，保持所有旧 A/B/G02/install ingress 无条件 HOLD。

### 2. 本轮新增/改动字节固定清单

四份源码/测试改动和两份新增开发定向输出（保全 #210 已审旧版本及原结果）：

| 文件 | B | SHA-256 | Git Blob |
|---|---:|---|---|
| [cap_preflight.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/cap_preflight.py) | 41676 | `00c8d9eb991dcf910874690638e63efece9aff7f7659271573ee3f074267b720` | `34a014ff6484a7e0ab31774e4eb28295091ad769` |
| [test_cap_preflight.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_cap_preflight.py) | 18221 | `7ee2f2213cbb5f1433e05b3bfee8530bf85392552604d0da4f603965762afdaf` | `ec49a7d57920914f1329b583f2c43acc76fecc5b` |
| [cap_exit.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/cap_exit.py) | 39743 | `15ef622d18808b174e6675de9dc2c764d9d153403250246c25e18ccaa521dfe8` | `689bc5c36cde01fbfae1e6eddd3f21ba01336f6d` |
| [test_cap_exit.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/test_cap_exit.py) | 17264 | `c5beb3d1cb0ddddd2464aa85485dccdaeb474bbaa0bab0192f907d32c9434a26` | `cae61d6e8be3214528583cca17bc77493655a401` |
| [S3CAP_REMEDIATION_RESULTS.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/S3CAP_REMEDIATION_RESULTS.txt) | 3383 | `ea74bc60d116ef435bc2e0f1b66b26bf80b6d97bdc0710eead5b327a42979ed4` | `b15171a44b6ffc7b101f8da56ce0c8b82bdb0554` |
| [S3CAP_REMEDIATION_RESULTS_PY313.txt](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/S3CAP_REMEDIATION_RESULTS_PY313.txt) | 3386 | `cf48ec4a12a37f8f8fff79f455b09c3a55334615421d491bf9ef9c3d145d8509` | `9a0d1d3638e79d8c82f7594cd67fb3a98367f6ea` |

实际 Python 3.12.16 与 3.13.5 最终组合相同19项方法各 19/19、exit0（6 Preflight +13 Exit，含受影响回归与新增项；不累计为38）；每个解释器 AST4/4，组合预写入检查独立确认 proposal-only/HOLD/78/74，exit0。开发中 A/B 局部测试后，最终组合因双方共享 source verifier 和 feasibility gate 而必要，只执行受影响集合；历史 Policy/Wire/Witness 及其他不涉及变更的方法不重跑。两个输出包含实际命令和 scoped 原始摘要结果。未安装 boto3/botocore、未实例化实际 SDK client、无 AWS/IAM/STS/HTTP 写入或读操作、无 Grants、安装、SQL、迁移、恢复或 Actions。中央文件候选仅更新7份既有文件；Registry 2.37 原1047条全保留，新增6条 OBSERVED_UNAPPROVED，不修改正式基线或曾审原件。

### 3. 独立复审及停止点

请仅复审固定位差与原件绑定、预写入 **拒绝** 是否覆盖现行合同、C 真实边界设计。不是给 S3-A PASS；真实可退出性明确证明不足/固定预算不满足，不再仅增加 mock 或要求重复历史证据。实际真实管理/外部身份、SDK/HTTP、有效政策链、审批及任何授权均 HOLD。若无可预先保证的退出合同，不投入真实 AWS；另行 Owner 决策是否重审更简化且等效安全方案或推进其他不依赖该门禁的 P0。本次不合并、不改变既有原限制或阶段截止。64–109 / 70–121h 条件预测，实际 UNKNOWN、预算 TBD。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

## 2026-12-26 S3-A 简化退出方案限定评估

2026-12-26 — Owner 12:31 UTC转交 #211 A/B/C 与6/6原件限定独立 PASS_SCOPED，旧固定 S3-A NO-START；12:32 UTC仅批准评估更简化的安全退出方案。评估固定七普通版本+一marker容量（非实际变更），原39次S3退出路径加审批后同源配置/历史复核及明确缓冲，仍须实证完整预算；静态固定八key session policy 最长32字符exercise合成1626 ASCII字节，仍不得推定PackedPolicySize或实际STS。动态单版本保留原策略的保守尺寸超过两类配额。推荐仅另审由已要求的受信独占签名/记录边界校验Owner精确版本清单、Exit role服务端固定bucket/key/时间/动作限制的替代设计；区别：服务端不再每VersionId实施IAM白名单，若Exit凭据泄漏其受允许时窗内风险增大，必须Owner另批风险且独立审查。没有可信边界或等效保障不能证明则停止该路线并评估其他独立P0。不更改现有申请、预算、程序、策略、Registry或实际授权，未访问AWS，未生成新T0。

### 1. 范围、事实、复用与停止点

固定 [实际 Main](https://github.com/ccczzzh/CoupleJudge/commit/a988f145cf3979b29fd6849c43645053ffb9574f)、[#211](https://github.com/ccczzzh/CoupleJudge/pull/211) HEAD `06e32c9e39c57135bc670727322b771aff5e3b6b` / Tree `6c8a86fbde100eb5cb1f057e4b8287ebc3ee0ae5`。Owner 转交的独立报告 A/B/C 与6/6字节 PASS_SCOPED；19项方法为开发方结果非独立重跑；原 S3-A HOLD/NO-START。12:32 UTC明确仅批准更简化退出方案评估；不批准修改原精确版本限制及实际权限、费用、创建资源、签发/消费Grant、程序修改、运行或合并。原 T0 已退出；新 T0 未产生、不重置、原候选固定窗口 +24/+36/+40/+48 不变。仅考虑 Recovery 既有可信 Owner 管理面、非生产合成、一个专用bucket、三个既有提案专用role（尚未创建），原S3 200/IAM-STS 100/PUT20、原拟 USD0.10 非硬封顶未批准，原活动/退出分割140/60、50/50和1MiB限制不自动扩大。复用 #198/#201–204、#205–211 exact role/slot/retention/identity/raw receipt/authorization chain/唯一尝试/真实记录器合同，不重写代码或 Mock，不重跑已审19/41项历史测试。无真实身份或 HTTP 能力、原 S3-A 不授权执行。

### 2. 方案比较（只读官方资料和固定源码的纯算术）

依据 [S3 Versioning](https://docs.aws.amazon.com/AmazonS3/latest/userguide/versioning-workflows.html)、[PutObject](https://docs.aws.amazon.com/AmazonS3/latest/API/API_PutObject.html)、[Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html)、[IAM/STS quotas](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_iam-quotas.html)、[S3 action and condition reference](https://docs.aws.amazon.com/service-authorization/latest/reference/list_s3.html)、[S3 bucket policy size](https://docs.aws.amazon.com/AmazonS3/latest/userguide/add-bucket-policy.html) 和 [DeleteObjects](https://docs.aws.amazon.com/AmazonS3/latest/API/API_DeleteObjects.html)。以 #211 固定 `cap_policy.py` Blob `c95ad9a1b93443422a3a561e8be052ddc90d0bfa`、`cap_exit.py` Blob `689bc5c36cde01fbfae1e6eddd3f21ba01336f6d`、`authorization.py` Blob `3be51616ed775171d4bf86f1235ef64e1ec44c3a` 本地纯渲染（假账户、最大32字符exercise、合成UTC），计算 canonical ASCII 容量和静态请求预算；无实际 AWS、没有 SDK 调用、未新增测试或生成实际政策材料。尺寸数据是保守估算，6144字符为 1024 UTF-8 bytes 的ASCII JSON转义理论上界，不是已观测 AWS VersionId。IAM policy变量等文字精确解释和服务实际支持也不能凭算术保证。

| 备选 | 评估结论 |
|---|---|
| 原精确 VersionId STS 会话或按版本拆分 | 保留 #211 HOLD：2048字符及 packed 限制，78>60；21会话的最低74>50。不能通过增加请求预算单独消除长度风险。 |
| 每版本动态重写现有 bucket/role policy，继续服务端逐版本精确 | 以原最大exercise渲染的 base bucket 16645 B、Exit role 10147 ASCII chars；保守附加单一精确版本及其他key拒绝后分别 24645 B>20 KiB、17885 chars>10240。即使短ID可容纳，原固定政策不能证明最坏尺寸；需要重构整体policy、动态更新后生效/漂移证据和多次请求，增加复杂性。7+1版本下动态逐项两次bucket写/回读为S3 55/60（尚未占用审核/额外读取缓冲），role方式 IAM/STS 基础50/50且不含source/auth-chain证据。不是简化方案，不推荐；没有尝试实际策略或改配额。 |
| Multi-Object Delete（批量精确版本删除） | 在原20普通+1 marker时以一次批量替代21次单项理论上可把78降至58，尚不含额外原件读取；不能解决原服务端逐版本会话政策尺寸。XML对全部opaque VersionId可编码性、200含每项错误及确认缺失、实际签名/响应机制仍待核验。不能用单一200/删除成功字段替代所有版本及最终完整回查。原方案不采用；不引入批量/动态policy/额外机制。 |
| **建议仅进一步审查的候选：固定八key短时Exit role + 受信独占签名边界的Owner精确版本清单，限制最大容量** | 移除VersionId在STS policy中的不透明长字符串；不是取消VersionId精确删除！精确版本由批准的原件清单、仅可信签名/请求执行/独立记录器保证；服务端仍固定 bucket/key/actions/phase/TLS/role+SourceIdentity，不允许简单DELETE、Put/变更锁或任意key。此处明确**不再由服务端IAM对每个实际VersionId实施白名单**，相对于原合同有安全差异，不能自行替换、需Owner接受限定风险与独立审查。未知实际可信边界、权限或完整退出预算时仍HOLD。 |

### 3. 推荐候选 D 的最小控制合同（仅讨论，未批准取代原案）

1. **不变的服务端和资源边界：** 原一专用bucket、八把原key、三专用role、同一 Recovery account/London region及 COMPLIANCE 固定保留，活动角色明确禁止 DeleteObject/DeleteObjectVersion，管理主体不得写合成对象/删除其版本，所有角色不可继续AssumeRole/自我IAM；Exit阶段只允许固定key的DeleteObjectVersion（缺VersionId明确Deny）、必要读回和精确DeleteBucket，禁止简单DELETE、范围扩大、Governance bypass、Legal Hold/Retention变更、未知key和其他数据；固定T0+40至+48h，保留前不签发Exit/不删除。没有 default credential chain、EC2、长期密钥或新资源。原 `cap_policy.py` 已有底层服务端 exact key+action/time scoped Deny，因此优先复用，不修改已审原策略、不新增role。
2. **拟改动及风险差异：** 原 `exit_session_policy` 在服务端把实际每个Key/VersionId同时绑定。候选D不把未来不可预测的opaque VersionId插入IAM policy语言，而在独占的已认证签名/传输/记录边界以Owner批准的canonical清单哈希、完整账户/bucket/key/version/kind/retention/session绑定逐条拒绝非清单请求。VersionId作为逐个 `DeleteObject` 的编码query参数，由AWS SigV4对确切method/path/query/签名头绑定（[AWS 签名验证](https://docs.aws.amazon.com/AmazonS3/latest/developerguide/sig-v4-authenticating-requests.html)、[DeleteObject](https://docs.aws.amazon.com/AmazonS3/latest/API/API_DeleteObject.html)）。不使用presigned URL、不交付原始凭据给Witness或通用shell，不以SDK before-send替代真实记录器。原已要求可信供应器+独立recorder，现在将精确版本请求校验也放在该受信边界，持有密钥者只在批准后的固定短时session中使用。须明确：SigV4绑定一次已签的请求参数，并不等价于IAM逐版本限制签名者。若Exit凭据或受信签名器被攻破，服务端在允许时窗可删除该bucket八个固定key上其他版本（仍受COMPLIANCE/权限约束），这比原逐版本IAM约束更宽；不能声称安全等价或对被攻破的Exit角色防护。仅在Owner明确接受该限定可信Exit/记录器风险、实际隔离与独立审核均通过时才可考虑替代。若要求对持有Exit凭据的任意代码仍服务端逐版本约束，则候选D不可接受，停止本路径，继续HOLD。
3. **固定会话材料容量：** 仅基于固定八key（最长exercise 32字符）的合成静态session policy，保留原role权限交集的读/指定bucket及八key version-delete动作，canonical ASCII 1626 B<2048（但 PackedPolicySize 仍未证实，不等于实际签发）。可评估不附动态version session policy，并用已有exact role授权本身承担key范围（不得将原per-version限制悄然移除）；是否保留静态key级session policy/批准无额外session policy由新合同独立审查及Owner明确决定，不能自动fallback。只计划一次Exit角色签发（此前先由经认证且受实际只读记录器限制的管理会话取得完整历史并审批清单，管理写/删除继续显式Deny）；各角色request/response相同原件和会话身份必须满足#211。真实管理身份SourceIdentity/权限全链、实际STS服务行为与到期余量未验收；实际不可保证不启动。角色签发900–3600s，不在未知状态下重签、不延长生命周期，所有会话及清理在原绝对截止前。
4. **新容量上限提案（不扩大原PUT/request预算）：** 保留原最多20次PUT尝试、4096 B/次，事前再限制最多7个普通版本+1个marker，最多 28672 B普通对象体。原A两个R/C并发竞争正常各仅1成功，B两个、C一个R、P一个R，总正常6个版本；可保留既有A/B/C/P 17次PUT合成矩阵，但任何正负探针都必须在真正send前同时占用最多可能创建的物理version/marker槽。两个并发竞争者须一次原子预留2个可能版本；已确认普通版本+未决PUT预留≤7；创建marker的负探针最多1个未决/已存在marker。只有来源受信的拒绝+当前完整历史明确无新增才可解除“物理对象容量”的预留，HTTP尝试次数/费用预算永不退款；未知/额外版本/marker立即停止Active，不反复试错、不发布或消费。每次候选写请求数组在实际受信recorder进行最坏情况预留，不能只在PUT成功后计数。AWS 公开PutObject版本语义支持每个实际写请求生成一个版本；仍需真实单次HTTP、禁止其他写入/多段/复制、无隐藏Writer及完整history验收。
5. **负探针异常退出：** 原#211 Exit要求已知COMPLIANCE及预计retention，若错误mode/date或缺头的P负探针异常成功，现有旧退出不能保证处理无保留/GOVERNANCE异常版本。新合同必须预先列明真实异常结果的安全覆盖：仅指定synthetic bucket/key/实际原件来源，完整列出并核查每个实际版本与marker，固定+40后不使用Bypass、不修改Retention/LegalHold，且只有明确证实无Legal Hold、无仍生效保留、精确可归属且Owner已批准的版本才准予逐个删除；未知lock/合法保留晚于+40/异常额外资源/不能归属继续HOLD及人工报告，不擅自删除。任何无保留/非COMPLIANCE异常不构成P probe通过，仍终止能力验收。须独立确认缺失实际retention字段的有权原件及安全语义；不能从缺字段直接断言可删除。没有可靠允许状态和实际退出保障时不开始。

### 4. 原请求预算内的条件性数学空间（不是全部退出证明）

在新7普通+1marker上限和原固定exit算法中，保留全部7项配置、最坏4页前后完整history、最坏4页账户列表、最多14次普通版本HEAD/LegalHold、8次逐个版本/marker DELETE、2次bucket delete/head，共 **39/60** ，21次空间；不是把21次退出对象删除改成省略精确读回。Owner清单审批与最后执行间至少再留4次复查预留（完整history最多2页、bucket policy与lock config各1），并另留7次必要Legal Hold复核及10次未分配缓冲，合计最多60；若额外身份/政策完整readback需S3请求，应从这10次内逐项证明，无足够空间则HOLD。所有数包含失败/负向/未知尝试的可能预算；禁止自动重试或缩减必须读取。实际scope有现存账户其他bucket且分页可能不可证明，需要在首次实际写入前验证这一约束可满足。S3余量不能挪作IAM/STS，未知真实请求次数不应算作0。

原逐版本拆分21次会话的IAM/STS下限74>50；D仅计划一次Exit签发，原固定管理cleanup32+AssumeRole/身份读回2下限34；#211旧退出入口最低已用5+后续33=38，保守留12给真实完整来源/会话/权限链、额外控制面读回（不能当作已证明足够）。#211完整分页、边界、actual policy/RCP 及精确CloudTrail原件获取在现有Free Plan管理面可能无法读取或请求数超过预留，须对全部source/authorization/reader/cleanup及实际STS、CloudTrail/API分类、active/exit计数、传输和时间逐项固定一次总账，不允许在exercise中把实际网络调用挪到未计数阶段；若需额外服务/预算则不是现批准方案，另交Owner，未获批准不得做。静态39与38只是可辨别的数学空间，不是全部最坏退出上界或AWS实机次数。7×4096构造数据体上限28672 B，原拟费用≤USD0.10（抵扣前）和时钟不变，实际费用与请求/数据边界仍待私有只读核验。服务outage、IAM传播、timeout/partial失败、无法取得后续源或Owner批准均不能保证按时退出；提前形成真正Owner精确授权的边界/清单派生及保全机制并实际验证连续身份/时间余量，否则仍NO-START。

### 5. 明确 Owner 决策与停止条件

本轮评估建议为 **CONDITIONAL_DESIGN_ONLY / ORIGINAL_S3_A_NO_START**：只有在限定非生产合成范围，Owner明确另批“受信Exit签名/记录器逐版本精确执行而非每VersionId IAM白名单”的安全差异、七版本容量/预算不增加的改案、实际独立可信边界和所有允许状态可退出的完整证据后，才可继续最小合同补正。若不接受差异、无法证明隔离或完整费用/权限/时间安全退出，不再开发这个S3-A分支，转由Owner决定其他不依赖该门禁的既有P0。即使设计批准，实际运行/资源、代码改动、授权签发仍分别需要审批；不要从这一评估更改 `cap_exit` 硬HOLD、旧 A/G02/生产门禁、改宽 IAM 或序列重置。

只同步5份既有中央文件。Registry候选 2.37 原1053项完全保持；历史与已审代码/测试完全复用，本轮仅纯算术尺寸/预算计算，不重新执行单元测试或添加Mock或代码。合并未批准，实际Main未变化，无AWS API调用/资源、Grant、Docker/MySQL、SQL、迁移、恢复、Actions或发布。64–109 /70–121 h条件预测、实际UNKNOWN、预算TBD；无依据机械扣减。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

## 2026-12-26 方案 D 证明准备与停止点

2026-12-26 19:13 UTC — Owner 转交 [#212](https://github.com/ccczzzh/CoupleJudge/pull/212) 限定评估 PASS_SCOPED（固定 HEAD `987d55523034284773f72073eb2d2a56e697df87`），明确接受仅限非生产合成范围的逐版本服务端权限差异，仅批准必要证明准备；未批准合同/权限/预算/代码接线/运行或合并。基于 #211 原件比较器与退出算法补算：38 IAM/STS 既有退出基础 + 5 授权链 list/simulation = 43；若将最短组织链的5项 Organizations 读取纳入同一控制面预算为48/50；仅一份单版本 managed policy 再需3项即51/50（条件情景，非实际权限或请求次数）。CloudTrail、政策文档、分页、完整身份及记录器尚未证明。实际控制面计量范围亦未批准；不得移出总账。可信签名/独立实际 HTTP 记录/完整退出证明未建立，S3-A 继续 NO-START；无新增 Mock 或历史重跑。

### 1. 固定来源与界限

[独立审核对象 #212](https://github.com/ccczzzh/CoupleJudge/pull/212) Base `06e32c9e39c57135bc670727322b771aff5e3b6b` / HEAD `987d55523034284773f72073eb2d2a56e697df87` / Tree `fb3c42ab3684d4ed2900cb795900dbc1bbeee995`，实际 Main `a988f145cf3979b29fd6849c43645053ffb9574f`。Owner 19:12 UTC转交限定独立 PASS_SCOPED，19:13 UTC接受非生产合成范围内不再由服务端逐版本实施 IAM 白名单的限定差异；仅同意准备必要证明。不是批准 D 合同生效。源端/恢复端旧资源已退出，新 T0 不产生；不延长原固定窗口、修改预算、权限、程序、Registry、旧 A/G02 ingress 或任何 AWS 资源。不输出任何私有身份、凭据或实际策略材料。

### 2. 真实权限链、预算的条件性下界（不重复历史评估）

只读核对固定 [cap_preflight.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/cap_preflight.py) Blob `34a014ff6484a7e0ab31774e4eb28295091ad769` 的 compare_authorization_chain/_org_chain/_managed 与 [cap_exit.py](../../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/cap_exit.py) Blob `689bc5c36cde01fbfae1e6eddd3f21ba01336f6d` 的 _manifest/verify_exit_session_evidence/_compare_exit_prefix_only。按照 #211 既有证据要求，不把此前模拟或早期会话误作退出时真实授权。预算是静态计数示例，未访问 AWS、未假设实际组织深度或 attached policy 数量。

| 核验组 | 基础或条件请求数 | 依据及限制 |
|---|---:|---|
| 退出前已用基础 + 退出执行 | 5+33=38 | 既有5项包括管理来源 GetRole/GetCallerIdentity、目标 Exit GetRole、AssumeRole、目标 GetCallerIdentity；后续33包括 Exit GCI 1、管理 GCI/GetRole 2、三专用角色各10项删除及核验。不是完整最坏上界。 |
| 管理授权链 | +5=43 | ListRolePolicies、ListAttachedRolePolicies各一页、三个目标的 SimulatePrincipalPolicy。附加内联策略各需 GetRolePolicy；不能以模拟替代有效权限。 |
| Organizations 适用链 | +5=48（条件） | 最少 account→root 两层：1次 ListParents + 2×2次按 SCP/RCP 分类 ListPoliciesForTarget；一般 n 个目标最少 3n−1，不含任何实际 policy document；分页/OU 加项。Organizations 必须在同一可信总账中明确计量分类，经批准才能计入50上限；不存在未计数调用路径。 |
| 单份 managed policy、单版本示例 | +3=51>50（条件） | GetPolicy + ListPolicyVersions + GetPolicyVersion；若多版本则每项都需原件。内联文档、Boundary、Session Policy、SCP/RCP DescribePolicy、CloudTrail 真正服务端原件和未知/分页仍未加。 |

结论：原38/50仅说明基础空间，并不证明完整授权链能够装入原预算。若采用把所有非 S3 退出控制面调用计入50的保守方案，最简两层组织链加单一单版本 managed policy 已超1；这不是对实际账户数量或权限的断言。若 Organization/CloudTrail 使用其他分类，原申请没有该独立额度，不能绕出审批。实际必须取得独立可信、完整当前身份、授权链及分页原件并填入一张按 phase / service / action / actor / attempt / 最坏次数 / TX/RX / deadline 分类的总账；保留 S3 140+60、IAM/STS 50+50 的原提出上限与未知次数，不借用余量、不扩预算。既有较早组织查询 AccessDenied 的历史观察不能推论当下权限，亦不得当作完整链。未取得实际完整原件，继续 HOLD。

### 3. 最小证明交付清单（准备完成，不是证明通过）

| 缺口 | Reuse First 与所需新原件 | 当前结论 |
|---|---|---|
| 独占可信执行及不可绕过记录 | #184 密封输入/#198 原子保留/#201–204 锚点与同源 capture/#206 限定身份及阶段绑定；#211 wire 层仍硬停，仅 Active adapter，before-send 非独立 egress。须选已批准的可信宿主并固定实际进程/UID、身份与凭据 custody、受限实际网络出口、锁定 SDK/transport、独立 reader 的 request↔response/attempt 原件，三个阶段同一路径；实际普通调用方不能直接联网、读取凭据、修改或伪造记录；以获准的现场负向检查证实，不添加新 Mock。 | MISSING_REAL_TRUST_BOUNDARY；现有 CloudShell 转录或同一管理员账号不足以证明；无已认证执行+记录环境。 |
| Canonical policy | #210–211 固定 role/bucket policy 原件，#212 合成 1626 ASCII 字节仅为尺寸估算；须在正式改案经批准后固定最终 canonical policy bytes + SHA-256、精确实际 role/权限/会话及当前 SessionTokenUtilization、SessionTokenSize 原件（旧 PackedPolicySize 仅历史）；目前不生成可用政策或 AssumeRole descriptor，不用合成摘要冒充最终政策。 | HOLD；最终策略不存在，无法给真实字节/哈希。 |
| 请求、容量与安全退出 | #211 已有 exact receipts、history、role/bucket 精确删除及最终回读。D 的7普通+1marker与39 S3基础、4审批复核、7 Legal Hold复查、10余量仅合成路径。必须把首次构造 Owner 清单所须历史和锁状态读取、失败/未知/真实分页、会话和计量都纳入完整表；尚未证明全部落入60且不与角色授权链重叠漏计。验证并发前原子预留2个槽，P异常成功即停并保留证据，只有明确合法实际状态、已到期、无 hold、精确批准才考虑退出；无法覆盖的允许状态/不可预知锁期限或不明版本必须预写入停止。不提前解除 COMPLIANCE/LegalHold、不重试未知结果。 | HOLD；没有真实完整费用、退出权限、会话时间或活性保障。 |

### 4. 停止与后续决定

必要证明准备到此停止，不追加模拟、重复历史19/41项测试、不制造真实通过结论。只有现有可独立认证的受信环境和完整当前权限/请求原件（包括依法取得的组织链与 CloudTrail 非秘密投影和可信原件保全），并且完整原预算及所有允许状态退出保障能证明时，才可另交独立审核、提出 Owner 单独合同/运行审批；否则停止此路线，由 Owner 选择其他既有可行 P0。不得将本轮风险接受扩大为部署/生产、G02、真实 STS、S3、AWS 读写、资源创建、Grant、Docker/MySQL、SQL、迁移、恢复或合并。五份既有中央文档同步，不修改 Registry 候选 2.37/1053 或正式 Main，不改变原硬 HOLD。条件估算 64–109 / 70–121 h、实际 UNKNOWN、预算 TBD；P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；S3-A HOLD/NO-START；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

### 5. STS 当前利用率字段限定补正（19:23 UTC）

2026-12-26 19:23 UTC — Owner 转交 #213 复审反馈：证明准备与预算复算基本成立，仅补正 STS 利用率字段。按 [AWS AssumeRole 当前 API](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html)，`SessionTokenUtilization` 是当前返回的 token 容量百分比（0–100），`SessionTokenSize` 是实际 token 字节数；`PackedPolicySize` 已弃用，仅保留历史审阅语义。真实签发原件与锁定 SDK 解析仍需未来获准核验，当前值 UNKNOWN；不为取字段重新 AssumeRole，既有源码/测试/预算、合同及 NO-START 均不变。

依据 [AWS STS AssumeRole](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html) Response Elements 与 [GetCallerIdentity](https://docs.aws.amazon.com/STS/latest/APIReference/API_GetCallerIdentity.html)：
- 未来获准的实际 STS 签发应从同次直接服务端原始响应及锁定 SDK 的实际 Service Model 取得 `SessionTokenUtilization`（0–100 整数百分比）和 `SessionTokenSize`（非负整数，字节）；分别绑定该次签发请求 ID、精确输入、会话身份/期限和凭据安全投影。两者不能由1626 ASCII字节的 session policy 明文长度、token 字符串长度估测或 SDK 本地计算代替。明文2048字符限制仍独立适用；百分比在范围内也不单独证明未来签发或完整退出可行。
- `PackedPolicySize` 在当前 AWS API 标为 deprecated，历史 #211 固定 `verify_exit_session_evidence` 的 `packed_policy_size` 及已审核旧合成证据原样保存；不把旧字段强制重命名或冒充新字段，不以旧字段替代新现场证据。若锁定 SDK 不识别新字段、原件缺失、值异常或来源不能绑定，保持 UNKNOWN/HOLD；未来获批实施时只需最小版本化证据适配与受影响检查，不能绕过原 hard HOLD。
- `GetCallerIdentity` 只能回读身份（Account/Arn/UserId），不返回上述利用率或尺寸；现有 CloudShell 会话未取得签发原件，不能据此推导其利用率、补写0或声称留有空间。不得为取得数值而申请/刷新真实凭据或调用 STS。实际原件中秘密只在获准受信边界内处理，公开/对话不得包含 token、密钥或原始凭据；只保全必要非秘密字段及可信出处。

仅更正第三节 Canonical policy 行与本补正说明（并同步既有中央文件）。不修改旧源码、测试、Registry、预算、策略、阶段、截止或原授权；实际可信环境/完整退出仍 HOLD。#213 此增量待独立复核，不重复前面的算术及已审内容。未访问 AWS 或执行真实操作。Owner 接受安全差异仅限非生产合成比较，不接受执行风险或授予运行权限。

## 2026-12-26 真实执行环境三步只读筛选

2026-12-26 19:30 UTC — Owner 批准连续三步只读环境筛选；#213 限定补正 PASS_SCOPED，仍 Draft。实际可用云执行环境只读观察 Debian 13 amd64、UID/GID 1000、CapEff/CapBnd=0、NoNewPrivs=1、Seccomp=2、container-other、PID1 非 systemd，未发现 KVM或Docker/containerd socket，Docker/containerd/Podman/AWS CLI及 boto3/botocore 不存在；不能作为已认证独占 Engine/Supervisor/真实 recorder 或独立 VM。Owner Windows 当前未连接；历史两 Docker context 同 Engine。历史 AWS 双空机已退出，Hosted 实际身份与同 Job 时限 HOLD；CloudShell 管理凭据不等于独立信任。当前无已证实可行的真实现场路线，第三步无法形成获准完整执行预算，优先仅核对现有 Owner 本机独立虚拟化环境（不创建、不安装、不启动）。不重复候选、不开 AWS、不扩大权限。

### 1. 现有真实环境与复用筛选

固定 Main `a988f145cf3979b29fd6849c43645053ffb9574f`，候选 [#213](https://github.com/ccczzzh/CoupleJudge/pull/213) HEAD `cc2923389d493ecc9299fa4b039f359a219e654e` / Tree `a4256f799c1dc939702ad73629264a34b34a609b`，Owner 19:27 UTC转交唯一字段增量 PASS_SCOPED，Draft 保留，不是正式 GitHub Review 或运行许可；19:29 UTC批准仅三步只读可行性核对。依据本台账历史已审事实、[Reusable INDEX](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/INDEX.md) 回读 Blob `6b7fb835f5aaee37946a221ad36ea98d35616f54`、实际当前可用环境只读观察，不运行已审业务、安装器或 Engine，不建立新资源。

| 候选 | 当前依据 | 筛选 |
|---|---|---|
| AI 云执行环境 | 本轮实际只读观察如下；只提供开发侧非特权容器，并无可信实际目标的独立管理接口。 | 不作为真实 P0-26 Guest/Engine/Coordinator；可继续仅用于原件读取、离线开发。 |
| Owner Windows / Docker Desktop | 历史 Owner 只读两个 Docker context 均指向同一 Engine；Windows 10 Home、16GB、HyperVisorPresent 曾观察。当前连接列表没有 Owner 本机，不能断言现有 VM/隔离状态。完整 Hyper-V role 在 Home 不受支持的历史判断不重做。 | 不接原 Engine；仅核对现存独立 VM/硬件是否存在，未知不视为可用。 |
| Hosted Runner | #190 现有实际 Job 权威身份、固定 runtime、可信外部供给和原时限未证。旧 transport/Environment 专项证据可复用，无当期活动 Job 授权或运行。 | HOLD；不重新触发或以普通 Hosted Job 代替。 |
| AWS Recovery CloudShell / S3-A | 既有管理会话与权限模拟仅证明限定观察；无独立 signer/custodian/真实 recorder，#211/#213 预算与安全退出阻断。 | NO-START，不继续开发 S3-A；不把同一管理 Shell/profile 当独占。 |
| AWS EC2 Source/Recovery 历史双专用空机 | #191、12月24日原始证据限定退出 PASS；实例与专用资源删除，旧授权和截止已结束。原官方 AMI、bootstrap、空机身份与退出证据及 R2/R4可复用为历史参考。 | 当前不是可用目标；再创建需新批准，且创建空机不能解决协调器、真实授权/记录或数据库恢复。 |

本轮真实环境读回（只保留公共、非秘密最小摘录；不展示私有路径/环境ID、设备/会话ID、凭据或内部服务）。命令只读取 `/etc/os-release`、`uname -m`、`id -u/-g`、`/proc/self/status`（指定 capability 与隔离字段）、`systemd-detect-virt`、`/proc/1/comm`、标准设备和 socket 是否存在（仅 stat/test，不连接）、`command -v` 检查工具、Python `importlib.util.find_spec` 检查 SDK 存在（不 import SDK、不读取任何凭据），exit 0。输出事实：Debian 13 x86_64；UID/GID=1000；CapInh/CapPrm/CapEff/CapBnd 全零；NoNewPrivs=1；Seccomp=2；虚拟化类型 container-other；PID1 非 systemd；/dev/kvm、/dev/vhost-net、Docker/containerd socket、/run/systemd/system 不存在；docker/containerd/podman/aws/nft/systemd/tcpdump/virsh/qemu-system-x86_64 未找到；python3/openssl/unshare/bwrap/ip 存在；boto3/botocore 未找到。self 与 PID1 的 user/mount/net/pid namespace 读回一致（不是测量宿主机边界）。这些观察仅说明当前受限开发容器没有已建立的真实 Engine、独立可信控制面或 VM 设备；不试图逃逸沙箱、提升权限、创建 namespace、打开 socket、安装组件或接入宿主网络。绝不宣称物理宿主绝对不能提供虚拟化或平台能力。

### 2. 最小真实能力与现有代码复用

- 先证明独立目标（不是两个指向同一 Engine 的 context；读回启动源、独立实例/Generation、地址与身份、Owner 控制及唯一 Writer），源/恢复隔离；复用 #139/#147/#198/#201–204/R2E/B4，但单机 ledger 不是抗外部克隆/回滚或独立外部授权。
- 证明可信执行及独占：明确实际 Supervisor 与普通调用方身份、不可绕过的凭据/执行/网络/证据通道；#184/#198/#201–204/#206 只是现成部件，不能推出真实签名器或独立 HTTP 记录器。若路径不采用 S3，必须单独审查替代权威与旧威胁模型兼容性，不用本机锁冒充原 S3 防回滚合同。
- 证明退出：复用 #200/R2–R4 已审原件与 NO-START、#191 空机退出历史、#211/213 exact receipt 和计数检查；新的环境、实例、角色和出口必须重新识别，当前所有可选路径均缺至少一项必要实证。没有路径可直接打开旧 cap_exit/activate_live/G02。

### 3. 最小可行路线及停止条件

本轮可完成的是筛选与能力缺口登记，**无已证明可执行的路线，不能编造完整请求预算或提交运行申请**。优先零新增云费用的候选只限已有 Owner 控制的独立虚拟化环境：先确认本机是否有现存可用独立 VM/hypervisor、实际 OS/CPU/RAM及虚拟化支持；不要启动、安装、启用虚拟化功能或更改现有 Docker。若存在且可访问，再独立核对实际隔离、既有受保护资源与可信管理路径，审是否可在获准的独立环境里复用原组件和独立恢复；若要放弃 S3 权威模型，须另行 Owner 决定容许的信任及故障边界、真实退出保障，未经批准不得改变。若没有现有可用独立环境，停止当前三步，无新预算、临时服务或付费产品；交 Owner 决定是否授权评估新的专用隔离目标，而非继续无止境的离线 Mock。

S3-A 条件性预算38/43/48/51仍按 #213、原上限不扩大；未获得实际新权限/源/独立退出原件，不能重算为全通过。工时64–109 /70–121 h仅条件预测、实际 UNKNOWN、预算 TBD；没有门禁关闭，不机械扣减。仅同步五份既有中央文档，不修改 Registry 候选2.37/1053、源码、SDK、测试、权限、合同、AWS、Grant、Actions、Docker、SQL、迁移、备份恢复或 Main。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；S3-A HOLD/NO-START；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

### 4. Owner 本机只读补充观察（19:33 UTC）

2026-12-26 19:33 UTC — Owner 提交 Windows 本机只读实机观察：现为 Windows 11 Home 64-bit（更新早前 Windows 10 Home 历史观察，不将历史记录改写），约16 GiB RAM，HypervisorPresent=True；wsl.exe 可通过当前命令解析，VBoxManage.exe、vmrun.exe、Get-VM 未解析到，不能推定绝对未安装。当前未确认任何独立 VM 或第二 Engine；Owner 未连接给开发现场，未执行 WSL/Docker/VM。原始含版本/容量/路径的 Owner 转录按授权留私有证据仓，按观察日期复用；避免重复询问未变化基线，不能将历史可变观察当永久现场验证或运行授权。候选 S3-A NO-START，实际执行路线仍 HOLD。

Owner 提供四组已完成的 PowerShell 只读命令及输出：Win32_OperatingSystem、Win32_ComputerSystem、Get-Command 四个工具及 Get-PSDrive 文件系统容量。原转录经聊天显示格式规范化后在私有证据仓保存、固定提交读回一致；私有固定引用：`a9617a90725c18df8dede3ed71a14063387a6973` / `P026_Windows_Host_Inventory_20261226/Owner_Windows_Host_Inventory.md`（仅授权私有仓读取）；与旧 Owner 报告区分来源及时间，未经本轮独立直连核验。原记录仅供已批准私有审核渠道，公开仓不复制机器用户名、精确磁盘容量/版本、原始终端内容。用户要求既有机器配置保存并复用，不重复索取；静态配置以最新观察为参考，动态剩余空间、实际运行身份、资源及隔离必须在必要时检查变化。暂不提升正式 Registry pin，既有候选 2.37/1053 不变。

当前筛选：仅确认 WSL CLI 可见；不能单凭 `wsl.exe`、HypervisorPresent 或命令搜索结果推定 WSL2 发行版、独立硬件 VM、可用独立 Engine，或真实 Supervisor/独立退出能力。后续若需继续筛选，首先只读列出现有发行版和版本（`wsl --list --verbose`，不启动指定发行版、不创建/安装），但不把 Docker Desktop 的已受保护环境当新目标。若未证实已有实际可用独立环境，维持第三步 BLOCKED，另由 Owner 决定是否评估新增隔离目标。无任何运行、虚拟化启用、策略、费用、合同、AWS 或资源改变。

### 5. Owner WSL 发行版清单补充观察（19:43 UTC）

2026-12-26 19:43 UTC — Owner 只读 `wsl --list --verbose` 回读仅 `docker-desktop / Running / 2`（当前账户发行版清单）。原转录已在授权私有证据仓固定并回读一致；不存在已列出的独立 Linux 发行版，不能把同一受保护 Docker Desktop 当第二独立 Engine，也不能据此推断其他用户/Hypervisor 的完整资源。将本机现有 WSL 路线标记 BLOCKED，不再重复询问历史基线，不启动/停止/安装/创建 VM。第三步执行预算仍不可建立；继续 P0-26 OPEN / S3-A NO-START / G02 BLOCKED / V1 NO-GO。

Owner 原始聊天转录归档于私有证据仓固定提交 `b8ae343bdd43ea1a9cd756f607ddbc5af790ab43`，`P026_Windows_Host_Inventory_20261226/Owner_WSL_Inventory.md`，只读复验 Git Blob `d4e565be7a15340b9e70d77aa30570565d05697f`。本轮不再区分重复的主机配置，只补这一项动态观察，独立审核仍限 #214 固定候选文档与证据边界。在现有已知候选中，没有已证实可复用的独立运行设施；不得在原 Docker Desktop 中继续 P0-26 实机操作。若 Owner 选择新测试环境，只允许首次另审独立环境及安全退出、实际费用约束，禁止现有路径自动升级、安装或创建资源。历史独立空机、#198 #201–204 #206 #200 R2–R4 等有效成果按范围复用，不重复验证已有实际退出。Registry 2.37/1053 保持、Main 不变，64–109 /70–121h 仅条件预测不变。

## 2026-12-26 新专用隔离目标限定比较

2026-12-26 19:50 UTC — #214 全部五份文档及环境筛选限定独立 PASS_SCOPED，Owner 确认没有现成独立主机，仅批准评估新隔离目标。比较 VMware Workstation（免费，厂商支持 WHP 共存机制但实际版本/主机未认证）、VirtualBox（Hyper-V 共存有已知限制）、新增 WSL（共享 utility VM，不作独立 VM）、历史 AWS 双 EC2（可复用已审空机证据，但不解除权限与退出）。建议优先 VMware/WHP 在不关闭现有 WSL/安全功能、不重启或影响受保护资源的条件下仅做兼容性前置评估；若无法保证共存，停止本机路线。新虚拟机本身不是外部 authority；不得以同一宿主管理员、可回滚 VM 或共享文件替代一次性真实授权、独立记录或安全退出。原 S3-A NO-START，未批准安装、创建、费用、合同修改、授权或合并。

### 1. 事实与复用

[固定 #214](https://github.com/ccczzzh/CoupleJudge/pull/214) HEAD `d4c1569a8d21731a7528b94e053ead44b53ab099` / Tree `bddc95adeecc0f3dbe78cc80b59cebbc6f04b599`，Owner 19:50 UTC 转交独立限定 PASS_SCOPED，随后明确无现成独立主机，仅批准评估。旧 Main `a988f145cf3979b29fd6849c43645053ffb9574f`、Registry候选2.37/1053不变。复用已保存 Owner Windows 11 Home 64-bit/~16GiB、HypervisorPresent=True、唯一 docker-desktop WSL2 的观察；磁盘剩余容量按私有已存历史看足以讨论小型候选，不披露精确容量/路径或声称实时足够。无现场可访问独立主机、不重复索取已保存静态配置、不读取现有 Docker 或启动任何发行版。实际空闲 RAM、CPU 支持、WHP feature 当前状态、稳定版本兼容性仍未知。原来的完整虚拟化角色/版本问题按微软当前官方资料补核，不通过修改系统策略来解决。

### 2. 比较（只读官方文档，未下载或安装）

| 路线 | 依据与取舍 | 结论 |
|---|---|---|
| **VMware Workstation Pro** | [官方免费许可](https://blogs.vmware.com/cloud-foundation/2024/11/11/vmware-fusion-and-workstation-are-now-free-for-all-users/) 及 [26H1发布说明](https://blogs.vmware.com/cloud-foundation/2026/05/14/announcing-vmware-workstation-and-fusion-26h1/) 确认个人/商业/教育免费；[厂商 Hyper-V 共存说明](https://blogs.vmware.com/cloud-foundation/2020/05/28/vmware-workstation-now-supports-hyper-v-mode/) 解释 WHP 路径，[25H2发布说明](https://blogs.vmware.com/cloud-foundation/2025/10/14/vmware-workstation-fusion-25h2-embracing-calendar-versioning-and-new-features/) 提供运行模式可见性。不是对当前 OS build 或实际 WHP 状态的兼容保证；仍需固定当前受支持版本、完整安装原件和许可、签名 SHA、设备/驱动及现有 Docker 保护/退出预案。 | 首选条件候选；不选择过时版本规避检查，不关闭 WSL/Hyper-V/VBS/Memory Integrity 或重启。若安装需要主机功能变更或威胁原资源，停止并单独决策。 |
| Oracle VirtualBox | [7.2 Hyper-V/WHP 文档](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/AdvancedTopics.html)、[故障说明](https://docs.oracle.com/en/virtualization/virtualbox/7.2/user/Troubleshooting.html) 明示共存与性能/冲突限制；实际驱动和当前主机未验证。 | 不作为优先路径，不采用关闭 Hyper-V 或安全功能的 workaround；不安装扩展包。 |
| Windows 完整 Hyper-V | [微软官方安装要求](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/get-started/Install-Hyper-V) 明确 Home 不支持完整 Hyper-V 角色。 | 不绕过版本限制、不升级或启用角色。 |
| 新 WSL2 发行版 | [微软 WSL 架构](https://learn.microsoft.com/en-us/windows/wsl/about) 与[版本比较](https://learn.microsoft.com/en-us/windows/wsl/compare-versions) 说明共享 utility VM/kernel 等边界；新增 distro/daemon 并不自动提供完全独立 VM/host 网络边界，且现有受保护 Docker 正运行。 | 不推荐替代独立 VM；不安装、导入、启动或更改 WSL。 |
| AWS 双专用 Debian EC2 | 复用 #191、实际首启/空机与资源退出证据，原 AWS Free Plan/额度为 Owner 观察；[官方 EC2 Free Tier](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-free-tier-usage.html) 说明实例资格不等于无限免费的资源。历史40GiB存储和两台t3.small/48h基础情景约USD2.99（抵扣前，非当前报价、账单或新增预算）；须另批核对当日价格及资格、资源与期限。 | 备用候选只用于实际 Linux Guest；S3-A 控制方案不变且 NO-START，重新建空机无助于未解决的授权/退出，先不创建。 |

### 3. VMware 路径最小前置与真实边界（非实施方案）

1. 先以现存主机观察和官方兼容材料，若 Owner 另批准，仅只读补足之前未取得的 WHP feature、实际 CPU/空闲 RAM、虚拟化及现有受保护工作状态。16GiB 总量不是可分配 RAM；可讨论两台隔离 Debian 13 amd64 空机、每台2vCPU、2GiB 初始 RAM、20GiB独立根盘的历史等量**候选**；实际需求/余量及存储位置待验证，不承诺可同时运行。可先在有效条件下评审单台空机兼容性，再评审第二台与隔离，禁止为满足数目牺牲宿主/原 Docker。当前不要求重报已存配置。
2. 虚拟化产品及两台 Guest 仍须严格分阶段：官方原件版本/签名兼容、不扰动原环境及安装回退/退出保障；取得安装专项授权后才可准备安装，若需要禁用既有安全、修改系统网络、重启、接触原 Docker 或不能安全回退则 STOP/另批。启动前固定每台唯一身份、独立磁盘/Engine、无共享 host filesystem/clipboard/拖拽/USB/公网桥接/默认外网；只允许另批的独立短窗口和精确传输，目标不得读取既有卷、私钥或生产文件。不把 VMware VMID/可变标签或虚拟网卡代替真实身份。Debian 官方新镜像须验证签名/字节，不把旧 AWS AMI 当作本地 ISO；R2/R4 固定制品只复用已核验字节，实际 dependency/maintainer script/NO-START 继续实测门禁。
3. **关键未解决项：权威与退出不随 VM 产生。** #198 原子账本、#201–204 真实源绑定、#206 限定 B 合同、#200/R2–R4 原件继续复用；它们不能提供同一宿主快照/克隆/回滚之后的真正一次性权威。两个本地 VM 虽可隔离 Guest，仍共享宿主和受信高权限管理边界。不能将本机单账本、VM快照、可变日志、GitHub证据仓（即使固定 commit）或可信 Owner 替代独立真实 signer、不可绕过实际 recorder、旧外部 S3 防重放/精确权限合同；若评估非 S3 路径，需先独立审查明确定义其新威胁模型、外部权威（至少在 Guest/VM rollback scope 之外受认证及保全）、实际唯一写入、失败断电/回滚/未知结果不自动重试、实际证据 custody、退出逐资源精确可证明能力，再由 Owner 另批。若必须抵御宿主完全控制、不能证明外部锚点或恢复安全，则本机方案仍 HOLD。仅接受 D 的逐版本风险差异不代表接受上述不同信任风险。
4. 退出先证明新专用 Guest/磁盘/网络/虚拟化运行边界可全部独立关闭、精确回读且不会删除原 Docker 或共享数据；安装器本身的系统级改动、包卸载、重启/网络驱动回退须分别审查。无已批准生命周期、实际费用或新 T0；不借用历史 AWS 截止，不减现行请求与安全门禁。任何无法保证退出或未知状态不启动。运行方案/合同、安装、实际创建、数据变更和真实授权必须分别批准。

**决策：** VMware 条件性首选，只允许先补充未获得的兼容性前置和实际外部权威差异评估；AWS 历史空机路径备用且不得沿原 S3-A 开启。若独立审查认为现有边界无法实现、没有可行无扰动主机条件，则停止该候选；不增加 Mock/重复已有证据/绕过安全要求。当前仅五份中央文档评估，不修改源码、Registry、合同、预算、系统、AWS、VM、凭据或 Main，不运行测试和 Actions。64–109 /70–121h 条件预测、实际UNKNOWN、预算TBD；P0-26 OPEN、STEP-01/02 PARTIAL_BLOCKED、S3-A NO-START、RUNTIME_AUTHORIZATION HOLD、G02 BLOCKED、CI_PASS NOT_ESTABLISHED、R2E HOLD/NOT_ACCEPTED、FIFO NOT_RELEASED、P0-28/P0-29 OPEN、G04/G05 OPEN、V1 NO-GO。

### 4. Owner 选择 AWS 与组织链实际只读阻断（19:58 UTC）

2026-12-26 19:55 UTC — Owner 选择优先 AWS 作为未来隔离 Guest 路径，不许因选型直接开机。19:58 UTC Owner 在指定 Recovery CloudShell 执行一次受账户守卫限制的 Organizations ListParents 只读调用，实际返回 AccessDeniedException、最大重试0；不推定完整 Organizations 权限或特定 SCP/RCP，未取得 #211/#213 所需组织链。保留历史 IAM 模拟的限定证据，不重复测试、扩大权限或升级 Free Plan；按 [AWS API 权限说明](https://docs.aws.amazon.com/organizations/latest/APIReference/API_ListParents.html) 只有管理账户或具委派管理权限成员账户等适用主体可调用，当前会话不能提供该原件。S3-A 继续 HOLD/NO-START，换用 DynamoDB 等服务不解决共同的实际可信授权链。AWS 新 EC2 仍只是未来候选，不能绕过前置。

原命令和错误在授权私有证据仓固定提交 `9e2b282f010662358493b4265c9dc579d4a5f7b0` / `P026_Recovery_Org_Readonly_20261226/Owner_ListParents_AccessDenied.md`，Blob `40963fc4bd1f26b9fa06055d1389f87a36757b40`，实际读回内容一致。Owner 提供的是私有聊天转录而非独立登录 AWS/原生 CloudTrail 取证。命令含目标账户身份守卫；观察到 ListParents 的拒绝而不是 wrong-account 输出。仅记录该会话、该操作及该时点拒绝；不声称所有 Organizations API 均拒绝、特定 IAM/SCP/RCP 生效或存在任何未观察的组织访问。没有实际权限变更、资源写入、重复尝试、账户升级、真实 Grant 或新 T0。

Reuse First：此前 DynamoDB 条件写与 IAM 不能强制普遍 `attribute_not_exists` 的限定判断仍适用（[PutItem](https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_PutItem.html)、[Fine-grained access](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/specifying-conditions.html)）。[当前新注册 Free Tier 服务目录](https://docs.aws.amazon.com/accounts/latest/reference/supported-services-sign-up-new.html) 包括 EC2、DynamoDB、Step Functions；服务列入目录不证明当前账号或具体 API 权限。有限筛选另一项 [Standard StartExecution](https://docs.aws.amazon.com/step-functions/latest/apireference/API_StartExecution.html)：运行中的同名同输入可返回幂等成功，不等于独占调用方，名称可能在90日后复用；[DeleteStateMachine](https://docs.aws.amazon.com/step-functions/latest/apireference/API_DeleteStateMachine.html) 异步退出且涉及版本/别名，仍需真实身份、独占请求/去重、历史保全、异步退出和权限/期限验证。不能作为经审查 S3 版本保留/原授权的直接等效替代，不另开新候选或编写代码。避免因再次发现服务文档而重复原设计。

停止点：#211 原固定实际前置明确要求 Organizations parent/政策完整原件，#213 当前完整预算不成立，本次实际拒绝使依赖该链的路径不能前进；不能用模拟 ALLOW、短时会话、Owner 自报或服务替换掩盖缺失。若需要完整链，必须由已获准的适用组织管理主体通过可信私有渠道提供原始证据；不向外部联系、不提权、不改变账户结构或 Free Plan。若无法得到，则保留旧合同硬 HOLD，由 Owner 独立决定是否另行评估具备同等必要安全保障且不依赖该受限能力的替代权威/运行路线（不是跳过原门禁），或暂停 P0-26 现场路线。任何新 EC2 申报必须待必要前置、独立审查和明确另批后进行，绝不复开已经退出的旧资源。VMware 条件候选保留评估记录但非当前 Owner 选型。仅同步五份中央文档，不新增 Registry、代码、预算或候选测试；64–109 /70–121h 仍条件预测，实际UNKNOWN、预算TBD。全局门禁维持 P0-26 OPEN、STEP-01/02 PARTIAL_BLOCKED、RUNTIME_AUTHORIZATION HOLD、S3-A NO-START、G02 BLOCKED、CI_PASS NOT_ESTABLISHED、R2E HOLD/NOT_ACCEPTED、FIFO NOT_RELEASED、P0-28/P0-29 OPEN、G04/G05 OPEN、V1 NO-GO。

## 2026-12-26 AWS Guest 与本机独立授权限定复用评估

2026-12-26 20:07 UTC — Owner 仅批准评估 AWS 双独立 Guest + Windows 处于 Guest 之外 的受信授权/证据保管组合（非运行批准）。实际固定源码回读：PR75 WindowsGrantSession/GrantIssuer/ProtectedStore 等仍 Draft、Native NOT_EXECUTED，依赖本机 SID/PID/Job Object/命名管道和 ECDSA，不能认证远程 AWS Linux、替代 #206 Ed25519 B 合同或现成充当真实权威；#198 POSIX 账本亦非 Windows 即插即用，#94 Linux 边界仅局部 scoped。可复用受审协议语义、原件/崩溃停止规则、Guest 观察/安装证据，不重复旧测试。替代模型只有在经批准的 Windows 独占签发/实际记录、远程 Guest 同源身份、持久外部锚点、防回滚/重放及全生命周期退出证明成立后才可能与新限定合同匹配；目前真实主体和跨机传输均未建立，AWS 控制面完整组织链仍缺；不可绕过原 S3-A、假定新合同或使用本机会话代替。原 Free Plan 不升级、S3-A NO-START、P0-26 OPEN、实际运行 HOLD。

### 1. 范围与实际源码身份

Owner 20:05 UTC 确认仅当前 AWS Free Plan、无另一个已授权 Organizations 管理主体；20:07 UTC 仅批准评估替代模型，不批准放弃旧授权要求、运行、代码接线或改变合同。原 [#215](https://github.com/ccczzzh/CoupleJudge/pull/215) 固定 `9587d426e04d43140cf316044897acd500b101da` / Tree `694397c55ab23d9195e323b2f7b0e7e4118a1c01` 独立文档限定 PASS_SCOPED，仍 Draft。Main `a988f145cf3979b29fd6849c43645053ffb9574f`。依据已存 Windows11/WSL清单、历史 #191 双机身份/退出和 #211/#213/215实际权限证据；旧 S3-A 仍无法满足必需完整组织链、预算与退出，不为寻找新存储服务重复探测。Owner 本机只是身份候选未直连，实际权限、原件下发与运行组件不成立。

| 固定资产 | 实际回读与复用边界 |
|---|---|
| [PR75](https://github.com/ccczzzh/CoupleJudge/pull/75) HEAD `3402b8bdf365e2fcfb18b7312d307a09b1279229` | GitHub 回读 Open/Draft/unmerged；Main 对应 Development/Review/B53_F06_R33 源路径不存在，不以 Testing/Runs 或 archive 的历史副本代替固定候选。既有 F06 PASS_WITH_LIMITS / Native NOT_EXECUTED，#75不能被当作已批准的 Windows 实际运行信任。 |
| [GrantIssuer.cs](https://github.com/ccczzzh/CoupleJudge/blob/3402b8bdf365e2fcfb18b7312d307a09b1279229/Development/Review/B53_F06_R33/GrantIssuer.cs) `6c77716309b98d79ea10dd2e9985a9e925d288db` | 现有 ECDSA SHA256签名、Scope、Manifest、From/Until、已启动同 SID/PID/created 的 Observer/Child/job 判定、FileMode.CreateNew/WriteThrough/Flush(true) 本地按 Approval Guid + phase 写标记，故障烧毁 grant，不重开；B 的唯一 slot 是 exercise/stage 等稳定语义，不能把任意新 Guid 当防重放。#206实际 Ed25519/schema不同，不互换签名或重用旧scope。 |
| [WindowsGrantSession.cs](https://github.com/ccczzzh/CoupleJudge/blob/3402b8bdf365e2fcfb18b7312d307a09b1279229/Development/Review/B53_F06_R33/WindowsGrantSession.cs) `67411c104f1ed71f6aa45c5ce9668ba3f7267a82`、[ProtectedStore.cs](https://github.com/ccczzzh/CoupleJudge/blob/3402b8bdf365e2fcfb18b7312d307a09b1279229/Development/Review/B53_F06_R33/ProtectedStore.cs) `f8e88f840b3c474734eb4e92f6d5cc8a3c627bf0` | Windows本地 named pipe/持有内核句柄/受保护文件 ACL及禁止 reparse point，签名 audit 只用 MicrosoftSoftwareKeyStorageProvider 的 CNG key，独占创建+读回；不证明 TPM/外部 WORM、不证明 Host admin或恢复副本不能替换、不是 SSH或网络远程进程身份。原件及历史负例仅限本地 scope。 |
| [GrantChannel](https://github.com/ccczzzh/CoupleJudge/blob/3402b8bdf365e2fcfb18b7312d307a09b1279229/Development/Review/B53_F06_R33/GrantChannel.cs) `3647adf41574b29b2b058728e2c0c27ce796b8e6`、[WindowsLaunchBoundary](https://github.com/ccczzzh/CoupleJudge/blob/3402b8bdf365e2fcfb18b7312d307a09b1279229/Development/Review/B53_F06_R33/WindowsLaunchBoundary.cs) `2f4761c8a8214bfea780df2fabfe24dff9cb704f`、WindowsLauncher `57e1a24b9c669bc7a8c891435a5a40a36231463f` | named pipe server/client ProcessId、本机 Windows Token/SID、job成员/过程Generation。不能用远程自报 PID、SSH登录名或 Windows host 本地 Job 模拟 AWS Guest 受监督的进程。 |
| [#94 merged linux_boundary.py](https://github.com/ccczzzh/CoupleJudge/blob/a988f145cf3979b29fd6849c43645053ffb9574f/Development/Review/B53_F06_Linux/linux_boundary.py) `0de4bc1a00f07b9809f1066d5c9da3b40b097943` | Linux本地 pidfd、uid/proc namespace、AF_UNIX/SO_PEERCRED、自身权限及本地进程关系、单次记录与deadline；复用同 Guest 内部隔离检查，不能将跨网络的 Windows主机看成该 Unix peer，仍非实际 F06/完整 G02 通过。 |
| #198 `aws_once_ledger.py` Blob `f8b8da4ec8723ef4a0e09ae65c0edb66f9fdfa9a`、#201 `aws_trust_ingress.py` Blob `f7d40d5ea947df35d438030f3b0da054bdb3c5e4`、#202 `aws_coordinator_readback.py` Blob `652231cc14ea43b67dae04f35cf82ff2d61743a8` | POSIX 绝对路径、uid及mode、dir_fd/O_NOFOLLOW/fsync、原件锚点、一次性稳定 once_key、UNKNOWN_NO_RETRY；当前 Windows 不具备原 POSIX 接口/语义，不直接调用，不将 Windows FileMode.CreateNew 等价为完整安全。明确不证明管理员操作、断电、恢复/克隆或双协调器；现有 activate_live 硬HOLD。 |
| #203/#204 Guest capture/handoff Blob `6f5dfb0f41cb4726ec2aed7141b334b53952f43a` / `e2b062b6d2b204aa9f5d915b4bebe801d76d94e0`、#206 B comparator `1b204b9123a167f5f10490eb8d3307385f0e675d` | 固定原件字节与 Boot ID/window/deadline/plan/source/readback绑定；#206明确 Owner-attested review ≠ reviewer signature，Ed25519 双角色，仅限非生产合成安装比较，grant_consumed=false，activate_live HOLD。不能扩大到生产/G02或替代真实权威。 |

### 2. 候选最低边界（评估，不是已批准新合同）

- **职责分离**：AWS 仅提供隔离 Linux Guest，历史 signed IID、固定 AMI、Owner 验证 host key、独立网段/专用根盘及临时管理窗口和实际退出记录可复用方法。新控制面权限、实际运行身份、首启和退出仍需真实授权及读回，AWS管理账户无完整组织链的事实没有被修复；若继续要求当前合同全部组织证据，不能运行。仅在独立审核认可单独的新权威模型、明确哪些必要控制仍需实际授权链证据且不会降低安全要求后，才讨论分阶段、对资源写入方独立的 Windows 权威。不得把 AWS CloudShell 或 Windows Owner 自报当成独立可信身份。
- **Windows 信任根与单次消费**：候选需真实独立于 Guest 的已认证主机、实际受保护目录/进程身份/固定签发材料及可信记录器，普通调用方不能获得该权限；控制面与签发、执行/记录角色的实际隔离需证明。只复用 #75、本地专用 ACL/独占写入/审计签名，以及 #198 稳定 slot 和未知终态语义；选择兼容现有 Ed25519 B 证据合同或经独立审核的新明确域，不删原A/G02核验器。任何重启/恢复/丢失 ledger/克隆均 fail-closed、不得重新签发/重试旧 slot。外部于该 Windows 信任及恢复范围的持久真实高水位/见证尚不存在；固定 Git Commit 与人工确认只是证据，非原子消费、不可撤回外部权威；不能抵抗 Windows admin/受信进程失陷。若威胁模型需要该防护，或不能证明异常后保持终态，停止，不默认接受新的剩余风险。
- **跨机实际传输/执行**：Windows 本地 NamedPipe 与 Linux Unix socket peer identity 无法跨 SSH 证明同一个进程或真实执行边界。新合同须固定远程 host key/new signed IID、独立实际 Supervisor / Engine generation、受控的单一短时通信、精确输入/输出原件、独占发送与直接 ACK、真实记录边界及实际 Guest 内部权限/进程/命令限制；Guest 不持有 Windows 权威签名私钥/管理凭据，普通用户不可发起任意写入。旧 Owner-only /32 临时 SSH 与验签只证明管理窗口和 Guest 身份；不证明受限 SFTP/命令/运行授权，不能直接当 live ingress。#203–204 capture 可复用但真实可信来源仍需授权核验。不能把普通管理 SSH、Root 远程 shell 或复制的 Grant 文件当作受控执行器。
- **安全退出/预算**：Windows 本机 privilege/服务/key/ledger 安装可能影响宿主；AWS 资源创建、网络、IGW、EBS、ENI、凭据等必须按新精确身份独立审批，清理与证据 custody 不能删原业务资源。原 EBS/ENI/专用 VPC 退出 PASS 只能复用方法，旧绝对截止不重置或沿用；新的资源和时钟没有获批。若改用非 S3 权威，不再沿用 S3 的38/43/48/51预算作为完整新路径，也不声称新路径无成本；证明完整最坏请求数、时间、权限、未知失败和退出保障才可启动。禁止为诊断阻塞提前创建资源或签发真实 Grant。

### 3. 结果和最小继续条件

**CONDITIONAL_EVALUATION_ONLY / MISSING_TRUSTED_WINDOWS_AUTHORITY_AND_REMOTE_PROOF / NO-START。** 实际回读确认多项既有组件可按语义复用但无现成跨平台运行器；PR75 的 Native 证据未闭合，#94和#198/201–206不能组合成真实外部权威，当前无 Windows 控制通道及独立高水位原件，也无批准的替代完整授权链。停止新增模拟器、重复历史测试、改变合同或资源。若有真实受信 Windows/Guest/外部持久见证可用、独立审核认可严格等效保障与完整退出，才另行提交最小实施决定；否则停止该路线，保持现有 P0 真实阻塞，不自动扩权、不升级 AWS、不继续设计递归。原报价和工时仅条件性预测，64–109 /70–121 h、实际UNKNOWN、预算TBD不变。五份既有中央文档，候选 Registry2.37/1053及Main不变。没有软件安装、凭据、AWS 实机调用/创建、测试、运行、恢复或合并。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；S3-A NO-START；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。
