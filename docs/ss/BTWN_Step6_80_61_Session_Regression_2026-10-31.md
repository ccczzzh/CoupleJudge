# BTWN Step 6.80.61 — 失效会话读写隔离回归

日期：2026-10-31（Europe/London）。

## 现有覆盖与新增范围

已只读核对 test_step22_9_7_wechat_auth.py 和 test_logout_revocation.py：两者均保留实际 Bearer 认证，分别使用隔离临时 SQLite 和内存 SQLite。既有过期测试检查 GET /couples/me；撤销测试检查 GET /decisions、单会话撤销及重复 logout。没有为本次盘点重复运行这些测试。

在 backend/tests/test_http_idor.py 新增两项方法：

- test_expired_session_cannot_read_or_submit_outcome
- test_revoked_session_cannot_read_or_submit_outcome

每项使用独立内存数据库和虚构用户。先确认有效会话能读取决策，再将同一会话设为过期或已撤销，分别请求 GET /decisions/{case_id} 与 POST /decisions/{case_id}/outcome。

## 验收断言

- 两类失效状态的两个请求均返回 401，带 WWW-Authenticate: Bearer，错误体不包含测试决策标题。
- 每个拒绝请求前后对所有模型表做内容快照比较，确保没有数据库修改。
- 只恢复测试会话的原始时间/撤销字段后，同一读取返回 200，同一结果上报返回 201，确认请求本身有效且状态允许写入。
- 保留真实 get_current_user_id，只替换数据库连接。恢复会话仅是虚构 fixture 的测试操作，不是生产重新激活流程。

## 实际执行

断网、只读 Docker 临时容器；显式空 COUPLEJUDGE_DATABASE_URL；只读挂载当前 app 和该测试文件；Python -B；未挂载真实 SQLite，未访问 MySQL。

本轮只运行新增两项：Ran 2 tests in 0.164s，OK，退出码 0。Starlette 弃用警告未阻断。git diff --check 通过。

此前旧评分修复后的 10/10 是上一次运行；本轮新增 2/2 通过，不能表述为本轮执行了整模块 12/12 或全套回归。

## 状态与限制

- 本项没有修改认证实现，仅补测试。此前两个 API 隐私修复文件仍保留未提交；当前新增测试也未提交。
- 不覆盖所有 24 个受保护操作、并发撤销、正在执行的请求、失效时间精确边界或已删除用户。
- 下一批优先依据权限矩阵补缺口，不重复已有用例。保留 SQLite、Alembic 锁及原 MySQL 容器，不提交/推送/合并/部署。
