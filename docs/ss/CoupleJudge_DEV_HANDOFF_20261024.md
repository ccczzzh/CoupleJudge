# 之间 · BTWN — 开发交接 / DEV HANDOFF

**快照：2026-10-24（英国时间）**  
**产品品牌：之间 · BTWN｜中文 Slogan：让理解比输赢更重要**  
**仓库：`ccczzzh/CoupleJudge`（private；内部旧名不改）**  
**本地根目录：`E:\Code\Unity Hub\Code\CoupleJudge`**  
**今天最后完成：Step 6.80.38（旧 Token 撤销 API 隔离测试 3/3）**  
**下一步：Step 6.80.39（运行预期 198 项的完整后端回归）**  
**最近一次完整后端测试：195/195 OK（47.662 秒）＋随后新增退出撤销测试 3/3 OK（0.142 秒）。尚无 198/198 全量成功证据。**  
**运行阶段：双设备开发预览；尚未公开发布。GitHub Commit/Push 状态未核实。**

## A. 30 秒接手结论

「之间 · BTWN」核心微信双人决策链路已能使用：真实登录与情侣绑定 → 发起/接收邀请 → 各自独立提出方案与理由 → 一次性保存普通或高级条件随机建议，疑似安全风险优先分流 → 一人提出最终选择 → 另一半独立确认/异议 → 修订与重新确认 → 爱情银行与个人私密反馈。

**不要倒退到旧任务：**安全独立 UI、全局前台邀请弹窗、快速/高级条件、随机条件警示、Logo 28.8KB、双设备读取同一推荐、A/B 归属核对均已完成。2026-10-24 又完成推荐与最终决定文案、自主选项确认弹窗、紧凑倒序历史列表、真实确认状态、创建时间和隔离登录安全测试。继续开发应优先**安全与可靠性验证**，不是重复设计已通过的页面。

**绝对不要混淆：**「谁创建决策」≠ A 方；`completed` ≠ `mutually_confirmed=true`；旧 Token 401 的隔离 API 测试通过 ≠ 198 项全部已跑；JS mock 弹窗测试通过 ≠ 双人微信实际修订弹窗验收。

## B. 验收日志（可引用的具体证据）

| Step | 功能/行为 | 实际完成程度 |
|---|---|---|
| 6.80.16–18 | 爱情银行 Android+iPhone 2 次：A0/B2；首页与「我的」入口；会话退出/重登 UI | 真机与开发工具通过 |
| 6.80.19–21 | 安全推荐分流 UI、全局邀请弹窗、服务端安全结果拦截 | 场景截图、双用户操作、当时后台专项及完整回归 |
| 6.80.22–25 | 高级预算/时间/必要条件输入与仍随机+提醒，快速填写默认简洁，推荐隐藏权重明细 | 双端/Android 真机与后台测试 |
| 6.80.26 | 快速无高级条件 A/B 提案、保存一次推荐，双方读取相同 A | 双设备通过 |
| 6.80.27 | SQLite 只读比较：发起者是 Partner B；推荐 A 方案文字等于库中 `option_a` | 只读 PowerShell 输出通过 |
| **6.80.28** | 推荐/最终决定页面「我的方案 / 另一半的方案」，正文优先 | 模拟器+Android 双视角自动翻转核对，完成 |
| **6.80.29** | 最终结果必须主动选择；提交前弹窗；取消返回 | 微信界面实际反馈通过（未提交新结果） |
| **6.80.30** | 修订最终结果弹窗确认 + 请求锁 | Taro 编译通过，真实异议流程未测；6.80.37 mock 通过 |
| **6.80.31** | 列表状态使用服务端真实 review，解决「入口待接入」旧文案 | 历史记录状态 UI 核对 |
| **6.80.32** | 决策列表紧凑三列、展开详情；最新优先；新决策记录 UTC，NULL 旧记录 SQLite rowid 倒序 | 数据库只读看到 8 条 NULL；前端排序修复后 screenshot 按实际插入顺序通过 |
| **6.80.33** | 列表「查看详情」可进入已保存推荐、最终结果；拒绝邀请、历史 V2/2/2 反馈 | 用户三轮截图通过，均为只读检查 |
| **6.80.34** | 完整后端回归 | **192/192 OK，49.289 秒** |
| **6.80.35** | `test_decisions_dates.py` 只用内存库检查新建 UTC、旧记录、分页 | **3/3 OK，0.059 秒** |
| **6.80.36** | 包含日期新用例后的完整后端回归 | **195/195 OK，47.662 秒** |
| **6.80.37** | `BTWN_Step6_80_37_revision_modal_check.cjs` 本地 JS mock：取消 0 写入、模拟确认仅一次、连点锁定 | **3/3 PASS**；不是微信真实交互 |
| **6.80.38** | `test_logout_revocation.py` FastAPI TestClient：登出204→旧 token401、其他会话200、再登出401 | **3/3 OK，0.142 秒**。本日最后完成项 |

**终端最后一张截图：**`Ran 3 tests in 0.142s`、`OK`；测试名称 `test_logout_one_session_does_not_revoke_another`、`test_logout_revokes_token_and_next_protected_request_is_401`、`test_repeated_logout_with_revoked_token_returns_401`。其上出现 Starlette/httpx 弃用提醒，不是测试失败。

## C. 当前关键代码位置（不要猜路径）

```text
E:\Code\Unity Hub\Code\CoupleJudge\
├── README.md                             # 本次中文版
├── README.en.md                          # 本次英文版
├── TODOLIST.md                           # 本次新待办
├── docs\CoupleJudge_DEV_HANDOFF.md       # 本文件
├── frontend\src\app.ts                 # 前台全局邀请弹窗
├── frontend\src\app.config.ts          # 页/Tab 配置
├── frontend\src\pages\index\index.tsx  # 品牌首页
├── frontend\src\pages\decisions\index.tsx
├── frontend\src\pages\decision-recommendation\index.tsx
├── frontend\src\pages\decision-outcome\index.tsx
├── frontend\src\pages\my-proposal\index.tsx
├── backend\app\api\decisions.py       # UTC 时间与 SQLite rowid 降级排序
├── backend\app\api\auth.py            # POST /api/v1/auth/logout
├── backend\app\dependencies.py         # bearer token 与 revoked_at 鉴权
├── backend\app\models\auth_session.py
├── backend\app\services\decision_outcomes.py
├── backend\app\services\decision_recommendations_v2.py
├── backend\tests\test_decisions_dates.py
└── backend\tests\test_logout_revocation.py
```

**已知本地替换版本线索（2026-10-24）：**

- `frontend/src/pages/decision-recommendation/index.tsx`：6.80.28 完整版，已在开发工具显示正文及「来自另一半的方案」。
- `frontend/src/pages/decision-outcome/index.tsx`：**6.80.30** 为最近覆盖版，含 6.80.28 的「我/另一半」、6.80.29 的默认不选/首次确认、6.80.30 的修订确认。**不要用 6.80.28 或 6.80.29 旧版覆盖它。**
- `frontend/src/pages/decisions/index.tsx`：最新 **6.80.32.1**，保持 API 返回顺序，不再用随机 UUID 客户端重排；含紧凑行/展开及后端 review 状态。**不要退回 6.80.31/6.80.32 初稿。**
- `backend/app/api/decisions.py`：**6.80.32** 时间修正版；新决策 `created_at` 为 UTC naive；SQLite 的 NULL 旧行使用 `rowid DESC`。
- `backend/tests/test_decisions_dates.py`：6.80.35 加入后端 tests；`test_logout_revocation.py`：6.80.38 新加入，当前仅专项通过。

远程 GitHub `main` 文件是否已经包含上述最新本地变更**未确认**；此前英文 README 还停留在旧品牌和旧阶段。交接时必须优先检查用户实际 Windows 工作树，不可从 GitHub 直接覆盖新版。

## D. 当前状态与容易踩的坑

### D1. 数据和业务

1. 原开发 SQLite `backend/instance/couplejudge_dev.sqlite3` 已有 **8 条**旧决策，`created_at` 均为 `None`。不能凭推测补填日期。已通过只读检查其真实插入顺序（旧→新）：`看定音`，`关键词测试：周末吃哪家餐厅`，`测试：他不让我出门`，`他不让我出门`，`要接他一趟吗`，`结构化测试：周末去哪玩`，`随机条件测试：周末安排`，`测试：具体条件`。当前展示为这个顺序的倒序。
2. 旧数据暂显「日期未知」是忠于事实；新决策由 API 写创建时间。**生产 DB 不能依赖 SQLite rowid**，迁移时要独立计划旧数据顺序。
3. 测试 `测试：具体条件` 的创建者属于情侣 Partner **B**。被抽中/显示的 `option_a` 为「周末在家看电话」，B 方保存 `option_b` 为「周末去公园散步」；原文笔误不等于推荐逻辑错误，不要改库。
4. 真实爱情银行成功案例「看定音」曾修订至 V2，当前为双方 2/2；历史累计两次 A0/B2。在只读验收以外**不要重新提交**完成的结果或评价。
5. 不可重新生成已保存的推荐或将 `decision.status='completed'` 当两人认可。所有确认必须由当前微信账号独立表达。
6. 异议修订会更改结果版本并影响双方确认历史；真实弹窗验收应使用独立合适的测试案例或测试库，**绝不复用已共同认可的两条历史**。

### D2. 运行环境与测试

- 曾有重复 Uvicorn 的 8000 端口监听导致一个实例没有 DB 配置、返回 503。只有核实端口空闲才启动一次正确的 `backend/start-dev.ps1`，不要随意杀不相关进程。
- `backend/.env` 和 `frontend/.env.development` 都是本地配置，不能随代码提交；前端 `TARO_APP_API_BASE_URL` 之前曾设为 `http://192.168.1.126:8000`，**实际 IP 必须以当前 Windows LAN 为准**。
- 微信开发工具项目以 `frontend/dist/` 为小程序根目录；只修改 `frontend/src/`，不编辑生成的 dist。
- 微信错误 `80051` 曾因上传源包 2056 KB 超过 2 MB；Logo 已从 335.2 KB 压至 28.8 KB；根目录本地原图/中间备份不要误推送。
- PowerShell 多行 Python `-c $script` 曾因引号解析引发 SyntaxError；最好用独立 `.py` 或 PowerShell 保存临时文件后运行。
- 后端 `models/decision.py` 是 ORM，`api/decisions.py` 是路由；以前误覆盖过模型，绝不可混淆。
- 对登录安全的新用例：**必须使用真实的 `get_current_user_id` 校验**，只用隔离内存会话数据库替换依赖；如果完全 mock 鉴权，就不能证明 Token 撤销有效。
- `httpx` / Starlette 的提醒是依赖兼容技术债，不是 6.80.38 的测试失败。

## E. 下一步精确执行顺序

### E1. **Step 6.80.39（下一次立即做，P0）：完整 198 项回归**

目标：让 6.80.35 日期三项 + 6.80.38 登出三项一起运行。用户已经有虚拟环境和测试文件，无需生成新源码、无需启动 FastAPI/Taro、无需新建账号或真实决策。

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
$env:PYTHONPATH = (Resolve-Path ".\backend").Path
& ".\.venv\Scripts\python.exe" -m unittest discover -s ".\backend\tests" -p "test_*.py" -v
```

**验收：**记录真实的 `Ran N tests in ...` 及 `OK`，预期 `N=198`；实际为准。如果失败，先看 traceback 与是否隔离依赖泄漏（例如 FastAPI 的 app dependency overrides）。不要删用例或改历史 SQLite。

### E2. **Step 6.80.40（下一项 P0）：安全案例 outcome API 409 隔离集成**

- 先读取**本机最新** `backend/app/services/decision_outcomes.py`、`backend/app/api/outcomes.py`、`backend/app/services/decision_recommendations.py`、现有 tests。
- 设计与 6.80.38 相同的**内存 SQLite + 模拟认证会话 + FastAPI TestClient**。对风险案例直接 POST outcome，预期 409、不改变状态、不创建 outcome、不计入爱情银行。
- 同时验证同案例真实会员权限与跨情侣用户 404/403（按现有 API 契约）；不以纯服务函数测试替代 HTTP 端到端。
- 新增独立测试后先专项，再完整回归，分小步推进。

### E3. 其他高优先级后续

1. 会话/跨情侣 IDOR、本人私人反馈读取与写入的访问控制；包括过期令牌、邀请失效。
2. 两手机同时生成推荐与提交、断网和重试、页面刷新是否保护已保存的唯一结果。
3. 结构化条件单方启用、撤销功能与极端输入。
4. 6.80.30 **异议修订的真实弹窗**：只在独立安全测试案例或完整模拟环境验收；6.80.37 JS mock 已通过，不能重复标记为真机通过。
5. 未来真正对外发布：HTTPS、微信合法域名、备份/恢复、注销解绑与数据删除/导出、隐私合规、限流监控、微信审核。现在仍未达到上线条件。

## F. 启动/测试命令备忘

**端口：**

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
  Select-Object LocalAddress, LocalPort, OwningProcess
```

**后端：**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

**前端：**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

**专项登出测试：**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
$env:PYTHONPATH = (Resolve-Path ".\backend").Path
& ".\.venv\Scripts\python.exe" -m unittest discover -s ".\backend\tests" -p "test_logout_revocation.py" -v
```

**全量：**见 E1。此轮没有做实际 Windows 环境上的 `git status` 或源码统一比对，下一次改任何代码都请以用户上传的本地最新版文件为准。

## G. GitHub 收工检查（状态不是“已同步”）

提交前检查 GitHub Desktop Changes / `git status`；不要自动直接上传远程旧代码。建议本次文档放在：

- `README.md`
- `README.en.md`
- `TODOLIST.md`
- `docs/CoupleJudge_DEV_HANDOFF.md`

以及根据**本地 diff**选择本次真实修改的页面、后端和新增两份 tests。`GITHUB_COMMIT_MESSAGE_2026-10-24.md` 含完整 Summary + Description，可复制到 GitHub Desktop；若仅提交文档请使用其中给出的 docs-only 标题。

**绝不提交：**`backend/.env`、`frontend/.env.development`、微信 Secret、访问令牌、真实情侣私密问题、`backend/instance/*.sqlite3`/备份、`.venv/`、Logo 原始/中间备份、`frontend/dist/`、未知日志与个人文件。**Commit 仅本地，必须 Push 后远程才更新**；此聊天中并未执行 Commit/Push。

## H. 下次对话直接粘贴（建议原样）

> 继续「之间 · BTWN」（Slogan「让理解比输赢更重要」），私有仓库 `ccczzzh/CoupleJudge`，Windows 路径 `E:\Code\Unity Hub\Code\CoupleJudge`。2026-10-24 最新完成 Step 6.80.38：`test_logout_revocation.py` 三项 FastAPI 隔离测试通过，确认旧 Token 在 logout 后 401、其他会话不受影响、重复 logout 401。最新**完整**后端回归是 195/195 OK；之后新增这 3 项，**还没有跑预期 198 项全套**。此前 Step 6.80.28 双端「我的/另一半」方案、6.80.29 防误提交、6.80.31–33 三列表/倒序/详情、6.80.35 日期隔离和 6.80.37 修订弹窗模拟测试均已在各自范围通过；6.80.30 修订真实双账号交互仍待测。**下一步唯一先做 Step 6.80.39：在本地跑全量 `unittest discover`，看是否实际 198/198 OK**；之后 Step 6.80.40 用隔离 FastAPI API 测试安全 case outcome 409 无写入。请先读最新 README 中文英文、TODOLIST、Handover；继续小步验收，只用本地最新版代码，不重置 SQLite、不重复迁移、不重新抽签、不默认已 Commit/Push。

---

*本文是开发交接和测试范围记录，不是正式生产安全认证报告。*
