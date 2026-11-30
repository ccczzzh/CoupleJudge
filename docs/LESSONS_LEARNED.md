# CoupleJudge / BTWN — Lessons Learned & Error Register
# 开发报错、修复及经验教训台账

**Record ID:** CJ-LL-REGISTER  
**Version:** 1.0  
**Created / updated:** 2026-11-30 (Europe/London)  
**Status:** Active — canonical living register on main  
**Owner instruction:** 每次出现问题及时更新本文件；修复后必须补充为什么报错、如何修复以及实际复测证据，形成可检索的 Lessons Learned Records。

[主 TODO](../TODOLIST.md) · [最近日终交接](BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md) · [CJ-STD-001](standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) · [Reusable tools and code files](https://github.com/ccczzzh/Reusable-tools-and-code-files)

## 1. 用途与维护规则 / Purpose and maintenance

本文件是项目唯一当前维护的故障与经验台账，不替代原始运行报告、测试证据、主 TODO 或正式发布门禁。首次建立仅回填当前可核对的近期恢复与执行器问题及关联业务风险；不是对全部历史开发错误的穷尽审计。Windows/Docker 实测来自用户报告或既有归档，本次文档提交不代表独立重跑。

每次开发遇到错误、误报、异常退出、回归失败、重大配置偏差或证据缺失导致的阻塞，按以下流程更新：

1. **发生即登记**：分配稳定 ID `CJ-LL-NNN`；同一故障重复运行追加到同一条的时间线，不重复计数；新的独立故障另编号。记录日期、阶段、run ID/证据、版本、脱敏报错、预期与实际、影响和当前门禁。
2. **诊断**：区分已证实原因与假设；记录如何复现、对照试验及排除项。不要根据错误码或猜测直接宣布根因。
3. **修复**：记录修改前后差异、适用范围、文件/commit/脚本版本（实际存在才填写）、安全边界及未覆盖情形；不降低断言、不覆盖原失败证据。
4. **复测**：引用真实报告、run ID、结果和指纹（已有才写）；应有正向、负向、边界和回归。帮助命令、静态审阅、用户报告、运行验证要分开。局部修复不等于整阶段通过。
5. **关闭与预防**：只有实际复测支持才标为 RESOLVED_SCOPED；保留残余风险、预防措施、可复用资产编号；未完成项继续 OPEN，必要时同步 TODO、Handover、标准及公共资产库的 candidate。不得凭登记宣布已上传或通过独立验收。
6. **版本及保密**：更新末尾变更历史；Git main 文档提交后核对内容和 commit。原始证据留在 CJ-STD-001 指定本地路径或既有归档。不得上传密码、Token、认证 verifier、SQL、私密数据、原始敏感日志。用户未授权时不启动/停止或改变任何数据库资源。

此为开发过程中的维护要求，不是自动监控或定时服务。每日结束检查本台账是否覆盖当日失败/修复，与 TODO/Handover 对齐；未审核历史仍注明待补录。历史记录不删除；必要的事实更正追加说明。

### 状态定义 / Status

| 状态 | 含义 |
|---|---|
| OPEN | 问题未解决，根因可能未确认 |
| DIAGNOSED | 根因已确认，修复尚未通过实际复测 |
| FIX_PREPARED | 修复已准备，未通过实际复测 |
| RESOLVED_SCOPED | 指定范围的修复有实测证据，仍保留原失败和残余风险 |
| RISK_OPEN | 已知风险、事故后果或设计偏差未关闭 |
| NOT_REPRODUCED | 在指定测试中未复现；不是修复通过 |

## 2. Index / 当前索引

| ID | 首次已知日期 | 问题 | 状态 |
|---|---|---|---|
| [CJ-LL-001](#cj-ll-001) | 2026-11-28 | B5 tmpfs 重初始化与旧业务数据丢失 | RISK_OPEN |
| [CJ-LL-002](#cj-ll-002) | 2026-11-28 | E5D.6A inherited R2 ownership/private routes 失败 | OPEN |
| [CJ-LL-003](#cj-ll-003) | 2026-11-28 | R0 SHA256 65 字符拼写错误 | RESOLVED_SCOPED |
| [CJ-LL-004](#cj-ll-004) | 2026-11-28 | Docker Inspect 缺省 Tmpfs 字段 | RESOLVED_SCOPED |
| [CJ-LL-005](#cj-ll-005) | 2026-11-28 | R1.2-B 初次密码输入校验失败 | RESOLVED_SCOPED |
| [CJ-LL-006](#cj-ll-006) | 2026-11-28 | MySQL readiness TCP root 认证失败 | RESOLVED_SCOPED |
| [CJ-LL-007](#cj-ll-007) | 2026-11-28 | 初始化密码留在 Docker Env，偏离设计 | RISK_OPEN |
| [CJ-LL-008](#cj-ll-008) | 2026-11-28 | mysql 客户端不支持 --no-login-paths | RESOLVED_SCOPED |
| [CJ-LL-009](#cj-ll-009) | 2026-11-28 | mysqldump 不支持 --connect-timeout | DIAGNOSED / FIX_PREPARED |
| [CJ-LL-010](#cj-ll-010) | 2026-11-30 | 恢复时所有容器已停止 | RISK_OPEN |
| [CJ-LL-011](#cj-ll-011) | 2026-11-30 | PortBindings 空对象布尔误判 | RESOLVED_SCOPED |
| [CJ-LL-012](#cj-ll-012) | 2026-11-30 | Config.Cmd JSON 数组被包装成嵌套数组 | RESOLVED_SCOPED |
| [CJ-LL-013](#cj-ll-013) | 2026-11-30 | 容器 ownership label 读取命令失败 | OPEN — 当前阻塞 |

## 3. Detailed records / 详细记录

<a id="cj-ll-001"></a>
### CJ-LL-001 — B5 tmpfs 数据丢失

- **Stage / error:** E5D.6A 恢复开发，旧 B5 MySQL 重启后数据库重新初始化。原来 1 个非系统 schema、0 张业务表的只读结果见 R0 交接。
- **Confirmed cause:** 原 MySQL datadir 位于 tmpfs；不具备停止后持久化保证。不能把容器 ID 保留、health 或 ping 当作数据保留证明。没有证据证明丢失的旧业务行已经恢复。
- **Impact:** 既有测试环境状态失效，E5D.6A BLOCKED，E5D.6B 未授权；已扫描范围没有验证通过的 B5 数据库备份。
- **Response / verification:** R0 文件/Git 保护限定通过；新 R1 使用 Named Volume + 内部网络，C 15/15 PASS；实际持久性和数据库备份恢复仍未通过。禁止伪造旧 marker 或重启历史 tmpfs DB。
- **Prevention:** 创建前核对 mount 类型、物理存储、重启持久性设计；停止 volatile DB 前必须一致性备份并实际隔离恢复。资产保护与数据库恢复单独签核。
- **Status:** RISK_OPEN. Evidence: [R0 closeout](../archive/handover/BTWN_V1_0_Daily_Handover_2026-11-28_R0_Closeout.md), [R1 design v1.1](BTWN_Recovery_R1_Persistent_MySQL_Design_v1.1.md).

<a id="cj-ll-002"></a>
### CJ-LL-002 — E5D.6A inherited R2 失败

- **Stage / symptom:** 2026-11-28 E5D.6A PRE-CASE-BASELINE，外层 INHERITED_R2_FAILED / exit 1；底层 D5B ownership/private routes 失败，DB witnesses 0。
- **Cause:** 下层失败位置已经定位；具体触发容器/断言根因未完整证实。不能仅因同时发现 tmpfs 数据丢失而断言二者是同一根因。
- **Impact / response:** 新 Case 未授权；保留旧失败投影及历史 E5D.1–5 证据，待新 epoch 正式通过后重建真实基线。
- **Evidence:** B5_2E5D_POST_REBIND_DB_R2_20261128_151156_f6dc8c63/RESULTS.json（用户报告索引）；[主 TODO](../TODOLIST.md) 历史明细。
- **Prevention:** 包装层输出脱敏子进程退出码、失败阶段、run ID、报告位置，而不是仅返回 generic RuntimeError；不降低 ownership 断言。
- **Status:** OPEN.

<a id="cj-ll-003"></a>
### CJ-LL-003 — SHA256 输入长度错误

- **Stage / symptom:** R0 增量备份首次预检失败，输入 SHA256 有 65 个字符。
- **Confirmed cause:** 助手提供的 pin 拼写错误；尚未开始实际备份。
- **Fix:** 修正为真实 64 位十六进制指纹，重新核对源资产，保留首次失败记录。
- **Verification:** R0 增量 R2（20261128_200618_f56b60a6），6/6 payload 独立恢复、Git bundle 9/9 checkpoint 文件通过。只覆盖指定 R0 范围。
- **Prevention:** pin 使用 `^[0-9a-fA-F]{64}$` 长度/字符预检，优先从真实报告或文件哈希提取，拒绝手工拼写的无效值。
- **Status:** RESOLVED_SCOPED. [R0 closeout](../archive/handover/BTWN_V1_0_Daily_Handover_2026-11-28_R0_Closeout.md).

<a id="cj-ll-004"></a>
### CJ-LL-004 — Docker Inspect 缺省 Tmpfs 属性

- **Stage / symptom:** R1.2-A LIVE_PREFLIGHT FAIL；诊断 163 项中 152 PASS、11 组合失败，126 单项检查通过。
- **Cause:** 缺省 HostConfig.Tmpfs 字段在组合模板/解析路径中处理不当；无资源创建。具体原模板/完整脚本本次未重读。
- **Fix:** 使用可选字段读取与显式存在性检查，将缺失字段与异常值区分。
- **Verification:** 后续 D2 修正、R1.2-C 15/15 通过（范围限定）；历史 R1.2-A FAIL 保留。
- **Prevention:** 对缺失、null、空 map、非空 map 建 fixture；按资源类型使用正确 schema。相关后续问题 CJ-LL-011、CJ-LL-012。
- **Status:** RESOLVED_SCOPED. [11-28 EOD](BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md).

<a id="cj-ll-005"></a>
### CJ-LL-005 — 首次密码输入校验失败

- **Stage / symptom:** R1.2-B rev02 首次密码输入校验未通过，无新资源。
- **Cause:** 输入未满足脚本校验；具体失败字段未在可核对的汇总中保留，不猜测用户密码内容。
- **Fix / verification:** 后续重新执行，通过输入门禁并创建新的独立数据库资源；readiness 另有 CJ-LL-006 问题。未验证具体失败规则的完整 fixture。
- **Prevention:** 输入校验给出无秘密的规则类别（长度/确认等），任何失败应先于创建资源，避免回显。
- **Status:** RESOLVED_SCOPED (creation retry only). [11-28 EOD](BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md).

<a id="cj-ll-006"></a>
### CJ-LL-006 — TCP readiness 与 root localhost 不匹配

- **Stage / symptom:** R1.2-B 创建后 TCP readiness 超时；D3 TCP ERROR 1130。
- **Confirmed scope:** 当前 root 仅 localhost；选定 TCP 认证路径不满足预期。Socket SELECT 1 PASS，证明指定本地管理路径可用，而非数据库不可用；不单凭该证据解释其他连接故障。
- **Fix:** 改为容器内 Socket 管理就绪测试，保留 TCP 负向控制；不放宽 root host 或暴露宿主端口。
- **Verification:** D3 Socket PASS / TCP 1130；C 15/15 PASS。应用账号和应用网络连接另行验收。
- **Prevention:** 就绪探针必须与预期认证协议、host、角色一致，负向拒绝不能被误判为服务器未启动。
- **Status:** RESOLVED_SCOPED. [11-28 EOD](BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md).

<a id="cj-ll-007"></a>
### CJ-LL-007 — Docker Env 初始化凭据偏差

- **Stage / symptom:** R1.2-D4/D5 确认现容器配置保留初始化密码环境变量，偏离原设计的受限本地 secret 文件/ACL 前置要求。
- **Cause:** 初始创建使用环境变量传递；不能宣称原方案合规或倒填创建前检查。
- **Impact:** Docker 管理员可访问配置；不输出或上传实际密码。原容器停止仍有凭据配置风险。
- **Fix design:** 用户选择方案 B：先独立备份与实际恢复，另行批准使用已初始化卷的无初始化密码替代容器、受控轮换和正负向认证；保留原容器，不并发共享卷。D5 静态验证限定通过，运行时未验收。
- **Prevention:** 创建前审核凭据生命周期、日志、CLI、配置与权限；静态入口分支不等于启动无写入；不得提前轮换。
- **Status:** RISK_OPEN. D6.2–D6.8 未授权，D7 待后续门禁。 [11-28 EOD](BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md).

<a id="cj-ll-008"></a>
### CJ-LL-008 — mysql --no-login-paths 不支持

- **Stage / symptom:** D5-R1 无密码负向测试 exit 2；不等于认证拒绝。
- **Cause:** 本地客户端不支持该参数，测试在预期认证前失败。
- **Fix:** 用不存在的 MYSQL_TEST_LOGIN_FILE、清除客户端环境凭据、--no-defaults 和 --skip-password，继续使用 Socket。不要借此放宽真实账户设置。
- **Verification:** D5-R2 20261128_215156_94297cf2，exit 1、ERROR 1045、using password NO，指定负向测试 PASS。
- **Prevention:** 按具体客户端/版本预检支持的参数；区分参数解析错误、连接失败与真正认证拒绝。
- **Status:** RESOLVED_SCOPED. [11-28 EOD](BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md).

<a id="cj-ll-009"></a>
### CJ-LL-009 — mysqldump --connect-timeout 不支持

- **Stage / symptom:** D6.1-A R1 20261128_220459_7cf5e0c0，BUSINESS_DATABASE_BACKUP exit 7，business_database.sql 0 bytes；系统库 dump 未执行。
- **Confirmed cause:** mysqldump 8.0.46 不支持 --connect-timeout=5，不能从 mysql 客户端照搬。
- **Fix:** 从 mysqldump 参数中移除该参数（mysql 客户端适用参数不盲目删除）；A-R2 使用新文件名并分离历史失败证据和有效 manifest。
- **Diagnostic evidence:** D6.1-A-D1 console report：baseline help exit 0、单独 connect-timeout exit 7、原完整组合 exit 7、修正版完整组合 exit 0。无 DB 连接，36.69s。原 R1 report SHA256 c580afb9b589ec16767a52af211084193ebddd31cb27a3312e2e75ba85bedd86。
- **Verification boundary:** 参数修复已证实，真实 dump/manifest/隔离恢复仍未执行验证。11-30 检查五项 R2 产物均不存在；新停机恢复门禁先行。
- **Prevention:** 实际二进制版本、完整选项预检；失败文件保留但排除恢复清单；原报告的 FAILED 阶段不可错误标为 NOT_EXECUTED 或 PENDING_RESTORE。
- **Status:** DIAGNOSED / FIX_PREPARED, not closed. RA-029/033/034. [11-28 EOD](BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md).

<a id="cj-ll-010"></a>
### CJ-LL-010 — 恢复时所有容器已停止

- **Detected:** 2026-11-30 SESSION RESUME CHECK。15 个容器全部 exited；R1 2026-11-28 22:54:22Z exit 0、OOM false；旧 B5 DB 同一时段 exit 137、OOM false。F 目录存在，五个 R2 输出均缺失。
- **Cause:** 多容器相近时间退出与整体停机相符，但没有证据确认具体触发原因；exit 0 不证明 InnoDB 文件一致，exit 137 不单独证明 OOM。
- **Response:** 只读核对身份、卷和网络，用户批准 04A.1 冷备份设计及预检；不创建工具容器、不启动源/旧 DB、不写源卷。实际冷备份与恢复需另行批准。
- **Evidence:** RESUME-D1 2.07s：卷存在、唯一引用、/var/lib/mysql、内部网络、0 当前成员，inventory UNCHANGED；文件内容未读。04A.1 R1 20261130_210307_5e75c2d3 在启动参数处失败；D1 修复参数解析后标签读取失败。
- **Prevention:** 开发恢复先检查资源/状态、备份及报告；停机时追加只读冷保全设计，验证最后关闭日志、源尺寸、归档与独立恢复。不从设计推断数据已恢复。
- **Status:** RISK_OPEN.

<a id="cj-ll-011"></a>
### CJ-LL-011 — PortBindings 空 JSON map 导致布尔误报

- **Stage / symptom:** RESUME_DIAGNOSTIC / RECOVERY_IDENTITY，Unexpected recovery storage or port configuration.
- **Confirmed cause:** PowerShell 将空 PSCustomObject 当作真值；PortBindings 存在但含 0 项，旧 `-not $HostConfig.PortBindings` 误判。
- **Fix:** 按属性数判断：null→0，IDictionary.Count 或 PSCustomObject NoteProperty count，拒绝不支持类型；显式校验布尔字段。
- **Verification:** RESUME-D1，自测 5/5（null、空 JSON、单属性、空 hashtable、两属性）PASS；TMPFS_COUNT=0、PORT_BINDINGS_COUNT=0，旧断言 false、新断言 true，EMPTY_OBJECT_BOOLEAN_FALSE_POSITIVE_CONFIRMED；2.07s、最终清单不变。
- **Prevention:** 不用 JSON 对象隐式布尔转换替代 map emptiness；纳入 PowerShell/Docker 兼容 fixture。RA-037/038。
- **Status:** RESOLVED_SCOPED. 不代表卷内部文件通过检查。

<a id="cj-ll-012"></a>
### CJ-LL-012 — Config.Cmd JSON 嵌套数组误判

- **Stage / symptom:** RESUME-04A.1，run 20261130_210307_5e75c2d3，STORAGE_AND_CONFIGURATION，Source startup options require manual review. 52.21s；资源未变。
- **Confirmed cause:** 原 `@($RawCommand | ConvertFrom-Json)` 在用户 PowerShell 中产生 1 个嵌套数组，而非 4 个字符串参数，数量断言误报。
- **Fix:** D1 `Read-StringArray` 使用 ConvertFrom-Json 后逐元素展开，拒绝嵌套或非字符串项；逐项校验白名单及精确值，禁止额外/重复参数，并分别核对 SQL mode 集合。
- **Verification:** 2026-11-30 RESUME_04A_1_D1 console report：helper 6/6 PASS；ORIGINAL_ARRAY_COUNT=1、ORIGINAL_NESTED_ARRAY_COUNT=1、NORMALIZED_ARRAY_COUNT=4；character-set-server、collation-server、transaction-isolation、sql-mode 全部精确匹配，未知/重复/分离值=0，SQL_MODE_SET_MATCH=true。STARTUP_OPTIONS=PASS。
- **Boundary:** 此次 D1 整体 FAIL_STOPPED，后续 ownership label 读取失败见 CJ-LL-013；不能宣布 04A.1 整体 PASS。
- **Prevention:** 所有 JSON 数组消费端明确归一化，覆盖空、单、多元素及非字符串负向；复用 6 项 fixture 并补重复/异常结构覆盖。RA-046/047/048。
- **Status:** RESOLVED_SCOPED.

<a id="cj-ll-013"></a>
### CJ-LL-013 — ownership label 读取命令失败（当前）

- **Detected:** 2026-11-30，RECOVERY_R1_2_D6_1_RESUME_04A_1_D1，RESUMED_FROM=20261130_210307_5e75c2d3。
- **Observed error:** FAIL_STOPPED，FINAL_STAGE=STARTUP_OPTION_DIAGNOSIS，`Docker read-only command failed: container`。6/6 helper、SOURCE_GUARD、STARTUP_OPTIONS 已 PASS；OWNERSHIP_LABELS、MYSQL_SHUTDOWN、LOCAL_IMAGE、BACKUP_DISK、PREVIOUS_BACKUP_ACL 未验证。FINAL_INVENTORY=UNCHANGED；20.76s；无容器启动/创建、DB 读写或备份。
- **Likely failing call (code path):** startup options PASS 后的第一个 container inspect，读取 `.Config.Labels` 的 `couplejudge.phase` 键。原脚本没有保留实际 exit code 或脱敏 stderr 分类，故具体原因未确认。
- **Hypothesis only:** Windows PowerShell 原生命令引号处理或 Start-Job 参数转发可能破坏 Go template 中的内嵌双引号；亦可能有其他 Docker CLI/模板错误。不能假定标签缺失或身份异常。
- **Proposed next diagnostic:** 04A.1-D2，只读、短范围：核对固定源身份和停止时间，分别读取不含内嵌引号的 `{{json .Config.Labels}}`、`{{json .Labels}}`（volume/network），在 PowerShell 内解析并查找 `couplejudge.phase`，仅输出 3 个布尔匹配结果；同时记录命令级 exit code 和脱敏错误分类，不输出完整标签、原始 stderr 或环境变量。若仍失败，保留失败证据并停止；若通过，继续未执行的 shutdown、镜像和磁盘检查。单独对照原模板才能确认引号假设。
- **Fix:** NOT_EXECUTED. No verified fix yet.
- **Retest evidence:** PENDING. 不能把新读取方式可用等同于已证明旧命令失败原因。
- **Prevention candidate:** 原生 CLI runner 统一测试内嵌引号、空格、JSON、Start-Job 跨进程参数传递；每次返回 step/command identifier/exit code/脱敏 stderr category；不同资源类型标签路径分别测试。候选 RA-049（尚未独立审核/上传）。
- **Status:** OPEN. 04A.1 design gate PENDING_REVIEW；04A.2/04A.3/04A.4/04B 未授权；D6.1 BLOCKED；V1_NO_GO.

## 4. Reusable prevention checklist / 可复用预防清单

| Rule | Linked records | Status |
|---|---|---|
| P-01 SHA256 格式和来源预检 | 003 | 已有项目复测；通用规范待独立验证 |
| P-02 JSON 缺失/空 map/数组形状 fixture | 004, 011, 012 | 项目局部实测 PASS；统一 helper 待收录 |
| P-03 外部客户端版本及完整参数预检 | 008, 009 | 诊断实测；真实逻辑备份仍待验证 |
| P-04 Windows argv / embedded quotes / Start-Job 对照测试 | 013 | Proposed; 根因待证实 |
| P-05 逐命令错误分类、报告与断点恢复 | 002, 009, 013 | Candidate |
| P-06 持久存储、独立备份与实际恢复 | 001, 007, 010 | 门禁开放，不因设计关闭 |
| P-07 正负向认证与实际协议匹配 | 005, 006, 008 | 指定测试实测；完整通用验收待做 |

以上仅为防复发规则及公共资产候选，不表示已修改 RDC-STD-003 或已提交公共资产库。

## 5. New record template / 新记录模板

```markdown
<a id="cj-ll-NNN"></a>
### CJ-LL-NNN — Short issue title
- Detected / stage / run ID:
- Environment / versions:
- Observed error (redacted):
- Expected / actual:
- Impact / affected gates:
- Root cause (confirmed / hypothesis / unknown):
- Diagnostic evidence and reproduction:
- Fix (before / after; script or commit reference):
- Retest (positive / negative / boundary; actual report):
- Residual risk / scope:
- Prevention / reusable asset reference:
- Status:
- Timeline / date:
```

## 6. Change history / 维护历史

| Date | Revision | Change |
|---|---|---|
| 2026-11-30 | 1.0 | 按用户明确要求在 main 建立唯一错误与 Lessons Learned 台账；初始回填 13 条近期问题，最新 CJ-LL-013 OPEN；修复证据与整体阶段门禁区分。 |
