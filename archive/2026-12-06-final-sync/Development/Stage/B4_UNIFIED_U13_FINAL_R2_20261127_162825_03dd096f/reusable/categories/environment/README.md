# 启动器与环境预检

PowerShell、开发环境检查、启动与安全路径。

**状态：** reference 为历史项目原始实现，尚未单独通用化。candidate 为隔离候选/未完成或未独立验收的实验；tools 为未来经过独立验收的通用工具。不得将 reference/candidate 当成生产批准。

## 原始参考文件（CoupleJudge）

- [backend/start-dev.ps1](reference/CoupleJudge/backend/start-dev.ps1) — MAIN reference
- [backend/start-local-persistent.ps1](reference/CoupleJudge/backend/start-local-persistent.ps1) — MAIN reference

## 候选资产

[候选收录清单](../../sources/CoupleJudge/stage/README.md)（本机收集脚本成功上传后出现；未上传前不计为已收录）。

## 新工具收录

按 [收录规范](../../CONTRIBUTING.md) 使用 `tools/<tool-name>/<version>/`，维护本分类索引与根 [INDEX](../../INDEX.md)。

## 双设备局域网诊断（2026-11-26）

- [R3 验收及脱敏 PowerShell 参考](../../categories/environment/candidate/CoupleJudge/B4_9B6D_LAN_R3/VALIDATION.md)：两台手机真实微信 HTTP GET PASS，清理通过；参数化参考尚未独立验收。
- [微信 wx.request 诊断项目](../../categories/testing/candidate/CoupleJudge/B4_9B6D_WX_PROBE/README.md)：无身份或私密数据；HTTPS、真实登录和生产仍未验收。

- [2026-11-26 显式构建模式及 Runtime 预检](candidate/CoupleJudge/20261126_PARSER_RUNTIME/BUILD_AND_RUNTIME_PREFLIGHT.md) — candidate。
- [Windows 只读服务预检脚本及说明](candidate/CoupleJudge/20261126_PARSER_RUNTIME/NETWORK_DIAGNOSTIC_README.md) — candidate，包装版未独立测试。

## B4_UNIFIED_20261127

- [Candidate assets and historical reference runners](candidate/CoupleJudge/B4_UNIFIED_20261127/README.md) — no production or independent-tool approval.
