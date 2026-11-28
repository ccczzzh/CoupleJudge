# 之间 · BTWN / CoupleJudge — V1.0 日终交接

- 日期：2026-11-27（Europe/London），最后实测至 22:49；用户随后决定关机休息。
- 恢复日期：2026-11-28。
- 当前工作：B5.2E5D.6A PRE-CASE-BASELINE，已准备，尚未在 Windows 实测。
- E5D：5/7（71.4%，按七个子阶段等权、限定范围计数）；V1 约 86% 为历史估算，非重新加权结果。
- **V1_NO_GO | G02_S2_P0_OPEN | F5C2_READ_TIMING_RISK_OPEN**。
- 主 TODO：[TODOLIST.md](../TODOLIST.md)。本交接取代早期交接作为恢复入口，不覆盖 [11-27 B4 历史交接](BTWN_V1_0_Daily_Handover_2026-11-27.md)。
- 基于日终更新前 main `8051e4a0f414066425ce59740a6405c75e92c701` 的 TODO、早期交接和用户在本轮提交的实测报告；跨对话未恢复的原始报告不补写 PASS。

## 1. 明天第一件事：恢复环境并运行 E5D.6A

**不要直接创建 Case。** 今晚最后一个已完成步骤是 E5D.5D 限定签核；E5D.6A 已交付但尚未执行。

1. 开机后恢复原 Windows、Docker Desktop、隔离 MySQL/API/proxy 及原私有 HTTPS Serve 测试栈。使用原配置、原持久卷、原测试数据和冻结 payload；不要新建数据库、重置环境、重新构建或部署。正常开关机并不证明重启后的运行环境仍与昨晚完全一致。若原容器/Serve 未恢复或身份/指纹不匹配，先报告现状，禁止为通过断言而改动基线。
2. 打开原微信开发者工具项目及 OnePlus 真机原测试项目；A 为电脑、B 为手机。保持原两个账户和当前新关系，不主动退出、重绑、清缓存或切换账号。若会话过期或身份发生变化，暂停并报告，不自动重新登录或修改测试 DB。
3. 在原本地仓库 PowerShell 中执行：

```powershell
Set-Location -LiteralPath 'E:\Code\Unity Hub\Code\CoupleJudge'
py -3 "$HOME\Downloads\BTWN_B5_2E5D_PRE_CASE_BASELINE.py"
```

脚本 SHA256：`e85c3b8ad4533de2ab5cada0ba3f54ee9cb153573cd4b4dc2f2645ffb15bae26`。此前已交付，Python 编译和9/9辅助自测通过；真实候选环境未执行。若尚未保存，从原聊天附件下载；不要临时替换脚本。它要求同目录存在以下既有依赖：

| 脚本 | SHA256 |
|---|---|
| BTWN_B5_2E5D_POST_REBIND_DB_R2.py | 571e1bec525825029cdc7e22f04d59362a498e5a3c21cbfb4316188412d79400 |
| BTWN_B5_2E5C_ACCESS_API_PRECHECK_R2.py | 54ecb3a4d7e40cf1d56ae1f31e44123e5ffcf3abffdb09edd5d098ab8274bfc9 |

保留它们及继承 harness 所需的原有本地脚本/证据。脚本不创建或授权新 Case；继承的只读检查可能向隔离栈发起匿名 HTTPS GET。不得连接生产。若缺文件或 FAIL，提交完整报告，不绕过 pin、改断言或重新做业务写入。

预期 `B5.2E5D-PRE-CASE-BASELINE FINAL REPORT`：

- STATUS PASS；PINNED_INPUT_HASHES 8/8 PASS；DB_CHECKS_PASSED 27/27；HOST_CHECKS PASS（完整子项）。
- READ_ONLY_WITNESSES 2；ROW_COUNT 54；NEW_RELATION_CASE_COUNT 0；全局 decisions 4。
- PRE_CASE_PROJECTION_MATCH PASS；SHA256 `ee5bb6ad647e9bd843d3a59d0bf65bc1605083d9e1002e67f23772f0703135be`。
- DB_WRITES NO；APP_CODE_CHANGES NO；NEW_CASE_CREATED NO；NEW_CASE_AUTHORIZED_BY_SCRIPT NO；EXIT_CODE 0。
- 提交从 FINAL REPORT 到 END FINAL REPORT 的完整脱敏输出，包括新 BASELINE_SHA256 和 EVIDENCE_PATH。

通过后才按单独指令执行 E5D.6B（计划 A 创建、B 接受邀请），再逐步验证双方独立方案、推荐、结果、确认/反馈、Love Bank（仅按实际契约计入）及数据归属。不擅自制造第二条 Case、重试写入或跳步。

## 2. 今日工作汇总（按阶段）

| 阶段 | 已取得证据 | 说明 |
|---|---|---|
| B4 U01–U13 | 13/13 限定整合闭环 | U07C R2 30/30 routes、184/184 supervisor leases；U09B4 88/88 HTTP、冻结 payload 56 文件；历史 U10/U11 89/89 用户报告；U11I R11 completed-case 14/14、post-exit 9/9 |
| B4 Git / 归档 | 候选 2629a28217bb3ff14bc64809ac3908a7afe1f718 已 fast-forward main；四批历史归档 | 143 候选资产（139 源、3 工具、1 Nginx），111 exact、32 EOL-only；独立可复用工具接受未执行 |
| B5.1 / B5.2 A–D | 基线、expected-user guard、未绑定响应契约、隔离环境 | D1 140/140、D3 105/105、D4 payload 56/56、D5C 109/109、running backend 73/73 |
| E1–E4C | 真机导入、账户、绑定、两条 accepted Case、会话撤销/轮换 | E4B mock20/20；E4C PASS_WITH_EXPLICIT_LIMITS，部分原始报告未恢复 |
| E5A / E5B-R2 | 发起解绑 UI10/10；Pending10/10、scope24/24、42项 R2 true | 保留第一次主动撤销及旧 FAIL；不把取消、接受的实测等同其他终态全部验证 |
| E5C | 双方解绑 UI10/10；DB R2 29/29、终态 ledger PASS | 旧关系 unlinked/mutual，20:53:54，双方 bound flags 0，current members 2→0；Case/Session 保留 |
| E5C 权限 | 匿名2/2；真实双端 core6/6、extended36/36 | 两组有重叠；旧 Case/Love Bank 404，正确 unbound probe 204，错误身份401；后续 DB preservation 通过 |
| E5C 正式 Gate | PASS_WITH_EXPLICIT_LIMITS | 冻结输入6/6；补充 UI8/8 用户报告；未实时重验 |
| E5D.1 | 7/7 自测，15表50行，2次稳定 witness | 重绑前基线 |
| E5D.2–3 | 重绑 UI10/10；R2 DB27/27 | 实际 B 手机发码、A 电脑接受。初次26/27 FAIL 保留，方向断言修正后严格通过 |
| E5D.4 | 真实 A/B GET 42/42；测试后 DB27/27；冻结8/8 pin、自测12/12 | 14个200、26个404、2个401；42/42 no-store；旧对象拒绝无关系元数据；投影测试前后完全相同 |
| E5D.5A | 冻结服务模块 mock14/14 | 模拟迟到200/401、旧关系/version/status、过时 probe/terminal、账户/Token切换、页面 lease |
| E5D.5B | 静态6/6、24文件、9路由、8业务页 wrapper/guard | 225个 guard 调用位置不是225项测试；演示邀请页不读真实数据；显式持久化仅 auth-session 3处 |
| E5D.5B Profile | 差异取证、自测5/5；前后端静态审阅 | 三处账户身份加固；候选后端在 logout 更新前比较 expected actor，失败401；main 缺对应显式检查，合并时保留 |
| E5D.5C | UI16/16、storage2/2 用户报告 | 双端四 Tab/前后台恢复、无旧数据；各1个存储键，预期 auth 键存在，无额外键 |
| E5D.5D | PASS_WITH_EXPLICIT_LIMITS；9/9 pin、自测9/9 | 22:49 完成；不创建 E5D 总 Gate、不授权新 Case |
| E5D.6A | PREPARED / NOT_RUN | 明天首个执行步骤 |

今日失败与修订不能覆盖：E5B 初次因用户主动取消，E5C 初次26/29 因关系级 unlink_accepted 无 request_id 的错误测试预期，设备准备 R2 的 UUID/origin 解析问题、R4 /me 遗漏 probe，E5D.3 初次26/27 邀请方向错误；均保留旧报告并以对应修订实测证据为准，不将测试脚本错误直接认定为产品 BUG。更早 B4 R6–R11 的历史修订见早期交接和主 TODO。

## 3. 关机前最后已证实状态（不是明早实时状态）

- A Windows 微信开发者工具，B OnePlus 真机 AppService；A/B 为冻结身份标签，不等于新关系 partner_a/partner_b 顺序。
- 旧关系 unlinked；新关系独立 active、version 0，成员为同一对 A/B，接受方向 B→A。旧 Case 保留但当前两人不能通过受检接口访问。
- 新关系无 Case；全局 decisions 4（不是全部属于 A/B）；最后一次实测全局 15 表54行，22:27 双端 GET 后 R2 投影和原 R2 完全一致。
- 计数：auth_sessions 16，couple_invites 5，couple_lifecycle_events 5，couple_operation_idempotency 5，couple_unlink_requests 2，couples 5，current_couple_memberships 6，decisions 4，users 6；compromise_records、decision_constraints、notifications、outcome_review_archives、outcome_reviews、outcome_revisions 均 0。
- 本地冻结候选：`Development/Stage/B5_2D1_20261127_173711_d3846b21`；原隔离 HTTPS 端口 8444；不要公开真实 origin、用户/Case UUID、Token、邀请码或私有响应。
- 关机不等于注销/解绑。保留 Docker 持久卷、本地 Stage、Testing/Runs 和现有脚本。不要执行 docker compose down -v、prune volumes、删除数据目录、清空微信数据或 reset。没有为关机执行额外的远程操作，实际电脑关机由用户控制。

## 4. 本地证据索引

以下目录位于 `Testing/Runs/`，原始内容仅本地保存。Git 仅保存脱敏索引和摘要，不是完整备份。

| 证据 | 运行目录 |
|---|---|
| E5B Pending Gate | B5_2E5B_R2_20261127_205104_0501b1ba |
| E5C DB R2 | B5_2E5C_DB_R2_20261127_210002_94691ecc |
| E5C final preservation | B5_2E5C_ACCESS_API_PRECHECK_R2_20261127_214952_5d57585a |
| E5C evidence freeze | B5_2E5C_EVIDENCE_FREEZE_20261127_215401_19dcc4aa |
| E5C final Gate | B5_2E5C_FINAL_GATE_20261127_215710_87f88d75 |
| E5D.1 pre-rebind | B5_2E5D_PRE_REBIND_BASELINE_20261127_220215_08356022 |
| E5D.3 初次 FAIL | B5_2E5D_POST_REBIND_DB_20261127_220907_0e229cf8 |
| E5D.3 DIAG | B5_2E5D_POST_REBIND_DB_DIAG_20261127_221054_0c03d427 |
| E5D.3 R2 PASS | B5_2E5D_POST_REBIND_DB_R2_20261127_221342_68aa1b52 |
| E5D.4 contract | B5_2E5D_ACCESS_CONTRACT_20261127_221553_568b90bc |
| E5D.4 device prep | B5_2E5D_ACCESS_DEVICE_PREP_20261127_221912_060ad66b |
| E5D.4 final DB R2 | B5_2E5D_POST_REBIND_DB_R2_20261127_222708_d6d2d77f |
| E5D.4 evidence freeze | B5_2E5D_ACCESS_EVIDENCE_FREEZE_20261127_222909_f8ce937c |
| E5D.5A async | B5_2E5D_ASYNC_ISOLATION_20261127_223227_efd873aa |
| E5D.5B page cache audit | B5_2E5D_PAGE_CACHE_AUDIT_20261127_223710_50bb163b |
| E5D.5B profile diff | B5_2E5D_PROFILE_DIFF_20261127_223910_21212bbc |
| E5D.5D isolation gate | B5_2E5D_ISOLATION_GATE_20261127_224944_e79151ac |

关键固定指纹：

| 文件 | SHA256 |
|---|---|
| E5C B5_2E5C_GATE.json | 4f19dc8a88b5a124d02f02b1ad108705c57af3a18c2d3e5d1d00fd9dc28132c8 |
| E5D pre-rebind baseline | 1b6e01407b751eab211fbc3420d343dbaba90bf5fd0e15a76ac3f820c7254041 |
| E5D post-rebind projection | ee5bb6ad647e9bd843d3a59d0bf65bc1605083d9e1002e67f23772f0703135be |
| E5D.4 final R2 RESULTS.json | 64759b38e3b481cdc85f3ccdcd14148d3ccedf41fb0c721c70aac2b6cc8a7a43 |
| E5D.4 MANIFEST.json | 12e3c07bce738766d7fd4670fb02b9b280f9c1f014fca6c4e99424087a49af32 |
| E5D.5A RESULTS.json | 0ba6bd9c0f820a0558a5bf848e8089951863219ed5d369024f43727580b03280 |
| E5D.5B RESULTS.json | 54c5be964f9144271342e983140a21ddd8dce9ded5f952766429d659fa3a9970 |
| E5D.5B PROFILE_DIFF_LOCAL_ONLY.txt | f6eada34bca2154a126332bf7b65b073a9e01e68f6b9002db8b0622dcc0ab51c |
| E5D.5D B5_2E5D_5_GATE.json | 0f8c227bb767ab68823eee7a668d03fa9c107f57a52130241f992ead4647e4aa |
| E5D.5D REPORTED_PAGE_UI.json | 0bdf7ad5bcae8088cf6d0e5c2bf0255c2320159146af41ef406d3912e4851bda |
| E5D.5D REPORTED_STORAGE.json | 7d335cccdaf678d54e2d35c594d58c88ea35778a16def1e3146b1471975a29aa |
| E5D.5D STATIC_REVIEW_SUMMARY.json | 4938173e062dea5568a13680642e3459389ab21bcfebf6b17a092dc9297b7b89 |

## 5. 未关闭的验收限制和发布阻塞

E5D.5 gate 的11项限制原样保留：
```text
REAL_DELAYED_NETWORK_RESPONSE_TIMING_NOT_TESTED
DYNAMIC_STORAGE_NATIVE_CACHE_MEMORY_RESIDUE_NOT_PROVEN
REAL_ACCOUNT_SWITCH_NOT_TESTED
WRONG_EXPECTED_USER_LOGOUT_POST_NOT_TESTED
UI_USER_REPORTED_NOT_RAW_RENDER_TRACE
STORAGE_KEY_COUNTS_ONLY_NO_VALUES_READ
LOGOUT_STATIC_CALL_PATH_ONLY_HELPER_NOT_REAUDITED
CANDIDATE_MAIN_SECURITY_DIFF_RETAIN_FOR_MERGE_REVIEW
NO_LIVE_DB_REVALIDATION_IN_THIS_GATE
BUG_001_OPEN_E5E
OBS_001_OPEN_E5E_REGRESSION
```

E5C 亦为限定签核：双端 PromiseResult 非原始抓包，部分合法变更表缺完整解除前行快照；未验收时序侧信道。E4C 的真机账户切换、旧令牌重放及三个 POST 观察待受控验证；历史暴露凭证不得重用。BUG-001 根因尚未证实，OBS-001 待 E5E 回归。两者都未关闭。E5D.6/7 尚未完成，完整 E5D gate 未创建。

后续 P0 顺序：E5D.6 → E5D.7 → E5E → B5.3 隐私传输/弱网/锁与幂等 → B5.4 数据生命周期 → B5.5 注销 → B5.6 导出 → B5.7 删除/留存 → B5.8 政策 → B5.9 全功能 E2E → B5.10 候选合并/归档 → 生产迁移、基础设施、平台和 GO/NO-GO 签核。详细验收条款见主 TODO；所有 P0 未关闭前不得发布。

## 6. Git 与交接规则

- 早期 B4 handover 保留原文；本日终交接和主 TODO 同次提交。旧 TODO 原文归档在 [pre-EOD-handover](../archive/todolist/TODOLIST_2026-11-27_pre-EOD-handover.md)，归档索引 [README](../archive/todolist/README.md)。
- 今日 B5 隔离候选与 GitHub main 仍不同；本次文档提交不合并 B5、不改应用、不部署或访问生产。Profile 前端身份检查与冻结 account/invite boundary expected-user 检查须在后续合并审阅中保留。
- 恢复前先读取 GitHub main TODOLIST 和本交接，核对其他聊天《结构化审计结果》；如有冲突，报告而不覆盖原证据。
- 脚本、原始报告、用户账号和私有数据保留本地；按 CJ-STD-001 归档，Downloads 不是最终存储。今晚未验证实际文件是否已全部迁移至规范目录；避免移动仍由 harness 按固定路径引用的文件。
- 本次交接没有对本机关机后的状态做任何实测，也不将历史估算视作发布百分比。

**明日恢复点：E5D.6A PRE-CASE-BASELINE；仍保持新关系无 Case，先执行只读基线验收。**
