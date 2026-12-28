# 之间 · BTWN / CoupleJudge — iPhone 原生 App 开发计划

[iPhone 专区](../../iPhone%20App%20Development/README.md) · [专项清单](../../iPhone%20App%20Development/TODOLIST.md)

2026-12-28 更新。§1–10 保留 11 月原始方案，设备、进度和先后顺序按历史快照阅读。§11 保留 #222 评估。Owner 已同意推进文档、环境核对、复用核查和单页原型。SwiftUI 仅用于这次验证，正式产品架构和首发范围仍待决定。

- 版本：v0.1（规划草案），2026-11-26，Europe/London
- 范围：独立 iPhone 客户端，复用同一受控 Backend；未来平台扩展，不是现有微信 V1 的新增发布门禁。
- 状态：PLANNED / iOS 实现尚未启动、未验收；MacBook Air 与 Xcode 已由项目所有者确认具备，版本/配置尚待核验。
- 微信 V1 历史快照：截至 2026-11-25 B4.9B6B-R1 PASS，B4.9B6C-R1 PENDING，整体约 86%（主观工程估算），G02_S2_P0_OPEN / V1_NO_GO。此计划不修改该进度、不改变当前优先级。
- 相关文档：[当前 TODO](../../TODOLIST.md) · [历史交接](../BTWN_V1_0_Daily_Handover_2026-11-25.md) · [文件管理规范](../standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) · [产品路线图](./BTWN_PRODUCT_ROADMAP%20%281%29.md)

[12 月 15 日移植评估原文](https://github.com/ccczzzh/CoupleJudge/blob/0f4373c2558c1746ac4ed30c221859af2a0c0612/docs/product/BTWN_iOS_Development_Plan.md) 保留在 #122，历史工时与候选分级不作为当前承诺。

## 1. 产品目标与范围

iPhone V1 首发建议实现与微信稳定 V1 相同的核心能力：独立登录、邀请码绑定、双方独立提案与条件、决策建议与安全分流、结果确认/异议/修订、个人反馈、爱情银行、历史记录、解绑（五种操作）、退出登录、注销与数据权利。iOS 用户可以与微信用户互相邀请和共同决策；同一个人在两平台使用同一 BTWN 账号。不要把手机操作系统账号或情侣绑定当成数据所有权。猫咪法庭、照片墙、情侣空间、AI、Widget、Apple Watch、订阅可后续规划，不阻塞第一版。首版建议免费，不接入未完成的支付权益。

## 2. 架构决策（建议，待批准）

现有 main 的 frontend/package.json 显示 Taro 4.3.0、React、TypeScript，构建 weapp 和 h5；frontend/src/services/wechat-login.ts 依赖 Taro.login；backend/app/api/auth.py 按 User.wechat_openid 查找或创建用户。B4 候选成果尚未合并 main，不能假定生产已有受保护路由。

建议 Swift + SwiftUI 原生 iOS 客户端（URLSession / Codable / Swift Concurrency / Keychain / AuthenticationServices）。在 iOS 优先情况下可减少平台桥接和原生能力的复杂度。若 Android 独立 App 成为近期开发表目标，先评估 React Native/Flutter 等跨端方案；Taro RN 需要重新核验兼容性，不能直接发布现有 dist。不得仅套壳小程序或把 WebView 当作必然能过审的方案。

```text
WeChat mini program (frontend/)     iPhone native app (ios/, proposed)
              |                                  |
              +------ Versioned HTTPS API -------+
                                  |
               Common identity / sessions / reauth
                FastAPI + Safe Send + Supervisor
                   Nginx / MySQL / audit records
                                  |
               Shared users, couples, decisions, data rights
```

建议同仓库、新独立 ios/ 目录和 feature/ios-* 分支；当前仅建规划，不创建 Xcode 工程或分支，不改 main 业务。共享 API 合同/测试 fixture，不直接复用 TS UI 源码。不创建第二份用户数据库。dev/staging/prod 隔离，各环境独立证书、Bundle ID、数据库和密钥；生产服务只在正式审批后启用。Mac 工作区建议 ~/Developer/CoupleJudge（待用户确认），作为 CJ-STD-001 的显式跨机器路径 override；生成物和 DerivedData 在受控本地目录，不入 Git。保留 Windows E 盘候选证据，Mac 不必搬运所有测试目录。

## 3. 微信与 iOS 差异及额外准备

| 项目 | 当前小程序 | iPhone 要新增/核验 |
|---|---|---|
| 硬件/IDE | Windows + 微信开发者工具 | MacBook Air/Xcode 已具备；核验型号、macOS、Xcode、SDK、磁盘；至少一部实际 iPhone，另一部测试设备可借用，支持混合平台测试 |
| 开发语言 | Taro/React/TS | Swift/SwiftUI；SwiftPM；XCTest / Swift Testing / XCUITest |
| 账号/登录 | 微信 OpenID / wx.login | Apple Account + 2FA，Apple Developer Team，Sign in with Apple；可选微信移动应用 OAuth，不等同 wx.login |
| 用户/会话 | 微信身份、Bearer | 统一 user_id、外部身份映射、跨端关联、Apple server verification、短期再认证、会话撤销；Keychain |
| API | 现有 /api/v1 | 共用已审计合同；补充 provider-neutral login/link/reauth，兼容旧版；版本策略及迁移 |
| 网络 | 微信合法域名 | 公网受信 TLS、ATS；测试域名和 staging；无需仅因 iOS 新买一台服务器 |
| 通知 | 微信订阅消息/前台轮询 | APNs token、权限、服务端发送、通用非私密提示、通知 deep link 重新授权；后台推送不保证实时送达 |
| 安全 UI | Privacy Manager / 页面代数 | iOS actor/任务取消 + 会话/关系代数；scenePhase/后台快照遮蔽；清除内存 UI、URLCache、App 控制的持久化数据、通知、路由及草稿 |
| 分发 | 微信审核/体验版 | 签名、Bundle ID、App Store Connect、TestFlight、App Review、版本和 build number |
| 收费 | 微信支付（未来） | StoreKit 2（数字权益适用）；付费协议、收款/税务、恢复购买、退款/撤销、订阅管理、服务端权益 |
| 隐私 | 微信隐私指引 | App 内政策、App Privacy 标签、Privacy Manifest / required-reason API/第三方 SDK 审核、年龄分级、账户删除、加密出口合规 |
| 商店资料 | 微信后台 | 名称/副标题/描述/关键词、1024×1024 App Store 图标、所需截图规格、支持/隐私 URL、审核联系信息及双账号演示 |

## 4. 注册与前置清单

### 现在即可免费完成
- [x] MacBook Air；[x] Xcode（用户报告，未核验版本）。
- [ ] 检查 macOS、Xcode、Swift、iOS simulator runtimes 与可用磁盘。运行只读命令：`sw_vers`、`xcodebuild -version`、`xcrun --sdk iphoneos --show-sdk-version`、`df -h /`。不必升级或购买前先核验。
- [ ] Apple Account、双重认证、Xcode Accounts 登录；免费 Personal Team 可做模拟器/有限自机签名测试（短期 provisioning 限制），不等于可 TestFlight 或商店分发。
- [ ] 确认是否拥有 iPhone；开启 Developer Mode（按系统要求），连接 Xcode 测试。第二台设备可借用/邀请测试者，不需买 iPad 或第二台 Mac。
- [ ] GitHub Mac clone、SSH/安全凭证、确认 main 与本地未合并候选区别；不把密钥、证书私钥、真实数据或 .env 入库。
- [ ] 确认发行主体、地区、品牌名、首版范围；使用中英本地化。避免提前购买不必要的 SDK、服务器与第三方服务。

### 分发及 Apple 服务前
- [ ] Apple Developer Program：99 USD/年，适用当地币种定价以注册结算为准；付费之前先确定个人/组织。个人上架显示个人法定姓名；组织显示符合要求的法律实体名称，通常需 D-U-N-S、授权和组织验证。不要假定以 BTWN 作为 App 名称就能隐藏个人卖家身份。
- [ ] App Store Connect：创建 App 记录、唯一 Bundle ID（示例 com.example.btwn，不是已注册 ID）、Team、SKU、签名证书/描述文件；开启 Sign in with Apple、APNs 等需要的能力。私钥及 API key 安全保管、轮换，不放客户端。
- [ ] SDK 合规：截至 2026-11-26，Apple 自 2026-04-28 要求上传使用 Xcode 26+、iOS 26 SDK+；已公告 2027 年 4 月起 iOS 27 SDK+ 且最低目标 iOS 15+。建议确认 Mac 支持后采用稳定 Xcode 27 / SDK 27；最低支持 iOS 17 作为暂定产品决策（不是 Apple 当前强制最低要求）；正式提交前复核最新规则。
- [ ] 确定真实 staging HTTPS 域名、受信 CA 证书、支持邮箱、公开隐私政策/支持网页；可复用合适的现有域名/服务器，容量单独核验。
- [ ] 如果商业发行，评估英国 UK GDPR、数据权利、安全与 ICO data protection fee（适用才缴）；如涉及欧盟，核查 DSA trader status；中国大陆商店单独核查 ICP/App 备案及适用资质、数据合规、微信移动应用审核。首发地区由用户决定，不默认全球开放。

## 5. 核心技术风险：跨平台账户与近期认证

P0：不让已有微信用户在 Apple 登录后意外新建无法关联的孤立账户，也不能让攻击者凭相同邮箱或昵称接管原账号。建议设计 provider identities 表（provider, issuer/app scope, subject 唯一约束 → internal user_id），兼容现有 wechat_openid；在隔离 DB 演练迁移及回滚。微信小程序 OpenID 与移动应用 OpenID 不可假定相同；同一开放平台 UnionID 只有符合绑定与返回条件时才可用。由服务端核验官方身份，显式用户同意并证明对两个账号的控制；已有独立账号冲突时不得自动合并情侣关系、历史或付费权益，先明确人工恢复/冲突策略。

- [ ] Apple 登录：AuthenticationServices、server nonce/state、验证 Apple 签名/JWKS、issuer/audience/expiry/nonce、一次性授权码兑换、防重放；服务端签发自己的 Bearer。
- [ ] 可选微信 iOS 登录：移动应用 Open SDK、开放平台申请/审核、Universal Links、AppID 与平台实际配置；不得强制 iPhone 用户安装微信才能使用核心功能。
- [ ] 跨端关联：例如在已登录微信端发起一次性短期关联挑战，iOS 端完成 Apple 身份验证，两端确认、限流、原子消费、撤销/审计；不允许只输入 user_id、邀请码、邮箱或 Apple relay email 就绑定身份。
- [ ] G01 近期身份验证：现有 unlink 依赖新微信 code；新增按 provider 验证的近期证明，绑定 actor/session/action/时效/nonce，单次使用，锁内校验。Face ID 本地解锁不等于服务端身份验证；非微信用户不得被迫 wx.login 才能退出关系。
- [ ] 账户注销/导出/删除：保持 G02–G05 原有全局要求；App 内可发起真正删除账号（区别 logout/unlink），按政策处理共享与个人数据、备份留存，撤销所有设备 session、Apple 授权 token 及适用的关联凭证。支持 Apple credential revocation / server notifications；不自动转移数据给前伴侣。
- [ ] iOS 单平台与微信-iOS 混合验证：iOS 登录旧微信账号后仍同一 user_id、原 couple_id/历史；Apple-only 用户可建新账号并正常绑定；双平台同时访问、解绑、重绑、注销、重新登录不会泄露或复活旧数据。

## 6. iOS 实现和安全验收要求

- APIClient：HTTPS 默认信任校验，禁止生产 arbitrary loads / 信任任意自签证书；不缓存私密响应、避免日志中的 token/内容；严格校验 X-CJ-Couple-Id / X-CJ-Relationship-Version / X-CJ-Relationship-Status，实际响应头合同以最终 B4 版本为准。
- AuthStore / RelationshipPrivacyManager：串行 actor 状态、session epoch / privacy epoch / probe sequence、任务取消与响应再次核验；401 不清新会话、不自动重发写操作；仅在同一有效账号/关系下处理结果。Keychain 适当访问级别（建议不跨设备同步），logout/注销清理；App 不恢复过期私密状态。
- 页面：TabView/NavigationStack、SwiftUI 动态字体/VoiceOver/Dark Mode、键盘/安全区域；首页、情侣绑定、决策列表、方案/条件、建议、结果/反馈、Love Bank、Profile/隐私设置。邀请码不等于账号链接码。
- 解绑：5 种操作和 pending GET，明确确认、安全退出无需对方批准，fresh provider proof、幂等键与 ACK 丢失核验，不跨关系自动重试；暂停关系限制普通私密访问。前台重新核验、必要时轮询；后台快照遮蔽、已获知失效后旧页面/缓存/草稿/导航清理。推送不携带私密正文、不当作授权凭证；不得承诺撤回已离开服务器的数据或阻止用户截图。
- APNs（建议基本邀请/状态提醒，是否列入首发由需求决定）：权限自愿，拒绝后核心功能仍可使用；token 与 account/device 关联、更新、解绑/注销停投、通知限频、注销旧 token；深链接打开前重新鉴权。背景唤醒不可靠，不以推送替代服务端安全或前台关系核验。
- UGC：评估私密共享的文本、未来图片/手绘等是否触发 1.2；按实际功能准备内容过滤、举报/处理、屏蔽滥用者、公开联系方式与防骚扰；屏蔽/举报不得让安全退出失效，举报收集最小必要数据。产品不是交友匹配平台、心理诊断或强制裁决。
- 数据保护：不默认收集位置、通讯录、照片权限或广告跟踪；实际 SDK 数据流及敏感关系内容核查后填标签；使用 required-reason API 时提供相应声明，适用 SDK manifest/signature；无跟踪不弹 ATT（如未来跟踪则合规）。不要未经明确告知与同意把情侣隐私文本转发第三方 AI。

## 7. iOS 专项里程碑（独立清单）

| ID | 工作 | 完成判据 | 状态 |
|---|---|---|---|
| IOS-0 | 设备/账号/架构与发行地区准备 | Mac/Xcode/SDK/真机核验、架构与范围批准、分支/工作区规划 | PLANNED |
| IOS-1 | 稳定共用 Backend/API | 微信 V1 安全发布门禁/最终接口合同、隔离 HTTPS 环境、迁移策略获批准；不影响旧客户端 | BLOCKED by current V1 |
| IOS-2 | 统一账号及安全认证 | Apple-only、微信关联、冲突/重放/撤销、近期证明与数据权利通过隔离测试 | PLANNED P0 |
| IOS-3 | 原生项目骨架与网络层 | Simulator + 实机运行、真实签名测试、Keychain/隐私代数/URLSession、独立单测与 CI | PLANNED |
| IOS-4 | F01–F12 与 G01–G05 UI | 核心流程及数据权利、双端操作、错误/空态、无障碍和本地化通过 | PLANNED |
| IOS-5 | 通知与体验 | APNs（若首发启用）、拒绝权限、后台/前台、过时通知及解绑停止投递测试 | PLANNED |
| IOS-6 | 安全/双平台 QA | iOS↔iOS、iOS↔微信、同账号跨端；乱序、弱网、ACK 丢失、注销/解绑/重绑、真机页面/缓存清理；所有 P0 关闭 | PLANNED |
| IOS-7 | TestFlight / Store 资料 | 签名 Archive 上传、内部/外部测试、隐私/年龄/出口/支持 URL、两账号审核演示、反馈修复 | PLANNED |
| IOS-8 | 上架与运营 | 审核通过、GO 签核、版本监控、回滚/服务兼容、用户支持、数据请求处理 | PLANNED |
| IOS-9 | 后续增值（独立） | StoreKit 2 + server entitlement、情侣权益/退款/恢复；单独商业与合规审查 | OUT OF FIRST RELEASE |

实施顺序：IOS-0 免费准备可与现有 V1 并行；优先完成当前微信 V1，再做跨平台接口与 iOS 实现。可先用 mock 数据做 UI 原型但不得接触生产用户。首版 iOS 实现进度暂记 0%（未建立代码/验收里程碑；硬件已有），与微信 V1 约 86% 分开统计，不合并计算。每阶段保留测试结果和已知限制，禁止按代码行数或通过数量推断上线日期。

## 8. App Store 上架与商业化清单

- [ ] 会员注册、App ID、签名、TestFlight。内部测试最多 100 位符合权限的 App Store Connect 用户，外部最多 10,000 位；构建可测试 90 天，首次外部构建需审查。
- [ ] App Store Connect 创建产品资料：产品名、描述、关键词、分类、版本、图标、实际 UI 截图、支持和隐私链接、版权、可售地区及价格；年龄问卷如实回答（自 2026-11-19 新增 Dating and Relationships、Shared Location 描述项；不是自动判定成人级别）。
- [ ] App Review：审核可登录的测试账号 A/B（或获准的完整 demo 方式）、邀请/绑定及解绑操作说明、可访问的测试后端；不交付真实用户数据，不隐藏或绕过审核，不能仅靠微信扫码进入功能。
- [ ] 指南 4.8：若微信作为主要账号的第三方登录，提供符合隐私特征的等效选项，建议 Sign in with Apple；指南有例外，若完全使用自有账号体系可另行评估。
- [ ] 指南 5.1.1(v)：能创建账号则 App 内必须支持发起注销；使用 Apple 登录需按要求撤销其 token。准备隐私政策及 App Privacy、manifest、第三方数据申报、加密出口合规问答（HTTPS 也需评估，不擅自声明免除）。
- [ ] 如后续销售数字会员/模板/高级功能，默认评估 Apple IAP/StoreKit 2；地区例外需专门核查，不能直接复制微信支付/外部付费链接。准备 Paid Applications Agreement、收款与税务资料、产品配置、交易验证/App Store Server API/Notifications、恢复购买、退款与订阅取消。小企业计划若符合条件且成功加入可享 15% 费率；实际费率与地区及协议相关。Apple Family Sharing 不等于 BTWN 情侣权益；按购买者个人身份与服务器 entitlement 设计授权，解绑/退款/跨端同步不能暴露他人数据。安全功能永久免费。
- [ ] 运营：监控 crash、API 延迟/错误、推送及账号删除流程；滚动发布、后端向后兼容及停用问题版本。审核周期不承诺。

## 9. 预算与现在可做的准备

| 项目 | 建议 |
|---|---|
| MacBook Air、Xcode、SwiftUI、Simulator | 已有/免费，暂不买新硬件 |
| Apple Developer Program | 99 USD/年或当地币种；在需要真实 Apple 服务、TestFlight/发行时安排；注册前确认主体 |
| iPhone 实机 | 如已有则无需购买；另一部可借用/邀请测试 |
| 域名、云服务、HTTPS、邮件 | 尽可能复用 BTWN 现有基础设施；是否新增费用按容量和地区核验 |
| 法律/隐私、备案、商店设计 | 按发行主体与地区评估，不虚构固定价格 |
| 内购费率及运营 | 首版免费则无数字销售抽成；未来支付及税务按适用协议 |

不购买 Apple Enterprise Program，不必买 iPad/Apple Watch、独立数据库、付费 UI 框架或额外 Mac。现在第一步：运行 Mac 只读检查、确认 Apple Account 与两步验证、是否有实际 iPhone、决定个人/组织与目标地区。完成当前 B4.9B6C 仍是微信 V1 第一优先。

## 10. 官方参考（2026-11-26 核对；上线时复核）

- [Apple Developer enrollment / fee / entity](https://developer.apple.com/help/account/membership/program-enrollment/)；[Personal Team](https://developer.apple.com/help/account/basics/about-your-developer-account/)；[Xcode requirements](https://developer.apple.com/xcode/system-requirements)。
- [SDK upcoming requirements](https://developer.apple.com/news/upcoming-requirements/)；[Submitting and 2027 SDK changes](https://developer.apple.com/app-store/submitting/)。
- [App Review Guidelines（1.2, 3.1, 4.2, 4.8, 5.1）](https://developer.apple.com/app-store/review/guidelines/)；[App Store Connect release notes](https://developer.apple.com/help/app-store-connect/release-notes/)。
- [Sign in with Apple authentication](https://developer.apple.com/documentation/signinwithapple/authenticating-users-with-sign-in-with-apple)；[Account deletion and token revocation](https://developer.apple.com/documentation/technotes/tn3194-handling-account-deletions-and-revoking-tokens-for-sign-in-with-apple)。
- [App Privacy](https://developer.apple.com/app-store/app-privacy-details/)；[Privacy manifests](https://developer.apple.com/documentation/bundleresources/privacy-manifest-files)；[Export compliance](https://developer.apple.com/help/app-store-connect/manage-app-information/overview-of-export-compliance)。
- [TestFlight](https://developer.apple.com/help/app-store-connect/test-a-beta-version/testflight-overview/)；[App Review information](https://developer.apple.com/help/app-review/before-submitting-for-review/complete-review/)；[Small Business Program](https://developer.apple.com/app-store/small-business-program/)。
- [EU DSA trader status](https://developer.apple.com/help/app-store-connect/manage-compliance-information/manage-european-union-digital-services-act-trader-requirements)；[China mainland App information](https://developer.apple.com/help/app-store-connect/reference/app-information/app-information/)；[UK ICO fee assessment](https://ico.org.uk/for-organisations/data-protection-fee/data-protection-fee-self-assessment/)。

**仅规划提交：未创建 iOS 源码、未注册 Apple 账号、未支付、未迁移数据库、未部署、未改变现有微信 TODO/进度。原生架构、地区、最低系统及商业策略均为待批准建议。**

## 11. 2026-12-28 首发候选限定增量评估（待独立审核）

Owner 提议 iPhone 优先并批准仅可行性评估，未批准正式替代微信 V1 或改变既有目标市场。**复用本文件 2026-11-26 规划、IOS-0–9 及设备记录**：Owner 当时已确认 MacBook Air 和 Xcode，本次又确认有 iPhone。硬件库存无需重问；原记录未包含具体芯片、macOS、Xcode、SDK版本原件，只有真正构建前需要必要的当前兼容性核验。未安装或升级系统，不租云 Mac。同仓库独立 iOS 客户端、单一 Backend/DB、跨端身份与安全要求、Apple 会员及商店清单沿用 §1–10；勿从零制定另一套计划。固定 Main `9155c859557a5180ac4e9383446d1c9aeab0b6fe` / Tree `b5a523876c01378ef3861d525ab15df3c4e6ca05`（#220已合并），#221仍是独立 Draft，不继承其未合并身份。当前 V1 仍 NO-GO，旧微信开发与证据保留。

### 11.1 新的实际客户端核对与技术取舍

固定 frontend Tree `65ff2de56d46dd21b9c2632560766f702f8c1cf2`（65 tracked Blob）与 #219 已验 WeApp 源树一致。实际读取30个 src TS/TSX/SCSS 文件，30/30 Git Blob 身份匹配；9个页面、2个组件、10个服务模块，17个文件直接 import @tarojs；词法命中 Taro/wx 13 个成员（含常量/注释，不等于真实调用计数）。[package.json](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/package.json) Blob `e49bfa3c40d2e86cad038db7a3d451c4a7d87ed2` 仍仅 WeApp/H5、Taro4.3、React18、TS；无受验 RN/iOS 工程或构建。原 [app.ts](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/app.ts) Blob `a7e0f907f21d626dab80320c18135d54c0141684` launch/show 限定 WEAPP，因此直接改 Taro 编译目标可能失去登录/前台监控，不视为可发行移植。

| 候选 | 当前增量判断 |
|---|---|
| 原 §2 Swift + SwiftUI | 保留已规划的 iOS 原生路线，不否定其原生生命周期、安全存储、Xcode/SwiftPM 优势；需重实现 TS 前端逻辑，后端和数据不重做。 |
| Taro 4.3 直接编译 RN | [官方 v4.3.0 RN runner package](https://github.com/NervJS/taro/blob/v4.3.0/packages/taro-rn-runner/package.json) peer 明确 React ^18、Expo ~50.0.0、RN ^0.73.1。[RN官方0.76公告](https://reactnative.dev/blog/2024/10/23/release-0.76-new-architecture) 记录 0.73 已失支持。虽然[跨端流程](https://docs.taro.zone/docs/react-native)存在，不证明当前旧依赖可满足 Xcode26/27、安全维护与设备兼容性；不盲降级、不直接发行该旧壳。 |
| 现代 RN + Expo 独立原生客户端 | 新候选，优先做受支持稳定版本的最小复用验证（JS/TS 逻辑可复用，未来 Android 选择保留），而非强行升级现有微信锁。Mac本地 Xcode 优先，兼容性不足才另审云端 macOS。具体 SDK/RN 版本须与实际 Mac、Xcode 和 iPhone 对齐，在 IOS-0/3 最小单页验证后与 SwiftUI 取舍，仅选择一条实施。 [Expo SDK](https://docs.expo.dev/versions/latest/) / [FAQ](https://docs.expo.dev/faq/)。 |

可优先复用的4个服务逻辑候选（无直接 Taro import，传递依赖待验）：[couple-api](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/services/couple-api.ts)、[decision-api](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/services/decision-api.ts)、[relationship-privacy](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/services/relationship-privacy.ts)、[page-privacy](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/services/page-privacy.ts)。6个需适配模块：api-client、api-config、auth-session、foreground-privacy、unlink-api、wechat-login。原9页面和2组件需 RN UI/生命周期或 SwiftUI 最小重建；不把资产、路由/状态机移植候选数当可复用百分比。实际 [api-client](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/services/api-client.ts) 保留 Bearer、Idempotency-Key、X-CJ响应头及旧会话/关系拒绝；[profile](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/frontend/src/pages/profile/index.tsx) 有直接 Taro.request 登出路径，必须同时适配，防误删新 session。iOS 安全存储采用经审核 Keychain 等价实现，异步初始化、退出、应用卸载后残留、前后台及系统切换快照、缓存/迟到响应均须验收。#219 WeApp 模块图不代表 iOS 依赖/包。

### 11.2 真实后端差异与新增必须核验的边界

复用 #220 31 method/path 映射、已有 MySQL 和 server UUID/AuthSession、#218 私人反馈、#105 账户注销候选，不修改原业务服务或迁移。固定 [User](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/backend/app/models/user.py) UUID 内部身份，现有 `wechat_openid` 唯一；[AuthSession](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/backend/app/models/auth_session.py) 使用 token digest 与撤销；[auth.py](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/backend/app/api/auth.py) 登录仍直接 WeChat OpenID。尤其 [g01_recent_auth](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/backend/app/services/g01_recent_auth.py) Blob `06a5982d1bfb98f0f8eee894d0d9246be852f855` 锁内比较 WeChat OpenID，四种 [unlink POST](https://github.com/ccczzzh/CoupleJudge/blob/9155c859557a5180ac4e9383446d1c9aeab0b6fe/backend/app/api/g01_unlink_candidate.py) 要求 wechat_code；#105 尚未达到实际 G02 运行批准。因此替换登录按钮或只新增 FastAPI decorator 不够：沿用 §5 provider identity映射、服务端签名/issuer/audience/expiry/nonce校验、一次性 code、在同 actor/session/action 与锁内验证近期证明、失败关闭；实际新入口须通过 RestrictedSafeSendBoundary 白名单及负向测试审查。使用 Apple subject 不覆盖 OpenID，不按 email 自动合并。Apple-only 默认首选候选，是否需要旧账号关联或微信登录由 Owner 决定；无证据不得假设现存数据可丢弃。沿用 [Apple token 验证](https://developer.apple.com/documentation/signinwithapple/verifying-a-user) / [账户删除及撤销](https://developer.apple.com/documentation/technotes/tn3194-handling-account-deletions-and-revoking-tokens-for-sign-in-with-apple)、#133 独立处置 ledger，现有 G02/G03/G04/G05 完整验收、数据留存/恢复防复活均不可取消。

### 11.3 原 IOS-0–9 的最小推进条件

- IOS-0：保留11月26日确认的 MacBook Air+Xcode 事实及本次已有 iPhone；不重复问库存。当前上传最低要求 [Xcode26 / iOS26 SDK](https://developer.apple.com/support/upcoming-requirements/requirement-20260428a/)，已公告[2027年4月 iOS27 SDK](https://developer.apple.com/app-store/submitting/)及最低目标 iOS15；[Xcode系统要求](https://developer.apple.com/xcode/system-requirements/) Xcode27 需要 macOS Tahoe 26.6 或更新。开发前仅核验先前未记录或已变化的版本，待正式提交再复核。Apple会员99美元/年或当地币种、个人卖家姓名、App Store地域、TestFlight 签名等 §4/8/9 复用；未注册或付费。
- IOS-1/2：既有真实后端/DB安全门禁与 provider identity/近期证明方案不绕过，只有 Owner 明确改变先发平台及市场后，才能重新评估“先微信V1”的旧顺序并更新权威范围。IOS-3：经批准后用独立分支/工作树、合成数据选择一个原生单页小样本，固定实际支持版本和 iPhone 安装、网络模拟/前后台，比较 SwiftUI 和现代 RN/Expo 的最小实现风险，不同时开发两套。IOS-4–8：复用原功能及双账号、双真机、弱网、真实安全/RPO/RTO 门禁；验证当前包、Apple 登录/注销、隐私标签/required-reason API、签名、年龄分级和 App Review 演示；付费和 APNs 等原可选边界不提前扩张。
- 市场：原大陆为主的选择未撤回；仅换 iPhone 不免除 [工信部 APP 备案](https://www.miit.gov.cn/zwgk/zcwj/wjfb/tz/art/2023/art_920db564162e4312916a01bed6540ad8.html) / [Apple 中国大陆合规](https://developer.apple.com/help/app-store-connect/reference/app-information/app-and-compliance-information)、真实部署/数据流及隐私专业核验；微信类目与备案记录不代替 iOS 准入。若改其它市场再经 Owner 具体批准，不能默认全球发布。Apple [审核规则](https://developer.apple.com/app-store/review/guidelines/) 4.8、5.1.1(v)、[隐私标签](https://developer.apple.com/app-store/app-privacy-details/) 继续按照实际功能核验。

当前只修改文档评估，不创建 iOS 工程、不安装工具、不执行测试、Apple登录、签名、迁移、AWS或运行。旧发行 64–109 /70–121h 与26项编号保持历史基线，iOS首发正式选择后按实际原型重估，不伪造复用率、新任务编号或 P0 计数；所有现有门禁保持（P0-26 OPEN、RUNTIME_AUTHORIZATION HOLD、G02 BLOCKED、S3-A NO-START、CI_PASS NOT_ESTABLISHED、R2E HOLD/NOT_ACCEPTED、FIFO NOT_RELEASED、G04/G05 OPEN、V1 NO-GO）。
