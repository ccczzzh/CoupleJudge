# 前端与客户端框架

Taro、React、TypeScript、客户端 API、状态管理、生命周期与构建配置。

**状态：** reference 为历史项目原始实现，尚未单独通用化。candidate 为隔离候选/未完成或未独立验收的实验；tools 为未来经过独立验收的通用工具。不得将 reference/candidate 当成生产批准。

## 原始参考文件（CoupleJudge）

- [frontend/config/dev.ts](reference/CoupleJudge/frontend/config/dev.ts) — MAIN reference
- [frontend/config/index.ts](reference/CoupleJudge/frontend/config/index.ts) — MAIN reference
- [frontend/config/prod.ts](reference/CoupleJudge/frontend/config/prod.ts) — MAIN reference
- [frontend/package.json](reference/CoupleJudge/frontend/package.json) — MAIN reference
- [frontend/src/services/api-client.ts](reference/CoupleJudge/frontend/src/services/api-client.ts) — MAIN reference
- [frontend/src/services/api-config.ts](reference/CoupleJudge/frontend/src/services/api-config.ts) — MAIN reference
- [frontend/src/services/auth-session.ts](reference/CoupleJudge/frontend/src/services/auth-session.ts) — MAIN reference
- [frontend/src/services/wechat-login.ts](reference/CoupleJudge/frontend/src/services/wechat-login.ts) — MAIN reference
- [frontend/tsconfig.json](reference/CoupleJudge/frontend/tsconfig.json) — MAIN reference

## 候选资产

[候选收录清单](../../sources/CoupleJudge/stage/README.md)（已收录历史候选，见下方文件链接）。

## 新工具收录

按 [收录规范](../../CONTRIBUTING.md) 使用 `tools/<tool-name>/<version>/`，维护本分类索引与根 [INDEX](../../INDEX.md)。

<!-- CJ-B4-IMPORT-BEGIN -->
## CoupleJudge B4 候选资产（2026-11-25）

共 24 个分类文件；均为历史候选/参考，不是独立通用工具，不执行、不声明生产批准。

- [patches/b4_9b3b_client_api_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_9b3b_client_api_r1.py) · candidate · `8c7d1ece1412`
- [patches/b4_9b4_page_privacy_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_9b4_page_privacy_r1.py) · candidate · `88b0f7dfa6e7`
- [patches/b4_9b5_unlink_ui_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_9b5_unlink_ui_r1.py) · candidate · `71f278476d7b`
- [patches/b4_9b6a_resume_r2.py](candidate/CoupleJudge/B4_20261125/patches/b4_9b6a_resume_r2.py) · candidate · `cc2643bff70f`
- [patches/b4_9b6a_taro_build_r1.py](candidate/CoupleJudge/B4_20261125/patches/b4_9b6a_taro_build_r1.py) · candidate · `95171d7e8f23`
- [extracted_latest_patch_definitions/frontend/src/app.ts](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/app.ts) · candidate · `abea2df61f12`
- [extracted_latest_patch_definitions/frontend/src/components/privacy-page.tsx](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/components/privacy-page.tsx) · candidate · `ac3ff6f898b8`
- [extracted_latest_patch_definitions/frontend/src/components/unlink-panel.tsx](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/components/unlink-panel.tsx) · candidate · `85c88dd7486d`
- [extracted_latest_patch_definitions/frontend/src/pages/couple-link/index.tsx](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/couple-link/index.tsx) · candidate · `bee0fe1ba10f`
- [extracted_latest_patch_definitions/frontend/src/pages/decision-outcome/index.tsx](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/decision-outcome/index.tsx) · candidate · `3ccbae2244ec`
- [extracted_latest_patch_definitions/frontend/src/pages/decision-recommendation/index.tsx](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/decision-recommendation/index.tsx) · candidate · `4ffe5d770981`
- [extracted_latest_patch_definitions/frontend/src/pages/decisions/index.tsx](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/decisions/index.tsx) · candidate · `9768da6e850f`
- [extracted_latest_patch_definitions/frontend/src/pages/index/index.tsx](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/index/index.tsx) · candidate · `b1dc9ac14aea`
- [extracted_latest_patch_definitions/frontend/src/pages/love-bank/index.tsx](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/love-bank/index.tsx) · candidate · `2cb513fd1378`
- [extracted_latest_patch_definitions/frontend/src/pages/my-proposal/index.tsx](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/my-proposal/index.tsx) · candidate · `3836132cdeb5`
- [extracted_latest_patch_definitions/frontend/src/pages/profile/index.tsx](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/pages/profile/index.tsx) · candidate · `3407b245ddd5`
- [extracted_latest_patch_definitions/frontend/src/services/api-client.ts](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/api-client.ts) · candidate · `d7e03221bcf6`
- [extracted_latest_patch_definitions/frontend/src/services/auth-session.ts](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/auth-session.ts) · candidate · `eee34b859f85`
- [extracted_latest_patch_definitions/frontend/src/services/decision-api.ts](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/decision-api.ts) · candidate · `66b807e3622b`
- [extracted_latest_patch_definitions/frontend/src/services/foreground-privacy.ts](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/foreground-privacy.ts) · candidate · `a87895e84745`
- [extracted_latest_patch_definitions/frontend/src/services/page-privacy.ts](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/page-privacy.ts) · candidate · `3f8ba154f4c4`
- [extracted_latest_patch_definitions/frontend/src/services/relationship-privacy.ts](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/relationship-privacy.ts) · candidate · `029449d707ed`
- [extracted_latest_patch_definitions/frontend/src/services/unlink-api.ts](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/unlink-api.ts) · candidate · `e2eb980c66e6`
- [extracted_latest_patch_definitions/frontend/src/services/wechat-login.ts](candidate/CoupleJudge/B4_20261125/extracted_latest_patch_definitions/frontend/src/services/wechat-login.ts) · candidate · `aa90594c4643`
<!-- CJ-B4-IMPORT-END -->

- [B4.9B6D-B7.1 独立微信真机候选构建验收](candidate/CoupleJudge/B4_9B6D_REAL_DEVICE_BUILD/VALIDATION.md)：用户实测 TypeScript、Taro、9 页及 HTTPS 配置通过，历史候选未修改；真实登录、设备权限及业务验收待完成。脱敏方法参考。

- [2026-11-26 无损结果展示及 Parser 示例/拟自测](candidate/CoupleJudge/20261126_PARSER_RUNTIME/PARSER_COMPATIBILITY.md) — candidate，通用版本未执行。

## B4_UNIFIED_20261127

- [Candidate assets and historical reference runners](candidate/CoupleJudge/B4_UNIFIED_20261127/README.md) — no production or independent-tool approval.
