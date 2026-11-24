<p align="center">
  <img src="./frontend/src/assets/Designer_6_40-50KB.png" alt="之间 BTWN 双心 Logo" width="132" />
</p>

<h1 align="center">之间 · BTWN</h1>
<p align="center"><strong>让理解比输赢更重要</strong><br/>帮助伴侣独立表达、共同商量，并记录真正获得双方认可的日常决定。</p>
<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

> **开发状态：2026-11-24（Europe/London）｜开发中，未发布。**  
> **当前检查点：`3G4H3E1_R2_PASS | 3G4H3E2_PENDING`。发布状态：`G02_S2_P0_OPEN | V1_NO_GO`。**  
> 当前最前沿的 ASGI 安全候选 **V4 仅存在于 Windows Temp 隔离 Stage，未安装到 GitHub `main` 的应用中**。最新进度以 [主 TODO](./TODOLIST.md) 和 [2026-11-24 Handover](./docs/BTWN_V1_0_Daily_Handover_2026-11-24.md) 为准。

## 1. 项目是什么

**「之间 · BTWN」**（仓库历史代码名 `CoupleJudge`）面向伴侣的**低风险日常共同决策**。每个人先独立提出建议、理由或限制条件，再利用关键词规则与随机推荐辅助讨论；最终结果由双方共同确认，而不是让 AI 判定谁对谁错。

产品原则：

- **平等表达：** A/B 仅表示情侣成员角色，与性别、对错、先后顺序无关。
- **独立确认：** `decision.status = completed` 仅表示有人上报结果；必须双方同意且没有异议，才可设置 `mutually_confirmed = true`。
- **隐私隔离：** 个人满意度、私人反馈原则上仅本人可见，不计入推荐权重；解除关系后旧共同数据的访问必须受控。
- **安全优先：** 识别到潜在胁迫或高风险描述时转入 `safety_support`；关键词识别有误判/漏判，不是专业安全评估。
- **范围冻结：** “猫咪法庭”、挑战、情侣空间、照片墙和订阅/买断属于 V2+ 构想，**不属于 V1.0 当前发行范围**。

## 2. V1.0 功能与交付边界

| 模块 | 当前已有的实现或限定证据 | 发布前仍需完成 |
|---|---|---|
| 微信登录、应用 Bearer Session | 历史双微信测试账号登录；会话撤销、认证/IDOR 有指定测试 | 真实凭证、过期/撤销竞态、全链真机 |
| 情侣邀请、绑定与解绑 G01 | 邀请/接受与隔离 MySQL 绑定、解绑服务测试；申请/接受/拒绝/撤销/安全退出有 Stage 候选 | **正式 G01 API、前端体验、近期身份验证、跨设备通知与恢复** |
| 双方决策与提案 | 独立方案、理由、快速与结构化条件 | 弱网、异常输入、并发写入回归 |
| 建议与安全分流 | 关键词加权随机建议仅持久化一次；`safety_support` | 规则边界与多实例一致性 |
| 结果、确认、异议、修订 | 独立确认；CAS 保护修订；旧反馈归档；爱情银行仅对当前双方确认结果计数一次 | POST 已落库但响应丢失、重试与全链 E2E |
| 私密反馈、爱情银行和历史 GET | 已有 API、权限与指定回归 | 11 条受保护 GET、暂停/解绑/重绑、旧 ID 隔离与删除/导出策略 |
| G02–G05 隐私生命周期 | 已有策略与部分设计/历史测试证据 | **注销、本人数据导出、删除/匿名化与留存、用户告知** |

历史 iPhone/Android 双账号曾覆盖修订、1/2→2/2 确认、爱情银行和中断后的 GET 恢复；**不等于**现阶段 G01/G02–G05、正式 MySQL、真实网络断连或全量发布验收已通过。

## 3. 当前开发进度与证据（2026-11-24）

| 指标 | 当前口径 |
|---|---|
| V1.0 可发行工程整体 | **约 82%**，历史保守估算，不是客观进度条 |
| 核心 F01–F12 | **约 91%**，沿用历史 90%–92% 区间 |
| 对外发布准备度 | **历史参考约 75%**，**不是上线许可** |
| 生产发布 | **NO-GO**：多个 P0 未关闭 |
| 当前最高优先事项 | **`3G-4H-3E2` — V4 六项功能 + 七项并发完整复验，尚未执行** |

**证据分层：** `main` 中已有源码/文档、用户在本地隔离 Stage 的真实 MySQL 合成测试日志、尚未执行的计划是三种不同状态。**一次性数据库测试 PASS 不代表正式路由已经注册、代码已合并、生产数据库已迁移或真实网络收到响应。**

### 3.1 ASGI 私密 GET — 解绑竞态防护进展

本轮重点问题：`GET /api/v1/couples/me` 已经取得授权并构建数据，但在 ASGI 响应发送期间解绑或登出，可能发生旧私密响应继续发送。按真实 MySQL 8.0.46 一次性容器和合成身份的指定测试：

| 候选 / 检查点 | 实测结果 | 结论 |
|---|---|---|
| V1 / `3G-4H-2C1、2C2` | **6 项功能 + 7 项并发 PASS** | 随后 `2D` **复现同步 SQLAlchemy 阻塞 ASGI 事件循环** |
| V2 / `3G-4H-3B-R2` | MySQL 等锁 **1.313 s**，事件循环最大心跳间隔 **0.034 s** | worker bridge 在单次测试中避免了 V1 阻塞 |
| V2 / `3G-4H-3C1、3C2` | 功能 6/6 PASS；**`CANCEL_START` 取消后读锁清理 FAIL** | V2 不可直接采用 |
| V3 / `3G-4H-3D1～3D3` | **并发 7/7、独立锁重获 7/7、功能 6/6、等 MySQL 锁时取消 PASS** | 指定取消场景具备清理证据 |
| V3 / `3G-4H-3D4` | **SECURITY FAIL**：响应体超时后发送子任务仍在运行；解绑提交后旧私密响应体迟到发送 | V3 不可直接采用 |
| **V4 / `3G-4H-3E1-R2`** | **PASS**：发送超时后子任务终止、锁可重获、解绑后无迟到私密响应体 | 仅证明**可取消发送协程的限定测试场景** |
| **V4 / `3G-4H-3E2`** | **PENDING** | V4 六项功能及七项并发尚未重跑 |

已知的其他限定 MySQL 证据包括此前的 **21 项综合回归**、G01/F02 锁顺序和终态重放的测试专用服务验证；不可把它们与上表重复相加计算完成率。真正的客户端断连、非合作发送协程、线程池/连接池压力、多 worker、11 条 GET 与 9 类写路径正式集成**尚未验收**。

### 3.2 仍然开放的 P0 门禁

1. **`G02_S2_P0_OPEN` / `F5C2_READ_TIMING_RISK_OPEN`：** 全 ASGI 响应生命周期保护、慢客户端及锁资源边界，尚未正式接入；不能保证字节送达与数据库事务具有真正原子性。
2. **G01 / `3G-4G-3`：** 首次解绑及合法幂等终态重放的统一 HTTP、强制认证、会话撤销/重绑竞态仍待完成；`0009` 迁移保护仍禁用、解绑 Draft 路由未注册。
3. **F02/G01 锁顺序及业务范围：** 11 条 GET、9 类业务写入、暂停/解绑/重绑/旧资源、私人反馈及跨连接竞争需要统一验收。
4. **G02–G05：** 账户注销（不同于内部问题名 `G02-S2`）、数据导出、删除/留存和隐私告知。
5. **发布工程：** 生产 MySQL 迁移与灾备、真实双微信双机 E2E、18766 双 POST/弱网、HTTPS/云/监控、合规与微信审核、RC 和正式 GO/NO-GO 签核。

历史工时 `102–175 小时` 是旧规划粗估，**本次未重新测算**；不据测试通过数量预测上线日期。

## 4. 技术栈与仓库位置

| 部分 | 已知技术 / 状态 |
|---|---|
| 微信小程序 | Taro 4、React、TypeScript，代码在 `frontend/src/`；编译输出在 `frontend/dist/`，不直接编辑 |
| FastAPI 服务 | Python、SQLAlchemy、Alembic、Bearer 应用会话，代码在 `backend/`；既有运行架构采用 Python 3.13，隔离安全测试使用 Python 3.11 |
| 开发数据 | 本地 SQLite，**不得覆盖或无确认地迁移历史数据** |
| 隔离并发验证 | Python 3.11 / 一次性 MySQL **8.0.46** / Windows PowerShell 5.1 / 本机 Temp Stage |
| 正式部署候选 | 微信云托管 FastAPI + Serverless MySQL 8.0，**尚未获发布审批/生产验收** |
| 私有仓库 | `ccczzzh/CoupleJudge`；默认维护分支 `main` |

### 本地启动（开发环境）

在 PowerShell 中启动后端：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
& ".\backend\start-dev.ps1"
```

另开窗口构建微信小程序：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge\frontend"
npm.cmd run dev:weapp
```

微信开发者工具打开 `frontend` 项目。**后端测试只能在独立隔离环境和已核对目标 DB 配置后运行**；绝不能对保留开发数据或生产数据库直接使用清库/迁移命令。已知历史完整后端测试结果为 **2026-10-28 的 223/223 OK**；它是当时的快照，不得称为 2026-11-24 最新完整回归。

## 5. API 功能概览（`/api/v1`）

| 方法 | 路径 | 功能 |
|---|---|---|
| POST | `/auth/wechat/login` | 微信登录 |
| POST | `/auth/logout` | 使当前会话失效 |
| GET | `/couples/me` | 获取当前绑定情侣信息 |
| GET / POST | `/decisions` | 历史列表 / 创建决策 |
| PATCH | `/decisions/{case_id}/proposal` | 本人提案 |
| GET / POST | `/decisions/{case_id}/recommendation` | 查询 / 首次生成建议 |
| GET / POST | `/decisions/{case_id}/outcome` | 查询 / 上报结果 |
| POST | `/decisions/{case_id}/outcome/confirmation` | 独立确认 / 异议 |
| POST | `/decisions/{case_id}/outcome/revision` | 版本化修订 |
| GET | `/decisions/{case_id}/outcome/reviews` | 评价 / 聚合确认状态 |
| POST | `/decisions/{case_id}/outcome/feedback` | 本人私密反馈 |
| GET | `/couples/{couple_id}/love-bank` | 爱情银行 |

**上表是历史现有 API 摘要，不包含尚未注册的 G01 Draft API 或实验 Guard。** 具体接口以对应分支的实际源码与 OpenAPI 为准。

## 6. 明天从哪里继续

**2026-11-25 第一件事：执行 `3G-4H-3E2`。** 在运行前只读确认 Review SHA/分支/工作树、V4 Stage **182** 文件、测试输入 SHA256、无真实数据库环境变量。使用之前交付的 Windows PowerShell 5.1 测试包，在一次性 MySQL 容器分别复验 **V4 六项功能**、**七项发送失败/取消/解绑/登出并发及锁清理**。

**通过条件：** 两批实际退出码均为 0，所有单项安全断言与容器移除标记齐备，最终看到 `P8_F6I_3G4H3E2_V4_FULL_REGRESSION_PASS`。**今天仍为 PENDING，不得提前标记 PASS。** 随后才安排 V4 等锁取消、事件循环、非合作发送与真实网络断连测试；任何 FAIL 必须先查看完整报告，不能降低安全断言。

详见 [2026-11-24 Daily Handover](./docs/BTWN_V1_0_Daily_Handover_2026-11-24.md) 和 [当前主 TODO](./TODOLIST.md)。

## 7. 文档、历史版本与保护线

- [最新 TODO](./TODOLIST.md) · [今日交接](./docs/BTWN_V1_0_Daily_Handover_2026-11-24.md) · [GO/NO-GO 矩阵](./docs/BTWN_G01_B54_Go_NoGo_Matrix_20261121.md)。
- [当前更新前中文 README 原文归档](./archive/readme/README_2026-11-24_pre-G4H3E2.md) · [英文 README 原文归档](./archive/readme/README.en_2026-11-24_pre-G4H3E2.md)；历史快照只用于追溯，不作为下一步执行指令。
- **安全线：** 不自动修改 Review、生产代码、生产数据库；不解除 `0009` 迁移保护、不启用 G01 Draft 路由、不上传 `.env`、密钥、Token、私密数据、数据库文件或完整敏感日志；不自动部署或发布。

**截至 2026-11-24 收工：`3G4H3E1_R2_PASS | 3G4H3E2_PENDING | G02_S2_P0_OPEN | V1_NO_GO`。**
