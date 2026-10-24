# 之间 · BTWN — TODOLIST

> **收工：2026-10-23（英国时间）**｜最后验收：**Step 6.80.27**｜下次任务：**Step 6.80.28 — 消除 A/B 身份误解、优化方案展示**。  
> **最近全量后端回归：192/192 OK，47.969s**（2026-10-23）；之后修改为纯前端 UI/图片，未声明重新跑后端全套。  
> `[x]` 已在限定场景验收；`[~]` 部分完成/仍需扩充；`[ ]` 待做；`[!]` 发布前阻断。所有 GitHub 同步项以真实 `git status`/Commit/Push 为准。

## 0. 今天完成的里程碑（不要重复开发）

- [x] **品牌确定：中文「之间」、英文「BTWN」，口号「让理解比输赢更重要」**；首页两行左对齐，字体恢复原有 UI 字体，保留双色心形 Logo、浅蓝/柔粉；小程序顶部标题「之间」本地实际显示成功。
- [x] **Step 6.80.19**：`safety_support` 独立页面、安全支持内容、移除普通结果按钮；威胁/限制外出测试页面截图通过。
- [x] **Step 6.80.20**：应用全局待处理决策邀请弹窗；B 在其他页面收到邀请、接受直接进入方案填写、拒绝二次确认。轮询仅在小程序**前台运行**，不是系统推送。
- [x] **Step 6.80.21**：服务端 `decision_outcomes.py` 保护安全案例，不依赖前端按钮；新增 6 项安全测试通过，后来完整 **184/184** 通过。
- [x] **Step 6.80.22**：`my-proposal/index.tsx` 新增可选结构化条件：预算、时间、估计费用/时长、币种、七种标签；支持两用户各自独立保存。
- [x] **Step 6.80.22.1**：结构化条件仍采用随机推荐，冲突转为提醒；保留关键词权重和安全优先级；新增 8 项测试通过，修正 2 个旧 V2 测试预期，完整 **192/192 OK**。
- [x] **Step 6.80.22.1 真机**：两个不完全满足条件的方案仍抽到 B，Android/iPhone 两端读取 B 一致；规则版本 `rules-v2.1-random`。
- [x] **Step 6.80.23**：普通推荐页不再显示「为什么这样建议？」技术细节、概率和规则版本；保留简短提醒；安全页面另行回归截图通过。
- [x] **Step 6.80.24**：Android 高级条件字号、卡片、标签和间距优化；真机截图验收通过。
- [x] **Step 6.80.25**：快速填写默认优先展示方案与理由，高级条件可手动展开收起；Android 截图及操作反馈通过。
- [x] **Step 6.80.26**：纯快速模式不填任何高级条件仍可生成随机推荐；A、B 两手机都读取相同方案 A。
- [x] **Step 6.80.27**：只读 SQLite 核对测试案例：创建者是绑定的 Partner B；`option_a/option_b` 对应正确；推荐中的 A 文本与数据库完全一致，**没有映射错误**。
- [x] **微信包体修复**：真机上传 `80051`（2056KB 超 2MB）→ 压缩 `frontend/src/assets/couplejudge-logo.png` 335.2KB→28.8KB，用户确认真机可调试且 Logo 清晰。原始文件保留本地备份，**不要误提交备份**。

## 1. 下次唯一先做：Step 6.80.28（P0 用户正确理解）

- [ ] 检查**本地最新版** `frontend/src/pages/decision-recommendation/index.tsx`、`frontend/src/pages/decisions/index.tsx` 与实际两个手机界面；GitHub 远程 `main` 可能滞后，不直接覆盖新本地代码。
- [ ] 把推荐页核心标题从「这次，我们试试方案 A/B」优化为突出**具体方案文字**，A/B 仅作次要标识或在需要时隐藏；不要修改保存在服务端的结果、概率或 `strategy`。
- [ ] 对当前登录人提供清晰的「我提出的方案」「另一半提出的方案」关系；使用已认证账号和 `couple.partner_a_id`、`partner_b_id` 做只读身份映射，不能由 `created_by` 推断 A 一定是发起者。
- [ ] 对长方案、内容为空、旧历史版和两端账号视角分别验收；避免在正文出现“胜者”“服从”“输赢”等暗示。
- [ ] 保持已通过的普通随机/安全提示/最终决定导航不变；只调整前端最小范围，复测编译和两端显示。
- [ ] 验收后才写 Step 6.80.28 完成，不要重新创建已完成的决策或修改测试数据。

## 2. P0 — 功能与隐私安全（下一轮必做）

### 服务端安全、鉴权
- [ ] **HTTP 级 409 安全绕过测试**：构造隔离 DB 和已登录案例，直接 `POST /outcome`（跳过安全 UI），确认 409、结果未写入、不计入爱情银行。已有服务层 6 项单测不等于 HTTP 集成验收。
- [ ] 检查既有 `completed`、`awaiting_outcome`、修订及安全案例的服务端状态一致性；用户在安全案例中不能依靠修改前端发请求绕过。
- [ ] 验证 `/auth/logout` 后旧 access token 返回 **401**，新会话可登录；与自动重登的正常行为区分。
- [ ] 对 IDOR、跨情侣访问、过期/拒绝邀请、匿名调用、两账号同时操作、反馈仅本人可读补充测试。
- [ ] 负载/限流：全局邀请轮询前台约 15 秒一次，在后台停止；多窗口、断网、认证失效、重复弹窗情况下是否指数退避/去重；评估服务端流量。

### 决策状态、并发与异常
- [ ] 两手机同时点击生成建议，只允许服务端持久化一次，不出现两个不同随机结果；POST/PATCH 网络中断后用 GET 核实，**不盲目重试写入**。
- [ ] 双方各自提交、版本修订/异议/确认、并发点击、页面退出、刷新和弱网恢复回归。
- [ ] 历史推荐不允许重新抽签，旧规则版本要被原样回放；规则升级不可悄然覆盖用户历史选择。
- [ ] `status=completed` 仅代表结果被上报，不等同 `mutually_confirmed=true`。爱情银行只能统计后者。

### 高级条件
- [ ] 一方保存条件后，另一方尚未保存时给清晰提示；目前后端要求双方都有记录，不能作为一般快速模式重试。
- [ ] **高级条件退出/撤销**：确认产品与数据模型能否允许删除当前本人条件行；没有后端删除能力前，不做虚假的“取消条件模式”。
- [ ] 校验金额主单位→最小单位转换、非法负数、空值、缺少预计费用、不同币种、时长上限与长文案；补足真实两个账号的异常路径。
- [ ] 普通决策与结构化随机都不得从爱情银行/过去的支持次数计算“应当谁让步”。

## 3. P1 — 前端体验与品牌

- [x] 首页「之间/BTWN」、原版字体、中文英文左对齐，双色爱心图保留；优化后真机清晰。
- [x] 快速方案填写默认简洁；高级条件紧凑、可展开。
- [x] 推荐结果隐藏技术计算明细，显示简短条件提示。
- [ ] **全局品牌文案清查**：`frontend/package.json`、`frontend/project.config.json`、`README.en.md`、旧页面的「更连接 / CoupleJudge」标题与描述；只更新用户可见文本，不重命名路径、AppID、数据库或 API。
- [ ] 首页/推荐/决策详情一并优化 A/B 身份的说明，保持“我 / 另一半”的词语统一。
- [ ] 预算提醒更具体（例「预计费用比预算多 £5」）但不能曝光私密评价，不在用户 UI 展示算法分值。
- [ ] 带键盘的 Android/iPhone 页面、输入法、长文本、滚动定位、离线、误触、loading 状态、已保存表单回显、空列表状态及未保存离开提醒。
- [ ] 用户端取消当前会话、后续重新登录的解释文案；不可把「退出」宣传成永久注销。
- [ ] 确认正式版应用包体不超过微信限制，检查 `dist/prebundle`、`.map` 和非必要调试资源；Logo 目前为 28.8 KB。
- [ ] `README.en.md` 英文版同步最新中文品牌和 6.80.27 状态（本文未自动改英文版）。
- [ ] 是否需要真正后台提醒：先研究微信订阅消息合规与授权；现有全局弹窗仅前台有效。

## 4. P0 — 正式发布阻断（不能声称已上线）

- [!] 生产 HTTPS、合法 request 域名、稳定服务/日志/监控/错误恢复/限流；局域网 HTTP `192.168.1.126:8000` 不能对公众使用。
- [!] 生产数据库选择（考虑 PostgreSQL）、迁移兼容、自动备份、恢复演练；现有 SQLite 是开发数据。
- [!] 账号注销、情侣解绑、数据导出与删除、数据保留期限、隐私政策和微信隐私合规；现在相关页面主要是说明文案。
- [!] 敏感请求/Token/AppSecret/私人文字的脱敏与密钥管理，访问控制、安全与威胁模型。
- [!] 完整双手机 E2E（普通、高级、安全、并发、弱网、取消、反馈、确认/异议、历史重放），正式审核与提审材料。
- [ ] 依赖安全检查、WeChat 开发者工具警告归因、异常包体/跨平台审查。

## 5. P2 — 暂不纳入当前核心版本

- [ ] 公开评理、多人社区、复杂外部 LLM 分析、商家/天气推荐、复杂商业化、拟人裁判等。
- [ ] 不建立以关系健康度/让步次数评判谁“更好”的惩罚性排行榜。

## 6. 环境恢复 / 测试命令

```powershell
# 项目根目录
cd "E:\Code\Unity Hub\Code\CoupleJudge"
# 启动前确认 8000 端口无本项目重复进程
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
  Select-Object LocalAddress, LocalPort, OwningProcess
# 后端：新终端
& ".\backend\start-dev.ps1"
# 前端：另一个终端
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

```powershell
# 全部后端测试：项目根目录
cd "E:\Code\Unity Hub\Code\CoupleJudge"
$env:PYTHONPATH = (Resolve-Path ".\backend").Path
& ".\.venv\Scripts\python.exe" -m unittest discover -s ".\backend\tests" -p "test_*.py" -v
```

数据库：`backend/instance/couplejudge_dev.sqlite3`；不要删除。前端本地接口：`frontend/.env.development` 指向运行时 Windows LAN IP（上次 `192.168.1.126`，以实际 IPv4 为准）。敏感配置文件不提交。

## 7. GitHub 待办与提交防错

- [ ] 将本包 `README.md` → 根目录、`TODOLIST.md` → 根目录、`docs/CoupleJudge_DEV_HANDOFF.md` → `docs/`，做好原文件备份。
- [ ] 先运行 `git status`、核对真正本地已验收的 **前端/后端最新源码**；远程 GitHub `main` 的旧文档/源码不代表本地最新版本。
- [ ] 不误提交 `backend/.env`、`frontend/.env.development`、数据库/备份、密钥、真实情侣私密记录、`.venv`、图片原始备份、构建产物、`*.log`。
- [ ] 若选择上传本次源码，确认 `backend/app/services/decision_outcomes.py`、`backend/app/services/decision_recommendations_v2.py`、`frontend/src/app.ts`、`frontend/src/pages/my-proposal/index.tsx`、`frontend/src/pages/decision-recommendation/index.tsx`、`frontend/src/pages/index/index.tsx`、Logo 及相应测试为本地最新成功版本。
- [ ] 根据 `GITHUB_UPDATE_SUMMARY_2026-10-23.md` 撰写 Commit 标题/描述；GitHub Desktop **Commit** 后仍需 **Push origin**。
- [ ] 远程 `main` 成功更新后再标记“已同步 GitHub”；此文件生成不意味着已经推送。

## 8. 下次聊天直接粘贴

> 继续开发私有 GitHub `ccczzzh/CoupleJudge`，本地路径 `E:\Code\Unity Hub\Code\CoupleJudge`。新品牌为「之间 · BTWN」，旧仓库名不改。最近收工 **2026-10-23，Step 6.80.27 已验收**；安全场景安全 UI+后端拦截、全局邀请弹窗、快速/结构化推荐、随机条件提醒、结果 UI 简化、Logo 28.8KB/微信真机包体修复、双手机推荐一致及 SQLite 只读 A/B 对照已完成；最新 **192/192 后端单测通过**。下次优先 **Step 6.80.28：前端用“我的方案/对方方案”消除 A/B 身份误解、推荐突出方案正文**，不要误以为发起人固定是 A。先读 README、TODOLIST、docs/CoupleJudge_DEV_HANDOFF.md，检查本地最新源码，不直接用远程旧源码覆盖已验收版本。每次只做一个小步骤，修改时给完整源文件和唯一覆盖路径；不要重置数据库、重复迁移、重复抽签，也不要默认已 Push GitHub。
