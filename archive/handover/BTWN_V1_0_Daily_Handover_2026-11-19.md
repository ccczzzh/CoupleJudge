# 之间 · BTWN / CoupleJudge — 2026-11-19 开发交接（Daily Handover）

**记录日期：** 2026-11-19（Europe/London）  
**项目：** 之间 · BTWN（代码仓库 CoupleJudge），「让理解比输赢更重要」  
**私有仓库：** `ccczzzh/CoupleJudge`  
**截至最后一份 Windows 日志的阶段：** `STEP 05D.4.5Q6A`  
**今日最终结论：** **199 项分批限定回归通过（各批次 0 FAIL）；Q6A 11/11 PASS；V1.0 仍为 NO-GO。**  
**性质：** 本文件是交接、证据边界和排程估算；不是发布批准、独立代码审计或完整后端验收。

> **证据分级：** A = 已读取的 GitHub 主 TODO revF、2026-11-18 Handover、功能冻结与 05D 数据访问策略；B = 用户在 2026-11-19 逐轮粘贴的 Windows PowerShell 实测日志；C = 依据已有 TODO 的主观进度和工时估算。B 不能推导出远端仓库已合并 G01，C 不能当作精确工时统计。历史累计测试组可能有重叠，199 不等于 199 个互不重复的需求场景，也不等于代码覆盖率。

## 1. 今日结论（供下次 30 秒恢复状态）

1. **最后一项 Q6A：11/11 PASS。** 验证爱情银行 30/90 天窗口、历史排序、连续支持提示、异常/旧记录排除、隐私、暂停关系拒绝、只读无副作用。使用合成身份覆盖和 SQLite 内存库，**非真实 Bearer Token 验证**。
2. **截至今日累计 199 项限定测试通过。** G01 权限合成矩阵 83、Q1 44、Q2 18、Q3 17、Q4 8、Q5A 2、Q5B1 1、Q5B2 4、Q5B3 4、Q5B4 2、Q5B5 2、Q5B6 3、Q6A 11；每一批的最终修正版均获得 Windows 本地 PASS 证据。期间的 STOP/FAIL 已逐项诊断，不能隐去其历史。
3. **G01 仍未具备发行条件。** 隔离工作树中已有权限与解绑生命周期的草稿/测试，但正式解绑 draft 路由未注册、`0009_g01_unlink_lifecycle.py` 迁移仍处于故意禁用状态；不能视作完整的 G01 API/UI、近期重新认证与通知闭环，亦未完成全后端、真实微信双设备、MySQL 发布验收。
4. **业务源码未在今日 Q3–Q6 的测试修复过程中修改。** 对旧 HTTP/并发夹具必要时补合成成员映射，后续改用内存适配测试同步点，保留原始业务断言、写锁和 CAS 保护。**并不代表 G01 隔离源码已提交或合并。**
5. **最新 Windows Git 状态（来自 Q6A 日志）：** 主仓库 `HEAD 289eed5`，clean；G01 独立 detached/sparse 工作树 `HEAD 990e74c`，`29 modified tracked / 17 untracked / 0 staged`。与此前不同，main 已向前推进 6 个仅涉及 3 份文档的提交；不能把当前 main 与 G01 基线混为一谈。
6. **保护线保持有效：** 没有操作真实数据库、生产 API 注册、Alembic 迁移、外部网络、子进程、真实微信凭证、生产环境、Git commit/push/merge；未清理旧 TEMP/Worktree/备份。日志中的 LF→CRLF warning 和 Starlette `httpx` deprecation warning 当前均非本轮阻断原因。

## 2. 今天做了什么：逐阶段的可追溯结果

| 步骤 / 最终版本 | 实测结果 | 解决的问题 / 核心证据 |
|---|---:|---|
| G01 synthetic permission matrix | **83/83 PASS** | G01 限定权限与生命周期规则合成矩阵；仍是草稿/隔离阶段 |
| Q1 旧版安全规则 | **44/44 PASS** | 受影响旧安全逻辑的限定回归 |
| Q2-R1 绑定/决策/日期 | **18/18 PASS** | 为旧决策测试补权威当前成员关系夹具；未放宽权限 |
| Q3-R2 HTTP Token/IDOR | **17/17 PASS** | 3 项 logout/token + 14 项 IDOR；解决旧 Q3 Windows `socketpair` 拦截造成的 32 errors，后补旧夹具缺少 G01 成员映射导致的 11 failures |
| Q4 安全结果与顺序重试 | **8/8 PASS** | 危险内容不能通过结果接口绕过；正常结果可提交；重复推荐/结果 409；丢失响应可用 GET 读回 |
| Q5A-R1 并发推荐/结果 | **2/2 PASS** | 旧 barrier 位于 G01 `BEGIN IMMEDIATE` 写锁之后产生假死；改在真实写锁前竞争，均为 `201 + 409`，两个同步到达 |
| Q5B1-R2 双请求修订 | **1/1 PASS** | 修正旧测试监听错误模块，改为 SQL `BEGIN IMMEDIATE` 前观测；`200 + 409`、到达 2、V2、1 修订历史、2 归档、爱情银行 0 |
| Q5B2-R1 并发确认/反馈 | **4/4 PASS** | 有/无旧评价两种情形；每项 `201 + 409`、同步到达 2、一条评价，私人数据未被覆盖 |
| Q5B3 V1/V2 版本契约 | **4/4 PASS** | 旧 V1 确认/反馈 `409`、当前 V2 确认/反馈 `201`；顺序测试，非并发 |
| Q5B4-R1 V1 请求被 V2 超越 | **2/2 PASS** | 修订 `200`、旧确认/反馈 `409`、旧记录归档、V2 干净；修复 Windows CRLF 与 Git Blob 严格校验冲突 |
| Q5B5 归档先后顺序 | **2/2 PASS** | V1 确认/反馈先 `201`、修订后 `200`；最新 V1 数据归档、V2 不混入旧数据 |
| Q5B6 混合操作/双方确认 | **3/3 PASS** | 同人确认+反馈、异议+反馈均 `201 + 201` 且互不覆盖；双方同时确认均 `201`，仅生成 **1** 条爱情银行记录 |
| **Q6A 爱情银行洞察与历史** | **11/11 PASS** | 30/90 天、历史隐私和限额、连续支持统计、无效历史排除、暂停拒绝、只读不写入 |
| **合计** | **199 项 PASS** | 分批执行的次数合计；不同批次可能复用场景，尚非整库 `unittest discover` |

### 2.1 今日的故障、处理和经验（不是仍然失败的项目）

- **Q3 原版：** 无条件拦截 `socket.connect` 影响 Windows `asyncio` 内部 loopback `socketpair`，出现 32 errors；修复运行器后暴露 11 项旧 HTTP 夹具失败（合法情侣 404），只补合成 `CurrentCoupleMembership` / 绑定标记后 **17/17**。
- **Q5A 原版：** 测试把两个线程阻塞在持有写锁之后，只有 1 次到达、两个 HTTP 500；把屏障移到 `BEGIN IMMEDIATE` 之前，保留 CAS 断言后 **2/2**。
- **Q5B1 首次：** 并发返回已是 `200 + 409`、修订历史正确，但 hook 挂在错误 API 模块造成 `Arrivals: 0`；改监听 SQL 真正的写锁前事件后 **1/1**。
- **Q5B2 首次：** 包里把主仓库与 G01 工作树都限定为旧 HEAD，触发预检 STOP；只读复核发现主仓库已到 `289eed5`（与 `990e74c` 相比增加 6 个提交、仅 3 份 `docs/*.md`），保留**两套不同的固定 HEAD** 后 **4/4**。
- **Q5B4 首次：** Python 读取 CRLF 工作区文件与 Git LF Blob SHA 不一致、预检 STOP；仅允许严格整体 LF/CRLF 归一化，仍要求 Blob 匹配和前后物理 SHA256 不变，随后 **2/2**。
- **原则：** 不能为使测试“绿”而删除断言、绕开授权检查、关闭 G01 写锁或更改业务 CAS。旧测试夹具兼容性与真实业务缺陷应分开判定，STOP 不计 PASS。

## 3. 今日结束时的精确现场（下次不要猜路径/版本）

**主仓库：**

```text
E:\Code\Unity Hub\Code\CoupleJudge
HEAD 289eed5e93259f4d288a425355cd566e4680ece9
Commit: docs: add 2026-11-18 BTWN V1.0 handover with B7 regression and release blockers
Status: CLEAN（截至 Q6A Windows 日志）
```

**G01 隔离工作树：**

```text
C:\Users\Cui\AppData\Local\Temp\BTWN_STEP04_7938ba43dbf44b58bd196b2549d5ba4e\STEP05D3B_R2_d2cf589b0b14417fba32bb5adcbde5cf\STEP05D4_4A_G01_f7f48bd881fe4856bada5f7c9c3fd18f\wt
HEAD 990e74c417698ce2e8f616a88c51a94f881d805f
Mode: detached worktree, backend sparse checkout
Status: 29 modified tracked / 17 untracked / 0 staged
```

**解释工作树数字：** 29 项修改中含 G01 权限/服务源码和多个为兼容新成员模型而调整的**历史测试文件**；17 项未跟踪包含 G01 草稿 API、模型、Schema、服务、禁用的 `0009` 迁移、专项测试。**不要 `git clean`、`git reset --hard`、强制切换分支、清理 TEMP，也不要将 29/17 当作已提交代码。**

**运行环境与证据：** Windows PowerShell、Python 虚拟环境 `E:\Code\Unity Hub\Code\CoupleJudge\.venv\Scripts\python.exe`；本轮所有 HTTP 测试为 FastAPI TestClient + 内存 SQLite 或独立 TEMP 文件 SQLite。Q5A–Q5B6 并发专项真实使用独立 SQLite 连接/线程与写锁前同步点；不是公网负载或微信真实设备测试。最新 Q6A 沙盒：`C:\Users\Cui\AppData\Local\Temp\BTWN_STEP05D_4_5Q6A_sandbox`，保留，不覆盖。

**受保护真实位置（只列路径，不访问）：**

- `E:\Code\Unity Hub\Code\CoupleJudge\backend\instance\couplejudge_dev.sqlite3`
- `E:\Code\Unity Hub\Code\CoupleJudge_local_archive\database_active\btwn_e2e.sqlite3`
- `F:\Code\BTWN_Backups`、E/F 备份计划任务及 ACL

**安全状态：** `backend/app/main.py` 尚未注册 `g01_unlink_draft` / `g01_unlink_actions_draft`；`backend/migrations/versions/0009_g01_unlink_lifecycle.py` 仍禁止升级执行。存在 `g01_recent_auth.py` / `test_g01_recent_auth_contract.py` 草稿文件不等于近期重新认证完整接入或可发行。今天**没有**触发生产路线注册、迁移或部署。

## 4. 哪些工作完成了，哪些还没完成？

### 已有实质成果，但有明确限制

- **F01–F12 核心双人流程**：微信登录/会话、情侣邀请绑定、决策创建/应答、两人方案与理由、约束条件、关键词规则推荐、安全分流、最终结果与双方确认、V1→V2 修订、私人反馈、爱情银行、历史页面，已具备主要实现和多轮受控测试证据；**不等于 V1.0 真机/生产级整体验收**。
- **已批准隐私规则**：`paused` 保留受权双方对旧共同决策与本人反馈的有限只读（禁止新写入及爱情银行）；`unlinked` 撤销通过旧 case/couple ID 的共享资料直接访问；对方私人反馈永远不开放；解绑并不自动物理删除记录。
- **G01 权限草稿和高价值回归验证**：合成权限矩阵、Bearer/IDOR、写锁 CAS、修订/归档/反馈交叉竞态、历史爱情银行等较充分；但仍在独立 worktree，尚非注册 API/审核上线状态。
- **工程基础**：本地 E/F 备份与隔离恢复曾限定 PASS；历史 Taro 构建及双机只读体验有证据，但不等于生产 MySQL、真实全链 E2E 或正式灾备。

### 尚未关闭的发布阻断项（不能因为今天 199 PASS 而勾选）

| 优先级 | 待完成事项 | 当前缺口 / 最低闭环证据 |
|---|---|---|
| **P0 / G01** | 正式情侣解绑 | 解绑 API 路由注册、近期重新认证真正接入、操作确认/幂等/审计、通知/双端缓存刷新、异常回滚、成员权限即时撤销、UI、测试审查、迁移设计与批准；目前仍为 draft/disabled |
| **P0 / G02** | 正式账户注销 | 不同于 logout；服务端会话撤销、重登限制、身份核验、双端流程及数据处理 |
| **P0 / G03** | 本人数据导出 | 身份验证、字段级最小授权、另一方私人反馈隔离、格式/审计/错误处理 |
| **P0 / G04** | 删除/匿名化 | 共同数据权利、旧快照/缓存/备份保留、撤销访问与物理删除的区别 |
| **P0 / G05** | 隐私告知/合规 | 用户协议、隐私政策、数据用途/留存和适用平台/法律审查；必须与真实代码一致 |
| **P0-A** | 全后端回归及真实双账号 E2E | 原有受影响全部测试模块、真实微信 Android/iPhone 完整链路、跨关系/跨版本/旧 Token、弱网双 POST 与恢复；已知 18766 偶发双 POST 根因未完全关闭 |
| **P0-C** | MySQL 8.0 隔离验证与迁移 | 模型/DDL、外键索引、事务锁与 SQLite 差异、数据对账、回滚演练；生产迁移须单独批准 |
| **P0-D/E** | 发布基础设施与微信合规 | HTTPS/合法域名、Secrets/限流/监控、生产灾备；微信主体/审核及适用资质 |
| **P0-F/G** | 内测、RC、发布签核 | 受控情侣内测、P0 缺陷收敛、版本哈希、监控/灰度及回滚证据，明确批准后才发布 |

## 5. 下一步先做什么（2026-11-20 开工建议）

**最优先建议：先做 `STEP 05D.4.5Q6B` —— 旧版“推荐流程”HTTP 回归（`backend/tests/test_step17_recommendations.py`），之后才是 Q6C 条件约束回归。** 这是 G01 核心兼容性审查的延续，不是另立新产品需求。

1. **只读预检（必须）：** 普通 Windows PowerShell 先检查两个 HEAD、main clean、G01 `29/17/0`、17 未跟踪文件清单、禁用中的 `0009` 与未注册 draft 路由；校验测试源 Git Blob / LF-CRLF 与允许文件 SHA。若现场版本不符，先 STOP 诊断，**不要直接改脚本里 HEAD 数字或在工作树中 reset**。
2. **Q6B（限定 1 个测试模块）：** `backend/tests/test_step17_recommendations.py` 的历史推荐 API 测试（从仓库文件静态初步清点约 **15 项**，下轮需以精确 allowlist 再核实）；内存 SQLite 合成情侣成员映射，保留推荐安全、重复请求、身份隔离和持久化原始断言；优先**只做内存夹具适配、不落盘改测试文件**；禁止外部网络/子进程/真实数据库。
3. **Q6C：** `backend/tests/test_step18_constraints.py` 中仅执行 `Step18APITests` 的 **17 项**条件约束 HTTP 测试；**严格排除 `Step18MigrationTests`**（会用 `subprocess` 执行 Alembic）。验证后端读取/写入、成本/时间/币种判定、高风险覆盖及 IDOR，保持 G01 写锁和权限契约。
4. **Q6D/综合回归盘点：** 明确哪些其余旧模块尚未按新 G01 源码验证；列出源码/夹具适配、重复测试、未覆盖安全状态和仍需跑的完整版后端测试，形成覆盖矩阵。任何新回归均需精确 allowlist、实际结果和不变式检查。
5. **返回 G01 正式完成工作：** 审查草稿服务、二次确认/近期重认证、可注册 API/UI、迁移升级及回滚方案；先代码评审和合成验证，再由用户单独授权后续破坏性/环境操作。**不能因为 Q6B/C 通过就开启 0009、注册正式 API 或合并 main。**
6. 然后按 G02–G05 → MySQL → 云/微信 → 真机 E2E/内测 → RC 的发布闸口推进。每次只推进一个安全步骤，保留所有既有日志与备份。

**建议首轮的安全交付物：** 一个仅针对 Q6B 的 ZIP，包括只读 Git/HASH 前置检查、严格文件/测试 allowlist、内存 SQLite/无外网隔离 runner、原始断言与测试后工作树不变检查；收到 Windows 完整日志后再判 PASS/STOP。

## 6. 开发进度百分比、剩余小时与估算依据

| 指标 | 截至 2026-11-19 规划估算 | 解释 |
|---|---:|---|
| **V1 核心功能开发** | **90%–92%** | 采用主 TODO revF 既有判断；不包含 G01–G05 全部发布能力 |
| **V1.0 可发行工程整体完成度** | **80%–83%；工作中值 82%** | 暂沿用 11-18 handover 和 revF；今日主要完成测试验证，并未关闭 G01–G05 或正式部署闸口，故**不机械上调** |
| **真实用户发布准备度** | **约 75%（旧估值，需重审）** | 不能等同于正式许可或 P0 清零 |
| **剩余单人工程时间** | **102–175 小时** | 熟悉项目开发者 + AI 辅助、无重大返工；不含微信/资质外部等待 |
| **建议排程基准** | **约 130 小时** | 是便于安排 Sprint 的工作目标，**不是 102–175 的算术中点** |
| 以每天有效 3 小时估算 | **约 34–59 个开发日** | 不含假期、外部审批等待；不是自然日承诺 |
| 以每天有效 6 小时估算 | **约 17–30 个开发日** | 同上 |

**为什么通过 199 项测试，整体仍约 82%？** 这 199 是限定批次的执行数量，而且有旧测试场景重叠。今天主要提高了 G01 周边“权限兼容 + 并发 + 历史”的验证可信度，减少了测试夹具误报，并**没有**为普通用户实现正式解绑、注销、导出/删除、生产数据迁移、微信审核或完整真机验收。整体进度不是 `通过测试数 / 全部测试数`，因此没有足够量化证据把百分比上调到 85% 或更高。

**剩余 102–175 小时的粗粒度工作包拆分（规划假设，非逐项报价）：**

| 工作包 | 估计工程小时 | 前置/风险 |
|---|---:|---|
| G01：正式解绑、近期重认证、UI 与剩余受影响回归 | **18–30** | 草稿与验证已有成果，但正式路由/迁移未放行 |
| G02–G05：账户注销、导出、删除与隐私告知 | **24–42** | 个人/共同数据权利需确认，合规核查可能增加成本 |
| MySQL 8.0：兼容、隔离迁移、回滚与核对 | **18–30** | 真实生产迁移不能包含在无审批测试中 |
| 安全云环境、监控、备份与故障恢复 | **14–24** | 本地 E/F PASS 不能替代生产灾备 |
| 双账号真机 E2E、弱网、缺陷收敛 | **16–27** | Android/iPhone、真实微信账号和网络条件 |
| 微信合规/审核准备、受控内测、RC/上线签核 | **12–22** | **不含**平台审核排队和外部等待时间 |
| **合计** | **102–175** | 建议按约 130 小时滚动排程，发现新的 P0 缺陷时重估 |

> **变更后的估算纪律：** 当正式 G01 API/UI/reauth/迁移方案验收、G02–G05 或 MySQL/上线闸口真正关闭时，才按有证据的里程碑重新估算百分比和剩余工时；不要因一次 PASS 机械扣除小时数。外部平台审核和资质等待是额外日历时间。

## 7. 下次新对话的接续入口（直接复制）

> 继续开发「之间 · BTWN / CoupleJudge」V1.0。请先读取 `docs/BTWN_V1_0_Daily_Handover_2026-11-18.md` 和我提供的 **`BTWN_V1_0_Daily_Handover_2026-11-19.md`**，以及主 TODO revF 和 05D 已批准数据访问策略。**最新 Windows 证据：2026-11-19 Q6A 11/11 PASS，今天 G01+Q1–Q6A 合计 199 项分批限定 PASS；主仓库 `289eed5` clean，G01 detached Worktree `990e74c`，29 modified / 17 untracked / 0 staged；V1.0 仍 NO-GO。** 下一步先静态审查并准备 Q6B `test_step17_recommendations.py` 的严格限定安全回归（再核实约15项），只用合成内存 SQLite，优先仅内存适配旧成员夹具，不改业务源码/原断言；之后 Q6C 的 Step18 **API-only**，明确排除会执行 Alembic 子进程的迁移测试。不要清理 TEMP/备份、连接真实数据库、启用 `0009`、注册正式解绑 draft 路由、自动提交/推送/合并或宣称可上线。每轮仅交付一个可验证步骤，等待我贴 Windows 完整日志后判定。

## 8. 资料索引及本文件操作边界

**已读取作为基准的 GitHub 文档：**

- `BTWN_Complete_Development_TODO_2026-11-15_revF.md` — 功能、发布门槛与 82%/102–175 小时估算来源。
- `docs/BTWN_V1_0_Daily_Handover_2026-11-18.md` — 上一日基准、79/79 和剩余阻断项。
- `docs/BTWN_V1_0_Function_Scope_Freeze_2026-11-15.md` — F01–F12、G01–G05、P0-A～G 已批准冻结范围。
- `docs/BTWN_V1_0_Step05D_Data_Access_Policy_2026-11-15.md` — 已批准 `paused`/`unlinked` 历史访问策略及 G01–G05 后续最低验收要求。
- `backend/tests/test_step17_recommendations.py` 与 `backend/tests/test_step18_constraints.py` — 已静态审查 Q6B/Q6C 候选模块；下轮仍须读取当前本地源版本并检查 allowlist。

**本文件交付方式：** 仅生成独立 Markdown 交接文件供下载；**未**写入 GitHub、未向 Windows 仓库复制、未修改任何源码/测试/数据库/配置/备份，也未执行 Git commit/push/merge。未来如需归档为 `docs/BTWN_V1_0_Daily_Handover_2026-11-19.md`，应另行核对 GitHub 当前 HEAD 并经用户明确同意后执行文档变更。

**最终标签：** `G01_MATRIX_83_PASS | Q1_44_PASS | Q2_18_PASS | Q3_17_PASS | Q4_8_PASS | Q5A_2_PASS | Q5B1_1_PASS | Q5B2_4_PASS | Q5B3_4_PASS | Q5B4_2_PASS | Q5B5_2_PASS | Q5B6_3_PASS | Q6A_11_PASS | TOTAL_BATCH_EXECUTIONS_199_PASS | G01_DRAFT_NOT_REGISTERED | MIGRATION_0009_DISABLED | MAIN_289eed5_CLEAN | G01_WT_990e74c_29M_17U_0S | FULL_BACKEND_NOT_DONE | REAL_WECHAT_E2E_PENDING | MYSQL_PENDING | G01_G05_PENDING | V1_0_NO_GO`.
