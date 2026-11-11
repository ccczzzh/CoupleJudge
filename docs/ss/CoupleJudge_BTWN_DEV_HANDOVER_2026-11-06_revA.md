# CoupleJudge / 之间 · BTWN — Development Handover

**Handover date:** 2026-11-06  
**Revision:** revA  
**Scope:** Step 6.80.62 — explicit logout / session lifecycle, race-condition verification, cold-start verification, and isolated Love Bank restoration  
**Status at session end:** Session lifecycle tests passed within the stated scopes; full Love Bank source and standard session HOC restored and rebuilt in an **isolated build directory**; **new WeChat DevTools project has NOT yet been imported and full Love Bank runtime regression has NOT yet been performed**.  
**Language:** 中文（保留代码、路径、API 与测试名称原文）

> **重要：这是 2026-11-06 当日交接文件（revA），并非发布确认、生产验收或 Git 提交记录。** 今天的操作发生在本地独立 Worktree / Mock / 隔离构建中。未进行 Git commit、push、merge、deploy，也没有修改生产 API 或真实数据库。下一次务必先核对运行环境，勿默认 Mock 服务仍运行。

---

## 1. 项目及工作环境

| 项目 | 信息 |
|---|---|
| GitHub 私有仓库 | `ccczzzh/CoupleJudge` |
| 已参考的上一份交接 | `docs/CoupleJudge_BTWN_DEV_HANDOVER_2026-11-02_SESSION_END.md` |
| 上次查阅时的 `main` SHA（非今日复查） | `6bf73b7386c27742162d673b5a6426bbeb36c0aa` |
| 独立测试分支（上次交接） | `test/mysql-constraints-integration-20261030`，上次 SHA `72ee8ac5ae74` |
| 原始项目（不得无意修改） | `E:\Code\Unity Hub\Code\CoupleJudge` |
| **独立 Worktree（已有未提交改动，必须保留）** | `E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061` |
| **今日恢复并编译的隔离项目** | `C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-session-build-QJQtfW` |
| 原有已测微信项目 | `btwn-hoc-direct`，目录：`C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-hoc-fresh-2a6cc7e6\dist` |
| **下一次拟导入的新微信项目** | 建议名称：`btwn-lovebank-full-20261106`；目录：`C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-session-build-QJQtfW\dist` |
| 独立 Mock API 脚本 | `C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-runtime-mock-api.cjs` |
| Mock 端点 | `http://127.0.0.1:18765`（严格本地 loopback；非正式 API） |
| 已验证过的 Mock 模式 | `delayed204`；延迟退出约 `8500 ms` |
| 测试 Node.js | `v24.22.0`（用户本机当日输出） |
| Taro | `v4.3.0`（当日构建输出） |

**路径注意：** `查理‘s AI尝试` 内含特殊弯引号；PowerShell 不要依赖直接手写的单引号字符串来拼接路径。优先通过 `Get-ChildItem` 获取目录对象，再使用 `.FullName` 和 `-LiteralPath`。此前因弯引号导致 PowerShell 出现 `>>` 续行提示，已通过 `Ctrl+C` 恢复。

## 2. 今日工作起点与既有成果边界

用户明确说明：**从 2026-11-06 当天首次对照 GitHub Handover 开始，计作今天的工作进度**。此前（截至 2026-11-02）已经完成的 HTTP 安全回归、401/500/timeout 运行时场景和已有 14 项会话测试，只作为背景，不冒充今天新做的测试。

上次交接还记载：后端测试曾有 `239` 项（`234 pass + 5` 个可选 MySQL skip）、14 项前端会话测试、原有 9 页面隔离构建以及迟到邀请 `401/200` 结果屏蔽测试。这些**不是今日重新执行的结果**。当前 `main` 并未合入本地会话生命周期改动；独立 Worktree 有修改及未跟踪测试文件，必须保留。

## 3. 今日已完成事项（按执行顺序）

### 3.1 源码审查：Logout、Login、Session、页面边界

用户通过只读 PowerShell 输出核对了：

- `frontend/src/services/logout.ts`：`getLogoutToken()` 先保存旧 Token；`beginLocalLogout()` 先本地退出；对 `/api/v1/auth/logout` 发起 `POST`，`timeout: 10000`；收到旧请求结果后仅返回 `confirmed`，**不再次清理当前新 Token**。
- `frontend/src/pages/profile/index.tsx`：退出确认后发起 `logoutCurrentSession()`；随后执行 `if (sessionVersion() !== result.version || getAuthSession()) return`，避免新会话建立后显示旧退出结果弹窗。
- `frontend/src/services/wechat-login.ts`：`pendingLogin` 以 session version 复用同一代请求；`Taro.login()` 后、HTTP Login 响应后均调用 `assertSessionVersion`；旧请求结束不会清除新请求的 pending 状态。
- `frontend/src/services/auth-session.ts`：`beginLocalLogout()` 设置 `blocked=true`、`epoch += 1`、保存 `couplejudge_signed_out_v1=true`、删除 `couplejudge_auth_session_v1` 并通知订阅者；`completeLogin` 再校验 epoch；`getAuthSession()` 对 signed-out 返回 null。
- `frontend/src/components/session-page.tsx`：`withSessionPage` 使用 `useSyncExternalStore` 切换 SignedOut/private 页面；登录进行中「重新登录」按钮 disabled，因此**正常微信 UI 不提供登录未完成时再次点击主动退出的路径**。旧 Login 迟到返回场景采用服务层隔离测试，不把它称为 UI 实操通过。

### 3.2 新增并验证 `delayed204` Mock 模式

- 原 Mock 脚本安全备份：`btwn-runtime-mock-api.cjs.before-delayed204-20261106.bak`，用户返回 `BACKUP_OK`。
- 在本地 Mock 脚本中增加 `--logout-mode=delayed204`，只针对旧请求携带的 Token 延迟约 **8.5 秒**撤销并返回 HTTP `204`；Node 语法检查通过，用户返回 `PATCH_OK`、`BACKUP_PRESERVED`。
- 确认端口初始空闲：`HEALTH_UNAVAILABLE`、`LISTENERS=0`。
- 当时使用 `node.exe ... --logout-mode=delayed204` 启动：`BTWN_MOCK_READY http://127.0.0.1:18765 pid=27392 logoutMode=delayed204`。**此 PID 只代表当时运行状态，下次不能据此认为服务仍在。**
- `/health`：`service=btwn-runtime-mock-68062`、`mock=True`、`logoutMode=delayed204`、`pendingDelayMs=0`、`pendingStatus=401`。邀请延迟被设为 0，避免干扰。

### 3.3 Token A/B 服务器夹具自检 — **PASS**

使用 Node.js 原生 HTTP 客户端，对内存中的虚构 Token A/B 执行交错。用户报告完整结果：

```text
A_LOGIN: 200
B_LOGIN: 200
B_BEFORE_OLD_LOGOUT: true
OLD_LOGOUT: 204
A_AFTER_LOGOUT: 401
B_AFTER_LOGOUT: 200
SELFTEST_PASS
```

该结果证明**Mock 服务器的旧 Token 撤销不会误撤销新 Token**；不等同于真实生产服务验收。测试没有要求输出 Token 明文。

### 3.4 微信运行时：旧 Logout A 迟到 / 新 Login B 先成功 — **PASS（隔离 Mock 范围）**

用户在既有微信开发者工具项目执行了真实点击流程，并确认：新登录后等待旧退出结果返回，**无旧退出结果弹窗、无再次退出、无白屏**。与 UI 操作对应的 Mock 日志关键时间点：

| 时间（2026-11-06 UTC） | 请求或事件 | 结果 |
|---|---|---|
| 17:02:30.689 | Login A | 200 |
| 17:02:41.077 | Logout A 发起，延迟 8500 ms | `logout-delay-start` |
| 17:02:42.844 | Login B（早于旧 Logout 完成） | 200 |
| 17:02:43.790 | `/api/v1/couples/me` | 200 |
| 17:02:49.583 | Logout A 完成 | 204 |
| 17:02:57.854 | `/api/v1/decisions/invitations/pending` | 200 |

先前自动自检（17:00）也有一轮 A/B 交错，不能与 17:02 的 UI 操作混淆。服务端日志未暴露 Token 本身，所以 UI 测试中的 Token 归属由操作顺序、服务隔离自检及结果共同支持，而非逐一打印凭证。

### 3.5 新增第 15 项前端会话生命周期测试 — **15/15 PASS**

修改范围严格限定在独立 Worktree：

`E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061\frontend\tests\session-lifecycle.cjs`

新增测试：`late login response after logout stays signed out`，覆盖：登录 A HTTP 请求尚未返回 → `beginLocalLogout()` → 旧 Login A 返回 200 → 请求必须被拒绝 → `getAuthSession() === null`、signed_out 为真、Storage 无旧 Token，重新载入会话管理模块后仍保持退出。

- 添加测试时备份：`session-lifecycle.cjs.before-late-login-20261106.bak`。
- 首轮运行因测试等待不足（只 `await Promise.resolve()`）在 HTTP 请求开始前断言，`requests=0`、期望为 1；**这是测试准备阶段的时序错误，非业务缺陷**。
- 更正为等待 Node `setImmediate`，修复前备份：`session-lifecycle.cjs.before-wait-fix-20261106.bak`。
- 此独立 Worktree 未直接安装 node_modules，复用原项目的依赖目录：

```powershell
$env:BTWN_FRONTEND_DEPENDENCIES = 'E:\Code\Unity Hub\Code\CoupleJudge\frontend\node_modules'
& node.exe 'E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061\frontend\tests\session-lifecycle.cjs'
```

用户提供的最终关键输出：

```text
PASS old login response cannot replace explicit new login
PASS late login response after logout stays signed out
PASS late GET success and 401 after logout never delivered or retried
PASS late logout does not clear new login
PASS page boundary unmounts private state and remounts fresh after login
PASS invitation monitor stops on logout and ignores late private result
SESSION TEST GROUPS: 15
```

运行中 15 个测试组全部 `PASS`。这是服务层/隔离组件层覆盖，**不是旧 Login → 主动退出场景的真实 UI 点击测试**。

### 3.6 主动退出、冷启动 Storage、启动网络检查 — **PASS（当日复测范围）**

期间用户第一次表示“重启后自动登录”，故将其视为潜在回归并逐段排查。之后：

1. 退出后 Storage 截图确认 `couplejudge_signed_out_v1 = true`（Boolean）且 `couplejudge_auth_session_v1` 不存在。
2. 关闭并重新打开同一个微信项目后，用户明确确认**没有自动登录**；Storage 截图再次确认 signed_out 为 true、auth_session 不存在。
3. 用户明确确认重启后正常显示「当前已退出登录」提示和「重新登录」按钮。此前短暂出现过仅底部 Tab、主体空白的截图，**后续复测未复现，但应在最终回归中继续关注**。
4. 服务器日志在正常登录状态下约每 15 秒轮询 `/api/v1/decisions/invitations/pending`，最后一条登录态轮询约 17:34:28；17:34:38 发起 Logout、17:34:47 返回 204，此后轮询停止。
5. 17:44:25.928 的 `GET /health` 作为新一轮冷启动网络监测的分界线；**用户明确确认在该请求之后重新打开小程序，且 Mock 窗口没有任何新请求**。因此该次隔离 Mock 环境下冷启动网络验收通过。

**证据边界：** 此结论证明当次微信开发者工具项目在对应本地 Mock 服务中没有后续登录/私人 API 请求；没有声称覆盖真机或正式环境。第一次“重启后自动登录”的口头观察与后续成功复测存在差异，最终回归仍应留意是否间歇性复现。

### 3.7 找到并安全恢复完整 Love Bank 页面

原隔离构建 `btwn-session-build-QJQtfW` 中存在若干历史备份（位于**项目根目录**，非 `src/` 下）：

| 文件（位于隔离构建根目录） | 大小 | SHA256 / 用途 |
|---|---:|---|
| `love-bank-before-hoc-2a66c3e7b11444c39d3db30b6831e528.bak` | 300 B | `7808BC48...`；Pure Probe 测试页，**非真实业务页** |
| `love-bank-before-pure-probe-acaf663dfd614d09a6337bbd5831b0fa.bak` | 10,829 B | `00849498...`；历史版本，保留 |
| `love-bank-probe-09b38f5649c648eb9c1fb18dbaf680ec.bak` | 10,772 B | `2B97F4868F7A3666AECA4C3C218A399B4EBEF4B6F7CBD89747F558C0BA6B54B9`；与独立 Worktree 业务源码完全一致 |
| 恢复前 `src/pages/love-bank/index.tsx` | 389 B | `48334985C1AA1FBA3964455A8BD613D9715465212C7D5375B3000D41427F40DF`；HOC Probe 测试页 |
| 独立 Worktree 的 `frontend/src/pages/love-bank/index.tsx` | 10,772 B | `2B97F4868F7A3666AECA4C3C218A399B4EBEF4B6F7CBD89747F558C0BA6B54B9`；**恢复来源** |

执行前校验来源/目标 SHA256，备份原 HOC Probe 页为：

`btwn-session-build-QJQtfW\love-bank-hoc-probe-before-restore-20261106.bak`

随后把**独立 Worktree 的完整 Love Bank 源码**复制到**隔离构建**的 `src/pages/love-bank/index.tsx`。用户返回：

```text
LOVE_BANK_SOURCE_RESTORED
BACKUP_VERIFIED
SHA256_MATCH
```

**没有覆盖独立 Worktree 的业务源码。**

### 3.8 清除隔离构建中的 HOC 诊断版本

隔离构建 `src/components/session-page.tsx` 曾含两处 `console.log('[BTWN_DIAG] ...')`，大小 2,024 B，SHA256：

`E765064985507DC94AEB69BA1350AA246C3973625DC137A417ADA9426758B71A`

核对发现根目录备份 `session-page.backup.19f83da07d434e96937dead4d0e04ffe.tsx` 与独立 Worktree 的标准 `session-page.tsx` **均为 1,913 B，SHA256 一致**：

`F8D68045E5BF1D7A6A19299E87E3C2EEB85C906171A413A8FAE9663694C019A4`

先备份诊断版本：

`btwn-session-build-QJQtfW\session-page.before-diag-clean-20261106.bak`

再用标准版本替换隔离构建中的组件。用户确认：

```text
HOC_DIAG_BACKUP_OK
HOC_RESTORED_AND_HASH_MATCH
```

此前担心末尾缺 `}` 已通过 `Tail 3` 输出排除，源码结构完整。

### 3.9 构建配置、备份、编译和编译产物校验

**构建前核查：**

- `package.json`：`build:weapp` = `taro build --type weapp`。
- `config/index.ts`：`sourceRoot: 'src'`，`outputRoot: 'dist'`。
- `.env.production.local`：恰好 1 条 `TARO_APP_API_BASE_URL`，经**不打印环境文件值**的比较：`API_IS_LOCAL_MOCK=True`，目标为 `http://127.0.0.1:18765`。
- PowerShell 进程覆盖：`PROCESS_ENV_OVERRIDE_PRESENT=False`。
- 此隔离构建输出 `btwn-session-build-QJQtfW\dist`，不直接覆盖现有 `btwn-hoc-fresh-2a6cc7e6\dist`。

**构建前备份：**

`C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-session-build-QJQtfW\dist.before-love-bank-build-20261106`

输出：`DIST_BACKUP_OK`、`ORIGINAL_FILES=56`、`BACKUP_FILES=56`。这证明数量一致；若未来需要字节级完整性复核可逐文件算哈希。

**构建命令**（在隔离构建根目录）：`npm.cmd run build:weapp`。

**真实结果：**

```text
Taro v4.3.0
√ Webpack
  Compiled successfully in 11.31s
BUILD_COMMAND_SUCCESS
```

**构建产物只读检查：**

```text
LOVE_BANK_JS_EXISTS=True
LOVE_BANK_JS_BYTES=7658
TOTAL_JS_FILES=15
DIAGNOSTIC_FILES=0
LOCAL_MOCK_FILES=1
```

探针搜索范围：全部编译 `.js`，关键字 `[BTWN_DIAG]`、`[BTWN_HOC_PROBE]`、`[BTWN_PURE_PROBE]`。`LOCAL_MOCK_FILES=1` 意味至少一份编译 JS 包含本地 Mock 地址；**并非完整运行时网络代理保证**。

最后检查：

```text
app.json = True
project.config.json = True
pages\love-bank\index.js = True
pages\profile\index.js = True
```

**结论：隔离构建已经编译成功，关键文件及本地 Mock 地址存在，不再含已知诊断探针。尚未在新微信项目中显示完整 Love Bank 页面。**

---

## 4. 今日最终状态矩阵

| 事项 | 状态 | 证据边界 |
|---|---|---|
| 旧 Logout A → 新 Login B → 旧 Logout A 返回 204 | **PASS** | Mock A/B 夹具自检 + 微信运行时交错与 UI 观察 |
| 旧 Login A → 本地 Logout → A 迟到 200（不再登录） | **PASS** | 新增服务层自动化第 15 项，**非微信 UI 操作** |
| 全部会话生命周期测试 | **15/15 PASS** | 独立 Worktree + 复用原有 node_modules |
| 本地退出写入 signed_out、清除 auth_session | **PASS** | 微信 DevTools Storage 截图 |
| 完全关闭、重新打开后保持退出状态 | **PASS（当日复测）** | 用户确认 + Storage + 页面显示 |
| Logout 后停止邀请轮询 | **PASS（本地 Mock）** | Logout 204 之后服务器日志无轮询 |
| 冷启动期间无登录/私人 API 请求 | **PASS（当日隔离 Mock 测试）** | 17:44:25 `/health` 分界线之后无新 Mock 请求 |
| 完整 Love Bank 源码恢复 | **DONE** | 来源/目标 SHA256 匹配，备份保留 |
| 标准 Session HOC 恢复 | **DONE** | SHA256 匹配，诊断版备份保留 |
| 新隔离 WeApp 构建 | **PASS** | Taro/Webpack 构建成功，产物检查通过 |
| **把新构建导入微信开发者工具** | **NOT DONE** | 用户在导入前结束当天工作 |
| **完整 Love Bank 业务页面运行时回归** | **NOT DONE** | 不得宣称已经通过 |
| 隐藏 Tab 私有状态卸载的完整运行时回归 | **NOT DONE** | 15 项测试有组件层覆盖，完整页面运行时待验收 |
| 最终 diff / Git 整合、提交、推送 | **NOT DONE / NOT AUTHORIZED** | 必须单独征得用户许可 |

## 5. 下一次继续工作的**第一步**（最高优先级）

**目标：导入今天新编译的完整 Love Bank 隔离项目，并开始微信运行时回归。** 这是上次对话已准备好、但用户尚未执行的动作。

1. **先只读核对本地 Mock 服务状态**：查看 `http://127.0.0.1:18765/health`，确认 `service=btwn-runtime-mock-68062` 和合适的 `logoutMode`。今天服务曾在 PID `27392` 上运行，但下次应重新核对；若没有运行，再按先查端口、确认占用者、启动的安全流程操作，不要杀掉未知 PID。若继续用 `delayed204`，主动退出结果约等待 8.5 秒。当前 Mock 仅接受虚构会话。
2. 在微信开发者工具的项目列表选择**导入新项目**，不覆盖 `btwn-hoc-direct`。建议项目名称：`btwn-lovebank-full-20261106`。
3. 导入目录（**注意是新编译的 `dist`，不是源根目录，也不是原有 HOC 项目**）：

   ```text
   C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-session-build-QJQtfW\dist
   ```

4. 使用隔离构建对应的测试 AppID 配置；若开发者工具显示与项目配置不同的 AppID，**暂停并检查，不要猜测、不要擅自更改**。历史隔离工具中曾用 `wxca363fc40d4b453f`，以本次 `project.config.json` 和用户当前 DevTools 显示为准。
5. 首先仅确认项目导入及编译是否正常、是否白屏、是否出现 `BTWN_HOC_PRIVATE_VIEW` 或 probe 日志；记录新的微信 DevTools 截图和 Console/Network 结果。
6. 在本地 Mock 下逐项验收：
   - **完整 Love Bank**：应显示真实业务 UI，而不是 HOC/Pure Probe 测试文案。
   - **登录保护**：signed out 时隐藏 Love Bank 私人信息，显示退出提示/重新登录入口；无误发私人 API。
   - **显式重新登录**：Login 200 后私有页面正确重新挂载、Love Bank API 能加载；正确区分 Mock 功能支持不足与前端报错。
   - **退出与 Tab 回归**：从 Love Bank/其他 Tab 切换后退出，私人数据立即卸载；在隐藏 Tab 中不残留旧页面状态、草稿或旧请求显示。
   - **重启复验**：保持退出标记并冷启动；关注之前偶发“自动登录”和一度主体空白现象是否复现；保留服务端日志的清晰分界线。
   - **白屏、控制台错误、401/200 迟到响应**：一旦发生先记录原始证据，不马上清 Storage、重装依赖或改正式代码。
7. 若上述通过，再核对独立 Worktree diff、9 页相关改动、恢复的业务页面、Mock 补丁与测试文件，决定是否需要补回归或分支整合。**Git commit / push / merge / deploy 都需要用户单独明确授权**。

**下次与用户互动的推荐第一句话：** “今天从新构建微信项目的导入与 Love Bank 运行时回归继续。先确认本地 18765 Mock API 当前是否可用，然后导入 `btwn-session-build-QJQtfW\dist`；不会覆盖旧项目。”

## 6. 未完成事项及风险清单

- **完整 Love Bank 尚未在新编译项目中做实际运行时验收**。代码恢复和编译通过，不能直接视为业务功能通过。
- **隐藏 Tab 私人状态/草稿在完整业务页面中的生命周期**尚需运行时验证；此前组件级测试有覆盖。
- 一次早期报告称冷启动后自动登录，但后续带 Storage 和服务器日志的受控重试通过。当前不应据此推断存在稳定复现的缺陷，也不能完全忽视；下次回归继续监控。
- 早期出现过退出后只有 Tab、主体空白；后来重启显示正常退出入口。新完整构建中须重新确认。
- Mock API `delayed204` 在本地脚本中，**不等于 GitHub 远程 docs 中的 Mock 已同步**。当日修改没有自动上传或提交。
- `frontend/tests/session-lifecycle.cjs` 的第 15 项也仅在独立 Worktree 本地存在，不代表远程仓库已有。
- `dist.before-love-bank-build-20261106` 是隔离项目原构建的恢复点；不要随手清理。
- 原项目 `E:\Code\Unity Hub\Code\CoupleJudge` 含真实开发资料，特别是 `backend/instance/couplejudge_dev.sqlite3`，不得清理、重置、覆盖。
- 不能假设跨天 `Mock` 仍在运行、相同 PID 存在或前次 PowerShell `$dir` 变量仍有效；每次重新核查。
- Node/npm 版本提示仅为通知，今天构建成功，**不需要为了回归升级 npm**。

## 7. 重要备份、回滚入口与数据保护

| 本地位置（相对路径见说明） | 内容 |
|---|---|
| Mock 脚本旁 `btwn-runtime-mock-api.cjs.before-delayed204-20261106.bak` | 新增 delayed204 前的 Mock 源码 |
| 独立 Worktree `frontend/tests/session-lifecycle.cjs.before-late-login-20261106.bak` | 新增第 15 项测试前的测试文件 |
| 独立 Worktree `frontend/tests/session-lifecycle.cjs.before-wait-fix-20261106.bak` | 修复异步等待前的 15 项测试文件 |
| 隔离构建根 `love-bank-before-hoc-...bak` | 300 B Pure Probe 历史版本 |
| 隔离构建根 `love-bank-before-pure-probe-...bak` | 10,829 B 历史页面备份 |
| 隔离构建根 `love-bank-probe-...bak` | 10,772 B，与 Worktree 业务源码一致 |
| 隔离构建根 `love-bank-hoc-probe-before-restore-20261106.bak` | 被恢复覆盖前的 389 B HOC Probe 页面 |
| 隔离构建根 `session-page.backup.19f83da07d434e96937dead4d0e04ffe.tsx` | 1,913 B 标准 Session HOC |
| 隔离构建根 `session-page.before-diag-clean-20261106.bak` | 含 `[BTWN_DIAG]` 的 HOC 版本 |
| 隔离构建根 `dist.before-love-bank-build-20261106` | 当日编译前旧产物，56 文件 |
| 原微信项目 `btwn-hoc-fresh-2a6cc7e6\dist` | 今天未覆盖的旧运行时测试项目 |

**原则：** 不执行 `git reset --hard`、`git clean`、不未经核对覆盖原 Worktree、不删除备份、不重写真实数据库；不打印真实 Token / Authorization；遇到未知端口占用先调查，不杀不明进程。下一次调试时尽可能**每次只给用户一条短小可靠的 PowerShell 命令**，再根据实际输出推进。

## 8. 交接摘要（可粘贴至工作日志）

2026-11-06 revA：继续 Step 6.80.62。审查 logout/wechat-login/auth-session/profile/session-page 会话控制；本地 Mock 增加 8.5 秒 `delayed204` 模式并备份，Token A/B 自检 PASS；微信开发者工具中旧 Logout 204 迟到、新 Login 200 先成功的交错运行时测试通过；前端会话测试新增“旧 Login 在退出后迟到仍保持退出”，修复测试等待时序后 **15/15 PASS**；主动退出 Storage 清理、完全重启保持退出、退出页面与服务器端冷启动无私人 API 请求的复测通过。找到隔离构建历史备份，将完整 Love Bank（10,772 B）及标准 Session HOC（1,913 B）以 SHA256 验证恢复，保留旧版备份；将旧 `dist` 56 个文件备份后 Taro v4.3.0 构建成功，产物包含 Love Bank JS、无 BTWN 诊断标记、本地 Mock 地址存在、关键 JSON/JS 文件完整。**尚未在微信开发者工具中导入本次新构建，完整 Love Bank 实际业务回归与隐藏 Tab 状态回归未完成。** 下次从确认 Mock 健康状态并导入 `btwn-session-build-QJQtfW\dist` 开始。没有 Git 提交、推送、合并、部署或真实数据库操作。

---

**End of Handover — 2026-11-06 revA**
