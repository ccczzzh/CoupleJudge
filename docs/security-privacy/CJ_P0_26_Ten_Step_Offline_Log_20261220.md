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
