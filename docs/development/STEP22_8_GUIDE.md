# CoupleJudge — Step 22.8 决策邀请确认（后端）

## 背景与范围

适用于已完成 Step 18、数据库为 `0006_decision_constraints` 的本地项目。页面已完成「发起主题邀请 → 接收邀请 → 分别填写方案/理由」演示版本；本阶段补充 **受保护的后端规则**，不接入微信登录或前端真实 API。

邀请**不是**原本用于建立情侣关系的 12 位 `couple_invites` 邀请码。决策邀请保存在原 `decisions` 表的新字段中，每个决策只有一个当前邀请状态。

## 本次改变

- 创建 `POST /api/v1/decisions`：仅需 `couple_id` 和 `title`，新决策的 `invitation_status` 为 `pending`。由服务端认证依赖确定 `created_by`；发起人可以是情侣中的 A 或 B。
- `GET /api/v1/decisions/invitations/pending`：仅列出**当前登录者收到的**、伴侣关系仍活跃的待处理决策邀请；发起人不会看到自己的邀请作为待处理。
- `POST /api/v1/decisions/{case_id}/invitation/respond`：请求体 `{"action":"accept"}` 或 `{"action":"decline"}`。仅发起人的另一半可以回应；成功后为 `accepted` 或 `declined`。重复回应返回 `409`；发起人自回应返回 `403`；外人返回 `404`。拒绝后本版不可复开，需重新发起。
- 新决策在 `pending` 或 `declined` 时禁止提交方案、结构化条件、推荐、最终结果；读取条件时 `editable=false`。
- `accepted` 后，每人只能提交自己对应的 A/B 方案和理由，且**都必须填写完整理由**。
- V1/V2 推荐都先统一检查双方 `option_a/reason_a/option_b/reason_b` 齐全，再使用原有类别模板或预算条件。爱情银行数据不参与推荐。
- 以前已创建的决策在迁移后 `invitation_status=NULL`，代表**历史记录尚无邀请流程**，**绝不代表邀请已接受**。为防止破坏既有历史记录操作，旧决策仍保留旧流程；所有新版 API 创建的决策一定是 `pending`。没有自动补写历史接受时间。

## 安装（Windows / Cursor）

1. 先备份 Git/项目，并停止运行中的 FastAPI 和任何占用 SQLite 的工具；前端 `npm run dev:h5` 可保持运行。
2. 将 ZIP 里的 `backend/`、`docs/` **合并**到项目根目录 `E:\Code\Unity Hub\Code\CoupleJudge`，保留 `.git`、`.venv`、`backend/instance`；不要删除、重建数据库。
3. 在 `CoupleJudge\backend` PowerShell 里先运行全量测试：

   ```powershell
   ..\.venv\Scripts\python.exe -m unittest discover -s tests -v
   ```

   本包整合预期：`Ran 142 tests ... OK`。

4. 仅当测试成功、当前数据库仍是 `0006_decision_constraints` 时，执行**一次**安全备份并升级：

   ```powershell
   ..\.venv\Scripts\python.exe -m scripts.upgrade_step22_8
   ```

   脚本拒绝版本不对、表缺失、外键/完整性异常、已有新增字段等情况；**先备份到** `backend/instance/backups/`，再执行 Alembic。

5. 检查版本与模型：

   ```powershell
   ..\.venv\Scripts\python.exe -m alembic -c alembic.ini current
   ..\.venv\Scripts\python.exe -m alembic -c alembic.ini check
   ```

   预期分别含 `0007_decision_invitations (head)` 和 `No new upgrade operations detected.`。

6. 可启动 FastAPI 打开 `/docs` 查看新接口：

   ```powershell
   ..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

   **未配置微信认证时，受保护接口返回 `401` 是正确的**；测试中的模拟身份不会开放给真实前端。

## 测试范围

- 新邀请进入 pending；双方都无法提前填写方案或生成建议。
- 原发起人不可回复；只有情侣中的**另一人**能接受／拒绝，不改变 A/B 归属。
- 拒绝后不可补交方案；重复接受／拒绝不会覆盖已处理状态；不同情侣无权查看。
- 待处理列表只对被邀请者可见；未认证者返回 401。
- 已接受时必须填写双方方案和理由；V2 不能因为有结构化条件而绕过理由完整性检查。
- 迁移自动备份；旧数据保留，`invitation_status` 不被默认为 accepted。
- 原第 1–18 步的测试继续回归，历史 baseline 测试仍按旧版结构核验。

## 尚未实现（不要误认为完成）

- 微信 `wx.login`、OpenID 身份绑定、正式小程序发布与真实用户测试。
- 前端页面 API 联调、真正向对方推送消息或微信订阅消息、页面轮询／刷新提示。
- 邀请超时、撤回、重新邀请、细化审计事件、分页；当前响应 API 没有超时限制。
- 结构化输入的产品级用户体验，部署前依赖安全审计（此前前端 npm 安装告警需处理）。

## 遇到错误

不要重复运行升级脚本，不要删除 `.sqlite3` 或手动修改 `alembic_version`。把**完整终端报错**、`alembic current` 结果发给助手，一起核对备份与状态。
