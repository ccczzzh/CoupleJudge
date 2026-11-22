# CoupleJudge — G01-A4 静态代码审查（2026-11-21）

**审查对象**：用户提供的 `G01_R2_Review_20261121.zip`；其中 G01 工作树 46 个 Python 文件、R2 工作树 9 个 Python 文件、7 个差异文件及两份 Git 状态快照。只读查看仓库 `990e74c417698ce2e8f616a88c51a94f881d805f` 与受保护 `main` 提交 `527eb915b20258047a8a9d4bfec2f2ef3599db8d` 的 `backend/app/main.py`，用于确认路由注册；比较这两次提交后，`main` 比工作树基线多 8 个提交，变更文件均为文档。

**审查方式与限制**：静态阅读源码、逐行文本差异比较、对 ZIP 中 46 个 `.py` 文件执行 `ast.parse` 语法解析（全部成功）；**没有导入或执行应用程序、没有运行任何测试、没有执行 `0009`、没有触碰真实数据库**。因此文中“已实现”指代码存在，**不代表运行验收通过**。ZIP 仅含修改过/新增的工作树文件，未包含整个工作目录（例如完整前端和全部原始测试/配置）。

## 一、总体结论

**G01 开发成果完整保存在可恢复的备份中；可以作为继续开发的主要基线，但目前不能注册到生产 API、启用迁移或部署。**

备份路径（用户机器）：`E:\CoupleJudge_G01_Recovery\20261121_202829`。G01：29 个跟踪文件修改 + 17 个新增未跟踪文件；R2：9 个跟踪文件修改。G01 和 R2 均基于 `990e74c...`，但仍是独立的未提交工作树。不要丢弃、覆盖或清理这些成果。

## 二、R2 → G01 七项差异的逐项判断

针对全部 9 个重叠文件用原始 UTF-8 文本逐行比较，而非仅参考 PowerShell `git diff` 中文字符的显示乱码：

| 重叠文件 | R2 相对于 G01 的差异 | 结论 |
|---|---|---|
| `api/decision_invitations.py` | G01 增加当前情侣关系查验、待处理清单收敛、邀请回应前 SQLite 写锁及业务写权限校验；R2 原有行未删 | **R2 逻辑保留，新增权限控制** |
| `api/decisions.py` | G01 增加详情读权限、创建及提案写权限、`active/paused` 当前关系历史列表；R2 的 `Couple.status == "active"` 被替换为 `Couple.status == current.status` 并增加 `couple_id` 限制 | **唯一一处原有代码替换，设计意图合理；必须做 paused/历史列表回归** |
| `api/outcomes.py` | G01 添加共享读权限核对、写入前 G01 当前成员状态和事务锁；原 R2 行未删 | **保留并强化** |
| `services/decision_constraints.py` | G01 添加 `require_g01_shared_read`，原 R2 行未删 | **保留并强化** |
| `services/decision_recommendations.py` | G01 添加 `require_g01_shared_read`，原 R2 行未删 | **保留并强化** |
| `services/love_bank.py` | G01 添加 `require_g01_shared_read`，原 R2 行未删 | **保留并强化** |
| `services/outcome_reviews.py` | G01 另外增加结果修订版本的陈旧提交拒绝（`expected_revision` 缺失且 `outcome_revision > 1` 时拒绝）两处，原 R2 行未删 | **保留并新增防错保护，须检查旧客户端兼容性** |
| `services/decision_outcomes.py` | 与 R2 完全一致 | **相同** |
| `services/outcome_revisions.py` | 与 R2 完全一致 | **相同** |

**精确发现**：上述 9 文件中，8 文件没有删除/替换任何 R2 代码行；仅 `api/decisions.py` 替换了 1 行查询条件，并添加了当前关系限制。**没有发现 R2 已有修改被整段删除的证据**，但“不删除代码”并不自动等于安全行为等价；需要实际回归。

## 三、值得保留的 G01 成果

1. `app/services/couple_access.py:39–72,75–152,154–237`：SQLite `BEGIN IMMEDIATE` 先锁再读，当前成员双人映射、旧 `is_couple_linked` 标记、活跃/暂停关系及重复关系检查；拒绝通过历史 `case_id` 重获访问。
2. `app/services/couple_business_write.py:24–68`：所有写入必须对应**当前 active 关系**，不接受任意历史情侣或外来 `case_id`。
3. `app/services/couple_unlink.py:177–399`：正常申请、接受、拒绝、撤销、单人安全退出；事务内条件更新两人关系、删除两份当前成员映射、清除两个旧标志、写入事件和幂等记录。
4. `app/services/g01_recent_auth.py:68–123`：操作级别的一次性微信身份交换、单调时钟新鲜度、原始 Bearer 会话有效性及 OpenID 对照；未持久化交换密钥。
5. `app/models/current_couple_membership.py`、`couple_unlink_request.py`、`couple_operation_idempotency.py`、`couple_lifecycle_event.py`：建立关系身份、待处理申请、幂等和审计的结构性基础。
6. `tests/test_g01_permission_matrix_synthetic.py:161–394`：包含 active、paused、unlinked、换情侣、旧 `case_id`、隐私反馈等合成 HTTP 预期；`tests/test_g01_unlink_lifecycle_synthetic.py` 和两个 Draft HTTP 测试文件包含请求/回应/单人安全退出与幂等用例。

这些都**有保留价值**，不应重新从零实现。

## 四、阻断发布的问题

### P0-01：G01 HTTP 路由尚未注册（已确认）

- `app/api/g01_unlink_draft.py:1–12,33–46`，`g01_unlink_actions_draft.py:1–8,34–35` 明确声明 **Draft、不注册**。
- 原始 `backend/app/main.py` 在基线 `990e74c...` 和当前 `main` `527eb915...` 均未引入以上两个 Draft 路由。
- 结果：G01 的创建、回应、取消、安全退出端点**尚未成为正式 API**。不能以测试客户端自行挂载 Draft 路由代表上线就可用。

### P0-02：`0009` 迁移被故意禁用；迁移蓝图仍未审定

- `migrations/versions/0009_g01_unlink_lifecycle.py:29–39`：`upgrade()` 和 `downgrade()` 都直接抛出 `RuntimeError`。
- 真正 DDL 仅在明确 `review_only` 的草稿函数中（`75–235`）；有旧数据冲突预检和 SQLite 触发器，但**尚未证明迁移真实执行成功、旧数据兼容、备份恢复或跨数据库行为**。
- 任何“直接删掉 raise 使 0009 生效”的做法都不可接受。

### P0-03：MySQL 并发与正式数据库不支持

- `app/services/couple_access.py:53–54,163–164` 非 SQLite 拒绝；`app/services/couple_linking.py:60–62` 的 F02 辅助锁也拒绝非 SQLite；`0009:82–83` 同样限制 SQLite。
- 必须单独为部署数据库审定锁顺序、事务边界、冲突/死锁重试与约束，不能移植 SQLite 写锁逻辑到 MySQL。

### P0-04：正式认证、路由和权限矩阵仍缺端到端验收

- `tests/test_g01_permission_matrix_synthetic.py:1–5,31–43,103–110` 明说合成 SQLite 内存 DB、伪造认证 actor、模型直接建表；**没有执行迁移 0009，也没有验证真实 Bearer/微信登录链路**。
- `app/services/g01_recent_auth.py` 的绑定逻辑值得保留，但正式双人微信重认证、交换故障和重试、跨账户及并发认证仍需测试。不能认为测试文件存在即验收通过。

### P0-05：G01 尚未完成正式安全集成与发布签字

- 包内 G01 和 R2 都是从历史提交 `990e74c...` 派生的未提交改动；当前保护分支 `main` 为 `527eb915...`，尚未包含这些代码。
- 既有生产入口/Worker/迁移/备份互锁的九项发布门禁尚未关闭。不能仅靠解除 Draft 路由注册保护实现上线。

## 五、次级问题 / 需要补证据的设计缺口

- **P1：缺少正式“查看待处理解绑申请”的 HTTP 入口。** `app/services/couple_unlink.py:220–231` 已实现带锁的查询服务，但两个 Draft API 文件都没有对应 GET 路由；响应方如何得知并处理申请、超时/拒绝后如何反馈，仍需结合前端和通知流程设计。
- **P1：前端、双用户实际流程和通知闭环未提供证据。** 上传包没有对应小程序 UI 文件；不能断言不存在，但此次审查**未验证**申请人/回应方 UI、72 小时到期、取消、拒绝、紧急退出提示、解绑后数据权限刷新。
- **P1：并发与瞬时权限撤销需要真实测试。** 合成测试覆盖顺序操作及部分回滚；仅凭本包不能证明真实两个独立进程并发解除、同时创建新决策、同一用户重新绑定、旧长请求的时间窗行为。
- **P1：当前情侣 `paused` 的展示及隐私需业务确认。** `api/decisions.py:120–145` 现在允许当前 `paused` 情侣列出历史决策，符合本次合成测试意图；`api/couples.py:83–88` 的 `/me` 则只允许 `active`，需核对前端如何发现 `paused` 情侣关系。`test_g01_permission_matrix_synthetic.py:210–211` 注明共享评价 `feedback_count` 统计仍可见、政策待审；不可把此点当作已获隐私批准。
- **P1：结果修订老客户端兼容性。** `services/outcome_reviews.py:43–48,112–118` 拒绝 V2+ 结果在 `expected_revision` 缺失时确认/反馈，这是正确的防旧版本误写方向，但客户端请求必须携带版本，否则用户可能收到 409。
- **P2：若干源文件开头的“未有 API 引用本模块”与实际草稿工作树矛盾。** 如 `couple_access.py:3–11`、`couple_business_write.py:3–8` 声明“尚无 API 导入”，但包中已有正式业务路由引用这些保护。应更新文档/注释，防止下次交接误读。`test_g01_permission_matrix_synthetic.py:5` 对“expected failures”的描述也与可见测试函数没有显式 xfail/skip 注解不一致。

## 六、建议下一阶段 G01-B 的顺序

**B0：保存并固定源码证据**。保留当前原始工作树和两份备份；以独立审查分支/提交保存**经确认不含敏感数据**的 G01/R2 文件，不能直接覆盖 Main，也不要清理 Temp worktree。每个文件应保留 Git 基线和源 SHA-256。

**B1：逐项审查 R2 → G01 真实行为**。优先核对 `api/decisions.py` 这一处已替换的原查询条件，以及结果修订 `expected_revision` 对旧客户端和 `paused` 历史列表的影响。

**B2：补全独立的权限、接口、事务证据**。在临时环境运行合成用例并记录结果；随后验证正式 HTTP 认证/WeChat 重新验证、全部业务写入入口、旧情侣历史 IDOR、同意/拒绝/安全退出与并发矩阵；任何失败都先修复再推进。

**B3：完善解绑 API 和产品流程**。定义 GET 待处理申请、双方通知、回退/撤销/超时行为、前端入口及数据策略；走明确安全和产品审批，Draft 路由在未取得批准之前仍不注册。

**B4：制定单独的迁移/真实 DB 方案**。先有审批和备份、在临时 SQLite/MySQL 上演练、校验约束及恢复；决不直接放开 `0009.upgrade()`。

**B5：正式安全集成和发布审查**。以明确的 Main 合入计划和九项生产安全门禁做端到端回归；确认所有发布门禁关闭且负责人批准后再讨论部署。

## 七、审查结论等级

- **备份与恢复证据：PASS**（用户的复制与 SHA-256 校验输出；本轮 ZIP 已可读取）。
- **R2 内容继承静态对比：大体保留，唯一查询改动需回归**。
- **G01 设计完整性：部分具备**（已有状态机、鉴权草稿、模型和测试，但 API/UX/迁移与真实环境缺口明显）。
- **源文件语法：PASS（46/46 AST 解析）**；不是功能测试结果。
- **合成测试实际运行结果：未执行/未验收**。
- **生产发布：NO-GO**。
