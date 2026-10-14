# 第 12 步：决策结果追踪 · 安装与验证（本地 SQLite）

## 本次完成

- Partner A 提出 Option A，Partner B 提出 Option B；两者的归属**不改变**。
- 允许情侣一方报告最终选择（A / B / 其他方案 / 未决定）。
- 可选的 1–5 分满意度、是否愿意重复选择、是否解决争议。
- 保存报告者 ID 和报告时间；同一决策结果只能提交一次，防止覆盖。
- 查询结果只对这对情侣开放，其他人返回 404；真正的微信身份验证未开发，现实调用仍会是 401。
- 不生成 AI 建议、不推断让步、不自动更新爱情银行。
- 使用 Alembic 迁移从 `0001_initial` 升级到 `0002_outcomes`，**不清除现有六张表数据**。

## 操作前

1. 确认第 11 步已完成，`alembic current` 返回 `0001_initial (head)`（升级文件安装后，版本可能只显示 `0001_initial`，这是正常的）。
2. 在 Cursor/PowerShell 中停止 Uvicorn：按 `Ctrl+C`；关闭所有可能占用 SQLite 的程序。
3. 你的 `backend/instance/` 已被 `.gitignore` 排除，**不要将 SQLite 数据上传到 GitHub**。
4. 将本补丁包 `backend/`、`docs/` 复制到项目根目录，Windows 允许合并及替换同名文件。

## Step A：检查测试

在 `CoupleJudge\backend` 目录执行：

```powershell
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

预期：`Ran 51 tests ... OK`。这些测试使用独立临时 SQLite，不会迁移你的正式本地开发数据库。

## Step B：在本地数据库创建安全备份并迁移

```powershell
..\.venv\Scripts\python.exe -m scripts.upgrade_step12
```

脚本会先检查 SQLite 完整性、六张业务表和原版号，利用 SQLite 在线备份机制在 `instance/backups/` 生成备份，随后升级到 `0002_outcomes` 并核对业务表记录数量。

**只执行一次。** 若提示版本已是 `0002_outcomes`，不要重复迁移。出现错误时请发完整报错，不要删除数据库或重新运行 `init_local_db` 或 `baseline_existing_db`。

## Step C：核实 Alembic 状态

```powershell
..\.venv\Scripts\python.exe -m alembic -c alembic.ini current
..\.venv\Scripts\python.exe -m alembic -c alembic.ini check
```

预期包含：

```text
0002_outcomes (head)
No new upgrade operations detected.
```

**注意**：本步骤的迁移命令只操作本地 `.sqlite3`，不操作 Supabase/PostgreSQL。

## Step D：查看 API（可选）

```powershell
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

在浏览器访问 `http://127.0.0.1:8000/docs`，查看 `outcomes` 一组的新接口。
由于尚未建立微信登录，会返回 401，这是正确的安全保护；**不要为了测试而加入客户端伪造用户 ID 的入口**。自动测试使用安全的模拟身份。

## 常见问题

- **测试通过但迁移失败**：不要删除数据库；检查终端完整错误、确保旧版本为 `0001_initial`。
- **Windows WinError 32**：关闭 SQLite 查看器、正在运行的 API、其他 Python 进程后重试；不要直接删除数据库。
- **`alembic check` 有变更**：不要自动生成并执行迁移；把输出发送回来核对。
- **自定义其他结果**：`other_detail` 必填，不能在 A/B/未决定时提供。
- **用户结果争议**：当前尚无第二人确认或更改结果的业务流程；第 13 步之前不应把它用于关系贡献评分。

## 下一步

- 先讨论“结果报告由另一人确认”以及“双方各自的满意度”。
- 随后再设计自动让步识别；不要将“选了对方方案”自动等同于自愿让步。
- 微信注册验证码问题继续暂缓，不影响本地服务开发。
