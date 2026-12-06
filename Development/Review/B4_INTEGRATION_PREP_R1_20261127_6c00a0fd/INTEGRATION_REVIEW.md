# B4 Integration Preparation R1 — 2026-11-27

LOCAL_CHECKPOINT_COMMIT: e8683e824d352e35c72aa5e4f2deb51b4ace0509
Branch: checkpoint/parser-runtime-20261127. Commit only five approved files; content verified against audit after Git line-ending normalization. main remains 4883185. No push, merge, B4 edit, rebuild or database access.

REMOTE_SYNC_REVIEW: Remote remains 1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77. Prior exact remote snapshot has 9 descendants / 13 documentation-only paths; no business source changes. Safe plan: after approval, create a separate worktree at that pinned remote HEAD; keep checkpoint and existing worktree untouched. Prepare a separate B4 integration stage with verified source manifests. Do not cherry-pick the whole page into B4 or auto-merge checkpoint. Recheck remote HEAD before eventual integration/commit. No worktree or sync was executed in R1.

B4_CANDIDATE_PATH: E:\Code\Unity Hub\Code\CoupleJudge\Testing\Runs\B4_9B6D_WEAPP_REAL_R1_20261126_191944_db0b1619\frontend
B4_BUILD_PATH: E:\Code\Unity Hub\Code\CoupleJudge\Testing\Runs\B4_9B6D_WEAPP_REAL_R1_20261126_191944_db0b1619\frontend\dist
Evidence: E:\Code\Unity Hub\Code\CoupleJudge\Testing\Runs\B4_9B6D_WEAPP_REAL_R1_20261126_191944_db0b1619\real_device_build_result.json and E:\Code\Unity Hub\Code\CoupleJudge\Testing\Runs\B4_9B6D_WEAPP_REAL_R1_20261126_191944_db0b1619\dist_manifest.json; original tsc/build logs remain there. Latest located B4 real-device build R1 (2026-11-26 19:19), not a claim of latest externally held revision. Earlier Stage B4_9B5 and B4_9B6A/B/C are predecessor evidence, not substitutes for the exact build.
B4_CANDIDATE_SHA256: page=4ffe5d770981dc9ad33b602a7b98d189f7661650966a6c84308eebb44ee8dfd6; source manifest=ce6dc0da329c493134bd711bc963ac6db67ced68938d51118696e97a4bad1d3b; historical dist manifest=f1d84c91aa65027734b532c3199b65c2f2eb1a1ea0cfc46e6aa00a38d3ac54c1. Source manifest is current capture, not proof of historical phone bytes.
Historical dist verification: 56 entries; mismatches=['project.config.json']; extra files=['project.private.config.json']. Extra private developer-tools config is not part of original compiled manifest and must not be committed. No archive or candidate was modified.

INTEGRATION_FILE_LIST (proposal only)
1. frontend/src/pages/decision-recommendation/index.tsx: transplant ONLY reminder remainder boundary check + complete tail extraction (4 added/1 removed lines). Retain privacyPage export, PrivacyPageProps, useEffect lifecycle, guard.current/run/fire, async invalidation and guarded navigation exactly.
2. frontend/tests/test_saved_random_display.cjs: import 15 scenario assertions, adapt harness to actual B4 privacyPage and PagePrivacyLease. Current harness lacks useEffect/useLayoutEffect and privacy imports, so cannot claim B4 compatibility as-is. A bypassed identity wrapper is insufficient security verification.
3. frontend/config/index.ts: add command parameter and required API config check + static Taro env mapping to existing B4 config only. Keep all other config, HTTPS/env loading and typecheck settings. B4 uses same Taro/Webpack pipeline and existing env API reference, so conceptual compatibility is supported; actual B4 build not executed.
4. frontend/tests/test_build_environment.cjs: adapt config loader to B4; development/production missing/empty negatives and real DefinePlugin no-process execution; add shell/file precedence and literal escaping cases.
5. frontend/scripts/build-weapp-isolated.cjs: adapt output to fresh CJ-STD-001 isolated run and approved B4 build gate; do not use current main defaults or replace B4 manifest/AppID/HTTPS checks with this lightweight script. Pin candidate input, dependency versions, no symlink mutation, preserve original checks and output manifests.
6. New frontend/tests/test_b4_recommendation_privacy.cjs (proposed): guarded lifecycle/race cases without modifying privacy/auth implementations.
Protected files (no change planned): components/privacy-page.tsx; services/page-privacy.ts; relationship-privacy/auth/session/client/revocation/unlink implementations; all backend source, weights and rules.

SECURITY_REGRESSION_PLAN (NOT EXECUTED in R1)
- Re-run adapted 15 Parser cases + original contract + 4 environment cases; explicitly exercise ordinary/safety separation and saved result GET-only/no reroll.
- Use actual B4 guards with deferred mock requests: hide/unmount, logout/revocation, account switch, unlink/relink while reads/writes/modal await. Reject old responses; no stale render, toast, modal or navigation; remount requires fresh lease.
- Cross-couple authorization/IDOR, stale session rejection, safe-send and mutation retries/duplicate POST, unlink terminal semantics: run existing B4.4–B4.9 related suites only in mock/disposable isolated DB environments; never point scripts at real DB. Inspect scripts/targets before execution.
- Keep privacyPage and all guard call sites; before/after AST or source diff check beyond parser hunk. Verify backend/security hashes unchanged.
- Run 31 recommendation backend regressions; B4 typecheck with exact existing configuration, separately report main's 96 OPEN diagnostics.
- Missing env CLI must exit nonzero before producing output; explicit mode, HTTPS endpoint/AppID gates, full compile, no process leftovers, nine-page registry, manifests and prior artifact hash unchanged.
- After approvals: isolated simulator then iPhone/Android on the SAME frozen integrated candidate; record source/config/dependency hashes, app/package identifiers and artifact hashes BEFORE acceptance. Existing 28/28 acceptance remains user-reported main functionality, not B4 identity evidence.

OPEN_RISKS
Historical true-device source/build identity UNVERIFIED. B4 integration unperformed. Current source hashes do not prove historical source-to-dist mapping. Latest found on-disk candidate requires user confirmation as intended B4 baseline; do not infer from timestamp alone. Lightweight build script is not a replacement for B4 secured pipeline. Existing source tests need guard-aware adaptation. B4 prior skipLibCheck PASS is not main typecheck PASS. G02_S2_P0_OPEN / F5C2_READ_TIMING_RISK_OPEN / V1_NO_GO remain.

RDC-STD-001/002: reuse standards and archive registry reviewed in previous preserved evidence (remote 30f5940). No upload, import, deletion or archive moves in this stage. Generic English parser example and actual Chinese B4 adapter are different compatibility branches; preserve sources and old evidence. Reassess exact final asset content after integration.

GO_NO_GO: GO for checkpoint protection and preparing an approval-ready integration plan; NO-GO for code integration until explicit next-stage approval; NO-GO for remote main submission/deployment or claiming B4/device identity accepted.
