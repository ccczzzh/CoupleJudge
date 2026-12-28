# iPhone App Development — 之间 · BTWN

> 状态：未来 iOS 版本规划 / PROPOSED / NOT AUTHORIZED FOR IMPLEMENTATION。2026-12-15 整理。不是当前微信 V1 发布门禁，也不表示 iOS 已实现或已测试。

## 专项执行入口（2026-12-28）
- [TODOLIST — IOS-0–9](TODOLIST.md)
- [代码复用](CODE_REUSE.md)
- [开发环境](DEVELOPMENT_ENVIRONMENT.md)
- [发行验收](RELEASE_CHECKLIST.md)

上述为规划视图，不是第二套权威状态。最新首发评估见 [#222](https://github.com/ccczzzh/CoupleJudge/pull/222)，仍待独立审核；本分支历史规划不覆盖该候选或 main。正式首发范围尚待 Owner 批准。

## 1. 唯一开发计划 / Single planning source

[**BTWN iPhone 原生 App 开发计划（完整正文）**](../docs/product/BTWN_iOS_Development_Plan.md)

本根目录专区是 GitHub 首页导航入口；按 CJ-STD-001，正式规划正文仍保存在现有 `docs/product/`，不另建并行路线图、不移动旧链接、不复制第二份权威任务记录。按下表顺序阅读该计划：

| 阅读顺序 | 正文位置 | 内容 |
|---|---|---|
| 01 产品范围 | §1、§11.1 | iOS 首发范围、微信互通、明确不做 |
| 02 架构与复用 | §2–3、§11.2–3 | SwiftUI、现有 Taro/FastAPI/MySQL、复用资产、技术路线比较 |
| 03 开发前置 | §4 | Mac/Xcode、签名、Apple 账号、地区、环境 |
| 04 账号/API/数据库 | §5、§11.3 | Apple 登录、跨端关联、会话、迁移、G01 再认证 |
| 05 UI、隐私与可靠性 | §6、§11.4 | 原生页面、Keychain、访问权限、网络/并发、APNs、测试 |
| 06 实施顺序及优先级 | §7、§11.5 | IOS-0–9、未来 P0/P1/P2 建议、终止条件 |
| 07 发布与预算 | §8–10、§11.6 | TestFlight、App Store、费用、官方参考、条件性工时 |

## 2. 现有权威项目记录

- [项目中央控制中心](../PROJECT_CONTROL_CENTER.md) · [AGENTS](../AGENTS.md) · [文档总索引](../docs/INDEX.md)
- [主 P0 TODO](../TODOLIST.md) · [延期开发](../DEFERRED_DEVELOPMENT.md) · [最新交接目录](../docs/)
- [全程序范围](../docs/product/BTWN_PROGRAM_SCOPE_POLICY.md) · [微信 V1 发布范围](../docs/product/BTWN_V1_0_RELEASE_SCOPE.md)
- [文件管理规范](../docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) · [安全隐私政策](../docs/security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md)
- [公共可复用资产索引](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/INDEX.md)

## 3. 文档维护规则

- 本目录提供导航及专项执行视图，正文优先更新现有计划，保持旧链接有效。
- 未来 iOS 范围、架构及优先级须获 Owner 明确批准；不把建议直接写入当前 P0 TODO。已授权任务、延后任务及证据按现有权威记录管理。
- 若开始正式开发，按当前 ADGF、AGENTS、CJ-STD-001 完成预检、去重、认领、最小实施及独立验收；未经批准不得启动共享后端、数据库、运行时或发布。
- 本整理不产生技术验收结果，不影响当前微信 V1 NO-GO 或其他任务的授权。

[返回仓库首页](../README.md)
