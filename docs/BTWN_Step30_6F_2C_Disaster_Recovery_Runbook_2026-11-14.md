# BTWN / CoupleJudge — STEP 30.6F-2C 数据库灾难恢复操作手册

**版本：** v1.1 草案（2026-11-14 追加备份自动化、监控及 ACL 安全验收证据）

**编制日期：** 2026-11-14（Europe/London）

**适用范围：** Windows 11 本地开发环境；SQLite；E 盘主数据库和计划备份；物理独立的 F 盘 USB 备份

**状态：** **限定范围的自动备份、隔离恢复和权限加固验证已通过；真实故障恢复/服务切换未演练，不能标记为生产灾备验收 PASS**

**证据来源：** 用户提供的 Step 30.6A–F-4D.2C PowerShell 验收输出、当前项目代码与 GitHub 交接记录。完整状态索引见 `docs/BTWN_Step30_6F_Handover_2026-11-14.md`。

> **首要原则：先保全证据和数据，再判定恢复源，最后在隔离位置验证。不得直接覆盖活动 SQLite，不得在未审批情况下运行数据库迁移、`git reset`、强制推送、删除备份或更改生产连接。**

## 1. 已验证的事实与界限

| 检查项目 | 当前证据结论 | 限制 |
|---|---|---|
| Step 30.6A–D | E/F 属不同物理磁盘；原 E 每日备份任务已检查；脚本 SHA256 核对通过 | 只证明当时配置状态 |
| Step 30.6E-1 / E-3 | 将两组**有成功日志且 SHA256 一致**的 E 盘备份同步至 F；最终 `F_BACKUPS_PENDING: 0`、`F_LOGS_PENDING: 0` | 不包含缺少有效日志的 E 盘第三份备份 |
| Step 30.6E-2R | F 盘备份的独立复制副本：`integrity_check=ok`、11 表、外键问题 0 | 不等于业务 API 验收 |
| Step 30.6E-4B / E-4C | F 每日20:30任务已注册；2026-11-14 20:00 E任务、20:30 F任务实际运行返回码均0，20:39监控 `BACKUP_HEALTH: PASS`，3/3有效备份-日志对同步完成 | **当次成功发生在 F盘 ACL 加固之前；加固后的下一次自动同步仍待验证** |
| Step 30.6F-1A | E 备份 3、日志 3、partial 0；F 备份 2、日志 2、partial 0；两盘 Healthy | 仅为 2026-11-14 的空间/文件清单 |
| Step 30.6F-2A | 项目、Python、持久化启动器、活动 SQLite、F 文件及恢复目录均存在；Git `main...origin/main` 干净 | 不是运行时服务验收 |
| Step 30.6F-2B.1 | 在 F `Restore_Tests` 创建隔离副本；SHA256 匹配；SQLite `ok`；11/11 ORM 只读映射检查通过 | 不验证微信登录和业务写入 |
| Step 30.6F-2B.2 | 使用该独立副本，FastAPI `TestClient` 5/5：health 200，未认证 GET 401，情侣/列表/详情 GET 200；测试后副本哈希不变 | **测试身份由依赖覆盖注入；没有真实微信认证、没有真实网络服务启动** |
| Step 30.6F-3C / 3D | 独立健康监控器只读运行；2026-11-14 20:39:40 `CURRENT_CYCLE_E_BACKUP: PASS`、`CURRENT_CYCLE_F_SYNC: PASS`、`F_SUCCESSFUL_LOG_FOUND: True`，无待同步或 `.partial` | 不等于持续在线告警；次日仍需按正常周期验证 |
| Step 30.6F-4A–4C | E/F BitLocker 管理员查询均 `Fully Decrypted`、`Protection Off`；F 根目录继承 `Everyone: FullControl` 风险确认 | 不等于加密保护已建立，F USB 仍长期在线 |
| Step 30.6F-4D.2A–2C | 最新 ACL 回退快照覆盖12项；仅 `F:\Code\BTWN_Backups` 加固继承权限，显式保留 Cui/SYSTEM/Administrators；8/8文件哈希不变；非管理员 Cui `-CheckOnly` 和 Daily/Logs 写删探针 PASS | 目录权限验收 PASS，**下一次无人值守同步仍 PENDING** |

**当前可依赖的结论：** 一份已验证的 F 盘 SQLite 备份可供当前开发版 ORM 与指定只读 HTTP 接口读取。**尚不可依赖的结论：** 完整服务故障恢复、真实授权、双账号所有数据隔离、RPO/RTO、真实断盘或生产切换成功。

## 2. 数据位置与关键文件（Windows）

```text
项目 Git 仓库：
E:\Code\Unity Hub\Code\CoupleJudge

活动数据库（不得覆盖）：
E:\Code\Unity Hub\Code\CoupleJudge_local_archive\database_active\btwn_e2e.sqlite3

E 盘计划备份：
E:\Code\Unity Hub\Code\CoupleJudge_local_archive\database_scheduled_backups\
E:\Code\Unity Hub\Code\CoupleJudge_local_archive\database_backup_logs\

独立物理 F 盘：
F:\Code\BTWN_Backups\Daily\
F:\Code\BTWN_Backups\Logs\
F:\Code\BTWN_Backups\Restore_Tests\

E 盘本地同步操作脚本（在 Git 仓库外）：
E:\Code\Unity Hub\Code\CoupleJudge_local_archive\btwn-sync-to-f.ps1
E:\Code\Unity Hub\Code\CoupleJudge_local_archive\btwn-f-daily-sync-runner.ps1
E:\Code\Unity Hub\Code\CoupleJudge_local_archive\btwn-backup-health-check.ps1

F 同步运行日志（仅实际 -Run 以后可能出现）：
E:\Code\Unity Hub\Code\CoupleJudge_local_archive\f_drive_sync_logs\

ACL 回退基线（Git 仓库外，禁止删除）：
E:\Code\Unity Hub\Code\CoupleJudge_local_archive\btwn_f_acl_baseline_20261114T174057_cdbbb12d.txt
E:\Code\Unity Hub\Code\CoupleJudge_local_archive\btwn_f_acl_pre_hardening_20261114T204351_157dc96a.txt

项目原有启动/备份脚本：
E:\Code\Unity Hub\Code\CoupleJudge\backend\start-local-persistent.ps1
E:\Code\Unity Hub\Code\CoupleJudge\backend\backup-local-persistent.ps1
E:\Code\Unity Hub\Code\CoupleJudge\backend\run-scheduled-backup.ps1
```

任务名称：`BTWN-Daily-SQLite-Backup`（每日 20:00）、`BTWN-F-Verified-Sync`（每日 20:30）；后者按 `Cui`/Interactive/Limited 注册。账户需保持登录，电脑须开机，F USB 盘需连接。旧 `F:\工作\Code\Unity Hub\Code` 是历史项目存档，不作为本流程默认恢复源，也不得删除。

## 3. 基线可用恢复点（2026-11-14）

- 首选**已完成验证的示例备份**：`F:\Code\BTWN_Backups\Daily\btwn_auto_20261114T144542Z_78b2b9839f04.sqlite3`。
- 对应 SHA256：`CB3BC4FA15AF6C5EB1F43EB2B10D277C8D50A4FDBB820CBFA9A0DB5227B3438D`。
- 第二个已验证备份：`btwn_auto_20261114T121500Z_15754ff1c56b.sqlite3`（当时与 14:45 版本字节哈希一致）。
- E 盘另有 `btwn_auto_20261114T114804Z_c0d1f856662a.sqlite3`，但没有匹配的计划任务成功日志；**不得误当作已认证恢复点，不得删除，必要时单独取证**。
- 本示例哈希**仅适用于上述历史文件**。新备份必须以其配对成功日志所记录的**该文件专属** SHA256 验证，不能机械套用旧哈希。
- 文件名的 UTC 时间戳不等同于最后一次应用写入时间，也不代表之后的真实数据已经全部备份。

## 4. 事故处理流程（先检查，再申请恢复）

### 4.1 确认故障和阻止进一步损失

1. 记录事故时间（Europe/London 与 UTC）、异常描述、受影响磁盘、服务及相关脚本输出；不要贴出敏感的用户数据、微信凭据、Bearer token。
2. **不运行** `Start-ScheduledTask`、`-Sync`、`-Backup`、数据库升级脚本或批量清理来“试试看”；先找出问题原因。
3. 如数据库或应用仍在写入，恢复前须明确决定是否需要受控停写/维护窗口，**不得未经审批直接结束服务或切换连接**。
4. 禁止对疑似损坏的活动 DB 做 `Copy-Item -Force` 覆盖、重建结构、`VACUUM`、自动修复或删 WAL 文件。
5. 发生 F 盘离线：首先保全 E 盘当前备份和日志；F 恢复联机后检查盘符和物理盘身份，再执行脚本只读检查，确认正常后再评估补同步。不要改变原 E 盘 20:00 任务。

### 4.2 选择恢复源（须通过全部闸口）

- 来源位于预期的 F 盘独立物理磁盘，路径在 `Daily` 下，文件是常规文件而不是 symlink/reparse point。
- 存在匹配的运行成功日志，日志中 `RUN_STATUS: SUCCESS`、`BACKUP_VERIFICATION: PASS`、记录的备份文件名/哈希与恢复源一致；无 `.partial` 残留或锁冲突。
- 文件实际 SHA256 与对应日志相符；文件可被 Python SQLite 以只读方式打开并通过 `PRAGMA integrity_check`、`foreign_key_check`。
- 有效日期和允许丢失的业务数据范围由事故负责人确认；若有多份，**优先选择最新的经完整验证且业务上合适的恢复点**，不盲选文件修改时间最大的文件。

**任何一项失败即 STOP，不删除、覆盖或“修复”原件。**

### 4.3 已验证的隔离恢复方法

1. 在 `F:\Code\BTWN_Backups\Restore_Tests\` 创建**唯一命名**的测试副本；先用 `.partial` 临时文件复制，校验 SHA256 后改名为 `.sqlite3`；绝不覆盖已存在文件。
2. 在**副本**上执行只读 SQLite 检查：`integrity_check` 必须 `ok`；`foreign_key_check` 错误数必须为 0；项目目前基线表数为 11（未来 schema 升级后需按真实版本更新）。
3. 使用当前项目虚拟环境 Python + SQLAlchemy 模型，对 `Base.registry.mappers` 中的各注册模型进行 `select(model).limit(1)` 只读检查；当前已验证 **11/11**。不要输出实际用户记录。
4. 将引擎连接严格限定为副本的 SQLite URI：`?mode=ro&immutable=1`，并使用 `PRAGMA query_only=ON`；不要对**活动数据库**使用 `immutable=1`，因为它可能忽略 WAL。
5. 对隔离恢复副本，用 FastAPI `TestClient` + 隔离 `get_db` 依赖覆盖进行**只读 HTTP 测试**。当前验证：`/health` 200、无 token 的 `/api/v1/decisions` 401、受控身份读取 `/api/v1/couples/me` 200、决策列表 200、决策详情 200；**5/5 PASS**。
6. 清理应用依赖覆盖，释放 SQLAlchemy 引擎；测试副本重新计算 SHA256，要求与原恢复源一致。
7. 如果 SQLAlchemy 查询、HTTP 检查或副本哈希不通过，立即停止，保留副本供分析，不要启动真实服务或迁移真实库。

**说明：** 此处的 5 项 HTTP 测试只验证模拟认证身份下的指定读取路径；
`GET /health` 本身不访问数据库，**不能**单靠它判断数据库已恢复；
`TestClient` 是进程内测试，**不**等同于真实网络环境或真实微信登录。

### 4.4 真正的故障切换（尚未批准/尚未演练）

以下流程属于未来受控变更，不是现在可直接执行的脚本：

1. 由负责人批准恢复点、预期丢失时间窗口（RPO）、预计停机窗口（RTO）、可用的安全目标磁盘和回退方法。
2. 在**健康的独立恢复环境**准备可运行的已锁版应用、依赖、最小权限凭据和新数据库路径；不在活动目录上原地替换。
3. 先在该环境中做只读数据库、ORM、HTTP 读取及受控认证测试；再在**合成数据/隔离账号**上测试业务写入。未经授权不得向真实用户数据写入测试记录。
4. 记录旧服务停止时点、旧数据库及 WAL/SHM 处理方案、数据库来源哈希、新服务连接目标及部署回退快照。
5. 经明确授权后才执行连接切换或恢复至新路径。若生产部署已从 SQLite 变为 MySQL，必须使用另行审定的迁移/恢复手册，**不可把 SQLite 文件直接当作 MySQL 数据库**。
6. 切换后验证真实认证、不同情侣的权限隔离、结果修订/私人反馈/爱情银行一致性及服务连续性；有异常立即停止扩大流量并按审批好的回退方案处理。
7. 记录实际恢复耗时、丢失窗口、检查结果和负责人签字；只有这类真实受控演练后，才考虑标记完整灾备演练 PASS。

## 5. 故障与处理矩阵

| 情况 | 初步动作 | 严禁操作 |
|---|---|---|
| F 盘断开或盘符变化 | 保留 E 盘备份，核对 USB 物理磁盘；联机后 `-CheckOnly` | 修改 E 原任务、假定旧 F 备份是最新 |
| E 盘活动 DB 读取失败 | 先停写风险评估，再从 F 最新**已验证**恢复点隔离演练 | 覆盖活动 DB 或删 WAL/SHM |
| 当日 20:00 E 任务失败 | 查独占锁、日志、Task Scheduler 返回值；保留旧备份 | 把旧备份误报为当日新备份 |
| 20:30 F 同步失败 | 保留 E 成功备份；读新任务日志、F 离线/空间/时间窗 | 自动清理文件、静默跳过失败 |
| `.partial` 或锁文件 | 暂停操作，人工确认形成原因及相关进程 | 直接删除锁或 `.partial` |
| SHA256 不符 | STOP；核对日志、原件和介质健康 | 覆盖同名文件、绕过校验 |
| SQLite `integrity_check` 非 `ok` | STOP；尝试另一个已验证备份在隔离区重测 | 在唯一备份上执行修复/迁移 |
| ORM/HTTP 读取失败 | STOP；核对应用版本、表结构和测试依赖 | 修改现行 E 数据库配合测试 |
| 磁盘空间不足 | 发出人工告警并评估容量 | 自动删除历史备份 |
| 数据泄露/密钥暴露 | 按事故流程隔离访问并评估轮换凭据 | 将数据库、微信密钥或 Token 提交 Git |

## 6. 安全只读巡检命令（可在 Windows PowerShell 5.1 执行）

```powershell
$repo = "E:\Code\Unity Hub\Code\CoupleJudge"
$archive = "E:\Code\Unity Hub\Code\CoupleJudge_local_archive"
$fBackup = "F:\Code\BTWN_Backups\Daily\btwn_auto_20261114T144542Z_78b2b9839f04.sqlite3"

# 只读：检查工作区、本地任务状态、已知恢复源
 git -C $repo status --short --branch --untracked-files=all
 Get-ScheduledTaskInfo -TaskName "BTWN-Daily-SQLite-Backup" -TaskPath "\"
 Get-ScheduledTaskInfo -TaskName "BTWN-F-Verified-Sync" -TaskPath "\"
 Test-Path -LiteralPath $fBackup -PathType Leaf
 Get-FileHash -LiteralPath $fBackup -Algorithm SHA256
 Test-Path -LiteralPath "$archive\f_drive_sync_logs" -PathType Container

# 只读；调用前请确认 F: 是实际 USB 目标，且两份本地脚本 SHA256 未改变
# & "$archive\btwn-sync-to-f.ps1" -CheckOnly
```

**重要：** 2026-11-14 的示例路径/哈希不是未来任意备份的恢复点选择规则。`Get-ScheduledTaskInfo` 的 `LastTaskResult: 0` 只说明任务进程层面的结果；**还须有当日新备份成功记录与 F 同步后完整校验**。

## 7. 剩余风险与待验收清单

- [x] Step 30.6E-4C：首次 20:00 E/20:30 F 无人值守周期已于 2026-11-14 执行，两任务返回码0、20:39 `BACKUP_HEALTH: PASS`、3/3配对且 pending=0；单独逐行审阅全部原始运行日志标识尚未记录。
- [x] Step 30.6F-4D.2B/2C：F专用备份目录 ACL 加固及非管理员账户普通读写探针通过，原始数据库和8个备份/日志文件内容哈希未变。
- [ ] **ACL 加固后的下一次无人值守周期**：正常 20:00/20:30 任务执行后，再核对当日新备份、新成功日志、`BACKUP_HEALTH: PASS` 及 pending/partial=0。不能以加固前的自动任务 PASS 替代。
- [ ] **历史 ACL 恢复可用性**：最新权限基线 `btwn_f_acl_pre_hardening_20261114T204351_157dc96a.txt` SHA256 `41369D7102F144EAB209FB4AFC6E5C8F3120AA55C1D418933878FF094AEBC3AC`；仅保存 DACL，不能据此声称完整回滚已演练。
- [ ] Step 30.6F-1B：30 天 E / 90 天 F 的保留周期仅为**草案**；现阶段自动清理禁用，所有历史文件保留。
- [ ] 定义实际 RPO/RTO；每日 20:00 E / 20:30 F 的计划不能保证每次都成功，更不能保证 F USB 离线时最新数据可恢复。
- [ ] 正式恢复演练：停写/维护、独立环境启动、隔离用户认证、业务读写、回退、实际故障时长、负责人签核。
- [ ] 安全与隐私：备份加密、密钥恢复、用户注销/删除后的备份保留、USB 离线存放与异地副本、持续 ACL 漂移监测和主动告警。F 专用目录 ACL 已加固，但 F 根目录仍存在其他历史权限配置；不要整体修改 F 根目录。
- [ ] 时间/运行边界：延迟补跑、夏令时、账户注销登录、F 盘失联、原 E 任务失败的 fail-closed 结果。
- [ ] 依赖告警：测试曾出现 `StarletteDeprecationWarning`；只作为依赖升级待办，不影响本次 5/5 测试结论。
- [ ] 主项目 V1.0 P0：真实认证跨账号 IDOR、全流程双机 E2E、弱网/双 POST、SQLite→MySQL 迁移、正式部署/微信合规/隐私/内测/RC 均未完成。

## 8. 事件/演练记录模板（禁止填入个人数据）

```text
INCIDENT_OR_DRILL_ID:
DATE_LOCAL_AND_UTC:
OPERATOR:
APP_GIT_COMMIT:
APP_VERSION:
SOURCE_DISK_AND_PHYSICAL_ID:
BACKUP_FILENAME:
EXPECTED_HASH_FROM_MATCHED_SUCCESS_LOG:
ACTUAL_BACKUP_SHA256_MATCH: PASS / FAIL
SQLITE_INTEGRITY_AND_FK: PASS / FAIL
ORM_MODEL_READ: PASS / FAIL
FASTAPI_ISOLATED_HTTP: PASS / FAIL
REAL_AUTH_OR_NETWORK_TEST: NOT_RUN / PASS / FAIL
F_SYNC_SCHEDULED_RUN: PENDING / PASS / FAIL
RPO_MEASURED:
RTO_MEASURED:
ANY_LIVE_DATABASE_WRITE: NO / YES (explain approval)
ROLLBACK_PLAN_REFERENCE:
INCIDENT_RESOLUTION:
OWNER_APPROVAL:
```

## 9. Handover 决策

1. **Step 30.6F-2B.2：PASS（限定 HTTP 读取测试）**。
2. **Step 30.6F-2C：本操作手册已起草；尚未在真实事故中演练**。
3. E 盘活动数据库、原 E 计划任务和已有 E/F 备份保持不变；仅记录已验证证据和后续操作规范。
4. Step 30.6F-3 只读监控器与首轮联合验收已完成，**持续自动告警尚未部署**；后续先验收 ACL 加固后的下一次无人值守 E/F 周期，再按审批实施留存、加密、离线备份等改进。没有明确授权，不自动修改/删除任何历史备份。
