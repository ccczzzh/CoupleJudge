from pathlib import Path
import re

root = Path(r'E:\Code\Unity Hub\Code\CoupleJudge')
workspace = Path.cwd()
def read(name): return (root / name).read_text(encoding='utf-8-sig')
def write(name, value): (root / name).write_text(value.rstrip() + '\n', encoding='utf-8', newline='\n')
def section(text, start, end): return text[text.index(start):text.index(end)].rstrip()

estimate = '''## 进度与剩余工时估算

**V1.0 整体主观完成度约 80%–83%（沟通中值约 82%）**；沿用本次会话估算，不因后续逐字段验证上调。不是测试覆盖率、已消耗工时比例或上线资格。没有累计工时台账，无法给出精确完成百分比。今天约定的本地验证及追加项目已完成，但整个 Step 6.80.60 和生产验收尚未完成。

以一名熟悉项目的开发者使用 AI 辅助、保持 V1 范围、无重大架构返工为前提，按以下尚未完成的工作估算有效工程工时（包含设计、实现、调试与验证）：

| 剩余工作包 | 需要设计/实施的内容与完成条件 | 工时 |
|---|---|---:|
| 测试工程化与数据库兼容 | 将手动约束/恢复检查整理为可复跑测试；剩余表约束、字符集、时区、权限和回归差异有证据 | 8–14 |
| 独立迁移链与历史数据 | MySQL Alembic 初始及增量方案、目标防护、rowid 顺序映射、脱敏副本演练、失败恢复及核对 | 14–24 |
| 容器与云测试环境 | 真实 Uvicorn 网络启动、PORT/故障、版本固定、最小权限与密钥注入、网络和测试部署 | 12–20 |
| 并发与运维可靠性 | 多 worker/多实例、死锁与安全重试、Serverless 重连、持久备份和独立实例恢复、监控回滚 | 12–20 |
| 隐私与账户生命周期 | 注销解绑、数据归属/导出/删除、保留期限、授权边界、隐私提示及安全回归 | 16–28 |
| 前端与双机体验 | POST 已落库但响应丢失、弱网/重复操作、跨端会话、图标、输入边界、完整双机流程 | 10–18 |
| 发布准备与缺陷修复 | 平台资料和配置核对、发布清单、灰度/回滚演练、最终回归及文档 | 10–16 |
| **小计** | 七个工作包，不含未来 V2 功能 | **82–140** |
| 风险预留 | 环境配置、兼容问题和返工，避免视为固定交付承诺 | **20–35** |
| **规划总量** | 约 **100–175 小时**（精确加总为 102–175） | **102–175** |

每日有效投入 3 小时约需 34–59 个开发日；每日 6 小时约需 17–30 个开发日。备案/平台审核、用户提供资料、云服务开通等待及外部法律专业审查不计入工程工时，可能延长日历周期。未知缺陷或新增功能可能突破上限。完成迁移方案和首轮云测试后应重新估算；82% 不能用于反推剩余小时。
'''

design = '''## 已设计、已实现与仍需设计

| 领域 | 已形成的设计/实现 | 尚需设计或验收 |
|---|---|---|
| 产品语义 | A/B 为成员角色；独立方案；关键词加权建议仅持久化一次；completed 只表示已上报；双方认可且无异议才共同确认 | 弱网与异常反馈体验、发布前产品边界审查 |
| 修订与爱情银行 | 异议后原上报人按版本修订；CAS、旧评价归档、确认重置；当前有效共同确认只计一次 | 多实例、失败重试、真实网络中响应丢失 |
| 私密反馈与安全 | 私人评分仅本人可见、不参与推荐权重；风险场景走 safety_support；已有鉴权回归 | 全端点权限审计、注销解绑、数据保留/导出/删除、用户告知与平台配置 |
| 数据兼容 | SQLite 保留原类型；MySQL 方言类型和四个身份字段二进制排序；独立目标 URL 守卫 | 不用 UUID 冒充历史顺序；从只读 SQLite 副本保全 rowid，设计稳定顺序与校验清单 |
| 数据库迁移 | 独立 MySQL Alembic 目录及禁止执行的安全锁已实现 | 没有迁移版本；需设计初始/增量迁移、失败恢复、审批点；测试 create_all 不是迁移 |
| 容器/架构 | Python 3.13 slim、非 root、环境变量端口；微信云托管 FastAPI + Serverless MySQL 8.0 是当前候选 | 地域、主体和服务准入仍待核验；网络、凭证、预算、运维、生产容量和部署方案待落实 |
| 备份恢复 | 开发 SQLite 有历史隔离恢复记录；本轮临时 MySQL 同实例导出/恢复已验证 | 持久备份位置、加密、保留、独立实例恢复、RPO/RTO 实测；没有生产容灾验收 |
| V2 产品 | 猫咪法庭、挑战、情侣空间、照片墙、会员/买断等为想法 | 单独产品/隐私/支付/存储设计；不纳入 V1 工时或已实现功能 |

历史 `docs/deployment/BTWN_Step6_80_58_Production_Architecture_Plan.md` 中 PostgreSQL/地域内容为旧候选草案，不是当前执行指令；生产候选以较新的交接和个人主体架构评审为准。最终架构尚未批准上线，涉及平台或法律要求须实施前核验，不能引用历史文档替代核验。
'''

today = '''## 2026-10-29 新增实测证据

- Docker build、非 root 配置、依赖一致性和导入检查通过；TestClient 的 `/health` 返回 HTTP 200。尚未做实际 Uvicorn 对外网络服务验收。
- MySQL **8.0.46**：PyMySQL 和应用会话均连接成功；实际创建 **11 张 InnoDB 表**，四个身份/哈希字段实际 `utf8mb4_bin` 检查通过。
- 三项 MySQL 并发测试：推荐 **201+409**、首次结果 **201+409**、修订 **200+409**；修订 V2、历史 1、归档 2、爱情银行 0。复跑脚本实际执行 1+2 项测试，均 OK。
- 临时库逻辑备份恢复到同实例独立库；结构/数据稳定导出 SHA-256 一致；恢复后应用 ORM 读取通过。不是持久备份或异机容灾。
- `users` 两个身份字段大小写区分及唯一约束；认证会话 token 唯一、用户外键和过期时间 CHECK；情侣双方外键、状态和健康分数；邀请哈希唯一、状态及两个用户外键；决策四项 CHECK 和三个外键；评价 `(case_id,user_id)` 联合主键均完成所列样例验证。
- 约束测试使用专用 `btwn_test_constraints`，每次事务回滚后以新会话确认涉及表为空。外键清单共 21 条字段引用，仅上述部分已做负向测试。
- 最新**完整**后端回归仍是 **2026-10-28 的 223/223 OK（49.109 秒）**，今天未在 MySQL 上重跑全套，不把手动测试项追加到 223 中。
- 本轮验证未改业务代码、真实 SQLite、Alembic 锁，未部署、提交或推送。此次收尾仅更新文档。
'''

next_steps = '''## 下一次接续与边界

1. 先查看 Git 状态，识别本次未提交的文档；不要重复历史 13 文件提交，不自动 Commit/Push。
2. 若继续数据库检查，再查看容器状态。原 `btwn-mysql-test` 最后一次观察仍运行；数据目录是 tmpfs，关机/停止后可能丢失，不默认现场仍存在。
3. 下一个未完成的小项：`outcome_reviews` 的 confirmation/score/would_repeat CHECK 及两个外键；当前只验证了联合主键。不要重跑已完成的同项测试来堆进度。
4. 更优先的工程整理是将手动约束/恢复检查纳入可重复测试，再审查迁移方案与历史顺序设计；不得仅因测试通过而解锁 Alembic。
5. 今天已经结束，不自动开启下一轮开发、不创建付费资源；用户明确继续后仍按一次一条 PowerShell 命令等待输出。

下次第一条只读命令：

```powershell
git -C "E:\\Code\\Unity Hub\\Code\\CoupleJudge" status --short --branch --untracked-files=all
```
'''

cn=read('README.md'); en=read('README.en.md')
cn_head=cn[:cn.index('> **开发快照')]
cn_1=section(cn,'## 1.','## 3.')
cn_1=cn_1.replace('MySQL 并发、规则误判','多实例并发、规则误判').replace('MySQL InnoDB / 多实例事务验证','本地 InnoDB 三项竞争已通过；多实例待验收')
cn_4=section(cn,'## 4.','## 6.')
cn_4=cn_4.replace('本地 `main` 于 2026-10-29 同步至 `648201f`；文档整理分支为 `docs/refresh-status-20261029`','本次编辑前为 `main` / `f50a6b5`，工作区干净；未重新 fetch')
cn_4=cn_4.replace('MySQL 需要重新设计并验证备份与恢复。','本轮临时 MySQL 同实例恢复已通过；生产持久备份和独立实例恢复仍待设计验证。')
cn_status='''> **开发快照：2026-10-29（Europe/London）｜仍在 Step 6.80.60，未进入 6.80.61。**
> 本地 Docker 与 MySQL 8.0.46 的限定范围实测已通过；正式迁移、云部署及公开发布未完成。
> 最新完整后端回归仍为 2026-10-28：223/223 OK（49.109s）。本次不是 MySQL 全量回归。
> 文档编辑前 Git：`main`，HEAD `f50a6b5`，`main...origin/main` 无 ahead/behind；未 fetch，不声明远端实时状态。本次文档尚未提交。

'''
release='''## 发布状态与保护

小程序名称、头像、简介和工具→备忘录类目据此前交接已通过；备案此前缺有效身份证照片，本轮未查询后台，不宣称备案或审核完成。正式 MySQL 迁移、云资源、网络/密钥/监控、隐私生命周期、双机与丢失响应验收仍是发布阻断。

保留真实 SQLite、其历史和备份；不提交 `.env`、密钥、Token、真实私密内容、数据库、原始日志或前端构建产物。原 13 项后端改动已在历史提交 `fa66d8d` 核验，不重复提交。旧交接只作历史记录。

压缩 Logo `Designer_6_40-50KB.png` 已被 README 引用且在仓库内，真机实际引用和效果仍需确认。保留现有开发指令和 API 摘要，运行测试须确认隔离环境。
'''
write('README.md', cn_head+cn_status+cn_1+'\n\n'+today+'\n'+design+'\n'+cn_4+'\n\n'+estimate+'\n'+release+'\n'+next_steps+'\n[待办清单](./TODOLIST.md) · [最新交接与详细验收](./docs/CoupleJudge_DEV_HANDOFF_20261029.md)\n')

en_head=en[:en.index('> **Development snapshot')]
en_1=section(en,'## 1.','## 3.').replace('Real MySQL concurrency; rule misclassification','Multi-instance concurrency; rule misclassification').replace('MySQL/InnoDB and multi-instance transaction validation','Local InnoDB races passed; multi-instance validation remains')
en_4=section(en,'## 4.','## 6.').replace('local `main` synchronized at `648201f` on 29 October 2026; documentation branch `docs/refresh-status-20261029`','pre-edit branch `main`, HEAD `f50a6b5`; no new fetch')
en_status='''> **Snapshot: 29 October 2026 (Europe/London), Step 6.80.60. Step 6.80.61 has not started.**
> Local Docker and scoped MySQL 8.0.46 checks passed. Production migration, deployment and public release remain incomplete.
> Latest full backend regression remains **223/223 OK, 49.109s, 28 October**; today's checks are not a full MySQL regression run.
> Before this documentation edit: clean `main`, HEAD `f50a6b5`, matching the local `origin/main` tracking reference. No new fetch, commit or push was performed.

'''
en_today='''## Evidence added on 29 October

- Docker image build, non-root configuration, dependency consistency/imports and application import passed. `/health` returned HTTP 200 through TestClient; real Uvicorn network serving has not been accepted.
- PyMySQL and the application's SQLAlchemy session connected to isolated MySQL **8.0.46**. ORM creation produced **11 InnoDB tables**; all four identity/hash fields had the intended `utf8mb4_bin` collation.
- Three MySQL HTTP races passed: recommendation **201+409**, first outcome **201+409**, revision **200+409**. Revision persisted version 2, one history row, two archives and zero Love Bank rows. The standalone runner actually ran 1+2 tests successfully.
- A logical dump was restored into a separate database in the same instance. Stable schema/data exports had matching SHA-256 hashes, and application ORM reads matched expected counts. This is not durable backup or disaster recovery.
- Sample constraint checks passed for user identifiers, auth-session token/FK/expiry, couple FKs/status/score, invitation hash/status/FKs, decision status/score/choice/repeat/FKs, and the outcome-review composite primary key. Every constraint probe rolled back and checked the affected tables were empty.
- The FK listing contains 21 field references, not 21 completed negative tests. Detailed sample values and limits are in the latest handover.
- No application code, real SQLite data or Alembic lock was changed. No deployment or Git commit/push occurred in this session. Only documentation is now being updated.

## Designed and implemented versus still to design

| Area | Established design / implementation | Remaining design or acceptance |
|---|---|---|
| Product semantics | Independent proposals; one persisted suggestion; A/B are membership labels; reporting differs from mutual confirmation | Weak-network and edge-case UX, release review |
| Revision and Love Bank | Versioned reporter correction after disagreement, CAS, archived reviews, reset confirmations, count once | Multi-process failures, deadlocks, safe retries and lost responses |
| Privacy and safety | Private feedback excluded from recommendation weights; safety_support; existing authorization regressions | Account deletion/unlinking, ownership, export/retention/deletion, endpoint audit and platform privacy configuration |
| Database compatibility | Dialect-specific types and identifier collation; offline target guard | Preserve SQLite rowid history in a stable mapping, never invent timestamps or treat UUID order as history |
| Migration | Independent MySQL Alembic skeleton with active execution lock | No migration versions: design initial/incremental chain, approvals, recovery and reconciliation; create_all is only test setup |
| Hosting | Non-root Python container; WeChat Cloud Hosting + Serverless MySQL 8.0 is the current candidate | Region/platform eligibility, credentials, networking, budgets, observability and production capacity |
| Recovery | Historical isolated SQLite restore and today's same-instance MySQL logical restore | Durable encrypted backups, retention, separate-instance restore and measured RPO/RTO |
| V2 ideas | Cat Court, challenges, Couple Space, photos and monetization concepts | Separate product/privacy/storage/payment design; excluded from V1 estimates |

The older production architecture plan mentioning PostgreSQL is a historical candidate, not a current execution instruction. No production architecture has been approved for launch. Current platform and legal requirements still need verification before implementation.

## Progress and remaining effort

**Subjective V1.0 completion: approximately 80–83% (working midpoint 82%).** This retains the conversation's earlier estimate; individual constraint probes do not increase it mechanically. It is not test coverage, elapsed-effort accounting, or launch readiness. There is no complete time ledger.

Assume one developer familiar with this project, AI assistance, unchanged V1 scope and no major architectural rework. Estimates include design, implementation, debugging and verification:

| Remaining work package | Engineering hours |
|---|---:|
| Repeatable tests, remaining constraints and compatibility regression | 8–14 |
| Independent migrations, preserved historical ordering and rehearsal | 14–24 |
| Container runtime and cloud test environment, secrets and network | 12–20 |
| Multi-instance reliability, durable recovery, monitoring and rollback | 12–20 |
| Privacy and account lifecycle, export/deletion and access checks | 16–28 |
| Frontend, lost POST responses and two-device acceptance | 10–18 |
| Release preparation, defect fixes, final regression and documentation | 10–16 |
| **Subtotal** | **82–140** |
| Risk allowance | 20–35 |
| **Planning total** | **102–175 (approximately 100–175)** |

At 3 productive hours/day this is about 34–59 development days; at 6 hours/day, 17–30. Filing/review queues, user-supplied documents, provisioning waits and external legal review are excluded and may extend calendar time. New features or unknown defects may exceed this range. Re-estimate after migration design and the first cloud trial; do not infer hours from the completion percentage.

## Release gates and next session

- Profile/category approval is historical evidence, not filing or release approval. Earlier filing was missing acceptable ID photographs; the platform account was not rechecked today.
- Production migration, cloud resources, minimum-privilege credentials, real network service, persistent recovery, privacy lifecycle and final dual-device/lost-response tests remain open.
- The standalone PowerShell runner is outside the repository at `C:\\Users\\Cui\\Documents\\ChatGPT\\查理‘s AI尝试\\verify-btwn-mysql.ps1`. It adapts existing SQLite test setup in memory and runs three MySQL races; manual recovery/constraint probes are not yet integrated. Runtime image tags may change between runs; align the image and mounted tests before reuse.
- Original `btwn-mysql-test` was last observed running with isolated networking and tmpfs data. Restart/shutdown may lose the databases. Do not treat container-local dumps as long-term backups.
- Next unfinished small check: outcome-review confirmation/score/repeat constraints and its two FKs; only its composite key has been checked. Prefer consolidating probes into repeatable tests before expanding further.
- Keep the real SQLite database and MySQL Alembic execution lock intact. No automatic commits, pushes, migrations or paid cloud resources. Today's work is finished; resume only when requested, one PowerShell command at a time.

First read-only command next session:

```powershell
git -C "E:\\Code\\Unity Hub\\Code\\CoupleJudge" status --short --branch --untracked-files=all
```

The original 13 backend changes were previously verified in `fa66d8d`; do not repeat that commit procedure. Never commit secrets, private data, database files/backups or raw logs. The compressed README icon is tracked; actual mini-program use still needs checking.

[TODO list](./TODOLIST.md) · [Latest handover and detailed evidence](./docs/CoupleJudge_DEV_HANDOFF_20261029.md) · [Historical 28 October handover](./docs/CoupleJudge_DEV_HANDOFF_20261028.md)
'''
write('README.en.md',en_head+en_status+en_1+'\n\n'+en_today+'\n'+en_4)

todo='''# 之间 · BTWN — TODOLIST（2026-10-29 收尾）

仍在 Step 6.80.60。今天本地验证与用户追加项目已完成，不自动进入 6.80.61。`[x]` 仅表示所写范围通过，`[ ]` 表示未完成；没有标注完成的范围不可推定通过。

## 已完成，避免重复工作

- [x] 原 13 项后端变更已进入历史提交 fa66d8d；本次编辑前 main/f50a6b5 干净，与本地远端跟踪引用一致，未重新 fetch。
- [x] 既有核心流程设计和修订 CAS 修复；2026-10-28 全套隔离回归 223/223 OK，49.109s。
- [x] Docker build、非 root 配置、依赖检查和 TestClient 健康接口。
- [x] MySQL 8.0.46 实际连接、11 张 InnoDB 表及四个二进制排序字段。
- [x] 推荐/首次结果/修订三个 MySQL 并发场景；仓库外复跑脚本 1+2 tests OK。
- [x] 临时 MySQL 同实例独立库逻辑恢复、导出哈希一致、应用 ORM 读取。
- [x] users 两个身份字段：大小写区分、重复值拒绝。
- [x] auth_sessions：token_hash 唯一、用户 FK、有效与无效到期时间。
- [x] couples：双方 FK、三个合法状态/非法状态、健康分数 NULL/0/50/100 与 -1/101。
- [x] couple_invites：code_hash 唯一、状态、邀请人/接受人 FK 与空接受人。
- [x] decisions：四项 CHECK（status/score/final_choice/would_repeat）及三个 FK。
- [x] outcome_reviews：同一决策两位用户可各有评价，重复联合主键被拒绝。
- [x] 上述手动约束测试均回滚并确认涉及表清空；未修改真实 SQLite。
- [x] 中英文 README、待办和 2026-10-29 交接同步；本次仅文档，尚未提交。

## P0 — 下一轮本地工程工作

- [ ] 将手动约束与备份恢复探针整理为独立、可复跑测试；避免长期依赖源码字符串替换；保留日志并明确失败清理策略。
- [ ] outcome_reviews：confirmation、score、would_repeat 的 CHECK 和两个 FK；此前仅联合主键通过。
- [ ] 审查其余模型约束及必要的负向测试；包含归档、修订、条件、通知和爱情银行，不把 21 条 FK 清单误作全覆盖。
- [ ] MySQL 全量或明确差异的回归方案：时区、字符集/特殊字符、NULL、索引、事务隔离及权限。
- [ ] 实际 Uvicorn 网络启动、PORT、故障/日志及依赖版本固定；TestClient 通过不代替服务启动验收。
- [ ] 多 worker/实例 CAS、死锁/超时、有限且安全的重试语义。

## P0 — 尚需设计的迁移与生产工作

- [ ] SQLite 只读快照到 MySQL 的数据映射：rowid 历史序、旧 NULL 时间、行数与关联核对；不伪造日期。
- [ ] 独立 MySQL 初始/增量 Alembic 版本、目标防护、审批、备份和失败恢复。保持现有锁，禁止直接启用或复用 SQLite 历史。
- [ ] 在脱敏副本进行迁移演练并审查，不能用测试 create_all 冒充正式迁移。
- [ ] 云托管/Serverless 的区域与准入、环境隔离、最小权限、密钥管理、TLS/网络和预算告警；未创建生产服务。
- [ ] 冷启动/重连/休眠、容量、监控与部署回滚；评估实际费用后再批准付费资源。
- [ ] 持久备份、加密、保留期限、独立实例恢复与 RPO/RTO；今日同实例 tmpfs 恢复只是初步证据。

## P1 — 产品、隐私和发布

- [ ] 注销解绑、两人数据归属、导出/删除、保留期限及账户生命周期设计和实现。
- [ ] 完整端点鉴权/IDOR/私密反馈/会话撤销审计，微信隐私配置与用户提示。
- [ ] POST 已保存但回执丢失的真机验证；GET 恢复已有证据不能替代。
- [ ] 双机全流程、后台切换、输入边界、邀请轮询、分页、可访问性、Logo 实际引用与显示。
- [ ] 核实备案资料/当前后台状态；之前缺身份证照片，不能推定已批准；平台和合规要求实施前复核。
- [ ] 发布清单、灰度、回滚、最终回归；外部审核等待不算开发工时。

## V2+（不纳入 V1 工时）

- [ ] 猫咪法庭、挑战、情侣空间、纪念日/照片墙、Plus/买断与共享权益；另行设计产品边界、隐私、存储和支付。

'''
write('TODOLIST.md',todo+design+'\n'+estimate+'\n'+next_steps+'\n[详细交接与证据](./docs/CoupleJudge_DEV_HANDOFF_20261029.md)\n')

evidence=(workspace/'BTWN_MySQL_Validation_2026-10-29.md').read_text(encoding='utf-8-sig')
evidence=evidence[:evidence.index('## 建议后续顺序')]
evidence=evidence.replace('# BTWN 本地 Docker / MySQL 验证记录','## 详细验证记录（会话证据归档）',1)
evidence=evidence.replace('独立脚本：本文件同目录的 `verify-btwn-mysql.ps1`，位于项目仓库外。','独立脚本位于仓库外：`C:\\Users\\Cui\\Documents\\ChatGPT\\查理‘s AI尝试\\verify-btwn-mysql.ps1`；未复制到项目。')
evidence=evidence.replace('原手动测试容器 `btwn-mysql-test` 仍运行','原手动测试容器 `btwn-mysql-test` 最后一次观察时仍运行')
handoff='''# 之间 · BTWN — 开发交接（2026-10-29 收尾）

用户已明确今天结束。本次授权更新本地 README、README.en、TODOLIST 和交接文档；不代表授权提交、推送、部署或解锁迁移。旧 2026-10-28 交接保留历史事实，以本文件更新的现状为准。

## 接手必须知道

- 项目路径：`E:\\Code\\Unity Hub\\Code\\CoupleJudge`；私有仓库 `ccczzzh/CoupleJudge`。
- 文档编辑前读取到 `main` / `f50a6b5`，工作区干净，`main...origin/main` 无 ahead/behind。没有 fetch，不声称实时远端一致。
- 本次文档修改后工作区应有 README.md、README.en.md、TODOLIST.md、旧交接索引提示和新交接；未 Git add/commit/push。
- 仍为 Step 6.80.60，不因本轮通过自动进入 6.80.61；MySQL Alembic 顶层安全锁保留，versions 无执行版本。
- 最新完整回归是 10 月 28 日 223/223，不是今天执行，也不是 MySQL 全量测试。
- 不重复旧交接的“13 文件尚未提交”流程；这些已在历史 fa66d8d 中核验。当前文档旧写法中的 648201f/文档分支不再代表最新 HEAD。
- 一次一条 PowerShell 命令，用户贴回输出后再继续；不把多条待执行步骤一起交给用户。
- 真实 SQLite `backend/instance/couplejudge_dev.sqlite3` 及备份禁改，不把它挂进容器。真实秘密/用户内容/数据库不进 Git。

## 当前临时现场

原容器 `btwn-mysql-test` 最后观察仍运行，断网、无端口映射、tmpfs 数据；空 root 密码仅限此隔离测试。没有停止/清理原容器。若 Docker/电脑重启，不假定库仍在。

测试库：`btwn_test`（修订虚构数据）、`btwn_test_recommendation`、`btwn_test_outcome`、`btwn_test_restore`（修订库恢复副本）、`btwn_test_constraints`（11 表；每次约束探针已回滚其数据）。没有真实情侣数据。容器 `/tmp` 中的备份/校验文件不是持久备份。

仓库外脚本 `C:\\Users\\Cui\\Documents\\ChatGPT\\查理‘s AI尝试\\verify-btwn-mysql.ps1` 创建自己的随机命名容器和三个独立库；完成后删除该容器，不触碰原容器。复跑脚本只覆盖三个并发场景，不含手动恢复和约束探针。原 SQLite 测试文件只读挂载、内存替换初始化；未来源码变更后必须重新审查替换边界。

## 已设计的核心语义不可误改

两人独立提案；建议只生成并持久化一次。A/B 不是性别或胜负。completed 表示结果已上报，不是双方同意。mutually_confirmed 必须双方认可且无异议。异议后只有原上报人可按 expected_revision 修订；旧评价归档、当前确认和评分重置，爱情银行只按有效共同确认计一次。私人反馈仅本人可见，不影响建议概率。风险走 safety_support。旧 created_at=NULL 不造日期；UUID 排序不是 SQLite 原始行序。

'''
write('docs/CoupleJudge_DEV_HANDOFF_20261029.md',handoff+today+'\n'+design+'\n'+estimate+'\n'+next_steps+'\n'+evidence+'\n\n## 相关文档\n\n[中文 README](../README.md) · [English README](../README.en.md) · [TODOLIST](../TODOLIST.md) · [历史交接](./CoupleJudge_DEV_HANDOFF_20261028.md)\n')
old=read('docs/CoupleJudge_DEV_HANDOFF_20261028.md')
pointer='> **历史快照提示（2026-10-29）：**本页保留 10 月 28 日当时的事实；其中未提交、未构建、未做 MySQL 实测等状态已被后续工作更新。当前状态与下一步以 [2026-10-29 收尾交接](./CoupleJudge_DEV_HANDOFF_20261029.md) 为准，不执行本页过时的接手步骤。\n\n'
write('docs/CoupleJudge_DEV_HANDOFF_20261028.md',pointer+old)
print('Updated 5 Markdown documents; no application or database files changed.')
