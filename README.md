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
  <strong>🌐 语言 / Language：</strong>
  <a href="./README.md"><strong>简体中文（默认）</strong></a> ·
  <a href="./README.en.md">English</a>
</p>

> **开发预览 / Development Preview — 尚未公开发布**  
> **更新：2026-10-22｜最新实测截至 2026-10-21 夜间｜Step 6.80.15**  
> 本文以双手机实际测试和开发记录为依据；今日未推送的修改还需要从本地 E 盘 Commit & Push。本文不宣称已完成正式部署、安全审计或全面自动化回归。

## 阅读导航

[进度仪表盘](#progress) · [项目介绍](#overview) · [已验证功能](#status) · [决策流程](#workflow) · [技术结构](#architecture) · [Windows 启动](#quick-start) · [推荐算法](#recommendation) · [API 与数据](#api) · [测试记录](#testing) · [下一步](#roadmap) · [安全与发布](#release) · [开发交接](./docs/CoupleJudge_DEV_HANDOFF.md)

<a id="progress"></a>

## 📊 开发进度仪表盘（每轮收工更新）

> **最后验证：2026-10-21｜进度节点：Step 6.80.15｜下次起点：Step 6.80.16。**  
> **百分比为人工按里程碑估算**，用于管理开发范围，并非自动化测试通过率、代码完成比例、产品质量分数或 GitHub 提交量。进度计算要区分「在本地真机跑通」和「满足公开发布条件」。

| 进度维度 | 可视化 | 估计 | 口径说明 |
| --- | --- | ---: | --- |
| **本地核心双人决策流程** | `█████████░` | **90%** | 登录、双方案、随机推荐、确认/异议/修订、爱情银行、个人反馈已跑通主要正常场景；仍需边界回归 |
| **1.0 整体功能完善度** | `███████▌░░` | **75%** | 结构化条件 UI / 全流程、异常及并发处理、细节体验和测试还需补齐 |
| **可公开发布准备度** | `████░░░░░░` | **40%** | 生产 HTTPS/域名、部署、数据库备份、隐私政策、安全合规、稳定性和审核尚未完成 |

### 功能里程碑图（GitHub 原生 Mermaid，可随进度编辑）

```mermaid
flowchart LR
  A["✅ 微信登录与情侣绑定"] --> B["✅ 邀请与双方提案"]
  B --> C["✅ 100 词加权随机推荐"]
  C --> D["✅ 独立确认 / 异议修订"]
  D --> E["✅ 爱情银行 / 私人反馈"]
  E --> F["🟡 边界测试 / 结构化条件完整验收"]
  F --> G["⬜ 生产 HTTPS / 安全合规 / 微信发布"]
```

### 当前验收快照

| 指标 | 当前证据 | 状态 |
| --- | --- | --- |
| 两个真实微信账号 | 一加 Android、iPhone 分别完成关键流程 | ✅ 已验证 |
| 随机推荐测试 | A 52.44%、B 47.56%，实际抽中 B，两机读取一致 | ✅ 一个真实案例通过 |
| 双方最终确认 | 两个测试案例最终达到 2/2 | ✅ 两个案例通过 |
| 爱情银行累计 | 一加 Android 显示 2 次，方案 A 0 次 / B 2 次 | ✅ Android 通过；iPhone 的第二次累计待测 |
| 个人反馈隔离 | iPhone 5/5、一加 3/5，互不覆盖 | ✅ 一个案例双机验证 |
| 全量自动化、安全及上线测试 | 尚未完成全面验收 | ⬜ 待完成 |

**下次唯一优先验收项：** Step 6.80.16 — 用 iPhone 只读核查爱情银行新累计是否也是 **2 次**，历史是否包含两个决策案例。无需重新创建、重新抽签或重复提交已完成的决定。

**文档维护约定：** 今后每次开发结束时，更新本节的日期、Step、三项进度估算、里程碑图、已验证证据和下一步；同时更新 [`docs/CoupleJudge_DEV_HANDOFF.md`](./docs/CoupleJudge_DEV_HANDOFF.md)。不因为一次编译成功便把未做真机/自动化测试的功能标记为完成。

<a id="overview"></a>

## 项目介绍

**更连接（CoupleJudge）** 面向情侣之间日常、低风险的共同决定，例如吃什么、去哪儿、如何安排周末。两人使用各自微信账号提交方案和理由，阅读系统提供的**讨论建议**，再各自决定是否认可最终结果。

**它不是裁判。** A、B 只是提交方案的角色，不代表性别、对错、赢家或谁必须让步。推荐权重不是正确率；系统不会因为抽中某一方案就自动替两个人确认。

**产品边界：**

- 不把历史让步次数、性别、私人评分用于决定本次谁更应该让步。
- 严重伤害、威胁、胁迫等情况不适合用娱乐式随机推荐处理；现有安全信号规则只是初级防护，并非完整风险识别。
- 当前推荐引擎是**关键词与规则系统，不是大语言模型的语义理解**。
- 个人满意度只对本人展示；双方共同认可状态由后端分别核实。

<a id="status"></a>

## 当前开发状态

| 模块 | 目前状态 | 已验证范围与注意事项 |
| --- | --- | --- |
| 微信真实登录和情侣绑定 | ✅ 双账号真机通过 | 一加 Android 与 iPhone 分别登录、建立情侣关系 |
| 决策邀请 / 接受邀请 | ✅ 双账号通过 | 发起、接受、读取邀请状态 |
| 双方独立提交方案及理由 | ✅ 双账号通过 | 后端按登录身份保存各自的提案 |
| 共同建议 `rules-v1` | ✅ 既有案例双机通过 | 早期可解释规则模板；原有历史结果保留 |
| 关键词加权随机建议 `keyword-random-v0.1` | ✅ **单个新案例端到端验证** | 100 词基础模块、算法导入、真实推荐、跨手机读取一致 |
| 结构化约束建议 | 🟡 后端具备 | 预算、时间等结构化约束的完整 UI / E2E 仍待进一步验收 |
| 最终决定 / 双方独立确认 | ✅ 双账号通过 | 原结果提出者提交后自动计入本人确认，另一人须独立表态；达成 2/2 |
| 异议和结果修订 | ✅ 一个案例通过 | V1 异议 → V2 修订 → 双方重新认可；归档完整性仍可做数据库核验 |
| 爱情银行 | ✅ Android 统计与历史通过；首次案例双机通过 | 新案例累计到 **2 次**；**iPhone 对新累计 2 次的同步尚待验证** |
| 独立个人反馈 | ✅ 双账号通过 | iPhone 5/5、一加 3/5 的首个案例；互不覆盖；新案例单方反馈展示通过 |
| 上线部署 / 合规 / 稳定性 | ⬜ 尚未完成 | 生产 HTTPS、合法域名、部署、数据保护、备份、异常回归、安全审查等 |

这里的「✅」只代表**表内写明的范围**已经测试，不等于所有边界条件都覆盖。

<a id="workflow"></a>

## 共同决策流程

```text
双方使用独立微信账号 → 建立情侣关系
                 ↓
         A 发起决策邀请
                 ↓
          B 接受邀请
                 ↓
     A / B 分别提交方案与理由
                 ↓
  后端生成并保存一份可解释的推荐
  ├─ 风险信号：安全提示，不随机抽签
  ├─ 相同方案：显示共同选择
  ├─ 结构化约束：保留原有规则分支
  └─ 普通不同方案：关键词加权随机推荐
                 ↓
       双方阅读推荐并协商
                 ↓
     一方记录最终结果（自动确认本人）
                 ↓
       另一方独立认可 / 提出异议
                 ↓
     认可 2/2 ─────→ 爱情银行
        │                    ↓
        └────────→ 双方各自填写私人反馈

     若发生异议 → 原提出者按规则修订版本
                         ↓
                   新版本重新确认
```

**关键区别：** 数据库中的 `decision.status = "completed"` 只表示已经上报了结果，**不能当作双方同意**；只有 `mutually_confirmed = true` 才能显示「双方已共同认可」。

<a id="recommendation"></a>

## 关键词加权随机推荐 v0.1

词库设计文件：[`docs/ideas/CoupleJudge_Keyword_Weighted_Random_Recommendation_v0_1.md`](./docs/ideas/CoupleJudge_Keyword_Weighted_Random_Recommendation_v0_1.md)。

100 个关键词分成价格、距离、饮食、环境、陪伴、时间、便利、可靠、舒适、情绪与共同价值等 **10 类**。分别扫描 A、B 的方案和理由，计算独立的随机推荐权重。

| 规则 | 数值 |
| --- | ---: |
| A、B 各自初始权重 | 10 |
| 有效命中一个不同关键词 | +0.1 |
| 有效命中一个不同类别 | 额外 +0.5 |
| 完全没有命中有效关键词 | +0.01 |
| 关键词总奖励封顶 | +5 |
| 单方最终权重 | 10.01～15 |

```text
若无命中：S = 10.01
否则：S = 10 + min(5, 0.1 × 不同关键词数 + 0.5 × 不同类别数)

P(A) = S_A / (S_A + S_B)
P(B) = S_B / (S_A + S_B)
```

**2026-10-21 实际测试：**

- A：「这家比较便宜，离家近」「而且好吃」→ **11.80 分 / 52.44%**。
- B：「另一家好吃」「东西新鲜」→ **10.70 分 / 47.56%**。
- 服务端实际随机抽中 **B**（低概率方也有机会被抽中）；iPhone 与一加手机都读到了**同一份已保存推荐**。
- 页面显示规则版本 `keyword-random-v0.1`，包含分数、匹配词与权重说明；后续最终选 B 并实现双方 2/2 确认。

这只是随机**抽中概率**，不是方案质量、成功率或人际关系中的“胜率”。复杂否定句、歧义、同义词、引用语境等仍需扩展测试；**不能把词典匹配宣传成完整语义理解**。

**旧决策不得因为更新算法被重新抽选。** 推荐只生成并保存一次，后续双方读取同一份内容。当前页面的详细匹配数据主要通过已保存的说明文本呈现；结构化审计字段、更多单元测试和分支回归可以继续完善。

<a id="architecture"></a>

## 技术架构与主要目录

| 组件 | 技术 |
| --- | --- |
| 微信小程序 | Taro 4、React、TypeScript、SCSS |
| Web API | FastAPI、Pydantic、SQLAlchemy |
| 开发数据库 | 本地 SQLite（`backend/instance/`） |
| Python 环境 | 项目根目录 `.venv/` |
| 开发工具 | Windows、PowerShell/CMD、Notepad++、微信开发者工具 |
| 源码仓库 | GitHub 私有仓库 `ccczzzh/CoupleJudge` |

```text
CoupleJudge/
├── README.md                    # 当前中文 README
├── README.en.md                 # 英文 README（版本内容需独立同步）
├── docs/
│   ├── CoupleJudge_DEV_HANDOFF.md    # 当前开发交接（本次新增）
│   ├── CoupleJudge_DEV_HANDOFF_2026-10-17.md  # 历史快照
│   ├── ideas/
│   │   └── CoupleJudge_Keyword_Weighted_Random_Recommendation_v0_1.md
│   └── ...
├── ss/                          # 用户指定的历史归档目录；不得擅自清理或挪回
├── frontend/
│   ├── src/
│   │   ├── app.config.ts
│   │   ├── pages/decision-recommendation/
│   │   ├── pages/decision-outcome/
│   │   ├── pages/love-bank/
│   │   └── services/decision-api.ts
│   └── .env.development         # 本地 API 地址，不提交
└── backend/
    ├── start-dev.ps1
    ├── .env                     # 本地密钥，不提交
    ├── instance/                # SQLite 数据，不提交
    └── app/
        ├── api/recommendations.py
        ├── schemas/recommendations.py
        └── services/
            ├── decision_recommendations.py
            ├── decision_recommendations_v2.py
            └── keyword_weighted_random.py  # 2026-10-21 本地新增，待 Push
```

> **版本提示：** 当前远程 `main` 最后确认的提交是 `1ff3a6f`，新增关键词模块等是用户在 Windows E 盘成功测试的本地文件；在 GitHub Desktop 完成 Commit + Push 之前，在线仓库不一定具备上图全部最新功能。

<a id="quick-start"></a>

## Windows 本地启动（已有开发环境）

项目路径：

`E:\Code\Unity Hub\Code\CoupleJudge`

**PowerShell 窗口 A：FastAPI**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

正常会显示 `Application startup complete.`，开发 API 监听 `0.0.0.0:8000`。窗口保持打开。

**PowerShell / CMD 窗口 B：Taro**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

正常会显示 `Webpack Compiled successfully` 和 `Watching...`。窗口保持打开。

**微信开发者工具：** 打开现有 `frontend` 项目，不要新建工程；`miniprogramRoot` 指向 `dist/`。局域网调试时，`frontend/.env.development` 的 `TARO_APP_API_BASE_URL` 应为电脑当前局域网地址，例如 `http://<电脑IPv4>:8000`；IP 更新后重启 Taro。

**真机注意：** 既往 Android「真机调试」曾出现白屏，而微信开发者工具的「预览」模式能够正常打开并访问后端。这是尚未独立排查完的调试模式问题；不要以「预览可用」推定生产 HTTPS 已配置完成。

正常停止：分别在 Taro 和 FastAPI 终端按 `Ctrl+C`，不会清除已经持久化的 SQLite 数据。

### 首次配置 / 安全提示

已有 `.venv`、`node_modules` 和开发数据库时，不必重复初始化。新机器需要按现有依赖文件安装依赖，并在本地设置 `backend/.env` 和 `frontend/.env.development`。

不要将 AppSecret、数据库、JWT、账号信息或真实用户私人陈述提交到 GitHub。开发中的明文 HTTP 仅限可信局域网；**不要直接将本地端口暴露公网**。

<a id="api"></a>

## 核心 API（前缀 `/api/v1`）

| 方法 | 路径（省略前缀） | 用途 |
| --- | --- | --- |
| `POST` | `/auth/wechat/login` | 微信登录并建立应用会话 |
| `GET` | `/couples/me` | 获取当前情侣关系 |
| `POST` | `/decisions` | 新建决策邀请 |
| `GET` | `/decisions` | 获取当前用户决策列表 |
| `PATCH` | `/decisions/{case_id}/proposal` | 保存本人方案和理由 |
| `GET / POST` | `/decisions/{case_id}/recommendation` | 读取已保存建议 / 生成一次建议 |
| `GET / POST` | `/decisions/{case_id}/outcome` | 读取 / 首次上报最终结果 |
| `GET` | `/decisions/{case_id}/outcome/reviews` | 当前用户的反馈状态及聚合确认进度 |
| `POST` | `/decisions/{case_id}/outcome/confirmation` | 本人认可或提出异议 |
| `POST` | `/decisions/{case_id}/outcome/revision` | 根据异议修订、生成新版本 |
| `POST` | `/decisions/{case_id}/outcome/feedback` | 本人满意度及可选感受 |
| `GET` | `/couples/{couple_id}/love-bank` | 共同认可统计 |
| `GET` | `/couples/{couple_id}/love-bank/insights` | 近期统计 |
| `GET` | `/couples/{couple_id}/love-bank/history` | 历史列表 |

所有私密数据路径必须依赖后端登录会话和对应的情侣 / 决策授权；前端不能通过传入任意 user_id 替另一半操作。具体请求与响应结构以 `backend/app/schemas/` 为准。

<a id="testing"></a>

## 验收快照（2026-10-21）

**测试环境：** Windows 本地 FastAPI + SQLite + Taro，两个独立微信账号，一加 Android 与 iPhone。「预览」模式用于部分真机验证。

1. 「看定音」：A 方上报结果，B 方提出异议，结果 V1 → V2 修订，双方重新认可 **2/2**；爱情银行首先记录 **1 次**。
2. 独立个人反馈：iPhone **5/5**、一加 **3/5**，各自刷新后仍显示原评分；不暴露另一半的具体评价。
3. 「关键词测试：周末吃哪家餐厅」：算法独立脚本输出 `PASS`；FastAPI 直接导入输出 `PASS`；真实建议 **11.80/10.70 分、52.44%/47.56%**，随机抽中 B，跨设备读取一致。
4. 第二个案例采用 B，双方认可 **2/2**；一加 Android 爱情银行显示总计 **2 次**，方案 A **0 次**、方案 B **2 次**，历史列表包含两个案例。
5. 新案例一加端反馈 **5/5**、下次愿意、事情是否解决未填写，页面显示已保存；不把未填写误判为失败。

**仍未完成：** 第二个案例在 iPhone 上的爱情银行累计 2 次同步验证、较完整的自动化回归、负面及并发边界、安全隐私与线上环境测试。

### 可执行的独立算法自测

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\.venv\Scripts\python.exe" ".\backend\app\services\keyword_weighted_random.py"
```

预期以 `PASS: 100 keywords...` 开头，并打印 `P(A)=52.44%, P(B)=47.56%`；这是算法内置自测，**不是**完整后端测试套件。

<a id="roadmap"></a>

## 下一步开发计划

**Step 6.80.16：iPhone 验证爱情银行第二次累计同步。** 用另一账号进入爱情银行，核查总计 2 次、A=0、B=2、历史两个案例；只读取，不再提交推荐或最终结果。

之后建议依次处理：关键词匹配边界与安全分流自动化测试；算法与原 `rules-v1`、结构化建议分支的回归；双用户并发操作及幂等；个人反馈权限与隐私审查；页面交互文案优化；数据备份与正式部署准备。

未来 V2 水豚法官、V3 多人 / 临时 / 匿名广场属于**创意储备**，尚未作为已交付的 1.0 功能。

<a id="release"></a>

## 发布前检查（待完成）

- [ ] 稳定的 HTTPS 服务和微信平台要求的合法 request 域名。
- [ ] 正式数据库、迁移、备份及恢复演练；开发 SQLite 不直接作为生产上线方案。
- [ ] 明确个人信息与私人陈述的收集、删除、访问权限及隐私政策。
- [ ] 登录令牌、情侣授权、IDOR、并发提交、重试和异常状态回归。
- [ ] 安全风险分流验证；词典随机不用于胁迫、暴力等高风险决定。
- [ ] 真机网络差异、调试白屏和正式体验环境验证。
- [ ] 微信小程序审核、发布流程及合规确认。

## 协作与 GitHub 保存

开发时优先查看 [`docs/CoupleJudge_DEV_HANDOFF.md`](./docs/CoupleJudge_DEV_HANDOFF.md)；较旧的交接文档保存在 `docs/` 的日期快照或用户指定的 `ss/` 归档目录。**不要把 `ss/` 当作误放文件夹。**

当天结束时在 GitHub Desktop 查看实际 **Changes**，确认仅提交预期源码与文档，特别排除 `.env`、`frontend/.env.development`、`backend/instance/`、`*.sqlite3`、个人密钥和私密业务数据。先 **Commit**（本地保存版本），再 **Push origin**（同步远程）。未推送前不能声称 GitHub 上已经更新。

*English README: [`README.en.md`](./README.en.md). The English text may lag behind this Chinese development snapshot.*
