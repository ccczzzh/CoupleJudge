# 之间 · BTWN / CoupleJudge — 最新开发交接 / Final Handover

**日期**：2026-10-31（Europe/London）  
**本轮停止点**：Step **6.80.61 — API Authorization / IDOR Audit** 的**已选范围测试验收完成**；**版本归档尚未完成**。  
**下一个计划阶段**：Step **6.80.62 — 账户与隐私安全审计**，**尚未启动**，需用户决定后开始。  
**仓库**：`https://github.com/ccczzzh/CoupleJudge.git`（私有仓库）  
**操作系统/终端**：Windows 11 / PowerShell  
**适用基线**：测试分支 commit `72ee8ac` + **一份尚未提交**的邀请权限测试文件。

> 本文件是此前 `docs/CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31.md` 的**更新交接**，后者基于旧 HEAD `3af1fa9`，写有“三份文件尚未提交”和“14 项/全套未运行”，这些状态**已过时**。保留旧文件供追溯，但从现在起优先参考本文件。本文记录测试证据，不构成生产环境安全认证，也不表示已完成上线。

## 1. 一分钟恢复现场

- **Step 6.80.60**：之前已收尾；隔离 MySQL 8.0.46 的 **21 FK + 6 UNIQUE + 16 CHECK = 43/43 指定负向约束样例通过**，五项顶层 MySQL 测试当时通过；Uvicorn `/health`、OpenAPI、401/503、PORT 相关隔离 smoke 已验收。不重复这些已过测试。
- **Step 6.80.61**：检查真实 Bearer 身份、跨情侣 IDOR、会话失效、历史 outcome 私密评分。旧版 outcome 评分泄露已修复：**上报人保留本人旧评分；另一位伴侣读取 `satisfaction_score`、`would_repeat`、`resolved` 为 `null`**；其他共享结果与历史保持。
- 原本对 `couples` 邀请码的服务层审查未发现可复现的撤销所有权缺陷；新增 **4 项真实 Bearer HTTP 专项测试**，不需要为了通过测试改业务逻辑。
- `backend/tests/test_http_idor.py`：**14/14 OK**；邀请码新文件：**4/4 OK**；正式独立 Git Worktree 全后端：**239 总数、234 通过、5 预期跳过、0 失败、0 错误、Exit code 0**（48.100 秒，2026-10-31）。**5 项是未启用的 MySQL 集成测试**，不可算作本轮通过。
- 新增测试**只存放于独立 Git Worktree，尚未 `git add`/commit/push**；本 Handover 和最终审计报告目前也只是生成的可下载文件，**未自动写入 Windows 仓库/GitHub**。安全修复本身已存在测试分支提交 `72ee8ac`。
- 当前要停止在这里。下次开始先**核对两处 Git 工作区**并决定是否归档/提交（单独授权）；其后再讨论 **Step 6.80.62**，不擅自启动。

## 2. 精确 Git 与工作区状态（最后一次日志实证）

| 位置 | 分支 / HEAD | 最后看到的状态 | 操作要求 |
|---|---|---|---|
| 原始仓库 `E:\Code\Unity Hub\Code\CoupleJudge` | `main` / `e74a76a` | 仅两个历史未跟踪项；本轮未变化 | **不要切换、clean、reset、覆盖** |
| 独立 Worktree `E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061` | `test/mysql-constraints-integration-20261030` / `72ee8ac` | `?? backend/tests/test_http_invite_ownership.py` | 新测试在这里；**尚未提交** |
| 测试分支跟踪引用 | `origin/test/mysql-constraints-integration-20261030` | 最后 `git status` 未显示 ahead/behind | **这不等于本轮新文件已推送，也不等于刚刚实时校验远端** |
| `main` 的远程跟踪 | `origin/main` | 最后显示 `main...origin/main` | `72ee8ac` 的后续安全修复不要误认为已经合并到 `main` |

测试分支 `72ee8ac`：`fix: protect legacy outcome feedback and extend authorization tests`，修复代码与原有 IDOR 扩充测试已经提交。**当前唯一新添加的未跟踪代码文件**是 Worktree 中的 `backend/tests/test_http_invite_ownership.py`。

原始 `main` 上保留的两项未跟踪文件：

```text
?? docs/CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31.md
?? "t \357\200\242`n=== 1. Couple Invitation Service ===\357\200\242 -ForegroundColor Cyan"
```

- `docs/CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31.md` 曾通过 blob hash 核验，与测试分支追踪的同名交接文件内容一致：`29f6b518de03f1cf4aaaf3716de9ef69b7c993e6`。不要在 `main` 上贸然 checkout/覆盖。
- 第二项是**异常文件名**，疑似与 PowerShell 终端输入有关，但**内容尚未核查**；不要在不确认前删除、`git clean` 或把它加入 commit。
- 最新正式交接建议采用**新的文件名** `docs/CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31_FINAL.md`，以免覆盖旧文档或在原始 `main` 上引起名称冲突。

## 3. Step 6.80.61 实际实施与测试证据

### 3.1 权限审计范围

此前首版 API 盘点记录 **22 个路径 / 26 个 method+path 操作**（包含公开 health）。这属于**权限矩阵盘点**，**不是宣称全部 26 个操作都有完整自动化正负测试**。本轮重点覆盖：

1. 成员与跨情侣读写隔离：决策、提案/约束、推荐、结果、修订及 Love Bank 部分查询。
2. 结果隐私：旧式 outcome 中的个人评分不得被另一位伴侣读取；新版个人 `my_feedback` 不向另一人暴露。
3. 认证生命周期：匿名、过期及被撤销 Bearer 会话在所测端点拒绝访问，并核验数据不被非法写入。
4. 情侣邀请码：创建者撤销权限、自邀限制、一次性使用、不同创建者之间轮换互不影响、匿名/无效 token 拒绝，核对错误请求不改持久状态。
5. 并发与重复 HTTP 操作的部分已有回归仍通过，**不等于 MySQL、多 worker、多实例生产并发验证**。

### 3.2 历史 outcome 隐私漏洞修复（**已提交于 `72ee8ac`**）

曾复现旧式 outcome 个人字段由 POST 写入后，被另一位伴侣经 GET outcome 读取。修复涉及：

```text
backend/app/api/outcomes.py
backend/app/api/outcome_revisions.py
backend/tests/test_http_idor.py
```

根据已核对的实现，上报人仍可看到自己的旧式 `satisfaction_score`、`would_repeat`、`resolved`；另一位伴侣读这三项为 `null`，原始数据库记录与修订历史保留。修复未进行数据库 schema 迁移、未删除用户数据。

### 3.3 邀请码实现：无需本轮再改业务服务

已审查 `backend/app/api/couples.py`、`backend/app/dependencies.py`、`backend/app/services/couple_linking.py` 及两组既有测试：

- 路由从 `get_current_user_id` 取得身份，不信任客户端提供的 actor ID。
- `revoke_couple_invite` 对比 `inviter_user_id` 和当前 actor，不一致抛 `PermissionError`，HTTP 路由映射为 `403`。
- 接受流程检查 pending/过期/已使用、自邀及用户是否已绑定；对邀请码使用条件更新做一次性认领。
- 现有模拟身份与服务层测试已覆盖撤销等约束，因此只补 HTTP 真实 Bearer 测试。

**新加、但尚未提交的测试文件：**

```text
E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061\backend\tests\test_http_invite_ownership.py
```

四个方法（**4/4 OK**）：

```text
test_real_bearer_nonowner_cannot_revoke_and_owner_can
test_real_bearer_rotation_is_scoped_to_creator
test_real_bearer_self_accept_rejected_then_one_time_accept
test_unauthenticated_invite_endpoints_are_401_without_writes
```

本文件通过 Git 提交之前属于**本地新增测试**，不能把它说成远程仓库已经永久收录。

### 3.4 测试运行记录（2026-10-31）

| 测试 | 结果 | 隔离与状态 |
|---|---|---|
| `test_http_idor.py` 独立模块 | **14/14** | `72ee8ac` 的隔离快照；Exit 0 |
| `test_http_invite_ownership.py` 独立模块 | **4/4** | 隔离快照；Exit 0 |
| 完整 `unittest discover`，隔离快照 | **239 total / 234 OK / 5 skipped** | Exit 0 |
| 新增测试，正式 Worktree | **4/4** | Exit 0；新文件保持未跟踪 |
| **完整 `unittest discover`，正式 Worktree** | **239 total / 234 OK / 5 skipped** | **48.100 秒；Exit 0**；工作区状态不变 |

正式 Worktree 的全套测试在 `backend` 目录执行：

```powershell
python -B -m unittest discover -s tests -p 'test_*.py' -v
```

**注意：这是命令形状的记录，不要不经环境隔离就直接在原始仓库执行。** 当时清空了 `COUPLEJUDGE_DATABASE_URL`、`BTWN_MYSQL_CONSTRAINT_TEST`、`BTWN_MYSQL_EXPECTED_SERVER_UUID`，将 TEMP/TMP 指向独立临时目录，并关闭 Python 字节码写入。测试使用内存或独立临时 SQLite；没有运行 MySQL 集成用例，没有连接真正 SQLite。`StarletteDeprecationWarning` 为依赖弃用警告，未影响测试通过，未升级依赖。

**最后日志**：

```text
Ran 239 tests in 48.100s
OK (skipped=5)
Worktree file status unchanged.
## test/mysql-constraints-integration-20261030...origin/test/mysql-constraints-integration-20261030
?? backend/tests/test_http_invite_ownership.py
Original repository: main...origin/main (two known untracked files)
Full worktree suite exit code: 0
```

**结果边界**：这些是对测试分支源码与虚构测试账户的验收，**没有做真实微信登录的外部服务联调、生产数据库/MySQL 迁移、部署后 HTTP E2E、真实双机弱网/断网或全面渗透测试**。旧版 Docker 镜像也不能自动视为包含本轮修复。

## 4. 文件与证据索引

### 已在测试分支中提交的文件（`72ee8ac`）

- `backend/app/api/outcomes.py` — 旧式 outcome 隐私隔离修复。
- `backend/app/api/outcome_revisions.py` — 结果修订响应兼容。
- `backend/tests/test_http_idor.py` — 真实 Bearer 身份下的权限/隐私回归（14 项）。
- `docs/CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31.md` — **历史交接，状态已过时**。

### 本轮最新但尚未入库的文件

- `backend/tests/test_http_invite_ownership.py` — 已在独立 Worktree 中；**未跟踪、未提交**。
- `docs/BTWN_Step_6_80_61_Authorization_Audit_2026-10-31_FINAL.md` — 本轮正式审计报告；**由 ChatGPT 提供下载，不代表已复制入仓库**。
- `docs/CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31_FINAL.md` — **本文件**；**由 ChatGPT 提供下载，不代表已复制入仓库**。

历史参考：`docs/CoupleJudge_BTWN_DEV_HANDOVER_2026-10-30_FINAL.md`、`docs/BTWN_MySQL_Constraint_Automation_Handoff_2026-10-30.md`、`TODOLIST.md`、`docs/BTWN_Uvicorn_HTTP_Validation_2026-10-30.md`。旧资料的“通知外键尚未测试”结论已经过时；**不要复活这个已关闭任务**。

## 5. 下一次实际要做什么（有明确停点）

### Step A — 只读恢复现场（首先执行；不更改任何文件）

在 PowerShell 运行以下一组只读命令：

```powershell
$repo = 'E:\Code\Unity Hub\Code\CoupleJudge'
$wt = 'E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061'
git -C $repo --no-pager status --short --branch --untracked-files=all
git -C $repo log -1 --format='%h %s'
git -C $wt --no-pager status --short --branch --untracked-files=all
git -C $wt log -1 --format='%h %s'
git -C $repo --no-pager worktree list
docker ps -a --filter 'name=btwn-mysql-test' --format 'table {{.Names}}\t{{.Status}}'
```

先核实 `main=e74a76a`、Worktree `=72ee8ac`、新测试仍未跟踪；如状态变化，以新实测为准，不根据本文强行覆盖。

### Step B — 版本归档 / GitHub（**单独确认后再执行写操作**）

1. 在**独立 Worktree** `E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061` 的 `docs/` 下保存**两份新文件**：本 Handover 与 Step 6.80.61 FINAL 审计报告；不得覆盖历史同名文件，保持 `main` 原样。
2. 核实新增测试的 SHA256：`d60f923809754161f20456067f5c21929f11039deabbb0e02e91f53d30b2e21b`；审查 `git diff --no-index`（如有必要）、`git status` 与文档内容；只选择**三项计划新增文件**（1 个测试 + 2 个文档）进行 staging。
3. 经用户明确同意后，再 Commit 到测试分支并 Push；上传后核对 GitHub 上的文件路径及分支 SHA。**此处仅提供推荐 commit 文案，不代表已执行。**
4. 不要把原始 `main` 的两个未跟踪文件加入上述提交，不要 `git clean/reset`，不要在未经批准时 Merge 到 `main`。
5. 如果用户只想上传一份 Handover，可只上传该文件，但不可因此将未提交的 4 项测试说成已进入远程仓库。

**建议 GitHub Desktop commit Summary（计划一次提交上述三文件时）：**

```text
test(docs): finalize BTWN 6.80.61 authorization audit
```

**建议 Description：**

```text
- Add four real-Bearer HTTP regression tests for couple invitation ownership, one-time acceptance, creator-scoped rotation, and unauthenticated rejection.
- Archive the Step 6.80.61 authorization/IDOR audit findings and updated development handover.
- Verify full backend regression in the dedicated worktree: 239 tests, 234 passed, 5 expected MySQL opt-in skips, zero failures/errors (exit 0).
- Preserve the existing main workspace and its untracked files; no database migration, Docker restart, deployment, or merge.

Scope: test/mysql-constraints-integration-20261030. Production E2E/security certification remains outstanding.
```

**仅提交 `test_http_invite_ownership.py` 而不提交文档时**：不要使用上面提到归档文档的 Description，改成 `test: cover couple invite ownership with real bearer tokens`，Description 只写四项测试及全套回归结果。

### Step C — 决定启动 Step 6.80.62（下一阶段，**目前未开始**）

**主题：账户生命周期、个人/共享数据归属与隐私规则审计。** 下一次可先做**只读现状清单和产品决策**，建议产物：

- 账户/会话生命周期矩阵：登录、登出、token 撤销、失效、注销及重新登录的预期；明确哪些功能已实现、哪些仅是设计。
- 情侣关系生命周期与历史访问：解绑、暂停、重新绑定后，双方对共同决策、个人反馈及 Love Bank 的访问规则（要先由产品明确，不能擅自允许或封禁）。
- 数据归属与删除原则：个人资料、历史决策、双方独立反馈、修订历史、统计/通知、缓存与备份的保留期、导出、删除范围及双方同意要求；必须保护另一方的合法数据。
- 数据暴露盘点：接口响应、日志、异常详情、令牌和微信身份信息的最小化；必要时再设计虚构测试数据的负向用例。
- 形成可执行的验收标准；**不得直接执行解绑、注销、删除、生产迁移**。

**先设计、后实现、再隔离验证**；仅在用户明确同意后开始该阶段。对 6.80.61 的已通过测试不做无意义重复。

### Step D — 之后的 V1.0 路线（均未开始或未完成）

- **6.80.63**：SQLite→MySQL 的隔离迁移方案与历史数据保全；需只读/脱敏快照、rowid 映射、关系与计数校验、受控 Alembic 版本。43 条约束测试不等于正式迁移验证。
- **6.80.64**：部署/运行硬化，最小权限、密钥/TLS、备份恢复、监控、冷启动和出错恢复；不能把之前的容器 smoke 当成生产验收。
- **6.80.65**：双机小程序 E2E，邀请/决策/反馈/修订与弱网、重复操作、丢失响应场景。
- **6.80.66**：发布前总验收与合规/平台检查，完成后才可考虑上线。

以上编号作为既定计划顺序记录，**不是自动执行授权**。

## 6. 永久安全边界与未覆盖事项

- **禁止操作真实 SQLite**：`backend/instance/couplejudge_dev.sqlite3` 不能被测试写入、删除、初始化或挂载。
- **不绕过 Alembic / MySQL migration 安全锁**；不对生产或未获批准的数据库升级/降级。
- 原 Docker MySQL `btwn-mysql-test` **最后已知 Exited**，使用 tmpfs；**不要重启/删除/复活**，也不要假设数据可恢复。
- 不在未经明确确认时 Commit、Push、Merge、Deploy、清理两个未跟踪文件或创建云资源。
- `.env`、微信密钥、token、真实用户数据均不得写入测试结果或 GitHub。
- 邀请码生成服务注释提到未来可考虑**同一用户并发签发的邀请码锁**；此为设计待评估项，**不是已证实的安全漏洞**。
- `Step 6.80.61` 是范围限定的安全回归验收，不等于 26 个端点全面正负权限证明、生产微信 E2E、MySQL 多实例并发或渗透测试通过。
- 历史 V1.0 进度 80%–83% 及 102–175 工时为旧的粗估，**本轮未重新测算**；不能因测试总数直接上调进度。

## 7. 下次新会话可直接粘贴的开场

> 继续开发「之间 · BTWN / CoupleJudge」。最新交接为 `CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31_FINAL.md`，附 `BTWN_Step_6_80_61_Authorization_Audit_2026-10-31_FINAL.md`。截至 2026-10-31，Step 6.80.61 的本轮 API 权限/IDOR 测试验收已完成：14 项 HTTP IDOR、4 项真实 Bearer 邀请码权限测试均通过；独立 Git Worktree 完整后端 239 项，234 通过、5 项 opt-in MySQL 预期跳过、0 失败、Exit 0。旧式 outcome 私人评分泄露已在测试分支 `72ee8ac` 修复和提交。原始主仓库 `E:\Code\Unity Hub\Code\CoupleJudge` 在 `main/e74a76a`，有两个不能擅自删除的未跟踪文件；独立 Worktree `E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061` 在测试分支 `test/mysql-constraints-integration-20261030/72ee8ac`，仅有未提交的 `backend/tests/test_http_invite_ownership.py`。先只读确认 Git 状态；若需上传 GitHub，先审查并取得同意，将新测试与本 Handover、FINAL 审计报告加入测试分支再提交推送；不要自动合并 main。原 MySQL Exited，不重启；不动真实 SQLite/Alembic 安全锁。下一阶段 6.80.62 是账户和隐私生命周期审计，尚未启动，先讨论规则和验收范围，不要直接删除数据或部署。旧 10-31 Handover 关于三个未提交文件和未跑 14/全套的说法已过时。

---

**本 Handover 的性质**：基于截至 2026-10-31 的用户实际 PowerShell 测试日志与所检查源码整理；**生成此文件本身不等于 Windows 仓库文件已改变或 GitHub 已上传**。
