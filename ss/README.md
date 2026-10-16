# CoupleJudge · 更连接

> 情侣共同决策与相互理解工具 · 微信小程序（开发中）  
> **当前进度：Step 22.9.2 已完成，Step 22.9.3 微信小程序注册待开始**  
> **截至：2026-10-14（英国时间的本次开发会话）**  
> **后端数据库：`0007_decision_invitations`｜本机测试：142 项通过｜尚未上线**

## 1. 产品定位

CoupleJudge（中文名：**更连接**）希望帮助情侣在出现不同意见时，独立表达彼此的想法与现实限制，在充分沟通后共同作出决定。

> **不是评判谁对谁错、谁赢谁输，而是帮助双方更理解彼此。**

正式设计的用户流程：
11
```text
微信登录（尚未接入）
  → 通过情侣邀请码绑定关系（后端已实现，前端演示）
  → 一方提出决策主题并发出“决策邀请”
  → 另一半接受邀请（或拒绝，终止该次邀请）
  → 双方各自填写“我的方案”和“我的理由”
  → 双方提交完整信息后生成可解释建议（V1/V2 规则引擎）
  → 共同记录真实选择：A / B / Other / Undecided
  → 双方分别确认/异议、反馈，必要时修订
  → 符合条件的相互支持记录进入爱情银行
```

**说明：** 目前上述闭环已分为后端业务逻辑和前端演示页面分别开发，**尚未通过真实微信账号连接为端到端可用流程**。

### 必须遵守的产品与数据规则

1. `Partner A` 只能填写 `option_a` / `reason_a`；`Partner B` 只能填写 `option_b` / `reason_b`。谁发起主题邀请与谁是 A/B **没有必然关系**；A/B 也不代表性别或对错。
2. 前端面向用户只显示 **「我的方案」「我的理由」**，不让用户手动挑选 Option A/B。
3. 决策邀请与建立情侣关系使用的 **12 位情侣邀请码**是两种不同机制。
4. **爱情银行历史支持次数、性别、过往满意度及让步记录不参与推荐引擎**；当前推荐只能考虑当前决策信息与约束。
5. 一方上报结果不等于双方确认；各自反馈独立、私人评分不对伴侣直接公开为原始评分。爱情银行不等于对自愿让步或关系健康的判定。
6. 规则引擎不假装理解全部情绪与语义；对可能涉及威胁、暴力或胁迫的话题只给出保守安全提示，不能强制“公平折中”。
7. MVP 先采用可解释的规则和模板，**未接入付费或外部生成式 AI**；暂不开发公开评理广场、社区投票、广告或商业推荐。
8. 微信真实身份必须由服务器验证；**禁止使用客户端自报 `user_id` 或 `X-User-Id` 替代正式鉴权**。

## 2. 当前开发进度（Step 22.9.2）

| 子系统 | 状态 | 已核实成果 / 限制 |
|---|---|---|
| FastAPI 后端 | ✅ 开发完成当前阶段 | 本地 `/health`、`/docs`、受保护业务 API |
| 数据模型、SQLite、Alembic | ✅ 当前阶段完成 | 迁移到 `0007_decision_invitations`，自动备份已生成 |
| 后端自动测试 | ✅ 本机通过 | **142 tests，OK**（截图确认） |
| Alembic 完整性 | ✅ 本机通过 | `0007_decision_invitations (head)`；`No new upgrade operations detected.` |
| 情侣关系邀请码 | ✅ 后端业务逻辑 | 生成、接受、撤销与防重复绑定；无真实微信账号联调 |
| 决策主题邀请 | ✅ 后端实现 | 创建后 `pending`，可由另一半 `accept` 或 `decline` |
| 邀请权限 | ✅ 自动测试覆盖 | 不能回复自己的邀请、外人不可读取、拒绝后不能继续 |
| 双方独立提案 | ✅ 后端实现 | A/B 分别修改自己的字段，邀请接受后才能提交完整方案和理由 |
| 决策推荐 V1 / V2 | ✅ 后端实现 | 规则模板、预算/时间/必要条件；双方完整方案与理由是统一前置条件 |
| 结果确认/修订及爱情银行 | ✅ 后端实现 | 个人反馈、双方确认、历史修订、支持记录与统计 |
| 未登录访问保护 | ✅ 手动验证 | Swagger 中 `GET /decisions/invitations/pending` 返回 **401 Unauthorized** |
| Taro 前端 H5 | ✅ 本地演示 | React + TypeScript + Sass，H5 构建与热更新已验证 |
| 四个 Tab | ✅ 演示完成 | 首页／决策／爱情银行／我的；部分为占位页面 |
| 情侣连接页面 | ✅ 演示完成 | 邀请码表单及提示，**未执行真实绑定** |
| 决策邀请与个人提案页面 | ✅ 演示完成 | 主题邀请、接受/暂不参与、个人方案及理由填写与校验；尚未写后端 |
| 微信小程序账号、AppID | ⏸ 待开始 | 用户尚未注册微信小程序，尚无正式 AppID |
| 微信登录、前后端真实联调 | ⬜ 未完成 | 尚无法用实际情侣账号运行完整流程 |
| 上线部署、真实用户测试 | ⬜ 未完成 | 本地 SQLite 与 H5 演示不等于可发布 MVP |

**备注：** API 文档中可见新邀请接口且 401 检验成功，说明接口注册与拒绝未授权访问正常，**不代表真实双账户 API 端到端联调已完成**。

## 3. 技术栈

| 层 | 当前选型 | 备注 |
|---|---|---|
| 前端 | Taro `4.3.0`、React、TypeScript、Sass、Webpack 5 | 目标微信小程序；目前通过 H5 验证 |
| 前端运行环境 | Windows、Node.js `v24.22.0`、npm | 记录为本阶段曾验证的环境版本 |
| 后端 | Python、FastAPI、Pydantic | API 版本字段目前仍为 `0.18.0-dev`，不代表第 22 步没有完成 |
| 数据层 | SQLAlchemy 2、Alembic | SQLite 开发数据库；生产方案待确定 |
| 迁移版本 | `0001_initial` → `0007_decision_invitations` | 当前本机数据库为 0007 |
| 测试 | Python `unittest` | 142 项后端测试，本机最后一次全部通过 |
| 鉴权 | 开发期拒绝未验证访问；测试依赖注入模拟身份 | `wx.login` / OpenID / 后端会话待实现 |
| 生产部署 | 待选择 PostgreSQL / Supabase、HTTPS 等 | 尚未上线 |

## 4. 项目结构（主要文件夹）

```text
CoupleJudge/
├── README.md                         # 项目总览与本地运行
├── TODOLIST.md                       # 开发任务与继续位置
├── .venv/                            # Python 虚拟环境（不要提交）
├── backend/
│   ├── alembic.ini
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py                   # FastAPI 入口，包含邀请路由
│   │   ├── dependencies.py           # 身份依赖；正式微信登录未接入
│   │   ├── api/                      # decisions、decision_invitations 等
│   │   ├── models/                   # ORM；Decision 含 invitation_status
│   │   ├── schemas/                  # Pydantic 校验
│   │   └── services/                 # 决策、结果、爱情银行、V1/V2 规则
│   ├── migrations/versions/          # 0001～0007；不是 backend/alembic/versions
│   ├── scripts/upgrade_step22_8.py  # 0006→0007 备份并升级；已执行成功
│   ├── tests/                        # 142 项回归 / 邀请专项测试
│   └── instance/                     # SQLite 数据库与 backups/（不提交）
├── frontend/
│   ├── src/
│   │   ├── app.config.ts            # 主导航与页面注册
│   │   ├── assets/                   # 双色爱心标识与 TabBar 图标
│   │   └── pages/
│   │       ├── index/               # 首页
│   │       ├── decisions/           # 决策主题/入口
│   │       ├── love-bank/           # 爱情银行（演示/占位）
│   │       ├── profile/             # 我的（演示/占位）
│   │       ├── couple-link/         # 情侣绑定（演示）
│   │       ├── decision-invite/     # 接收邀请（演示）
│   │       └── my-proposal/         # 我的方案与理由（演示）
│   └── package.json
└── docs/development/STEP22_8_GUIDE.md
```

> 上面是本阶段已确认的主要结构示意，并非完整文件清单；按你本地实际目录为准。

## 5. Windows / Cursor 本地运行方法

项目示例位置：`E:\Code\Unity Hub\Code\CoupleJudge`。

### 5.1 运行后端测试

```powershell
cd 'E:\Code\Unity Hub\Code\CoupleJudge\backend'
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

当前本机验收：`Ran 142 tests ... OK`。

### 5.2 查看数据库版本与模型一致性

```powershell
..\.venv\Scripts\python.exe -m alembic -c alembic.ini current
..\.venv\Scripts\python.exe -m alembic -c alembic.ini check
```

当前验收：`0007_decision_invitations (head)`，以及 `No new upgrade operations detected.`。

**已经升级到 0007：不要重复执行 `scripts.upgrade_step22_8`、旧迁移/初始化/基线登记脚本，不要删除数据库。** 迁移备份保存在 `backend/instance/backups/` 下。

### 5.3 启动 FastAPI

```powershell
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- 文档：`http://127.0.0.1:8000/docs`
- 健康检查：`http://127.0.0.1:8000/health`
- `Ctrl + C` 停止。
- 未登录访问业务 API 返回 `401` **是设计上的保护措施**。

### 5.4 在另一个终端启动 Taro H5

```powershell
cd 'E:\Code\Unity Hub\Code\CoupleJudge\frontend'
npm.cmd run dev:h5
```

使用终端输出的本地 H5 地址打开浏览器（本阶段使用过端口 `10086`）。可在 Edge 开发者工具中切换手机模拟视图。

> UI 中显示的主题「一起看电影」、未绑定提示和方案填写均为**演示内容**，目前没有登录、发送邀请或持久化草稿的功能。

## 6. 决策邀请：新版业务流程

| 当前状态 | 含义 | 允许的后续操作 |
|---|---|---|
| `pending` | 等待另一半回应 | 被邀请者可接受或拒绝；双方暂不能提交方案或推荐 |
| `accepted` | 邀请已接受 | 双方各自填完整方案/理由，满足条件后推荐 |
| `declined` | 邀请被拒绝 | 不再提交方案、约束或推荐；本版如需讨论重新创建邀请 |
| `NULL`（旧记录） | 0007 前历史决策，未采用邀请流程 | 为历史兼容保留旧流程；**不表示已经接受过邀请** |

邀请状态 `invitation_status` 与决策生命周期 `status`（例如 `created`、`recommended`、`awaiting_outcome`、`completed`）是两个不同字段。另有 `invitation_responded_at` 保存回应时间。

### 新增 API（都需要真实身份验证）

业务路径统一前缀 `/api/v1`：

| Method | URL | 功能 |
|---|---|---|
| `POST` | `/decisions` | 仅用主题创建本次决策，新邀请变为 `pending` |
| `GET` | `/decisions/invitations/pending` | 只读取当前用户收到的待处理邀请 |
| `POST` | `/decisions/{case_id}/invitation/respond` | 对方用 `{"action":"accept"}` 或 `{"action":"decline"}` 回应 |
| `GET` | `/decisions/{case_id}` | 获取当前决策的状态与信息 |
| `PATCH` | `/decisions/{case_id}/proposal` | 在邀请已接受后提交自己对应的方案和理由 |
| `PATCH` | `/decisions/{case_id}/constraints` | 提交自己对应的预算、时间及结构化条件 |
| `POST` | `/decisions/{case_id}/recommendation` | 双方提案完整后生成并保存推荐 |

其他结果管理、反馈修订、爱情银行接口延续原有实现，详情请查看 Swagger `/docs` 与 `docs/development/STEP22_8_GUIDE.md`。

### 已验证的权限边界

- `created_by` 从已验证的服务端用户身份得出；可以是 A 或 B。
- 发起人不能回应自己的邀请；另一半独立接受/拒绝；非该情侣成员无权读取。
- `pending`/`declined` 阻止新决策的提案、约束、推荐和结果写入。
- 接受后，A/B 分别对自己的方案、理由和结构化条件负责。
- 生成 V1 或 V2 建议前，双方的方案和理由都必须完整填写。
- V2 依据双方本次填报的条件，**不能**参考爱情银行历史或私人评分。

## 7. 前端演示现状及范围

已实现并在 H5 测试的内容：

- 蓝／粉双配色、双手爱心 Logo 的首页；底部四个 Tab。
- 「尚未绑定伴侣」入口跳转到情侣连接页；邀请码输入与提示（未连接后端）。
- 决策主题页：发起邀请时要求填写主题；完成填写后仍提示正式登录接入后开放。
- 「收到邀请」演示页：接受／暂不参与按钮可触发正确提示，但不会写入真实状态。
- 「我的方案与理由」演示页：两个字段分别录入、空白校验与完整输入提示均已测试；返回再进入页面正常。
- **未实现**：真实账户数据、发送/接受 API 联调、独立方案持久化、推荐展示、完整反馈与爱情银行 UI。

## 8. 数据安全与尚未上线的原因

- SQLite 及备份、`.venv/`、`.env`、微信 AppSecret 和任何真实情侣敏感内容**不要提交 GitHub**。
- 认证目前是有意的 `401` 拒绝策略；单测依赖覆盖模拟用户身份不构成真实登录。
- 正式上线前仍需完成：微信小程序注册及 AppID、`wx.login` 服务端换取 OpenID、自有会话管理、真实双用户联调、HTTPS/合法域名、隐私政策及删除/解绑权限、安全审计、生产数据库迁移及备份恢复演练。
- 前端 npm 安装阶段曾出现依赖安全告警，发布前需逐项核查；**不要无审查运行 `npm audit fix --force`**。
- **当前状态不是可发布、可向真实情侣开放的 MVP。**

## 9. 下次开发从哪里继续

**下一步：Step 22.9.3 — 注册微信小程序。**

1. 在电脑浏览器打开微信公众平台：<https://mp.weixin.qq.com/>。
2. 选择「立即注册」→「小程序」，进入邮箱注册页面。
3. 根据注册资格确认个人／企业等主体类型；取得正式 AppID 后再做微信登录配置。
4. 如注册需要验证码或主体资格证明，按平台提示核验；不要把验证码、密码或 AppSecret 提交聊天或 GitHub。

账号未注册前，可以继续改善 H5 演示，但不能把演示 Toast 称作正式邀请成功。

开发任务、风险和验收清单见 [TODOLIST.md](TODOLIST.md)。
