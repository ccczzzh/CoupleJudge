<p align="center">
  <img src="./frontend/src/assets/couplejudge-logo.png" alt="之间 BTWN 双色爱心 Logo" width="132" />
</p>

<h1 align="center">之间 · BTWN</h1>
<p align="center"><strong>让理解比输赢更重要</strong><br/>一款帮助伴侣独立表达、共同商量并记录共同认可选择的微信小程序。</p>
<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

> **开发快照：2026-10-25（Europe/London）｜已完成：Step 6.80.54｜当前文档收尾：Step 6.80.55。**  
> **阶段：**微信小程序双账号开发内测，尚未公开上线。  
> **最新完整后端回归：215/215 OK（48.622s）**，已包含 2 项真实并发重叠诊断用例；与生产多进程/多实例压测不是一回事。  
> **真实双账号验收：**修订弹窗「再检查」取消后保持 V1；正式修订 V2 后双方独立认可 2/2；爱情银行 A=0/B=4，总计 4 条，双端一致，同一修订案例只记录一次。  
> **同步边界：**本版本依据用户上传的本地代码及 2026-10-25 PowerShell、微信开发者工具和手机截图；**未核实 GitHub Commit/Push**，不能假定远程代码与本地一致。  
> **后续产品规划（未实现）：**Plus 月/年付、永久买断、猫咪法庭与趣味破局挑战、情侣空间、纪念日、打卡和照片墙；见 [产品路线图](./docs/product/BTWN_PRODUCT_ROADMAP.md)。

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

| 模块 | 已验证事实（截至 2026-10-25） | 后续边界 |
|---|---|---|
| 微信登录、情侣绑定 | 两个真实微信账号在 iPhone/Android/开发工具验证登录、绑定和会话使用 | 正式注销、解绑及数据生命周期待实现/审查 |
| Token 退出撤销 | Step 6.80.38：3/3 FastAPI 隔离验证旧 Token 401、其他会话不受影响 | 生产令牌生命周期、过期及多进程环境待检 |
| 决策邀请与独立提案 | 发起、接受/拒绝、双方各提交自己的方案及理由；快速模式和可选结构化条件 | 邀请轮询与前后台切换、极端输入、条件撤回待验 |
| 推荐与安全分流 | 一次性保存关键词/结构化随机建议；危险文字进入 `safety_support`；HTTP 409 无写入隔离验证 4/4 | 规则关键词有误报/漏报；上线仍需风控和监测 |
| 账号和情侣权限 | Step 6.80.42：跨情侣 IDOR、写入拒绝、私密反馈隔离等 7/7 | 其它接口和正式部署继续审查 |
| 并发与重复请求 | 双账号同时推荐/提交的竞态曾暴露两个 201；已用 DB 原子条件更新修复，重叠并发专项 2/2，纳入全套 215 项 | 生产多进程和目标数据库测试仍待做 |
| 决策结果与修订 | 主动选择、确认弹窗、单人上报 ≠ 双人认可；**真实双账号 V1→V2、1/2→2/2 均验收** | 真正 POST 超时/响应丢失的端到端复现待测 |
| 修订弹窗取消 | Step 6.80.52：真实手机显示 V1→V2，点击「再检查」后刷新仍为 V1 | 不等于覆盖全部设备/机型 |
| 前端弱网只读恢复 | Step 6.80.48：Offline 显示错误和重试按钮；Online 后 GET 200 及既有 V2/2/2 信息恢复 | 真实 POST 中断/超时仍待验证 |
| 爱情银行 | 双账号 A=0、B=4，共同认可 4 次；「测试：具体条件」V2 只计一次，历史详情跳转正确 | 生产数据备份、导出、删除与解绑设计待做 |
| 决策列表、时间顺序 | 三列表格、展开详情、最新优先；新记录 UTC，旧 NULL 日志不编日期，SQLite 旧序 `rowid DESC` | 大量记录及非 SQLite 数据库可移植性待验 |

### 最新里程碑验收记录

| Step | 检查内容 | 验收结果 |
|---|---|---|
| 6.80.28–38 | 双端身份标签、提交确认、历史列表、UTC 日期、登出 Token 撤销 | 按原有步骤完成；见 Handover 的分项证据 |
| **6.80.39** | 完整后端回归 | **198/198 OK（60.072s）** |
| **6.80.40–41** | 危险案例直接 POST HTTP 409、无结果/爱情银行写入；合并回归 | **4/4 专项；202/202 全量 OK（51.247s）** |
| **6.80.42–43** | 跨情侣 IDOR、私人反馈隔离；合并回归 | **7/7 专项；209/209 全量 OK（51.586s）** |
| **6.80.44–44.1** | 重复 POST、已保存结果 GET 恢复；合并回归 | **4/4 专项；213/213 全量 OK（51.850s）** |
| **6.80.45–46** | 并发诊断发现两次 201 → CAS 修复 → 旧测试替身兼容调整 | **并发 2/2；受影响旧测试 29/29；修复后 213/213 OK（51.482s）** |
| **6.80.47** | 并发测试加入正式套件 | **215/215 全量 OK（48.622s）** |
| **6.80.48** | 前端防重复/响应失败后核实状态；断网/恢复只读测试 | 页面在双端能正确读取旧 V2；Offline→错误提示→Online→GET 成功；**POST 超时尚未真实复现** |
| **6.80.49–51** | 双账号最终状态、个人反馈隔离、爱情银行历史及详情 | 已用两种账号视角验证 V2/2/2 和历史同步 |
| **6.80.52** | 真实修订二次弹窗取消 | V1→V2 预览正确；「再检查」后刷新仍为 V1 |
| **6.80.53** | 正式修订 V2、两人各自认可 | V2 正确保存；先 1/2、再 2/2；“我的/另一半”视角正确 |
| **6.80.54** | 爱情银行不重复计数及双端一致 | 总计 **4** 次（A=0、B=4），四条历史；「测试：具体条件」仅一条 V2 |
| **6.80.55** | 中英文 README / TODO / Handover 收尾 | **文档生成，尚待用户放回本地仓库并审查 Git 状态** |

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
│       ├── test_logout_revocation.py
│       ├── test_http_safety_outcome.py
│       ├── test_http_idor.py
│       ├── test_http_retry_recovery.py
│       └── test_http_concurrency_atomic.py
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

**在项目根目录运行后端完整回归（最新实测 215 项）：**

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
$env:PYTHONPATH = (Resolve-Path ".\backend").Path
& ".\.venv\Scripts\python.exe" -m unittest discover -s ".\backend\tests" -p "test_*.py" -v
```

**最新可复核的完整回归：**2026-10-25 `Ran 215 tests in 48.622s`、`OK`。该测试是在 CAS 并发修复和旧测试兼容性调整之后运行，包含安全 409、IDOR、Token 撤销、重复请求、并发重叠专项等用例。

**关键边界：**并发诊断是在隔离 SQLite / FastAPI 测试客户端上刻意同步的两条请求；不是生产多实例一致性测试。前端 Offline/Online 仅证明 **GET 恢复**，不是 POST 中断测试；不能声称生产环境已经全面验收。真实历史结果、随机建议不因测试重置/重新抽取。

Starlette/`httpx` deprecation warning 是后续技术债，不代表测试失败；不要无评估强制升级。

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

**下一步 Step 6.80.56（P0）：制定并验证开发 SQLite 的安全备份/隔离恢复方案。** 先核对本地最新数据库位置、忽略规则、空间与备份目标；只读核查后再决定是否执行备份。**不在仓库内备份、不覆盖原库、不重置数据、不自动迁移。**

其他未完成项：真实 POST 超时/响应丢失的前端端到端核查，生产多进程并发与目标数据库行为，所有敏感端点的身份/权限复核、邀请码与结构化条件边界，隐私政策、账号注销/解绑/数据导出与删除，HTTPS 与微信合法请求域名、部署/限流/日志/监控、实际恢复演练与微信审核。以上仍属 **V1.0 公开发布阻断或待确认项**。

未来 Plus 会员、永久买断、猫咪法庭、趣味破局挑战、情侣纪念日、打卡、照片墙及情侣空间均**仅规划**，未进入已实现清单。见 [`TODOLIST.md`](./TODOLIST.md)、[开发交接](./docs/CoupleJudge_DEV_HANDOFF.md) 和 [产品路线图](./docs/product/BTWN_PRODUCT_ROADMAP.md)。

<a id="security"></a>
## 11. GitHub 同步与安全原则

**禁止提交：**`backend/.env`、`frontend/.env.development`、AppSecret、访问令牌、真实私人话题内容、`backend/instance/` 的 SQLite/备份、`.venv/`、Logo 原始/中间备份、未审查的测试输出、`frontend/dist/` 或其它自动生成的大文件。

只用 **本地已运行的最新版源代码**作为提交来源；远程仓库 README 可能较旧，尤其用户已经验收的 `frontend/src/pages/decisions/index.tsx`、`decision-outcome/index.tsx`、`decision-recommendation/index.tsx`、`backend/app/api/decisions.py` 不应被旧的 GitHub 版本覆盖。

**Commit 是本地历史；Push origin 才是远程同步。** 本文档生成不代表已执行其中任何一步。请在 GitHub Desktop 或 `git status` 检查所有修改及敏感文件，确认后才提交。建议提交文案位于本次收工包 [`GITHUB_COMMIT_MESSAGE_2026-10-25.md`](./GITHUB_COMMIT_MESSAGE_2026-10-25.md)。

---

*维护原则：每次开发只推进一个可验收的小步骤，提供完整替换文件与唯一相对/绝对路径，避免重建已有 SQLite、重复迁移、重复抽签或覆盖已验证版本。*
