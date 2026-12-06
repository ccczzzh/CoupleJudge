# 业务状态机与事件记录

决策、确认、修订、事件/统计；领域逻辑只作参考。

**状态：** reference 为历史项目原始实现，尚未单独通用化。candidate 为隔离候选/未完成或未独立验收的实验；tools 为未来经过独立验收的通用工具。不得将 reference/candidate 当成生产批准。

## 原始参考文件（CoupleJudge）

- [backend/app/models/compromise_record.py](reference/CoupleJudge/backend/app/models/compromise_record.py) — MAIN reference
- [backend/app/services/decision_outcomes.py](reference/CoupleJudge/backend/app/services/decision_outcomes.py) — MAIN reference
- [backend/app/services/decision_proposals.py](reference/CoupleJudge/backend/app/services/decision_proposals.py) — MAIN reference
- [backend/app/services/love_bank.py](reference/CoupleJudge/backend/app/services/love_bank.py) — MAIN reference
- [backend/app/services/outcome_reviews.py](reference/CoupleJudge/backend/app/services/outcome_reviews.py) — MAIN reference
- [backend/app/services/outcome_revisions.py](reference/CoupleJudge/backend/app/services/outcome_revisions.py) — MAIN reference

## 候选资产

[候选收录清单](../../sources/CoupleJudge/stage/README.md)（本机收集脚本成功上传后出现；未上传前不计为已收录）。

## 新工具收录

按 [收录规范](../../CONTRIBUTING.md) 使用 `tools/<tool-name>/<version>/`，维护本分类索引与根 [INDEX](../../INDEX.md)。
