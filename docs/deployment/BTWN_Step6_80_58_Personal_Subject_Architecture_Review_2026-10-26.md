# 之间 · BTWN — Step 6.80.58 中国大陆个人主体架构可行性评审

**评审日期：2026-10-26**  
**产品口号：让理解比输赢更重要**  
**微信小程序主体：中国大陆个人主体（用户确认）**  
**目标市场：中国大陆和海外用户**  
**评审范围：架构可行性，不含部署、代码修改、购买服务器或正式准入审核**

## 评审结论

**Step 6.80.58 技术架构设计评审：有条件通过。**

保留 Taro 4 + React 微信小程序、FastAPI 后端、单一 HTTPS API 入口、单一权威数据库及 CAS 原子写入设计。正式生产可规划 PostgreSQL 单主数据库。地域暂不锁定：中国香港单区与中国大陆单区均保留为候选，严禁在未核实真实 AppID 的业务域名准入前直接采购服务器或迁移生产数据。此处通过的仅是“架构设计合理、存在实施路径”，不代表“个人主体小程序已经获准上线”。

### 产品功能与主体适配

| 范围 | 判定 | 约束 |
|---|---|---|
| 微信登录、双方绑定、私人决策、推荐、双方确认、爱情银行 | **原则上可规划** | 具体服务类目、备案、平台审核尚未取得证据；不能宣称已获批准 |
| 纪念日、情侣打卡 | **规划可保留** | 私人记录、删除和隐私权利要求 |
| 照片墙、公开社交或陌生人匹配 | **有额外门槛** | 照片储存、内容治理、主体及类目可能有不同要求；V1 当前不含此类功能 |
| 猫咪法庭 / AI 趣味破局 | **未来规划可保留** | 不得绕过现有安全风险分流；AI 内容及实际服务类目待审 |
| 会员订阅及永久买断 | **条件性可行（不纳入 V1 上线能力）** | 2026-08 个人主体微信小程序虚拟支付开始开放，但需个人身份、工具类目、认证/备案等条件，且须核对该 AppID 可用权益与平台审核；普通小程序商户支付不同于虚拟支付 |

### 香港方案为何暂不确定

- 腾讯云备案资料明确：中国香港服务器开办网站/APP 通常不需要针对该托管行为进行境内 ICP 备案。
- 但微信支付官方开发文档中关于小程序 `request` 服务器域名的要求仍写有“域名必须经过 ICP 备案”；香港服务器不自动使**中国大陆个人主体的微信小程序业务域名**获准添加。平台规则、豁免例外及实际 AppID 审核结果必须另外验证。
- 工信部 2023 年 APP 备案通知涉及小程序分发平台；“服务器在香港”不自动豁免面向境内用户的全部小程序备案及发布要求。
- 由于两种要求涉及不同体系，本评审**不推断**“香港一定可用”或“香港绝对不可用”；在微信后台确认前，不锁定地域。

### 跨境个人信息边界

向中国香港统一后端存放或处理来自中国大陆用户的私人决策、评价等数据，可能构成个人信息出境，必须评估 2024 年《促进和规范数据跨境流动规定》下适用的豁免、告知及单独同意、个人信息保护影响评估等要求。阈值豁免不能被误解为个人信息保护义务整体豁免。海外用户（如 UK）的适用法律依运营主体、业务实际定向、数据处理链路再评估；本步骤不是法律合规认证。

### 架构决策（本步骤可采纳）

1. **单一区域、单一写入权威数据库**：不做大陆与香港双主写入；保障情侣跨地域的共同决策、唯一推荐和爱情银行一致性。
2. **服务器地域未决**：香港与大陆双候选保留，优先按实际 AppID 域名准入、小程序备案和合规审查决定，其次才是价格与网络延迟。
3. **生产目标技术栈不变**：HTTPS/TLS、反向代理、FastAPI、PostgreSQL、服务端凭证管理、定期加密备份与隔离恢复演练。
4. **免费核心决策作为首发范围**：会员、买断、猫咪法庭、情侣空间均是未来规划；不在本次设计中启动商业化集成。
5. **现有本机系统保持原样**：SQLite、认证、CAS 代码、历史案例与已保存抽签均未触碰；没有 Git Commit/Push。

### 未获通过的不是本步骤，而是后续正式上线准入

以下事项**尚无证据**，因此不得称为已通过：该 AppID 当前服务类目是否包含工具或与产品实际功能相符；个人主体认证和备案是否已完成；微信后台是否接受拟用 `request` HTTPS 域名及所需 ICP 条件；实际个人虚拟支付入口是否开放；个人信息跨境处理方案是否满足适用义务。它们属于未来准入核查，不代表现在要启动下一 Step。

### 验收与停止线

- **Step 6.80.58：架构设计评审有条件通过；服务器选址不锁定。**
- **正式小程序发布：未获验收。**
- **Step 6.80.59：不得在本次评审中启动。**
- 本文只是已有《BTWN_Step6_80_58_Production_Architecture_Plan.md》的个人主体补充意见，不覆盖原始设计稿。

## 参考来源（公开规则，实际执行以微信后台最新显示为准）

1. 微信支付商户文档—小程序服务器域名要求（HTTPS、备案）：https://pay.wechatpay.cn/doc/v3/partner/4012089542
2. 腾讯云—ICP 备案场景及中国香港服务器：https://cloud.tencent.com/document/faq/243/19630
3. 工信部—关于开展移动互联网应用程序备案工作的通知：https://www.miit.gov.cn/jgsj/xgj/wjfb/art/2023/art_dd783a581c9644a4aee10afa582811db.html
4. 腾讯云开发者社区（2026-09-01）—个人主体虚拟支付政策变化：https://developer.cloud.tencent.cn/article/2735317
5. 腾讯云 CloudBase 工具资料—个人主体虚拟支付与 iOS 条件：https://github.com/TencentCloudBase/skills/blob/main/skills/cloudbase-wechat-integration/references/virtual-payment.md
6. 国家网信办—促进和规范数据跨境流动规定：https://www.cac.gov.cn/2024-03/22/c_1712776611775634.htm
7. 微信支付商户文档—普通小程序支付接入主体：https://pay.wechatpay.cn/doc/v3/merchant/4015459512

## 2026-12-27 限定补充：大陆首发与个人主体候选（待独立审核）

Owner 本轮确认以中国大陆用户为主，暂不主动拓展海外，拟采用大陆个人主体；后端、数据库、备份位置均未确定（此前跨地区选项已澄清）。此为计划事实，不证明注册、备案或实际部署，也不排除境外访问者。上述 10 月跨境优先及 PostgreSQL 是历史候选，保留原文；当前 [发行范围](../product/BTWN_V1_0_RELEASE_SCOPE.md) 与实际受监督 MySQL 候选为准，不改变数据库或运行合同。

| 评估路径 | 当前结论与边界 |
|---|---|
| 中国大陆单地域、FastAPI + 私网持久 MySQL | 优先可行性评估；例如腾讯云 CVM 与 MySQL 同地域同 VPC，或原微信云托管候选。官方 [CVM 地域](https://cloud.tencent.com/document/product/213/6091)、[MySQL 地域](https://cloud.tencent.com/document/product/236/8458)、[内网连接](https://cloud.tencent.com/document/product/236/11278)、[备份说明](https://cloud.tencent.com/document/product/236/35172)、[微信云托管说明](https://cloud.tencent.com/document/product/876/113602) 支持对应服务方向，不证明个人账号、本 AppID、具体版本、资源、费用或恢复符合。微信云托管免费额有期限及超额计费，不能当作永久免费生产承诺。 |
| AWS 中国（北京/宁夏） | 不适用当前个人主体直接注册；[AWS China Gateway](https://aws.amazon.com/china-gateway/) 及 [中国区 FAQ](https://www.amazonaws.cn/about-aws/china/faqs/) 说明中国区与全球区使用独立账户凭据。[中国区新账户注册 FAQ（问题 3–5、12）](https://www.amazonaws.cn/about-aws/china/faqs/signup/) 说明当前中国区账户须由符合要求的中国大陆法律实体申请，提交 AWS 接受的主体登记证明（不限于商业公司）；自然人个人账户不能据此直接取得中国区注册资格。项目拟采用大陆个人主体，尚未获得 AWS 官方主体资格确认；实际注册资格以 AWS 审核为准，主体资格、注册、服务开通与项目部署分别核验。历史全球 Free Plan 只是实验候选，不可抵扣或视为中国区生产资格；最终服务商及部署区域仍待定。 |
| 中国香港 / 其他境外单地域 | 条件备选，不优先选；大陆用户延迟、微信 request 域名准入、APP备案、真实数据出境及远程管理访问全部待核验。不声称香港自动满足备案或个人信息义务。 |
| 两地双活 | 保留原 V1 排除决定：必要性未证、增加双写一致性、跨境与运维负担。 |

先由 Owner 回读真实微信后台服务类目、主体资格、适用 APP 备案状态及域名准入，实际功能如私密邀请绑定、决策/反馈必须如实申报；本轮未取得现行完整类目表或 AppID 后台原件，不推定工具类目可用。以 [工信部 APP备案通知](https://www.miit.gov.cn/zwgk/zcwj/wjfb/tz/art/2023/art_920db564162e4312916a01bed6540ad8.html) 和候选服务商 [个人备案材料／流程](https://cloud.tencent.com/document/product/243/37402) 核对实际适用；不上传身份材料或完整备案号。确认合格后才选择具体大陆地域/服务商并核算稳定服务、MySQL、备份存储、流量、域名/TLS 和告警费用，分别验证私网、最小凭据、受监督入口、恢复和安全退出。生产跨境/运维访问、处理者与日志/备份流向按 [PIPL](https://www.cac.gov.cn/2021-08/20/c_1631050028355286.htm)、[数据跨境规定](https://www.cac.gov.cn/2024-03/22/c_1712776611775634.htm) 及适用法律另作专业核验；同地域并不自动排除境外访问。RPO≤24h/RTO≤4h 仍须实际隔离恢复验收。

本增量仅更新候选评估，未批准服务商或地点、未创建/采购资源、未登录平台、未安装/运行任何服务，未改变正式发布和 P0-26/G02 门禁。当前任务/缺口唯一状态见 [TODOLIST](../../TODOLIST.md#2026-12-27-三项独立现有-p0-限定准备及核验)。

## 2026-12-28 iPhone 首发可行性评估（候选，未批准平台范围变更）

Owner 提议 iPhone 优先、暂不推进微信专属发行，并批准仅可行性评估；确认已有 MacBook Air 和 iPhone（Owner 口述，芯片、macOS、Xcode及设备系统兼容性未实机回读）。固定 Main `9155c859557a5180ac4e9383446d1c9aeab0b6fe` / Tree `b5a523876c01378ef3861d525ab15df3c4e6ca05`；已合并 #220。同期 #221 大陆托管与数据流为独立未合并 Draft，保留其证据，不假定必须合并、不把该 Draft 当主基线。现行 [V1 范围](../product/BTWN_V1_0_RELEASE_SCOPE.md) 仍有效；仅比较首发平台与最小接线，未关闭、降级或新增正式 P0、未删除微信源码、不修改业务功能或市场选择。

### 1. 真实源码/平台兼容性

固定 frontend Tree `65ff2de56d46dd21b9c2632560766f702f8c1cf2` 与 #219 已验 WeApp 源树一致；65 个 tracked Blob 只读枚举。此轮实际读取 src 内 30 个 TS/TSX/SCSS 文件，30/30 Git Blob 身份匹配，17 个文件直接 import @tarojs（含组件），9 个实际页面、2 个组件、10 个服务模块；不把静态文件数当成已通过 iOS 编译或复用百分比。备份 .bak 文件和旧构建均不作为 iOS 入口。当前 [package.json](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/package.json)（Blob `e49bfa3c40d2e86cad038db7a3d451c4a7d87ed2`）仅 WeApp/H5 script 与平台插件，React 18、Taro 4.3.0；无当前原生壳、iOS 签名配置或可验收的 RN 构建。原 [app.config.ts](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/app.config.ts) 记录4个主 tab、9个 page；源码入口 [app.ts](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/app.ts)（Blob `a7e0f907f21d626dab80320c18135d54c0141684`）在 launch/show 中显式限定 WEAPP；仅对 Taro 页面换编译 target 会使现有登录和前台监控缺失，不可作为可发行方案。

| 路线 | 可复用 | 必要风险／判断 |
|---|---|---|
| Taro 4.3 → RN 原生壳 | 现有 JSX、Taro 视觉组件与部分跨端API，前端改动可能较小 | [Taro RN 官方流程](https://docs.taro.zone/docs/react-native)支持跨端方向，但 [v4.3.0 RN runner 原始 package](https://github.com/NervJS/taro/blob/v4.3.0/packages/taro-rn-runner/package.json) 明确 peer React ^18、Expo ~50.0.0、RN ^0.73.1。[RN 0.76 公告](https://reactnative.dev/blog/2024/10/23/release-0.76-new-architecture) 记录 RN 0.73 已失去支持。未证明安全维护版本、Xcode 26/27 SDK或最新设备兼容性；不为复用旧 UI 强制降级，新首发不优先。 |
| 支持期内 React Native + Expo 本地 iOS 客户端 | TypeScript 业务逻辑、API 类型、隐私租约、状态机、品牌资产、现有后端，未来 Android 可复用 | **优先验证**。9 页面及2组件的 Taro UI/导航/样式需最小适配；建立独立原生入口、单一受控运输/认证存储适配器，选择与实际 Mac/Xcode/iOS SDK 兼容的稳定受支持 Expo/RN 对，实际 lock、构建、签名、依赖可达性还未建立。 [Expo SDK 参考](https://docs.expo.dev/versions/latest/)，[Expo 本地/云构建说明](https://docs.expo.dev/faq/)。 |
| SwiftUI 原生 | 后端 API、品牌资产、业务规则和验收契约 | iPhone 独占路线可行，原生工具链较少 JS 依赖；当前 TS 业务状态/网络/前后台保护需重新实现，且不直接复用 React 代码。保留作为 RN 不能安全适配时的备选，不同时实施两套客户端。 |

### 2. 最小接线清单（静态复用，不承诺零改动）

- 直接优先复用的4个服务逻辑候选：[couple-api](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/services/couple-api.ts)、[decision-api](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/services/decision-api.ts)、[relationship-privacy](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/services/relationship-privacy.ts)、[page-privacy](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/services/page-privacy.ts)（无直接 Taro import，但传递依赖仍须审查）。移植/适配的6个现有模块：api-client、api-config、auth-session、foreground-privacy、unlink-api、wechat-login。原样复用的具体模块数量仍待实测，不构造“70%”等代码量估算。
- 9 个页面按原功能保留：主页、决策列表、绑定、决策邀请、本人提案、推荐、结果、爱情银行、个人资料；原4 tab与本项目品牌资产可重用。使用 RN 元素与路由、安全区域、键盘/文本框、模态框、剪贴板、弹窗、显示/隐藏生命周期等适配。前台观察词法命中 Taro/wx 13个成员（含常量/注释，不等于独立运行调用）。必须同时审查 RN 背景/前台、系统任务切换预览遮蔽、关系/身份 generation、迟到响应和缓存清理，不只移植 UI。
- 固定 [api-client.ts](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/services/api-client.ts) 保留 Bearer、Idempotency-Key、X-CJ 关系元数据及取消/异常/旧会话拒绝，不把缓存和重复请求改成简单 fetch。 [profile 页面](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/pages/profile/index.tsx) 存在直接 Taro.request 注销，必须一并受适配；登出只清理原已撤销会话，不误清新凭据。iOS token 存储应使用 Keychain 或经审核的等价安全模块（不能直接搬 Taro 同步存储；异步初始化、前台恢复、失效和卸载后残留均验）；任何新 JS/原生依赖重新核对当前发行包，#219 不覆盖 iOS。
- 后端 31 method/path 映射由 #220 复用，既有绑定、决策、结果、评分和授权仍采用真实 server UUID / AuthSession 与 MySQL 事务，#218 私人反馈保持；没有证据要求重写业务后端或换数据库。实际 Apple login 新入口不能只添加 FastAPI decorator；须与 RestrictedSafeSendBoundary 白名单、拒绝路径、限流、输入校验、响应锁和会话撤销合同对齐，并新增相邻负向用例。#105 G02 账户注销及 0010 候选仍 HOLD，不能直接执行其迁移。

### 3. 身份、近期验证与注销（最小新安全设计，未实施）

当前 [User](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/backend/app/models/user.py) UUID 为内部业务身份，`wechat_openid` 唯一且可空；[AuthSession](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/backend/app/models/auth_session.py) 仅储存 token digest 与有效期、撤销；[auth.py](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/backend/app/api/auth.py) 按 WeChat OpenID 换取内部 UUID。[g01_recent_auth.py](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/backend/app/services/g01_recent_auth.py)（Blob `06a5982d1bfb98f0f8eee894d0d9246be852f855`）还在锁内比较 WeChat OpenID，四种 [unlink](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/backend/app/api/g01_unlink_candidate.py) 明确要求 wechat_code；#105固定候选涉及 g02 closure、recent-auth和 migration。**仅替换登录按钮不够**；不能将 Apple subject 填入 wechat_openid，也不能跳过近期认证。

推荐 iPhone 首发候选 Apple 登录为唯一首选入口，保留已有 WeChat 代码和历史账号，不假定现有账号都是空数据。若拟保留 WeChat 登录／迁移账户，另审双路等价与安全绑定，不能按 email 自动合并。使用服务器端稳定身份提供方+subject 与内部 UUID 明确映射及唯一约束，实际字段/迁移需单独评审；最小信息不收集非必要 email/姓名。依据 [Apple 验证说明](https://developer.apple.com/documentation/signinwithapple/verifying-a-user) 和 [认证](https://developer.apple.com/documentation/signinwithapple/authenticating-users-with-sign-in-with-apple)，验证可信签名、签发者、受众、有效期及独立 nonce/state，一次性 code 交换，绑定操作／当前 actor／session、锁内重新确认且失败关闭；禁止记录 token/code/secret，不信任客户端自报 subject。解绑与注销保持现有近期证明/幂等/所有权/读写隔离，不接受旧认证或漏验状态。Apple [账户删除](https://developer.apple.com/help/app-review/guideline-reference/5-1-1-account-deletion/) 与 [token撤销](https://developer.apple.com/documentation/technotes/tn3194-handling-account-deletions-and-revoking-tokens-for-sign-in-with-apple) 要求规划 App 内请求、凭证撤销、关联会话失效以及依法必要的保留与删除；#133 处置 ledger/恢复不得复活被删数据和旧权限。真实 Apple 凭据、签名及 G02/G03/G04/G05 均未授权或验收。

### 4. 构建和 App Store 准入、五段候选实施顺序

优先 Owner 本机 MacBook Air + iPhone，先只读 `sw_vers`、`uname -m`、`xcodebuild -version`（不取序列号）；未确认兼容前不安装或升级系统。Apple [Xcode 系统要求](https://developer.apple.com/xcode/system-requirements/) 与 [2026最低SDK](https://developer.apple.com/support/upcoming-requirements/requirement-20260428a/) 显示当前提交须至少 Xcode 26 / iOS 26 SDK；[2027年4月预告](https://developer.apple.com/app-store/submitting/) 将提高至 iOS 27 SDK，目标至少 iOS15（具体发布时再次核对）；Xcode27 入门要求 macOS Tahoe 26.6 或更新。iOS部署最低版本不等于构建 SDK，具体受支持稳定 RN/Expo 和主机版本由预检固定。Mac不兼容才考虑受审云端 macOS 构建；当前不租、不上传源码/签名私钥。免费 Apple Account 可本机试验适用功能；App Store/TestFlight [会员](https://developer.apple.com/help/account/membership/program-enrollment) 每年99美元或当地价格，个人卖家展示法定姓名，身份验证和购买须 Owner 独立决定。没有购买或注册。

| 候选阶段 | 目标与停止线 |
|---|---|
| 1 平台/环境选择 | Owner 确认 iPhone 优先是否正式替代首发、目标市场（不假定从大陆改为海外）、Apple主体/账号；只读核对 Mac 版本和 iPhone兼容。 |
| 2 单页脱敏原型 | 在独立分支/工作树受支持 RN/Expo 最小静态页面，用合成数据验证本机 iOS 构建、设备安装和导航，记录实际 source/lock/SDK；不得接真实账号、生产数据或改 main。是否需要开发工程/依赖安装须独立授权。 |
| 3 最小客户端与身份接线 | 按9页面与6待适配服务迁移，复用4个逻辑模块和后端，先审核新 Apple 身份/近期认证与 G02 适配；真实登录/迁移必须另授。 |
| 4 既有 P0 实机验收 | 保留 G02–G05、STEP-01/02、真实 MySQL／迁移／恢复、权限／缓存与双设备 E2E，新增当前 iOS SDK/依赖包验收、Keychain/进后台和回到前台、Apple token撤销等受影响必要场景；不重复历史有效测试。 |
| 5 发布准入 | Apple App Store Connect、TestFlight、签名、bundle ID、隐私标签及[数据披露](https://developer.apple.com/app-store/app-privacy-details/)、必要 reason API/隐私清单、年龄分级、合成审核账号、应用内注销、隐私政策和支持渠道；核对[审核规则](https://developer.apple.com/app-store/review/guidelines/) 4.8 登录、5.1.1 删除及私密用户内容实际适用规则，不加入广告追踪或支付。中国大陆仍须 App 备案/适用 ICP 原件（[工信部通知](https://www.miit.gov.cn/zwgk/zcwj/wjfb/tz/art/2023/art_920db564162e4312916a01bed6540ad8.html)、[Apple 大陆合规字段](https://developer.apple.com/help/app-store-connect/reference/app-information/app-and-compliance-information)），微信备案和类目历史不能代替 iOS 准入；其它市场仍需核对适用隐私义务。正式发布另授。 |

本轮只完成静态可行性评估，未安装/构建/测试、未申请 Apple ID/会员/签名或购买服务器，未运营、未关闭微信或改变原产品/发行范围。不追加无依据任务编号；现行26小步骤及64–109 /70–121h为旧发行预测，iOS新路线工时须在正式范围决定及最小原型测量后重估，不机械叠加或扣减。P0-26 OPEN、RUNTIME_AUTHORIZATION HOLD、G02 BLOCKED、S3-A NO-START、CI_PASS NOT_ESTABLISHED、R2E HOLD/NOT_ACCEPTED、FIFO NOT_RELEASED、P0-28/29 OPEN、G04/G05 OPEN、V1 NO-GO。
