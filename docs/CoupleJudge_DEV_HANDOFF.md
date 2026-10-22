# CoupleJudge「更连接」— 最新开发交接与下一次工作指南

> **更新时间：2026-10-22，英国时间，今晚收工快照**  
> **当前最后完成的里程碑：Step 6.80.18（「我的」页面）**  
> **下次唯一优先开发任务：Step 6.80.19（安全场景推荐前端分流）**  
> **GitHub 私有仓库：`ccczzzh/CoupleJudge`**  
> **此文件本地应放置：`docs/CoupleJudge_DEV_HANDOFF.md`**  
> **更新范围声明：** 已读取远程仓库既有 README、旧 TODOLIST、旧交接及核心源文件；本地最新两处前端文件以用户已经覆盖、编译并点击验收的版本为准。**文档创建和本地测试不代表 GitHub 已 Commit/Push。**

---

## 0. 给下一次协作助手的首要指令

1. **首先读本文件、根目录 `README.md` 和 `TODOLIST.md`；以日期 2026-10-22 / Step 6.80.18 为新基线。** 此前 2026-10-14 的 Step 22.9.3「注册小程序」、2026-10-16 的 Step 6.71 或 2026-10-17 的 Step 6.78.1 均已过期，不要倒退。
2. 用户使用 **Windows + Notepad++ + PowerShell/CMD + 微信开发者工具**，希望**每次只处理一个小步骤**。需要修改文件时，尽量提供**完整可下载文件**及它应该覆盖的**唯一绝对路径**；用户会自己操作文件覆盖。
3. **不要重复测试和写入**已经完成的两个真实历史案例，不要重新建情侣关系、重复生成随机结果或重做历史 Alembic 迁移。需要回归时先解释范围和数据风险。
4. 正常决策必须坚持产品理念：帮助情侣独立表达、共同理解，不评判输赢。`decision.status = "completed"` 不代表双方都同意；只有 `mutually_confirmed = true` 可计入双方共同认可。
5. **明天先看真实代码再改：** 推荐页 `frontend/src/pages/decision-recommendation/index.tsx`、前端推荐 API/schema、后端安全策略字段；不猜返回结构，不贸然改成功流程。
6. GitHub 私有仓库 `main` 可能落后本机 E 盘。不要把远程旧文档标作最新，也不能在没有 Push 成功证据时称“GitHub 已更新”。
7. 不要在聊天、截图、提交、文档里泄露微信 AppSecret、数据库地址中的秘密、Bearer 令牌、真实 OpenID、SQLite、真实私密讨论。仓库是 private 也应遵守。

---

## 1. 项目是什么

**名称：** 更连接 · CoupleJudge。核心口号：**每一次选择，都让我们更靠近。**

**定位：** 面向情侣日常、低风险的分歧。各自微信账号提交自己的方案与理由，系统提供可解释建议，双方自行选择并独立确认。爱情银行只收藏双方共同认可的决策，不创建“谁赢了”或“谁欠谁”的长期排行榜。

**核心状态约束：**

- Partner A / Partner B 仅是角色，并非性别、优势一方或发起方的永久身份。
- A/B 自己写自己的方案、理由、同意与私人反馈；客户端不能用任意 `user_id` 代人操作。
- 决策邀请必须得到目标对象的处理，且与配对情侣邀请码是不同机制。
- 一方上报最终结果以后，该方可自动确认，但**另一方仍必须独立认可**。
- 有异议时，记录新版本并重新收集认可；旧版本要保留可追溯。
- `mutually_confirmed = true` 才可计入爱情银行。
- 推荐是讨论辅助，不是裁决；对威胁、胁迫或暴力的情形必须优先安全分流。

---

## 2. 技术和本地路径

| 项目 | 现有技术或配置 |
| --- | --- |
| 根目录 | `E:\Code\Unity Hub\Code\CoupleJudge` |
| 小程序前端 | `frontend`，Taro 4、React、TypeScript、SCSS |
| 编译目标 | 微信小程序，`frontend/dist`（自动构建，不要直接编辑） |
| 后端 | Python FastAPI、SQLAlchemy、Pydantic |
| 本地数据库 | SQLite，在 `backend/instance/` 下，不要删、不要上传 |
| Python 虚拟环境 | 仓库根目录 `.venv/` |
| 微信身份 | `Taro.login()` → 后端 code 兑换 → 应用会话令牌 |
| 后端启动脚本 | `backend/start-dev.ps1`（会加载 `backend/.env`） |
| 前端 API 配置 | `frontend/.env.development`，本地环境变量文件，不提交 |
| 两部测试真机 | 一加 OnePlus Android + iPhone，分别使用两个微信账号 |
| 代码托管 | 私有 GitHub `ccczzzh/CoupleJudge` |

### 2.1 绝对路径 — 最近改动

```text
E:\Code\Unity Hub\Code\CoupleJudge\
├── README.md                               # 今晚更新
├── TODOLIST.md                             # 今晚更新
├── docs\CoupleJudge_DEV_HANDOFF.md          # 今晚更新（本文件）
├── frontend\src\pages\index\index.tsx     # Step 6.80.17：首页两个快捷入口
├── frontend\src\pages\profile\index.tsx   # Step 6.80.18：我的页面
├── frontend\src\pages\decision-recommendation\index.tsx # 下次首要检查
├── frontend\src\services\auth-session.ts   # 会话存取
├── frontend\src\services\api-client.ts     # 统一 API 请求与自动登录恢复
├── frontend\src\services\couple-api.ts     # 情侣关系和邀请 API
├── frontend\src\app.config.ts              # 四个 Tab，勿随意改
├── backend\app\api\auth.py                 # POST /auth/logout 服务端撤销
├── backend\app\services\decision_recommendations.py # 安全/策略分流
└── backend\start-dev.ps1                    # 原有正确启动入口
```

**历史重大误操作：** 曾经误把 `backend/app/models/decision.py` 作为 API 路由文件覆盖过。以后一定区分 ORM 的 `models/decision.py` 与路由 `api/decisions.py`，修改任何文件前核对完整路径。

---

## 3. 下次怎样安全地恢复开发环境

### 3.1 清理检查：8000 端口

所有开发终端正常关闭后，打开新的 PowerShell：

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
  Select-Object LocalAddress, LocalPort, OwningProcess
```

若已存在监听，先确定进程是什么（可用 `Get-CimInstance Win32_Process` 查 PID 的 `CommandLine`），不要直接叠加第二个服务器、不要无差别杀进程。

**本次曾发生的故障：** 127.0.0.1 和 0.0.0.0 的两个 Uvicorn 实例同时监听 8000；一个未加载 DB 配置，导致模拟器 `GET /api/v1/couples/me` 返回 503。关闭终端并重新启动唯一正确脚本后，服务恢复。

### 3.2 后端终端（A）

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

正常标志：微信与数据库配置已加载、`Uvicorn running on http://0.0.0.0:8000`、`Application startup complete.`。2026-10-22 截图有**已认证** `GET /api/v1/couples/me` → **200 OK**。

**不要**改用那条缺少 `.env` 加载的临时 `python -m uvicorn ... --host 127.0.0.1` 命令，否则 503 有可能重现。

### 3.3 前端终端（B）

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

正常标志：`Webpack Compiled successfully`、`Watching...`。

### 3.4 微信开发者工具

打开已有 `frontend` 项目，使用 `dist/` 作为小程序根目录。在电脑启动 FastAPI/Taro 后点击「编译」，再通过「预览」在已添加的 Android/iPhone 测试账号中使用。

**本次前端 API 配置：**

```dotenv
TARO_APP_API_BASE_URL=http://192.168.1.126:8000
```

文件位置为 `frontend/.env.development`。此 IP 是 **2026-10-22 的 Windows 局域网地址**，下次局域网可能变化。若变更这个变量，需停止/重启 Taro 才能保证编译吃到新变量。`127.0.0.1` 指手机本机，无法让手机访问 Windows API。

**安全注意：** 明文 HTTP 和私人局域网地址仅用于开发；不能直接对公网开放，正式版需要 HTTPS 和微信 request 合法域名。

### 3.5 正常关闭

两个进程分别在对应 PowerShell/CMD 中按 `Ctrl+C`；Windows 关闭终端后仍可能有残留子进程，下次优先检查 8000 端口。**关闭进程不会抹除 SQLite，但删除数据库文件会。**

---

## 4. 以前已经完成的功能与证据

### 4.1 微信与双用户端到端

- 两个微信真实账号（OnePlus Android + iPhone）完成真实登录、配对邀请码、情侣连接。
- 后端验证当前微信账号/情侣关系的访问权限；已验证基本成功场景，仍需正式 IDOR 安全回归。
- 单次共同决策邀请，另一方回应，双方独立提交方案和理由。
- 基础 `rules-v1` 建议和新 `keyword-random-v0.1` 建议读取、结果上报、双方确认、异议与版本修订均已有成功案例。
- 部分更复杂结构化预算/时间条件已有后端能力，但前端完整 E2E **没有**验收；不可标记全部完成。

### 4.2 真实案例 A：「看定音」

- 2026-10-17 以前阶段已完成真实双手机的结果上报、异议与版本修订。
- 版本 V1 → V2，最终双方 **2/2** 认可。
- 爱情银行应计入一次。
- 私人反馈曾验证 iPhone **5/5**、Android **3/5**，双方的个人反馈互不覆盖。

### 4.3 真实案例 B：「关键词测试：周末吃哪家餐厅」

- A 权重 **11.80**、抽中概率 **52.44%**；B 权重 **10.70**、概率 **47.56%**。
- 服务端抽中 B，两部手机读取相同、已经保存的结果，未各自重新抽取。
- 采用 B，双方认可 **2/2**，进入爱情银行。

### 4.4 2026-10-22 Step 6.80.16：iPhone 爱情银行

用户提供两张 iPhone 页面截图，明确验收四项：

| 项目 | iPhone 实际 |
| --- | ---: |
| 累计共同选择 | **2 次** |
| 采用 A 方案 | **0 次** |
| 采用 B 方案 | **2 次** |
| 历史记录 | **2 条** |

历史条目显示：「关键词测试：周末吃哪家餐厅」，共同采用方案 B（结果版本 1）；「看定音」，共同采用方案 B（结果版本 2）。与此前 Android 端的数量相符。

**结论：Step 6.80.16 通过；不需要再次新增案例或重复确认。**

---

## 5. 2026-10-22 当天新增的两处前端功能

### 5.1 Step 6.80.17：首页快捷入口（已验证）

**文件：** `frontend/src/pages/index/index.tsx`

此前 GitHub 版本中，「爱情银行」与「决策记录」卡片仍指向 `comingSoon()`。本地新版将：

- 「爱情银行」卡片 → `Taro.switchTab({url: '/pages/love-bank/index'})`；
- 「决策记录」卡片 → 已有 `openDecisions()`（决策 Tab）；
- 移除无用的 `comingSoon`，保留首页情侣状态查询与其他视觉布局。

**结果：** 用户确认「按钮正常」，两个真实点击跳转均通过；不涉及后端改动。

### 5.2 Step 6.80.18：「我的」页面（已验证）

**文件：** `frontend/src/pages/profile/index.tsx`

原始文件仅有「我的」和「这里将显示个人资料与情侣绑定状态。」的占位内容。替换为包括以下内容的真实页面：

- 顶部「我的」品牌/简介。
- 当前登录的微信应用会话状态、缩略显示账号标识（不直接暴露完整访问令牌）。
- 通过 `getMyCouple()` 查真实情侣关系；连接状态正确，未绑定可进入已有 `couple-link` 页面。
- 「查看爱情银行」→ 真实爱情银行 Tab；「我的共同决策」→ 决策 Tab。
- 「隐私与数据说明」：说明双人私密内容的设计边界、尚未提供解绑/删除/导出；**只有说明，没有新实现数据删除 API**。
- 「关于更连接」与当前开发预览说明。
- 「退出当前登录」：调用后端 `POST /api/v1/auth/logout`，撤销当前应用会话的交互，后续需要鉴权时会自动微信重登。

**实际 UI 验收：**

1. 微信开发者工具「我的」顶部账号、关系与 Logo 正常，显示「已连接另一半」，Console 无阻塞的红色运行异常。
2. 用户实际点击「查看爱情银行」「我的共同决策」，**两个按钮均成功跳转**。
3. 底部隐私说明、关于、粉色「退出当前登录」按钮均正常显示；滚动和 TabBar 正常。
4. 用户点击退出后，出现「已退出当前会话」提示；再查看页面，账号状态、情侣状态及首页「已连接另一半」正常恢复。

**准确的验证边界：** 这些截图可证明 UI 交互与自动登录恢复行为。**没有独立以旧 token 请求受保护 API 来核实 HTTP 401**；这仍是后续服务端注销回归项。再次自动登录是现有设计的正常行为，不代表撤销旧 token 失败。

### 5.3 后端测试情况

此前已完成全量 **178/178** `unittest`，其中安全规则专项 **23/23** 通过。这个通过记录发生在此前后端修复和测试期望调整后；**今天替换两个纯前端页面并没有因此产生“今晚又重跑 178 项”的新证据**。

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
$env:PYTHONPATH = (Resolve-Path ".\backend").Path
& ".\.venv\Scripts\python.exe" -m unittest discover -s ".\backend\tests" -p "test_*.py" -v
```

---

## 6. 下次开始的唯一任务：Step 6.80.19

**安全场景推荐页面分流（P0）。**

### 为什么要做

后端 `backend/app/services/decision_recommendations.py` 已有 `safety_support` 风险分流和相应测试，但 2026-10-22 GitHub 上 `frontend/src/pages/decision-recommendation/index.tsx` 仍有**较通用**的共同建议卡片及「继续：记录我们的最终决定」入口。危险/胁迫类型的提案不应沿普通情侣低风险分歧的“抽签并商量”路径展示。

### 下一次会话第一个小步骤（**不要一口气改三份文件**）

1. 先检查**本地最新**的 `frontend/src/pages/decision-recommendation/index.tsx` 完整内容；若远程与本地不同，先核对 `git status`。
2. 再对照真实的推荐数据类型/路由：`frontend/src/services/decision-api.ts`（或实际导出推荐方法的文件）、`backend/app/schemas/recommendations.py`、`backend/app/services/decision_recommendations.py`，确定后端究竟以什么字段表达 `safety_support`。
3. 设计最小改动：针对已判定的风险场景，展示安全提醒和合适的安全离开/帮助引导；**不展示随机 A/B 概率、获胜叙事或把“继续记录最终决定”作为唯一选择**。
4. 保持普通饮食、约会、预算等低风险建议和已完成最终决定页面可正常使用；危险信号的识别与最终响应由后端规则驱动，而不是在前端重新随意判断。
5. 给出**完整可覆盖的前端文件**（如有必要再调整少量数据类型/测试），每次只实施一个步骤；先 Taro 编译，再模拟器/真机针对性验证。

### 本 Step 验收前不得宣称完成的项目

- 威胁/胁迫/否定/引用/虚构等安全规则分支展示是否与后端一致。
- 普通随机、原 `rules-v1`、结构化规则页面是否回归正常。
- 安全分支是否**没有**提供不恰当的胜率/抽签/强制和解引导。
- 读写状态和路由导航是否未引入重复写入或已保存结果被重新随机生成。
- 必要的后端 178 项回归、Taro 编译及真实页面验收。

---

## 7. 之后的任务顺序（不要提前跳过 P0）

### P0 — 完成主流程可靠性

1. 安全场景专属界面：Step 6.80.19。
2. 双方预算、时间、硬性条件等结构化约束的完整前端 + 双手机 E2E。
3. 后端登出 token 撤销 401 回归；会话过期和自动重登正确性。
4. 完整鉴权与个人反馈隐私保护，IDOR、跨情侣访问、失效邀请。
5. 双用户同时操作、结果修订版本、重复 POST/超时后 GET 检查、幂等与断线重试。

### P1 — 体验与运营准备

1. 各阶段空态、失败态、进度提示、按钮禁用、未保存草稿/返回提醒。
2. 多设备宽度、字体、键盘、长文案、易用性和可理解的概率说明。
3. 优化退出登录与自动恢复的用语：目前退出的是**本应用会话**，并非彻底退出微信身份。
4. 对用户隐私要求、数据导出/删除/解绑设计清晰流程（功能开发归入发布前 P0）。

### 生产上线阻断

- HTTPS + 微信合法域名及官方审核。
- 正式数据库（评估 PostgreSQL）、迁移、备份与恢复演练。
- 个人数据/私人文本保留与删除政策，账号注销/解绑/导出。
- 敏感日志/密钥保护、限流、安全回归、双真机与弱网验收。

**暂缓创意：** 水豚法官、公开评理、多人或匿名广场、外部大模型和复杂商业模式均不是已完成的 V1.0 交付。

---

## 8. 2026-10-22 收工的 GitHub 文件清单

### 本次应放入 GitHub 仓库的三份文档

| 文件 | 仓库相对路径 | 操作 |
| --- | --- | --- |
| 完整说明 | `README.md` | 覆盖旧根目录 README |
| 最新待办 | `TODOLIST.md` | 覆盖 2026-10-14 的旧待办 |
| 当前交接 | `docs/CoupleJudge_DEV_HANDOFF.md` | 覆盖旧交接，不动历史快照 |

### 今天已在本地验收的两个前端文件

- `frontend/src/pages/index/index.tsx` — Step 6.80.17 首页跳转。
- `frontend/src/pages/profile/index.tsx` — Step 6.80.18「我的」页面。

这两个 TSX 文件是否仍显示 Changes 取决于用户之前有没有 Commit，**不要擅自制造新的文件版本或覆盖当前本地成功版本**。

### GitHub Desktop 最终核对

1. 选择 `ccczzzh/CoupleJudge` 这个正确的私有仓库。
2. 先查看 Changes 中源代码、三份文档和其它更早未提交的变更；需要分组提交时可分多次，避免掩盖其它工作。
3. **不得勾选** `backend/.env`、`frontend/.env.development`、`backend/instance/`、`*.sqlite3`、token、密钥、真实私人案例或数据备份。
4. 粘贴本次附带的 GitHub Summary / Description，点击 **Commit to main**。
5. 点击 **Push origin**，等成功再核对远程 GitHub 文件内容。仅 Commit 不代表远程已更新。
6. 若出现冲突、意外删除、未知二进制大文件或密钥泄露嫌疑，先停止推送并逐项调查。

**提醒：** 不要删除或乱动 `ss/`，它是用户指定的历史归档目录；英文 `README.en.md` 可能仍旧于此次中文资料，可在后续单独同步。

---

## 9. 下次开新聊天时可直接粘贴

> 请继续开发 CoupleJudge「更连接」，私有 GitHub 仓库 `ccczzzh/CoupleJudge`，Windows 路径 `E:\Code\Unity Hub\Code\CoupleJudge`。最新正式收工快照为 **2026-10-22 / Step 6.80.18**。已通过：iPhone 爱情银行 2 次（A0/B2）及两条历史；首页「爱情银行」「决策记录」快捷入口均正常；「我的」页面账号状态、情侣连接、两个跳转、隐私/关于内容、退出会话及自动微信登录恢复均正常；此前后端 unittest **178/178**、安全专项 **23/23** 通过。请阅读最新 README.md、TODOLIST.md、docs/CoupleJudge_DEV_HANDOFF.md；从 **Step 6.80.19 安全场景推荐页面分流** 开始。先只核对 `frontend/src/pages/decision-recommendation/index.tsx` 和后端真实策略字段，不要猜测、不重做旧数据、不要重新迁移。每次一个小步骤；如修改文件，提供完整文件及唯一绝对覆盖路径。请区分本地修改、Commit、Push 的实际状态。

---

*文件用途：帮助下一次会话准确恢复进度，不取代本地源码、SQLite 数据备份或安全审计报告。*
