# 之间 · BTWN / CoupleJudge — 开发交接记录

**文件名：** `BTWN_Handover_Step_6.80.64_PARTIAL_PASS_2026-11-07.md`  
**交接日期：** 2026-11-07（英国时间）  
**当前步骤：** **Step 6.80.64**  
**当前状态：** **PARTIAL PASS — Mock 层测试通过，前端集成及正式后端验收尚未完成**  
**下次继续的原则：** **继续 Step 6.80.64，不进入下一 Step，不宣称 FULL PASS。**

> 本文件依据本轮对话中用户实际回传的 PowerShell 输出、WeChat 开发者工具观测结果及所展示的 Mock 源码编写。未在本次交接时重新连接用户的 Windows 环境；进程仍在运行与否，需要下次继续时核实。所有测试数据均为独立本地 Mock 的虚构数据。

---

## 1. 项目与任务背景

- 项目：**之间 · BTWN / CoupleJudge**，微信小程序及其后端。
- 本步骤主要检验**个人结果反馈**在网络响应丢失、结果修订和重复提交条件下的正确性。
- 测试强调：同一操作不能意外多次提交；断网/响应丢失后能通过 GET 确认服务端是否已经保存；不同 `outcome_revision` 的反馈必须隔离；重复提交应返回 409 且不能覆盖既有数据。
- 工作约束：**一次只进行一个可回显的操作**；用户运行 PowerShell 或 WeChat DevTools 操作后回传输出，再决定下一步。**不修改原始 Git 工作树、真实 SQLite 数据库，不自动 commit/push/deploy；不索取或打印真实/模拟 Bearer Token。**

### 关键路径及运行环境（来自此前测试记录）

| 对象 | 记录/说明 |
|---|---|
| Windows 环境 | Windows 11 / PowerShell / 微信开发者工具 |
| 原始仓库 | `E:\Code\Unity Hub\Code\CoupleJudge` |
| 既有相关工作树 | `E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061` |
| 本地脚本目录 | `C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\`（此前搜索到的脚本目录；实际以文件搜索结果为准） |
| 18767 Mock | `btwn-runtime-mock-api-feedback-trace-18767-20261106.cjs` |
| 18768 Mock | `btwn-runtime-mock-version-isolation-18768-20261107.cjs` |
| 18767 前端隔离构建 | `btwn-session-build-fault-trace-18767-20261106\dist`（位于上述 ChatGPT 目录下） |
| 微信开发者工具项目 | `btwn-feedback-trace-18767` |
| 原始数据库 | **不得重置、迁移或修改** |

**注意：** 18767 与 18768 的 Mock 状态保存在各自 Node.js 进程内的 `Map` 中，不是持久化数据库。**如果关闭/重启服务器，已保存的虚构反馈会消失**，不能把新进程的空数据当作版本隔离失败。下次先核实进程和数据状态。

---

## 2. 当前结论（一句话）

**Step 6.80.64 尚未完全结束。** 已完成 **18767 HTTP 响应丢失恢复 3/3 PASS**、**18768 同一决策 V1/V2 反馈隔离 PASS**、**重复提交 409 且原反馈未被覆盖 PASS**；但 **微信小程序连接 18768 后的版本切换集成测试、18766 偶发双 POST 根因排查、正式后端的版本隔离集成验收**尚未完成。

### 总体状态表

| 项目 | 当前状态 | 证据及边界 |
|---|---|---|
| 18767 Mock 源码与 Trace ID 日志 | ✅ PASS | 独立文件及运行时 `feedback-trace-received` 日志 |
| 18767 响应丢失后通过 GET 确认反馈 | ✅ **3/3 PASS** | Case 6901 / 6902 / 6903 的真实小程序+Mock 联动测试 |
| 18767 每例前端一次 BEGIN / 一次 ERROR，Mock 记录一次 POST | ✅ 3/3 观测通过 | **只限这三次运行**，不代表已解决全部双 POST 情况 |
| 18768 Mock 创建、语法检查 | ✅ PASS | `NODE_SYNTAX_CHECK_PASS` |
| 18768 健康检查 | ✅ PASS | `VERSION_MOCK_18768_HEALTH_PASS` |
| 18768 无授权切换版本 | ✅ PASS | HTTP 401 / `REVISION_AUTH_GUARD_PASS` |
| 18768 V1 首次反馈 | ✅ PASS | 2/5、`no`、`False`，GET 确认 |
| 18768 V1→V2 隔离 | ✅ PASS | V2 `feedback_count=0`、`my_feedback=null` |
| 18768 V2 独立提交 | ✅ PASS | 5/5、`yes`、`True`，GET 确认 |
| 18768 V2→V1 历史反馈保留 | ✅ PASS | V1 旧反馈仍为 2/5、`no`、`False` |
| 18768 V1 重复提交 | ✅ PASS | HTTP 409，反馈数量仍 1，原数据未被覆盖 |
| **微信小程序前端连接 18768 进行版本切换** | ⏳ **未做** | 现有前端隔离构建针对 18767，不可视为已测试 18768 |
| **18766 偶发双 POST 根因定位及修复回归** | ⏳ **未完成** | 曾观测到一次前端提交对应两条服务端 POST；18767 三轮未复现 |
| **正式后端版本隔离集成验收** | ⏳ **未做** | Mock 不能代替正式业务实现和数据库约束 |

---

## 3. 已完成：18767 响应丢失与 Trace ID 联动测试

### 环境

- 服务地址：`http://127.0.0.1:18767`
- 最后记录的服务 PID：`1804`（**下次必须重新核实**）。
- 启动参数：
  ```powershell
  node <18767的Mock源文件> --logout-mode=204 --lovebank-mode=populated --feedback-fault=drop-ack-after-save
  ```
- 机制：POST 将虚构反馈写入 `feedbackByVersion` 后，故意 `res.destroy()`，模拟**服务端已保存、客户端未收到确认**。
- 微信开发者工具前端：隔离构建 `btwn-feedback-trace-18767`，前端日志 `BTWN_TRACE_SEND_BEGIN`、`BTWN_TRACE_SEND_ERROR`，Mock 日志 `feedback-trace-received`、`feedback-committed-response-aborted`。

### 三轮实测

| Case | 结果版本 | 首次提交反馈 | 前端观测 | 服务端观测 | 结论 |
|---|---:|---|---|---|---|
| `00000000-0000-4000-8000-000000006901` 周末散步地点 | 2 | 4/5, `maybe`, `False` | 一次 BEGIN + 一次 ERROR；随后页面显示已保存 | 一次 POST，销毁响应，后续 GET 200 | PASS |
| `00000000-0000-4000-8000-000000006902` 一起选择晚餐 | 1 | 3/5, `no`, `True` | 一次 BEGIN + 一次 ERROR；随后页面显示已保存 | 一次 POST，销毁响应，后续 GET 200 | PASS |
| `00000000-0000-4000-8000-000000006903` 决定周末小旅行 | 3 | 5/5, `yes`, `True` | 一次 BEGIN + 一次 ERROR；随后页面显示已保存 | 一次 POST，销毁响应，后续 GET 200 | PASS |

三轮均通过 **GET 恢复读取已保存反馈**，页面没有因 HTTP 响应丢失而再次发送可观察到的第二条 POST。Trace ID 分别为：

- 6901：`btwn-feedback-1794047096106-1`
- 6902：`btwn-feedback-1794047706571-2`
- 6903：`btwn-feedback-1794048365103-3`

**限制：** 这些是三个不同的 Case，**不能用于证明同一 Case 的不同结果版本隔离**；因此额外创建了 18768 独立 Mock。

### 仍存在的双 POST 线索

此前在 **18766** 的故障模拟中，曾出现**前端一次 `BTWN_TRACE_SEND_BEGIN`，服务端却接到两次 POST**，第二次因反馈已存在而返回 409；确切发生层次和诱因尚未查明。不能因 18767 三轮不复现就宣称修复。

---

## 4. 已完成：18768 版本隔离 Mock 与验收

### 4.1 创建与保护

- 18768 采用**从 18767 复制而来的新文件**，不修改 18767 原件。
- 文件名：`btwn-runtime-mock-version-isolation-18768-20261107.cjs`。
- 独立监听：`127.0.0.1:18768`；最后记录 PID `33052`（下次需核实）。
- 启动参数：
  ```powershell
  node <18768的Mock源文件> --logout-mode=204 --lovebank-mode=populated --feedback-fault=none
  ```
- 18768 在内存中维护 `versionIsolationRevision`，默认 `1`；对于 **Case 6902**，POST 和 GET 使用相同的当前修订值。
- 新增**仅用于本地测试**的版本切换控制路由（不是正式产品 API）：
  - `POST /__btwn_test/revision/1`
  - `POST /__btwn_test/revision/2`
- 控制路由放在现有模拟会话认证之后；未携带 Token 请求 `.../revision/2` 返回 `401`。
- 健康检查实际输出：
  ```text
  PORT=18768
  MOCK=True
  LOVE_BANK_MODE=populated
  FEEDBACK_FAULT_MODE=none
  VERSION_MOCK_18768_HEALTH_PASS
  ```

**注意：** `auth guard` 的现有设计只是本地 Mock 的模拟认证；不可用于真实部署，版本切换接口也绝不可进入正式后端。

### 4.2 实际验收顺序及证据

使用同一个虚构用户/会话，同一条决策：

`case_id = 00000000-0000-4000-8000-000000006902`

1. **V1 空状态：PASS**
   ```text
   MOCK_SESSION_CREATED
   OUTCOME_REVISION=1
   FEEDBACK_COUNT=0
   MY_FEEDBACK_NULL=True
   VERSION_V1_BASELINE_PASS
   ```
2. **V1 保存：PASS**。首次 POST 遇到 Windows PowerShell `Invoke-WebRequest` 的 HTML 解析安全提示；用户选择 `N`，但随后 GET **证实已写入**。**不能因为命令取消解析就重发 POST。**
   ```text
   OUTCOME_REVISION=1
   FEEDBACK_COUNT=1
   MY_FEEDBACK_NULL=False
   SATISFACTION=2
   WOULD_REPEAT=no
   RESOLVED=False
   ```
3. **切换到 V2，旧反馈不泄漏：PASS**
   ```text
   V1_FEEDBACK_CONFIRMED
   PREVIOUS_REVISION=1
   NEW_REVISION=2
   CURRENT_REVISION=2
   FEEDBACK_COUNT=0
   MY_FEEDBACK_NULL=True
   V1_TO_V2_FEEDBACK_ISOLATION_PASS
   ```
4. **V2 独立保存：PASS**
   ```text
   V2_EMPTY_STATE_CONFIRMED
   POST_OUTCOME_REVISION=2
   CURRENT_REVISION=2
   FEEDBACK_COUNT=1
   SATISFACTION=5
   WOULD_REPEAT=yes
   RESOLVED=True
   VERSION_V2_INDEPENDENT_FEEDBACK_PASS
   ```
5. **切回 V1，历史数据未覆盖：PASS**
   ```text
   V2_FEEDBACK_CONFIRMED
   PREVIOUS_REVISION=2
   NEW_REVISION=1
   CURRENT_REVISION=1
   FEEDBACK_COUNT=1
   SATISFACTION=2
   WOULD_REPEAT=no
   RESOLVED=False
   V1_HISTORICAL_FEEDBACK_PRESERVED_PASS
   ```
6. **V1 重复提交返回 409，原数据不覆盖：PASS**
   ```text
   ORIGINAL_V1_FEEDBACK_CONFIRMED
   DUPLICATE_POST_STATUS=409
   CURRENT_REVISION=1
   FEEDBACK_COUNT=1
   SATISFACTION=2
   WOULD_REPEAT=no
   RESOLVED=False
   DUPLICATE_409_PROTECTION_PASS
   ORIGINAL_FEEDBACK_UNCHANGED_PASS
   ```

**最后已知的 18768 内存状态：** Case 6902 当前为 **V1**，其中 V1=`2/no/False`，V2=`5/yes/True` 均曾通过 GET 独立证实；两版本的数据只有在对应 revision 生效时作为 `my_feedback` 返回。若进程重新启动，此状态会丢失。

### 4.3 18768 Mock 的源码特点/边界

- `feedbackByVersion = new Map()`。
- 存储键形如 `${userId}:${caseId}:${revision}`。
- 已保存反馈时同版本重复 POST：`409 Feedback already submitted for this outcome revision`。
- `GET .../outcome/reviews` 使用 `record.confirmed_revision` 查询 `my_feedback` 和 `feedback_count`。
- 当前 18768 只允许测试 Case 6902 在 **V1 ↔ V2** 切换；不是通用 V1→V2→V3 修订系统。
- 这验证的是**本地 Mock 行为**，不是正式后端数据库隔离、授权或前端缓存刷新。

---

## 5. 未完成事项及验收目标

### A. 微信小程序前端连接 18768（**首要下一步**）

**尚未进行。** 当前已验收的前端 Trace 构建连接 **18767**，不能将 18768 的 PowerShell API 测试冒充小程序端集成测试。

应单独制作一个**隔离的测试构建副本**指向 `http://127.0.0.1:18768`，不得直接覆盖已用过的 18767 构建，也不得编辑原始工作树。

测试建议（一次一个动作，持续记录 DevTools Network + Console + 18768 日志）：

1. **只读确认环境**：18767 / 18768 端口、PID、Mock 健康状态、Case 6902 当前版本和反馈；确认不泄漏 Token。
2. **独立复制前端 Trace 构建源码/配置**，仅在副本中改 API 端口到 18768，编译并验证产物中仅有目标测试端口；先不要操作真实仓库。
3. 导入微信开发者工具为一个**新项目名**，不要覆盖 `btwn-feedback-trace-18767`。
4. 打开 Case 6902 的结果/反馈页面；当前 18768 V1 若未重启，应展示 V1 反馈 `2/no/False`，不得显示 V2 内容。
5. 通过认证的 Mock 测试接口切换 V2；**重新进入/刷新结果和反馈页面**，应展示 V2 `5/yes/True`，不能沿用 V1 缓存。
6. 切回 V1，重新进入页面；应恢复显示 `2/no/False`。
7. 观察是否发生不应有的 POST、跨 revision 显示、旧请求晚到覆盖新状态等。对于已经保存反馈的两个版本，前端应禁止误重复提交。必要时设计额外的独立空版本/新 Case 测试，不要破坏当前两份反馈。

**验收目标：** 前端每次显示的 `outcome_revision`、`my_feedback`、提交可用性与 Mock 的 GET 数据一致；切换版本无陈旧缓存串用。

### B. 偶发双 POST 根因排查与回归（**未完成**）

- 重现条件最初在 **18766** 出现：一份前端 trace 对应两条服务端 POST，第二次返回 409；目前**原因未证明**。
- 18767 的 Trace ID + `remotePort` 日志用于区分提交来源，但 3 次未复现不能关闭问题。
- 后续应保存**每条 POST 的 traceId、接收时间、连接特征、前端调用日志及网络面板对应关系**，排查前端触发重复、网络层透明重发或其他原因；勿未经证据直接归因。
- 最终做可复现的回归验证，确保用户一次操作不会导致意外重复副作用；若重复已不可避免，需依靠服务端幂等/冲突保护，并确保前端对 409 和响应丢失的状态恢复正确。

### C. 正式后端版本隔离集成验收（**未完成**）

- 在**隔离测试数据库/环境**中核实真实 `outcome_revision` 的业务修订路径、反馈唯一约束、用户授权边界和版本切换后的 GET 响应。
- 至少验收：V1 保存 → 合法修订到 V2 → V2 无 V1 `my_feedback` → V2 独立保存 → V1 历史记录不被覆盖/串用 → 同版本重复提交 409 或正式 API 约定的等效响应；真实 schema 的要求须依据代码确定。
- **不要对已有 SQLite 开发数据做清库、重置、无备份迁移或直接改数据。** 也不要将 Mock 专用 `/__btwn_test/revision/*` 路由移植到生产 API。

### D. 其他尚未扩大的边界（记录，不代表本 Step 自动扩展范围）

- 18768 仅 Mock 内存 + 单虚构用户，未验证跨用户/跨情侣的实际访问控制；真实后端应单独覆盖。
- 18768 的重复提交 409 测试完成的是 **V1**，并未对 V2 另做一次独立重复提交测试；可以视实际验收规范决定是否补测。
- Node 进程退出后 Map 清空；需要时在独立测试环境重新建立基线。

---

## 6. 下一次对话应该从哪里开始（明确操作顺序）

**下次给助手的直接任务：**

> 继续 `Step 6.80.64`。18767 响应丢失 3/3 PASS；18768 V1/V2 Mock 版本隔离及 V1 重复提交 409 PASS。还没做微信小程序连接 18768 的前端版本切换测试，也没查明 18766 偶发双 POST 根因或验收真实后端。请**一次只给我一步操作**；先只读核实 18767/18768 服务、18768 Case 6902 当前数据，再规划**新的隔离前端构建**指向 18768。不要改原仓库/SQLite，也不要让用户贴 Token。

**建议下一条命令应做的事：** 使用普通 PowerShell 对 `127.0.0.1:18767/health` 与 `127.0.0.1:18768/health` 做只读检查，并查看 18768 端口监听进程；**不立即重新运行创建脚本、启动第二实例、重置状态、切换版本或重发反馈 POST**。确认状态后，再给下一条独立操作。

**如 18768 已停止：** 先告知用户历史 Mock 内存状态已丢失，再决定是否重新启动并重新建立测试基线；不可假定原 V1/V2 反馈仍在。

**如已在 18768 创建过 Mock 模拟登录 Token：** 仅存在当时的 PowerShell 会话变量 `$global:BtwnVersionMockToken18768`；如果关闭了该 PowerShell 窗口，重新进行模拟登录即可，**无需提供 Token 明文**。

**关于 Windows PowerShell 的一个已发生坑：** Windows PowerShell 5.x 的 `Invoke-WebRequest` 有时弹出 HTML 解析安全提示，用户选 `N` 不代表请求没到服务器。对于状态修改 POST，**遇错先 GET 核实，严禁盲目重发**。用 `Invoke-RestMethod` 解析 JSON，或在明确需要 `Invoke-WebRequest` 时加 `-UseBasicParsing`；任何脚本都需限制对已知 localhost Mock 服务的访问。

---

## 7. Step 完成标准（最终关闭条件）

只有在以下事项得到对应证据、并明确记录例外或已解决问题后，才将 `Step 6.80.64` 标记为 **FULL PASS**：

- [x] 18767 HTTP 响应丢失恢复 3/3
- [x] 18767 对应 Trace ID 的请求轨迹记录
- [x] 18768 Mock V1→V2→V1 版本隔离及历史保留
- [x] 18768 Mock V1 重复提交 409、不覆盖原反馈
- [ ] 微信小程序前端连 18768 的结果版本切换/缓存一致性验证
- [ ] 18766 偶发双 POST 根因调查、处理及相应回归结论
- [ ] 正式后端在隔离测试环境下的结果版本反馈集成验收
- [ ] 汇总证据、检查未解决风险、明确做出 Step 6.80.64 FULL PASS 或保留问题的结论

**禁止把“Mock 通过”直接等同于“真实产品完全通过”。**

---

## 8. 避免误操作的交接提醒

1. **不要**关闭正在运行的 18767、18768 服务器，除非明确决定重建测试场景；原有 Mock 反馈只保存在进程内存中。
2. **不要**把 18768 测试专用 revision 路由部署到正式后端或暴露到外网。
3. **不要**为了解决测试问题重置原仓库、清除真实 SQLite、自动提交 Git 或推送代码。
4. **不要**把 18766 的双 POST 问题说成已经解决；也不要将三次 18767 未复现解释为根因被证明。
5. **不要**在 POST 出错、响应丢失或 PowerShell 提示后立刻重发；先用带身份认证的 GET 检查保存状态。
6. **不要**打印、截图或要求用户粘贴 Bearer Token。
7. **坚持一次一步、保留可核验输出**，尤其注意连接的是 18767 还是 18768。

---

**最后进度标记：** `Step 6.80.64 — PARTIAL PASS / MOCK TESTS PASS / FRONTEND INTEGRATION + DOUBLE-POST ROOT CAUSE + REAL BACKEND PENDING`
