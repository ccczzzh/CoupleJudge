# iPhone 代码复用导航
依据 [#222 固定评估](https://github.com/ccczzzh/CoupleJudge/blob/1854c149d48f29cdc4c649d869009c15a50ad7fb/docs/product/BTWN_iOS_Development_Plan.md) §11（待独立审核），不宣称已移植。

| 资产 | 复用决策 |
|---|---|
| backend/ FastAPI、MySQL、UUID、AuthSession | 共用，不另建数据库；Apple provider identity、近期证明及受限入口需适配 |
| 决策、邀请、绑定、结果、反馈、爱情银行 | 复用业务服务及 API 合同；#218 私人反馈边界保留 |
| #105 注销、G02–G05 | 复用候选和适用证据，不替代真实验收 |
| couple-api.ts、decision-api.ts、relationship-privacy.ts、page-privacy.ts | RN 优先复用候选，验证传递依赖；SwiftUI 复用合同/状态机 |
| api-client.ts、api-config.ts、auth-session.ts、foreground-privacy.ts、unlink-api.ts、wechat-login.ts | 适配平台、Keychain、生命周期、Apple 认证 |
| 9 页面、2 组件 | 复用设计、文案和资产，重建原生 UI |
| RunTerry 公共资产 | AppColors、AppSpacing、AppTypography、AppComponents、AppTab、AppRootView、AppMetadata、Localizable.xcstrings、LaunchTests；参考候选，先核验来源、许可、依赖和适用测试，不引入地图/GPS |

公共来源：[Reusable INDEX](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/INDEX.md) RunTerry Phase 2A/2B；本轮仅索引核对，未验收资产。现有 65 Blob、30 源文件、10 服务、17 直接 Taro import 为 #222 评估口径，不是复用率。Taro 4.3 旧 RN runner 不直接发行。SwiftUI 与现代 RN/Expo 最小验证后择一。
[返回专区](README.md)
