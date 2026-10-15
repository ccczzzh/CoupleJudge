# CoupleJudge · Step 22.9.7 — 微信登录后端（增量升级）

## 范围和已实现功能

- `POST /api/v1/auth/wechat/login` 接收**一次性微信登录 code**，后端经 `https://api.weixin.qq.com/sns/jscode2session` 验证并获得 `openid`。
- 依据已经存在唯一约束的 `users.wechat_openid` 查找／新建用户；首次用户名暂设「微信用户」，不请求微信昵称、性别或手机号。
- 向小程序返回随机的 256 位不透明 bearer token（24 小时有效）；数据库 `auth_sessions` **只保存 SHA-256 token 哈希**，不保存明文 token；支持当前设备会话注销 `POST /api/v1/auth/logout`。
- `get_current_user_id()` 从 `Authorization: Bearer <token>` 解析已验证的内部 `user_id`；保留现有测试使用的 FastAPI `dependency_overrides`。未登录仍返回 401。
- 改动仅在后端；尚未接入 Taro 前端，也不代表已经验证真实微信服务器连通性。

## 安全边界

- 不允许前端传 `openid` 或 `user_id` 冒充他人身份。
- `AppSecret` **只允许配置到后端环境变量** `COUPLEJUDGE_WECHAT_APP_SECRET`，不要上传聊天、GitHub、放到前端或项目配置。
- 不保存或返回微信 `session_key`，不记录 code、token 或 secret 到日志。
- 只进行 HTTPS 微信接口请求；小程序和正式后端也必须使用 HTTPS 与合规 request 域名。
- 此为开发阶段实现；在公开上线前仍需补充 API 登录速率限制、监控告警、部署密钥管理、会话过期清理、多进程并发/数据库选型等。
- 若 token 被复制，持有者在过期或撤销前可能冒用账户；前端必须限制 token 可访问范围，不得展示到日志、截图或外链。

## 安装（Windows / Cursor PowerShell）

1. 停止 FastAPI 服务，保持已有数据库文件和自动备份原状。
2. 复制本 ZIP 的 `backend`、`docs` 目录内容到 `E:\Code\Unity Hub\Code\CoupleJudge`，合并并替换同名**源代码**文件；**不要**删除 `.git`、`.venv`、`backend/instance`。
3. PowerShell：

   ```powershell
   cd "E:\Code\Unity Hub\Code\CoupleJudge\backend"
   ..\.venv\Scripts\python.exe -m unittest discover -s tests -v
   ```

   期望看到 `Ran 155 tests` 和 `OK`。如测试失败，**不要**迁移数据库。不同系统运行时间不同。
4. **只有全部测试通过**后，才执行：

   ```powershell
   ..\.venv\Scripts\python.exe -m scripts.upgrade_step22_9_7
   ```

   该脚本仅支持 `0007_decision_invitations` → `0008_wechat_auth_sessions` 本地 SQLite，检查完整性、先生成在线备份，验证原有业务表记录数不变。不能重复执行。如出现异常，保留备份并停止。
5. 迁移完成后只读检查：

   ```powershell
   ..\.venv\Scripts\python.exe -m alembic -c alembic.ini current
   ..\.venv\Scripts\python.exe -m alembic -c alembic.ini check
   ```

   预期版本 `0008_wechat_auth_sessions (head)`、`No new upgrade operations detected.`

## 配置真实微信登录（**数据库升级确认后再执行**）

后端运行环境要求：

- `COUPLEJUDGE_DATABASE_URL`：你自己的本地开发 SQLite 的 SQLAlchemy URL，后端已有该变量要求；例如可用本地路径转换为 `sqlite+pysqlite:///E:/.../couplejudge_dev.sqlite3`。
- `COUPLEJUDGE_WECHAT_APP_ID`：微信公众平台小程序 AppID，与 `frontend/project.config.json` 相同。
- `COUPLEJUDGE_WECHAT_APP_SECRET`：服务端 AppSecret，**仅写入运行环境**；不要在终端截图、聊天、GitHub 仓库或客户端源码中暴露。

小程序调用 `Taro.login()` 获取 code，再通过网络请求以 JSON `{ "code": "<一次性 code>" }` POST 到自己服务器 `/api/v1/auth/wechat/login`。前端保存私有 `access_token`，通过 `Authorization: Bearer <token>` 调用情侣绑定及决策 API；过期时重新登录。**这部分前端接线尚未做**。

### 测试建议

- 自动测试用 mock 模拟微信官方的 code → openid，**不会**访问真实微信或使用真实 AppSecret。
- 真机访问 `127.0.0.1` 只能到手机自己，不是电脑；正式使用需部署 HTTPS 后端并在小程序后台配置 request 合法域名。开发者工具本地调试也有网络域名设置限制。
- 不要在 `/docs` 截图里展示真实 code、access_token 或 AppSecret。
