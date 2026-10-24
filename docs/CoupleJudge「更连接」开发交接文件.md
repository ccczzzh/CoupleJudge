# CoupleJudge「更连接」——开发暂停交接 / 下次继续指南

> **快照日期：2026-10-16，约 23:00（英国当地时间）**  
> **最新完成节点：Step 6.70——新建 `decision-outcome/index.tsx` 页面文件；用户已确认“已创建”。**  
> **下次从 Step 6.71 开始：注册最终决定页面路由。**  
> 此文档供下一次 ChatGPT 对话恢复开发上下文。此文件**不是源代码备份**，真实源代码及 SQLite 数据库在用户的 Windows 本地电脑。不要把过去生成的附件误认为已覆盖本地最新代码。

## 0. 给下一次 ChatGPT 的直接指令（务必先读）

用户是初学者，Windows + Notepad++ + PowerShell/ CMD + 微信开发者工具，偏好**每次只做一步**，等待“已保存/已完成”或截图后再继续。编辑代码时，优先提供**可下载的完整文件**，明确目标绝对路径，不要让用户复制模糊片段替换错文件；如给出下载链接，必须在当前会话核验路径确实存在。不要在一步里要求连续编辑三个文件。已有成功功能不能为了新增页面而重写。

**当前最紧迫任务：** 用户刚创建了 `frontend/src/pages/decision-outcome/index.tsx`（尚未注册路由）。下一步应让用户在 `frontend/src/app.config.ts` 的 `pages` 列表添加 `'pages/decision-outcome/index'`，仅添加该一行，保留现有 8 个页面、4 个 tabBar。等待 Taro 编译 / 检查 `frontend/dist/app.json` 后，再修改 `decision-recommendation/index.tsx` 增加进入最终决定页面的按钮。随后才能真机测试结果上报和双方确认。

用户已决定**今晚暂停，关闭所有 PowerShell/CMD 和微信开发者工具**。下一次先重新启动环境（见 §2）。今晚**不应继续增加代码步骤**。

## 1. 产品及进度概述

- **产品**：微信小程序 CoupleJudge，中文品牌名「更连接」。帮助情侣独立表达想法、理解彼此、协商共同决定；**不是评判谁对谁错、谁输谁赢**。
- **技术**：Taro + React + TypeScript + SCSS 小程序前端；Python FastAPI + SQLAlchemy + SQLite 开发数据库后端；通过微信 `Taro.login()` 和后端兑换会话实现登录。
- **两个真实微信账号 / 两台真机**：一加 OnePlus Android 与一台 iPhone（iOS），一方是小程序管理员，另一方已加入**小程序**体验成员。注意用户特别纠正：**不是两部 iPhone**。
- **微信开发者工具一次只能连一部手机进行真机调试**。逐台切换测试即可，服务器数据库会保存真实数据，情侣关系/建议无需重建。
- **已通过双机端到端流程**：情侣邀请码发送/接受 → 两账号绑定 → 发起及接受共同决策邀请 → 双方各自提交方案和理由 → 一加机生成规则建议 → iPhone 读取**同一份已保存**的建议。
- **未完成**：最终决定的前端流程、双方独立确认真机验证、争议修订 UI、个人反馈 UI、爱情银行全链路/个人中心体验、全面安全合规与公开部署。

### 完成度估计（非自动测得，务必区分口径）

- **“核心双人决策 MVP（本地真机可用原型）”约 75% 完成**：最难的登录、绑定、双人输入、共享建议已经实际通过；最终决定与确认尚未完成真机闭环。
- **“可公开发布、供普通用户稳定使用的版本”约 45% 完成**：尚缺 HTTPS+合法请求域名/正式服务部署、隐私和删除/注销机制检查、安全测试、异常恢复、完整 UI/反馈和内测。此比例属于**主观里程碑估计，不是测试覆盖率或工作量精算**。
- 不要把“页面已创建”“接口已注册”当成“已测试通过”。

## 2. 项目路径、启动和安全关闭

### Windows 本地根目录

```text
E:\Code\Unity Hub\Code\CoupleJudge
├── backend\
│   ├── start-dev.ps1
│   ├── .env                       # 含私密配置，永远不要上传/分享
│   ├── instance\couplejudge_dev.sqlite3  # 开发数据库
│   └── app\
│       ├── main.py
│       ├── api\
│       ├── services\
│       ├── schemas\
│       └── models\
└── frontend\
    ├── .env.development
    ├── project.config.json
    ├── babel.config.js
    ├── config\index.ts
    ├── src\app.config.ts
    ├── src\services\
    │   ├── api-config.ts
    │   ├── api-client.ts
    │   ├── wechat-login.ts
    │   └── decision-api.ts
    └── src\pages\
        ├── index\index.tsx
        ├── decisions\index.tsx
        ├── love-bank\index.tsx
        ├── profile\index.tsx
        ├── couple-link\index.tsx
        ├── decision-invite\index.tsx
        ├── my-proposal\index.tsx
        ├── decision-recommendation\index.tsx
        └── decision-outcome\index.tsx   # Step 6.70 已创建、未注册
```

**窗口 A：FastAPI**。下次打开新 PowerShell，执行：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

预期有 `Uvicorn running on http://0.0.0.0:8000` 和 `Application startup complete.`；局域网监听模式用 `backend/start-dev.ps1` 里 `--host 0.0.0.0 --port 8000`。`0.0.0.0` 是监听地址，不是浏览器中要输入的网址。

**窗口 B：Taro**。另开 CMD 或 PowerShell：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

预期 `Webpack Compiled successfully`、`Watching...`；保持窗口运行。前端 `.env.development` 设置 `TARO_APP_API_BASE_URL=http://192.168.1.126:8000`，更改 `.env` 后**需重启 Taro**。本地 IP 可能因重启网络/路由器而变化，届时重新 `ipconfig` 确认并改前端配置。

**窗口 C：微信开发者工具**。打开原来的 `frontend` 项目，使用正式 wx 开头的小程序 AppID，不要新建项目；`project.config.json` 已设置 `miniprogramRoot: "dist/"`，有四个底部标签「首页、决策、爱情银行、我的」。如果需要手机运行，在顶部选择 Android 或 iOS **真机调试**；只支持同一时刻连接一部真机。

**今晚关闭步骤**：确保 Notepad++ 中所有文件 Ctrl+S 保存 → 窗口 B 按 Ctrl+C（CMD 如问 Terminate batch job 输入 Y）→ 窗口 A 按 Ctrl+C → 关闭微信开发者工具和窗口。关闭程序**不会**删除保存过的前后端代码、SQLite 文件和已存决策；下次需要重新运行服务。建议日后另行备份 `backend/instance/*.sqlite3` 与源代码，勿把密钥提交到 Git。

## 3. 开发调试网络及设备

| 设备 | 上次确认的 LAN IP | 说明 |
|---|---|---|
| 电脑 / FastAPI | `192.168.1.126` | 有线网连接同一路由器；本地后端 8000 端口 |
| 一加 Android | `192.168.1.101` | 真机日志有 200/201，请求已能访问后端 |
| iPhone | `192.168.1.230` | 真机日志有 200，请求已能访问后端 |

- 两手机 Safari/浏览器均测试过 `http://192.168.1.126:8000/health`，显示 `status: ok`。
- 前端 API 地址由 `frontend/.env.development` → `frontend/src/services/api-config.ts` 统一注入；`api-client.ts` 和 `wechat-login.ts` 统一引用该值。修改 `.env` 时重启 Taro。
- **局域网明文 HTTP 仅用于开发真机调试**；普通体验版/正式发布仍需合规 HTTPS、微信合法请求域名、稳定可访问服务端。绝对不要以关闭安全校验为正式上线方案，也不要公开路由器的 8000 端口。
- Logo 原本约 1.5 MB 编译体积，换为约 89 KB 的 288×288 PNG，解决 2MB 上传限制。原图备份可保留；只更换 `frontend/src/assets/couplejudge-logo.png`，不要手工改 `dist`。
- 曾遇到微信真机上传不支持 `?.` 可选链、`60_000` 数字分隔符等语法；已经配置 `frontend/babel.config.js` 的 Taro Babel transform 插件，并确认编译后的 `dist/pages/decisions/index.js` 不再包含 `?.`；清理过微信开发者工具的文件缓存。**当前双机真机调试已成功**，无需再次从零排查旧错误。
- iPhone 真机调试连接比 Android 慢，用户明确说**以后再优化**，当前不阻碍主线。

## 4. 今日实际通过真机验证的功能（重要证据）

1. 一加手机创建情侣邀请码，iPhone 输入并接受，iPhone 页面显示「你们已经建立情侣关系」；随后两端 `/api/v1/couples/me` 请求成功（200）。
2. 两个微信账号对**同一决策**分别提交自己的方案与理由；FastAPI 日志分别来自 `.101` / `.230`，两个 `PATCH .../proposal` 均为 `200 OK`。一加手机决策卡显示「我的方案：已填写 另一半：已填写」。
3. 真实决策主题：**「看定音」**（名字照原样记录，不纠正），Case ID：`77369460-d27e-4aa2-8afc-fbfb2b9dcf7a`。可用这个案例继续测试最终决定，不要随意删除/重置数据库。
4. 一加手机 `POST /api/v1/decisions/<case_id>/recommendation` 返回 **201 Created**，页面展示共同建议和建议理由、`rules-v1`。
5. iPhone 登录后 `GET /api/v1/decisions/<case_id>/recommendation` 返回 **200 OK**，页面显示与一加机相同的建议内容，证明建议保存在后端并可由另一位伴侣读取。
6. 决策列表从后端持久化读取，两个真实账号都能看到同一决策；邀请列表接口正常。

**当前真实测试案例应处于 `recommended`，还没有上报最终 outcome**。下次操作需按实际服务器返回状态确认，不能仅靠这份文档强行假定数据库状态。

## 5. 已经存在的后端功能及关键规则

### 入口及 API

`backend/app/main.py` 已注册：`auth`、`couples`、`decisions`、`decision_invitations`、`recommendations`、`decision_constraints`、`outcomes`、`outcome_reviews`、`outcome_revisions`、`love_bank`。

| 方法 | 路径（`/api/v1` 前缀） | 行为 |
|---|---|---|
| POST | `/decisions` | 新建情侣决策邀请 |
| GET | `/decisions?limit=20&offset=0` | 当前伴侣的决策摘要列表 |
| GET | `/decisions/{case_id}` | 读取决策详情 |
| GET | `/decisions/invitations/pending` | 读取待接受邀请 |
| POST | `/decisions/{case_id}/invitation/respond` | 接受/婉拒邀请 |
| PATCH | `/decisions/{case_id}/proposal` | 当前登录用户独立提交方案/理由 |
| POST / GET | `/decisions/{case_id}/recommendation` | 创建一次建议 / 获取已有建议 |
| POST / GET | `/decisions/{case_id}/outcome` | 单人上报结果 / 查询结果 |
| GET | `/decisions/{case_id}/outcome/reviews` | 本人的确认 + 总计状态 |
| POST | `/decisions/{case_id}/outcome/confirmation` | 本人提交 `confirmed` 或 `disputed` |
| POST | `/decisions/{case_id}/outcome/feedback` | 本人独立反馈，可选后续页面接入 |
| POST | `/decisions/{case_id}/outcome/revision` | 已有异议后，原上报人修订结果 |

**身份规则**：前端不能指定另一个人的 user ID / side，后端 `get_current_user_id` 依据微信登录会话决定身份；只有对应情侣成员可读写相关决策。

### 规则推荐 V1、V2

- `backend/app/services/decision_recommendations.py` 是**规则模板系统，不是大语言模型**。只有双方 A/B 方案与理由都非空且邀请已接受时才可生成；无结构化条件时使用 V1，通常输出 `shared_choice`、`guided_compromise` 或高风险关键词触发的 `safety_support`。V1 **不分析理由语义**，不要把它描述为“理解了双方真实需求”。建议只允许生成一次，持久化后两人可读取。
- `backend/app/services/decision_recommendations_v2.py` 在**两人都提交结构化条件**时检查预算、时长、必要特征以及双边可行性；没有做 LLM 语义推理。前端填写结构化条件尚未完成主线整合。
- 后续若用户要求真正 AI 生成建议，应作为新 V3 模块讨论，遵守隐私和安全，不擅自接入付费 API。

### 最终结果及确认——**不可误读**

- `backend/app/services/decision_outcomes.py`：情侣中的一人可提交最终决定。后端此时立即把 `decision.status` 设为 `completed`，**仅表示“结果已上报”，绝不等于两人共同认可**。同一结果不允许重复覆盖。
- `schemas/outcomes.py` 规定 `final_choice` 四种：`option_a`、`option_b`、`other`、`undecided`；选 `other` 必须填 `other_detail`，最多 2000 字符；满意度等在 outcome 提交时可留空，尽量安排在独立反馈。
- `backend/app/services/outcome_reviews.py`：各人分别调用确认接口，只能选 `confirmed` 或 `disputed`；每个人在当前结果版本只可确认一次。**`mutually_confirmed=true` 当且仅当两名不同成员均 confirmed 且无 disputed**。上报人不会自动被算作已确认。私人的满意度不展示给另一半。
- `backend/app/services/outcome_revisions.py`：另一半提出异议后，原结果上报人才可修订；通过 `expected_revision` 避免覆盖旧版本，归档旧结果/评价、清空当前确认，**两个账号需重新确认新版本**。当前前端只准备先打通结果提交与双方确认，争议修订 UI 暂待后续。

## 6. 前端当前实情（依据 2026-10-16 的上传版本及用户确认）

| 文件 | 当前情况 | 备注 |
|---|---|---|
| `frontend/src/services/api-config.ts` | 已新建并接入 | 单一 API URL 来源 |
| `frontend/src/services/api-client.ts` | 已替换并编译 | JWT Bearer，401 刷新；非幂等请求不能自动重复提交，后续需继续回归测试 |
| `frontend/src/services/wechat-login.ts` | 已修改并编译 | `Taro.login` 请求共用 API URL |
| `frontend/src/services/decision-api.ts` | **Step 6.69 完整版已替换且 23:01:34 编译成功** | 包含建议、最终结果、双方确认共用函数 |
| `frontend/src/pages/decisions/index.tsx` | **Step 6.56 完整版已替换并编译成功** | 两方提交后出现「查看 / 生成共同决策建议」按钮 |
| `frontend/src/pages/decision-recommendation/index.tsx` | 已注册、双机真机测试通过 | 已能生成、查询、显示建议 |
| `frontend/src/pages/decision-outcome/index.tsx` | **Step 6.70 用户确认已创建** | 新页面，尚未在 `app.config.ts` 注册，未编译/真机验证 |
| `frontend/src/app.config.ts` | 已注册原 7 页 + 建议页，共 8 页 | **尚未注册 decision-outcome 页** |
| `frontend/src/pages/love-bank/index.tsx`、`profile/index.tsx` | 页面存在，功能完整程度未在本次确认 | 不要直接宣称功能全部完成 |

**新最终决定页面**（提供给用户的 `CoupleJudge_Step6_70_outcome_index.tsx`，343 行）已有代码内容：根据 `caseId` 获取决策、已有结果及本人确认；可选择四种最终结果，选其他需填写文本；结果提交前二次确认；两个选项“我认可这个结果 / 我有不同意见”；禁双击提交及刷新状态；仅 `review.mutually_confirmed` 显示“双方已共同认可”；有返回建议页按钮。它存在**但尚未加入运行路径/实测**。它**还不支持**结果修订表单和个人反馈填写。

## 7. 下次从这里继续——精确操作顺序

### Step 6.71（**下一次对话的第一项开发任务**）：注册最终决定路由

先确认服务启动正常，然后让用户**只修改**：

`E:\Code\Unity Hub\Code\CoupleJudge\frontend\src\app.config.ts`

在 `pages` 数组里原有：

```typescript
'pages/my-proposal/index',
'pages/decision-recommendation/index'
```

变为：

```typescript
'pages/my-proposal/index',
'pages/decision-recommendation/index',
'pages/decision-outcome/index'
```

不动四个 `tabBar` 项，也不覆盖 `decisions/index.tsx`。保存 `Ctrl+S`；Taro `Compiled successfully`。如果需要核对，用 PowerShell 在 `frontend/dist/app.json` 查找 `pages/decision-outcome/index`。如果 Taro 新增页面后没有重新构建，可重启 Taro，但不要提前随意重启后端。

### Step 6.72：连接建议页 → 最终决定页

在 `frontend/src/pages/decision-recommendation/index.tsx` 中添加导航按钮，**前提是建议已经成功生成/有 `recommendation`**。建议名称：`继续：记录我们的最终决定`。按钮调用：

```typescript
Taro.navigateTo({
  url: `/pages/decision-outcome/index?caseId=${encodeURIComponent(caseId)}`
})
```

保留已有读取建议、仅一次 POST 生成、状态更新、返回决策按钮，尽量让用户以**完整文件**替换而非多次零散复制。改动前需要拿到用户**当前本机最新**页面代码，除非能确认此前上传 219 行版本未变。

### Step 6.73：Taro 编译并先在微信开发者工具模拟器打开页面

确认目标目录、`app.json` 路由、进入按钮。显示真实案例「看定音」、当前建议。不提交最终 outcome 直到页面显示无误。注意微信真机上传可能需重新扫码，且一次只连一机。

### Step 6.74：安卓一加先真实提交 outcome

建议用已推荐的测试案例「看定音」。四种值 `option_a` / `option_b` / `other` / `undecided`，由用户自主决定真实测试内容。**POST 结果是不可直接覆盖操作**，操作前让用户确认愿意改变该案例状态；不要擅自替用户选择。成功后**应显示“结果已提出，等待双方确认”**，不可把 `completed` 当作共同完成。检查 FastAPI POST 201 和服务器回读。

### Step 6.75：两个真实账号轮流确认

安卓及 iPhone 分别进入相同案例，调用 confirmation 接口，各自使用本人微信身份；确认人数先 `1/2` 后 `2/2`，最终 `mutually_confirmed=true`。如果要测试异议和修订，**另建测试案例**，不要轻易破坏第一个成功确认的案例。注意不是两个手机同时真机调试。

### Step 6.76 及以后（待计划）

- 争议修订页面（原上报人修订，双方在新版本重新确认）；每用户各自满意度/反馈。
- 决策卡列表状态文案升级：后端 `completed` 可能尚未共识；需要读取 review 才能写“双方已共同确认”；结果页历史入口。
- 爱情银行联动与历史回顾，隐私边界，体验细节与异常处理。
- 会话到期重试、双端断网/重启恢复、微信官方体验版 HTTPS 域名、生产数据库及部署，隐私政策/注销/数据删除、跨账号越权测试、真实多对情侣内测。

## 8. 历史上发生过的重大错误：严格避免

1. **绝对不要混淆** `backend/app/models/decision.py`（ORM 模型）与 `backend/app/api/decisions.py`（路由文件）。过去曾误覆盖模型文件导致循环导入，后来已恢复。修改路径需逐字核对。
2. 不能把 `decision.status == 'completed'` 当成 mutual consent；必须使用 `/outcome/reviews` 的 `mutually_confirmed`。
3. 不要让前端发送“我是 A/B”来获得写入权；用户身份必须由后端会话识别。
4. 建议接口 POST 仅能首次生成；结果和确认 POST 同样不应自动重发。遇到超时先 GET 检查有没有写成功。
5. `frontend/dist` 是编译输出目录，不能直接编辑；源代码在 `frontend/src`。
6. 公开生产环境不能使用 `127.0.0.1` 或家庭 LAN 的明文 HTTP。
7. 新页面创建 ≠ `app.config.ts` 注册 ≠ Taro 编译成功 ≠ 手机真机调用后端成功；每一关要实际验证。
8. 不要要求用户重新创建已绑定的情侣，亦不要重新生成刚刚测试过的规则建议。此次用户的已保存案例十分有用。

## 9. 下次对话开始时，建议 ChatGPT 如此回应

> 欢迎回来！我已读取你上传的 CoupleJudge 开发交接文件。上次停在 **Step 6.70：`decision-outcome/index.tsx` 已创建但尚未注册路由**。两个真实账号的情侣绑定、独立方案提交与共同建议共享已经真机通过。我们先恢复 FastAPI 和 Taro，然后只做 **Step 6.71：在 `frontend/src/app.config.ts` 注册 `pages/decision-outcome/index`**。请先启动 FastAPI，把成功输出发给我。

**用户当晚已决定暂停，不必再让他继续编译或上报 outcome。**

---

*进度百分比均为 2026-10-16 时点的估计值；此文件用于下次恢复，不会代替最新的源代码或数据库备份。*
