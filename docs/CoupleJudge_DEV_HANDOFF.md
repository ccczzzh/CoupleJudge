# CoupleJudge「更连接」— 开发交接与下次工作提醒

> **更新日期：2026-10-17（英国时间）**  
> **最新完成节点：Step 6.77.4**（爱情银行历史记录跳转，Android 预览真机验证成功）  
> **下次建议节点：Step 6.78.1**（另一位用户 iPhone 的爱情银行只读验收）  
> **仓库：** `ccczzzh/CoupleJudge`（私有）  
> **本文件在本地应覆盖：** `docs/CoupleJudge_DEV_HANDOFF.md`  
> **版本说明：** 2026-10-17 当天的代码及算法设计先保存在用户 Windows E 盘，**尚未确认 Commit 或 Push 成功**。GitHub `main` 上的旧交接文件仍停留于 Step 6.70；远程代码不一定包含本文列出的本地修改。下次先核对实际 GitHub 最新提交与本地工作区。

## 0. 下次接手必读

1. 用户偏好：使用 Windows + Notepad++ + PowerShell/CMD + 微信开发者工具；**一次只给一个小步骤**，给明确的完整文件路径，等待用户确认或截图。不要一次提供大量修改指令。
2. **不要重复**已经通过的双账号登录、情侣绑定、提出方案、异议修订和共同认可测试，除非回归测试有必要。
3. 产品价值：**促进理解和共同商量，不判断输赢，不替用户决定**。只有 `mutually_confirmed === true` 才是双方共同认可；`decision.status === 'completed'` 只是有人上报了结果。
4. 密钥、`.env`、微信 AppSecret、真实用户的私密决策内容和本地 SQLite 数据库文件不得提交到 GitHub。私有仓库也不用于存储业务隐私数据。
5. 用户说“今天结束”“今天就到这里”时：整理成果和下一步，更新本文件，提供英文 **Commit Summary + Description**，提醒用户 GitHub Desktop **Commit 后 Push**，并核对推送成功，不能将“本地保存/编译成功”视为已推送。
6. 通过 GitHub 连接读取 `ccczzzh/CoupleJudge` 时留意：今天的本地变更在 Push 前不会出现在远程 `main`。涉及不同版本时以用户本地实际编译和真机截图为准，发现差异明确告知。

## 1. 项目概要和运行方法

- **应用**：CoupleJudge「更连接」，双人共同决策微信小程序；技术栈 Taro 4 + React + TypeScript、FastAPI + SQLAlchemy + 本地 SQLite。
- **Windows 项目根目录**：`E:\Code\Unity Hub\Code\CoupleJudge`
- **前端目录**：`E:\Code\Unity Hub\Code\CoupleJudge\frontend`
- **真实测试设备**：一加 OnePlus Android 和 iPhone iOS，两个不同的微信账号；两人已完成情侣绑定。微信开发者工具真机调试每次只连一台设备。
- **后端启动（PowerShell，窗口保持运行）**：
  ```powershell
  cd "E:\Code\Unity Hub\Code\CoupleJudge"
  & ".\backend\start-dev.ps1"
  ```
- **Taro 启动（另外的 CMD/PowerShell 窗口）**：
  ```powershell
  cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
  npm.cmd run dev:weapp
  ```
  等待 `Webpack Compiled successfully` / `Watching...`。微信开发者工具打开已有 `frontend` 项目（`miniprogramRoot: dist/`），不要新建小程序。
- **本地配置**：`backend/.env` 与 `frontend/.env.development` 不提交；局域网 IP 可能变化。正式部署 HTTPS、备案/合法域名、数据安全与托管数据库仍未实现，暂不抢占 1.0 功能测试主线。

## 2. 2026-10-17 实际完成和验证的内容

| 功能 | 当前状态 | 已获得的证据/注意事项 |
| --- | --- | --- |
| Step 6.71 注册最终决定页面 | ✅ 本地编译及页面可达 | `frontend/src/app.config.ts` 注册 `pages/decision-outcome/index` |
| Step 6.72 建议页导航 | ✅ 可进入最终决定页 | `frontend/src/pages/decision-recommendation/index.tsx` 增加跳转 |
| Step 6.73–6.75 初始结果/单方确认 | ✅ Android 真机 | 测试决策「看定音」结果 V1 为方案 A（测试文本 `gtx`）；一加确认后 1/2，iPhone 独立状态未回应 |
| 简化确认 UX | ✅ 本地编译、后续修订验证 | 提交/修订者直接计入本人认可，删除多余二次确认点击；另一半仍须独立表态；出错需允许安全补记 |
| Step 6.75.3–6.75.4 异议同步 | ✅ Android/iPhone 真机 | iPhone 对 V1 提出不同意见，Android 读取到异议，仍是 1/2，没有虚假显示达成共识 |
| Step 6.76.1 修订客户端 API | ✅ 本地 Taro 编译 | `frontend/src/services/decision-api.ts` 接入 `POST /api/v1/decisions/{case_id}/outcome/revision` |
| Step 6.76.2–6.76.5 修订页面与提交 | ✅ Android 真机 | `frontend/src/pages/decision-outcome/index.tsx` 展开修订表单；原结果提出人把 V1 A 修订为 V2 B；修订后提出人自动确认，1/2 |
| Step 6.76.6–6.76.8 新版本同步/共同认可 | ✅ Android+iPhone 真机 | iPhone 读取 V2 B 且自身未回应，然后明确认可；两部设备均显示 `2/2`、`双方已共同认可这份结果` |
| Step 6.77.1–6.77.3 爱情银行 | ✅ 本地编译、Android **预览**真机 | `frontend/src/pages/love-bank/index.tsx` 从真实后端读取：累计 1、采用 A 0、采用 B 1、最近30天 1；历史里有「看定音」、方案 B、版本 2、日期 2026-10-17 |
| Step 6.77.4 爱情银行历史跳转 | ✅ Android **预览**真机 | 点击「查看这次决定」成功返回 `看定音` 最终决定页；V2、B、`2/2` 与共同认可一致 |
| 爱情银行旧记录归档 | 🟡 未直接核查底层归档表 | 从 UI 已验证仅累计一次且新版正确；仍需单独核对 `OutcomeReviewArchive`/`OutcomeRevision` 数据是否符合预期，不要声称 SQL 归档已人工验证 |
| Android 「真机调试」白屏 | ⚠️ 未解决；存在可用替代方式 | Taro 编译成功、电脑模拟器正常；Android 真机调试曾卡加载/白屏，模拟器 Console 无明显致命错误；Android 微信 **「预览」扫码则运行正常且真实 API/爱情银行可用**。下次如需调试可先用预览验证，之后再单独排查真机调试链路 |
| 关键词加权随机推荐算法 v0.1 | 📄 设计文档，**未写入后端** | 100 个关键词、10 类、基础分10、独立词命中+0.1、不同类别+0.5、完全无匹配+0.01、总加分最多5，权重归一化后随机抽 A/B；否定语义不能正向计分 |

**注**：算法里的百分比是抽取权重，不是“哪位用户正确”的概率。双方仍有权提出异议、修订或选择其他方案；版本 1.0 尚未把此算法接入推荐服务。当前共同建议仍是规则模板 `rules-v1`。

## 3. 当天本地可能发生改动的文件（提交前逐个核对）

请以 **GitHub Desktop Changes** 实际显示内容为准，不能仅凭本表推断工作区每个文件都已改变：

- `frontend/src/app.config.ts` — 注册最终决定页面。
- `frontend/src/pages/decision-recommendation/index.tsx` — 从建议页进入最终决定。
- `frontend/src/pages/decision-outcome/index.tsx` — 简化本人确认、异议后修订表单、保存新版本并重新确认。
- `frontend/src/services/decision-api.ts` — 修订 API 客户端及类型。
- `frontend/src/pages/love-bank/index.tsx` — 真实爱情银行统计、历史、查看决定。
- `docs/ideas/CoupleJudge_Keyword_Weighted_Random_Recommendation_v0_1.md` — 关键词加权随机建议设计；**仅文档**。
- `docs/CoupleJudge_DEV_HANDOFF.md` — 用本文件更新原交接文档；不要同时创建另一个重复的 DEV_HANDOFF 文件。

以上前端文件分别已经由用户报告 Taro 编译成功，完成了上述范围内的实机/预览验收。**本轮没有要求用户改写现有 FastAPI 结果修订和爱情银行后端服务**。

## 4. 下次只从一个小步骤开始

**Step 6.78.1 — iPhone 验证爱情银行只读同步**。

先确保后端和 Taro 正常运行，使用 iPhone **预览** 或可工作的真机模式，打开「爱情银行」：只检查是否同样显示累计 **1 次**、**方案 B 1 次**、历史「看定音 V2」。请用户提供截图。先不要创建新 Case、不要再次写入已有结果，也不要立即改变算法。

**随后按优先级逐步安排**（每次仍仅给一个步骤）：

1. 个人独立反馈的前端入口、反馈幂等和满意度隐私验证（后端有 `/outcome/feedback`，前端接入状态需要核对）；不要把主观反馈公开给另一半。
2. 结果修订存档记录的后端数据库只读核验；已有共同认可案例的异常和边界情况测试（重复提交、离线恢复、未授权访问）。
3. 如果用户希望，把设计文档的关键词加权随机抽取规则编写为独立可测试的 FastAPI 服务，保持原共同决定和同意机制不变；重点处理同义词、否定句、重复计数、截断与可追溯随机结果。
4. Android 真机调试白屏问题单独定位；此前微信「预览」是可用的，不要先清空登录、数据库或重建工程。
5. 后续 UX、美观、隐私保护、正式 HTTPS 部署/上线流程。V2 水豚法官和 V3 多人/临时/匿名广场继续保持为未来创意，不混入 V1。

## 5. 今日收工：GitHub 提交建议

**Commit Summary**：

```text
feat: complete decision revisions and Love Bank integration
```

**Commit Description**：

```text
- Simplify final outcome submission with automatic reporter confirmation.
- Add outcome revision flow after partner disagreement.
- Preserve independent consent and reconfirmation across revisions.
- Integrate Love Bank statistics, insights, history, and outcome navigation.
- Verify the complete decision flow on Android and iPhone.
- Document the keyword-weighted random recommendation algorithm v0.1.
```

**建议本地收尾顺序**：

1. 把本文件覆盖保存至 `E:\Code\Unity Hub\Code\CoupleJudge\docs\CoupleJudge_DEV_HANDOFF.md`，并确认 `docs\ideas\CoupleJudge_Keyword_Weighted_Random_Recommendation_v0_1.md` 已存好。
2. GitHub Desktop 选择正确的私有仓库 `ccczzzh/CoupleJudge`，在 **Changes** 检查实际改动和是否有意外删除。
3. 检查**绝对不要纳入** `backend/.env`、`frontend/.env.development`、`backend/instance/*.sqlite3`、密钥、访问令牌、真实个人陈述、无关临时文件或缓存。
4. 使用上述英文 Summary 和 Description，点击 **Commit to main**（这是本地提交）。
5. 然后点击 **Push origin**，等待推送成功并确认同步。未执行 Push 前，新代码不会出现在远程 GitHub 上。
6. 若发现冲突、包含敏感文件或大量非预期改动：停下来检查，**不要盲目 Push**。

---

**新聊天的开场建议**：

> 继续开发 CoupleJudge「更连接」。先读取私有仓库 `ccczzzh/CoupleJudge` 最新 `main` 和 `docs/CoupleJudge_DEV_HANDOFF.md`。上一轮到 Step 6.77.4（爱情银行历史记录跳转测试成功）；从 Step 6.78.1（iPhone 验证爱情银行同步）开始。请一次只给我一个可执行的小步骤。
