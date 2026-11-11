# 之间 · BTWN / CoupleJudge — Step 22J 本地双账号异议修订 API E2E 交接检查点

**记录时间：** 2026-11-11（Europe/London）  
**GitHub 分支：** `ccczzzh/CoupleJudge/main`；创建本文件前 HEAD：`05921f3f43cc455ff8780240ead4fac0d875928e`  
**前一检查点：** `docs/CoupleJudge_BTWN_CHECKPOINT_2026-11-10_68065_API_E2E_STEP21D.md`  
**主要任务规格：** `BTWN_Complete_Development_TODO_2026-11-08_revB.md`（P0-A04/A05/A06/A07）  
**结论：** **Step 22A–22J：本地真实 FastAPI + 隔离 SQLite + 合成 A/B 认证会话的异议、修订、归档和重新确认测试 PASS**。**真实 Android+iPhone 双微信账号 E2E 尚未完成**。

## 环境、范围、安全原则

- Windows 项目位置：`E:\Code\Unity Hub\Code\CoupleJudge`；虚拟环境 Python：`E:\Code\Unity Hub\Code\CoupleJudge\.venv\Scripts\python.exe`。
- API 地址：`http://127.0.0.1:18067`（仅本机回环）；服务需显式设置 `COUPLEJUDGE_DATABASE_URL` 指向隔离测试 DB，不用会自动加载旧配置的 `backend/start-dev.ps1`。
- 隔离 SQLite：`C:\Users\Cui\AppData\Local\Temp\BTWN_68065_23d8352eeb31406cba7b54eb7f0925b9\btwn_e2e.sqlite3`。这是**历史测试路径，不保证之后还存在**。测试脚本检查必须在 TEMP 下的对应 BTWN_68065_ 目录且数据库文件存在，`PRAGMA integrity_check = ok`。
- 两个虚构账号 `BTWN_68065_A`、`BTWN_68065_B` 归属同一测试情侣；此前还有独立第三方账号 C（用于权限隔离）。随机生成的 Bearer Token 仅在内存中使用，数据库存 SHA-256 hash，**不得复制输出明文 Token、密钥或真实微信个人数据**。
- **两条决策**：第一条 `BTWN E2E TEST - Weekend plan` 已完成/双方确认/双方私人反馈，保持对照；第二条 `BTWN REVISION E2E - CASE 2` 专供异议修订。各环节只允许一次不可幂等 POST，失败/超时要先 GET 与只读数据库核对，不得盲目重试。

## Step 22A–22J：用户实际贴回的测试输出及结论

| Step | 真实核验结果 | 状态 |
|---|---|---|
| **Step 22 基线** | Couple 1、Decisions 1、confirmations 2、feedback 2、Love Bank 1；`STATUS: PASS` | **PASS** |
| **22A 新建第二条决策** | A `POST /decisions` **201**，`created`、邀请 `pending`；GET **200**，决策数升到 2，第一条及 Love Bank 不变 | **PASS** |
| **22B 邀请** | B 待处理邀请找到第二条；接受邀请 **200**，`accepted`，待办 0，第一条决策不变 | **PASS** |
| **22C-1 A 方案** | A PATCH **200**，`side=A`，方案“周末去美术馆”，理由“想看新展览和室内活动”；B 方案尚空，第一条不变 | **PASS** |
| **22C-2 B 方案** | B PATCH **200**，`side=B`，方案“去郊外骑行”，理由“想去户外运动，享受自然风景”；A 方案不变，数据库正确 | **PASS** |
| **22D 推荐** | A 首次生成 **201**，`keyword_weighted_random`、`recommended`；双方 GET **200** 一致，持久化正确，第一条不变，Love Bank 1。随机结果没被硬编码为某方 | **PASS** |
| **22E 上报结果 V1** | A `POST /outcome` **201**，`option_a`（周末去美术馆），`mutually_confirmed: False`；双方 GET **200** 同步；第一条不变，Love Bank 1 | **PASS** |
| **22F B 异议** | B `POST /outcome/confirmation` 负载 `disputed` → **201**；A/B `disputed_count=1`、共同确认 False；**V1 结果本身未改变**，Love Bank 1 | **PASS** |
| **22G-1 A V1 私人反馈** | A `POST /outcome/feedback` **201**：4 分、`maybe`、`resolved=False`；B 不可读取 A 私人值，异议状态保留 | **PASS** |
| **22G-2 B V1 私人反馈** | B **201**：1 分、`no`、`resolved=False`；A 自己的 4 分不变；双方各只能看自己反馈，`feedback_count=2`，异议保持，第一条不变 | **PASS** |
| **22H 修订 V1→V2** | A `POST /outcome/revision` `expected_revision=1`、`final_choice=option_b` → **200**；新方案“去郊外骑行”，`outcome_revision=2`，双方 GET 一致；旧版私人反馈/异议归档 2 行；新增 outcome_revisions 1 行；新版本确认和私人反馈全部清零；Love Bank 仍 1，第一条不变 | **PASS** |
| **22I-1 A 确认 V2** | A `POST confirmation=confirmed` **201**；确认人数 1、共同确认 False、V2 私人反馈仍空；旧版归档不变，第二条 Love Bank 0、总数 1 | **PASS** |
| **22I-2 B 确认 V2** | B `POST confirmation=confirmed` **201**；确认人数 2、共同确认 True，Love Bank 总数 **2**；新增记录为 **A 支持 B、confirmed_revision=2**；汇总、历史、数据库、旧版归档与第一条决策均正确 | **PASS** |
| **22J 旧版及重复写入** | 六项非法重复操作全部 **409**；所有业务表快照未变；Love Bank 2，OutcomeRevision 1，Archive 2 | **PASS** |

### Step 22F 期间的停服插曲（已安全恢复）

- 一次 Step 22F 脚本在首次 **GET API 预检查**期间遇到 `WinError 10061` / curl (7)（本机端口 `18067` 无服务监听）。当次**未执行异议 POST**。
- 先建议显式绑定隔离 SQLite 重启 FastAPI；随后用户再次运行流程并贴出 `DISPUTE_STATUS: 201`、全部核验 PASS。**不要把这次临时连接拒绝算作业务错误或重复提交成功。**
- 服务重启不保证旧 PID 或临时环境仍然持续；未来需重新检查端口、`/health` 和 SQLite 路径。

## Step 22J 最终实际输出（必须按原样保留）

```text
API_PREFLIGHT: PASS
A_REPEAT_CONFIRMATION_STATUS: 409
B_REPEAT_CONFIRMATION_STATUS: 409
A_STALE_REVISION_STATUS: 409
A_REVISION_WITHOUT_NEW_DISPUTE_STATUS: 409
B_NOT_ORIGINAL_REPORTER_STATUS: 409
A_REPEAT_OUTCOME_STATUS: 409
ALL_INVALID_OPERATIONS_DENIED: True
BUSINESS_TABLES_UNCHANGED: True
LOVE_BANK_RECORDS: 2
REVISION_HISTORY_RECORDS: 1
ARCHIVED_REVIEW_RECORDS: 2
STATUS: PASS
```

具体 6 项被拒绝请求：A/B 二次确认、A 用旧 `expected_revision=1` 强制再修订、A 在 V2 无新异议时修订、非原上报人 B 越权修订、A 重复提交最终结果。脚本运行前对两条决策、双人确认、Love Bank 与版本/归档做严格预检查；每次写入尝试后立即比较所有非 `auth_sessions` 数据表快照。**确认这 6 类在当前已完成状态下不会覆盖业务记录，不代表所有竞态/网络问题已解决。**

## 本轮结束时的数据库业务状态

| 核心对象 | 结束状态 |
|---|---|
| 情侣关系 | 1 对，A/B |
| 决策记录 | 2 条 |
| 第一条决策 | `completed`，V1，option_a，双方 confirmed，A/B 私人反馈分别已保存 |
| 第一条 Love Bank | 1 条，**B 支持 A、V1** |
| 第二条决策 | `completed`，V2，option_b（去郊外骑行），A/B 双方 confirmed，**V2 当前私人反馈尚未提交** |
| 第二条旧版 | 1 条 revision event，记录从 V1 option_a 到 V2 option_b |
| 第二条旧版归档 | 2 条 `outcome_review_archives`，A 4 分/`maybe`，B 异议及 1 分/`no` |
| 第二条 Love Bank | 1 条，**A 支持 B、V2** |
| Love Bank 总数 | 2 条；历史含第一条 V1 和第二条 V2 |
| 第二条当前版本确认 | 2/2 confirmed，`mutually_confirmed=True` |
| 第二条当前版本私人反馈 | 0/2（尚未测试 V2 新反馈写入） |

## 未完成项与风险（不可标记为 release PASS）

1. **真机 A05：** 尚未使用 Android+iPhone、两个真实微信测试账号、正式/可配置测试网络，把邀请、方案、推荐、异议、V2、双方确认、私人反馈、Love Bank 的完整 UI 全链路录屏验证。合成 API 会话 **不是**微信 code-to-session 测试。
2. **A06 断网及并发：** 故障/ACK 丢失后的 GET 回查、客户端点击重复、前后台切换、冷启动、logout/login 交错和 MySQL/并发数据库冲突仍需单独检验。
3. **既有 Step 6.80.64 结论：PASS WITH KNOWN RISK**；偶发一次逻辑动作造成双 HTTP POST 的底层原因未确定。现在的重复 409 拒绝仅降低部分业务副作用风险，**不是根因关闭**。
4. **A04/A07：** 更多跨情侣 IDOR、旧版/并发边界、全部后端测试回归、Taro 构建检查及真实设备 smoke 尚未用本轮证据覆盖。
5. **P0-B 到 P0-G：** 解绑、数据导出/删除和隐私生命周期，MySQL 迁移/备份/恢复，正式 TLS/密钥/域名，微信平台合规、受控内测、RC/生产放行全部仍有未完成事项。

## 恢复时建议的下一步（一次一项、只读核实先行）

- **Step 23A 建议：先做当前 V2 反馈相关的只读 DB/API 基线核验**，确认第二条已双人确认而反馈 0/2，老归档仍在，再分别单次 POST A/B 的 V2 私人反馈并检查仅本人可见、V1 归档不变且 Love Bank 仍 2。此环节能补足版本隔离完整生命周期。
- 再进一步处理计划里的 P0-A05/A06：真实微信测试账号与设备/合法 HTTPS 测试域名检查，断 ACK 及 GET 恢复，避免重复 POST。
- 每次 Windows PowerShell 一次一条安全动作；收到用户输出再进入下一步；不得让用户对一个未知是否已成功的 POST 盲目重试。
- 不修改本机项目、正式数据库、真实微信凭证。只有经过确认/验证后再决定 Git pull、下一批提交或配置变更。
- **本次 GitHub 变更只添加这份 Markdown 交接记录；不改源代码和 TODO 勾选。**

**结束：Step 22J API E2E PASS；Step 23 与真正两台手机联调尚未开始。**
