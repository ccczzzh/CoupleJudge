# CoupleJudge / BTWN — Lessons Learned & Error Register
# 开发报错、修复及经验教训台账

**Record ID:** CJ-LL-REGISTER  
**Version:** 3.42  
**Created / updated:** 2026-12-03 (Europe/London)  
**Status:** Active — canonical living register on main  
**Owner instruction:** 每次出现问题及时更新本文件；修复后必须补充为什么报错、如何修复以及实际复测证据，形成可检索的 Lessons Learned Records。

[主 TODO](../TODOLIST.md) · [最近日终交接](BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md) · [CJ-STD-001](standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) · [Reusable tools and code files](https://github.com/ccczzzh/Reusable-tools-and-code-files)

## 1. 用途与维护规则 / Purpose and maintenance

**Mandatory:** 2026-11-30 owner decision: [CJ-STD-001 v1.3 §9](standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md#9-mandatory-lessons-learned-gates--强制经验复用与报错闭环) requires review of the latest register before every development task/script/test/retry, immediate error registration before the next normal implementation or retry, and updates after diagnosis/fix/retest. Record revision/commit, relevant IDs, controls and outstanding risks; unavailable review/sync blocks normal implementation.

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
| [CJ-LL-013](#cj-ll-013) | 2026-11-30 | 容器 ownership label 读取命令失败 | RESOLVED_SCOPED |
| [CJ-LL-014](#cj-ll-014) | 2026-11-30 | D2 最终资源一致性校验失败 | NOT_REPRODUCED — 根因仍开放 |
| [CJ-LL-015](#cj-ll-015) | 2026-11-30 | Helper 生命周期中 Network 集合不匹配 | OPEN — D3确认默认bridge ID替换，底层原因未明 |
| [CJ-LL-016](#cj-ll-016) | 2026-11-30 | 原生命令参数校验拒绝合法 JSON 模板 | RESOLVED_SCOPED |
| [CJ-LL-017](#cj-ll-017) | 2026-11-30 | 合成 TAR fixture 缺少 cmp 工具 | RESOLVED_SCOPED |
| [CJ-LL-018](#cj-ll-018) | 2026-11-30 | D3历史Docker network事件查询超时 | OPEN — 事件证据缺失 |
| [CJ-LL-019](#cj-ll-019) | 2026-11-30 | D4 本地基线登记库文件缺失 | RESOLVED_SCOPED |
| [CJ-LL-020](#cj-ll-020) | 2026-11-30 | D4-D1 MOUNTS_SAFE 挂载检查失败 | RESOLVED_SCOPED |
| [CJ-LL-021](#cj-ll-021) | 2026-11-30 | D4-R3登记库镜像状态与读取合同不一致 | RESOLVED_SCOPED |
| [CJ-LL-022](#cj-ll-022) | 2026-12-01 | Git inventory long-path warnings and dependency noise | RESOLVED_SCOPED |
| [CJ-LL-023](#cj-ll-023) | 2026-12-01 | Relative .NET file path resolution failure | RESOLVED_SCOPED |
| [CJ-LL-024](#cj-ll-024) | 2026-12-01 | Batch01 remote archive restore SHA256 mismatch | RESOLVED_SCOPED |

| [CJ-LL-025](#cj-ll-025) | 2026-12-01 | Batch07 registry update connector internal error | RESOLVED_SCOPED |

| [CJ-LL-026](#cj-ll-026) | 2026-12-01 | Batch09 untracked non-regular filesystem entry | RESOLVED_SCOPED |

| [CJ-LL-027](#cj-ll-027) | 2026-12-01 | FINAL ASSET GATE Docker read-only inspect failure | NOT_REPRODUCED — D1 read-only fields PASS; original cause unknown |

| [CJ-LL-028](#cj-ll-028) | 2026-12-01 | Assistant illustrative status marker mistaken for PowerShell command | OPEN — instruction clarified; prevention pending verification |

| [CJ-LL-029](#cj-ll-029) | 2026-12-01 | Candidate source paths absent | RESOLVED_SCOPED — canonical R2 launcher started; initial cause UNKNOWN |

| [CJ-LL-030](#cj-ll-030) | 2026-12-01 | Checkpoint recovery origin string mismatch | RESOLVED_SCOPED — .git allowlist correction and actual recovery PASS |

| [CJ-LL-031](#cj-ll-031) | 2026-12-01 | Historical container state evidence incompatible with Collector v1.0 full reference contract | OPEN — missing evidence; no fabricated fields or guard relaxation |

| [CJ-LL-032](#cj-ll-032) | 2026-12-01 | Assistant metadata precheck mistyped registry blob | RESOLVED_SCOPED — corrected expected value after readback |

| [CJ-LL-033](#cj-ll-033) | 2026-12-01 | D4-C documentation sync interrupted by tool-call limit | RESOLVED_SCOPED — missing TODO write and readback PASS |

| [CJ-LL-034](#cj-ll-034) | 2026-12-03 | Stale local governance precheck and inline evidence preservation gap | RESOLVED_SCOPED |

| [CJ-LL-035](#cj-ll-035) | 2026-12-03 | L3-P1AB R1 deep JSON rejection stage/code mismatch | OPEN |

| [CJ-LL-036](#cj-ll-036) | 2026-12-03 | R2 Windows sync helper failure and incorrect P0 evidence path | OPEN |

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
### CJ-LL-013 — ownership label 读取命令失败

- **Detected:** 2026-11-30，RECOVERY_R1_2_D6_1_RESUME_04A_1_D1，RESUMED_FROM=20261130_210307_5e75c2d3。
- **Observed error:** FAIL_STOPPED，FINAL_STAGE=STARTUP_OPTION_DIAGNOSIS，`Docker read-only command failed: container`。6/6 helper、SOURCE_GUARD、STARTUP_OPTIONS 已 PASS；OWNERSHIP_LABELS、MYSQL_SHUTDOWN、LOCAL_IMAGE、BACKUP_DISK、PREVIOUS_BACKUP_ACL 未验证。FINAL_INVENTORY=UNCHANGED；20.76s；无容器启动/创建、DB 读写或备份。
- **Likely failing call (code path):** startup options PASS 后的第一个 container inspect，读取 `.Config.Labels` 的 `couplejudge.phase` 键。原脚本没有保留实际 exit code 或脱敏 stderr 分类，故具体原因未确认。
- **Hypothesis only:** Windows PowerShell 原生命令引号处理或 Start-Job 参数转发可能破坏 Go template 中的内嵌双引号；亦可能有其他 Docker CLI/模板错误。不能假定标签缺失或身份异常。
- **Proposed next diagnostic:** 04A.1-D2，只读、短范围：核对固定源身份和停止时间，分别读取不含内嵌引号的 `{{json .Config.Labels}}`、`{{json .Labels}}`（volume/network），在 PowerShell 内解析并查找 `couplejudge.phase`，仅输出 3 个布尔匹配结果；同时记录命令级 exit code 和脱敏错误分类，不输出完整标签、原始 stderr 或环境变量。若仍失败，保留失败证据并停止；若通过，继续未执行的 shutdown、镜像和磁盘检查。单独对照原模板才能确认引号假设。
- **Fix:** NOT_EXECUTED. No verified fix yet.
- **Retest evidence:** PENDING. 不能把新读取方式可用等同于已证明旧命令失败原因。
- **Prevention candidate:** 原生 CLI runner 统一测试内嵌引号、空格、JSON、Start-Job 跨进程参数传递；每次返回 step/command identifier/exit code/脱敏 stderr category；不同资源类型标签路径分别测试。候选 RA-049（尚未独立审核/上传）。
- **D1 status (historical):** OPEN. 04A.1 design gate PENDING_REVIEW；04A.2/04A.3/04A.4/04B 未授权；D6.1 BLOCKED；V1_NO_GO.
- **2026-11-30 D2 retest / confirmed diagnosis:** 用户提交 RECOVERY_R1_2_D6_1_RESUME_04A_1_D2 console report（37.96s）。原 container label 命令复现 exit 64 / GO_TEMPLATE_ERROR；5/5 label parser fixtures PASS。原 Go template 调用路径的错误已证实，不是标签本身缺失；具体原生 argv 引号丢失或 Start-Job 转发的底层原因未证实（EXACT_ARGV_QUOTING_ROOT_CAUSE_VERIFIED=NO）。
- **Implemented fix:** container 使用 `{{json .Config.Labels}}`，volume/network 使用 `{{json .Labels}}`，在 PowerShell 中精确检查 couplejudge.phase 值；无需更改标签、容器或网络。3 条命令均 exit 0、ERROR_CATEGORY=NONE、EXPECTED_LABEL_MATCH=true，OWNERSHIP_LABELS=3/3 PASS。保留原 FAIL。
- **Retest boundary / current status:** RESOLVED_SCOPED（仅标签读取与匹配）；D2 整体在 FINAL_INVENTORY 失败，见 CJ-LL-014。RA-050 JSON 标签读取、RA-051 脱敏命令错误分类有项目范围证据；RA-049 引号兼容性根因仍未证实，均未独立通用审核或上传。

<a id="cj-ll-014"></a>
### CJ-LL-014 — 最终资源一致性检查失败

- **Detected / stage:** 2026-11-30, RECOVERY_R1_2_D6_1_RESUME_04A_1_D2，console-only，无独立 run ID；37.96s。
- **Observed:** STATUS=FAIL_STOPPED，FINAL_STAGE=FINAL_INVENTORY，FAILURE=Final resource verification failed. FINAL_INVENTORY=CHANGED。源 guard 最初 PASS；脚本报告未创建/启动/停止/重启容器，未创建卷/网、未删除资源、未拉镜像、未读源卷或执行数据库查询/写入。
- **Other bounded evidence:** 标签 3/3 PASS；最后五分钟 2 行 MySQL 日志中 shutdown complete marker=true、ERROR count=0，slow shutdown 与文件一致性未验证；固定 linux/amd64 镜像 metadata PASS，声明 /var/lib/mysql 唯一 volume，Entrypoint 匹配、受检配置层变更 0，TAR 工具未运行；C/E Disk0、F Disk1 USB NTFS，F 255.75 GiB、C 65.85 GiB free；2 GiB 仅规划下限，源大小/宿主 VHDX 映射未验证；旧 ACL PASS，新目录/写入未执行。
- **Known diagnostic defect:** 最终断言把 Before/After JSON 字符串相等与源状态字符串相等合并，仅输出 CHANGED，没有各类清单的 before/after 或源状态差异。原始快照未保存。无法证明到底是实际外部资源变化、源状态变化、还是序列化/比较问题；不能宣称假阳性。D2 本次未执行任何有意资源变更不排除外部操作。
- **Next diagnostic:** RESUME-04A.1-D3（只读）：固定历史报告 pin、精确容器 ID 集合、卷名、网络数量/固定 ID、固定镜像与源停止状态；分别抓取当前前后快照，比较容器、卷、网、镜像集合及源状态，记录数量、差异与各分项结果；对比原 JSON 断言及语义集合断言，含正负向 fixture。必要时诊断真实差异，不降低断言。D3 当前稳定也不能倒推 D2 原快照未变。
- **Fix:** NOT_EXECUTED / diagnostic prepared. **Root cause:** UNKNOWN. **Retest:** PENDING.
- **Prevention candidates:** RA-052 分项资源快照差异比较；RA-053 复合断言失败证据拆分。必须保留真实前后快照或脱敏差异，区分比较异常与真实变化；公共库未独立审核/上传。
- **D2 status (historical):** OPEN. 04A.1-GATE PENDING_REVIEW，04A.2–04A.4、04B 未授权，D6.1 BLOCKED，V1_NO_GO.
- **2026-11-30 D3 retest:** 用户提交 RECOVERY_R1_2_D6_1_RESUME_04A_1_D3 console report，3.54s，DIAGNOSTIC_COMPLETE / COMPLETE，FAILURE=null。7/7 comparator fixtures PASS（identical/reordered/removed/added/empty/state changed/replaced）；历史报告 pin PASS；初始/最终基线 PASS。容器15→15（15/15固定ID、0运行）、卷1→1（固定卷名）、网络10→10（固定目标网络存在）、镜像5→5（固定源镜像存在），四类集合各0 added/removed、MATCH=true。源状态前后均 exited|0|false|2026-11-28T21:16:08.87744749Z|2026-11-28T22:54:22.491258758Z；ORIGINAL_JSON_MATCH、SEMANTIC_RESOURCE_MATCH、SOURCE_STATE_MATCH 均 true。
- **Implemented improvement:** 独立分项比较容器及状态、卷、网、镜像和源运行状态，保留原JSON比较作为诊断对照；7项 fixture 与本次实测通过。RA-052/053 项目范围通过，独立通用验收/公共库上传未完成。
- **Current diagnosis:** CURRENT_BASELINE_STABLE_D2_FAILURE_NOT_REPRODUCED。D2 原始前后快照不可用，D2_HISTORICAL_FAILURE_REVERSED=NO，D2_EXACT_ROOT_CAUSE_VERIFIED=NO。不认定 D2 为误报，不宣称历史失败已修复，不声称全部历史网络/镜像ID已独立核对；D3 只证明当前受检范围稳定。
- **Current status:** NOT_REPRODUCED，根因仍开放；下一项 04A.1-GATE 限定签核，建议 owner 明确接受 D2 历史根因未查明及当前新基线。物理备份实施、隔离恢复和原库启动仍需授权；源文件内容、TAR 运行、实际尺寸、完整恢复未验证。D6.1 BLOCKED，V1_NO_GO.
- **Owner decision (2026-11-30):** 明确接受D2历史失败根因尚未确认的限制，04A.1限定PASS；批准04A.2独立备份工具及F盘文件/只读源卷实施。NOT_REPRODUCED及历史FAIL保持，根因未关闭；04A.2-A先做无源卷的合成fixture；04A.4/04B仍未授权。

<a id="cj-ll-015"></a>
### CJ-LL-015 — 工具容器创建后 Network 集合不匹配

- **Detected / stage:** 2026-11-30, RECOVERY_R1_2_D6_1_RESUME_04A_2_A, run 20261130_213035_f289dcc3, console-only, 5.76s. HELPER_ISOLATION 原始失败，finally 更新 FINAL_STAGE=FINAL_RESOURCE_CHECK；FAIL_STOPPED。
- **Observed error:** Unexpected creation delta or anonymous volume. SOURCE_GUARD、HELPER_CREATED PASS。新 helper btwn-r1-c8be371179f1-cold-fixture-20261130_213035_f289dcc3，ID 9fd9e6f48607e16f78f8b2b73434653896abdd941164889134f0e08c2b9e0ce8。HELPER_START_REQUESTED=false；HELPER_STATE=null（当前实际状态待只读核对），隔离与匿名卷门禁未正式验收；TAR、fixture未执行。
- **Observed final delta:** ORIGINAL_CONTAINERS_MATCH=true, VOLUMES_MATCH=true, NETWORKS_MATCH=false, IMAGES_MATCH=true, SOURCE_STATE_MATCH=true, EXPECTED_HELPER_DELTA=true；容器15→16、卷1、网10、镜像5；源状态UNCHANGED。没有证据显示匿名卷增加。无源卷挂载请求，无源/旧库启动、DB查询/写入、镜像拉取、资源删除请求或F盘备份。脚本计数不是外部活动不存在的证明。
- **Cause:** UNKNOWN。现有报告没有保留失败前后完整Network ID集合或实际diff；数量相同不能证明身份相同。实际替换/外部变化、CLI输出混入非ID行或比较缺陷均待排查；与CJ-LL-014的关系仅为假设。D3通过不能反证本次失败。
- **Known diagnostic defect:** 最终分项只记录bool，未输出具体增减ID和原始失败stage；应在创建前保存脱敏快照及失败前后差异，保留primary failure与finally failure分别。
- **Next action:** 04A.2-A-D1只读：保留已有helper，不重复创建/启动/删除；核对历史15个ID与新helper精确身份、全部状态、源固定时间戳/镜像、卷和固定网络；获取network ls -q/no-trunc与明确字段格式的独立清单并严格校验ID格式、比较两次及不同方法，检查历史R1.1报告是否有可用完整网络身份集合（没有则显式NOT_AVAILABLE），核对目标内网/none/各网络成员与现有helper实际隔离元数据。发现真实差异先停；当前清单稳定也不等于历史失败已修复。待安全门禁确认再考虑复用原helper。
- **Fix/retest:** NOT_EXECUTED / PENDING；物理TAR及备份未执行。04A.2-A BLOCKED_PENDING_DIAGNOSTIC；04A.4/04B未授权，D6.1 BLOCKED，V1_NO_GO。
- **Prevention candidates:** RA-058 严格资源ID解析与跨查询一致性，RA-059 创建前后可追溯差异及primary/final失败分离；RA-054–057仅候选或部分项目证据，未通用验收/上传。
- **Status:** OPEN.

- **2026-11-30 A-D1 partial diagnostic:** 两种当前Network查询各10个完整ID、集合相等、无增减；固定R1网络存在，7条已执行Docker命令exit0且stderr为空；历史网络完整基线不可用。源初始状态匹配；现有helper身份查询exit0，但其返回值尚未验收。随后参数校验在HELPER_HOST_CONFIG前拒绝合法含空格模板（见CJ-LL-016），未执行最终快照/事件/完整隔离核验。A-D1整体FAIL_STOPPED，0.56s，无资源创建/启动/删除、数据库读写。
- **Current baseline witness (not the missing pre-create snapshot):** 2026-11-30 A-D1 console report contains the following ten network IDs. Future comparisons pin these identities, not just count. Does not establish historical R1 equality.
  - bridge: 2cfcba8079ff3ff454f68d5a3d6f878607f3d7a6f9d6562d34070ddfcbacb532
  - btwn-b5-93c11eba6002-dbnet: 527e2f34ab9c290d42b8d1570f5c8421f8a09d639bebfa61c96433409773722d
  - btwn-b5-93c11eba6002-proxynet: 0729b2b3760be82db27048392036f0dea01b9278cc2639612b44e90736cc2756
  - btwn-b6d-edge-a95760f3badd: 5a85f857f77f4d340eb7e14dc6d6714128118fd78d018cef2948c757b7102a67
  - btwn-b6d-net-a95760f3badd: 98b03c51f03f0c07e8f9befdaecc1cc14bc54a49ec139e35a3daf152d4daa99f
  - btwn-r1-c8be371179f1-net: d5c0c4e3244b72a009efe9e9fad1561d9c5e0061ba6e1152c99bb65062f11ee9
  - btwn-u9-9e6e4eed996b-dbnet: 26d1d500c154fbb1696ab55ce8a251849d375cc5ff7315cb4cd36fe28403fbdb
  - btwn-u9-9e6e4eed996b-proxynet: 023b0d2a9b31b59f8054f2e5c3bb4ef376b7e89ccfcc2bfa4bde7da4e32d2838
  - host: e64a87ed459e316dc7d3f1e862a607d5b1ce8da79444ce0af9bd0c5d4895f9c6
  - none: 5f53c580e6651dcb315dd816922f438220145189c6f1ce1f49562a2e525d4b16
- **Next:** A-D2 focused read-only checks, with fixed template argument encoding, exact current baseline pin, helper metadata and final snapshot. Historical cause remains OPEN; no helper start/recreate/remove.

- **2026-11-30 A-D2 retest:** 用户报告 RECOVERY_R1_2_RESUME_04A_2_A_D2，DIAGNOSTIC_COMPLETE / COMPLETE，1.90s；固定16个容器ID及状态、D1十个网络ID、双查询均匹配，最终六类比较无增减、源停止状态及时间戳不变。现有helper全部21项配置布尔检查true，合成fixture 3073 bytes，SHA256 3766da5f1345c62fde979b262cc6d3ba4256c5ff8c7c8e9f1c078f53aa1ad358，与预期匹配；none/目标内部网身份匹配、helper无其他网络成员关系。未创建或启动容器、未读源卷。RA-058/059项目限定复测通过。
- **Current status:** NOT_REPRODUCED（当前固定基线稳定；不是重新创建容器复现实验）；历史R1失败保留，创建前完整快照缺失、根因仍未确认。原失败未被撤销。现有helper的启动前检查已取得限定证据；下一项04A.2-A-R2仅启动该固定ID做合成TAR测试，启动前复核关键安全配置、命令hash及当前网络基线，不创建新资源。真实备份/恢复未执行，04A.4/04B未授权。

- **2026-11-30 A-R2 recurrence:** RECOVERY_R1_2_RESUME_04A_2_A_R2, 4.99s, FAIL_STOPPED. Prestart pinned baseline 10/10, helper isolation/hash PASS; only fixed helper requested start, exited|20|false due to missing cmp (CJ-LL-017). Final resource comparison found actual reported ID-set difference: removed 2cfcba8079ff3ff454f68d5a3d6f878607f3d7a6f9d6562d34070ddfcbacb532 (A-D1/D2 recorded name bridge); added 4e5c965c3743f9388dd38de32867fda9fca1db4a8fcb29ac5c77293904fae713 (name/driver/identity not verified). Both network comparisons agree, 10→10; container transition/volume/image comparisons MATCH, source state unchanged. All reported command stderr categories NONE. Evidence is an ID-set difference, not proof of why Docker changed it, nor proof that earlier D2/R1 failures had the same cause. No source/old DB start, source volume mount, new resource creation/removal request or backup reported.
- **Reopened:** OPEN, not NOT_REPRODUCED. Keep original baseline and R2 evidence. Next A-D3 read-only check: inspect current network ID/name/driver/internal/members, confirm removed ID/new ID mapping, verify all other nine pinned IDs and target internal network, source state and helper exited20, inspect bounded Docker network/daemon events where available. No restart/create/remove, no acceptance of new baseline until assessed/approved; no claim that a default bridge was regenerated before verification. RA-058/059 captured useful diffs; root cause unverified.

- **2026-11-30 A-D3 diagnostic:** DIAGNOSTIC_COMPLETE, 17.29s; comparator6/6, encoder3/3, historical report pin PASS; 16/16 containers, exact 1 volume, 5 images, source image/state match, helper exited20; dual network queries match. OLD_BRIDGE_LOOKUP exit1 NETWORK_NOT_FOUND, old bridge ID confirmed absent. New ID confirmed name bridge, driver bridge, scope local, internal false, created 2026-11-30T21:50:31.264340546Z, 0 members. Other nine IDs present; all ten inspected current network member counts zero, R1 internal identity/isolation PASS. Five final comparisons MATCH; source and helper state unchanged; no resource or database operation beyond read-only metadata. No source file content read.
- **Cause distinction:** immediate R2 comparison failure explained by default bridge ID replacement, not merely a comparator false positive. Underlying replacement trigger and earlier D2/R1 failure causes remain UNKNOWN. Historical event command timed out (CJ-LL-018); no claim of daemon restart or helper causation. Creation timestamp is reported metadata, not proof of when/why R2 difference occurred.
- **Next gate:** owner review of narrowly scoped candidate network baseline, preserve previous exact set, allow only one named bridge replacement with other nine IDs unchanged and zero members in this stopped-state scope. New registry V1.1 keeps candidate OBSERVED_UNAPPROVED; no pin promotion or implementation yet. If accepted, D4 synthetic-only full dependency inventory, retaining failed helper; exact current baseline recheck required before any create/start. CJ-LL-015 remains OPEN; no source startup, backup or restoration acceptance.

- **Owner decision (2026-11-30):** D3限定通过；明确接受默认bridge替换底层原因未明/历史事件缺失，批准仅替换该默认bridge pin，保留旧记录；BASELINE_REGISTRY v1.2 active_keys为准确10个ID。CJ-LL-015保持OPEN，未来任何新差异继续fail closed，禁止通用bridge豁免。D4仅独立无源卷工具依赖预检，禁止启动原MySQL/历史容器/失败Helper、修改源Volume。

- **2026-11-30 D4-R2 recurrence:** run 20261130_221911_a7561718, FAIL_STOPPED, CREATE_DEPENDENCY_HELPER, Unexpected helper creation resource delta; final also difference, 5.87s. Registry/historical pin/source guard/approved 10 IDs/encoder 4/4 PASS; CREATE_HELPER exit0. New helper btwn-cold-dependency-20261130_221911_a7561718 / 4767e5ca16627ee208604f66f8ce2b61aaac5b9bd05761d9c2daa01f6676ca67, created|0|false|0001-01-01T00:00:00Z|0001-01-01T00:00:00Z, start requested=false; prepared probe SHA256 b71ceb10608c596f944928e450b63fa6db9cf0fe3b80ff8cc16c09330b7a96f5 (actual Cmd not inspected). Creation and final deltas both remove 4e5c965c3743f9388dd38de32867fda9fca1db4a8fcb29ac5c77293904fae713 and add 607e4e11c10b192455ad62ff58d5052f0e924dedd7408efa19757654f598ea8e; other nine IDs and expected containers (16→17), volume1, images5, source and failed helper state match. New network name/driver/member state not verified. This establishes a second ID replacement in create window, not that helper create caused it or that Docker daemon restarted. No new start, source mount/read, DB operation, backup or package install requested. Tool inventory/isolations not executed. CJ-LL-015 remains OPEN, not a new issue. Registry V1.3 suspends active network set and preserves prior approval plus candidate; no automatic promotion. Next D4-D1 only read-only current network identity, full exact resource check, new helper isolation/Cmd hash and available engine metadata. No create/start/remove; retain both helpers. Consider explicitly approved invariant-based policy only after evidence; never blanket ignore bridge changes.

- **2026-11-30 D4-D1:** 4.04s, candidate network set and dual methods MATCH; old ID lookup exit1 NOT_FOUND; new 607e4e11...a8e confirmed bridge/local/noninternal/default_bridge flag true, Created 2026-11-30T22:19:16.401962614Z, zero members; all ten member counts zero, other nine fixed IDs present, recovery network matches. Eight final resource comparisons MATCH; 17 containers, 1 volume, 10 networks, 5 images, source and helper states unchanged. Underlying cause unknown, no new baseline approved. Independent mount gate failure CJ-LL-020 blocks helper start. Proposed policy discussion after mount diagnosis: exact IDs for nine protected networks, strict default bridge identity/attributes/membership and scoped transition evidence, explicit owner approval before any change. No general exemption.

- **2026-11-30 D4-D2 follow-through:** exact diagnostic candidate ten IDs and five image identities, 17 containers, one volume, eight final comparisons MATCH. No new network delta during read-only diagnosis; no underlying trigger established, no additional event query. Mount false positive confirmed separately (CJ-LL-020). Registry v1.5 remains blocked. Proposed next gate is owner review of a synthetic-only transition rule: exact current ten IDs before start, nine protected network IDs/metadata/members invariant, unique empty default bridge with required attributes, at most one ID substitution only within start/attach window, old absent, normalized configuration equal, explicit evidence and post-run review before new pin promotion. Any other deviation fails closed. Not a general exception or source-access authorization.

- **Owner decision 2026-11-30:** D4-D2 mount diagnosis accepted; third-generation bridge baseline and bounded network policy approved only for D4-R3 existing synthetic helper start/attach. Exact ten IDs before start, other nine identities/configurations/members invariant, at most one observed default bridge ID substitution with old absent/new unique bridge/default flag/local/noninternal/empty membership and normalized configuration equal. Capture evidence; no automatic promotion. Endpoint comparisons do not establish absence of transient intermediate events or underlying cause. No new containers or source/old/failed helper startup, source volume contents read/write or deletion. CJ-LL-015/018 remain OPEN; 017 actual probe pending. Registry v1.6; full prestart guard and policy fixtures mandatory.

- **2026-11-30 D4-R3-R2 actual retest:** 20261130_224406_4b708434, 9.07s, DIAGNOSTIC_COMPLETE_WITH_NETWORK_TRANSITION; prestart equals initial snapshot, third observed bridge replacement 607e4e11c10b192455ad62ff58d5052f0e924dedd7408efa19757654f598ea8e -> 1ae167366f8caef9ebaa8464db306b749e138df07a79aed1caa91367e13db279; old lookup exit1 NOT_FOUND. New created 22:44:14.436621628Z, helper started 22:44:14.707661184Z, finished 22:44:14.947243749Z; temporal association not cause. Unique default bridge/local/noninternal/zero members, Options/IPAM/normalized config digests match; other nine full metadata records match, exact 17 containers (only helper created->exited0), one volume, five images, 16 protected state/timestamp rows and dual network listings match. Eight network fixtures PASS. Bounded policy produced conditional review rather than blocking the synthetic test. No continuous event evidence, no proof of only one transient replacement, no root cause, no automatic pin promotion. CJ-LL-015/018 remain OPEN; registry v1.8 suspends operational set pending owner review. One-time helper start authorization consumed, no retry.

- **Owner result decision 2026-11-30:** D4-R3-R2 scoped accepted, fourth bridge 1ae167366f8caef9ebaa8464db306b749e138df07a79aed1caa91367e13db279 approved as baseline, third retired with history, registry V1.9. Cause and transient events unknown; CJ-LL-015/018 remain OPEN. D4 one-time policy consumed, no restart or transfer to A-R3. Owner authorizes A-R3 planning only; no new create/start, source volume read/write, install/pull. Further runtime gate separately approved. Plan: [TAR acceptance and metadata](BTWN_Recovery_R1_Cold_TAR_Acceptance_Plan_v1.0.md).

- **2026-12-01 PRECHECK-02 recurrence (owner-reported):** RESUME-04A.2-A-R3-P2 PRECHECK-02, run `20261201_202119_ed218b73`, main `77b2b5963fd98cb7bb138ace3d3b6d7da7561a18`, CJ-STD-001 v1.5, LL v3.11, registry v1.40. REVIEW_REQUIRED / NETWORK_IDENTITY_CHANGED, duration 5.88s, 10 commands. Local report `Testing/Runs/RESUME_PRECHECK_02_20261201_202119_ed218b73/RESULTS.json`, owner-reported SHA256 `13d6ac6d850266c8af1bcf7bab59384bb6786296bc204c483fc9edad2d346e56`; local bytes not independently inspected. Context desktop-linux; 17 containers, 5 images, 10 networks, 1 volume; image identity true, network identity false. Last command `docker --context desktop-linux volume ls -q`, exit0, no timeout. Source identity/state/mount/active consumers/helpers NOT_CHECKED. No Docker writes, source volume content access, DB writes or F drive access reported. Execution not authorized.
- **Cause / impact:** exact added/removed IDs and second listing not captured in submitted report; default bridge replacement is a hypothesis, not established for this run. Underlying trigger UNKNOWN; comparator/format difference remains possible. CJ-LL-015 remains OPEN; no new operational network pin or automatic bridge exemption. Stop normal execution; only narrowly scoped read-only diagnosis with exact ID/name sets, current metadata, independent listings, preserved prior evidence, and final comparison. Retest NOT_EXECUTED. No start/create/remove, source-volume content access, install/pull, backup or restore. CJ-LL-018 remains OPEN; V1_NO_GO. Improve failure evidence to include exact set difference, not only boolean.

- **2026-12-01 PRECHECK-02-D1 diagnostic (owner-reported):** run `20261201_202458_c95fc152`, main `38476407212ade96789498e620c73cfd61ab0e19`, LL3.12/registry1.41; 4.1s, 21 commands, final network list exit0. GitSync and prior report SHA256 PASS. Two network listings agree, 10/10, old fourth bridge ID `1ae167366f8caef9ebaa8464db306b749e138df07a79aed1caa91367e13db279` absent from list; new ID `54d45d1f326b08500bc4aa831eb5f874a07f876a756d8461b975ae4c37013c34` named bridge, driver bridge/local/noninternal/default flag true; other nine exact IDs present, all member counts zero, final ID set stable. Immediate mismatch explained by observed bridge substitution, underlying trigger UNKNOWN; historical full/config hashes NOT_TESTED, endpoint observations only, no independent old-ID lookup or full source/container guard in D1. No Docker writes, DB writes, volume content access or F access reported. Report `Testing/Runs/RESUME_PRECHECK_02_D1_20261201_202458_c95fc152/RESULTS.json`, owner-reported SHA256 `901c0c20857ce5600de14c7dc7f54f9d607d837dd420bb962ddfe72fb0fc6f86` (local file not independently inspected). DIAGNOSTIC_COMPLETE_REVIEW_REQUIRED; candidate only, CJ-LL-015/018 OPEN. Next recover original D4-R3-R2 canonicalizer/normalized projection without executing historical runner; validate historical hashes with exact algorithm and fresh read-only metadata, then separate owner review. No baseline promotion, no runtime authorization, no backup/restore.

- **2026-12-01 D2-PREP discovery (owner-reported):** run `20261201_202733_6ace122d`, main `b806c5918a883a02e93beeece855995a4ba562fe`, LL3.13/registry1.42; DISCOVERY_COMPLETE_REVIEW_REQUIRED, 6.23s. Prior D1 report SHA verified; 9 historical network and 3 bridge hash formats checked; 2754 directories, 151 PS1 files, 1 reparse point skipped, 0 scan errors, 0 Canonical-Json candidates in designated search scope. No historical script execution, Docker command, DB write or F access reported. Local report `Testing/Runs/RESUME_PRECHECK_02_D2_PREP_20261201_202733_6ace122d/RESULTS.json`, owner-reported SHA256 `4ea0b4fdd35d5c6806818c26a8efbfed7091868f2f085829fec8838a4d728c34`; not independently read. This is a scoped negative discovery result, not proof that the script is lost. GitHub reviewed-script commit 072f6d8e9df10a51ddb1892f099ddaf14d9910cc contains document changes, not the original runner; default-branch search located registry references only. Prior conversation lookup points to inline D4-R3-R2 script on 2026-11-30 around 22:40 UK, exact source not available from retrieved summary. Evidence gap: recover exact Canonical-Json / Json-Hash / Network-View and dependent helpers/callers, preserve source provenance, review statically and test against historical evidence before runtime comparison. Do not invent canonicalizer, approve candidate, or execute historical runner. CJ-LL-015/018 remain OPEN; configuration hashes NOT_TESTED, no database recovery or release authorization.

- **2026-12-01 PSReadLine discovery follow-up (owner-reported):** HISTORICAL_SCRIPT_DISCOVERY returned NOT_FOUND, zero matches for function Canonical-Json in current ConsoleHost_history.txt, Error NONE. No historical script executed, Docker commands, DB writes or F access reported. Console-only result; no new report file/hash asserted. Search did not cover every session or history format. Original algorithm remains unrecovered; historical configuration comparison NOT_TESTED. Recommend owner review of separately versioned, offline-tested new canonicalization method and fresh baseline evidence; no assertion of equivalence to old hashes, no pin promotion, no runtime permission. CJ-LL-015/018 remain OPEN.

- **2026-12-01 owner decision and new method offline evidence:** owner explicitly approved stopping repetitive source search, offline development and acceptance of a new validator, and CJ-STD-001 v1.6 source-first requirements (standard commit `aea799af6b8ffeda8a2120337af4baea0f7da600`). CJ-NET-VALIDATOR 1.0 / CJ-NET-CANON-1 prepared as independent Python stdlib candidate: strict ID/name/set, unapproved candidate registry adapter, empty member/default bridge attributes, two snapshot full equality, canonical ASCII compact sorted-key JSON (array order preserved, integer/string/bool/null, duplicate keys and noninteger numbers rejected); config projection excludes Id/Created only, separate options/IPAM hashes. Saved exact source before actual isolated Linux Python 3.13.5 execution; 30/30 synthetic cases PASS twice, saved launcher run `20261201_221332_2911f6dd`, exit0, source hashes unchanged, report SHA256 `6549f7a8939e2bf442d2b6dc01d38e6ce8ba4f69cd0d774136aff270a5aafb21`. Package SHA256 `870d8e4e82ceafdac3987be4a0eac564e0bfe1e744fcc4ff11de237d928c5ab9`, ZIP integrity checked. No live Docker/DB/F access; synthetic inputs do not establish actual runtime or historical configuration equality. Candidate source package delivered separately; not yet saved/verified on owner E drive or committed to GitHub checkpoint. Registry adapter is specific to the current blocked PRECHECK-02 schema; live capture and full container/volume/image guards separate. No new operational baseline approved. CJ-LL-015/018 remain OPEN; historical hash comparison NOT_TESTED; D3 local offline recheck pending.

- **2026-12-01 D3.3 Windows offline retest:** Owner-reported Windows D3.3 run 20261201_221910_fe929d7d at main efc7c96352bd13a96c4415dcff065e9113a0a9fc; standard1.6/LL3.17/registry1.45. Tracked clean before fast-forward, local/remote main matched; three source SHA256 matched registered candidate, saved launcher py -3 -B Testing/Scripts/CJ_Network_Validator_v1.0/run_offline.py, Python3.13.15, child exit0, 30/30 PASS, 0 failures/errors/skips, sources_unchanged True. FINAL_RESULTS.json SHA256 714fd7a2f35e1deb1082d57b2b3d47c5b78e7381c1653eb03ce48e408c8fd612; inner report SHA256 beba244f734093d71ed7444019a56fa3a686275daeabdbe69456b0bd060e56b2. Owner console evidence; local report bytes not independently inspected. No Docker commands/DB writes/F access, new baseline not approved, historical hash NOT_TESTED, V1_NO_GO. New method is validated only on synthetic fixtures across two platforms. CJ-LL-015/018 remain OPEN; no current runtime data, historical equality or source DB consistency verified. Next prepare and offline-test a separately saved read-only capture runner and full resource guards; actual live capture and fresh baseline approval are separate gates.

- **2026-12-01 D3.4-PREP offline collector:** owner agreed to continue preparation following Windows D3.3. Reviewed main `6dc77966f3eb778071d31ed36eccd5ea93056c38`, standard1.6/LL3.18/registry1.46. Reused exact CJ-NET-CANON-1 validator SHA256 (verified dependency). Saved separate Python collector, fixture tests and launcher before execution. CJ-LL-015 strict resource sets/no automatic bridge exception; 018 bounded local subprocesses and simulated timeout; 019/029 source acquisition and hash check; 020 strict array/schema checks; 021 registry contracts; 027 ordered argv/exit/stderr-presence/timeout/output hashes; 028 explicit offline execution boundary. Actual isolated Linux Python3.13.5 run `20261201_222333_1c959bae`, child exit0, 30/30 synthetic tests, no failures/errors/skips, source hashes unchanged. Valid fixture processes 66 inert argv responses (not actual Docker commands); exact 17 normalized synthetic historical rows, 5 distinct images, 10 networks, one volume, source mount, consumer exclusion and two endpoint resource snapshots; configuration, status and malformed response negative cases. FINAL_RESULTS SHA256 `d2bedb321139964e2421407453cea46cc1899f0e2d04266cc00b2a17a8f81ae7`, ZIP SHA256 `0c879501fb450df47f6986fe64f91cb66d4f6ceda8b932b9ff2eb1e912f3ea2f`, 12 entries, ZIP integrity checked. No live transport implemented, no Docker/DB/F operations. Real historical R1.1 report schema not available in inspected Batch10 map; do not invent it. Windows launcher prepares only hash-verified report shape (keys/types/counts; no record values); not full historical adapter or actual resource comparison. Local Windows branch, original report verification, historical helper full isolation/Cmd, live CLI format compatibility, historical hash equality, source checkpoint and recovery pending. Actual capture and approval separate. 015/018 remain OPEN; V1_NO_GO.

<a id="cj-ll-016"></a>
### CJ-LL-016 — Native argument shape guard rejects legitimate JSON templates

- **Detected:** 2026-11-30, RECOVERY_R1_2_RESUME_04A_2_A_D1, FAIL_STOPPED, EXISTING_HELPER_REVIEW, Unsupported native argument shape.
- **Evidence:** HELPER_IDENTITY exit0 is last executed Docker command; HELPER_HOST_CONFIG absent. Previous runner rejects any token matching whitespace or double quote; the next requested template {{json .HostConfig}} contains a legitimate space. Failure occurs before Docker process execution. No source mutation, no helper start. This is a script defect, not a Docker error.
- **Root cause:** Confirmed by code path and user runtime report: native parameter guard conflicts with legal fixed Go template arguments.
- **Proposed fix:** Keep strict argument policy; permit only fixed safe JSON field templates containing a space and quote the entire token for Windows ProcessStartInfo.Arguments. Reject arbitrary whitespace/quotes/backslashes and unsafe tokens; test accepted/rejected cases, actual JSON query exit code, then inspect existing helper (no credentials output).
- **Retest:** PENDING. A-D2 must verify legal template runtime and retain all previous safety checks without recreating/starting/removing helper. No claim of generic Windows argv support.
- **Prevention:** RA-060 restricted native argument encoder plus positive/negative fixtures; RA-058/059 partial diagnostic evidence, independent validation pending.
- **Status:** DIAGNOSED / FIX_PREPARED; A-D2 pending, source/old container start prohibited, physical restore unauthorized, D6.1 BLOCKED, V1_NO_GO.

- **2026-11-30 A-D2 fix/retest:** restricted encoder白名单只允许固定JSON模板含空格，Windows ProcessStartInfo将完整模板作为单一带引号参数；其他非白名单参数仍受安全字符限制。7/7正负向fixture PASS，HELPER_HOST_CONFIG等实际查询exit0、stderr为空；全部受检配置/最终资源比对通过，1.90s。原失败发生在guard、不是Docker本身报错。RA-060项目限定验证通过，非通用argv执行器验收。
- **Current status:** RESOLVED_SCOPED。保留原A-D1 FAIL，真实TAR运行待04A.2-A-R2；无源数据读取或修改。

<a id="cj-ll-017"></a>
### CJ-LL-017 — Synthetic TAR fixture missing cmp

- **Detected:** 2026-11-30, RECOVERY_R1_2_RESUME_04A_2_A_R2, helper 9fd9e6f48607e16f78f8b2b73434653896abdd941164889134f0e08c2b9e0ce8, PRIMARY_STAGE=RUN_EXISTING_FIXTURE, fixture SHA256 3766da5f1345c62fde979b262cc6d3ba4256c5ff8c7c8e9f1c078f53aa1ad358.
- **Observed:** CJ_MISSING_TOOL=cmp; CLI exit20, helper exited|20|false; stderr NONE. Fixture exits at first missing dependency in command -v loop; TAR runtime, restore, ACL/xattr NOT_EXECUTED. Network final failure separately tracked under reopened CJ-LL-015. No F backup.
- **Root cause (confirmed within runtime scope):** cmp is not available through command -v in the pinned helper runtime. Whether absent from the image entirely or unavailable in PATH is not independently established; later dependencies in loop are not checked, so cannot assume cmp is the only missing tool.
- **Proposed fix / next after network gate:** inspect all fixture tool availability and actual supported options with isolated synthetic-only probe; replace cmp-dependent binary equality checks with verified SHA256 equality (and existing metadata/link/sparse checks) if suitable, retaining meaningful positive/negative fixtures; alternatively choose a separately reviewed local image with necessary capabilities. No downloading packages, altering immutable helper, changing old image/container or source data as an implicit fix; preserve failed helper. New independent helper requires fresh identity/isolation/delta checks within approved scope after network diagnostic. Do not rerun unchanged failed fixture.
- **Retest:** PENDING, no fix executed yet. RA-061 full dependency inventory (collect all missing tools, avoid fail-first hiding later missing tools); RA-062 hash-based equality fixture candidate, unverified.
- **Lesson:** CJ-LL-008/009 already identified client/version/option compatibility risks. Tool presence gate protected data here but stopped at first absence; §9.1 now mandates predevelopment review and full dependency capability evidence before affected operations. Record exact actual dependencies rather than infer from image family.
- **Status:** DIAGNOSED; source stays stopped, actual backup/restore not executed.

- **2026-11-30 D4-R3-R2 actual retest:** 20261130_224406_4b708434, existing independently inspected helper exited0, CLI exit0 stderr NONE, runtime TMPFS verified, GNU tar 1.34, all 23 tool entries collected, 18 required available, optional cmp/getfacl/getfattr/setfacl/setfattr missing. REQUIRED_MISSING=0, PROBE_FAILURES=0, 16/16 core capability checks PASS including SHA256 equality positive/negative, du allocated/apparent, stat, manifest pipeline/restore, tar create/list/extract, content, metadata, hardlink/symlink/sparse content and allocation. RA-061 and RA-062 project-scoped actual PASS; reusable asset independent acceptance pending. Original failure preserved. ACL/XATTR not tested due to missing tools; SELinux label restore not tested. No source contents or F backup, actual DB restore not executed. No claim of full metadata preservation. Next separate TAR fixture/metadata strategy gate, no automatic source access or new container authorization from this result.
- **Current status:** RESOLVED_SCOPED for cmp dependency mitigation and core synthetic probe.

<a id="cj-ll-018"></a>
### CJ-LL-018 — D3 historical network event query timeout

- **Observed:** 2026-11-30, RECOVERY_R1_2_RESUME_04A_2_A_D3, NETWORK_EVENTS command EXIT_CODE=null / ERROR_CATEGORY=TIMEOUT; EVENT_QUERY_INCOMPLETE, HISTORICAL_EVENTS=UNAVAILABLE, COMPLETE_EVENT_HISTORY_VERIFIED=NO. D3 overall DIAGNOSTIC_COMPLETE, primary/final failure null, final inventory unchanged, 17.29s. Not equivalent to an empty event history.
- **Cause:** UNKNOWN. Host CLI wait expired; no Docker exit code or complete event history. Possible event query termination/daemon or time-window behavior not verified. Old bridge lookup exit1 NETWORK_NOT_FOUND is expected diagnostic evidence, not a separate defect.
- **Fix/prevention proposed:** record exact bounded since/until and host/daemon time basis, command elapsed time and timeout separately even on exception; preserve safe partial output if available; validate finite event-query behavior on read-only test before relying on it. Do not infer absence of events or automatically retry unbounded, restart Docker, or change resources. Investigate daemon diagnostic logs only if appropriate and separately scoped; redact sensitive content.
- **Retest:** NOT_EXECUTED. No claim that increasing timeout fixes it. RA-063 bounded historical event query/timeout evidence candidate. Root cause of bridge replacement still unknown; owner baseline decision required.
- **Status:** OPEN / evidence limitation; no source DB or fixture rerun.

<a id="cj-ll-019"></a>
### CJ-LL-019 — D4 local baseline registry file not found

- **Detected:** 2026-11-30, RECOVERY_R1_2_RESUME_04A_2_A_D4, run 20261130_221150_8ca906ab, STATUS=FAIL_STOPPED, PRIMARY_STAGE=REGISTRY_VERIFICATION, PRIMARY_FAILURE=Baseline registry file not found. ELAPSED_SECONDS=0, console-only.
- **Evidence:** expected local path E:\Code\Unity Hub\Code\CoupleJudge\Testing\Reports\BASELINE_REGISTRY_v1.2.json; reviewed commit 072f6d8e9df10a51ddb1892f099ddaf14d9910cc, expected Git blob c8c6af0ec6e414f0517d003d233ce213c9e7bab7. Remote registry V1.2 readback confirms that blob at the pinned commit; local Test-Path failed before any Docker command, registry key read, historical report hash, inventory collection, fixture preparation, creation or start request. Current Docker inventory NOT_VERIFIED, not an unchanged-inventory claim.
- **Cause:** local expected file absent at check; actual reason (not downloaded, wrong directory/name, etc.) not established. Process design depended on manual download without automated pinned-file preparation; do not attribute blame to operator. This is not a Docker/TAR failure and CJ-LL-017 remains pending.
- **Proposed fix:** D4-PREP read exact commit:path via local Git object database, if absent fetch only reviewed commit from verified origin (no checkout/pull/merge/reset, no business source edits). Confirm commit:path resolves expected Git blob, extract binary bytes (not PS text redirection), independently recompute Git blob SHA1 over blob header plus bytes, validate JSON registry ID/version and approved ten-key network set; create required local snapshot only if absent, never overwrite a mismatching file. Recheck saved bytes. If no access, report blocker; no unpinned latest substitute. D4 existing script remains pinned to original reviewed commit and unchanged registry blob; record later documentation review separately in PREP evidence. Full D4 retry after prep PASS, same exact safety gates, no source/old/failed helper startup.
- **Retest:** NOT_EXECUTED. Fix prepared, local Git availability/access and Windows byte extraction still require actual test. No new registry reference values observed; V1.2 unchanged. Original FAIL preserved.
- **Prevention:** RA-064 candidate pinned Git blob materialization and preflight path/byte validation, test absent/existing exact/existing mismatch, no overwrite, unavailable Git/access, raw LF/BOM differences. Read-only repo object fetch may update local Git metadata/object cache, not checked-out source. Prefer one automatic preparation workflow, no manual transcription. No claim of independent generic acceptance.
- **Initial status:** DIAGNOSED / FIX_PREPARED.
- **2026-11-30 D4-PREP actual retest:** user console report RECOVERY_R1_2_RESUME_04A_2_A_D4_PREP, PREP_COMPLETE / COMPLETE, failure=null, 6.57s. Blob hash self-test PASS; pinned commit fetched; reviewed commit 9c1cac10a5e781c572bf1b351134bbe7ebb71614 and original D4 commit 072f6d8e9df10a51ddb1892f099ddaf14d9910cc resolve the same registry blob. FILE_SOURCE=PINNED_GIT_BLOB, expected and actual c8c6af0ec6e414f0517d003d233ce213c9e7bab7 match; version1.2, 86 records, 10 approved active network keys; LOCAL_FILE_CREATED=true; saved file verified. Git fetch requested, no overwrite/checkout/merge requested; 0 Docker commands, no database queries/writes. No D4 dependency test performed and no current Docker inventory verification.
- **Current status:** RESOLVED_SCOPED for absent local registry acquisition and byte verification on this Windows/Git environment. Original failure preserved, underlying reason for original missing file not independently established; existing exact file/mismatched file, inaccessible Git and other negative/boundary cases not runtime tested. RA-064 project-scoped positive evidence, not independent reusable asset acceptance.
- **Next:** reuse original D4 script after review of latest main; registry V1.2 blob unchanged, retain original script pin and document current review commit separately. All exact resource guards still mandatory, no new authorization; CJ-LL-017 actual dependency/capability retest pending, CJ-LL-015/018 open, V1_NO_GO.

- **D4-R2 follow-through (CJ-LL-019):** REGISTRY_INTEGRITY and HISTORICAL_REPORT_PIN PASS in actual D4; original missing-file issue stays RESOLVED_SCOPED. Subsequent network failure CJ-LL-015, not recurrence of file problem.

<a id="cj-ll-020"></a>
### CJ-LL-020 — D4-D1 mount isolation assertion failed

- **Detected:** 2026-11-30, RECOVERY_R1_2_RESUME_04A_2_A_D4_D1, FAIL_STOPPED, EXISTING_HELPER_REVIEW, Helper isolation review failed; 4.04s, final verification failure null.
- **Evidence:** MOUNTS_SAFE=false; TMPFS_MATCH=true, NO_HOST_RESOURCES=true, SCRIPT_HASH_MATCH=true, other 19 of 20 helper checks true. Exact helper 4767e5ca16627ee208604f66f8ce2b61aaac5b9bd05761d9c2daa01f6676ca67 remains created with zero start timestamps; eight final comparisons MATCH. No source reads, writes or resource mutation. Original report omits actual mount array/type/details.
- **Cause:** UNKNOWN. Candidate: original pipeline @(... | ConvertFrom-Json | Where-Object { null-ne ... }) may preserve a nested or empty array as one item, causing Type/Destination assertion to fail (related CJ-LL-004/011/012). Actual unsafe mount remains possible. Do not classify as false positive without runtime evidence. Previous script did not reuse explicit array normalization or emit mount structure upon failure; record that prevention gap.
- **Next D4-D2 read-only diagnostic:** verify pinned registry, exact current inventory and source/helper states; query .Mounts independently and full container inspect parsed in memory, no raw config/credentials output; compare original pipeline shape vs normalized item-wise shape; test empty, safe single, unsafe volume/bind, wrong destination, malformed/nested/null data, fail closed. Print only sanitized mount type/destination (classify unexpected paths), source-volume reference boolean and shape counts, compare two methods; check HostConfig.Tmpfs/Binds/Mounts/VolumesFrom, never read mount contents. Record both original and corrected results. Only identify false positive if actual shape and independent methods support it. No start/create/remove or automatic network approval.
- **Status:** OPEN; RA-065 candidate strict Docker mount-array normalization and dual-read evidence. Related prior array issues remain scoped resolved; no claim of generic repair. D4 dependencies and real backup not executed.

- **2026-11-30 D4-D2 actual retest:** DIAGNOSTIC_COMPLETE / COMPLETE, 3.49s; primary/final failure null. Ten mount fixtures PASS (empty, tmpfs, volume, bind, wrong destination, nested, null, null item, object not array, missing fields). Actual direct Mounts JSON=[]; original pipeline produces count1/nested count1 and MOUNTS_SAFE=false; wrapper-object parse retains array schema, count0, safe=true. Independent full inspect count0 and safe=true, methods agree, expected HostConfig.Tmpfs and absence of host resources confirmed. Corrected safe=true, ARRAY_SHAPE_FALSE_POSITIVE_CONFIRMED. Exact 17 containers/1 volume/10 diagnostic candidate networks/5 images and eight before/after comparisons match; source/failed/new helper states unchanged; no resource or DB operations, no actual dependency probe. Confirmed cause: PowerShell pipeline preserved the empty array as one array item; assertion inspected that item as a mount. Correction: wrap raw array in JSON object and enforce schema/item whitelist; never coerce arbitrary null/objects or silently skip unsafe mounts.
- **Prevention gap:** CJ-LL-012 had already established explicit JSON array normalization; D4-D1 did not consistently reuse it. For future Docker arrays, require validated parser + actual shape/negative fixtures; do not repeat unverified pipeline patterns. RA-065 project-scoped positive and ten fixture checks passed, independent generic acceptance pending. Command-record label in D4-D2 is generic '--context' for Docker queries; this limits per-command attribution, not the observed mount results. Fix future runner labels to explicit command IDs, link to CJ-LL-014/P-05 evidence controls; initial Git rev-parse128 followed by verified fetch/lookup is an expected cache-miss branch, not a failed gate.
- **Current status:** RESOLVED_SCOPED. Original D4-D1 FAIL retained. Combined 19 other prior checks + corrected mount check support scoped metadata evidence, not a single simultaneous full prestart gate. New helper stays created, network policy remains pending owner approval, runtime TMPFS and 23-tool tests not executed.

<a id="cj-ll-021"></a>
### CJ-LL-021 — D4-R3 registry record status contract mismatch

- **Observed:** 2026-11-30, RECOVERY_R1_2_RESUME_04A_2_A_D4_R3, FAIL_STOPPED, REGISTRY_VERIFICATION, Invalid registry record: HISTORICAL_API_IMAGE, elapsed 1.77s. Registry V1.6 blob 0ae0099095ce3c9b055e2f38a8eb4c025bf4dd94 integrity PASS. Initial Git lookup exit128 followed by successful fetch/lookup/extract (expected cache-miss branch). No Docker commands, no inventory snapshots, no helper start/create/removal, no source volume read/write or DB operation. No actual resource consistency or dependency result.
- **Confirmed cause:** the V1.6 owner-approved exact five-image set includes HISTORICAL_API_IMAGE and HISTORICAL_PROXY_IMAGE, but both remained HISTORICAL_REFERENCE; Record-Value requires REFERENCE_CURRENT_RECHECK_REQUIRED. All 21 distinct keys required by D4-R3 audited against actual pinned registry: 19 pass, 2 fail status; types and formats match. Second would fail if only first corrected. Assistant omitted a full consumer-contract review when preparing V1.6.
- **Fix prepared:** registry V1.7 updates those two statuses exclusively for the already approved D4-R3 exact image inventory comparison, retains prior status, source and explicit scope; neither image may be started/pulled, no identity or general authorization change. Preserve V1.6 exact archive. Add D4-R3 key/type/status contract, static 21/21 pass, unique 5 images and 10 networks. Update original runner commit/blob/version/lesson metadata only, retain all runtime safety checks and approved existing helper. Do not bypass Record-Value or change any resource ID to pass. 
- **Prevention:** before delivery of every registry-dependent runner, validate its entire consumer-key/type/status/format/scope contract against exact published JSON; aggregate all failures, verify cardinalities/uniqueness and approved group membership, test negative missing/wrong type/status/format cases. RA-066 candidate registry consumer contract validation. Static check is not Windows runtime retest.
- **Retest:** NOT_EXECUTED; Windows registry read and full D4-R3 guard/probe pending. CJ-LL-019 file acquisition remains resolved scoped; CJ-LL-015/018 open, CJ-LL-017 pending. No automatic retry after helper start.
- **Status:** DIAGNOSED / FIX_PREPARED.

- **2026-11-30 D4-R3-R2 actual retest:** 20261130_224406_4b708434, V1.7 pinned registry integrity PASS, all 21 records PASS including both historical image records, six contract fixtures PASS (valid, missing, wrong type, status, length, hex), exact five-image comparison PASS before and after; 10 mount and 8 network fixtures also PASS. RA-066 project-scoped runtime evidence PASS, independent generic acceptance pending. No new contract error; original V1.6 failure retained. Initial Git lookup128 followed by verified fetch is expected. **Current status:** RESOLVED_SCOPED.

### CJ-LL-022 - Git inventory long-path warnings

- Date: 2026-12-01.
- Evidence: owner-reported local Git inventory at dc759884.
- Observed: four Filename too long warnings inside nested node_modules paths.
- Inventory: 147294 discovered files, including 144374 dependency/cache candidates and 2920 other candidates.
- Impact: inventory completeness not established despite script PASS.
- Suspected cause: Windows/Git long-path handling and missing dependency exclusion rules.
- Proposed mitigation: scoped local Git exclusions and long-path-enabled rescan.
- Prevention: capture stderr and exit codes separately; do not treat exit zero as proof of complete enumeration.
- Initial status: OPEN. Content review and actual retest were pending.
- 2026-12-01 R2 owner-reported retest (main a40a0fb399cb487c6fb2a245b9bc2d3abfb912cc): 16 scoped local exclusions applied; Git scan with core.longpaths=true returned exit 0, stderr 0 lines, 2920 discovered untracked files versus 147294 previously (difference 144374). Evidence: .git/inventory_R2_20261201_174010.log; not independently inspected. No deletion, development asset upload or F-drive access reported.
- Current status: RESOLVED_SCOPED for the filtered Git inventory only. Ignored paths were not enumerated; independent causal contributions of exclusions and long-path option were not tested. Remaining content/security review, shared ignore policy and checkpoint/recovery remain pending.

<a id="cj-ll-023"></a>
### CJ-LL-023 - Relative .NET file path resolution failure

- Date: 2026-12-01.
- Stage: local Git dependency exclusion configuration.
- Observed: AppendAllText failed when resolving the relative Git path against the process working directory.
- Cause: relative .NET path was resolved outside the project root despite PowerShell Set-Location.
- Impact: Lessons Learned v2.9 was published successfully, but exclusion configuration and rescan were not completed.
- Fix: use an absolute Git path, validate the parent directory, and verify written exclusion rules.
- Prevention: use resolved absolute paths for all .NET filesystem APIs.
- Initial status: FIX_PREPARED. Runtime retest was pending.
- 2026-12-01 R2 owner-reported retest (main a40a0fb399cb487c6fb2a245b9bc2d3abfb912cc): absolute Git info/exclude path validated, 16 rules added and read back, exclusion configuration PASS; subsequent inventory exit 0 and stderr 0 lines. Original failure retained.
- Current status: RESOLVED_SCOPED for the tested local exclusion operation. Use validated absolute filesystem paths in future; no claim of general filesystem or application acceptance.

<a id="cj-ll-024"></a>
### CJ-LL-024 — Batch01 remote archive restore SHA256 mismatch

- Date: 2026-12-01. Stage: independent E-drive remote source recovery, Batch01.
- Observed (owner-reported): main/registry 1.11 sync, remote checkpoint and independent fetch PASS; checkpoint 2edc97f2e67f81e860badcdb8ac08a7777a40086; git archive ZIP extraction produced 5 files but 0/5 SHA256 matched; Overall STOPPED, Restore verification failed.
- Evidence: Batch01_20261201_175155_4eb64bf2/RESTORE_VERIFICATION.csv, SHA256 3a9dc8056bfeae3f1a0867b54ef98f5c352d71866f9a0909c70011bebbf368b0.
- Impact: source recovery NOT PASSED; uploaded checkpoint retained. No basis to claim repository corruption or a complete project restore.
- Suspected cause: archive/working-tree line-ending or other byte transformation; not established. Prior staged raw blob comparison passed per owner report. Compare exact remote Git blob bytes against approved hashes, compare failed output including line endings, and inspect attributes/configuration if needed.
- Proposed correction: binary-safe Git cat-file blob extraction from independently fetched commit, new isolated output directory, verify exact SHA256 and size before writing and read back; retain first failed run. Do not rewrite checkpoint, change global Git configuration, run restored scripts or touch databases.
- Initial status: OPEN; diagnostic and actual retest were pending.
- 2026-12-01 R2 owner-reported actual retest: original failed manifest and approved review manifest verified; independently fetched repository verified; raw Git blobs 5/5 matched approved SHA256; first restored files differed only by line endings 5/5. Binary-safe cat-file extraction and readback 5/5 SHA256 matched, source sizes checked. No checkpoint rewrite, recovered script execution, database change or F-drive access reported.
- R2 evidence: Batch01_R2_20261201_175408_778a38bd/DIAGNOSTIC.csv and RESTORE_VERIFICATION_R2.csv; restore manifest SHA256 2915cb00f60f140bdf16569ee0cb01774faced0ea1777a1762754fd3164c238b. Local evidence not independently inspected.
- Confirmed byte-level cause: line-ending-only differences in the first recovered output, not corruption of stored Git blobs. Exact configuration/conversion step not isolated.
- Prevention: independently fetch pinned commit, extract blobs as binary bytes (no text pipeline), verify approved size and SHA256 before writing and after readback into new isolated directory; preserve failed reports.
- Current status: RESOLVED_SCOPED for five historical source files only. No database, runtime, dependency, full project or release recovery acceptance. Original 0/5 failure remains recorded.

<a id="cj-ll-025"></a>
### CJ-LL-025 — Batch07 registry update connector internal error

- Date: 2026-12-01. Stage: assistant-side GitHub documentation update following Batch07 source recovery.
- Observed: the registry update tool invocation returned "Script error: The tool failed internally." No successful write receipt was returned.
- Expected: publish registry v1.22 recording Batch07 commit, branch and restore manifest.
- Diagnostic readback: registry remains v1.21, blob 7aff9eba09b8958b5e49f25de72b6365df0daf4c; Batch07 commit record absent. The previously verified Batch07 checkpoint c0dadd631e0740e3179876c597bc4dd1bdee0d76 and owner-reported 3/3 actual recovery are unaffected by this documentation error.
- Cause: internal connector/script invocation failure; underlying cause unknown. Do not infer a GitHub outage or Windows project failure.
- Mitigation: register error on main and verify readback before retry; re-fetch registry and current main, validate expected blob/version and SHA256, retry only intended metadata update; verify actual content and commit after retry. No source checkpoint rewrite, database operation or F-drive access.
- Initial status: OPEN; actual retry pending.
- Actual retry: first published CJ-LL-025 at main 504a10113ab02ef09081800ee12b67f81d10049a and verified readback. Re-fetched expected registry v1.21 and retried only its metadata update. GitHub returned commit 55d7bdf8cbbc1aff69c0c4e3b520ead3dff78650 and blob ba1069c26bcd0e7fabaed551206ba7ea8ee73270; independent readback confirmed v1.22, 130 records, expected Batch07 checkpoint and main head.
- Correction: state verification before retry avoided a duplicate or blind write. Same update succeeded on retry; no underlying connector cause established, no claim of permanent infrastructure fix.
- Current status: RESOLVED_SCOPED for this registry update only. Preserve initial failure. No Windows, source, runtime or database recovery acceptance implied.

<a id="cj-ll-026"></a>
### CJ-LL-026 — Batch09 untracked non-regular filesystem entry

- Date: 2026-12-01. Stage: Batch09 CLASSIFICATION; main 6ac4f21c857617d8dd05207ab4628adfa5bf1874, Baseline Registry v1.24.
- Observed (owner-reported): baseline, previous inventory, untracked enumeration and main blob indexing reached completion; classification stopped with RuntimeError: Non-regular file. Overall STOPPED.
- Triggering assertion: stat.S_ISREG(before.st_mode) was false after the path safety check. The initial report omitted the actual path, mode, and entry type, so the specific cause is not yet established. A Git nested-repository directory entry is one hypothesis, not a confirmed diagnosis.
- Impact: Batch09 inventory and classification not accepted; no final inventory/summary was produced by the reported run. Existing six checkpoints and Batch08 results remain unchanged. No authorization to delete, move, follow links or open a nested repository.
- Proposed diagnosis: read the same untracked list with NUL delimiters and core.longpaths=true; inspect each path component using lstat, refuse reparse points and symbolic links without traversal, classify non-regular entries by mode and directory marker, capture relative path/type in local-only evidence. Distinguish directory entries from regular files and missing/unsafe entries. Do not read their contents, recurse into them, or treat them as excluded without recording.
- Proposed correction: account for every enumerated entry in the inventory, with explicit metadata-only HOLD status for verified non-regular entries; stop on unresolved read/identity errors. Separate actual file counts from directory/other entry counts; preserve initial failure and run a real retry after diagnosis.
- Initial status: OPEN. Diagnosis and actual corrected inventory retry pending.
- Owner-reported D1 (2026-12-01, main 123b43a3165281ed97dfedde434968964d990bf3): 2961 untracked entries, 2959 regular files, 2 DIRECTORY_WITH_GIT_MARKER; no other abnormal types reported. Entry accounting PASS. No non-regular contents read or nested repository traversal. Evidence: Documentation/Archive/Batch09_D1_20261201_185419_1dabdda6/NON_REGULAR_ENTRY_DIAGNOSTIC.csv, SHA256 47a2859af0a0be3d55e95e8f4d40d276aae4fc89e6a502979d2e4bb45584b569 (owner-reported; local file not independently inspected).
- Confirmed in D1 scope: Git enumeration includes two directory entries with .git markers, incompatible with the previous all-regular-file assumption. Exact first failing path was not captured in R1. No assertion about nested repository content, validity or remote protection.
- Fix prepared: pin and recheck D1 diagnostic, validate path components using lstat without following links; account for the two directories as metadata-only nested-repository HOLD, do not recurse or read their contents. Keep strict rejection for unexpected entry types or missing/changed identities. Report regular files separately; perform complete Batch09 classification retry before closing.
- Prepared status: DIAGNOSED / FIX_PREPARED; actual corrected inventory retry pending.
- Owner-reported R2 actual retest (2026-12-01, main c4094a315a20a9c1dc061a7e9498bbd48a2c1e05): D1 diagnostic SHA256 PASS, two directory identities 2/2 PASS, 2962 untracked entries (2960 regular files and two nested-repository directory holds); all 237 priority paths present; 2725 other entries classified (2638 hashed, 87 metadata only), entry accounting PASS. Six checkpoint heads verified by local script. Overall PASS_SCOPED. No nested repository traversal, non-regular content reads, script execution, database change, deletion or F-drive access reported.
- Evidence: Documentation/Archive/Batch09_R2_20261201_185656_ede074a5/OTHER_ASSET_INVENTORY.csv, SHA256 60dd55b854ca461039f7e58bcb065aef9b40eb3c71bb16e90f2e2638c387f277; SAFE_SUMMARY.json, SHA256 43e111d404ee02dd4ccf221deaeebcb526bc4ceb7a4ebddaf3fe93cdfd2bf402 (owner-reported, local files not independently inspected).
- Prevention: separate regular files from directory entries before reading; retain explicit metadata-only holds and stop on unexpected types or identity changes; pin diagnostic evidence, use NUL-delimited Git paths and validate filesystem components. Do not assume directory contents or protection from a .git marker.
- Current status: RESOLVED_SCOPED for the corrected inventory of these entries. Original failure retained; nested repository contents/remote protection, historical exact path set, other content review and actual remote recovery remain unverified.

<a id="cj-ll-027"></a>
### CJ-LL-027 — FINAL ASSET GATE Docker read-only inspect failure

- Date: 2026-12-01. Stage: DATABASE_METADATA_GATE; main dba58f58a863bd41966cba62e12354ca381e0d38, Baseline Registry v1.38, LL v3.8.
- Owner-reported actual result: stages 1–4 completed without a reported error, stage 5 stopped with RuntimeError: Docker read-only query failed: inspect. Overall STOPPED; no final acceptance JSON reported.
- Confirmed defect in diagnostic evidence: the wrapper discarded native stderr and actual exit code, and used only the subcommand name; the exact failed inspect invocation is not distinguishable from the console report. Root cause of Docker failure unknown. Daemon unavailable, missing container, context/resource mismatch or CLI/template error are hypotheses, not findings.
- Impact: final combined acceptance incomplete; prior independently tested frozen asset byte recovery remains valid within its scope. Database resource identity/state and consistency/restore not established by this run. No Docker mutation or source-volume content access authorized; the script contains read-only queries only.
- Next diagnostic: verify current main/registry and local CLI context endpoint without starting Docker; query server availability and classify native exit/stderr locally; only if server responds, independently query exact registered source ID and individual safe fields/mount metadata. Preserve command labels, exit codes, redacted error classifications, and local-only stderr evidence; never expose Env, credentials, raw inspect or volume contents. Stop on absent/mismatched identities, active consumers or unavailable daemon; no automatic restart, reset, creation, or baseline promotion.
- Proposed design correction: keep file-asset evidence acceptance separate from Docker metadata diagnostics, because CJ-STD-001 v1.5 §7.2 requires consistent database backup/restore before relevant risky operations, not as a substitute for daily file recovery. Preserve the failed combined run and actual database risk gate. Any independent file gate retry must verify its full scope; no unconditional PASS or change of safety criteria.
- Initial status: OPEN. Diagnostic, correction and actual retest pending.
- Owner-reported D1 actual diagnostic (2026-12-01; main e1b03679ffcf13f2352e0eaff9f9cb73dd9b68ff): CLI, CONTEXT, SERVER, SOURCE_ID, SOURCE_IMAGE, SOURCE_STATE, SOURCE_MOUNTS, SOURCE_VOLUME, ACTIVE_CONSUMERS all exit 0 (9/9). Source identity, volume binding and volume metadata PASS; source exited; zero active consumers. Database resource gate SOURCE_STOPPED_NO_ACTIVE_CONSUMER. Evidence: CoupleJudge_Recovery_Verification/FINAL_GATE_D1_20261201_200216_acee41f8/DIAGNOSTIC_SUMMARY.json, SHA256 1a963f22c65844b0792fe252924e4f37190f52824b77116ddc01e2d3a0a0498e (owner-reported; local file not independently inspected). No mutations, source-volume content reads or F access reported.
- Confirmed correction at diagnostic scope: individual read-only queries with command labels and actual exit code plus separate local stderr evidence/hash all passed. Original compound command was not identically rerun; original error did not recur in D1, exact native failure/root cause unknown. Do not claim daemon was down, template was invalid, or root cause fixed.
- Next correction: independent asset-only final gate with full pinned evidence coverage and explicit retention exclusions; D1 is separate metadata evidence, not proof of consistency, a physical database backup or recovery. No source start/read/write, container creation/removal, installation/pull or runtime pin promotion authorized.
- Current status: NOT_REPRODUCED (original cause remains open); D1 diagnostic PASS_SCOPED; final asset-only retry pending. Prior failed combined run preserved.
- Owner-reported R2 actual retest (2026-12-01, main 8cc93df4d727d2deee5975506a5a533b39515f38): separate file-asset evidence gate PASS_SCOPED; eight checkpoint heads and four indexes, ten historical remote manifest hashes and row counts (2263 rows), recent remote/local/nested evidence and frozen inventory 2962/2962 reconciled; 18 additional local evidence files accounted; zero unknown new entries. D1 diagnostic report hash and nine successful queries rechecked as recorded evidence; no live Docker recheck in R2. Final report CoupleJudge_Recovery_Verification/FINAL_ASSET_GATE_R2_20261201_200517_5ace83b6/FINAL_ASSET_ACCEPTANCE_R2.json, SHA256 f0ca8193c24aca04c5621f5c1609a43a2696b25ad1f317043e46f6b9e4135c50 (owner-reported, local file not independently inspected).
- Corrected acceptance architecture verified at R2 scope: independent file evidence gate no longer depends on a live Docker query, D1 recorded metadata evidence kept separate, original R1 failure retained. R2 rechecked registered manifests, not a new full byte restore or live database test. No Docker commands, DB changes, asset uploads, deletion or F access reported. The original native inspect failure remains NOT_REPRODUCED, cause unknown; only the diagnostic/reporting and separate-gate workflow correction is PASS_SCOPED. Database consistency and actual recovery remain open; no runtime operation authorization.

<a id="cj-ll-028"></a>
### CJ-LL-028 — Illustrative report marker executed as command

- **Observed (owner console):** `REPORT_SAVE = "CONSOLE_ONLY"` pasted as a command, CommandNotFoundException / ObjectNotFound. The assistant had displayed it as an illustrative code block rather than clearly labeling it non-executable. No project or Docker/DB mutation reported; no numeric process exit code supplied.
- **Correction:** clarified it was a historical report field, not a command; provided separately labeled read-only history search, which returned NOT_FOUND / Error NONE. This does not prove the historical script is lost.
- **Prevention:** explicitly label non-executable examples as text; distinguish copyable executable instructions, save exact future development/test source and version references before execution; no claim of independently validated preservation until actual evidence. Status OPEN for preventive workflow verification; no historical script replay required. 2026-12-01 owner approved v1.6; new synthetic candidate saved before execution and launcher evidence retained in isolated environment; local E-drive adoption and end-of-day traceability not yet verified.

<a id="cj-ll-029"></a>
### CJ-LL-029 — Network validator source files absent at expected local paths

- **Observed (owner console):** D3.3 preparation; Git remote/main/local HEAD matched `f2af5246be526beb72e307c82dcebcd835e07e36` after fast-forward, tracked status initially clean. Get-FileHash -Algorithm SHA256 -LiteralPath for three registered files under Testing/Scripts/CJ_Network_Validator_v1.0 returned Resolve-Path PathNotFound / ItemNotFoundException. Numeric exit code not supplied. No Python execution shown. Local offline acceptance not executed; no live Docker or database action authorized.
- **Diagnosis:** Candidate source was separately delivered in ZIP, not in main. Assistant independently reopened the delivered ZIP in its isolated environment: 16 entries, registered archive SHA256 870d8e4e82ceafdac3987be4a0eac564e0bfe1e744fcc4ff11de237d928c5ab9 matches; all three expected paths present. Whether local ZIP is downloaded, extracted or nested one level too deep is UNKNOWN, not a confirmed cause. Related file-acquisition prevention CJ-LL-019; distinct delivery-path issue.
- **Correction plan:** verify the actual downloaded archive hash against registry, extract to designated E-drive project root without overwriting existing files or following unexpected links, preserve original archive, verify source paths and all three registered SHA256 values, and only then run the saved offline launcher. Reuse exact existing candidate, no new algorithm or pin; do not run the launcher until prerequisites pass. Local test and provenance/retest pending. Keep GitHub source checkpoint pending review. No Docker/DB/F access, no new baseline promotion. OPEN.

- **2026-12-01 actual D3.3 retest:** Owner-reported Windows D3.3 run 20261201_221910_fe929d7d at main efc7c96352bd13a96c4415dcff065e9113a0a9fc; standard1.6/LL3.17/registry1.45. Tracked clean before fast-forward, local/remote main matched; three source SHA256 matched registered candidate, saved launcher py -3 -B Testing/Scripts/CJ_Network_Validator_v1.0/run_offline.py, Python3.13.15, child exit0, 30/30 PASS, 0 failures/errors/skips, sources_unchanged True. FINAL_RESULTS.json SHA256 714fd7a2f35e1deb1082d57b2b3d47c5b78e7381c1653eb03ce48e408c8fd612; inner report SHA256 beba244f734093d71ed7444019a56fa3a686275daeabdbe69456b0bd060e56b2. Owner console evidence; local report bytes not independently inspected. No Docker commands/DB writes/F access, new baseline not approved, historical hash NOT_TESTED, V1_NO_GO. Earlier file list showed four expected files at designated directory. File placement corrected and three source byte fingerprints verified, so CJ-LL-029 RESOLVED_SCOPED. Exact initial download/extraction cause remains UNKNOWN; actual downloaded archive hash and all other archive entries were not independently checked locally. Preserve original PathNotFound evidence. Source checkpoint and recovery verification pending.

- **2026-12-01 recurrence, D3.4-PREP:** owner console shows fast-forward and exact main `9e6b903d3a125b1b7b26cb6f0ec0fa60c792a283`, initial tracked clean. Get-FileHash for `Testing/Scripts/CJ_Docker_Collector_v1.0/run_offline.py` failed PathNotFound; subsequent `py -3 -I -B Testing/Scripts/CJ_Docker_Collector_v1.0/run_offline.py --reviewed-main 9e6b903d3a125b1b7b26cb6f0ec0fa60c792a283` failed Python Errno 2 (can't open file), no collector tests ran. Numeric process exit not supplied. The collector was delivered separately as ZIP, not in main; local archive/download/extraction status UNKNOWN. Reopen 029 for recurrent delivery failure, retain prior validator scoped retest. Correction: verify downloaded archive against registry, preflight exact paths/no overwrite/reparse checks, preserve original and verify registered sources/dependency before offline launcher; stop automatically on missing file or mismatch. Prefer future reviewed source checkpoint delivery to eliminate manual placement. No Docker/DB action, runtime approval or pin change. Windows collector acceptance PENDING.

- **2026-12-01 further placement check:** owner Get-ChildItem -LiteralPath for the complete Collector v1.0 directory still returned PathNotFound/ItemNotFoundException; no script ran. Exact original ZIP independently reopened: SHA256 0c879501fb450df47f6986fe64f91cb66d4f6ceda8b932b9ff2eb1e912f3ea2f, 12 entries, four exact source entries and hashes match registry. Local extraction/download status still unknown. Repeated manual placement instructions ineffective; use a saved, guarded acquisition procedure with explicit ZIP selection, registered archive and per-entry hashes, no overwrites or unexpected links, and final evidence; no collector execution until verified. Checkpoint delivery remains pending actual source publication/byte verification; do not claim it exists. 029 remains OPEN.

- **2026-12-01 corrective delivery checkpoint:** reviewed four exact offline candidate source/manifest files from verified ZIP, replay-only core/tests and launcher restricted to Git, local report hash/shape and synthetic subprocess. No real user data, credentials, backup, raw logs, or ZIP uploaded. Dedicated branch `checkpoint/2026-12-01-docker-collector-v1-source`, final commit `2151289ccf6b18702c0b0e2f3f5db7d9c1d79386`; all four original Git blob IDs and remote readback match. No main merge or source execution. Next recover original blob bytes by fixed commit without checkout, verify registered SHA256 and dependency, never overwrite differing local files, then Windows synthetic acceptance. Local recovery still untested; 029 OPEN, historic report shape/real capture pending, no new network pin or runtime authorization.

- **2026-12-01 actual corrective recovery:** Owner-reported R2 run 20261201_224202_45b7eda8 at main f4ae42c3fa0301bc20d1a926dd95c41743707bb9; standard1.6/LL3.24/registry1.50; origin unchanged, exact checkpoint 2151289ccf6b18702c0b0e2f3f5db7d9c1d79386; original R1 source hash verified and retained, four collector source/manifest hashes matched, isolated run copies retained, dependency hash PASS, recovery child exit0, overall PASS_SCOPED. R2 source Testing/Scripts/CJ_Collector_Recovery_R2_20261201_224202_48dc459f.py SHA256 8e5bc47cf5e9f4282dda5e20e9d28129520ff86dffbce0ada3910205f9ad04bd; recovery report Testing/Runs/CJ_COLLECTOR_RECOVERY_20261201_224202_45b7eda8/RESULTS.json SHA256 42387fa8aee411af59d001204e7d1508b400c0a1a83a592b94d87b1a1510e9bb. Collector Windows run 20261201_224208_80221a3f Python3.13.15 exit0, 30/30 PASS, 0 failures/errors/skips, sources unchanged; FINAL_RESULTS SHA256 ed70a6b75a8137f1b3d9bf86230daeb1d3814f80dd081c2d29895dc2f1318652; inner report SHA256 74e428a5c4857fbbd1bbebcd81b541bcddf9f39eb64482b2a7ff495b8e8b5b6d. Historical R1.1 report hash PASS and shape reported: CONTAINERS list[14] keys configured_ports,id,image,listed_state,mount_types,mysql_tmpfs,name,network_count,runtime_ports,state; IMAGES list[3] keys available,id; FIELD_ERRORS list[0]. No raw record values disclosed. Historical report schema observed, not adapter implementation or proof of historical configuration equality. All local evidence owner-reported; connector did not independently inspect local bytes. No Docker commands/DB writes/F access or new baseline approval. CJ-LL-029 RESOLVED_SCOPED for both tool deliveries; checkpoint byte recovery demonstrated for the four collector files only, not entire project or all dependencies. Original manual placement failure cause remains unknown.

- **2026-12-03 recurrence — R2 Windows acquisition:** owner console at PS C:\Users\Cui shows Python311 cannot open the exact expected `Testing/Scripts/CJ_Docker_Collector_v1.1_L3_P1AB_R2/run_p1ab.py`, Errno 2; numeric process exit not supplied. Launcher did not start, no R2 Windows run ID, test, Git synchronization or report from this attempt. Independently reopened delivered Windows ZIP, SHA256 `3b0bd1fe374d355c5ccd53a139552b32051a01f9368f6ddbbf7bcfe6843b0f05` exact, ZIP integrity PASS, seven expected entries including the launcher at its correct relative path. Actual local download/extraction/path state UNKNOWN; extra outer extraction directory is a hypothesis only. Reopen 029 for this occurrence; previous successful recovery remains historical. Correct acquisition without overwrite or links, verify expected local directory and manifest, preserve archive, no new algorithm or source revision. Read-only path confirmation pending; no test retry or new implementation performed. Record in existing PR20 draft, keep exact pinned PR19 main unchanged; LL_ERROR_RECORD=PENDING_SYNC until approved documentation reconciliation. No Docker/DB/F drive. R2 isolated 88/88 unchanged.

<a id="cj-ll-030"></a>
### CJ-LL-030 — Checkpoint recovery origin string mismatch

- **Observed (owner console):** D3.4 CHECKPOINT RECOVERY run `20261201_223836_a2415adf`, intended main f8956346d38b28b9de642c84814f2de694ab7488, checkpoint 2151289ccf6b18702c0b0e2f3f5db7d9c1d79386; stopped at first gate with UNEXPECTED_ORIGIN, REVIEW_REQUIRED, recovered=[]; LL_PRECHECK/BASELINE_PRECHECK PENDING, LL_RETEST NOT_EXECUTED. No fetch, merge or source recovery reached by the script; no Docker/DB/F activity reported.
- **Source evidence:** `Testing/Scripts/CJ_Collector_Recovery_20261201_223836_7216a46f.py`, owner SHA256 eff1c346a3794c911f1f4d1937c392bcd185d1f638ee346584a880b4102a44b9. Report `Testing/Runs/CJ_COLLECTOR_RECOVERY_20261201_223836_a2415adf/RESULTS.json`, owner SHA256 a46a41e062a96bfd3576cbca775a8bbe0c7afd5f3659bcdf980ac82a7ed236ef. Local bytes not independently inspected. Exact native output not provided; no numeric process exit in pasted result.
- **Diagnosis:** previous helper accepted only literal HTTPS URL without .git suffix; the actual origin string is not yet known. Harmless .git suffix/case variation is a hypothesis, not a confirmed root cause. A different repository, credentials, port, or transport must not silently pass. Do not change origin or disable identity guard. Classify locally without publishing raw URL or credentials, allow only explicitly reviewed exact repository forms; verify current remote main and fixed checkpoint and all source hashes before recovery. Preserve previous helper and report; use distinct version for correction and validate before retry. 029 remains OPEN, offline collector tests not executed, no baseline promotion.

- **2026-12-01 origin diagnostic follow-up:** owner-reported read-only CJ-LL-030 ORIGIN DIAGNOSTIC: Git exit 0, HTTPS_WITH_GIT_SUFFIX, origin modified NO, Docker commands NO, database writes NO. Diagnosis confirmed within the reported classifier: configured fetch URL matches the same HTTPS repository including .git suffix (case-insensitive match); old literal no-suffix assertion rejected it. No raw URL/credentials disclosed; console-only diagnostic, no new local report hash claimed. Correct only the reviewed HTTPS repository-form allowlist (same host/owner/repo, optional .git, case-insensitive exact match), preserve rejection of all other forms, and refresh reviewed main/LL/registry pins. Derive a distinct saved R2 from the hash-verified historical R1 with exact guarded replacements; preserve original and failed report. Recheck remote main, pinned checkpoint, byte hashes and dependency; no changes to origin or Docker/DB, no new baseline approval. CJ-LL-030 remains OPEN pending actual recovery retest; CJ-LL-029 remains OPEN pending source placement/hash and Windows offline result.

- **2026-12-01 actual R2 retest:** Owner-reported R2 run 20261201_224202_45b7eda8 at main f4ae42c3fa0301bc20d1a926dd95c41743707bb9; standard1.6/LL3.24/registry1.50; origin unchanged, exact checkpoint 2151289ccf6b18702c0b0e2f3f5db7d9c1d79386; original R1 source hash verified and retained, four collector source/manifest hashes matched, isolated run copies retained, dependency hash PASS, recovery child exit0, overall PASS_SCOPED. R2 source Testing/Scripts/CJ_Collector_Recovery_R2_20261201_224202_48dc459f.py SHA256 8e5bc47cf5e9f4282dda5e20e9d28129520ff86dffbce0ada3910205f9ad04bd; recovery report Testing/Runs/CJ_COLLECTOR_RECOVERY_20261201_224202_45b7eda8/RESULTS.json SHA256 42387fa8aee411af59d001204e7d1508b400c0a1a83a592b94d87b1a1510e9bb. Collector Windows run 20261201_224208_80221a3f Python3.13.15 exit0, 30/30 PASS, 0 failures/errors/skips, sources unchanged; FINAL_RESULTS SHA256 ed70a6b75a8137f1b3d9bf86230daeb1d3814f80dd081c2d29895dc2f1318652; inner report SHA256 74e428a5c4857fbbd1bbebcd81b541bcddf9f39eb64482b2a7ff495b8e8b5b6d. Historical R1.1 report hash PASS and shape reported: CONTAINERS list[14] keys configured_ports,id,image,listed_state,mount_types,mysql_tmpfs,name,network_count,runtime_ports,state; IMAGES list[3] keys available,id; FIELD_ERRORS list[0]. No raw record values disclosed. Historical report schema observed, not adapter implementation or proof of historical configuration equality. All local evidence owner-reported; connector did not independently inspect local bytes. No Docker commands/DB writes/F access or new baseline approval. CJ-LL-030 RESOLVED_SCOPED for observed same-repository HTTPS .git suffix. Origin guard retained; no blanket approval for other URL forms. Preserve original R1 failure. Further live collector design and acceptance separate; CJ-LL-015/018 remain OPEN.

<a id="cj-ll-031"></a>
### CJ-LL-031 — Historical state evidence and collector contract gap

- **Observed:** Owner D3.4-ADAPTER-D1 run 20261201_224723_153c88f1, main 5c44a5e59670a13af9568fd97ca78b080850fe72, std1.6/LL3.25/registry1.51, DIAGNOSTIC_COMPLETE_REVIEW_REQUIRED, error NONE, Git sync and original R1.1 report SHA PASS, ID fixtures 3/3. Historical 14/14 unique full IDs, three additional distinct registry IDs, overlap0, union17; all 14 historical image references match five registered images. All ten historical fields present in 14/14 rows, id/name/image/state/listed_state/mount_types/network_count strings, mysql_tmpfs bool, configured_ports/runtime_ports lists. Historical state is string, not full state object. Collector nested Status/Running/ExitCode/OOMKilled/StartedAt/FinishedAt coverage 0/14 each; direct historical state string is available but not a verified exited value for every row. Three added observations state/exit_code/oom_killed 3/3; started_at/finished_at 2/3 (failed fixture missing). Source Testing/Scripts/CJ_Historical_Adapter_D1_20261201_224723_c86fde14.py SHA256 ddeed1d1bbfaec9b8164fe0e4d07cd764a0e50b6f93b323fce7e1e04a0c53ca3; report Testing/Runs/CJ_HISTORICAL_ADAPTER_D1_20261201_224723_153c88f1/RESULTS.json SHA256 8c08227c3e085e3860d7d2c18cdf471fde876dde5520f656f5723667d6124526. Owner-reported, no independent local byte or field value read. No Docker commands/DB writes/F access, no new baseline approval.
- **Impact:** identity reconciliation passed, not full historical container state acceptance. Collector v1.0 was reviewed at checkpoint 2151289ccf6b18702c0b0e2f3f5db7d9c1d79386; its synthetic contract requires all 17 rows to contain Image and complete six-field State and pins registry 1.46. Current registry is newer; do not execute this core as a live guard. This is an evidence/contract gap rather than a failed D1 execution.
- **Next:** bounded search of existing historical evidence for missing state fields (exact pinned source, provenance and matching full IDs, no raw secret output); check actual historical status values, name/image and other comparable fields. If insufficient, explicitly record unknowns and propose independent fresh read-only candidate observations, with historical vs newly observed fields distinguished and owner approval of any policy/baseline transition. No fabricated exit codes/timestamps or blanket substitution, no silent weakening of exact comparison; actual capture and operational approval separate. Preserve 015/018 OPEN and V1_NO_GO. Revised adapter/collector contract needs distinct version and offline regressions before use.

- **2026-12-01 D2 bounded review:** Owner D3.4-ADAPTER-D2 run 20261201_225120_5325054f at main b94a23f8aa40e8d41990c1055f99b2487d59163f, std1.6/LL3.26/registry1.52, DIAGNOSTIC_COMPLETE_REVIEW_REQUIRED, error NONE, schema fixtures 4/4, Git sync and historical SHA PASS; 17 expected IDs, original 14 historical status running3/exited11. Four pinned reports matched: R1.1 PREFLIGHT matched2/Running coverage2; DIAG matched14/Status coverage14; INSPECT FIELDS matched14/Status coverage14; R1_D4 matched0 by scanner. All complete-state sets0, conflicts0. One additional candidate checked, no hits/skips/parse errors/truncation. Source Testing/Scripts/CJ_Historical_Adapter_D2_20261201_225120_c0af4842.py SHA256 ae6721d4b7ac72e40d37b7a1d60e6982cde8fe016347226834275532cebe55e6; report Testing/Runs/CJ_HISTORICAL_ADAPTER_D2_20261201_225120_5325054f/RESULTS.json SHA256 a364bb944f4688f235596f893d87d756a5787e9006bb7aaa91019695f7104579. No Docker/DB/F access; no operational approval. Local bytes not independently inspected. Scanner recognizes explicit full-ID rows and supported schemas only; same-document field coverage is not proof of a single observation. No complete sets found, no cross-report merge. Recommend ending bounded search, not exhaustive or an evidence waiver. 031 remains OPEN. D3 propose immutable historical identity/attributes, timestamped partial state with UNKNOWN, separate complete fresh read-only candidate, exact pre/post endpoint comparisons and strict source/helper/consumer checks. Owner approval required for new policy, actual capture and operational promotion separately. Historical network hash NOT_TESTED, 015/018 OPEN, V1_NO_GO.

- **2026-12-01 D3 owner decision and contract:** owner explicitly agreed to end this bounded historical state evidence search and approve four-layer contract plus Collector V1.1 offline development and acceptance. Preserve original evidence gaps; no blanket historical equivalence or operational waiver. Formal design [CJ-DOCKER-LAYERED-1.0](BTWN_Docker_Collector_V1_1_Layered_Baseline_Contract.md), commit 26f8028fbc0572270e414a98b13b8b3bb62dd374, blob 1e84db578908f5cbaee0cb9179a7b22b01a27e55, independently read back. Distinguish immutable historical identity, timestamped partial state with UNKNOWN, complete fresh candidate, separately approved operational baseline; strict source/helper/consumer isolation and exact endpoint guards retained. 031 OPEN until implemented and reviewed; 015/018 OPEN. V1.0 unchanged. D4 versioned adapter/replay implementation and D5 actual offline regression pending; transport/live capture and baseline approval separately gated. No Docker/DB/F access or runtime authority.

- **2026-12-01 D4-A implementation and isolated test:** D4-A pure L1/L2 adapter, reviewed main 1f5d125fbccca018883e4debc7ad1758a3b5f404, std1.6/LL3.28/registry1.54 and approved contract CJ-DOCKER-LAYERED-1.0. Reused LL020 strict schema, 021 typed pins/version, 024 raw-byte Git recovery, 027 independent diagnostics, 029/030 checkpoint delivery, 031 provenance/UNKNOWN, 032 exact SHA guards; 015/018 remain OPEN. Saved core/test/isolated launcher/manifest before run; isolated Linux Python3.13.5 actual run 20261201_225844_95bdf306, 24/24 tests PASS, failures/errors/skips 0, exit0, sources unchanged. FINAL_RESULTS SHA256 11c5d93ca0fbdeec8b8ff20587df6158d5ad4f84229fc5c108999d3c76f1cf66; inner report 013e2af65e5d027d1155737b2c99e888dddd3bdf3504e498903b55d22cec1754. ZIP 7fcc899d1d9f1ed771c473f7d83a3118be70367ed9ba7860454fc7744459d818, 10 entries, integrity PASS. Four exact reviewed source/manifest files published on independent checkpoint checkpoint/2026-12-01-collector-v11-d4a at e67369c8d102f7879b80e3ff7af0780971a1cf03, original blob identities and pinned-commit readback 4/4 PASS. No main merge, real historical report input, Docker/DB/F access, or operational approval. Output tagged OBSERVED/UNKNOWN with no equality promotion, 14+3 identity schema and five-image set. D4-A only, not complete contract: strict historical row value/name/listed-state mappings must be tested on local original; preflight Running earlier separate observation and complete per-field report provenance/mapping still pending; no L3 comparator, helper 20/20 configuration evidence/guard, full v1.0 regressions, Windows launcher/acceptance, or local checkpoint recovery. Isolated test launcher intentionally rejects Windows. Preserve unknowns; do not infer helper image or missing timestamps. CJ-LL-031 stays OPEN.

- **2026-12-01 D4-B candidate metadata comparison:** D4-B candidate metadata comparator only, reviewed main bdb4ff6a7f91755f2257b7f2d53f7bcf96195677, std1.6/LL3.29/registry1.55, contract CJ-DOCKER-LAYERED-1.0. Reused LL015 strict candidate network identities, 018 no event-history inference, 020 strict arrays, 021 typed pins, 024 exact-byte recovery, 027 separate evidence, 029/030 checkpoint delivery, 031 provenance, 032 exact preconditions. Independently verified unchanged D4-A core/tests and CJ-NET-CANON-1 dependency bytes from pinned packages before use; saved six executable files and manifest before execution. Actual isolated Linux Python3.13.5 run 20261201_230507_6faea8bf, 45/45 synthetic PASS (24 unchanged D4-A regressions plus 21 new), exit0, failures/errors/skips0, sources unchanged. FINAL_RESULTS SHA256 235e1244ff816b27a115ffab3c5e62c2a91ed9073b150fa7432be328e2bcd34e; inner report 288d73111a5e86b8396453b3b933aa00c1e2ad510a816e22f2957ed42f9b284e. ZIP 13 entries integrity PASS, SHA256 f736cd17e1558057ba575df154bf8557a85beccbe518d8c222331e338489be9f. Independent checkpoint checkpoint/2026-12-01-collector-v11-d4b commit 60cb329146c6a4953ff800b611e85e43d186a076, 7/7 pinned-commit Git blob readbacks identical to local test-source blob IDs. No main merge, real data or raw sensitive evidence uploaded. Candidate comparison validates 17/5/10 synthetic identity sets, complete typed state, pinned three later state fields, source named RW mount and consumer exclusion, selected volume metadata, historical image/name and state comparison, UNKNOWN and temporal difference classification, endpoint state/mount/network equality. No automatic approval. Explicit hard-coded unverified gates SOURCE_FULL_CONFIG, DEPENDENCY_HELPER_FULL_CONFIG, FAILED_HELPER_FULL_CONFIG, HISTORICAL_ATTRIBUTE_MAPPING. This is not full L3 or 20/20 helper isolation equivalence: independent volume listing absent, only selected volume object, no full config projection, no Cmd hash/security/ports/tmpfs policy checks, no timestamp ordering check, earlier preflight observation and real historical row mapping pending, no live transport or actual CLI validation, no Windows recovery/launcher or v1.0 full replay regression. Runner is isolated Linux only; no Docker/DB/F access. Preserve v1.0/D4-A, do not infer historical equality or approval. 031/015/018 OPEN.

- **2026-12-01 D4-C selected configuration review:** D4-C selected normalized config review, reviewed main 594e85e6237a6f0184abb3937f1412d830fb609b, std1.6/LL3.30/registry1.56/contract CJ-DOCKER-LAYERED-1.0. Reused LL015 exact network IDs, 018 no event-history inference, 020 typed arrays, 021 typed pins, 024 exact byte recovery, 027 separate diagnostic evidence, 029/030 checkpoint and URL controls, 031 provenance/UNKNOWN, 032 exact preconditions. Reviewed source design v1.1 and cold TAR plan v1.0, prior D4 helper review commit paths only docs; exact historical CapAdd set, tmpfs option string and Cmd argument extraction contract not evidenced here. No new broad search. Independently verified D4-B ZIP SHA and all six executable source hashes plus manifest, saved D4-C source/test/launcher/manifest before execution. Actual isolated Linux Python3.13.5 run 20261201_231301_226ef6fc, 72/72 PASS (24+21 unchanged regressions and 27 new), exit0, 0 failures/errors/skips, sources unchanged; FINAL_RESULTS SHA256 2875bb0e13ab1891662e1210b3ecd8a63e53765975732361ecab5b0a6a44c1c0, inner report 025fdafae9a6a6220eb2306d82cb8d9e074b7336051c2955756bb36be4b2861c. ZIP 17 entries integrity PASS SHA256 706b549420f1f0fd2fa3cca509f37d47523daa4e9d52889e962f7941db7f50bd. Checkpoint 1c1993f81c096a0dfaeba2efc909be48707d6a9c inherits seven exact D4-B blobs and adds four exact D4-C blobs; fixed-commit readback 11/11. D4-C selected synthetic checks: exact independent volume-name list, 17 normalized config records, nanosecond-aware timestamp ordering, protected source/failed/helper host-resource restrictions, source network-mode and data tmpfs exclusion, selected dependency isolation predicates and UTF-8 script text SHA check against synthetic pin, full selected projection endpoint comparison. No proof of actual Docker projection or historical configuration equality; input script is separately supplied normalized text, not independently extracted from actual Cmd. CapAdd and tmpfs option values not validated against historic exact values, full source and failed/dependency helper configuration and history attribute mapping remain unverified. Six hard-coded blockers SOURCE_FULL_CONFIG, DEPENDENCY_HELPER_FULL_CONFIG, FAILED_HELPER_FULL_CONFIG, HISTORICAL_ATTRIBUTE_MAPPING, NORMALIZED_PROJECTION_TRANSPORT, HELPER_CAPADD_TMPFS_CMD_ARGV_PROVENANCE. No v1.0 full replay regression or Windows/real-history test yet; no operational approval or live capture. Next prioritize verified local recovery and actual historical adapter/mapping diagnostics plus comprehensive offline regression, rather than further speculative config assumptions. No Docker/DB/F access, 015/018/031 OPEN.

- **2026-12-01 D5-A Windows actual acceptance:** Owner-reported actual D5-A Windows run 20261201_232010_030a0fce, reviewed main 1d2c3c77549df329642ba97267a5a5dec5ef50c3, std1.6/LL3.33/registry1.57, checkpoint 1c1993f81c096a0dfaeba2efc909be48707d6a9c. Python3.13.15, runner and synthetic child exit0, documents5/5, remote source verification and local recovery11/11, sources unchanged; 72/72 synthetic tests, errors/failures/skips0. Original R1.1 report SHA256 01a646e0caea61ea266261b3948e25f99e958cb1fc36e064f04ec4f618e784c8 PASS and unchanged; actual adapter 17 containers/5 image references PASS_SCOPED. Observed Status17, Running0, ExitCode3, OOMKilled3, StartedAt2, FinishedAt2; UNKNOWN counts 0/17/14/14/15/15 respectively. Historical mapping diagnostic listed_state matches14, network_count decimal strings14, configured port elements dict4, runtime port elements dict1, mysql_tmpfs true3, mount_types string14. Actual per-field semantics and earlier preflight Running observations not yet mapped; six D4-C gates unchanged. No Docker/DB/F access or baseline promotion. Local source Testing/Scripts/CJ_V11_D5A_20261201_232010_f611d041.py size15091 SHA256 f251269c94b18796925f4e7859d37cac6810162e4814c39faed108c1b43a70f0; FINAL_RESULTS.json SHA256 b420bf381d64186c7c3c9132f5f00ddfa45ac1dc94c106efd18238f0288b683a; Actual/RESULTS.json SHA256 d24c0724da669ae5803510f01a335553f68e89c193f0ac7451ad5804564db782. Local bytes and individual values not independently inspected by assistant; owner evidence accepted scoped. No new error. CJ-LL-031 remains OPEN for complete attribute mapping and separate earlier observations; 015/018 OPEN. D5-B should reuse existing v1.0 pinned sources for independent replay regression and bounded mapping of exact report fields, without broad search or runtime access.

- **2026-12-01 D5-B Windows actual independent regression and partial mapping:** Owner-reported D5-B actual Windows run 20261201_232528_bdce916f at main 9767e03140832ef1ca635e4c213825beeb8d4774, std1.6/LL3.34/registry1.58, Python3.13.15, overall PASS_SCOPED_OFFLINE, error NONE, runner/child exit0. Documents5/5, V1.0 source/dependency5/5, V1.1 source11/11, D5-A evidence3/3; V1.0 original replay tests30/30 actual, errors/failures/skips0; prior V1.1 72/72 verified by report/source hash, not rerun this step. Inner V1.0 result SHA256 74e428a5c4857fbbd1bbebcd81b541bcddf9f39eb64482b2a7ff495b8e8b5b6d equals prior Windows result bytes. Both original historical reports hash PASS; network_count conversion14/14, distribution 0:1/1:9/2:4; configured_ports4 and runtime_ports1 objects with container_port:str, host_port:str, loopback_only:bool. mysql_tmpfs bool14; mount_types empty7/unreviewed string representation7. Partial mapping candidate only, no inferred mount type or full semantic port mapping. Earlier preflight two exact matched IDs with one explicit true and one false Running observation, saved separately, no cross-timestamp merge; L2 original report Running remains UNKNOWN. Sources/inputs unchanged. Runner Testing/Scripts/CJ_V11_D5B_20261201_232528_41a93071.py size16812 SHA256 4013ec929a31bffb5aea7eeac05ee83666282008bc4458719920d725bd767458; report Testing/Runs/CJ_V11_D5B_20261201_232528_bdce916f/FINAL_RESULTS.json SHA256 b597b8cdcb1fec5e61b66b026890921ed3c76a5fb6986bd63eb870187e13ad8e. Local bytes not independently inspected by assistant; separate observation and mapping files saved by runner but individual hashes not reported, pending evidence fingerprint review before reuse. No Docker/DB/F access, no baseline approval; six D4-C blockers remain, 015/018/031 OPEN. Next: bounded exact original report mount string representation and port value format diagnostics plus source provenance review, then design/test mapping and replay-only transport; no broad historical search, live capture separately authorized.

- **2026-12-01 D5-C format diagnostic and derived evidence reconciliation:** Owner-reported D5-C Windows run 20261201_232950_fe233e81, reviewed main da6387678209c9eee3e07e8cebad82897e62c899, std1.6/LL3.35/registry1.59, Python3.13.15, DIAGNOSTIC_COMPLETE_REVIEW_REQUIRED, error NONE, exit0. Documents5/5, original reports2/2 and D5-B evidence3/3 SHA PASS; format fixtures7/7. Mount representations EMPTY_STRING7/UNKNOWN_REPRESENTATION7, recognized tokens none; do not equate empty or unrecognized text with actual absence of mounts. Configured port records4, all TCP and loopback_only true, host decimal3/unknown1; runtime port record1 TCP, decimal host, loopback_only true. Network count distribution 0:1/1:9/2:4. Three D5-B derived files semantically reconciled against reconstructed content from pinned reports, each current SHA and size obtained (not proof of unchanged bytes since generation): HISTORICAL_ATTRIBUTE_CANDIDATE.json 5040 bytes 9f2339909c9ddfe105181c2a3263995e099b992ab8df6c543a42785706a1cc82; HISTORICAL_ATTRIBUTE_SCHEMA.json 559 bytes 3fb6605ebafc51a9234bb5458e52820e5498dcdf015ac5a99b2ac23cb81da7b5; EARLIER_PREFLIGHT_OBSERVATIONS.json 820 bytes a0cccf80b9e0ff796663405b013a1c88f4d94fc566209035f6da0aec07c8be6a. Earlier observations2/2 separate, no merge. Sources/inputs unchanged during run, 102 prior tests not rerun. Runner Testing/Scripts/CJ_V11_D5C_20261201_232950_62ef408c.py size16846 SHA256 566b7ac50dc21802441c007251f1ef5f7bb4843f0afbd82a3072b90ca1fa1666; report Testing/Runs/CJ_V11_D5C_20261201_232950_fe233e81/FINAL_RESULTS.json SHA256 3fae86d4d390b0451a8ea2c7da3e048ca6b2afd2c7c6b76ec4a2efd2fcd03927. Local bytes not independently inspected by connector. No Docker/DB/F access, no approval. Six gates unchanged; CJ-LL-031 remains OPEN. Next bounded inspection of only seven nonempty mount fields and one unknown host port in pinned original report, emit allowlisted metadata format clues only (no raw sensitive values); if provenance/semantics remain unsupported preserve UNKNOWN and review, not further speculative parsers or broad searches. Complete replay-only transport separately, actual live capture separately authorized.

<a id="cj-ll-032"></a>
### CJ-LL-032 — Assistant metadata precheck mistyped registry blob

- First D2 evidence registration returned BLOCKED_CHANGED before any write. Expected registry blob string omitted a96 compared with actual db8ba86949811c7c9037fe6454296a6a96a67e34. Independent readback confirmed unchanged main b94a23f8aa40e8d41990c1055f99b2487d59163f and all three original document blobs; no remote conflict. Corrected exact expected blob after rereading and precondition matched on this retry. Preserve fail-closed guard; use exact retrieved SHA, not shortened/transcribed values. RESOLVED_SCOPED for precheck, actual updates independently verified separately. No local execution or runtime authorization.


<a id="cj-ll-034"></a>
### CJ-LL-034 — D5-C follow-up local governance precheck on stale checkout

- **Observed:** 2026-12-03, D5-C bounded eight-field follow-up. Initial read-only command `Get-Content -LiteralPath AGENTS.md` in the canonical project root returned PathNotFound. The same command group subsequently returned local HEAD `da6387678209c9eee3e07e8cebad82897e62c899` and no tracked changes; the group's final exit code was 0, which does not erase the PowerShell read error. No diagnostic runner was executed.
- **Confirmed context:** GitHub main was independently read at `986fcaff6b72bfad29a5652352c4bccd142816bf`, where AGENTS.md exists and CJ-STD-001 is v1.9. Local branch is main and origin matches the expected repository. Local checkout predates these governance additions; remote retrieval supplies the current instructions but does not prove local synchronization.
- **Assistant workflow gap:** Read-only preflight commands were issued inline before preserving a local command transcript under section 11. The original transcript remains in the task tool record; the local preservation below is retrospective and is not source-before-execution PASS. No historical evidence was overwritten.
- **Impact:** LL_ERROR_RECORD=PENDING_SYNC until this reviewed documentation update is merged and read back on main. Eight-field inspection, mapping implementation and tests remain NOT_EXECUTED. Existing D5-C evidence, registry pins, UNKNOWN classifications and release gates remain unchanged.
- **Correction prepared:** Preserve the exact precheck/error and local versus remote revision distinction; use a saved, reviewed launcher for subsequent Git synchronization and field diagnostics. Verify expected origin, tracked-clean state, absence of conflicting untracked destination files, exact remote revision, and fast-forward ancestry before any local sync; preserve originals. No Docker, database or F-drive access.
- **Preserved evidence:** `Testing/Runs/CJ_V11_D5_FOLLOWUP_PRECHECK_20261203_034/PRECHECK.json`, SHA256 `9c3902c7630de229225fa8bf6caccb149b2012e453acec5d381526503205cbd1`, saved and rehashed locally. This is a retrospective summary, not a full original terminal transcript or a completed field run.
- **Retest:** NOT_EXECUTED. Local synchronization and local AGENTS readback pending. Remote document readback is a read-only observation, not a local fix.
- **Prevention:** Check file existence and local revision before reading newly introduced governance files; read current pinned remote instructions first; record errors even when the surrounding command group exits zero; save complete diagnostic source before execution.
- **Status:** OPEN. Documentation-only correction proposed through a dedicated branch/PR; owner approval required for merge under CJ-AI-COLLAB-001 section 5. No main self-merge or operational approval implied.

- **2026-12-03 owner-accepted bounded retest:** PR #16 merged/read back at `75bde2922414cc31318adf5bc888453a7fae3924`. Actual Windows run `20261203_201613_c691ffe3` (Python 3.11.9), DIAGNOSTIC_COMPLETE_REVIEW_REQUIRED, local governance sync PASS_SCOPED. 26/26 Git calls exit 0; root/branch/origin, clean tracked state, no in-progress Git operation, exact remote/FETCH_HEAD and fast-forward ancestry, added-path collision guard, final HEAD/clean tracked state, 3/3 commit/worktree blobs and evidence paths untracked. HEAD `da6387678209c9eee3e07e8cebad82897e62c899` -> `75bde2922414cc31318adf5bc888453a7fae3924`. Independent remote readback and recomputation of target/three Git stdout hashes matched supplied report.
- **Evidence:** launcher `Testing/Scripts/CJ_D5C_8Field_Review_R1.py` SHA256 `7bf675a56dd7031405683aa22ef76eb10eb6c9e1cefac978d061a44af5262613` (delivered source independently hashed); `Testing/Runs/CJ_V11_D5C_8FIELD_R1_20261203_201613_c691ffe3/RESULTS.json` SHA256 `12d03ed602584e6fb3885bccc483c5f3d0df112f72a4c492ecaf3e2a909dee14` (supplied JSON reconstructed LF+final newline independently matched). Launcher saves SOURCE.py before commands; owner report source pin matches; local E-drive source copy and full raw stdout/stderr bytes not independently accessed. Git stdout/stderr hashes and exit status are recorded, not the complete original streams. No retrospective source-before-execution credit for earlier inline command group; preserve prior PRECHECK.json and original failure.
- **Review disposition:** stale-checkout/local AGENTS missing fix RETEST=PASS_SCOPED for three checked governance files and exact revision; cause confirmed as outdated checkout, not general filesystem issue. New workflow addresses prior source-preservation gap in scope, but original missing full transcript remains a permanent evidence limitation. Keep CJ-LL-034 OPEN pending this PR's owner merge/readback and final scoped status decision; no new Windows execution error reported. Do not expand to all governance files, local untracked content, or runtime acceptance. LL_ERROR_RECORD=PENDING_SYNC for this update; no normal dependent implementation until merge/readback.
- **Related 031 evidence (not closure):** 8/8 shapes inspected, 0/8 semantics resolved; seven nonempty mount strings have bind token and delimiters but exact mapping unknown; one configured host_port is empty string, meaning UNKNOWN. No historical mapping, full config, transport or baseline approval. All six existing gates, 015/018/031 OPEN, V1_NO_GO and database recovery NOT_TESTED remain. Layer 3 design only in TODO; actual implementation/live capture and Layer 4 promotion separate approval. No Docker/DB/F drive/historical runner execution.

- **2026-12-03 P0 follow-up / scoped closure proposal:** PR #17 merged at `96c753e7be34f88f1f66cb50eff64f38f1f74062`, 3/3 exact remote files. Owner Windows run `20261203_203247_914eca64`, Python 3.11.9, LOCAL_P0_EVIDENCE_READY_REVIEW_REQUIRED; local_sync PASS_SCOPED; 44/44 Git commands exit0; head before `75bde2922414cc31318adf5bc888453a7fae3924`, target and both remote observations exact; tracked clean, 10/10 commit/worktree governance blobs, 11/11 old source/manifest SHA256 and 3/3 prior evidence SHA256. Independent report reconstruction SHA256, delivered launcher SHA256 and reported head/remote/10 blob stdout hashes match. `Testing/Scripts/CJ_L3_P0_Sync_R1.py` SHA256 `b36868e9a13a1ecd23c8a9c342e7c003ef2c7b112beac485577d0dc3ebc1ccd2`; `Testing/Runs/CJ_V11_L3_P0_SYNC_R1_20261203_203247_914eca64/RESULTS.json` SHA256 `7675b77bfaa24f11c1bf5a9ebb525c7836b71f4efc4a3b306114922a62d1db36`. New launcher stores source and raw Git output locally; actual E-drive byte checks are owner-reported; private streams and run SOURCE.py not independently inspected.
- **Current disposition:** RESOLVED_SCOPED proposed for outdated checkout/local governance and subsequent saved-source workflow, supported by actual bounded retests and merged/read-back PR #17. Original inline transcript preservation failure remains permanently recorded, not retroactively fixed; no broader runtime or historical equivalence. This new disposition is pending owner merge/readback of this proposal. No new Windows execution error. CJ-LL-015/018/031 and all six historical gates remain OPEN; 0/8 semantic resolution, V1_NO_GO. No Docker, DB, F-drive or historical runner execution. L3-P1 already conditionally authorized but canonical registry update/readback pending before dependent implementation.

<a id="cj-ll-033"></a>
### CJ-LL-033 — D4-C documentation sync interrupted by tool-call limit

- **Observed:** after fixed D4-C checkpoint readback 11/11 and verified LL3.31 commit dc0a1c17f118d9c93f2a43f29c845d773a27ba9d, Registry1.57 commit 878e9ad166746b5903df8d0f65c4221c8fab69ad, tool returned "Code Mode exceeded the maximum number of tool calls" before confirmed TODO write. D4-C actual test run 20261201_231301_226ef6fc unaffected. No runtime or database commands.
- **Diagnostic:** separate readback confirmed LL3.31 blob 4acd8c0d8e397b6c126a49aa8d3750d9adfe92b7, registry1.57 blob 09b950be2921287e01b0e3c37e16fdab5470e096 (269 records), TODO still original e0d58c7f164d70f25b25a6057cadaf1d8c6bea53. This is assistant orchestration call limit, not GitHub content conflict. Preserve verified writes, split future verification and document updates into bounded calls; retry only missing TODO with refreshed preconditions, independently read back. OPEN pending sync completion. No operational approval.

- **Actual reconciliation:** separate bounded update succeeded for missing TODO at commit b85fbd9d9a77c875db324a1f21bf72bfc807a027, blob a9b55983778d6bc437d16aa27947fcb7da691c50, exact readback PASS; verified registry1.57 unchanged, original successful source and document writes retained. No replay of completed writes or runtime work. RESOLVED_SCOPED for documentation synchronization only. Prevention: limit verification batches, check confirmed results after interruption and resume only missing operations.

<a id="cj-ll-035"></a>
### CJ-LL-035 — L3-P1AB R1 deep JSON rejection stage/code mismatch

- **Observed / stage:** 2026-12-03, owner-authorized L3-P1-A/B offline implementation. Actual isolated non-Windows run `20261203_204211_46aca621`, Python 3.13.5, `python -I -B run_p1ab.py --isolated-synthetic`, exit 1, 70 tests / 69 pass / 1 failure / 0 errors / 0 skipped, BLOCKED. Reviewed main `e6977a430cf01831b2843badc007994ea7565e78`, LL3.39 / registry1.62; PR18 merged/read back, Windows sync not executed.
- **Expected / actual:** `test_deep_json` expected MALFORMED_JSON, actual CONTAINER_ID_SHAPE. A 1500-level nested JSON array decoded on this Python build and was subsequently rejected by the schema. No acceptance of the invalid resource input; failed rejection-stage/code assertion. No live transport, Docker or database call.
- **Confirmed diagnosis / limit:** Decoder depth behavior is not a reliable independent nesting guard. The new candidate did not define a deterministic nesting bound before decoding, and the test assumed an interpreter-specific error. Cross-version behavior and corrected guard not yet tested. Do not mislabel the rejected invalid input as accepted, or the 69/70 test run as PASS.
- **Preserved evidence:** Run RESULTS.json SHA256 `5f330f8651d584ac2afbe5787f6ee9ecdf25623f6c68d2f835df82497318647c`; TESTS.txt SHA256 `369b8006a2e633d4f69b0c6beadd1c474f0f05fc11e2335cabb2674f1cb7f793`; SOURCE_SHA256.txt SHA256 `10498e8da17260013f583c401bbf2c626ae95c28d4962f5bd43b5904624678c2`. Exact source and failure evidence archived in `CJ_L3_P1AB_R1_FAILED_EVIDENCE.zip`, SHA256 `1f1f7ab3689e9e98508eef251bdf56be14e869c9d9134066c9dc78ac6e7bd3a3`, 15 entries ZIP integrity PASS. Isolated source-before-execution, not evidence of Windows project storage. Archive delivered separately, not uploaded to GitHub; local recovery pending. Preserve R1 unchanged; do not run it as an accepted candidate.
- **Correction plan, not implemented:** R2 separate version/path, explicit pre-decode depth bound (proposed 16), quote/escape-aware bounded scan and stable limit error; retain all original tests, correct the one assertion to verify deterministic rejection, add boundary cases and brackets/escapes inside strings, positive/negative regression. Do not weaken input safety. No retry before error and baseline registration merge/readback.
- **Retest:** NOT_EXECUTED. R1 remains BLOCKED, R2 source/test not executed. P1 authorization already granted within offline scope; actual Windows sync and later offline acceptance separate from isolated result.
- **Prevention:** Require explicit parser resource limits, version-independent error contract and depth boundary tests before acceptance. Preserve both failure and successful correction evidence; no runtime inference.
- **Status:** OPEN; LL_ERROR_RECORD=PENDING_SYNC and BASELINE_UPDATE=PENDING_SYNC until owner-approved documentation merge/readback. Six historical gates remain OPEN, historical mapping 0/8; CJ-LL-015/018/031 OPEN, V1_NO_GO, DB recovery NOT_TESTED. No Docker, database, F-drive, historical runner, operational baseline promotion, business merge or release authorization.

- **2026-12-03 R2 actual isolated retest:** PR #19 merged and exact 3/3 main readback at `34e599163b6c183d58523d4d5b87781a52557624` before repair, LL3.40/registry1.63. R1 ZIP SHA256 reverified, 15/15 archive entries integrity PASS, six candidate source/manifest files byte-identical to saved run source and original isolated files; original report/log SHA256 match. R1 retained, never executed. R2 separate version, explicit quote/escape-aware pre-decode structural nesting limit 16, fixed JSON_DEPTH_LIMIT, malformed brackets/unterminated strings rejected; existing line/byte, JSON duplicate-key and resource shape checks retained. AST comparison verifies 69/70 original test bodies identical, one original deep input assertion updated to deterministic error; all original inputs and other safety assertions retained. 18 additional tests. Actual run `20261203_205103_a3ac488c` Python3.13.5, isolated, exit0, 88/88 PASS; separate sync helper 8/8 PASS; source pre/post byte verification PASS. No live CLI, historical runner or DB execution.
- **Evidence:** report SHA256 `02e7745858330daba50ae1937b257c97ffb932c4d13e602bdcfa45efff20dc63`; test log `05bf236963c91557f35aedc94d5d11e76efca0223baaf050655a5840cbd49a21`; manifest `fdb79aebef3e667b66aa7f612c4602d9938fb463ac92a880863c4705f3caa518`; Windows candidate ZIP `3b0bd1fe374d355c5ccd53a139552b32051a01f9368f6ddbbf7bcfe6843b0f05` (7 entries), isolated evidence ZIP `68565ab6670348fb04bfa7a6864118a48b7b3ded196c560f61f12bedbf040d4c` (12 entries). ZIP integrity and content verification PASS; original R1 ZIP embedded unchanged. Local owner Windows sync/recovery/retest NOT_EXECUTED. No archive uploaded to GitHub.
- **Disposition:** LL_RETEST=PASS_SCOPED_ISOLATED; keep CJ-LL-035 OPEN pending actual Windows retest and evidence registration. This draft proposes LL3.41. Do not merge before Windows R2 execution because launcher pins PR19 main/registry1.63/LL3.40. After owner Windows result, add evidence to this same proposal, review precise head then obtain merge approval. No P1-C/D dependent implementation until registry registration/readback. All six historical gates, 0/8 semantics, 015/018/031 OPEN, V1_NO_GO and existing prohibitions unchanged.

<a id="cj-ll-036"></a>
### CJ-LL-036 — R2 Windows sync helper failure and incorrect P0 evidence path

- **Observed:** Owner Windows run `20261203_210142_2cffdd53`, Python 3.11.9, WINDOWS_GIT_SYNC_THEN_SYNTHETIC, BLOCKED, error PR19_SYNC_FAILED, sync_exit 1, test_count 0. Outer report `Testing/Runs/CJ_V11_L3_P1AB_R2_20261203_210142_2cffdd53/RESULTS.json` owner-reported SHA256 `0a15cbd48649e940f483cca9bcab28d37e99011707246ee790b6093fd1389c09`; seven source/package pins match delivered candidate. SYNC.stdout owner-reported SHA256 `8ec5eb17459d6773cf7bf0e51711656054bf15eabc9226f70f55bac60c85e903`; stderr empty SHA256. Actual child report not yet supplied, outer local_sync NOT_EXECUTED is not proof that the child did not fast-forward main before failure.
- **Confirmed static defect:** Exact R2 ZIP rehashed to registered SHA256 and integrity checked. Its `sync_pr19.py` EVIDENCE entry incorrectly uses `Testing/Runs/CJ_V11_L3_P0_SYNC_R2_20261203_203247_914eca64/RESULTS.json` instead of registered `Testing/Runs/CJ_V11_L3_P0_SYNC_R1_20261203_203247_914eca64/RESULTS.json` for the same P0 report hash. Independently read current main registry1.63, key CJ_DOCKER_COLLECTOR_V11_L3_P0_SYNC_R1_REPORT; correct path verified. Actual child failure stage not yet confirmed; do not infer it from the outer error or fix by renaming historical evidence. Prior helper self-test counted pins but did not compare registry objects.
- **Next diagnostic only:** Read existing outer run SYNC.stdout, verify its hash, inspect child report and stage; no script rerun or source modification. After evidence review, prepare separate corrected helper/launcher revision using exact registry object and path contract checks; retain R2 bytes and failed reports; no weakening. Error registration pending main reconciliation; no normal retry yet. No Docker, DB, F drive or release.
- **Related 029 recurrence:** owner report demonstrates successful canonical launcher start and seven matching source/package hashes; file placement now corrected within scope, original missing-file cause still unknown. Do not confuse this with passing sync or tests. 029 scoped resolution proposed pending evidence registration. 035 Windows parser retest remains NOT_EXECUTED.

- **2026-12-03 actual child report diagnosis:** Owner Windows child run 20261203_210142_95028fe5, Python3.11.9, BLOCKED / LOCAL_PIN_REVIEW_REQUIRED, local_sync PASS_SCOPED; 44/44 Git commands exit0, fast-forward 96c753e7be34f88f1f66cb50eff64f38f1f74062 -> 34e599163b6c183d58523d4d5b87781a52557624, clean tracked state and exact remote pre/post, 10/10 governance blobs, 11/11 historical source pins, 4/5 prior evidence. Only missing path Testing/Runs/CJ_V11_L3_P0_SYNC_R2_20261203_203247_914eca64/RESULTS.json, actual null. Correct registry object Testing/Runs/CJ_V11_L3_P0_SYNC_R1_20261203_203247_914eca64/RESULTS.json; static typo confirmed as actual stopping cause. Correct file still requires fresh hash verification. Supplied child JSON reconstructed LF plus final newline SHA256 independently matches b7c642f82ac6152043cd0481ffc9c48b0548fd827bdefca30861d8f6fce49727. Owner Get-FileHash for SYNC.stdout matches outer reported 8ec5eb17459d6773cf7bf0e51711656054bf15eabc9226f70f55bac60c85e903; raw stdout bytes not independently reconstructed. Outer report SHA256 0a15cbd48649e940f483cca9bcab28d37e99011707246ee790b6093fd1389c09 owner-reported, outer tests 0, local_sync NOT_EXECUTED reflects failed child exit rather than actual Git sync. All 16 static source/evidence references reviewed against registry keys/objects/values; only P0 report path differs.
- **Disposition:** CJ-LL-036 OPEN, confirmed cause, no corrected run. Prior 029 recovery now RESOLVED_SCOPED proposed based on actual launcher start and seven matching pins; prior failure retained. CJ-LL-035 Windows retest NOT_EXECUTED. Earlier PR20 merge ordering superseded: merge/readback this exact updated failure registration before R3 normal repair/retest. R3 must pin newly approved main, validate stable registry key/type/object/hash for every reference and retain R2 failure; no relaxation, no live action.

- **2026-12-03 R3 isolated correction / retest:** PR20 owner-approved merge db5c5ac32e074df200774023a270cb004824d6ed at 21:11:11 UTC, exact 3/3 main readback, LL3.41 / registry1.64 (308 records), original 294 records unchanged. R3 isolated run 20261203_211325_2e7be887 Python3.13.5, exit0, 88/88 unchanged R2 core tests plus 20/20 sync helper synthetic checks (8 retained +12 registry contract checks), no failures/errors/skips. R2 transport.py and test_transport.py byte-identical, original R1 and R2 archives exact and embedded. Independent canonical registry extraction: 19 key/type/object/hash/status/group rows, compact JSON SHA256 1c89661c161a03f51b21956ca30b22bacb700dcb0bce3adb044f75333e6258b6 matches candidate CONTRACT byte serialization. New helper checks exact metadata before dependent local reads; 11 old source, 5 earlier evidence, 3 R2 failure evidence plus separate 7 old R2 package files; wrong static P0 path negative regression passes. Outer report preserves validated child local_sync and error before checking child exit; actual Windows branch still untested. No historical runner executed. Source saved and compared before/after isolated tests.
- **Evidence:** report 924457f258ce8b3e4dc671c1259c0dcbe231ef482e467b1400b1f3cf81f2dc02, log eedfb3cc1f03bb6851c428039e4b2501d3d9115b98cd46049ee4138ef1b517c6, helper stdout 3338d07afe0990a87c3f06cf41ff52625b6e3b7fa3e52abe2bf6c44fcf455b76, manifest 68a7bc6277fb3d1edb2c533d7fe3adb6bf99e8e5ab0296236c2cf586ddfa0efb. Windows ZIP 2c275eb32b91e6cc86b9d9e825618cbc57541edb96b2c8244384a4b062f7b1d3, isolated evidence ZIP 56f0b7b12e9c6614c6fc211a4a9f88c4fbc3fb180c07db21e56576a64b4039a9. Exact original archives preserved. Local Windows bytes, Git branch, actual corrected P0 file and R3 child execution NOT_EXECUTED.
- **Disposition:** CJ-LL-036 LL_RETEST=PASS_SCOPED_ISOLATED; keep OPEN until actual Windows correction. CJ-LL-035 Windows retest also pending, 029 prior scoped resolution retained. No new error observed in R3 actual isolated suite. Draft must remain unmerged until Windows at exact PR20 target unless new failure requires prior registration; no P1-C/D implementation before accepted Windows evidence registration. All old failures, six gates, 0/8 semantics and V1_NO_GO retained.

## 4. Reusable prevention checklist / 可复用预防清单

| Rule | Linked records | Status |
|---|---|---|
| P-01 SHA256 格式和来源预检 | 003 | 已有项目复测；通用规范待独立验证 |
| P-02 JSON 缺失/空 map/数组形状 fixture | 004, 011, 012, 020 | D4-D2实际空数组误判复现并修复，10/10 fixture PASS；后续必须复用，通用helper待验收 |
| P-03 外部客户端版本及完整参数预检 | 008, 009 | 诊断实测；真实逻辑备份仍待验证 |
| P-04 Windows argv / embedded quotes / Start-Job 对照测试 | 013 | 原 template 故障复现，JSON 替代实测通过；精确 argv 根因待证实 |
| P-05 逐命令错误分类、报告与断点恢复 | 002, 009, 013, 014, 027 | D2 标签命令级诊断实测；最终复合断言仍缺分项证据 |
| P-06 持久存储、独立备份与实际恢复 | 001, 007, 010 | 门禁开放，不因设计关闭 |
| P-07 正负向认证与实际协议匹配 | 005, 006, 008 | 指定测试实测；完整通用验收待做 |

| P-08 分项资源快照及复合断言差异证据 | 014, 015 | D3 7/7 fixture + 当时资源实测通过；04A.2-A出现Network不匹配，历史快照diff仍缺失 |
| P-09 创建前后严格ID清单及primary/final失败分离 | 015 | A-D3确认默认bridge ID替换，底层触发原因未知；基线待批准 |
| P-10 合法模板参数与安全编码器一致性 | 016 | A-D2 7/7及实际JSON查询PASS；通用验收待审 |
| P-11 全量工具存在性及能力预检 | 008, 009, 017 | D4-R3-R2 23项清单、16核心能力及hash替代实际通过；ACL/XATTR/SELinux未验证 |
| P-12 每任务前核对台账及错误即时登记闭环 | all | CJ-STD-001 v1.3 §9 强制；每轮留痕 |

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
| 2026-11-30 | 1.1 | D2 原标签命令 exit64/GO_TEMPLATE_ERROR 复现，JSON 替代 3/3 PASS；CJ-LL-013 限定解决。新增 CJ-LL-014 最终资源校验失败，真实差异或误报未确认；D3 待诊断。 |
| 2026-11-30 | 1.2 | D3 分项比较自测7/7、当前资源稳定、原JSON及语义比较均PASS；CJ-LL-014 NOT_REPRODUCED，保留D2历史FAIL，根因开放；限定设计签核待owner确认。 |
| 2026-11-30 | 1.3 | 记录owner限定签核和04A.2实施授权；CJ-LL-014未再次复现、根因开放状态不变。 |
| 2026-11-30 | 1.4 | 新增CJ-LL-015，04A.2-A创建独立helper后Network集合不匹配，启动前停止；保留helper和失败记录，A-D1只读诊断待执行。 |
| 2026-11-30 | 1.5 | A-D1当前网络双查询10/10一致，记录完整当前网络ID基线；历史CJ-LL-015仍OPEN。新增CJ-LL-016参数guard拒绝合法模板，根因已定位，A-D2待复测。 |
| 2026-11-30 | 1.6 | A-D2全部检查通过，CJ-LL-016限定解决；CJ-LL-015当前稳定、历史根因开放/NOT_REPRODUCED；现有helper隔离和fixture指纹通过，下一项仅运行既有helper的合成TAR测试。 |
| 2026-11-30 | 1.7 | owner要求强制开发前查阅与错误即时登记；CJ-LL-015 A-R2复现并捕获网络ID差异，重新OPEN；新增CJ-LL-017 cmp缺失，待诊断/修复复测。 |
| 2026-11-30 | 1.8 | A-D3确认默认bridge身份替换，其他九网及源保护PASS；CJ-LL-015根因仍开放，新增CJ-LL-018事件查询超时；基线V1.1仅补证据，待owner签核。 |
| 2026-11-30 | 1.9 | 记录owner限定基线批准及D4授权；CJ-LL-015/018根因保持OPEN，CJ-LL-017待工具预检；旧失败保留。 |
| 2026-11-30 | 2.0 | 新增CJ-LL-019：D4本地登记文件缺失，第一道门禁停止，无Docker命令；D4-PREP固定Git对象提取与字节校验待复测，基线V1.2不变。 |
| 2026-11-30 | 2.1 | D4-PREP实际通过，固定Git blob提取/本地无损保存验证，CJ-LL-019限定解决；D4完整工具测试待执行，基线V1.2不变。 |
| 2026-11-30 | 2.2 | D4-R2创建新helper后再次捕获网络ID差异，CJ-LL-015继续OPEN；保留未启动helper及新指纹，基线V1.3阻塞，CJ-LL-019实际D4文件读取复测通过。 |
| 2026-11-30 | 2.3 | D4-D1确认第三代默认bridge且最终资源不变，新增CJ-LL-020挂载检查失败；基线V1.4补证据与两镜像ID，执行仍阻塞。 |
| 2026-11-30 | 2.4 | D4-D2确认Mount空数组误判并修复，CJ-LL-020限定解决；基线V1.5补证据，网络策略仍待owner批准，工具未运行。 |
| 2026-11-30 | 2.5 | owner批准第三代bridge及D4-R3专用限定策略，基线V1.6；不关闭015/018，不代表运行验收。 |
| 2026-11-30 | 2.6 | 新增CJ-LL-021，V1.6两镜像状态遗漏；V1.7限定纠正，21项静态合同通过，实际重试待执行。 |
| 2026-11-30 | 2.7 | D4-R3-R2核心能力16/16、登记合同21/21实测通过，017/021限定解决；第三次bridge替换符合条件待owner审核，015/018保持OPEN。 |
| 2026-11-30 | 2.8 | owner接受D4限定结果及第四代bridge基线，V1.9；A-R3正式TAR验收方案准备，不授权实施，015/018继续OPEN。 |
| 2026-12-01 | 2.9 | Record CJ-LL-022 Git inventory warnings; retest pending. |
| 2026-12-01 | 3.0 | Record CJ-LL-023 and prepare absolute-path fix. |
| 2026-12-01 | 3.1 | Record owner-reported R2 scoped retest for CJ-LL-022/023; both RESOLVED_SCOPED, asset content review pending. |
| 2026-12-01 | 3.2 | Record CJ-LL-024 Batch01 restore 0/5 SHA256 failure; diagnosis pending. |
| 2026-12-01 | 3.3 | CJ-LL-024 R2 actual 5/5 binary-safe restore; line-ending-only differences confirmed; scoped resolution. |
| 2026-12-01 | 3.4 | Record CJ-LL-025 assistant-side registry update internal error; readback confirms intended update absent; retry pending. |
| 2026-12-01 | 3.5 | CJ-LL-025 recorded before retry; registry v1.22 update and independent readback passed; underlying connector cause unknown, RESOLVED_SCOPED. |
| 2026-12-01 | 3.6 | Record CJ-LL-026 Batch09 classification failure on non-regular entry; root cause not established; diagnostic pending. |
| 2026-12-01 | 3.7 | CJ-LL-026 D1 reports two directory entries with Git markers; prepare explicit metadata-only holds and full inventory retry. |
| 2026-12-01 | 3.8 | CJ-LL-026 R2 complete actual inventory PASS_SCOPED; two directory holds accounted for, original failure preserved. |
| 2026-12-01 | 3.9 | Record CJ-LL-027 FINAL ASSET GATE Docker inspect failure before retry; native exit/stderr omitted, root cause unknown; separate read-only diagnosis and file acceptance retest pending. |
| 2026-12-01 | 3.10 | CJ-LL-027 D1 actual nine individual queries exit0, source exited and zero active consumers; original failure NOT_REPRODUCED, cause unknown; independent asset gate retry pending. |
| 2026-12-01 | 3.11 | CJ-LL-027 R2 independent asset evidence gate actual PASS_SCOPED; D1 metadata evidence verified separately, original inspect failure remains NOT_REPRODUCED with unknown cause. No database recovery claim. |
| 2026-12-01 | 3.12 | Record PRECHECK-02 network identity mismatch under CJ-LL-015; exact delta/cause pending read-only diagnosis; no new runtime pin or execution authorization. |
| 2026-12-01 | 3.13 | PRECHECK-02-D1 identifies fifth bridge candidate; nine IDs unchanged, historical configuration comparison pending; 015/018 remain OPEN. |
| 2026-12-01 | 3.14 | D2-PREP scoped source discovery found zero candidates; exact historical inline runner source required; no network pin promotion. |
| 2026-12-01 | 3.15 | Record negative PSReadLine discovery under 015 and assistant instruction ambiguity 028; propose new offline-tested method subject to owner review. No runtime pin changes. |
| 2026-12-01 | 3.16 | Record owner approval, v1.6 and actual synthetic CJ-NET-CANON-1 tests 30/30 twice; local offline verification and runtime review pending; no operational pin change. |
| 2026-12-01 | 3.17 | Record CJ-LL-029 local candidate source PathNotFound; original ZIP layout/hash verified in isolation, local placement and retest pending. |
| 2026-12-01 | 3.18 | Windows offline candidate 30/30 PASS; 029 RESOLVED_SCOPED, 015/018 OPEN; live capture, checkpoint and baseline approval pending. |
| 2026-12-01 | 3.19 | D3.4-PREP replay-only collector 30/30 synthetic PASS, source unchanged; Windows retest and historical report adapter pending; no live transport or network approval. |
| 2026-12-01 | 3.20 | Reopen CJ-LL-029 for collector ZIP delivery PathNotFound and Python Errno 2; no test executed. |
| 2026-12-01 | 3.21 | Record repeated directory PathNotFound under 029; exact ZIP/source independently reviewed; guarded explicit acquisition pending. |
| 2026-12-01 | 3.22 | Publish four exact reviewed collector source files on isolated checkpoint, remote blob readback 4/4 PASS; local recovery and offline retest pending. |
| 2026-12-01 | 3.23 | Register CJ-LL-030 origin string mismatch; source and report pinned, address classification pending. No retry or network pin change. |
| 2026-12-01 | 3.24 | Confirm owner-reported HTTPS .git suffix classification for 030; guarded R2 correction/retest pending, no runtime authorization. |
| 2026-12-01 | 3.25 | Actual R2 checkpoint restoration 4/4 and Windows collector 30/30 PASS; 029/030 RESOLVED_SCOPED; historical report hash/shape observed, adapter/live capture pending. |
| 2026-12-01 | 3.26 | Record D1 historical 14+3 identities PASS, new 031 historical state evidence and v1.0 contract gap; bounded evidence review pending. |
| 2026-12-01 | 3.27 | D2 bounded evidence search 4/4 pins PASS, no complete state sets; 031 OPEN; record and correct assistant metadata precheck typo 032. |
| 2026-12-01 | 3.28 | Record owner-approved end of bounded search and four-layer contract; design readback PASS, D4/D5 offline implementation/test pending. |
| 2026-12-01 | 3.29 | D4-A pure historical adapter 24/24 isolated synthetic PASS; four checkpoint source blobs verified; D4-B and local acceptance pending. |
| 2026-12-01 | 3.30 | D4-B comparator 45/45 synthetic PASS, seven source/manifest blob readbacks PASS; four configuration/mapping gates unverified, local/transport/full regression pending. |
| 2026-12-01 | 3.31 | D4-C selected normalized config checks 72/72 synthetic PASS, 11 inherited/new blobs match; full configuration and mapping evidence remains blocked. |
| 2026-12-01 | 3.32 | Record 033 tool-call limit and confirmed partial documentation sync, TODO reconciliation pending. |
| 2026-12-01 | 3.33 | Close 033 scoped after successful TODO reconciliation and independent readback. |
| 2026-12-01 | 3.34 | D5-A Windows recovery11/11 and synthetic72/72 plus actual historical adapter17/5 PASS_SCOPED; remaining mapping/configuration gates preserved. |
| 2026-12-01 | 3.35 | D5-B actual V1.0 30/30 and prior V1.1 72/72 evidence verified; earlier preflight separated; partial mapping and remaining gates retained. |
| 2026-12-01 | 3.36 | D5-C derived content3/3 reconciled, seven format fixtures passed, seven mount and one host-port representations unresolved; preserve 031 OPEN. |

| 2026-12-03 | 3.37 | Record CJ-LL-034 stale local governance read failure and retrospective precheck preservation; eight-field follow-up and local sync not executed, main merge/readback pending. |
| 2026-12-03 | 3.38 | Owner accepts D5-C 8FIELD R1 limited retest; document 034 correction evidence, residual original transcript gap and 031 8/8 shape/0/8 semantics; no operational gate change; PR merge/readback pending. |
| 2026-12-03 | 3.39 | P0 Windows actual 44/44, 10/10 governance, 11/11 source and 3/3 evidence; propose 034 scoped closure after PR17 merge/readback, preserve original transcript gap; new document PR pending. |
| 2026-12-03 | 3.40 | Register CJ-LL-035 before retry: L3-P1AB R1 isolated 69/70 FAIL, preserve exact source/report/archive; explicit depth guard correction proposed, retest pending, no operational gate changes. |
| 2026-12-03 | 3.41 | CJ-LL-035 R2 isolated 88/88 plus helper 8/8 PASS; original R1 preserved; Windows retest pending, keep OPEN; no gate promotion. Draft must remain unmerged until pinned Windows retest. |
| 2026-12-03 | 3.41 draft | Append CJ-LL-029 recurrent R2 launcher Errno 2; archive exact and intact, local placement unknown, no Windows execution. |
| 2026-12-03 | 3.41 draft | Record R2 Windows blocked before tests, CJ-LL-036; verified wrong static P0 evidence path, actual child gate pending; preserve all reports and no retry. |
| 2026-12-03 | 3.41 draft | Confirm CJ-LL-036 actual child failure: Git sync PASS, 44/44, 10/10, 11/11, evidence 4/5; wrong P0 path sole failed pin; 029 scoped recovery proposed; R3 pending approved registration. |
| 2026-12-03 | 3.42 | R3 isolated 88/88 +20/20 and independent registry contract 19/19; preserve R1/R2; 036 and 035 OPEN Windows pending. |
