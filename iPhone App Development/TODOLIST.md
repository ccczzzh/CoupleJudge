# iPhone 专项执行清单（规划视图）
2026-12-28；非独立 P0 状态台账。实时状态以 [中央 TODO](../TODOLIST.md) 为准；规划以 [原计划](../docs/product/BTWN_iOS_Development_Plan.md) §7 和 [#222 固定候选](https://github.com/ccczzzh/CoupleJudge/blob/1854c149d48f29cdc4c649d869009c15a50ad7fb/docs/product/BTWN_iOS_Development_Plan.md) 为准。本轮仅覆盖环境、复用和最小原型，其余为待批准执行项，不新增正式 P0 编号。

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

当前下一步：#222 独立审核及 Owner 正式平台范围决定；IOS-0/3 合成数据单页原型已获准，真机构建待验证。设备库存已确认，实际构建未执行。G02 BLOCKED、RUNTIME_AUTHORIZATION HOLD、CI_PASS NOT_ESTABLISHED、V1 NO-GO 不变。微信专属发行工作仅在正式范围变更后退出关键路径。工时以 [中央估算](../RELEASE_EFFORT_ESTIMATE.md) 为准；iOS 原型后重估，不把历史预测当实测。
[返回专区](README.md)
