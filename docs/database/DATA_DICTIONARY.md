# CoupleJudge 数据字典 v0.2（第 7 步纠正）

> 本文档以第 6 步可运行模型为基础，按用户确认的产品规则纠正第 7 步的 Option 归属。尚未连接线上数据库。

## 1. 必须遵守的规则

- `couples.partner_a_id` 对应的用户 **亲自提出** `decisions.option_a`，理由写入 `decisions.reason_a`。
- `couples.partner_b_id` 对应的用户 **亲自提出** `decisions.option_b`，理由写入 `decisions.reason_b`。
- **不允许 Partner A 给 Option B 填内容，也不允许 Partner B 给 Option A 填内容。**
- 两人可以先后异步提交各自方案；一方尚未提交时，其对应方案字段可为空。
- `created_by` 代表谁创建了这次决策，**不改变**上述 A/B 归属。
- `recommendation` 是系统建议；`final_decision` 是真实最终选择；两者必须分开。
- 最终选择 A/B/折中或未决定，以及谁支持了谁，属于**结果回访环节**，不等于任何人事先又选择了一次 A/B。
- 历史支持/让步记录不影响本次推荐；对关系贡献的展示应避免简单地将不同意见解释为输赢。

## 2. 现有数据表（不增加第六张表）

| 表 | 模型 | 关键数据 | 当前状态 |
|---|---|---|---|
| `users` | `user.py` | 用户信息、微信 OpenID、邀请码字段 | 已建模型；登录服务尚未实现 |
| `couples` | `couple.py` | `partner_a_id`, `partner_b_id`, `status` | 已建模型；绑定服务尚未实现 |
| `decisions` | `decision.py` | `option_a`, `reason_a`, `option_b`, `reason_b`, `recommendation`, `final_decision`, `status` | 已建模型；本步骤新增身份校验型提交服务 |
| `compromise_records` | `compromise_record.py` | `case_id`, `compromising_user_id`, `supported_user_id` | 已建模型；自动识别尚未实现 |
| `notifications` | `notification.py` | `user_id`, `type`, `is_read` | 已建模型；通知业务尚未实现 |

`base.py` 为 ORM 基类，不单独创建表。各主键及外键 UUID 类型沿用第 6 步统一方案。

## 3. A/B 提案写入服务（本步骤新增）

文件：`backend/app/services/decision_proposals.py`。

调用 `submit_partner_proposal(session, case_id, actor_user_id, option, reason)`：

- 根据已有 `Decision.couple_id` 查出 `Couple`；只允许关系内两位用户提交。
- 根据 `partner_a_id` / `partner_b_id` 自动确定要写入 A 还是 B。前端**不能指定数据库字段**。
- 当前仅在 `couple.status == 'active'` 且 `decision.status == 'created'` 时可编辑。
- 同一方可以在进入推荐阶段前更新自己的一侧；不能修改另一方。
- 函数 `flush` 但不 `commit`；上层交易负责最终提交或回滚。
- 此处 `actor_user_id` 必须由未来后端的微信登录会话验证后提供，**不能直接相信前端声称的 user_id**。

本步骤验证的是服务层对字段归属的处理，不包含 API、登录鉴权或真正线上访问安全。

## 4. 已纠正的旧设计

此前误加的 `decision_positions` **不符合本项目既定规则**，因此删除 `backend/app/models/decision_position.py` 和 `backend/tests/test_decision_positions.py`。
当前 `decisions` 已有对应字段，因此**不需要**额外的 `decision_positions` 表。

## 5. 下一步（未实现）

- [ ] 微信认证、绑定邀请和情侣身份权限，确认 A/B 分配时机。
- [ ] 决策创建及提案提交 API；何时对双方展示理由；如何触发推荐。
- [ ] 保存结果选项的规范枚举（A / B / OTHER / NO_DECISION），结果提交方及双方确认规则。
- [ ] 双方分别填写满意度/反馈，而不是只保存单个总评分。
- [ ] 结果回访后再识别支持/让步，不要直接推断自愿程度。
- [ ] PostgreSQL 真实建表/迁移与访问控制测试。
- [ ] 检查 `IDTable.xlsx` 中邀请码归属冲突，后续统一。
