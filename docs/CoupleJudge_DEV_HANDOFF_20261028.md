> **历史快照提示（2026-10-29）：**本页保留 10 月 28 日当时的事实；其中未提交、未构建、未做 MySQL 实测等状态已被后续工作更新。当前状态与下一步以 [2026-10-29 收尾交接](./CoupleJudge_DEV_HANDOFF_20261029.md) 为准，不执行本页过时的接手步骤。

# CoupleJudge / 之间 · BTWN — 开发交接（2026-10-28）

> **交接时点：2026-10-28（Europe/London）。用户明确“今天先结束”，仍在 Step 6.80.60；不要在下次会话自动推进到 Step 6.80.61。**  
> **后端最新验收：223/223 OK（49.109s，`TEST_EXIT_CODE: 0`）；MySQL DDL 静态 11/11 表 + 2 索引；身份字段 4/4；离线目标守卫 7/7。**  
> **当前阻断：生产 MySQL、Docker build、Alembic 正式迁移、微信云托管和小程序备案都未完成。**

## A. 项目、环境与工作习惯

| 字段 | 当前记录 |
|---|---|
| 项目 | 之间 · BTWN / 旧代码名 CoupleJudge |
| Slogan | 让理解比输赢更重要 |
| GitHub | `ccczzzh/CoupleJudge`（私有） |
| 本机路径 | `E:\Code\Unity Hub\Code\CoupleJudge` |
| 开发环境 | Windows 11 / Windows PowerShell 5.1 / Python 3.13.15 / `.venv` |
| 前端 | Taro 4、React/TypeScript、微信开发者工具；`frontend/src/` |
| 后端 | FastAPI、SQLAlchemy、Alembic；开发 SQLite |
| 生产候选 | 微信云托管 FastAPI + Serverless MySQL 8.0（尚未创建） |
| 进度 | 上次粗估 V1.0 整体约 78%；**是主观工程估算，不是自动测量** |

**用户明确工作方式：每次只给一个小步骤、一条 PowerShell 命令，等待其输出并核对，再给下一步。** 不要要求重复已经回答的问题；不要擅自 Commit/Push、连接/更改真实数据库或建立收费服务。PowerShell 中文 UTF-8 通过管道写 Python 曾损坏源代码提示语：源文件编辑使用可靠编码（如 ASCII 与 Unicode 转义），确保中文提示正确。

## B. 产品不可改变的核心语义

- 两人各自提交方案和理由，系统只提供**一次持久化**的规则/关键词加权建议；重复请求不能重抽。
- A/B 只是关系内成员标记，**不是性别、是否发起、谁正确**。
- `completed` 表示**结果已被上报**，不是双方同意；`mutually_confirmed=true` 必须双方认可且零异议。
- V1→V2：仅原上报人在另一方异议后按 `expected_revision` 修订；旧评价归档，新版本清空当前确认及旧评分，并重新确认；爱情银行仅计有效共同确认一次。
- 私人反馈与个人满意度仅本人可见，不影响建议概率；针对危险/控制/胁迫信号使用 `safety_support`，不通过随机决策推进。
- 旧 `created_at=NULL` 不回填假时间；SQLite 的 `rowid` 可描述原始插入顺序，MySQL 的 UUID tie-breaker **不具备该含义**。

## C. 10 月 27 日的承接工作（已进入本地基线）

1. V1→V2 修订在两个同步 HTTP 请求下曾真实复现 **200+500**（旧评价归档主键 `IntegrityError`）。
2. `backend/app/services/outcome_revisions.py` 通过数据库 CAS 条件更新 + 统一事务，修复为 **200+409**；中文 409 为“结果版本已变化，请刷新后重试”。
3. `backend/tests/test_http_concurrency_revision.py` 专项覆盖两请求到达同一竞争点、V2、历史1、归档2、银行新增0；推荐与首次结果各 **201+409**。
4. `backend/app/api/decisions.py` 移除 MySQL 不兼容 `.nulls_last()`；SQLite `rowid` 与 MySQL `case_id` 的 tie-breaker 区别已明确。
5. `backend/app/models/user.py` 九个无长度字段使用 SQLAlchemy `.with_variant(...)`，保证 SQLite 迁移原类型保留，同时提供 MySQL 的 TEXT/VARCHAR(N) 类型。
6. 2026-10-27 之后的本机 `main` 已包含上述此前提交过的功能（相对 `origin/main` 的差异仅看到 Logo/README 的 3 个提交）；**无需重复实现这些修复**。

## D. 10 月 28 日的新增内容及验收

### D1. MySQL 身份/哈希字段

以下四个字段仅在 MySQL 使用 `String(..., collation="utf8mb4_bin")` 方言变体；SQLite 原 `String(N)` 不变：

- `backend/app/models/user.py`：`wechat_openid`（100）、`invite_code`（20）；
- `backend/app/models/auth_session.py`：`token_hash`（64）；
- `backend/app/models/couple_invite.py`：`code_hash`（64）。

四项 diff 完整核对；字段约束和业务逻辑没有改动。`git diff --check`（当时未暂存工作区）无空白错误；LF/CRLF 警告不影响结论。**暂存后的 `git diff --cached --check` 尚未执行。**

### D2. 13 个本地已暂存文件

用户已执行精确 `git add -- <13 paths>`，随后 `git diff --cached --name-status` 确认：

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

**尚未提交任何上述文件。** 用户已同意“仅这 13 项的本地 Git Commit，不 Pull、不 Push、不操作数据库”，但在执行下一条 `git diff --cached --check` 前决定今日收工。不要把后来放入 assets 的新图或本交接文档自动纳入这次后端提交。

### D3. Alembic MySQL 安全锁与目标守卫

- `backend/alembic-mysql.ini` 指向独立 `migrations_mysql`；现有 SQLite `backend/alembic.ini` 和 `backend/migrations/` 未修改。
- `backend/migrations_mysql/env.py` 的顶层 `raise RuntimeError` **阻止所有迁移**；直接运行安全测试 `SAFETY_LOCK_CHECK: PASS`，真实 Alembic `current` 入口 `ALEMBIC_EXIT_CODE: 1`、`SAFETY_LOCK_TRIGGERED: True`、`ALEMBIC_SAFETY_CHECK: PASS`。
- `backend/migrations_mysql/versions/.gitkeep` 是空目录占位；**没有 MySQL migration version**。
- `target_guard.py` 使用 SQLAlchemy `make_url` 静态检查显式 URL、`mysql+pymysql`、主机、目标库、`charset=utf8mb4`，不调用数据库连接；测试 7/7 OK。**它不是完整权限/身份授权机制，也不表示已验证生产 DB。**
- `migrations_mysql/README.md` 已更新为 223/223；`alembic-mysql.ini` 中关于 env.py 不存在的旧注释已更正。

### D4. Docker 与生产环境准备

- `backend/requirements-mysql.txt` 引用 `requirements.txt`，新增 `PyMySQL>=1.1,<2` 和 `cryptography>=42`。
- `backend/Dockerfile` 为 Python 3.13 slim、安装 MySQL 依赖、`useradd --uid 10001`、只复制 `app` 目录、非 root、端口 8000 / `${PORT:-8000}`，无 `--reload`。
- `backend/.dockerignore` 排除 `.env*`、本地 instance/SQLite、venv/cache/git；`.env.example` 只有假地址与占位 AppID/AppSecret。
- **以上均只是静态审查**；本机此前无 Docker/WSL，未构建/运行容器；也尚未验证实库连接、健康检查、密钥注入及备份恢复。生产不能依赖容器临时 SQLite。

### D5. 最新验收结果

```text
Concurrent outcome submissions: HTTP 201 + 409
Concurrent recommendations: HTTP 201 + 409
Concurrent V1->V2 revision: HTTP 200 + 409
Persisted revision=2; history=1; archived reviews=2; new love-bank rows=0
MySQL ORM static DDL: 11/11 tables + 2 indexes PASS
MySQL identifier collation: 4/4 PASS
MySQL URL target_guard: 7/7 PASS
Alembic env safety lock: PASS
Ran 223 tests in 49.109s
OK
TEST_EXIT_CODE: 0
```

全套测试使用隔离 SQLite 等既有测试措施，不等于 MySQL InnoDB/多实例生产证明。`StarletteDeprecationWarning` 是非阻断警告，不需立即升级依赖。

## E. 最新 Logo / 图片状态（特别注意）

- 用户从本次对话取得并在本机复制 `frontend/src/assets/Designer_6_40-50KB.png`，截图清楚显示资源目录中的该文件。
- 生成/核验的 PNG 为 **384×384、49,723 字节（约 48.6 KiB）**，保留霓虹蓝粉双手及中间爱心。另有 JPG 版本，但用户本机截图仅确认 PNG。
- GitHub 远端目前存在 `Designer (6).png` 大图（约 1.89 MB）、`CoupleJudge_50KB.png` 及 `couplejudge-logo.png`；远端 README 仍引用 `Designer (6).png`。
- **未确认**新图标是否被前端/小程序真正引用、是否已暂存/提交/推送、图标透明度表现及在微信端实际清晰度。新文件出现于 13 项暂存核对之后，不能算入其中。
- 本批文档仍指向远端已存在的旧路径，避免出现 GitHub README 破图；待用户决定使用新图标时，先验证实际引用，再改 README 和前端路径。

## F. Git 分支与保护

上次用户命令：

```powershell
git -C "E:\Code\Unity Hub\Code\CoupleJudge" status --short --branch --untracked-files=all
```

当时显示 `## main...origin/main [behind 3]`，并有 3 个 `M` 与 10 个 `??`；之后按指定清单全部暂存。后续新 PNG 和文档可能增加未跟踪文件；**现在的完整工作区状态需要重新取证**。

`git log --oneline --name-status main..origin/main` 当时显示的三个提交：

```text
b36a60f Update logo image in README.md (README.md)
9c3e38a new logo 50KB (frontend/src/assets/CoupleJudge_50KB.png)
109dd36 New_logo (frontend/src/assets/Designer (6).png)
```

他们不涉及本批后端文件；但 `README.md` 若用本包覆盖，需先比较远端及本机现存内容并审查差异。**不运行 `git reset --hard`，不在工作区脏时直接 `git pull`。**

## G. 数据保护、合规与未完成事项

1. **真实 SQLite 禁改**：`backend/instance/couplejudge_dev.sqlite3` 含用户真实操作记录；禁止无备份地删除、重置、运行 SQLite/MySQL Alembic `upgrade`、直接 `create_all` 或把它搬进容器。2026-10-26 仓库外 SQLite 备份/隔离恢复曾通过；当时的 12 表/74 行/167,936B 只属于历史快照。
2. **迁移顺序**：旧记录 `created_at=NULL`，应从只读/隔离 SQLite 快照保全 `rowid`，另设计 MySQL 稳定序列，不伪造日期。
3. **实库环境**：尚无 MySQL 8.0 建表/事务、真实 InnoDB CAS/409、云 Serverless 休眠恢复、Docker build、生产环境、HTTPS/合法域名及监控回滚的验收。
4. **微信审核**：小程序名称「之间 BTWN」、头像、简介、主类目工具→备忘录已通过此前审批；**备案还缺有效中国身份证照片**，未正式上线。
5. **发布前体验**：需真实“POST 已保存但回执丢失”验证；注销解绑、数据删除/导出、隐私政策及微信声明、权限边界、真实双机测试。
6. **严禁提交** `backend/.env`、`frontend/.env.development`、AppSecret/Token、真实情侣内容、SQLite/WAL/SHM、`backend/instance/`、数据库备份、`.venv/`、`frontend/dist/`、原始调试日志。

## H. 下一次会话接手方式

**第一步只有一条只读 PowerShell 命令**（直接给用户，不要组合多个操作）：

```powershell
git -C "E:\Code\Unity Hub\Code\CoupleJudge" status --short --branch --untracked-files=all
```

看到真实状态后，下一步才执行：`git -C "E:\Code\Unity Hub\Code\CoupleJudge" diff --cached --check`（上次尚未做）。如果通过，按授权仅创建 13 项的**本地 Commit**，不 Pull、不 Push；任何额外的 PNG/Markdown 都要明确选择是否纳入另一独立提交。然后在许可下计划远端 3 项 Logo/README 同步、真实 MySQL 测试、上线阻断事项，继续留在 Step 6.80.60 直到整体安全验收满足要求。

### 下次开场白（可复制）

> 继续「之间 · BTWN」Step 6.80.60。2026-10-28 后端 223/223 OK（49.109s）；MySQL 静态 DDL 11/11、身份字段 4/4、URL 离线守卫 7/7、Alembic 禁迁移安全锁 PASS。13 个后端文件已暂存，尚未执行 `git diff --cached --check`、本地 Commit、Pull、Push。`main` 上次落后 `origin/main` 三个 Logo/README 提交。新 PNG `frontend/src/assets/Designer_6_40-50KB.png` 已由我放入本地项目但未确认 Git 状态。先用一条只读 Git status 恢复现场，再检查暂存区；一次仅一条命令、不操作真实 SQLite、不解除 MySQL 安全锁、不创建云资源，不进入 Step 6.80.61。

**文档索引：**根目录 `README.md`、`TODOLIST.md`；本文件 `docs/CoupleJudge_DEV_HANDOFF_20261028.md`；旧版可保留 `docs/CoupleJudge_DEV_HANDOFF_20261027.md`；部署与产品方案仍在原 `docs/`，不覆盖它们。
