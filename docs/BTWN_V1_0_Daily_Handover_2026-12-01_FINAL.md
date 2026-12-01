# CoupleJudge / 之间 · BTWN — Daily Handover 2026-12-01 FINAL

日期：2026-12-01（Europe/London）。**DAILY_CLOSEOUT=COMPLETE（CJ-STD-001 v1.5 四项日终资产范围） | V1_NO_GO | G02_S2_P0_OPEN | F5C2_READ_TIMING_RISK_OPEN**。最终本地文档同步仍待 owner 实测。业务阶段：**RESUME-04A.2-A-R3-P2 — PENDING / EXECUTION_NOT_AUTHORIZED**。本文件补充并取代当日阶段性交接的当前状态，不改写历史 [12-01 EOD 阶段性交接](BTWN_V1_0_Daily_Handover_2026-12-01_EOD.md) 或 [11-30 EOD](BTWN_V1_0_Daily_Handover_2026-11-30_EOD.md) 的原有 INCOMPLETE 记录。日终 COMPLETE 仅指四项规定的日常资产保护和文档验收，不表示完整项目灾难恢复、数据库恢复或发布通过。

## 1. 四项日终验收

| 项目 | 状态 | 证据及限定 |
|---|---|---|
| 1 主TODO及LL/registry对账 | PASS | LL v3.11、registry v1.40（178 records）；今日全部已报告错误及实际复测记录，原 R1 失败及未知原因保留；远端文件回读验证。 |
| 2 Daily Handover | PASS | 本最终交接，保留阶段性交接；远端精确回读。 |
| 3 审核新增资产独立 checkpoint | PASS（批准范围） | 八个独立分支，199个代表文件；批准范围内容审阅及远端验证通过。未批准、未充分审核、敏感或不适宜远端保存内容全部明确排除并本地保留，不声称所有内容均经全面审阅或适合上传。 |
| 4 E盘及GitHub资产恢复 | PASS（冻结字节范围） | R2 FINAL ASSET GATE PASS_SCOPED；2962/2962冻结条目已实际恢复证据对账，18额外证据文件另行恢复；本地快照同盘，无独立物理盘保障；数据库恢复 NOT_TESTED。 |

四项规定均有已验证的指定范围结果；签核不解除既有数据库风险操作前置门禁。最终本地 main 同步是文档交付复核，未取得 owner 实测前不宣称已同步。本日没有业务源码合并、Docker 资源变更、数据库操作、删除或 F 盘访问的报告。

## 2. 今日最终资产对账

| 项目 | 数量 |
|---|---:|
| 冻结库存 | 2962 |
| GitHub 来源实际隔离恢复路径 | 2263 |
| 其中具直接路径或远端索引 | 2247 |
| 其中16条敏感恢复映射仅本地 | 16 |
| E盘同盘普通文件快照及隔离恢复 | 697 |
| E盘同盘嵌套目录快照及隔离恢复 | 2 |
| 未处置冻结条目 | 0 |
| 额外审核证据快照及隔离恢复（不计冻结库存） | 18 |
| 嵌套内部文件及目录（不重复计入冻结库存） | 1102 / 536 |
| 新增未登记条目（R2扫描范围） | 0 |

R2 验证历史10份远端恢复清单指纹和行数，近期远端及本地恢复清单的相关字段及891条剩余路径集合，并复核当前冻结库存及新增证据；不是重新执行全部2962项实际恢复。历史普通文件实际恢复、嵌套目录实际恢复来自 owner 本地报告。GitHub 八分支及四索引于最终文档事务独立核实。100% 指冻结库存的字节恢复证据覆盖，不是全项目、完整文件系统元数据或独立灾难恢复率。

### 独立 checkpoint（非累计，全部保留）

| 分支后缀 | Commit | 文件 |
|---|---|---:|
| batch01 | 2edc97f2e67f81e860badcdb8ac08a7777a40086 | 5 |
| batch02 | 4d2117ff9b9f8d76ad1ea25a7c61a66e5df16251 | 18 |
| batch03 | 40d05c1a7d6daa0c3de2cde57810676e0262c745 | 38 |
| batch04 | a79b4c5dd5f70ec34cd0e7e807e12c623350374c | 28 |
| batch06 | 9c3fe4135a631a6d9953a829f323c6bd40d8f1e9 | 16 |
| batch07 | c0dadd631e0740e3179876c597bc4dd1bdee0d76 | 3 |
| batch12 | 435195a06beef949f7eeb180fc474d1bf504c182 | 38 |
| batch14 | 5efeb14f52781f25005e8381908ec64f00462a8a | 53 |

统一前缀 checkpoint/2026-12-01-assets-。历史源码/脚本只存档，不授权执行。四份远端索引：[Batch08](recovery/DUPLICATE_RECOVERY_MAP_2026-12-01_BATCH08.json)、[Batch10](recovery/RECOVERY_MAP_2026-12-01_BATCH10.csv)、[Batch12](recovery/DUPLICATE_RECOVERY_MAP_2026-12-01_BATCH12.json)、[Batch14](recovery/DUPLICATE_RECOVERY_MAP_2026-12-01_BATCH14.json)。Batch06历史六条映射保留但不与Batch08重复计数。恢复固定 commit:path 的原始 blob 到 E 盘隔离目录，以 SHA256 验证，禁止用可能转换换行的 Git archive 替代原始字节提取或覆盖原件。

### 本地证据及明确排除范围

从 [Baseline Registry](BASELINE_REGISTRY.json) 查找稳定 key、相对 object 和 SHA256；CoupleJudge_Recovery_Verification 路径相对于项目 root.parent。下列内容留在 E 盘，不原样上传 GitHub：Batch15登记697个冻结普通文件（含612既有哈希、85新增哈希），18份额外审核证据、16条敏感映射的台账；Batch17两个嵌套目录及完整内部 Git 元数据。每项本地普通文件具有保留理由、指纹、快照及恢复字段。未充分审核内容采用保守排除，不等于认定均含秘密或均完成内容安全审核。依赖/缓存排除规则维持；冻结库存不等于全盘所有文件。禁止删除历史原件、快照和失败证据。

- ASSET_CHECKPOINT_BATCH15_LOCAL_RETENTION_MANIFEST：93d32d8224eda577bdf6b7c5a1d2d886b51d78490bf1e344afc0bbf04eb7afd4；同盘715/715文件，131620400 bytes；同目录 LocalSnapshot / RestoredFiles。
- ASSET_CHECKPOINT_BATCH17_NESTED_RESTORE_MANIFEST：da123f6df2f0d0483c66d68422f285eb9cb299c54a621bc0f3d8720ce1fd6fdb；1102/1102文件，14108496 bytes；DIRECTORY_MANIFEST 与 LOCAL_REPOSITORY_PATH_MAP 定位536个目录、两个原始根及 LocalSnapshot / RestoredRepositories。
- ASSET_CHECKPOINT_FINAL_GATE_D1_DIAGNOSTIC：1a963f22c65844b0792fe252924e4f37190f52824b77116ddc01e2d3a0a0498e；九项只读查询，D1时点源 exited、活动使用者0。
- ASSET_CHECKPOINT_FINAL_GATE_R2_ACCEPTANCE：f0ca8193c24aca04c5621f5c1609a43a2696b25ad1f317043e46f6b9e4135c50；最终验收报告路径 CoupleJudge_Recovery_Verification/FINAL_ASSET_GATE_R2_20261201_200517_5ace83b6/FINAL_ASSET_ACCEPTANCE_R2.json。

本地报告指纹源于 owner 实测，未由连接器独立读取原文件。E盘同盘副本无独立物理磁盘故障保障；文件ACL、嵌套Git对象语义、完整项目运行和数据库一致性/恢复均未验收。

## 3. 今日错误及风险

LL v3.11：022/023/024/025/026 均 RESOLVED_SCOPED。027 原综合 R1 inspect 失败即时登记，原 wrapper 缺精确命令、退出码、stderr；D1 九项分项查询 exit0，R2 文件独立门禁 PASS_SCOPED。027 原始原因 UNKNOWN、NOT_REPRODUCED，工作流纠正实测通过，不冒称原故障根因解决。历史001/002/007/009/010/014/015/018风险不变。LL_PRECHECK PASS（文档与用户报告核对）；LL_ERROR_RECORD UPDATED；LL_RETEST R2 PASS_SCOPED，原inspect NOT_REPRODUCED。Baseline Registry v1.40，178 records，无运行时 pin 变更。

D1 仅在该次观察确认原R1容器及镜像身份、卷绑定及卷元数据，源 exited、活动卷使用者0。R2 没有 Docker 实时重查。源持久卷内容、冷备份、实际独立数据库恢复、历史tmpfs数据丢失仍未解决。不以文件恢复或 metadata 证明数据库安全；不得在任何相关风险操作之前绕过一致性备份和独立恢复门禁。不执行原库启动、容器创建/删除、历史 helper 重启、源卷内容读写、安装/拉取。F盘已退出强制日备份政策，旧资产及记录保留，不访问或删除。

## 4. 下一次恢复入口

交接前文档 revision：main 0cd7a7f9fd821ab338403a8d425755666ec1b26d；registry blob abea93df54bf4c74d3b71587499ece99b64f206a；LL blob d6549ba99318483ff8a795c45c7ea782cb3092e5。最终 main 以本次后续 TODO commit 及远端实测为准。先读取当前 [TODOLIST](../TODOLIST.md)、本交接、[CJ-STD-001 v1.5](standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)、[LL](LESSONS_LEARNED.md)、[Registry](BASELINE_REGISTRY.json)，核对 revision 和现有本地证据，不重复已完成的冻结资产整套恢复。只对下一次新增或变化资产做增量验收。

初始 PowerShell 只读核对（不自动启动 Docker）：

```powershell
git -C 'E:\Code\Unity Hub\Code\CoupleJudge' rev-parse HEAD
git -C 'E:\Code\Unity Hub\Code\CoupleJudge' status --porcelain -uno
git -C 'E:\Code\Unity Hub\Code\CoupleJudge' ls-remote origin refs/heads/main
```

确认本地 tracked clean、main、origin 及精确远端 revision 后仅允许 --ff-only --no-overwrite-ignore 同步。下一阶段返回 RESUME-04A.2-A-R3-P2 离线runner准备（尚未编写及执行），先修订 [A-R3旧方案](BTWN_Recovery_R1_Cold_TAR_Acceptance_Plan_v1.0.md) 中 F 盘存储安排为 v1.5 E 盘安排，保留原方案历史及全部安全门禁；按11-30交接重核Docker当前状态、固定资源身份、网络与证据，差异先登记审核。不得把D1局部观察当完整运行基线或执行授权。后续 synthetic TAR、独立审批、源只读冷备份、独立实际恢复、目标库验证各自另批。V1仍NO_GO，业务进度不因资产验收上调。
