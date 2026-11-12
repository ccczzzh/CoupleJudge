# 之间·BTWN / CoupleJudge — Step 28B 开发与测试交接记录

**记录日期：** 2026-11-12（Europe/London）  
**项目：** 之间·BTWN（CoupleJudge），微信小程序（Taro 前端 + FastAPI 后端 + SQLite）  
**阶段：** Step 28B — 已完成决策的重复操作入口、重复提交与并发写入保护验证  
**最终状态：** **PASS / 已完成**  
**定位：** 双真机 E2E 阶段性验收与后续开发交接，**不构成正式上线批准**。

> **执行习惯和安全原则**：与用户继续协作时，每次只提供一项安全、可复制的 PowerShell 操作，等待实际输出再进行下一项。始终优先只读核对；不要删除或重建数据库、清理微信 Storage、覆盖历史决策、自动迁移、随意重启服务或重复提交真实业务 POST/PATCH。任何登录 code、OpenID、Bearer Token、微信 AppSecret 均不得要求用户发到聊天里或打印到终端。

## 1. 执行摘要

Step 28B 验证了双方已经认可的历史决策在两部真机上的只读状态、顺序重复提交的后端拒绝机制、两个请求竞争写入时的原子保护，以及 V1→V2 并发修订保护。测试途中发生 iPhone Tailscale 连接超时，经只针对 iPhone VPN 的断开/重连恢复；Windows FastAPI 和 Serve 原配置继续有效。

**本阶段有实际输出支持的结论：**

- **两部真机 UI 检查均 PASS**：iPhone 14（Partner B）与一加 ColorOS（Partner A）均能查看历史决策，显示各自私密反馈，不出现再次提交、确认、修改或保存的入口。
- **隔离自动化测试 12/12 PASS、0 failure、0 error**：顺序恢复/防重放 4 项，确认与反馈/爱情银行 5 项，首次结果并发竞争 2 项，修订并发竞争 1 项。
- **真实测试数据库只读收尾审计 21/21 PASS、0 failure**：真实决策、双方确认、评分、爱情银行记录、总记录数均保持预期；审计脚本没有执行数据库写操作。
- **尚未验证**：所有可能的交叉网络故障、真实手机端同时点击、确认/私人反馈接口的专门并发竞态、其他数据库引擎下的相同并发行为、正式环境和微信小程序发布合规。勿将 Step 28B PASS 扩大解释为全系统并发安全或正式发布 GO。

## 2. 测试环境（恢复时需重新核实）

| 项目 | 已知配置 / 边界 |
|---|---|
| Windows 本地仓库 | `E:\Code\Unity Hub\Code\CoupleJudge` |
| GitHub 仓库 | `ccczzzh/CoupleJudge`，主分支 `main`（本轮曾读取对应源码；没有执行 Git 写操作） |
| Python 虚拟环境 | `E:\Code\Unity Hub\Code\CoupleJudge\.venv\Scripts\python.exe` |
| FastAPI | `http://127.0.0.1:18067`，`GET /health` → `{"status":"ok","phase":"step22_9_7-wechat-auth"}` |
| 私有 HTTPS | `https://zhengismworkpc.tail8cb30a.ts.net`（tailnet only） |
| Tailscale Serve | `/ proxy http://127.0.0.1:18067`；**不要擅自改成 Funnel / 公网开放** |
| 真机 | iPhone 14 = Partner B；一加 ColorOS = Partner A；微信普通预览 + 手机开发调试 |
| **原隔离 SQLite** | `C:\Users\Cui\AppData\Local\Temp\BTWN_68065_23d8352eeb31406cba7b54eb7f0925b9\btwn_e2e.sqlite3` |
| 微信服务端配置 | 之前存在 `backend/.env`（含 AppID/Secret），但不能假定当前重启后进程仍加载；不可打印或提交密钥 |

**关键提醒**：运行中的 FastAPI 曾因用户关闭所有 PowerShell 窗口而中断。下次继续前先用只读 GET 检查健康状态；原服务窗口须保持打开。即使 `/health` 成功，也不能单凭此证明数据库指向、认证配置和手机连通性均正确。检查 Tailscale Serve 时使用 `tailscale serve status`，不要未经核实就重新配置。之前的 PID 仅是历史值，不能依赖。

## 3. Step 28B 的逐项结果

| 编号 | 实际测试 | 关键证据 | 状态 |
|---|---|---|---|
| **28B.0.1–0.5** | iPhone 网络故障恢复 | Windows 本地、Serve 状态、本机 HTTPS 都正常；iPhone Safari 初次超时；手机 Tailscale VPN 重连后 Safari `/health` → `ok`、小程序恢复「已连接另一半」 | **PASS** |
| **28B.1** | iPhone 14 已完成决策 UI 只读检查 | V1、确认 2/2、Partner B 评分 2/5；无重复写入入口 | **PASS** |
| **28B.2** | 一加 ColorOS 已完成决策 UI 只读检查 | V1、确认 2/2、Partner A 评分 4/5；不显示 iPhone 私人评分；无重复写入入口 | **PASS** |
| **28B.3.1** | HTTP 顺序重放/响应恢复 | 4 项：推荐一致、重复推荐 409、重复最终结果 409、丢失响应改用 GET 恢复；`4/4` | **PASS** |
| **28B.3.2** | 双方确认/个人反馈/爱情银行去重 | 5 项：独立确认、反馈私密、重复确认/反馈 409、爱情银行一次写入、唯一约束；`5/5` | **PASS** |
| **28B.3.3** | 两个 HTTP 请求同时争抢推荐/最终选择 | 两项都到达同步屏障（`Requests at synchronized critical point: 2`）；每次恰好 `201 + 409`；`2/2` | **PASS** |
| **28B.3.4** | V1→V2 版本修订并发冲突 | 两请求同步到达：`200 + 409`；`revision=2`、`history=1`、`archives=2`、`bank=0`；`1/1` | **PASS** |
| **28B.4.3** | 原隔离 SQLite 修正后的只读审计 | `CHECKS: 21`、`PASSED: 21`、`FAILED: 0`、`DATABASE_WRITE_OPERATIONS: 0` | **PASS** |

### 3.1 本轮执行的自动化测试文件（均来自本地项目副本）

- `backend/tests/test_http_retry_recovery.py`：**4 项**，内存 SQLite + 合成 Bearer 会话；真实 FastAPI 路由经内部 `TestClient` 调用，不经运行中的 18067 服务。
- `backend/tests/test_step13_outcome_reviews.py`：仅执行 `TestOutcomeReviews` 的 **3 项**（独立确认、双方反馈私密、确认/反馈防重复），**未运行其中的迁移测试**。
- `backend/tests/test_step15_love_bank.py`：仅执行 `TestLoveBankAPI` 的 **2 项**（爱情银行自动计入一次和唯一约束），**未运行其中的迁移测试**。
- `backend/tests/test_http_concurrency_atomic.py`：**2 项**，独立临时文件 SQLite + 独立 DB 连接/测试客户端 + `threading.Barrier` 强制同步竞争，测试推荐和最终结果原子性。
- `backend/tests/test_http_concurrency_revision.py`：**1 项**，独立临时文件 SQLite，强制两个 V1 修订请求同期到达，验证版本 CAS 与归档完整性。

上述数量共 `4+3+2+2+1=12`。所有测试脚本在运行前检查或覆盖子进程的 `COUPLEJUDGE_DATABASE_URL`，屏蔽真实微信认证变量；并发测试实际由测试类的独立 `TemporaryDirectory` 和 `get_db` / 认证会话工厂替换执行。**没有调用真实后端 HTTP 服务，也没有对真实决策进行 POST/PATCH。**

### 3.2 并发结果的实测细节

**首次推荐并发**：`A: HTTP 201`，`B: HTTP 409`，进入关键点请求数 `2`；保存结果 `status=recommended`，`outcome_submitted=False`，`final_choice=None`。A/B 的胜出顺序不保证固定，测试验收关注恰好一个成功。

**最终决定并发**：`A: HTTP 201`（当次虚构决策为 `option_a`），`B: HTTP 409`；关键点请求数 `2`；保存结果 `status=completed`，`outcome_submitted=True`，`final_choice=option_a`。未产生评价或爱情银行记录。

**修订并发**：两条测试用 V1 修订请求到达关键点；返回 `[HTTP 200, HTTP 409]`，竞争失败报「结果版本已变化，请刷新后重试」；最终 `revision=2`，修订历史 `1` 条，旧版评价归档 `2` 条，爱情银行 `0` 条。旧评价不被错当新版确认，结果必须重新确认。

**运行期间出现的 `StarletteDeprecationWarning`**：关于 `httpx` 与 `starlette.testclient` 的依赖警告，未造成测试失败；不必为消除警告擅自升级依赖。

## 4. 原隔离 SQLite 的最终基线

### 4.1 所有记录总数（Step 28B.4.3）

| 表名 | 本轮实际条数 |
|---|---:|
| `decisions` | **3** |
| `outcome_reviews` | **6** |
| `outcome_review_archives` | **2** |
| `outcome_revisions` | **1** |

原始三条决策在 Step 28B.4.2 只读列举中均存在：

1. `BTWN E2E TEST - Weekend plan`：`completed`，`option_a`，V1，case ID 前缀 `ee115568`（历史虚构测试数据）。
2. `BTWN REVISION E2E - CASE 2`：`completed`，`option_b`，V2，case ID 前缀 `dce63300`（历史虚构测试数据）。
3. **`这个周末怎么安排`**：`completed`，`option_b`，V1，case ID 前缀 **`88e1b641`**（真实双手机测试数据）。

### 4.2 真实双手机决策的最后确认状态

- 决策：`这个周末怎么安排`（case ID 前缀 `88e1b641`）；`status=completed`，`outcome_submitted=1`，`final_choice=option_b`，`outcome_revision=1`。
- 情侣：关系存在且 `status=active`；Partner A（一加）和 Partner B（iPhone）分别是两条独立 `outcome_reviews` 记录。
- 双方确认：**2/2 confirmed**，没有重复确认记录。
- **Partner A（仅本人可在 UI 看到的反馈）：** `score=4/5`、`would_repeat=yes`、`resolved=true`，反馈时间已保存。
- **Partner B（仅本人可在 UI 看到的反馈）：** `score=2/5`、`would_repeat=maybe`、`resolved=false`，反馈时间已保存。
- 爱情银行（`compromise_records`）：该真实决策**恰好 1 条**；`compromising_user_id=Partner A`、`supported_user_id=Partner B`、`confirmed_revision=1`。UI 历史汇总曾显示共同选择 1、采用 A 0、采用 B 1。
- 数据库只读检查：`PRAGMA query_only=ON`、`PRAGMA quick_check=ok`；核对 21/21 通过。**只读审计并不替代正式数据库备份，也不表示所有表的全部字段都已检验。**

### 4.3 首次只读审计未通过及定位过程

- **Step 28B.4 初次审计**：`CHECKS=7`、`PASSED=6`、`FAILED=1`；唯一失败为 `REAL_CASE_FOUND_ONCE`，但 `quick_check` 与四项历史表计数均通过。
- **Step 28B.4.2 排查**：只读列举实际标题，确认真实决策**确实**叫 `这个周末怎么安排`，且 V1、`option_b`、`completed` 均正确；因此“标题原本不同”的猜测已被排除。
- **Step 28B.4.3 修正**：以 case ID 前缀 `88e1b641` 定位，并将中文标题改用 Python ASCII Unicode 转义进行 SQL 精确匹配；`EXACT_TITLE_SQL_MATCH_COUNT=1`，全部 **21/21 PASS**。
- **合理推测、未严格单独实证**：前一次精确标题匹配失败可能来自 PowerShell 管道传输 Python here-string 时的字符编码问题；没有单独做编码诊断，不能将该原因写成已确认的根因。没有证据表明业务数据库曾因此丢失或被修改。

## 5. 中途故障及恢复：iPhone 的 Tailscale VPN

1. iPhone 微信小程序首页停留「正在检查情侣状态…」，当时用户关闭了所有 PowerShell 窗口；随后恢复 FastAPI，Windows 本地 `GET http://127.0.0.1:18067/health` 返回 `status=ok`。
2. iPhone Safari 初次访问 `https://zhengismworkpc.tail8cb30a.ts.net/health` **超时**。
3. Windows `tailscale status --json` 显示 `BackendState=Running`；`tailscale serve status` 显示 `https://zhengismworkpc.tail8cb30a.ts.net (tailnet only)` → `/ proxy http://127.0.0.1:18067`。
4. Windows 自己通过该 HTTPS 域名访问 `/health` **成功**，说明 Windows 端当前代理和 TLS 路径可用。
5. **只在 iPhone 上**将 Tailscale Disconnected → Connected；随后 Safari HTTPS `/health` **成功**，微信小程序恢复「已连接另一半 ♡」。
6. 本轮**未重新配置 Tailscale Serve、未开放 Funnel、未修改 Windows 防火墙、未清理微信 Storage、未重新绑定情侣**。

**故障研判**：恢复操作指向 iPhone 端 VPN 链路状态问题，但未捕获底层日志，**不能将具体 VPN/DNS 根因写成已确诊**。另外，FastAPI 进程重启可能丢失原先临时注入的微信 AppID/Secret；因为手机成功读取情侣状态，不等于下次会话过期后一定还能自动重新登录。后续遇到 503 时应只检查配置是否已安全加载，不打印密钥内容。

## 6. 核心安全保护与禁止事项

- **禁止碰真实测试 DB 的业务数据**：不删除、覆盖、清空、不对它运行 `alembic upgrade` / 数据迁移或测试类初始化；真实 DB 的绝对路径见第 2 节。
- **禁止为了防重放测试向真实历史 case 发 POST/PATCH**。任何不确定是否提交成功的业务写入，先走合法 GET 查询服务器已保存状态，再决定是否需继续操作；不能因超时就盲目重试。
- **禁止清理微信 Storage、重新绑定情侣、泄露微信 AppID/Secret、OpenID 或 Bearer Token**。不要要求截图或复制任何包含密钥的环境变量原值。
- **禁止擅改 Tailscale Serve / 开启 Funnel / 暴露公网服务**。目前仅私有 tailnet HTTPS，正式发布域名和合规还需独立处理。
- **禁止把临时并发测试目录与原隔离 DB 混淆**：并发测试中的 `btwn_concurrency_*`、`btwn_revision_race_*` 是新建、自动回收的虚构数据文件。
- **切勿凭历史 PID 停进程**。如果以后 FastAPI 不在线，先检查监听和健康状态，再选择最小恢复；保留原 DB 精确 URL。
- **别把审计脚本输出的 `DATABASE_WRITE_OPERATIONS: 0` 解释成全系统绝对没有写入**：它描述的是本轮审计脚本自身未写数据；同时 UI/后台可能存在会话活动。已检查业务表计数及真实 case 状态保持预期。

## 7. 遗留风险、后续 Step 28C 建议

### 7.1 已覆盖与未覆盖的边界

**已覆盖**：重复推荐/最终决定的顺序重放，响应假定丢失后 GET 恢复，顺序重复确认/评分，爱情银行唯一约束，首次推荐和决定的线程同步并发，以及带版本检查的 V1→V2 并发修订。

**尚未证明**：

- 同一伴侣或双方**同时**提交结果确认 / 个人反馈时的竞态和跨连接完整性（目前有顺序防重复测试，但此次未执行专门的并发同字段压测）。
- 双真机弱网下客户端真实网络超时、进程中断、丢失响应等全部故障组合；Step 28B 的并发 HTTP 测试在内置 `TestClient` 中运行，非真实广域网压力测试。
- MySQL / PostgreSQL 等不同数据库后端与多进程、多实例部署下的一致性；本阶段使用 SQLite。
- 微信登录凭证过期后的自动重新登录，以及 AppID/Secret 在后端重启后的持续配置。
- 正式生产部署、微信合法域名与审核、备份恢复、隐私生命周期/安全发布验收。

### 7.2 推荐后续顺序

1. **先固定 Step 28B 交接记录**，不要再次运行已通过的 12 项测试以堆叠进度，也不对原真实决策做任何重复 POST/PATCH。
2. 进入 **Step 28C 的测试范围评审**：先查现有测试及源码，选择最小未覆盖项，尤其是 confirmation / feedback 的并发防重；只用虚构账号和新建临时 SQLite。
3. 若做后续真实双机异常恢复场景，先记录操作前只读基线（计数、真实 case ID 前缀、版本、确认/反馈、爱情银行），测试结束用只读核对验证；对于任何写请求先设计安全回滚/隔离方案。
4. 如需正式部署，另起独立任务设计可靠的后端常驻启动、受保护的 AppSecret 加载、正式域名/合法域名和隐私/备份恢复；**不要混入当前 Step 28B 完成判定**。

## 8. 下一次对话的推荐开场语

> 继续「之间·BTWN / CoupleJudge」，以 `BTWN_Step28B_Handover_2026-11-12.md` 为最新交接。**Step 28B 已 PASS**：iPhone/一加双真机已完成决策只读 UI 均通过；后端隔离自动化 12/12 PASS；真实隔离 SQLite 的最终只读审计 21/21 PASS。真实案例 `这个周末怎么安排`，case ID 前缀 `88e1b641`，`completed`、`option_b`、V1、双方 2/2 确认，私人评价 A=4、B=2，爱情银行仅 1 条（A 支持 B）。中途 iPhone Tailscale 超时已靠手机端 VPN 重连恢复。接下来请先规划 Step 28C 的未覆盖并发/异常恢复场景，每次只给一项安全操作。**禁止对原隔离数据库做写入、重复真实业务 POST/PATCH、清理微信 Storage、修改 Serve 或泄露密钥。**

---

**交接结论**：**Step 28B = PASS / CLOSE**；两部手机的历史决策 UI 与本轮后端隔离重复操作、并发修订保护均按已测试的预期工作；真实隔离 SQLite 经修正后的只读审计确认完整。**这是一份阶段性测试 handover，不是生产上线批准。**
