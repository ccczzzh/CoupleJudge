# CoupleJudge · 更连接

> 情侣共同决策与相互理解工具（WeChat Mini Program，开发中）  
> **项目状态：第 18 步完成｜后端本地开发阶段｜尚未上线**  
> 文档更新：**2026-10-14**｜后端开发版本：`0.18.0-dev`｜数据库迁移：`0006_decision_constraints`

## 1. 项目介绍

CoupleJudge（更连接）希望帮助情侣在意见不一致时，更好地理解彼此的想法、限制和感受，并在充分沟通后共同作出决定。

**使命：不是判断谁对谁错，也不是让一方赢，而是帮助双方更理解彼此。**

核心闭环：

```text
建立情侣关系
    ↓
创建决策（明确双方方案与理由）
    ↓
生成可解释的规则建议（可拒绝判断）
    ↓
记录真实结果（A / B / 其他 / 未决定）
    ↓
双方独立确认或提出异议，并填写各自反馈
    ↓
已确认结果进入爱情银行的相互支持记录
    ↓
查看历史与温和提醒，促进后续沟通
```

### 产品底线

1. **Partner A 提出 Option A / Reason A；Partner B 提出 Option B / Reason B。** 双方不能代填另一方的方案与理由；A/B 是角色编号，不表示性别，也不表示对错。
2. **爱情银行历史支持次数永不参与决策推荐。** 不采用“以前你让过，所以这次该你赢”的规则。
3. **支持记录不等于自愿让步的事实认定。** 只有双方确认、最终选中 A 或 B 且有明确支持方向时才计入；不把它当作关系健康分数。
4. 一方上报结果不等于双方确认；每个人的满意度、再次选择意愿及解决情况分别记录，不用一人的反馈代表两个人。
5. 建议供讨论，不自动执行最终选择；面对安全风险，不强制要求双方折中。
6. **MVP 优先规则引擎与模板，不接入外部生成式 AI。** 不对使用者宣称已具备真实情感理解或客观裁决能力。
7. 私密数据默认不公开；公共评理、社区和商家合作均不属于当前 MVP。

## 2. 当前开发状态（2026-10-14）

| 领域 | 当前状态 | 说明 |
|---|---|---|
| FastAPI 后端框架 | ✅ 已完成基础功能 | `/health`、OpenAPI 文档和受保护业务路由 |
| SQLAlchemy 数据模型 | ✅ 已实现 | UUID 标识、业务模型、关联与基本约束 |
| 本地 SQLite 数据库 | ✅ 已完成 | 持久化到 `backend/instance/`；不等于生产数据库 |
| Alembic 数据库迁移 | ✅ 已完成 | 从 `0001_initial` 逐步升级到 `0006_decision_constraints` |
| 情侣邀请与绑定 | ✅ 后端已实现 | 邀请码创建、接受、撤销及相应校验；未有真实登录交互 |
| 双方独立提案 | ✅ 后端已实现 | A 只填写自己的 A 方案，B 只填写自己的 B 方案 |
| 推荐引擎 V1 | ✅ 后端已实现 | 按类别采用规则与模板，含高风险关键词的保守提示 |
| 推荐引擎 V2 | ✅ 后端已实现 | 比较双方预算、时间、必要条件；数据不全时不强行判断 |
| 结果上报、确认与修订 | ✅ 后端已实现 | 独立反馈、异议、历史版本与重新确认 |
| 爱情银行 | ✅ 后端已实现 | 经双方确认的支持记录、历史、时间窗口统计及温和提示 |
| 自动化测试 | ✅ 第 18 步已由开发者确认完成 | 本阶段测试套件 **129 项**，可用下方命令复核 |
| 微信小程序注册 / 真实登录 | ⏸ 待解决 | 注册时短信验证码未收到；**不能**使用客户端自报用户 ID 绕过认证 |
| Taro / React / TypeScript 前端 | ⬜ 尚未实现业务页面 | 计划从第 19 步开始；如 AppID 仍不可用，先本地 H5/模拟数据预览 |
| PostgreSQL / Supabase / 正式部署 | ⬜ 尚未完成 | 当前仅本地 SQLite，不代表可上线 |
| 微信通知、真实用户内测 | ⬜ 尚未完成 | 目前温和提醒仅为 API 返回的文案，不自动推送 |

**当前定位：后端主要业务逻辑已有自动测试覆盖，但还没有真实微信身份、正式前端、生产安全验收或真实情侣端到端测试，因此不是可发布的 MVP。**

## 3. 技术栈

| 层 | 已使用 | 规划中／未接入 |
|---|---|---|
| API 服务 | Python、FastAPI、Pydantic | 正式鉴权、HTTPS 部署与监控 |
| ORM / 迁移 | SQLAlchemy 2、Alembic | PostgreSQL 生产迁移演练 |
| 数据库 | SQLite（仅本地开发） | PostgreSQL / Supabase（待最终确认） |
| 测试 | Python `unittest`、FastAPI 测试客户端 | 前端测试、端到端测试、真实环境验证 |
| 前端 | `frontend/` 项目目录已规划 | Taro + React + TypeScript、微信开发者工具 |
| 身份 | 单测采用模拟身份依赖 | `wx.login`、服务端 OpenID 换取与自身会话管理 |

> 注意：单元测试中的模拟身份仅供测试；真实业务 API 在没有登录时返回 `401 Unauthorized` 是当前**有意设置的安全保护**。

## 4. 项目结构（主要目录）

```text
CoupleJudge/
├── README.md                       # 本文档：入口、现状、运行方法
├── TODOLIST.md                     # 当前任务及下一步（以这份为准）
├── .gitignore
├── .venv/                          # 本地 Python 虚拟环境（不提交）
├── backend/
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── app/
│   │   ├── main.py                 # FastAPI 入口
│   │   ├── dependencies.py         # 当前未接入登录，默认拒绝访问
│   │   ├── models/                 # ORM 数据模型
│   │   ├── schemas/                # 输入与输出校验
│   │   ├── services/               # 情侣、决策、结果、爱情银行、规则引擎
│   │   └── api/                    # HTTP 路由
│   ├── migrations/versions/        # Alembic 0001～0006
│   ├── scripts/                    # 数据库初始化及分阶段升级脚本
│   ├── tests/                      # 自动化测试
│   └── instance/                   # 本地 SQLite 和备份；不提交 Git
├── frontend/                       # 待完善的小程序前端
├── database/                       # 数据设计相关资料
├── docs/
│   ├── database/DATA_DICTIONARY.md
│   └── development/              # 分阶段说明与进度
├── assets/                         # 品牌图像、UI 素材
└── archive/                        # 历史方案与备份（按需归档）
```

实际目录可能随开发逐步增加。文档记录的是第 18 步后确认的核心结构，而非每个文件的完整清单。

## 5. Windows 本地运行

以下命令在 **Cursor / PowerShell** 中运行，默认项目位置：

`E:\Code\Unity Hub\Code\CoupleJudge`

### 5.1 进入后端目录

```powershell
cd 'E:\Code\Unity Hub\Code\CoupleJudge\backend'
```

### 5.2 安装／同步依赖（已有虚拟环境时）

```powershell
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 5.3 运行全部自动化测试

```powershell
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

**第 18 步预期：** `Ran 129 tests ...`，最后显示 `OK`。

### 5.4 查看数据库迁移状态（只读检查）

```powershell
..\.venv\Scripts\python.exe -m alembic -c alembic.ini current
..\.venv\Scripts\python.exe -m alembic -c alembic.ini check
```

**第 18 步预期：** `0006_decision_constraints (head)`，以及 `No new upgrade operations detected.`。

**已升级到 `0006` 后，不要重复运行 `scripts.upgrade_step18`、早期升级脚本、数据库初始化或 Alembic 初始登记脚本。** 如遇结构不匹配，先保存完整日志，不要删除 `backend/instance`。

### 5.5 启动本地 API

```powershell
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- 健康检查：`http://127.0.0.1:8000/health`
- API 文档：`http://127.0.0.1:8000/docs`
- 按 `Ctrl + C` 停止服务。
- **业务接口在未登录时返回 401 是正常的**；请勿加入 `X-User-Id` 或客户端自报用户标识的临时生产鉴权方案。

## 6. 已实现的主要 API

所有业务路由的前缀为 `/api/v1`。下面只列出核心接口；完整参数以本地 `/docs` 为准。

| 领域 | 方法与路径 | 作用 |
|---|---|---|
| 情侣关系 | `POST /couples/invites` | 生成邀请码 |
| 情侣关系 | `POST /couples/invites/accept` | 接受邀请码并绑定 |
| 情侣关系 | `POST /couples/invites/revoke` | 撤销邀请 |
| 情侣关系 | `GET /couples/me` | 查看自己的情侣关系 |
| 决策 | `POST /decisions` | 创建决策 |
| 决策 | `GET /decisions/{case_id}` | 查看决策详情 |
| 决策 | `PATCH /decisions/{case_id}/proposal` | 提交本人方案和理由 |
| V2 条件 | `PATCH /decisions/{case_id}/constraints` | 填写／修改本人条件 |
| V2 条件 | `GET /decisions/{case_id}/constraints` | 查看双方条件 |
| 推荐 | `POST /decisions/{case_id}/recommendation` | 生成并保存一次推荐 |
| 推荐 | `GET /decisions/{case_id}/recommendation` | 读取已保存推荐 |
| 结果 | `POST /decisions/{case_id}/outcome` | 上报最终结果 |
| 结果 | `GET /decisions/{case_id}/outcome` | 读取已上报结果 |
| 双方确认 | `POST /decisions/{case_id}/outcome/confirmation` | 本人确认或提出异议 |
| 个人反馈 | `POST /decisions/{case_id}/outcome/feedback` | 提交本人独立反馈 |
| 双方确认 | `GET /decisions/{case_id}/outcome/reviews` | 查看确认摘要（不公开私人原始评分） |
| 异议修订 | `POST /decisions/{case_id}/outcome/revision` | 在允许条件下修订结果 |
| 爱情银行 | `GET /couples/{couple_id}/love-bank` | 读取相互支持总览 |
| 爱情银行 | `GET /couples/{couple_id}/love-bank/insights` | 读取时间窗口统计与提示 |
| 爱情银行 | `GET /couples/{couple_id}/love-bank/history` | 读取已验证支持记录历史 |

## 7. 决策引擎现状

**V1（规则与模板）：** 根据双方方案与理由、决策类别提供比较框架和折中建议；信息缺失时拒绝生成；高风险关键词触发保守安全提示。它不是外部大模型，不保证能够理解全部上下文。

**V2（结构化条件）：** 双方分别填写预算上限、可用时间、必要条件，以及各自方案的预计费用、时长、属性标签；系统依据两人的限制判断 A/B 方案是否满足条件。

- 支持币种：`CNY`、`GBP`、`USD`、`EUR`；金额以最小货币单位传输（GBP 的 `1500` 表示 £15）。**不进行跨币种自动换算。**
- 两个方案都可行：建议继续协商，不凭空产生“赢家”。
- 只有一个方案满足双方明确条件：建议优先讨论该方案，不自动将其设为最终结果。
- 两个方案都不满足：建议修改条件或寻找第三种方案。
- 必需信息缺失：返回校验提示，不虚构推荐。
- 旧决策没有结构化条件：继续使用 V1；已保存的旧推荐不重新计算。
- 所有预算、费用和属性由用户自行填写，**尚未经过现实核实**。

## 8. 数据、隐私与备份

- 本地数据库位于 `backend/instance/couplejudge_dev.sqlite3`；自动备份通常在 `backend/instance/backups/`。
- `.gitignore` 应排除 `.venv/`、`.env`、`backend/instance/`、`*.sqlite3` 等本地敏感或生成文件。
- 用户的方案、理由、结果、私人反馈属于敏感关系数据；调试日志与截图应避免包含真实隐私。
- 当前尚未完成真实微信身份、生产权限审计、账户删除／解绑完整流程、备份恢复演练及隐私政策。**上线前必须补齐。**

## 9. 后续路线

**近期（P0）：** 第 19 步开始搭建小程序前端框架与静态/模拟决策流程；解决微信小程序注册、AppID 与真实登录；之后连接后端、补齐隐私与安全验证。

**MVP 中期：** 决策输入、推荐展示、结果回访、双方反馈和爱情银行页面串联；在真实双账户条件下做端到端测试。

**后期（暂不纳入 MVP）：** 相似案例分析、年度关系报告、评理广场、社区投票、定位与天气推荐、商家合作以及广告变现。

详细待办见 [TODOLIST.md](TODOLIST.md)。产品历史规划及阶段升级说明保留在原有文档中，不以旧版 8 周排程替代当前验收记录。
