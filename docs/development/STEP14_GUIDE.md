# Step 14 — Disputed outcome revision

版本：`0004_outcome_revisions`。相较 Step 13：新增结果修订与旧评价归档。项目详细操作以根目录 `README_STEP14.md` 为准。

工作流：上报结果版本1 → A/B 各自确认或异议 → **另一人明确提出异议** → 原上报人提交新版本（理由+expected_revision） → 归档旧版本的结果与评价 → 清空当前确认/评价 → A/B 对新版本重新确认。

保护规则：只有原上报人可改、其他情侣不可访问、未登录 401、历史数据保留、不产生让步统计。不涉及真正的微信登录、UI、通知、PostgreSQL、并发一致性认证。

最终验收：本地测试 73 项全部通过；本地备份升级成功；`alembic current` 显示 `0004_outcome_revisions (head)`；`alembic check` 没有新操作。
