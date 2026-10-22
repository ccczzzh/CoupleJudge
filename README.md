<p align="center">
  <a href="./frontend/src/assets/couplejudge-logo.png">
    <img src="./frontend/src/assets/couplejudge-logo.png" alt="CoupleJudge 更连接 App Icon" width="148" />
  </a>
</p>

<h1 align="center">更连接 · CoupleJudge</h1>

<p align="center">
  <strong>每一次选择，都让我们更靠近。</strong><br />
  一款帮助情侣独立表达、相互理解、共同决定的微信小程序。
</p>

<p align="center">
  <strong>语言：</strong><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a>
</p>

> **Development Preview｜本地开发与真实设备内测阶段，尚未公开发布。**  
> **文档更新：2026-10-22（英国时间）｜最后完成：Step 6.80.18｜下次起点：Step 6.80.19。**  
> 本文依据仓库既有说明、实际开发过程以及 2026-10-22 用户提供的 Windows/微信开发者工具/iPhone 截图与操作反馈整理。**本地修改已经测试，不等于已经提交或推送到 GitHub**；以 GitHub Desktop 的 Changes、Commit 和 Push 结果为准。

## 阅读导航

[项目概览](#overview) · [开发进度](#progress) · [功能状态](#status) · [决策流程](#workflow) · [推荐规则](#recommendation) · [技术结构](#architecture) · [本地启动](#quick-start) · [API](#api) · [测试证据](#testing) · [下一步](#roadmap) · [安全与发布](#release) · [开发交接](./docs/CoupleJudge_DEV_HANDOFF.md)

<a id="overview"></a>
## 1. 项目介绍与产品边界

**更连接（CoupleJudge）** 是一款帮助情侣讨论日常、低风险共同决定的微信小程序。双方使用**独立微信账号**，分别提交各自的方案与理由；系统提供透明、可解释的讨论建议；最终由双方自行确认决定，并在「爱情银行」中保留共同认可的选择。

产品原则：**帮助理解，而不是评判谁输谁赢；建议不等于裁决。**

- A、B 是双方提案的角色标签，不代表性别、输赢、正确性、谁必须让步。
- 推荐概率来自规则权重，**不是**优劣评分、成功率或公平性证明。
- 不把性别、历史支持次数、私人满意度或所谓“欠对方多少次”作为随机推荐因素。
- 只有后端确认 `mutually_confirmed = true` 才视为双方共同认可；`decision.status = "completed"` 不能代替双人确认。
- 家庭暴力、恐吓、威胁或胁迫等场景不能使用娱乐式随机抽签强迫“和解”；现有安全词规则仅为初级分流，绝非专业风险评估。
- 当前核心算法为**规则 / 词典匹配 / 加权随机**，不应描述为已实现大语言模型的完整语义理解。

<a id="progress"></a>
## 2. 开发进度仪表盘（截至 2026-10-22 收工）

> 三项百分比沿用上一份 README 的**人工粗略估计**，本次没有重新量化；不是代码覆盖率、自动化通过率或正式发布成功率。

| 维度 | 粗略进度 | 说明 |
| --- | ---: | --- |
| 本地核心双人决策流程 | 约 **90%** | 两端主要正常场景已经走通；还缺安全分支、弱网、并发及异常充分验证 |
| V1.0 产品功能完善 | 约 **75%** | 首页和「我的」已由占位改为有效入口；结构化条件、隐私管理和 UX 仍待完善 |
| 对外发布准备 | 约 **40%** | 尚无生产 HTTPS、正式数据库及恢复演练、合规审查与公开发布验收 |

```mermaid
flowchart LR
  A["✅ 微信登录与情侣绑定"] --> B["✅ 双方独立提案"]
  B --> C["✅ 规则建议 / 加权随机"]
  C --> D["✅ 最终决定 / 异议修订 / 双方确认"]
  D --> E["✅ 爱情银行双机同步"]
  E --> F["✅ 首页快捷入口 / 我的页面"]
  F --> G["🟡 安全场景前端分流 / 结构化约束全流程"]
  G --> H["⬜ 安全回归 / 正式部署 / 审核"]
```

### 最近完成的三个节点

| Step | 日期 | 结果 | 证据范围 |
| --- | --- | --- | --- |
| **6.80.16** | 2026-10-22 | ✅ iPhone 爱情银行同步 | iPhone 显示累计 **2** 次，A=**0**、B=**2**；历史包含 **2** 个案例 |
| **6.80.17** | 2026-10-22 | ✅ 首页快捷入口修复 | 用户点击「爱情银行」和「决策记录」均能进入对应 Tab |
| **6.80.18** | 2026-10-22 | ✅「我的」页面功能验收 | 账号/情侣状态、决策与爱情银行跳转、隐私/关于内容、退出会话后自动恢复均通过界面操作验证 |

**下一步：Step 6.80.19 — 安全场景的推荐界面与交互分流。** 不是再次测试已经验收的爱情银行或重复创建决策。

<a id="status"></a>
## 3. 功能实现与验证矩阵

**✅** 指表内限定场景已验证；**🟡** 表示部分实现或仍待补测；**⬜** 尚未交付。

| 功能 | 状态 | 已确认范围与剩余风险 |
| --- | --- | --- |
| 微信小程序 AppID 接入、微信登录 | ✅ | 两个独立微信账号在 Android 与 iPhone 上完成登录；仍需生产会话安全复核 |
| 情侣邀请码、绑定与身份校验 | ✅ | 已建立真实情侣关系，双方可获取正确状态 |
| 决策邀请、接受、双方独立提案 | ✅ | 后端按当前会话识别本人，真实两端主要路径通过 |
| 基础解释性规则推荐 `rules-v1` | ✅ | 既有历史案例通过，需继续做完整回归 |
| 关键词加权随机 `keyword-random-v0.1` | ✅ | 一条真实新案例双机一致，规则与命中词可解释 |
| 结构化预算 / 时间等约束与 V2 | 🟡 | 后端已有分支，**前端完整录入与两人端到端测试未结束** |
| 危险/胁迫安全信号分流 | 🟡 | 后端安全规则回归 **23/23** 通过；前端尚需独立安全 UX |
| 最终结果上报、双方确认 | ✅ | 两条案例最终 2/2；不可将上报等同共同认可 |
| 异议、修订版本 | ✅ | 一条案例 V1→V2 后重新认可；更多边界待测 |
| 双方私人反馈 | ✅ | 首个案例 iPhone 5/5、Android 3/5，互不覆盖的操作已验证 |
| 爱情银行统计、洞察与历史 | ✅ | **Android + iPhone** 都已验证累计 2，A=0，B=2，历史 2 条 |
| 首页快捷入口 | ✅ | 爱情银行和决策记录两个卡片已实测正常 |
| 「我的」页面 | ✅ | 账号、情侣状态、两个入口、隐私/关于、退出及登录恢复已实测 |
| 登出令牌服务端撤销 | 🟡 | 前端流程表现正常；**尚未单独验证原令牌确实返回 401** |
| 删除账户、解绑、数据导出/删除 | ⬜ | 「我的」页面仅明确告知暂无入口；没有假装功能已完成 |
| 公开部署、隐私政策、生产安全、审核 | ⬜ | 必须完成后才能发布 |

<a id="workflow"></a>
## 4. 核心双用户流程

```text
微信账号 A 登录                         微信账号 B 登录
       └──────────── 建立情侣关系 ────────────┘
                         │
                    发起决策邀请
                         │
                    另一方接受邀请
                         │
               双方各自提交方案、理由
                         │
             后端生成并保存一次推荐结果
                         │
          ┌──────────────┼───────────────┐
          │              │               │
       安全风险        结构化约束       普通低风险分歧
       安全提示        规则建议         关键词加权随机
          └──────────────┼───────────────┘
                         │
                   双方商量、自主决定
                         │
                 一方记录最终方案
                    （本人已确认）
                         │
                 另一方独立确认 / 异议
                   ┌─────┴─────┐
                认可 2/2       异议→修订新版本→重新确认
                   │
           mutually_confirmed=true
                   │
             爱情银行统计与历史
                   │
              各自提交私人反馈
```

**必须保留的业务约束：** 决策邀请与情侣绑定邀请码不同；用户不能代另一半提交方案、认可或反馈；未获得另一方确认的结果不能计入「共同认可」；旧决策已经生成的推荐不能因升级规则被重新抽签；POST/PATCH 非幂等操作不可在不核查结果的情况下自动重试。

<a id="recommendation"></a>
## 5. 规则推荐和关键词加权随机 v0.1

既有设计说明：[`docs/ideas/CoupleJudge_Keyword_Weighted_Random_Recommendation_v0_1.md`](./docs/ideas/CoupleJudge_Keyword_Weighted_Random_Recommendation_v0_1.md)。词库为 **100 个关键词、10 类**：价格、距离、饮食、环境、陪伴、时间、便利、可靠、舒适、情绪与共同价值等，按项目内词库实际分类为准。

| 项目 | 计算方式 |
| --- | --- |
| 双方初始权重 | 每方 10 |
| 不同有效关键词 | 每个 +0.1 |
| 不同命中类别 | 每类额外 +0.5 |
| 没有命中任何有效词 | 单方权重改为 10.01 |
| 奖励上限 | 单方词汇奖励最多 +5 |
| 单方权重范围 | 10.01～15 |

```text
无命中：S = 10.01
有命中：S = 10 + min(5, 0.1 × 不同关键词数 + 0.5 × 不同类别数)
P(A) = S_A / (S_A + S_B)
P(B) = S_B / (S_A + S_B)
```

**2026-10-21 真实案例：** A 权重 **11.80**、概率 **52.44%**；B 权重 **10.70**、概率 **47.56%**；实际随机抽中 **B**。两部手机读取同一份已保存建议，并非各自抽签。此概率绝不代表“应该服从”的几率，也不能作为关系中的输赢依据。

高风险内容需要优先分流；对否定语境、引用、角色扮演、含糊表述等仍要持续补测。后端已有针对安全场景的 23 项测试通过，但前端目前使用了较通用的推荐卡和下一步交互，因此是下次开发的重点。

<a id="architecture"></a>
## 6. 技术栈与仓库目录

| 层 | 技术/位置 |
| --- | --- |
| 小程序前端 | Taro 4 + React 18 + TypeScript + SCSS |
| API | FastAPI + Pydantic |
| ORM / 数据库 | SQLAlchemy；开发环境 SQLite（正式库另议） |
| 认证 | `Taro.login()` → 后端微信 code 兑换 → 应用会话令牌 |
| 开发系统 | Windows、PowerShell、CMD、Notepad++、微信开发者工具 |
| GitHub | 私有仓库 `ccczzzh/CoupleJudge` |

```text
CoupleJudge/
├── README.md
├── README.en.md                         # 英文版可能滞后
├── TODOLIST.md
├── docs/
│   ├── CoupleJudge_DEV_HANDOFF.md       # 最新交接/完成与下一步
│   ├── ideas/                            # 推荐算法设计
│   └── ...
├── ss/                                   # 用户指定的历史归档，不随意清理
├── frontend/
│   ├── src/
│   │   ├── app.config.ts                # 页面及四个 Tab
│   │   ├── pages/
│   │   │   ├── index/index.tsx           # Step 6.80.17 本地已修复
│   │   │   ├── decisions/
│   │   │   ├── love-bank/
│   │   │   ├── profile/index.tsx         # Step 6.80.18 本地已完成
│   │   │   ├── couple-link/
│   │   │   ├── decision-recommendation/
│   │   │   └── decision-outcome/
│   │   └── services/
│   │       ├── api-client.ts
│   │       ├── auth-session.ts
│   │       ├── couple-api.ts
│   │       └── ...
│   ├── dist/                             # 自动编译产物，不直接修改
│   └── .env.development                  # 本地 API 地址，不提交
├── backend/
│   ├── start-dev.ps1                     # 加载 backend/.env 后启动 FastAPI
│   ├── .env                              # 本地密钥，不提交
│   ├── instance/                         # SQLite 数据，不提交
│   ├── tests/
│   └── app/
│       ├── main.py
│       ├── api/
│       └── services/
└── .venv/                                 # Python 虚拟环境，不提交
```

<a id="quick-start"></a>
## 7. Windows 本地启动 / 关闭

本地目录：`E:\Code\Unity Hub\Code\CoupleJudge`。

### 7.1 先检查上次遗留的 8000 端口

打开**新的** PowerShell：

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
  Select-Object LocalAddress, LocalPort, OwningProcess
```

若有监听，先判断是否为已启动的 CoupleJudge FastAPI；不要在已有服务未停止时再启动第二份。2026-10-22 曾出现两个 Uvicorn 实例同时监听，导致 `127.0.0.1` 与局域网请求命中不同服务，其中一个缺少数据库配置、返回 **503**。清理后只启动**原有启动脚本**解决了当日症状。

### 7.2 终端 A：后端

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

该脚本会读取 `backend/.env`、安全检查必要配置，再使用 Uvicorn `--reload --host 0.0.0.0 --port 8000` 启动。期望：`Application startup complete.`。当日实际接口 `GET /api/v1/couples/me` 返回 **HTTP 200**（已认证微信会话），不只是 `/health` 200。

### 7.3 终端 B：前端

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

期望：`Webpack Compiled successfully`、`Watching...`。打开微信开发者工具已有的 **frontend** 项目，`miniprogramRoot` 应为 `dist/`。

### 7.4 局域网真机调试

2026-10-22 实际局域网配置示例：

```dotenv
# frontend/.env.development（仅本机，不提交 GitHub）
TARO_APP_API_BASE_URL=http://192.168.1.126:8000
```

- `127.0.0.1` 仅指当前设备本身；iPhone/Android 扫码预览不能据此访问 Windows 后端。
- **IP 只是该次局域网实例**，下次请核对电脑 IPv4；若更改 `.env.development`，停止后重新运行 Taro，不能只刷新微信开发者工具。
- 手机与电脑需位于互相可达的可信局域网；有些路由器启用 AP 隔离会阻止访问。
- 调试阶段 HTTP 仅用于受信任内网；正式发布必须满足微信合法域名及 HTTPS 等要求。
- 既往 Android 真机调试出现过白屏，但「预览」曾可用，原因未单独完全定位；不可混同为生产已通过。

### 7.5 关闭

在两套运行终端分别按 `Ctrl+C`；如遇后台残留 Uvicorn，先核实 PID 的命令行再关闭。**不要删除 SQLite 数据库、`.env` 或重复执行已有 Alembic migration。**

<a id="api"></a>
## 8. 核心 API 速查（前缀 `/api/v1`）

| 方法 | 路径 | 功能 |
| --- | --- | --- |
| `POST` | `/auth/wechat/login` | 微信 code 登录换取应用会话 |
| `POST` | `/auth/logout` | 撤销当前应用会话（服务端已实现；旧令牌撤销需单测） |
| `GET` | `/couples/me` | 当前用户的情侣关系 |
| `POST` | `/couples/invites` | 创建情侣配对邀请码 |
| `POST` | `/couples/invites/accept` | 接受情侣配对邀请码 |
| `POST / GET` | `/decisions` | 新建 / 列出决策 |
| `PATCH` | `/decisions/{case_id}/proposal` | 提交本人方案及理由 |
| `GET / POST` | `/decisions/{case_id}/recommendation` | 读取已保存建议 / 首次生成建议 |
| `GET / POST` | `/decisions/{case_id}/outcome` | 读取 / 首次上报最终决定 |
| `GET` | `/decisions/{case_id}/outcome/reviews` | 当前用户可见的评价状态与共同确认进度 |
| `POST` | `/decisions/{case_id}/outcome/confirmation` | 当前用户认可或异议 |
| `POST` | `/decisions/{case_id}/outcome/revision` | 创建修订结果版本 |
| `POST` | `/decisions/{case_id}/outcome/feedback` | 当前用户私人反馈 |
| `GET` | `/couples/{couple_id}/love-bank` | 爱情银行总计与 A/B 统计 |
| `GET` | `/couples/{couple_id}/love-bank/insights` | 近期统计 |
| `GET` | `/couples/{couple_id}/love-bank/history` | 历史案例 |

路由表为快速定位，实际 HTTP 方法、请求体、约束和错误码以当前代码及 `http://127.0.0.1:8000/openapi.json` 为准；受保护数据必须由后端认证、情侣关系和案例授权控制。

<a id="testing"></a>
## 9. 测试与验收证据

### 9.1 后端自动化（此前本地完成）

- **178 / 178** 项后端 `unittest` 测试通过，包含安全推荐回归 **23 / 23**。
- 曾解决测试导入路径问题，使用 `PYTHONPATH` 指向 `backend`；旧测试的预期已与新关键词加权随机逻辑对齐。
- 这不是覆盖所有端到端、安全、并发、服务端注销或上线测试；**2026-10-22 后半程前端更新未宣称重新运行 178 项测试**。

在项目根目录可复测：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
$env:PYTHONPATH = (Resolve-Path ".\backend").Path
& ".\.venv\Scripts\python.exe" -m unittest discover -s ".\backend\tests" -p "test_*.py" -v
```

### 9.2 已经完成的双手机业务案例

1. **「看定音」**（2026-10-17）：先提出结果 V1、另一方异议，再修订为 V2，最终获得双方 **2/2** 认可；爱情银行计入一次。私人反馈分别为 iPhone **5/5**、Android **3/5**，互不覆盖。
2. **「关键词测试：周末吃哪家餐厅」**（2026-10-21）：关键词权重 A **11.80** / B **10.70**、概率 **52.44% / 47.56%**，服务端实际抽中 B，两部手机读同一建议；最终共同采用 B，双方 **2/2** 认可。
3. **iPhone 爱情银行补验收**（2026-10-22，Step 6.80.16）：截图证实累计 **2**、A **0**、B **2**，历史中恰好上述两条案例；与此前 Android 验收一致。该项已完成，无须再提交测试结果。

### 9.3 2026-10-22 前端及环境修复

- **后端环境恢复：** 清理重复启动问题后，`backend/start-dev.ps1` 读取微信及数据库环境配置；FastAPI 启动成功；已认证情侣接口 `/api/v1/couples/me` 返回 200。
- **LAN API 配置恢复：** 前端 `.env.development` 从 `http://127.0.0.1:8000` 改回 `http://192.168.1.126:8000`；重新启动 Taro，Webpack 编译成功。
- **Step 6.80.17：** 替换 `frontend/src/pages/index/index.tsx`，将「爱情银行」「决策记录」快捷卡片分别接入已有 Tab，用户点击测试通过。
- **Step 6.80.18：** 替换 `frontend/src/pages/profile/index.tsx`，真实账户/情侣状态、两个页面入口、隐私与数据说明、关于、退出当前会话均显示和交互正常；退出后继续访问，自动微信登录恢复原情侣关系与首页状态。
- 微信开发者工具仅显示若干黄色 web-view/TLS/资源预加载警告，截图中未见导致本次流程中断的红色运行错误。这些开发工具提示**不等于生产 HTTPS 已合规**。
- 退出后的旧 token 是否真正被服务端拒绝，仍需通过旧 token 的受保护 API 请求或自动化测试验证；页面恢复并不能单独证明令牌已撤销。

<a id="roadmap"></a>
## 10. 后续开发顺序

完整可操作清单见 [`TODOLIST.md`](./TODOLIST.md)；接手细节见 [`docs/CoupleJudge_DEV_HANDOFF.md`](./docs/CoupleJudge_DEV_HANDOFF.md)。

1. **P0 / Step 6.80.19：安全场景推荐前端分流。** 对照后端已有 `safety_support`/策略字段，安全场景应展示安全提示、避免普通概率卡和“继续记录最终决定”的机械引导；增加 UI 和分支测试，保持已有低风险流程不回归。
2. **P0：结构化条件完整 E2E。** 预算、时间和必要条件的录入、校验与双机建议展示；确保不将信息缺失包装为明确结论。
3. **P0：会话、权限、并发与幂等。** 包含登出 token 撤销、跨情侣数据隔离、双人同时提交、网络超时重试、修订多版本确认。
4. **P1：体验改进。** 页面加载/错误状态、未保存内容、按钮禁用、移动端适配、登录退出 UX，以及真实设备覆盖。
5. **发布阻断项：** 用户隐私/数据删除与解绑机制、生产 HTTPS 和合法域名、正式数据库迁移备份、审核与发布。

**非 V1.0 交付：** 水豚法官、公开评理广场、多人/匿名模式、复杂 AI 关系评分、商业化功能，均为后期想法，不能写成已实现。

<a id="release"></a>
## 11. 上线前必须完成的工作

- [ ] 生产部署、稳定 HTTPS、微信 `request` 合法域名及审核类目。
- [ ] 正式数据库方案、迁移、自动备份及**实际恢复演练**；开发 SQLite 不直接暴露公网。
- [ ] 个人信息及私人文本权限隔离、访问日志脱敏、数据保留期限、隐私政策和授权告知。
- [ ] 账户注销、情侣解绑、用户数据导出/删除（当前页面明确显示尚未提供）。
- [ ] 接口鉴权、登出撤销、IDOR、权限、并发/重复提交、弱网和异常回归。
- [ ] 安全场景分流与求助说明，避免任何“抽中某方就必须服从”的体验。
- [ ] Android 和 iPhone 正式体验版、多屏尺寸、基础无障碍以及微信平台审核。

## 12. GitHub 协作、安全和文档维护

- 远程仓库：`ccczzzh/CoupleJudge`（私有）。**本文件被生成不表示远程仓库已经更新。**
- 每次收工核对 README、TODOLIST、`docs/CoupleJudge_DEV_HANDOFF.md` 的**同一收工节点**。
- 开发环境密钥、AppSecret、`.env`、`frontend/.env.development`、`.venv/`、`backend/instance/`、`*.sqlite3`、访问令牌、数据库备份和真实私人讨论内容**绝不可提交**。
- `frontend/dist/` 为构建结果，代码改动应发生在 `frontend/src/`；不要把编译成功误作真实手机或生产验收。
- 不要修改或清理用户的 `ss/` 历史归档目录，除非明确要求。
- GitHub Desktop：查看 **Changes → Summary/Description → Commit to main → Push origin**，以实际推送成功为准；若存在冲突或异常文件先暂停检查。
- 英文 `README.en.md` 可能比中文内容旧，正式发布前需同步更新。
