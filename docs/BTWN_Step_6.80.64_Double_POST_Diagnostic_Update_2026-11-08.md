# 之间 · BTWN / CoupleJudge — Step 6.80.64 双 POST 调查增补记录

**日期：** 2026-11-08（英国时间，日志为 UTC）  
**状态：** **PARTIAL PASS**，不得标记为 FULL PASS  
**适用范围：** 18769 独立本地 Mock、微信开发者工具原生请求对照、Git 主分支只读测试。  
**关联记录：** `BTWN_Step_6.80.64_Handover_2026-11-08.md`（前半日交接）  
**证据来源：** 用户在本次对话中直接提供的 Console 截图、PowerShell Mock 输出、健康检查及 FastAPI 测试输出。该文件为测试结论整理，不表示做过额外实验。

## 1. 实验核心结论

- **曾真实观测到一次前端逻辑提交对应两次服务端 HTTP POST**，两个请求共用同一 Trace ID；第二次返回 HTTP 409，已保存反馈未被覆盖。
- **该现象并非每次响应中断都出现。** 本轮新做的 3.18.0 两次断开响应对照，以及 3.17.6 一次对照，均只观测到 1 次 POST。
- **正常 HTTP 响应下，3.18.0 和 3.17.6 各一次原生 `wx.request()` 均仅对应一条服务端 POST。**
- 使用系统代理和「不使用任何代理」直连各有过单次提交无重复的现象，**不能将双 POST 归咎于代理**。
- 3.18.0 已观察到既有双 POST 又有单次 POST，**不能声称 3.18.0 必然自动重试**；不同基础库版本、代理选项不是经证明的独立根因。
- 业务防护已验证：重复 POST 不覆盖已保存反馈；客户端收到 409 或网络错误后可 GET 查询已保存状态，并避免盲目重复提交。**底层透明重发触发机制尚未定位。**

## 2. 测试环境

- 微信开发者工具 Stable `2.02.2608080`，Windows 模拟器；调试基础库测试 `3.18.0`、`3.17.6`。
- 独立脚本：`C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-runtime-mock-double-post-18769-20261107.cjs`。
- 本地接口：`http://127.0.0.1:18769`；虚构数据只保存在 Node 进程内存 Map 中。不是实际业务数据库。
- 本轮正常响应模式进程：PID `26548`，启动参数包含 `--feedback-fault=none`；已由用户停止。
- 本轮响应中断模式进程：PID `26120`，启动参数包含 `--feedback-fault=drop-ack-after-save`；截至 18:22 最新截图时没有证据表明其停止。不要假定以后仍运行。
- 本轮最后的微信基础库 `3.18.0`、微信开发者工具代理选项恢复为原来的「使用系统代理」。
- 当前微信调试隔离构建的常规应用请求曾仍指向已停止的 18768 Mock，导致自动登录连接拒绝；**本次诊断从 Console 使用明确的 18769 URL 并独立登录、GET/POST，不应混淆常规 UI 登录状态。**

## 3. 受控对照证据矩阵

| 日期/时间 (UTC) | 模式 / 基础库 / 代理 | Case | Trace ID（必要时简写） | 服务端 POST 数量 | 客户端结果 | 记录与限制 |
|---|---|---|---|---:|---|---|
| 10:37:41 | 断开 / Taro 前端 / 3.18.0 | 6901 V2 | `btwn-feedback-1794134261570-1` | **2**（ID 54、55） | HTTP 409 | 相同 Trace ID；连接端口 2226/2229；第一条保存，第二条 409 |
| 10:48:24 | 断开 / PowerShell | 6903 V3 | `btwn-ps-control-88210ccf1a744c2a9d75511cf4925c12` | **1**（ID 106） | NO_HTTP_RESPONSE | GET 证实已保存 |
| 10:57:11 | 断开 / 原生 wx / 3.18.0 | 6902 V1 | `btwn-native-6902-1794135431342` | **2**（ID 145、146） | HTTP 409 | 相同 Trace ID；连接端口 8096/8099；第一条保存、第二条 409 |
| 17:19:29 | 正常 / 原生 wx / 3.18.0 / 系统代理 | 6902 V1 | `btwn-normal-6902-1794158369627` | **1**（ID 4） | HTTP 200 | 正常返回，Mock PID 26548 |
| 17:41:21 | 正常 / 原生 wx / 3.17.6 / 系统代理 | 6901 V2 | `btwn-3176-normal-6901-1794159681378` | **1**（ID 6） | HTTP 200 | 正常返回，Mock PID 26548 |
| 17:51:52 | 断开 / 原生 wx / 3.17.6 / 系统代理 | 6901 V2 | `btwn-3176-fault-6901-1794160312750` | **1**（ID 4） | ERR_EMPTY_RESPONSE | Mock PID 26120；GET 确认 4 / maybe / false |
| 18:02:15 | 断开 / 原生 wx / 3.18.0 / 系统代理 | 6902 V1 | `btwn-3180-fault-6902-1794160935516` | **1**（ID 7） | ERR_EMPTY_RESPONSE | Mock PID 26120；GET 确认 4 / maybe / false |
| 18:14:54 | 断开 / 原生 wx / 3.18.0 / **直连，无代理** | 6903 V3 | `btwn-direct-3180-fault-6903-1794161694870` | **1**（ID 11） | ERR_EMPTY_RESPONSE | Mock PID 26120；GET 确认 4 / maybe / false |

**注意：** 以上是不同时间、不同模拟进程及不同 Case 的观测。缺乏随机化、多轮统计和底层网络抓包，不能从出现频次推导「版本差异」或「代理导致自动重试」。断开响应由 `res.destroy()` 人为触发，不能直接等同于所有真实生产网络故障。

## 4. 最新直连实验的最终确认

模拟器基础库 `3.18.0`，代理关闭，Case `00000000-0000-4000-8000-000000006903`、V3：

```text
DIRECT_STATUS 200
DIRECT_PORT 18769
DIRECT_FAULT_MODE drop-ack-after-save
DIRECT_MOCK true
DIRECT_BASELINE_STATUS 200
DIRECT_BASELINE_REVISION 3
DIRECT_BASELINE_COUNT 0
DIRECT_BASELINE_EMPTY true
```

单次原生 `wx.request` POST 遇到 `ERR_EMPTY_RESPONSE`，服务端日志记录：

```text
2026-11-08T18:14:54.874Z  id=11  event=feedback-trace-received
traceId=btwn-direct-3180-fault-6903-1794161694870
2026-11-08T18:14:54.874Z  id=11  event=feedback-committed-response-aborted
httpResponseSent=false
```

用户在 **18:22 的微信 Console 截图**中进一步证实只读 GET 返回：

```text
FINAL_STATUS 200
FINAL_REVISION 3
FINAL_COUNT 1
FINAL_SCORE 4
FINAL_REPEAT maybe
FINAL_RESOLVED false
```

**结论：本次数据已保存，客户端网络失败不代表持久化失败；没有看到第二条相同 Trace ID 的服务端 POST。**

## 5. 真实后端与源码状态（沿用前半日已验证证据）

- FastAPI 隔离后端已有测试 **27/27 OK**：个人反馈 12、修订 10、并发 1、HTTP 安全 4。
- 隔离内存 SQLite 专项测试：`V1_ARCHIVE_A=2 B=5`、`V2_CURRENT_A=4 B=3`、`V2_FEEDBACK_COUNT=2`、`DUPLICATE_STATUS=409`、`REAL_BACKEND_VERSION_ISOLATION_PASS`。
- 真实后端有当前版本 GET `/outcome/reviews`，旧版本评价进入 `OutcomeReviewArchive`；**尚未找到按历史版本公开 GET 反馈的接口**。如产品需要显示历史反馈，单独设计该功能；不能把数据库级回查冒充页面/API 历史读取。
- Taro 前端已在之前的 409 模拟测试中实际显示「我的反馈已保存（当前版本不能重复提交）」并回显分数；失败后先 GET 的保护逻辑已观察到有效。
- Git 仓库 `E:\Code\Unity Hub\Code\CoupleJudge` 最新一次回传的只读检查显示 `main`、`git status --porcelain=v1` 无输出。本轮没有要求在仓库内写文件；**不能凭本记录声称已经 commit、push、部署**。

## 6. 后续处置与完成标准

1. **保留状态为 PARTIAL PASS**：业务防护有效，但底层偶发双 POST 根因未证明；可按最初交接的验收标准决定是否允许以「安全防护已验证、底层风险留档」关闭本 Step。不得直接称 FULL PASS。
2. 优先追求低风险的验证和设计：必要时对比真机请求与开发者工具；收集端到端 Trace ID、服务端连接信息、网络代理路径的证据；关注事件真正来自哪一层。不要凭少量观测把责任归给特定基础库版本。
3. 若决定正式修复：在业务写入请求采用可靠的服务端幂等/重复提交保护，保留「未知提交结果时只读 GET 核实」机制，对 409 的 UX 文案做有针对性的优化。变更须在隔离分支/环境内测试，不触碰真实数据库。
4. 继续遵守**一次一个步骤**：在用户返回当前操作结果之前，不安排下一项写入请求；不索取 Token、不盲目重发 POST。
5. **当前 Mock 仍可能运行**：结束实验前可先保存原始日志；停止进程会清空内存 Map，但不会影响已提供的截图或本记录。任何新进程必须重新建立登录/空反馈基线。

**最终结论（2026-11-08）：** 双 POST **可复现但非必然**；当前模拟环境中的服务端去重/拒绝覆盖及客户端 GET 恢复行为已通过对应测试；版本/代理差异证据不支持明确根因；**Step 6.80.64 — PARTIAL PASS**。
