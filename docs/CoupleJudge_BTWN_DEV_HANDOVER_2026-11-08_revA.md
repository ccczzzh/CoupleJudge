# 之间 · BTWN / CoupleJudge — 开发交接（HANDOVER）

**日期：** 2026-11-08（Europe/London）  
**修订：** revA  
**项目：** CoupleJudge（产品品牌：**之间 · BTWN**；口号：**让理解比输赢更重要**）  
**文档作用：** 保存截至今天的可验证状态、当天实操、待解决问题、下次严格执行顺序、可发行门槛与工时估算。  
**工作边界：** 本文档由对话实测、截至 2026-11-07 的仓库 TODO/交接、2026-11-08 此前会话进度整理而成；本轮只读 GitHub，**未修改用户 Windows 项目、没有 Commit/Push/Merge/Deploy，没有操作真实数据库或解除 Alembic 安全锁**。

> **状态判断最重要的一句话**：2026-11-08 的公网 Quick Tunnel + FastAPI `/health` **端到端 HTTP 200 已证实**；它只是网络通路的成功，不等于微信小程序正式域名、真实双账号 E2E、生产部署、数据安全/合规验收已经通过。

---

## 0. 一眼读懂：今日收工时状态

| 维度 | 状态 | 证据/限制 |
|---|---|---|
| 产品核心逻辑 | 已实现并有指定范围测试 | 双人表达、规则推荐、结果确认/修订、私人反馈、爱情银行 |
| 最新主程序 | FastAPI `app.main:app` | `version="0.22.9.7-dev"`，位于 `backend/app/main.py` |
| 正确本地服务 | **PASS** | Uvicorn `127.0.0.1:18067`，GET `/health` → HTTP 200 |
| 外网转发 | **PASS（一次实测）** | Cloudflare Quick Tunnel GET `/health` → HTTP 200，响应体与本地一致 |
| Cloudflare 末尾 DNS 异常 | **仍曾出现，但本轮无功能阻断证据** | `Failed to initialize DNS local resolver ... i/o timeout`；DNS 预检和隧道注册均成功；不可保证后续不断线 |
| Step 6.80.64 | **PASS WITH KNOWN RISK（同日此前会话记录）** | 27/27 后端针对性回归、V1/V2 隔离、409、GET 恢复通过；**18766 偶发双 POST 根因尚未确认**。历史 11-07 文档的 `PARTIAL PASS` 为旧时点 |
| Step 6.80.65 | **仅完成进入前只读预检 / 未完成 E2E** | 11-08 此前会话建议的 Android+iPhone 双账号 E2E；未见今天执行完整双机验收的证据 |
| 生产 MySQL/Alembic | **未完成** | 隔离测试不等于真实迁移；正式迁移安全锁仍必须保留 |
| 微信合法域名、备案/审核 | **未完成 / 待按现行规则核查** | 临时 `trycloudflare.com` 不是已验收的发布地址 |
| Git 文件写入 | **本轮未操作** | 两份新文档仅作为下载件提供，不自动复制到仓库 |

**规划性指标（不是统计学精确进度）：** V1 核心功能约 **90%–92%**；包含部署、隐私、合规、双机验收的 **V1 可发行开发完成度约 80%–83%（工作中值 82%）**；面向真实用户的上线准备程度可保守视为 **约 75%**。三个数字的分母不同，不能相加或互相替代。尚无累计实际工时台账；剩余 **102–175 有效工程小时**，基准计划 **约 130 小时**（范围内滚动估算，非承诺）。

---

## 1. 项目与代码位置

- **Windows 11 项目根目录：** `E:\Code\Unity Hub\Code\CoupleJudge`
- **后端：** `E:\Code\Unity Hub\Code\CoupleJudge\backend`
- **后端主程序：** `backend/app/main.py`
- **虚拟环境 Python：** `E:\Code\Unity Hub\Code\CoupleJudge\.venv\Scripts\python.exe`
- **本机 Python 实际运行路径：** 一次 `Win32_Process` 检查显示 `D:\Python 3\python.exe`；是虚拟环境启动进程链的一部分，不代表 FastAPI 监听 18066。
- **前端：** `frontend/`，Taro + React + TypeScript，微信小程序四 Tab：首页／决策／爱情银行／我的。
- **GitHub 私有仓库：** `ccczzzh/CoupleJudge`。本轮通过连接器只读读取根目录 README、完整 TODO、历史交接、产品路线图；**没有写操作**。
- **2026-11-07 档案分支：** `archive/btwn-chatgpt-workspace-20261107`，历史归档提交 `56a8f6bcb85cd9ffde583ec300b878a172a04357`（此前会话验证已推送、736 新文件）。**归档分支不等于 `main`、不应直接全量合并**。
- **其他测试工作树：** `E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061`。不要覆盖其未提交内容。
- **关键历史参考：** 仓库根目录 `BTWN_Complete_Development_TODO_2026-11-07.md`；`docs/CoupleJudge_BTWN_HANDOVER_2026-11-07_SESSION_END_RevA.md`；`docs/BTWN_Handover_Step_6.80.64_PARTIAL_PASS_2026-11-07.md`；`ss/BTWN_PRODUCT_ROADMAP.md`。历史文档按其当时状态阅读，优先采用本文件的后续状态更新。

---

## 2. 2026-11-08 今天做了什么：按时间和证据回放

### 2.1 发现 18066 并不是目标 FastAPI

1. 最初启动 `cloudflared tunnel --url http://192.168.1.126:18066`；Quick Tunnel 临时地址为 `https://vanilla-breakdown-hits-latino.trycloudflare.com`。预检 DNS、UDP/QUIC、TCP 和 Cloudflare API 通过，注册伦敦 `lhr21`；末尾出现 DNS resolver `i/o timeout`。
2. `Test-NetConnection 192.168.1.126 -Port 18066` → `TcpTestSucceeded: True`，证明当时 TCP 可达。
3. 对 18066 的公网 `curl -I` → 501；GET 本地、公网的 `/` → **404 / 404**。这证实应用根路径不存在，不足以说明实际业务 API 正常。
4. `Resolve-DnsName region1.v2.argotunnel.com`，以及指定 `-Server 1.1.1.1` 均成功。**未发现需要通过改 Windows DNS 来解决的问题**。
5. `curl --noproxy '*' -v http://192.168.1.126:18066/` → `HTTP/1.0 404`，`Server: BaseHTTP/0.6 Python/3.13.15`；因此该端口是 Python 标准 HTTP 服务响应，**不是已经验证的 FastAPI/Uvicorn**。
6. 查询 PID `29460` → `python.exe`，命令行使用项目虚拟环境 `...\.venv\Scripts\python.exe -`；父进程 PID `31396` 也是 Python `-`。两个 PID 只是历史观测值，**不要照旧 PID 停进程**。

### 2.2 找到 CoupleJudge 正式 FastAPI 的真实入口

1. 代码搜索找到 `backend/app/main.py`。
2. 文件明确配置 `app = FastAPI(title="CoupleJudge API", version="0.22.9.7-dev")`，业务路由统一 `prefix="/api/v1"`，并设 `GET /health`。
3. 用户执行前的 `Get-NetTCPConnection -State Listen` 查询未列出 Python 监听端口；**故采取新的独立端口启动，不直接修改旧 18066 服务**。
4. 运行命令：

   ```powershell
   Set-Location -LiteralPath "E:\Code\Unity Hub\Code\CoupleJudge\backend"
   & "E:\Code\Unity Hub\Code\CoupleJudge\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 18067
   ```

5. Uvicorn 启动日志显示 `Application startup complete`、`Uvicorn running on http://127.0.0.1:18067`。服务 PID 当次日志显示 `34148`（只作历史记录）。
6. 本地健康检查：

   ```powershell
   curl.exe --noproxy "*" -i http://127.0.0.1:18067/health
   ```

   **实测 HTTP 200，Server: uvicorn，JSON：**

   ```json
   {"status":"ok","phase":"step22_9_7-wechat-auth"}
   ```

### 2.3 新建指向正确后端的 Quick Tunnel 并完成公网验证

1. 执行 `cloudflared tunnel --url http://127.0.0.1:18067`。这次**不再把 18066 当成 CoupleJudge API**。
2. 新临时地址：`https://thriller-physician-pork-outline.trycloudflare.com`；预检均 PASS，注册伦敦节点 `lhr13`，Connector ID 当次为 `77b3b1c3-e423-457a-ad34-92adea512514`。末尾仍出现 `DNS local resolver ... i/o timeout`，但未阻止这次 HTTP 访问成功。
3. 公网测试：

   ```powershell
   curl.exe --noproxy "*" -i --max-time 20 "https://thriller-physician-pork-outline.trycloudflare.com/health"
   ```

4. **2026-11-08 21:04:16 GMT 附近实测 `HTTP/1.1 200 OK`，Cloudflare 响应头 + 与本地一致的 JSON：**

   ```json
   {"status":"ok","phase":"step22_9_7-wechat-auth"}
   ```

5. **验收结论：** 公网 HTTPS → Cloudflare → 本机 Uvicorn/FastAPI `/health` 的基本转发链路 **PASS**。此结论**不包括**业务接口登录、POST/GET 数据安全、微信小程序请求合法域名配置、长期 SLA、正式域名及生产部署。

### 2.4 今天此前会话继承的工程更新（不要与本轮 Tunnel 工作混淆）

- 此前对 Step 6.80.64 采用 **Route A：PASS WITH KNOWN RISK** 的收尾口径；报告 **27/27 后端专项回归通过**，覆盖修订 V1/V2 反馈隔离、同修订重复 409、GET 恢复。**18766 偶发双 POST 根因并未确认，保留已知风险项**；并非宣称缺陷已修复。
- 提出 Step 6.80.65 的 Android+iPhone 双账号真实 E2E；进行过开始前只读检查（`main` 工作区曾干净、8000/18766–18769 无监听、`.env` 指向 SQLite）；**没有证据显示完整双账号 E2E 已完成**。
- 以上来自同日此前开发记录，不是本次公网操作的新增结果；恢复时需重新核对当时证据与当前工作树。

---

## 3. 历史开发成果：已经具备什么（指定范围完成，不代表发布）

| 领域 | 历史能力与验收证据 |
|---|---|
| 产品定义 | 双人独立表达，尊重共识，不按谁妥协/输赢分配权利；基本规则推荐，默认隐私 |
| 账号/关系 | 微信登录会话、邀请与绑定、退出与 Token 撤销部分专项 |
| 决策 | 提案 A/B、各自理由、快速/高级约束、邀请弹窗、决策历史与详情 |
| 规则推荐 | 关键词加权随机、一次建议持久化、双端一致、风险安全分流 |
| 结果闭环 | A/B/Other/No Decision，最终结果自主选择、同意/异议、V1→V2 修订与两人重新确认 |
| 私人反馈 | 满意度/是否愿意重复/是否解决、按当前登录用户可见的历史、部分网络故障恢复 |
| 爱情银行 | 只计双方共同认可且满足条件的结果、双端历史同步、修订不重复计数 |
| 体验 | Taro 四 Tab、个人身份区分、Android/iPhone 主要路径、弹窗锁、紧凑列表与历史 |
| 安全/并发 | 高风险服务端禁止结果提交、IDOR 专项、数据库 CAS 201+409、重复提交 409 |
| 后端测试 | 历史完整回归达 **223/223**；随后 6.80.61 曾报告 **234 PASS / 5 SKIP / 0 FAIL** 的指定范围结果；**不是今天重跑** |
| 数据基础 | SQLite 真库仓库外备份/隔离恢复；MySQL 隔离约束 43/43；Docker/Uvicorn 网络路径等静态/隔离验证 |
| 故障模拟 | 18767 丢 ACK 后 GET 恢复 3/3；18768 V1/V2 反馈隔离、历史保留、409；18769 复现环境有历史归档 |

**重要的旧问题口径：** 2026-11-07 交接把 6.80.64 记为 `PARTIAL PASS`（当时尚未完成部分真实集成）；2026-11-08 此前会话采用 `PASS WITH KNOWN RISK` 收尾。两者是**不同时间、不同验收边界**，并不意味着 18766 双 POST 根因消失，也不能跳过正式发布验收。

---

## 4. 未完成的高优先级问题与风险

### P0 — 不解决不能宣布 V1 正式可发行

1. **真实双账号/双设备完整 E2E 未完成：** Step 6.80.65，Android+iPhone、微信真实身份、邀请/绑定→两人提案→推荐→结果→异议与 V2 修订→各自确认→私人反馈→爱情银行→历史；弱网、后台切换、重复点击、冷启动均须覆盖。
2. **18766 偶发双 POST 根因未解释：** 18769 隔离重现场景和链路关联诊断尚需证据；即使服务器最终 409 保护有效，也需确认客户端不会误导用户。
3. **全 API 权限矩阵尚未闭合：** A/B 两人私密反馈、跨情侣 IDOR，读写/编辑/删除/错误态的端点级审查，真实后端 + 隔离数据库验证。
4. **账号注销/解绑、数据归属、删除/导出、保留期限、隐私声明及日志脱敏**尚未形成完整可验收闭环。
5. **生产数据库与部署未完成：** SQLite 旧记录（NULL 时间戳、rowid）、MySQL 8.0 正式迁移链、事务/死锁/并发、独立备份恢复、失败回滚、TLS/监控/限流、部署和停机演练。**Alembic 安全锁禁止在未经评审授权时解除**。
6. **微信上线合规与域名未完成：** 固定公网 HTTPS 域名、后端访问认证、合法 request 域名配置、备案/审核、隐私文档、云部署准入与服务运行保障。
7. **外部内测与正式发行候选未完成：** 3–5 对试用、10–25 对受控内测、兼容性/可用性/数据保护证据、上线验收签字或明确批准。

### P1 — 当前公网通路的已知限制

- `trycloudflare.com` Quick Tunnel **临时、地址会变、无 uptime 保证**；关闭 `cloudflared` 或 Uvicorn/电脑离线就可能不可用。
- Tunnel HTTPS **不自动提供用户身份认证**；`/docs` 可能公开 Swagger，需在真实开放前保护/关闭不应对外展示的接口与文档。
- 本次只测 `/health`，**没有通过公网真实微信登录或用户业务 API 写入测试**。
- 最后一次 DNS resolver timeout 仍需在未来出现真实连接中断时排查；不能因为一行错误就断定现有隧道失败，也不能因为本次 200 就断定长期稳定。
- 原端口 `18066` 是 Python `BaseHTTP` 测试服务，`GET /` 返回 404；不要把它当成 FastAPI 的正式入口。

---

## 5. 下次开工：建议严格按顺序、一条操作一条验收

> **先决策**：下次要继续“本地微信小程序联调”，还是继续 Step 6.80.65 的正式双账号 E2E；不要同时改端口、迁移数据库、修改登录代码。原定优先级是先结束双 POST/正式隔离证据，再闭合 6.80.65 双机测试。

### 第 1 关：只读确认现场

1. 只读执行 `git -C "E:\Code\Unity Hub\Code\CoupleJudge" status --short --branch --untracked-files=all`，记录分支、未提交内容；不可假设上次状态至今未变。
2. 只读看 `18067` 是否监听，并核对 `/health`；若没有监听，**先检查应用日志与依赖**，不是直接覆盖或杀掉旧 PID。
3. 只读看 `cloudflared` 是否仍有进程、测试网址是否还有效；必要时重新开 Quick Tunnel，**接受随机新地址并记录之**。
4. 只读核实 `18766/18767/18768/18769` 的实际进程和 Mock / 微信开发者工具当前独立构建；旧 PID、Mock 内存数据都不得假设继续存在。

### 第 2 关：局域网/公网健康检查（开发测试用途）

**服务启动**（仅在确认原服务未运行且需重启时）：

```powershell
Set-Location -LiteralPath "E:\Code\Unity Hub\Code\CoupleJudge\backend"
& "E:\Code\Unity Hub\Code\CoupleJudge\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 18067
```

**本地测试：**

```powershell
curl.exe --noproxy "*" -i http://127.0.0.1:18067/health
```

**只有在本地健康检查 200、并允许短期公开开发 API 时**，另开窗口运行：

```powershell
cloudflared tunnel --url http://127.0.0.1:18067
```

**公网测试：** 使用**当次日志打印的新域名**拼 `/health`，预期 HTTP 200 和 `{"status":"ok","phase":"step22_9_7-wechat-auth"}`。**不要把 2026-11-08 的旧域名当成永远有效。**

**当前正式前端 API 基址**：**尚未核对/更改**；不能因 Tunnel 可用而宣称微信小程序已经连上公网后端。

### 第 3 关：收束双 POST 及反馈版本风险

1. 复读 2026-11-08 `PASS WITH KNOWN RISK` 的 27/27 回归记录，明确残余风险和实际代码版本。
2. 对 18769 Mock / 独立 `dist` 做只读检查，使用全新虚构 Case 与 Trace ID 进行一次微信触发，对比 UI 事件、前端请求、Network、服务端 POST；不使用真实用户 Token。
3. 查清 18766 偶发第二 POST 的触发层；若不能稳定复现，保留观测风险与监控策略，不能写“已根治”。
4. 在**隔离数据库**里验证当前正式后端同一 Case 的 V1/V2 保存、旧反馈隔离、409、两人权限和丢 ACK 处理；本地 Mock 通过不代替真实后端。

### 第 4 关：Step 6.80.65 双账号 E2E

准备两个真实测试账号及 Android/iPhone，使用隔离且允许测试的后端/数据，依完整业务链执行；保留步骤、时间、设备、期望/实际结果、匿名化的日志截图；失败后先 GET 对账再决定重试。不要动真实 SQLite 的既有数据。

### 第 5 关：V1 发行工程

依次：权限矩阵→账号/解绑/导出/删除→MySQL 正式迁移与回滚→正式环境 TLS/备份/告警→微信域名与审核→受控内测→Release Candidate→正式发布审批。**任何一项 P0 未通过不把状态改为“已发行”。**

---

## 6. 可发行估算与计划边界

| 待做工作包 | 有效工程小时（低–高） |
|---|---:|
| 反馈残余风险、双端 E2E、API 权限综合验收 | 20–30 h |
| 注销／解绑／数据导出删除／隐私与日志脱敏 | 18–28 h |
| MySQL/Alembic 迁移、SQLite 旧数据映射与数据完整性 | 20–35 h |
| 云环境、部署、密钥/TLS、备份恢复、回滚与监控 | 20–35 h |
| 微信平台配置、合法域名、提审资料与发布前合规核验 | 8–16 h |
| 受控内测、兼容性、缺陷修复与验收 | 10–18 h |
| RC 构建、发布检查表、操作手册、值守预案 | 6–13 h |
| **合计** | **102–175 h** |

**规划基准：约 130 h**；按每日实际有效开发 **3 h** 约 **34–59 个开发日**，按 **6 h** 约 **17–30 个开发日**。**不含**平台/备案排队、第三方审核等待、云资源开通等待、法律专业审查、严重新缺陷或 V2 玩法研发。每完成一次 P0 闸口后重新估时；不能拿 82% 按比例倒推已工作小时数。

---

## 7. 发行后功能（仅规划；不计入 V1 剩余小时）

| 版本方向 | 功能 | 边界 / 前置 |
|---|---|---|
| **V1.1** | 情侣空间首页、纪念日、在一起天数、倒计时 | 双方共享许可、隐私与解绑后归属先设计 |
| **V1.2** | 共同目标、打卡、暂停退出、爱情银行联动 | 不做惩罚式监督，不建立谁更爱谁排行榜 |
| **V1.3** | 照片墙、时间线、纪念册 | 对象存储、删除/导出、配额和访问权限先完成 |
| **V1.4** | 免费/Plus/永久版、模板权益与支付实验 | 买断不得承诺无上限持续云/AI 支出；不能付费锁住安全、退出、隐私权利 |
| **V2.0** | 猫咪法庭、趣味裁定、挑战卡、小游戏 | 双方自愿，不强制惩罚；高风险情形走支持路径 |
| **V2.1** | AI 猫咪法官、AI 沟通助手、复盘 | 模型隐私、安全、偏差、成本与内容告知独立验收 |

详细研发拆分和每项工时请看同日文件：`BTWN_Complete_Development_TODO_2026-11-08_revA.md`。

---

## 8. 下次会话开场指令（可直接复制）

> 继续「之间 · BTWN / CoupleJudge」。先读 `CoupleJudge_BTWN_DEV_HANDOVER_2026-11-08_revA.md` 和 `BTWN_Complete_Development_TODO_2026-11-08_revA.md`。今天已通过：FastAPI `127.0.0.1:18067/health` HTTP 200；Cloudflare Quick Tunnel 指向同一地址，公网 `/health` HTTP 200。2026-11-08 的临时地址 `thriller-physician-pork-outline.trycloudflare.com` 不保证仍有效，重开要取新 URL。Step 6.80.64 同日此前记录以 **PASS WITH KNOWN RISK** 关闭，27/27 回归，但 18766 偶发双 POST 根因未明；Step 6.80.65 双账号 Android+iPhone E2E 未完成。不要盲动 `main`、归档分支、未提交 worktree、真实 SQLite/MySQL/Alembic；不要重新进行 11-07 736 文件归档。下一步先执行**一条只读 Git 状态命令**并等待我回显，再决定双 POST/正式 API 隔离测试与双机 E2E 的最小安全操作。

### 收工提醒

若今天不再测试，请在确认无其他依赖之后，在各自运行中的 Uvicorn 与 `cloudflared` 窗口按 **Ctrl+C** 正常停止；这会使临时公网服务停止。不要用历史 PID 直接 `Stop-Process`。如需保留环境供后续测试，请确保无敏感业务接口在未认证的公网访问下运行。

**本文件版本：`2026-11-08_revA`；只读整理/下载件，不表示 GitHub 已自动保存此新文件。**
