# 之间 · BTWN / CoupleJudge — Handover 检查点：Step 6.80.65 前置环境验证

**记录日期：** 2026-11-10（Europe/London）  
**记录性质：** 本轮交接用的阶段检查点，不代表 Step 6.80.65 E2E 已通过  
**仓库：** `ccczzzh/CoupleJudge`，唯一主开发分支 `main`  
**相关基准文档：** `docs/CoupleJudge_BTWN_DEV_HANDOVER_2026-11-08_revA.md`；`BTWN_Complete_Development_TODO_2026-11-08_revB.md`（优先于 revA TODO 的合并状态）  
**检查前 GitHub main SHA：** `75ac2886bafc9c8dd030c2bc97ed1ed2126880c9`

## 1. 已确认结果（按实际 PowerShell 输出）

- [x] **Git 工作区只读检查**：`git -C "E:\Code\Unity Hub\Code\CoupleJudge" status --short --branch --untracked-files=all` 输出 `## main...origin/main`。表示当时工作区干净，且本地分支与本地缓存的 origin/main 无领先/落后；不保证未来任何时点均未发生新远程提交。
- [x] **合并后的授权/IDOR 测试存在**：`backend/tests/test_http_idor.py` 搜到七个目标用例，含历史评分隔离、结果修订、过期/撤销会话和跨情侣权限。
- [x] **权限和隐私专项回归实际执行**：运行 `test_http_idor.py` 结果 **Ran 14 tests in 0.897s / OK**；所有 14 项均显示 `ok`，无 FAIL/ERROR。出现 `StarletteDeprecationWarning`（`httpx`/`starlette.testclient`），本次未影响结果；暂不为消警告而升级依赖。
- [x] **端口预检**：启动前 `Get-NetTCPConnection -LocalPort 18067 -State Listen` 没有输出，表明当时没有发现监听进程。
- [x] **数据库配置核查**：`backend/.env` 含 SQLite 配置，但当前 PowerShell 的进程级 `COUPLEJUDGE_DATABASE_URL` 最初未配置。未运行读取原有 `.env` 的 `backend/start-dev.ps1`，避免误连真实数据。
- [x] **全新隔离数据库建立**：在 Windows 用户 TEMP 目录新建 `BTWN_68065_*` 专属目录，使用 SQLAlchemy `Base.metadata.create_all()`；创建 **11 张表**。首次单行 Python 命令因 PowerShell 引号转义报 `SyntaxError`，后改为 here-string 标准输入执行成功。该 SyntaxError 不是业务代码/数据库错误。
- [x] **隔离 DB 只读验证**：SQLite `PRAGMA integrity_check` 返回 `ok`；`TABLE_COUNT: 11`、`TOTAL_ROWS: 0`、`STATUS: PASS`。
- [x] **FastAPI 启动**：在含独立 DB URL 的 PowerShell 会话中，通过虚拟环境 Python 启动 `uvicorn app.main:app --app-dir ...\backend --host 127.0.0.1 --port 18067 --no-access-log`。实际显示进程 **PID 12772**、`Application startup complete`、`Uvicorn running on http://127.0.0.1:18067`。此 PID 仅为当时证据，之后不可假定仍活跃。
- [x] **本地健康检查**：2026-11-10 **18:55:06 GMT** 左右，`GET http://127.0.0.1:18067/health` 返回 **HTTP 200**，Body 为 `{"status":"ok","phase":"step22_9_7-wechat-auth"}`。
- [x] **本地受保护 API 认证拒绝检查（最新检查点）**：2026-11-10 **18:56:02 GMT** 左右，发送 `Authorization: Bearer ` 加 **43 字符虚构、未签发 Token** 到 `GET http://127.0.0.1:18067/api/v1/decisions`。实际返回 **HTTP/1.1 401 Unauthorized**、`www-authenticate: Bearer`，Body **`{"detail":"登录已失效，请重新登录"}`**。依据 main 当前 `app/dependencies.py`，该响应与通过数据库认证会话查找而未找到 Token 的行为一致；它**不是**真实微信登录或真实授权通过的证据。

## 2. 本轮安全边界与不应延伸的结论

- 采用本地 `127.0.0.1:18067`；**本轮没有重启 Cloudflare Quick Tunnel，也没有验证公网业务 API**。历史 2026-11-08 Quick Tunnel `/health` 200 是过去的证据，不可宣称今天的临时网址仍可用。
- 独立 DB 的实际路径（只用于定位，不是长期可靠数据库）：  
  `C:\Users\Cui\AppData\Local\Temp\BTWN_68065_23d8352eeb31406cba7b54eb7f0925b9\btwn_e2e.sqlite3`
- 数据库首次检查时确认为 11 表且空；此处 **401 表明服务存在认证拒绝行为**，不能单独证明未来写入会连接同一 DB；下一步应在不暴露 Token 的情况下复核服务进程 DB URL 与测试 DB 连接。
- 不触碰或迁移原有 SQLite/MySQL；无 Alembic 解锁、无真实情侣数据写入，无真实微信 `code` / AppSecret / Bearer Token 在 Handover 中保存。
- 现有 FastAPI `/auth/wechat/login` 需要真实微信授权 `code` 及服务端微信配置；**不能用虚构 code 进行真机授权 E2E**。本阶段只做了认证拒绝、健康检查和隔离测试，**没有**完成 Android+iPhone 两账号真实 E2E。
- 本次新增文件仅为文档记录，不修改后端/前端源码、数据库或用户 Windows 工作区；由于向 GitHub `main` 新增了文档，本机需要在适当时机安全 `pull --ff-only` 才能取得这条记录。

## 3. 当前总体状态

| 内容 | 结果 | 备注 |
|---|---|---|
| 合并后 `test_http_idor.py` | **PASS 14/14** | 内存隔离 SQLite 测试，不是完整项目回归 |
| 新临时 SQLite | **PASS 11 表 / 0 行 / integrity ok** | 首次只读验证结果 |
| FastAPI `127.0.0.1:18067` 启动 | **PASS** | 当次 PID 12772 |
| `GET /health` | **PASS 200** | 2026-11-10 18:55 GMT |
| 虚构 Token `GET /api/v1/decisions` | **PASS 401** | 2026-11-10 18:56 GMT；预期拒绝 |
| Step 6.80.64 | **PASS WITH KNOWN RISK** | 先前 27/27；偶发双 POST 底层根因仍未查明 |
| Step 6.80.65 | **尚未完成** | 真实双账号 Android+iPhone E2E 未开始 |
| V1.0 发行放行 | **NO** | P0 隐私生命周期/DB 迁移/正式域名/审核/内测未完成 |

## 4. 恢复开发时的首要任务

1. **先只读核对**本地 Git、`18067` 监听状态、Uvicorn 进程是否仍存活，以及临时 SQLite 文件是否仍存在；临时目录或 shell 变量跨会话可能消失，不把历史 PID 当作当前现场。
2. 在不暴露数据库 URI、密钥或 Token 的条件下确认实际运行服务绑定至**隔离测试 DB**，再进行受控业务数据初始化或认证联调；防止真实数据库混用。
3. 明确 **Step 6.80.65** 所需的两台真机、两个有效微信测试账号、后端公网合法 HTTPS 域名及真实登录方式。在条件不齐前可继续**隔离 TestClient 合成双账号 E2E**，但不能当作真机完整验收。
4. 全程一次一条 PowerShell 命令，用户回传结果再进入下一步；真实业务数据库、Alembic 迁移、安全锁、归档分支不自动触碰。
5. 后续完整 Handover 需在 `revB` TODO 基础上合并本检查点，并准确更新回归通过/未执行项；不将 401 当成完整授权成功。

**本检查点结束位置：Step 11，虚构 Bearer Token 访问 `/api/v1/decisions` 返回 401（预期拒绝），本地 FastAPI 健康检查已经 200。**
