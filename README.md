<p align="center">
  <img src="./frontend/src/assets/Designer_6_40-50KB.png" alt="之间 BTWN 双心 Logo" width="132" />
</p>

<h1 align="center">之间 · BTWN</h1>
<p align="center"><strong>让理解比输赢更重要</strong><br/>帮助伴侣独立表达、共同商量，并记录真正获得双方认可的日常决定。</p>
<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

> **开发快照：2026-10-28（Europe/London）｜Step 6.80.60 本地准备与静态审查已通过；未进入 Step 6.80.61。**  
> **最新完整后端回归：223/223 OK，49.109 秒；`TEST_EXIT_CODE: 0`（2026-10-28）。**  
> **发布状态：**开发/真机流程部分通过；尚未完成 MySQL 实库验收、Docker 构建、生产部署、备案和公众发布。  
> **版本状态：**本机已暂存 13 个后端文件，但截至本快照 **未执行本地 Commit、Pull 或 Push**。上次检查显示 `main...origin/main [behind 3]`；新压缩 PNG 仅确认已复制至本机前端资源目录，其 Git 状态尚需重新核查。

## 1. 项目简介与原则

- 产品名 **「之间 · BTWN」**，Slogan **「让理解比输赢更重要」**。仓库名保留旧代码名 `CoupleJudge`，私有 GitHub：`ccczzzh/CoupleJudge`。
- 为伴侣的**低风险日常决定**提供独立表达、关键词加权建议、双方确认、历史与爱情银行。AI/随机建议是讨论辅助，不是对任何一方正确性的裁决。
- `decision.status = completed` 仅代表最终结果已被报告；只有两人都确认、且没有异议才有 `mutually_confirmed = true`；爱情银行仅按相互确认后的当前结果计数一次。
- A/B 是情侣成员角色，不代表性别、正确方或提案先后。个人评分、私人反馈不应暴露给伴侣，也不参与随机权重。
- 风险/胁迫信号走 `safety_support`，不以趣味抽签替代安全建议。当前规则识别有误判与漏判风险。
- “猫咪法庭”、趣味挑战、情侣空间、Plus、永久买断等属于**后续产品构想**，不计入当前 V1.0 已实现功能。

## 2. 现有能力及验收边界

| 模块 | 已知能力或验收证据 | 仍需处理 |
|---|---|---|
| 微信登录与情侣绑定 | 双真实微信账号曾完成登录/绑定；Session 撤销测试有覆盖 | 生产密钥、注销解绑、会话边界 |
| 决策邀请与提案 | 邀请接收/拒绝、双方独立方案和理由、快速及结构化条件 | 弱网切换、极端输入、条件移除 |
| 推荐 | 关键词加权随机建议持久化一次；风险场景走 `safety_support` | MySQL 并发、规则误判 |
| 结果与双方确认 | 上报结果、独立认可/异议、GET 恢复 | POST 成功但响应丢失的真机测试 |
| V1→V2 修订 | 原报告人在异议后修订；旧反馈归档，当前确认重置；CAS 竞争保护 | MySQL InnoDB / 多实例事务验证 |
| 爱情银行 | 两人确认后只计一次；旧修订归档不会重复计数 | 数据归属、导出、删除 |
| 权限 | 401/409、IDOR、私密反馈等既有测试 | 发布前全面端点审计 |
| 决策历史 | 新记录 UTC；旧 `created_at=NULL` 原样保留；分页排序有数据库分支 | 从 SQLite `rowid` 保全历史顺序的迁移设计 |

**真实验收边界：**此前 iPhone/Android 双账号曾验证修订和 1/2→2/2 确认、爱情银行计数，以及断网后的 GET 恢复；这些并不等于生产 MySQL 或“POST 已写入但响应丢失”已验证。

## 3. 最新工作成果（2026-10-27—10-28）

### 3.1 核心并发与跨数据库兼容

1. 修订 V1→V2 的并发问题曾从 HTTP **200+500** 被复现；通过数据库 CAS 保护修复为 **200+409**，相同版本只允许一条修订成功。
2. 专项测试确认：V2、修订历史 1 条、旧评价归档 2 条、爱情银行新增 0 条。推荐并发、首次结果提交并发分别为 **201+409**。
3. `backend/app/api/decisions.py` 移除 MySQL 不兼容的 `.nulls_last()`；SQLite 使用 `rowid` 历史 tie-breaker，MySQL 使用 UUID 稳定 tie-breaker，**UUID 不代表原始插入顺序**。
4. `User` 九处原无长度字段的 MySQL 方言类型变体保留了 SQLite 原始 `VARCHAR` 定义；另有四个身份/哈希字段为 MySQL 显式 `utf8mb4_bin`，SQLite 类型不变：`users.wechat_openid`、`users.invite_code`、`auth_sessions.token_hash`、`couple_invites.code_hash`。

### 3.2 MySQL/容器本地准备（Step 6.80.60）

- 最终 ORM MySQL 方言 **11/11 张表、2 个索引**完成静态 DDL 编译；四处身份字段检查 **4/4 PASS**。这是**静态编译**，不是实库建表。
- 新建 `backend/requirements-mysql.txt`（PyMySQL/cryptography）、`backend/Dockerfile`（Python 3.13 slim、非 root 运行）、`backend/.dockerignore`、`backend/.env.example`；已做文本静态审查，**尚未实际 Docker build**。
- 新建独立 `backend/alembic-mysql.ini`、`backend/migrations_mysql/env.py`、`target_guard.py`、`README.md`、`versions/.gitkeep`。
- `env.py` **主动抛出 RuntimeError 阻止所有 MySQL Alembic 执行**；已验证通过 Alembic 的 `current` 入口确实触发安全锁。版本目录仍无迁移脚本，禁止尝试升级实库。
- `target_guard.py` 对驱动、主机、目标库、字符集等做**离线 URL 格式检查**；正式测试 `backend/tests/test_mysql_target_guard.py` **7/7 OK**。该模块不负责授权或建立连接。
- **最终全量后端回归：223/223 OK，49.109s，退出码 0**（2026-10-28）。原 216 测试加新增 7 测试。Starlette/httpx 弃用警告不影响本次结果。

### 3.3 图标与品牌文件（本机新增）

- 用户已把新压缩图标 `frontend/src/assets/Designer_6_40-50KB.png` 放入 Windows 项目资源目录（以最新截图为证）。原生成文件核验为 **384×384 PNG、49,723 字节（约 48.6 KiB）**。
- 当前仓库远端仍含 `frontend/src/assets/Designer (6).png`（原大图）、`CoupleJudge_50KB.png` 及 `couplejudge-logo.png`。**新文件是否暂存、提交、是否在微信端被引用，尚未检查。**
- 本 README 暂维持 GitHub 已存在的 `Designer (6).png` 图片引用，以免 README 在新图标提交前出现失效图片；如确认替换，请另行同步引用、测试展示效果和提交新图片。

## 4. 技术架构与数据保护

| 组件 | 当前情况 |
|---|---|
| 小程序前端 | Taro 4 + React/TypeScript；微信开发者工具；源代码位于 `frontend/src/` |
| API | Python 3.13 / FastAPI / SQLAlchemy / Alembic / Bearer Session |
| 本地数据库 | SQLite `backend/instance/couplejudge_dev.sqlite3`，**有历史测试数据，不可随意覆盖/重置/迁移** |
| 生产候选 | 微信云托管 FastAPI 容器 + Serverless MySQL 8.0，**尚未创建生产资源** |
| Windows 根目录 | `E:\Code\Unity Hub\Code\CoupleJudge` |
| 私有仓库 | `ccczzzh/CoupleJudge`，本机 `main`（上次相对 `origin/main` 落后 3 个 Logo/README 提交） |

2026-10-26 曾通过 SQLite backup API 在仓库外 `CoupleJudge_local_archive/database_backups/` 创建备份，并在仓库外隔离副本验证恢复、`integrity_check`、外键及行数；备份当时为 12 表、74 行、167,936 字节。**这是当日快照数据，不代表 10 月 28 日实时状态。** MySQL 需要重新设计并验证备份与恢复。

### 4.1 本地开发指令

后端（根目录）：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

前端（新开终端）：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

微信开发者工具项目为 `frontend`，构建目录由原配置指定为 `dist/`；**不要直接改 `frontend/dist/`**。

后端完整回归（该命令只应在确认测试隔离配置后使用；上次安全执行额外检查了数据库 URL 并设置了临时迁移数据库路径）：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\backend"
& "..\.venv\Scripts\python.exe" -m unittest discover -s tests -p "test_*.py"
```

## 5. API 摘要（`/api/v1`）

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | `/auth/wechat/login` | 微信授权登录 |
| POST | `/auth/logout` | 撤销会话 |
| GET | `/couples/me` | 获取情侣关系与 A/B 成员角色 |
| GET / POST | `/decisions` | 历史列表 / 发起决策 |
| PATCH | `/decisions/{case_id}/proposal` | 填写本人方案 |
| GET / POST | `/decisions/{case_id}/recommendation` | 读取 / 首次生成建议 |
| GET / POST | `/decisions/{case_id}/outcome` | 读取 / 报告结果 |
| POST | `/decisions/{case_id}/outcome/confirmation` | 独立确认/异议 |
| POST | `/decisions/{case_id}/outcome/revision` | 带版本号的修订 |
| GET | `/decisions/{case_id}/outcome/reviews` | 私密反馈与聚合状态 |
| POST | `/decisions/{case_id}/outcome/feedback` | 保存本人反馈 |
| GET | `/couples/{couple_id}/love-bank` | 爱情银行 |

以**本机源代码与 OpenAPI** 为权威定义，上表为功能摘要。

## 6. Git 工作区快照与提交安全

2026-10-28 最后一次用户执行的 `git diff --cached --name-status` 显示**精确 13 项暂存变更（10 A + 3 M）**：

```text
A  backend/.dockerignore
A  backend/.env.example
A  backend/Dockerfile
A  backend/alembic-mysql.ini
M  backend/app/models/auth_session.py
M  backend/app/models/couple_invite.py
M  backend/app/models/user.py
A  backend/migrations_mysql/README.md
A  backend/migrations_mysql/env.py
A  backend/migrations_mysql/target_guard.py
A  backend/migrations_mysql/versions/.gitkeep
A  backend/requirements-mysql.txt
A  backend/tests/test_mysql_target_guard.py
```

**未运行**随后建议的 `git diff --cached --check`；**未执行** Commit / Pull / Push。`main...origin/main [behind 3]` 所指三个已知提交：`109dd36`（Logo）、`9c3e38a`（50KB Logo）、`b36a60f`（README 图片）；均不涉及以上后端路径。`origin/main` 是用户本地记录的追踪引用，恢复开发时要重新核查。

用户放入本机的新 PNG 发生在这次暂存核对**之后**，所以它的 Git 状态未知；不能把它算作“已经暂存的 13 项”。新文档同样尚未写入本机仓库。

禁止提交：`backend/.env`、`frontend/.env.development`、微信密钥、Token、真实情侣私密内容、`backend/instance/`、SQLite/WAL/SHM/备份、`.venv/`、前端构建产物、日志。**禁止**无备份的 `reset --hard`、未经审查的 `pull` 或未经授权的 `push`。

## 7. 微信备案与上线状态

- 微信小程序名称、头像、简介、工具→备忘录主类目已通过此前审批，AppID 曾与本地配置比对。
- **微信小程序备案未完成**：此前仍缺有效中国身份证照片；不得将主体资料审批当作备案批准。
- 生产 MySQL 迁移、容器镜像构建、云托管部署、HTTPS/合法域名或云调用、备份恢复、隐私删除/解绑和最终双机验收均有发布阻断项。
- 截至本快照，**无实际生产 MySQL 验收证据、无 Docker 镜像构建证据、无云环境创建证据**。

## 8. 下一次继续开发

继续停留在 **Step 6.80.60**，遵循“一次一个 PowerShell 命令 → 用户回传结果 → 验证后下一步”。建议第一步重新只读核对 Git 工作区与新 PNG：

```powershell
git -C "E:\Code\Unity Hub\Code\CoupleJudge" status --short --branch --untracked-files=all
```

之后检查 13 项已暂存文件的 `git diff --cached --check`，再处理经用户授权的**本地 Commit**；是否纳入压缩 PNG / 新文档、何时同步三个 Logo 提交及 Push，均需分别确认。不解除 MySQL Alembic 安全锁，不跳到 Step 6.80.61。

**任务清单：**[`TODOLIST.md`](./TODOLIST.md) · **最新交接：**[`docs/CoupleJudge_DEV_HANDOFF_20261028.md`](./docs/CoupleJudge_DEV_HANDOFF_20261028.md) · **旧交接存档：**`docs/CoupleJudge_DEV_HANDOFF_20261027.md`
