# CoupleJudge — 数据库迁移指南（第 11 步）

## 为什么使用 Alembic

在第 10 步，`scripts.init_local_db` 通过 `Base.metadata.create_all` 为**全新 SQLite 文件**创建六张业务表；该操作不能在已有表中可靠追加新字段，也不会自动管理不同版本的数据库结构。

第 11 步引入 Alembic，使“Python 模型版本”“数据库表结构版本”能够对齐，避免未来需要重置数据。

## 当前数据库现状

- `users` — 用户数据
- `couples` — 情侣关联
- `couple_invites` — 邀请记录
- `decisions` — 决策记录（Partner A 提 Option A / Partner B 提 Option B）
- `compromise_records` — 让步记录
- `notifications` — 通知记录

Alembic 额外创建自己的 `alembic_version` 版本表。它不属于产品业务表。

## 当前版本号

`0001_initial`：完整的现有六表模型。对**新数据库**可用 `upgrade head` 建表；对**已存在的第 10 步数据库**，应先通过严格结构校验和自动备份，再 `stamp` 为该版本。

## 操作步骤

见项目根目录里的 `README_STEP11.md`。以下命令均从 `backend/` 执行：

```powershell
..\.venv\Scripts\python.exe -m alembic -c alembic.ini current
..\.venv\Scripts\python.exe -m alembic -c alembic.ini history
..\.venv\Scripts\python.exe -m alembic -c alembic.ini check
```

## 后续每次修改数据模型时的流程

1. 提前备份现有数据库并确认可恢复。
2. 修改 `app/models/` 中的目标模型。
3. 创建新的迁移草案，例如 `python -m alembic -c alembic.ini revision --autogenerate -m "describe change"`。
4. **人工检查**生成的迁移脚本；尤其要检查字段重命名、SQLite 批处理重建表、默认值与外键关系，避免误判为删列加列。
5. 在**数据库副本**上运行 `upgrade head` 和集成测试，验证旧记录仍然完整。
6. 测试通过后再升级正式本地开发数据库。

**注意：** 当前迁移环境明确禁止连接 PostgreSQL/Supabase。正式部署前，应另行设计 PostgreSQL 迁移方式，并在测试数据库验证。

## 安全与限制

- `0001_initial` 的 `downgrade` 主动拒绝，禁止清空既有业务表。
- 对已有数据库，仅运行一次 `scripts.baseline_existing_db`。该命令会检查表、字段、主外键、唯一约束、索引、检查约束，并通过 SQLite 备份 API 创建备份。
- `alembic check` 只能检测 Alembic 自动比较所能发现的结构差异，并非全量数据校验。
- `backend/instance/` 内的数据库和备份绝不能提交 GitHub。
- 本步骤不修改现有 API 的身份校验规则；未登录访问返回 `401` 是预期行为。

## Step 12 增量迁移：0002_outcomes（2026-10-14）

旧版文档的 `0001_initial (head)` 属于 **第 11 步** 的预期；安装第 12 步文件后，head 更新为 `0002_outcomes`，无需重新执行 baseline。

已有 `0001_initial` 数据库在 `backend` 目录中运行：

```powershell
..\.venv\Scripts\python.exe -m scripts.upgrade_step12
..\.venv\Scripts\python.exe -m alembic -c alembic.ini current
..\.venv\Scripts\python.exe -m alembic -c alembic.ini check
```

升级脚本会备份数据库并核对旧数据保留。当前版本预期：`0002_outcomes (head)`。如果错误，请先检查 `instance/backups/`，不要直接删除/初始化数据库。

本阶段仍只支持本地 SQLite，PostgreSQL/Supabase 迁移尚未验证。
