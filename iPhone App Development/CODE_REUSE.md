# iPhone 代码复用核查

2026-12-28 · 静态源码检查。选择 SwiftUI 验证单页，保留 RN/Expo 作为产品技术路线候选。目标是让两位参与者分别提交合成提案，双方提交前互不可见。

## CoupleJudge

检查 [10 个服务模块](https://github.com/ccczzzh/CoupleJudge/tree/dbd3c1ccde12c245a7a15bcac2b90c6951915a5f/frontend/src/services) 的导入关系。

| 模块 | 实际依赖和处理 |
|---|---|
| relationship-privacy、page-privacy | 前者无模块导入，后者仅导入前者。可参考过期响应与关系失效规则，Swift 端重新实现 |
| couple-api、decision-api | 都调用 api-client，间接依赖 Taro。复用字段合同和可见性用例，不能直接移入原生工程 |
| api-client、auth-session、wechat-login、foreground-privacy、unlink-api | 直接导入 Taro。登录、存储、传输、前台检查和近期认证需逐项适配 |
| api-config | 读取 TARO_APP_API_BASE_URL。隔离原型不用真实服务地址 |

原 9 页和 2 个组件作为交互参考。保留 FastAPI、MySQL、UUID、AuthSession 和业务规则。正式 Apple 身份映射和近期证明需接入受限入口。复用 [#218](https://github.com/ccczzzh/CoupleJudge/pull/218) 私人反馈边界及 [#223](https://github.com/ccczzzh/CoupleJudge/pull/223) 历史列表、修订反馈和邀请场景。#105 注销候选与 G02–G05 仍待真实验收。

## RunTerry

已读取 [Reusable 固定版本](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/0fc3aaccfcbb502398257014559a8f62551f0d30/INDEX.md) 中 Phase 2A/2B 的非归档参考源码。

| 来源 | 结论 |
|---|---|
| AppSpacing、AppTypography | 沿用 16 点卡片内边距、24 点分区间距和动态字体设计 |
| AppColors、AppComponents | 组件依赖配色、间距和字体。单页采用系统控件，避免带入完整主题 |
| AppTab、AppRootView | 含跑步、地图标签和 LocationManager、MapView。舍弃导航实现，不引入定位能力 |
| AppMetadata、AppMetadataTests | 参考 Bundle 检查，排除定位权限断言 |
| Localizable.xcstrings、LaunchTests | 参考本地化结构和控件标识，重新写双人操作断言 |

本轮复用设计和验收场景，未复制外部源码或引入依赖。直接移植前仍需核对许可与兼容性。静态检查无法证明 iOS 构建通过。

## Swift 离线接入边界

沿用 [decision-api](../frontend/src/services/decision-api.ts) 和 [couple-api](../frontend/src/services/couple-api.ts) 字段。参考 [会话](../frontend/src/services/auth-session.ts) 的 60 秒余量及[关系版本](../frontend/src/services/relationship-privacy.ts)。未移植 Taro。受信上游仍需验证登录和当前关系，提供有效身份、到期时间与版本。

[同机页面](../ios/DecisionScreen.swift)每轮共用一个 DecisionClient，重置时更换模拟服务和决策 ID。同步模拟回执丢失只用于验证回查逻辑。正式接入时，发送前调用 start，传输层保留原始响应头的重复项并用本地请求 ID 调用 finish，在 15 秒时报告超时。只向页面提供 visible 返回值，后台或退出时调用 hide 并清空页面副本。当前没有自动计时器或真实传输。写入结果未知时只回查，未确认前保持阻止。进程重启后记录丢失，服务端仍须独立控制重复写入。

[专项清单](TODOLIST.md) · [专区](README.md)
