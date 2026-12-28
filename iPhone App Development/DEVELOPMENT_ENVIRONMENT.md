# Apple 开发环境

2026-12-28 核对结果 · **设备已确认，构建兼容性待验证**。来源见[原计划 §4 和 §11](../docs/product/BTWN_iOS_Development_Plan.md)。当前执行环境为 Linux，未找到 xcodebuild 或 swift，无法代表 Owner 的 Mac。

| 项目 | 已有记录 | 构建前只补缺失项 |
|---|---|---|
| MacBook Air | Owner 已确认 | 芯片架构、macOS、剩余空间 |
| Xcode | Owner 已确认安装 | 活动开发目录、版本、iOS SDK、可用模拟器 |
| iPhone | Owner 已确认 | iOS 版本、Xcode 能否识别、签名与安装结果 |
| 分发 | 未验证 | 仅真机阶段核对 Team 和签名。模拟器无需商店分发 |

## 本地只读核对

先查已有记录。Mac 上缺项可分别通过 `uname -m`、`sw_vers -productVersion`、`df -h /`、`xcode-select -p`、`xcodebuild -version`、`xcrun --sdk iphoneos --show-sdk-version` 和 `xcrun simctl list runtimes available` 核对。真机在 Xcode 的 Devices and Simulators 中确认。只回填版本及结果，避免记录序列号、账户、UDID 和签名材料。

原型建议最低 iOS 17。先在模拟器运行合成流程，再分别登记真机安装和前后台表现。未执行的检查保持待验证。无需预购设备或云 Mac。

[专项清单](TODOLIST.md) · [专区](README.md)
