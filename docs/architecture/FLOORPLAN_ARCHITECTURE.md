# 之间 · BTWN（CoupleJudge）架构图

> 版本：初版架构基线｜生成日期：2026-11-27  
> 分析依据：GitHub `main` 分支可读取的 README、前端入口与 package.json、后端 FastAPI 入口候选、数据库字典及当前 TODO。  
> **重要边界：** 这是基于仓库可见源码和文档的静态架构视图，不代表所有候选代码已注册、部署或获准发布。README 当前标记 V1.0 为 NO-GO；后端 `backend/app/main.py` 文件头也明确标注为受限候选入口、非发布入口。

## 1. 系统上下文图

```mermaid
flowchart TB
  U["伴侣用户 A / B"]
  WX["微信客户端 / 小程序容器"]
  subgraph FE["BTWN 前端｜frontend/"]
    T["Taro 4 + React + TypeScript"]
    P["页面与交互层"]
    S["services：登录、会话、关系隐私、业务请求"]
    L["本地会话状态 / 页面状态"]
    T --> P
    P --> S
    S <--> L
  end
  subgraph BE["后端｜backend/"]
    API["FastAPI /api/v1"]
    AUTH["认证与 Bearer Session"]
    COUPLE["情侣关系 / 邀请 / 绑定"]
    DEC["决策、提案、条件与推荐"]
    OUT["结果、双方确认、异议与修订"]
    BANK["爱情银行 / 历史统计"]
    GUARD["访问控制、隐私与安全发送边界"]
    API --> GUARD
    GUARD --> AUTH
    GUARD --> COUPLE
    GUARD --> DEC
    GUARD --> OUT
    GUARD --> BANK
  end
  subgraph DATA["持久化层"]
    ORM["SQLAlchemy ORM"]
    MIG["Alembic migrations"]
    DB[("SQLite：本地开发 / 历史验证")]
    MYSQL[("MySQL 8：目标/隔离验证；生产未验收")]
    ORM --> DB
    ORM -. "目标数据库配置" .-> MYSQL
    MIG --> DB
    MIG -. "迁移目标" .-> MYSQL
  end
  U --> WX --> FE
  S -->|"HTTPS JSON + Bearer Session"| API
  AUTH --> ORM
  COUPLE --> ORM
  DEC --> ORM
  OUT --> ORM
  BANK --> ORM
```

## 2. 主要业务链路

```mermaid
flowchart TD
  A["微信登录"] --> B["后端兑换应用 Bearer Session"]
  B --> C["建立 / 验证情侣关系"]
  C --> D["创建一项共同决策"]
  D --> E["Partner A、B 独立提交方案与理由"]
  E --> F["双方提交结构化条件（可选）"]
  F --> G["规则与模板生成建议"]
  G --> H["一方上报实际结果"]
  H --> I["A、B 分别确认或提出异议"]
  I -->|双方确认同一版本| J["mutually_confirmed = true"]
  I -->|存在异议| K["原上报人按版本条件修订"]
  K --> I
  J --> L["符合 A/B 支持条件时生成爱情银行记录"]
  L --> M["双方查看共享统计；私人反馈仍隔离"]
```

## 3. 前端模块视图

- **运行框架：** Taro 4.3、React 18、TypeScript；目标平台包括微信小程序，仓库也配置 H5 构建。
- **应用入口：** `frontend/src/app.ts`。
- **认证启动：** 小程序启动时检查本地应用会话；符合条件时调用微信登录流程。
- **隐私生命周期：** 前后台切换时启动/停止前台隐私监控；隐藏时使关系隐私上下文失效。
- **服务层：** 从入口可确认使用 `auth-session`、`wechat-login`、`relationship-privacy`、`foreground-privacy`。具体业务服务和页面归属应继续按目录与 import 关系补全。

## 4. 后端模块视图

当前可见的 FastAPI 路由模块（以 `backend/app/main.py` 中的 import / include_router 为准）：

| 模块 | 路由模块 | 业务职责 |
|---|---|---|
| 认证 | `auth` | 微信登录、应用会话、登出 |
| 情侣 | `couples` | 当前关系及情侣资料 |
| 决策 | `decisions` | 决策创建、列表、提案 |
| 推荐 | `recommendations` | 规则/模板建议 |
| 条件 | `decision_constraints` | 双方结构化条件 |
| 邀请 | `decision_invitations` | 决策邀请流程 |
| 结果 | `outcomes` | 结果上报与查询 |
| 确认/反馈 | `outcome_reviews` | 双方确认、异议与独立反馈 |
| 修订 | `outcome_revisions` | 版本化结果修订 |
| 爱情银行 | `love_bank` | 已验证支持记录与只读统计 |
| 解绑候选 | `g01_unlink_candidate` | G01 解绑候选路由；发布状态须以当前门禁为准 |

安全边界还包括 Bearer 身份验证、情侣成员授权、关系隐私失效、私密 GET 与业务写入的发送/并发保护。不能把隔离 Stage 测试通过等同于正式生产入口已启用。

## 5. 数据层视图

- ORM：SQLAlchemy。
- Schema 版本管理：Alembic。
- 本地开发数据库：SQLite。
- MySQL：已用于指定隔离测试；生产迁移、灾备与全链路验收仍是发布门禁。
- 领域实体覆盖用户、情侣关系、决策、结构化条件、结果确认/反馈、结果修订/归档、支持记录等。准确表结构以 `backend/app/models/` 与 Alembic revisions 为准；不要仅凭历史数据字典推断当前生产 schema。

## 6. 关键架构约束

1. A/B 是关系成员角色，不代表性别、对错或先后顺序。
2. 结果已上报不等于双方同意；只有双方确认同一结果版本且无异议才可视为共同确认。
3. 私人满意度与反馈不得泄露给伴侣；爱情银行统计不应反向影响推荐。
4. 前端隐藏按钮不是授权边界；后端必须按认证身份和有效情侣关系校验。
5. 解绑、登出、重绑与私密响应发送存在竞态风险，必须以当前 P0 门禁和实际回归证据为准。
6. 本图不把 V2+ 的猫咪法庭、情侣空间、照片墙、订阅/买断等规划功能画成已实现模块。

## 7. Floorplan 下一步自动化建议

可在本地 Claude Code / Codex 中安装 Floorplan，再对仓库运行：

```text
Make me a floorplan of this app.
```

然后重点核对：页面到 services 的真实调用链、每个 service 对应的 API endpoint、endpoint 到 router/service/model 的调用链、数据库表之间的外键关系，以及哪些候选路由尚未进入正式入口。自动生成结果应与本文件的人工架构基线交叉检查。
