# 之间 · BTWN / CoupleJudge — 最新完整开发交接（Step 6.80.62 微信运行时排查暂停）

- **记录日期**：2026-10-31，Europe/London；本文件记录截至用户最后提供的 `btwn-hoc-direct` PowerShell 输出和模拟器失败截图。
- **当前停点**：Step 6.80.62「前端主动退出与会话隔离」已在独立 Git Worktree 实现；14 组隔离行为测试、隔离小程序构建已通过；**微信开发者工具运行时尚未通过，当前暂停排查**。
- **本文件定位**：对先前 `CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31_CODEX_LATEST.md` 的**运行时测试进度更新**，不是宣称替代其中的全部产品规格。应同时保留两份。
- **重要警告**：这份报告是 ChatGPT 根据用户提供的 CLI 输出、截图和 CODEX 交接所作的记录；没有实时重新读取用户 Windows 文件系统或 Git 状态。所有“最新”Git SHA 均标为“最后有记录的状态”。**未执行提交、推送、合并、部署。**

## 0. 一分钟交接：下一次必须先看

1. **6.80.61 基线完成**：HTTP IDOR 14/14；邀请码真实 Bearer 4/4；后端完整 239 项，234 pass、5 个 MySQL opt-in skip、0 fail/error，exit 0。不要重复把旧的“通知外键未测试”列为待办。邀请码测试文件仍有“未提交”历史记录，需保护。
2. **6.80.62 前端已实现但未整体验收**：独立 Worktree 的 13 个前端已跟踪文件改动 + 4 个新增前端文件，14 组隔离测试通过；类型基线 96 条诊断、改后仍 96 条（非全量 typecheck 全绿）。
3. **运行时已解决一项确认的编译问题**：微信报 `ReferenceError: process is not defined`，定位编译后 `common.js` 模块 `5213` 的 `process.env.TARO_APP_API_BASE_URL`。仅在原隔离构建目录补 `.env.production.local`，设置 `http://127.0.0.1:18765` 后重新编译，验证原字符串消失、新地址存在、微信启动/首页渲染恢复。
4. **退出标记初步运行时证据**：微信游客模拟器中手动设置 `couplejudge_signed_out_v1=true`，重编译后读取仍为 true；`!!couplejudge_auth_session_v1` 为 false；「我的」出现“当前已退出登录 / 重新登录”。**没有真实 Bearer Token，因此不等于真正发出了/确认了服务端撤销。**
5. **核心未解决**：受保护的首页/决策/爱情银行在退出状态下曾发生白屏；`withSessionPage` 和 `SignedOut` React 函数日志确实执行，却不保证 WXML 成功显示。`wx.switchTab` 有成功回调且 Tab/路径变化，`getCurrentPages()` 曾不同步；`wx.reLaunch('/pages/love-bank/index')` 返回 `relaunch:fail timeout`。
6. **对照实验已经做过**：完全独立纯静态爱情银行页面显示 `BTWN_PURE_RENDER_OK`，有 `[BTWN_PURE_PROBE] component rendered`，证明该路由和基本 Taro 渲染可用。随后纯测试页面 + `withSessionPage` 的 **HOC 对照代码已成功编译，尚未被可靠地在微信运行时执行**；旧项目持续显示纯测试旧版本。**不能据此认定 HOC 一定有问题。**
7. **新项目验证受阻**：新目录 `btwn-hoc-fresh-2a6cc7e6` 确认包含 HOC 编译产物，微信工具打开根目录时报 `app.json is not found in project root directory`；改为直接导入其 `dist`，根级 `app.json` 已存在，`miniprogramRoot=./`、私人配置无同名覆盖，但仍报通用 `simulator launch failed`。**尚未取得构建面板/更深层模拟器日志，不能确定根因。**
8. **现在暂停，不再建项目、不清缓存、不继续改源码**。下一次优先收集新项目的“构建”失败日志，和对照原来可运行的项目配置；若恢复环境困难，先归档隔离探针并用受控方式重建干净测试环境，再做 HOC 测试。绝不碰真实 API、SQLite、MySQL、Alembic、微信正式账号或主分支。

## 1. 代码和现场的分层（不要混淆）

| 层级 | 路径 / 最后已知状态 | 意义 / 保护要求 |
|---|---|---|
| **原始主仓库** | `E:\Code\Unity Hub\Code\CoupleJudge`；最后交接记录 `main / 6ddb9f4`，当时干净 | **不要操作**；SHA 未本轮现场重验，不能声称远端现状 |
| **独立测试 Worktree** | `E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061`；测试分支 `test/mysql-constraints-integration-20261030`、最后 HEAD `72ee8ac` | **正式待验收的 Step 6.80.62 源码位于此处**，不等于已提交；保留已有未跟踪邀请码测试 |
| **第一份隔离前端构建** | `C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-session-build-QJQtfW` | 已被多次局部改动：API env、`session-page.tsx` 诊断日志、`love-bank/index.tsx` 探针；不是干净的最终产品代码 |
| **第一份隔离编译产物** | 上述目录下 `dist\` | PowerShell 已核验 HOC 探针编译产物，而微信工具在旧项目里仍运行旧纯静态探针 |
| **第二个独立构建快照** | `C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-hoc-fresh-2a6cc7e6` | 从第一份当时的 `dist` 复制而来，含 `dist\`；**没有完整的 Taro 源码和 build 脚本**，不要在此运行原来的构建命令 |
| **新项目直接导入目录** | `C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-hoc-fresh-2a6cc7e6\dist` | 目前 `app.json`、`app.js`、`pages` 在此一级；`project.config.json` 后来被写成 `projectname=btwn-hoc-direct`、`miniprogramRoot=./`；仍有模拟器启动失败 |
| **模拟测试 API** | `http://127.0.0.1:18765` | 从未启动服务；不是真实后端，**不得改为 `192.168.1.126:8000` 或生产地址来图省事** |

`查理‘s AI尝试` 中含弯引号 `‘`。在 PowerShell 直接单引号包路径时曾进入 `>>` 续行模式；正确方式是复用 `$build.FullName` 等已经解析的路径，或者先通过 `Get-ChildItem` 定位。不要把 `>>` 当作程序卡住；`Ctrl+C` 可退出未闭合表达式。

### 新增/改动的隔离探针及备份

- 第一隔离目录的 `.env.production.local`：`TARO_APP_API_BASE_URL=http://127.0.0.1:18765`，**仅用于隔离构建**，不能直接提交到正式仓库。
- `src/components/session-page.tsx` 已插入两处诊断日志：`[BTWN_DIAG] wrapper` 和 `[BTWN_DIAG] SignedOut render`；目录根有 `session-page.backup.<GUID>.tsx` 原始备份。
- 第一隔离目录的 `src/pages/love-bank/index.tsx` **当前是简化 HOC 实验页，而非正式爱情银行**。实验先经历只改 `export default`、完全独立纯静态版本，再改成 `TestPage + withSessionPage`。
- 保留根目录中名字以 `love-bank-probe-`、`love-bank-before-pure-probe-`、`love-bank-before-hoc-` 开头的 `.bak`，不要猜选哪个备份覆盖，正确正式内容优先依据独立 Worktree 同路径源码并核对。
- 新快照目录的 `dist/project.config.json` 已被用户在前面的 `throw` 提示后继续执行的 WriteAllText 覆写，虽然仅属隔离文件，仍应在交接中如实说明。`project.private.config.json` 是微信工具导入后新生成的，用户读得 `projectname=btwn-hoc-direct`，`miniprogramRoot` 和 `compileType` 空值；它的存在性曾从 False 变成 True，不等于有路径覆盖。
- **所有备份都不得未经核对直接删除或全盘清理**。

## 2. 已有 6.80.62 前端实现及单测记录（来自 CODEX 交接）

### 2.1 主要产品规则

主动退出只尝试撤销**当前应用 Token**（非设备全部会话），本地立即清理并持久标记；以后必须明确点击重新登录才恢复。即使网络失败或 5xx，本地仍退出，并明确提示服务器撤销未确认；不删除服务器历史、解绑、注销账户。自然过期允许正常自动恢复；GET 恢复最多重试一次，POST/PATCH 不自动重发。迟到响应不能回填退出后的私人数据。会话默认服务端 24 小时；支持多设备。

### 2.2 Worktree 中 13 个被修改的前端文件

```text
frontend/src/app.ts
frontend/src/services/auth-session.ts
frontend/src/services/wechat-login.ts
frontend/src/services/api-client.ts
frontend/src/pages/profile/index.tsx
frontend/src/pages/index/index.tsx
frontend/src/pages/couple-link/index.tsx
frontend/src/pages/decision-invite/index.tsx
frontend/src/pages/decisions/index.tsx
frontend/src/pages/my-proposal/index.tsx
frontend/src/pages/decision-recommendation/index.tsx
frontend/src/pages/decision-outcome/index.tsx
frontend/src/pages/love-bank/index.tsx
```

新增 4 个：

```text
frontend/src/components/session-page.tsx
frontend/src/services/logout.ts
frontend/tests/session-lifecycle.cjs
frontend/tests/SESSION_LIFECYCLE.md
```

**不要从隔离目录复制被临时探针替换过的爱情银行文件去覆盖 Worktree。**

### 2.3 验证边界

- `frontend/tests/session-lifecycle.cjs` 的 **14 组模拟行为测试通过**；Taro 请求、存储、定时器、微信登录和邀请 API 均采用模拟。React DOM 的卸载/重建测试也不等于微信模拟器或真机 E2E。
- 原隔离构建 9 个微信页面产物生成，Webpack 编译成功，exit 0；后续本轮数次定向重新编译也均 exit 0。
- 类型检查可比基线：原 96 条、改后 96 条、新增 0；**不是完整 TypeScript 全绿**。
- 测试脚本依赖用户电脑已有 `node_modules`，含 jsdom 的安装/依赖声明方案尚未标准化，不能保证干净 CI 直接复现。
- 正式 API、微信正式 AppID、真实 Token/会话撤销、真机网络、私有资料回填等均未打通。

## 3. 本轮微信开发者工具尝试：按时间/因果顺序

| 顺序 | 已尝试内容与证据 | 当前结论 |
|---|---|---|
| 1 | 旧隔离构建首次在微信 Console 报 `ReferenceError: process is not defined`，堆栈 `common.js` 模块 `5213`，连带页面未注册 | **已精确定位且编译期修复** |
| 2 | PowerShell 读取 `common.js`：`5213:function...const r=process.env.TARO_APP_API_BASE_URL` | 错误来自 API 环境变量未替换，不是 MySQL/FastAPI |
| 3 | 在第一隔离目录创建 `.env.production.local`；`TARO_APP_API_BASE_URL=http://127.0.0.1:18765`；`taro build --type weapp --mode production` 退出码 0；编译后旧字符串 `False`，新地址 `True` | 编译结果正确 |
| 4 | 微信截图显示另一个 `CoupleJudge` 项目请求 `192.168.1.126:8000`，与隔离产物不匹配；核对进程窗口、项目配置；CLI `open --project` 遇 `touristappid` `code:10 不存在此 AppID` | 该 CLI 打开途径失败；不能据此断言游客项目无法手动运行 |
| 5 | 用户成功**手动打开第一隔离项目** `btwn-session-build-QJQtfW`，首页正常渲染、正确请求 `127.0.0.1:18765` 但连接被拒绝 | JS 启动错误已解决；连接拒绝因该隔离端口无服务器，属于预期网络失败 |
| 6 | Console 执行 `wx.setStorageSync('couplejudge_signed_out_v1', true)`，读取为 true；重编译/切页后仍 true；本地 Token 是否存在的布尔检查为 false；个人页显示重新登录 | **仅证明手动置位后的本地退出边界部分工作**，未验证真实 Token 撤销 |
| 7 | 切换首页、决策、爱情银行观察：多个页面曾只显示相同退出界面或白屏；Tab 蓝色选中，右下角页面路径正确变化；`getCurrentPages()` 曾返回旧 `pages/decisions/index` | **Tab 视觉切换/路径存在，但跨页面渲染不稳定**；单次 `getCurrentPages()` 异常不能判定根因 |
| 8 | `wx.reLaunch({url:'/pages/love-bank/index'})` 失败：`relaunch:fail timeout` | **运行时路由/初始化未完成的真实故障现象**；不是业务 API 失败的直接证明 |
| 9 | 查看 Worktree 和第一隔离目录 `love-bank/index.tsx` 文件末尾：均 `export default withSessionPage(LoveBank)`；`app.json` TabBar 路径正确 | 页面有包装，静态路由配置无明显错误 |
| 10 | 在第一隔离目录的 `session-page.tsx` 加诊断日志、重新构建；在爱情银行白屏时，Console 见 `[BTWN_DIAG] wrapper ... true` 和 `[BTWN_DIAG] SignedOut render`，无红色 React 堆栈 | **React 执行了会话包装/退出函数，页面却未显示**；不等于 WXML 已挂载 |
| 11 | WXML 检查器一度仍显示 `pages/profile/index`，而模拟器底部路径为 `pages/love-bank/index`；`wx.createSelectorQuery().selectAll('view')` 在某个时点返回 0 | 检查上下文/切页时点可能不同；**不能将 0 说成所有 Tab 都无节点** |
| 12 | 实验 A：第一隔离目录爱情银行只替换原 `export default` 为静态探针，成功编译，但一度白屏，仍无法确定是否加载新代码 | 因原导入仍保留、运行版本不确定，证据有限 |
| 13 | 实验 B：**彻底独立的纯静态爱情银行页面**（无旧业务代码导入）：包含 `BTWN_PURE_RENDER_OK`、`[BTWN_PURE_PROBE] module loaded/component rendered`，编译成功且微信模拟器确实显示文字 | **纯静态路由和基本 React/Taro 渲染通过** |
| 14 | 实验 C：**纯静态 TestPage + withSessionPage(TestPage)**，`[BTWN_HOC_PROBE]`；源码、第一隔离 `dist/pages/love-bank/index.js`、复制后的全新项目 JS 均确认含 HOC 标记且不含旧 PURE 标记；构建退出码 0 | **构建已通过，微信运行时 HOC 对照尚未可靠执行** |
| 15 | 第一隔离项目即使重新编译、重新打开、尝试仅文件缓存清理后仍显示旧 PURE 文字和日志 | 有“磁盘编译产物 vs 运行实例不同步”现象；**原因未验证，不能声称一定是某个工具缓存 bug** |
| 16 | 新建 `btwn-hoc-fresh-2a6cc7e6`，仅复制 HOC 版本 `dist` 和项目配置；首轮手动导入根目录时报 `app.json is not found in project root directory`（实际在 `dist/app.json`） | 该项目根目录识别失败，非代码执行结果 |
| 17 | 再以新目录下 `dist` 本身为项目根，添加/修改隔离 `dist/project.config.json` 为 `miniprogramRoot=./`，PowerShell 确认 `app.json=True`，私人配置 `miniprogramRoot`/`compileType` 空；截图左侧根级显示 app.json | **根文件存在性和公开路径配置已正确；“找不到 app.json”不再是当前报错** |
| 18 | 最新 `btwn-hoc-direct` / `DIST` 窗口：仍显示通用 **`simulator launch failed`**；Console 仅显示包装工具内部的失败信息，无更精确的业务异常；尚未得到“构建”面板详细日志 | **当前停止点**：新测试环境无法启动模拟器；HOC 运行时试验未完成 |

### 关于路径/配置的一个操作细节

用户在 `dist/project.config.json` 已经存在的情况下先执行了安全检查 `throw 'Project config already exists. Do not overwrite.'`，**但之后还是继续执行写入命令**，因此隔离目录的此配置实际上被覆写成了 `btwn-hoc-direct` 配置。此事只影响隔离副本；下次不得误说配置没有改过。PowerShell `throw` 结束了那条命令，不会自动禁止用户随后输入的新命令。

### 编译成功 ≠ 微信运行时成功

反复 `Webpack Compiled successfully / exit 0` 只证明产物生成；微信调试器的“运行实例版本”、页面内容和模拟器启动必须分别验收。记录到此为止，**没有任何证据表明 HOC 对照已经正常显示，或其白屏已被正式修复**。

## 4. 当前验收矩阵：只认实际证据

| 项目 | 判定 | 证据与限制 |
|---|---|---|
| 6.80.61 HTTP IDOR / 邀请归属回归 | **已通过历史基线** | 14/14、4/4；完整后端 239 项 234 pass/5 opt-in skip |
| 前端主动退出静态/隔离逻辑回归 | **通过模拟测试** | 14 组模拟测试；不能替代微信运行时 |
| Taro 9 页隔离构建 | **通过** | 成功生成产物，exit 0 |
| 生产/开发项目 API 环境变量未替换 | **隔离构建问题已修** | 环境变量以 `.env.production.local` 编译替换，`process is not defined` 不再复现 |
| 微信隔离项目首次启动与首页渲染 | **部分通过** | 第一隔离项目已可正常运行首页；不可外推到新项目/HOC |
| 手动退出标记持久化 | **观察通过** | `signed_out=true` 经重新编译仍在；不代表真实退出请求 |
| 本地 Token 不存在 | **观察通过** | 存储布尔值为 false；当前本就无真实测试 Token |
| 「我的」已退出提示页面 | **观察通过（非持续稳定性认证）** | 曾显示退出提示/重新登录；后续部分切 Tab 场景出现白屏 |
| 爱情银行原页面在退出状态下稳定显示 | **未通过** | 路由可切换，但反复白屏 |
| 纯静态爱情银行页面 | **通过** | PURE marker 真的可见 |
| 简化 HOC 对照运行时 | **尚未测试成功** | HOC 构建有证据，但旧窗口仍运行 PURE、新窗口启动失败 |
| 主动退出后完全无自动登录 | **未确认** | 某次 POST 可能发生于手动设标记之前；缺可对齐的请求时间序列 |
| 真正点击退出按钮、204/401/500/断网撤销 | **未尝试端到端** | 没有虚构有效 Token 和模拟 API；没有确认的后端撤销 |
| 重登录、迟到响应、跨前后台、持久重启、全九页隔离 | **未完整验收** | 单测覆盖不等于微信运行时验收 |
| 真机、真实微信、部署、云端/生产、MySQL 迁移 | **未尝试** | 明确保持隔离 |

## 5. 目前**没有做过**的事（下次不要误当已完成）

- 没有为 18765 端口启动任何真实或虚构 API 服务；没有通过模拟服务实际完成微信登录、退出响应及 Token 撤销。
- 没有运行真机测试、预览二维码、上传微信小程序、正式 AppID 登录、正式微信授权或线上网络验证。
- 没有可靠运行“简化 HOC TestPage 在全新微信小程序中”这个对照实验；新项目目前模拟器启动失败。
- 没有收集最新新项目「构建」面板的具体错误或完整模拟器底层日志；不能定位 `simulator launch failed` 的根因。
- 没有查看 HOC 页面在真正新运行实例的 WXML 节点或样式；早期 WXML 面板曾留在旧的 profile 上。
- 没有验证九个页面在真实持有虚构有效会话时能从私人状态可靠卸载、恢复、拒绝迟到响应。
- 没有把隔离目录的所有临时修改还原为干净产品内容，也没有运行修复后完整回归；**不要把当前第一隔离目录直接视为可上传仓库的源码**。
- 没有核对用户 Windows Git 的最新状态或对 GitHub 做最新远端 SHA fetch；不能承诺 `main` 或 test 分支当前一定与最后记录完全一致。
- 没有 `git add/commit/push/merge`，没有部署，没有重启原 MySQL 或动真实 SQLite、Alembic、安全锁。

## 6. 已证实的故障 vs 尚未定位的故障

**已证实并处理：** `process.env.TARO_APP_API_BASE_URL` 原样进入微信端，导致 `process is not defined`；隔离构建补编译期 env 后产物正确，微信首页实际运行恢复。旧地址 `192.168.1.126:8000` 来自另一项目/旧运行环境而非经核验的隔离 `common.js`。

**已证实但未处理：** 第一隔离项目曾在多个 Tab 退出状态显示白屏；React `SignedOut` 函数执行，基本静态渲染又可以成功；`wx.reLaunch` 曾超时。正式症状成立，根因**未证实**。

**已观察、待定位：** 模拟器有时保持旧 PURE 运行代码，尽管磁盘 `dist` 已是 HOC；可能存在项目加载/实例/构建刷新差异，但不能直接认定为唯一缓存问题。新 `btwn-hoc-direct` 则出现通用模拟器启动失败，已排除本轮已检测的 `app.json` 不存在和 private config 覆盖，仍需具体日志。

**不是直接根因：** 未启动 FastAPI 导致 18765 登录请求连接被拒绝，这会阻止认证/业务 API，但**不能解释不依赖后端的纯退出提示白屏**；没有运行 Taro `--watch` 不妨碍手动 build 后的静态运行；`punycode` 弃用和 preload 警告均未被证实为阻塞来源。

## 7. 下次具体工作顺序（推荐，不自动执行）

### 优先级 0：停止环境扩散、保护证据

- 先读本文件和原 `CODEX_LATEST.md`。不要再建第三/第四个孤立目录；不要继续反复清缓存、重启工具、使用不支持的 CLI 参数。
- 只读记录原仓库与测试 Worktree 的 `git status --short --branch --untracked-files=all`，`git log -1`；不运行 `git clean/reset/stash`。记录现有隔离目录和备份名称，不清理。
- 保留原 test 工作区的 `backend/tests/test_http_invite_ownership.py` 未跟踪文件。

### 优先级 1：解决当前**新模拟器启动失败**，不要先修改 HOC

- 进入 `btwn-hoc-direct` 的**「构建」**面板，获取第一条具体失败日志和发生阶段；记录完整原文，不用只截图“simulator launch failed”概括句。
- 只读检查 **新项目实际载入的配置**（`project.config.json` 与开发者工具自动生成的 `project.private.config.json`），根目录 `app.json`、`app.js`、`pages/love-bank/index.js` 的存在性及 HOC 标记。已知根路径与公开配置正确，不要重复走之前 `app.json not found` 的排查。
- 如果构建日志不足，再考虑**仅针对新项目**的最小可逆重新导入策略或对照已知可运行的第一隔离项目设置；不要改主仓库，不要借真实 AppID/后端绕过。
- 尽量使用**一个可运行的干净单一项目**：直接从独立 Worktree 当前代码 + 明确的隔离 env 重新编译到可验证目录，比继续复制历史快照更可靠；重建前记录已有文件和保护备份，不自动覆盖。

### 优先级 2：完成真正的 HOC 对照，不猜原因

在真实加载 `[BTWN_HOC_PROBE]` 的同一个可用微信运行实例内，保持 `signed_out=true`，观察：

1. HOC 模块加载日志是否出现；
2. 包装组件 `isSignedOut()` 是否为 true；
3. `SignedOut` 渲染日志出现与否；
4. WXML 页面树、可见文本/按钮和 Tab 路由；
5. 与已经验证可见的 PURE 控制组比较。

若简化 HOC 显示正常，转查原爱情银行导入/生命周期；若 HOC 确凿白屏，建立最小复现并研究 `useSyncExternalStore` 与 Taro React 小程序页面生命周期/高阶组件注册兼容性。**没有此对照证据前不改测试 Worktree 的正式 HOC 实现。**

### 优先级 3：修复后再做业务退出端到端验收

- 在完全隔离、仅监听 `127.0.0.1:18765` 的 mock API 中使用**虚构 Token、虚构用户/情侣**，模拟微信登录/GET/POST logout 的 204、401、500、断网、超时及迟到响应。不得以真实 FastAPI 代替 mock。
- 验证真实点击退出按钮、首次本地清理与 reLaunch、跨 Tab/前后台/重启状态保持、私人 React 状态/草稿卸载、明确再登录、旧会话不会回填；不要声称模拟器做了实际服务端 Token 撤销。
- 对每项记录“执行环境、代码版本、请求时间、可见页面、结果”，保护测试数据，不能把模拟单测等同于 E2E。

### 优先级 4：清理隔离探针并归档（需另行确认）

- 在隔离项目中恢复正式 `love-bank/index.tsx` 和 `session-page.tsx`，核对与独立 Worktree 原始内容的 hash/差异；保留审计报告和必要日志。测试探针**不应进入正式提交**。
- 若需修改正式实现，只在独立 Worktree 做最小修复，针对性重跑 14 组模拟测试，再重新生成不含旧探针的微信隔离构建，并实测。
- 真正验收完毕后才审查 diff，记录最终 Git 状态，得到用户明确授权后按范围 stage/commit/push。不能自动 merge main、部署或修改数据库。

## 8. GitHub Summary / Description（两种合法范围，**不能混用**）

### A. **现在最合适：仅归档本交接文件，绝不把尚未验收的源码说成已修复**

**Summary**

```text
docs: record BTWN 6.80.62 WeChat runtime investigation and blockers
```

**Description**

```text
- Document Step 6.80.62 frontend session/logout implementation and prior isolated-test baseline.
- Record the resolved Taro API environment-variable bundling issue and successful isolated app launch.
- Preserve observed signed-out UI behavior, cross-tab blank screens, reLaunch timeout, and runtime diagnostic findings.
- Document pure-render success, HOC probe build success, stale runtime-version evidence, and the fresh-project simulator launch blocker.
- Separate verified results from untested cases and provide a safe, ordered resumption plan.

Status: investigation paused; WeChat runtime acceptance is NOT complete.
Scope: documentation only; no production fix, backend migration, deployment, or merge.
```

**使用前提**：把本 Handover 放在用户选择的测试分支 `docs/` 下**作为新增文档**，先只读核对现有文件名/工作树，不要覆盖同名文件；显式只 stage 这一个文档。GitHub 说明只是草稿，**生成本文件不等于 GitHub 上传已经执行**。

### B. **未来可选：将原 CODEX 已实现的前端会话修改作为 WIP/测试分支提交**

**Summary**

```text
wip(frontend): add explicit logout session guards and runtime probes
```

**Description**

```text
- Implement explicit local sign-out, session-version guards, and opt-in re-login flows in the isolated test worktree.
- Add front-end page session boundaries and preserve per-user private state isolation by design.
- Add 14 isolated session lifecycle behavior tests; isolated Taro build completed successfully.
- Record the WeChat runtime investigation, including the unresolved cross-tab blank-screen behavior.

Known limitations: full WeChat simulator acceptance, real logout HTTP verification,
HOC rendering root cause, and fresh-project launch troubleshooting remain open.
Do not merge or deploy this WIP state.
```

**使用前提**：这不是“修复已完成”的描述；仅用户明确同意提交 WIP 时考虑，且必须先审查真实 diff（尤其不要把 PURE/HOC 诊断探针、`.env.production.local`、临时构建目录或密钥纳入提交）。如果期望直接合并主分支，**不要用 B**，先完成运行时验收。

### 别把历史 6.80.61 提交范围误写成本次代码

此前的 `test(docs): finalize BTWN 6.80.61 authorization audit` 只适用于特定的四项邀请码测试+对应两份文档一并归档时。本次 **6.80.62 没有新增已验收通过的服务器端邀请码修复**，不应复用该摘要。上次主分支 `6ddb9f4` 的描述声称包含邀请码测试，但实际清单未见测试文件；在真正 Git 操作前必须只读确认。

## 9. 文件安全边界

**不触碰：** 主仓库 `main`、真实 `backend/instance` SQLite、Alembic 安全锁、原 MySQL tmpfs 容器、真实 .env/Token/用户数据、正式微信账号和 AppID。不要运行 `git clean/reset`、历史一次性编辑脚本、`docker start`、迁移命令、微信上传/预览、部署或全局缓存清除。

**已操作但完全属于隔离副本：** 修改隔离 env、第一副本 `session-page.tsx` 加诊断日志、爱情银行替换为 PURE 后再换 HOC probe、创建多份备份、创建新 fresh 目录与配置。请勿误认为用户的正式源码已经被这些探针修改；**独立 Worktree 的正式 6.80.62 改动仍需按交接的既有未提交状态保护。**

## 10. 下一次对话可以直接复制的开场说明

> 继续 BTWN/CoupleJudge Step 6.80.62。请先读 `CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31_STEP_6_80_62_RUNTIME_PAUSED.md` 和原 `...CODEX_LATEST.md`。我已在独立测试 Worktree 实现前端主动退出，14 组隔离测试通过，微信正式运行时未通过。已修复第一隔离构建的 `process.env.TARO_APP_API_BASE_URL` 未替换问题，首页启动成功。手动 signed_out=true 后「我的」出现重新登录，但多个 Tab 曾白屏，SignedOut React 日志执行，`wx.reLaunch` 还曾 timeout。纯静态爱情银行页面真实显示 `BTWN_PURE_RENDER_OK`。简化 HOC 测试仅成功编译：第一隔离项目继续运行旧 PURE 版本；fresh 目录复制了 HOC dist，但打开上层目录报 app.json not found，改为直接导入 dist 后根 app.json 确认存在、private config 无覆盖，却仍报 `simulator launch failed`。最新阻塞是获取 `btwn-hoc-direct`「构建」/模拟器具体失败日志，然后在一个确定加载新 HOC 代码的干净隔离项目完成对照；不要重复建项目、改源码或清缓存。第一隔离 `love-bank/index.tsx` 当前被 HOC probe 替换、`session-page.tsx` 有诊断日志，备份必须保留。真实 Worktree 仍有未提交 6.80.62 改动和未跟踪邀请码测试；不动主分支/SQLite/MySQL/Alembic/真实 API、不自动提交推送合并部署。
