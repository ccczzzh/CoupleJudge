# Apple 开发环境
依据 [#222](https://github.com/ccczzzh/CoupleJudge/pull/222) 与 2026-11-26 原计划：Owner 已确认 MacBook Air、Xcode、iPhone；不重复询问库存。具体芯片、macOS、Xcode、SDK、可用磁盘、真机系统版本尚无本轮核验原件。
实际构建前仅核验缺失或变化项：sw_vers、xcodebuild -version、xcrun --sdk iphoneos --show-sdk-version、df -h /；核验模拟器与真机兼容。命令未执行。
Apple Account/2FA、Team、Bundle ID、签名状态待核验；免费本地测试与付费分发区分。先确认发行主体及地区，不提前购买设备或云 Mac。工作区建议 ~/Developer/CoupleJudge，待确认；独立 ios/ 目录，生成物不入 Git；不提交密钥、证书私钥、真实数据。
[原计划 §4/9](../docs/product/BTWN_iOS_Development_Plan.md) · [Apple Xcode requirements](https://developer.apple.com/xcode/system-requirements/) · [返回专区](README.md)
