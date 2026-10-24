<p align="center">
  <a href="./frontend/src/assets/couplejudge-logo.png">
    <img src="./frontend/src/assets/couplejudge-logo.png" alt="之间 BTWN — 双色爱心 Logo" width="132" />
  </a>
</p>

<h1 align="center">之间 · BTWN</h1>
<p align="center"><strong>让理解比输赢更重要</strong><br/>帮助情侣独立表达、共同讨论并记录共同认可的选择的微信小程序。</p>
<p align="center"><strong>状态：</strong>Development Preview / 本地开发与双真机内测，未正式公开发布</p>

> **最新文档：2026-10-23（Europe/London）｜已验收至 Step 6.80.27｜下一步 Step 6.80.28。**  
> **最近后端完整回归：192/192 `unittest` 通过，47.969 秒。** 最近的纯前端排版修改之后未声称重新运行该套后端测试。  
> **来源与边界：** 以用户今日 PowerShell 日志、Android/iPhone/微信开发者工具截图及实际操作反馈为准，并参考 GitHub `main` 上的现有代码/文档。**本地已覆盖和验收 ≠ 已提交或推送 GitHub**；GitHub `main` 的 README 截至本文整理时仍为 2026-10-22 / Step 6.80.18。远程旧代码可能滞后；涉及源码要以本机已验证版本为准。

## 目录

1. [项目定位与命名](#brand)
2. [今日进展总览](#milestones)
3. [核心功能与状态](#features)
4. [决策流程与规则](#rules)
5. [技术架构与目录](#architecture)
6. [Windows 本地启动](#run)
7. [测试与设备验证](#tests)
8. [API 概览](#api)
9. [待完成与发布门槛](#pending)
10. [安全与仓库同步](#security)

<a id="brand"></a>
## 1. 项目定位与命名

**中文品牌：之间｜英文品牌：BTWN｜品牌口号：让理解比输赢更重要。**；旧名称「更连接 / CoupleJudge」属于历史代码名、仓库名或部分仍待替换的技术字符串，不再是正式的用户可见品牌。**仓库、文件目录、API 路由及数据库名暂不重命名**，以免破坏既有引用。首页中文在上、英文在下并左对齐；字体恢复原有协调的 UI 字体；保留原有双色爱心 Logo、浅蓝/柔粉、简洁温和的视觉风格。

产品边界：主要服务情侣间的**日常、低风险共同决策**。两个真实微信账号独立填写方案及理由，系统提供一次规则建议，最终由双方自主选择并分别确认；只有 `mutually_confirmed=true` 的结果才能计入「爱情银行」。**推荐 ≠ 裁决；A/B ≠ 输赢、性别或“谁发起”。**

- 普通规则是关键词词典匹配、加权随机与可选条件提示，**不是**已实现完整语义理解的大模型。
- 性别、爱情银行历史、过去的让步次数、私人满意度**不参与**权重计算。
- 安全风险（暴力、威胁、胁迫等）优先触发 `safety_support`，不走娱乐化随机分支。仅凭关键词不能确诊或核实真实危险；用户安全始终优先。
- 已保存的推荐只生成一次；重复打开页面读取同一结果，不应重新抽签。

<a id="milestones"></a>
## 2. 最新进展（2026-10-23 收工）

| Step | 已完成并验证的范围 | 证据/说明 |
|---|---|---|
| 6.80.16–18 | iPhone 爱情银行 2/0/2 与历史 2 条；首页卡片跳转；「我的」真实账户与情侣状态、入口、退出/自动重登 | 双端/开发工具操作反馈；2026-10-22 |
| **6.80.19** | 安全推荐独立页面：安全支持、不抽 A/B、不显示普通「最终决定」按钮 | 测试主题「他不让我出门」真机/开发工具截图 |
| **6.80.20** | **全局决策邀请弹窗**，前台约 15 秒轮询；B 可接受/拒绝，拒绝二次确认；接受后直接进入本人方案填写 | 实际双用户操作通过；非微信系统推送 |
| **6.80.21** | 最终决定 API 侧安全拦截，避免绕过前端按钮；新增 6 项回归测试 | FastAPI 热重载成功；当时总测试 **184/184** |
| **6.80.22** | 双人结构化条件 UI：币种、预算、可用时间、预计费用/时长、七项条件标签、已保存内容读取 | Android 界面与 A/B 提交测试 |
| **6.80.22.1** | V2 结构化条件改为**仍进行关键词加权随机**；条件不符仅提示，不作为淘汰条件；安全分流最高优先级 | 新增 8 项测试；旧测试适配后 **192/192**；A/B 两手机均看到 B 方案；`rules-v2.1-random` |
| **6.80.23** | 简化普通推荐页：突出抽中方案、保留简短条件提醒，隐藏概率/关键词分值/规则版本等明细；安全页保持独立 | 普通与安全页面截图验收 |
| **6.80.24** | 「我的方案」高级条件区域字号、标签、留白、输入布局压缩 | Android 真机截图验收 |
| **6.80.25** | 默认快速表单只强调方案/理由；高级条件手动展开；已有条件的显示/读取兼容 | 真机手动展开/收起反馈通过 |
| **6.80.26** | 快速决策 A/B 独立提交、无需高级条件即可抽取一次、双手机读取一致 | 实测两手机均为**方案 A** |
| **6.80.27** | 核对 A/B 身份、数据库保存值和推荐界面是否一致 | 本地 SQLite **只读**查询：该测试的发起者属于 **B**，抽中的 `option_a` 与显示文字一致；无需修复映射 |
| 环境/包体 | Logo 原 335.2 KB→28.8 KB，修复微信真机调试 `80051`、上传包超过 2 MB | Android 真机调试恢复、用户确认 Logo 清晰 |

**注意：** 6.80.26 的案例实际记录与预先给出的练习文本不同。数据库核对已证明是**实际输入内容与 A/B 身份理解差异**，并非系统交换数据；不要为了匹配练习文案擅自改库。6.80.23 UI 简化后，真实随机权重仍由后端保存，不在界面展开。

<a id="features"></a>
## 3. 功能矩阵

| 功能 | 状态 | 验证边界 |
|---|---|---|
| 微信登录、账号会话、情侣邀请/绑定 | ✅ | Android+iPhone 双账号核心路径已通过；生产安全仍待审核 |
| 决策邀请、接收方全局弹窗、接受/拒绝 | ✅ | 前台轮询实测通过；**后台/关闭微信后不推送** |
| 两人独立填写方案/理由 | ✅ | 后端根据会话决定 A/B，不能由客户端自报身份 |
| 快速决策（默认表单） | ✅ | A/B 两手机独立提交，服务端随机一次、同结果读取 |
| 高级条件（预算/时间/标签） | ✅ / 🟡 | 两端结构化随机+提醒的主流程通过；极端输入/异常处理待补测 |
| 普通随机 `keyword-random-v0.1` | ✅ | 既有算法及新无条件快速流程验收 |
| 结构化随机 `rules-v2.1-random` | ✅ | 即使双方条件不满足仍随机，显示提醒；旧结果不变 |
| 安全分流 `safety_support` | ✅ / 🟡 | 页面显示和后端单测通过；发布前还需 HTTP 409 及绕过/竞态集成测试 |
| 提交最终决定、独立认可、异议修订 | ✅ | 已有双手机案例；`completed` 不代表双方共同认可 |
| 私人反馈、爱情银行统计/历史 | ✅ | 既有 2 条共同确认案例，Android/iPhone 为 **2次/A0/B2** |
| 首页、我的、品牌「之间 BTWN」 | ✅ / 🟡 | 本地 UI 已更新并验收；仓库中其它旧称仍需全局检查 |
| 删除账号、数据导出/删除、解绑 | ⬜ | 尚无完整用户可操作流程，不能宣传为已实现 |
| 生产 HTTPS、数据库/备份、隐私政策/审核 | ⬜ | **正式发布阻断项** |

<a id="rules"></a>
## 4. 真实流程与推荐规则

```text
微信 A / 微信 B 独立登录并完成情侣绑定
  → 一人发起决策邀请 → 对方在小程序前台收到弹窗 → 接受
  → 两人独立填写自己的方案与理由
       ├─ 快速模式：无需预算/时间/标签
       └─ 高级条件：可选；启用后双方均需保存条件记录
  → 后端一次性生成并持久化建议
       ├─ 安全风险：safety_support → 提示安全支持，禁止普通最终决定流
       ├─ 方案相同：shared_choice，不制造输赢
       ├─ 高级条件：rules-v2.1-random，随机 + 条件提醒
       └─ 普通不同方案：keyword-random-v0.1，关键词加权随机
  → 双方讨论 → 一人上报最终选择 → 另一人确认或提出异议
  → 如有异议，按版本修订并重新确认
  → 仅 mutually_confirmed=true 计入爱情银行
  → 双方私人反馈分别存取，不公开对方的详细分数
```

### 4.1 关键词加权随机（普通/结构化复用）

10 类、100 个词的保守词典匹配，不是“理由越长越有理”。每个方案基础权重 10；有效不同关键词每个 +0.1；不同命中类别每类 +0.5；奖励最高 +5；零命中时为 10.01。`P(A)=S_A/(S_A+S_B)`，仅用于**服务器端的一次抽样**，不是正确率或胜率；两个手机读取持久化结果。

### 4.2 结构化条件 `rules-v2.1-random`

每人可以填币种（CNY/GBP/USD/EUR）、预算上限、可用分钟数、自己方案预计费用/分钟、必要及具备条件标签。金额在 API/库中用**最小货币单位**储存（如英镑便士）；UI 使用主要货币单位。V2 不再以超预算/超时为由直接替用户否决某一方案；先完成必要的比较输入有效性检查，再随机选出方案并温和提示冲突。**不会**自动调整随机权重来奖励所谓“最可行方案”。

**当前遗留限制：** 某一方启用并保存 V2 条件后，另一方也必须保存一行结构化条件，后端才允许 V2 推荐。当前 UI 不支持直接撤销已启用的 V2 记录；未来应明确处理此限制，不可用简单隐藏复选框伪装成真正取消。

### 4.3 安全规则

`backend/app/services/decision_recommendations.py` 的文本安全信号优先于 V2 和普通随机，前端展示独立安全提示；`backend/app/services/decision_outcomes.py` 增加服务端保护，防止跳过建议页直接上报最终决定。**自动化通过并不等于已证明所有实际绕过和竞态路径安全。**

### 4.4 A/B 身份规则

Partner A / Partner B 在情侣绑定时确定，**与决策发起人不是同一个概念**。提交由后端验证当前微信会话自动写入 `option_a/reason_a` 或 `option_b/reason_b`。2026-10-23 Step 6.80.27 使用只读 SQLite 对照实际输入，证明前端方案显示和数据库一致。下次 UX 改为强调「我的方案 / 对方的方案」，避免 A/B 编号引发误解。

<a id="architecture"></a>
## 5. 技术栈与目录

| 部分 | 当前实现 |
|---|---|
| 微信小程序 | Taro **4.3.0**、React 18、TypeScript、SCSS、Webpack 5 |
| 后端 | Python 3.13、本地 FastAPI/Pydantic/SQLAlchemy |
| 数据库 | 开发 SQLite，Alembic 管理迁移；生产数据库仍需规划 |
| 认证 | 微信 `Taro.login()` → FastAPI code 兑换 → 服务端会话令牌 |
| 设备 | Windows 11 开发机，微信开发者工具，Android + iPhone 实机 |
| 远程 | 私有仓库 [`ccczzzh/CoupleJudge`](https://github.com/ccczzzh/CoupleJudge)，默认分支 `main` |

```text
CoupleJudge/
├─ README.md
├─ TODOLIST.md
├─ README.en.md                         # 可能落后，待同步英文品牌/功能
├─ docs/
│  └─ CoupleJudge_DEV_HANDOFF.md        # 当前完成/下一步/优先级/恢复步骤
├─ frontend/
│  ├─ src/
│  │  ├─ app.ts                         # 应用级邀请检查弹窗
│  │  ├─ app.config.ts                  # 顶部名称与 4 个 Tab
│  │  ├─ pages/
│  │  │  ├─ index/index.tsx             # 首页「之间 / BTWN」
│  │  │  ├─ my-proposal/index.tsx      # 快速模式 + 可选高级条件
│  │  │  ├─ decision-recommendation/index.tsx
│  │  │  ├─ decision-outcome/index.tsx
│  │  │  ├─ decisions/index.tsx
│  │  │  ├─ love-bank/index.tsx
│  │  │  └─ profile/index.tsx
│  │  ├─ services/
│  │  └─ assets/couplejudge-logo.png    # 现优化约 28.8 KB
│  ├─ dist/                             # 构建产物，禁止直接手动编辑
│  └─ .env.development                  # 本地开发 API 地址，不提交
├─ backend/
│  ├─ start-dev.ps1                     # 正确启动入口（加载 .env）
│  ├─ .env                              # 私密配置，不提交
│  ├─ instance/                         # 开发 SQLite，不提交
│  ├─ app/api/                          # API 路由
│  ├─ app/services/                     # 推荐、条件、安全拦截
│  └─ tests/                            # unittest，包括新增 6 + 8 项
└─ .venv/                               # 开发 Python 环境，不提交
```

<a id="run"></a>
## 6. Windows 本地启动与退出

**工作目录：** `E:\Code\Unity Hub\Code\CoupleJudge`。

先确认 8000 端口是否已有服务：

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
  Select-Object LocalAddress, LocalPort, OwningProcess
```

若端口已有监听，先核对进程命令行，不要叠加第二个 Uvicorn；曾因多个服务同时监听且其中一个未加载数据库配置，造成 503。随后分别启动：

**终端 A：FastAPI**
```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

**终端 B：Taro**
```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

正常日志：后端 `Application startup complete.`；前端 `Compiled successfully` 与 `Watching...`。微信开发者工具项目为 `frontend`，`miniprogramRoot=dist/`。开发真机局域网环境变量示例（**核对当前 Windows IPv4，地址可能已变化**）：

```dotenv
# frontend/.env.development，不能提交
TARO_APP_API_BASE_URL=http://192.168.1.126:8000
```

更改 `.env.development` 后应重启 Taro；手机上的 `127.0.0.1` 指向手机自身，并不是 Windows。**HTTP 仅限可信内网开发；正式版必须采用 HTTPS + 微信合法域名。**

正常退出：在两套运行窗口分别 `Ctrl+C`；如果有残留监听，只针对已确认是本项目的进程清理。**不要删除 `backend/instance/`、`backend/.env` 或重跑已有迁移。**

### 微信真机调试 80051 包体问题（已解决）

2026-10-23 微信报错 `Upload fail … source size 2056KB exceed max limit 2MB (80051)`。将 `frontend/src/assets/couplejudge-logo.png` 原 **335.2 KB** 压到 **28.8 KB**（约减少 91.4%），重新编译后用户确认真机可进入、Logo 清晰。原图备份放在项目根目录 `couplejudge-logo.original.png`，中间版 `couplejudge-logo.before-20kb.png`；**备份不应误提交到仓库**。若后续包体再次过大，评估 `dist/prebundle`、sourcemap、资源打包/分包；不要直接修改 `dist` 或随意删除源码。

<a id="tests"></a>
## 7. 自动化与真机测试

| 记录 | 本地验收结论 |
|---|---|
| 历史 178 项 | 2026-10-22，全部通过 |
| 6.80.21 安全拦截专项 | 新增 6 项通过；随后总 **184/184** 通过 |
| 6.80.22.1 结构化随机专项 | 新增 8 项通过 |
| 6.80.22.1 **完整后端回归** | **192/192 通过**（47.969 秒）；将历史 V2 断言更新为 `rules-v2.1-random` 和「预计耗时」 |
| 6.80.19 安全 UI | 风险主题进入安全支持页，无普通抽签或最终结果按钮 |
| 6.80.22.1 结构化随机 UI | 即使 A/B 超预算/超时，随机方案 B；双方手机结果一致 |
| 6.80.23 推荐文案 UI | 隐藏技术概率/权重，保留条件提醒；安全页回归正常 |
| 6.80.24/25 Android UI | 条件输入布局压缩、可展开高级条件、快速默认表单通过 |
| 6.80.26 双端快速模式 | 未启用高级条件，仍随机到方案 A，两手机读取一致 |
| 6.80.27 数据对应 | 本地只读 SQLite 核对：决策发起者为 B，`option_a` 与推荐展示一致 |

完整后端测试命令（在根目录、独立 PowerShell 执行）：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
$env:PYTHONPATH = (Resolve-Path ".\backend").Path
& ".\.venv\Scripts\python.exe" -m unittest discover -s ".\backend\tests" -p "test_*.py" -v
```

`StarletteDeprecationWarning` 是测试依赖警告，当时不导致失败。所有的**功能验证都是限定范围**：未声称全量 E2E 自动化、生产部署、弱网、攻击模拟、正式微信审核均已通过。

<a id="api"></a>
## 8. 关键 API （前缀 `/api/v1`）

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | `/auth/wechat/login` | 通过微信 code 登录 |
| POST | `/auth/logout` | 撤销应用会话（旧令牌 401 仍待专项验证） |
| GET | `/couples/me` | 当前情侣关系 |
| POST | `/couples/invites`、`/couples/invites/accept` | 情侣建立连接 |
| POST / GET | `/decisions` | 发起 / 列出共同决策 |
| GET | `/decisions/invitations/pending` | 被邀请人的待处理邀请 |
| POST | `/decisions/{case_id}/invitation/respond` | 接受 / 拒绝决策邀请 |
| GET | `/decisions/{case_id}` | 决策详情（需授权） |
| PATCH | `/decisions/{case_id}/proposal` | 本人提交方案及理由 |
| GET / PATCH | `/decisions/{case_id}/constraints` | 查看 / 保存结构化条件 |
| GET / POST | `/decisions/{case_id}/recommendation` | 读取已保存推荐 / 首次生成 |
| GET / POST | `/decisions/{case_id}/outcome` | 读取 / 上报结果 |
| GET / POST | `/decisions/{case_id}/outcome/reviews` 等 | 双方确认、反馈、修订（详见后端路由） |
| GET | `/couples/{couple_id}/love-bank`、`.../history`、`.../insights` | 爱情银行总览、历史、洞察 |

**以当前 `http://127.0.0.1:8000/openapi.json`（本机）或实际后端路由为准。** 后端统一验证微信会话和当前情侣关系。仅 `/health` 返回 200 不能证明 DB 配置正确。

<a id="pending"></a>
## 9. 下一步和发布优先级

### P0 — 下一轮开发先做（Step 6.80.28）

**改进用户理解 A/B：** 在决策与推荐页面更明确显示「我提出的方案」「另一半提出的方案」，或在推荐页突出**实际方案文本**而不是大大的 A/B。确认 `created_by` 与 `partner_a_id` 的关系，不把邀请发起人错误当成 A。只改前端展示，后端字段归属不变；逐个页面验证两个账号的视角一致。

### P0 — 功能正确性/安全必做

1. **HTTP 级安全绕过回归：** 身份正确的已登录会话直接尝试安全案例上报结果应返回 409，不产生 `completed`、爱情银行记录；同时验证无关用户无权读取。测试应使用**隔离数据**，不要在真实已保存案例上直接写入。
2. **双用户竞态与弱网：** 两端同时生成推荐、重复接受、双击提交、POST/PATCH 超时后用 GET 核查、修订与双方确认并发。
3. **结构化条件边界：** 一方启用 V2、另一方未启用的可理解提示；撤销/退出高级模式的产品方案；币种不符、费用未填、日期时间极限和输入保真。
4. **会话及权限：** 退出后旧 access token 401；跨情侣/跨案例 IDOR；私人反馈隔离；轮询频率和认证失效处理。
5. **前端完整性：** A/B 角色文案、回到旧页面/草稿、不重复写入、错误提示、空态/长文案/键盘遮挡；必要时为用户的文案输入笔误提供**编辑时纠正**，生成后不得静默改历史数据。

### P0 — 公开发布阻断项

- 生产 HTTPS + 微信合法 request 域名、部署/监控/限流。
- 数据库迁移策略、生产 DB 选择、自动备份与恢复演练。
- 隐私政策、个人数据留存与删除、账号注销、解绑、用户数据导出/删除；微信隐私规则和审核。
- 安全风险策略更多边界；人工验收和对外沟通中的限制说明。
- 完整安全/并发/弱网/两平台真机回归与提审。

### P1 — 体验与品牌维护

- 全仓用户可见文案「更连接/CoupleJudge」改为「之间/BTWN」，**先审查用途**，不要贸然改后端模块、AppID、URL 或数据库。尤其 `frontend/package.json`、`frontend/project.config.json`、`README.en.md`、旧页面和关于说明。
- 优化结构化条件提示：更具体告诉用户哪些条件超出，避免公开详细算法；保留目前简单版作为可靠基线。
- 确认 Logo 28.8 KB 的不同 DPI/低端设备清晰度；微信包大小留出余量。
- 视需要考虑应用进入后台后使用微信**订阅消息**，不混淆目前的前台轮询与真正推送。
- 文档、自动化 CI、依赖兼容警告、包体资源检查及开发日志优化。

### P2 — 非当前上线范围

拟人裁判形象、公开评理、多人社区、复杂 LLM 推荐和商业化等，均未在 V1 核心链路实现。避免“谁欠谁”或关系输赢排名。

详见 [`TODOLIST.md`](./TODOLIST.md) 和 [`docs/CoupleJudge_DEV_HANDOFF.md`](./docs/CoupleJudge_DEV_HANDOFF.md)。

<a id="security"></a>
## 10. 安全与 GitHub 同步

**禁止提交：** `backend/.env`、`frontend/.env.development`、微信 AppSecret、访问令牌、真实私人纠纷文本、`backend/instance/*.sqlite3`、`.venv/`、数据库备份、`couplejudge-logo.original.png`、`couplejudge-logo.before-20kb.png`、临时测试日志或未知构建产物。提交之前务必检查 `git status`/GitHub Desktop Changes；`.gitignore` 不能作为已经彻底排除敏感数据的保证。

**这套文档是可拷贝的本地更新稿，尚未在这里执行 GitHub Commit/Push。** 同步步骤：检查本地已验收的最新源码 → 覆盖根目录 `README.md`、`TODOLIST.md` 和 `docs/CoupleJudge_DEV_HANDOFF.md` → GitHub Desktop 逐项确认 Changes → Commit → Push → 在远程 `main` 验证。可以使用文档包中的 `GITHUB_UPDATE_SUMMARY_2026-10-23.md` 作为提交说明。

> 下次继续：**先读 `docs/CoupleJudge_DEV_HANDOFF.md`，从 Step 6.80.28 开始；不要重建已有决策、再次迁移数据库或反复抽签。**
