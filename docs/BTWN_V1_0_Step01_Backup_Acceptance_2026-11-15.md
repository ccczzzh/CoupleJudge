# BTWN V1.0 — STEP 01 本地备份验收记录

**验收日期：** 2026-11-15（Europe/London，UTC+00:00）

**验收状态：PASS — 发布路线图 Step 01/27 完成**

**证据基础：** 用户在 Windows 11 `ZHENGISMWORKPC\Cui` 的非管理员 PowerShell 中执行检查并提供原始输出。本文不表示助手直接操作用户电脑。上一版交接 `docs/BTWN_Step30_6F_Handover_2026-11-14.md` 是历史快照，当时“加固后首次无人值守验证 PENDING”准确；本文件记录后续完成。

## 一、STEP 01A — 2026-11-15 12:54 只读预检

| 检查项 | 实测 | 结论 |
|---|---|---|
| 执行账户 | `ZHENGISMWORKPC\Cui`，非管理员 | PASS |
| E 与 F | E disk0，F disk1；F WD Elements 1048 / USB / NTFS | PASS |
| F 专用备份目录 ACL | 禁用根继承、只保留三个授权主体、无 Everyone | PASS |
| 脚本完整性 | SYNC / RUNNER / HEALTH 三份 SHA256 验证 | PASS |
| 计划任务 | E 20:00、F 20:30；Ready，Cui/Interactive/Limited | PASS |
| F 只读同步检查 | 已验证3对文件日志；pending DB/log 均为0；创建/修改文件0 | PASS |

既有 `SOURCE_FILES_WITHOUT_VERIFIED_SCHEDULED_LOG: 1` 是历史无配对成功日志的 E 备份，刻意保留且未当作已验证计划恢复点。

## 二、STEP 01B — 20:32 计划任务与当日文件验收

| 检查项 | 实测 | 结论 |
|---|---|---|
| E 计划任务 | `BTWN-Daily-SQLite-Backup`，LastRun 11/15 20:00:01，Result 0，Ready | PASS |
| F 计划任务 | `BTWN-F-Verified-Sync`，LastRun 11/15 20:30:01，Result 0，Ready | PASS |
| 当日数据库 | E 1份、F 1份；相同文件名及 SHA256 | PASS |
| 当日数据库名 | `btwn_auto_20261115T200003Z_fd76db78b4ac.sqlite3` | 已核实 |
| 当日数据库 SHA256 | `CB3BC4FA15AF6C5EB1F43EB2B10D277C8D50A4FDBB820CBFA9A0DB5227B3438D` | E/F 匹配 |
| 当日日志 | E/F 各1份，配对名称和文件 SHA256 一致 | PASS |
| 新文件 ACL | F 当日 DB+Log 2/2 无 Everyone、Cui FullControl、继承未禁用 | PASS |
| 健康监控及同步脚本 | SHA256 VERIFIED | PASS |

**首次 STEP 01B 包装脚本误判说明：** 被检查的健康监控脚本使用 PowerShell `Write-Host` 写信息流6，而第一版包装脚本只用 `2>&1` 捕获错误流；屏幕上实际显示 PASS，但变量中没有对应文字，遂误报 `STOP: Health marker missing`。这是验收器的输出捕获问题，不是数据库或计划任务失败。修订为 `6>&1 2>&1` 后，再次仅只读执行。

## 三、STEP 01B-R — 20:34:49 修正版只读复核

```text
SCRIPT_HASHES: VERIFIED
TODAY_SCHEDULED_TASKS: PASS
E_TASK_LAST_RUN: 2026-11-15T20:00:01
E_TASK_LAST_RESULT: 0
F_TASK_LAST_RUN: 2026-11-15T20:30:01
F_TASK_LAST_RESULT: 0
E_PARTIAL_COUNT: 0
F_PARTIAL_COUNT: 0
VERIFIED_E_BACKUP_PAIRS: 4
F_VERIFIED_BACKUP_PAIRS_PRESENT: 4
F_VERIFIED_BACKUP_PAIRS_MISSING: 0
CURRENT_CYCLE_E_BACKUP: PASS
CURRENT_CYCLE_F_SYNC: PASS
F_SUCCESSFUL_LOG_FOUND: True
LATEST_F_SUCCESS_LOCAL: 2026-11-15T20:30:03
BACKUP_HEALTH: PASS
FILES_CREATED: 0
FILES_MODIFIED: 0
DATABASE_CONNECTIONS_OPENED: 0
TASKS_CREATED_OR_MODIFIED: 0
GIT_MODIFIED: False
HEALTH_MONITOR_VERIFICATION: PASS
```

复核时 `btwn-sync-to-f.ps1 -CheckOnly`：`MODE: CHECK_ONLY`，`PHYSICAL_DISK_SEPARATION: VERIFIED`，`VERIFIED_SOURCE_PAIRS: 4`，`F_BACKUPS_PENDING: 0`，`F_LOGS_PENDING: 0`，`FILES_CREATED: 0`，`FILES_MODIFIED: 0`，结束 `STATUS: PASS - BTWN V1.0 STEP 01B`。

## 四、验收判定与风险边界

**STEP 01A PASS + STEP 01B 当日文件/ACL PASS + STEP 01B-R PASS = STEP 01/27 正式完成。**

这证明 F 备份目录 ACL 加固**之后**的一次实际无人值守 E 备份/F 同步成功，当日数据库和日志跨盘哈希一致，累计4组已验证文件与日志对、pending=0、partial=0，普通账号的只读检查成功，未修改活动数据库、备份文件、计划任务或 Git。

**不证明：** 活动 SQLite 当前所有业务写入与备份相同（此次快照 SHA256 与较早快照相同，不能据此推断是否发生新写入）；生产 MySQL 备份、生产恢复/回滚、正式 RPO/RTO、自动告警、加密及离线第三副本仍未通过。F 仍为在线未加密 USB 盘；不具备正式生产发布资格。

**后续：** STEP 02 功能冻结已由用户明确确认；本地生产前安全/备份工作仍受 P0-D 的独立发布闸口约束。不得清理既有历史备份、改变任务、启用自动删除或将 SQLite/日志/凭据提交 GitHub。
