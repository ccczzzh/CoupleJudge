# 之间 · BTWN / CoupleJudge — 2026-10-30 收尾交接

日期：2026-10-30，Europe/London。用户明确“今天先结束”。今天不再执行测试；下次经用户要求继续。此前按额度剩余约 20% 收尾的安排已由这次明确结束指令取代，无需继续消耗额度。

## 当前阶段与工作方式

- 项目：`E:\Code\Unity Hub\Code\CoupleJudge`，仍在 **Step 6.80.60**，不自动进入 6.80.61。
- Windows PowerShell；一次给一条命令，等待用户输出再核对。多行 Python here-string 作为一个 Docker 命令运行。
- 保留真实 SQLite `backend/instance/couplejudge_dev.sqlite3`，禁止把真实数据挂进测试容器。
- 保留 MySQL Alembic 安全锁；不执行迁移、不解除锁、不部署、不自动提交或推送。
- 今日开场 Git 输出为 `## main...origin/main`，工作区干净；未 fetch、未查询新 HEAD，不应假设仍是昨天的 f50a6b5，也不推定具体文档已经推送。
- 本交接和今天的验证记录均在仓库外，未自动同步项目 README/TODOLIST。

## 已有基线（不要重复算成今天新增）

- 10 月 29 日完成本地 Docker 构建、依赖和应用导入、TestClient `/health`、MySQL 实际连接、11 张 InnoDB 表和四个身份字段排序规则验证。
- 三个 MySQL HTTP 并发场景已通过：推荐 201+409、首次结果 201+409、修订 200+409；有独立复跑脚本。
- 临时 MySQL 同实例备份恢复、稳定导出哈希和恢复库 ORM 读取已通过，不是生产容灾验收。
- 用户身份唯一性、认证会话、情侣、邀请、决策的指定约束，以及评价表联合主键已有验证记录。
- 最新完整后端回归仍为 **2026-10-28 的 223/223 OK，49.109s**。今天没有重跑全套，更不是 MySQL 全量回归。

## 今天实际完成

### 1. 恢复隔离测试环境

Docker Desktop 初始不可用；启动后原 `btwn-mysql-test` 容器已退出，用户重新启动。MySQL 返回 **8.0.46**，仅有初始化库 `btwn_test`，昨天的专用约束库已丢失。

重新创建 `btwn_test_constraints`。第一次建表没有输出、退出码为 0，但实际查询表数为 0，因此没有将其判为成功。之后 Python 输出探针通过，并重新执行带进度输出的建表，明确得到：

```text
Models: 11
Tables before: 0
Tables after: 11
CONSTRAINT_TEST_SCHEMA_OK
```

仅使用 ORM create_all 在隔离空库建表，不是正式迁移。

### 2. 约束验证结果

| 表 | 今日通过的样例验证 | 边界 |
|---|---|---|
| outcome_reviews | confirmation 接受 NULL/confirmed/disputed，拒绝非法值；评分接受 NULL/1–5，拒绝 0/6；would_repeat 接受 NULL/yes/no/maybe，拒绝非法值；case_id、user_id 外键 | 联合主键昨天已通过；未验证私密反馈权限 |
| outcome_revisions | 同一决策 V2/V3 共存，重复 case_id/revision 被拒绝；case_id、old_reported_by、revised_by 外键，旧上报人可空 | 未验证版本递增、审计不可修改或操作权限 |
| outcome_review_archives | 不同用户/版本可共存，重复三字段联合主键被拒绝；case_id、user_id 外键 | 未验证归档访问权限 |
| decision_constraints | 同一决策 A/B 各一条，重复侧被拒绝；side 接受 A/B，拒绝 X；金额接受 NULL/0/10，拒绝 -1；时长接受 NULL/1/11，拒绝 0；case_id、submitted_by 外键 | 未验证小写侧值、空白字符、JSON 内容、整数上限或提交权限 |
| compromise_records | 不同决策可分别记录；同一决策即使版本不同也拒绝重复；case_id 和两个用户外键；两个用户均空、任一空、均有效允许 | 不等于双方确认后才计数的业务规则验收 |

所有非法唯一键使用 MySQL 错误码 **1062** 验证，外键为 **1452**，CHECK 为 **3819**。条件表相关检查还核对对应约束名称。所有测试使用事务/保存点，最终整体回滚，并在新会话检查相关表记录数为 0。

按此前列出的 **21 条外键字段引用**，累计已有 **20 条**做过不存在引用的负向样例验证；只剩 `notifications.user_id` 未做。这个数字是外键清单的样例覆盖，不是全项目测试覆盖率，不包含删除/更新引用动作、权限或并发语义。

## 精确停点：通知表模型已读取，测试未执行

刚刚查看了 `backend/app/models/notification.py`：

- `notification_id`：UUID 主键，默认 uuid4。
- `user_id`：非空，外键指向 `users.user_id`。
- `type`：String(50)，可空；`title`：String(255)，可空；`message`：Text，可空。
- `is_read`：Boolean，默认 False。
- `created_at`：可空 DateTime。
- 模型没有声明额外 CHECK 或业务唯一约束。

**下一项是 notifications.user_id 外键验证，不要宣称已通过。**

## 下次怎么继续

### 第一步：只读恢复现场

首先只给这一条命令，等待结果：

```powershell
git -C 'E:\Code\Unity Hub\Code\CoupleJudge' status --short --branch --untracked-files=all
```

随后再单独检查 Docker 状态，不把多条执行命令一次交给用户。若 Docker 未启动，先启动 Desktop；若容器退出，启动后核对 MySQL 和库表。不要假设 tmpfs 数据跨重启保留。

### 第二步：通知表用户外键

确认专用库 11 张表就绪后，准备单条 Docker/Python 测试：

1. 目标必须是 `mysql+pymysql://root@127.0.0.1/btwn_test_constraints?charset=utf8mb4`，网络共享 `container:btwn-mysql-test`，镜像 `couplejudge-backend:local`。
2. 先确认 User、Notification 为空，创建虚构用户，写入一条有效通知作为正向对照。
3. 使用保存点插入引用不存在用户 UUID 的通知，必须捕获 IntegrityError 且错误码为 1452；其他错误不能算通过。
4. 最终整体回滚；新会话确认用户和通知均为 0。
5. 记录结果后再判断下一步，不自动扩展任务或把所有检查都视为完成。

若库不存在则先独立创建；若库存在但无表则确认后建表；禁止为方便重复测试删除已有库或清空未经确认的数据。

### 后续优先事项

- 将两天手动约束及恢复探针工程化为可复跑测试；目前独立脚本只复跑三项并发测试。
- 如继续兼容性检查，应制定剩余项目清单，如 JSON、字符集、时区、枚举大小写/空白、最小权限和真实网络服务，避免无范围地重复逐字段测试。
- 正式 MySQL 迁移链、SQLite 历史顺序保全、持久备份与独立实例恢复、多 worker/云端故障、隐私账户生命周期及平台上线仍未完成。
- 迁移目录没有执行版本，create_all 不能代替正式迁移；现有安全锁继续保留。

## 当前容器与文件

- `btwn-mysql-test` 最后一次测试时正常运行；本次收尾没有停止或删除。断网、无宿主端口映射、数据目录 tmpfs；空 root 密码仅用于这套隔离测试环境。
- 当前已验证存在 `btwn_test_constraints` 的 11 张表，所测表的虚构数据均已回滚。没有在收尾时重新全库查询。
- 10 月 29 日原容器中的修订/恢复等数据库不能视为仍存在；10 月 30 日重启后仅看到初始化 btwn_test，随后重建约束库。
- 仓库外三项并发脚本：`C:\Users\Cui\Documents\ChatGPT\查理‘s AI尝试\verify-btwn-mysql.ps1`。运行时创建新的隔离容器并清理自己的容器；不会替原手动容器保存数据。
- 当前应用镜像标签未重新核对摘要，不能仅凭标签认定与昨天镜像完全相同；未来改代码后应核对镜像与挂载测试一致性。

## 进度与结束边界

仍沿用 10 月 29 日的主观 V1 完成度约 **80%–83%**、剩余约 **100–175 小时**的规划估算，没有根据手动约束样例数机械上调。今天无新增全量工时评估，估算不代表上线承诺。

本次用户明确要求结束，今天不再执行通知表或其他测试。不修改真实 SQLite、业务源码或 Alembic 锁；不提交、推送、部署或建立收费资源。

## 证据文件

- [今日详细验证记录](./BTWN_MySQL_Validation_2026-10-30.md)
- [昨日详细验证记录](./BTWN_MySQL_Validation_2026-10-29.md)
- 项目内前次交接：`E:\Code\Unity Hub\Code\CoupleJudge\docs\CoupleJudge_DEV_HANDOFF_20261029.md`

下次可复制开场：

> 继续 BTWN Step 6.80.60。10 月 30 日评价、修订、归档、条件、爱情银行的指定数据库约束样例均通过且回滚。累计 21 条外键引用中 20 条已有负向样例，剩通知表 notifications.user_id；模型已读，测试未做。先只读检查 Git 和 Docker 现场，注意 tmpfs 重启会丢数据，一次一条命令。不动真实 SQLite，不解除 MySQL Alembic 锁，不自动提交、推送或部署。详情见 CoupleJudge_DEV_HANDOFF_20261030.md。
