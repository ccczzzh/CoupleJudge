# CoupleJudge「更连接」— 开发交接与下次工作提醒

> **状态：持续维护的项目交接文件（建议在 GitHub 保留唯一最新版）**  
> **本次核对日期：2026-10-17**  
> **依据：GitHub 私有仓库 `ccczzzh/CoupleJudge` 的 `main` 分支，以及先前已完成的真实双机测试记录。**  
> **最新完成开发节点：Step 6.70；下一步：Step 6.71。**  
> 仓库：https://github.com/ccczzzh/CoupleJudge

## 0. 给下一次 ChatGPT 的指令（先读）

1. **优先读取 GitHub `ccczzzh/CoupleJudge` 的 `main` 最新代码，不要仅凭这份文档猜测代码现状。** GitHub 连接已获准读取 Private 仓库；用户确认远程仓库是当前已完成 Commit + Push 的版本。若 GitHub 内容与此文档不一致，先告知差异，按最新代码决定下一步。
2. 用户使用 **Windows、Notepad++、PowerShell/CMD、微信开发者工具**。每次只安排**一个很小的可操作步骤**，等用户确认或截图后继续。代码编辑需要精确路径、保护现有文件、避免覆盖错误文件。生成附件时核验真实文件路径。
3. 不要重复测试已经通过的绑定/双人方案/共同建议流程，除非新的修改可能影响它们。
4. **`decision.status === 'completed'` 只表示一方上报了结果，不代表双方认可。** 必须以后端 `mutually_confirmed === true` 为准。
5. 不读取、输出或提交微信 AppSecret、JWT、真实用户陈述、SQLite 数据库文件。不要把真实 Case 数据、双方理由存入 GitHub；私有仓库也不是业务数据存储服务。
6. 用户说 **“今天先做到这 / 今天就到这里 / 下次继续”** 时：总结进展 → 检查未提交修改 → 提醒 GitHub Commit & Push → 给出**最适合当天改动的英文 Commit Summary + Description** → 更新本文件 → 写清楚下一步及完成度。先确认提交成功，不要把 GitHub 提交与推送混为一谈。

## 1. 产品及版本方向

- **项目**：CoupleJudge「更连接」，微信小程序。口号：「每一次选择，都让我们更靠近。」
- **V1 正在开发**：情侣双人共同决策，分别提出想法及理由，生成可解释的共同建议，然后双方独立确认最终选择；**不是判谁输谁赢**。
- **V2 创意储备（暂不开发）**：温柔佛系的「水豚法官」调解日常小矛盾，双方独立回答四个问题，AI 温和梳理、给出娱乐性责任比例、指出根源、安排和好任务。严重冲突/暴力不能用游戏化责任评分替代专业帮助。
- **V3 创意储备（暂不开发）**：多人模式、一次性临时讨论模式、匿名广场。任何公开分享都应由用户主动操作；私人陈述默认不公开。
- **Case 数据长期设计（待实施）**：保存 CaseID、CoupleID、双方方案/理由、系统建议及理由、最终决定、确认/异议、反馈、时间和有依据的让步信息。**不要仅凭选中 A 或 B 就推断“谁妥协”**。本地开发继续 SQLite，正式上线优先考虑带权限控制和备份的托管数据库；Google Sheets 适合脱敏统计，不适合作业务主数据库；GitHub 仅放代码与虚构样例。
- 上述 V2、V3、存储设计曾分别生成独立创意 MD 文件；**本次在建议的 `docs/ideas` / `docs/architecture` 路径未查到对应 GitHub 文件**。若用户已存放在其他路径，请先查找再确认；不要误判为功能已实现。

## 2. 技术与运行环境

- 前端：Taro 4 + React + TypeScript，微信小程序；主要目录：`frontend/src/pages/`、`frontend/src/services/`。
- 后端：Python FastAPI + SQLAlchemy + 本地 SQLite；主要目录：`backend/app/`。
- Windows 本地仓库：`E:\Code\Unity Hub\Code\CoupleJudge`。
- **本地配置**：`backend/.env` 存放微信登录密钥和数据库地址；`frontend/.env.development` 设置局域网 API 地址。它们不应提交到 GitHub。IP 随网络变化，需必要时重新检查。
- 实测设备：**一加 OnePlus Android + iPhone iOS**，两套独立微信账号；开发者工具每次只连接一台真机调试，后端仍共享同一数据库。

### 下次启动：先重新运行三个窗口

**A. PowerShell 启动后端**：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

预计看到 Uvicorn 正常启动，开发端口 `8000`。仅在可信局域网测试；不要将此开发服务直接暴露公网。

**B. CMD / PowerShell 启动 Taro**：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

预计看到 `Webpack Compiled successfully` / `Watching...`。更改 `.env.development` 之后需重启 Taro。

**C. 微信开发者工具**：打开已有 `frontend` 小程序项目，使用原 AppID，`miniprogramRoot = dist/`；不要重新新建工程。

## 3. 已实现与真实验证——不能夸大

| 模块 | 状态 | 证据或说明 |
| --- | --- | --- |
| 真实微信登录 | ✅ 双账号真机验证 | Android 与 iOS 账号均可访问后端 |
| 情侣邀请码/绑定 | ✅ 双机验证 | 两人已经建立关系，后端授权生效 |
| 创建/接受共同决策邀请 | ✅ 双机主流程验证 | 一人发起，另一人接受 |
| 双方分别提交方案与理由 | ✅ 双机验证 | 两台设备各自调用后端，返回成功 |
| 共同建议 V1 | ✅ 双机验证 | OnePlus 创建保存，iPhone 读取同一份 `rules-v1` 建议；该版本是**规则模板**，不是理解自然语言的 LLM |
| 结构化条件建议 V2 | 🟡 后端已有 | 前端完整输入和端到端验证尚未完成 |
| 最终结果/双方确认 API | 🟡 后端已有，前端客户端已编译 | 尚未用两台真机验证整个闭环 |
| 最终决定页面 | 🟠 文件已进入 GitHub `main` | `frontend/src/pages/decision-outcome/index.tsx` 已存在，但**路由尚未注册** |
| 异议后修订、个人反馈、爱情银行 | 🟡 部分后端功能已有 | UI、全流程测试仍待做 |
| 公开发布 | ⬜ 未完成 | 生产 HTTPS、合法域名、部署、用户数据保护等 |

**上一阶段粗略估计**：本地双人核心 MVP 原型完成约 **75%**；公开发布准备约 **45%**。仅为阶段判断，非自动计算；代码/测试变化后再重新估算。

## 4. GitHub `main` 近期核对情况（2026-10-17）

已经通过 GitHub 连接实际打开并核对以下文件：

- [`frontend/src/app.config.ts`](https://github.com/ccczzzh/CoupleJudge/blob/main/frontend/src/app.config.ts)：当前 `pages` 数组有 8 个页面，最后是 `pages/decision-recommendation/index`，**还没有** `pages/decision-outcome/index`。
- [`frontend/src/pages/decision-outcome/index.tsx`](https://github.com/ccczzzh/CoupleJudge/blob/main/frontend/src/pages/decision-outcome/index.tsx)：文件**确实存在**；含选择结果、结果获取、独立确认/异议、等待共同确认等代码；但尚未证明能在微信小程序运行并通过真机测试。
- [`frontend/src/services/decision-api.ts`](https://github.com/ccczzzh/CoupleJudge/blob/main/frontend/src/services/decision-api.ts)：已包含结果上报和独立确认相关的 API 客户端调用；先前本地编译已成功。
- [`frontend/src/pages/decision-recommendation/index.tsx`](https://github.com/ccczzzh/CoupleJudge/blob/main/frontend/src/pages/decision-recommendation/index.tsx)：建议页工作正常，但底部尚未提供进入 `decision-outcome` 页面的按钮。
- [`README.md`](https://github.com/ccczzzh/CoupleJudge/blob/main/README.md) 和 [`README.en.md`](https://github.com/ccczzzh/CoupleJudge/blob/main/README.en.md)：中英文双语 README 已在 `main`，中文为默认首页并含语言跳转和 App Icon。

> **代码检视不是运行测试。** 新页面存在并不意味着它已注册、构建或双机测试成功。

## 5. 下一次从这里开始（每次只做一步）

### ⬜ Step 6.71 —— 注册最终决定页面（下一次第一步）

先启动后端与 Taro，然后编辑**且仅编辑**：

`E:\Code\Unity Hub\Code\CoupleJudge\frontend\src\app.config.ts`

在 `pages` 数组已有末尾：

```typescript
'pages/my-proposal/index',
'pages/decision-recommendation/index'
```

改为：

```typescript
'pages/my-proposal/index',
'pages/decision-recommendation/index',
'pages/decision-outcome/index'
```

**验收**：Taro 输出 `Webpack Compiled successfully`；必要时检查 `frontend/dist/app.json` 的 `pages` 包含 `pages/decision-outcome/index`。等待用户截图或反馈再继续。

### ⬜ Step 6.72 —— 接入导航

编辑 `frontend/src/pages/decision-recommendation/index.tsx`：在已有建议可读/已生成时增加“进入我们的最终决定”按钮，跳转：

`/pages/decision-outcome/index?caseId=<当前决策ID>`

保留原来的建议生成、读取和返回功能；验证编译及页面导航。

### ⬜ Step 6.73 —— 两账号最终决定闭环实测

通过真实微信账号检查：一方提出结果 → 服务器持久化 → 双方分别 `confirmed` 或有人 `disputed` → 只有双方确认时才显示“双方已共同认可”。不要把后端状态 `completed` 当成双方确认。

### ⬜ 随后（顺序待定）

- 争议修订及双方重新确认；双方各自满意度和结果反馈。
- 爱情银行端到端体验，回顾、数据模型与匿名/隐私边界检查。
- 数据安全、备份、自动化测试、性能优化、正式 HTTPS 部署。
- 2.0 水豚法官与 3.0 多人/临时/匿名广场仅保留在产品创意库，不抢占 1.0 主线。

## 6. 结束开发当天的固定收尾清单

- [ ] 记录**本次改动了哪些文件/功能**，区分“已编写、已编译、已真机验证”。
- [ ] 写清**最后完成的 Step、当前阻碍、下次只做哪一步**。
- [ ] 评估新的 MVP 完成度，注明是里程碑估算。
- [ ] 更新本文件的“本次核对日期”和下一步。
- [ ] 检查 `.env`、密钥、SQLite 数据库、真实用户私密陈述是否被意外加入 Git；**确认不在提交范围**。
- [ ] 在 GitHub Desktop 审查改动、Commit 并 Push 至正确仓库/分支；**确认 Push 成功**。若远程有新提交，先 Fetch 并核对差异，避免盲目覆盖。
- [ ] 给用户一个针对当天实际改动的 **Commit Summary + Description**（英文，推荐 Conventional Commits：`feat:` / `fix:` / `docs:` / `refactor:` / `test:` / `chore:`）。
- [ ] 将更新的 `docs/DEV_HANDOFF.md` 与代码一起 Commit + Push（当前文件首次创建时也须提交）。

### 下次用户只需说

> **继续开发 CoupleJudge。先读取 GitHub `ccczzzh/CoupleJudge` 的 `main` 和 `docs/DEV_HANDOFF.md`，从上次停下的 Step 继续，每次只做一步。**

---

**说明**：交接 MD 是轻量“项目进度/待办索引”，不是代码备份、数据库或秘密配置；以 GitHub 最新代码与用户当次实测情况为准。建议以后固定维护仓库内的 `docs/DEV_HANDOFF.md`，利用 Git 历史保留每日版本，而不是每天新建不同文件名。
