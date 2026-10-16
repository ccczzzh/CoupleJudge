# CoupleJudge「更连接」开发暂停 / 恢复交接文件

> **更新日期：2026-10-16（英国时间）**  
> **用途：** 下次继续开发时，将**本文件直接上传到 ChatGPT 对话**，并说「按照这份交接文件，从暂停处继续，一次只指导我完成一步」。  
> **当前状态：** 今天主动暂停；**用户会关闭所有 PowerShell、Taro、微信开发者工具窗口**。这不是报错，不代表丢失数据。**下次应先重启开发环境，再继续开发/测试。**
>
> **重要说明：** 本文综合本次对话中的用户实际截图、用户上传的代码与测试反馈。标注“已接入”的功能不一定完成了双账号/真机端到端验证；暂停后以 Windows 本地实际文件与运行结果为准。**不要根据本文直接覆盖用户最新代码。**

## 0. 下一位 ChatGPT 请先读这里（交接重点）

- **产品：** 情侣共同决策微信小程序，中文名「更连接」，工程名 `CoupleJudge`，Taro React/TypeScript 小程序前端 + Python FastAPI + SQLite 后端。
- **用户要求：** 全程中文，操作非常细致，**每次仅给一个小步骤**，用户完成并截图后继续；用户主要用 **Notepad++ 编辑文件**，在 Windows PowerShell 执行命令。提供完整代码替换时，务必核对正确的文件路径、完整性与语法；不要同时要求修改多个文件。
- **业务原则：** 双方互相理解、共同决策，不做胜负评分。先创建**仅包含主题**的决策邀请；受邀者接受后，双方**各自独立**填写「我的方案」「我的理由」。由后端登录身份决定 A/B，不能前端伪造另一半身份或替其填写。
- **最近确认：** `GET /api/v1/decisions` 已在真实微信开发者工具中携带已有登录会话返回 **HTTP 200、决策数量 0**；未登录返回 **401**。前端新增「♡ 我的决策」卡片显示「还没有共同决策」。
- **情侣邀请测试：** 开发者工具中已**成功创建真正的 12 位邀请码**（有效期 30 分钟），并成功测试「复制邀请码」。**尚未用第二个账号接受/完成真实绑定**。
- **用户刚刚明确表示：有两个真实的微信账号；但尚未确定能否分别在两部手机登录。** 用户选择「先在微信开发者工具里完成基础功能」，后来询问如何测试另一半接受邀请。**下一个工作点应讨论/准备安全可行的双账号真实绑定测试，或先完善情侣连接状态查询**，不要重新从零开发。
- **最重要：** 这次关机/关闭所有开发软件后，所有**服务进程**都将停止；但已保存的源代码、SQLite 文件和被忽略的本地 `.env` 应保留。下次先按照第 2 节启动并检查服务。

## 1. 项目位置与技术环境

| 项目 | Windows 本地信息 |
|---|---|
| 根目录 | `E:\Code\Unity Hub\Code\CoupleJudge` |
| 后端 | `E:\Code\Unity Hub\Code\CoupleJudge\backend` |
| 前端 | `E:\Code\Unity Hub\Code\CoupleJudge\frontend` |
| Python 虚拟环境 | 项目根目录 `.venv` |
| FastAPI 本地地址 | `http://127.0.0.1:8000` |
| 健康检查 | `http://127.0.0.1:8000/health` |
| 小程序构建命令 | `npm.cmd run dev:weapp`（前端目录执行） |
| 构建输出 | `frontend/dist` |
| 开发工具 | Notepad++、Windows PowerShell、微信开发者工具 |
| 数据库 | SQLite：`backend/instance/couplejudge_dev.sqlite3`（此前 `Test-Path` 返回 True） |
| API 登录 | 微信 `wx.login` → FastAPI 认证 → 小程序本地保存会话；已有基础实现 |

### 本地配置和安全性

- `backend/.env` **已存在**，并经测试被 `backend/start-dev.ps1` 加载。
- 启动脚本要求三个配置名：
  - `COUPLEJUDGE_WECHAT_APP_ID`
  - `COUPLEJUDGE_WECHAT_APP_SECRET`
  - `COUPLEJUDGE_DATABASE_URL`
- 数据库 URL 指向上述现有 SQLite 文件。**不要重建/清空数据库，也不要猜测或重置真实 AppSecret。**
- `.env` 已用 `git check-ignore` 确认被 `.gitignore` 排除。**绝不要把 `.env` 内容、AppSecret、Bearer token、真实邀请码发布到 GitHub 或交接文件中。**
- 启动脚本 `backend/start-dev.ps1` 使用 UTF-8-BOM 保存，以避免 Windows PowerShell 5.1 中文乱码；此前中文正常显示。
- 当前前端请求 `127.0.0.1` 是**电脑本机地址**，**手机微信不能直接访问**。真机双账号测试需要设计能被手机访问且符合微信小程序域名/HTTPS 要求的测试后端。不要假设开发者工具登录和两台手机微信登录可以直接互通。

## 2. 下次回来：完整恢复环境的顺序

> **每一步执行后检查结果，再做下一步。** 不用重新 `npm install`、重新初始化 Taro、重建数据库、重设微信密钥或重新做历史步骤。

### 2.1 启动 FastAPI（终端 A）

在新的 Windows PowerShell 执行：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

若 PowerShell 已经位于 `...\CoupleJudge\backend>`，则直接：

```powershell
& ".\start-dev.ps1"
```

正常应看到：「CoupleJudge 微信与数据库配置已加载」、`Uvicorn running on http://127.0.0.1:8000`、`Application startup complete.`。**保持窗口打开；无法在同一窗口继续输入命令是正常的**。

若显示中文乱码，先检查脚本编码是否 UTF-8-BOM。若抛出循环导入错误，检查第 5 节“历史坑”。

### 2.2 启动 Taro（终端 B）

**另开**一个 PowerShell / cmd 窗口：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

正常：最新 `Webpack Compiled successfully` 和 `Watching...`。上方旧红色报错只是历史输出，**看最下面最新一轮结果**。保持此窗口打开。

### 2.3 打开微信开发者工具

- 打开现有的 CoupleJudge / `frontend` 小程序项目，确保读取 Taro 编译输出 `frontend/dist`。**不要重新创建/初始化项目。**
- 点击「编译」，查看：首页、决策、爱情银行、我的四个 Tab；在决策页确认有「♡ 我的决策」和「♡ 收到的决策邀请」。
- 如果首页显示「尚未绑定伴侣」、决策页显示「还没有共同决策」，在当前未绑定状态下属预期。
- 微信开发者工具的 Console 中 `GET /api/v1/couples/me 404` 可表示**当前未绑定情侣**；不是数据库缺配置。真正数据库连接异常曾返回 `503`，应另行排查。

### 2.4 可选：终端 C 验证后端

另开一个 PowerShell（**不要在被 FastAPI/Taro 占用的终端输入**）：

```powershell
curl.exe --noproxy "*" --max-time 5 -i http://127.0.0.1:8000/health
```

应为 `HTTP/1.1 200 OK`。若超时，**先查看 FastAPI 终端末尾的 Python 异常信息**，避免重复等待 `Invoke-RestMethod`。

检查新接口是否注册（没有登录也可以通过 OpenAPI 检查）：

```powershell
$spec = Invoke-RestMethod -Uri "http://127.0.0.1:8000/openapi.json" -TimeoutSec 5
$spec.paths.PSObject.Properties['/api/v1/decisions'].Value.PSObject.Properties.Name
```

期望同时出现 `post` 和 `get`。未带登录令牌直接请求 `GET /api/v1/decisions` 应返回 `401`，不是 `200`。

### 2.5 停止开发环境（此次用户就是要这样做）

- 保存 Notepad++ 当前全部改动（各文件 `Ctrl+S`）。
- **终端 B（Taro）：** `Ctrl+C` 停止构建监听；**终端 A（FastAPI）：** `Ctrl+C` 停止服务器。
- 之后正常关闭所有 PowerShell/cmd、微信开发者工具；若本次直接关闭窗口也会终止相应进程，正常关机通常不会删除源码和已有数据库。
- 不要在停机过程中使用 `git clean -fdx`、删除 `.env` / `.venv` / SQLite 数据库；不要误点清空数据库/缓存。

## 3. 截至暂停时的功能状态

### 3.1 后端（已有）

- FastAPI、SQLite、SQLAlchemy、Alembic；情侣邀请码创建/接受/关系查询；微信登录与会话；决策邀请、接受/拒绝；双方独立提案；决策规则/建议、结果及双方确认、爱情银行等已有后端基础组件。
- 曾执行 `test_step22_8_invitations.py`，截图显示 **13 tests OK**；更早 `test_step09_api.py` **8 tests OK**。由于之后替换/修复过路由文件，**不能把这些早期结果当作最新完整回归测试**。
- 最近修复并验证：
  - `backend/app/models/decision.py` 恢复为数据库模型（不应包含 API 路由 import）。
  - `backend/app/api/decisions.py` 已新增列表接口，FastAPI 自动重载成功。
  - `GET /api/v1/decisions` 注册成功；未登录返回 HTTP **401**；开发者工具用已保存真实会话查询返回 HTTP **200** + `decisions: []`。
  - `GET /api/v1/decisions/invitations/pending` 此前返回 HTTP **200**。
- 列表接口设计为仅返回该登录用户所属**活跃情侣关系**的决策摘要、各方“已提交”标记，不返回方案正文；**尚未进行两对情侣的完整数据隔离/越权端到端测试**。

### 3.2 前端（已有且最近编译成功）

- Taro 4.3.x、React + TypeScript + Sass，微信小程序 UI。
- 四个 Tab：「首页」「决策」「爱情银行」「我的」；蓝粉色设计、双手爱心 Logo。
- `frontend/src/services/wechat-login.ts`（微信登录相关）、`api-client.ts`（含 `GET`、`POST`、`PATCH` 支持及会话处理）。
- `frontend/src/services/couple-api.ts`：
  - `createCoupleInvite()` → `POST /api/v1/couples/invites`，TTL 30 分钟；
  - `acceptCoupleInvite(code)` → `POST /api/v1/couples/invites/accept`；
  - `getMyCouple()` → `GET /api/v1/couples/me`。
- `frontend/src/pages/couple-link/index.tsx`：真实创建邀请码、展示/复制、输入 12 位邀请码、接受邀请码的代码；**创建与复制已在开发者工具实测成功**。
- `frontend/src/services/decision-api.ts`：创建决策邀请、待处理邀请、接受/拒绝、单个决策详情、`PATCH` 提交自己方案、`getMyDecisions(limit, offset)` 列表分页查询。
- `frontend/src/pages/decisions/index.tsx`：最近加入「♡ 我的决策」真实列表、分页、刷新与对应状态入口；历史代码仍有“收到的决策邀请”和演示入口。**Taro 最新截图显示 11:03:57 `Compiled successfully`，微信开发者工具截图也已显示空列表。**
- `frontend/src/pages/my-proposal/index.tsx`：带 `caseId` 进入真实模式（从后端读主题；只有已接受邀请后可提交）；无 `caseId` 为演示模式（不保存）。演示输入和提示**已实测通过**，真实双账号提案**未做端到端验证**。
- 爱情银行、我的页面及整个建议/结果页面尚需进一步完善前端真实业务链路。

### 3.3 近期实际截图 / API 验证（不要重复标成未做）

| 项目 | 最近结果 |
|---|---|
| `/health` | HTTP 200 |
| OpenAPI `/api/v1/decisions` | `post`, `get` 均在 |
| 未带 Token 请求决策列表 | HTTP 401，`请先登录` |
| 开发者工具带已有 Token 查决策列表 | HTTP 200，记录 **0** 条 |
| 「决策」页面「我的决策」 | 已显示「还没有共同决策」 |
| 创建真实情侣邀请码 | **成功**，展示 12 位邀请码与 30 分钟有效期 |
| 一键复制邀请码 | **成功**，Toast「邀请码已复制」 |
| 受邀人接受邀请码，真实建立情侣关系 | **尚未测试** |
| 两个真实微信账号独立填写方案并生成建议 | **尚未测试** |

**上次生成的邀请码有 30 分钟有效期，恢复工作时应认为已经过期，不要尝试使用它；需要时重新生成。本文不保存真实邀请码。**

## 4. 下次继续的精确任务 / 待办优先级

### 4.1 眼前要做的第一件事

1. 用户重新回来时，**先协助启动 2 个终端（FastAPI、Taro）并打开现有微信开发者工具**；一次只指导一个操作，用户贴图确认。
2. 确认「首页 → 去连接」以及「决策 → 我的决策」正常加载，无 503/白屏。
3. 接着承接用户最新目标：「**我有两个真实微信账号，怎么测试另一半接受邀请码**」。需要**先问一个实际阻碍性问题：两账号是否能同时分别登录到两部手机，还是只有一部手机/希望完全在电脑中完成？** 不要默认有两部手机。
4. 如果用真机：当前后端在电脑 `127.0.0.1:8000`，手机无法直连。先规划**最小安全的 HTTPS 测试后端及微信合法请求域名/测试者访问权限**，确认后再生成新邀请码；也可以先在本地继续完善情侣状态同步与后端测试，避免过早要求用户租服务器。
5. 如果只想在开发者工具先完成基础开发：优先完善绑定页 `getMyCouple()` **进入页面时自动查询**（未绑定 404 正确处理）、创建者**手动刷新情侣状态**、成功绑定后首页更新；然后采用后端受控、独立且仅本地的测试用户/会话环境验证双人绑定。**不能让客户端直接伪造 user ID；不能把调试开关带入生产版。**

### 4.2 紧接的功能开发

- 真实双人绑定：A 创建邀请；B 在独立账号接受；两端均查到同一活跃情侣关系；禁止自己接受自己的邀请，禁止越权和重复绑定。
- 页面状态：`couple-link/index.tsx` 目前 `connected` 仅为组件本地 `useState(false)`，**页面重新打开不会自动恢复**；A 创建邀请码后也不会自动获知 B 已接受。先补这些体验/状态同步。
- 真实决策邀请：一个人只发主题，对方选择接受或拒绝；两人各自在自己的会话里提交方案/理由；检查前后端身份隔离。
- 两人都提交后：从后端读取/触发共同决策建议，完成结果确认与历史回顾。逐步完善爱情银行前端展示。
- 回归检查：前端 H5/小程序、FastAPI 所有既有测试；特别关注路由与 API 响应结构一致性、认证失败、安全约束。
- 后续上线前需处理 `npm audit` 历史安全提示、真实 HTTPS 服务与微信请求域名、用户数据和隐私合规。**不要盲目执行 `npm audit fix --force`。**

## 5. 特别注意：本次遇到过的坑

1. **两个 Python 文件易混淆：**
   - 正确数据库模型：`backend/app/models/decision.py`（单数，**不要放 API 路由代码**）。
   - 正确 API：`backend/app/api/decisions.py`（复数）。
   - 曾误把 API 代码写入 `models/decision.py`，出现 `ImportError: ... partially initialized module 'app.dependencies'` 循环导入，后已恢复。后续绝不能再混淆。
2. **前端文件曾不完整复制：** `frontend/src/pages/decisions/index.tsx` 第 1 行变成「重新加载邀请」、第二行 `</Button>`，报 `Unterminated regular expression`、白屏；后用完整版本恢复。下载代码并覆盖前要核对首行 `import` 和文件尾，并以最新 `Webpack Compiled successfully` 判断，不以旧的红色历史日志判断。
3. **数据库 503：** 关机后第一次启动因未加载 `COUPLEJUDGE_DATABASE_URL`，出现「数据库连接尚未配置」。后来加入 `backend/.env`，并更新 `start-dev.ps1` 同时加载微信和数据库配置，**问题已解决**。
4. **PowerShell 工作目录：** 若提示符是 `...\CoupleJudge\backend>`，启动用 `& '.\start-dev.ps1'`，**不是** `& '.\backend\start-dev.ps1'`。
5. **FastAPI 子进程加载失败时**，Uvicorn 的 reload 监视器可能仍显示 `Uvicorn running`，但请求 `/health` 会超时；需看完整异常，不能仅凭“端口在监听”判断健康。
6. **情侣未绑定时** `/api/v1/couples/me` 返回 `404` 是当前预期业务状态；未登录 `GET /api/v1/decisions` 返回 `401` 是正确认证保护；不要为消除控制台红色日志而破坏语义。
7. **不要在开发者工具 Console 输出 accessToken/AppSecret**，遇到 HTTP 401 应通过正常微信登录流程恢复。
8. **不要把自动测试通过与真人双账号成功等同**。目前重点缺口正是真实情侣双账号接受邀请、提案及完整决策链路。

## 6. 重要的当前文件清单

```text
E:\Code\Unity Hub\Code\CoupleJudge\
├─ .venv\Scripts\python.exe
├─ backend\
│  ├─ .env                        # 本地私密配置；已存在；不要上传
│  ├─ start-dev.ps1               # 后端一键启动；UTF-8-BOM
│  ├─ instance\couplejudge_dev.sqlite3
│  ├─ app\
│  │  ├─ main.py
│  │  ├─ database.py
│  │  ├─ dependencies.py
│  │  ├─ models\decision.py       # DB 模型，单数！
│  │  └─ api\
│  │     ├─ decisions.py         # 创建/列表/详情/方案 API，复数！
│  │     └─ decision_invitations.py
│  └─ tests\                     # test_step09_api.py、test_step22_8_invitations.py 等
└─ frontend\
   ├─ src\
   │  ├─ app.config.ts
   │  ├─ services\
   │  │  ├─ api-client.ts
   │  │  ├─ wechat-login.ts
   │  │  ├─ couple-api.ts
   │  │  └─ decision-api.ts
   │  └─ pages\
   │     ├─ index\index.tsx
   │     ├─ couple-link\index.tsx
   │     ├─ decisions\index.tsx
   │     ├─ decision-invite\index.tsx
   │     ├─ my-proposal\index.tsx
   │     ├─ love-bank\index.tsx
   │     └─ profile\index.tsx
   └─ dist\
```

## 7. 恢复对话时可以直接发给 ChatGPT 的话

> 我继续开发 CoupleJudge「更连接」。这里是 2026-10-16 暂停时保存的开发交接文件。**我已经关闭了所有 PowerShell、Taro 和微信开发者工具窗口。** 请先根据文件，**一次只指导我一个小步骤**重启 FastAPI、Taro 与微信开发者工具。确认环境恢复后，继续**两个真实微信账号接受情侣邀请码**的测试准备，并完善情侣绑定页的状态自动恢复。不要让我重做已通过的步骤，也不要假设我现在有两部手机。主要编辑器是 Notepad++。如需代码，先核对本地实际文件，再给完整可替换内容。

---

**本文件是开发“进度快照”，不是代码备份**。真实源码、数据库和 `.env` 仍存放在用户本机 `E:\Code\Unity Hub\Code\CoupleJudge`。如果担心设备故障，可另行进行代码提交/私人备份，但需要先检查 `git status`，并确保 `.env`、密钥及真实登录 Token 绝不入库。
