# 第16步：历史统计与温和提醒

## 本次完成

- 延续原有 API `GET /api/v1/couples/{couple_id}/love-bank`（响应结构不变）。
- 新增 `GET /api/v1/couples/{couple_id}/love-bank/insights?days=30&include_message=true`。
  - 最近 7–90 天、默认 30 天；各方支持次数，最新连续支持数。
  - 连续 5 次出现一次温和提示；连续 8 次采用更高提醒级别，**不重复创建通知**。
  - A/B 看到的提示文字不同；`include_message=false` 时只返回统计，不生成提示。
- 新增 `GET /api/v1/couples/{couple_id}/love-bank/history?limit=10`。
  - 返回最多 1–20 条已验证支持记录；不返回个人满意度、私密反馈或双方原始理由。
- 本次不改数据库结构、不新增 Alembic 迁移：数据库版本保持 `0005_love_bank`。

## 安装

1. 停止 FastAPI（Ctrl+C）。
2. 把 ZIP 中 `backend/`、`docs/` 两个目录合并至项目根目录；仅覆盖 ZIP 包含的同名文件。
3. **勿删除** `.git`、`.venv`、`backend/instance`；不需要重新运行 `init_local_db` / `upgrade_step15`。
4. 在 `CoupleJudge/backend` 执行：

```powershell
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
..\.venv\Scripts\python.exe -m alembic -c alembic.ini current
..\.venv\Scripts\python.exe -m alembic -c alembic.ini check
```

预期：95 项测试全部通过；`0005_love_bank (head)`；`No new upgrade operations detected.`

## 可选：打开接口文档

```powershell
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

打开 http://127.0.0.1:8000/docs ，查看 `love-bank` 分组下两个新接口。真实微信身份验证还没有接入，直接测试受保护接口出现 `401` 属于**预期安全行为**。单元测试通过依赖覆盖模拟认证用户。

## 数据口径与限制

- Partner A 提出 Option A，Partner B 提出 Option B。
- 选 A 且双方确认 → B 支持 A；选 B 且双方确认 → A 支持 B。
- `other`、`undecided`、单方确认、争议、旧版本与未验证旧记录不计入。
- "连续"只在已验证的明确支持方向的记录之间计算，**不等于连续所有决策**。
- 最近30天统计和提醒窗口一致，但原有汇总 API 仍显示全历史已验证次数。
- 只是**在应用打开统计页时供展示的提示文字**；此阶段不会保存通知、不会发微信订阅消息或推送。
- 提示语言帮助彼此理解，而不是责备、强制平衡，不用来决定推荐、不生成关系健康评分。
- 用户若不想显示提示，前端可传 `include_message=false`。未来正式推送前必须增加订阅/退订、节流和隐私策略。
