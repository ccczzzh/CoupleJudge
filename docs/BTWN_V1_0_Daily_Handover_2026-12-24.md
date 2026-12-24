# BTWN V1.0 — 2026-12-24 scoped development handover (Draft)

固定原 Main `4dcfe537b687dcaf52f2f43c95d1867864861056`。当前交接是公开摘要；私有原始证据仅保留在获准私有渠道。2026-12-23～24：Owner 在获准的临时 AWS 双 Project 专用 Linux 空机中完成网络、镜像首启、身份与管理窗口限定实机验收；退出状态及退出三项过程证据均获独立 PASS_SCOPED。两台演练实例、根卷/ENI 和专用网络截至 2026-12-24 17:12:31 UTC 均已退出，未触碰账号默认资源；本次 48h 期限未延长。账单/额度实际回读仍待提供，不宣称零费用。R2 软件制品完整性、R3 防启动设计、R4 原件与限定实际预检已通过对应范围审查；未实际安装软件/启动服务/加载镜像/运行 DB。限阅证据及固定身份仅在获准私有审查渠道保存，不在公开仓复制。

## Five actual non-activating candidates

[执行台账](security-privacy/CJ_P0_26_Ten_Step_Offline_Log_20261220.md#2026-12-24aws-非激活五步候选及退出登记) and [canonical TODO](../TODOLIST.md).

| 步骤 | Draft | 固定 HEAD | 新增定向开发自检 |
|---|---|---|---|
| 1 | [#192](https://github.com/ccczzzh/CoupleJudge/pull/192) | `1665f936e2cbf6bc2435f2ac856c06e3ee104c06` | 8/8 exit 0 |
| 2 | [#193](https://github.com/ccczzzh/CoupleJudge/pull/193) | `ff15d235bc23a4db305eacaf8e990456c6994f82` | 7/7 exit 0 |
| 3 | [#194](https://github.com/ccczzzh/CoupleJudge/pull/194) | `c38ab0d4492739d1583ea840cfbbce3960fd2617` | 9/9 new methods exit 0 on 3.12.16; same 9/9 on target-compatible local 3.13.5 (not cumulative), AST 2/2 |
| 4 | [#195](https://github.com/ccczzzh/CoupleJudge/pull/195) | `f3892a9476d34c5af0a6dde7f80b665e0a984c8d` | 13/13 exit 0 |
| 5 | 本 Draft 的集成候选 | 以实际 HEAD/Tree 为准 | Python 3.12.16 与 3.13.5 同一五例各 5/5 exit 0，不累计 |

实际新 Guest 的独立身份、全量依赖闭包与四个 unit 初始状态、可信安装/全程 no-start 验收、独立审核及 Owner 实际一次性授权的真实来源与原子消费、双主机可信启动/同连接/独占写入/TOCTOU、实际镜像加载与 build、#105 固定源 staging/真实 Helper、可信 SQL/CLI/Exec、隔离 SFTP/备份恢复、迁移与 G02 均继续 HOLD。既有 Hosted Run/Environment 约束不能伪造为 AWS 身份；B4 历史镜像 pin 不换不绕过；主机均已退出，禁止未经单独批准创建新资源。

## Closeout controls
- Canonical documents: this draft includes proposed TODO/ledger/effort/chronology/LL/Registry sync; NOT merged, independent review pending; closeout PENDING.
- Handover: draft recorded with exact earlier candidate identities and current restrictions; main handover remains historical until authorized merge; PENDING.
- Source checkpoint/local snapshot: exact Git candidate branches generated; no approved separate E-drive/Windows checkout verification, PENDING.
- Remote recovery and backup: actual limited private exercise exit evidence preserved; not a database backup/recovery or final receipt, PENDING. Do not mark daily closeout COMPLETE or operate protected resources.

P0-26 OPEN；STEP-01/02 PARTIAL_BLOCKED；RUNTIME_AUTHORIZATION HOLD；G02 BLOCKED；CI_PASS NOT_ESTABLISHED；R2E HOLD/NOT_ACCEPTED；FIFO NOT_RELEASED；P0-28/P0-29 OPEN；G04/G05 OPEN；V1 NO-GO。 64–109 / 70–121 h 条件预测；实际 UNKNOWN、预算 TBD。新增离线候选及空机退出无可量化现场工时扣减依据，不机械扣减。

Do not re-create EC2, issue Grant, install/activate services, access protected local engine, enable/trigger Actions, run Docker/MySQL/SQL, migrate, restore, release FIFO, or deploy. Next ready action only independent incremental review of fixed draft candidates. Any fresh exercise requires a separate approved identity, cost, time and exit plan; no inheritance of old live evidence or permissions.
