# 之间 · BTWN / CoupleJudge — Handover 检查点：Step 6.80.65 的本地 API E2E 至 Step 21D

**记录日期**：2026-11-10（Europe/London）  
**基准分支**：`ccczzzh/CoupleJudge/main`；文档创建前 HEAD `3bd0454d93783eb49791634c43504108e6038dd6`  
**上一检查点**：`docs/CoupleJudge_BTWN_CHECKPOINT_2026-11-10_68065_PRE_E2E.md`（至 Step 11）  
**总 TODO**：`BTWN_Complete_Development_TODO_2026-11-08_revB.md`  
**关键区别**：本次是 Windows 本地 FastAPI + 临时隔离 SQLite + 虚构账号 A/B/C；**不是真实 Android+iPhone 或真实微信登录 E2E**。

## 环境与数据边界

- 项目本机路径：`E:\Code\Unity Hub\Code\CoupleJudge`，测试 Python：`.venv\Scripts\python.exe`。
- 本轮临时测试 DB：`C:\Users\Cui\AppData\Local\Temp\BTWN_68065_23d8352eeb31406cba7b54eb7f0925b9\btwn_e2e.sqlite3`。创建后检查 `integrity_check: ok`，11 张表、0 行；后续逐项仅使用此隔离 DB。临时目录可能被清理，不保证再次交接时仍在。
- FastAPI 本地 `127.0.0.1:18067`，启动时 PID 12772；PID 和 PowerShell 环境变量非长期保证。没有使用会加载旧 `.env` 的 `backend/start-dev.ps1`，没有本轮公网隧道。
- Token 在每次测试运行时随机生成，数据库只储存 SHA-256 hash；不向记录输出明文 Token。所有业务写入前核验临时 DB 路径与预期状态，出现超时/报错禁止盲目重发 POST。
- 先前 `backend/tests/test_http_idor.py` 内存 SQLite 专项回归 **14/14 PASS**；见上一检查点。本轮是实际运行本地服务的 HTTP 测试。

## Step 12–20：正常业务路径 — 用户输出全部 PASS

| Step | 测试内容与真实观测 |
|---|---|
| 12 | 合成会话读取 `GET /api/v1/decisions` 得 `API_STATUS: 200`、`DECISION_COUNT: 0`，确认服务能查询指定临时 DB |
| 13 | A 创建情侣邀请码 **201**，B 接受 **200**；A/B `GET /couples/me` **200**，同一 Couple ID |
| 14 | A 创建决策 **201**，状态 `created`、邀请 `pending`；GET **200**，数据库 1 条决策 |
| 15 | B 待办找到邀请，接受邀请 **200**、`accepted`；接受后待办数量 0 |
| 16 | A、B 各自 PATCH 方案/理由 **200**，归属 `side: A/B` 正确；双方读取一致，数据库持久化正确 |
| 17 | 首次生成共同建议 **201**、`keyword_weighted_random`、`recommended`；双方 GET **200** 一致，持久化正确 |
| 18A | A 选择 `option_a` 记录最终结果 **201**；双方 GET **200** 一致；共同确认 False，Love Bank 0 |
| 18B-1 | A 提交结果确认 **201**，确认人数 1，`mutually_confirmed: False`，Love Bank 0 |
| 18B-2 | B 提交结果确认 **201**，确认人数 2，`mutually_confirmed: True`，Love Bank 恰好 1 条，**B 支持 A**，修订版本 1 |
| 19A | A 提交私人反馈（评分 5、`yes`、已解决）**201**，仅 A 可见自己的反馈；B 不可读 A 评分，Love Bank 仍 1 |
| 19B | 用户曾误贴 19A 输出，因此先只读检查确认 A 已提交、B 未提交；其后 B 提交不同反馈（评分 2、`no`、未解决）**201**。双方仅能读自己的反馈；共同可见反馈人数 2；`/outcome` 不泄露私人评分；Love Bank 仍 1 |
| 20 | A/B Love Bank 总览一致；最近 30 天统计正确；历史 1 条、B→A、修订 1；统计响应无私人反馈字段；所有检查 PASS |

**区分**：共有结果及双人确认 ≠ 个人满意度公开；本轮私人反馈独立保存和读取。

## Step 21：异常请求、安全边界 — 用户输出全部 PASS

- **21A 重复 POST**：重复生成推荐与重复提交结果分别返回 **409/409**；业务表快照未变；Love Bank 1 条。
- **21B-1 第三方 C 非法 GET**：C 已认证但无情侣/决策；读取 A/B 决策、推荐、结果、私人 reviews、约束和 Love Bank 总览/洞察/历史等 **8 个受保护接口全部返回 404**；业务表未变。
- **21B-2 第三方 C 非法写入**：伪造创建他人情侣决策、改方案、改约束、重新生成、结果提交、接受邀请、结果确认、私人反馈、结果修订等 **9/9 返回 404**；每次操作后业务表快照不变。
- **21C 身份认证**：无 Token、格式错 Token、未签发 Token、过期 Token 都返回 **401**，有效 Token **200**；`POST /auth/logout` **204**，撤销后同 Token **401**；数据库撤销字段正确，所有非 auth_sessions 的业务表不变。
- **21D 完成决策的禁止重复写入**（本文件最新检查点），实际 PowerShell 输出：

```text
API_PREFLIGHT: PASS
A_REPEAT_CONFIRMATION_STATUS: 409
B_REPEAT_CONFIRMATION_STATUS: 409
A_REPEAT_FEEDBACK_STATUS: 409
B_REPEAT_FEEDBACK_STATUS: 409
B_REPEAT_INVITATION_ACCEPT_STATUS: 409
A_CHANGE_COMPLETED_PROPOSAL_STATUS: 409
B_CHANGE_COMPLETED_CONSTRAINTS_STATUS: 409
A_REVISION_WITHOUT_DISPUTE_STATUS: 409
ALL_REPEAT_OPERATIONS_DENIED: True
BUSINESS_TABLES_UNCHANGED: True
LOVE_BANK_RECORDS: 1
STATUS: PASS
```

21D 为八项预期拒绝且数据库快照逐次检查；只在隔离 DB 新建临时认证会话；业务数据未改变。**没有异议时修订被拒绝**不能当作异议后的正常修订路径已验证。

## 尚未通过 / 不可推断已解决

1. **Step 6.80.64：PASS WITH KNOWN RISK**。历史特定回归 27/27 已完成，但偶发“一次逻辑提交对应两个 HTTP POST / ACK 丢失”底层原因仍未明确。409 保护证明已测试状态不能被重复覆盖，**不能证明根因修复**。
2. **真实 Step 6.80.65 Android+iPhone / 两真实微信测试账号 / 真实 HTTPS / 弱网 / 会话切换 / UI 全流程**尚未执行；合成 API 用户不可当成真机验收。
3. **结果有异议 → 原上报人修订 → 旧确认与私人评分归档 → 新修订重确认 → Love Bank 不误统计**尚未走正向 API 流程。
4. 生产放行阻塞包括隐私生命周期（解绑/删除/导出）、完整 IDOR/会话矩阵、MySQL 迁移与备份回滚、正式 TLS/微信域名配置审核、部署监控和真实双机内测。

## 下一步执行规则

- 从 **Step 22：独立的正向异议修订 E2E** 继续。必须在**同一隔离临时 DB**内创建第 2 个新测试决策，保留第 1 个已完成决策及 1 条 Love Bank 记录，作为不受影响对照；逐步验证邀请、方案、推荐、结果、B 异议、A 修订、版本归档、重新确认与新旧反馈隔离。不要对第 1 个已共同确认的决策强行创造异议。
- 任何新任务前重新验证 Git 干净、临时 DB 文件、正在运行的服务绑定与数据库状态，避免关闭 PowerShell 后误连真实 `.env`。
- 仍按用户习惯 **一次一条 PowerShell 命令**，用户贴实际输出后继续；出现超时或报错先只读核对，禁止自动重试非幂等 POST。
- 本次 GitHub 提交仅是**新增 Markdown 检查点**，没有修改源码、旧数据库、本机 Git 或凭证。后续本机在工作区干净时安全 `git pull --ff-only origin main` 才能看到此文件。

**结束状态：Step 21D PASS；Step 22 和真正的双手机 E2E 均未开始。**
