# 之间 · BTWN / CoupleJudge — 最新开发交接（2026-10-31）

日期：2026-10-31，Europe/London。本文件位于仓库外，汇总今天实际完成的工作、证据边界和下一步。项目内前次交接为 `docs/CoupleJudge_BTWN_DEV_HANDOVER_2026-10-30_FINAL.md`。

## 一分钟摘要

- 用户已批准开始 **Step 6.80.61：API 权限与隐私隔离验收基线**；阶段尚未完成。6.80.60 已结束，不重复其 MySQL 约束和 Uvicorn smoke 验收。
- 已形成 **22 个路径、26 个方法+路径操作**的首版权限矩阵；不是 26 项已通过测试。
- 找到并隔离复现了一项真实隐私问题：旧结果上报中的评分字段会通过 GET outcome 返回给另一位伴侣。
- 已在本地源码修复：上报人本人保留旧评分，伴侣读取三个字段为 null；不删除历史数据、不改 schema、不迁移数据库。
- 新增 **7 个测试方法**：隐私回归 3 个、过期/撤销会话 2 个、跨情侣条件/修订 2 个。
- 分批结果：修复后 HTTP IDOR 模块 **10/10**；随后新增会话测试 **2/2**；再新增越权测试 **2/2**。**尚未把最新全部 14 个测试一起运行，也未重跑完整后端套件。**
- 非 ASCII token 的一次 HTTP 探针返回 401，没有复现 500；未修改认证代码。
- 当前有 **3 个未提交的源码/测试文件**。未提交、推送、合并、部署或重建镜像。原 MySQL 容器一直未启动。

## 1. 最后核对的现场

| 项目 | 本次交接时只读核对结果 |
|---|---|
| 项目目录 | `E:\Code\Unity Hub\Code\CoupleJudge` |
| 当前分支 | `test/mysql-constraints-integration-20261030` |
| HEAD | `3af1fa9` — docs: add final BTWN Step 6.80.60 development handover |
| 跟踪引用 | 与本地 `origin/test/mysql-constraints-integration-20261030` 无 ahead/behind；本次未 fetch/ls-remote，不声称远端实时状态 |
| 工作区 | 3 个 modified 文件，无本轮新增未跟踪项目文件 |
| MySQL 容器 | `btwn-mysql-test`：`Exited (0) 13 hours ago`，本轮未启动/重启/删除 |
| 数据持久性 | 原 MySQL 使用 tmpfs，不能假定数据库仍存在；不重启该容器 |
| 运行镜像 | 测试使用现有 `couplejudge-backend:local` 并只读挂载当前 app；镜像本体没有重建，不能认为镜像已含修复 |

未提交的文件：

```text
M backend/app/api/outcome_revisions.py
M backend/app/api/outcomes.py
M backend/tests/test_http_idor.py
```

当前 diff 总计：3 files changed，278 insertions(+)，7 deletions(-)。`git diff --check` 已通过；LF/CRLF 提示是 Git 换行转换提示，不是测试失败。

不要把上次“工作区干净、已推送”沿用到当前状态。当前修复和新测试都还在工作区，没有提交。

## 2. 今天做了什么

### 2.1 权限盘点

读取 API 注册、认证依赖、路由、部分服务及现有测试，生成首版操作矩阵：25 个 `/api/v1` 操作加 GET `/health`，共 26 个操作、22 个路径。登录和 health 为公开入口，其余 24 个声明认证依赖。框架文档端点不算在上述数量中。

矩阵区分本人、伴侣、第三方、未登录者，列出共享数据、私人反馈、操作副作用及状态限制。已有 `test_http_idor.py` 和 `test_logout_revocation.py` 保留真实 Bearer 身份解析，只替换数据库，不能与直接 override actor 的测试混为一谈。

完整服务层审查仍未完成。后续补读了 `decision_constraints` 和 `outcome_revisions` 的 schema/服务；邀请码绑定、提案、推荐、爱情银行服务仍需按风险进一步核对，不宣称全接口审计完成。

### 2.2 旧评分隐私泄露：复现与修复

复现路径：A 通过 POST `/api/v1/decisions/{case_id}/outcome` 提交旧字段：

```text
satisfaction_score = 5
would_repeat = yes
resolved = true
```

原代码下 A 和 B GET 同一 `/outcome` 均得到上述值。输出 `PRIVACY_LEAK_REPRODUCED`。隔离 fixture 已清理；脚本退出 1 是主动报告发现问题，不是 Docker 故障。

原因：OutcomeInput 接收旧评分并存到 Decision；`api/outcomes.py::_result` 原来不知道当前读取者，把旧评分直接返回给双方。新 `/outcome/reviews` 的 my_feedback 虽按 actor 过滤，但不能保护旧读取路径。

已实施的兼容性修复：

- `_result(decision, db, *, actor)` 必须显式传入认证 actor。
- actor 等于 outcome_reported_by 时返回旧 satisfaction_score/would_repeat/resolved；其他读取者这三个字段均为 null。
- 字段名及 schema 保留，共享结果等字段保持原语义。
- 更新 POST outcome、GET outcome、POST outcome/revision 三个调用点。
- 不迁移、不删除历史评分；不将旧字段自动并入新 my_feedback。

### 2.3 新增三项隐私回归

在 `backend/tests/test_http_idor.py` 中添加：

1. `test_legacy_outcome_feedback_visible_only_to_reporter`：A/B 对称上报；本人评分保持，伴侣为 null；其他字段和键集一致；第三方 404、匿名 401；GET 后 Decision 全字段不变。
2. `test_legacy_outcome_and_personal_review_feedback_stay_separate`：新私人反馈与旧评分并存，各人的 my_feedback 正确；旧评分不向伴侣泄露且原数据保留。
3. `test_revision_response_clears_legacy_feedback_without_losing_history`：非上报人修订被拒绝；原上报人修订成功、V2 当前评分为空，旧评分保留在 OutcomeRevision 历史。

先在未修复业务代码上跑新增 3 项：两个泄露相关方法失败（A/B subtests 加并存场景共报告 failures=3），修订兼容方法通过。修复后跑当时完整模块：**Ran 10 tests in 0.627s，OK，退出码 0**。

### 2.4 非 ASCII token 疑点：未复现 500

静态盘点发现 `str.isalnum()` 与后续 ASCII encode 的输入范围可能不一致。用 TestClient 原始 header bytes 发送 Bearer 加 43 个 0xe9 字节，实际返回 **401，登录凭证无效**，输出 `INVALID_TOKEN_REJECTED_OK` 和 `ISOLATED_FIXTURE_CLEANED`。

这个样例通过，因此没有修改认证代码。没有观察依赖实际收到的解码字符串，不能据此断言所有 Unicode 凭证已覆盖，也不能把该静态疑点写成已确认 HTTP 漏洞。

### 2.5 会话过期/撤销：只补读写缺口

只读检查现有微信认证和 logout 测试后，没有重复运行它们。新增：

- `test_expired_session_cannot_read_or_submit_outcome`
- `test_revoked_session_cannot_read_or_submit_outcome`

每项先证明会话能读取；将虚构会话设为过期或撤销后，GET 决策、POST 合法结果均为 401，带 `WWW-Authenticate: Bearer`，且错误体不含测试标题。每次拒绝前后比较全部模型表的内容快照，确认零修改。只恢复测试会话后，同一 GET 为 200、同一 POST 为 201，排除无效输入掩盖权限问题。

仅运行新增两项：**Ran 2 tests in 0.164s，OK**。这是测试 fixture 的恢复，不是生产会话重新激活功能。

### 2.6 跨情侣条件和修订写入

新增：

- `test_constraints_real_bearer_blocks_foreign_couple_and_preserves_sides`：A/B 可分别提交条件；另一对 C/D 的 GET/PATCH 均 404，全表快照不变；A 修改不覆盖 B，返回的 side/submitted_by 正确。
- `test_revision_real_bearer_blocks_foreign_couple_without_mutations`：A 正常上报、B 通过 HTTP 提出异议；同一合法修订请求 C/D 为 404、B 为 409，无数据修改；A 为 200、历史归属于 A；旧版本重放 409 且不改数据。

仅运行新增两项：**Ran 2 tests in 0.237s，OK**。

## 3. 隔离方式及结果边界

- 临时容器使用 `--rm --network none --read-only`、Python `-B`；执行的新回归明确设置空 COUPLEJUDGE_DATABASE_URL。
- 只读挂载当前工作区 `backend/app` 和单个测试文件，不挂载 backend/instance、.env 或真实数据库。
- 每项使用虚构用户、哈希 Bearer token、独立 SQLite 内存库；只替换业务 DB 和认证 session factory，不绕过 get_current_user_id。
- 不访问 MySQL，不重启 tmpfs 容器，不发真实微信网络请求；fixture 清理内存库和依赖替换。
- Starlette 弃用警告没有阻断运行，未因此升级依赖。
- 本轮没有运行全套回归，也没有把新增后的 14 项一起运行。历史 223/223 仍是 2026-10-28，不可更新成今天的全量通过。
- 本轮测试证据针对挂载后的源码，不是旧 Docker 镜像已更新的证据。

## 4. 下一步优先顺序

### A. 先核对现场和未提交改动

下一次可以给一组只读命令：

```powershell
git -C 'E:\Code\Unity Hub\Code\CoupleJudge' status --short --branch --untracked-files=all
git -C 'E:\Code\Unity Hub\Code\CoupleJudge' log -1 --format='%h %s'
git -C 'E:\Code\Unity Hub\Code\CoupleJudge' diff --check
docker ps -a --filter 'name=btwn-mysql-test' --format 'table {{.Names}}\t{{.Status}}'
```

识别这三个文件是本次合法未提交工作，不覆盖或回滚。不自动 commit/push/merge，不开启或重启原 MySQL。

### B. 优先完成邀请码权限边界的只读核对

下一组尚需审查的是 `app/services/couple_linking.py`、`app/api/couples.py`、`schemas/couples.py` 和 `tests/test_couple_linking.py`，确认既有用例是否直接调用服务、是否保留真实认证。

如有缺口，补真实 Bearer 下的邀请码撤销所有权和非法接受场景：本人合法操作作为对照；他人不得撤销；自邀、已绑定者、过期/撤销/已使用码的规则按实际服务核对，拒绝请求后无修改。特别注意“持邀请码的未绑定第三方”可能就是合法接受者，不能一律要求 404。用 mock/虚构环境，不访问微信或真实用户。

### C. 完成权限矩阵覆盖与产品决定

- 根据矩阵补身份伪造、缺失用户会话及未覆盖写入请求，先核对现有测试，避免重复。
- paused/unlinked 后历史访问规则仍待产品决定：部分 GET 只查成员而不查 active，列表与写入限制 active；不能未明确规则就统一封禁或放开。
- “独立表达”是否要求盲填仍待明确。已读条件 schema 明确条件可被双方读取；不要擅自改为私密。提案在什么阶段可见仍需产品核对。
- 审计归档不可公开读取、个人反馈仅本人可见的要求，需要跨返回路径核验，不只看 /reviews。
- 全部 24 个受保护操作的认证覆盖尚未完成；本轮两项失效会话测试不是全矩阵覆盖。

### D. 提交前集中验收与归档（不是自动提交授权）

当本批修改范围稳定后，可作为新增代码整合验收运行完整 `test_http_idor` 当前 14 项，核实是否相互影响；不为凑数反复重跑。更广的结果/修订测试应先检查临时库/迁移隔离，再按实际受影响范围选取，不直接执行未知全量 discover。

代码审查、相关回归通过后，更新项目内 TODOLIST 和正式交接。由用户单独决定是否提交、推送或合并；本文件及今天的证据文件目前仍在仓库外。需要重建镜像时另列步骤，不能直接部署旧镜像并声称已有修复。

## 5. 仍不在本轮完成范围

- 账户注销、解绑、个人/共同数据导出删除、保留期限、备份副本处理尚未设计落实；先做数据归属决定，不执行删除。
- 正式 MySQL Alembic 迁移及 SQLite 历史 rowid 顺序保全、云端多实例/重连、持久备份与独立实例恢复、真机弱网/丢失 POST 响应和平台发布仍未完成。
- Step 6.80.61 仅部分推进，不因发现并修复一个漏洞就宣布整个阶段完成。
- 旧进度约 80%–83%、剩余约 102–175 工时仅为此前规划估算；今天没有重新估算，不按测试数量自动上调百分比。

## 6. 文件索引

以下均在本文件同目录、项目仓库之外：

- [首版 API 权限矩阵](./BTWN_Step6_80_61_API_Permission_Inventory_2026-10-31.md)
- [旧评分复现及修复验证](./BTWN_Step6_80_61_Privacy_Reproduction_2026-10-31.md)
- [非法 token HTTP 样例](./BTWN_Step6_80_61_Invalid_Token_Check_2026-10-31.md)
- [会话过期/撤销回归](./BTWN_Step6_80_61_Session_Regression_2026-10-31.md)
- [跨情侣条件/修订回归](./BTWN_Step6_80_61_Cross_Couple_Writes_2026-10-31.md)

前次项目内权威交接：`E:\Code\Unity Hub\Code\CoupleJudge\docs\CoupleJudge_BTWN_DEV_HANDOVER_2026-10-30_FINAL.md`。更早文件中“通知外键未测、只有 20/21”已过时，不应据此重复 6.80.60 的工作。

## 下次可复制开场

> 继续 BTWN Step 6.80.61。最新仓库外交接为 CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31.md。当前分支 test/mysql-constraints-integration-20261030、HEAD 3af1fa9，三个文件有未提交改动：outcomes.py、outcome_revisions.py、test_http_idor.py。旧结果评分向伴侣泄露已修复，上报人保留、伴侣三个字段 null；分批测试 10/10、2/2、2/2 通过，未跑新增后整模块 14 项或全套。原 MySQL 为 Exited，禁止重启。先只读确认现场，再核对邀请码所有权及现有测试，补真正缺口；不动真实 SQLite/Alembic 锁，不自动提交推送合并部署。停用更早的“通知外键未测”任务。
