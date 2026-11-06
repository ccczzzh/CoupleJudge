# BTWN / CoupleJudge Step 6.80.62 — 11 月 2 日收尾交接

日期：2026-11-02 8:24，Europe/London。用户要求今天到此停止。

**这是最新状态摘要。Step 6.80.62 尚未整体验收；不要重复已完成项。** 本文件优先于旧交接中“下一步”及“服务仍运行”的阶段性描述；旧文件保留作为过程记录。

## 1. 当前停止点

- 当前仍使用现有微信项目 `btwn-hoc-direct`；用户最后截图显示个人页处于退出态。
- 今天新增验证了重开项目的退出状态保持、普通编译后的 Network 观察、本地认证会话键清除，以及旧邀请请求迟到返回 401 / 非空 200 的两条竞态。
- **下一项是“旧退出请求尚未返回时重新登录，旧退出结果是否干扰新会话”。尚未准备专用延迟退出成功模式，也未执行此运行时测试。**
- 本次 mock 会话 45376 已用 Ctrl+C 停止；本机权限环境检查 18765 端口监听数为 0。旧 401 模式服务会话 43235 已在切换模式前停止。不要再把旧文档中的“服务仍运行”当现状。
- 未修改应用源码、未恢复 probe、未重建 Taro dist、未清缓存、未新建微信项目。今天改动仅独立 mock 脚本、交接文档及本地证据归档。

## 2. 今天已完成什么

| 验收项 | 结果及证据边界 |
| --- | --- |
| 完整关闭项目后再打开 | 用户明确报告仍保持退出；按用户实测反馈记状态保持通过。未取得覆盖该次重开全过程的网络记录，不能同时宣称无自动请求。 |
| 普通编译启动后的请求观察 | 按“Network 开启 Preserve log → 普通编译 → 等待 15 秒”指导返回截图。Console 有 HOC module loaded、launched、wrapper true、SignedOut render；页面保持退出；Network 开启录制、All、筛选为空、列表无请求。本次观察通过；静态截图不精确计时，也不代替项目重开全过程取证。 |
| 本地会话只读检查 | Console 返回 `{signedOut: true, authSessionPresent: false}`。退出标记为 true，认证会话键不存在；通过。没有修改存储或输出 token；不代表所有草稿、业务缓存都已清除。 |
| 旧邀请请求迟到返回 401 | 邀请请求先发出，logout204 后约20秒旧请求才返回401；页面保持退出，日志此后未见自动登录/业务请求。本次竞态观察通过。 |
| 旧邀请请求迟到返回非空 200 | 邀请请求先发出，logout204 后约24秒旧请求返回一条虚构邀请；Network 显示200、30.01秒，页面仍退出，截图未见邀请弹窗，日志此后未见自动登录/业务请求。本次竞态观察通过，不泛化为所有业务数据保护。 |

### 401 手测的日志时间（UTC，与当天伦敦一致）

```text
08:09:33.232 login 200
08:09:33.242 pending-delay-start，id3，延迟30000ms
08:09:38.199 couples/me 200
08:09:43.039 logout 204
08:10:03.244 原id3 pending 401
```

### 非空 200 手测的日志时间

```text
08:13:18.998 login 200，id5
08:13:19.005 pending-delay-start，id6，延迟30000ms
08:13:21.106 couples/me 200，id7
08:13:25.000 logout 204，id8
08:13:49.008 原id6 pending 200
```

在这次用户手测之前，另有独立夹具自检：08:12:28 登录/邀请请求/退出，08:12:58 返回非空200，耗时约30.1秒。这不是微信用户测试，不可混为同一条流程。Console/Network 保留了上一轮401与本轮200；累计红色401不是本轮200测试失败。

今天读过隔离源码中的 api-client.ts、app.ts、profile/index.tsx、decision-api.ts：请求返回后有会话版本检查，邀请监听器有 epoch/退出态检查。源码检查用于设计场景，不独立等同运行时通过。profile 关系加载期间会禁用退出按钮，所以本次延迟后台邀请接口，而非 couples/me。

## 3. 前一天已通过的内容：无需重做

- 现有 dist 实际加载 HOC probe；爱情银行非退出分支显示 `BTWN_HOC_PRIVATE_VIEW`，退出分支显示退出提示。
- mock 显式登录及个人页加载。
- 实际退出204，退出后四Tab均显示退出态，无白屏。
- 普通编译后保持退出及当次无新增请求观察。
- 登录连接拒绝时保留退出态并提示失败。
- 退出连接拒绝、退出500、退出约10秒超时：本机退出并显示服务器撤销未确认提示。
- 退出401：本机退出，显示当前凭证已清除。之后恢复个人页由用户手动重新登录触发，已明确确认。

原始 `simulator launch failed` 在同一项目普通编译后恢复，根因仍未定，不能说已修复源码或已证明缓存故障。历史14组隔离测试通过属于旧记录，今天没有重跑。

## 4. 独立 mock 的现状

脚本：`C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-runtime-mock-api.cjs`。

只使用 Node 内置模块，只监听 `127.0.0.1:18765`，虚构用户/关系和内存会话，无数据库或出站真实 API。微信 code 被丢弃；不记录请求体、token 或凭证。服务重启会清空内存会话。

参数：

| 参数 | 含义 |
| --- | --- |
| `--logout-mode=204\|401\|500\|timeout` | 默认204；401撤销当前mock token后返回401；500保留token；timeout延迟15秒，客户端logout约10秒超时，保留token。 |
| `--pending-delay-ms=0..45000` | 今天新增，默认0。大于0时，对已通过身份检查的待处理邀请GET延迟响应；记录开始、响应或断开。 |
| `--pending-status=200\|401` | 今天新增，默认401，仅在邀请延迟启用时使用。200返回一条非空虚构邀请；401返回注入错误。 |

200邀请标题 `BTWN_LATE_RESPONSE_TEST_ONLY`，created_by 为 mock 伴侣，invitation_status 为 pending；其余字段按当前消费类型提供。保护失效时可能触发“新的抉择邀请”弹窗，因此比空列表更有观察价值。不是完整业务后端；邀请回应等接口未实现。

`/health` 应返回 service=`btwn-runtime-mock-68062`、mock=true、host/port、logoutMode、pendingDelayMs、pendingStatus。语法检查及上述200夹具顺序自检完成；401/200用户运行时结果见前文。

最后运行命令（**已停止，不是下一项应直接复用的模式**）：

```powershell
node .\btwn-runtime-mock-api.cjs --logout-mode=204 --pending-delay-ms=30000 --pending-status=200
```

历史PID25088、会话45376仅用于理解记录，不能未来直接据此杀进程。下次先核对端口和服务标识；不要结束不明进程。旧 stdout/stderr 文件可能是早期失败启动产物，不是完整手测日志。已验证的请求时间记录在聊天工具输出及交接中。

## 5. 必须保留的现场

工作目录：`C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试`。

微信现有项目路径：

```text
C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\btwn-hoc-fresh-2a6cc7e6\dist
```

工具 Stable 2.02.2608080，基础库3.17.6；项目根 `./`，compileType=miniprogram；AppID wxca363fc40d4b453f，不是 touristappid。此前核对 private config 无根覆盖。产物指向本地18765。

第一隔离目录 `btwn-session-build-QJQtfW`：love-bank/index.tsx 仍是 HOC probe，session-page.tsx 仍带诊断日志。保留备份：

```text
love-bank-before-hoc-2a66c3e7b11444c39d3db30b6831e528.bak
love-bank-before-pure-probe-acaf663dfd614d09a6337bbd5831b0fa.bak
love-bank-probe-09b38f5649c648eb9c1fb18dbaf680ec.bak
session-page.backup.19f83da07d434e96937dead4d0e04ffe.tsx
```

真实 Worktree：`E:\Code\Unity Hub\Code\CoupleJudge_BTWN_68061`。此前git状态读取Permission denied，今天未核验当前状态；保留全部未提交前端改动和未跟踪邀请码测试。禁止通过旧SHA推定当前状态。

## 6. 证据文件

目录：`C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\BTWN_68062_Evidence_2026-11-01`。沿用旧目录名，现在包含22张归档截图：01–15为前一天，16–22为今天。

- 16-recompile-signedout-console.png
- 17-recompile-signedout-network.png
- 18-signedout-storage-check.png
- 19-late-401-stays-signedout.png
- 20-late-200-signedout-console.png
- 21-late-200-signedout-network.png
- 22-late-responses-network-overview.png（用户最后补充的完整列表）

存储截图18是两轮竞态前的检查；19等截图中保留的旧布尔输出，不当作竞态后重新读取存储的证据。图片只保存本地，未上传GitHub。

## 7. 下一步怎么做

### 首项：旧退出响应与新登录交错

先由助手准备并自检，再给用户操作步骤，不让用户在错误mock模式下盲测。

1. 只读核对 logoutCurrentSession 与个人页退出结果弹窗的版本保护。现有logout请求超时约10秒。
2. 在独立mock增加可控的延迟退出成功响应，例如在客户端超时之前返回204，保留足够的重新登录操作窗口；请求捕获的旧token与新登录token必须独立，不能误删新会话。此模式尚未实现。
3. 邀请接口恢复正常空列表，不沿用30秒延迟邀请，避免混入无关弹窗。先用独立虚构会话验证“旧logout等待→新login成功→旧logout完成→新token仍有效”。
4. 健康检查确认后，让用户登录、点击退出并确认；页面出现本机退出态时立即显式重新登录，争取旧退出响应返回前完成。助手用日志确认真实先后顺序；未形成交错就不能记通过。
5. 预期旧响应到达后仍保持新登录态，不弹旧退出结果框、不清除新凭证。同时收集页面、Network及不泄露token的状态证据。

这是下一项，不是今天已完成内容；暂停期间不启动或修改夹具。

### 后续仍未完成

- 迟到登录响应与退出交错；需设计合法可控触发方式，不能手工写存储伪装真实流程。
- 有状态草稿、私人数据清理及隐藏Tab立即卸载。四Tab退出提示、一个auth键消失、空列表和无状态probe均不足以证明全部清理。
- 完整关闭重开启动时段的“无自动请求”仍缺覆盖记录；已有状态保持与普通编译Network证据，不要重复混淆两者。
- 前后台生命周期、真机；当前工具入口未确认。不要继续猜“终止”“切换编辑模式”或“事件模拟”：后者只有内存警告/插件更新；这些都不是已验证的前后台操作。
- 完整爱情银行业务页仍未验收。恢复probe、移除日志、更新产物前说明具体方案并取得用户同意，核对备份，复用现有隔离目录；不能覆盖真实Worktree未提交内容。
- 最后做必要回归和真实diff审阅，才能判断Step6.80.62整体是否完成。

## 8. 授权与沟通要求

不动main、真实SQLite、MySQL、Alembic、真实API；不reset/clean、不删未跟踪测试、不自动提交/推送/合并/部署。独立本地mock的调整、启动/停止已获授权；应用源码改变、probe恢复仍需用户同意。真机/生产联调不自动扩展。

用户要求每项完成后说明“结果、证据边界、下一步具体操作”。不要让用户反复问下一步，也不要重复已完成测试来代替进展。今天明确暂停，交付本文件后停止。

## 9. 下次开场可直接粘贴

> 继续 BTWN/CoupleJudge Step 6.80.62。先读 `CoupleJudge_BTWN_DEV_HANDOVER_2026-11-02_SESSION_END.md`，必要时参考 11-02 RUNTIME_PAUSED、11-01_16-33 RUNTIME_PROGRESS 和10-31 CODEX_LATEST。今天已确认重开项目保持退出、普通编译后Network无请求观察、退出标记true/auth键不存在，以及旧邀请响应在logout204之后迟到返回401和非空200时页面仍退出、无自动登录的竞态。不是完整验收。mock已停止，18765无监听。下一项先准备“延迟旧logout成功响应期间显式新登录”的独立mock场景，核对新会话不受旧结果影响；不要复用延迟邀请模式直接测试。保留HOC probe、诊断日志和备份、所有真实Worktree未提交内容。改应用源码或恢复probe前须同意，不动main/数据库/真实API，不自动提交部署；每项结束给我下一步。
