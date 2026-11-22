# 之间 · BTWN — G01-B5.2A 受控迁移与恢复方案（设计稿）

**日期：** 2026-11-21  
**状态：** DESIGN / REVIEW ONLY / NO-GO  
**已验证工作基线：** 用户本机 Git `review/g01-b1-recovery-20261121`，HEAD `7a8d2e0`，工作区 clean；`main` 保持 `527eb915b20258047a8a9d4bfec2f2ef3599db8d`。上述结论依据用户提交的终端输出，不代表本文可直接访问 Windows 实时目录。  
**本机静态审查：** `G01_B5_1_STATIC_SAFETY_HOLDS_PASS`，表示预期的路由/迁移禁用状态保持，**不是**迁移测试或上线批准。

## 1. 实际代码核对

依据本会话上传的 `G01_R2_Review_20261121.zip` 内 `G01/backend/migrations/versions/0009_g01_unlink_lifecycle.py` 以及受保护 `main` 中的 `docs/BTWN_STEP05D_7A_G01_Migration_Activation_Safety_Spec_v1.md`：

- `0009_g01_unlink_lifecycle` 的 `down_revision` 是 `0008_wechat_auth_sessions`；正式 `upgrade()` 和 `downgrade()` 均主动抛异常。
- `_review_only_upgrade_blueprint()` 是参考蓝图，不是经授权的执行入口；不得从 `upgrade()` 简单调用它。
- 蓝图设计包含 **3 个 `couples` 新列、4 张新表、3 个新索引及 4 个 SQLite 触发器**，并从已核验的原始关系填充 `current_couple_memberships`。
- 预检函数拒绝同一用户处于多个 active/paused 关系、同一情侣自绑定、缺失 User、`is_couple_linked` 标记不一致。
- 既有 `unlinked` 记录可能缺少解绑时间与方法；不得编造它们。迁移新建映射时间不是旧关系的原始绑定时间。
- 当前 G01 写锁仅适用于 SQLite。**不得把 SQLite 方案声称为 MySQL 可用**。

### 对象数目说明

以上是静态蓝图对象清单，不是已成功创建的数据库对象。执行顺序和事务安全性必须由独立的隔离测试证明。

## 2. 建议的受控迁移入口：禁止默认目标

实施一个**单独的、默认拒绝执行的 SQLite 一次性启动器**（下一阶段审查代码；本阶段不生成/运行数据库写入程序）。它必须满足：

1. **显式允许范围。** 仅接受启动器自行创建、具有不可猜测唯一名称的临时 synthetic SQLite 文件；路径位于专用测试目录。禁止接收现成数据库路径、项目 `instance/` 默认开发库、生产/测试共用库、网络路径、符号链接、reparse point 或跨文件系统跳转。真实数据即使复制进临时目录也不在此次授权范围。
2. **真实目标识别。** 用操作系统可验证的文件身份/打开句柄对比，拒绝路径替换与重解析；对 Windows reparse/symlink、TOCTOU 的控制若不能证明有效，必须 fail-closed。不能仅靠 `Resolve-Path` 或字符串前缀判断安全。
3. **前置版本约束。** 在同一固定连接中确认 SQLite 方言、版本精确等于 `0008_wechat_auth_sessions`、预期表/列/索引/外键指纹，无 `0009` 部分对象和未知扩展；任何偏差停止。禁止 `stamp` 绕过真实迁移。
4. **维护窗口。** 迁移时不得有 app worker、后台 writer 或另一个 Alembic/CLI 连接写入；仅 synthetic fixture 时也需要并发竞争反例测试。真实环境另需可核实的停写/启动闸口。
5. **备份先行。** 使用 SQLite 受控 backup API 制作一致性备份，不盲拷贝 WAL 模式数据库文件；记录原库和备份的文件身份、版本、数据指纹、`integrity_check`、权限及散列。数据与密钥不落入日志。
6. **单连接、单事务。** 在读取迁移敏感数据前使用同一个物理 SQLite 连接显式 `BEGIN IMMEDIATE`，确认事务存在；所有预检、14 个 schema 操作、映射 backfill 和 `alembic_version` 更新共用该连接与事务，禁止隐式提交与连接切换。失败时同连接 `ROLLBACK`，独立重开连接验证未改变。
7. **完成后不直接放行。** 比较旧表记录、G01 schema/ORM 指纹、唯一性/触发器行为、`PRAGMA integrity_check` 与 `PRAGMA foreign_key_check`，确认迁移版本、当前成员映射 1:1/每对 A+B，以及未泄露私人反馈和 token。随后演练从独立备份恢复。
8. **不可逆关闭方式。** 不提供破坏性 downgrade。升级已提交但应用失败时，先停用应用，再从已核验备份恢复；恢复失败时保持封锁，绝不重新 stamp/删除表当修复。

## 3. 隔离 synthetic 磁盘验收矩阵（尚未执行）

| ID | 场景 | 通过标准 |
|---|---|---|
| M01 | 全新临时文件创建、路径与文件身份校验 | 只接受启动器自己生成的 synthetic fixture；全部外部/默认目标拒绝 |
| M02 | `0008` 正常数据升级 | 版本到 `0009`，G01 目标 schema 指纹一致，旧数据字节语义不变 |
| M03 | 重复/自绑定/缺失用户/flag 冲突 | 在任何 DDL 前拒绝；原文件、版本、schema、数据不变 |
| M04 | 中途 DDL、backfill、version 写入逐点异常 | 整个迁移回滚，重开连接对照原库指纹一致 |
| M05 | 迁移期间竞争写入 | 正确拒绝或排队，无部分结构、脏写、权限复活 |
| M06 | WAL 与普通 journal 模式 | 两种模式在受控备份、事务、恢复后 integrity/foreign-key 检查均通过 |
| M07 | 迁移成功后旧表数据审计 | 非 G01 表及历史记录未丢失或被擅自改写；旧 unlinked 元数据仍真实 |
| M08 | 约束、触发器、ORM 反射对照 | 确认约束/索引/触发器、审计不可修改、成员 side 和幂等唯一性 |
| M09 | 从迁移前备份恢复 | 独立恢复目标经版本/数据/完整性验证恢复为 `0008` |
| M10 | SIGKILL/进程崩溃与真实断电边界 | 进程崩溃可以 synthetic 验证；物理断电需另设测试，不能从 kill 结果推定 |
| M11 | 各种拒绝目标（现有库、symlink/reparse、网络路径、未知版本） | 停止且零副作用；Windows 窗口句柄安全单独出具证据 |
| M12 | 公开 Alembic/CLI/原始 app 入口绕行 | 仍保持 fail-closed，无直接调用蓝图、stamp 或默认目标绕过 |

**特别注意：** 以上计划未执行，不可写成 PASS。为避免重复计数，测试数量不和已完成的 161 项合成/回归测试直接相加作为发布覆盖率。

## 4. G01 与生产部署之间的额外依赖

- **SQLite vs MySQL：** SQLite 合成迁移可检验迁移设计，但不会验证 MySQL；若实际生产数据库为 MySQL，必须单独设计 MySQL 迁移、唯一约束、锁和隔离级别，不能直接复用本启动器。
- **入口闸口：** 先前 R20 的 9 个生产安全闸口依旧 OPEN；数据库迁移成功也不等于真实 worker、认证 ingress、全部写入点、备份调度和恢复权限得到证明。
- **隐私闭环：** G01 解除关系与 G02 注销、G03 数据导出、G04 删除/匿名化、G05 政策告知是不同工作流；必须分别通过验收。
- **路由：** 在独立验证之外，生产 `main.py` 中 G01 Draft 路由继续不注册；迁移一旦完成也不得自动激活路由。

## 5. G01-B5.2A 的结论与下一动作

**本设计阶段可认定完成：** 源代码蓝图/约束核对、受控启动器契约、synthetic 磁盘验收矩阵和拒绝执行条件的定义。

**仍为 OPEN：** 启动器实际实现、独立审核、synthetic disk 运行、Windows symlink/reparse 保护证明、磁盘备份/恢复演练、真实 Alembic 集成、MySQL、正式路由激活、线上/双设备验收。

**下一动作 B5.2B：** 在独立评审及明确授权**仅针对新建 synthetic 临时 SQLite 文件**后，制作并运行受控启动器和故障注入用例；不得运行仓库默认 `alembic upgrade head`，不得接触现有 dev/prod/用户数据库。B5.2B 的完成也不解除 V1.0 NO-GO。
