# CoupleJudge「更连接」— 最新开发交接文档

> **更新：2026-10-22｜依据：2026-10-21 夜间双账号真机测试记录及 GitHub `main` 代码核对。**  
> **最新完成：Step 6.80.15（Android 爱情银行累计到 2 次）。**  
> **下次第一步：Step 6.80.16 — iPhone 只读检查爱情银行是否同步为 2 次。**  
> 仓库：`https://github.com/ccczzzh/CoupleJudge`（私有）  
> **本文件是最新持续维护版本；** `docs/CoupleJudge_DEV_HANDOFF_2026-10-17.md` 是历史快照，`ss/` 是用户指定的归档目录，保留不动。

## 0. 下一次 ChatGPT 请先读这里

1. **先连接 GitHub `ccczzzh/CoupleJudge` 并核对最新 `main` 和实际文件。** 这份文档记录的是**用户本地已做且实际测试的最新状态**；在用户完成 GitHub Desktop Commit & Push 之前，远程 GitHub 可能仍是旧版。
2. **一次只让用户执行一个很小的步骤。** 用户 Windows + Notepad++ + PowerShell/CMD + 微信开发者工具；提供具体文件路径、完整可复制命令；等待截图或确认后继续。不要让新手一次修改多个文件。
3. **不要重复已验收的双人绑定和「看定音」测试**，除非做必要回归。不要破坏本地 SQLite 或重新提交已完成结果；避免重复 POST 生成建议与重复确认。
4. **`decision.status == "completed"` 不是双方认可。** 以 `outcome/reviews.mutually_confirmed == true` 为准；确认必须两个独立账号分别作出，不可自动替另一人同意。
5. 关键词推荐是 **100 词词典加权随机**，不是 LLM 语义理解、方案质量评价或谁输谁赢。保存的建议不能因刷新被重新随机。注意保留高风险事项的安全分流。
6. 本人反馈只允许本人查看 / 保存；勿泄漏另一半的 `satisfaction_score`。不要向 GitHub 上传微信 AppSecret、`.env`、SQLite DB、JWT 或真实私人提案。
7. 用户说「今天结束」：总结实际测试、更新本交接和 README、准备英文 Commit Summary/Description；指导 GitHub Desktop **先审查 Changes，再 Commit，再 Push**。不要声称完成了未执行的本地提交。

## 1. 环境与启动（关机后）

- Windows 根目录：`E:\Code\Unity Hub\Code\CoupleJudge`
- 前端目录：`E:\Code\Unity Hub\Code\CoupleJudge\frontend`
- 后端：FastAPI + Pydantic + SQLAlchemy + 开发 SQLite。
- 前端：Taro 4 + React + TypeScript，微信开发者工具使用现有 `frontend` 小程序，输出 `dist/`。
- 两部真机：**一加 OnePlus Android + iPhone iOS**，两个真实不同的微信账号，同一个情侣关系。
- `.venv` 在项目根目录；本地 `backend/.env`、`frontend/.env.development` 不能提交。

### FastAPI：PowerShell 窗口 A

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

窗口保持打开，看到 `Application startup complete.`。FastAPI 端口 `8000`。

### Taro：新 CMD/PowerShell 窗口 B

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

窗口保持打开，看到 `Webpack Compiled successfully`、`Watching...`。

### 微信开发者工具

- 打开原 `frontend` 项目，保持原 AppID；`miniprogramRoot=dist/`，别改构建产物。
- Android **真机调试**模式曾卡加载或白屏，但**预览**二维码可以正常打开并连本地后端；先用预览继续手动验收，后续单独定位调试连接。
- 若关机/换网络后 API 不通，先查电脑 IPv4 与 `frontend/.env.development` 的 `TARO_APP_API_BASE_URL`；修改该配置后重启 Taro。不要随意删除数据库/缓存来碰运气。

## 2. 实际完成的里程碑

| Step | 实际记录 |
| --- | --- |
| 6.71～6.75 | 注册最终决定页面；从建议页导航；一加提出结果并认可、iPhone 独立确认或异议，结果持久化和跨设备读取 |
| 6.76 | 「看定音」先 A 被认可，再 iPhone 异议；一加改为 B、结果 V1→V2，双方重新确认 **2/2** |
| 6.77～6.78 | 爱情银行页面接入真实统计/历史，两个账号确认第一个案例 **1 次**，历史跳转回结果 **2/2** |
| 6.79 | 独立个人反馈：iPhone 首案例 **5/5** / 愿意 / 已解决；一加首案例 **3/5** / 不确定 / 已解决；刷新持久化，互不覆盖 |
| 6.80.1～6.80.3 | 新模块 `keyword_weighted_random.py` 已保存本地；内置脚本自测 `PASS`，从 `app.services` 导入及计算测试 `PASS` |
| 6.80.4～6.80.5 | `schemas/recommendations.py` 允许 `keyword_weighted_random`；`services/decision_recommendations.py` 已在本地接入并成功由 FastAPI 热重载 |
| 6.80.6～6.80.10 | 新决策「关键词测试：周末吃哪家餐厅」由双账号分别填理由并首次生成真实推荐；A **11.80 分 / 52.44%**，B **10.70 分 / 47.56%**；实际随机抽中 **B** |
| 6.80.11 | 两部手机读取相同的已保存推荐文本、概率、匹配词与 `keyword-random-v0.1` 版本；不会刷新重抽 |
| 6.80.12～6.80.14 | 共同决定采用 B，结果 V1，双方认可 **2/2**；新案例私人反馈成功展示 |
| **6.80.15** | **一加 Android** 爱情银行累计 **2 次**，采用 A **0 次**，采用 B **2 次**；两条历史为「看定音」V2 与「关键词测试：周末吃哪家餐厅」V1。新案例一加私人反馈 5/5、愿意、解决状态未填写 |

**证据范围：** 上述为用户发送的 PowerShell / 小程序截图，以及部分由用户明确口头确认的状态。未进行服务器端全面安全审计或全量自动化回归；不要把单个正常场景的成功表述成所有情况都可靠。

### 爱情银行的已知数据

- 决策 1「看定音」：共同采用 B，**结果 V2**，记录日期 `2026-10-17`。
- 决策 2「关键词测试：周末吃哪家餐厅」：随机推荐 B，最终共同采用 B，**结果 V1**，记录日期 `2026-10-21`。
- 一加 Android 爱情银行共 **2 次**。**iPhone 的第二次累计仍待确认**，不要未经截图就标记为双机完全通过。
- 不要将这些具体测试 Case 的真正原始方案及理由推送到 GitHub 或公开日志；文档仅描述测试范围。

## 3. 关键词 v0.1 算法规格（不可擅自改）

100 个词 / 10 类，每方将「方案 + 理由」合并后独立计分。

```text
基础权重 = 10
每个有效且去重的关键词 = +0.1
每个有效且去重的类别 = +0.5
整份输入零命中 = +0.01（只加一次）
奖励最多加 5，总得分最多 15

Score_A = 10 + min(5, 0.1*N_A + 0.5*C_A)  # N_A>0
Score_A = 10.01  # N_A=0，B 同理
P(A) = Score_A / (Score_A + Score_B)
P(B) = 1 - P(A)
```

算法文件在本地：
`backend/app/services/keyword_weighted_random.py`

本次人工测试：A「便宜、离家近、好吃」= **11.80 / 52.44%**；B「好吃、新鲜」= **10.70 / 47.56%**；实际推荐 B。规则版本 `keyword-random-v0.1`。

注意：

- 随机结果保存后跨设备读取一致，**不是选最大权重**。
- 新版推荐不能覆写 `rules-v1` 的旧 Case；安全提示和相同方案优先于普通随机分支；结构化建议原有分支不得丢。
- 子串误匹配、长短语重叠、否定语境、异常网络、特殊输入和批量随机分布仍需专门测试。
- 现阶段匹配词、概率等解释主要存储在已有建议文字里；独立结构化元数据 / 审计存储尚未被确认实现，勿凭设计文档当作已开发。
- 设计来源：`docs/ideas/CoupleJudge_Keyword_Weighted_Random_Recommendation_v0_1.md`（文档原状态写“未接入”；实际本地现已接入，后续应独立更新文档状态或添加实现注记）。

## 4. 2026-10-21 本地改动与 GitHub 状态

**GitHub 上最后核对的远程 `main` Commit：** `1ff3a6f7a9a46db6d275bc1f3e0d63c4557be0c9`（旧提交）。2026-10-21 的新变更**尚未通过 GitHub 再次核对到已 Push**。

以下是今天曾让用户编辑/下载/保存的文件，应在 GitHub Desktop **Changes** 按实际状态核对（不代表每个文件都是未提交改动）：

```text
frontend/src/services/api-client.ts
frontend/src/services/decision-api.ts
frontend/src/pages/decision-outcome/index.tsx
backend/app/services/keyword_weighted_random.py       # 新文件
backend/app/schemas/recommendations.py
backend/app/services/decision_recommendations.py
README.md                                              # 本次生成的替换版
docs/CoupleJudge_DEV_HANDOFF.md                         # 本次新增的最新维护版
```

**保留、不擅自挪动：**

```text
ss/                                  # 用户指定历史归档
docs/CoupleJudge_DEV_HANDOFF_2026-10-17.md  # 旧日期快照
docs/ideas/CoupleJudge_Keyword_Weighted_Random_Recommendation_v0_1.md
README.en.md                         # 英文版当前可能落后，后续单独更新
```

**本地代码已经由用户确认启动 / 编译 / 真机运行，不等于 GitHub 远程包含这些修改。** 不能通过 GitHub 读取到新文件就假设用户一定已 Commit。

### 本次推荐 Commit 文案

**Summary**

```text
feat: integrate keyword-weighted recommendations and private feedback
```

**Description**

```text
- Integrate the 100-keyword weighted random recommendation engine into FastAPI.
- Apply base weight 10, +0.1 per unique keyword, +0.5 per category, +0.01 fallback, and +5 bonus cap.
- Preserve one-time recommendation persistence and existing safety/structured-rule paths.
- Add private per-user outcome feedback and verified cross-account retention.
- Validate recommendation probability, mutual confirmation, and Love Bank history on real devices.
- Update the Chinese README and development handoff for the next testing step.
```

### GitHub Desktop 推送顺序（需要用户在 Windows 操作）

1. 使用 GitHub Desktop 打开本地 `E:\Code\Unity Hub\Code\CoupleJudge`（`ccczzzh/CoupleJudge`, `main`）。
2. 查看 **Changes**；确认仅预期改动，**特别检查任何异常删除 / 重命名**。不要把 `ss/` 里的归档“修复”到别处。
3. 检查不包含 `backend/.env`、`frontend/.env.development`、`backend/instance/`、`*.sqlite3`、令牌、微信密钥、真实个人数据或缓存。
4. 粘贴 Summary / Description，**Commit to main**（本地），然后 **Push origin**（远程）；确认成功。
5. 如果显示远端 ahead、conflict 或敏感文件被暂存，**停止操作先审查**，不要 Force Push。
6. Push 后重新用 GitHub 接口核对最新 SHA、README、交接文档、新关键词服务/Schema，再标记“已推送”。

## 5. 下次开始：Step 6.80.16（只做这一件事）

**用 iPhone 上的另一位微信账号，打开 `更连接 → 爱情银行`，点击刷新。**

预期：

- 已珍藏的共同选择：**2 次**。
- 采用 A：**0 次**；采用 B：**2 次**。
- 最近 30 天：**2 次**。
- 历史同时包含「关键词测试：周末吃哪家餐厅」V1 和「看定音」V2。

只做**读取检查**，不要重复创建推荐、确认或提交反馈。如果不一致，先收集截图与 FastAPI `GET` 日志，排查网络/账户/缓存。

### 此后建议优先级

1. 关键词否定句、分词、重叠短语、无匹配、批量概率采样，以及安全拦截分支的自动化回归。
2. 既有 `rules-v1`、V2 结构化规则与新推荐策略之间的后端回归；额外测试相同方案、重复 POST、并发生成、数据持久化和授权。
3. UI 文案优化：当前部分已确认结果仍显示「已提出不等于双方同意」，不够直观，可按 `mutually_confirmed` 调整。
4. iPhone 与 Android 真机差异、Android 真机调试白屏问题独立排查。
5. 生产域名 / HTTPS、数据库迁移、隐私政策、删除权利、日志脱敏、安全审计、备份恢复与微信审核；V2 水豚和 V3 社区创意暂不抢占 V1 主线。

### 下次开启新聊天的提示

> 请继续开发 CoupleJudge「更连接」。先读取 GitHub 私有仓库 `ccczzzh/CoupleJudge` 的最新 `main`、`README.md` 和 `docs/CoupleJudge_DEV_HANDOFF.md`，确认是否已经推送今天的本地更改。上一轮结束于 Step 6.80.15；从 Step 6.80.16（iPhone 只读验收爱情银行第二次累计）继续。使用 Windows + Notepad++，一次只给我一个小步骤；不要修改 `ss/` 历史归档。
