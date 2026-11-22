# 之间 · BTWN — G01-B6B 逐接口权限与隔离集成审查

**日期**：2026-11-21  
**状态**：SOURCE REVIEW / PLAN ONLY / NO-GO  
**用户最后确认的本机检查点**：`5cacfca`，分支 `review/g01-b1-recovery-20261121`，工作区 clean。  
**本次材料**：用户上传的 `G01_B6A_Source_Inventory_20261121_224556.md`（AST 统计和源码指标）；此前上传的 `G01_R2_Review_20261121.zip` 中 G01 服务/API 草稿；B2 pending GET 补丁；以及已批准的暂停/解绑历史访问策略。**本报告没有直接读取用户 Windows 上 `5cacfca` 的所有当前文件字节，也没有运行 HTTP 或数据库测试。**

## 1. 入口盘点：哪些已经上线注册，哪些还未注册

- 现有 `app/main.py` 通过 10 个路由模块声明 25 个 API（14 个 POST/PATCH，11 个 GET）；这只是 AST 枚举，不等于线上已部署。
- 两个 G01 Draft 模块声明 5 个接口（发起 POST；读取待处理 GET；接受/拒绝 POST；取消 POST；安全退出 POST）。`main` 中 **0** 个 G01 Draft 模块注册。
- `0009.upgrade()`/`downgrade()` 仍 raise-only；普通 `migrations/env.py` 目前位于独立审查分支的 fail-closed 版本。SQLite 合成迁移验证 **不能**授权真实数据库执行。

## 2. 按真实服务调用链的静态审查

| 模块和路由 | 现有代码的权限路径 | 与已批准策略的关系 | B6B 必须验证的边界 |
|---|---|---|---|
| `POST /auth/wechat/login`, `POST /auth/logout` | 服务器会话与 Token；退出接口要求 actor、bearer | 与 G01 解绑并不等同 | 旧有效 Token、已撤销会话与另一账号不可越权；近期微信二次证明不能以 mock 充当真实验证 |
| `POST /couples/invites`、`/accept`、`/revoke` | 已加入 SQLite 写者互斥和 F02 资格/成员映射检查 | 与 G01 同锁顺序，避免解绑并发重新绑定竞态 | 解绑时接受旧邀请码、重复绑定、自邀请、与安全退出冲突 |
| `GET /couples/me` | 调用 `current_couple_for_read`；只有 `active` 才返回，`paused` 返回 404 | **产品/导航待确认**：不会泄漏旧数据，但可能使暂停历史入口无法发现当前关系 | 暂停用户仍能通过正式 UI 找到有限只读历史；不靠旧 `couple_id` 暴露资料 |
| `POST /decisions`、`PATCH /decisions/{case_id}/proposal` | `BEGIN IMMEDIATE` 后调用 `require_g01_business_write` | 目标是当前 `active` 双人、当前关系 ID 才能写 | paused/unlinked/重新绑定/陌生情侣拒绝且无写副作用 |
| `GET /decisions`、`GET /decisions/{case_id}` | `current_couple_for_read` 和 `require_g01_shared_read(..., allow_paused=True)` | 与暂停旧共同决策有限只读吻合；解绑后不能凭旧 ID 读取 | A/B/C/D、旧 Token、重新绑定、已知旧 `case_id`、列表隔离和分页 |
| `GET /decisions/{case_id}/outcome` | `_visible_decision` 调用 `require_g01_shared_read(..., allow_paused=True)` | 暂停可只读共同结果；解绑旧 ID 应 404 | 只返回本人历史私人字段，不能把报告人私评分给对方 |
| `GET /decisions/{case_id}/outcome/reviews` | 经 `_visible_decision` 后 `summary(..., actor=actor)` | 读本人私密反馈、匿名/汇总计数；**反馈计数是否构成敏感推断须产品审查** | 对方原始评分永远不可见；暂停只读且不写 DB；解绑旧 ID 拒绝 |
| `GET/PATCH /decisions/{case_id}/constraints` | 服务要求 `active`，PATCH 额外写入守卫 | 暂停不能编辑；是否应开放已保存的非私密约束历史要遵循产品限定 | paused/unlinked 不得写；旧 case、无当前会员映射不得读 |
| `GET/POST /decisions/{case_id}/recommendation` | 服务 `require_recommendable_decision` 要求 `active`，POST 写入守卫 | 暂停禁止生成新建议；已保存建议的暂停可见性需产品范围核对 | 暂停 GET 是否属有限只读范围；越权不回显内容 |
| `GET /couples/{couple_id}/love-bank*`（3 项） | 服务要求 `active` + `require_g01_shared_read` | 符合暂停/解绑禁用爱情银行 | 请求旧 `couple_id`、新伴侣及失效 Token 都拒绝 |
| `POST /decisions/{case_id}/outcome`、`/confirmation`、`/feedback`、`/revision`，`POST /decisions/{case_id}/invitation/respond` | API 内 SQLite 锁与 G01 写守卫 | 暂停/解绑不允许继续写、确认或累积爱情银行 | 遗留 V1/V2 `expected_revision`、并发、响应丢失、无意外写入 |
| `GET /decisions/invitations/pending` | `current_couple_for_read` 后要求 `active` | 暂停不继续处理共同决策邀请 | 不返回旧关系或另一关系的邀请 |
| 5 项 G01 Draft | 4 个敏感 POST 均要求服务器 actor、Bearer、单次 WeChat 证明、近期认证、幂等键和 SQLite 写锁；GET pending 要求 actor、Bearer 和 SQLite 写锁 | 设计与解绑安全需求对齐，**但尚未正式注册** | 双人确认/拒绝/撤销/单人安全退出/过期、重新绑定、重放、异常、并发；仍需真实微信双账号和 UX 审查 |

## 3. 本次发现的具体优先事项

**P0 / 阻止正式激活**

1. `main` 尚未注册 G01 路由（0/5），所以任何测试客户端自行装配的 G01 接口都不能视为正式可用。
2. 正式迁移入口 `0009` 仍禁用，普通 Alembic CLI 也被封锁；没有获批准的真实数据库迁移方案。
3. 生产目标如果是 MySQL 8.0，当前 `current_couple_for_read`、G01 `BEGIN IMMEDIATE`、F02 SQLite 写锁等明确拒绝非 SQLite；不能以 SQLite PASS 代替 MySQL 集成。
4. 真实微信双端重认证、解绑状态立即刷新、通知/撤销及完整前端流转未验收；用户同意的 120 秒近期证明为临时策略，须单独审定。

**P1 / 隔离测试优先验证**

1. `GET /couples/me` 对 `paused` 返回 404，而 `GET /decisions` 允许 paused 历史列表；需验证前端是否仍有明确、受身份保护的历史只读入口。**这是 UX/访问可达性缺口，不直接证明越权。**
2. `GET /couples/unlink/requests/pending` 使用写锁，虽不修改记录，但与普通只读请求的资源竞争不同；须测试高并发和过期语义。其原 B2 实现明确保留该设计，未证明其生产负载适用。
3. `GET /outcome/reviews` 不回传对方原始评分，但返回确认/反馈计数；需明确对方提交情况的统计是否符合约定隐私程度（不能把“有无反馈”自动等同“私密评分泄漏”）。
4. 已保存建议和条件在 paused 是否可见，应按 G01 已批准产品范围做逐字段确认；目前相关服务要求 active，尚未展示这些字段可被暂停读取。
5. 旧服务文件的过期注释称“API 尚未引用 G01 守卫”，而实际若干 API 已经引用；将来修改注释，不应因此改变运行逻辑。

## 4. 下一项可执行的安全任务：B6B.1 隔离 API 装配 + HTTP 权限矩阵

- 只在**测试代码新建**的 FastAPI 应用中显式组装 10 个原有路由和两个 G01 Draft 路由；确保 G01 端点只在测试实例内可见，**绝不修改 `backend/app/main.py`**。
- 只用测试代码生成的新建合成 SQLite；无需读写任何旧开发库、备份、生产库；保持 `0009.upgrade()` 和普通 CLI 禁用。可复用 B5.2E1 已验证的合成升级流程，或在明确标注测试模型条件下使用 `Base.metadata.create_all`，不可两种结果混称。
- 要求真正的 Bearer 依赖在测试中参与解析；只对外部 WeChat code 换取 `openid` 使用明确 mock，不能宣传真实微信二次认证完成。
- 建立最小状态矩阵：active、paused、unlinked、re-linked；角色 A/B、外部 C/D；当前有效 Token、已失效 Token；旧/新 case_id 和 couple_id；全部拒绝请求检查数据库不变。
- 注重场景而非数量：发起、pending、accept/reject、cancel、安全退出与 F02 绑定竞态；再次登录/Token 仍有效不恢复旧授权；响应丢失后幂等重试。
- 测试之前先审查本机分支及代码差异（报告所见 SHA256 属于 2026-11-21 22:45 的只读快照），脚本必须在不匹配时 fail closed；先输出测试方案和预期断言再运行。

## 5. 结论与安全边界

**G01-B6A 入口清点通过，G01-B6B 静态逐接口审查完成；不是 25 项端点行为均通过正式验收。** 现有 G01 代码具有针对当前关系、暂停与解绑权限的设计保护；但正式注册、真实迁移、MySQL、微信双人 E2E、前端、通知与 G02–G05 等发布条件未关闭。V1.0 **NO-GO**。

**本报告创建于助手隔离容器中，只是 Markdown 文档；没有修改 GitHub、用户 Windows、数据库或迁移入口。**
