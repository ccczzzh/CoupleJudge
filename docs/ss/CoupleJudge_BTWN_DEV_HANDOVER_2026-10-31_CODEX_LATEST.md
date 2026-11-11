# 之间 · BTWN / CoupleJudge — CODEX 最新开发交接

日期：2026-10-31（Europe/London）  
来源：Codex 本轮实际工具输出、源码修改和测试记录。  
停止点：Step 6.80.62 前端主动退出流程已实现并通过隔离测试、隔离构建；微信开发者工具运行时验收未完成，自动化连接失败待排查。用户要求先生成交接，因此停止继续运行时排查。

> 本文件优先于此前本轮设计和构建报告中的旧状态。6.80.62 尚未整体验收，改动未提交、未推送。不要因为 CLI 返回成功或构建通过就声称微信运行时通过。

## 1. 最重要的现场

| 工作区 | 当前实测状态 |
|---|---|
| `E:\Code\Unity Hub\Code\CoupleJudge` | `main/6ddb9f4`，工作区干净，状态显示与本地 `origin/main` 跟踪引用一致 |
| `E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061` | `test/mysql-constraints-integration-20261030/72ee8ac`，13个已跟踪前端文件修改、4个新增前端文件，另保留原有未跟踪邀请码测试 |

本轮没有联网重新核对远端 SHA，没有 commit/push/merge/deploy。不能将本地跟踪引用当作即时远端核验。

此前 FINAL handover 的 `main/e74a76a` 与“两项未跟踪文件”已经过时：实测 `6ddb9f4` 已将旧交接、两份 FINAL 文档及异常文件名文件提交到 main。该提交的描述声称加入四项邀请码测试，但实际提交清单没有该测试文件；新测试仍在独立 Worktree 未跟踪。异常文件未由 Codex删除或改动，后续不得擅自clean/reset或重写提交。

## 2. 6.80.61 已完成的历史基线：不要重复测试

- 旧式 outcome 私人评分泄露修复已提交于测试分支 `72ee8ac`。
- 14项HTTP IDOR及4项真实Bearer邀请码权限测试通过。
- 独立Worktree全后端239项：234通过、5项opt-in MySQL预期跳过、0失败、Exit 0。
- 本轮没有重跑这些后端测试。邀请码文件 `backend/tests/test_http_invite_ownership.py` 仍未提交，必须保留。
- 原MySQL容器最后已知Exited，本轮未启动、重启、删除或再次验证其状态。

## 3. 本轮确认的产品规则

1. 普通退出只撤销当前token，不影响其他会话；同一设备可能有多个历史token，不将其称为全设备退出。
2. 服务端有效期仍为24小时，允许多设备登录；普通自然过期可自动恢复。
3. 主动退出后保持未登录，跨页面、前后台及重启生效，必须点击“重新登录”才恢复。
4. 主动退出立即清除本地token与页面私人状态、未提交草稿，不删除服务器记录、不解绑情侣。
5. 退出返回204或401，都结束对应旧凭证的本地退出流程。
6. 断网、超时、5xx时仍退出本机，准确提示“服务器会话撤销未确认”；旧token可能有效至原定过期时间。
7. 退出前的迟到登录/业务请求不能恢复token或回填私人数据；旧退出结果不能覆盖新登录状态。
8. POST/PATCH不自动重发；全设备退出、账户注销、解绑、导出、数据保留规则是后续独立设计。

用户已明确授权在独立测试Worktree实施上述前端改动；未授权自动提交、推送、合并或部署。

## 4. 已经做了什么

### 4.1 前端实现

修改文件（以下均相对独立Worktree）：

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

新增文件：

```text
frontend/src/components/session-page.tsx
frontend/src/services/logout.ts
frontend/tests/session-lifecycle.cjs
frontend/tests/SESSION_LIFECYCLE.md
```

实现内容：

- `auth-session.ts` 增加持久化主动退出标记、内存会话版本和订阅；区分自然过期与主动退出，提供本地清理失败状态。
- `wechat-login.ts` 区分自动和明确点击登录；旧版本登录结果不保存，新旧pending Promise互不误清。
- `api-client.ts` 在请求、恢复及响应交付时检查退出状态/版本；保留GET最多重试一次，写请求不重发。
- `logout.ts` 捕获旧token后先本地退出，再直接请求撤销（配置10秒timeout）；提前60秒被客户端视为到期的token仍尝试撤销。
- 统一页面边界包装全部9个页面；退出时卸载私人React状态，重新登录后创建新页面，并reLaunch到个人页以触发显示生命周期。
- 个人页退出确认说明草稿清理；失败不自动登录；存储清理失败可重试。
- app启动、邀请轮询遵循退出状态；退出停止计时器、失效旧轮询/弹窗回调、清空暂缓邀请集合。

### 4.2 隔离测试

`frontend/tests/session-lifecycle.cjs`：**14组行为测试通过**。不是原设计S01–S14逐项全部验收，不应混淆。

覆盖：204/401/500/网络失败退出、本地持久阻止登录、明确点击登录与重复点击合并、迟到登录/GET/401、旧退出不删新token、自然401恢复和写请求不重发、存储异常及清理重试、无token退出、提前过期token撤销、真实React DOM卸载/重建、模拟应用前后台与邀请轮询。

所有Taro存储、请求、微信登录、定时器及邀请API为模拟。React DOM测试不是微信运行时或真机E2E。

复现命令（只用于这份测试）：

```powershell
$env:BTWN_FRONTEND_DEPENDENCIES = 'E:\Code\Unity Hub\Code\CoupleJudge\frontend\node_modules'
node 'E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061\frontend\tests\session-lifecycle.cjs'
```

依赖来自原主仓库已有node_modules，没有安装升级。测试需要TypeScript、React、ReactDOM、jsdom；jsdom当前可用，但未作为此次明确新增的顶层测试依赖。干净安装/CI复现前需解决依赖声明方案，不能保证任何机器直接可跑。

### 4.3 类型与补丁检查

- 相同依赖解析方式下：HEAD基线96条诊断，修改后96条，新增0，src目录诊断0。
- 96条已有依赖声明/配置诊断仍在，**不是全量类型检查通过**。
- 首次自建类型检查脚本曾因虚拟与真实依赖路径混用产生101条诊断，包括额外重复类型声明；统一realpath后完成上述可比基线检查。
- `git diff --check`通过，仅有LF/CRLF转换提示。

### 4.4 隔离小程序构建

隔离目录：

```text
C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-session-build-QJQtfW
```

- 复制前端src/config/types和必要构建配置，没有复制.env、真实私人项目配置或后端数据。
- 通过目录联接复用主仓库node_modules，未安装依赖；Webpack持久化缓存关闭，Babel缓存定向隔离目录。
- 使用新建touristappid项目配置，API定向 `http://127.0.0.1:18765`。**没有启动该端口服务**；它不是可用测试后端。
- Taro `build --type weapp`：**Exit 0**；Webpack5.91.0约11.5秒编译成功，全部9个页面产物生成。
- 构建日志：隔离目录 `build.log`，产物：`dist`。没有覆盖仓库dist。

## 5. 哪里出错了：明确区分已修复问题和当前阻塞

### A. 旧前端行为与新规则不一致（已修改，运行时仍待验收）

旧客户端无会话/401会自动重新登录，退出失败时保留本地凭证并刷新，且只清理个人页；无法满足“主动退出后保持未登录”。这是本轮改动的原因，不是本轮发现服务器撤销失效。

### B. Codex编辑脚本错误（已处理，不是应用异常）

工作目录 `implement-session.cjs` 首次执行使用了错误的JavaScript方法 `s.index(...)`，触发 `TypeError: s.index is not a function`。当时只写入了auth-session.ts，后续步骤未执行。已改为indexOf，并避免重复插入已写入段，随后完成余下修改和测试。

**不要再次运行这些一次性编辑脚本。** 它们不是安全幂等安装器，重复执行可能重复包装页面、重复修改源码。当前Worktree源码才是实施结果。

### C. 完整类型检查仍有基线错误

如上，96条既有诊断未解决；不能将构建成功等同于类型检查全绿。本轮没有为了清零而修改依赖或放宽仓库tsconfig。

### D. 微信开发者工具自动化：当前实际阻塞

CLI位置：`D:\Program Files (x86)\Tencent\微信web开发者工具\cli.bat`。

经过：

1. 最初auto输出 `IDE service port disabled`，说明服务端口关闭。虽然CLI退出码0，实际失败。
2. 用户已手动开启服务端口。**此问题已解决，不能继续让用户重复开启。**
3. 对隔离项目运行auto，输出IDE server监听 `http://127.0.0.1:37971`、touristappid、`√ auto`。
4. 使用Node WebSocket连接 `ws://127.0.0.1:19420`，发送 `MiniProgram.currentPage`，未收到响应，超时。
5. 仅对隔离项目增加 `--trust-project` 重试，CLI仍输出成功；随后WebSocket报 `WS_ERROR`，再超时。
6. 最后进程核对发现窗口标题 `btwn-session-isolated`，说明隔离项目窗口确实存在。一次端口监听检查未显示预期端口，但这不足以确定原因。

**结论只能是自动化查询未成功，运行时未验收。** 没有取得页面、Console红色错误或截图，尚未证明是前端源码崩溃，也不能断言工具进程已退出。

**本轮排查的技术不足必须保留：** CLI help未列出 `--auto-port`，但调用时使用了该参数；未验证当前工具版本是否采用19420，也未核实实际自动化协议与握手。直接WebSocket查询未成功，可能涉及实际端口、协议/就绪状态或应用加载。它们只是待验证方向，不能写成已定位根因。不要盲目重复相同命令、关闭其他项目或重启工具。

`punycode`弃用提示不是已经证实的阻塞原因。

## 6. 尚未完成、需要特别复核的实现边界

- 未在微信运行时证明useSyncExternalStore页面边界、隐藏Tab卸载、重新登录reLaunch及useDidShow加载完全正常。
- 原生邀请弹窗如果已经显示，回调被拦截不等于界面立即消失；需要实际观察。
- 本地存储清理失败会阻止当前进程自动登录并提示重试；如果持久化标记写入失败，不能保证重启后仍阻止自动登录。
- 已发出的业务请求可能已在服务端执行，本地退出无法撤回业务写入。
- 迟到登录请求可能已在服务端生成未被本机保存的token；本轮不是全会话撤销。
- 隔离项目尚无可用API服务；touristappid也不能当成真实微信登录已联调。因此直接点击“重新登录”失败可能只是缺少测试服务/游客能力，不要自动归因于代码。

## 7. 下一步具体做什么（按顺序）

1. **先读取本文件并只读核对Git。** 保留所有未提交改动与邀请码测试，不重复6.80.61和已通过的14组测试，除非新修改需要回归。
2. **获取隔离窗口现场。** 上一条已请求用户提供 `btwn-session-isolated` 的模拟器画面及Console红色错误截图；尚未收到。无报错则说明显示哪个页面。不要让用户在原项目或真实账户环境操作。
3. **核实自动化工具，而非猜测。** 查当前版本支持的端口参数/实际监听、连接协议、工具是否编译就绪。必要时使用已存在的官方自动化客户端；若需要新增依赖或额外权限，先说明具体范围。不要上传或调用preview生成发布预览。
4. **先确认隔离项目可渲染。** 不依赖真实微信和数据库，用虚构session验证未登录边界与页面切换；需要登录/撤销HTTP场景时，先准备仅绑定127.0.0.1的模拟API与虚构数据，或在测试工具中mock接口。不得将18765改为真实后端来省事。
5. **执行运行时验收并记录实际结果。** 正常退出204、旧token401、断网退出、切Tab、前后台、重启、明确重新登录、退出前迟到登录、私人页面清理、原生弹窗。不能用模拟单测替代这些项目。
6. **发现缺陷就修复测试Worktree并针对性回归/重建隔离副本。** 现有隔离副本是创建时快照，后续源码修改不会自动同步；每次要校验实际被测版本。
7. **验收结束再归档。** 审查准确diff及证据，将适当报告保存到测试Worktree docs，用户同意后再stage/commit/push。不得自动merge main。此步骤尚未授权执行。

## 8. 当前工作目录文件与使用说明

工作目录：`C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试`。

可阅读的报告：

- `BTWN_Step_6_80_62_Session_Lifecycle_Design_2026-10-31.md`
- `BTWN_Step_6_80_62_Frontend_Implementation_Plan_2026-10-31.md`
- `BTWN_Step_6_80_62_Implementation_Result_2026-10-31.md`（“尚未构建”已被本文件更新）
- `BTWN_Step_6_80_62_Build_Result_2026-10-31.md`（“服务端口关闭”已被本文件更新）
- 本 `CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31_CODEX_LATEST.md`

本机工具与产物（含绝对路径，不要直接上传GitHub）：

- `build-session-isolated.cjs`：创建新的隔离构建副本；重复执行会另建目录，不同步旧副本。
- `btwn-session-build-path.txt`：当前隔离目录指针。
- `compare-session-types.cjs`、`session-type-comparison.json`：类型基线对比工具与证据。
- `verify-session.cjs`、`session-typecheck.txt`：早期测试/类型结果，不以其初次101条作为最终结论。
- `implement-session.cjs`、`refine-session.cjs`、`finalize-session-tests.cjs`、`add-session-monitor-tests.cjs`、`finish-session.cjs`：一次性编辑辅助脚本，**不要再次执行**。

最新可复用测试在Worktree的 `frontend/tests/session-lifecycle.cjs`，不是这些一次性编辑脚本。

## 9. 永久安全边界

真实SQLite、backend/instance、Alembic安全锁均不动；原tmpfs MySQL不重启、不删除。用户数据、.env、密钥不进日志或Git。不得擅自清理异常文件、reset/clean工作区、切换分支、提交、推送、合并main、部署或创建云资源。

本交接保存在Codex工作目录，没有自动复制进仓库。历史80%–83%进度和102–175工时没有重新估算，本轮不能据测试数更新整体完成率。

## 10. 新会话开场建议

> 继续BTWN/CoupleJudge，先读 `CoupleJudge_BTWN_DEV_HANDOVER_2026-10-31_CODEX_LATEST.md`。6.80.62前端主动退出实现已在独立Worktree，13个跟踪文件修改+4个新增前端文件，未提交；原未跟踪邀请码测试须保留。14组隔离测试、9页面小程序隔离构建通过，类型基线96条无新增。main为6ddb9f4且干净，测试分支为72ee8ac。开发者工具服务端口用户已开启，隔离窗口btwn-session-isolated已存在，但直接WebSocket自动化查询超时/WS_ERROR，实际端口及协议尚未核实；不要说已定位前端错误。先获取隔离窗口和Console现场，再排查本地自动化。隔离API18765尚无服务，禁止连接真实数据。不动SQLite/Alembic/MySQL，不自动提交推送合并部署。
