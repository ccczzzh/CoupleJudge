# Step 17 — Couple Decision Recommendation Engine V1（规则与模板）

版本 `rules-v1`；接续第16步；数据库仍为 `0005_love_bank`。

## 1. 工作流程

1. 已认证情侣成员创建 Decision（状态 `created`）。
2. **Partner A 提出 Option A + Reason A；Partner B 提出 Option B + Reason B**。两边信息必须有非空内容。
3. 双方任意一人调用 `POST /api/v1/decisions/{case_id}/recommendation`（请求体无需任何字段）。
4. 后端验证情侣成员身份及关系为 `active`，确认尚未生成推荐、尚未提交结果。
5. 规则与模板根据双方本次方案和 `decision_type`、题目分类，生成 `recommendation` 和 `recommendation_reason`，同时将状态设为 `recommended`。
6. 双方通过 `GET` 读取完全相同的**已保存**推荐，而不是每次重新随机生成。
7. 后续按原有 `outcome` → 双方确认 → Love Bank 的流程继续。建议与最终结果严格分开：用户可以不采纳建议。

## 2. 第一版到底能判断什么？

| 情况 | 行为 |
|---|---|
| 双方方案文本一致（忽略首尾及多余空格、大小写） | 标记 `shared_choice`，建议执行共同方案。 |
| 方案不同，类别可识别 | 标记 `guided_compromise`，使用 food/travel/dating/family/finance/time/entertainment/long_distance 模板。 |
| 无法识别类别 | 使用 `general` 模板。 |
| 题目或理由中触发高风险词 | 标记 `safety_support`，优先提示安全和专业支持；不会裁定具体事实。 |
| 任一方案或理由为空 | `409`，提示先完成两人提交。 |
| 非成员/未知决策 | `404`；未登录 `401`；关系非 active / 已有推荐 / 已有结果 `409`。 |

目前“推荐”特意以**可解释的比较框架、折中方式**为主，**不是**大模型语义分析，**不能**可靠推断经济能力、真实预算、心理动机或判断谁有理。模板不会因为某人写得长就偏向某人。要做真正“选 A/B”的决策，下一阶段应先补充双方认可的**结构化硬约束**（可用时间、预算上限、地点距离等），并设计可审计、允许弃权的决策规则，而不是用主观词权重伪造客观结论。

## 3. API 响应示例

```json
{
  "case_id": "...UUID...",
  "status": "recommended",
  "category": "food",
  "strategy": "guided_compromise",
  "recommendation": "建议先协商满足双方需求的安排。先比较两种选择的预算、用餐时间和口味；如果都可接受，可以分两次安排，或一起选一个双方都愿意的餐厅。",
  "recommendation_reason": "双方分别提出了不同方案并填写了理由。当前为可解释的规则模板，没有验证文本真实性，也不会根据理由长短、性别、历史支持次数或满意度决定谁胜出。",
  "rule_version": "rules-v1"
}
```

## 4. 安全和隐私

- 所有业务接口通过 `get_current_user_id` 获取服务端已核验身份；微信登录仍待接入，生产使用前保持 `401`。
- 不调用外部 AI 服务；不发送用户的方案、理由到第三方模型。
- 非成员收到 `404`，不泄露该决策是否存在。
- Love Bank 数据没有被引入推荐引擎依赖，也不读取满意度或以支持次数决定谁获推荐。
- “敏感词”只能作为低成本的**保守提醒**，漏判与误判均可能发生；上线前需扩展安全规则、申诉与拒绝自动判断机制。
- 一次 POST 只创建一份已保存推荐；并发重复提交的数据库级幂等保障尚可继续增强（生产上线前处理）。

## 5. 文件改动

新增：`backend/app/services/decision_recommendations.py`、`backend/app/schemas/recommendations.py`、`backend/app/api/recommendations.py`、`backend/tests/test_step17_recommendations.py`。更新：`backend/app/main.py`、本阶段文档。**不修改 SQLAlchemy Model，也无新的迁移脚本**。

## 6. 后续 TODO

- [ ] 微信登录与正式后端身份认证（短信验证码问题仍待解决）。
- [ ] 结构化决策条件、对等约束与能够解释的 A/B/折中判定。
- [ ] 分类规则的边界案例和真实用户的可用性测试。
- [ ] 提醒用户规则建议仅供参考，涉及暴力或胁迫时提供独立安全入口。
- [ ] 测试并发提交，制定可靠幂等/锁策略。
- [ ] Taro 决策输入、建议展示、结果回访页面。
- [ ] 历史案例匹配前先设计充分的用户授权、脱敏与删除流程。
