# R20 最终证据审查与 V1.0 发布决定

**决定：NO-GO（禁止发布、禁止真实迁移）**  |  审查范围：固定 Main Git 提交、R15–R19 GitHub Actions 结果及隔离验证分支  |  日期：2026-11-21

## 一、核实到的证据与证据边界

- GitHub `main` 固定提交：`527eb915b20258047a8a9d4bfec2f2ef3599db8d`。本阶段分支只新增 `validation/r20/` 与 `.github/workflows/r20-isolated.yml`；不修改原始应用、备份、数据库、G01 或迁移内容。
- R15 Actions #44906628728，固定提交 `0d2491389f904181fdbf21b60604e72cd85e126e`：Windows 和 Ubuntu SUCCESS。仅证明隔离 Worker/进程探针；不证明真实 OS Owner。
- R16 Actions #44907367557，固定提交 `58c9fb3c2c05f015fdf98d24d871dfad3482cdbb`：Windows 和 Ubuntu SUCCESS。仅证明合成外部入口互锁；未接入原始脚本。
- R17 Actions #44908225403，固定提交 `6f24087fd332e0b4f19876b068b89de1ab68f599`：Windows 和 Ubuntu SUCCESS。真实 SQLAlchemy 框架和 Main 固定 `get_db`、惰性 DBAPI；不代表生产 Writer 完整清单。
- R18 Actions #44909697734，固定提交 `277becee24c5c57c002dafb171f8393dee1755ab`：Windows 和 Ubuntu SUCCESS。Windows 的 TEMP Symlink/Junction/Hardlink 与确定性 TOCTOU 场景；未复验用户原 R2/R3 环境。
- R19 Actions #44921869911，固定提交 `641617f36b56dcb3d3fab14de2f13fedc9838485`：Windows 和 Ubuntu SUCCESS。仅新建合成 SQLite 的备份、恢复、故障注入；无物理断电或真实系统恢复。
- R13/R14 用户提供过 Windows PowerShell PASS 日志（R14 为 48/48 单元、47/47 跨进程、18/18 阶段）；这属于 **用户提交的历史证据**，不是 R20 GitHub CI 对用户电脑的独立复验。R1–R12 也不能据此被记为 R20 独立生产验收。
- Main 的 `backend/migrations/versions/` 在固定提交上只有 `0001` 至 `0008`。**这不证明** G01 本地未提交的公开 `0009` 已独立审查或获批准。此前用户 R14 日志记录 `R14_0009_DISABLED=TRUE`，但 R20 无法直接读取该未提交工作区。

## 二、九项生产发布阻断闸口（全部 OPEN）

| # | 闸口标识 | 当前判断 | 关闭所需的真实证据 |
|---|---|---|---|
| 1 | `REAL_APP_WORKER_LIFECYCLE_NOT_INSTRUMENTED` | OPEN | 真实 API/认证/后台 Worker、多实例、重载和重启的所有权记录及跨进程身份来源 |
| 2 | `RUNTIME_ALL_WRITER_AND_DB_HANDLE_TOPOLOGY_NOT_ATTESTED` | OPEN | 所有 Engine/Pool/DBAPI、独立工具与未知 Writer 的完整拓扑以及旁路拒绝证据 |
| 3 | `INDEPENDENT_AUTH_SESSION_ADMISSION_NOT_IMPLEMENTED` | OPEN | 认证专用 Session 与普通 API Session 的真实准入、排空和连接生命周期证据 |
| 4 | `PERSISTENT_STARTUP_AND_SCHEDULED_BACKUP_MAINTENANCE_INTERLOCK_NOT_IMPLEMENTED` | OPEN | 原持久化启动/计划备份真实入口强制协调器互锁及崩溃后拒绝行为 |
| 5 | `CLI_AND_ALEMBIC_ENTRYPOINTS_NOT_INTERLOCKED` | OPEN | SQLite/MySQL Alembic、CLI、初始化与遗留升级入口的原路径强制互锁 |
| 6 | `G01_UNCOMMITTED_RUNTIME_CHANGES_NOT_APPROVED_FOR_EXECUTION` | OPEN | G01 本地 46 项变更的完整审阅、冻结及负责人明确执行授权 |
| 7 | `WINDOWS_R2_R3_SYMLINK_GATE_OPEN` | OPEN | 原 R2/R3 环境复验、原生 Windows 句柄绑定的 Reparse/TOCTOU 保护及证据 |
| 8 | `BACKUP_RESTORE_AND_POWER_LOSS_DURABILITY_NOT_PROVEN` | OPEN | 获授权的真实备份/恢复演练与存储断电、缓存持久化、恢复完整性评估 |
| 9 | `G01_0009_RAISE_ONLY_AND_RELEASE_NO_GO` | OPEN | 本地 `0009` 双向 raise-only 状态复审、变更审批、迁移及发布签署；之前不得运行迁移 |

**同一个合成联调通过多轮并不能替代真实生产互锁的授权与部署证据。没有任何闸口因 R15–R19 合成 PASS 而关闭。**

## 三、R20 审查程序与防误判措施

- `evidence_manifest.json`：记录五次受验证的 GitHub Actions Run ID、完整 SHA、闸口名称与来源分类。
- `decision.py`：严格核对 9 个闸口 OPEN、11 项生产权限/真实性 False 标识、Main/G01 固定基线及 Main 的 8 个迁移文件；对比 R15–R19 各提交和 R20 当前分支，确保差异只在验证文件夹。
- `remote_verify.py`：只读调用 GitHub Actions REST API，确认五次 Run 的原始提交、工作流、分支、`push` 事件、`SUCCESS` 与各自 **Windows+Ubuntu 两个成功 Job**。任何缺失、运行变更或权限不足均 FAIL_CLOSED。
- `test_decision.py`：负向检查篡改 SHA、谎称 GO、丢失闸口、伪造 `0009` 审批、失去 OS 验证等情况。即使所有历史合成测试成功，也**不得**返回 GO。
- GitHub Actions：Python 3.11 标准库、Windows/Linux 双 Runner；仅读取 GitHub 历史、仓库固定提交，不运行原始备份、应用、数据库、迁移或 G01；在 Runner 的临时目录生成审查决定文件。

## 四、发布结论与后续实际工作

**V1.0 目前 NO-GO。** R20 完成的是证据整理、独立 GitHub 核对和阻断闸口审查，并不是发布批准。总体开发 **82%** 只是历史规划估算，不能解释为生产安全覆盖率或发布完成度。

在考虑任何真实迁移之前，应按以下先后顺序实施（仅列待办，不授予本轮执行许可）：

1. 获得 G01 本地代码及逐文件审核、确认目标环境/负责人，所有验证和改动仅在经授权的隔离副本执行。
2. 将真实 API、认证、后台、CLI、计划备份和所有原始 Alembic/启动入口置于统一的 **强制** Owner/Session/DBAPI 协调器之下，证明不存在旁路；复核 OS 进程身份与所有 Worker 实例。
3. 在目标 Windows 隔离环境复现 R2/R3 原条件，证明 Reparse/Junction/目录替换竞态被原生句柄级设计阻断。
4. 在经批准的隔离部署上完成真实业务数据库/备份恢复、异常中断、持久化与回滚演练，明确物理断电无法由进程 Kill 替代的剩余风险。
5. 对 `0009` 的升级和降级双向 raise-only、变更审批、上线窗口、回滚责任、最终独立签字重新建立完整证据链；只有取得这些证据后才重新作 GO/NO-GO 决策。

**未经上述批准，保持：`0009 DISABLED`、`MIGRATION_AUTHORIZED=FALSE`、`RELEASE_ENABLED=FALSE`。R20 的 CI 成功表示“审查工具按证据做出了 NO-GO 判定”，不表示产品已通过发布验收。**

### 五次固定 GitHub Actions 原始记录

- [R15](https://github.com/ccczzzh/CoupleJudge/actions/runs/44906628728)
- [R16](https://github.com/ccczzzh/CoupleJudge/actions/runs/44907367557)
- [R17](https://github.com/ccczzzh/CoupleJudge/actions/runs/44908225403)
- [R18](https://github.com/ccczzzh/CoupleJudge/actions/runs/44909697734)
- [R19](https://github.com/ccczzzh/CoupleJudge/actions/runs/44921869911)
