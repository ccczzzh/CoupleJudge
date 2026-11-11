# 之间 · BTWN / CoupleJudge — 本地 API E2E Step 23C 私人反馈版本隔离收尾检查点

**记录日期：** 2026-11-11（Europe/London）  
**目标分支：** `ccczzzh/CoupleJudge/main`  
**本文件创建前最新 main HEAD：** `43aef341a90420d9ec758116a564402a7dba8899`  
**上游交接：** [Step 22J 检查点](CoupleJudge_BTWN_CHECKPOINT_2026-11-11_68065_API_E2E_STEP22J.md)；更早 Step 21D 检查点见 `CoupleJudge_BTWN_CHECKPOINT_2026-11-10_68065_API_E2E_STEP21D.md`  
**开发 TODO：** `BTWN_Complete_Development_TODO_2026-11-08_revB.md`  
**判断：** **Step 23A–23C 全部 PASS（Windows 本地 API + 独立测试 SQLite + 合成 A/B 会话）**；**不等于双真机微信 E2E 或生产发行批准**。

## 测试环境及不变性边界

- 后端 API：`http://127.0.0.1:18067`；用户本机路径：`E:\Code\Unity Hub\Code\CoupleJudge`。
- 历史隔离数据库位置：`C:\Users\Cui\AppData\Local\Temp\BTWN_68065_23d8352eeb31406cba7b54eb7f0925b9\btwn_e2e.sqlite3`。文件是临时的，**未来恢复先验证存在、路径合法、`PRAGMA integrity_check` 和 API 实际绑定**，不得凭旧路径假定服务仍正常或打开真实 DB。
- 测试用户 `BTWN_68065_A` 和 `BTWN_68065_B`，共享一个虚构情侣关系；已经有两条隔离决策，第一条已完成（V1），第二条 `BTWN REVISION E2E - CASE 2` 从 V1 被 B 提异议并由 A 修订到 V2（见上一个 Step 22J 检查点）。
- 所有脚本在 POST 前进行 SQLite/ORM、A/B 身份、版本和 API GET 预检查；每次私人反馈仅单次 POST；认证 Token 随机创建、数据库保存 hash，未记录明文 Token。
- **23C 是业务只读审计**（GET + SELECT）；为了身份验证向隔离数据库新增临时 `auth_sessions`，比较前后所有非 `auth_sessions` 业务表快照一致。**没有操作真实用户、真实微信凭据、本机 Git 或生产 DB**。

## Step 23：实际观察结果

| 步骤 | 真实输出及检查点 | 结论 |
|---|---|---|
| 23A 基线 | `ORIGINAL_CASE_INTACT: True`、`V2_READY_FOR_NEW_FEEDBACK: True`、`V1_FEEDBACK_ARCHIVED: True`、`REVISION_CHAIN_CORRECT: True`、`LOVE_BANK_RECORDS: 2`、`STATUS: PASS`。V2 双方已确认但反馈尚未提交 | **PASS** |
| 23B-1 首次尝试（脚本路径误拼接） | GET preflight PASS，`A_V2_FEEDBACK_STATUS: 404`，错误 URL 是 `/api/v1/decisions/{case_id}/outcome/reviews/feedback`，而正式接口是 `.../outcome/feedback`；为**测试脚本错误**，不得视为后端目标接口 404，也没有自动重试 | **脚本错误，未提交** |
| 23B-1 错误后安全核查 | 只读 DB：`DATABASE_INTEGRITY: ok`、`OUTCOME_REVISION: 2`、`FINAL_CHOICE: option_b`、`A_V2_FEEDBACK_NOT_SUBMITTED: True`、`B_V2_FEEDBACK_NOT_SUBMITTED: True`、`V1_ARCHIVED_REVIEWS: 2`、`LOVE_BANK_RECORDS: 2`、`STATUS: PASS` | **恢复基线 PASS** |
| 23B-1 正确路径重提 A V2 反馈 | `API_PREFLIGHT: PASS`、`A_V2_FEEDBACK_STATUS: 201`，A 当前评分 5/`yes`/`resolved=True`；B 无法查看 A 评分，确认状态不变，旧归档不变，除目标 A 当前 review 外业务表均不变，Love Bank 2、`STATUS: PASS` | **PASS** |
| 23B-2 B V2 反馈 | `API_PREFLIGHT: PASS`、`B_V2_FEEDBACK_STATUS: 201`；B 当前评分 3/`maybe`/`resolved=True`；A 评分 5/`yes` 保留，双方隐私隔离，2/2 共同确认不变；旧归档和除目标 B review 外业务表均不变，Love Bank 2、`STATUS: PASS` | **PASS** |
| **23C 最终审计** | DB 预检查 PASS；第一条决策、第二条 V2 反馈、V1 归档、修订链、Love Bank 支持方向正确；双方 /reviews API 200 仅含自己的评分；共享 /outcome 及 Love Bank 响应不含私人评分；所有业务表前后不变；`STATUS: PASS` | **PASS** |

### Step 23C 用户实际粘贴输出（原样保存）

```text
DATABASE_PREFLIGHT: PASS
ORIGINAL_CASE_CORRECT: True
V2_CURRENT_FEEDBACK_CORRECT: True
V1_ARCHIVES_CORRECT: True
REVISION_HISTORY_CORRECT: True
DATABASE_LOVE_BANK_CORRECT: True
A_REVIEWS_STATUS: 200
B_REVIEWS_STATUS: 200
API_PRIVATE_FEEDBACK_ISOLATED: True
SHARED_OUTCOME_PRIVATE: True
LOVE_BANK_SUMMARY_CORRECT: True
LOVE_BANK_HISTORY_CORRECT: True
LOVE_BANK_EXCLUDES_PRIVATE_FEEDBACK: True
BUSINESS_TABLES_UNCHANGED: True
STATUS: PASS
```

## 阶段结束后可恢复的业务状态（由本轮实测支持）

| 对象 | 当前状态 |
|---|---|
| 测试情侣 | 1 对，A/B |
| 决策 | 2 条（第 1 条保持 V1 completed；第 2 条 V2 completed） |
| 第 1 条确认 | A/B 均 confirmed |
| 第 1 条当前私人反馈 | A 5 分、B 2 分（独立隔离） |
| 第 1 条 Love Bank | 1 条，B 支持 A，`confirmed_revision=1` |
| 第 2 条 V1 最终方案 | `option_a`“周末去美术馆”，后因 B 提异议被修订 |
| 第 2 条 V1 私人反馈历史归档 | 2 行：A 4 分/`maybe`/`resolved=False`；B `disputed`、1 分/`no`/`resolved=False` |
| 第 2 条修订事件 | 1 行：`old_choice=option_a` → `new_choice=option_b`，由原上报人 A 修订 |
| 第 2 条 V2 最终方案 | `option_b`“去郊外骑行”，A/B 均 confirmed |
| 第 2 条 V2 当前私人反馈 | A 5 分/`yes`/`resolved=True`；B 3 分/`maybe`/`resolved=True` |
| 第 2 条 Love Bank | 1 条，**A 支持 B**，`confirmed_revision=2` |
| 总 Love Bank | **2 条**，各自支持方向/版本均正确，不能因 feedback 新增而重复计数 |
| 数据隔离 | 对方无法通过 /reviews、共享 /outcome、Love Bank 汇总及历史读取本人之外的私人满意度 |
| 审计行为 | Step 23C 不改业务表；仅合成临时认证会话写入隔离 DB |

## 范围局限与仍待 P0 完成项

1. **Step 6.80.65 真正双真机 E2E（A05）仍未完成**：本轮用户 A/B 是数据库合成账户，不是 Android+iPhone 两个真实微信登录身份；未验证 Taro UI 全链路、扫码/邀请操作、真实微信 JSAPI、TLS/合法域名、弱网、前后台与跨设备一致性。
2. **6.80.64 既有结论为 PASS WITH KNOWN RISK**：之前观察到一次逻辑动作可能产生两个 HTTP POST 或 ACK 丢失，根因尚未确认。历史 Step 22J 的重复 409 检查不等于网络层根因已经修复；未来重点做 GET 先读后恢复和真实手机重复副作用检查。
3. **未完成 A06/A07 和数据库并发覆盖**：实际双客户端断 ACK/超时、重复点按、logout/login 交错、MySQL CAS/唯一约束、完整后端回归、Taro 构建及 Android+iPhone smoke 未在 Step 23C 重新测过。
4. **P0-B 到 P0-G 发行阻塞项仍在**：解绑、注销、删除/导出及隐私保留策略，MySQL 数据迁移/备份/回滚，正式部署和 HTTPS，微信平台审核及安全合规，受控内测，发行候选 RC 及上线批准均不能因本轮本地 API PASS 而勾选。
5. 仅检查了已知测试状态的当前权限/反馈展示，不应宣传覆盖任意恶意并发/跨情侣/越权读历史归档；旧版归档为服务端内部记录，不应随意新增对伴侣公开访问。

## 建议下一步（Step 24，按一命令一步推进）

1. 在 Windows **只读检查**本地 Git 分支、工作树、HEAD、是否已包含新增 GitHub checkpoint；避免对未提交本地文件执行覆盖/reset，也不应直接假定 Git 已同步。
2. 之后再按 P0-A05 前置条件核对 Android 与 iPhone 两个真实测试微信账号、微信 DevTools 和小程序构建状态、后端进程以及可用的**隔离测试** HTTPS 请求域名；任何公网调试不应指向真实用户 DB。
3. 按真实设备逐步联调后再继续 P0-A06 弱网/重发/ACK 丢失、A07 完整回归/发布阻塞排查。测试必须有实际录屏/可核验记录，不能将本轮合成 HTTP 测试直接记作真机 PASS。
4. 保持一次一条安全 PowerShell 动作；不可重复的 POST 失败或超时，先通过 GET/只读 DB 核实，再决定下一步。
5. **本次 GitHub 只新增此 Markdown 检查点**，不改现有应用源码、不勾选 TODO、不操作任何生产 DB、Secret 或真实微信身份。

**交接结束状态：本地 API Step 23C PASS；真正微信双真机端到端验收与发行 P0 工作仍未完成。**
