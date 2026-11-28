# 之间 · BTWN / CoupleJudge — 2026-11-24 收工交接（Daily Handover）

**日期：** 2026-11-24（Europe/London）  
**项目 / 仓库：** `ccczzzh/CoupleJudge` · `main`  
**测试环境：** Windows 11 / PowerShell 5.1 / Python 3.11 / 合成用户 / 一次性 MySQL 8.0.46 容器 / 隔离 Stage  
**当前检查点：** **`3G4H3E1_R2_PASS | 3G4H3E2_PENDING | G02_S2_P0_OPEN | V1_NO_GO`**  
**证据等级：** GitHub `main` 中真实存在的文档 = 已提交；今天各轮 Windows PowerShell 控制台与用户上传的 `full_report.txt` = 本地隔离测试证据；尚未运行或无法直接观察的事项 = PENDING。不得将本地 Stage 实测表述为已合并至主分支或生产部署。

> **明天第一件事（2026-11-25）：** 打开当前 [`TODOLIST.md`](../TODOLIST.md) 与本 handover，复制并运行本次对话最后提供的 **`3G-4H-3E-2 V4 MYSQL FUNCTIONAL AND CONCURRENCY` 完整 Windows PowerShell 5.1 脚本**。只操作新临时测试副本与一次性 MySQL；先做 Review SHA/分支/clean、Stage 182 文件、输入 SHA256 和 DB 环境变量检查。**今天只有 3E1-R2 PASS，没有 3E2 的运行结果，严禁预先记 PASS。**

## 1. 今天关机前完成了什么（按推进顺序）

| 里程碑 | 今天实际结果 | 技术意义 / 限制 |
|---|---|---|
| `3G-4H-2C1` | **PASS** | V1 Guard 六项 MySQL 功能：正常 200、缺失/错误 Bearer 401、异常 DTO 404、非法 JSON 503、解绑后过期响应 404、登出后 401 |
| `3G-4H-2C2` | **PASS** | V1 七项发送失败、取消、模拟断连及登出/解绑竞争；原 Stage 和 Review 不变 |
| `3G-4H-2D` | **BLOCKING RISK REPRODUCED** | V1 在 `async` 入口执行同步 SQLAlchemy，MySQL 锁等待阻塞 ASGI 事件循环；不能采用 V1 |
| `3G-4H-3A` | **PASS（静态准备）** | 180 文件 V2 Stage，使用 AnyIO worker bridge，未接入 `app.main` |
| `3G-4H-3B-R2` | **PASS** | 实际 MySQL 锁等待 **1.313 秒**，事件循环最大心跳间隔 **0.034 秒**；首次生成器路径检查误要求只出现 1 次，R2 正确处理 13 次引用 |
| `3G-4H-3C1` | **PASS** | V2 六项真实 MySQL 功能回归 |
| `3G-4H-3C2` | **FAIL** | V2 七项并发中 `CANCEL_START` 触发 “Read lock survived interrupted send”；取消路径未保证 worker 正确清理 |
| `3G-4H-3D1` | **PASS** | 181 文件 V3：修复请求取消与工作线程结束握手；七项并发及七项独立行锁重获均 PASS |
| `3G-4H-3D2` | **PASS** | V3 六项功能回归 |
| `3G-4H-3D3` | **PASS** | V3 在真正等待 MySQL 行锁时取消，请求等待 worker 退出，未发送私密 body，独立锁重获记录 0.000 秒（日志精度） |
| `3G-4H-3D4` | **SECURITY FAIL** | V3 发送 body 超时后，发送子任务仍 pending；锁先释放、解绑成功，随后模拟解除发送阻塞时旧私密 body 被转发。真实隔离测试复现的安全缺陷，V3 不可发布 |
| `3G-4H-3E1` | **生成器 FAIL** | V4 182 文件隔离 Stage 已生成；只因安全断言日志是两段相邻 Python 字面量，生成器错误寻找拼接后文本，未开始 MySQL 测试 |
| **`3G-4H-3E1-R2`** | **PASS** | 修复生成器检查而非安全断言；V4 真实 MySQL 中发送超时后子任务结束、锁释放、可解绑，解绑后未发生迟到私密 body；容器删除且原 Stage/Review 不变 |
| **`3G-4H-3E2`** | **PENDING** | 已在本次聊天交付完整 PowerShell 脚本，但截至收工未提供运行日志；将重跑 V4 六项功能与七项并发清理 |

**结论：** 今天最有价值的进展不是增加 PASS 数量，而是先定位 V1 事件循环阻塞、V2 取消持锁、V3 超时迟到私密响应三类真实边界风险，并在独立 V4 候选中针对第三项取得限定测试 PASS。V4 **还没有**完成旧回归、真实网络断连、非合作发送协程、压力/多 worker 验收，也没有并入 `main`。

## 2. 当前代码与证据位置

- **GitHub 文档入口：** [最新主 TODO](../TODOLIST.md)；[历史 TODO 索引](../archive/todolist/README.md)；[归档的更新前 TODO 原文](../archive/todolist/TODOLIST_2026-11-24_pre-G4H3E2.md)。
- **Review 不变基线：** `E:\Code\Unity Hub\Code\CoupleJudge_G01_B1_Review`，预期 HEAD `753222b3924304ed81acc4727dad2d91eb131602`，分支 `review/g01-b1-recovery-20261121`；最近测试日志为 clean。明天必须重新只读验证，不得据此假定本机实时状态。
- **V4 候选 Stage（182 文件）：** `C:\Users\Cui\AppData\Local\Temp\CoupleJudge_P8F6I_Stage_567cb68e7134\P8F6I_3G4H3E1_dc7e3c1e2652\backend`。
- **V4 Guard 模块（未注册）：** 上述 Stage 的 `app\services\g01_asgi_couple_me_send_guard_stage_v4.py`；从 V3 Stage 复制原 181 文件，再新增该文件。
- **最近 PASS 实测目录：** `C:\Users\Cui\AppData\Local\Temp\CoupleJudge_P8F6I_Stage_567cb68e7134\P8F6I_3G4H3E1_R2_6429ffe241bf`；其中 `full_report.txt` 是 V4 超时安全复验报告。
- **下一步脚本的源文件：** `P8F6I_3G4H3D2_ceb57a6f04ae\v3_functional_mysql.py`（六项功能）；`P8F6I_3G4H3D1_54bfed7e604a\v3_cancel_mysql.py`（七项并发）；均位于 `C:\Users\Cui\AppData\Local\Temp\CoupleJudge_P8F6I_Stage_567cb68e7134\` 下。
- **测试 runner：** `P8F6I_3C4D3B_Runner_1b30ce4528f1.py`；**Python：** `C:\Users\Cui\AppData\Local\Temp\CoupleJudge_M5L_Test_67273ddca0da\source\.venv-p8f6e\Scripts\python.exe`。
- **GitHub 文档提交 ≠ 本地同步：** 今日只向 `main` 写 TODO 归档、新 TODO、交接文件及归档索引。**未操作 Windows 文件、Review 工作树、代码、数据库、迁移、真实 Token、微信或生产服务。**

## 3. 明天开机后的第一项操作：3G-4H-3E-2

1. 打开 ChatGPT 本次对话，找到 **“执行 3G-4H-3E-2：V4 功能及并发完整复验”** 的完整 PowerShell 5.1 脚本；不从过期 TODO 启动 `3G-4G-3`，也不重复已通过的 V3/V4 超时测试。
2. **只读预检**：Review HEAD/branch/clean 必须匹配；V4 Stage 182 文件；原有测试文件与 runner 存在且 SHA256 可记录；Process 环境不得带 `DATABASE_URL`、`COUPLEJUDGE_DATABASE_URL`、`SQLALCHEMY_DATABASE_URL`。任何不匹配立刻 STOP，禁止 reset、强制清理或跳过校验。
3. 粘贴并执行 **3E2 完整脚本**。脚本会在唯一新 Temp 目录复制并重定向 V3 测试为 V4 Guard，依次运行两批隔离 MySQL。**不要手工改安全断言、不要复制 V4 进 Review/main。**
4. 第一批必须出现六项 `GUARD_...` PASS 和 `P8_F6I_3G4H3E2_V4_REAL_MYSQL_FUNCTIONAL_PASS`；第二批必须七项均有 `SEND_BARRIER_REACHED`、`WRITER_BLOCKED_BY_SEND_LOCK`、`SEND_INTERRUPTED`、`READ_LOCK_RELEASED`、`NO_SHARED_BODY_FORWARDED`、`FINAL_MYSQL_STATE`、`BOTH_EXCLUSIVE_LOCKS_REACQUIRED` 标记。
5. **只有两批都退出码 0、容器清理成功、Review/input SHA 未变并出现 `P8_F6I_3G4H3E2_V4_FULL_REGRESSION_PASS`，才能把 3E2 更新为 PASS。** 失败则保存脚本输出的 `FULL_REPORT`，分析真实错误，绝不放宽断言。
6. 3E2 PASS 后**再逐项安排** V4 等 MySQL 锁期间取消重测、非阻塞事件循环复测、非合作发送协程/线程池压力、真实网络断连、11 GET 与 9 类业务写路径、与生产数据库迁移及独立 Review 集成审查；不自动部署。

### 明天新对话的开场白（可直接复制）

> 继续「之间 · BTWN / CoupleJudge」项目。请先阅读 GitHub main 的 `TODOLIST.md` 与 `docs/BTWN_V1_0_Daily_Handover_2026-11-24.md`。最新进度：V4 隔离 Stage 182 文件；`3G4H3E1_R2_V4_TIMEOUT_SECURITY_PASS`；`3G4H3E2_PENDING`；`G02_S2_P0_OPEN`、`V1_NO_GO`。明天第一步是执行上次交付的完整 `3G-4H-3E-2` PowerShell 5.1 脚本，在一次性 MySQL 上复验 V4 六项功能与七项并发锁清理。保留 Review 不变、无真实数据库变量、测试结果与源代码严格分离；出现 STOP 先分析 full_report，不修改生产/Review、不启用 0009、不接入正式解绑路由、不部署或发布。

## 4. 仍然开放的发布阻塞事项（不能因为今天 PASS 而关闭）

- **`G02_S2_P0_OPEN / F5C2_READ_TIMING_RISK_OPEN`**：完整 HTTP 响应窗口与解绑竞态保护尚未正式接入；本次 V4 仅覆盖一个测试端点和指定时序，无法保证真实 wire-level 交付原子性。
- **`3G-4G-3`**：首次解绑与终态幂等重放统一 HTTP、强制身份校验、重绑和撤销会话竞争仍需独立完成；已知解绑后 replay 的正式服务缺口未因本日 Stage Guard 测试消失。
- **G01–G05 V1 隐私生命周期**、11 个私密 GET、9 类写路径、F02/G01 锁顺序、`0009` 独立审批、SQLite/MySQL 正式迁移和恢复、真实微信双账号跨设备 E2E、18766 弱网双 POST、运维/合规/审核/发布 RC 均 OPEN。
- **非合作发送协程**：如果底层 ASGI `send` 不响应取消，当前设计可能长时间持有 MySQL 锁；必须有超时、负载与故障安全界限，不能靠简单“放弃线程”解决。
- **项目完成度**仍沿用旧规划约 **82%** 的主观工程估算、核心 F01–F12 约 **91%**、对外发布准备约 **75%** 的历史口径，不把隔离 PASS 直接换算成进度或发布许可。

## 5. 今日收工安全约束和最终结论

**只修改 `main` 中的 Markdown 文档与历史归档，不修改/合并任何后端、前端、迁移、依赖或 Review 源码。** 不接真实数据库、真实微信、生产云资源；不更改 `0009` 的禁用状态；不注册 G01 Draft 路由；不把原始运行日志、密钥、连接字符串、Bearer Token 或隐私数据提交仓库。

**结论：今天结束于 `3G4H3E1_R2_PASS`，明天从 `3G4H3E2_PENDING` 继续。正式状态始终是 `G02_S2_P0_OPEN | V1_NO_GO`。**
