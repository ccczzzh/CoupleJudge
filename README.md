<p align="center">
  <a href="https://github.com/ccczzzh/CoupleJudge/blob/main/frontend/src/assets/couplejudge-logo.png">
    <img src="frontend/src/assets/couplejudge-logo.png" alt="更连接 CoupleJudge App Icon" width="148" />
  </a>
</p>

<h1 align="center">更连接 · CoupleJudge</h1>

<p align="center">
  <strong>每一次选择，都让我们更靠近。</strong><br />
  帮助情侣认真倾听彼此、表达需求、协商共同决定的微信小程序。
</p>

<p align="center">
  <strong>🌐 语言 / Language：</strong>
  <a href="./README.md"><strong>简体中文（默认）</strong></a> ·
  <a href="./README.en.md">English</a>
</p>

<p align="center">
  <a href="https://github.com/ccczzzh/CoupleJudge">项目仓库</a> ·
  <a href="https://github.com/ccczzzh/CoupleJudge/blob/main/frontend/src/assets/couplejudge-logo.png">查看 App 图标</a> ·
  <a href="./README.en.md">English README</a>
</p>

> **开发中 / Development Preview**  
> **进度快照：2026-10-16，Step 6.70。** 当前是本地开发与真机调试阶段，**尚未公开发布**。本 README 区分了「后端已实现」「前端已编译」「真实双机已验证」三个层级；不应将它们视为同一回事。

## 阅读导航

- [项目简介](#overview) · [开发状态](#status) · [产品原则](#principles) · [技术架构](#architecture)
- [Windows 本地启动](#quick-start) · [API 接口](#api) · [V1/V2 推荐规则](#recommendations)
- [测试与验证](#testing) · [后续路线图](#roadmap) · [发布前检查](#release) · [协作说明](#contributing)
- [English documentation / 英文版](./README.en.md)

<a id="overview"></a>

## 项目简介

**更连接（CoupleJudge）** 是一款面向情侣的微信小程序。当两个人对约会、安排、消费或其他日常事项意见不一致时，它提供一个双方独立表达想法、共同寻找答案的空间。

**核心原则：不是裁定谁对谁错，更不是让一方获胜，而是帮助双方更好地理解彼此。**

> *A WeChat Mini Program for couples to share their own proposals and reasons, explore explainable recommendations, and make decisions together—not to declare a winner.*

### 一次共同决策的典型流程

```text
微信登录（两个独立账号）
        ↓
邀请码建立情侣关系
        ↓
一方发起共同决策邀请，另一方接受
        ↓
双方各自填写「我的方案」和「我的理由」
        ↓
生成一份可解释的共同决策建议
        ↓
一方提出最终选择（A / B / 新方案 / 暂不决定）
        ↓
双方分别确认，或提出不同意见
        ↓
双方确认后的记录、回顾与爱情银行
```

其中前五个阶段已经完成真实双账号、跨 Android / iOS 的主要流程验证；**最终决定前端闭环及双方确认仍在开发和测试中**。

<a id="status"></a>

## 目前开发状态

更新至 **2026-10-16 · Step 6.70**：

| 模块 | 状态 | 已确认的范围 |
| --- | --- | --- |
| 微信身份登录 | ✅ 真机验证 | 两个真实微信账号可通过后端登录并进行身份受控的业务请求 |
| 情侣邀请与绑定 | ✅ 真机验证 | 一加 Android 创建邀请码，iPhone 接受并建立情侣关系 |
| 决策邀请 | ✅ 主流程真机验证 | 发起邀请、另一方接受；拒绝分支有代码，尚不代表完整真机覆盖 |
| 双方独立填写 | ✅ 双机验证 | 两个账号各自提交方案与理由，后端独立接收 |
| 我的决策列表 | ✅ 真机验证 | 可从后端读取状态；重新进入页面可刷新 |
| 规则建议 V1 | ✅ 双机验证 | Android 生成、iPhone 读取同一份后端保存的 `rules-v1` 建议 |
| 结构化条件建议 V2 | 🟡 后端已实现 | 比较预算、时间和必要条件；前端完整填写/联动仍待完善 |
| 最终结果上报 API | 🟡 后端已有，前端 API 已编译 | 尚未真机提交最终结果 |
| 双方独立确认 / 异议 | 🟡 后端已有 | 前端页面正在接入，尚未完成双机端到端验证 |
| 最终决定页面 | 🟠 文件已创建 | `decision-outcome/index.tsx` 已创建，**尚未在小程序路由注册** |
| 异议后的结果修订 | 🟡 后端已有 | 需要进一步接入前端及验证重确认 |
| 爱情银行 / 个人反馈 | 🟡 后端相关逻辑存在 | 全流程和前端体验尚待验证 |
| 正式生产部署 | ⬜ 未完成 | HTTPS、合法请求域名、生产数据库、安全与隐私合规待处理 |

> **非精确里程碑估算**：以「本地双人决策 MVP 原型」为口径，约 **75%**；以「可稳定公开发布版本」为口径，约 **45%**。这是开发规划估计，不是测试覆盖率或代码量百分比。

<a id="principles"></a>

## 产品原则与隐私边界

1. **双方独立表达。** A/B 仅表示情侣中的两个角色，不代表性别或对错；用户不能替另一半填写内容，具体身份由后端登录会话验证。
2. **共同决策，而非评理。** 推荐不替用户决定，也不根据理由长短判断谁更有道理。
3. **一方上报结果 ≠ 双方认可。** 只有两名成员各自明确 `confirmed`、且没有 `disputed` 时，才算 `mutually_confirmed = true`。
4. **历史支持记录不左右本次建议。** 爱情银行用于回顾与理解，不作为“谁更应该让步”的依据。
5. **风险优先。** 涉及威胁、暴力或胁迫的情况，不机械建议折中；现有关键词安全规则并非专业风险鉴定。
6. **不夸大 AI 能力。** 当前 V1/V2 为可解释的规则系统，**尚未接入能够理解双方自然语言理由的大语言模型**。
7. **默认保护私人信息。** 双方方案、理由与个人反馈不应公开展示给无关用户；真实上线前仍需完成权限、数据删除与隐私合规审查。

<a id="architecture"></a>

## 技术架构

| 层级 | 技术 / 工具 |
| --- | --- |
| 小程序前端 | Taro、React、TypeScript、SCSS、微信开发者工具 |
| 后端 API | Python、FastAPI、Pydantic、SQLAlchemy |
| 数据库（开发） | SQLite，持久化在 `backend/instance/` |
| 数据库迁移 | Alembic |
| 身份验证 | 微信登录凭据经后端验证并换取应用会话；业务请求带鉴权信息 |
| 本地开发 | Windows、PowerShell / CMD、Node.js/npm、Python 虚拟环境 |
| 测试 | Python `unittest`、FastAPI 测试以及真实 Android / iOS 手动端到端验证 |

### 主要项目结构

```text
CoupleJudge/
├── README.md
├── frontend/
│   ├── package.json
│   ├── project.config.json            # 微信小程序 AppID 与 dist/ 输出设置
│   ├── .env.development               # 本地开发 API 地址（勿提交密钥）
│   ├── babel.config.js
│   ├── src/
│   │   ├── app.config.ts             # 页面路由及四个 tabBar
│   │   ├── assets/
│   │   │   └── couplejudge-logo.png  # README 顶部的 App 图标
│   │   ├── services/
│   │   │   ├── api-config.ts
│   │   │   ├── api-client.ts
│   │   │   ├── wechat-login.ts
│   │   │   ├── couple-api.ts
│   │   │   └── decision-api.ts
│   │   └── pages/
│   │       ├── index/                 # 首页
│   │       ├── decisions/            # 决策邀请、列表及入口
│   │       ├── love-bank/            # 爱情银行
│   │       ├── profile/              # 我的
│   │       ├── couple-link/          # 情侣邀请码/绑定
│   │       ├── decision-invite/      # 邀请演示页
│   │       ├── my-proposal/          # 本人方案与理由
│   │       ├── decision-recommendation/ # 共同建议
│   │       └── decision-outcome/     # 最终决定（待注册）
│   └── dist/                          # Taro 构建输出，不直接修改
├── backend/
│   ├── start-dev.ps1                 # Windows 开发启动脚本
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── .env                           # 本地 AppSecret 等敏感配置，不提交
│   ├── instance/                      # SQLite 数据库与备份，不提交
│   ├── app/
│   │   ├── main.py
│   │   ├── api/
│   │   ├── services/
│   │   ├── schemas/
│   │   ├── models/
│   │   └── dependencies.py
│   ├── migrations/
│   └── tests/
└── docs/                             # 如有随仓库版本保留的技术/开发文档
```

> 上述结构为当前已确认的主要文件与模块，并非仓库文件的穷举清单。

<a id="quick-start"></a>

## Windows 本地开发快速启动

以下步骤面向已有项目的开发者；如为首次安装，请先准备兼容项目依赖的 Python、Node.js/npm、微信开发者工具，并按照项目锁文件安装依赖。

### 1. 获取源码与安装依赖

```powershell
# 在自己的代码目录下克隆项目（如果尚未克隆）
git clone https://github.com/ccczzzh/CoupleJudge.git
cd CoupleJudge

# 前端依赖
cd frontend
npm.cmd install
cd ..

# 后端依赖：在项目根目录创建虚拟环境（首次才需要）
py -m venv .venv
& ".\.venv\Scripts\python.exe" -m pip install -r ".\backend\requirements.txt"
```

如果已有 `.venv`、`node_modules` 和本地 SQLite 数据库，**不需要为每次启动重复安装或初始化**。如果仓库为私有仓库，克隆前需要具有访问权限。

### 2. 配置本地开发环境

后端的开发配置保存在 `backend/.env`，由 `backend/start-dev.ps1` 读取。需要在本地配置微信小程序 AppID、AppSecret 和数据库连接地址；**不要提交真实 AppSecret、访问令牌或生产数据库凭据**。

```dotenv
# 以下只是变量名示例，不包含真实凭据
COUPLEJUDGE_WECHAT_APP_ID=your_wechat_mini_program_appid
COUPLEJUDGE_WECHAT_APP_SECRET=your_local_secret
COUPLEJUDGE_DATABASE_URL=sqlite:///YOUR_LOCAL_DATABASE_PATH
```

前端开发环境（`frontend/.env.development`）配置 API 基础地址：

```dotenv
# 电脑模拟器单独调试时可以使用 127.0.0.1
# Android / iPhone 局域网真机调试需使用电脑在同一局域网中的 IP
TARO_APP_API_BASE_URL=http://YOUR_COMPUTER_LAN_IP:8000
```

请用 `ipconfig` 检查当前电脑 IPv4 地址；IP 改变后要修改上述地址，并**重启 Taro**才能重新注入环境变量。`0.0.0.0` 是后端监听地址，不是客户端连接地址。

> ⚠️ 局域网明文 HTTP 仅用于受控开发调试。微信正式体验与发布需要符合平台要求的 **HTTPS、合法 request 域名及公网可访问后端**，不能把家庭网络的 8000 端口直接暴露到互联网，也不应将关闭域名安全检查当作上线方案。

### 3. 启动 FastAPI（PowerShell 窗口 A）

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

预期出现 `Uvicorn running on http://0.0.0.0:8000` 和 `Application startup complete.`。如项目实际不在该目录，请将 `cd` 路径换成自己的项目路径。

健康检查：

- 电脑：`http://127.0.0.1:8000/health`
- 手机（同一局域网）：`http://<电脑局域网IPv4>:8000/health`
- 开发 API 文档：`http://127.0.0.1:8000/docs`

未登录访问受保护接口返回 `401` 是安全设计；未绑定情侣时查 `/api/v1/couples/me` 可能得到 `404`。

### 4. 启动 Taro（独立终端窗口 B）

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

等待 `Webpack Compiled successfully` 和 `Watching...`。保持终端运行，源码更新会触发增量编译。确认根目录不同的用户需相应调整 `cd` 路径。

### 5. 微信开发者工具和手机真机调试

1. 使用微信开发者工具打开已有的 `frontend/` 项目，确保 `project.config.json` 使用有效的**小程序** AppID。
2. `miniprogramRoot` 应指向 `dist/`；不要手工编辑构建后的 `dist/` 文件。
3. 选择「编译」，在模拟器检查页面；需要真机时使用「真机调试」，选择 **Android** 或 **iOS**。
4. 当前开发者工具的实践流程是**每次连接一部手机**：先在一加 Android 执行一个操作，再切换 iPhone 继续。服务器中的情侣关系和已保存建议不会因切换调试设备而丢失。
5. 真机上的「已连接」表示**调试器已连接**，不等于情侣账号已绑定；业务 API 是否成功应查看 FastAPI 日志及页面实际状态。

**停止开发服务：** 在 Taro 的终端按 `Ctrl + C`（CMD 如询问是否终止批处理则输入 `Y`），再在 FastAPI 的 PowerShell 按 `Ctrl + C`。已保存的代码和 SQLite 数据不会因正常停止服务而自动删除。

<a id="api"></a>

## 核心 API（`/api/v1`）

所有涉及情侣私密数据的业务请求都需要后端身份验证和相应授权。下面列出已检查过的主要接口；字段细节以当前 `backend/app/schemas/` 和本地 `/docs` 为准。

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| `POST` | `/auth/wechat/login` | 微信凭据换取应用会话 |
| `GET` | `/couples/me` | 查询当前情侣关系 |
| `POST` | `/couples/invites` | 创建情侣邀请码 |
| `POST` | `/couples/invites/accept` | 接受情侣邀请码 |
| `POST` | `/decisions` | 创建决策邀请 |
| `GET` | `/decisions?limit=20&offset=0` | 分页查询当前账号的决策列表 |
| `GET` | `/decisions/{case_id}` | 读取某次决策详情 |
| `GET` | `/decisions/invitations/pending` | 查询收到的待处理决策邀请 |
| `POST` | `/decisions/{case_id}/invitation/respond` | 接受或拒绝决策邀请 |
| `PATCH` | `/decisions/{case_id}/proposal` | 当前账号提交自己的方案和理由 |
| `GET / POST` | `/decisions/{case_id}/recommendation` | 读取已有建议 / 首次生成并保存建议 |
| `GET / PATCH` | `/decisions/{case_id}/constraints` | 查询 / 设置结构化条件（V2） |
| `GET / POST` | `/decisions/{case_id}/outcome` | 查询 / 上报最终结果 |
| `GET` | `/decisions/{case_id}/outcome/reviews` | 查询本人的确认和双方确认数量 |
| `POST` | `/decisions/{case_id}/outcome/confirmation` | 本人明确同意或提出异议 |
| `POST` | `/decisions/{case_id}/outcome/feedback` | 本人独立提交满意度等反馈 |
| `POST` | `/decisions/{case_id}/outcome/revision` | 发生异议后按规则修订结果 |

### 结果与确认特别说明

- `final_choice` 可为 `option_a`、`option_b`、`other` 或 `undecided`。仅选择 `other` 时必须填写 `other_detail`。
- **结果由一人提出时，后端当前会设置 `decision.status = "completed"`，这并不等于双方都已同意。**
- 必须查询确认摘要中的 `mutually_confirmed`：只有两个真实用户各自提交 `confirmed`，且无 `disputed`，才可在 UI 上显示「双方已共同认可」。
- 发生争议时，仅允许符合规则的上报人修订；新版本需要双方重新确认。**不允许前端自行冒充 A/B 用户或直接绕过确认。**
- 各人的主观评分属于个人反馈，不应将另一半的私人原始评分暴露到公开界面。

<a id="recommendations"></a>

## 规则建议系统：V1 / V2

### V1 — 可解释的规则模板（已真机验证）

依据决策主题、双方方案是否相同及一些安全信号选择相应讨论模板；双方必须分别提交方案和理由后才能生成。**它不理解自然语言理由的深层语义**，不应宣传为 AI 已经“读懂情侣内心”。

### V2 — 双方结构化约束分析（后端已实现）

当双方都填写结构化信息时，检查预算、可用时间、估算费用/时长及必要条件；每个备选方案都需与**双方的约束**比较。如果资料不足或币种不匹配，应提示补充或修正，不虚构可行性判断。支持的标签包括室内/室外、安静、素食选项、无障碍、公共交通可达、宠物友好等。

V2 不使用性别、历史让步次数或爱情银行数据作为判断依据，也不会自动指定最终赢家。

### 未来方向（未实现）

真正理解双方理由和偏好的 AI 语义建议可作为后续独立版本研究；接入外部模型前需要单独评估隐私、费用、错误处理和安全边界，不应把规划功能写成现有能力。

<a id="testing"></a>

## 测试和验证

### 后端自动化测试

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\backend"
& "..\.venv\Scripts\python.exe" -m unittest discover -s tests -v
```

2026-10-14 的第 18 步文档曾记录 **129 项测试通过**；此后已继续开发，**当前测试总数和通过情况应以重新执行结果为准**，不能直接沿用旧数字作为本版本的已验收结论。

只读检查当前 Alembic 版本：

```powershell
& "..\.venv\Scripts\python.exe" -m alembic -c alembic.ini current
```

**不要为了运行测试或对照 README 而随意删除/重置真实开发数据库、运行旧初始化脚本或强制重新迁移。**

### 已完成的跨设备主流程验证

开发过程中已使用**一加 OnePlus Android + 一台 iPhone**，对应两个不同的真实微信账号，确认过：

- 邀请码建立情侣关系，之后由各自账号访问情侣业务数据。
- 一方发起共同决策，另一方接受；两端分别填写方案与理由。
- 后端接收两次独立提案请求；决策列表显示双方已填写。
- Android 生成并保存一份 `rules-v1` 规则建议；iPhone 从后端读取**相同建议**。

尚未验证：最终结果提交、双方独立确认、异议修订前端全流程、私人反馈回访、公开环境部署。

<a id="roadmap"></a>

## 下一步开发计划（从 Step 6.71 继续）

1. **Step 6.71：注册最终决定页面。** 在 [`frontend/src/app.config.ts`](./frontend/src/app.config.ts) 的 `pages` 数组中增加 `'pages/decision-outcome/index'`，不改变现有四个 TabBar。
2. **Step 6.72：连接页面。** 从已验证的 [`decision-recommendation/index.tsx`](./frontend/src/pages/decision-recommendation/index.tsx) 建立到 [`decision-outcome/index.tsx`](./frontend/src/pages/decision-outcome/index.tsx) 的入口，仅对已有建议的决策开放。
3. **Step 6.73：编译和页面验证。** 确认 Taro 成功编译、`dist/app.json` 包含新路由，并在模拟器打开页面。
4. **Step 6.74～6.75：双账号验证最终决定。** 由一方明确提出测试结果，两位用户分别确认；`1/2` → `2/2`，最后仅当 `mutually_confirmed=true` 才显示共同认可。
5. **后续：** 争议修订 UI、个人反馈、爱情银行完整体验、历史记录状态、异常与隐私测试；之后再考虑生产 HTTPS 部署和公开内测。

> **重要：最终结果目前可能不可直接覆盖。** 测试前必须确保双方知道这是开发案例，避免无意把已经保存的决策提前标记为完成。

<a id="release"></a>

## 发布前检查（尚未完成）

- 可长期运行的 HTTPS API 服务、合法微信请求域名、正式数据库及备份恢复方案。
- 账号会话生命周期、权限越权/跨情侣访问、双击与网络重试的安全验证。
- 数据保护与隐私政策：存储范围、数据保留期限、注销/解绑和删除流程。
- Android / iOS 真机兼容、慢网络、错误提示、断线恢复及小程序包体积。
- 决策结果与双方确认状态的一致性、争议修订的版本校验。
- 适当的产品内测与用户体验评估；根据实际使用再决定是否扩展 AI 能力。

<a id="contributing"></a>

## 开发与协作提醒

- 源码始终修改在 `frontend/src/` 与 `backend/app/`，**不要直接改 `frontend/dist/`**。
- `backend/app/models/decision.py` 是 ORM 数据模型；`backend/app/api/decisions.py` 是 API 路由。它们不是同一个文件。
- `.env`、`.env.*`、数据库、访问令牌、AppSecret 与任何真实用户私密内容不得进入公开提交。
- GitHub Desktop 若提示「远程有本地尚未获取的提交」，应先 `Fetch`，检查差异并安全拉取/合并；**不要强制 Push 或覆盖远程历史**。
- 项目仍处于开发阶段；README 不构成可公开上线、安全合规或专业关系咨询能力的承诺。

---

**维护者备注**：本 README 更新于 **2026-10-16**。当前未提供经过验证的公开发布版本，开源许可证、贡献流程和长期支持方式请以仓库实际配置为准；如果仓库没有 `LICENSE`，不要默认认定代码已授权任意第三方重用。
