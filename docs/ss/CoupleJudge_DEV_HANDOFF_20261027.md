# CoupleJudge / 之间 · BTWN — 开发交接（2026-10-27）

> 当前工作流：**Step 6.80.60**。2026-10-27 本地源代码修复及完整后端回归均已完成；**MySQL 实库适配、历史顺序迁移、Docker、云托管和备案尚未完成**。  
> **最新已确认基线：216 tests / OK / 48.943s（2026-10-27），在 `User` 最终方言类型调整之后执行。**  
> 源代码状态：最后一次用户本机 `git status` 有 3 个已跟踪修改 + 1 个新测试，尚无 Commit / Push 证据。不要以 GitHub 上旧 README 判断最新本地代码。

## A. 项目身份与运行环境

| 项目 | 事实 |
|---|---|
| App 名称 | 之间 · BTWN |
| Slogan | 让理解比输赢更重要 |
| 原代码名 | CoupleJudge |
| 私有仓库 | `ccczzzh/CoupleJudge` |
| Windows 根目录 | `E:\Code\Unity Hub\Code\CoupleJudge` |
| 前端 | Taro 4 / React / TypeScript，微信开发者工具，真机 iPhone/Android |
| 后端 | Python / FastAPI / SQLAlchemy / Alembic / SQLite（开发） |
| 目标数据库候选 | MySQL 8.0 Serverless；未部署 |
| 测试框架 | `unittest`, FastAPI `TestClient`; 真并发专项为线程+屏障+临时文件 SQLite |
| 今日代码最新测试 | 216/216 OK，48.943s |

请遵循用户的开发习惯：**每次仅做一个小步骤、给一个命令、等待截图或输出后才继续**；不替用户假设本机当前源代码已同步到 GitHub。禁止在未确认前删除/覆盖开发库。

## B. 产品规则与现有功能

1. **情侣权限**：只允许双方绑定成员查看、修改对应决策；所有身份从已认证 Token 得到，不信任客户端提供的 actor/user_id。A/B 是成员顺序，与性别或发起者无关。
2. **发起与提案**：邀请创建、接收/拒绝；两人独立填写方案及理由。一个可选的结构化条件层帮助表达约束。
3. **推荐**：两案齐全后服务端产生一次持久化规则/关键词加权随机结果；再次 POST 不可重抽；GET 才用于恢复已有结果。危险风险信号返回安全提醒，不能用于普通 outcome 流程。
4. **最终结果**：`completed` ≠ 双方共同认可。上报方提出最终结果，双方另行确认/异议，`mutually_confirmed` 仅在双方确认且无异议时成立。
5. **修订**：只有另一方已提出异议，才允许原报告者对指定 `expected_revision` 修订。V1 的个人评价需归档，当前评价清空；V2 重新确认，而不是继承旧确认。
6. **爱情银行**：按已共同认可的当前决策计算一次；不对 V1/V2 重复计数；私人满意度只本人可见。
7. **时间**：新记录 UTC（数据库无原生 timezone 标识，按应用约定解释）；旧记录 `created_at=NULL` 保持未知，不伪造历史时间。SQLite 历史使用 `rowid DESC`，MySQL `case_id DESC` 仅稳定但不保证真时间先后。

此前双真实账号验收：V1→V2 确认弹窗选择“再检查”不写入，之后有效修订，从 1/2 到双方 2/2，爱情银行当时 A=0、B=4、共四条，某修订案例只一条；GET 断网错误/重试/恢复成功。**尚未做真 POST 回执丢失注入**。

## C. 2026-10-26 以前的承接状态

- **Step 6.80.56**：安全使用 SQLite backup API 将开发数据库备份到仓库外目录 `E:\Code\Unity Hub\Code\CoupleJudge_local_archive\database_backups\`，恢复测试使用仓库外 `database_restore_tests\isolated_restore_*.sqlite3`。核验 schema/行数、完整性、外键且未覆盖原始 `backend/instance/couplejudge_dev.sqlite3`。2026-10-26 该库快照指标为 12 表、74 行、167,936 字节，不能当作今日实时统计。
- **Step 6.80.57**：本地只读生产前检查已做，警告为零、仍有多项人工评审项（历史记录为 8 项）；未变更数据库。
- **Step 6.80.58**：已形成本地生产部署候选与大陆个人主体可行性文档，位于原仓库 `docs/deployment/`（具体名称以本机为准）。此收工包不替换原文。
- **Step 6.80.59**：微信后台名称「之间 BTWN」及头像、简介通过审核，主类目工具→备忘录已通过，AppID 与本机匹配；**备案尚未完成**，须取得有效中国身份证照片后再继续。
- **Step 6.80.60 起始**：比较微信云托管自定义 FastAPI 容器与 Serverless MySQL 8.0；进入环境创建界面但**取消、未创建**。云成本/限额属于方案研究，不代表账户开支或服务已开通。发现缺 PyMySQL、Dockerfile、`.dockerignore` 及 MySQL 实库测试等阻断。

## D. 2026-10-27 开发全过程（含失败后修复）

### D1. MySQL 迁移前的静态分析

- `backend/app/database.py` 依据 `COUPLEJUDGE_DATABASE_URL` 建立 SQLAlchemy Engine/Session，`pool_pre_ping=True`；SQLite 使用 `PRAGMA foreign_keys=ON`。不应在生产容器中使用 ephemeral SQLite。
- 初步查出 `users` 九个未限长字符串字段、`decisions` 的 `.nulls_last()`、`rowid` 特殊排序、SQLAlchemy `DateTime` 时区差异；11 张表最初 DDL 编译仅 users 失败。
- 检查 SQLite 隔离恢复副本字段长度：当时多数可选资料列暂无非空值，`role` 两条，最大长 4；不能据此推定未来输入安全边界。
- CAS 初步静态审查：推荐生成和首次结果提交使用数据库条件 `UPDATE` 与 `rowcount`；API 使用 `with db.begin()`，业务 ValueError→HTTP 409。

### D2. 修订并发缺陷：重现 → 诊断 → 修复

- 原修订服务 `backend/app/services/outcome_revisions.py` 使用 `db.get()` 后 Python 比较 `expected_revision`，没有数据库 CAS/主动行锁；API 用一个事务归档历史、清空旧个人状态、递增版本。历史表主键 `case_id+revision`，旧评价归档主键 `case_id+revision+user_id`。
- 现有 `test_step14_revisions.py` 为内存 SQLite+`StaticPool`，不适合复现独立连接写竞争；`test_http_concurrency_atomic.py` 使用临时文件 SQLite、每请求独立 Session、`ThreadPoolExecutor`/`Barrier` 和真实 TestClient。
- 新增 `backend/tests/test_http_concurrency_revision.py`：**同一个原上报者**用两个 Token/HTTP 请求同时提交不同 V1 修订。初始诊断实际 **HTTP 200 + 500**；在 `raise_server_exceptions=True` 诊断下得到 `IntegrityError`，`UNIQUE constraint failed` 指向旧评价归档表复合主键。
- CAS 补丁在归档前原子更新 `Decision.outcome_revision`（WHERE `case_id`、旧版本、`outcome_submitted=True`、`outcome_reported_by`），`rowcount != 1` 抛出 ValueError，经 API 转 HTTP 409；归档等逻辑仍在统一事务下。测试随后变成 **200 + 409**、两个请求同时到达屏障、V2/历史1/归档2/银行0。
- 首次补丁错误提示被 PowerShell 编码写成问号；再次改用 Unicode 转义 UTF-8 写入，实际返回“结果版本已变化，请刷新后重试”。这是已修复问题，不应再用含中文的 PowerShell stdin 脚本未经编码保护写源文件。

### D3. 排序与 User 模型双方言修复

- `backend/app/api/decisions.py` 从 `Decision.created_at.desc().nulls_last()` 更改为 `Decision.created_at.desc()`；SQLite 静态编译为 `ORDER BY created_at DESC, rowid DESC`，MySQL 为 `ORDER BY created_at DESC, case_id DESC`。旧 NULL 时间由 SQLite rowid 表示插入顺序；对 MySQL 要另定迁移映射。
- `backend/app/models/user.py` 九个字段：`avatar_url_weixin`, `sex`, `age_range`, `occupation`, `location`, `country`, `role`, `relationship_status`, `relationship_length`。MySQL 候选为 `TEXT`, `VARCHAR(32)`, `VARCHAR(32)`, `VARCHAR(255)`, `VARCHAR(255)`, `VARCHAR(100)`, `VARCHAR(32)`, `VARCHAR(64)`, `VARCHAR(64)`。
- 初次直接改 SQLAlchemy 类型后 MySQL DDL 编译为 **11/11**，2 indexes；但完整 SQLite 迁移回归出现 **11 failures**，Alembic 报 `users.avatar_url_weixin VARCHAR != TEXT`。将头像字段改为 `String().with_variant(Text(), "mysql")` 后 `sex` 仍报 `VARCHAR != VARCHAR(32)`。
- 随后其它 8 字段也使用 `String().with_variant(String(N), "mysql")`，角色属性同样处理；SQLAlchemy SQLite 和 MySQL 方言字段类型检查成功，`test_step11_migrations.py` **6/6 OK（10.798s）**，完整测试 **216/216 OK（48.943s）**。
- **边界**：最后 `with_variant` 应用后，还没收到“全部 11 表完整 MySQL DDL 静态重新编译”或“真实 MySQL 建表”的验收。因此 DDL 不可写为“最终版本在 MySQL 实例通过”。

### D4. 已核查的 Git 变更

```text
 M backend/app/api/decisions.py
 M backend/app/models/user.py
 M backend/app/services/outcome_revisions.py
?? backend/tests/test_http_concurrency_revision.py
```

用户最终进行过 `git status --short`，只出现上述四个文件，没有异常路径。其后本收工包将产生若干文档候选，但尚无新的本地 `git status` 输出。**未确认 Git Commit、Push**。

### D5. 最新回归信息

```text
Concurrent outcomes: HTTP 201 + 409
Concurrent recommendations: HTTP 201 + 409
Concurrent V1->V2 revision: HTTP 200 + 409
Revision persisted: revision=2, history=1, archives=2, new bank rows=0
Ran 216 tests in 48.943s
OK
```

发生在最终 `with_variant` 修正之后。`StarletteDeprecationWarning` 关于 `httpx`/`httpx2` 仅警告，目前不必因它升级依赖。该测试使用临时 SQLite 及其它测试隔离安排，**不是生产 MySQL 多实例压测**。

## E. 下次唯一第一步与阶段顺序

**Step 6.80.60 尚未闭环，下次第一步：只读核查本地 `git diff` 和四个源代码文件的改动。** 一次只给一个命令，等用户回传结果再决定下一步。审查通过再考虑 Commit；不自动 Push。

建议只读入口（在项目根目录）：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
git status --short
git diff --stat
git diff -- backend/app/api/decisions.py backend/app/models/user.py backend/app/services/outcome_revisions.py
```

接下来顺序：

1. 更新的 User `with_variant` 模型**最终**全表 MySQL 8.0 DDL 编译，静态审查迁移记录与约束。
2. 方案化保全 SQLite 旧行 `rowid` 顺序，不回填虚构 `created_at`，不冒险直接导入原库。
3. 临时真实 MySQL 8.0 实例验收：建表、索引、FK/CHECK、UTC、并发 CAS、异常映射与性能，以及 MySQL Serverless 冷启动/休眠表现。
4. 生产容器、驱动、密钥、备份、观测/限流、微信云托管联调和回滚。
5. 备案材料齐备后按微信平台流程办理；配套隐私政策、注销/解绑/删除导出及真机双端体验版复测。未上线前不要称“已投产”。

## F. 安全/操作红线

- 开发数据库 `backend/instance/couplejudge_dev.sqlite3` 是存有真实操作痕迹的开发库；不 reset、不覆盖、不随意执行 Alembic、不得用 `create_all` 替换现有库。
- 数据库所有备份/恢复只存仓库外 `CoupleJudge_local_archive`，先验证路径、只读核对，恢复必须隔离进行。
- 不提交 `.env` / AppSecret / Token / 私人情侣问题、评分、真实 SQLite、WAL/SHM、`.venv`、`frontend/dist`、日志、DB 备份。
- GitHub 远程可能滞后，尤其已有部署/产品文档；本收工包是**候选文件**，不要直接覆盖未对比的本地 README/Handover。Git commit 和 push 是不同操作。
- 今天已完成本地开发验收，可以收工；下一次不得把“216/216 SQLite 回归”解释为“生产完成”或“Step 6.80.61 开始”。
- 用户希望每一步只执行一个 PowerShell 命令并发回结果；代码改动注明路径、优先完整文件，不给会导致不安全覆盖的粗暴指令。

## G. 交接索引

- 项目中英文概要：仓库根目录 `README.md` / `README.en.md`
- 精确待办：仓库根目录 `TODOLIST.md`
- 今日完成/下次继续：`docs/BTWN_2026-10-27_DONE_NEXT.md`
- Git Commit Summary/Description：根目录 `GitHub_Commit_2026-10-27.txt`（建议**仓库外保存即可**）
- 老的产品路线图、Step 6.80.58 部署评估、数据库备份脚本：保留本机原件，**收工包不会生成替代副本**。
