# GitHub 更新说明 — 2026-10-23 / 之间 BTWN

> 以下是**准备好的提交内容与同步清单，不表示 GitHub 已经提交或推送**。整理时远程 `main` 的 README/TODOLIST 仍停留在 2026-10-22、Step 6.80.18，今日实际开发已到 Step 6.80.27。务必先用 GitHub Desktop / `git status` 对照本地最新文件，防止上传旧代码或者意外覆盖。

## A. 建议 GitHub Desktop Summary（英文，复制一行）

```text
feat: complete BTWN dual-device MVP refinements through 6.80.27
```

也可以用中文：

```text
feat: 完成之间 BTWN 双机决策优化与安全加固（至 6.80.27）
```

## B. GitHub Desktop Description（可直接复制）

```text
Brand / UI
- Adopt user-facing brand 之间 / BTWN; retain the original heart logo and pastel UI.
- Polish home navigation, profile, recommendation, and proposal screens.
- Add quick proposal mode with optional expandable budget/time/feature constraints.
- Simplify random advice copy; keep technical weights internal and surface gentle constraint warnings.
- Compress logo from 335.2 KB to 28.8 KB, resolving WeChat real-device upload size error 80051.

Decision workflow
- Add foreground global decision invitation alerts with accept/decline actions.
- Route accepted recipients directly to their own proposal form.
- Enforce server-side safety checks before outcome submission.
- Retain safety_support routing and prevent ordinary random/final-outcome UI for risk cases.
- Update structured recommendation to rules-v2.1-random: constraints warn but do not automatically disqualify either option.
- Preserve once-only persisted recommendations and mutually confirmed Love Bank semantics.

Validation
- Python unittest: 192/192 passed (47.969s); includes 6 safety-outcome and 8 structured-random new tests.
- Android/iPhone verified matching persisted structured-random and quick-mode recommendations.
- Validated safety warning UI, proposal form layout, global invitation responses and real-device debugging.
- Read-only SQLite check confirmed creator can be Partner B and option A mapping is correct.

Docs
- Refresh README.md, TODOLIST.md, docs/CoupleJudge_DEV_HANDOFF.md to 2026-10-23 / Step 6.80.27.

Known limitations
- Development preview only, not publicly deployed; HTTPS, production DB, data deletion/exports, privacy policy, and WeChat release review remain outstanding.
- HTTP-level safety bypass, old-token revocation, concurrent writes, and weak-network E2E need further verification.
- Foreground polling is not a push notification.
```

**注意：** Description 应仅陈述你实际勾选并提交的源码。若某些文件没在本次 Commit 里，推荐拆分为“代码功能 Commit”和“文档 Commit”，避免声称未上传的文件已经上传。

## C. 文档单独提交方案（如果源代码已分批提交）

**Summary**

```text
docs: refresh BTWN README, roadmap and handoff to step 6.80.27
```

**Description**

```text
- Rename documentation branding to 之间 / BTWN without renaming the repository or APIs.
- Record verified milestones 6.80.19–6.80.27 and 192/192 backend unit tests.
- Document Android/iPhone checks, global invitation alerts, safety outcome guard, quick/structured random, and resolved 2 MB upload issue.
- Prioritize Step 6.80.28 user-facing A/B clarity plus pre-release security and privacy gates.
- Clearly distinguish local testing, commit, push, and public release.
```

## D. 建议纳入提交的源代码（仅在本地实际 Changes 中存在且已验收时）

```text
frontend/src/app.ts
frontend/src/app.config.ts
frontend/src/pages/index/index.tsx
frontend/src/pages/profile/index.tsx
frontend/src/pages/my-proposal/index.tsx
frontend/src/pages/decision-recommendation/index.tsx
frontend/src/assets/couplejudge-logo.png
backend/app/services/decision_outcomes.py
backend/app/services/decision_recommendations_v2.py
backend/tests/test_decision_outcomes_safety_guard.py
backend/tests/test_structured_random_advice.py
backend/tests/test_step18_constraints.py
README.md
TODOLIST.md
docs/CoupleJudge_DEV_HANDOFF.md
```

**不要因为清单包含某文件就覆盖本地当前版本；若 GitHub Desktop 中看不到它，可能已经提交或被忽略，先排查，不必重做。** `frontend/src/services/api-client.ts`、`decision-api.ts` 及后端推荐主分流逻辑是已验收依赖，未经必要性核对不应擅改。

## E. GitHub 推送前安全检查

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
git status --short
git diff --stat
git diff --check
```

- **禁止提交**：`backend/.env`、`frontend/.env.development`、任何 AppSecret/Token、`backend/instance/` 下的 SQLite、真实私密聊天、`.venv/`、数据库备份、临时日志。
- **本次新增的本地 Logo 备份也不要提交**：`couplejudge-logo.original.png`、`couplejudge-logo.before-20kb.png`；只提交产品真正使用的 `frontend/src/assets/couplejudge-logo.png`。
- 避免把 `frontend/dist/`、`frontend/node_modules/` 等构建/依赖目录误加入版本管理；核对 `.gitignore` 是否覆盖。不要随意删除既有归档 `ss/`。
- 确认 `frontend/package.json` / project config 中若仍显示“更连接”属于后续文案清查，不等于新名字未在小程序 UI 生效。
- **Commit to main** 仅在本地建立提交；**Push origin** 才会同步远程。最后刷新 GitHub 私有仓库 `main` 核对 README、TODOLIST、交接与实际源码。

## F. PR / Release Notes 简版（中文版）

**本次更新：** 品牌升级为「之间 BTWN」；完善全局决策邀请、后端安全保护、双人独立方案提交、可选结构化条件和不因条件冲突直接否决的随机建议；简化普通推荐界面，保留安全独立提示；压缩 Logo 解决微信 2 MB 真机调试问题。**质量证据：** 192 项后端测试全部通过，Android/iPhone 双端推荐结果一致；通过数据库只读检查核实 A/B 方案归属与推荐显示一致。**下一步：** Step 6.80.28 消除 A/B 文字理解负担，继续安全/身份/并发/隐私与生产发布准备。**未上线**。
