# BTWN 双平台真机验收记录 — 2026-11-27

来源：用户在当前 ChatGPT 对话中明确报告实际操作结果；本报告为验收后补录，审核者未独立重做真机操作。

| 检查项 | iPhone | Android |
|---|---|---|
| 小程序正常启动，无白屏 | PASS | PASS |
| 微信登录成功 | PASS | PASS |
| 情侣关系正常读取 | PASS | PASS |
| 首页及四个底部导航正常 | PASS | PASS |
| Quick Decision 正常提交及生成结果 | PASS | PASS |
| Structured Decision 正常提交及生成结果 | PASS | PASS |
| 正向条件提醒正确显示 | PASS | PASS |
| 冲突条件提醒正确显示 | PASS | PASS |
| 我的／另一半的方案显示正确 | PASS | PASS |
| 历史决策记录正常读取 | PASS | PASS |
| 退出重新进入后结果不变 | PASS | PASS |
| 页面无明显文字溢出或布局异常 | PASS | PASS |
| 按钮点击及页面滚动正常 | PASS | PASS |
| 无阻塞性运行错误 | PASS | PASS |

合计：iPhone 14/14，Android 14/14，总计 28/28 PASS（用户实测报告）。

构建候选目录：frontend/dist/runtime-fix-zg69xV。体验版版本号、真机验收当时源码/产物 SHA256、两端包映射：UNVERIFIED。开发者工具日志提及此目录，只能证明目录使用线索；不能证明两台手机使用相同字节。当前 manifest 是验收后补录，不追认历史版本一致。此前明确由 Codex 实测的隔离模拟器目录为 runtime-fix-sDkebB；zg69xV 的3.18.1模拟器结果来自用户及昨日交接记录。

未重建、未改动产物、未访问数据库。功能验收 PASS 不关闭 B4 安全整合、G02/F5C2 或 V1_NO_GO。
