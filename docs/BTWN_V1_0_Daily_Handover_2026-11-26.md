# 之间 · BTWN / CoupleJudge — 2026-11-26 收工交接

日期：2026-11-26（Europe/London）  
仓库：ccczzzh/CoupleJudge · main  
状态：**C3.8 Parser 修复及本地模拟器功能验收 PASS；修复后双真机及精确 B4 候选整合 PENDING；G02_S2_P0_OPEN | F5C2_READ_TIMING_RISK_OPEN | V1_NO_GO**。

本次仅提交交接、TODO 与归档 Markdown，不代表本机未提交源码已上传。证据分为用户实测、Codex 报告和已有复用库记录；本次未独立复跑。整体进度沿用 11-25 约 86% / 核心约 93% 的历史估算，暂不重新量化。

## 1. 今天较早的 B4/C 候选进展

依据 [复用库 INDEX](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/INDEX.md) 已有 2026-11-26 记录：

- B4.9B6C-R1 Docker/Linux/MySQL/Nginx/TLS 本地联合验收 PASS（隔离环境）。
- B4.9B6D：双设备局域网 HTTP、临时 TLS 诊断、Tailscale 私有 HTTPS、内部 MySQL 初始化及 9 项迁移（15 张空表）、隔离业务栈、微信凭证预检及受控注入、独立真机构建及认证路径受控接入。各步骤范围详见已有记录；不等于生产批准。
- C1 双真机真实微信登录及只读审计；C2 真实情侣绑定；C3.1–C3.7 决策路径、邀请、双方提交、Quick 推荐、最终选择/独立确认、个人反馈 UI 隔离、结构化条件输入等限定验证。详细证据在复用库；不替代 API 隐私或最终版本回归。
- [C3.8 原始 OPEN 记录](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/categories/testing/candidate/CoupleJudge/C3_REAL_DECISION_WORKFLOW/VALIDATION_C3_8_OPEN.md)：此前真机 10 PASS、1 N/A、1 FAIL；提醒一致性失败，未触发的冲突分支不能记 PASS。保留原记录。

## 2. 晚间实际修复及证据（本机 main 工作树 / development 构建）

| 项目 | 结果与边界 |
|---|---|
| 数据库只读审计 | 1 个 completed structured case、2 条约束、规则 rules-v2.1-random、strategy option_b_feasible、选中 B、推荐已保存、正向提示 True、冲突提示 False、旧 UI parser match False；退出 0，无私有标识符打印。|
| 根因 | 前端 readSavedRandomDisplay 仅匹配“。提醒：”且只取一句；后端正向文案无此开头，导致已识别方案却丢失提醒。可行性 strategy 不是实际抽中方。|
| Parser 最小修复（Codex 报告） | 保留完整尾文，正向/冲突/未知提示兼容，正文边界不明则原样展示；保留身份、安全分流、旧版兼容和服务端保存结果。不重新抽取、不改变规则、权重或数据库。新增 15 项模拟测试；相关后端结构化 8 + 安全 23 = 31 PASS，全量后端未跑。|
| 初次独立构建失败 | parser-fix-1d90fd47-4a23-45e9-8241-bbc7856a11cc 构建成功但 3.18.1 白屏，common.js module 6517 process is not defined，首页未注册。|
| Runtime 根因及修复（Codex 报告） | api-config.ts 引用 process.env.TARO_APP_API_BASE_URL；未指定模式时 Taro 默认 production，缺少 API 地址，引用未被编译替换。既有配置隐患非 Parser 引入。config/index.ts 必需配置检查及 Taro env 静态替换；新增显式模式独立构建脚本和 4 项测试；不加全局 polyfill、不手改 dist。|
| 自动化与构建 | 前端 20/20（15 Parser + 原合同 + 4 环境），本机主工作树 TypeScript 97→96 条既有诊断，新增 0，仍未通过；勿与此前 B4 候选独立 typecheck PASS 混淆。构建通过，15 JS 文件未发现残留 process 属性引用，缺 production 配置退出 1；隔离 3.18.0 首页渲染通过。|
| 3.18.1 模拟器实际启动 | 用户截图显示首页正常，原 process/页面未注册错误不再出现。先遇合法域名限制，再遇 ERR_CONNECTION_REFUSED。|
| 环境恢复 | 开发工具关闭域名/TLS 校验（仅本地）；本机 IP 未变，8000 无 listener；启动原 backend/start-dev.ps1，监听 0.0.0.0:8000，两地址 /health HTTP 200，phase step22_9_7-wechat-auth。重新编译后微信登录成功，会话保存，已连接另一半，0 红色错误、4 非阻塞警告。|
| Structured Decision 模拟器 | 用户确认 7/7：旧记录存在、B 不变、正文正确、我的/另一半标签正确、小提醒显示、正向完整、重进不重抽。另确认小提醒符合填写条件；未提供独立冲突案例明确数据/两端截图，继续单列待验证。|
| Quick Decision 模拟器 | 用户确认 8/8：双方提交、生成、选中方案、身份、无无关结构化提示、重进不变、历史保存、无新增红错。|

## 3. 明天第一件事（2026-11-27）：保护本地修复并开始修复后双真机验收

1. 开机先按 CJ-STD-001 保留本机修改和旧构建。根目录 E:\Code\Unity Hub\Code\CoupleJudge；执行 git status --short、git diff --check、git fetch origin，核对 docs-only 远端更新与本机修改；**不要 reset/clean、覆盖未跟踪文件或强制 pull**。审查并保全下面 5 个本地修复文件（例如本地受控 checkpoint/补丁，含未跟踪新增文件），不包含密钥、数据库、依赖、构建目录。当前交接未提交业务源码。
2. 恢复原开发后端：根目录运行 & ".\backend\start-dev.ps1"；另一个窗口检查 http://127.0.0.1:8000/health 和 http://<当前局域网IP>:8000/health，均 OK 才继续。确认所用数据库及身份与目标案例一致，不重新建库/重抽。不要把本地开发库与 B4 隔离 MySQL 混淆。
3. 使用 frontend/dist/runtime-fix-zg69xV（已实测 3.18.1）复核启动；需要重建时在 frontend 执行 node scripts/build-weapp-isolated.cjs development，明确环境及新的独立目录。记录 hash、环境及实际基础库。若设备无法访问本地 HTTP，走之前已验证的私有 HTTPS 合法测试域名方案，确认目标为正确测试栈、权限受控；不绕过正式 TLS/域名校验。
4. **iPhone + Android、两个独立微信账号、同一精确修复版本**：先读原来已保存的 B 案例，双方方案/提醒内容一致，身份标签各自正确，重进结果不变；创建专用冲突样例（两方案均超双方预算，任一抽中必提示），记录双方实际提醒及只读审计；再做 Quick Decision、启动/登录/情侣关系、页面导航、滚动、按钮、历史与无阻塞错误。若早期 C3.8 Case 002 属于 B4 候选而非当前开发库，不混用；将修复受控移植至精确 B4 候选并在该栈复验，保留原案例及证据。
5. 所有验证明确 PASS/FAIL/NOT EXECUTED；仅在候选整合、安全回归及审核通过后批准业务提交，不自动部署。C3.8 真机失败记录不能由模拟器结果直接关闭。

## 4. 本地文件与复现

| 文件/产物 | 状态 |
|---|---|
| frontend/src/pages/decision-recommendation/index.tsx | 本机修改，生产代码 +4/-1（报告） |
| frontend/tests/test_saved_random_display.cjs | 新增 128 行（报告） |
| frontend/config/index.ts | 本机修改 +9/-1（报告） |
| frontend/scripts/build-weapp-isolated.cjs | 新增 26 行（报告） |
| frontend/tests/test_build_environment.cjs | 新增 58 行（报告） |
| frontend/dist/runtime-fix-zg69xV | 当前可运行开发产物，未上传 |
| Development/、Testing/ | 既有本机未跟踪目录，保留 |
| Git | 当晚报告业务修改未提交/推送/部署，git diff --check PASS；未独立检查本机 |

源码审计使用 git --no-pager show HEAD:<path>、Get-Content -Encoding UTF8、Select-String。git grep 只查跟踪文件，不能用空结果证明本机审计脚本不存在。网络排错顺序：域名限制→IP/listener→TCP→health→登录→业务 UI。

## 5. 发布门禁与可复用资产

G02-S2/F5C2 正式关闭待独立安全审核；B4.9B7、B4.10、最终 MySQL/迁移备份恢复、G02–G05、18766 弱网双 POST、完整 E2E、合规运维、正式 HTTPS、全量回归及 RC 签核仍待完成。96 条主工作树 TS 诊断需分类审计。不得从本次专项 PASS 推导整体发布 GO。

可复用经验收录于 [Reusable-tools-and-code-files](https://github.com/ccczzzh/Reusable-tools-and-code-files/blob/main/INDEX.md)：Parser 无损兼容、显式构建模式与 fail-fast、Windows 只读网络预检、分层验收及日终交接。新增通用参考未独立验收，按 candidate 管理；本机新增源码尚不能直接读取/归档，明天按 RDC-STD-001 脱敏核验后导入，保留版本及 hash。

## 6. 新对话开场白

> 继续 CoupleJudge。先读 main 的 TODOLIST.md 及 2026-11-26 handover。今晚 Parser 和 Runtime 修复的本地模拟器通过（Structured 7/7、Quick 8/8）；本机业务改动未提交。先保护修复文件、恢复后端、对同一精确修复候选做 iPhone/Android 双账号正向与冲突提醒验收，并核对 B4 候选整合，不重复已通过的旧测试。G02_S2_P0_OPEN、V1_NO_GO。
