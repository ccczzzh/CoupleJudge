# 之间 · BTWN — 开发交接与下一步优先级

**品牌口号：让理解比输赢更重要。**  
**快照日期：2026-10-23（英国时间）**  
**最后完成：Step 6.80.27（A/B 方案归属与推荐文字一致性）**  
**下次开始：Step 6.80.28（前端身份语言与建议展示优化）**  
**最后完整后端回归：192/192 OK；47.969 秒。**  
**状态：开发内测，未正式公开发布；本地代码/文档是否推送 GitHub 尚待本机确认。**

## A. 一分钟摘要

「之间 BTWN」（旧名“更连接 / CoupleJudge”，仓库名 `ccczzzh/CoupleJudge` 不变）已具有可工作的微信双人决策主流程：登录/情侣绑定 → 决策邀请（B 前台全局弹窗）→ 独立提交 → 普通或高级条件随机建议/安全分流 → 最终结果 → 独立确认/异议修订 → 爱情银行。Android 与 iPhone 两个真实微信账号已反复验收推荐结果一致；旧有爱情银行历史累计 2、方案 A 0、方案 B 2。2026-10-23 最新增强包括安全后端保护、结构化随机仍抽选、简化展示、默认快速表单、Android 布局压缩、Logo 28.8KB 及修复 `80051` 真机上传问题。

**当天最后查明：** 「测试：具体条件」的发起者是绑定的 Partner **B**；其数据库 `option_a` 与推荐页显示 A 内容一致。**程序没有交换 A/B**。容易混淆的原因是“谁发起邀请”与“绑定时谁属于 A/B”并不等同；下一轮做前端可读性改善即可。

## B. 已经完成了哪些（验收证据）

### 2026-10-22 及此前的成熟主流程

1. **真实微信登录 + 情侣绑定**：iPhone/Android 两个真实账号，独立会话；情侣邀请和决策邀请为不同概念。
2. **独立方案/理由**：当前登录账号提交本人一侧，后端验证身份；不在前端伪造 A/B 归属。
3. **一次性规则推荐**：已有普通词典加权随机 `keyword-random-v0.1` 双端一致；用户刷新不是重新随机。
4. **结果闭环**：一方记录结果、双方独立认可或反对；反对后修订版本，再重新确认；详细私人反馈互不覆盖。
5. **爱情银行**：两条已有案例，双方认可 2/2 后计数；iPhone/Android 累计 2，A0、B2，历史两条一致。不要为了测试再写入这些历史案例。
6. **首页与「我的」**：决策/爱情银行 Tab 跳转，账号和情侣关系、退出/恢复的基础 UI 均验收。

### 2026-10-23 逐步完成的 Step

| Step | 范围 | 实测/自动化证据 |
|---|---|---|
| **6.80.19** | 安全警告独立推荐页，不诱导随机折中或直接提交结果 | 风险测试「他不让我出门」页面成功，规则 `rules-v1.1-safety` |
| **6.80.20** | 全局决策邀请弹窗：轮询、接受/拒绝、二次确认，接受直达填写 | 用户真实操作各功能通过 |
| **6.80.21** | `decision_outcomes.py` 服务端安全拦截 | 新增 6 个专项 OK；后端总 **184/184** OK |
| **6.80.22** | `my-proposal/index.tsx` 可选结构化预算/时间/标签 UI | Android 真机输入与两人真实提交 |
| **6.80.22.1** | `decision_recommendations_v2.py` 由硬性可行性淘汰改为随机 + 约束提醒 | 8 个新增专项 OK；旧 V2 测试适配后总 **192/192** OK；两手机都显示方案 B |
| **6.80.23** | `decision-recommendation/index.tsx` 普通推荐界面隐藏内部概率/词权重/规则版本，安全卡片独立保留 | 普通/安全页面各有截图 |
| **6.80.24** | Android「我的方案」高级条件的字体、布局、标签紧凑化 | 真机截图通过 |
| **6.80.25** | 默认快速填写；高级条件仅选用时手动展开 | 展开收起 UI 已验证 |
| **6.80.26** | 快速模式无条件随机 | A/B 各自保存，两手机读相同方案 A |
| **6.80.27** | 数据库只读对照 A/B 归属 | 发起人 Partner B，推荐 A 文字与 `option_a` 一致 |

### 本日环境修复

- **重复 Uvicorn/503**：清理后只运行 `backend/start-dev.ps1`，加载真实本地环境后 FastAPI `/api/v1/couples/me` 返回已认证 200。
- **Taro watcher 文件替换瞬态错误**：曾在覆盖 `index.tsx` 的中间瞬间报文件不存在；最新最终显示 `Webpack Compiled successfully`。如新编译继续报错再调查，不把中间报错当成功。
- **微信真机调试包体**：`80051 source size 2056KB > 2MB`，检查 `dist` 大文件后把 `frontend/src/assets/couplejudge-logo.png` 压缩为 28.8KB；用户实测真机调试成功、Logo 仍清晰。原始 335.2KB 和中间 132.3KB 的备份保存在**仓库根目录本地**，不要误推送。不能直接编辑 `dist`。
- **品牌视觉**：产品对外名称「之间/BTWN」，恢复原有 UI 字体、双行左对齐；继续使用双色爱心及原配色。GitHub 旧 README、`frontend/package.json` / project config 可能含旧品牌，以**实际本地文件和未来品牌清查**为准。

## C. 开发状态：完成 vs 未完成

| 模块 | 目前达到的状态 | 尚需继续的点 |
|---|---|---|
| 登录/情侣绑定 | 本地内测基本通过 | 生产会话安全、旧令牌 401、删除与解绑 |
| 全局邀请 | 前台实际操作通过 | 后台推送未实现、轮询节流、断网/竞态 |
| 普通随机 | 真机双端一致通过 | 弱网、重复写、旧版本重放更多验证 |
| 高级条件随机 | 双人、均有条件但不满足仍抽取并提醒通过 | 单方启用卡住、撤销功能缺失、输入边界和提示优化 |
| 安全分流 | UI、规则和服务层测试通过 | HTTP 409 API 绕过集成、越权、更多真实攻击路径 |
| 决策/结果/爱情银行 | 两条历史成果及回归通过 | 并发确认/修订、恢复、隐私安全审查 |
| 页面视觉 | 首页、我的、方案、推荐均已本地验收 | A/B 身份语言、更多宽度、键盘、长文本/空态 |
| 正式发布 | **未开始生产交付验收** | HTTPS、DB、备份/恢复、隐私合规、微信审核等 |

## D. 下一步需要做什么，哪些优先？

### 第一优先（下一次开发回合）：Step 6.80.28 — A/B 用户理解

**原因：** Step 6.80.27 证明数据库和推荐映射正确，但“发起人=方案 A”是容易误会的假设。用户不必理解内部身份编号才能操作。

**建议逐步进行：**

1. 先从用户电脑读取**最新版** `frontend/src/pages/decision-recommendation/index.tsx`（本地 6.80.23 版本），并核对 `frontend/src/services/decision-api.ts`、`frontend/src/pages/decisions/index.tsx`、`frontend/src/pages/my-proposal/index.tsx`。
2. 设计 UI：推荐卡主句「这次，我们试试这个选择 ♡」，突出抽中的方案正文，A/B 只作小字附注或在需要时显示；决策详情展示「我提出的／对方提出的」，必须通过本人身份真实映射而不是把 `created_by` 当 A。
3. 保留推荐 `strategy`、服务端随机抽样、版本与历史结果不变；普通/结构化/安全路径都要能显示。
4. 微信开发者工具与 A/B 双手机看同一条**已存在**案例，验证不会交换本人与对方；无需再次创建测试或重复抽签。

**完成判定：** 真实 A/B 双账号视角展示正确；推荐仍以同一个持久化结果为准；安全页面仍无普通最终决定按钮；Taro 编译和手机操作均正常。

### 第二优先（功能正确性 P0）：安全/身份/状态

- **HTTP 409 安全拦截**：用**隔离测试数据**，验证后端即使跳过前端也拒绝提交安全案例；不影响原两条已共同认可的爱情银行记录。
- 登录注销旧令牌确实无效（401）；IDOR 跨情侣/陌生用户访问; 个人反馈必须私密。
- 两手机并发发起/接受/生成/确认与断网重试；不重复抽签、不产生重复结果、修订不混同旧版本。
- 高级条件单方启用后的待办与撤销方案，目前 UI 隐藏不能删除后端记录；不同币种与缺少金额仍需要合法校验。

### 第三优先（体验 P1）：完善产品可用性

- 补充字词、状态提示、长文本、页面刷新、无网络、手机键盘、错误态、可访问性等。
- 逐项处理用户可见的旧品牌文案。**旧仓库目录/数据库/route 暂不改名**，以免引入破坏性迁移。
- 更具体但不生硬的预算超限提醒；完整算法原因仍不展示给普通用户。
- 评估微信订阅消息作为未来真正的后台邀请通知；现阶段只有前台 15s 轮询。
- 品牌相关英文 `README.en.md` 应另行同步；依赖包/包体安全检查与代码质量整治。

### 必须在公开发布前完成（Release Gate；P0 阻断）

- 生产 API 部署/HTTPS/微信合法域名/监控/备份/限流/日志脱敏。
- 正式数据库的安全迁移和恢复演练；不能用内网 HTTP+开发 SQLite 直接上线。
- 隐私政策、个人数据保护、账户删除/注销、解绑、导出/删除、留存期限、微信审核合规。
- 安全漏洞和权限测试、完整双人异常场景、真机/弱网回归及提审材料。

## E. 本地环境恢复（供下一次会话）

**项目路径**：`E:\Code\Unity Hub\Code\CoupleJudge`  
**私有 GitHub**：`ccczzzh/CoupleJudge`；默认分支 `main`  
**开发数据库**：`backend/instance/couplejudge_dev.sqlite3`，**不可误删或提交**。

**启动前检查端口**：

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
  Select-Object LocalAddress,LocalPort,OwningProcess
```

**后端 PowerShell（只启动一份）：**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

**Taro/CMD（另一个终端）：**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

**完整 Python unittest：**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
$env:PYTHONPATH=(Resolve-Path ".\backend").Path
& ".\.venv\Scripts\python.exe" -m unittest discover -s ".\backend\tests" -p "test_*.py" -v
```

`frontend/.env.development` 的 `TARO_APP_API_BASE_URL` 上次是 `http://192.168.1.126:8000`，只代表上次 LAN 地址；若新网络 IP 变了需核对并重启 Taro。开发工具项目 `frontend` → `dist/`。API 冒烟 200 不等于真实 DB 授权成功，要观察已认证 `/couples/me` 的 HTTP 200。

### 特别注意避免的历史错误

- **不要**把 `backend/app/models/decision.py` 误当作路由 `backend/app/api/decisions.py` 覆盖。
- **不要**从远程旧代码覆盖今天本地已运行的 `my-proposal/index.tsx`、`decision-recommendation/index.tsx`、`app.ts`、`decision_recommendations_v2.py` 等。
- **不要**因为推荐内容和计划文案不一致就改数据库；先查发起人的 Partner A/B 绑定身份，确认真实输入。
- **不要**在 `$env:PYTHONPATH` 未设好的情况下随意判断单元测试导入失败。
- **不要**运行 `python -c $script` 传多行含中文的 PowerShell here-string：引号可能被命令行解析；此前用临时 `.py` 文件只读运行成功。SQLite 只读 URI `mode=ro`，防止意外建库。
- `80051` 上传包过大时先检查真实 `dist` 文件，保留 SVG/PNG 正版图备份；不直接删除任意运行库。
- 不把前台 15 秒轮询宣传成系统通知。

## F. GitHub 交接与状态提醒

**远程检查（本次整理时）：** GitHub `main` 上的 README/TODOLIST 最新标记是 2026-10-22 / Step 6.80.18；远程 `frontend/app.config.ts`、`package.json` 等可仍有旧品牌。**本次只生成可覆盖文档，没有向 GitHub 直接 Commit 或 Push。**

本次文件应放：

- `README.md` → 仓库根目录（覆盖旧 README）
- `TODOLIST.md` → 仓库根目录（覆盖旧 TODOLIST）
- `docs/CoupleJudge_DEV_HANDOFF.md` → 仓库 `docs/`（覆盖旧交接）
- `GITHUB_UPDATE_SUMMARY_2026-10-23.md` → 可保存在根目录或仅作为 GitHub Desktop 的提交备注（不一定需要将此文件本身提交）

建议在 GitHub Desktop 先**查看全部 Changes**、仅选择源代码/文档需要提交的文件；当前本地提交、远程落后与敏感文件均需核对。禁推 `.env`、数据库、`.venv`、真实私密案情、logo 高清/中间备份和临时日志。**Commit != Push**；推送成功后到远程 `main` 核查文件。

## G. 下次会话第一句话（直接复制即可）

> 请继续开发「之间 · BTWN」（旧名更连接 / CoupleJudge，私有仓库 `ccczzzh/CoupleJudge`，Windows 路径 `E:\Code\Unity Hub\Code\CoupleJudge`）。今天 **2026-10-23** 最后完成 **Step 6.80.27**，已通过双手机推荐一致、数据库只读 A/B 字段核对（发起者属于 Partner B，但推荐 option A 映射完全正确）。主要主链路、安全专属界面和后端拦截、全局邀请弹窗、快速/高级结构化随机都已真机验收；192/192 后端测试通过。Logo 已压到 28.8KB 并恢复微信真机调试。下一步 **Step 6.80.28**：推荐主标题突出真实方案文本，优化「我的方案/另一半的方案」语言，避免把决策发起人理解为 A；不改数据库、不重算已经保存的推荐。请先看最新 README、TODOLIST、`docs/CoupleJudge_DEV_HANDOFF.md`，并核对**本机最新源码**，不要直接用 GitHub 旧文件覆盖。每次给一个小步骤，若需要改文件则提供完整可覆盖代码和唯一绝对路径。GitHub Commit/Push 尚待确认。

---

*这是一份可执行的开发交接，不构成生产上线报告或安全审计结论。*
