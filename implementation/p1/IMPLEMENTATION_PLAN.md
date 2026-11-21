# P1 — 生产安全改造实施入口（原 R20 之后）

> **性质：实施前只读审查，不是新的 R21 合成测试。** 当前总开发规划估算仍为 82%；九项生产安全闸口全部 OPEN，发布 NO-GO。2026-11-21。

## 一、已经核实的事实

- 固定受保护 Main：`527eb915b20258047a8a9d4bfec2f2ef3599db8d`。本 P1 分支从该提交创建，禁止修改受保护 Main、G01 或触碰真实数据库。
- P1 使用 `entrypoint_manifest.json` 登记并检查 **19 个 Main 原始入口**的 Git Blob SHA1 与关键代码锚点。`preflight.py` 只读取 Git 对象，不导入、不运行原始启动、备份、认证、初始化、Alembic 或升级工具。
- 原始 Main 的 `app/database.py` 通过 `@lru_cache(maxsize=1)` 缓存 Engine/Session 工厂，`get_db()` 打开业务 Session；`app/dependencies.py:get_current_user_id` 单独调用 `_session_factory()` 打开认证 Session。两类 Session 必须分别登记和排空。
- `backup-local-persistent.ps1` 使用 SQLite Backup API，`run-scheduled-backup.ps1` 可以直接调用它；`start-local-persistent.ps1` 和 `start-dev.ps1` 分别启动 Uvicorn；Dockerfile 为独立启动通路。`migrations/env.py` 和多个脚本能够直接连接或升级数据库。
- Main 固定提交只有公开 `0001–0008` 迁移；不可据此判断 G01 工作区内公开 `0009` 的当前未提交内容。此前 R14 用户日志称 `R14_0009_DISABLED=TRUE`，P1 不会将其升级为本轮独立证明。

## 二、真正实施的工作次序：不可直接跳到发布

| 工作包 | 对应闸口 | 实施内容 | 必须取得的验收证据 |
|---|---|---|---|
| **P1A — G01 逐文件审查** | 6、9 | 在获授权、只读条件下核对本地 G01 全部未提交与新文件，重点检查 `0009` 的 upgrade/downgrade 双向 raise-only；检查是否存在敏感信息 | 带逐文件 SHA256 与结论的审查记录、变更所有者批准及源保护快照；**未审查不得运行** |
| **P1B — 应用 Owner 强制准入** | 1、2、3 | 在隔离集成分支针对 `main.py`、`database.py`、`dependencies.py` 设计实际的多进程进程身份与 Worker 生命周期；业务 API 与认证 Session 单独登记并 Drain；框架 Pool checkout/checkin 计数 | FastAPI/Uvicorn 启动、退出、重载、多 Worker、崩溃、未知 Writer 和独立认证的实机证据；协调器故障必须 fail closed |
| **P1C — 原始入口互锁改造** | 4、5 | 原始备份、计划任务、持久化/开发/Docker 启动、所有 CLI、SQLite/MySQL Alembic、初始化与旧升级脚本在**任何文件或数据库访问前**强制进入同一协调器；不能单靠新包装脚本 | 逐入口的独立进程绕过测试，包括直接调用原脚本、异常退出与重启；缺失协调器一律拒绝 |
| **P1D — Windows 原生路径与持久化** | 7、8 | 在隔离环境验证 Windows 文件句柄级 Reparse/Junction/TOCTOU 防护；授权的真实 schema 备份、恢复、持久化及故障演练 | R2/R3 精确复现、原生句柄绑定审查、生产类似数据的备份/恢复和缓存/断电风险评估 |
| **P1E — 发布审核** | 1–9 | 审查完整证据、负责人授权、回滚准备与 `0009` 的双向状态，最后才作发布判断 | 九项独立生产证据齐备、明确双人授权、单独的 GO/NO-GO 记录 |

## 三、原始入口的强制安全约束

1. **必须改造原始执行路径，而非增加可绕过的安全包装层。** 任何用户、计划任务或容器仍能直接执行的旧入口，都必须先通过强制维护协调器。缺失会话、未知 Owner、协调器不可用、过期 Epoch、未归还 DBAPI/OS 句柄时，一律拒绝。
2. 统一 Owner 不能仅以“api/auth/background/backup”等固定角色命名：必须区分每一个实例、启动代际和真实 OS 进程。进程 PID 或令牌自报不等于安全认证。
3. `database.py` 的缓存 Engine 是资源，不是唯一 Session Owner。`get_current_user_id` 的认证连接必须独立计数；后台任务、SQLite 直接连接和 Alembic Engine 等旁路必须被枚举。
4. 正式 `0009` 仍视为**不能执行**。不能因为 Main 看不到该文件、或合成环境拒绝了迁移，就证明 G01 工作区已审查或能够进行真实迁移。
5. 最小且最安全的开发路径是**有审批的隔离副本/集成分支**。Main 与 G01 在每一次前后校验中必须保持不变。修改后的生产入口代码需要独立代码审核，不能未经用户许可合并或部署。

## 四、此阶段明确无法从 GitHub 自动取得的证据

目前连接的 GitHub 仓库**看不到用户 Windows 电脑上未提交的 G01 变更**。受保护 G01 detached baseline `990e74c417698ce2e8f616a88c51a94f881d805f` 可以作为参考，但本地 29 modified / 17 untracked、合计 46 个待核查源文件并不会自动上传。缺少这些实际字节与本地进程拓扑时，P1A 无法完成，不能在本轮关闭任何真实安全闸口。

用户之后只需在愿意授权审查时，通过安全方式向对话提供**脱敏的 G01 未提交 diff/只读文件内容**，或提供可访问的专用私密审查来源；不要上传 `.env`、令牌、数据库文件或其他敏感信息。无需因这份方案而立即运行任何命令。

## 五、P1 自动工作流的意义与限制

`preflight.py` 验证 19 处固定 Main 源码、仅限实施预审分支的差异、九项闸口仍开放与 G01 待审状态。`test_preflight.py` 会故意构造伪造 release=GO、G01 已批准、入口遗漏等情况，确认拒绝。GitHub Actions 会在 Windows/Ubuntu 运行。其 PASS 只代表**接入位置盘点一致，尚未执行任何生产改造**。

**结论：P1 第一件实际工作是冻结并审核 G01 本地源码，再实施 Main 原始入口强制互锁。当前状态：SOURCE_PRECHECK_PASS_INTEGRATION_BLOCKED；V1.0 NO-GO。**
