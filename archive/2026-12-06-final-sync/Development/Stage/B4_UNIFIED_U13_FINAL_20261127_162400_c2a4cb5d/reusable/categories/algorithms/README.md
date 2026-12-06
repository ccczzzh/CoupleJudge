# 算法与随机选择

加权随机、推荐算法及规则测试。

**状态：** reference 为历史项目原始实现，尚未单独通用化。candidate 为隔离候选/未完成或未独立验收的实验；tools 为未来经过独立验收的通用工具。不得将 reference/candidate 当成生产批准。

## 原始参考文件（CoupleJudge）

- [backend/app/services/decision_recommendations_v2.py](reference/CoupleJudge/backend/app/services/decision_recommendations_v2.py) — MAIN reference
- [backend/app/services/keyword_weighted_random.py](reference/CoupleJudge/backend/app/services/keyword_weighted_random.py) — MAIN reference
- [backend/tests/test_structured_random_advice.py](reference/CoupleJudge/backend/tests/test_structured_random_advice.py) — MAIN reference

## 候选资产

[候选收录清单](../../sources/CoupleJudge/stage/README.md)（本机收集脚本成功上传后出现；未上传前不计为已收录）。

## 新工具收录

按 [收录规范](../../CONTRIBUTING.md) 使用 `tools/<tool-name>/<version>/`，维护本分类索引与根 [INDEX](../../INDEX.md)。
