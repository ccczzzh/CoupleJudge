# 认证、授权与并发安全

Bearer、会话撤销、授权、幂等、Safe Send、进程监督；候选不等于生产通过。

**状态：** reference 为历史项目原始实现，尚未单独通用化。candidate 为隔离候选/未完成或未独立验收的实验；tools 为未来经过独立验收的通用工具。不得将 reference/candidate 当成生产批准。

## 原始参考文件（CoupleJudge）

- [backend/app/api/auth.py](reference/CoupleJudge/backend/app/api/auth.py) — MAIN reference
- [backend/app/dependencies.py](reference/CoupleJudge/backend/app/dependencies.py) — MAIN reference
- [backend/app/models/auth_session.py](reference/CoupleJudge/backend/app/models/auth_session.py) — MAIN reference
- [backend/app/services/wechat_auth.py](reference/CoupleJudge/backend/app/services/wechat_auth.py) — MAIN reference

## 候选资产

[候选收录清单](../../sources/CoupleJudge/stage/README.md)（已收录历史候选，见下方文件链接）。

## 新工具收录

按 [收录规范](../../CONTRIBUTING.md) 使用 `tools/<tool-name>/<version>/`，维护本分类索引与根 [INDEX](../../INDEX.md)。

<!-- CJ-B4-IMPORT-BEGIN -->
## CoupleJudge B4 候选资产（2026-11-25）

共 45 个分类文件；均为历史候选/参考，不是独立通用工具，不执行、不声明生产批准。

- [patches/b4_4a_f02_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_4a_f02_r1.py) · candidate · `dc941bf8b9b6`
- [patches/b4_4b1_write_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_4b1_write_r1.py) · candidate · `30d75fc9a9c9`
- [patches/b4_4b2a_http_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_4b2a_http_r1.py) · candidate · `43a3af934b70`
- [patches/b4_4b2b_terminal_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_4b2b_terminal_r1.py) · candidate · `eb534444133a`
- [patches/b4_5a_safe_send_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_5a_safe_send_r1.py) · candidate · `cd53b669573b`
- [patches/b4_5b_main_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_5b_main_r1.py) · candidate · `ac458929054a`
- [patches/b4_6a_private_get_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_6a_private_get_r1.py) · candidate · `6dbc50e89dec`
- [patches/b4_6b1_pending_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_6b1_pending_r1.py) · candidate · `786ced395d1e`
- [patches/b4_6b2_write_send_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_6b2_write_send_r1.py) · candidate · `4e0f8b7a2ecf`
- [patches/b4_6c1_account_invite_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_6c1_account_invite_r1.py) · candidate · `8c5e53b4ff8b`
- [patches/b4_6c2_unlink_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_6c2_unlink_r1.py) · candidate · `f069aba13edb`
- [patches/b4_8a_supervisor_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_8a_supervisor_r1.py) · candidate · `1dd96c2474bb`
- [patches/b4_9b3a_protocol_r2.py](candidate/CoupleJudge/B4_20261125/patches/b4_9b3a_protocol_r2.py) · candidate · `d48987074249`
- [extracted_latest_patch_definitions/backend/app/api/auth.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/auth.py) · candidate · `e08a449d4f8a`
- [extracted_latest_patch_definitions/backend/app/api/couples.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/couples.py) · candidate · `c3eb19e7f943`
- [extracted_latest_patch_definitions/backend/app/api/decision_constraints.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/decision_constraints.py) · candidate · `9e818c4bc061`
- [extracted_latest_patch_definitions/backend/app/api/decision_invitations.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/decision_invitations.py) · candidate · `623008ef5dec`
- [extracted_latest_patch_definitions/backend/app/api/decisions.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/decisions.py) · candidate · `a08d46910f99`
- [extracted_latest_patch_definitions/backend/app/api/g01_unlink_candidate.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/g01_unlink_candidate.py) · candidate · `d1d52640103d`
- [extracted_latest_patch_definitions/backend/app/api/love_bank.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/love_bank.py) · candidate · `a825a5ee377c`
- [extracted_latest_patch_definitions/backend/app/api/outcome_reviews.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/outcome_reviews.py) · candidate · `1592f2cab1ba`
- [extracted_latest_patch_definitions/backend/app/api/outcome_revisions.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/outcome_revisions.py) · candidate · `6b79b4f502a3`
- [extracted_latest_patch_definitions/backend/app/api/outcomes.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/outcomes.py) · candidate · `93d51f6e29b7`
- [extracted_latest_patch_definitions/backend/app/api/recommendations.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/api/recommendations.py) · candidate · `8bdcd8eeaf22`
- [extracted_latest_patch_definitions/backend/app/schemas/couple_unlink.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/schemas/couple_unlink.py) · candidate · `b0e9e4aeb720`
- [extracted_latest_patch_definitions/backend/app/services/couple_access.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/couple_access.py) · candidate · `bd8928062bde`
- [extracted_latest_patch_definitions/backend/app/services/couple_business_write.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/couple_business_write.py) · candidate · `120e5f43aea3`
- [extracted_latest_patch_definitions/backend/app/services/couple_linking.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/couple_linking.py) · candidate · `a19bda6deb42`
- [extracted_latest_patch_definitions/backend/app/services/couple_unlink.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/couple_unlink.py) · candidate · `487ab4c8cc36`
- [extracted_latest_patch_definitions/backend/app/services/g01_account_invite_boundary_candidate.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_account_invite_boundary_candidate.py) · candidate · `a018d48a142b`
- [extracted_latest_patch_definitions/backend/app/services/g01_business_write_safe_send_candidate.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_business_write_safe_send_candidate.py) · candidate · `292cc73a31ef`
- [extracted_latest_patch_definitions/backend/app/services/g01_couple_me_safe_send_candidate.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_couple_me_safe_send_candidate.py) · candidate · `32d27f357b18`
- [extracted_latest_patch_definitions/backend/app/services/g01_mysql_f02_stage_v1.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_mysql_f02_stage_v1.py) · candidate · `fd121743a50f`
- [extracted_latest_patch_definitions/backend/app/services/g01_mysql_lock_v2.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_mysql_lock_v2.py) · candidate · `09a58b5b08f1`
- [extracted_latest_patch_definitions/backend/app/services/g01_mysql_read_scope_v1.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_mysql_read_scope_v1.py) · candidate · `64ff47d6b663`
- [extracted_latest_patch_definitions/backend/app/services/g01_mysql_unlink_scope_stage_v1.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_mysql_unlink_scope_stage_v1.py) · candidate · `453d8e757ce3`
- [extracted_latest_patch_definitions/backend/app/services/g01_private_get_registry_candidate.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_private_get_registry_candidate.py) · candidate · `82e8cc04fba4`
- [extracted_latest_patch_definitions/backend/app/services/g01_recent_auth.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_recent_auth.py) · candidate · `e0ee47937058`
- [extracted_latest_patch_definitions/backend/app/services/g01_relationship_headers_candidate.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_relationship_headers_candidate.py) · candidate · `faaba1671fe1`
- [extracted_latest_patch_definitions/backend/app/services/g01_send_supervisor_candidate.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_send_supervisor_candidate.py) · candidate · `480ecb2fb050`
- [extracted_latest_patch_definitions/backend/app/services/g01_terminal_dispatch_candidate.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_terminal_dispatch_candidate.py) · candidate · `b352100b08da`
- [extracted_latest_patch_definitions/backend/app/services/g01_terminal_replay_candidate.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_terminal_replay_candidate.py) · candidate · `40db5f3bc474`
- [extracted_latest_patch_definitions/backend/app/services/g01_unlink_boundary_candidate.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/g01_unlink_boundary_candidate.py) · candidate · `91cc69aabd21`
- [extracted_latest_patch_definitions/backend/app/services/outcome_reviews.py](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/backend/app/services/outcome_reviews.py) · candidate · `f60c2d6ba15e`
<!-- CJ-B4-IMPORT-END -->

- [B4.9B6D 微信认证网络及凭证预检](candidate/CoupleJudge/B4_9B6D_WECHAT_PREFLIGHT/VALIDATION.md)：官方 HTTPS、凭证格式、Git 忽略及 AppID 一致性用户实测通过；未注入或真实认证，设备共享仍待确认。

- [B4.9B6D-B6.8 微信凭证安全注入与 Backend 受控替换](candidate/CoupleJudge/B4_9B6D_WECHAT_PREFLIGHT/VALIDATION_B6_8.md)：用户实测替换成功、健康检查及业务路径拒绝通过，旧容器保留停止；回退分支、真实登录及设备共享未验收。

- [B4.9B6D-B6.8 Backend 凭证注入验收](candidate/CoupleJudge/B4_9B6D_WECHAT_PREFLIGHT/VALIDATION_B6_8.md)：用户实测替换、健康检查及隔离通过；回退路径未执行，真实登录和访问范围待确认。

## 版本管理与历史归档（2026-11-26）
按 [RDC-STD-002](../../STANDARD.md) 仅列最新有效版本；旧版无损移入原目录 archive/，见 [归档映射](../../standards/ARCHIVE_REGISTRY.md)。历史导入 manifest 的原路径以映射为准。
