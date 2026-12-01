# CoupleJudge / 之间 · BTWN — Daily Handover 2026-12-01

日期：2026-12-01（Europe/London）。截至 Batch12 远端索引闭环的阶段性日终交接；尚未确认 owner 已结束当日工作。**DAILY_CLOSEOUT=INCOMPLETE | V1_NO_GO | G02_S2_P0_OPEN | F5C2_READ_TIMING_RISK_OPEN**。业务阶段仍为 **RESUME-04A.2-A-R3-P2 — PENDING / EXECUTION_NOT_AUTHORIZED**。今日范围为资产盘点、历史源码存档、隔离文件恢复、文档更新；无业务源码合并 main、无 Docker/数据库操作或 F 盘访问报告。若继续开发，须追加当日交接，不覆盖旧证据。

## 1. 下一次恢复入口

先读取当前 main [主 TODO](../TODOLIST.md)、本交接、[CJ-STD-001 v1.5](standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)、[LL v3.8](LESSONS_LEARNED.md)、[Baseline Registry v1.32](BASELINE_REGISTRY.json)。交接前固定 main 3f47ff872151f49b9b19ac541bb539811f1c5752，registry blob acc3edbc1ead9bef672d47a25a8fe2efbd2b0332（154 records），LL blob 55b5e12ae3f5fb6f1c3f097fcd385f92b8a1227d。后续以实际最新 main 为准，不把交接前 commit 当成最终 head。

本地首先在 PowerShell 做只读核验，输出简洁结果：

```powershell
git -C 'E:\Code\Unity Hub\Code\CoupleJudge' rev-parse HEAD
git -C 'E:\Code\Unity Hub\Code\CoupleJudge' status --porcelain -uno
git -C 'E:\Code\Unity Hub\Code\CoupleJudge' ls-remote origin refs/heads/main
```

确认 tracked clean、分支 main、origin 正确、远端固定 revision 后才允许 --ff-only --no-overwrite-ignore 同步。不得 reset/clean/force-push。后续先核验剩余资产和本地证据指纹，再集中筛选403份不同文档/测试证据；仅分享已确认非敏感候选，任何上传须单独审核。此后处理其他暂缓内容及两个疑似嵌套仓库，未经审批不遍历。若将开展业务准备，先按旧 [11-30 Handover](BTWN_V1_0_Daily_Handover_2026-11-30_EOD.md) 核对 Docker 当前环境及固定身份；Docker 不可用不自动启动，网络改变须登记；R1 备份和独立恢复风险未解决。A-R3-P2 尚未编写和执行，旧 A-R3 方案中的 F 路径须按 v1.5 单独修订和审批，不能直接运行旧脚本。

## 2. 今日实测资产保护（owner 报告及 GitHub 独立核实）

- CJ-STD-001 v1.5 生效：仅 E 盘 + GitHub，强制 F 日备份取消；旧 F 记录与资产保留不访问。16 条本地依赖/缓存排除规则生效，初次147294项降至2920候选。共享 .gitignore 未改；不视排除项为可删除。
- Batch09 冻结库存2962条目（2960普通文件及2个带 .git 标记的目录），237优先路径、2725其他条目。Batch11 对账2962/2962 PASS_SCOPED，历史2683个其他候选的精确路径集合未重建；冻结库存不含后续审核报告。
- 七个独立非累计 checkpoint 保存146份审核通过的代表文件（原六分支108份，Batch12 38份），各有 owner 独立远端原始 blob 及隔离恢复实测。Batch10 从 main/既有 checkpoint 恢复1950个其他路径、341份不同内容，1934条批准索引保存，16条敏感名称映射本地保留。Batch12 38份代表文件恢复113个路径，75条重复映射已保存并精确回读。
- 累计2184/2962原始路径实际恢复验证（73.73%）；2168/2962具直接远端路径或已存档索引（73.19%）；16条已实测恢复但敏感映射仅本地；778条目仍待处置。实际恢复以 owner 本地报告为依据，远端 branch/commit、索引 blob 已独立核实。上述比例不是业务开发或发布进度，不代表全项目或数据库灾难恢复。

| Checkpoint 分支末尾 | Commit | 直接文件数 |
|---|---|---:|
| batch01 | 2edc97f2e67f81e860badcdb8ac08a7777a40086 | 5 |
| batch02 | 4d2117ff9b9f8d76ad1ea25a7c61a66e5df16251 | 18 |
| batch03 | 40d05c1a7d6daa0c3de2cde57810676e0262c745 | 38 |
| batch04 | a79b4c5dd5f70ec34cd0e7e807e12c623350374c | 28 |
| batch06 | 9c3fe4135a631a6d9953a829f323c6bd40d8f1e9 | 16 |
| batch07 | c0dadd631e0740e3179876c597bc4dd1bdee0d76 | 3 |
| batch12 | 435195a06beef949f7eeb180fc474d1bf504c182 | 38 |

完整分支前缀 checkpoint/2026-12-01-assets-；各分支独立，禁止只保留最后一个。所有源码为历史存档，不授权运行。

远端恢复索引：[Batch08 13条累计映射](recovery/DUPLICATE_RECOVERY_MAP_2026-12-01_BATCH08.json)、[Batch10 1934条](recovery/RECOVERY_MAP_2026-12-01_BATCH10.csv)、[Batch12 75条](recovery/DUPLICATE_RECOVERY_MAP_2026-12-01_BATCH12.json)。Batch06 六条历史索引保留，不重复计数。Batch12 blob 3cd44ed61b3636cf31f199f57595f561f1fafd24，SHA256 b1df37b37da2d66d0a07251c7975fdd5621f4e7eb52e0902d129dda71118f377。精确恢复入口为固定 commit:path 的 raw git cat-file blob，独立 E 盘恢复目录，二进制写入及 SHA256 复查，禁止使用 git archive 转换原始字节或覆盖原件。

## 3. 剩余风险与恢复证据

| 待处置类别 | 冻结条目 |
|---|---:|
| 文档及测试证据（403份不同内容） | 439 |
| Batch12剩余39份源码（37预筛暂缓+2内容暂缓） | 80 |
| 此前优先/限制资产（81份不同内容） | 125 |
| 其他内容（30份不同内容） | 45 |
| 仅元数据登记（含2嵌套目录、日志、归档、审核证据） | 87 |
| 已有远端匹配但限制审核 | 2 |
| 合计 | 778 |

本地证据从登记库按 key 及 SHA256 定位：ASSET_CHECKPOINT_BATCH09_R2_INVENTORY（冻结其他资产）、CHECKPOINT_REVIEW_20261201_MANIFEST（237优先资产）、ASSET_CHECKPOINT_BATCH11_REMAINING_PATH_REGISTER / UNIQUE_CONTENT_REVIEW / METADATA_ONLY_HOLDS、ASSET_CHECKPOINT_BATCH12_SOURCE_REVIEW_REGISTER / CANDIDATE_MANIFEST / RESTORE_MANIFEST。恢复报告路径以登记库 relative object 为准，CoupleJudge_Recovery_Verification 在项目 root.parent 下。Batch12 恢复 CSV SHA256 d26efadf555295442974003b099594c8654dfbd9950cfa391351e841f15691c8，上传副本已独立复核。Batch10 本地16条敏感映射单独保留，不上传。其余 local-only 资产没有独立 E 盘故障保障；元数据登记并非内容备份。

数据库：沿用11-30最后已知状态（非今日实时核验）；旧 B5 tmpfs 重初始化、R1 源卷一致性及独立备份/恢复仍未解决。今天未执行数据库恢复、未停止/启动/重启 Docker，也无当前 Docker 状态独立核实。不得将历史源码文件恢复解释为数据库恢复。任何涉及易失数据库停止的操作前必须完成一致性备份及隔离恢复；不得盲目启动原库或历史 helper。

## 4. Lessons Learned 与基线

LL v3.8：今日 CJ-LL-022（Git 长路径及依赖噪音）、023（.NET 相对路径解析）、024（归档换行转换）、025（connector 内部错误）、026（非普通目录条目）均已即时登记、限定修复及复测 RESOLVED_SCOPED；原失败证据保留，025底层原因未知。026两个目录不遍历，原始首次失败路径未捕获。历史未关闭 001/002/007/009/010/014/015/018 不变。登记库 v1.32 154 records，运行时固定值未变。LL_PRECHECK 文档核对；新增错误按登记记录闭环；BASELINE_UPDATE 文档登记已实施；下一次运行前实际环境重新核查。不得将 owner 报告的本地指纹误称为全部远程重算。

## 5. 四项日终验收（v1.5 §7/9/10）

| 项目 | 状态 | 证据及下一步 |
|---|---|---|
| 1 主TODO及LL/registry对账 | PASS（文档范围；以提交回读为准） | 今日实际/失败/待办登记，LL v3.8、registry v1.32；保留旧记录。 |
| 2 Daily Handover | PASS（文档范围；以提交回读为准） | 本交接，历史11-30交接保留；最终本地同步仍需 owner 验证。 |
| 3 审核新增源码/脚本独立 checkpoint | PENDING（已批准范围 PASS_SCOPED） | 七个分支146代表文件已恢复验证；尚有未审核/暂缓资产，不宣称整体完成。 |
| 4 E盘资产及GitHub恢复 | PENDING（已测试2184路径 PASS_SCOPED） | 778条目待处置，16条本地敏感映射，两个目录内部未知，完整项目及数据库未验收。 |

**DAILY_CLOSEOUT=INCOMPLETE（2/4文档项、2/4范围未完全验收）**。允许记录未完成项后正常结束当日工作；不以文档完成代替独立保护。若仍在运行写入/数据库任务，先报告并确认，不自动停止或强制断电。下一次先处理未完成保护事项，业务门禁不变。

历史：[2026-11-30 EOD](BTWN_V1_0_Daily_Handover_2026-11-30_EOD.md)。本交接不覆盖前日五项日终记录及其原始 INCOMPLETE 状态。
