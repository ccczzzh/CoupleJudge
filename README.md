<p align="center">
  <img src="./frontend/src/assets/couplejudge-logo.png" alt="之间 BTWN 双色爱心 Logo" width="132" />
</p>

<h1 align="center">之间 · BTWN</h1>
<p align="center"><strong>让理解比输赢更重要</strong><br/>一款帮助伴侣独立表达、共同商量并记录共同认可选择的微信小程序。</p>
<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

> **开发快照：2026-10-24（英国时间）｜最新完成：Step 6.80.38（专项验收）｜下一步：Step 6.80.39。**  
> **阶段：Development Preview / 本地与双设备内测，尚未正式公开发布。**  
> **测试事实：**最近一次**完整后端回归 195/195 OK（47.662s）**；随后新增三项登出令牌隔离 API 测试 **3/3 OK（0.142s）**。**包含新增用例的 198 项完整回归尚未执行，不能写作 198/198 通过。**  
> **同步边界：**文档依据已上传的本地源码、PowerShell 输出和设备截图编写；不代表所有本地源码已经提交、Push 或与 GitHub `main` 一致。  
> **产品方向更新（规划）：**新增会员/月年付与永久买断、猫咪法庭和趣味破局挑战、情侣空间/纪念日/打卡/照片墙的概念。**这些功能尚未实现**，详细设计见 [`docs/product/BTWN_PRODUCT_ROADMAP.md`](./docs/product/BTWN_PRODUCT_ROADMAP.md)。

## 目录

[项目定位](#overview) · [功能现状](#features) · [端到端流程](#flow) · [重要规则](#rules) · [技术结构](#tech) · [本地启动](#run) · [测试记录](#tests) · [API](#api) · [未来产品方向](#future) · [下一步](#roadmap) · [安全与提交](#security)

<a id="overview"></a>
## 1. 定位、品牌与产品原则

- **面向用户的品牌：**中文「之间」，英文 **BTWN**；唯一当前 Slogan：**「让理解比输赢更重要」**。
- **代码名继续保留：**GitHub 私有仓库 `ccczzzh/CoupleJudge`、项目文件夹 `CoupleJudge`、后端模块/数据库相关标识不因更名而直接改动。部分包描述或旧文档中仍可能含「更连接」，属于待逐项核对的品牌清理，不表示回退品牌。
- **视觉：**原有双色爱心 Logo、浅蓝/淡紫/柔粉、原版 UI 字体；首页「之间 / BTWN」左对齐。Logo 已压缩至约 **28.8 KB**，修复过真机调试时 2 MB 包体问题。
- **业务目标：**针对日常**低风险**共同决策，让伴侣独立提出方案与理由，得到一次供讨论的建议，自主记录结果，并由每人分别确认；只有 `mutually_confirmed=true` 的结果才计入爱情银行。
- **现有共同决策模式不进行事实裁判/心理治疗：**建议不是胜负、事实鉴定、双方同意或实际行动命令。A/B 是情侣绑定的内部身份，不等于性别、正确性或「谁发起邀请」。不通过历史让步次数、性别、私人满意度给随机概率加权。**未来另设的「猫咪法庭」仅作双方自愿的趣味判定，不能认定真实事实或强迫挑战。**
- **安全边界：**威胁、强迫、限制人身自由等疑似情境走 `safety_support`，优先提醒安全，不按普通情侣争执抽签或推动提交最终决定。规则为有限文本匹配，可能误报或漏报，不构成专业风险判断。

<a id="features"></a>
## 2. 目前已实现及验收的功能

| 模块 | 本地已验证范围 | 尚需处理 |
|---|---|---|
| 微信登录和情侣配对 | Android/iPhone 独立微信账号登录、绑定、会话恢复；退出页面操作正常 | 生产身份安全检查、账号注销/解绑/删除 |
| 登出会话撤销 | **Step 6.80.38：真实 FastAPI TestClient + 内存 DB 3/3**；登出后旧令牌访问 401、其他会话仍有效、再次登出 401 | 全套 198 测试合并回归、生产环境更多会话场景 |
| 发起/接收决策邀请 | 全局邀请弹窗、接受/婉拒、拒绝二次确认；接受后进入本人填写页 | 轮询限流、断网/后台恢复、竞态；前台约 15 秒检查不是系统推送 |
| 双方独立提案 | 每人填写自己的方案与理由；默认快速模式；高级条件手动展开 | 更细的草稿、键盘与长文本反馈 |
| 结构化条件 | 预算/币种、费用、时间/时长与必要条件；两端实测条件不满足仍抽取并提醒 | 单方条件缺失、退出高级模式、极端输入边界 |
| 一次性随机推荐 | 普通关键词加权随机与结构化随机，A/B 双端读取同一服务端已保存建议 | 同时点击、超时与重复 POST 压测 |
| 推荐 UI 与安全分流 | 突出方案正文与「我的/另一半的方案」，隐藏计算权重；安全页面无常规最终决定按钮 | HTTP 级安全绕过综合验证 |
| 最终结果和双人确认 | 提交人明确确认、另一半认可或提出异议；修订版本、双方重新确认、个人反馈 | 双端弱网/并发、修订新确认弹窗真实 E2E |
| 防误提交 | 首次提交默认为不选，按钮不可点；确认弹窗「再检查」可安全取消；修订弹窗隔离模拟 3/3 | 修订弹窗**真机/双账号交互**未验收 |
| 爱情银行 | 真实历史案例累计 **2** 次，共同采用 A=0、B=2；两设备一致，历史 2 条 | 真正上线后的备份、隐私与删除流程 |
| 决策记录列表 | 三列紧凑表格「名称 / 状态 / 查看详情」；展开式操作；最新在前、状态取服务器真实确认结果 | 多量分页、长标题/低端机、混合 DB 兼容 |
| 创建日期与旧历史排序 | 新建记录真实 UTC 创建时间；旧 `created_at=NULL` 在本地 SQLite 按 `rowid` 插入倒序；隔离测试 3/3 | 旧数据不能真实补日期；正式非 SQLite 数据库需独立排序策略 |

### 最近里程碑（2026-10-24）

| Step | 内容 | 实际证据 / 当前结论 |
|---|---|---|
| **6.80.28** | 推荐/最终决定改「我的方案 / 另一半的方案」，正文优先 | 微信开发者工具 + Android 双端相反身份正确，A/B 数据无错位 |
| **6.80.29** | 首次最终决定取消默认选项、确认前弹窗 | 用户实际操作：未选禁用；点击「再检查」返回，无主动提交 |
| **6.80.30** | 异议修订增加确认弹窗与写入锁 | Taro 编译通过；真实异议交互**未测** |
| **6.80.31** | 决策列表读取双方确认状态、修正旧提示 | 已显示「双方已认可」「等待确认」「待最终选择」等准确状态 |
| **6.80.32** | 三列紧凑列表、展开、时间修复、SQLite 旧记录按插入倒序 | 截图核对 8 条旧记录依序排列；新记录 UTC 日期 3 项隔离测试通过 |
| **6.80.33** | 详情入口按状态进入建议和结果 | 展开、推荐→结果、拒绝邀请详情、已认可版本 V2 + 2/2 + 个人反馈均通过只读验收 |
| **6.80.34** | 192 项全量后端回归 | **192/192 OK，49.289s** |
| **6.80.35** | 新决策日期、旧记录排序、分页隔离测试 | **3/3 OK，0.059s** |
| **6.80.36** | 将日期新增测试合并全量回归 | **195/195 OK，47.662s** |
| **6.80.37** | 异议修订弹窗的 JS 模拟隔离测试 | **3/3 PASS**；不等于微信真实操作验收 |
| **6.80.38** | FastAPI 退出/旧 Token 撤销隔离集成测试 | **3/3 OK，0.142s**；现阶段最终完成 Step |

早期核心里程碑包括：6.80.19 安全推荐 UI、6.80.20 全局邀请弹窗、6.80.21 安全场景服务端拦截、6.80.22–25 高级条件与快速模式、6.80.26 双端随机结果一致、6.80.27 SQLite 只读核对 A/B 方案归属，均已按对应范围完成验收。

<a id="flow"></a>
## 3. 双人共同决策全流程

```text
微信账号 A / B 独立登录与建立情侣关系
         ↓
一方发起决策邀请 → 另一方接受或婉拒
         ↓
双方分别提交本人方案/理由（高级条件可选）
         ↓
服务端只生成并保存一次推荐
         ├─ 疑似安全风险：安全支持，不进入普通随机结果流程
         ├─ 双方提案相同：共同选择，不制造虚假胜者
         └─ 普通/结构化：关键词加权随机 + 必要时条件提醒
         ↓
双方商量 → 一方主动选择并确认提交最终结果
         ↓
另一方独立认可或提出异议
         ├─ 异议：原结果提交者修订版本，双方对新版重新确认
         └─ 双方确认 2/2：mutually_confirmed=true
         ↓
爱情银行汇总 + 各自独立、私密的感受反馈
```

**数据语义必须保持不变：**`decision.status='completed'` 只说明有人上报最终结果；不能据此认为双方同意。`mutually_confirmed` 才表示共同认可。前端「我的方案/另一半」通过登录身份对应 `couple.partner_a_id / partner_b_id`；发起者 `created_by` 不能替代 A/B 身份判断。历史推荐读取 `GET`，不得重复 POST、重新抽签或改写旧版本。

<a id="rules"></a>
## 4. 推荐及历史排序规则

**关键词随机：**基础权重为 10，命中不同有效关键词每项加 0.1，不同类别额外加 0.5，奖励上限为 5；没有有效命中时使用 10.01。`P(A)=S_A/(S_A+S_B)`。这只是随机抽取过程，不是关于方案质量、公平、关系健康或概率正确性的证据。普通界面不公开细粒度权重，后端仍保留可审计的解释。

**结构化随机：**预算、耗时或必要条件不满足时显示提醒，但不自动排除 A/B；安全风险判断仍优先于随机逻辑。两端读取的是同一份持久化结果。若双方文本方案一致，则不制造所谓随机胜者。

**历史记录时间：**

- 新记录：2026-10-24 改动后由后端创建时写入 **UTC** 到既有 `created_at` 列；数据库此列不携带时区标识，约定值为 UTC。
- 已有开发数据库 8 条旧记录 `created_at` 均为 `NULL`，不推断真实日期，不运行危险回填；仅在当前 SQLite 本地开发库中按 `decisions.rowid DESC` 显示插入顺序。
- API 必须先排序、后分页；前端不可使用随机 UUID 再排序，否则会抵消后端顺序。
- SQLite `rowid` 不等于跨数据库的长期时间戳。迁移正式 PostgreSQL 等数据库之前，需独立设计旧数据顺序/迁移方案。

<a id="tech"></a>
## 5. 技术栈与目录

| 层 | 实现 |
|---|---|
| 小程序 | Taro 4 + React 18 + TypeScript + SCSS；微信开发者工具编译 `frontend/dist/` |
| 服务端 | FastAPI + Pydantic + SQLAlchemy；独立微信会话鉴权 |
| 开发数据库 | SQLite，`backend/instance/couplejudge_dev.sqlite3`；本地真实数据，严禁随意重建 |
| 脚本与测试 | Windows PowerShell、Python venv、`unittest`、Node.js 隔离测试 |
| 仓库 | 私有 `ccczzzh/CoupleJudge`，代码目录沿用旧名 |

```text
CoupleJudge/
├── README.md                        # 简体中文（本文件）
├── README.en.md                     # English documentation
├── TODOLIST.md                      # 全部优先级和验收任务
├── docs/CoupleJudge_DEV_HANDOFF.md  # 开发交接，下一次从这里继续
├── frontend/
│   ├── src/app.ts                    # 前台邀请检查
│   ├── src/app.config.ts             # Tab / 页面路由
│   ├── src/pages/index/             # 首页：之间/BTWN
│   ├── src/pages/decisions/         # 紧凑历史列表
│   ├── src/pages/my-proposal/       # 快速/高级条件填写
│   ├── src/pages/decision-recommendation/
│   ├── src/pages/decision-outcome/
│   └── src/services/              # 决策、情侣关系、鉴权 API
├── backend/
│   ├── app/api/decisions.py         # 时间与 SQLite 历史排序
│   ├── app/api/auth.py              # 退出会话撤销
│   ├── app/dependencies.py          # 服务端 Token 验证
│   ├── app/services/              # 规则与安全保护
│   └── tests/
│       ├── test_decisions_dates.py
│       └── test_logout_revocation.py
└── .venv/                           # 不提交
```

<a id="run"></a>
## 6. Windows 本地启动、检查与关闭

项目位置：`E:\Code\Unity Hub\Code\CoupleJudge`。

**先检查 8000 端口，避免重复启动不同环境的 Uvicorn（历史上曾因此出现 503）：**

```powershell
Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
  Select-Object LocalAddress, LocalPort, OwningProcess
```

**终端 A（FastAPI）：**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

正常会看到 `Application startup complete.`。**终端 B（Taro）：**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

正常看到 `Webpack Compiled successfully` / `Watching...`。微信开发者工具载入原有 `frontend` 项目，`miniprogramRoot = dist/`；代码应改 `src/`，**不要手动覆盖 `dist/`**。结束时在两个终端分别 `Ctrl+C`。

局域网真机需 `frontend/.env.development` 的 `TARO_APP_API_BASE_URL` 指向 Windows 当前局域网地址 + `:8000`；之前曾为 `http://192.168.1.126:8000`，**只是历史示例**，不是必须继续使用的 IP。正式对外不能使用内网 HTTP；需要 HTTPS 与微信合法域名。

<a id="tests"></a>
## 7. 测试指令与证据边界

**在项目根目录运行完整后端回归（下次 Step 6.80.39 的第一件事）：**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
$env:PYTHONPATH = (Resolve-Path ".\backend").Path
& ".\.venv\Scripts\python.exe" -m unittest discover -s ".\backend\tests" -p "test_*.py" -v
```

**最近执行记录：**

- Step 6.80.34：192/192 OK（49.289s）。
- Step 6.80.35：创建日期隔离 3/3 OK（0.059s）。
- Step 6.80.36：**195/195 完整回归 OK（47.662s）**。
- Step 6.80.37：前端修订确认弹窗 JS 模拟隔离 **3/3 PASS**。不是双账号真实交互。
- Step 6.80.38：`test_logout_revocation.py` FastAPI `TestClient` 隔离 **3/3 OK（0.142s）**；包括旧 Token 401。
- **尚未验证：**包含 6.80.38 新增 3 项的全套 **198/198**。只有跑出 `Ran 198 tests ... OK` 才可将其标记通过。

测试可能显示 `httpx`/Starlette 的 deprecation warning；当前不影响专项测试结论，依赖兼容性应放入待办，不宜直接强制升级。

<a id="api"></a>
## 8. 主要 API（`/api/v1` 前缀）

| 方法 | 路径 | 用途 |
|---|---|---|
| POST | `/auth/wechat/login` | 微信 code 兑换 + 新应用会话 |
| POST | `/auth/logout` | 撤销当前 Token（旧 Token 401 已隔离实测） |
| GET | `/couples/me` | 当前活跃情侣关系与 A/B 身份 |
| POST | `/decisions` | 发起决策邀请；新建时记录 UTC 时间 |
| GET | `/decisions` | 我的决策（按后端新→旧稳定排序及分页） |
| GET | `/decisions/{case_id}` | 读取本人有权访问的决策 |
| PATCH | `/decisions/{case_id}/proposal` | 提交本人方案/理由 |
| GET/POST | `/decisions/{case_id}/recommendation` | 读取持久化建议 / 首次生成 |
| GET/POST | `/decisions/{case_id}/outcome` | 读取 / 提出最终结果 |
| POST | `/decisions/{case_id}/outcome/confirmation` | 本人认可或异议 |
| POST | `/decisions/{case_id}/outcome/revision` | 提交带版本号的修订 |
| GET | `/decisions/{case_id}/outcome/reviews` | 本人可见的确认进度、聚合信息 |
| POST | `/decisions/{case_id}/outcome/feedback` | 保存本人的私人反馈 |
| GET | `/couples/{couple_id}/love-bank` | 爱情银行统计 |

具体路径、方法及错误码以当前本地 `/openapi.json` 和实际代码为准。外部客户端不可自由指定另一方的 `user_id` 来代替其操作。

<a id="future"></a>
## 9. 未来产品方向（规划，未开发）

BTWN 的长期愿景是：**让情侣不仅能一起做决定，还能通过趣味互动化解日常僵局，并在私人空间保存共同经历。** 现阶段优先完成 V1.0 的安全、稳定性和发布前验证，**以下不是已上线功能或确定的开发日期**。

| 方向 | 未来准备提供什么 | 核心约束 |
|---|---|---|
| **BTWN Plus 会员** | 月/年付、可选 AI 沟通建议额度、进阶挑战卡、回访/报告、空间主题和纪念册模板 | **计划一人付费、双方共享**；具体额度与价格待验证 |
| **永久买断版** | 一次购买永久解锁明确列出的功能、主题与内容包 | **不等于终身无限 AI 或无限云存储**；持续服务成本单列 |
| **猫咪法庭** | 双方自愿分轮表达；猫咪法官可趣味判 A/B 更有理、双方都有理或信息不足；轮数待设计 | 不作事实裁决；风险/胁迫进入安全支持，不用于惩罚或施压 |
| **破局挑战** | 石头剪刀布、搞怪表情、趣味家务协作、互相夸奖等卡片或小游戏 | **双方同意、可跳过/换卡/停止**；不得公开羞辱或强制执行 |
| **情侣空间** | 情侣专属首页、在一起的日子、共同时间线、爱情银行入口 | 双方私密权限与解绑后数据归属须先设计 |
| **纪念日 / 打卡 / 照片墙** | 自定义纪念日与提醒、共同习惯打卡、私密照片与回忆展示 | 打卡不作监控/惩罚；照片需考虑上传同意、存储配额、删除与导出 |

**商业模式建议：免费完整基础决策 + Plus 订阅 + 明确权益范围的永久买断。** 定价目前只是市场测试假设，未接入微信支付；购买者不应获得另一半的私密评分或独有资料，拒绝/退出讨论及基本隐私权利不得收费。AI 猫咪法官与深度沟通助手属于后续扩展，当前推荐仍是规则/词典驱动。

详细规划、商业权益边界、趣味挑战示例及可调整版本阶段，请查看 **[BTWN 产品路线图与商业模式（中文）](./docs/product/BTWN_PRODUCT_ROADMAP.md)** / [English product roadmap](./docs/product/BTWN_PRODUCT_ROADMAP.en.md)。未来应为收费权益、猫咪法庭及情侣空间分别撰写 PRD，而不是把未验证的产品细节塞进 README。

<a id="roadmap"></a>
## 10. 后续优先级

**下一步：Step 6.80.39（P0）——在保留新三项登录安全测试后运行完整 198 项后端回归。** 随后优先做 `safety_support` 的 **HTTP 级 409 拦截 + 非法状态不落库** 隔离接口测试，再补 IDOR/并发/弱网、修订弹窗双账号交互、单方高级条件边界。

**正式上线阻断：**生产 HTTPS 与微信合法域名；迁移正式数据方案、定期备份及恢复演练；账号注销/解绑与个人数据删除、导出、隐私政策；会话和日志安全、限流监控；两平台及弱网真实测试、微信审核。当前不具备正式公开发布的完整条件。

细节见 [`TODOLIST.md`](./TODOLIST.md) 与 [`docs/CoupleJudge_DEV_HANDOFF.md`](./docs/CoupleJudge_DEV_HANDOFF.md)。

<a id="security"></a>
## 11. GitHub 同步与安全原则

**禁止提交：**`backend/.env`、`frontend/.env.development`、AppSecret、访问令牌、真实私人话题内容、`backend/instance/` 的 SQLite/备份、`.venv/`、Logo 原始/中间备份、未审查的测试输出、`frontend/dist/` 或其它自动生成的大文件。

只用 **本地已运行的最新版源代码**作为提交来源；远程仓库 README 可能较旧，尤其用户已经验收的 `frontend/src/pages/decisions/index.tsx`、`decision-outcome/index.tsx`、`decision-recommendation/index.tsx`、`backend/app/api/decisions.py` 不应被旧的 GitHub 版本覆盖。

**Commit 是本地历史；Push origin 才是远程同步。** 本文档生成不代表已执行其中任何一步。请在 GitHub Desktop 或 `git status` 检查所有修改及敏感文件，确认后才提交。建议提交文案位于 [`GITHUB_COMMIT_MESSAGE_2026-10-24.md`](./GITHUB_COMMIT_MESSAGE_2026-10-24.md)。

---

*维护原则：每次开发只推进一个可验收的小步骤，提供完整替换文件与唯一相对/绝对路径，避免重建已有 SQLite、重复迁移、重复抽签或覆盖已验证版本。*
