# BTWN / CoupleJudge — Daily Handover 2026-12-20 EOD

> 2026-12-20 — P0-26 连续离线推进：#181 固定解释器 FD/入口字节并复用 #180 父进程退出门禁；后续堆叠候选复用 #179 证据类型和授权入口，增加私有有界交接及父进程原截止核验（6/6 定向通过）。真实启动、映像、解释器安装与完整模块身份、整 Job、G02 与 V1 状态均未提升。 [本轮统一交接](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)。

> 2026-12-20 — #179 已合入 `9878dcb`，阶段内计时补正在离线范围通过。下一非激活候选仅补外部父进程退出门禁及可信启动约定；5/5 定向验证，真实镜像/解释器/加载来源、启动器、整 Job 和证据交付仍 HOLD，不标记 P0 完成。 [台账](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)

> 2026-12-20 — #179 初版 `7531afb` 独立审核 HOLD（CJ-LL-125）：仅确认计时器仍在运行，不足以约束原截止。修订仅补早置计时器和原截止上界检查；4 项新增离线检查及 1 项受影响内核终止回归通过，限定复审待完成。未改变真实运行及发行门禁。 [本轮定向原始输出](../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/HOSTED_SPECIALTY_DEADLINE_DELTA_RESULTS.txt)。

> 2026-12-20 — #178 已合并至 `daf6b7b`。续接 P0-26 STEP-01：同一专用 worker 依序调用既有 authorize、consume 与 #178，只接受 NOT_EXECUTED；入口至返回使用 Linux 内核计时器限制 30 秒。10/10 新增离线检查、14 个固定依赖 Blob 已核对；独立审核待完成。真实 Runner/加载身份、外部 watcher、Engine 独占/TOCTOU 与运行授权未建立；G02 BLOCKED / V1 NO-GO。 [现有执行台账](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-20专用-worker-与硬截止候选)

## Hosted 专项工作流消费后调用（草稿）

2026-12-20 — #177 已合入 `8707d76`；本草稿新增专项工作流消费后调用约定、受限只读 GitHub API 与 #177 的实际调用。7/7 新增离线用例，无历史重跑。不安装 Workflow；实际 supervisor、固定 bootstrap 与现场授权尚未建立。

## P0-26 专项入口调用候选

2026-12-20 — #165–#176 已集成至 `18b3a5f`；本草稿仅补 P0-26 只读入口调用：以现有授权和 run 身份检查包住 #176 预检，6/6 定向自检。尚未接入任何启用工作流，`RUNTIME_AUTHORIZATION=HOLD`、`G02=BLOCKED`、`V1=NO-GO`。 [统一台账](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)。

## 专项入口预检草稿（未合并）

2026-12-20 — 基于 #175 的专项预检草稿：绑定已有已消费授权、V2 工具与源码输入，不注册运行入口；7/7 定向开发自检，首次准备错误 CJ-LL-123 保留。真实 Runner 执行身份、独占与写入仍阻塞。 [台账](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)。

## Hosted Runner 输入锁 V2 与源码 payload（草稿）

2026-12-20 — 在 #174 固定 HEAD `50afd1b6af5515c15af84425c78076c8b7466f34` 上提交 STEP-01/02 Hosted Runner 输入锁 V2 与源码 payload 绑定非激活候选。复用 #174 canonical 锁、既有 consumed pins/marker、工具文件身份核验、#148 source_staging、#157 source_input 目录 FD、#172 HostedAllocationRecipe。V2 固定候选 /usr/bin 下 mount/dockerd/containerd/containerd-shim-runc-v2/runc 五项文件及 reviewed source commit、payload SHA256；拒绝 V1/缺项/路径替换/源 commit 或不可变 bytes 不匹配。mount 与 launch 入口验证同一锁和 payload，启动前及启动后核对传递工具文件身份；source_input 复用原有有界单次 FD 读取和双 pin，核对 recipe/lease/marker，返回 immutable bytes，不写卷、不加载执行源码。43/43 定向离线通过（11新增、32受影响回归）；普通临时合成文件与 mock 运行。未取得实际 Runner 文件、实际 checkout 或加载执行证据；五路径是候选约束而非实际 Runner 调查结论，未证明 daemon 实际选择的子进程、loader/库、镜像、root trust、check-to-exec 原子性、挂载后 payload 和 Python 实际执行身份。仍保留无条件 mutation HOLD；真实可信源码包、Helper/Volume staging、独占 writer/Engine 原子边界、SQL/CLI/Exec 与现场验证须按 #167 同一专项授权。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；STEP-20=PARTIAL；P0-28/P0-29=OPEN；G04/G05=OPEN；V1=NO-GO。未合并，不解锁后续17项。

## Hosted 直接工具锁及授权绑定（草稿）

2026-12-20 — 在 #173 固定 HEAD `081a112bd939cab967ac2661446d982e97ec9099` 上提交 STEP-01/02 Hosted 直接工具锁与现有授权绑定非激活候选。复用现有 PINS、canonical、digest、unique_object、consumed marker 和 dockerd 文件身份检查；通过 pins_hash 和 dependency_lock_sha256 固定规范 JSON 域 CJ_P026_HOSTED_DIRECT_TOOLS_V1，锁定 /usr/bin/mount 与 /usr/bin/dockerd 两项直接调用工具，拒绝旧不透明 digest、错误路径/字段、非规范 JSON、替换 pin/receipt；mount 前及前后检测工具身份，dockerd launch 从授权绑定清单取值而非调用方单独传入 SHA。29/29 定向离线通过（9新增、20既有，含一项未改变的 lease 边界回归）；全部特权操作 mock，未读取真实工具哈希，未生成实际 Runner 清单/Grant。该锁不包含 containerd/runc、动态加载器/库、完整 Runner 镜像、可信 source staging；root 信任、检查至 exec 间隙、真实独占写入及服务端原子边界仍未验收；现有无条件写入 HOLD 保留，不开放实际 POST/DELETE/Exec。真实运行仍走 #167 既有专项申请。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；STEP-20=PARTIAL；P0-28/P0-29=OPEN；G04/G05=OPEN；V1=NO-GO。未合并，不解锁后续17项。

## 动态资源回执/ID 绑定（草稿）

2026-12-20 — 在 #172 固定 HEAD `76c19065af9b9419ed754f9c711ac0915d25760f` 上提交 STEP-01/02 allocation 同连接回执/动态 ID 非激活候选：复用 `Lifecycle.prepare/allocate`、`AllocationReceipts.accept`、31项模板及 #165–172 writer/peer/Reader，绑定原始不可变计划对象、单一 allocation session/游标及已收回执快照；仅从同一绑定连接的完整响应和最终 peer scope 关闭后解析 create ID，按序解析后续固定操作；原生命周期检查 image/absence/volume、created/start/running 身份，未全完成不得认领观察 Controller。拒绝替换计划、注入 ID、重复/跨 session 及未知结果；不输出真实 ownership witness。实际 `_require_hosted_mutation_acceptance()` 无条件 HOLD，未开放 POST/DELETE/Exec。首轮27项通过（含 fixture TestCase 导入导致额外发现/重复的已有测试）；收紧实际候选后改为模块导入，最终13新增定向用例及2受影响 recipe 回归 15/15，通过；两轮原始输出及 SHA 保留。31步正向仅在完全 mock peer 且测试局部 mock 写入门禁时验证，未真实创建资源。真实工具/Grant、写入独占及服务端原子边界、资源所有权、SQL/CLI/Exec、实际运行验收仍未建立。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；STEP-20=PARTIAL；P0-28/P0-29=OPEN；G04/G05=OPEN；V1=NO-GO。未合并，不解锁后续17项。

## 预运行 allocation 模板及绑定（草稿）

2026-12-20 — 在 #171 固定 HEAD `205038302b9fccab11cabba1290d8096163e0372` 上提交 P0-26 STEP-01/02 预运行资源分配模板/启动后绑定非激活候选：复用原 `engine_lifecycle` 31项分配 prefix/create/start/inspect 操作及 `allocation_intent` renderer，不改变既有 synthetic 操作和旧 MutationRecipe SHA domain。新 `CJ_P026_HOSTED_ALLOCATION_TEMPLATE_V1` 固定 pins（排除自引用 recipe 字段）、backend SHA 与符号操作模板；通过既有 `mutation_recipe_sha256` 字段精确绑定新域，旧 fixture digest 不可冒用。启动后核对原 consumed marker、pins/lease、workflow/execution、source、实际 run/Generation 及 launch writer，单次绑定，仅替换经验证 run ID，容器 ID 保留符号，返回不可变规划证据；带 recipe 的 Hosted observation claim 必须先绑定。18/18 定向离线（11新增、7受影响回归），旧 fixture 流程复用、无真实写入。该绑定不是 grant/工具 manifest 的现场验收、实际资源所有权或同 peer 认证创建回执；真实 ID 解析、可信 allocation/source staging、exclusive mutation、Engine 服务端原子边界、SQL/CLI/Exec、运行验收尚未完成。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；STEP-20=PARTIAL；P0-28/P0-29=OPEN；G04/G05=OPEN；V1=NO-GO。未合并，不解锁后续17项。

## Controller/Helper 只读交接（草稿）

2026-12-20 — 在 #170 固定 HEAD `1bd20794f6f46ae6390586f8eb1487053f7441bc` 上提交 STEP-01/02 Controller/Helper 只读交接非激活候选：复用原 `PLAN` 四个固定容器 GET、IdentitySlots、AllocationReceipts.collect、#165–170 launch/peer/独占 Controller/同连接发送边界；核对 consumed lease/pins_hash、workflow/execution/plan/recipe 及既有分配对象、slots 与实际返回 ID；采集后关闭 transport，仅输出观察哈希及 `allocation_provenance=NOT_ESTABLISHED`、`phase=NOT_EXECUTED`、`runtime_authorization=HOLD`。Hosted contextual transport 禁止进入模拟 LocalPhase 或模拟 Exec 结果分类，不新建 allocation witness、Grant、Engine、Helper 或 SQL 执行器。12/12 定向离线（8新增、4受影响回归）通过，既有 fixture 使用原本地 IPC，未进行真正 Engine/SQL/Exec。真实分配/源 staging/工具及 grant pin、实际唯一写入、Engine 端原子边界与可信 SQL/CLI/Exec、独立运行验收仍未完成。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；RUNTIME_AUTHORIZATION=HOLD；CI_PASS=NOT_ESTABLISHED；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；STEP-20=PARTIAL；P0-28/P0-29=OPEN；G04/G05=OPEN；V1=NO-GO。未合并，不解锁后续17项。

## STEP-02 TOCTOU 客户端发送边界（草稿）

2026-12-20 — 在 #169 固定 HEAD `962d9a6f3a0f33cc9ee9462479a8f92f1683486f` 上提交 STEP-02 TOCTOU 客户端发送边界非激活候选：复用独占 `_HostedWriter`、同连接 pidfd/peer、marker、IdentitySlots、固定 GET plan 和 Reader，统一原 observation wire 编码；在已连接的同一 peer 发出唯一请求前复核 peer/lease/plan/slot/游标/实际 wire，结束响应及关闭后复核，漂移终止且不返回结果、不推进游标、不重试；启动 probe 不允许发送 API 字节。24项不同定向用例最终均通过（13新增、11受影响回归；首轮23 PASS/1 FAIL，旧 fixture 期待原始 socket，保留失败原始结果，仅更新该测试并单项复测 PASS）。实际 POST/DELETE/Exec 仍拒绝。此为客户端 pre-send/response 边界，不能将多次 Engine API 调用变为服务端原子 compare-and-mutate，不证明真实写入独占或授权。实际 grant/tool pin、资源写入原子边界、Controller/Helper 真实执行和现场验收仍 HOLD。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；STEP-20=PARTIAL；P0-28/P0-29=OPEN；G04/G05=OPEN；V1=NO-GO。未合并，不解锁后续17项。

## STEP-02 单一 API Controller（草稿）

2026-12-20 — 在 #168 固定 HEAD `134633a9359e461cbe7774b706e7e61690b5902e` 上新增 STEP-02 单一 API Controller 非激活候选：复用现有 OfflineController 单次锁及 MutationRecipe/Engine 生命周期的历史职责，沿 #166–168 私有端点、启动子进程、marker、pidfd 和同连接 GET 路径，以 launch-scoped `_HostedWriter` 限定一个 supervisor 进程/线程、一次 Controller claim、一个在途连接，直至最终 peer/scope 关闭；重复 claim、非 owner 线程、重入、异常和未知结果 terminal/no retry，fork 继承 guard 不可用，退出退役。17/17 定向离线（13新增、4受影响回归），未真实连接 Engine。GET-only allowlist 不变，POST/DELETE/Exec 仍 HOLD。此为受审可信 root supervisor 内的合作式独占边界，不能证明其他特权主体不可写或 Engine 端检查到变更原子性；真实独占写入及 TOCTOU、真实 grant/tool pin、Controller/Helper 接线、现场验收仍未完成。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；RUNTIME_AUTHORIZATION=HOLD；CI_PASS=NOT_ESTABLISHED；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；STEP-20=PARTIAL；P0-28/P0-29=OPEN；G04/G05=OPEN；V1=NO-GO。未合并，不解锁后续17项。

## STEP-01 真实启动适配（草稿）

2026-12-20 — 在 #167 固定 HEAD `8f741b93af2fc4ef7905f3f1a5b25fb08495854b` 上新增 STEP-01 真实启动适配非激活候选：复用 #130/#136 固定独立 dockerd 启动参数、#165 pidfd/peer、#166 私有 scope、#167 同连接 GET 观察；固定 `/usr/bin/dockerd` 的预审 SHA-256 输入、进程 executable/mount namespace、独占新工作目录、private Socket 0600 与单次 peer-proof 连接相接，最终 scope 与 existing BoundTransport 组合。13/13 新增定向 mock 测试，exit 0；未启动 Engine/连接真实 Socket/实际挂载，未重跑历史有效测试。尚未确立 runner 工具 pin 审核及 grant pin 接线、外层 namespace 与实际运行入口、独占 API 写入及 TOCTOU 原子边界、Controller/Helper 实际写入。STEP-01/02=PARTIAL_BLOCKED；P0-26=OPEN；RUNTIME_AUTHORIZATION=HOLD；CI_PASS=NOT_ESTABLISHED；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28/P0-29=OPEN；STEP-20=PARTIAL；G04/G05=OPEN；V1=NO-GO。草稿未合并，不解锁后续17项。

## 同连接只读传输接线（草稿）

2026-12-20 — 在 #166 固定 HEAD `a3569209c51404d53592c33505674fe779ba0343` 上完成 STEP-01/02 同连接只读传输接线候选：复用 BoundTransport 原固定 GET allowlist 与 IdentitySlots、PR165 launch child/pidfd peer guard、PR166 私有端点 scope，真实 socket 工厂接线源仅非激活。响应须通过同一连接 scope 退出/关闭和期限检查后才可推进游标；最终校验失败或响应不完整 terminal UNKNOWN_NO_RETRY，不返回结果/不重试。14/14（8项新测试、6项实际受影响的既有 Transport 定向回归）通过，未重复未受影响测试。STEP-01/02 PARTIAL_BLOCKED；真实启动入口、专用 VM 可信域与独占写入实证、实际分配/Helper/SQL/CLI/Exec 未闭合。

CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；P0-26=OPEN；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28=OPEN；G04/G05=OPEN；P0-29=OPEN；V1=NO-GO。 工时见[估算](../RELEASE_EFFORT_ESTIMATE.md)。

## STEP-02 私有 API 端点边界（草稿）

2026-12-20 — Owner 确认 Hosted Linux 优先路径；在未审/未合并 PR165 固定 HEAD `3dc11882fc617902305970069764bd68f1eacc5e` 上追加 STEP-02 私有 API 端点边界非激活候选：复用 consume_verified 已消费记录、pidfd 和原 Hosted Engine 启动路径；仅在已独立建立的私有 mount namespace 内由单一可信 root supervisor 创建新 run 专用 tmpfs，核验传播、mount 标识、root 0700、外层 namespace 空目录及授权期限；不连接 Engine。10/10 定向 mock 测试，未实际 mount。STEP-01/02 分别 PARTIAL_BLOCKED / PARTIAL_BLOCKED，独占 API 写入和 TOCTOU 尚未运行验收。

边界为专用 Hosted VM 的可信 root/host/kernel 与受审单一 supervisor，不防恶意 root；root 目录及 mount 隔离本身不能证明无其他特权 API 写入方，也不将私有路径等同于 Engine 端事务原子性。后续必须：在已审特定 runner 用外层可信父进程建立私有 mount namespace、既有授权从外层可验证消费、真实启动器只绑定该端点、目标 socket 0600、同连接 guard 与固定 Controller/Helper 请求序列接线；验证外部/非授权主体不可连接、default/备用 listener 无、未知状态停止。未实现自动清理，未知 mount/daemon 结果保持并等待获准处置；正式运行前明确外层 runner 清理及超时。

CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；P0-26=OPEN；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28=OPEN；G04/G05=OPEN；P0-29=OPEN；V1=NO-GO。 工时见[估算](../RELEASE_EFFORT_ESTIMATE.md)。

## STEP-01/02 优先开发交接（草稿）

2026-12-20 — Owner 优先授权 STEP-01/02：基于 Main `04a10ddc217e5600042ff1128c6bb7d374c0ba8f`，本次 STEP-01 仅增加可信启动方已连接 Unix socket 的非激活实际对象交接候选（原 child、连接前取得的 Generation、root 私有端点、fd inode、SO_PEERCRED、pidfd 存续、deadline、退出关闭）。9/9 定向模拟方法通过，未调用真实 Engine；不改原 activation HOLD。STEP-01 PARTIAL_BLOCKED，STEP-02 BLOCKED；未证明独占写入/跨进程 TOCTOU，未接 Controller 或改变运行基线。候选待独立审核、Owner 另批合并。

恢复点：复用已真实验收的 Hosted Synthetic Transport [PR #130](https://github.com/ccczzzh/CoupleJudge/pull/130)，固定 workflow Blob `f736148c820f0e1a5af4fd5a5cc3020f7dbb9195` 内 Engine/Transport（原范围仅合成传输）。现有 `/tmp/cjp026-…/a/e.sock` 路径与 Generation `/run/cj-p026-…/*.sock` 约束不同，socket 必须满足 0600，父目录 0700；待批准可信专用 Engine 启动路径、root/host 管理域可信边界，证明无其他 API 写入主体、无默认有效 socket/备用 listener/FD 外泄，结合实际 launcher 原始 PID/start/cookies 与同一连接入口。PID/peer/模式、两次检查或普通锁不能证明独占/操作原子性；若可信域无法证明则继续 HOLD，评估 Engine 端原子机制，禁止重复模拟。当前执行环境 Linux UID 1000，无 docker/dockerd；现场授权及资源身份未建立。

RUNTIME_AUTHORIZATION=HOLD；P0-26=OPEN；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28=OPEN；G04/G05=OPEN；P0-29=OPEN；V1=NO-GO；CI_PASS=NOT_ESTABLISHED。 工时见[唯一估算](../RELEASE_EFFORT_ESTIMATE.md)。

## 当前停止点（PR #164 合并，覆盖下方历史草稿）

2026-12-20 — [PR #164](https://github.com/ccczzzh/CoupleJudge/pull/164) Owner 接受独立会话 PASS_SCOPED 并[限定批准](https://github.com/ccczzzh/CoupleJudge/pull/164#issuecomment-7889622293)，已按普通 Merge Commit 合并。固定 HEAD `304615f4171de337648cf71d4d71f6043644245b`，实际离线集成提交 `6431f89cefafaec8c0a876ece520349225813742`，Tree `21ea6f34c330191998767e6c4bf1e2661132b000`；父提交依次为 `1d83290ccb5e9e41d0ccb47330e4e7311b7f2cc3` 和固定 HEAD，8/8 Blob 匹配，候选与合并结果 Compare 0 文件，GitHub 签名验证 true，三类 Actions Runs=0。复用开发方离线 5/5 及独立审核，不重跑；仅 STEP-20 最小拒绝事件记录，STEP-20=PARTIAL、P0-29=OPEN，正式日志出口、读取权限、留存、备份保护仍未完成。CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；P0-26=OPEN；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28=OPEN；G04/G05=OPEN；V1=NO-GO。

连续开发恢复核对：原台账 26 项中其余 25 项均无当前可实施的独立增量；不重复合成组件、不新开空 PR。优先恢复 STEP-01/02：先由 Owner 确认可可信启动且独占写入的实际 Engine 路径及受控验证授权（固定启动身份/Generation、同连接身份、独占写入与 TOCTOU 边界）；待证据成立才推进动态分配与真实 Helper/SQL/CLI/Exec。G03–G05 仍受既有前置门禁限制，STEP-21 日志出口/权限/留存/备份及 STEP-22–26 真实环境验收仍阻塞。未连接/操作真实 Engine、Docker、MySQL、SQL、CLI、Exec、迁移、备份或恢复，未签发 Grant、创建 Secret、释放 FIFO 或触发 Actions。 工时见[唯一估算](../RELEASE_EFFORT_ESTIMATE.md)。

## 后续连续开发草稿交接（尚未合并）

已按[统一执行台账](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)核对 26 个现有步骤；仅 P0-29 最小拒绝事件记录候选（5/5 定向证据）可独立交审。无生产接线；后续 G03–G05 不进入实施，P0-26 的真实可信端点和独占仍是恢复点。现行门禁不变，工时见[唯一估算](../RELEASE_EFFORT_ESTIMATE.md)。

## 当前停止点（最新 #154–#163 合并，覆盖下方历史状态）

2026-12-20 — Owner 接受 [#154–163 合并预检及独立审核登记](https://github.com/ccczzzh/CoupleJudge/pull/154#issuecomment-7888874921)，十个固定 HEAD 已按依赖顺序通过普通 PR Merge Commit 合并，实际源码集成基线 `49eef7dc49040a1095f18e31081152d60b57b18f`，Tree `ebfb6c73970d800ea5bd88b78e38b8d972cefa65`。10/10 父链与 Tree、29/29 项净差异 Blob 匹配；未发现新增 Actions Run。#154 旁支证据 `993d1ec0de5aa3b02bab7d88bbd6feab4dfb3219` 未纳入合并。复用 #154 证据限定复审及 #155–163 九项 PASS_SCOPED，未重复测试。仅离线范围，不构成真实运行或发行验收。RUNTIME_AUTHORIZATION=HOLD；P0-26=OPEN；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28=OPEN；G04/G05=OPEN；V1=NO-GO；CI_PASS=NOT_ESTABLISHED。 [固定合并清单](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)。剩余 P0-26 依赖：可信实际 Daemon/Generation 与同连接身份、独占写入方/TOCTOU 原子边界、真实分配动态 ID 和一次性授权绑定、源与独立 Volume 出处、独立 Helper 及凭据生命周期、可信 SQL Session / CLI / Exec、真实迁移、独立恢复、H3/完整 G02 验收。下一步先确认可信独占 Engine 的最小可行路径及授权边界；未经另行授权不得连接、执行或部署，不再新增仅重复模拟的组件。 工时见 [估算](../RELEASE_EFFORT_ESTIMATE.md)。

## 历史候选记录（合并前）

[P0-26 后续十步](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-20后续十步非激活接线新批次) 已登记十步及其测试或停止依据；现有独立审核仍只适用于原合并版本。新草稿需统一限定复审；真实 Engine、独占、SQL、CLI、迁移和恢复没有获授权或验收。工时见 [估算](../RELEASE_EFFORT_ESTIMATE.md)。

## 历史停止点（#145–#153）

2026-12-20 — Owner 正式接受[第四轮独立复审 #7888097082](https://github.com/ccczzzh/CoupleJudge/pull/153#issuecomment-7888097082) 的 PASS_SCOPED / FULL_PR_REVIEW_COVERAGE=COMPLETE / APPROVE_SCOPED；获批准的九个固定 HEAD 已按依赖顺序通过普通 PR Merge Commit 合并至 Main（#145–#153），实际源码合并基线 `fc885c6e8ebf002134ab0eabf092df9d49d8a8ba`，Tree `59b2fdaacadb3b1806c3f8f63c014ba0e567b4ec`。每个合并父链/Tree/签名回读匹配，58/58 项 PR 净差异 Blob 回读匹配；三类 Actions Runs 均 0，CI_PASS=NOT_ESTABLISHED。复用[原交付证据](https://github.com/ccczzzh/CoupleJudge/pull/153#issuecomment-7887976646)，未重复测试。仅离线候选集成通过，真实 Engine/Daemon、独占、真实 SQL/CLI/Exec、迁移及独立恢复仍未验收；下一步仅现有 P0-26/G02 最小可信运行接线，需保持既有授权限制。RUNTIME_AUTHORIZATION=HOLD；P0-26=OPEN；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28=OPEN；G04/G05=OPEN；V1=NO-GO。工时 64–109 / 70–121 h，实际 UNKNOWN，预算 TBD，不机械扣减。

实际 Merge SHA：[#145](https://github.com/ccczzzh/CoupleJudge/pull/145) [`5bf76fba6dedae77d3a0f952262f0c1d3d0c9136`](https://github.com/ccczzzh/CoupleJudge/commit/5bf76fba6dedae77d3a0f952262f0c1d3d0c9136)；[#146](https://github.com/ccczzzh/CoupleJudge/pull/146) [`a1de721bf19978b729af37b340eb060fe1df218b`](https://github.com/ccczzzh/CoupleJudge/commit/a1de721bf19978b729af37b340eb060fe1df218b)；[#147](https://github.com/ccczzzh/CoupleJudge/pull/147) [`da5bfddfeb2cd73f3cb1cea9191e292a49331fa5`](https://github.com/ccczzzh/CoupleJudge/commit/da5bfddfeb2cd73f3cb1cea9191e292a49331fa5)；[#148](https://github.com/ccczzzh/CoupleJudge/pull/148) [`854808a54111dd77e71e1c672080e1162b0b4e14`](https://github.com/ccczzzh/CoupleJudge/commit/854808a54111dd77e71e1c672080e1162b0b4e14)；[#149](https://github.com/ccczzzh/CoupleJudge/pull/149) [`060f4b44576cadafffd1b08d57eb593c4cc240ee`](https://github.com/ccczzzh/CoupleJudge/commit/060f4b44576cadafffd1b08d57eb593c4cc240ee)；[#150](https://github.com/ccczzzh/CoupleJudge/pull/150) [`ae7bee575f122df9d1cc8f4b17f593ef2742578e`](https://github.com/ccczzzh/CoupleJudge/commit/ae7bee575f122df9d1cc8f4b17f593ef2742578e)；[#151](https://github.com/ccczzzh/CoupleJudge/pull/151) [`6566801115dd61963acb3fbb9e1606ce8cc9d2ba`](https://github.com/ccczzzh/CoupleJudge/commit/6566801115dd61963acb3fbb9e1606ce8cc9d2ba)；[#152](https://github.com/ccczzzh/CoupleJudge/pull/152) [`995844bb27f5e6846a6a65edde590f2c90c22caf`](https://github.com/ccczzzh/CoupleJudge/commit/995844bb27f5e6846a6a65edde590f2c90c22caf)；[#153](https://github.com/ccczzzh/CoupleJudge/pull/153) [`fc885c6e8ebf002134ab0eabf092df9d49d8a8ba`](https://github.com/ccczzzh/CoupleJudge/commit/fc885c6e8ebf002134ab0eabf092df9d49d8a8ba)。

## 1. 历史停止点
依据[固定候选独立复审 HOLD](https://github.com/ccczzzh/CoupleJudge/pull/153#issuecomment-7886792877)，仅整改 PR #145–#153 已有阻塞。九个 PR 仍为草稿。Main 基线 `378a18d25c24d19a137170ddab61d49f0558cb4b` 不变。恢复时分别回读每个 PR 的实际 Base、HEAD、Tree 与净差异，以固定 Git 对象为准，不沿用旧 PR 正文中的 SHA。

- #145：Transcript 固定 Recipe 引用和操作行；已绑定配方必须在下一次操作前继续校验，失败关闭。新命令与原始结果见[绑定修复](../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/TRANSCRIPT_BINDING_FIX_RESULTS.txt)。#153 仅补受影响的[集成定向结果](../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/TRANSCRIPT_INTEGRATION_FIX_RESULTS.txt)。
- #148、#153：归档 shell 参数长度、IPC 类型不匹配和缺依赖 loader 错误，分别使用 CJ-LL-119 至 121。状态与 [Lessons Learned](LESSONS_LEARNED.md) 对齐；原始失败输出保留，首次登记先于修正的远端时序仍 NOT_VERIFIED。
- #146、#147、#149、#150、#151、#152 已有离线证据仅按独立审核确认的原范围复用，不重做；新身份由独立会话核对。详见[十步离线记录](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)。

## 2. 历史测试命令证据
- #153 原始 `INTEGRATED_BATCH_RESULTS.txt`（Blob `a16844c3bbb09db8275491b394439f5b970f0d2c` 与旧固定候选相同）：开发会话实际记录命令 `python -B -m unittest -v test_integrated_fixture test_sql_session_capture`，开发记录来源，不作平台 CI 证明。
- #152 原始 `SQL_SESSION_CAPTURE_RESULTS.txt`（Blob `e924bd1b96ad1ba2488eaa14e70d74f3c44f1cd0`）：开发会话实际记录 `python -B -m unittest -v test_sql_session_capture`；只对应旧版字符串 fixture 的历史 6/6，不证明新正整数接口。
- `RECIPE_FIX_FINAL_RESULTS.txt`、`SOCKET_FIX_RESULTS.txt`、`SQL_INTEGRATION_FIX_RESULTS.txt` 的历史精确命令未能可靠找回：`COMMAND_NOT_VERIFIED`。不修改历史原始输出、不推断命令、不为补历史证据重跑。
- 两份本轮增量结果记录真实 Python 版本、精确命令和退出码。离线，不计入 CI；不把历史结果和本轮执行相加当作回归覆盖。

## 3. 恢复和门禁
先依照各 PR 固定差异做统一限定独立复审，核对 #145 失败关闭、#148/#153 治理与新证据，并复用不变增量；Owner 另批前不合并、不部署、不实跑。真实 Daemon 身份/资源独占、动态分配、实际 SQL/CLI/Exec、迁移及独立恢复仍未验收。没有分配、启动或清理 Docker/MySQL 资源，没有创建 Grant 或 Secret、没有释放 FIFO。未手动触发 Actions。

`RUNTIME_AUTHORIZATION=HOLD`；`P0-26=OPEN`；`R2E=HOLD/NOT_ACCEPTED`；`FIFO=NOT_RELEASED`；`G02=BLOCKED`；`P0-28=OPEN`；`G04/G05=OPEN`；`V1=NO-GO`。

## 4. CJ-STD-001 §7 收尾核对
- [TODO](../TODOLIST.md) 与 [工时估算](../RELEASE_EFFORT_ESTIMATE.md) 在现有草稿更新，Main 未改变；不新增 P0、不扣减估算。
- [Lessons Learned](LESSONS_LEARNED.md) 独立根因登记已补，旧时间证据保留限制。
- [Baseline Registry](BASELINE_REGISTRY.json) 无新增生产身份或运行 pin，不变。
- 本交接与[索引](INDEX.md)、[历程](BTWN_PROJECT_DEVELOPMENT_CHRONOLOGY.md) 一并待独立审核；发布与实跑未关闭。

## 5. 最新限定整改与恢复点

2026-12-20 — PR145–153 第二轮复审 HOLD 后限定整改：#145 `bd77bead87069b7dc92e609beafeb8ef13278caa` 的 Transcript 权威游标与终态改为受保护私有状态、只读属性和单向 close；拒绝普通赋值/删除、回退、跳步、重开及失败重试。绑定、Peer、Generation、操作失配关闭。最终 8/8 定向方法（6 新负测、2 受影响旧方法），#153 仅适配 close 调用且原集成 3/3 定向复测，均 exit 0（Python 3.12.16）。中间 8/8 与 3/3 另存，不跨版本累计。#148 仅补 CJ-LL-119–121 Section 2 索引，原 4/4 不重跑。#146/147/149/150/151/152 核心源码、测试及结果按原限定证据复用，待新身份复审。历史 COMMAND_NOT_VERIFIED / NOT_VERIFIED 保留。此次为开发证据，不是独立 PASS 或 CI PASS；Main 不变、全部 Draft、运行/发行安全门禁不变。预测 64–109 / 70–121 h，实际 UNKNOWN、预算 TBD。

- [最终定向结果](../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/TRANSCRIPT_STATE_FIX_RESULTS.txt) 与 [最终集成结果](../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/TRANSCRIPT_STATE_INTEGRATION_RESULTS.txt)，精确命令、Python 版本、输出与退出码保留；中间结果另存，不推断历史命令。仅本地模拟 Engine/SQL，实际本地 Helper IPC。普通属性防护不等同于 Python 恶意进程内反射或生产 OS 隔离。
- [CJ-LL-119](LESSONS_LEARNED.md#cj-ll-119--shell-argument-limit-during-test-preparation-2026-12-20)、[CJ-LL-120](LESSONS_LEARNED.md#cj-ll-120--helper-starttime-type-mismatch-in-offline-integration-2026-12-20)、[CJ-LL-121](LESSONS_LEARNED.md#cj-ll-121--omitted-dependency-during-offline-test-extraction-2026-12-20) 索引/正文一致，原始证据保持。
- 复用现有 Recipe、Transcript、Scenario、LocalPhase 和集成 Fixture，不另建工具。Reusable INDEX/ADGF 已查，本次为特定未验收候选内部修正，不独立发布资产；真实运行仍 HOLD。待独立会话只读核验最新固定身份与实际增量，不合并。

## 6. 第三轮 HOLD 后最新限定整改

2026-12-20 — [第三轮独立复审 HOLD](https://github.com/ccczzzh/CoupleJudge/pull/153#issuecomment-7887877284) 后仅修正 #145/#153 两个入口前置校验：将 need 放入既有 try，实际精确 Transcript 类型才执行单向 close 并原样抛出；拒绝已推进游标、缺 Recipe、错误类型，确认合法对象失败后 pos/log 不新增、connect/exchange 拒绝；错误类型保留原 HOLD，不调用任意对象 close。#145 新 2/2、#153 新 3/3（Python 3.12.16，exit 0），精确命令及源码 SHA-256 保留。此前 8/8、3/3 等原始结果保留，不重跑或跨版本累计；#148 PASS_SCOPED 及其余六项 PASS_SCOPED_REUSE 按原范围复用，待新固定身份增量复审。Main 不变、全部 Draft；CI_PASS=NOT_ESTABLISHED；RUNTIME_AUTHORIZATION=HOLD；P0-26=OPEN；R2E=HOLD/NOT_ACCEPTED；FIFO=NOT_RELEASED；G02=BLOCKED；P0-28=OPEN；G04/G05=OPEN；V1=NO-GO。预测 64–109 / 70–121 h，实际 UNKNOWN，预算 TBD，不机械扣减。

- [#145 新入口负测](../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/TRANSCRIPT_ENTRY_FIX_RESULTS.txt) 和 [#153 新入口负测](../Development/Review/Persistent_MySQL_R1_20261215/HostedMySQLOffline/TRANSCRIPT_ENTRY_INTEGRATION_RESULTS.txt) 均为纯离线拒绝路径，未启动真实 Engine/SQL/CLI/Exec 或本地 Helper IPC；历史本地 IPC 结果按原范围复用。没有复跑原正例或全量历史测试。
- 历程顶部说明校准至当前日期及 Main，历史固定链接保留。Lessons Learned、Baseline Registry 及既有六个组件源码/测试/结果和 #148 原范围不修改。公共 Reusable 不发布未验收项目内部组件。
- 下一步仅核验新 HEAD、两处入口、五项新负测、文档同步；不重新审核已经通过且仍适用的历史范围。Owner 另批前不合并、不实跑。
