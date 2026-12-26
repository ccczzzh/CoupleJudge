# BTWN V1.0 — 2026-12-24 scoped development handover (latest candidate)

## AWS Guest 与本机独立授权限定复用评估（Draft）

> 2026-12-26 20:07 UTC — Owner 仅批准评估 AWS 双独立 Guest + Windows 处于 Guest 之外 的受信授权/证据保管组合（非运行批准）。实际固定源码回读：PR75 WindowsGrantSession/GrantIssuer/ProtectedStore 等仍 Draft、Native NOT_EXECUTED，依赖本机 SID/PID/Job Object/命名管道和 ECDSA，不能认证远程 AWS Linux、替代 #206 Ed25519 B 合同或现成充当真实权威；#198 POSIX 账本亦非 Windows 即插即用，#94 Linux 边界仅局部 scoped。可复用受审协议语义、原件/崩溃停止规则、Guest 观察/安装证据，不重复旧测试。替代模型只有在经批准的 Windows 独占签发/实际记录、远程 Guest 同源身份、持久外部锚点、防回滚/重放及全生命周期退出证明成立后才可能与新限定合同匹配；目前真实主体和跨机传输均未建立，AWS 控制面完整组织链仍缺；不可绕过原 S3-A、假定新合同或使用本机会话代替。原 Free Plan 不升级、S3-A NO-START、P0-26 OPEN、实际运行 HOLD。 [限定复用评估](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-aws-guest-与本机独立授权限定复用评估)。

## Owner AWS 选型及组织链只读阻断（Draft）

> 2026-12-26 19:55 UTC — Owner 选择优先 AWS 作为未来隔离 Guest 路径，不许因选型直接开机。19:58 UTC Owner 在指定 Recovery CloudShell 执行一次受账户守卫限制的 Organizations ListParents 只读调用，实际返回 AccessDeniedException、最大重试0；不推定完整 Organizations 权限或特定 SCP/RCP，未取得 #211/#213 所需组织链。保留历史 IAM 模拟的限定证据，不重复测试、扩大权限或升级 Free Plan；按 [AWS API 权限说明](https://docs.aws.amazon.com/organizations/latest/APIReference/API_ListParents.html) 只有管理账户或具委派管理权限成员账户等适用主体可调用，当前会话不能提供该原件。S3-A 继续 HOLD/NO-START，换用 DynamoDB 等服务不解决共同的实际可信授权链。AWS 新 EC2 仍只是未来候选，不能绕过前置。 [组织链实际只读阻断](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#4-owner-选择-aws-与组织链实际只读阻断1958-utc)。

## 新专用隔离目标限定比较（Draft）

> 2026-12-26 19:50 UTC — #214 全部五份文档及环境筛选限定独立 PASS_SCOPED，Owner 确认没有现成独立主机，仅批准评估新隔离目标。比较 VMware Workstation（免费，厂商支持 WHP 共存机制但实际版本/主机未认证）、VirtualBox（Hyper-V 共存有已知限制）、新增 WSL（共享 utility VM，不作独立 VM）、历史 AWS 双 EC2（可复用已审空机证据，但不解除权限与退出）。建议优先 VMware/WHP 在不关闭现有 WSL/安全功能、不重启或影响受保护资源的条件下仅做兼容性前置评估；若无法保证共存，停止本机路线。新虚拟机本身不是外部 authority；不得以同一宿主管理员、可回滚 VM 或共享文件替代一次性真实授权、独立记录或安全退出。原 S3-A NO-START，未批准安装、创建、费用、合同修改、授权或合并。 [候选比较](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-新专用隔离目标限定比较)。

## Owner WSL 补充观察（Draft）

> 2026-12-26 19:43 UTC — Owner 只读 `wsl --list --verbose` 回读仅 `docker-desktop / Running / 2`（当前账户发行版清单）。原转录已在授权私有证据仓固定并回读一致；不存在已列出的独立 Linux 发行版，不能把同一受保护 Docker Desktop 当第二独立 Engine，也不能据此推断其他用户/Hypervisor 的完整资源。将本机现有 WSL 路线标记 BLOCKED，不再重复询问历史基线，不启动/停止/安装/创建 VM。第三步执行预算仍不可建立；继续 P0-26 OPEN / S3-A NO-START / G02 BLOCKED / V1 NO-GO。 [WSL 补充观察](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#5-owner-wsl-发行版清单补充观察1943-utc)。

## Owner 本机只读补充观察（Draft）

> 2026-12-26 19:33 UTC — Owner 提交 Windows 本机只读实机观察：现为 Windows 11 Home 64-bit（更新早前 Windows 10 Home 历史观察，不将历史记录改写），约16 GiB RAM，HypervisorPresent=True；wsl.exe 可通过当前命令解析，VBoxManage.exe、vmrun.exe、Get-VM 未解析到，不能推定绝对未安装。当前未确认任何独立 VM 或第二 Engine；Owner 未连接给开发现场，未执行 WSL/Docker/VM。原始含版本/容量/路径的 Owner 转录按授权留私有证据仓，按观察日期复用；避免重复询问未变化基线，不能将历史可变观察当永久现场验证或运行授权。候选 S3-A NO-START，实际执行路线仍 HOLD。 [本机补充观察](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#4-owner-本机只读补充观察1933-utc)。

## 真实执行环境三步只读筛选（Draft）

> 2026-12-26 19:30 UTC — Owner 批准连续三步只读环境筛选；#213 限定补正 PASS_SCOPED，仍 Draft。实际可用云执行环境只读观察 Debian 13 amd64、UID/GID 1000、CapEff/CapBnd=0、NoNewPrivs=1、Seccomp=2、container-other、PID1 非 systemd，未发现 KVM或Docker/containerd socket，Docker/containerd/Podman/AWS CLI及 boto3/botocore 不存在；不能作为已认证独占 Engine/Supervisor/真实 recorder 或独立 VM。Owner Windows 当前未连接；历史两 Docker context 同 Engine。历史 AWS 双空机已退出，Hosted 实际身份与同 Job 时限 HOLD；CloudShell 管理凭据不等于独立信任。当前无已证实可行的真实现场路线，第三步无法形成获准完整执行预算，优先仅核对现有 Owner 本机独立虚拟化环境（不创建、不安装、不启动）。不重复候选、不开 AWS、不扩大权限。 [三步筛选](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-真实执行环境三步只读筛选)。

## STS 当前利用率字段限定补正（Draft）

> 2026-12-26 19:23 UTC — Owner 转交 #213 复审反馈：证明准备与预算复算基本成立，仅补正 STS 利用率字段。按 [AWS AssumeRole 当前 API](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html)，`SessionTokenUtilization` 是当前返回的 token 容量百分比（0–100），`SessionTokenSize` 是实际 token 字节数；`PackedPolicySize` 已弃用，仅保留历史审阅语义。真实签发原件与锁定 SDK 解析仍需未来获准核验，当前值 UNKNOWN；不为取字段重新 AssumeRole，既有源码/测试/预算、合同及 NO-START 均不变。 [限定补正](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#5-sts-当前利用率字段限定补正1923-utc)。

## 2026-12-26 方案 D 证明准备与停止点（Draft）

> 2026-12-26 19:13 UTC — Owner 转交 [#212](https://github.com/ccczzzh/CoupleJudge/pull/212) 限定评估 PASS_SCOPED（固定 HEAD `987d55523034284773f72073eb2d2a56e697df87`），明确接受仅限非生产合成范围的逐版本服务端权限差异，仅批准必要证明准备；未批准合同/权限/预算/代码接线/运行或合并。基于 #211 原件比较器与退出算法补算：38 IAM/STS 既有退出基础 + 5 授权链 list/simulation = 43；若将最短组织链的5项 Organizations 读取纳入同一控制面预算为48/50；仅一份单版本 managed policy 再需3项即51/50（条件情景，非实际权限或请求次数）。CloudTrail、政策文档、分页、完整身份及记录器尚未证明。实际控制面计量范围亦未批准；不得移出总账。可信签名/独立实际 HTTP 记录/完整退出证明未建立，S3-A 继续 NO-START；无新增 Mock 或历史重跑。 [完整证明准备](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-方案-d-证明准备与停止点).

## 2026-12-26 S3-A 简化退出方案限定评估（Draft）

2026-12-26 — Owner 12:31 UTC转交 #211 A/B/C 与6/6原件限定独立 PASS_SCOPED，旧固定 S3-A NO-START；12:32 UTC仅批准评估更简化的安全退出方案。评估固定七普通版本+一marker容量（非实际变更），原39次S3退出路径加审批后同源配置/历史复核及明确缓冲，仍须实证完整预算；静态固定八key session policy 最长32字符exercise合成1626 ASCII字节，仍不得推定PackedPolicySize或实际STS。动态单版本保留原策略的保守尺寸超过两类配额。推荐仅另审由已要求的受信独占签名/记录边界校验Owner精确版本清单、Exit role服务端固定bucket/key/时间/动作限制的替代设计；区别：服务端不再每VersionId实施IAM白名单，若Exit凭据泄漏其受允许时窗内风险增大，必须Owner另批风险且独立审查。没有可信边界或等效保障不能证明则停止该路线并评估其他独立P0。不更改现有申请、预算、程序、策略、Registry或实际授权，未访问AWS，未生成新T0。 [限定评估及风险](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-s3-a-简化退出方案限定评估)。

下一步：仅独立审查评估与风险选择，既有#205–211均保留固定Draft，绝不自行变更原合同、创建新资源或恢复原运行时授权。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

## 2026-12-26 S3-A 三项离线整改（Draft）

2026-12-26 — Owner 转交 [#210](https://github.com/ccczzzh/CoupleJudge/pull/210) 的限定独立复审：固定 HEAD/Tree、12/12 原始字节、Policy/Witness、7份中央文件 PASS_SCOPED；Preflight CHANGES_REQUIRED，Wire/Exit/联合 HOLD；#209 Tree 独立补核一致。Owner 11:58 UTC 仅批准三项离线最小整改。交付 A 结构化来源及权限链原件校验、Exit 复用身份及会话证据；B UTF-8 字节/策略尺寸/预算预写入检查（原合同最坏 S3 78>60、逐版本拆分 IAM/STS 下限74>50，未知 opaque VersionId 不保证单项可装入2048字符），因此不启动 S3-A，生成的 Setup 材料仅提案，公开会话/退出请求路径拒绝。C 固定供应器/SDK/独立 HTTP 原件合同，仅文档补正，Wire 不变且 HOLD。两解释器相同19项受影响方法 exit0，AST4/4，原41项证据按适用范围复用，不重新执行未改变 Policy/Witness/Wire。候选 Registry 2.37 新6条 OBSERVED_UNAPPROVED、原1047条保留；真实身份/证据保全/有效权限、S3 SDK/HTTP、全部退出可行性仍 HOLD；不存在实际新 T0、未访问 AWS/签发Grant/安装/启动/迁移/恢复/Actions/合并。 [限定台账](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-s3-a-三项离线整改与预写入-hold)。

下一步仅独立增量复审；未证明原范围全部安全退出时停止 S3-A。原实际 Main 固定，既有 #205–210 仍 Draft，未批准合并或替换现有合同。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

## 2026-12-26 S3-A 精确离线验收材料（Draft）

2026-12-26 — Owner 转交 #209 联合申请层 PASS_SCOPED（独立报告的 Tree 单独回读仍待；开发方已回读一致），11:08 UTC 批准仅精确材料编写和离线检查。交付参数化 IAM/Trust/Bucket policy、身份前置/配置/STS 请求材料、合成 R/C/P witness、禁用实际 ingress 的 SDK wire 候选及精确退出序列。两解释器相同41项定向方法 exit0（不累计），AST10/10；5份源码、5份测试、2份原始输出，Registry 2.36 新12条 OBSERVED_UNAPPROVED；用户回传的真实 Recovery 管理角色身份部分核对，Boundary/SourceIdentity 原始链待核，私有身份不提交公开仓。实际 SDK、HTTP、授权、策略服务端支持、真实退出与阶段执行均 HOLD。

[实际固定交付及阻塞](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-s3-a-精确离线验收材料)。日终及本地 E-drive/独立恢复仍未验收；新T0并未产生。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

## 2026-12-26 S3 单跳 STS 与删除证据补正（Draft）

2026-12-26 — Owner 转交 #208 限定申请独立审核：资源、数学预算、并发、ACK/未知及生命周期 PASS_SCOPED；身份链及删除拒绝证据 CHANGES_REQUIRED。Owner 10:57 UTC 仅批准两项申请合同澄清。保留资源及原预算，选既有管理角色允许向三个专用角色单跳，禁止三个角色继续链式切换；P 探针分别验证简单 DELETE 拒绝及锁版本服务端拒绝，IAM 证据使用精确有效策略和完整授权链，不加未锁控制对象。只改现有文档、待独立复审；不改 AWS/IAM/源码/Workflow/Registry，不执行测试或合并。

[合同补正与停止点](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-s3-单跳-sts-与删除证据补正)。尚未创建资源，Registry 2.35/1035 保持；本地日终与E-drive/独立恢复未验收。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

## 2026-12-26 S3 最小能力验收申请（Draft）

2026-12-26 — Owner 转交 #207 固定 HEAD 的独立报告：P0-01/P0-02 合同设计 PASS_SCOPED；10:41 UTC 正式接受仅非生产合成演练的可信 Owner 管理面风险，批准准备而非执行 S3 最小能力验收申请。实际 IAM/RCP、可信 Supervisor/真实阶段准入、S3 能力与退出未验收。Owner 只读回读当前 Free Plan 有效和伦敦 S3 价格；拟预算抵扣前不超过 $0.10（操作限额，不是 AWS 硬性封顶）。仅文档候选，保留 #205–207 固定 Draft；不修改源码/Workflow/Registry/实际运行门禁。

[资源/预算/身份及退出申请](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-s3-最小能力验收申请)。尚未执行本地日终/E-drive/独立恢复；新 T0 未产生。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

## 2026-12-26 S3 单次消费与 Supervisor 绑定合同补正（Draft）

2026-12-26 — Owner 转交限定可信 Owner / S3 设计独立审核 CHANGES_REQUIRED（仅设计）：限定非生产可信 Owner 方向获认可，但 reservation 单次创建不等于单次消费、真实 Supervisor 身份绑定未闭合。Owner 10:32 UTC 仅批准两项最小合同补正。双 Project 先前 Owner 只读回读 FREE ACTIVE、36/36 模拟 allowed，额度原值及账户身份仅留私有渠道，未独立复算原件；模拟不覆盖 RCP，不证明实际最小权限或账单结清。现仅提交叠加 Draft 文档增量供独立复审，#205/#206 固定候选保持；不修改源码、测试、Workflow、Registry 或运行门禁，不执行 AWS、Grant、安装/启动、SQL、迁移、恢复。

[限定设计及停止点](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-26-s3-单次消费与-supervisor-绑定合同补正)。本地日终/E-drive/独立恢复未执行，Registry 2.35/1035 保持。P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

## 2026-12-25 12:31 UTC B 非激活比较候选（Draft）

2026-12-25 12:31 UTC — #205 B 最小实施合同设计独立 PASS_SCOPED，Owner 批准仅非激活比较。已新增 B 双角色/原件/阶段/固定 slot/完整 reservation reference 绑定纯比较模块和定向测试；Python 3.12.16/3.13.5 相同15项 exit0（不累计），首轮14项证据保留。旧 A/G02、trusted ingress、旧执行器、Workflow 未修改。真实 S3、并发消费、实际 guard/安装零副作用及 supervisor/Guest 仍 HOLD；没有执行 AWS、安装或软件、签发真实密钥/Grant。叠加独立 Draft，#205 保持 Draft；Registry 2.35 新5项 OBSERVED_UNAPPROVED，原1030项保留。

[固定源码/检查证据及停止点](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-25-b-非激活比较候选)。日终四项仍 PENDING；本地 E-drive 恢复未执行。

## 2026-12-25 11:59 UTC B 最小实施合同草案（Draft）

2026-12-25 11:59 UTC — #205 固定前一 HEAD `59bb0acc0b94b9020a06bc029c0d6f4479d8fd5b` B 合同设计独立 PASS_SCOPED、S3 HOLD。Owner 明确接受 B 无 reviewer 数字签名的限定差异，仅批准非生产合成安装实施合同设计供独立审核（不批准生效、写源码或运行）。新 B domain/精确对象和双签名绑定、分阶段 READBACK / GUARD_SIMULATION / INSTALL_NO_START、固定 target slot 及外部消费/时限合同草案交付；保留旧 A/G02、原 #200/203/204 及 trusted ingress HOLD，S3 外部 authority 未建立。无新源代码、测试、资源、Grant 或合并。Registry 2.34 原1030项不变。

[合同和停止点](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-25-b-最小实施合同草案)。日终四项仍 PENDING；E-drive 与独立恢复 NOT_EXECUTED。

## 2026-12-25 00:37 UTC S3 限定评估（Draft）

2026-12-25 00:37 UTC — Owner 仅批准 S3 方案评估。结论 CONDITIONAL_DESIGN_ONLY / ACTUAL_AUTHORITY_HOLD：单专用 versioned S3 COMPLIANCE + provider-side conditional create 优先于 DynamoDB 单表，但必须独立固定 authority anchor、显式权限约束、完整版本/marker 历史、精确锁版本与实际独占 dispatch。不能替代独立 reviewer、可信 supervisor 或防完全控制账户的恶意 Owner；不可提前解除合规保留，必须先独立审核新48h方案中操作、保留与清理截止、实际 Free Plan/费用和退出风险。旧 AWS 已退出，不重开；保持 Draft #205、Registry 2.34（1030条）、A/G02 与所有既有门禁。无新代码/测试/AWS 操作或授权。

[方案及下一决策](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-25-s3-外部协调器限定可行性评估)。实际 Main `a988f145cf3979b29fd6849c43645053ffb9574f`；等待 B+S3 限定独立审查。日终四项仍 PENDING；E-drive 与独立恢复 NOT_EXECUTED。

## 2026-12-25 00:07 UTC 同批后续限定评估（Draft）

Owner 于 2026-12-25 00:07:21 UTC 仅批准评估 B（不批准替代合同生效、源码/策略修改、实际密钥或 Grant）。此前独立复审固定 [PR #205](https://github.com/ccczzzh/CoupleJudge/pull/205) HEAD `04f73edf988989156ebee59d3aa70f8ccb6087a3` / Tree `5ba8d427bd2ed46aea1a604629b14c16e02fc5be`：方案1、3、4及六份中央文件/Registry 2.34 PASS_SCOPED；方案2 HOLD（外部实际 authority/witness 尚未建立）。保持 Draft 并复用已通过结论，只提出 B 的最小独立合同评估及外部权威选择缺口。实际 Main `a988f145cf3979b29fd6849c43645053ffb9574f` 不变。 B 仅在 Owner 明确另批接受独立 reviewer 无数字签名的差异、独立合同审查及受审最小接线后才可能用于非生产合成安装专项。保留三角色 A 和 G02 现行 verifier/入口；评估结果为 CONDITIONAL_DESIGN_ONLY，不可作为真实签名证据。DynamoDB 单表无独立 witness 仍 HOLD：官方 IAM 条件键不能直接强制 attribute_not_exists 表达式；建议下一步只评估 S3 provider-side WORM/版本化条件写作为一体化候选（不创建 bucket、不设 retention），如无法证明独立权威、权限防篡改或退出条件继续 HOLD。两项真实能力均未验收。 P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

[评估和下一决策](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-25单-owner-b-合同限定评估与外部-authority-选型停点)。日终四项仍 PENDING；E-drive 和独立恢复 NOT_EXECUTED。不得提前开机、配置云服务或签发密钥。

## 23:35 后四项真实前置准备（当前草案）

#201–204 修正后联合限定独立复审 PASS_SCOPED；Owner 23:25:11 UTC 明确批准固定顺序合并。实际 Main `a988f145cf3979b29fd6849c43645053ffb9574f` / Tree `19b6e7be3df6bc99424ca58fa715511b6867ab0e`，4/4 合并 Tree 与 28/28 最终变更路径 Blob 真实回读匹配；Registry 2.33 为1029条，既有1021项逐条保留。21项受影响方法为开发方测试（同一集合两个 Python 版本，不累计），#201/202 13项历史方法复用。独立复审为固定源码与证据范围，不声称独立测试运行或 CI PASS。 Owner 23:35 UTC 批准连续完成四项 P0-26 真实运行准备（仅方案/准备，不授权实施）：(1) 三角色真实信任/单 Owner 例外决策；(2) 持久协调器与外部防重放见证；(3) 同 Guest supervisor 及安装分阶段准入合同；(4) 新双机成本、身份、限时与退出审批草案。四项准备已交付同一限定文档候选，尚未独立复审、未获实际配置或运行授权；无新源码、无新 P0、无重复测试。真实签发者/外部权威账本/实机执行 ingress 与新 AWS 前置 HOLD。 P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。

详见[四项准备、最小决策与费用退出草案](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-24p0-26-四项真实运行前置准备与最小决策)。不创造新 P0，不签发/消费 Grant、不创建 AWS、不运行软件。日终：1 TODO/chronology/LL/Registry/effort 候选同步 PENDING（无新错误不改 LL）；2 Handover 草案待独立审核与授权合并 PENDING；3 上批实际 main 回读 PASS、当前草案 checkpoint 待审 PENDING；4 E-drive/独立恢复 NOT_EXECUTED/PENDING；整体 INCOMPLETE。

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
