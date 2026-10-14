# CoupleJudge — 第 5 步（修复模型 + 基础测试）

基于你最初上传的 6 个 SQLAlchemy 模型文件，只修复两处阻断问题，不重构数据模型。

## 这次只覆盖两个文件

- `backend/app/models/user.py`：将时间字段的 SQLAlchemy `TIMESTAMP` 类型注解改为 Python `datetime`，在数据库列上声明 `DateTime(timezone=True)`。
- `backend/app/models/decision.py`：删除文件末尾多余的反引号。

## 新增三个文件

- `backend/requirements.txt`：SQLAlchemy 2.x 依赖。
- `backend/tests/test_models.py`：通过 SQLite 内存数据库检验模型加载和 5 张数据表创建。
- `.gitignore`：忽略本机的虚拟环境、Python 缓存和 `.env` 私密文件。

**已有 `.gitignore` 的话不要覆盖它：将本包里 `.gitignore` 的规则追加到原文件中。**

## Windows / PowerShell 操作

1. 将压缩包中的文件按照相对路径放进项目根目录 `CoupleJudge`；保留已有其他文件。
2. 用 Cursor 或 VS Code 打开整个 `CoupleJudge`，新建终端，确保当前目录在 `CoupleJudge`。
3. 依次执行：

```powershell
py -3 --version
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
cd backend
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

成功时输出大体包含：

```text
Ran 1 test in 0.0xxs
OK
```

该测试只建立 **内存 SQLite** 测试库，不会写入磁盘或操作你的 Supabase/PostgreSQL 项目。

## 本步骤还没有解决的问题

- 业务主键（`str` 和 `uuid.UUID`）尚未统一。
- 尚未跑 PostgreSQL 建表 / Alembic 迁移。
- 尚未实现登录、邀请、决策推荐或前端。
- 建表测试通过 **不代表业务逻辑已正确**。

这些内容将在后续步骤按顺序解决。
