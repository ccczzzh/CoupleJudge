# 之间 · BTWN / CoupleJudge — 最新开发交接（2026-10-30）

> **用途**：供下一次 ChatGPT/开发会话快速恢复现场，明确**我们做了什么、做到了哪里、接下来做什么**。  
> **项目日期**：2026-10-30（Europe/London）  
> **项目位置**：`E:\Code\Unity Hub\Code\CoupleJudge`  
> **当前阶段**：**Step 6.80.60 — 本轮工作已收尾**；**Step 6.80.61 尚未开始、也未获自动进入授权**。  
> **结论性质**：已完成的是本轮 MySQL 约束自动化与 Uvicorn 基础网络/指定故障验收，**不是 V1.0 上线验收或正式数据库迁移完成**。

## 1. 一分钟交接摘要

- **MySQL 数据库约束**：隔离 Docker MySQL 中 **43/43 个指定约束负向样例通过**，包括 **21 个 FOREIGN KEY 引用、6 个 UNIQUE、16 个 CHECK**；5 个顶层 `unittest` 方法通过。还验证了正向对照、异常回滚、默认跳过、缺失/错误服务器 UUID 拒绝及测试后零残留。
- **Uvicorn 真实 HTTP**：已有 Docker 镜像启动通过；默认 `PORT=8000` 和自定义 `PORT=8765` 的 `/health` 均返回 **HTTP 200**；`/openapi.json` 返回 **200**，注册 **22 个 API 路径**；未登录 `GET /api/v1/couples/me` 返回 **401**。
- **故障验证**：`PORT=invalid-port` 被拒绝，进程 **ExitCode=2**；未配置数据库 URL 时，既在依赖函数层捕获 **HTTPException 503**，又通过真实 `POST /api/v1/auth/wechat/login` 得到 **HTTP 503** 和预期错误文案，访问日志记录 `503 Service Unavailable`。
- **隔离与清理**：Uvicorn 临时测试容器均已停止/删除；最后一次 `docker ps` 观察，仅 `btwn-mysql-test` 仍在运行。MySQL 使用 **tmpfs**，**不允许随意重启/删除**；需要重新确认现场，而不是假定它始终在线或数据始终存在。
- **GitHub**：测试分支 `test/mysql-constraints-integration-20261030` 的最新提交为 **`9aa1feb`**；已通过 `git ls-remote` 与本地 HEAD 对照确认一致，随后 `git status` 显示工作区干净，远程跟踪分支同步。**未合并 `main`，未部署**。
- **下一步建议**：**先定义并批准 Step 6.80.61 的范围和验收条件**；优先推进 V1 的权限与隐私、独立 MySQL 迁移链与历史数据保全、真实环境稳定性、双机/弱网体验。避免重复已通过的 43 条约束和 HTTP smoke 测试。

## 2. 本轮实际完成的工作与证据边界

### 2.1 MySQL 隔离环境与自动化约束测试

**验证环境**：

- Docker MySQL：`btwn-mysql-test`，MySQL **8.0.46**；隔离专用库 **`btwn_test_constraints`**。
- 专用库有 **11 张 InnoDB 表**；用 ORM `Base.metadata.create_all` 在**空测试库**建表。**这不是 MySQL Alembic 正式迁移测试**。
- 本轮测试时核对的 MySQL server UUID：`e0b7bb8e-d47f-11f1-b55a-4f1ea9f7da5f`。如容器重建，**必须重新查询并核验 UUID**，不得沿用旧值授权写入。
- 自动化文件：`backend/tests/test_mysql_constraints_integration.py`；迁移目标守卫：`backend/migrations_mysql/target_guard.py`。
- 自动化采用显式 opt-in、固定专用数据库 URL、Docker 环境检查、UUID 比对、数据库结构核验、事务/保存点及最终回滚；测试文件没有自动生产迁移行为。

**验证结果**：

| 项目 | 实际结果 | 不代表什么 |
|---|---|---|
| 外键引用 | **21/21** 指定负向样例 | 不覆盖外键 DELETE/UPDATE 语义、权限和并发全部行为 |
| UNIQUE | **6/6** 指定负向样例 | 不等于全部索引/主键行为验收 |
| CHECK | **16/16** 指定负向样例 | 不等于业务规则/API 层完整测试 |
| 自动化运行 | **5/5 顶层测试通过** | 不等于 223 项完整后端回归在本轮重跑 |
| 安全拒绝 | 默认未授权跳过、缺失或错误 UUID 拒绝 | 不代表正式生产账号/网络权限已验证 |
| 事务与清理 | 异常回滚通过；测试后独立核对 11 张表均为 **0 行** | 这是测试完成时的观察值，不保证未来容器状态 |

**其他已有基线（不是本轮新验证）**：三个 MySQL HTTP 并发场景曾通过（推荐 `201/409`、首次结果 `201/409`、修订 `200/409`）；同实例临时备份/恢复与哈希一致已有初步证据。**2026-10-28** 完整后端隔离回归 **223/223 OK（49.109 秒）**，本轮没有重跑。

### 2.2 Uvicorn 真实网络与指定故障验收

**镜像信息（本轮实际检查）**：

- 镜像：`couplejudge-backend:local`
- SHA256：`ad2c9a4318cc9e6f1bc3645bee1e1dc1125a3c238cdd04d746f11787f2935413`
- 容器用户：`appuser`（非 root）；启动命令：`python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}`。
- 测试使用 `--network none`、`--read-only`、独立 `/tmp` tmpfs、`--cap-drop ALL`、`--security-opt no-new-privileges`、无宿主端口映射、`COUPLEJUDGE_DATABASE_URL=` 显式设空；**没有挂载真实 SQLite**。

| 验证场景 | 结果 |
|---|---|
| Uvicorn 启动日志、应用 startup | **通过** |
| 默认 `PORT=8000` 的 `GET /health` | **HTTP 200**，返回 `status=ok` |
| `GET /openapi.json` | **HTTP 200**，列出 **22 个 API 路径** |
| 无凭证 `GET /api/v1/couples/me` | **HTTP 401**，`请先登录` |
| 数据库 URL 为空时直接调用 `_session_factory()` | **HTTPException 503** |
| 自定义 `PORT=8765` 的 `GET /health` | **HTTP 200**；日志确认监听 `8765` |
| 非法 `PORT=invalid-port` | Uvicorn 明确报非法整数；**退出码 2** |
| 数据库 URL 为空时真实 `POST /api/v1/auth/wechat/login` | **HTTP 503**；`数据库连接尚未配置` |
| 该 HTTP 503 的访问日志 | 记录 `POST ... 503 Service Unavailable`，检查的日志尾部未见异常堆栈 |
| 本轮临时 Uvicorn 容器 | 已停止/清理；最终观察 `btwn-mysql-test` 仍运行 |

**边界**：`/health` 不证明数据库可用；OpenAPI 仅证明路由注册；401 只是一个未登录场景；HTTP 503 不证明完整微信登录流程，也未单独证明 `exchange_wechat_code` 完全未被调用（测试容器禁止外部联网）。无效端口的退出行为不代表所有故障、日志、重连或生产部署已通过。测试的是**当前镜像**，不是已证明它包含 Git 最新全部源码。

## 3. Git 与文件状态（交接时最后已确认）

**分支**：`test/mysql-constraints-integration-20261030`  
**远程**：`https://github.com/ccczzzh/CoupleJudge.git`  
**最后 HEAD**：`9aa1feb`（已推送；验证远程哈希与本地一致；工作区干净）  
**主分支**：**未合并**当前测试分支。

| Commit | 内容 |
|---|---|
| `10c5391` | 新增可 opt-in 的 MySQL 约束自动化测试 |
| `2780624` | MySQL 约束自动化交接文档 |
| `0cc82a4` | 更新 `TODOLIST.md` 的 MySQL 进度 |
| `bf19472` | Uvicorn 隔离 HTTP smoke 验收文档与待办 |
| `388368a` | 非法 `PORT` 故障测试结果 |
| **`9aa1feb`** | 真实 HTTP 503 故障验证结果与待办 |

**接续时优先阅读**：

1. `TODOLIST.md` — 最新追加区优先于旧的 2026-10-29 快照；旧快照仍保留，勿把它误当最新状态。
2. `docs/BTWN_MySQL_Constraint_Automation_Handoff_2026-10-30.md` — 自动化约束测试及隔离安全边界。
3. `docs/BTWN_Uvicorn_HTTP_Validation_2026-10-30.md` — Uvicorn HTTP、PORT、401/503 验收证据。
4. `backend/tests/test_mysql_constraints_integration.py` — 自动化测试源码。
5. `docs/CoupleJudge_DEV_HANDOFF_20261030.md` — **较早的历史交接**：其“只验证 20/21 FK、通知 FK 未测”的结论**已过时**，不得据此重复测试。

> **重要**：本文件作为新的交接稿生成，尚未自动写入用户 Windows 仓库或 GitHub；下载放入 `docs/` 后须另行审阅并由用户决定是否提交。

## 4. V1.0 尚未完成的工作（按优先级建议）

### P0 — 发布前必须进一步处理

1. **全面 API 授权与隐私安全审计**：逐端点核对身份绑定、情侣双方数据隔离、IDOR、私密反馈可见性、会话撤销；补可复跑负向测试；不要把单次 401 当成完整鉴权通过。
2. **账户生命周期与数据归属**：注销、解绑、两人共同数据的访问/导出/删除、保留期限、告知与微信平台隐私配置。需求及数据模型先审查，避免误删他人数据。
3. **正式 MySQL 迁移链与历史数据保全**：先设计 SQLite **只读快照**、历史 `rowid` 顺序映射、旧时间字段/NULL、关联和行数核对；创建独立初始及增量 Alembic 版本与目标防护；只在**脱敏副本**演练，不将 `create_all` 结果冒充正式迁移。
4. **部署运行与恢复能力**：真实 Uvicorn 网络运行已通过隔离 smoke，仍需真实容器/云测试环境、依赖版本固定、最小权限、密钥管理、TLS/网络、日志与告警、重连/冷启动、独立实例持久备份恢复、发布回滚和预算控制。
5. **端到端微信小程序验收**：双机邀请与决策、双方反馈与修订、弱网/重复操作/后台切换、POST 已落库但响应丢失、输入边界、分页、可访问性、Logo 实际显示。

### P1 — 进一步工程化与可靠性

- 将**手动备份/恢复探针**整理为独立可复跑测试，保存日志并明确失败清理策略。
- MySQL 与 SQLite 的**差异回归**：时区、字符集/Unicode、NULL、索引、JSON、事务隔离、权限；必要时校验所有主键和 FK 更新/删除行为。
- 多 worker/多实例 CAS、死锁、超时以及仅对安全操作实施有限重试；不能将以前的单实例测试等同于生产并发验收。
- 故障测试范围扩展到错误数据库凭证、依赖不可用、服务重启/超时及日志脱敏；所有测试需在隔离环境、使用虚构数据。
- 核实微信平台准入、备案/身份资料、正式发布清单和当前适用要求；不推定已有批准或实际生产资源。

**V2+ 不属于此次 V1 完成范围**：猫咪法庭、挑战、情侣空间、纪念日/照片墙、Plus/买断与共享权益等。

## 5. 建议下一阶段：Step 6.80.61（提案，不是已批准任务）

**建议主题**：V1 发布前的**接口权限与账户生命周期风险清单及可复跑验收基线**；同时为正式迁移定义独立工作包。之所以先做这项，是因为已经验证了服务能启动和响应，但用户数据隔离与生命周期安全仍缺完整证据。

**建议实施顺序**：

1. **只读盘点**：核对 Git/Docker 状态；梳理所有 API 的方法、当前认证依赖、数据所有权和副作用；形成端点审计矩阵，不打印 `.env`/密钥。
2. **定义验收**：每个涉隐私端点至少明确本人/伴侣/第三方/未登录四类访问预期，记录合法响应、拒绝码及潜在 IDOR；对删除/解绑先设计规则，不做真实数据写入。
3. **隔离测试**：在独立虚构数据环境写入可复跑 `unittest`/HTTP 负向样例，确保异常时回滚、无残留；涉及权限修改先代码审查。
4. **归档与决策点**：更新 `TODOLIST.md` 和交接、保存结果；再单独讨论 MySQL 正式迁移链与平台测试部署。

**建议完成判据**（开始前需用户确认）：权限矩阵覆盖实际 API 清单；所有已选高风险端点有正/负样例和可重复日志；测试未访问真实 SQLite；缺陷、未覆盖项及后续迁移依赖有明确清单；文档经审核、Git 工作区可复核。**未通过项不能因为阶段号推进而视作完成。**

> 如果用户更希望先做数据库迁移规划、双机体验或云端部署，可以改变 6.80.61 的主题；以上只是建议，不是既定路线。

## 6. 接续操作与不可突破的安全边界

**工作习惯**：Windows 11 PowerShell；用户已明确更喜欢**一次给一组有关联的命令**，而不是每条命令都往返。读取/核对可以批量；涉及修改、提交、推送、合并、迁移、付费资源时必须清楚标示，并保留单独审批点。**不要自动 Commit/Push/Merge/Deploy**。

**首次恢复现场建议使用的只读命令**（一组执行；不会更改源码或数据库）：

```powershell
git -C 'E:\Code\Unity Hub\Code\CoupleJudge' status --short --branch --untracked-files=all
git -C 'E:\Code\Unity Hub\Code\CoupleJudge' log -1 --format='%h %s'
docker ps -a --filter 'name=btwn-' --format 'table {{.Names}}\t{{.Status}}'
```

**硬性限制**：

- 不修改、不删除、不将真实 SQLite `backend/instance/couplejudge_dev.sqlite3` 挂到测试容器；任何历史数据转换必须先使用明确批准的**只读/脱敏副本**。
- **不解除或绕过** `migrations_mysql` / Alembic 安全锁，不运行正式 MySQL 迁移或生产数据库写入。
- `btwn-mysql-test` 数据在 **tmpfs**：不要随意 `docker stop` / `restart` / `rm`，也不要默认它仍存活；如有重新建库需求需重新验明身份与授权。
- 不自动 Push、Merge `main`、部署或创建收费云资源；任何改变阶段编号都由用户明确批准。
- 不分享 `.env`、数据库密码、微信密钥、访问令牌等敏感内容；在日志中使用遮蔽信息。
- 不重复运行已通过的 43 条约束和 Uvicorn smoke 测试来堆进度。只有环境变化、代码变更或新的验收要求确有必要时才重测。

## 7. 进度估计与现阶段定性

- 历史 V1.0 主观进度估计约 **80%–83%**；历史剩余工程工时规划约 **102–175 小时**（含风险预留）。**本轮没有重新估算**，不能因为测试样例数量直接上调完成度；这些数字也不是上线资格。
- **Step 6.80.60 的本轮验收与归档已结束**；更广泛的 MySQL 迁移、权限、隐私、可靠性和上线路线仍未完成。
- 当前最后核验 Git HEAD：**`9aa1feb`**、远程测试分支同步、工作区干净。未合并 `main`，没有生产部署。

## 8. 下次对话可直接复制的开场

> 继续开发“之间 · BTWN / CoupleJudge”。最新交接为 `docs/CoupleJudge_BTWN_DEV_HANDOVER_2026-10-30_FINAL.md`。Step 6.80.60 本轮已结束，但尚未进入 6.80.61。最后 Git 测试分支 `test/mysql-constraints-integration-20261030` 的 HEAD 为 `9aa1feb`，已推送并核对远程，工作区干净，尚未合并 `main`。MySQL 43/43 条约束样例、5/5 unittest、Uvicorn 8000/8765、22 个 API 路径、未登录 401、真实 HTTP 503 和非法 PORT 退出码 2 均已通过并归档。不要重复测试。请先只读确认 Git/Docker 现场，然后提出 Step 6.80.61 的具体目标与验收标准，等待我决定是否开始。不要修改真实 SQLite、解除 Alembic 安全锁、重启 tmpfs MySQL 容器或自动提交/推送/合并/部署。后续可一次提供一组相关 PowerShell 命令，并清楚隔离高风险操作。
