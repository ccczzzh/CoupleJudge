# BTWN Step 6.80.61 — 条件与修订的真实 Bearer 越权回归

日期：2026-10-31（Europe/London）。

## 静态核对

完整读取 decision_constraints 和 outcome_revisions 的 schema、服务实现。条件提交使用 actor 与关系成员推导 side；请求不接受客户端身份/side。结果修订检查成员、活跃关系、原上报人、expected_revision 及另一方异议。

## 新增测试与实际结果

在 backend/tests/test_http_idor.py 新增两个测试方法，继续使用真实 Bearer 验证和内存 SQLite fixture。

1. test_constraints_real_bearer_blocks_foreign_couple_and_preserves_sides
   - A/B 用合法金额和币种分别提交自己的条件，均 200，返回身份和侧正确。
   - 另一情侣的 C/D 分别 GET 和 PATCH，均 404；返回体不含目标 case_id；每次拒绝后全模型表内容快照不变。
   - A 更新自己的条件，B 的条件不变；双方 GET 都能看到符合设计的共享条件和正确提交人。
2. test_revision_real_bearer_blocks_foreign_couple_without_mutations
   - 通过真实 HTTP 创建带旧评分的 A 上报结果，B 以 HTTP 提出异议。
   - 合法格式的同一修订请求，C/D 为 404，非上报人 B 为 409；每次拒绝后全模型表内容不变。
   - A 的同一请求为 200，版本为 2，历史记录 revised_by 为 A。
   - 重复旧版本修订返回 409，所有模型表内容不变。

实际运行：Ran 2 tests in 0.237s，OK，退出码 0。git diff --check 通过；Starlette 弃用警告未阻断。

## 隔离与限制

仅运行新增两项。断网、只读的临时 Docker 容器，只读挂载当前 app 与测试文件，显式空 COUPLEJUDGE_DATABASE_URL，Python -B。不访问或重启原 MySQL，不挂载真实 SQLite，不发真实微信请求。

本项只补测试，没有新增业务代码修改。此前两个 API 隐私修复文件和测试文件仍处于未提交状态。未执行全模块 14/14 或全套回归，不应把分批结果写成一次完整运行。

只证明所列虚构角色及状态，不证明全部接口授权、暂停/解绑历史规则或账户生命周期已验收。测试未提交、推送、合并或部署。
