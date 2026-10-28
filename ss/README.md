<p align="center">
  <img src="./frontend/src/assets/couplejudge-logo.png" alt="之间 BTWN 双心 Logo" width="132" />
</p>

<h1 align="center">之间 · BTWN</h1>
<p align="center"><strong>让理解比输赢更重要</strong><br/>帮助伴侣独立表达、共同商量，并记录真正获得双方认可的日常决定。</p>
<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

> **文档快照：2026-10-27（Europe/London）｜当前工作流 Step 6.80.60（本地修复及回归完成，生产适配未完成）。**  
> **最新完整后端回归：216/216 OK，48.943 秒（2026-10-27）；此结果是在 CAS、历史排序及 User 数据类型最终修复之后取得。**  
> **阶段：**两名真实微信用户已完成本地/真机流程验收；未正式面向公众发布。  
> **同步状态：**最后一次提供的本机 `git status --short` 为 3 个 `M` + 1 个 `??`；**尚无 Commit/Push 成功证据**。GitHub 上的 README 可滞后于本机；请核对本地文件后再使用本收工包。

## 1. 产品定位与不变原则

- 中文名称：**之间**；英文名称：**BTWN**；Slogan：**让理解比输赢更重要**。历史代码名、目录和 GitHub 私有仓库仍为 `CoupleJudge` / `ccczzzh/CoupleJudge`，无需为品牌更名而改库名。
- 用于**低风险**的日常伴侣共同决策。双方分别提出自己的方案及理由，系统只提供一次可讨论的建议；真正决定、确认与修订由伴侣自己完成。
- `decision.status = completed` **仅指有人提交最终结果**；只有两个伴侣均确认且无异议时，`mutually_confirmed = true`。不能把系统随机建议或一方提交等同于双方同意。
- A/B 指情侣内部绑定角色，不等于性别、正确方或发起方。个人满意度与私人反馈不对伴侣公开，也不影响随机权重。
- 威胁、控制、胁迫和其他风险信号优先触发 `safety_support`；禁止以普通随机决策代替安全处理。当前安全识别属于有限规则匹配，存在误判可能。
- “猫咪法庭”、破局挑战、Plus、永久买断、情侣空间等为**未来构想，不是现有已上线功能**；详见 `docs/product/` 下原有路线图，不应由本交接包覆盖该目录。

## 2. 功能与验收状态

| 模块 | 已确认状态 | 尚待验证 / 限制 |
|---|---|---|
| 微信登录、Token 与情侣绑定 | 双真实微信账号登录与绑定；Token 登出撤销测试曾通过 | 生产密钥、令牌全生命周期、注销解绑 |
| 决策邀请与独立方案 | 邀请、接受/拒绝；双方独立方案与原因，快速/结构化条件 | 弱网前后台切换、条件删除、极端输入 |
| 建议生成 | 关键词加权随机、结构化条件提醒、`safety_support`，结果持久化只生成一次 | 规则误判、生产并发 |
| 最终结果 | 一方主动提交，另一方可独立认可/异议，GET 可读取旧结果 | 真实“POST 已保存但响应丢失”尚未真机复现 |
| V1→V2 修订 | 仅原上报人在对方异议后修订；归档旧反馈并重置当前确认 | 真实 MySQL 并发及多实例尚未实测 |
| 爱情银行 | 仅双方确认 2/2 计数，旧版归档不重复计数；旧双端验收 A=0、B=4、总 4 条 | 解绑后归属、导出删除与生产持久性 |
| 权限和私人反馈 | 既有 IDOR、401、409、私人反馈测试覆盖 | 非全系统安全审计，仍需逐端点复核 |
| 历史列表 | UTC 新纪录；旧 NULL 时间不伪造；先排序后分页 | MySQL 不具有 SQLite `rowid`，历史顺序须另行迁移 |

**现实验收边界：**iPhone/Android 双账号曾完成修订确认从 1/2 到 2/2、爱情银行历史一致；GET 离线失败/恢复曾验收。不能将这两项推断为所有设备兼容或真实 POST 断线成功。

## 3. 2026-10-27 关键开发修复与证据

1. **修订并发 bug 真实复现**：两个相同身份的 V1→V2 修订请求同步通过初始检查，曾得到 **HTTP 200 + 500**。诊断明确为 `outcome_review_archives` 复合主键冲突 `IntegrityError`。
2. **CAS 保护**：`backend/app/services/outcome_revisions.py` 在归档前以 `UPDATE Decision ... WHERE outcome_revision=old_revision` 抢占修订权，失败返回 HTTP 409；同一 `with db.begin()` 包住修订历史、归档及状态重置。中文错误信息“结果版本已变化，请刷新后重试”已恢复 UTF-8。
3. **新增永久测试**：`backend/tests/test_http_concurrency_revision.py`，临时文件 SQLite、两并发 HTTP 请求、预期 **200 + 409**；持久化验收为 V2、1 条修订历史、2 条旧评价归档、0 条爱情银行新增记录。
4. **旧两项竞争测试**：推荐与首次结果提交继续分别得到 **201 + 409**；每项均确认两个请求抵达同步点。
5. **MySQL 排序语法修复**：`backend/app/api/decisions.py` 从 `created_at.desc().nulls_last()` 改为 `created_at.desc()`；SQLite 编译为 `created_at DESC, rowid DESC`；MySQL 方言为 `created_at DESC, case_id DESC`。UUID 仅作稳定分页 tie-breaker，**不是历史时间**。
6. **User 模型 MySQL 类型修复**：`backend/app/models/user.py` 有 9 个原先无长度字段，现使用 SQLAlchemy `with_variant`：SQLite 仍保留原 `VARCHAR`（避免 Alembic 旧迁移漂移），MySQL 采用显式长度或 `TEXT`。首次只改为固定类型时，216 项中 11 项迁移检查失败；最终使用方言变体恢复后 **216/216 OK**。
7. **真实 ORM MySQL DDL 静态编译**曾在第一版显式类型修改后达到 11/11 表、2 索引通过；最终 `with_variant` 修改的字段已分别做方言类型静态检查。**最终版本 11/11 DDL 全量重跑及真实 MySQL 建表尚未验收**。
8. **最新完整回归**：`Ran 216 tests in 48.943s` / `OK`（2026-10-27）。仅代表现有测试范围，不是代码覆盖率或生产就绪认证。

本日的源代码状态（最近一次 Git 工作区只读检查）：

```text
 M backend/app/api/decisions.py
 M backend/app/models/user.py
 M backend/app/services/outcome_revisions.py
?? backend/tests/test_http_concurrency_revision.py
```

## 4. 技术栈与数据

| 层 | 技术及约束 |
|---|---|
| 前端 | Taro 4 + React/TypeScript，微信开发者工具；编辑 `frontend/src/`，不要直接修改构建产物 `frontend/dist/` |
| API | Python FastAPI，认证 Bearer Token，SQLAlchemy ORM，Alembic 迁移 |
| 开发数据库 | SQLite：`backend/instance/couplejudge_dev.sqlite3`，包含真实测试使用的本地保存记录；**禁止重置、覆盖、自动迁移** |
| 生产候选 | 微信云托管 FastAPI 自定义容器 + 微信 Serverless MySQL 8.0；仅候选，尚未建立云环境 |
| 开发环境 | Windows PowerShell，项目根目录 `E:\Code\Unity Hub\Code\CoupleJudge`，虚拟环境 `.venv` |
| 仓库 | 私有 GitHub `ccczzzh/CoupleJudge`；最后状态未提交、未推送 |

### 开发数据备份与恢复（2026-10-26 已完成）

- 使用 SQLite backup API 将开发数据库快照备份到仓库外 `E:\Code\Unity Hub\Code\CoupleJudge_local_archive\database_backups\`。
- 在仓库外 `database_restore_tests\` 的 **isolated_restore_*.sqlite3** 上验证结构/行数、`integrity_check` 与外键校验；不覆盖工作中的原库。
- 当时的数据库只读快照指标：12 表、74 行、167,936 字节。**这些是 2026-10-26 时点指标，非今日实时数量**。
- MySQL Serverless 自动休眠、冷启动、备份恢复、单可用区与成本均需上线前重新按实际配置验证；不把 SQLite 备份当作 MySQL 备份策略。

## 5. 本地运行与后端测试

启动后端（在项目根目录、确认端口 8000 不被别的 Uvicorn 占用后）：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

编译前端（第二个终端）：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

微信开发者工具使用原项目 `frontend`（`miniprogramRoot=dist/`）。必要时在 `frontend/.env.development` 使用当前局域网 IP 和 8000 端口，但**绝不提交该文件**。正式上线不能依赖 LAN HTTP。

最新完整后端回归命令：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\backend"
& "..\.venv\Scripts\python.exe" -m unittest discover -s tests -q
```

**最新验收：216/216 OK，48.943s（2026-10-27）**。并发专项的 `ThreadPoolExecutor` + `threading.Barrier` + 临时 SQLite 文件/独立会话是本地验证，不等同于 MySQL InnoDB 或生产多实例压力测试。`StarletteDeprecationWarning` 为非致命技术债，未因其修改依赖。

## 6. 主要 API（`/api/v1`）

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | `/auth/wechat/login` | 微信登录与应用会话 |
| POST | `/auth/logout` | 撤销当前令牌 |
| GET | `/couples/me` | 本人的情侣关系与 A/B 位置 |
| GET / POST | `/decisions` | 历史列表 / 新建决策 |
| PATCH | `/decisions/{case_id}/proposal` | 本人方案 |
| GET / POST | `/decisions/{case_id}/recommendation` | 已保存建议 / 首次生成 |
| GET / POST | `/decisions/{case_id}/outcome` | 最终结果读取 / 提交 |
| POST | `/decisions/{case_id}/outcome/confirmation` | 本人认可 / 异议 |
| POST | `/decisions/{case_id}/outcome/revision` | 带版本号的结果修订 |
| GET | `/decisions/{case_id}/outcome/reviews` | 仅本人可见反馈与聚合状态 |
| POST | `/decisions/{case_id}/outcome/feedback` | 本人独立反馈 |
| GET | `/couples/{couple_id}/love-bank` | 爱情银行 |

以上是已知功能路线摘要；完整方法和请求字段以**本机最新 `/openapi.json` 和代码**为准。

## 7. 微信小程序与生产候选现状

- 名称 **「之间 BTWN」**、头像和简介已在微信后台审核通过；工具→备忘录为已通过的主要服务类目，AppID 已与本地 `frontend/project.config.json` 比对。
- **微信小程序备案仍未办理完成**：需要有效的中国身份证照片；相关步骤此前因材料尚未到位暂停。不能把资料审批当作备案审批。
- 微信云托管曾进入 **“自定义部署”设置对话框并取消**；**没有创建生产云环境、没有 Docker 镜像部署、没有花费/配置真实云资源**。
- 生产候选：FastAPI 容器 + MySQL 8.0 Serverless；SQLite 文件放入容器不是可靠的生产数据持久化方案。仍需 MySQL 驱动、容器化、Alembic 迁移、备份恢复、冷启动重试与部署验收。
- 普通 `wx.request` 的 HTTPS/合法域名要求和微信云托管 `wx.cloud.callContainer` 的具体路由选择需在部署设计时再次核对。**避免把云调用域名处理等同于小程序备案豁免**。

## 8. 下一步唯一工作流（先验收再进入下一步）

**继续 Step 6.80.60（尚未整体完成）**，不要因为本地 216 测试通过就跳到 Step 6.80.61：

1. **先核对本地文件差异并准备 Commit**：特别是三个改动 Python 文件 + 新增并发测试；确认 `docs/` 原有文件没有被旧远程内容覆盖。无用户指示不自动 Push。
2. **最终 `with_variant` 后重新编译全部 11 张表及索引的 MySQL 8.0 DDL**；验证 Alembic 在两种数据库下的目标结构一致性，检查 MySQL 特有约束与数据类型。
3. **旧 `created_at=NULL` 的历史顺序迁移方案**：对照 SQLite `rowid` 在隔离快照中保存稳定原始位置；不得通过随机 UUID 或伪造日期“重建历史”。
4. **MySQL 实际测试**：选择可隔离且不会泄露私密数据的临时 MySQL 8.0 环境，建表、约束、事务、CAS、并发、备份及恢复；含 Serverless 冷启动/休眠影响。
5. **Docker / 微信云托管设计**：单独制定镜像、密钥、网络和发布回滚方案，再决定是否创建付费资源。

更多发布阻断项：真实 POST 丢失响应验收、账号注销/解绑、数据删除/导出、隐私政策与备案、HTTPS/微信合法请求域名、限流与日志脱敏。详见 `TODOLIST.md`。

## 9. Git 与安全边界

- **严禁提交** `backend/.env`、`frontend/.env.development`、AppSecret、Token、真实情侣记录、`.venv/`、`backend/instance/`、任何 SQLite/WAL/SHM 或备份、`frontend/dist/`、原始调试日志。
- `git status` 只验证文件状态，不代表 Commit 或 Push；不要运行 `git reset --hard` 或随意签入大文件。
- 本收工包的四份仓库同名文档是**候选最新版**，应先与**本机已有文档逐段对比**，不要直接以较旧远程内容覆盖本机新进度。
- 最后已验证的完整代码状态留在本机；这个 ZIP 只包含文档及提交说明，**不包含源代码、数据库或密钥**。

**详细交接：**[`docs/CoupleJudge_DEV_HANDOFF.md`](./docs/CoupleJudge_DEV_HANDOFF.md) · **任务清单：**[`TODOLIST.md`](./TODOLIST.md) · **今日完成/下一步：**[`docs/BTWN_2026-10-27_DONE_NEXT.md`](./docs/BTWN_2026-10-27_DONE_NEXT.md)
