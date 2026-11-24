# G01-B4.2 动态写入权限验收记录

**日期：**2026-11-22  
**项目：**CoupleJudge / 之间（Review worktree）  
**结论：**G01-B4.2 **PASS（限定于合成身份 + 内存 SQLite HTTP 测试）**；V1 **NO-GO**。

## 1. 本轮实际执行记录

用户提供的 Windows PowerShell 终端日志：

```text
G01_B42_ISOLATED_IN_MEMORY_SQLITE
G01_B42_SYNTHETIC_ACTORS_NO_REAL_AUTH
G01_B42_MATRIX=9_OPERATIONS_X_5_SCENARIOS_45_HTTP_CASES
G01_B42_ROUTE_CHECK=OPENAPI_PLUS_INVOKED_DEPENDENCIES
G01_B42_OPENAPI_PREFLIGHT_PASS=9/9
Ran 45 tests in 5.180s
OK
G01_B42_V3_PASS
REVIEW_GIT_STATUS_UNCHANGED
NO_REAL_DATABASE_NO_ALEMBIC
NO_COMMIT_NO_PUSH_NO_MERGE
```

每条路由分别执行 active / paused / unlinked / outsider / rebound 场景。V3 测试源码显示：

- 通过 FastAPI OpenAPI 文档核查目标端点，并确认每次 HTTP 请求触发了身份和数据库依赖调用，从而避免不存在路由返回 404 所导致的假阳性；
- Active 情形要求响应码符合预期且 ORM 数据状态发生变化；
- Paused 情形要求 409；Unlinked / Outsider / Rebound 要求 404，且在各场景中对所有 ORM 表的行内容快照进行前后比较，确保数据未变化；
- 每个测试使用新的 SQLite 内存数据库、合成用户身份，测试中覆盖 `get_current_user_id` 与 `get_db` 依赖。

**9 项操作：**创建决策、回应邀请、提交方案、提交结构化约束、生成建议、上报结果、提交个人确认、提交个人反馈、修订有异议结果。

## 2. 累计完成的自动化测试

| 测试组 | 结果 | 作用范围 |
|---|---:|---|
| `test_g01_permission_matrix_synthetic.py` | 21/21 PASS | 合成身份共享读取权限 |
| `test_g01_b3_auth_integration.py` | 13/13 PASS | 原有 Bearer 认证逻辑与解绑流程隔离集成；微信凭证网络交换为本地 stub |
| `test_g01_b4_file_sqlite_concurrency.py` | 6/6 PASS | 临时文件 SQLite 多连接并发、互斥、幂等、事务回滚及解绑后旧决策写入拒绝 |
| `G01_B4_2_Write_Permission_Matrix_Standalone_v3.py` | 45/45 PASS | 九条决策 HTTP 写入路由的五种情形、HTTP 状态与全 ORM 表快照比较；合成身份 |
| **累计** | **85/85 PASS** | 不代表生产环境全链路验收 |

另有九条决策写入路由经过静态代码审查，显示事务锁与当前关系写入校验。静态审查不计入 85 项自动化测试。

## 3. V1、V2 无效失败的根因及纠正

V1 与 V2 直接枚举顶层 `app.routes` 的 `APIRoute` 来判定已注册写入路由，和 Review 环境 `FastAPI 0.165.0 / Starlette 1.10.0` 的嵌套路由 `_IncludedRouter` 表示方式不兼容，导致所有 45 项在预检查阶段阻塞，未真正发出 HTTP 请求。V3 改用 OpenAPI 路由契约并验证身份/DB 依赖被调用；最终 `9/9` 预检查及 `45/45` HTTP 测试通过。

V1/V2 结果应记录为 **TEST HARNESS BLOCKED**，不得计作产品漏洞或产品测试通过。

## 4. 尚未覆盖的风险和发布阻塞项

1. **前端 Paused 状态：**`frontend/src/pages/decision-outcome/index.tsx` 与 `frontend/src/pages/decision-recommendation/index.tsx` 目前通过 `getMyCouple()` 获取身份标签，但页面可操作条件未明确绑定 Active，直接深链进入可能展示可点击写入控件。后端已在合成测试中拒绝 Paused 写入；前端仍需修复，尤其防止状态未知时允许提交。
2. **独立方案可见性：**当前决策详情响应包含双方 `option_*` 与 `reason_*`，须明确是否要求双方完整提交之前相互不可见。若要求盲提交，必须后端字段级保护；仅隐藏 UI 不够。
3. **Paused 已保存推荐读取：**目前部分前端历史显示会 GET 推荐而服务端在 Paused 返回 409，需统一历史可见性策略并避免静默吞错。
4. **真实 Bearer + 九条 HTTP 写入组合：**G01-B4.2 使用 synthetic actor，13 项原身份集成测试聚焦解绑，不足以证明这九条写入接口在真实认证与完整正式应用路由中联合运行。
5. **外部环境：**未验证真实腾讯微信、非 SQLite 数据库、多进程写入争用、真实设备端到端或上线部署。

## 5. 下一步（建议顺序）

- **G01-FE-01**：对上述两独立页面增加明确的 `active / paused / unavailable` 状态及加载完成前 fail-closed 控制；所有写入入口与处理函数都加状态校验，变更前后仅以 GET 刷新，保留 Paused 允许的历史数据只读可用性。
- 讨论并固定**独立提交方案的可见性业务规则**（若未明确，按提交前对另一方遮蔽的保守策略准备后端测试与修改）。
- 为修复后的前端增加 Active ↔ Paused 重进页面/深链/网络异常的模拟回归；然后验证真实 Bearer 与九条写入接口联合调用。
- 完成全部测试并再次检查 git diff 与审查意见后，才讨论提交与合并。不得直接改动生产 `main`、真实数据库或 Alembic。

**最终发布状态：V1 NO-GO。**
