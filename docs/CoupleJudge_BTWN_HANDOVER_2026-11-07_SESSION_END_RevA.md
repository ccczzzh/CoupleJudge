# CoupleJudge / 之间 · BTWN — 2026-11-07 工作结束交接（Handover）

**日期：** 2026-11-07（Europe/London）  
**性质：** 今日收尾；下次会话的工作依据  
**当前研发里程碑：** **Step 6.80.64 — PARTIAL PASS**（不能标记 FULL PASS）  
**今日 Git 归档：** **已完成本地 Commit、GitHub 推送和远程提交核验**  
**下次工作原则：** 一次只执行一个可核验操作；先读状态，不做盲目重试或破坏性清理。

> **范围说明：** 本文重点交接 **CoupleJudge 的开发、测试、技术问题、安全审查、Git 归档及下次开发计划**。原先两个文件夹之间的复制/整合过程已单独逐步验证，本文只在第 2 节记录最终结果，**不重复列出每一步合并文件夹的命令**。原始资料与实验结果不应因今日归档而被视为已经完成产品验收。
>
> **证据说明：** 2026-11-07 的本地迁移、Git 输出与远程核验来自本次对话中的用户实际执行结果；研发部分结合此前交接文件及本项目对话中已报告的实测结果。尚未在本次收尾时重新连入 Windows 运行环境、重启 Mock、运行代码或重新检查微信开发者工具。

---

## 1. 项目定位、工作环境和当前 Git 状态

- **项目：** 之间 · BTWN / CoupleJudge；微信小程序前端与后端业务。
- **Windows 本地仓库：** `E:\Code\Unity Hub\Code\CoupleJudge`。
- **其他历史测试工作树：** `E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061`；它与当前主仓库目录不同，**今日未检查或变动其未提交内容**。
- **GitHub 仓库：** `https://github.com/ccczzzh/CoupleJudge`（已连接的私有仓库）。
- **本次归档所在分支：** `archive/btwn-chatgpt-workspace-20261107`。
- **归档 Commit：** `56a8f6bcb85cd9ffde583ec300b878a172a04357`。
- **归档 Commit 地址：** `https://github.com/ccczzzh/CoupleJudge/commit/56a8f6bcb85cd9ffde583ec300b878a172a04357`。
- **本轮 Git 提交：** 新增 **736 个文件**、Git 输出 **40,966 行新增**。
- **远程验证：** PowerShell 回显 `LOCAL_COMMIT` 与 `REMOTE_COMMIT` 相等、`GITHUB_PUSH_VERIFIED_PASS`；连接 GitHub 再次读取该 Commit，并确认归档分支相对基准 `99e6400823336c4514c6cd5c72b0fc84bfe3b278` **ahead 1 / behind 0**。
- **`main`：** 本次新增归档并**未合并**至 `main`；不应将归档分支视为产品发布分支。
- **收尾时是否有运行中 Mock 服务：** **未知**。以前记录的 PID 不能直接复用；下次先检查监听端口/健康检查。

### 仓库内有用位置

| 内容 | 本次归档后路径 |
|---|---|
| 前期交接文档 | `docs/handovers/` |
| 测试、实现与验证记录 | `docs/testing/reports/` |
| 22 张 Step 6.80.62 证据截图 | `docs/testing/evidence/BTWN_68062_Evidence_2026-11-01/` |
| Mock 服务器脚本 | `tests/runtime-mocks/` |
| 测试/构建/验证脚本 | `tests/scripts/` |
| 7 组隔离前端构建/源码副本 | `tests/build-artifacts/` |
| 2026-11-07 早先的 Step 6.80.64 详细记录 | `docs/BTWN_Handover_Step_6.80.64_PARTIAL_PASS_2026-11-07.md` |

**版本提醒：** `docs/BTWN_Handover_Step_6.80.64_PARTIAL_PASS_2026-11-07.md` 是较早的阶段性记录，当时把“18768 微信前端联动”列为未完成。此后项目对话中已经出现实际的前端 V1→V2→V1 观察结果，**应以本文第 3.2 节的更新为准**；不能因此自动推导真实后端或所有集成场景通过。

---

## 2. 今日文件归档工作：只记最终交付，不重复文件夹合并步骤

经过逐批 SHA-256 与最后一次全量文件映射校验，**755/755 个被纳入范围的源文件内容均在 E 盘找到对应文件，错误为 0**。其中：源根目录文件 50 个、独立证据文件 22 个、7 组构建文件 683 个（含 16 个本地配置文件）。复制后对 6 份待上传文档另外做了脱敏；**这些经过脱敏的 Git 上传版本不再与原始文件逐字节相同**，其原件另有私有备份并已验 SHA-256。

- **只保存在本地、未上传：** 16 个 `.env.production.local` / `project.private.config.json` 配置文件；4 份 `build.log`；1 份本机构建路径记录；6 份脱敏前的原始文档私有备份。相关目录设置了 Git 忽略规则。
- **不纳入迁移清单：** 4 个 `node_modules` 目录链接和 4 个 `.swc` 编译缓存目录；原位置仍保留。
- **文档安全处理：** 6 份 Markdown 涉及个人主目录的 **14 处路径**已在提交副本中替换为 `[USER_HOME]`；对应的 6 份原稿保存于忽略目录并完成 SHA-256 核验。
- **审查结果：** 暂存区 736 个文件的禁止上传路径、预设高置信度凭据模式、用户主目录路径扫描，命中数均为 0；需要说明这是**自动规则筛查而非完整人工审计**。
- **留下的安全债务：** 原仓库历史已经跟踪过 **4 份** `project.private.config.json`（本次并未新增），以及 `.env.example`；新 `.gitignore` 不会取消对历史文件的跟踪。**150 个非文本候选文件**未执行内容级自动检查，特别是截图尚需人工检查是否包含私人数据或 Token。
- **源文件保护：** C 盘资料没有删除。此次归档没有做 `git reset --hard`、`git clean`、强制推送或产品部署。

**归档目标已完成，不再需要重做两个文件夹的合并。** 下次只需核对版本状态；如要保存本文件到 GitHub，请作为**新的独立文档提交**，不要修改之前的归档 Commit。

---

## 3. 产品开发与测试：目前确切做到哪里

### 3.1 Step 6.80.64：反馈响应丢失恢复（18767）— 已通过限定范围测试

- Mock：`tests/runtime-mocks/btwn-runtime-mock-api-feedback-trace-18767-20261106.cjs`，本地测试端口 `127.0.0.1:18767`。
- 故障模型：POST 保存了虚构反馈，但在返回确认前故意中断 HTTP 响应；前端遇到失败后使用 GET 确认是否已经保存。
- **Case 6901 / 6902 / 6903：3/3 PASS。** 每例在现有证据里可观察到一次前端提交 BEGIN、一次错误回调、服务端一次 POST、随后 GET 恢复确认，不需要重复提交。
- **重要限定：** 这三次成功不证明 18766 的偶发双 POST 已修复，也不等于真实后端联调。

### 3.2 Step 6.80.64：同一决策的 V1/V2 反馈隔离（18768）— Mock 验证和后续前端观察已完成

- Mock：`tests/runtime-mocks/btwn-runtime-mock-version-isolation-18768-20261107.cjs`，本地端口 `127.0.0.1:18768`。
- 采用虚构决策 **Case 6902**，分别使用两个结果修订：

| 修订版本 | 反馈 | 观测 |
|---|---|---|
| V1 | 满意度 **2/5**；would_repeat=`no`；resolved=`False` | V1 首次保存并通过 GET 确认 |
| V2 | 满意度 **5/5**；would_repeat=`yes`；resolved=`True` | V2 初始为空、独立保存并通过 GET 确认 |
| V2 → V1 | V1 保持 2/5、no、False | V1 历史反馈未被 V2 覆盖 |
| V1 再次提交 | HTTP **409** | 原 V1 反馈不被覆盖 |

- 前期独立 PowerShell/API 测试通过 V1→V2→V1 隔离、401 模拟授权保护及 409 冲突保护。
- **补充的前端结果（比早先的 6.80.64 阶段交接更新）：** 用户在微信开发者工具中实际观察到 **V1 显示 2/5、no、False → V2 显示 5/5、yes、True → 切回 V1 显示 2/5、no、False**。因此不能再把“尚未进行任何 18768 前端切换测试”作为当前状态。
- **尚未单独闭合的证据边界：** 目前的前端观察不等于对所有 Network/Console 轨迹、晚到响应与缓存交错、跨用户隔离或正式后端数据库约束完成全量验收。必要时补采回归证据，而非重复已完成的基本画面切换测试。

**18768 测试数据只储存在 Mock 的 Node.js 进程内存 `Map` 中；若程序重启，上述已保存 V1/V2 反馈不会自然存在。** 下次先查服务状态与实际 GET 数据，不能假设进程还活着。

### 3.3 Step 6.80.64：18766 偶发双 POST — 未定位，仍是当前核心故障

- 在此前 **18766** 故障模拟中，观察到 **前端仅一次发送 BEGIN，但 Mock 接收到两条 POST**；第一条可能已经保存但响应中断，第二条被服务端以 409 拒绝。
- 到目前为止**没有证据能确认根因**（不能直接归咎于 Taro、微信网络层、按钮连点、前端重试或 Mock 本身）。
- `tests/runtime-mocks/btwn-runtime-mock-double-post-18769-20261107.cjs` 以及 `tests/build-artifacts/btwn-session-build-double-post-18769-20261107/dist/` **已经准备好并归档**，但**18769 的实际微信开发者工具复现实验与根因分析尚未完成**。
- 18767 的 3/3 未复现只说明该限定场景观察正常；不等于关闭 18766 的缺陷。

### 3.4 Step 6.80.64：正式后端验收 — 未完成

正式后端及真实数据库路径还没有被本轮 Mock 测试替代。仍需在**隔离测试数据库与明确授权的环境**验证：真实 revision 写入/修订、用户及情侣隔离、唯一性/幂等性规则、同修订重复提交的实际响应、V1/V2 数据独立性和正式 GET 返回行为。

**结论：Step 6.80.64 仍为 PARTIAL PASS。** 未确认双 POST 根因且未做正式后端验收之前，严禁称作 FULL PASS。

### 3.5 Step 6.80.62：登录/退出/会话生命周期 — 历史部分通过，尚有收尾项

历史交接已记录：本地 Mock 显式登录、实际 logout 204、退出后四个 Tab 显示退出状态、编译/重开后退出态保持、服务不可达时本机退出且提示撤销未确认；旧邀请请求在 logout 后迟到返回 401 或非空 200 时仍保持退出态等测试。

**仍未完整验收：**

- 旧 logout 响应尚未完成时发生新 login，旧退出结果是否误删新会话（原 11 月 2 日交接的首要待办）。
- 迟到登录响应与退出交错；私人草稿及数据是否清理；隐藏 Tab 是否真正卸载。
- 真机/完整前后台生命周期；完整爱情银行业务页面。
- 独立构建中的 HOC probe 和诊断日志尚未完成有证据的恢复/移除与回归。

以上为**并行的历史技术债**；不应因为 6.80.64 的归档完成就视为 6.80.62 已 FULL PASS。

---

## 4. 现在保存了哪些可直接继续使用的测试资源

| 场景 | Mock 脚本 | 隔离测试产物 |
|---|---|---|
| 18767 丢确认响应与 Trace | `tests/runtime-mocks/btwn-runtime-mock-api-feedback-trace-18767-20261106.cjs` | `tests/build-artifacts/btwn-session-build-fault-trace-18767-20261106/dist/` |
| 18768 修订版本隔离 | `tests/runtime-mocks/btwn-runtime-mock-version-isolation-18768-20261107.cjs` | `tests/build-artifacts/btwn-session-build-version-isolation-18768-20261107/dist/` |
| **18769 双 POST 排查（下一重点）** | `tests/runtime-mocks/btwn-runtime-mock-double-post-18769-20261107.cjs` | `tests/build-artifacts/btwn-session-build-double-post-18769-20261107/dist/` |
| 18766 原始异常及追踪版本 | `tests/runtime-mocks/btwn-runtime-mock-api-feedback-fault-18766-20261106.cjs` 等 | `tests/build-artifacts/btwn-session-build-fault-18766-20261106/` 和 trace-18766 目录 |
| 6.80.62 会话/登出 Mock | `tests/runtime-mocks/btwn-runtime-mock-api.cjs` | `tests/build-artifacts/btwn-hoc-fresh-2a6cc7e6/dist/` |

`tests/build-artifacts/` 中的本地敏感配置文件是 **Git 忽略的工作区文件**，并未上传到 GitHub。未来从新机器只克隆仓库，不一定能直接打开这些微信测试项目：可能需要按安全方式重建本地配置。**不要将 Mock 中专用于测试的 `/__btwn_test/revision/*` 路由并入正式后端。**

---

## 5. 下一次继续：按优先级执行（**不是今天已做的事**）

### P0 — 只读确认现场，避免误操作

1. 核实当前仍在归档分支，确认 Git 工作区状态及远程跟踪（`main` 绝对不作为此次测试的直接修改目标）。
2. 核实 `18766/18767/18768/18769` 端口是否有监听、对应进程是否真的是 BTWN Mock，并按需要只读查看 `/health`；**不要按历史 PID 杀进程**。
3. 如果 18768 已停止，明确告知 Mock 内存反馈已丢失；必要时经确认重新建立 V1/V2 基线，**不能盲发重复 POST**。
4. 核实微信开发者工具当前打开的是哪个独立 `dist` 目录；不要因为编译缓存而误连到旧端口。

### P1 — 复现并查明 18766 偶发双 POST（优先开发任务）

1. 阅读 18769 Mock 和隔离 `dist` 的实际代码/配置，先执行只读/语法检查，确认目标端口与故障模式；是否需要启动由当前现场决定。
2. 在**独立的微信测试项目**使用 18769 构建，不覆盖 18767/18768 已验证产物，不动正式前端工作树。
3. 用**新的虚构测试会话/Case**做一次用户操作，分别记录前端触发次数、`Taro.request` 轨迹、Network 请求数、服务端接收次数、trace ID、请求时间和连接信息。
4. 尽可能建立可重复的最小重现；区分 UI 事件重复、调用链重复、客户端/代理传输重试或 Mock 行为。**无证据前不下根因结论。**
5. 若发现实际缺陷，先在隔离副本提出最小修复，再按 18767 丢响应恢复和 18768 V1/V2 隔离做针对性回归。

**验收标准：** 一次用户操作究竟产生几次 POST，有可关联的前后端证据；即使重复到达也不会覆盖已有反馈，并且页面可正确恢复状态。明确记录可重复条件及修复结果。

### P2 — 正式后端与 Step 6.80.64 关闭条件

1. 评审真实后端的 feedback/revision schema、唯一约束与授权边界，制定隔离测试数据库测试方案。
2. 经用户明确授权后执行正式 API 集成用例；不得修改、重置或迁移现有真实 SQLite/MySQL/Alembic 数据。
3. 汇总 18767、18768、18769 和真实后端的证据，逐项确认；**只有所有约定条件完成才能标记 FULL PASS**，否则保留 PARTIAL PASS 和缺陷清单。

### P3 — 返回 Step 6.80.62 的遗留验收

按 2026-11-02 `SESSION_END` 交接继续：先设计延迟旧 logout 与新 login 交错，再处理迟到 login、草稿清理、Tab 组件卸载、完整爱情银行页和真机/生命周期。不要为了补测而覆盖现有 HOC probe 或历史备份。

### P4 — 归档后的 Git / 隐私治理（与研发测试分开）

1. **优先人工复核 22 张截图**中的本机身份、Token、真实个人/情侣数据及不必要的隐私信息。已有私有 GitHub 提交不等于截图可公开；仓库保持私有。
2. 评估既有 4 个被 Git 跟踪的 `project.private.config.json` 是否应以后续专门提交取消跟踪；如任何值敏感，还需考虑历史提交中可能已经存在的内容。**不要擅自改写 Git 历史。**
3. 视需要将本文存入 `docs/handovers/`，在归档分支单独提交/推送新的 handover Commit；**本文件生成本身不代表已写入 Windows 本地仓库或 GitHub**。
4. 仅当需要给 `main` 引入某些修复或文档时，经实际 diff 审查、测试与明确同意后再决定 cherry-pick/PR/合并。**不要直接合并包含大量历史 dist 的归档分支。**

---

## 6. 下次操作的统一安全要求

- 用户偏好：**每次只给一条 PowerShell 命令或一个微信开发者工具操作**，待返回结果后再继续；不输出大段自动执行脚本，不直接批量改动。
- **不推测进程状态**：历史 PID、端口、Mock 内存与开发者工具打开的项目均需重新确认。
- 对任何修改型 POST 出错或响应丢失：**先用 GET 核实服务端状态，切忌直接重发**。Windows PowerShell 的 `Invoke-WebRequest` 可能弹 HTML 解析安全提示，取消解析不等于服务端未执行。
- 不请求用户粘贴 Bearer Token、微信 code、真实密码；不要将这些信息写进 Console/截图/日志。
- 不动 `main`、不覆写历史测试目录或未提交的独立工作树，不 `git reset --hard`、`git clean`、`push --force`，不擅自部署。
- 不重置真实 SQLite、MySQL、Alembic 或真实业务数据。正式后端测试必须先隔离数据库并获得授权。
- 不将 Mock 专用接口或内存状态当作生产功能；不把 **PARTIAL PASS** 宣称为 **FULL PASS**。
- 对中文特殊引号的旧源目录路径，PowerShell 之前曾进入 `>>` 续行模式；如需要定位旧目录，优先依据明确的唯一子目录动态定位，不要手敲特殊引号路径。

---

## 7. 下次开场可以直接复制的指令

> 继续 CoupleJudge / BTWN。先阅读 `CoupleJudge_BTWN_HANDOVER_2026-11-07_SESSION_END.md` 和 `docs/BTWN_Handover_Step_6.80.64_PARTIAL_PASS_2026-11-07.md`，但注意后者是较早阶段性记录：**18768 微信前端 V1→V2→V1 的 2/5/no/False、5/5/yes/True、2/5/no/False 切换已经有实际观察结果**。18767 响应丢失后 GET 恢复 3/3 PASS；18768 Mock 版本隔离及同修订重复提交 409 PASS。**18766 偶发双 POST 根因未明；18769 Mock 与隔离 dist 已准备但还未完成复现实验；正式后端尚未验收，因此 Step 6.80.64 仍是 PARTIAL PASS。**
>
> Git 归档已完成：`ccczzzh/CoupleJudge`、分支 `archive/btwn-chatgpt-workspace-20261107`、Commit `56a8f6bcb85cd9ffde583ec300b878a172a04357`、本轮 736 个新增文件。不要重做 C/E 文件夹合并，不要触碰 `main`/真实数据库/其他工作树未提交内容。**下次先只读确认 Git 分支和各 Mock 端口、服务状态，随后优先开展 18769 双 POST 关联追踪。一次只给我一个可核验操作，等我回传输出再继续。**

---

**最终状态标签：**  
`ARCHIVE_PUSH_VERIFIED_PASS | 736 NEW FILES | LOCAL_MIGRATION_755_VERIFIED | STEP_6.80.64_PARTIAL_PASS | DOUBLE_POST_ROOT_CAUSE_PENDING | REAL_BACKEND_PENDING`

**今日到此为止。**
