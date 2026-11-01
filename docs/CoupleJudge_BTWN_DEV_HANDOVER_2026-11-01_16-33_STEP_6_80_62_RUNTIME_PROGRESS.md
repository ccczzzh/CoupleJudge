# BTWN / CoupleJudge — Step 6.80.62 运行时验收交接

日期：2026-11-01，Europe/London。用户要求今天到此停止，生成交接。

## 1. 当前结论与停止点

**Step 6.80.62 尚未整体验收。** 今日已在现有 `btwn-hoc-direct` 的微信开发者工具模拟器中确认：HOC probe 两个分支可显示；虚构 API 登录、实际退出 204、实际退出后四个 Tab 切换、重新编译后保留退出状态、连接被拒绝时本机退出及明确警告弹窗均取得证据。

最初的 `simulator launch failed` 在用户对同一项目执行一次普通编译后恢复；**启动失败根因仍未定位，不应描述为已修复源码或已证明缓存故障。** 本轮没有修改应用源码、重建 Taro dist、新建微信项目或清缓存。

最后现场：用户提供了服务不可达时的退出确认框和结果框。结果框标题“已退出本机”，内容“已退出本机，但服务器会话撤销未确认。旧凭证可能持续有效至原定过期时间。”背景已显示退出态。已请用户点击“确定”，但未收到关闭弹窗后的新截图。**模拟 API 已停止，最后已核对端口连接被拒绝。**

## 2. 必读文档与适用边界

- 已读取当前目录 `CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31_CODEX_LATEST.md`。
- 用户提及的 `CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31_STEP_6_80_62_RUNTIME_PAUSED.md` 未在工作目录及 Documents/Downloads 搜索中找到；本会话没有可用 read_thread 工具，因此**没有读到该文件正文**。使用的是用户本轮明确描述及引用聊天预览，不能声称两份文档均已读。
- 本文件更新今天的运行时进展；旧文档中的实现说明、风险和保护要求仍适用。
- 历史 14 组隔离行为测试通过、Taro 构建通过、类型基线 96 条无新增属于旧记录；今天没有重跑，也不是微信完整验收结论。

## 3. 路径、构建与备份

工作目录：`C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试`。

当前被测微信项目名：`btwn-hoc-direct`。

**打开目录必须是：**

```text
C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-hoc-fresh-2a6cc7e6\dist
```

- `project.config.json`：`miniprogramRoot: ./`、`compileType: miniprogram`。
- private config 没有覆盖根目录；基础库 3.17.6，开发者工具 Stable 2.02.2608080。界面提示基础库处于灰度，不等于已经定位兼容性缺陷。
- 当前 AppID 是 `wxca363fc40d4b453f`，**不是原始交接里的 touristappid**；本轮未改 AppID。不要假设不同项目目录的微信存储必然隔离。
- API 产物指向 `http://127.0.0.1:18765`。已查的 app.js/common.js/爱情银行页面中没有未替换的 `process.env.TARO_APP_API_BASE_URL`。
- 对目标 dist 的 55 个非项目配置文件，与第一隔离构建 dist 的对应文件逐字节比较：全部相同。不是对真实 Worktree 或正式爱情银行页面的完整版本认证。
- 爱情银行 JS 包含 `BTWN_HOC_PROBE`、`BTWN_HOC_PRIVATE_VIEW`，不含 `BTWN_PURE_RENDER_OK`。
- 爱情银行 JS SHA256：`1fcc44016ad6a99fffb0bcb19bd7eb7587e53ea6ccbb71a1a2dbad5fad442302`。
- common.js SHA256：`a59967d1fce57c08109077c8a754e18c6ec4f0155eef4cc1e1157771381e7ee6`。

第一隔离目录 `btwn-session-build-QJQtfW`：`src/pages/love-bank/index.tsx` 仍是简化 HOC probe，`src/components/session-page.tsx` 仍有 `[BTWN_DIAG]` 临时日志。本轮没有恢复它们。以下备份均应保留：

```text
love-bank-before-hoc-2a66c3e7b11444c39d3db30b6831e528.bak
love-bank-before-pure-probe-acaf663dfd614d09a6337bbd5831b0fa.bak
love-bank-probe-09b38f5649c648eb9c1fb18dbaf680ec.bak
session-page.backup.19f83da07d434e96937dead4d0e04ffe.tsx
```

真实测试 Worktree：`E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061`。今天尝试 `git --no-optional-locks ... status --short` 返回 Permission denied，**未复核当前 Git 状态**。旧交接记载前端未提交改动及 `backend/tests/test_http_invite_ownership.py` 未跟踪，必须继续保留。main 的 SHA、干净状态未在今天复核。

## 4. 今天的调查与实测过程

### 4.1 启动故障取证

开发者工具日志目录：

```text
C:\Users\Cui\AppData\Local\微信开发者工具\User Data\bf938c1203f9e0460b7dd4d58f95dcc0\WeappLog\logs
```

- 历史主日志：`2026-10-31-18-11-15-921.log`。约 8359/8489 行确认实际打开目标 dist；8582 等行出现 simulator launch failed。
- 今日主日志：`2026-11-01-16-08-11-250.log`。最初自动打开第一隔离目录，不能用于目标项目验收；用户随后切换，589/710 行确认目标 dist，803/824 等行再次记录启动失败。
- 日志部分时间使用 +08:00，换算伦敦时间后，今日目标启动失败约 11 月 1 日 16:09:46；不要把日志中的 11 月 2 日直接当成本次用户日期。
- 只读检查开发者工具 app.asar 中堆栈对应 JS：`simulator launch failed` 是捕获空异常时生成的兜底错误；未修改安装文件。
- 失败前出现编译器替换/销毁，失败后仍有 AppCreated、编译器 ready；不能仅凭 SIGTERM 声称编译器崩溃，也不能把 `simulator not found` 警告独立当根因。
- 用户“构建”日志显示 9 页面 JSON 编译、代码分析成功，无具体编译错误。忽略 private config 的分析提示不等于工具未读取该配置。
- 对同一项目普通编译一次后首页显示，Console 明确出现 HOC module loaded。没有新建项目或清缓存。

### 4.2 当前隔离构建的验收结果

| 场景 | 证据与结论 |
| --- | --- |
| HOC 非退出分支 | 爱情银行实际显示 BTWN_HOC_PRIVATE_VIEW，日志 private page rendered；通过。该分支名不是有效登录证明。 |
| 手动退出标记 + 编译 | 写入布尔 true 的 couplejudge_signed_out_v1 后普通编译，显示 SignedOut；通过。此时尚非实际退出流程。 |
| 手动退出态四 Tab | 首页、决策、我的、爱情银行均显示退出提示；通过。 |
| 显式登录失败 | 服务未启动，login POST 连接被拒绝，保留退出界面并显示“登录失败，请重试”；通过观察。按钮结束加载，但未独立验收并发重复点击。 |
| 模拟 API 显式登录 | login 200，couples/me 200，跳到“我的”并显示 mock-user、mock-couple；通过。不是微信生产身份认证联调。 |
| 实际点击退出 204 | 页面从账户页切到 SignedOut；16:22:17.560Z 模拟服务收到 logout POST，返回 204；通过。成功结果弹窗未截图，不单独记其文案通过。 |
| 实际退出后四 Tab | 未编译、未改存储，四 Tab 均保持退出态，无白屏；通过。不能据此证明所有隐藏组件在退出瞬间已卸载。 |
| 实际退出后普通编译 | 启动后首页和“我的”仍 SignedOut；服务日志自退出后无新增请求；本次观察通过。不是完整关闭 IDE 或真机冷启动。 |
| 服务不可达时退出 | 先成功模拟登录，再停止服务并确认拒绝连接；实际 logout POST 报 ERR_CONNECTION_REFUSED，页面退出，结果弹窗明确告知撤销未确认；通过。只覆盖连接被拒绝，不覆盖超时/5xx。 |

曾因用户未记清弹窗而怀疑结果提示缺失；用户要求重做，第二轮截图明确确认提示存在，**此疑点已澄清，不记为缺陷**。累计 Console 中旧报错不可全部归入当前一次操作。

## 5. 模拟 API：本轮新增及当前状态

脚本：工作目录 `btwn-runtime-mock-api.cjs`。仅 Node 内置模块，无新增依赖；只监听 `127.0.0.1:18765`，无数据库、无出站 API 请求，凭证和会话只在内存中。

接口：

- GET /health：标识 btwn-runtime-mock-68062。
- POST /api/v1/auth/wechat/login：生成独立 mock token，虚构 user_id，24 小时过期；丢弃收到的微信 code，不校验真实身份、不记录请求体。
- POST /api/v1/auth/logout：撤销当前 mock token，返回 204；无效 token 返回 401。
- GET /api/v1/couples/me：返回固定虚构 active 关系。
- GET /api/v1/decisions/invitations/pending：空邀请。
- GET /api/v1/decisions：空列表。
- 其他业务接口未实现，不能用于完整业务数据/草稿验收。

日志仅包含时间、序号、方法、受限路由名称和状态，不输出 token/微信 code。服务停止后内存会话消失，因此“停止服务”这项测试不能证明真实服务器旧 token 的剩余有效性。

脚本语法检查通过；通过 PowerShell 对模拟服务完成 health、登录、账户、logout 204、撤销后 401、另一会话仍 200 自检，自检会话最后均撤销。**这些是测试夹具自检，不是应用运行时的 401 退出验收。**

进程管理经过：最初隐藏启动/受限环境访问未成功；Node fetch 曾 ETIMEDOUT。最终使用获准的本机执行环境长驻进程，并用 PowerShell Invoke-RestMethod 验证可达。不要把最初启动回显或 stdout 文件当成健康证据。

- 第一成功服务会话 51737，已停止。
- 重做服务会话 73452，PID 25448，已通过 Ctrl+C 停止。
- 停止后 PowerShell /health 确认 actively refused。
- `btwn-runtime-mock.stdout.log` / `.stderr.log` 是早期启动尝试产物，可能有 EADDRINUSE，**不是成功手测完整日志**。成功服务请求记录在本聊天工具输出中。

下次确需启动时，先检查端口与服务标识；不得杀死不明进程。可在本机 PowerShell 独立终端运行：

```powershell
node 'C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-runtime-mock-api.cjs'
```

另一个终端检查：

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:18765/health' -TimeoutSec 5
```

仅在健康检查成功后让用户点击重新登录。停止此脚本使用对应终端 Ctrl+C。不要用新建项目、清缓存或改真实 API 地址解决服务问题。

## 6. 证据归档

本轮已将 11 张关键用户截图从临时目录复制到工作目录 `BTWN_68062_Evidence_2026-11-01`，避免临时文件清理后丢失：

- 01/02：HOC 非退出/退出分支。
- 03：显式登录失败保留退出界面。
- 04：模拟登录成功及账户资料。
- 05–08：实际退出后四 Tab。
- 09：实际退出后重新编译仍 SignedOut。
- 10/11：服务不可达退出确认框及结果框；11 同时显示 logout POST 连接被拒绝。

本文件和截图仅本地保存，没有复制到真实仓库或上传 GitHub。截图含本机开发信息，发布前另行审阅。

## 7. 下一步建议顺序

1. 先读本文件与 CODEX_LATEST；若有 RUNTIME_PAUSED 原文再补读，不重复今日已通过项目。保留当前退出态、现有 dist、备份和源码。
2. 若用户继续验收，先核对目标目录、产物指纹、模拟服务状态。今日无证据要求修改 HOC；原始启动根因保持未解决，只有再次复现时针对新增日志调查。
3. 补验运行时退出 401、5xx、超时等路径。先给现有独立模拟脚本设计明确可控的故障模式，再准备/验证夹具；不通过真实后端制造错误。不要把今天“连接被拒绝”当作全部网络异常通过。
4. 补验前后台恢复、完整关闭再打开后的退出持续性，以及迟到登录/业务响应、旧退出结果与新登录竞态。需要可控延迟夹具和对应观察证据；不重复以单测代替。
5. 对私人状态/草稿和隐藏 Tab 的立即卸载补充有状态数据证据。当前爱情银行为无状态 probe，决策列表为空；四 Tab 显示退出提示不足以证明全部私人数据清理。
6. **完整爱情银行业务页尚未在本次构建验收。** 恢复 probe、移除诊断日志、同步/重建隔离产物会改源码/产物，按用户要求先说明具体计划并取得同意，核对备份内容后再做；不得盲目用备份覆盖真实 Worktree。复用现有隔离目录，不另建项目。
7. 完整测试构建和必要针对性回归后，再整理真实测试 Worktree diff 与报告。真机、生产微信登录和真实 API 不在本轮授权范围；任何新增范围另行确认。

用户今天明确暂停工作：交付交接后停止，不继续启动服务或要求补测。下次用户继续时再开展上述步骤。

## 8. 永久保护要求

不动 main、真实 SQLite、backend/instance、MySQL、Alembic、真实 API；不自动提交/推送/合并/部署，不 reset/clean，不清理未跟踪邀请码测试或异常文件。用户今天授权的是本地独立 mock 脚本及启动/停止，不是应用源码修复或正式环境操作授权。一次性编辑脚本禁止重复执行。

## 9. 下次开场可直接粘贴

> 继续 BTWN/CoupleJudge Step 6.80.62。先读 `CoupleJudge_BTWN_DEV_HANDOVER_2026-11-01_STEP_6_80_62_RUNTIME_PROGRESS.md` 和 10-31 CODEX_LATEST。现有 btwn-hoc-direct 的 dist 已确认实际加载 HOC probe；普通编译后启动恢复但首次启动失败根因未定。模拟器中已通过 HOC 双分支、mock 显式登录与个人页加载、实际退出 204、退出后四 Tab、重新编译后保持退出且无自动请求、连接被拒绝时本机退出和撤销未确认弹窗。不是完整验收。模拟服务 btwn-runtime-mock-api.cjs 仅回环虚构数据，现已停止；截图已归档。爱情银行仍是 probe，session-page 仍有诊断日志及备份，未改应用源码。401/5xx/超时、竞态、有状态草稿/隐藏 Tab 卸载、前后台/真机及完整爱情银行尚待验收。保留所有真实 Worktree 未提交内容；不动 main/数据库/真实 API，不自动提交部署，改源码或恢复 probe 前须用户同意。
