# 之间 · BTWN｜2026-10-27 完成事项与下一步

**收工结论：今天的本地开发任务及后端回归完成，可以收工。** 生产迁移 Step 6.80.60 仍在进行，**不意味着正式上线就绪**。

## 1. 今日确认完成

| 编号 | 事项 | 验收证据 |
|---|---|---|
| 1 | 发现并修复 V1→V2 同版本双请求并发 | 由 **200+500** 修复到 **200+409**；诊断原因为 `outcome_review_archives` 主键 `IntegrityError` |
| 2 | 增加数据库 CAS 保护 | `backend/app/services/outcome_revisions.py`；抢占旧版本失败抛出 ValueError→409 |
| 3 | 新增隔离修订并发回归测试 | `backend/tests/test_http_concurrency_revision.py`；两个请求到达屏障 |
| 4 | 数据持久化验收 | V2、修订历史 1 条、旧评价归档 2 条、爱情银行新增 0 条 |
| 5 | 修复 409 中文乱码 | “结果版本已变化，请刷新后重试” 已在响应中正确显示 |
| 6 | 修复 MySQL 历史排序语法 | 移除 `.nulls_last()`，分别静态编译 SQLite/MySQL 排序语句通过 |
| 7 | 兼容 MySQL 用户字段类型 | 9 字段 `with_variant` 适配，SQLite 旧 `VARCHAR` 迁移结构未被改坏 |
| 8 | 专项迁移测试 | **6/6 OK（10.798 秒）** |
| 9 | 最新全量后端回归 | **216/216 OK（48.943 秒）**，最终修复后运行 |
| 10 | Git 工作区状态核查 | 正好 3 个 `M`、1 个 `??`，没有其它异常文件；**未 Commit/Push** |

## 2. 今天修改/新增的四个源代码文件

```text
 M backend/app/api/decisions.py
 M backend/app/models/user.py
 M backend/app/services/outcome_revisions.py
?? backend/tests/test_http_concurrency_revision.py
```

这些修改存在于用户**本地 Windows 项目**。该收工 ZIP 仅是文档包，**不包含上述源代码**，不能当作源码备份。

## 3. 仍未完成 / 不可误报

- MySQL 8.0 **实库**建表、ORM、Alembic 迁移及 InnoDB 多请求/多实例竞争测试没有做；此前 11/11 DDL 静态编译发生在 User 最终方言类型修复之前，**最终模型须重新跑全量 DDL 编译**。
- MySQL 旧数据的真实顺序迁移没有设计完成。SQLite `rowid DESC` 与 MySQL `case_id DESC` 仅分别保证特定排序；UUID **不能恢复插入历史**。
- 云托管 Dockerfile、`.dockerignore`、MySQL 驱动、生产配置、备份/恢复、冷启动、限流、审计监控及回滚还没有在生产环境验收。
- 微信小程序名/头像/简介及主类目已通过，但**备案未完成**，现需有效中国身份证照片。此前在微信云托管创建环境对话框已取消，未创建云资源。
- 弱网 GET 恢复已验收，但真实“POST 成功保存、响应丢失”的前端闭环尚未实测。
- 完整用户隐私、删除/注销/解绑、双方数据权属等仍为正式发布前待办。

## 4. 下次开工第一步

继续 **Step 6.80.60**，第一步只读核查 Git 差异，确认今天的四个文件准确且没有敏感内容。示例：

```powershell
cd "E:\Code\Unity Hub\Code\CoupleJudge"
git status --short
git diff --stat
```

然后逐文件审查、决定 Commit；**先不要假定远程已 Push**。之后再做最终 ORM MySQL DDL 编译和实库验证。每次仅一个小步骤，回传结果后继续。

## 5. 用户本机已有备份与安全保护

- 今天多个 Python 源码补丁都在仓库外 `E:\Code\Unity Hub\Code\CoupleJudge_local_archive\source_backups\` 留下时间戳备份。
- 2026-10-26 已利用 SQLite backup API 生成仓库外快照，并在另一个仓库外数据库进行完整性/外键/行数的隔离恢复测试；用户的开发数据库没有因为本日补丁脚本而被覆盖。
- GitHub 远程内容可能老于本地；**请在逐项比较后再把收工包的 README、TODO 和 Handover 放回仓库**。禁止覆盖更高版本的本地文档。

## 6. 下次对话的一句话

> 继续 BTWN Step 6.80.60。2026-10-27 本地后端回归最新 **216/216 OK（48.943s）**，CAS 解决 V1→V2 并发 200+500，现 200+409；MySQL 排序和 9 个 User 字段用 `with_variant` 兼容旧 SQLite Alembic。上次 Git 状态 3M+1??，未提交推送。先做只读 Git diff 验收，再检查最终模型 MySQL 11 表 DDL；不动真实 SQLite，不创建云资源，不提前进入 Step 6.80.61。
