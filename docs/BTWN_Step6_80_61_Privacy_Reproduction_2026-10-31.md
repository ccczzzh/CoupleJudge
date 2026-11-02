# Step 6.80.61 — 旧结果评分泄露复现

日期：2026-10-31，Europe/London。结果依据用户贴回的隔离命令输出。

## 已复现的问题

当前仓库 app 源码只读挂载到后端镜像；复用 test_http_idor.py 的虚构用户与内存 SQLite fixture，不运行其原有测试方法。不连接 MySQL、不挂载真实 SQLite、不调用真实微信网络。

1. A POST /api/v1/decisions/{case_id}/outcome，提交 final_choice=option_a 及 satisfaction_score=5、would_repeat=yes、resolved=True。
2. 上报返回 HTTP 201。
3. A GET /outcome 读取到上述三个字段。
4. B GET 同一结果也读取到 5、yes、True。
5. 输出 Exposed fields: ['satisfaction_score', 'would_repeat', 'resolved'] 和 PRIVACY_LEAK_REPRODUCED。
6. finally 调用 fixture.tearDown()，输出 ISOLATED_FIXTURE_CLEANED。

脚本发现泄露后主动 SystemExit(1)；Docker 的通用错误提示不是额外故障证据。Starlette 弃用警告未阻断复现。未修复代码，未重跑全套测试。

## 原因与范围

旧 OutcomeInput 接受个人评分并写到 Decision；api/outcomes.py 的 _result 不接受读取者 actor，向同一关系的双方返回旧字段。新 /outcome/reviews 按 actor 返回 my_feedback 的逻辑不能保护这条旧路径。

本次仅证明所列本人上报、伴侣读取场景；不声称已确认生产真实用户泄露或其他字段/接口均安全。

## 已实施的具体修复方案（用户随后要求下一步）

- 保留 OutcomeResult 的字段名和可空类型，不改表、不迁移或删除历史评分。
- _result 显式接收当前认证 actor；只有 actor 等于 outcome_reported_by 时返回旧 satisfaction_score、would_repeat、resolved，否则三个字段统一返回 null。
- 检查并更新 GET/POST outcome 及 POST outcome/revision 的所有 _result 调用点，禁止省略 actor 后默认暴露。
- 共享结果、方案、完成时间、上报人和共同确认状态保持原语义；新 /outcome/reviews 的 my_feedback 不与旧字段自动合并。
- 新增保留真实 Bearer 验证的隔离回归：A/B 对称上报；本人保留旧字段，伴侣只能得到 null；对方自己有不同私人反馈时也不读错人；第三方仍 404；数据库原始值保留，GET 不写库；修订返回路径与旧评分清空行为保持兼容。
- 改变的是伴侣可见的返回值，属于权限语义修复；用户随后要求继续下一步，按此方案实施。不解除 Alembic 锁、不启动原 tmpfs 容器、不提交/推送/合并/部署。

## 实施及回归结果

- 修改 backend/app/api/outcomes.py：_result 必须显式接收 keyword-only actor；仅 actor == outcome_reported_by 时返回旧评分，否则三个字段为 null。GET/POST outcome 调用均传入认证 actor。
- 修改 backend/app/api/outcome_revisions.py：修订返回路径也显式传入认证 actor。
- 在 backend/tests/test_http_idor.py 增加三个测试方法，复用真实哈希 Bearer 身份验证及隔离内存 SQLite。
- 修复前运行新增 3 个测试：A/B 对称读取场景各失败、旧/新反馈并存场景失败，修订兼容测试通过；unittest 报 FAILED (failures=3)。这证明新用例能捕获已知缺陷。
- 修复后运行整个 test_http_idor 模块：Ran 10 tests in 0.627s，OK，退出码 0。其中包括新 3 项和既有 7 项；没有运行全套或重复约束/HTTP smoke。
- 新测试验证字段名保留、共享字段一致、本人旧评分保留、伴侣三个字段为空、私人反馈仍按本人返回、第三方 404、匿名 401、GET 不修改 Decision 行、修订后旧评分清空但保留在修订历史。
- 测试使用 --network none、--read-only、-B，显式清空 COUPLEJUDGE_DATABASE_URL，只读挂载当前 app 及 test_http_idor.py；不挂载真实 SQLite，不使用 MySQL。
- 未重建 couplejudge-backend:local 镜像；通过的是只读挂载当前工作区源码的测试，不能声称旧镜像已包含修复。
- git diff --check 通过；三个文件未提交。Starlette 弃用警告未阻断测试。
