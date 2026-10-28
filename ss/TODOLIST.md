# 之间 · BTWN — TODOLIST

> 更新：**2026-10-27 Europe/London**。当前 **Step 6.80.60**，本地修复和全套回归已完成，但 MySQL 实际兼容和云托管部署未完成。  
> **最新验收：216/216 OK（48.943 秒）**，日期 2026-10-27，发生于 User 方言类型适配最终修复之后。  
> 状态：`[x]` 已在限定测试范围内验收；`[~]` 部分完成；`[ ]` 待做；`[!]` 发布阻断。

## 0. 今日完成（不要重复实现）

- [x] V1→V2 同一上报人两个同步 HTTP 修订请求的缺陷已复现：修复前 **200+500**，失败为 `outcome_review_archives` 主键冲突 `IntegrityError`。
- [x] `backend/app/services/outcome_revisions.py` 增加数据库 CAS 抢占修订版本；修复后 **200+409**，中文错误信息正确。
- [x] 新增 `backend/tests/test_http_concurrency_revision.py`：临时文件 SQLite + 独立 Session；两个请求到达竞争点，最终 V2、1 条修订历史、2 条旧评价归档、0 条爱情银行新增。
- [x] 推荐和首次结果提交并发原有测试仍成功：各 **201+409**。
- [x] 历史列表 `decisions.py` 移除 MySQL 不支持的 `.nulls_last()`，编译确认 SQLite `rowid DESC` / MySQL `case_id DESC` 稳定排序；旧 NULL 时间保持原样。
- [x] `users` 9 个无限长字符串字段使用 SQLAlchemy `with_variant` 做 SQLite / MySQL 方言适配；避免 Alembic 旧 `VARCHAR` 定义发生类型漂移。
- [x] 验证字段兼容修复：`test_step11_migrations.py` **6/6 OK（10.798s）**；随后完整测试 **216/216 OK（48.943s）**。
- [x] `git status --short` 已确认预期 3 个修改和 1 个新增文件；**尚未证明 Commit/Push**。

## 1. 下次优先事项：Step 6.80.60 未结项

- [ ] **P0：逐行检查本地 Git diff**：`backend/app/api/decisions.py`、`backend/app/models/user.py`、`backend/app/services/outcome_revisions.py` 和 `backend/tests/test_http_concurrency_revision.py`。检查新增断言的错误码、没有敏感数据、没有偶然更改其它行为。
- [ ] **P0：为最终 `with_variant` 模型重跑完整 MySQL 8.0 DDL 静态编译（11 张表、索引）**，并检查 `role` 列的命名转义和 MySQL 约束差异。此前的 **11/11** 是在最终方言变体改动之前取得。
- [ ] **P0：审查 Alembic** 在 SQLite 旧数据与 MySQL 目标库之间的正式迁移链；不能直接 `create_all` 替代可回滚迁移方案。
- [ ] **P0：确定历史顺序保全**：旧 SQLite `created_at=NULL` 的插入顺序只由 `rowid` 知晓；导入 MySQL 应另设可靠排序键/映射；不可虚构 UTC 创建时间或用随机 UUID 当时间。
- [ ] **P0：根据已检查的本地改动制定 Git Commit**；用户确认后本机 Commit，再单独确认 Push。收工包内的文本只是建议，没有执行 Git 操作。

## 2. 生产数据库与部署（正式发布前）

- [!] **MySQL 8.0 实测**：独立测试库真正建表/迁移、读写、索引、外键和检查约束；本地临时 SQLite 的 CAS 成功**不能替代 InnoDB 测试**。
- [!] **生产事务/并发**：多连接和多进程重复推荐、首次结果及修订；校验锁等待、死锁、异常转 HTTP 409/重试、安全回滚。
- [!] **MySQL Serverless 休眠/恢复**：验证冷启动延迟、连接重试上限、HTTP 行为及只读降级；不盲目无限重试写请求。
- [!] **备份/恢复**：对 MySQL 建立真正的外部恢复能力并进行恢复演练；Serverless 数据库是否自动备份需按实际配置验证。
- [!] **Docker/云托管**：制作独立 FastAPI Dockerfile、`.dockerignore`、安装兼容 MySQL 驱动、健康检查、配置密钥、控制资源成本；生产禁止使用容器本地 SQLite。
- [!] **网络与微信**：明确选择合法 HTTPS 请求域名还是容器调用路径；生产环境鉴权、限制日志泄露、请求限流、错误监控和回滚方案。
- [!] **微信小程序备案**：名称/头像/简介与工具→备忘录主类目已通过；**备案未完成**，有效中国身份证照片需备齐；未审核批准前不宣称可公开上线。

## 3. 安全、隐私与真实体验验收

- [~] GET 离线失败、恢复后读取旧记录已用开发工具验收；**POST 实际已提交但响应丢失**尚未进行真机端到端测试。
- [~] 旧 Android/iPhone 双账号已验收 V1→V2、1/2→2/2、爱情银行不重复累计；云端生产还要复测。
- [ ] 注销/解绑、数据访问和归属、导出/删除、私密反馈不可交叉读取、隐私政策与微信隐私相关声明。
- [ ] 邀请轮询、重复弹窗、会话过期/多端撤销；安全关键词误判或漏判时的产品提示与升级策略。
- [ ] 结构化预算/时长/条件撤回、极端字符长度、分页大量历史、移动端不同机型与无障碍体验。
- [ ] 出体验版后再次双端完整验收，再按微信正式审核流程发布。

## 4. 已完成的备份/微信主体准备（截至前次记录）

- [x] 2026-10-26：仓库外 SQLite backup API 备份、仓库外隔离恢复、`integrity_check` / 外键/表行数检查通过；**不触碰原库**。
- [x] 2026-10-26：只读生产前预检，发现并记录若干评审事项；保存生产候选架构研究文档；未创建生产环境。
- [x] 微信小程序名「之间 BTWN」、头像、简介和主类目已审批通过；AppID 与本地配置比对。
- [~] 微信云托管自定义部署页面已检查后取消；无生产资源；备案材料等待有效身份证照片。

## 5. 未来版本功能（V1.0 范围以外）

- [ ] 免费基础版 + Plus（月/年付） + 明确权益范围的永久买断；一人订阅双方共享属于方案，未实施支付。
- [ ] 可选择退出的猫咪法庭、趣味破局挑战（不作强制事实仲裁、不羞辱）。
- [ ] 情侣空间、纪念日、打卡、私密照片墙、回忆时间线与导出。
- [ ] 未来功能必须先通过双方数据归属/隐私及付费权益设计，不抢占 V1.0 生产上线工作。

## 6. Git 安全与下次开始时的快捷指令

**最近一次确认的 Git 状态（尚未 Commit / Push）：**

```text
 M backend/app/api/decisions.py
 M backend/app/models/user.py
 M backend/app/services/outcome_revisions.py
?? backend/tests/test_http_concurrency_revision.py
```

**下次首先运行的命令为只读核查，不自动提交：**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
git status --short
git diff --stat
git diff -- backend/app/api/decisions.py backend/app/models/user.py backend/app/services/outcome_revisions.py
```

交付文档可能另增加未跟踪文件。**不要从旧 GitHub 远程覆盖当前本机代码，也不要运行 `git reset --hard`。** 不提交 `.env`、AppSecret、Token、SQLite、备份、`.venv`、日志或 `frontend/dist`。

## 7. 下次对话直接复制的开场白

> 继续「之间 · BTWN」，Slogan「让理解比输赢更重要」，本机 `E:\Code\Unity Hub\Code\CoupleJudge`，私有仓库 `ccczzzh/CoupleJudge`。2026-10-27 当前工作流 **Step 6.80.60**，本地修复验收完成：修订 V1→V2 CAS（并发 HTTP 200+409、中文提示正常）；推荐和首次结果并发各 201+409；`decisions.py` 移除 MySQL 不兼容排序语法；`user.py` 用 `with_variant` 在不改变旧 SQLite `VARCHAR` 的前提下适配 MySQL 字段。**最新完整后端回归 216/216 OK，48.943s**。本机尚未 Commit/Push（最近一次 `git status` 3M+1??）。2026-10-26 的 SQLite 备份/隔离恢复已完成；微信主体资料审批通过，但备案缺有效身份证照片；微信云托管资源未创建。下一步只做 Git diff 只读审查，再对最终 User 模型重跑 MySQL 11 张表 DDL 静态编译。请一次仅给一个小步骤，不动真实 SQLite，不用远程旧文件覆盖本地，未授权不要 Commit/Push，也不要提前进入 Step 6.80.61。
