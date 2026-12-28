# iPhone 专项执行清单（规划视图）
2026-12-28；非独立 P0 状态台账。实时状态以 [中央 TODO](../TODOLIST.md) 为准；规划以 [原计划](../docs/product/BTWN_iOS_Development_Plan.md) §7 和 [#222 固定候选](https://github.com/ccczzzh/CoupleJudge/blob/1854c149d48f29cdc4c649d869009c15a50ad7fb/docs/product/BTWN_iOS_Development_Plan.md) 为准。本轮覆盖环境、复用、最小原型和决策客户端离线验证，其余为待批准执行项，不新增正式 P0 编号。

| 里程碑 | 最小执行内容 | 验收 / 依赖 |
|---|---|---|
| IOS-0 | 确认首发范围、核验缺失设备版本、比较 SwiftUI/RN 最小原型 | Owner 范围及架构批准；只选一条路线 |
| IOS-1 | 共用 API、HTTPS、MySQL 与安全门禁 | 中央 P0-23/26/29/30/35 等真实验收 |
| IOS-2 | Apple 身份映射、登录、近期证明、会话撤销、条件性旧账号关联 | 服务端签名及重放/冲突/撤销负例；不得自动合并 |
| IOS-3 | 独立 ios/ 工程、网络层、Keychain、隐私代数 | 合成数据、模拟器与获准真机验收 |
| IOS-4 | 首页、绑定、提案/约束、推荐、结果/异议/修订、反馈、爱情银行、历史、个人中心、解绑及数据权利 | 复用 API；G01–G05 适用门禁 |
| IOS-5 | APNs（仅首发确有必要且批准） | 拒绝权限仍可使用；不泄露私密正文 |
| IOS-6 | 双账号双设备、弱网、乱序、并发、缓存/后台快照、注销重绑 | 实际 iOS 包及共用后端验收；混合端仅在范围内 |
| IOS-7 | 签名、TestFlight、商店材料 | [发行清单](RELEASE_CHECKLIST.md) |
| IOS-8 | 审核、GO 签核、监控及回滚 | 全部适用 P0 关闭；另行批准发布 |
| IOS-9 | 商业化 | 首发之外；单独批准 |

## 页面与模拟服务集成

2026-12-28 · 同机模拟两个身份，无真实账户、网络或持久化。以下为开发自测。

- [x] [模拟 API](../ios/DecisionMock.swift) 复用 Round 规则，双方提交前响应不含选项或理由。
- [x] [页面状态](../ios/DecisionScreen.swift) 将 SwiftUI 操作接入 DecisionClient 和模拟服务。
- [x] 交接立即清空第一人的会话，第二人主动接手后重新读取。
- [x] 进入非活跃状态清除草稿、展示内容与会话，保留模拟服务已收到的提交。恢复时需要主动继续。
- [x] 模拟写入成功但回执丢失，提供查询入口。首次查询离线后仍只回查，不重复写入。
- [x] [集成检查](../Testing/Scripts/iOS/DecisionScreenChecks.swift) 在 Linux x86_64 Swift 6.0.3 通过 13 组。含 9 种组合、2 次不同角色的超时恢复、未确认时重置、模拟服务拒绝错误提交与隐藏正文。复用此前独立模块结果，本批执行新增集成测试。

初版 Observation 链接失败，改为 SwiftUI @State 管理结构体，最终非 UI 源码已经编译运行。SwiftUI 仅做语法解析，未验证系统后台快照。复现命令如下。

```bash
set -e
swiftc -frontend -parse ios/*.swift
swiftc -swift-version 5 -warnings-as-errors -typecheck ios/Decision*.swift
out=$(mktemp -d)
swiftc -swift-version 5 -warnings-as-errors ios/Decision*.swift Testing/Scripts/iOS/DecisionScreenChecks.swift -o "$out/screen"
"$out/screen"
```

## 决策客户端离线验证

2026-12-28 · IOS-1 / IOS-3 的客户端子集，以下勾选仅代表离线范围。

- [x] #229 [字段和请求](../ios/DecisionWire.swift)复用决策详情 GET 与提案 PATCH，提交体不含身份。
- [x] #230 [会话](../ios/DecisionSession.swift)核对 A/B 成员、刷新代次与有效期。
- [x] #231 [隐私](../ios/DecisionPrivacy.swift)核对三项关系响应头、决策归属及四种提交状态。
- [x] #232 [请求处理](../ios/DecisionClient.swift)拒绝迟到回调和重复提交，超时写入需先回查。
- [x] [7 组自动化检查](../Testing/Scripts/iOS/DecisionClientChecks.swift)在 Linux x86_64、Swift 6.0.3 通过。测试入口独立于应用。
- [x] 已接入[同机模拟服务](#页面与模拟服务集成)。
- [ ] 后续验证真实鉴权、服务端可见性及跨进程去重。真机继续暂缓。

在仓库根目录用 Bash 执行。

```bash
set -e
out=$(mktemp -d)
swiftc -frontend -parse ios/*.swift
swiftc -swift-version 5 -warnings-as-errors -typecheck ios/Decision*.swift
swiftc -swift-version 5 -warnings-as-errors ios/Decision{Wire,Session,Privacy,Client}.swift Testing/Scripts/iOS/DecisionClientChecks.swift -o "$out/check"
"$out/check"
```

## 离线提案验证

- [x] 2026-12-28 在 Linux x86_64 用 Swift 6.0.3 编译并执行[提案逻辑](../ios/DecisionRound.swift)和[独立测试](../Testing/Scripts/iOS/DecisionRoundChecks.swift)。14 组通过，覆盖空提交与提前交接、9 种双人组合、4 个阶段的重置再提交。每组组合还检查交接时不可选、重复提交、双方提交前读取结果为空和提交后结果不变。
- [x] SwiftUI 源码语法解析及工程文件引用检查。未做 Apple SDK 类型检查。测试程序不加入 App target。

复现命令（仓库根目录，Swift 已在 PATH 中）

```sh
set -e
out=$(mktemp -d)
swiftc -frontend -parse ios/BTWNPreview.swift ios/DecisionRound.swift
swiftc -swift-version 5 -warnings-as-errors ios/DecisionRound.swift Testing/Scripts/iOS/DecisionRoundChecks.swift -o "$out/check"
"$out/check"
```

## 模拟器验收

IOS-0 部分完成，见[环境记录](DEVELOPMENT_ENVIRONMENT.md)及[复用核查](CODE_REUSE.md)。IOS-3 已交付提案逻辑和[离线单页源码](../ios/BTWNPreview.swift)。SwiftUI 和 iOS 17 是原型选择。仅同机切换角色，无法证明账户隔离或服务端保密。

- [ ] 在 Mac 上打开当前候选的 `ios/BTWNPreview.xcodeproj`，选择 BTWNPreview 和 iOS 17 或更高版本的 iPhone 模拟器，运行并记录 Xcode、系统版本与结果。工程使用占位 Bundle ID。
- [ ] 空选时无法提交。小晴选择散步并提交，交接页和小舟选择页均不得显示小晴选中了哪项。
- [ ] 小舟选电影提交后同时显示双方各自的选择。重置后两人选相同选项，确认一致提示。
- [ ] 两个角色分别点击「模拟提交后超时」及「查询当前状态」，确认首次进入交接、第二次显示结果。检查遮挡后未提交的选择已清空。
- [ ] 在交接、选择和结果页分别切到后台，检查任务切换器快照是否暴露内容，返回后需主动继续。任何泄露都记录为失败。
- [ ] 中途清空后回到小晴，旧选项和结果消失。按 Owner 要求暂缓真机签名、安装与复测。

可在仓库根目录单独核验无签名编译。

```sh
xcodebuild -project ios/BTWNPreview.xcodeproj -target BTWNPreview -configuration Debug -sdk iphonesimulator CODE_SIGNING_ALLOWED=NO build
```

模拟器验收及整合候选独立审核待办。Owner 正式平台范围决定待定。G02 BLOCKED、RUNTIME_AUTHORIZATION HOLD、CI_PASS NOT_ESTABLISHED、V1 NO-GO 不变。微信专属发行工作仅在正式范围变更后退出关键路径。工时以 [中央估算](../RELEASE_EFFORT_ESTIMATE.md) 为准；iOS 原型后重估，不把历史预测当实测。
[返回专区](README.md)
