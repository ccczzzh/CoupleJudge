# Step 13 双方确认与独立满意度反馈

执行步骤见项目根目录提供的 `README_STEP13.md`（下载压缩包根目录）。

**数据库版本**：`0003_outcome_reviews`

**新增表**：`outcome_reviews`，以 `(case_id, user_id)` 为联合主键。共同确认 = Partner A + Partner B 均明确选择 `confirmed`。当有人提出 `disputed` 时，结果不再视为双方确认；争议处理、撤回、修改结果暂不支持。

**接口**：`POST .../outcome/confirmation`、`POST .../outcome/feedback`、`GET .../outcome/reviews`。历史结果单次上报仍留在 `decisions`；个体评分与意见不会合并成一个情侣总评分。

**禁止自动推断让步**：本阶段不填充 compromise_records，也不改变任何推荐逻辑。真实微信登录仍未开放。
