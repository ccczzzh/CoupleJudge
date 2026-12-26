# CoupleJudge / BTWN V1.0 — 剩余开发工时估算

> 2026-12-26 20:07 UTC — Owner 仅批准评估 AWS 双独立 Guest + Windows 处于 Guest 之外 的受信授权/证据保管组合（非运行批准）。实际固定源码回读：PR75 WindowsGrantSession/GrantIssuer/ProtectedStore 等仍 Draft、Native NOT_EXECUTED，依赖本机 SID/PID/Job Object/命名管道和 ECDSA，不能认证远程 AWS Linux、替代 #206 Ed25519 B 合同或现成充当真实权威；#198 POSIX 账本亦非 Windows 即插即用，#94 Linux 边界仅局部 scoped。可复用受审协议语义、原件/崩溃停止规则、Guest 观察/安装证据，不重复旧测试。替代模型只有在经批准的 Windows 独占签发/实际记录、远程 Guest 同源身份、持久外部锚点、防回滚/重放及全生命周期退出证明成立后才可能与新限定合同匹配；目前真实主体和跨机传输均未建立，AWS 控制面完整组织链仍缺；不可绕过原 S3-A、假定新合同或使用本机会话代替。原 Free Plan 不升级、S3-A NO-START、P0-26 OPEN、实际运行 HOLD。 [限定复用评估](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-aws-guest-与本机独立授权限定复用评估)。

> 2026-12-26 19:55 UTC — Owner 选择优先 AWS 作为未来隔离 Guest 路径，不许因选型直接开机。19:58 UTC Owner 在指定 Recovery CloudShell 执行一次受账户守卫限制的 Organizations ListParents 只读调用，实际返回 AccessDeniedException、最大重试0；不推定完整 Organizations 权限或特定 SCP/RCP，未取得 #211/#213 所需组织链。保留历史 IAM 模拟的限定证据，不重复测试、扩大权限或升级 Free Plan；按 [AWS API 权限说明](https://docs.aws.amazon.com/organizations/latest/APIReference/API_ListParents.html) 只有管理账户或具委派管理权限成员账户等适用主体可调用，当前会话不能提供该原件。S3-A 继续 HOLD/NO-START，换用 DynamoDB 等服务不解决共同的实际可信授权链。AWS 新 EC2 仍只是未来候选，不能绕过前置。 [组织链实际只读阻断](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#4-owner-选择-aws-与组织链实际只读阻断1958-utc)。

> 2026-12-26 19:50 UTC — #214 全部五份文档及环境筛选限定独立 PASS_SCOPED，Owner 确认没有现成独立主机，仅批准评估新隔离目标。比较 VMware Workstation（免费，厂商支持 WHP 共存机制但实际版本/主机未认证）、VirtualBox（Hyper-V 共存有已知限制）、新增 WSL（共享 utility VM，不作独立 VM）、历史 AWS 双 EC2（可复用已审空机证据，但不解除权限与退出）。建议优先 VMware/WHP 在不关闭现有 WSL/安全功能、不重启或影响受保护资源的条件下仅做兼容性前置评估；若无法保证共存，停止本机路线。新虚拟机本身不是外部 authority；不得以同一宿主管理员、可回滚 VM 或共享文件替代一次性真实授权、独立记录或安全退出。原 S3-A NO-START，未批准安装、创建、费用、合同修改、授权或合并。 [候选比较](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-新专用隔离目标限定比较)。

> 2026-12-26 19:43 UTC — Owner 只读 `wsl --list --verbose` 回读仅 `docker-desktop / Running / 2`（当前账户发行版清单）。原转录已在授权私有证据仓固定并回读一致；不存在已列出的独立 Linux 发行版，不能把同一受保护 Docker Desktop 当第二独立 Engine，也不能据此推断其他用户/Hypervisor 的完整资源。将本机现有 WSL 路线标记 BLOCKED，不再重复询问历史基线，不启动/停止/安装/创建 VM。第三步执行预算仍不可建立；继续 P0-26 OPEN / S3-A NO-START / G02 BLOCKED / V1 NO-GO。 [WSL 补充观察](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#5-owner-wsl-发行版清单补充观察1943-utc)。

> 2026-12-26 19:33 UTC — Owner 提交 Windows 本机只读实机观察：现为 Windows 11 Home 64-bit（更新早前 Windows 10 Home 历史观察，不将历史记录改写），约16 GiB RAM，HypervisorPresent=True；wsl.exe 可通过当前命令解析，VBoxManage.exe、vmrun.exe、Get-VM 未解析到，不能推定绝对未安装。当前未确认任何独立 VM 或第二 Engine；Owner 未连接给开发现场，未执行 WSL/Docker/VM。原始含版本/容量/路径的 Owner 转录按授权留私有证据仓，按观察日期复用；避免重复询问未变化基线，不能将历史可变观察当永久现场验证或运行授权。候选 S3-A NO-START，实际执行路线仍 HOLD。 [本机补充观察](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#4-owner-本机只读补充观察1933-utc)。

> 2026-12-26 19:30 UTC — Owner 批准连续三步只读环境筛选；#213 限定补正 PASS_SCOPED，仍 Draft。实际可用云执行环境只读观察 Debian 13 amd64、UID/GID 1000、CapEff/CapBnd=0、NoNewPrivs=1、Seccomp=2、container-other、PID1 非 systemd，未发现 KVM或Docker/containerd socket，Docker/containerd/Podman/AWS CLI及 boto3/botocore 不存在；不能作为已认证独占 Engine/Supervisor/真实 recorder 或独立 VM。Owner Windows 当前未连接；历史两 Docker context 同 Engine。历史 AWS 双空机已退出，Hosted 实际身份与同 Job 时限 HOLD；CloudShell 管理凭据不等于独立信任。当前无已证实可行的真实现场路线，第三步无法形成获准完整执行预算，优先仅核对现有 Owner 本机独立虚拟化环境（不创建、不安装、不启动）。不重复候选、不开 AWS、不扩大权限。 [三步筛选](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-真实执行环境三步只读筛选)。

> 2026-12-26 19:23 UTC — Owner 转交 #213 复审反馈：证明准备与预算复算基本成立，仅补正 STS 利用率字段。按 [AWS AssumeRole 当前 API](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html)，`SessionTokenUtilization` 是当前返回的 token 容量百分比（0–100），`SessionTokenSize` 是实际 token 字节数；`PackedPolicySize` 已弃用，仅保留历史审阅语义。真实签发原件与锁定 SDK 解析仍需未来获准核验，当前值 UNKNOWN；不为取字段重新 AssumeRole，既有源码/测试/预算、合同及 NO-START 均不变。 [限定补正](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#5-sts-当前利用率字段限定补正1923-utc)。

> 2026-12-26 19:13 UTC — Owner 转交 [#212](https://github.com/ccczzzh/CoupleJudge/pull/212) 限定评估 PASS_SCOPED（固定 HEAD `987d55523034284773f72073eb2d2a56e697df87`），明确接受仅限非生产合成范围的逐版本服务端权限差异，仅批准必要证明准备；未批准合同/权限/预算/代码接线/运行或合并。基于 #211 原件比较器与退出算法补算：38 IAM/STS 既有退出基础 + 5 授权链 list/simulation = 43；若将最短组织链的5项 Organizations 读取纳入同一控制面预算为48/50；仅一份单版本 managed policy 再需3项即51/50（条件情景，非实际权限或请求次数）。CloudTrail、政策文档、分页、完整身份及记录器尚未证明。实际控制面计量范围亦未批准；不得移出总账。可信签名/独立实际 HTTP 记录/完整退出证明未建立，S3-A 继续 NO-START；无新增 Mock 或历史重跑。 [完整证明准备](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-方案-d-证明准备与停止点).

> 2026-12-26 — PR #211 离线独立 PASS_SCOPED，原 S3-A NO-START。本轮仅评估更简化的精确退出合同；候选对象容量/退出预算有条件可行，但每版本IAM服务端约束差异、完整预算、实际信任/记录器和新Owner审批未闭合。64–109 / 70–121h仍是条件预测、实际UNKNOWN、预算TBD；不机械扣减，不增加预算。 [限定评估](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-s3-a-简化退出方案限定评估)。

> 2026-12-26 — #210 审核 HOLD 后交付三项限定离线补正。实际 S3-A 在原批准限制内无法预先证明全部可退出（78>60；拆分下限74>50；opaque VersionId / STS 尺寸仍阻塞），禁止启动；并非完成真实运行验收。19项方法仅离线开发自检。64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD；不机械扣减、不额外申请费用。若选择新合同/替代外部协调器，需先独立判断必要性和 Owner 另批。[台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-s3-a-三项离线整改与预写入-hold)。

> 2026-12-26 — #209 申请层通过后交付12份 S3-A 离线材料（41个唯一方法），真实身份/SDK/HTTP/权限与退出尚未验收，64–109 / 70–121h 条件预测、实际 UNKNOWN、预算 TBD，无机械扣减。[台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-s3-a-精确离线验收材料)。

> 2026-12-26 — #208 申请层两项澄清待独立复审，费用与资源范围不变、真实 S3/身份/消费/费用/退出未验收。64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD。拟$0.10操作上限未批准。[台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-s3-单跳-sts-与删除证据补正)。

> 2026-12-26 — #207 两项设计 PASS_SCOPED，Owner 接受限定风险，仅准备精确 S3-A 能力验收申请；实际 S3/身份/消费/安装未验收，64–109 / 70–121 h 条件预测，实际 UNKNOWN，不机械扣减。拟 S3 总操作费用 USD0.10 待审批。[台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-s3-最小能力验收申请)。

> 2026-12-26 — 限定可信 Owner 设计初审 CHANGES_REQUIRED；两项合同补正待复审，真实 S3/权限/身份/消费/NO-START 未验收，无可量化工时扣减，64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD。[台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-s3-单次消费与-supervisor-绑定合同补正)。

> 2026-12-25 12:31 UTC — B 非激活比较15项定向自检通过，实际外部 authority/安装/Guest 未验收，不扣减实际现场工时；64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD。[台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-25-b-非激活比较候选)。

> 2026-12-25 11:59 UTC — B 限定差异已获 Owner 接受，仅最小合同设计待独立审查；真实外部 authority、签名信任、Guest、运行仍 HOLD。64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD，无可量化现场工时扣减。[台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-25-b-最小实施合同草案)。

> 2026-12-25 00:37 UTC — S3 外部协调器仅限定评估；实际能力、信任根和锁期退出仍 HOLD，费用/Free Plan 未回读，无新增 AWS 费用承诺或实际使用。64–109 / 70–121 h 条件预测、实际 UNKNOWN、预算 TBD 不变。[台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-25-s3-外部协调器限定可行性评估)。

> 2026-12-25 — #205 方案1/3/4 PASS_SCOPED，方案2 HOLD；Owner仅批B评估，真实签发/witness/安装尚缺。64–109 / 70–121h 条件预测、实际 UNKNOWN、预算 TBD，未扣减，未产生新增 AWS 费用。 [台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)。

> 2026-12-24 — #201–204 限定合并完成，四项真实运行前置准备草案完成待独立审核；未建立真实签发者、协调器、监督器或新 Guest。条件工时 64–109 / 70–121 h、实际 UNKNOWN、预算 TBD 不变；历史费率的双机48h基础情景约$2.99未扣额度、不含其他服务/数据等，非实时报价或账单；详见[台账](docs/security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md)。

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
