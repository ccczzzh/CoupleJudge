# 之间 · BTWN / CoupleJudge — iPhone 原生 App 开发计划

- 版本：v0.1（2026-11-26 原始规划草案）；§11 为 2026-12-15 v0.2 规划补充候选，Europe/London
- 范围：独立 iPhone 客户端，复用同一受控 Backend；未来平台扩展，不是现有微信 V1 的新增发布门禁。
- 状态：PLANNED / iOS 实现尚未启动、未验收；MacBook Air 与 Xcode 已由项目所有者确认具备，版本/配置尚待核验。
- 当前微信 V1（历史快照，非实时状态）：截至 2026-11-25 B4.9B6B-R1 PASS，B4.9B6C-R1 PENDING，整体约 86%（主观工程估算），G02_S2_P0_OPEN / V1_NO_GO。此计划不修改该进度、不改变当前优先级。
- 相关文档：[当前 TODO](../../TODOLIST.md) · [原始交接（历史）](../BTWN_V1_0_Daily_Handover_2026-11-25.md) · [文件管理规范](../standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) · [产品路线图](./BTWN_PRODUCT_ROADMAP%20%281%29.md)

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

---

## 11. 2026-12-15 移植评估补充（v0.2 规划候选）

**性质：** 对 v0.1 已有规划的增量整理，继承 §§1–10；未批准架构、未创建 iOS 工程、未执行迁移或测试。v0.1 的日期、任务、进度及链接属于历史快照，不是当前执行依据。当前状态以 [主 TODO](../../TODOLIST.md)、[最新交接目录](../) 和正式验收证据为准。[2026-12-14 EOD](../BTWN_V1_0_Daily_Handover_2026-12-14_EOD.md) 为历史交接；`bba25393c68d2e105fe1032b90cda017c3719878` 为本规划原始基线，而非当前 main。本次修订于 2026-12-16 核验 main `d01b4da92be3a94a982e32eff4f84088fb0bf6be` 的 [2026-12-15 TODO 更新](https://github.com/ccczzzh/CoupleJudge/blob/d01b4da92be3a94a982e32eff4f84088fb0bf6be/TODOLIST.md)，其状态为 P0-26 OPEN、G02 BLOCKED、FIFO NOT_RELEASED、V1 NO-GO、DAILY_CLOSEOUT INCOMPLETE；不因本整理重开、升级或改变任务。参考 [GitHub 首页 iPhone App Development 专区](../../iPhone%20App%20Development/README.md)。

### 11.1 目标与产品边界

建议以现有微信稳定 V1 的安全、低风险共同决策闭环为首发范围：双方独立提交提案及理由/条件、可解释建议和安全分流、结果上报、双方独立确认/异议/修订、爱情银行、本人私密反馈、历史、情侣邀请/绑定/解绑五种操作、注销/退出、数据权利。不同平台用户可以互相邀请、共同决策，同一用户经安全关联后保留同一内部 ID 及历史。不能将算法作为裁决者，不得降低隐私或安全门禁。猫咪法庭、情侣空间、照片墙、AI、付费权益均不纳入本次首发规划。

### 11.2 架构选择、代码与资产复用

推荐（待 Owner 批准）：同一仓库，保留 `frontend/`（Taro 4.3.0 / React / TypeScript 微信端）、`backend/`（FastAPI / Python / SQLAlchemy / Alembic），未来新增 `ios/`（Swift / SwiftUI 原生客户端），共享版本化 HTTPS API、服务端权限、MySQL 业务数据及合同测试；不再建立第二套后端或用户数据库。生产与隔离环境遵守现有安全和审批。共享规则以最终已接受的后端为准，不能把候选代码或历史测试当作生产验收。

| 技术路线 | 现有 UI 代码复用 | 原生体验 / 系统适配 | Android 扩展 | 初期工作量（定性） |
|---|---|---|---|---|
| SwiftUI | 低；复用业务合同和视觉资产 | 高 | 另开发客户端 | 中高；iPhone 优先推荐 |
| React Native | 部分 TS/业务客户端逻辑；Taro 组件须验证 | 较高 | 较容易 | 中；Android 近期明确时重新评估 |
| Flutter | 低；需 Dart UI | 较高 | 较容易 | 中高 |
| WebView | 较高 | 有限；审核和隐私体验需评估 | 较容易 | 初期较低，但不建议仅套壳 |

复用优先：现有推荐规则、状态机、情侣权限、爱情银行、历史及数据权利服务；现有前端 UI/样式作为参考，原生重建页面而非重写服务端业务。公共仓库已有 RunTerry 的 [资产索引](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/INDEX.md)（AppColors、AppSpacing、AppTypography、AppComponents、AppRootView、AppTab、Localizable.xcstrings、LaunchTests），属于参考资产，使用前核验来源、许可、依赖、兼容、安全及证据范围，不直接宣称可运行或已通过。不要为了复用引入不需要的地图/GPS 等功能。

### 11.3 必要技术改动

| 工作域 | 建议改动与复用边界 |
|---|---|
| 原生前端 | 首页、情侣邀请/绑定、决策创建/列表、独立提案、建议、确认/异议/修订、爱情银行、历史、Profile 与数据权利；使用 SwiftUI / URLSession / Codable / Swift Concurrency，复用业务合同。 |
| 身份与 API | 当前 [wechat-login.ts](../../frontend/src/services/wechat-login.ts) 使用 Taro.login；[auth.py](../../backend/app/api/auth.py) 通过 User.wechat_openid 查找/创建并颁发应用会话。新增 Apple 身份核验、安全关联、provider-neutral login/link/reauth、跨端会话撤销；微信 API 保持向后兼容。禁止按相同昵称/邮件/OpenID 猜测账号归属；关联需双端控制权证明。 |
| 数据库 | 保留 Users/Couples/Decisions/Proposals/Love Bank 及原有内部 ID；身份映射结构、AuthSession 扩展、可选推送设备 token 按最终已接受 Schema 做最小增量迁移，真实隔离环境演练备份、恢复、回滚，不另建业务库。具体表名、字段和接口尚未定案。 |
| 业务一致性 | 服务端统一推荐、结果状态、双方确认、关系/所有权与旧资源访问；G01 近期认证须支持 Apple-only 用户，不能以本地 Face ID 代替服务端认证。 |

### 11.4 安全、移动体验与测试

- Keychain 保存应用会话凭证；HTTPS/ATS；禁止普通日志、默认缓存及通知正文暴露私密内容。退出、解绑、注销、换账号时清理受控内存/缓存/草稿/导航并取消旧请求；后台遮蔽应用切换快照。服务端权限是最终权威，不能承诺阻止用户截图或撤回已收到的数据。
- 使用现有幂等与并发控制，核验 session/relationship epoch、过期响应、ACK 丢失、重复提交、爱情银行不重复计数；弱网、后台/前台、App 被终止后重新核验授权和状态。
- 原生安全区、键盘、动态字体、VoiceOver、明确错误/空态与基础可用性；中英本地化。原生分享邀请可简化跨平台入口；基础邀请码功能必须可用，通用链接/高级分享按需决定。
- APNs 为候选体验功能：仅通用状态提醒，用户可拒绝；设备 token 关联/撤销、限频、解绑/注销停止发送；点击后重新鉴权，不以推送替代前台刷新和授权。
- 验收矩阵：iOS↔iOS、iOS↔微信、同一账号跨端；Apple-only、旧微信关联冲突/重放/撤销、两方同时操作、跨情侣越权、独立提案未提交隐私、暂停/解绑/重绑、账号删除/恢复、弱网/ACK 丢失、真机快照与缓存清理；区分模拟器、单测、隔离集成、真实双账号双设备及发布验收。仅复用仍适用的测试证据，实际执行前按 ADGF 确定范围。
- App Store 按 §§4、8、10 检查签名、账号删除/Apple 授权撤销、隐私标签与 manifest（适用时）、年龄分级、审核演示、TestFlight 与地区合规；SDK、费用、审核规则和最低部署目标在实际提交前复核。iOS 17+ 只是暂定产品建议，不是本次批准或强制规则。

### 11.5 未来 iOS 优先级建议与实施顺序

**全部为未来 iOS 首发的建议分级，不是已批准任务/正式 P0 登记，不修改当前微信 V1 MUST、SHOULD 或延期规则。** 当前 V1 先满足现行安全、数据库、业务和发布门禁；iOS 仅做已授权规划。以 §7 已有 IOS-0–9 为里程碑，不另建平行 TODO。

| 建议分类 | 内容 |
|---|---|
| P0 候选 | 稳定共享 Backend/API；统一身份及 Apple 登录/关联；原生项目和核心页面；跨平台绑定/决策；安全、会话、数据权利；基础邀请与可用性；弱网/并发/混合双端真机验收；必要商店发布门禁。 |
| P1 候选（默认延期，单项批准） | APNs（除非未来证明为必需）；Face ID 可选隐私锁；Widget 仅非敏感信息；高级动画/触觉、原生分享便利与额外视觉体验。 |
| P2 候选 — 默认禁止实施；仅经 Owner 正式改级后才可考虑 | 灵动岛/Live Activities、独立 Apple Watch、独立 iPad 版本、独立 iOS 后端或数据库；没有实际需求不建立脚手架/依赖。 |

顺序：IOS-0 只读准备 → 当前微信 V1 必要验收 / IOS-1 共用 API 基线 → IOS-2 统一身份 → IOS-3 原生基础 → IOS-4 核心 UI → IOS-5 可选通知 → IOS-6 混合端与安全验收 → IOS-7/8 商店验收与获批发行。IOS-9 商业化另行评估。所有已批准 iOS P0 关闭后停止正常开发，进入最终验收；不自动推进 P1/P2。具体依赖、验收与权限以届时最新项目规则为准。

### 11.6 条件性工作量与资源

以下为 2026-12-15 聊天评估中的初步规划区间（人时，非实测、非承诺、未计入当前微信 V1 工时预测）。假定当前共享后端已完成必要验收；不含其剩余工作、重大新缺陷、外部审核等待及可选功能。

| 工作域 | 粗估人时 |
|---|---:|
| 准备及基础架构 | 10–15 |
| 账号与后端 API 改造 | 25–45 |
| 原生 UI 与核心功能 | 45–75 |
| 隐私和安全适配 | 20–35 |
| 混合端与真机测试 | 35–60 |
| TestFlight 与上架准备 | 15–30 |
| 合计 | 150–260 |

不作为批准的预算或截止日期；启动时根据最终 API、实际代码、测试证据及环境重新估算并采用既有工时管理流程，不创建第二套当前发布工时台账。现有 MacBook Air/Xcode 用户已报告具备，版本/配置未验证；先做只读环境检查，Apple Developer Program/域名等按实际主体、地区及需求核验，不提前购买无关硬件或服务。

**本补充的边界：** 仅文档候选；不触碰应用源码、数据库、Docker、测试运行、Apple 注册/支付、部署或发布；无技术 PASS 或新开发授权。
