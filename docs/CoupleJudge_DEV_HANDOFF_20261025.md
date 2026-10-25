# 之间 · BTWN — DEV HANDOFF / 开发交接

> **快照：2026-10-25（Europe/London）｜文档整理：Step 6.80.55**  
> **品牌：之间 · BTWN｜唯一确认 Slogan：让理解比输赢更重要**  
> **私有仓库：`ccczzzh/CoupleJudge`｜本机：`E:\Code\Unity Hub\Code\CoupleJudge`**  
> **最新验收：Step 6.80.54；最新完整后端回归：215/215 OK（48.622s）**。  
> **下一步唯一先做：Step 6.80.56 — SQLite 安全备份/独立恢复的只读预检。**  
> 本文档不是 GitHub 同步记录、上线批准或生产级安全认证。Commit/Push 尚未经确认。

## A. 60 秒交接摘要

「之间」目前可在两个微信账号上完成：登录和情侣绑定 → 发起/接受邀请 → 各自提交方案 → 一次性保存规则/关键词或结构化随机建议 → 一人提交正式选择 → 两人独立认可/异议 → 原提交者修订版本 → 双方重新确认 → 爱情银行及每人独立私人反馈。

- **状态语义：**`decision.status='completed'` 只代表有人上报，不等于 `mutually_confirmed`。爱情银行只计算双方共同认可、当前版本且采用 A/B 的结果。历史让步或个人评分不得左右推荐。
- **身份语义：**`option_a`/`option_b` 固定对应 `Couple.partner_a_id`/`partner_b_id`，**不等于谁发起邀请/谁提交结果**；UI 按登录用户展示「我的方案／另一半的方案」。
- **安全语义：**疑似危险/胁迫走 `safety_support`，结果 POST 被后端 409 拦截，不能被普通抽签、未来猫咪法庭或搞笑挑战绕过。
- **版本控制：**仓库和 Python 模块仍叫 CoupleJudge；用户品牌是 BTWN。仅以用户本机最新文件为准，不用远程旧源码覆盖。
- **不要动真库：**本地真实 SQLite 有历史案例，包含用户真实测试的 V1→V2 和爱情银行累计 **4** 次；不可清理、迁移、重建或重新抽签。

## B. 最近验收 — 基于用户真实终端输出和设备截图

| Step | 内容 | 证据与边界 |
|---|---|---|
| 6.80.36–38 | 原 195 项完整回归、修订模态 JS 模拟、登出 API 401 | 195/195；前端 mock 3/3；登出 FastAPI 3/3；均为各自范围 |
| **6.80.39** | 合并完整回归 | **198/198 OK，60.072s** |
| **6.80.40–41** | `safety_support` 直接 API 绕过测试 | **4/4 HTTP 隔离 OK**，返回 409，无结果/爱情银行写入；**202/202 全套，51.247s** |
| **6.80.42–43** | 跨情侣 IDOR、个人反馈隐私、权限 | **7/7 HTTP 隔离 OK**；**209/209 全套，51.586s** |
| **6.80.44–44.1** | 重复推荐/最终结果 POST；模拟响应丢失后 GET 恢复 | **4/4 专项**；**213/213 全套，51.850s**；属顺序请求/模拟丢失 |
| **6.80.45** | **实测发现 Bug：并发双方同时推荐/最终结果，出现 201+201** | 隔离 SQLite + FastAPI TestClient + 同步关键点的真正重叠请求；曾有两次成功、写入覆盖风险 |
| **6.80.45.1–45.2** | 修复 `decision_recommendations.py` / `decision_outcomes.py`，DB CAS 原子条件写 | 同步请求变为 **201+409**，两项并发测试 2/2；原文件自动备份至仓库外 |
| **6.80.46** | 原子更新和旧 Mock/SimpleNamespace 测试不兼容 | 213 项出现 3 个 ERROR；**仅改两个测试替身**，受影响 6/6 + 23/23；修复后 **213/213 OK，51.482s** |
| **6.80.47** | 把并发诊断正式加进 `test_http_concurrency_atomic.py` | 单测 **2/2**，全套 **215/215 OK（48.622s）**；这是**当前最高已确认的完整回归基线** |
| **6.80.48** | 最新本地 `decision-outcome/index.tsx` 补充操作锁与异常 GET 判断 | 微信 DevTools + Android/模拟器 UI 可读；Network Offline 失败弹提示，Online 恢复 **GET 200**，旧 V2、2/2、反馈仍在；**不是 POST 超时实测** |
| **6.80.49–51** | 双账号结果/异议、历史 Love Bank 和详情链接 | 两端「我/另一半」方向不同但与身份一致，历史 V2/2/2 与私人反馈可见性符合预期 |
| **6.80.52** | **真实修订取消** | Android 弹窗显示 V1→V2 及预览/原因，点击「再检查」并刷新仍 V1；不再标记“仅 JS 模拟” |
| **6.80.53** | **真实修订和再确认** | 「测试：具体条件」V2 保存，A/B 两账号开始分别显示「我已认可」/「尚未回应」，确认进度 1/2，第二个帐号同意后双端 **2/2** |
| **6.80.54** | **真实爱情银行去重/同步** | 共同认可从 **3→4**，A=0/B=4，双账号历史均为四条；「测试：具体条件」只一条 **V2** |
| **6.80.55** | 文档收尾 | 生成 README 中文英文、TODOLIST、Handover、Roadmap 状态同步和 GitHub 提交说明，**尚未落到用户本机或 Push** |

**已验证的四条爱情银行历史**（当前真实开发数据，禁止无故修改）：

1. `测试：具体条件` — 2026-10-25，方案 B，V2；
2. `今晚去哪里吃饭` — 2026-10-25，方案 B，V2；
3. `关键词测试：周末吃哪家餐厅` — 2026-10-21，方案 B，V1；
4. `看定音` — 2026-10-17，方案 B，V2。

> 注：旧本地数据的 `created_at` 有过 NULL 历史；上方的日期是**爱情银行记录日期**，不是推断的旧决策创建时间。最新开发记录已超过早期 8 条旧案例的数量，不能再写“当前只有 8 条决策”。

## C. 当前关键文件 — 每次修改前重新核对本地实际源码

```text
E:\Code\Unity Hub\Code\CoupleJudge\
├── README.md
├── README.en.md
├── TODOLIST.md
├── docs\CoupleJudge_DEV_HANDOFF.md
├── docs\product\BTWN_PRODUCT_ROADMAP.md
├── docs\product\BTWN_PRODUCT_ROADMAP.en.md
├── frontend\src\pages\decisions\index.tsx
├── frontend\src\pages\decision-recommendation\index.tsx
├── frontend\src\pages\decision-outcome\index.tsx        # 最新已测试 6.80.48
├── frontend\src\services\decision-api.ts
├── backend\app\services\decision_recommendations.py       # CAS 后最新本机版本
├── backend\app\services\decision_outcomes.py              # CAS 后最新本机版本
├── backend\app\api\decisions.py
├── backend\tests\test_logout_revocation.py
├── backend\tests\test_decisions_dates.py
├── backend\tests\test_http_safety_outcome.py
├── backend\tests\test_http_idor.py
├── backend\tests\test_http_retry_recovery.py
├── backend\tests\test_http_concurrency_atomic.py
├── backend\tests\test_decision_outcomes_safety_guard.py    # 6.80.46 调整模拟 DB
└── backend\tests\test_decision_recommendations_safety.py  # 6.80.46 调整模拟 DB
```

**注意：**本轮没有直接读取用户的整个 Windows 工作树；上述变更版本来自对话中的下载文件、补丁应用输出、编译/回归和实际截图。**如果用户之后手动修改代码，以其最新上传文件为准。**

## D. 现在不能倒退、不能做的事

1. 不能让后端对已存随机建议再抽签，也不能自动重发已超时的非幂等 POST；遇到 409/超时先 GET 核实。
2. 不能为了复现已完成的修订弹窗而随意修改 `看定音`、`今晚去哪里吃饭`、`测试：具体条件` 这些 **2/2 已共同认可**的历史。
3. 不可把偶发“采用我的方案”理解为当前账号就是结果提交者；`reported_by` 才是结果提出者。
4. 不得为通过测试删用例、绕过 CAS、关闭鉴权、清空 SQLite、重复迁移或强制更新旧时间。
5. 隔离并发 **2/2** 不等于生产多进程压测；HTTP 安全 **4/4** 不等于所有危险情境能被关键词识别。
6. 正式上线前不能默认会员、买断、猫咪法庭、情侣空间等功能已实现；这都在 `docs/product/`。

## E. 下一步 Step 6.80.56 — 仅先做安全预检

**目标：**制定一个不会损坏本地真实开发库、不会把情侣私密数据意外推送至 GitHub 的数据库备份和独立恢复方案。避免在还没有备份/恢复策略时贸然部署和迁移。

**唯一第一步：**只读检查当前本机数据库实际文件、`.gitignore` 是否忽略 `backend/instance/` 和相关备份后缀、外部归档目的地及空间；确认后再提供**独立备份脚本**。**本步骤不自动读取敏感数据内容、不触碰原库写入、不修改 schema、不运行迁移。**

后续 Step 6.80.57+（顺序待下一步确定）：隔离 restore 演练；前端真实 POST 超时/响应丢失；目标生产 DB 多进程 CAS；账户注销/解绑/数据导出和删除；HTTPS/微信域名、监控与发布。

## F. 启动、测试和后端版本定位

**项目根目录 PowerShell：**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
$env:PYTHONPATH = (Resolve-Path ".\backend").Path
& ".\.venv\Scripts\python.exe" -m unittest discover -s ".\backend\tests" -p "test_*.py" -v
```

最近全套截图：`Ran 215 tests in 48.622s`、`OK`。重测应以当次的 `Ran N tests` 为准。新测试文件入库后数量可能增加；不要继续固定宣传 215。

**后端启动：**先看 8000 端口，避免两个 Uvicorn 实例造成 503。

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
  Select-Object LocalAddress, LocalPort, OwningProcess
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

**前端：**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

微信开发工具载入 `frontend` 项目、`dist/` 为小程序根目录；仅改 `src/`，不手工修改 `dist/`。前端 `.env.development` 的 API IP 是局域网动态值；不得提交。`httpx`/Starlette 弃用提醒暂记技术债。

## G. GitHub 提交和敏感数据边界

- **没有自动执行 Git Commit 或 Push。** 先检查本机 GitHub Desktop Changes / `git status`，核对最新业务文件差异。
- 本收工包文件放入：根目录 `README.md`、`README.en.md`、`TODOLIST.md`；`docs/CoupleJudge_DEV_HANDOFF.md`；`docs/product/` 下两份 Roadmap；GitHub 提交说明 `GITHUB_COMMIT_MESSAGE_2026-10-25.md` 可复制也可留在包里不提交。
- 按本机实际 staged 内容选择 **docs-only** 或 **code+tests** 提交文案；不能用仅编辑文档的实际提交描述成新增并发修复。
- 禁止提交 `backend/.env`、`frontend/.env.development`、AppSecret、Bearer Token、真实情侣问答/隐私数据、`backend/instance/*.sqlite3`、任何真实库备份、`.venv`、`frontend/dist`、根目录临时 `.py/.cjs` 修复脚本或日志。
- **Commit 不是 Push**；远程仓库可能仍旧。核对本机版本后再提交/推送，不进行强推覆盖。

## H. 新对话快速交接模板

> 继续「之间 · BTWN」（口号「让理解比输赢更重要」），私有仓库 `ccczzzh/CoupleJudge`，Windows 根目录 `E:\Code\Unity Hub\Code\CoupleJudge`。2026-10-25 已完成 Step 6.80.54，Step 6.80.55 文档收尾。最新完整后端回归 **215/215 OK（48.622s）**，包含此前因并发两次 HTTP 201 而加的 CAS 原子写修复、同步并发测试 2/2。双账号已实测 V1→V2 修订、弹窗「再检查」取消不写入、1/2→2/2 重新认可、爱情银行 A0/B4 共四条且不重复，GET 断网恢复也通过。尚未完成前端真实 POST 响应丢失、生产多实例并发以及正式部署/隐私。下一步唯一先做 **Step 6.80.56：开发 SQLite 安全备份与隔离恢复只读预检**；先核对现有本机 DB 路径、`.gitignore`、仓库外备份目标，不操作真实库写入。不要假定已 Commit/Push；始终基于本机最新代码，每次一小步，禁重置 SQLite/重复迁移/重新抽签。
