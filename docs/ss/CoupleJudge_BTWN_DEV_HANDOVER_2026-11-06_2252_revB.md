# CoupleJudge / 之间 · BTWN — 开发交接检查点

**文件版本：** `2026-11-06_2252_revB`  
**检查点时间：** 2026-11-06 22:52 GMT（Europe/London）  
**涵盖阶段：** Step **6.80.62**（爱情银行读取、详情读取与登录状态回归） + Step **6.80.63**（个人反馈保存与单账号生命周期）  
**状态：** 本轮指定的**隔离 Mock + 微信开发者工具运行时**测试目标已完成；**不是**正式后端、真实数据库或双账号端到端验收。  
**范围起点：** 按用户明确要求，本次工作从 **Love Bank Tab 无法正常登录／加载（Mock 返回 404）** 开始计算。此前的会话管理测试、旧版 Handover 和完整应用构建作为**历史基线**，**不计入本次新增成果**。

---

## 0. 交接给下一位开发者／下一段对话：先读这里

1. **不要操作主工程或真实数据。** 本次所有新的业务模拟工作都发生在 `C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\` 中的独立 Node.js Mock `.cjs` 文件里；微信端使用独立导入的 DevTools 测试项目。**未获用户批准，不要 `git add/commit/push/merge`，不要部署、清缓存或修改真实数据库。**
2. 最新已知运行服务：**Feedback Mock，PID `14436`，端口 `127.0.0.1:18765`，参数 `--logout-mode=204 --lovebank-mode=populated`**。PID 只是最后一次用户报告值，不代表未来仍有效；恢复时先查 `/health` 与进程命令行。**当前内存 Mock 的反馈数据在服务重启后会丢失。**
3. 微信开发者工具项目名称：`btwn-lovebank-full-20261106`；已验证非空 Love Bank、三条 Outcome 详情、反馈保存／刷新／退出／重新登录恢复。**不要重新编译以复现现有结果，除非明确需要。**
4. 最新本轮接口自检：Step 6.80.62 下 **7/7 + 15/15 + 14/14 = 36/36**；Step 6.80.63 下 **12/12**；共 **48/48 个已执行的 HTTP 检查点**。**48 不是测试用例套件数或产品全量覆盖率。**
5. 下一阶段建议 **Step 6.80.64**：反馈提交异常／并发、超时后的幂等性，结果修订与反馈版本隔离；然后再做**真正 A/B 双账号隔离**。现有 Fake Token 均映射到**同一个**虚构用户，不能证明双账号安全。
6. 源码中的“`completed`”只表示**已上报结果**，**不能**代替 `review.mutually_confirmed === true`。历史夹具和 Outcome 夹具以双方确认为真进行展示；**没有在本轮模拟真实两方独立确认操作。**

---

## 1. 开发环境和保护边界

### 1.1 原工程、隔离工作树与构建产物

| 对象 | 路径／标识 | 本轮处理原则 |
|---|---|---|
| 原始 Git 工程 | `E:\Code\Unity Hub\Code\CoupleJudge` | 保留原状，不擅自修改／提交 |
| 隔离 Worktree | `E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061` | 本轮以其中源码作**只读 API 契约检查** |
| Worktree 分支 | `test/mysql-constraints-integration-20261030` | 历史上下文；本轮**未重新核验** HEAD／`git status` |
| 前端源码参照 | `frontend\src\services\decision-api.ts`、`frontend\src\pages\decision-outcome\index.tsx`、`frontend\src\pages\love-bank\index.tsx` | 读取契约；未为本轮 Mock 问题改动正式逻辑 |
| 微信 DevTools 项目名 | `btwn-lovebank-full-20261106` | 完整 Love Bank 测试应用 |
| 微信 DevTools 项目目录 | `C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-session-build-QJQtfW\dist` | 已存在测试构建，保留 |
| 本地 API 地址 | `http://127.0.0.1:18765` | 仅 127.0.0.1 Loopback，本地虚构 Mock |
| 历史旧 DevTools 项目 | `btwn-hoc-direct` | 不要混同或覆盖 |

**重要：** 本轮没有重新审计主仓库、工作树的实时磁盘状态；此处“保留／未改动”是**当前操作记录**，不是对用户 PC 当前 Git 状态的重新认证。

### 1.2 本地独立 Mock 文件（总计四个主版本）

均放在用户 Windows 的 `C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\` 目录下。

| 文件名 | 内容 | 本轮状态 |
|---|---|---|
| `btwn-runtime-mock-api.cjs` | 原始 Mock；已补充**空记录** Love Bank GET 三接口 | 原脚本保留，空记录自检通过 |
| `btwn-runtime-mock-api-populated-20261106.cjs` | 三条虚构历史、统计、对应 Decision Detail GET | 创建成功；15/15 自检通过 |
| `btwn-runtime-mock-api-outcome-20261106.cjs` | 在 Populated 基础上增加 Outcome 与 Review 两个 GET | 创建成功；14/14 自检通过 |
| `btwn-runtime-mock-api-feedback-20261106.cjs` | 在 Outcome 基础上增加反馈 POST、进程内存保存和 Review GET 反馈回读 | 创建成功；12/12 自检及微信运行时通过 |

另外保留原始 Mock 的历史备份，如 `btwn-runtime-mock-api.cjs.before-lovebank-20261106.bak`；此前环境中还有其他备份。**不要擅自覆盖或删除。**

**源文件保护证据：** 用户执行生成脚本后报告：

```text
POPULATED_MOCK_CREATED
JAVASCRIPT_SYNTAX_OK
ORIGINAL_MOCK_UNCHANGED

OUTCOME_MOCK_CREATED
JAVASCRIPT_SYNTAX_OK
POPULATED_MOCK_UNCHANGED

FEEDBACK_MOCK_CREATED
JAVASCRIPT_SYNTAX_OK
OUTCOME_MOCK_UNCHANGED
```

这些结果证明**生成当时**的语法检查与输入文件哈希保护成功，并不等于审计未来所有磁盘改动。

---

## 2. Step 6.80.62 — 爱情银行读取与详情生命周期

### 2.1 初始故障

微信 DevTools 的完整 Love Bank 页面曾显示：

`暂时无法读取爱情银行 / Route not implemented in this mock`

现有 Mock 缺失以下三个经过身份认证的 GET 路由：

```text
GET /api/v1/couples/{coupleId}/love-bank
GET /api/v1/couples/{coupleId}/love-bank/history?limit=10
GET /api/v1/couples/{coupleId}/love-bank/insights?days=30
```

**结论：这是隔离 Mock 路由不完整，不应直接视为正式后端或前端缺陷。** 首先在原始 Mock 中补充**空数据**接口，验证了 `summary/history/insights` 正常 200，及无 Token 401、错误情侣 ID 404、注销后 Token 401。

### 2.2 空记录与邀请轮询

- **空记录 HTTP 自检：7/7 PASS**；微信页面正确显示统计 0 次。
- 先前有 `ERR_CONNECTION_REFUSED` 和 `401`，发生于 Mock 停止／重启及旧 Token 切换窗口。未立刻归因于代码缺陷。
- Mock 健康检查：`service = btwn-runtime-mock-68062`、`logoutMode = 204`。
- 随后观察到邀请轮询 **8/8 HTTP 200**，约 **15 秒**间隔（22:04:03–22:05:48）；在稍后切换版本后再次观察到连续 200。
- 多次切换 Mock 后，第一次旧 Token 请求可能返回 401，接着微信自动登录 POST 200，轮询恢复 200；**本轮未发现持续发生的 401／连接拒绝**。此结论限定于观察窗口。

### 2.3 Populated 夹具（虚构历史，非真实情侣信息）

固定虚构情侣 ID：`mock-couple-btwn-68062`；固定虚构用户：`mock-user-btwn-68062`。

| Case ID | 标题 | 最终采纳 | 记录日期 | confirmed_revision | 历史 supporter / supported_partner |
|---|---|---|---|---|---|
| `00000000-0000-4000-8000-000000006901` | 周末散步地点 | A | 2026-11-05 | 2 | B / A |
| `00000000-0000-4000-8000-000000006902` | 一起选择晚餐 | B | 2026-11-03 | 1 | A / B |
| `00000000-0000-4000-8000-000000006903` | 决定周末小旅行 | A | 2026-10-30 | 3 | B / A |

- 总览：`verified_decisions=3`，`partner_a_supported_b=1`，`partner_b_supported_a=2`。
- 最近 30 天：3 次（虚构 insights 文案），上述历史记录的列表顺序与版本对应。
- 微信页面显示 **采用 A 方案 2 次 / 采用 B 方案 1 次**，**已珍藏 3 次**。
- `getDecisionDetail(caseId)` 调用 `GET /api/v1/decisions/{caseId}`，`caseId` 必须是合法 UUID；额外增加三个 Decision Detail GET，让历史标题显示为真实夹具标题，而不是前端默认兜底文字。
- **非空 HTTP 自检：15/15 PASS**：模式、Mock 登录、总览、支持计数、历史、insights、3 条详情、3 标题一致、无 Token 401、错误情侣 ID 404、未知决策 404、注销 204、撤销 Token 401。
- 微信首次展示三条历史且日期、方向、版本、标题均匹配；随后退出登录，爱情银行显示**“当前已退出登录，点击下方按钮后重新登录”**，不再显示私人统计／历史；主动重新登录后统计和历史重新出现。**验证的是可见性，不宣称证明组件内存已完全卸载。**

### 2.4 从历史进入“我们的最终决定”

**发现第二处 Mock 缺口：** 点击「查看这次决定」成功导航，但 Outcome 页面显示 `加载失败：Route not implemented in this mock`。

根据只读源码，`decision-outcome/index.tsx` 的读取顺序：

```text
GET /api/v1/decisions/{caseId}                  (决策详情)
  若 detail.status === 'completed':
GET /api/v1/decisions/{caseId}/outcome          (最终结果)
GET /api/v1/decisions/{caseId}/outcome/reviews  (双方确认汇总)
```

在独立 `btwn-runtime-mock-api-outcome-20261106.cjs` 新增**两个 GET**，不做写入模拟。Outcome / Review 包含 `case_id`、`outcome_revision`（与历史版本一致）、`final_choice`，Review 包含 `my_confirmation='confirmed'`、`confirmation_count=2`、`disputed_count=0`、`mutually_confirmed=true`，并只返回当前虚构用户的 `my_feedback`。

**Outcome HTTP 自检：14/14 PASS**，含三条 Outcome、三条 Review、一致的版本与选择，以及无 Token 401、未知 ID 404、注销与失效 Token 401。

**微信运行时结果：3/3 历史详情可正常打开**：

| 标题 | 页面显示采用 | Outcome 版本 | 确认 |
|---|---|---:|---|
| 周末散步地点 | 采用我的方案（A） | 2 | 2/2，双方共同认可 |
| 一起选择晚餐 | 采用另一半的方案（B） | 1 | 2/2，双方共同认可 |
| 决定周末小旅行 | 采用我的方案（A） | 3 | 2/2，双方共同认可 |

反馈表单**可显示**，但在 Step 6.80.62 阶段**尚未验证写入**（写入测试属于 6.80.63）。

---

## 3. Step 6.80.63 — 个人反馈（单账号）保存与回读

### 3.1 前端合同（只读确认）

```text
POST /api/v1/decisions/{caseId}/outcome/feedback
Content-Type: application/json
Authorization: Bearer <fictional-mock-token>

{
  "satisfaction_score": 5,
  "would_repeat": "yes",
  "resolved": true
}
```

- `satisfaction_score`: 必填 1–5 的整数；非法值应被拒绝。
- `would_repeat`: `yes` / `no` / `maybe` / `null`。
- `resolved`: `true` / `false` / `null`。
- POST 返回 `OutcomeReviewSummary`，其中 `my_feedback` 是**本人**反馈。
- 每名用户对同一决策的**同一结果版本**只能提交一次；不能向另一半公开个人分数。

### 3.2 独立 Feedback Mock 实现方式

**文件：** `btwn-runtime-mock-api-feedback-20261106.cjs`（由 Outcome 版生成，保留原版不覆盖）。

- 在通用 `req.resume()` 丢弃请求体之前专门拦截反馈 POST，读取 JSON；设置约 8 KiB 请求体上限。
- 对已知三条虚构决策的 ID、版本与 `final_choice` 做检查；未知 ID 返回 404。
- 使用进程内 `Map` 保存用户反馈，索引键约定为 **`userId:caseId:outcome_revision`**。
- 评分整数范围错误、意愿／解决状态无效时返回 **422**；重复提交同一版本返回 **409**；正常提交返回 **200**。
- Review GET 根据索引回读 `my_feedback`，并把 `feedback_count` 从 0 切到 1。
- 注销撤销当前 Token，**不删除**进程内已保存反馈；使用新的虚构 Token、同一固定虚构用户重新登录后仍能回读。
- **只模拟单个固定用户**。没有实测真实 A/B 双账号、跨用户反馈隔离、持久化数据库、正式认证或真实微信账户。

### 3.3 HTTP 自检（12/12 PASS）

使用 **第二条**记录「一起选择晚餐」，独立测试 Token，提交：

```json
{"satisfaction_score":4,"would_repeat":"maybe","resolved":true}
```

用户粘贴的自检结果：

```text
PASS: POPULATED_MODE
PASS: MOCK_LOGIN
PASS: INITIAL_FEEDBACK_EMPTY
PASS: FEEDBACK_SAVED
PASS: FEEDBACK_READ_BACK
PASS: DUPLICATE_409
PASS: INVALID_SCORE_422
PASS: INVALID_REPEAT_422
PASS: NO_TOKEN_401
PASS: LOGOUT_204
PASS: REVOKED_TOKEN_401
PASS: RELOGIN_FEEDBACK_RESTORED
FEEDBACK_SELFTEST_PASS
```

上述 HTTP 测试使用独立创建及撤销的 Token，不操作微信 DevTools 中的现有会话。测试服务日志可能将新增路径记作 `[unsupported route]`，这是 `known` 日志路由表未扩展所致；**HTTP 实际响应为判断依据**。注意某些日志中的 `POST 200/409/422` 来自 22:43 的自动自检，而非微信真实点击。

### 3.4 微信 UI 单账号生命周期验收

使用 **第一条**记录「周末散步地点」（Case `...6901`，版本 2；与 HTTP 自检的 `...6902` 相互隔离）：

1. 进入「爱情银行 → 周末散步地点 → 查看这次决定」；显示 2/2 已共同认可。
2. 选择 **5/5 分、愿意（`yes`）、解决了（`true`）**；仅点击一次「保存我的反馈」。
3. 微信页面出现 **「个人反馈已保存」**；显示「**我的反馈已保存（当前版本不能重复提交）**」及 5/5、愿意、是。
4. 点击「刷新结果和确认状态」后，反馈仍显示 5/5、愿意、是；不是仅保存于页面临时显示状态。
5. 从页面正常退出登录后，爱情银行显示未登录入口；私人统计和记录不可见。
6. **用户主动点击「重新登录」**，爱情银行的 3 条历史恢复；重新打开「周末散步地点」，反馈仍显示 **5/5、愿意、是、当前版本不能重复提交**。

**结论：** 单账号、单进程 Mock 环境下，「保存 → GET 回读／刷新 → 退出后不可见 → 主动重新登录后恢复」通过。**不代表跨进程／真实数据库持久化，亦不代表双账号隔离已经通过。**

---

## 4. 验收总表（避免重复计算）

| 范围 | 检查数 | 结果 | 说明 |
|---|---:|---|---|
| 6.80.62 — 空记录 Love Bank HTTP | 7 | **7/7 PASS** | 首次补齐 3 个 Love Bank GET |
| 6.80.62 — 非空历史和详情 HTTP | 15 | **15/15 PASS** | 3 条历史＋3 个决策标题＋权限 |
| 6.80.62 — Outcome / Reviews HTTP | 14 | **14/14 PASS** | 3 组最终选择／双方确认＋权限 |
| 6.80.63 — Feedback HTTP | 12 | **12/12 PASS** | 保存／回读／重复／非法输入／注销／重新登录 |
| **本次 HTTP 检查点合计** | **48** | **48/48 PASS** | 三个阶段的 HTTP 检查不得与旧 15 组会话自动化混算 |
| 6.80.62 — 微信空记录页 | — | **通过** | 0 次显示 |
| 6.80.62 — 微信非空 Love Bank | — | **通过** | 3 条记录，A=2，B=1 |
| 6.80.62 — 微信历史详情 | 3 | **3/3 通过** | 标题、A/B、版本、2/2 确认 |
| 6.80.62 — 退出／登录可见性 | — | **通过（单账号）** | 退出后无可见残留，主动重新登录恢复 |
| 6.80.63 — 微信反馈提交与刷新 | — | **通过（单账号）** | 5/5、yes、true，刷新保留 |
| 6.80.63 — 微信反馈退出／登录 | — | **通过（单账号）** | 退出不可见，主动重新登录仍在 |
| 真正双账号／正式后端／数据库 | — | **未验证** | 禁止推导为已完成 |

### 4.1 证据时间线与截图索引

以下 PNG 文件名来自**本轮 ChatGPT 对话中的用户截图附件**。它们可作为回溯索引，但**不是用户 Windows 项目目录内已经打包的本地证据文件**；请在聊天记录中寻找，或单独导出后归档。

| 时间（约） | 证据说明 | 聊天附件文件名 |
|---|---|---|
| 22:03–22:05 | Console 无新红色错误及轮询检查 | `image(20261106-220311).png`、`image(20261106-220503).png` |
| 22:19 | 非空 3 次统计、A/B 比例、3 条历史记录 | `image(20261106-221906).png`、`image(20261106-221912).png` |
| 22:20 | 退出后爱情银行未登录提示 | `image(20261106-222100).png` |
| 22:22 | 重新登录后非空统计恢复 | `image(20261106-222243).png` |
| 22:24–22:25 | 进入详情后发现 Mock 缺路由 | `image(20261106-222429).png`、`image(20261106-222512).png` |
| 22:33–22:34 | 第一条 Outcome 详情及反馈表单 | `image(20261106-223429).png`、`image(20261106-223434).png` |
| 22:35 | 第二条 Outcome 详情 | `image(20261106-223540).png`、`image(20261106-223546).png` |
| 22:36 | 第三条 Outcome 详情 | `image(20261106-223627).png`、`image(20261106-223632).png` |
| 22:47 | 微信保存 5 分反馈的成功提示 | `image(20261106-224716).png` |
| 22:48 | 刷新后反馈仍在 | `image(20261106-224812).png` |
| 22:48 | 退出未登录，随后回到爱情银行 | `image(20261106-224858).png`、`image(20261106-224905).png`、`image(20261106-224912).png` |
| 22:49–22:50 | 用户明确确认**主动重新登录**，查看 5/5 反馈恢复 | `image(20261106-225020).png`、`image(20261106-225025).png` |

---

## 5. 如何安全恢复／继续测试

### 5.1 首先只读检查当前 Mock 及进程身份

在 **单独** 的 PowerShell 窗口执行（不要在正在运行 Node 服务的控制台输入）：

```powershell
Invoke-RestMethod 'http://127.0.0.1:18765/health' -TimeoutSec 5 |
    Select-Object service,logoutMode,loveBankMode

Get-CimInstance Win32_Process -Filter "Name='node.exe'" |
    Where-Object { $_.CommandLine -like '*btwn-runtime-mock-api*.cjs*' } |
    Select-Object ProcessId,CommandLine | Format-List
```

**期望健康检查：** `service=btwn-runtime-mock-68062`、`logoutMode=204`、`loveBankMode=populated`。**单靠 `/health` 不能判断到底运行 Outcome 版还是 Feedback 版，必须核对命令行脚本名。**

### 5.2 仅在用户明确要求重启时，启动最新 Feedback Mock

> 注意：**重启将丢失该 Mock 进程内存中的所有测试反馈**；原来的 5 分反馈不能跨进程恢复。应在记录证据及告知用户后才进行。不要同时运行两个占用 18765 的实例。

```powershell
$mock = @(Get-ChildItem -LiteralPath (Join-Path $HOME 'Documents\ChatGPT') `
    -Recurse -File -Filter 'btwn-runtime-mock-api-feedback-20261106.cjs' `
    -ErrorAction Stop)
if ($mock.Count -ne 1) { throw 'STOP: Expected exactly one Feedback Mock file' }
& node.exe $mock[0].FullName '--logout-mode=204' '--lovebank-mode=populated'
```

**不要凭历史 PID 直接停止进程**；先核对 `Win32_Process` 身份。换进程后旧虚构 Token 会失效，微信端可能先出现一次 401，随后登录恢复；必须再确认最新会话和请求实际表现。

### 5.3 微信 DevTools

- 进入项目 `btwn-lovebank-full-20261106`；正确的测试 `dist` 目录见 §1.1。
- Love Bank 入口为底部第三个 Tab；历史“查看这次决定”进入 `decision-outcome` 页面。
- 无需默认重新编译、删除 Storage 或清缓存。**不要用清缓存来“修复”私人数据可见性，以免掩盖潜在残留。**
- 反馈 POST 只针对虚构夹具；继续测试时记住：`...6901` 在**当前已运行进程**中已有 5 分反馈，`...6902` 已有 4 分反馈；同一版本再次提交预计 **409**。`...6903` 尚无明确的提交记录。重启后以上进程内数据清零。

---

## 6. 尚未覆盖的风险和验收边界

**必须明确标记为未完成：**

1. **A/B 双账号隔离。** 当前 Mock 登录无论多少 Token 都返回同一个 `mock-user-btwn-68062`，`my_confirmation` 和 `my_feedback` 都按这一个身份模拟；无法证明另一半无法看到本人反馈。
2. **异常网络与重复写风险。** 未覆盖同一账号快速双击、多端竞争、网络超时、响应延迟、客户端取消后服务器最终写入、重试是否幂等；目前只有顺序重复 POST 的 409 自检。
3. **结果修订／版本隔离。** 未模拟真实 `/outcome/revision` 写入或旧版反馈归档；本轮虽用 `userId:caseId:revision` 作为键，但**未验证修订后的正确行为**。
4. **写接口覆盖。** 本次主要写入只有 `/outcome/feedback` 的虚构 POST；`/outcome` 首次提交、`/outcome/confirmation`、`/outcome/revision`、其他需要状态变迁的业务写入未作本轮验收。
5. **真实持久化／授权。** Fake 登录、进程内 Map、没有正式数据库或真实用户；不能推断后台事务、所有权查询、跨情侣访问控制、跨实例一致性。
6. **内部缓存生命周期。** 本轮直接证明未登录界面不再显示私人数据，但并未通过内存探测或工具级状态断言证明所有组件状态均完全卸载。
7. **生产就绪状态。** 以上的成功结论只适用于本地隔离 Mock 与指定微信开发者工具运行环境，**不是上线许可**。

### 6.1 推荐后续顺序：Step 6.80.64

优先级建议：

1. **先固化本次 Handover 及完整性检查**；由用户确认是否需要另存 GitHub 文档。未经确认不提交／推送。
2. 在新的独立 Mock 副本中测试 **延迟 POST／客户端超时／快速重复提交**，明确「一次写入」「已提交反馈回读」和错误提示要求。
3. 再测试 **结果修订后的版本递增、旧评分归档、新版本允许新反馈**，不能直接覆盖已被双方确认的历史结果。
4. 最后设计有**两个不同固定 user_id** 的隔离 Mock，使用不同 Token 测试 A/B 反馈可见性；成功之后再规划真实后端集成环境的验收。

---

## 7. 历史基线（**不计入本次新增**）

为避免误把前次会话工作算作新成果，只简述必要信息：

- 之前已在隔离工作树执行过**前端 session 自动化 15 组 PASS**，包含旧 logout 延迟响应及登录竞态；与本次 HTTP 48 项完全不同。
- 之前已验证过退出登录后 Storage 标志和冷启动的部分场景，以及独立 DevTools 项目和完整 Love Bank 页面构建。其过程与证据属于前次工作，不合并进本次新增统计。
- 以前的 Handover 名称可见于历史上下文：`docs/CoupleJudge_BTWN_DEV_HANDOVER_2026-11-02_SESSION_END.md` 等；**本文件不假定它们在当前机器上已经被重新读取、更新或提交。**

---

## 8. 最终结论与操作禁令

**本次已完成：** Love Bank 空记录／非空统计和历史读取、三条 Outcome 详情读取、单账号反馈保存／刷新回读／退出不可见／主动重新登录恢复。累计 **HTTP 48/48**，微信历史详情 **3/3**，另有对应操作截图证据。

**尚未完成：** 真实两人身份隔离、网络并发及超时幂等、结果修订、正式数据库持久化、上线验收。不可用当前结论替代这些测试。

**最后已知有效环境：** `btwn-runtime-mock-api-feedback-20261106.cjs` 在 `127.0.0.1:18765`，最后上报 PID `14436`；微信 DevTools `btwn-lovebank-full-20261106`。先检查、后操作。

**保护要求：** 无明确授权，不覆盖任何已有文件、不删备份、不改主工程、不动真实数据库、不清除微信 Storage、不做 Git commit/push/merge、不部署；每次只进行一个可回退且可验收的下一步。
