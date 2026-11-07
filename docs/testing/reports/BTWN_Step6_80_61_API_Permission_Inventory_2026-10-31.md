# BTWN Step 6.80.61 — API 权限盘点与验收矩阵（首版）

日期：2026-10-31（Europe/London）。用户已批准进入 6.80.61。本文为只读源码盘点，不是本轮测试通过报告。存放于项目仓库之外；没有改业务代码、运行测试、启动数据库或提交 Git。

## 基线与读取范围

- 分支：test/mysql-constraints-integration-20261030；本轮开始核对的 HEAD 为 3af1fa9（最终交接文档提交），不是旧交接中的 9aa1feb。
- 工作区查询干净，与本地远程跟踪引用同步；未联网 fetch/ls-remote。
- Docker 上一次只读观察：btwn-mysql-test 为 Exited (0)，约 13 小时前退出。没有启动、重启或修改容器；tmpfs 数据不能假定保留。
- 已读最新最终交接、main.py、dependencies.py、API 路由；完整读取了 outcome_reviews/decision_outcomes 服务和 outcomes/decisions schemas，及 test_http_idor.py、test_logout_revocation.py。
- 其他测试主要核对了文件/方法索引，不将测试名称等同于完整审查或本轮通过。
- 最后一组补充服务层读取未获执行许可，因此 couple_linking、decision_proposals、decision_constraints、decision_recommendations、love_bank 的完整服务层逻辑仍待进一步核对。表中标为待核验的要求不能当作源码已证实。
- 不重复 6.80.60 的 43/43 约束、5/5 unittest、Uvicorn PORT/401/503 smoke 等既有验收。

## 计数与通用规则

静态路由声明共 **26 个方法+路径操作，22 个不同路径**：25 个 /api/v1 操作加 GET /health。四个路径同时支持读和写：/decisions、/constraints、/recommendation、/outcome。不是只用路径数当接口操作数。

登录和 health 两个操作不要求应用 Bearer；其余 24 个声明了 get_current_user_id。框架自动文档 /docs、/redoc、/openapi.json 不计入这 26 个业务/健康操作；部署时是否开放文档另列决策。

身份依赖检查 Bearer 格式、43 字符长度、哈希后的 AuthSession、revoked_at、expires_at 和 User 存在性。合法的业务请求中缺失/失效会话预期 401；数据库不可用、请求体不合法等场景要分别制定预期，不能声称所有失败均先返回 401。

以下本人/伴侣指目标决策关联情侣的两位成员；第三方为另一对情侣中的有效登录用户。角色并不等同于决策创建人、结果上报人或邀请人，写操作需要进一步区分。

## 完整操作矩阵

除 health 外，路径均以前缀 /api/v1 开始。成功码为路由声明或通常返回路径的静态预期，不是本轮实测。

| # | 方法与路径 | 本人/伴侣可见或可操作范围 | 第三方/未登录 | 副作用与核验点 |
|---|---|---|---|---|
| 1 | POST /auth/wechat/login | 通过微信 code 交换确定身份，不能由客户端指定 user_id/openid | 公共登录入口，不适用情侣第三方限制 | 创建/更新用户、签发本人会话；交换服务 mock，不能触发真实微信网络 |
| 2 | POST /auth/logout | 当前会话 204，另一会话不应被连带撤销 | 各人只能撤销自身当前会话；无效会话 401 | 只更新当前 token_hash+actor 对应记录 |
| 3 | POST /couples/invites | actor 发起自己的邀请码，201 | 有效第三方可创建自己的邀请码；未登录 401 | 邀请轮换/已绑定拒绝等服务规则待全文核验 |
| 4 | POST /couples/invites/accept | 合法持码人申请绑定，200 | 未绑定第三方可能是合法受邀者，不能笼统要求 404；未登录 401 | 自邀、已绑定、过期、已使用条件及原子性需服务核验 |
| 5 | POST /couples/invites/revoke | 邀请人撤销自己的码，204 | 非所有人服务 PermissionError 映射 403；非法码 ValueError 映射 400；未登录 401 | 拒绝时码及关系不变；确认错误信息泄露边界 |
| 6 | GET /couples/me | 只返回 actor 所在活跃情侣，200；无关系 404 | 第三方只能看到自己的关系；未登录 401 | 无写入 |
| 7 | POST /decisions | 两位成员可在自己的活跃关系创建决策，201 | 偷用其他 couple_id 为 404；未登录 401 | created_by 使用 actor；非活跃关系 409；初始邀请 pending |
| 8 | GET /decisions | 仅自己活跃关系的列表，200；只返回提交标志而非提案正文 | 第三方得到自己的列表而非目标记录；未登录 401 | 分页与隔离、无写入 |
| 9 | GET /decisions/{case_id} | 两位成员可读双方提案正文及共享字段 | 非成员/不存在 404；未登录 401 | 成员检查未要求 active；历史可见性需要产品决策 |
| 10 | PATCH /decisions/{case_id}/proposal | 声明为只能改自己的 A/B 提案，200 | 路由先拒绝非成员 404；未登录 401 | 服务层 ownership/状态规则待全文核验；输入无 actor 字段 |
| 11 | GET /decisions/invitations/pending | 活跃关系、非创建人、pending 的邀请列表 | 第三方得到自己的列表；未登录 401 | 当前返回 DecisionResult 含提案字段，核对盲提案规则 |
| 12 | POST /decisions/{case_id}/invitation/respond | 仅受邀成员可回应，200；创建人 403 | 非成员 404；未登录 401 | active、pending、created 检查；CAS；重复/失活 409 |
| 13 | GET /decisions/{case_id}/constraints | 双方可见条件，200；editable 随邀请/决策状态计算 | LookupError→404、ValueError→409；具体成员逻辑待服务核验；未登录 401 | 无写入；条件是否也应先盲填需产品核对 |
| 14 | PATCH /decisions/{case_id}/constraints | 应仅写 actor 对应侧，200 | 路由映射 404/403/409；未登录 401 | 提交人/side 来源和状态冻结待服务核验 |
| 15 | POST /decisions/{case_id}/recommendation | 符合条件的成员生成一次，201 | 路由 LookupError→404、ValueError→409；未登录 401 | payload 限 None；服务权限与持久化规则待全文核验 |
| 16 | GET /decisions/{case_id}/recommendation | 读取已保存建议；未生成 404 | 服务错误映射 404/409；未登录 401 | 返回建议和规则信息，不应读请求重新随机 |
| 17 | POST /decisions/{case_id}/outcome | 双方可上报一次，201；active、邀请及提案等前提 | 非成员 404；无会话 401；业务冲突 409 | CAS 写入结果及旧评分字段，不能把上报当共同确认 |
| 18 | GET /decisions/{case_id}/outcome | 双方可读取已上报结果，200 | 非成员/未上报 404；无会话 401 | 当前旧评分字段未按读取者过滤；列为优先风险 |
| 19 | GET /decisions/{case_id}/outcome/reviews | 双方读取自己的 my_feedback 和共同确认汇总，200 | 非成员/未上报 404；无会话 401 | summary 按 actor 选私人记录；GET 未限制 active |
| 20 | POST /decisions/{case_id}/outcome/confirmation | 只写 actor 的确认，201 | 非成员 404；无会话 401；失活/重复等 409 | 双方确认可触发 Love Bank；拒绝请求不得留下记录 |
| 21 | POST /decisions/{case_id}/outcome/feedback | 只写 actor 的私人反馈，201 | 非成员 404；无会话 401；重复/失活 409 | 私人反馈写 OutcomeReview，不写对方记录 |
| 22 | POST /decisions/{case_id}/outcome/revision | 原上报人在异议后按 expected_revision 修订，200 | 路由映射非成员 404、业务条件不符 409；无会话 401 | 版本/历史/归档/确认重置；完整服务在本轮未重读；既有实现和专项测试证据需对应 |
| 23 | GET /couples/{couple_id}/love-bank | 应仅关系成员可读，200 | 路由映射 404/409；无会话 401 | 既有 HTTP IDOR 测试涵盖第三方；服务全文待核验 |
| 24 | GET /couples/{couple_id}/love-bank/history | 应仅关系成员可读历史，200 | 同上 | 不得泄露私人评分；第三方已有测试源码 |
| 25 | GET /couples/{couple_id}/love-bank/insights | 应仅关系成员可读汇总，200 | 同上 | days/include_message 输入；聚合隐私和非活跃规则待核验 |
| 26 | GET /health | 公共固定状态，200 | 允许 | 不访问数据库；不证明数据库健康 |

当前注册路由未见审计归档直接读取、注销、解绑、数据导出或删除 API。此结论限已注册的路由清单，不代表所有其他代码均无类似功能。

## 既有测试：证据等级与缺口

### 已全文读取，未运行

- test_http_idor.py：使用两对虚构情侣 A/B、C/D 和真实哈希 Bearer 验证，只替换 DB wiring；覆盖共享记录读取、第三方读写拒绝、列表隔离、偷用 couple_id、reviews 私密反馈返回键集；匿名检查只选了三个 GET。
- 其第三方写入列表包含 proposal、outcome、recommendation、invitation/respond、confirmation、feedback；没有在该文件中覆盖 revision 和 constraints 写入，不代表其他文件一定没有覆盖。
- 其私人评分检查只针对 /outcome/reviews，不覆盖 /outcome 中旧评分字段。测试种子未填 Decision 的旧评分字段，不能据此排除旧字段泄露。
- test_logout_revocation.py：只替换 DB，保留真实认证；撤销后 401、同用户另一个 token 仍有效、重复 logout 401。

### 只看到测试方法索引，需进一步核对实现

- test_step22_9_7_wechat_auth.py：过期 token、伪造身份字段、微信交换失败等。
- test_step13_outcome_reviews.py、test_step14_revisions.py：私密反馈、外人拒绝、原上报人修订限制、失活关系。
- test_step18_constraints.py、test_step22_8_invitations.py：本人侧归属、外人拒绝、邀请接收人和状态。
- test_couple_linking.py、test_step15_love_bank.py、test_step16_love_bank_insights.py：邀请码所有权及 Love Bank 隐私/失活规则。

不能仅看测试名就认定它经过真实 Bearer 链路；后续必须区分“override actor 的业务测试”和“保留认证的 HTTP 测试”。

## 优先发现与待决策项

### P1 — 旧结果评分返回路径与私人反馈原则冲突（静态发现，待隔离复现）

证据链：

1. schemas/outcomes.py 的 OutcomeInput 接受 satisfaction_score、would_repeat、resolved。
2. services/decision_outcomes.py 的 report_outcome 将其写入共享 Decision 行。
3. api/outcomes.py 的 _result(decision, db) 无 actor 参数，直接把三字段放进 OutcomeResult。
4. GET /outcome 对同一情侣的两位成员均允许，因此非上报人可走同一序列化路径。
5. api/outcome_revisions.py 也复用 _result；现有修订代码会清空旧评分，但不能据此认为原始结果读取已安全。

所需新增复现：虚构 A 用旧 OutcomeInput 上报带评分的合法结果，B GET /outcome；断言 B 不得获得 A 的原始评分，同时检查 A 和双方共享结果兼容性。新 /feedback 私人字段与旧字段应分别测试，避免一条安全路径掩盖另一条。

先给复现证据和修复方案；不自动决定删字段、迁移旧数据或改变客户端契约。

### P2 — Bearer 字符校验与 ASCII 哈希编码不一致（静态发现，待复现）

后续 HTTP 样例结果：用户执行原始 header bytes 中 43 个 0xe9 字节的 TestClient 请求，实际得到 401“登录凭证无效”，未复现 500。该样例通过；依赖实际收到的解码字符串未观测，不能推广为全部 Unicode 场景通过。详见同目录 BTWN_Step6_80_61_Invalid_Token_Check_2026-10-31.md。

dependencies.py 使用 str.isalnum() 接受字符，后续 token.encode('ascii')。isalnum 可接受非 ASCII 字母/数字；43 字符的这类 token 可能通过前置校验而在编码时异常。真实 HTTP 客户端/服务器对 Header 字符有限制，不能未经运行就宣称远程可触发 500。

先用纯函数隔离用例确认，再决定用可传输的原始 Header 字节测试 HTTP 层。预期非法 token 为 401；不应进入真实数据库或泄露堆栈。

### 产品决策 — 非活跃关系的历史读取不一致

GET 决策详情、结果和评价摘要只核对成员而不检查 active；列表及 pending 邀请限定 active，写入也有 active 限制。不能直接将历史仍可读定性为漏洞：先定义 paused/unlinked 后本人、前伴侣分别能看哪些共同记录和私人反馈。此决定关联解绑/注销/导出设计。

### 产品决策 — 独立填写是否意味着提交前不可见

DecisionResult 和 ProposalResult 返回双方 option/reason，pending 列表也复用 DecisionResult；条件 GET 返回双方条件。现有“独立表达”不自动等于“盲填”。需要明确何时可见，不擅自更改 API 行为。

## 建议的下一批隔离验收

1. 优先复现旧评分返回路径；使用新建内存 SQLite、虚构两对用户及哈希 token，不覆盖认证本人解析，只替换业务 DB 与认证工厂。
2. 保留合法请求体作为对照，避免 422 掩盖访问控制问题。核对所有拒绝请求的返回体及 DB 前后状态。
3. 参数化覆盖 24 个受保护操作的匿名/过期/撤销 token；公开登录单独 mock 微信交换，不访问真实网络。
4. 逐项补上现有覆盖缺口，如 revision/constraints 真实 Bearer 下的第三方请求、邀请码撤销所有权、已删除用户会话。
5. 对 paused/unlinked/盲提案先完成产品决定，再写验收，不将未定策略写成强制拒绝。

这一批新增针对权限风险的测试不是重复 6.80.60 的约束或 Uvicorn smoke。所有测试方案需先审查隔离，运行应明确限定模块，禁止直接 unittest discover 触发未知数据库测试。

## 账户生命周期风险清单（本轮只设计，不执行删除）

| 问题 | 必须明确的决定 |
|---|---|
| 退出登录 | 当前 token 还是全会话？现有实现只撤销当前 token |
| 暂停/解绑 | 是否需双方确认、撤销所有会话、何时停止写入、历史读取边界 |
| 注销 | 共享记录如何保留/匿名化；不能删除另一方个人反馈或必要历史 |
| 数据导出 | 本人私人反馈与共同记录的范围；不得导出伴侣原始私人评分 |
| 数据删除 | 关联顺序、保留期限、延迟删除/恢复窗口、审计和备份副本处理 |
| 重绑定 | 新伴侣不能访问旧关系内容；旧伙伴访问应有明确规则 |
| 微信隐私配置 | 与实际采集字段及用途一致，实施前再核对当前平台要求 |

## 本轮完成状态

已交付 26 操作的首版矩阵、现有测试证据分级、两项待复现静态风险及生命周期决策清单。服务层深挖未全部完成；没有新测试结果，不宣称权限验收通过或 Step 6.80.61 完成。

下一步优先准备旧评分泄露路径的隔离复现及兼容性修复选项。涉及权限语义变更先确认；保留真实 SQLite、Alembic 锁、原 MySQL 容器，不提交/推送/合并/部署。
