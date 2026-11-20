# 之间 · BTWN / CoupleJudge — V1.0 STEP 03 发布测试基线记录

**日期：** 2026-11-15（Europe/London）  
**证据状态：** STEP 03A、03B.1、03B.2、03B.3-R、03B.4、03B.5、03B.6A、03B.6B、03B.6C、03C.1 **限定范围 PASS**；STEP 03 GitHub/本地文档同步另行验收。  
**产品发布状态：NO-GO。**  
**基线代码 Commit：** `7fcd997a1783fa66b2c041ccea38683c344fc254`（本地 `main` 与 `origin/main` 同步，受测工作区 clean）。  
**依据：** 用户在 Windows 11 非管理员 `ZHENGISMWORKPC\Cui` 的 PowerShell 中提交的逐项原始输出，以及对应版本 GitHub 源码核对。本文并不表示远程登录了用户计算机。  
**主 TODO：** `BTWN_Complete_Development_TODO_2026-11-15_revF.md`。功能边界见 `docs/BTWN_V1_0_Function_Scope_Freeze_2026-11-15.md`。

## 一、验收口径及已确认环境

- 2026-11-15 STEP 02C 本地 `fetch origin main` 与 `merge --ff-only origin/main` 成功；`main`、`origin/main` 均指向 `7fcd997`，工作区 clean。STEP 03A / 03C.1 复核一致。
- 前端 `frontend/package.json` 定义 `build:weapp` 和 `build:h5`，本次没有运行构建；`node`、`npm.cmd`、`git`、项目 `.venv/Scripts/python.exe` 及 `frontend/node_modules` 存在。
- 后端共 **36 个** `test_*.py` 测试文件。本次选定、源码哈希核对、实际运行的是其中 **7 个文件的 39 项**，全部 PASS；不是 36 个文件的完整测试套件。
- STEP 03B.1 静态扫描在36个文件中标记26个需复核的文件，原因是其包含数据库建表、迁移、子进程等关键字；**26个被标记不是26个缺陷**。专项审阅发现多数使用内存或临时 SQLite，MySQL 约束集成测试有显式 opt-in。
- STEP 03B.2 检查四个 DB 相关环境变量在 Process / User / Machine 共12处均为 NOT_SET；默认临时目录存在、不位于仓库、E 活动数据归档或 F 备份目录内，且临时目录自身不是 reparse point；8份迁移测试具备 `TemporaryDirectory`、`COUPLEJUDGE_MIGRATION_SQLITE_PATH` 等预期标记。
- `backend/migrations/env.py` 在未设置迁移路径时会使用旧开发 SQLite 默认路径；因此不得直接执行未经隔离确认的 Alembic 命令或 `unittest discover` 完整测试。MySQL 迁移环境 `backend/migrations_mysql/env.py` 仍 fail-closed。
- 活动数据库 `CoupleJudge_local_archive/database_active/btwn_e2e.sqlite3` 和仓库 `backend/instance/couplejudge_dev.sqlite3` 在测试前后仅记录文件大小与最后修改时间，检查结果均 `UNCHANGED`；**文件元数据未变化不是内容哈希或内部数据完整性证明**。测试未对这两个库直接执行连接、写入、迁移或初始化。

## 二、2026-11-15 本轮实测账本（不是历史旧回归数字）

| 顺序 | 本轮步骤 | 单一受测文件 | 通过/执行 | 主要覆盖 | 备注 |
|---|---|---|---:|---|---|
| 1 | 03B.3-R | `test_mysql_target_guard.py` | **7/7** | MySQL 目标 URL 解析、拒绝 SQLite/错误主机、数据库名和字符集校验 | 离线，无 MySQL 连接 |
| 2 | 03B.4 | `test_models.py` | **1/1** | ORM 关系映射及内存 SQLite 11张表建表 | 内存库 |
| 3 | 03B.4 | `test_couple_linking.py` | **10/10** | 邀请、绑定、轮换/撤销、过期、拒绝和身份角色规则 | 内存库 |
| 4 | 03B.5 | `test_http_idor.py` | **14/14** | 跨情侣读取/写入拒绝、本人私人反馈、无效/过期/撤销 Bearer 会话、结果修订 | 内存库及 FastAPI TestClient |
| 5 | 03B.6A | `test_http_retry_recovery.py` | **4/4** | 重复 POST 返回409、同一建议保存不重抽、响应丢失后 GET 恢复 | 模拟应用层响应丢失；没有真实断网 |
| 6 | 03B.6B | `test_http_concurrency_atomic.py` | **2/2** | 推荐与结果同时 POST 只能成功一次，严格201+409 | 临时文件 SQLite；两请求均到达同步点 |
| 7 | 03B.6C | `test_http_concurrency_revision.py` | **1/1** | V1→V2 并发修订，仅一次成功、归档和确认重置 | 临时文件 SQLite；实际 HTTP 200+409 |
| **总计** | | **7个不同测试文件** | **39/39 PASS** | **0 FAIL** | **不代表完整发布回归** |

### 关键并发证据（用户原始输出）

- STEP 03B.6B 最终结果并发：A 返回 HTTP **201**，B 返回 **409**，同步关键点到达数 **2**；仅一份 `completed` 结果被保留，`final_choice=option_a`。
- STEP 03B.6B 同时推荐：A 返回 **409**，B 返回 **201**，同步关键点到达数 **2**；数据库状态 `recommended`，未重复提交 outcome。
- STEP 03B.6C 同时修订：HTTP **409 + 200**，同步关键点到达数 **2**；当前版本 **V2**，修订历史 **1**，V1反馈归档 **2**，爱情银行 **0**；过期版本修订被拒绝。测试对当前确认和反馈重置也作断言。
- STEP 03B.6A 顺序重复请求与模拟 ACK 丢失后 GET 恢复 **4/4 OK**；不等于真实断网重连或真实跨设备重发。
- 所有测试批次最后均显示 `PROTECTED_DATABASE_METADATA: UNCHANGED` 和 `GIT_WORKTREE: CLEAN`；没有测试生产 MySQL、没有迁移。

## 三、受测源码 SHA（Git Blob）

| 文件路径（均在 `backend/tests/` 下） | SHA |
|---|---|
| `test_mysql_target_guard.py` | `（STEP 03B.3-R 本地由内容及7项函数验证；未在本报告独立登记 blob SHA）` |
| `test_models.py` | `d2dba8c97ac8f9f0041a5f3b956ab5b38354b41f` |
| `test_couple_linking.py` | `16df1f2d0f5cc178dbf88b3cf70f506663370b13` |
| `test_http_idor.py` | `3c3ec93fd1089fb9785b10a653bc57b83f4418c3` |
| `test_http_retry_recovery.py` | `5bbf28099cc0a2f135aa7c7891fe438d3e1f613e` |
| `test_http_concurrency_atomic.py` | `989696a6b74049283a17412a7664f327147c2a5d` |
| `test_http_concurrency_revision.py` | `6ff58033216063275ce3ec3f62ccd4b57dd05624` |

全部测试执行时的代码提交基线为 `7fcd997a1783fa66b2c041ccea38683c344fc254`。上表只在确有源码 SHA 核对证据时填入 SHA，未凭空补充。

## 四、已发现问题、误报与不能省略的约束

1. **STEP 03B.3 初版误报（已纠正）**：PowerShell 用宽泛字符串 `sqlite3` 作为危险数据库调用标志，误把离线 URL 校验测试中 `sqlite:///test.sqlite3` 当作真实连接。初版在测试执行前 STOP；修订为识别实际调用表达式后 STEP 03B.3-R **7/7 PASS**。这一事件不是代码回归失败，也不是数据库损坏。
2. **依赖技术债**：HTTP 测试出现 `StarletteDeprecationWarning`，提示当前 `starlette.testclient` 与 `httpx` 组合今后需要依赖兼容性评估；本轮不据此进行未经审批的依赖升级。
3. **A/B 角色规则产品确认 PENDING**：`backend/app/services/couple_linking.py` 明确男女配对时男性为 A、女性为 B；同性、未披露等情况邀请人为 A。功能冻结文档规定 A/B 是成员角色，性别不能带来额外的私人反馈权限；两者**不必然冲突**，但正式产品仍需明确是否接受按性别分配字母角色、显示文案以及对性别信息的处理。不能把当前测试通过自动等同于产品规则已确认。
4. **已知风险仍 OPEN**：历史 Step 6.80.64 的 `18766` 偶发双 POST 前端根因尚未确定；这次后端 CAS 并发保护 PASS，不等于关闭该前端问题。
5. **运行边界**：静态源码标记和文件元数据是辅助证据；完整测试运行前仍需受控隔离和按文件验证。不得把临时 SQLite 下的并发结果直接外推为生产 MySQL 下的保证。

## 五、V1.0 功能冻结与发布闸口

**F01–F12：IN SCOPE**。本次对登录会话权限、邀请绑定、私人反馈、推荐、结果修订和爱情银行的一部分 API 测试已有新增限定证据；**没有任何一项因此自动升级为完整发布级 PASS**。F07危险内容分流、F12分页、全生命周期与真实设备路径还需相应发布矩阵验证。

**G01–G05：RELEASE BLOCKING，不可延期到V1.1**：G01 正式情侣解绑、G02账户注销、G03个人数据导出、G04个人数据删除、G05隐私告知及数据保留政策均未完成正式验收；撤销邀请和退出登录不等于解绑、注销。

| 闸口 | 本轮新增证据 | 仍需完成 |
|---|---|---|
| P0-A 安全/重复/弱网/双端 | 14项 IDOR、4项重复请求、2项写入并发、1项修订并发全部 PASS（隔离 SQLite） | live认证跨情侣全API矩阵、真正断网/重试、Android+iPhone双账号全业务E2E、18766原因与修复 |
| P0-B 账号/数据权利 | 登录撤销与私人反馈部分 TestClient 证据 PASS | G01–G05、真实账号生命周期、日志脱敏及数据归属 |
| P0-C MySQL迁移 | 7项URL目标离线校验 PASS，MySQL迁移保护锁存在 | 隔离 MySQL 8 演练、结构映射、导入核对、并发与回滚 |
| P0-D 安全部署/运维 | STEP 01本地E/F备份 PASS（不同验收项） | HTTPS/密钥/限流、生产备份与恢复、监控告警、RPO/RTO |
| P0-E 微信合规 | 无本轮新增验收 | 主体资质/备案/域名/正式提审及通过 |
| P0-F 内测 | 无本轮新增验收 | 3–5对→10–25对受控试用与缺陷闭环 |
| P0-G 发布签核 | Git源码测试基线可追溯 | 完整RC、构建哈希、审批、灰度和回滚方案 |

## 六、STEP 03 总体状态与下一行动

- **PASS：** STEP 03A 只读环境清点；03B.1/03B.2 隔离静态审计；03B.3-R、03B.4、03B.5、03B.6A–C 共39项隔离测试；03C.1 测试基线清点。
- **PENDING：** 本记录文档归档后本地 `main` fast-forward 同步及文档验收；更广范围安全回归与真实认证跨账户请求仍作为 P0-A 留待下一步正式执行，不因本文件发布而关闭。
- **下一阶段：** 确认本测试基线文档与主 TODO 的同一 Git 提交链已归档并同步本地；再以安全分组执行进一步测试和 Step 04 真实认证 IDOR 的只读授权验证（必须确认测试账号/隔离数据库，不能误用活动 SQLite）。
- **永久禁止未经批准的操作：** 运行未经审核的完整 `unittest discover`、Alembic `upgrade/stamp/downgrade`、MySQL 写入/迁移、真实账户测试写入、修改 E/F 备份或计划任务、上传 SQLite/日志/Token/微信密钥/私密数据到 GitHub。

**最终判断：STEP 03C.1 PASS；39/39 受控隔离测试 PASS；V1.0 整体 NO-GO，P0-A～G 仍需分别正式验收。**
