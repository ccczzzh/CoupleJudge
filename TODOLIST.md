# 之间 · BTWN / CoupleJudge — V1.0 主开发 TODO 与发行路线

## 2026-12-04 P1-F R2 — CHECKPOINT TOOL R2 TEST_BLOCKED / CJ-LL-041 FIXTURE DIAGNOSIS

- Owner-approved PR28 merged 9c67a21115f4ad5025a6e5615f122738935a96ec 2026-12-04T09:55:59Z, exact parents f0fc485a090478a24e0e22a6f9ce8164d94daa3f and a401140b8d148b6caa03d85d2d0b4f9eda34eca1, 3/3 governance files byte-exact and remote main verified. Registry1.72 482 records (444 prior records immutable), LL3.49. CJ-LL-040 OPEN root cause confirmed within owner-observed scope, formally registered by PR28 merge. This is failure/isolated evidence registration, NOT formal P1-F acceptance; CJ-LL-039 remains OPEN. No CI check runs, combined pending. Prior 383/383 F R2 isolated evidence retained.
- Task precheck at current main re-read TODO, LL, registry, AGENTS, CJ-STD-001 v1.9, current applicable standards, layered contract, index and latest dated handover 2026-12-01_FINAL. Historical observation restrictions retained. No live runtime verification. Exact original tool SHA256 0cb753f384e30331807e769f0ab526f741bbc69139515bcda5d499e7fcc01539 and 12-member preparation archive SHA256 cb99a4539bc1292e674993b526cc275aa8a8a1bef587751b6b1ff1b4b95df9ac matched; both original F R2 delivery archives SHA256/CRC and 38/119 member counts verified. R2 saved source before execution, explicit new main/governance pins, repository-native active worktree call scope vs isolated raw-blob scope, same strict status gate pre/post, prior owner failure report/source/stream pin verification before package phase. All 38 candidate pins, two archive pins, 78 excluded evidence member pins and source-only allowlist unchanged. Candidate tool SHA256 6054923f64430bfe5d1ae5406ddb5ef47c51ef6e1ff87755c5353e027a613026, 56924 bytes. Build command python -I -B build_checkpoint_r2.py exit0. Not an accepted Windows deliverable.
- Actual isolated test command python -I -B test_checkpoint_r2.py (Python3.13.5, Git2.47.3) exit1: all six inherited check groups passed including 269 local-model Git calls and 32/32 independent local bare remote blob restores, original CRLF forced-false three-path false-positive reproduced (CP03 PASS); new native clean positive CP04 failed with checkpoint.Blocked: TRACKED_DIRTY, at test_checkpoint_r2.py line53. Four later targeted groups NOT_EXECUTED. Total 7 passed/1 failed/4 not executed of 12 planned groups, not full acceptance. New distinct test-harness incident CJ-LL-041 OPEN proposed; CJ-LL-040 repair retest FAIL_BLOCKED_BY_FIXTURE, no closure. Original exact R2 source/runner, stderr/stdout/exit saved. First failed temporary test fixture and private per-Git-call streams were removed by TemporaryDirectory on exit; this evidence deficiency explicitly retained, no claim of raw original fixture recovery.
- Separate diagnostic-only synthetic repositories retained: diagnose_crlf.py exit0 shows checkout-index -a -f produces CRLF worktree 15 bytes with stale index stat size13, native no-optional-locks status M and forced-false status M despite normalized hash matching HEAD and empty diff. diagnose_crlf_index.py exit0, same test bytes but checkout-index -a -f -u updates synthetic index stat size15; native status empty, forced-false status M, native again empty, normalized hash equals HEAD. Confirms fixture setup defect within separate observed reproduction, no claim original failed temporary repo directly inspected. Does not establish full repaired checkpoint acceptance. No owner Git config or worktree mutations. Proposed next revision only: construct synthetic fixture with -u, explicitly assert matching index/worktree stat, run native/forced/native positive observation, retain failed fixture directories and per-call logs on failure; complete genuine staged/unstaged modification negatives and raw blob recovery regression, test prior evidence pin branch using synthetic fixture if possible; no weakening production status guard, no owner checkout-index/update-index. No normal retry before approved main error registration per CJ-STD-001 §9.2.
- 77-entry failure archive CJ_P1F_R2_CHECKPOINT_R2_TEST_BLOCKED_EVIDENCE.zip SHA256 f082966ad85b36954695037cb8e0dc0fef64286e2ecb362ca6a94a72d8d2002e, 132859 bytes; exact member-set/bytes/CRC verified. Report a1e69c4a912c435a6c2ee07efe9c7e23e29d30392e21712202f3543f9128d718. Original checkpoint tool and preparation ZIP included unchanged. Both diagnostic fixture repositories retained in local evidence archive. Source/archive/private logs not uploaded. Proposed Registry1.73 504 records (22 new refs, 482 prior unchanged), LL3.50. Actual GitHub source checkpoint, E-drive recovery, Windows 360-case acceptance NOT_EXECUTED. Original F R2 launcher pinned PR27, requires separately reviewed safe sync/runner adaptation to new approved main before actual Windows joint test, not old launcher execution. TASK_CLOSEOUT/DAILY_CLOSEOUT INCOMPLETE. 039/040/041 OPEN (041 proposed), prior 383/383 isolated F result unaffected; six historical gates OPEN, 0/8 semantics, DB recovery NOT_TESTED, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, V1_NO_GO. No Docker/DB/F access, live capture, old launchers, operational baseline promotion, business merge or release.

## 2026-12-04 P1-F R2 — CHECKPOINT WINDOWS PRECHECK BLOCKED / CJ-LL-040 ROOT_CAUSE_CONFIRMED_SCOPED

- 2026-12-04 CJ-LL-040 root-cause diagnostic (owner actual Windows): `git --no-optional-locks -C <root> ls-files --eol -- TODOLIST.md docs/BASELINE_REGISTRY.json docs/LESSONS_LEARNED.md` reports i/lf w/crlf attr/ for all three files. `git --no-optional-locks -C <root> -c core.autocrlf=false diff --no-ext-diff --no-textconv --ignore-cr-at-eol --quiet HEAD -- <same paths>` reports DIFF_EXIT=0. Combined with earlier default clean status and forced-false three unstaged M paths, confirms configuration-induced CRLF false positive in checkpoint active worktree check within observed scope. No substantive diff detected by this diagnostic; no independent raw local byte/hash or full report access claimed. Root cause: forced core.autocrlf=false in helper Git.call applied to active Windows worktree status instead of only isolated byte-preserving operations. No actual tracked file edit indicated in this observation. No user Git configuration or worktree changes required. Proposed revised checkpoint tool: separate repository-native active worktree checks (pre/post, no optional locks) from isolated object-store operations; preserve strict rejection of real staged/unstaged edits, exact HEAD/origin/ref and governance blob verification, immutable raw Git Blob SHA256 and all original archive/evidence pins. Add reproduced CRLF fixture, native-clean positive case, genuine staged/unstaged edit negatives, raw blob recovery comparison and complete existing regression. Preserve original tool and failure report; no reset/stash/clean/checkout or retry. CJ-LL-040 root cause CONFIRMED_SCOPED, OPEN pending appropriate actual retest; no new hash claims. Formal approved documentation merge/readback required before normal repair/retry under CJ-STD-001 §9.2. PR28 contains historical isolated P1-F results and checkpoint failure documentation only, not formal P1-F acceptance; keep 039 OPEN, checkpoint/recovery and Windows 360-case acceptance NOT_EXECUTED, daily closeout INCOMPLETE, V1_NO_GO, no runtime/DB/F access or release.

- 2026-12-04 owner read-only diagnostic for CJ-LL-040: original saved PRIVATE_GIT/0007.stdout lists exactly unstaged M TODOLIST.md, docs/BASELINE_REGISTRY.json, docs/LESSONS_LEARNED.md. Current default `git --no-optional-locks -C <root> status --porcelain -uno` produces empty output; identical command with `-c core.autocrlf=false` produces the same three M paths. Configuration-dependent mismatch reproduced by owner; strongly consistent with CRLF conversion/clean-filter behavior, but actual raw/normalized blob comparison and EOL metadata pending, so sole byte-level root cause NOT_CONFIRMED. No raw private file content received; no new file hash invented. Next read-only diagnostic: inspect `git ls-files --eol` for exact three paths, compare HEAD/index blob against default path-aware hash and no-filter hash, and use forced-false `git diff --no-ext-diff --no-textconv --ignore-cr-at-eol --quiet HEAD -- <paths>` exit code. Do not alter global/local Git configuration, files, index, or history; no reset/stash/clean/checkout or retry. Proposed correction only after byte-level diagnosis: use repository-native clean semantics for active worktree checks; preserve strict dirty guard, independently pin actual governance Git blobs, and keep byte-preserving isolated object-store recovery distinct from working-tree normalization. Add CRLF positive and genuine edit negative regression cases. CJ-LL-040 remains OPEN proposed; no normal retry before approved failure registration. Prior F R2 isolated 383/383 unaffected; no checkpoint push, E-drive restore or Windows joint test. V1_NO_GO.

- Owner actual Windows checkpoint run CJ_L3_P1F_R2_CHECKPOINT_20261204_094752_9e1b8e0a9207, Python3.11.9, Git2.55.0.windows.4, source SHA256 0cb753f384e30331807e769f0ab526f741bbc69139515bcda5d499e7fcc01539 independently rehashed from original delivered tool. Owner compact report BLOCKED, stage PRECHECK, error TRACKED_DIRTY, seven Git steps, restored_count=0, local HEAD 72a3594d7e228f843f643aa96d9134849f562cad (allowed PR25 baseline; not proof of current clean state). Full RESULTS.json SHA256 5de8fb45fe61322d522be6f66834a6300ceb1aebcf919ffc93f35b1aab64dd0a owner-reported only; compact console report omits raw steps/argv/restored files, full hash not independently reconstructed or local bytes read. No checkpoint push or E-drive asset restoration, Windows joint acceptance NOT_EXECUTED; no candidate launch, runtime/DB/F access or release. Outer PowerShell failure shown. Tool source lines 173–185 confirm seventh command status --porcelain -uno (Git.call adds core.autocrlf=false and GIT_OPTIONAL_LOCKS=0), nonempty output triggers correct fail-closed gate before fetch/push/copy. Original report and PRIVATE_GIT/0007.stdout and stderr preserved owner-side; need inspect saved report step hashes and status path list, compare default Git status against exact configuration if needed. Specific changed paths and underlying cause UNKNOWN; no claim owner edits, content drift or CRLF issue until evidence. No reset/clean/stash/checkout/force sync, no bypass or retry. CJ-LL-040 OPEN proposed for actual precheck deviation, not a confirmed implementation defect. Retain prior CJ-LL-039 OPEN isolated retest, 383/383 isolated results and all historical evidence unchanged. Record one reported failure evidence reference; LL_ERROR_RECORD=PENDING_SYNC, LL_RETEST=NOT_EXECUTED; source checkpoint and E-drive recovery blocked, P1-F Windows regression not authorized to bypass gate, daily closeout incomplete. Six historical gates OPEN, 0/8 historical semantics, DB recovery NOT_TESTED, V1_NO_GO.

## 2026-12-04 P1-F R2 — SOURCE CHECKPOINT PREPARATION / ACTUAL RECOVERY PENDING

- P1-F R2 source checkpoint preparation, 2026-12-04: rechecked exact main f0fc485a090478a24e0e22a6f9ce8164d94daa3f, PR28 original head 66b2997ed4b52d93f4bcce3c6a663b103063e6c5, CJ-STD-001 v1.9 §§7/9/10/11, AGENTS, LL3.48, registry1.71 444 records, latest dated handover 2026-12-01_FINAL, layered contract. Two original F R2 delivery ZIP hashes and CRC exact (38/119 members), all 38 candidate bytes match saved SOURCE and isolated report pins. Read exact source/fixture/manifest bytes and reviewed file content for confidentiality/static execution boundaries; not an independent full functional/adversarial security audit. 28 non-ZIP candidate members plus three build reproduction scripts eligible for isolated archival checkpoint only; historical launchers must not execute. Ten nested ZIPs, 78 excluded raw/duplicate evidence members and both full delivery archives retained local only; remote redacted CHECKPOINT_INDEX.json includes source pins and archive references only. No raw private logs or archives uploaded.
- Saved standalone Windows checkpoint tool CJ_P1F_R2_CHECKPOINT.py SHA256 0cb753f384e30331807e769f0ab526f741bbc69139515bcda5d499e7fcc01539, 55040 bytes; preparation archive SHA256 cb99a4539bc1292e674993b526cc275aa8a8a1bef587751b6b1ff1b4b95df9ac, 51269 bytes, 12 exact entries CRC PASS. Contains source, pinned plan, builders/test code, original and final local test evidence and preparation report. Actual isolated Linux local bare Git simulation, six check groups exit0, 269 recorded Git calls including exact 32/32 source/index blob recovery in fresh independent repo, rejects altered input, seven unsafe path cases, existing branch, exclusive file overwrite; no candidate launcher run. Local bare Git is not GitHub or Windows acceptance. Report SHA256 bc608c53749b80cefab2a26ff2724f1170dea4a79da31f15b7a038388e405208. Owner-side Windows tool preserves both full delivery archives, verifies exact 38-member candidate, restores both E-drive copies, ten nested ZIPs and 78 excluded evidence entries to isolated paths, then normal-pushes a unique source-only checkpoint branch from exact main using separate Git object/index directories, verifies added path set, refetches into independent repository and recovers original 32 blobs with exact byte/SHA verification, rechecks main/active HEAD and untracked local assets. No force push/main merge, no Docker/DB/F access, no historical launchers; uses neutral nonpersonal checkpoint author, existing authorized Git credential helper, no credential prompts or secret upload.
- Actual GitHub checkpoint push and E-drive recovery NOT_EXECUTED in this turn: connector only accepts text/blob payloads, not exact local package members as file references; owner Windows execution required for this byte-preserving workflow. Do not run Windows 360-case regression before checkpoint/recovery evidence review. LL_PRECHECK=REVIEWED_SCOPED_3.48; LL_ERROR_RECORD=NO_NEW_ERROR_IN_PREPARATION; LL_RETEST=NOT_EXECUTED_FOR_CJ_LL_039_THIS_TASK; BASELINE_UPDATE=PENDING_SYNC. Prior R2 383/383 isolated remains, CJ-LL-039 OPEN. Proposed eight new preparation refs (473->481) in PR28, no historical or runtime pin changes. TASK_CLOSEOUT=INCOMPLETE; DAILY_CLOSEOUT=INCOMPLETE; six gates OPEN, 0/8 semantics, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, DB recovery NOT_TESTED, V1_NO_GO.

## 2026-12-04 L3-P1-F R2 — ISOLATED_PASS_SCOPED / CHECKPOINT_AND_WINDOWS_PENDING

- Owner-approved PR27 merged f0fc485a090478a24e0e22a6f9ce8164d94daa3f at 2026-12-04 09:25:24 UTC; exact two parents and 3/3 governance files read back, LL3.48/registry1.71 444 refs, CJ-LL-039 OPEN registered. No CI checks reported (combined pending); governance merge is not CI acceptance. P1-E remains ACCEPTED_SCOPED, CJ-LL-038 RESOLVED_SCOPED. Current source preflight verified main/LL/registry, applicable standards, latest dated handover 2026-12-01_FINAL and restrictions; 434 prior records unchanged at PR27.
- R2 targeted correction: saved preparation, builder, integration/test and packaging sources; exact R1 failed archive SHA256 8c1484212596b070ea9f08bb6fcc228634ac296bb6d6aa8482f477dc7d248ef8, all nine registered inner source/evidence pins matched, 11 archive entries CRC PASS, both original R2 archives byte-exact. Original ambiguous filename replacement reproduced via original one() exact-match guard after insertion of historical pin list; fixed using full fixture-read expression, without weakening guard, historical package pins unchanged. 51 canonical registry rows match independently derived digest 9a9752c808dbf6d9acce54ede539e1ae820d929c313f5e0dff70bbd0c282dbbe from PR26; all 434 prior records verified unchanged at PR27, including all 51. New failure archive pinned and checked. New helper permits exact PR25/PR26/PR27 local head only; exact remote PR27 target, governance-only fast-forward, 51 contract rows and 28 historical R2 package files; actual Windows Git branch NOT_EXECUTED. No historical launcher executed.
- Actual isolated run CJ_V11_L3_P1F_R2_20261204_092740_59eb8805ea9f, Python3.13.5, python -I -B run_p1f_r2.py --isolated-synthetic exit0: AB88/88, C89/89, D65/65, E46/46, F32/32, helper40/40 = 360/360 launcher checks; build source python -I -B build_f_r2.py exit0 23/23 checks, total383/383, no failures/errors/skips/expected failures/unexpected successes. F integrates six synthetic reply inventory operations per endpoint, separately supplied C snapshots, resource binding, D comparison and E bounded evidence save/readback, final pending-readback summary; tests cover transport faults, malformed/partial/oversized inputs, resource mismatch, endpoint drift, evidence tamper/save failures, no approval or real adapter. Representative complete and blocked samples saved, exact evidence-chain and summary hashes read back. F is NOT actual projected inspect transport or operational capture. No proof of independent actual capture, absence of intervening events, hostile path concurrency, Windows ACL/crash durability, or historical attribute equivalence.
- All 38 candidate/source bytes before/after and both delivery archives exact member-set/CRC verified. Report f09a311162000e0b6cfba60c72bf298f5b53501bdd9911d3e051df34b0908373; Windows ZIP 82ee8930a57e001e9580e5979dd2b346cd26670d9e387e91788537a061bddcd9 (38 entries, 32914988 bytes); isolated evidence ZIP 35b7e9c99b4a9ad01da6ea58ee32de762798485c39ba7a911d37b297a153ff9e (119 entries, 65889082 bytes); both preserve 28 original E R2 files, both full E R2 archives and R1 F failure archive. Source/report/streams included; private raw artifacts remain in separate local delivery, not uploaded. Expected Windows test count 360; actual Windows acceptance NOT_EXECUTED. CJ-LL-039 remains OPEN; LL_RETEST=PASS_SCOPED_ISOLATED. Proposed LL3.49/registry1.72, 29 new refs (444->473) all old refs unchanged. Reviewed eligible source checkpoint and exact local recovery required before Windows tests under layered contract/CJ-STD-001; source checkpoint and E-drive recovery PENDING; no source or archive pushed in this governance operation. No claim task or daily closeout complete; formal Windows acceptance registration and owner-approved merge/readback still required. No duplicate development approval requested. 
- Six historical gates OPEN, 0/8 historical semantics, 015/018/031 OPEN, 035/036/037/038 RESOLVED_SCOPED, 039 OPEN, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, DB recovery NOT_TESTED, V1_NO_GO. No Docker/DB/F access, actual CLI or live capture, old launchers, Layer4, operational promotion, business merge or release.

## 2026-12-04 L3-P1-F R1 — BUILD_BLOCKED / CJ-LL-039 ROOT_CAUSE_CONFIRMED

- Owner-approved PR26 merged 50f017c089695bfa56710224fb7ac23e5f2ada45 at 2026-12-04 09:12:37 UTC; parents exact PR25 main and reviewed PR26 head, 3/3 governance files exact, LL3.47/registry1.70 434 records, P1-E R2 ACCEPTED_SCOPED, CJ-LL-038 RESOLVED_SCOPED by approved merge/readback (historical text remains). No CI check runs; combined status pending, no CI acceptance claimed. Formal local PR26 sync pending next joint Windows gate.
- P1-F precheck at exact main: current TODO, LL, registry, AGENTS, CJ-STD-001 v1.9, Windows/Docker operating restrictions, collaboration policy, layered contract and index; latest dated handover 2026-12-01_FINAL (older dated observation; current TODO governs later development; restrictions retained). Scoped LL review 035/036/037/038, 015/018/031 OPEN; no live state validation. Independently verified both R2 archive hashes/CRC 28/70, shared 28/28 bytes and saved report pins. 41 inherited registry rows exact (canonical digest 705c32ea7cabbe4be8a77a994837fcea2f0525a7213797ac1852bade3d518584), 51-row new canonical projection digest 9a9752c808dbf6d9acce54ede539e1ae820d929c313f5e0dff70bbd0c282dbbe independently computed from merged registry; local Python matched. No historical row edits.
- New P1-F integration/test drafts saved, synthetic only: two six-operation reply inventories bound to separately supplied C snapshots, D comparison, E evidence readback, final pending-readback summary, bounded fault injection. 32 draft test methods (planned/static count only), NOT_EXECUTED. Saved build_f.py source before python -I -B execution; actual exit1, 11 prechecks passed, AssertionError line85 "replacement not exact: 'REGISTRY_CONTRACT_41.json'". No generated candidate directory or manifest, no tests or Windows sync. Actual raw stdout/stderr/exit preserved, not estimated. CJ-LL-039 OPEN proposed (new builder exact-match failure; related to prior 038 prevention but no incorrect historical path actually generated/executed).
- Confirmed static cause: prior sync_pr25.py contains one fixture filename reference; inserting new E_R2_PACKAGE_PINS including historical REGISTRY_CONTRACT_41.json creates a second quoted occurrence before one() replacement. Exact-once guard correctly blocks ambiguous replacement. Do not relax guard or modify original file name. Proposed R2 target exact fixture path expression only, independently assert all 28 prior package names/hashes and unchanged original 41 rows, new 51 rows, specific two-occurrence regression; retain original failed builder/source/logs/archives and separate revision. No normal retry before approved failure registration per CJ-STD-001 §9.2. Integration code not yet tested/reviewed for checkpoint. P1-F R1 BUILD_BLOCKED, R2 proposed only.
- Original failure archive CJ_L3_P1F_R1_BUILD_FAILED_EVIDENCE.zip SHA256 8c1484212596b070ea9f08bb6fcc228634ac296bb6d6aa8482f477dc7d248ef8, 14103643 bytes, 11 entries exact bytes and CRC PASS, contains saved source, raw build streams/exit, preflight, retrospective report SHA256 069cc35febade02ab3a0c11653168a7bea25e6aa8dd8dc5b27011037744f4633 and both original R2 archives. Separate local delivery, no raw archive or draft source uploaded. Actual E-drive storage and Git checkpoint source recovery NOT_EXECUTED; daily closeout not complete. Proposed LL3.48/registry1.71, 434->444 refs, original 434 unchanged. No runtime pins changed; six gates OPEN, historical semantics 0/8, 015/018/031 OPEN, 035/036/037/038 RESOLVED_SCOPED, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, DB recovery NOT_TESTED, V1_NO_GO. No Docker/DB/F access, live capture, old launchers, Layer4, operational promotion, business merge or release.

## 2026-12-04 L3-P1-E R2 — WINDOWS_PASS_SCOPED / ACCEPTANCE_REGISTRATION_PENDING

- Actual owner Windows R2 run CJ_V11_L3_P1E_R2_20261204_090710_7f61e3ece78c, Python3.11.9, status PASS_SCOPED_SYNTHETIC_REVIEW_REQUIRED, local_sync PASS_SCOPED, child CJ_V11_L3_P1E_PR25_SYNC_R2_20261204_090710_eb9aaeb0, SYNC_exit=0, PR25_LOCAL_SYNC_PASS_SCOPED, no child error/failed key/failed field. 44 Git calls reported; 10 governance, 11 old sources, 5 prior evidence, 3 old failed refs, 7/8/10/13/21 prior package pins, 5 AB R3, 6 C, 7 D evidence, 4 E R1 failure evidence, 41 registry rows all PASS per reviewed outer launcher gate. Original R1 failure retained, no recurrence of REGISTRY_OBJECT_MISMATCH in this run.
- Independently rehashed both original R2 delivery ZIPs against registered SHA256, CRC PASS (28/70 entries); 28/28 candidate files identical between archives and isolated report, all reported Windows source pins agree through independent outer report reconstruction. Exact supplied Windows report reconstructed from isolated schema/order and owner values, UTF-8 LF with final newline, SHA256 7727581152800d150294c4424cf70d23e13b7ea38eba4f57e377a58d937018f9 matches. Child report hash 31536a9786b611fe99a9005596558eadfd1a470adfcbec7e2d3b6b6971d2a47f validated per reviewed launcher; raw Windows child JSON and streams not independently read. SYNC.stdout 7ff0a992c5d02294c999bf6ed42d645f2ffeb5b67b152d1b3a2b895634e8bde3, helper stdout 0ed206f3484b3ffb70645e802853b712cecb2e43369379324add7c481fab5299, both stderr reported empty-hash e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855. No claim of direct access to E-drive.
- Windows 88/88 A/B, 89/89 C, 65/65 D, 46/46 E, 36/36 helper, total324/324; zero reported suite failures/errors/skips/expected failures/unexpected successes, helper exit0. Actual isolated 341/341 (including 17 build) preserved; not repeated on Windows. CJ-LL-038 RESOLVED_SCOPED proposed for independently pinned historical object correction and actual successful Windows joint retest; LL_ERROR_RECORD=NONE_REPORTED_BY_THIS_RUN, LL_RETEST=PASS_SCOPED_NEW_SYNTHETIC_ONLY. New child blocked-report handling on actual Windows negative branch NOT_RETESTED; source/fixture tests only. No actual CLI compatibility, hostile path concurrency, ACL/crash durability, capture independence or intervening activity proof.
- Proposed LL3.47/registry1.70 (424->434, ten new Windows evidence references, all existing records unchanged). Formal acceptance and CJ-LL-038 closure require owner-approved updated PR26 merge and exact main readback. P1-F preparation conditional on that registration; authorized scope unchanged, no repeated development approval. Six gates OPEN, 0/8 historical semantics, 015/018/031 OPEN, 035/036/037 RESOLVED_SCOPED, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, DB recovery NOT_TESTED, V1_NO_GO. No Docker/DB/F access, historical launcher, Layer4, operational baseline promotion, business merge or release.

## 2026-12-04 L3-P1-E R2 — ISOLATED_PASS_SCOPED / WINDOWS_PENDING

- Owner-approved PR25 merged 72a3594d7e228f843f643aa96d9134849f562cad on 2026-12-04 09:01:30 UTC; exact two parents and 3/3 governance files read back, LL3.46/registry1.69 (403 refs), CJ-LL-038 OPEN officially registered. No CI checks reported (combined status pending); governance merge is not CI acceptance.
- R2 build: both original R1 ZIPs independently matched registered SHA256/CRC, all 21 original members preserved byte-identical along with both full R1 archives. Build source saved before execution. 17/17 actual checks, including original R1 pure validator extracted by AST (no historical launcher import/execution) reproduced REGISTRY_OBJECT_MISMATCH using canonical corrected fixture. R2 reconstructs contract explicitly, avoids global historical path replacement; 37 prior rows corrected and independently compared to exact new main projection SHA256 d6cf385346282bdd5c35a749cc480191ef14a7e64ec77fc0d44ed4c1a92d7546; 41 rows including four R1 failure refs SHA256 705c32ea7cabbe4be8a77a994837fcea2f0525a7213797ac1852bade3d518584, independently computed from pinned real registry with separate extraction/serialization and SHA256 implementation, then matched locally using Python hashlib. Fixture is separate pinned projection, not self-derived at runtime. Failure diagnostics identify stable key and field without observed raw values. Windows outer child blocked report handling revised, actual Windows branch not exercised. Original A/B/C/D/E core and test files unchanged.
- Actual isolated run CJ_V11_L3_P1E_R2_20261204_090424_c64103ea2ce7, Python3.13.5, python -I -B run_p1e_r2.py --isolated-synthetic exit0: 88/88 A/B, 89/89 C, 65/65 D, 46/46 E, 36/36 helper (five new cases), 324/324 launcher tests plus 17/17 build = 341/341; zero failures/errors/skips/expected failures/unexpected successes. Expected original error reproduced, not a new actual incident. Saved source and package 28/28 byte exact, report SHA256 7bec204720992f0384281cda1a4c42e08298e50cd6b0e245d621182a78219a3c; Windows ZIP 3fba34a86e0ec7e1d429e3d87ce60b0df7223eb2f56f2a34f829d441f0eb3ade (28 entries), isolated evidence ZIP 6335746cd87d543b95cd5027431ff52ab28adfc3125c06efa3fa8fd2674de49e (70 entries), both exact bytes and CRC verified. Original owner diagnostic text saved only in isolated evidence, not uploaded; four original Windows failure refs retained, raw local evidence remains owner-side, not independently read. No candidate source/ZIP uploaded.
- Windows R2 joint acceptance: exact PR24 or PR25 local HEAD permitted, exact PR25 remote target, governance-only fast-forward, 10 governance pins, 41 registry rows, 7/8/10/13/21 historical package pins, four R1 failure evidence local hash checks, 324 expected launcher cases. Actual Windows Git sync/Windows tests NOT_EXECUTED. Draft must remain unmerged until owner actual Windows at pinned PR25 unless new failure registration required. CJ-LL-038 remains OPEN, LL_RETEST=PASS_SCOPED_ISOLATED, LL3.47/registry1.70 proposed; 21 new evidence refs, 403->424, all old records and operational pins unchanged. P1-F pending formal E acceptance, not executed.
- Scope remains synthetic transport and evidence only. No proof of real CLI compatibility, hostile concurrent path replacement, ACL/crash durability, capture independence or intervening activity. Six historical gates OPEN, 0/8 semantics, 015/018/031 OPEN, 035/036/037 RESOLVED_SCOPED, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, DB recovery NOT_TESTED, V1_NO_GO. No Docker/DB/F access, historical launchers, Layer4, operational promotion, business merge or release.

## 2026-12-04 L3-P1-E R1 — WINDOWS_BLOCKED / ROOT_CAUSE_CONFIRMED

- Actual owner Windows R1 run CJ_V11_L3_P1E_R1_20261204_085322_bf1fbd2350aa, Python3.11.9: outer status BLOCKED, SYNC_exit=1, error SYNC_FAILED; tests empty, 0/319 executed (NOT_EXECUTED, not 319 failed). ZIP pin passed. All 21 reported source sizes/hashes independently match exact delivered archive; both R1 archives rehashed, Windows ZIP CRC passes. Outer report reconstructed from supplied fields and exact source schema/order, SHA256 exact c1b0c839e0a9e2d0e3775fc9ad4496be4ea7c27df48aa7fcd241025ef7e6ab06. Child stdout SHA256 66640a6166959e79cf4a02f621b2467983ae8dcacdab5715b30f3dbe25bd0a16, stderr SHA256 e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 supplied by owner; raw local bytes and child report not yet independently read. Outer local_sync NOT_EXECUTED is its default, not proof that child Git did not fast-forward. Reviewed run_p1e.py lines 58-77: saves child streams before rejecting nonzero exit; child report not parsed on failure. Root cause UNKNOWN pending exact saved SYNC.stdout / child RESULTS.json; no retry, no manual Git changes, no relaxed gate. Preserve entire R1 run and candidate directories. CJ-LL-038 OPEN proposed; retain prior isolated 336/336 unchanged and all historical failure evidence. P1-F blocked pending formal E acceptance. No Docker/DB/F access, historical launcher, Layer4, operational pin changes, business merge or release. Six gates OPEN, semantics 0/8, V1_NO_GO.

- 2026-12-04 saved child diagnostic: all three outer evidence hashes PASS on owner Windows; child run CJ_V11_L3_P1E_PR24_SYNC_R1_20261204_085322_96e260c0, source SHA256 fe3c24d29359cc151e5158056e235c4a5c40b67f4bbad00dc8a8133d086d357e matches original archive. Child report independently reconstructed from supplied JSON, SHA256 exact fac5d7cc5394774f38d333b0e3f064e4bc79e1bbae960ea0ffebb1ffed9fe6c1; raw local file/streams not independently accessed. All 44 recorded Git calls exit0, 10/10 governance PASS, exact PR23 -> PR24 fast-forward completed, HEAD_AFTER and REMOTE_AFTER checked, child local_sync PASS_SCOPED, status BLOCKED, error REGISTRY_OBJECT_MISMATCH; stderr size 0. Registry contract and dependent local evidence arrays empty; no Windows regression executed. Earlier outer NOT_EXECUTED is default before successful child return, not actual Git state. Current local state beyond that observation not rechecked.
- Confirmed deterministic source defect: saved R1 sync_pr24.py CONTRACT row index31 (zero-based), key CJ_DOCKER_COLLECTOR_V11_L3_P1D_R1_WINDOWS_SYNC_REPORT, object Testing/Runs/CJ_V11_L3_P1E_PR24_SYNC_R1_20261203_224457_91ba421b/RESULTS.json; exact committed PR24 Registry object Testing/Runs/CJ_V11_L3_P1D_PR23_SYNC_R1_20261203_224457_91ba421b/RESULTS.json. Original BUILD_SOURCE/build_sync_pr24.py initially defines correct row, then global rep('CJ_V11_L3_P1D_PR23_SYNC_R1_','CJ_V11_L3_P1E_PR24_SYNC_R1_') mutates historical object after insertion. Original delivered source and both R1 archive hashes independently match pins. First 30 contract rows equal prior helper source exactly; only one of seven appended rows differs from builder literals; all 350 prior registry records independently unchanged in PR24. Registry is correct; do not change historical object or move evidence. Self-test fixture() copies CONTRACT, so cannot detect shared incorrect path. CJ-LL-038 OPEN, root cause confirmed; no normal retry or repair run yet. Related prior CJ-LL-036 remains historically RESOLVED_SCOPED; recurrence is separate new defect.
- R2 proposed: independently extract exact stable registry key/type/object/value/status from approved main, validate all inherited/new rows against pinned real registry before packaging; scope replacements to specific new run-name assignment, never rewrite embedded history; regression specifically checks prior correct D path and wrong R1 path against independent registry, and report identifies failed key/field without raw private data. Preserve complete R1 archives/source and original failure records, separate R2 directory; retain A/B/C/D/E source and all existing gate checks; include R1 child/outer failure evidence in local acceptance. Pin R2 to exact approved failure-registration merge and recheck local/remote state, no manual rollback or old launcher. Formal failure registration merge/readback required before normal R2 repair/retest; P1-F pending E acceptance. Existing development authorization remains, no expanded execution or release scope.

## 2026-12-03 L3-P1-E R1 — ISOLATED_PASS_SCOPED / WINDOWS_PENDING

- PR24 owner-approved merge 4ebdda461cd15930499596226ef5b7c3d44726b2 at 22:54:01 UTC, exact 3/3 main readback, LL3.45/registry1.68 (374 records); P1-D limited acceptance effective. Both uploaded original P1-D archives SHA256/CRC exact (13/26 entries), 13 shared members byte-identical. 13 original package files plus both full original archives retained exactly. No old launcher executed.
- P1-E R1 actual isolated run CJ_V11_L3_P1E_R1_20261203_230117_384c6c9582c0, Python3.13.5, exit0: 88/88 A/B, 89/89 C, 65/65 D, 46/46 E, 31/31 new sync helper self-tests; 319/319 launcher cases plus 17/17 build checks = 336/336, zero failures/errors/skips/expected failures/unexpected successes. 21/21 candidate files match exact saved execution source and delivery ZIP. Report SHA256 c13ab12568a79cf92c75ac28762fa91c4b11520db1e7ea6cf617f3e90302897c. Windows ZIP eaebc54c7f8b481815bff788460f268a744d2623692ac65a91cea91ebc7aab23 (21 entries), isolated evidence ZIP e147ae5df4fe0d793952ba4411dff716b236093479e798db3e6b5ba588b5c3b5 (59 entries), both CRC and exact member bytes PASS; archives delivered locally, not uploaded to GitHub.
- E scope: bounded typed synthetic reply, timeout/nonzero/missing exit/stderr/partial/malformed/size outcomes, fixed redacted evidence fields and allowlisted argv, no retry; bounded byte fingerprints, oversized bytes not hashed. Exclusive unique run directories/files, path/reparse/nonregular guard, short-write completion, fsync and readback; injected permission/disk-full/short-write/fsync/readback faults, original and secondary errors separate; no success result on evidence failure. A parsed record is pending verification; final launcher acceptance requires exit0 and matching report/hash. Owner-controlled directory assumed; no hostile concurrent path replacement, ACL or crash/power-loss durability proof; reparse/symlink metadata injected, Windows filesystem behavior untested. No real transport.
- New PR24 Windows helper derived as distinct version, prior 13-file package kept immutable; 10 governance pins, 37 registry rows (30 inherited unchanged, seven new D Windows refs), 7/8/10/13 package pins; accepts exact previous PR23 or exact PR24 local head, governance-only fast-forward, no overwrite ignored files, no historical launcher. Helper synthetic tests passed; Windows local Git sync and 319-case joint acceptance NOT_EXECUTED. Do not merge this draft before owner actual Windows at pinned PR24 unless new failure registration required. P1-F comprehensive offline acceptance preparation conditional on formal P1-E acceptance; no execution yet.
- No new actual build/test error; LL3.46 and registry1.69 proposed (25 new evidence references, 374->399); original failures retained; no operational pins changed. All six gates OPEN, historical semantics 0/8, 015/018/031 OPEN, 035/036/037 RESOLVED_SCOPED, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, DB recovery NOT_TESTED, V1_NO_GO; no Docker/DB/F access, historical launcher, Layer4, business merge or release.

## 2026-12-03 L3-P1-D R1 — WINDOWS_PASS_SCOPED / ACCEPTANCE_REGISTRATION_PENDING

- Owner actual Windows run 20261203_224456_be80677e Python3.11.9, PASS_SCOPED_SYNTHETIC_REVIEW_REQUIRED; sync child 20261203_224457_91ba421b exit0 PR23_LOCAL_SYNC_PASS_SCOPED. Local sync to pinned PR23 main 9f3c7e8d6a0a997034004614a2cedd207894dca6; 44 Git calls, 10 governance, 30 registry, 11 old sources, 5 prior evidence, 3 AB R2 failed, 5 R3 and 6 C evidence, 7/8/10 earlier package pins pass per launcher. 13/13 file sizes and SHA256 independently matched delivery ZIP, both ZIP hashes and CRC checked. Outer report reconstructed from supplied values and exact isolated report schema/order, LF/final newline SHA256 matches 8787fcf61ac418896c2984a5d95d0c51f628c705862f11bc1935c5fd3179452c; child report 73019584d3683032467698d11f136ae091e4c0945a50ae322cf84bb06f5ebd2d validated per launcher, full child JSON and raw local streams not independently read. A/B 88/88, C 89/89, D 65/65, helper27/27, total269/269, zero failures/errors/skips/expected failures/unexpected successes. Windows log hashes separately referenced; 15 isolated build checks not repeated by Windows. All previous failures retained; no new error reported.
- Endpoint MATCH is synthetic only; sample contains zero supplied historical observations, not evidence of absent historic unknowns. Invented known-state examples yield one MATCH and one DIFFERENCE_REVIEW; historical semantics resolved 0/8, capture independence and intervening activity NOT_VERIFIED. Six historical gates remain OPEN. LL3.45/registry1.68 proposed, seven Windows evidence references, 367->374 candidate records; retain all previous references and baseline pins. Owner approval of updated exact PR24 head and remote readback before dependent P1-E implementation. Combine local sync with next-stage Windows joint acceptance, no redundant old launcher run.
- P1-E preparation (design only): E01 bounded synthetic transport outcomes (timeout, nonzero, stderr, partial stdout, size limit, malformed response, no automatic retry); E02 evidence records fixed schema, argv/length/hash/status and provenance, no raw sensitive contents in public report; E03 unique run directory and exclusive writes, reject unsafe relative paths, collisions, symlink/reparse and nonregular entries, verify source/manifest and evidence readback, fail closed if save fails; E04 injected filesystem and transport faults, preserve original error vs secondary evidence error, no false PASS on incomplete save, no claiming durability beyond actual checks; E05 inherited A/B/C/D regression plus targeted fault-injection, package exact-set checks, no real Docker executor. Implementation and tests NOT_EXECUTED pending approved registration. Windows filesystem behavior must be tested separately, no claim of platform equivalence. P1-F remains pending.
- All six historical gates, 015/018/031 OPEN, 035/036/037 RESOLVED_SCOPED, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, DB recovery NOT_TESTED, V1_NO_GO. No Docker/DB/F access, historical launchers, Layer4, business merge or release.

## 2026-12-03 L3-P1-D R1 — ISOLATED_PASS_SCOPED / WINDOWS_PENDING

- PR23 owner-approved merge 9f3c7e8d6a0a997034004614a2cedd207894dca6 at 22:28:23 UTC, exact 3/3 main readback, LL3.44 / registry1.67 (350 records), CJ-LL-037 RESOLVED_SCOPED. Reviewed AGENTS, TODO, LL, registry, standard and layered contract at exact main; recovered prior C R2 ZIP exact hash/CRC/manifest and verified every original local file. Four A/B/C source/test files remain byte-identical; embedded C R2 ZIP and original AB R3 and C R1 failure ZIPs exact. Historical launchers not executed.
- P1-D pure synthetic comparator validates each byte input through unchanged C, compares all normalized identity/state/config/mount/script digest/volume/image/network fields and exact full projection; fixed errors, no raw values/IDs/digests in public report. Negative differences in already-invalid C inputs rejected at C; separate defense-in-depth internal comparison tests for config/mount/network etc do not weaken C. Optional two synthetic historical observations validated separately by provenance; only aggregate representation counts, all supplied unmapped fields UNKNOWN_HISTORICAL, no actual historical equivalence or per-field real mapping, no persisted pair history. Invented fixed known state examples separate MATCH and DIFFERENCE_REVIEW, never use invented values as actual historical pins. Equal supplied snapshots cannot prove independent capture or absence of intervening changes; both explicitly NOT_VERIFIED. Nonzero exit/OOM in otherwise identical old fixtures retains review count. No real CLI compatibility or live transport.
- Actual saved build source and input files before execution; build exit0 15/15 exact-set/manifest checks. Actual isolated run 20261203_223212_5faa3356, Python3.13.5, python -I -B run_p1d.py --isolated-synthetic, exit0, 88/88 A/B, 89/89 C, 65/65 D, 27/27 helper, 0 failures/errors/skips/expected failures/unexpected successes; 284 total including build, 269 launcher cases. 13/13 source/package bytes match saved source and report after execution. Independent canonical registry extraction 30 rows compact SHA256 78edd1e8c913a1998d47e490cdf4773d8f69b60d78e0a0586a0daf2b7604e3b3 equals helper CONTRACT; separate C R1 failure and C R2 archive key/type/object/value/status independently checked. Windows branch NOT_EXECUTED. Helper pinned to exact PR23, accepts last verified PR22 or exact target, governance-only fast-forward, 10 governance, 30 old refs (11 source/5 prior/3 AB R2 failure/5 AB R3 evidence/6 C R2 evidence), 7 AB R2/8 AB R3/10 C R2 package pins. Windows launcher verifies exact 13-file set and tests saved source.
- Evidence: report SHA256 144e8bd47884122df47e0ff67c5cfca8fb7a93be6309bebe7a63b1a10d6a493f; AB log 88c4b9291b5a0101d87589f187fcb7d30bbff35be4f12b5815ca0e26874879f4; C log 647d99d047836b954b35261a89c9c345fd4e5ddd7ea20e40f60f8abfd15a4c39; D log bbf1fc0958cb0ff502915cdb651b4c74fdf68628d214e153442a36c4567bee2f; helper stdout cc7a83c8c527ffaf46ee1a38b3c8c7e159840282fbafe8b6cc70b5cc7ce654a5; manifest ad0c5477bd962e5912e10b6e339b8aa30212fcca892f5f1d20a9daf7954ce2fb. Windows ZIP c2c37b48c95cef8be3ae2ff87f399c40355606e8e5ce0d353c4a7d899b1e7f97 (13 entries), isolated evidence ZIP c25295251e41dfebbf942d761dd098767cbbef509fc6890d77276f68064ff2e2 (26 entries incl. build source/inputs); exact contents and CRC PASS, separate delivery, not uploaded to GitHub.
- LL3.45/registry1.68 proposed; 17 new candidate references; no new build/test error, keep draft unmerged until actual Windows joint 269-case acceptance at pinned PR23 main unless new failure requires registration. After acceptance and approved registration, P1-E preparation: bounded timeout/nonzero/stderr, partial-output fingerprints without exposing raw sensitive material, unique evidence directories, failure-safe writes/readback, path/permission/reparse and source-drift guards, evidence failure never PASS; P1-E implementation and tests NOT_EXECUTED. No repeat approval of authorized development scope.
- Six historical gates OPEN, 0/8 semantics, 015/018/031 OPEN, 035/036/037 scoped closed, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, DB recovery NOT_TESTED, V1_NO_GO. No Docker/DB/F access, old launcher execution, Layer4, business merge or release.

## 2026-12-03 L3-P1-C R2 — WINDOWS_PASS_SCOPED / ACCEPTANCE_REGISTRATION_PENDING

- Owner actual Windows run 20261203_221800_a2c90644, Python3.11.9, PASS_SCOPED_SYNTHETIC_REVIEW_REQUIRED; child 20261203_221800_8a6fdb6f exit0 PR22_LOCAL_SYNC_PASS_SCOPED. Local sync to exact PR22 target 2ee4b924a00d29ec333ba957b6f6f30e3d05ca87; 44 Git calls, 10 governance, 24 registry, 11 old source, 5 prior evidence, 3 AB R2 failure evidence, 7 R2 package, 8 R3 package, 5 R3 evidence pass per launcher gate. Ten package file sizes/hashes independently match verified exact delivery ZIP; both delivery ZIPs independently rehashed and CRC verified. Outer supplied JSON SHA256 independently reconstructed exact 8e9027e919d70366dcad24f4a0839290abe109eb8112e02ffc6300cce7bfc644. Child report hash b325cda1aba85a359a4f316c8ddba18e541c0948b765174d3962d32b82516fdc validated by launcher, child JSON/raw streams not independently read. 88/88 A/B, 89/89 C, 23/23 helper, total 200/200, zero failures/errors/skips/expected failures/unexpected successes. Windows logs separately registered, not byte-identical to current isolated counterparts; isolated 15/15 build checks not repeated on Windows. Original R1 failure retained. No new error reported.
- CJ-LL-037 RESOLVED_SCOPED proposed, 025 connector recurrence reconciled on same branch (no inferred underlying outage cause). LL3.44/registry1.67, six new Windows references, 344 ->350 total draft records; all historical references and baseline pins unchanged. Owner approval of exact updated PR23 head and main readback required before dependent P1-D implementation. After approval combine necessary local safe sync with next-stage joint Windows acceptance; no redundant old launcher run or repeated development-scope approval.
- P1-D design preparation only, based on exact C projection source and Layered Contract: D01 accept two independently supplied synthetic byte snapshots, validate each through unchanged C project; use separate observation labels but same fixed synthetic endpoint identity (C accepts only synthetic-endpoint-A), no synthetic endpoint B assumption. D02 compare normalized container ID/name/image and all six State fields, mount/config/script digest, image set, volume metadata, network identity/config/members/options/IPAM, fail closed on any endpoint drift. Deterministic sorting where C already specifies it, retain typed values and avoid unsupported equivalence. D03 preserve historical representations/observation provenance; UNKNOWN/MISSING/null/empty not equality, known conflict vs temporal review kept separate; do not infer any of eight unresolved historic fields or use fabricated pins. D04 fixed public status/count/error schema, no raw data/IDs/secret material or script contents, no automatic promotion. D05 synthetic negative cases for one-sided invalid data, missing/duplicate/extra IDs, identity drift, old-container state/exit/OOM/timestamps change, protected state/config/mount/script mismatch, volume/network mismatch, order invariance of already-normalized inventories, and sensitive input/output. No assertion that equal snapshots prove no intervening activity. P1-D implementation and tests NOT_EXECUTED until approved registration.
- Six historic gates OPEN, 0/8 semantics, 015/018/031 OPEN, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, DB recovery NOT_TESTED, V1_NO_GO. No Docker/DB/F access, historical launchers, Layer4, business merge or release.

## 2026-12-03 L3-P1-C R2 — ISOLATED_PASS_SCOPED / WINDOWS_PENDING

- PR22 owner-approved merge 2ee4b924a00d29ec333ba957b6f6f30e3d05ca87 at 22:02:33 UTC, exact 3/3 main readback, LL3.43 / registry1.66 (331 records). P1-C R2 independently recovered exact R1 failure ZIP and all eight archived candidate inputs, verified original local bytes; original builder/report preserved in embedded ZIP, CRC and exact archive hash checked. Builder saved before execution, replaces stale numeric assertion with exact reviewed filename set, independent AST runner FILES agreement, duplicate/missing/extra/wrong-name/traversal and manifest syntax/coverage/hash rejection, real directory exact set and regular-file check before writing manifest; 15/15 build selftests PASS and build exit0. Nine input files plus manifest, including exact original R1 failure ZIP and original A/B R3 ZIP. projection.py/test_projection.py/transport.py/test_transport.py byte-identical to R1, no modified test expectation. Actual isolated run 20261203_220438_9da2c096, Python3.13.5, python -I -B run_p1c.py --isolated-synthetic, exit0: 88/88 A/B, 89/89 C, 23/23 helper, all zero failures/errors/skips; separately 15/15 build checks, total215. Saved ten file bytes verified after tests. C public projection accepts invented exact 17/5/1/10 inventory, full six-field synthetic state and selected role configuration, historical raw representation tags and fixed count/status-only report. Module version remains R1 because bytes unchanged; launcher version R2. No live CLI or actual historical mapping/equivalence, no endpoint comparison. Independent canonical Registry extraction 24 rows SHA256 410acd06c00f0e0346cef715340091957481d2641e2b1d002ad7b6b1112a5c97 matches helper; separate R1 failure archive key/type/object/value/status verified. Helper pins exact PR22 target, accepts last verified PR20, PR21, or target only; checks 10 governance, 24 prior reference rows (11 source/5 prior/3 R2 failed/5 R3 evidence), 7 R2 and 8 R3 package pins, and R1-C embedded archive. Windows branch NOT_EXECUTED; new package exact-file-set runtime guard, no directory/extra file accepted. No historical launcher run.
- Report 1e8656306a7d9b437cd4732fdb5b3ffd911835940355a428ddbc999c71535c2b; A/B log 05bf236963c91557f35aedc94d5d11e76efca0223baaf050655a5840cbd49a21; C log d4317c8d49b83d49c860b0483b780d9ae7bc4c7d7c5cfc81722d79c95a9d79af; helper stdout 1329a1be5a40bf098bb9ef9bcadcf64771d6418bdcee477de05996fa90d16b7e; manifest f2b1baa21da55ed09b62d3f3b619dd3794963d18ac54b2af503e0ac9349f04f1; builder 85da4698f6ea67da2cce0e2d1410d1016dfdfaaf7b8f5f6e80ecbcb4c339b17c; build stdout 9d0313866a4f47b8250486319c2b114ff3a2eddff7eea3b24d2955aa0a05e273; run stdout 0135902238bb2fa47f956d549721e418bcb038fe0f8ede7cc0c15e649d74d37a. Windows ZIP dec27afd284d635b8668401afe1b68229ab0077c4d0807f0ae743fd50f1a4841 (10 entries), isolated ZIP e3b8ca339662b5d2d886ea44fa099ae709aa7aceb8fd5e38b29a7c7664152410 (19 entries). Both archives independently compared to exact source files, CRC PASS, delivered separately, not uploaded to GitHub.
- CJ-LL-037 build correction isolated retest PASS_SCOPED; keep OPEN pending actual Windows package acquisition and joint acceptance (200 synthetic tests; 15 build checks already actual isolated, not repeated by Windows launcher). Proposed LL3.44/registry1.67, 13 additional candidate references; identical log hash at distinct object, unchanged original records. Keep new draft unmerged until actual Windows at pinned PR22 target, unless a new actual failure requires registration before retry. No duplicate approval of authorized development scope. After Windows acceptance and registration, P1-D preparation: independent synthetic endpoint pair, exact normalized identity/state/config/mount/network comparison, distinguish historical UNKNOWN and temporal transitions from equality, no endpoint drift waiver, safe output and fixed errors. P1-D implementation/tests NOT_EXECUTED. No independent real endpoint data yet.
- Six historical gates OPEN, 0/8 semantics, CJ-LL-015/018/031 OPEN, 035/036 scoped closed, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, DB recovery NOT_TESTED, V1_NO_GO. No Docker/DB/F access, historical launchers, Layer4, business merge or release.

## 2026-12-03 L3-P1-C R1 — BUILD_BLOCKED / ERROR_REGISTRATION_PENDING

- PR21 owner-approved merge ecaa90022f4c23e0ed029a1b24d0b8b9535d92a2 at 21:45:38 UTC, exact 3/3 main readback, LL3.42 / registry1.65 (323 records). CJ-LL-035 and 036 RESOLVED_SCOPED. P1-C R1 independent draft source written: strict bounded UTF-8/JSON typed synthetic single-endpoint projection, fixed invented 17/5/1/10 resource inventory, six state fields, selected role config/mount checks, local historical raw representations with missing/null/empty/UNKNOWN tags, redacted count/status-only public summary, 89 planned test methods/cases (static AST count only). No full historical equivalence, actual CLI or endpoint comparator. Exact original R3 package verified and included, unchanged A/B transport.py and test_transport.py. New sync helper static 24-row registry contract SHA256 410acd06c00f0e0346cef715340091957481d2641e2b1d002ad7b6b1112a5c97 independently matched current main extraction; proposed 23 helper checks, NOT_EXECUTED. P1-C build source saved before execution. Actual command python -I -B /mnt/data/build_cj_l3_p1c_r1.py exited 1 at line55: AssertionError, actual eight candidate input files but assertion expected seven. Manifest not written, no candidate test or Git sync executed. Confirmed stale hardcoded count, not runtime/test failure; candidate AST parses, runner FILES exact eight-name set. No retry, preserve failed candidate and builder. Retrospective failure report SHA256 bccea01b6b9064ef710d22ac9a75ee6b754c60aede831e416e7798a7a4e5a793 (not original terminal transcript), build source SHA256 d11430a71cc6fae7d14d3a4640c51dfbeb5ee960ab4468413005b5276f1ddb6f, immutable failed evidence ZIP SHA256 c6ed1c4e109f715e97794f59aad998ed387ad797eb7eb1df128bf1a6fed86bce, 10 entries CRC PASS. Archive delivered separately; no candidate/archive uploaded to GitHub or recovered on Windows.
- New CJ-LL-037 OPEN, LL_ERROR_RECORD=PENDING_SYNC, BASELINE_UPDATE=PENDING_SYNC. Before normal retry, owner-approved exact documentation merge/readback required under CJ-STD-001 §§9.2/10.2. R2 proposed separate candidate/build version pinned to newly approved main, use exact manifest filename-set equality (not a bare count), preserve original R1 draft bytes and failed archive; verify independently extracted registry rows, pre/post source pins, add package-set missing/extra/duplicate checks and run 88 inherited pure A/B tests plus new P1-C and sync-helper tests. No R2 implementation/retest yet. Joint Windows safe sync to latest approved main later; do not rerun historic launchers or rename evidence. No repeated development-scope approval needed.
- Six historical gates and UNKNOWN retained; 015/018/031 OPEN, 0/8 semantics, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, V1_NO_GO, DB recovery NOT_TESTED. P1-D preparation blocked pending C acceptance. No Docker/DB/F drive, operational baseline promotion, business merge or release.

## 2026-12-03 L3-P1AB R3 — WINDOWS_PASS_SCOPED / ACCEPTANCE_REGISTRATION_PENDING

- Owner Windows R3 run 20261203_214124_42f6683d, Python3.11.9, PASS_SCOPED_SYNTHETIC_REVIEW_REQUIRED, sync child 20261203_214124_dfb37134 exit0, PR20_LOCAL_SYNC_PASS_SCOPED, no error, local_sync PASS_SCOPED. Reported 44 Git calls, 10 governance, 19 registry references, 11 old source, 5 prior evidence (including corrected P0 R1 report), 3 prior R2 failure evidence, 7 old R2 package pins all passed per launcher gate; 8/8 R3 package files verified against delivered ZIP independent byte/size hashes, both delivered R3 ZIP archives exact registered SHA256 and integrity PASS. Saved source pre/post verification enforced by reviewed launcher; actual owner E-drive bytes and child raw Git streams not independently read. 88/88 unchanged core tests, 20/20 helper selftests exit0, zero failures/errors/skips/expected failures/unexpected successes; test-log SHA256 equals isolated run. Supplied outer JSON reconstructed independently with LF and final newline, SHA256 exact 70444d536f55eb15d360136a74c9181296ccb02e26c53ea7a517decf6a454f4f. Child report SHA256 c39bd1f6473a141113d6d0db4a0621f84f82e2d26a5444280fbe29e8f588cd16 verified by outer launcher per reviewed source; child full JSON not independently provided. SYNC.stdout SHA256 24201144383c5727f889d8ab86f66d70111b256afdeba2b4d121b0d14ba3bcd1 and helper stdout SHA256 299779d7536ec37081909d0af8f1e23ba93f8d7b775f03cb90a9e1362df913f8 owner-reported; raw bytes not independently read. No new error reported, BASELINE_PRECHECK PASS_SCOPED_LOCAL_OFFLINE_PINS, BASELINE_UPDATE PENDING_SYNC. Original R1/R2 failures retained.
- CJ-LL-035 and CJ-LL-036 scoped closure proposed based on actual Windows and isolated retests; 029 previous scoped closure retained. Five new Windows evidence references in current PR21 draft; 318 -> 323 records (Windows test-log hash duplicates isolated log at distinct object). No old record/pin changes. LL3.42/registry1.65 proposed; owner approval of updated exact PR21 head and main readback required before dependent P1-C/D implementation. No repeat of already authorized development scope. Local sync to new main remains pending after PR21 merge; combine bounded safe sync with next stage, not a separate redundant acceptance cycle.
- P1-C preparation (design only): exact synthetic typed normalized resource projections and explicit provenance for absent/null/empty/UNKNOWN, allowlisted output field sets and redaction, reject unexpected secret-bearing or malformed inputs; preserve full six-field state types, separate source/failed/dependency-helper config and mount/network guards, no assumed historical mapping or equality, no Env/raw sensitive content in report. Positive/negative/boundary matrix covers unknown/missing/extra/duplicate, wrong type, secret injection, protected IDs and resource mismatch, no silent defaults. P1-D later: two independently supplied synthetic endpoint snapshots, compare approved normalized fields and preserve historical temporal differences, no automatic baseline approval. P1-C implementation/tests NOT_EXECUTED, P1-D NOT_EXECUTED. Existing six gates remain open, 0/8 semantics, 015/018/031 OPEN, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, DB recovery NOT_TESTED and V1_NO_GO. No Docker/DB/F access, old runner, Layer4 or business merge/release.

## 2026-12-03 L3-P1AB R3 — ISOLATED_PASS_SCOPED / WINDOWS_PENDING

- PR20 owner-approved merge db5c5ac32e074df200774023a270cb004824d6ed at 21:11:11 UTC, exact 3/3 main readback, LL3.41 / registry1.64 (308 records), original 294 records unchanged. R3 isolated run 20261203_211325_2e7be887 Python3.13.5, exit0, 88/88 unchanged R2 core tests plus 20/20 sync helper synthetic checks (8 retained +12 registry contract checks), no failures/errors/skips. R2 transport.py and test_transport.py byte-identical, original R1 and R2 archives exact and embedded. Independent canonical registry extraction: 19 key/type/object/hash/status/group rows, compact JSON SHA256 1c89661c161a03f51b21956ca30b22bacb700dcb0bce3adb044f75333e6258b6 matches candidate CONTRACT byte serialization. New helper checks exact metadata before dependent local reads; 11 old source, 5 earlier evidence, 3 R2 failure evidence plus separate 7 old R2 package files; wrong static P0 path negative regression passes. Outer report preserves validated child local_sync and error before checking child exit; actual Windows branch still untested. No historical runner executed. Source saved and compared before/after isolated tests.
- Evidence: isolated report SHA256 924457f258ce8b3e4dc671c1259c0dcbe231ef482e467b1400b1f3cf81f2dc02; test log eedfb3cc1f03bb6851c428039e4b2501d3d9115b98cd46049ee4138ef1b517c6; helper stdout 3338d07afe0990a87c3f06cf41ff52625b6e3b7fa3e52abe2bf6c44fcf455b76; manifest 68a7bc6277fb3d1edb2c533d7fe3adb6bf99e8e5ab0296236c2cf586ddfa0efb. Windows archive CJ_L3_P1AB_R3_WINDOWS.zip SHA256 2c275eb32b91e6cc86b9d9e825618cbc57541edb96b2c8244384a4b062f7b1d3 (8 entries); isolated evidence archive SHA256 56f0b7b12e9c6614c6fc211a4a9f88c4fbc3fb180c07db21e56576a64b4039a9 (14 entries including build source); exact ZIP content/CRC verified. Delivered separately, no source/archive uploaded to GitHub. Local project acquisition/recovery and R3 Windows test NOT_EXECUTED.
- Windows R3 accepts last verified PR19 or exact PR20 target, only three governance files may differ, no overwrite or retry; actual Windows run must confirm correct P0 report hash, all old sources/evidence and preserved failed R2 files, then 88+20 synthetic checks. CJ-LL-036 and 035 remain OPEN pending Windows retest. LL3.42 / registry1.65 proposed. Keep this draft unmerged until actual same-stage Windows retest at PR20 target, unless a new actual failure requires error registration before retry. Add actual result to same draft, review exact head before owner merge. No dependent P1-C/D development before accepted Windows result and evidence registration. Next stage preparation: P1-C normalized projection contracts and privacy-negative test matrix, then P1-D endpoint comparison and provenance; no real capture. Existing approval for offline development persists.
- All six historical gates OPEN, 0/8 semantics, CJ-LL-015/018/031 OPEN, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, V1_NO_GO, DB recovery NOT_TESTED. No live Docker/DB/F access, historical runner, Layer4 promotion, business merge or release.

## 2026-12-03 R2 Windows sync failure — ROOT_CAUSE_CONFIRMED / DOCUMENTATION_RECONCILIATION_REQUIRED

- Owner Windows child run 20261203_210142_95028fe5, Python3.11.9, BLOCKED / LOCAL_PIN_REVIEW_REQUIRED, local_sync PASS_SCOPED; 44/44 Git commands exit0, fast-forward 96c753e7be34f88f1f66cb50eff64f38f1f74062 -> 34e599163b6c183d58523d4d5b87781a52557624, clean tracked state and exact remote pre/post, 10/10 governance blobs, 11/11 historical source pins, 4/5 prior evidence. Only missing path Testing/Runs/CJ_V11_L3_P0_SYNC_R2_20261203_203247_914eca64/RESULTS.json, actual null. Correct registry object Testing/Runs/CJ_V11_L3_P0_SYNC_R1_20261203_203247_914eca64/RESULTS.json; static typo confirmed as actual stopping cause. Correct file still requires fresh hash verification. Supplied child JSON reconstructed LF plus final newline SHA256 independently matches b7c642f82ac6152043cd0481ffc9c48b0548fd827bdefca30861d8f6fce49727. Owner Get-FileHash for SYNC.stdout matches outer reported 8ec5eb17459d6773cf7bf0e51711656054bf15eabc9226f70f55bac60c85e903; raw stdout bytes not independently reconstructed. Outer report SHA256 0a15cbd48649e940f483cca9bcab28d37e99011707246ee790b6093fd1389c09 owner-reported, outer tests 0, local_sync NOT_EXECUTED reflects failed child exit rather than actual Git sync. All 16 static source/evidence references reviewed against registry keys/objects/values; only P0 report path differs.
- CJ-LL-029 scoped acquisition recovery supported by successful canonical launcher start and seven reported package pins; initial missing-path cause UNKNOWN. CJ-LL-036 OPEN, root cause confirmed, fix/retest not executed. CJ-LL-035 remains OPEN pending Windows parser tests; isolated 88/88 and helper 8/8 retained.
- Supersedes earlier instruction to keep PR20 unmerged until Windows tests: actual Windows failure requires error and baseline registration before retry (CJ-STD-001 §§9.2/10.2). This draft records three additional failure-evidence references (outer report, child report, child stdout). Owner approval of updated exact PR20 head required; after merge/readback, prepare a separate R3 sync/launcher candidate pinned to the new main, registry keys/types/objects/values individually checked before use; preserve R1/R2 artifacts and all assertions, verify correct P0 report bytes, recheck local/remote HEAD and all old pins, run only the new candidate synthetic suite. Do not rename historical evidence or rerun old launchers. R3 not implemented or executed. No live Docker/DB/F access, historical runner, baseline promotion, business merge or release. Six gates and V1_NO_GO unchanged.

## 2026-12-03 L3-P1-A/B R2 — ISOLATED_PASS_SCOPED / WINDOWS_PENDING

- PR #19 owner-approved merge `34e599163b6c183d58523d4d5b87781a52557624` at 20:49:05 UTC, exact 3/3 main readback, LL3.40/registry1.63 (294 records); CJ-LL-035 failure registration synchronized before R2. R1 archive exact SHA256 verified, all 15 entries integrity PASS, six candidate source/manifest bytes match saved run source and original local isolated files, R1 failure report/log hashes match; preserve R1 without executing it.
- R2 isolated source `CJ_Docker_Collector_v1.1_L3_P1AB_R2` created independently from exact R1. Explicit max 16 structural JSON array/object levels (scalar zero) before decoder, quote/escape-aware bounded scanner, deterministic JSON_DEPTH_LIMIT, malformed nesting rejected; existing line/byte/schema/duplicate-key/number/transport/retry guards unchanged. AST comparison: all 70 old test names preserved, 69 test bodies unchanged, only original deep input test expected rejection code changed; 18 new tests for 15/16/17, mixed arrays/objects, escaped content, malformed syntax, decoder not invoked on excessive depth, shape still enforced, second JSONL row and redacted no-retry failure. No actual CLI executor.
- Actual isolated run `20261203_205103_a3ac488c` Python3.13.5, `python -I -B run_p1ab.py --isolated-synthetic`, exit0, 88/88 PASS, 0 failures/errors/skips/expected failures/unexpected successes; separate sync helper self-test 8/8 PASS. Saved source bytes verified pre/post; report SHA256 `02e7745858330daba50ae1937b257c97ffb932c4d13e602bdcfa45efff20dc63`, test log SHA256 `05bf236963c91557f35aedc94d5d11e76efca0223baaf050655a5840cbd49a21`, manifest SHA256 `fdb79aebef3e667b66aa7f612c4602d9938fb463ac92a880863c4705f3caa518`. R2 Windows package `CJ_L3_P1AB_R2_WINDOWS.zip` SHA256 `3b0bd1fe374d355c5ccd53a139552b32051a01f9368f6ddbbf7bcfe6843b0f05` (7 entries); isolated evidence ZIP SHA256 `68565ab6670348fb04bfa7a6864118a48b7b3ded196c560f61f12bedbf040d4c` (12 entries); both independently checked against source bytes, archive integrity PASS. Packages delivered separately, not uploaded to GitHub. R2 includes exact original R1 ZIP and copies it into run evidence; local Windows recovery not yet tested.
- CJ-LL-035 correction retest PASS_SCOPED in isolated Python3.13.5; keep OPEN with Windows retest pending. LL3.41/registry1.64 proposed; pending review. Important ordering: Windows R2 package targets exact PR19 main `34e599163b6c183d58523d4d5b87781a52557624`, registry1.63 and LL3.40. Complete this already-authorized same-stage Windows retest BEFORE merging this new documentation proposal; then register actual Windows evidence in this same PR and review the new exact head before owner approval. Do not merge now or cause pinned launcher to block on changed remote. No P1-C/D dependent implementation before registry synchronization; no repeated approval of existing A/B development scope. Windows helper accepts only verified PR17, PR18 or PR19 HEAD, exact target/diff restricted to 3 governance paths, no destructive sync; rechecks 10 governance blobs, 11 old source SHA256 and 5 prior evidence pins, then runs saved R2 tests only. Current actual local sync/Windows tests NOT_EXECUTED. No claim of cross-version validation until owner result.
- All six historic gates unchanged, 0/8 semantic resolution, 015/018/031 OPEN, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, V1_NO_GO, DB recovery NOT_TESTED. No Docker, DB, F drive, old runner, baseline promotion, business merge or release. PR15 unchanged; coordinate TODO conflicts separately.

## 2026-12-03 L3-P1-A/B R1 — SYNTHETIC_FAIL / LL_ERROR_RECORD_PENDING_SYNC

- Owner-approved PR #18 merged at `e6977a430cf01831b2843badc007994ea7565e78` (20:38:15 UTC); exact 3/3 document readback, main exact, LL3.39 / registry1.62 (285 records), CJ-LL-034 RESOLVED_SCOPED. Prior Windows P0 report and delivered launcher SHA256 independently rechecked. PR18 local Windows sync remains NOT_EXECUTED; new Git-only helper prepared, not executed. No remote change to old checkpoint or source. Isolated non-Windows work is explicitly separate from Windows acceptance; no direct access to E-drive.
- Owner-authorized P1-A/B actual isolated implementation saved in versioned `CJ_Docker_Collector_v1.1_L3_P1AB_R1` with pure synthetic transport, fixture tests, Git-only Windows sync helper, launcher, README and manifest. Six fixed proposed read-only argv descriptions, no actual Docker executor, strict UTF-8/JSON/JSONL shapes, bounded response/time, fixed fake replies and no retries, redacted evidence. Exact resource set/config/endpoint checks, actual CLI compatibility, dual snapshots and later P1-C/D/E/F remain NOT_IMPLEMENTED_IN_AB or NOT_TESTED; empty list parsing is not resource acceptance. Source saved in isolated run before dependent execution, exact manifest verified; Windows E-drive source preservation/recovery not yet verified.
- Actual run `20261203_204211_46aca621`, Python3.13.5, isolated non-Windows `python -I -B run_p1ab.py --isolated-synthetic`, exit1, 70 tests / 69 pass / 1 failure / 0 errors / 0 skipped, BLOCKED. Report SHA256 `5f330f8651d584ac2afbe5787f6ee9ecdf25623f6c68d2f835df82497318647c`; test log SHA256 `369b8006a2e633d4f69b0c6beadd1c474f0f05fc11e2335cabb2674f1cb7f793`; source manifest SHA256 `10498e8da17260013f583c401bbf2c626ae95c28d4962f5bd43b5904624678c2`. Complete original source and evidence packaged in `CJ_L3_P1AB_R1_FAILED_EVIDENCE.zip`, SHA256 `1f1f7ab3689e9e98508eef251bdf56be14e869c9d9134066c9dc78ac6e7bd3a3`; ZIP integrity passed 15 entries, delivered separately, not uploaded to GitHub, local project recovery not verified. Do not run failed candidate for acceptance.
- New CJ-LL-035 OPEN: test_deep_json expected MALFORMED_JSON but received CONTAINER_ID_SHAPE; 1500-level nested array parsed by Python3.13.5 then rejected by schema. Confirmed failure is rejection stage/code assumption and lack of explicit independent nesting bound, not acceptance of malformed/resource input. Cross-version behavior not yet measured. R2 plan: explicit bounded depth (proposed 16) before JSON decode, quote/escape-aware scanning, fixed depth error code, boundary and string/bracket/escape cases, exact old failure regression and all retained original cases; no weakening, separate source path/version and run, no historical runner replay. No R2 source/test or normal retry executed before mandatory error registration.
- LL3.40/registry1.63 proposed; LL_ERROR_RECORD=PENDING_SYNC and BASELINE_UPDATE=PENDING_SYNC until separate owner-approved documentation merge/readback under CJ-STD-001 sections9.2/10.2. P1 offline development authorization already exists; no repeat scope approval needed. After registration, proceed with targeted R2 repair/retest and Windows safe sync as applicable, keeping PR18/19 exact target and evidence. No automatic merge or broad history search. PR #15 also touches TODO; leave unchanged.
- All six historical gates retained, 0/8 semantics, CJ-LL-015/018/031 OPEN; G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, V1_NO_GO; DB recovery NOT_TESTED; A-R3-P2 not authorized. No actual Docker/DB/F drive, historical runner execution, operational baseline promotion, business code merge or release.

## 2026-12-03 V1.1 Layer 3 P0 — LOCAL_EVIDENCE_PASS_SCOPED / REGISTRY_UPDATE_PENDING_SYNC

- PR #17 owner-approved merge `96c753e7be34f88f1f66cb50eff64f38f1f74062` (2026-12-03 20:29:19 UTC); independent main readback exactly matched all three approved documents, LL3.38/registry1.61 (283 records). Owner Windows P0 run `20261203_203247_914eca64` Python 3.11.9, LOCAL_P0_EVIDENCE_READY_REVIEW_REQUIRED. 44/44 Git commands exit 0, fast-forward `75bde2922414cc31318adf5bc888453a7fae3924` -> exact merge target, remote pre/post match, tracked-clean before/after, two evidence paths untracked, 10/10 governance commit/worktree blobs match, 11/11 historical D4-C local source/manifest SHA256 match registered pins, 3/3 prior local evidence SHA256 match (D5-C R1 report, launcher, historical R1.1 report). Independent GitHub main/checkpoint readback (11/11 candidate blobs); supplied P0 report JSON LF+final newline SHA256 independently recomputed; target/predecessor/remote and 10 governance stdout hashes independently reconciled. Owner-reported original E-drive byte checks, not direct remote access to Windows or raw private streams.
- New evidence: `Testing/Scripts/CJ_L3_P0_Sync_R1.py` SHA256 `b36868e9a13a1ecd23c8a9c342e7c003ef2c7b112beac485577d0dc3ebc1ccd2` (delivered source independently verified); `Testing/Runs/CJ_V11_L3_P0_SYNC_R1_20261203_203247_914eca64/RESULTS.json` SHA256 `7675b77bfaa24f11c1bf5a9ebb525c7836b71f4efc4a3b306114922a62d1db36`. Preserve source and private Git streams locally; original SOURCE.py and PRIVATE_GIT_OUTPUT bytes not independently inspected. No new Windows execution error. P0 evidence PASS_SCOPED; no historical runners rerun, no old source modified.
- CJ-LL-034 proposed RESOLVED_SCOPED for stale checkout and bounded source preservation/retest workflow after PR #17 merge/readback plus current P0 results; historical original transcript gap remains permanent and earlier retrospective precheck remains historical only. LL3.39 and registry1.62 proposed. Header v1.9 of CJ-STD-001 conflicts with stale section 8 reference to v1.8; follow current stricter controls, do not edit standard in this PR. PR #15 also touches TODO, not changed or combined.
- BASELINE_PRECHECK=PASS_SCOPED for pinned offline evidence; BASELINE_UPDATE=PENDING_SYNC under CJ-STD-001 section 10.2 until this documentation PR is separately approved, merged and read back. L3-P1 is already owner-authorized conditional on prerequisites; normal dependent implementation remains NOT_EXECUTED pending canonical registration and safe local sync, no repeated development-scope approval required. After registration, begin P1-A/B: fixed synthetic-only transport/argv contract, strict parsing, negative fixtures; preserve old source hashes and separate run evidence, no real transport. P1-C/D/E/F follow only actual scoped results.
- All six historical gates unchanged: SOURCE_FULL_CONFIG, DEPENDENCY_HELPER_FULL_CONFIG, FAILED_HELPER_FULL_CONFIG, HISTORICAL_ATTRIBUTE_MAPPING, NORMALIZED_PROJECTION_TRANSPORT, HELPER_CAPADD_TMPFS_CMD_ARGV_PROVENANCE. Historical semantics 0/8, CJ-LL-015/018/031 OPEN, no baseline promotion, G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, V1_NO_GO; database recovery NOT_TESTED; RESUME-04A.2-A-R3-P2 pending/not authorized. L3-P2 live Docker, DB, F drive, historical runner execution, candidate business merge, Layer 4, deployment/release prohibited.

## 2026-12-03 D5-C 8FIELD R1 — OWNER_ACCEPTED_PASS_SCOPED / DOCUMENTATION_PR_PENDING

- Owner accepted the bounded review (not historical semantic mapping). Windows run `20261203_201613_c691ffe3`, Python 3.11.9, DIAGNOSTIC_COMPLETE_REVIEW_REQUIRED: 26/26 Git commands exit 0, 3/3 commit/worktree governance blobs match, tracked-clean before/after, exact origin and main, fast-forward from `da6387678209c9eee3e07e8cebad82897e62c899` to PR #16 merge `75bde2922414cc31318adf5bc888453a7fae3924`. Two evidence paths untracked per report. Independent remote readback and reproduced Git stdout hashes (target and three blobs) match. This supersedes the local-sync and inspection PENDING status in the following historical precheck section only.
- Report `Testing/Runs/CJ_V11_D5C_8FIELD_R1_20261203_201613_c691ffe3/RESULTS.json` SHA256 `12d03ed602584e6fb3885bccc483c5f3d0df112f72a4c492ecaf3e2a909dee14`; supplied JSON reconstructed with LF and final newline independently hashes exactly. Launcher `Testing/Scripts/CJ_D5C_8Field_Review_R1.py` SHA256 `7bf675a56dd7031405683aa22ef76eb10eb6c9e1cefac978d061a44af5262613`, independently checked delivered source against reported hash; local source copy/actual E-drive bytes not independently read. Historical R1.1 report pin `01a646e0caea61ea266261b3948e25f99e958cb1fc36e064f04ec4f618e784c8` matched per owner report. No raw report/source uploaded.
- 8/8 targeted field shapes inspected, 0/8 historical semantics resolved. Seven nonempty mount strings: rows 1/2/3/4/7/8/12, lengths 14/27/14/16/27/27/27, all contain allowlisted bind token, semicolon/colon/slash, no whitespace/digits/control. These are shape observations, not proof of mount count, source/destination, type mapping or configuration. Configured host_port row 8, index 1 is empty string (length 0); meaning UNKNOWN, not assumed absent/zero/dynamic. Seven other empty mount strings still do not prove absence. Earlier two Running observations remain separate; no cross-time stitching.
- CJ-LL-034 local stale checkout/AGENTS missing corrective retest PASS_SCOPED; historical inline transcript preservation gap remains, original error and retrospective evidence retained. Subsequent saved-source workflow demonstrated within scope, not retroactive source-before-execution proof. LL v3.38 and registry v1.61 proposed; pending separate owner merge/readback. No new Windows execution error reported. No broader filesystem/DB recovery or complete governance-file audit claimed.
- All six unverified gates unchanged: SOURCE_FULL_CONFIG, DEPENDENCY_HELPER_FULL_CONFIG, FAILED_HELPER_FULL_CONFIG, HISTORICAL_ATTRIBUTE_MAPPING, NORMALIZED_PROJECTION_TRANSPORT, HELPER_CAPADD_TMPFS_CMD_ARGV_PROVENANCE. CJ-LL-015/018/031 OPEN; G02_S2_P0_OPEN, F5C2_READ_TIMING_RISK_OPEN, V1_NO_GO; DB recovery NOT_TESTED; RESUME-04A.2-A-R3-P2 PENDING / EXECUTION_NOT_AUTHORIZED. No Docker, database, F-drive, historical runner or baseline promotion authorized.

### V1.1 Layer 3 — transport and fresh read-only candidate plan (DESIGN_ONLY)

- Contract: [CJ-DOCKER-LAYERED-1.0](docs/BTWN_Docker_Collector_V1_1_Layered_Baseline_Contract.md). Preserve L1/L2 historical evidence/UNKNOWN; no further broad historical search. Fresh observations cannot backfill historical semantics. Six gates remain blocked unless independently supported; a new baseline needs explicit Layer 4 review and owner acceptance of residual gaps.
- L3-P0: after this documentation PR is merged/read back, re-read current main, LL/registry/standard, latest handover and review existing V1.1 candidate sources/checkpoint. Freeze exact source/dependency hashes and reviewed schema/argv allowlist; identify which source/helper full configuration and command provenance remain unavailable. Do not invent expected values. Stop live-stage preparation if required pins or isolation expectations are unavailable.
- L3-P1 (separate implementation authorization): isolated versioned offline transport interface, strict JSON/duplicate-key/type/schema checks, fixed read-only argv arrays (no shell, user-supplied format/executable, retries or state changes), bounded timeout/exit/stderr with local-only restricted raw evidence, allowlisted redacted projection; no Config.Env, secrets or raw paths sent to GitHub. Save complete sources, fixtures, launcher, manifest and pins before execution. Distinguish missing/null/empty/UNKNOWN and historical provenance. Build fake-transport fixtures only, including malformed JSON, missing/extra/duplicate objects, wrong context/endpoint, ID drift, unexpected bridge/member, source/helper mismatch, timeout/nonzero, unsafe argv, secret-output rejection and evidence-save failure. No synthetic PASS is live verification.
- L3-P2 (separate live authorization): verify desktop-linux actual context/endpoint, exact 17 containers/5 images/1 volume/10 networks, exact candidate bridge and no unapproved substitution, independent ID/name lists, source and helper isolation and no unexpected source consumers; compare two endpoint snapshots of all six typed State fields plus approved complete config/mount/network projections. All exited/Running false, no unexpected changes; record old nonzero/OOM observations as review, no assumed zero. Compare known historical attributes per provenance (MATCH/DIFFERENCE_REVIEW/UNKNOWN_HISTORICAL/FAIL); known conflict or missing required fresh field blocks. No volume contents or DB read/write, lifecycle commands, installation/pull, F-drive or auto retry. Any live capture requires separate exact owner approval and reviewed allowlist.
- L3-P3: preserve unique E-drive evidence (actual argv/exit/timeout/output hashes and safe diagnostics, source/parameters/tool versions, snapshot hashes, comparison results), local-only raw evidence, independently review redacted report; no baseline promotion. L4 separately approve exact candidate, known differences/unknowns, full isolation and residual risk, update registry and readback before authorized use. A-R3-P2 remains blocked until applicable prerequisites and separate approval. New implementation/test counts NOT_EXECUTED; no release progress claim.
- Document coordination: PR #15 is an unmerged governance proposal that also touches TODO, is not part of this task, and must be reconciled against current main before either later merge if needed. This independent draft preserves historical records and does not edit PR #15 or merge main.

## 2026-12-03 D5-C follow-up precheck — PENDING_SYNC

- Owner requested bounded, redacted review of the seven unresolved mount strings and one host-port field under current CJ-STD-001. Reviewed remote main: `986fcaff6b72bfad29a5652352c4bccd142816bf`; standard v1.9, LL v3.36, registry v1.60. No field inspection or mapping test has run in this follow-up.
- Initial local AGENTS.md read returned PathNotFound; local HEAD remains `da6387678209c9eee3e07e8cebad82897e62c899`, main branch, tracked clean. Remote current instructions were retrieved successfully. CJ-LL-034 records the error and the retrospective preservation of inline precheck commands; local synchronization and retest remain pending.
- This documentation proposal registers the precheck issue before normal implementation resumes. Under CJ-STD-001 section 9.2 and CJ-AI-COLLAB-001 section 5, merge/readback on main requires owner approval. Next: synchronize the reviewed documentation safely with a preserved launcher, then inspect only the eight fixed historical fields, retain UNKNOWN where semantics cannot be established, and preserve hashed source/results in a unique E-drive run directory.
- No Docker command, database operation, F-drive access, historical runner execution, baseline approval or release change. Existing six unverified gates, CJ-LL-015/018/031 and V1_NO_GO remain unchanged.


## 2026-12-02 多 ChatGPT 账号 / 多设备协作规则（文档已建立）

- 新增 [Multi-Account AI Collaboration Policy](docs/standards/MULTI_ACCOUNT_AI_COLLABORATION_POLICY.md)，明确多个独立 ChatGPT 账号不会自动共享聊天记录、Memory、上传文件或连接权限；GitHub 当前提交内容是跨账号唯一共享项目事实来源。
- 规范建议角色（协调、实现、独立审查、文档、测试规划）、任务分配、每个任务独立分支、Pull Request、独立审查、owner 最终批准、冲突避免及跨账号交接模板。
- 同步将该政策接入根目录 [AGENTS.md](AGENTS.md)、[文档索引](docs/INDEX.md) 和 [README](README.md)。新账号必须独立执行 AGENTS.md 的完整 preflight；无法读取必需文档时停止依赖该文档的工作，不得从另一账号的聊天记忆猜测。
- 本次为 owner 批准的文档治理变更；仅修改项目文档，不修改业务源码、数据库、Docker 资源、部署配置或发行门禁。V1_NO_GO、G02_S2_P0_OPEN、F5C2_READ_TIMING_RISK_OPEN 及既有运行限制保持不变。
- 后续协作默认使用独立分支 + PR；仅小型文档修订可在 owner 明确授权时直接提交。禁止多账号同时编辑同一文件/分支，禁止用第二账号绕过任何已有权限或安全限制。

更新：2026-12-01（Europe/London），PRECHECK-02-D1 确认默认bridge替换 / CJ-LL-015 OPEN，LL v3.36、Registry v1.60、CJ-STD-001 v1.6；D5-C派生内容3/3对账及指纹登记、格式测试7/7，7条挂载及1条宿主端口表示未知，031 OPEN。此前日终：FINAL ASSET GATE R2 PASS_SCOPED，冻结资产2962/2962恢复证据通过；四项日终资产验收PASS，DAILY_CLOSEOUT COMPLETE（限定范围），最终本地同步待验。CJ-STD-001 v1.5、LL v3.11、Registry v1.40；数据库恢复未执行，A-R3-P2离线准备，V1_NO_GO。
状态：**开发中 / V1_NO_GO | G02_S2_P0_OPEN | F5C2_READ_TIMING_RISK_OPEN**。

> 本文件为仓库唯一当前主 TODO。汇总 11-27《结构化审计结果》可恢复的当日进度、后续对话的实测报告、main 原 TODO 与 B4 handover。旧版逐字归档见 [pre-E5C-access-update](archive/todolist/TODOLIST_2026-11-27_pre-E5C-access-update.md)。记录真实进度不等于将候选业务代码合并 main；本次更新仅文档。R4 更新前快照见 [pre-device-prep-R4-close](archive/todolist/TODOLIST_2026-11-27_pre-device-prep-R4-close.md)；R5 A/B 核心验收更新前快照见 [pre-E5C-core-AB-pass](archive/todolist/TODOLIST_2026-11-27_pre-E5C-core-AB-pass.md)；扩展双端验收更新前快照见 [pre-E5C-extended-AB-pass](archive/todolist/TODOLIST_2026-11-27_pre-E5C-extended-AB-pass.md)；证据冻结更新前快照见 [pre-E5C-evidence-freeze](archive/todolist/TODOLIST_2026-11-27_pre-E5C-evidence-freeze.md)；正式签核更新前快照见 [pre-E5C-final-gate](archive/todolist/TODOLIST_2026-11-27_pre-E5C-final-gate.md)；E5D 基线更新前快照见 [pre-E5D-baseline-pass](archive/todolist/TODOLIST_2026-11-27_pre-E5D-baseline-pass.md)；重绑 UI 更新前快照见 [pre-E5D-rebind-ui-pass](archive/todolist/TODOLIST_2026-11-27_pre-E5D-rebind-ui-pass.md)。
> 证据分类：PASS = 指定范围实际或已记录测试通过；UI PASS = 用户报告；PASS_WITH_EXPLICIT_LIMITS = 限定范围；PREPARED = 已交付但未有执行结果；FAIL = 该次运行失败；OPEN / NOT_TESTED = 未签核；N/A = 有依据的不适用。旧失败报告不可覆盖。跨对话部分细节仅恢复到阶段级，缺失证据留待核对，不能推定 PASS。

## 2026-12-01 存储规范与资产恢复阶段性对账（非日终签核）

- 现行 CJ-STD-001 v1.5：owner 确认 E 盘 + GitHub，停止强制 F 盘日备份，保留历史备份；四项日终检查。原 11-30 五项记录及未完成事实保留，不追溯标 PASS。
- 已同步 main；本地排除 16 条依赖/缓存规则，用户报告 147294→2920、stderr 0。规则仅本地生效；共享 .gitignore 尚未更新。237 个优先候选预审及 SHA256 完成，191 个不同内容；5 个已审阅并上传，232 个优先候选和 2683 个其他原始候选尚待分类/审核；新生成的审核报告不计入上述原始数量。
- Batch01: [独立 checkpoint](https://github.com/ccczzzh/CoupleJudge/tree/checkpoint/2026-12-01-assets-batch01)，commit 2edc97f2e67f81e860badcdb8ac08a7777a40086；GitHub 对比确认仅新增五个历史 Python 文件。首次远程归档恢复 0/5 FAIL；R2 用户报告原始 blob 5/5、仅换行差异 5/5、二进制恢复 SHA256 5/5 PASS_SCOPED。保留失败证据，不重写 checkpoint。
- Lessons Learned v3.3：CJ-LL-022/023/024 RESOLVED_SCOPED；Baseline Registry v1.13（98 records）登记成功与失败恢复清单。E 盘本地证据未由远程助手独立读取。
- 当前资产保护：首批 checkpoint 和恢复限定通过，整体仍 INCOMPLETE；未上传资产仅本地保留，无独立磁盘保障。日终交接尚未签核。业务开发、数据库、Docker 及 V1_NO_GO 等原门禁不变。后续 A-R3-P2 仍为离线准备，涉及旧 F 盘路径的方案须按新规范单独复核，不视为已授权执行。

### Batch02 阶段性追加（2026-12-01）

- 20 个不同 SHA256 候选完成批次筛选；18 个源码获历史存档审批，2 个暂缓（DEVICE_PREP_R3_DIAG 内部地址待脱敏；collect_couplejudge_reusable_assets_v1_1 嵌入内容待审核）。原件保留 E 盘。
- [Batch02 独立 checkpoint](https://github.com/ccczzzh/CoupleJudge/tree/checkpoint/2026-12-01-assets-batch02)：4d2117ff9b9f8d76ad1ea25a7c61a66e5df16251。GitHub 独立核对 branch head 与18个新增路径；owner 报告原始字节与独立远程二进制恢复 SHA256 均 18/18 PASS_SCOPED。CJ-LL-024 防护复用，无新报错。
- 累计两个独立 checkpoint 分支，23/237 原始优先候选上传并恢复通过（非累计分支）；2 个暂缓，212 个尚未进入审核批次，2683 个其他原始候选待分类。不得把重复文件、未审核项或数据库视为已备份。
- Baseline Registry v1.14（102 records），Lessons Learned v3.3 不变。后续 Batch03 须排除前两批已处理路径及相同 SHA256（含暂缓内容），复核最新 main 和清单后再选。整体资产保护与日终交接仍 INCOMPLETE，原业务门禁不变。

### Batch03 阶段性追加（2026-12-01）

- 40 个不同 SHA256 候选进入审核，38 个历史源码获存档审批并上传，2 个暂缓（b4_unified_u7c_r1_20261127_120540_45eccb3e.py、b4_unified_u7c_r2_20261127_120926_722ddb7d.py；内部路径及数据库连接传递逻辑需复核）。原始文件保留 E 盘。
- [Batch03 独立 checkpoint](https://github.com/ccczzzh/CoupleJudge/tree/checkpoint/2026-12-01-assets-batch03)：40d05c1a7d6daa0c3de2cde57810676e0262c745。GitHub 独立核实分支 head 和38个新增路径；owner 报告独立远程二进制恢复 SHA256 38/38 PASS_SCOPED，未执行历史脚本、未修改数据库、未访问 F 盘。CJ-LL-024 防护复用，本地运行无新报错。
- 累计三条非累计独立 checkpoint 分支，61/237 原始优先候选上传及恢复通过；4 个暂缓，172 个尚未进入审核批次（含可能重复内容），2683 个其他原始候选待分类。局部源码保护并非数据库或完整项目恢复。
- Baseline Registry v1.15（107 records），Lessons Learned v3.3 不变。Batch04 应读取前3批清单并排除已处理路径与相同 SHA256，先核算剩余无警告候选，再安排有警告资产的本地脱敏审核。日终交接仍 INCOMPLETE；业务门禁及 A-R3-P2 离线准备限制不变。

### Batch04 阶段性追加（2026-12-01）

- 237 项原始优先资产完成分类对账：此前批次65项、此前内容重复8项、Batch04候选36项、需安全审核128项。Batch04 中28个历史源码/文档/审核证据获存档审批，8个环境及恢复证据 JSON 暂缓。原件均保留 E 盘。
- [Batch04 独立 checkpoint](https://github.com/ccczzzh/CoupleJudge/tree/checkpoint/2026-12-01-assets-batch04)：a79b4c5dd5f70ec34cd0e7e807e12c623350374c。GitHub 独立核实分支 head 与28个新增路径；owner 报告原始字节和独立远程二进制恢复 SHA256 28/28 PASS_SCOPED；未执行历史脚本、修改数据库或访问 F 盘。CJ-LL-024 防护连续三批通过，无本地新报错。
- 当前四个非累计独立 checkpoint 分支：89/237 个原始优先资产上传及实际恢复；12个已审核暂缓、8个重复路径未验证恢复映射、128个带安全警告文件待审核。另2683个其他原始候选待分类。按此前预审191份不同内容计，89/191已保护；重复路径和全项目恢复不得推定通过。
- Baseline Registry v1.16（113 records），Lessons Learned v3.3 不变。下一步 Batch05：复核对账表及原始清单，按 SHA256 分组并进行本地敏感值检查，只输出无敏感值的分类摘要，真实凭证、原始个人数据、未审核归档及数据库证据不得直接上传；重复映射须独立验证。日终交接仍 INCOMPLETE；业务门禁及 A-R3-P2 离线准备限制不变。

### Batch05 阶段性追加（2026-12-01）

- Owner 实测：合成扫描器测试5/5 PASS、四个远端 checkpoint 分支 head 4/4 PASS、原始237个本地优先资产 SHA256 237/237 PASS；191份不同内容中89份已上传并实际恢复。未上传新资产，未执行历史脚本、修改数据库或访问 F 盘，无新报错。
- 128个带关键词警告的路径对应90份不同内容：SOURCE_REVIEW 20、ENVIRONMENT_REVIEW 39、SENSITIVE_VALUE_REVIEW 23、DATA_REVIEW 4、ARCHIVE_HOLD 3、LARGE_FILE_HOLD 1。规则扫描仅作分类，不等同敏感信息已排除或批准上传；详细队列保留 E 盘。
- 46个重复路径中6个有已保护内容的远程映射候选、40个仍 LOCAL_ONLY_PENDING；路径恢复尚未执行，不能计入实际恢复。12个此前暂缓的不同内容继续保留。
- Baseline Registry v1.17（116 records）记录安全队列、重复映射及安全摘要的 owner-reported SHA256，Lessons Learned v3.3 不变。下一步先对20个 SOURCE_REVIEW 内容进行本地确认，明确同意分享后再作逐文件内容审核；可并行验证6个重复路径的隔离恢复。不得传输真实秘密、私人数据、未审核归档。另2683个其他原始候选待分类，日终交接仍 INCOMPLETE；原业务门禁与 A-R3-P2 离线准备限制不变。

### Batch06 阶段性追加（2026-12-01）

- Owner 实测：20个 SOURCE_REVIEW 候选原始 SHA256 20/20 PASS，审核 ZIP 字节验证 PASS。仅准备本地审核包，尚未批准分享或上传 GitHub。
- 使用两份独立远端仓库的原始 Git blob，6个重复路径实际隔离恢复 SHA256 6/6 PASS_SCOPED；未重复上传源码。累计89份不同内容、95/237个原始路径实际验证可恢复；46个重复路径中剩余40个尚待恢复。已验证6项的恢复映射仍只在 E 盘，须审核后远端保存映射，未形成独立远程映射保护。
- Baseline Registry v1.18（119 records）登记审核包、清单、重复恢复证据的 owner-reported SHA256；Lessons Learned v3.3 不变，无本地新报错。未执行历史脚本、修改原始文件或数据库、删除文件或访问 F 盘。
- 下一步：本地确认20个源码候选无真实秘密或私人数据后分享可审核内容，逐文件审核再决定 checkpoint；6项恢复映射单独审核，仅允许非敏感路径、SHA256、branch/commit等恢复必需字段远端保存。其余70份安全候选及12份此前暂缓内容仍待处理，另2683个其他原始候选待分类。日终交接 INCOMPLETE；原业务门禁与 A-R3-P2 离线准备限制不变。

### Batch06 审核及远端映射补充（2026-12-01）

- 本次实际读取 owner 上传的 BATCH06_REVIEW.zip 及 DUPLICATE_RESTORE_VERIFICATION.csv，核对两附件与内嵌清单 SHA256；20/20 文件大小、SHA256、Python AST 解析通过。静态检查及上下文审核发现 B05-015、019、038、048 包含历史业务请求关联哈希，四项暂缓原样上传；其余16项批准私有仓库历史源码存档，不授权执行。静态审核有漏报可能，原始文件保留。
- 六条非敏感重复路径映射已保存 [远端恢复索引](docs/recovery/DUPLICATE_RECOVERY_MAP_2026-12-01_BATCH06.json)，GitHub 回读内容一致，canonical 分支 Batch02/03 的 head 已独立核实。实际恢复结果仍来自 owner 本地实测。89份不同内容、95/237个原始路径；16项新增源码 checkpoint 和独立恢复尚待执行。
- Baseline Registry v1.19（120 records），Lessons Learned v3.3 不变。下一步同步 main 后按已审核清单和原始字节进行16项隔离 checkpoint 与恢复；不得上传其余4项、原始 ZIP 或真实敏感数据。整体日终交接及业务门禁仍 INCOMPLETE/V1_NO_GO。

### Batch06 源码存档最终验收（2026-12-01）

- Owner 实测：main 同步至 3ad40b9578cbdfa8196a77dba0ae4a09eadd6e52、Baseline Registry v1.19、远端重复路径映射验证均 PASS。16个已审核源码原始字节、独立远程恢复 SHA256 均 16/16 PASS_SCOPED；4个候选保留本地暂缓。
- [Batch06 独立 checkpoint](https://github.com/ccczzzh/CoupleJudge/tree/checkpoint/2026-12-01-assets-batch06)：9c3fe4135a631a6d9953a829f323c6bd40d8f1e9。GitHub 独立核实分支 head 与16个新增路径。CJ-LL-024 防护复用，无本地新报错；未执行历史脚本、修改数据库或访问 F 盘。
- 五个非累计独立 checkpoint 分支累计105/191份不同内容获远端保护，111/237个原始路径实际验证可恢复（含6个已保存远端映射的重复路径）。尚余86份不同内容：16份暂缓、70份尚待进一步安全内容审核（39环境信息、23潜在敏感值、4数据、3归档、1大文件）；另40个重复路径待验证或建立映射，2683个其他原始候选待分类。不得将局部源码恢复等同完整项目或数据库恢复。
- Baseline Registry v1.20（123 records），Lessons Learned v3.3 不变。下一步 Batch07：优先本地审核39份环境信息候选与4份数据候选，区分公开/测试示例和需脱敏值；禁止直接分享真实秘密、原始用户数据、私有日志及未审核归档。经内容审核方可上传独立 checkpoint。同步最新 main 后继续；日终交接仍 INCOMPLETE，原业务门禁及 A-R3-P2 离线准备限制不变。

### Batch07 阶段性追加（2026-12-01）

- Owner 实测：43份环境及数据候选 SHA256 43/43 PASS，合成分类测试6/6 PASS；分类为25 ENVIRONMENT_HOLD、11 SENSITIVE_VALUE_HOLD、4 SOURCE_MANUAL_REVIEW、3 DATA_MANUAL_REVIEW。四份源码本地审核包字节验证 PASS，未批准新增上传。
- Baseline Registry v1.21（127 records）登记本地分类报告、安全摘要、四份源码审核清单及 ZIP 的 owner-reported SHA256。Lessons Learned v3.3 不变，无本地新报错。未输出匹配敏感值、执行历史脚本、修改原始文件或数据库、删除文件或访问 F 盘。
- 远端保护仍为105/191份不同内容、111/237个已验证原始恢复路径；86份不同内容待处置，具体为本轮4份源码及3份数据待人工审核、25份环境信息及11份敏感值暂缓、原有23份潜在敏感值、16份此前暂缓内容、3份归档及1份大文件。另40个重复路径待验证，2683个其他原始候选待分类。
- 下一步：本地确认四份源码及待分享数据不含真实秘密、私人数据或未经许可的环境信息后，再逐项审核；对其他文件优先形成脱敏/本地保留处置结论，不得将脱敏副本等同原始字节恢复。整体日终交接 INCOMPLETE，原业务门禁和 A-R3-P2 离线准备限制不变。

### Batch07 源码存档最终验收（2026-12-01）

- Owner 实测：main 同步至 2b5405e9401b484d5c0f20d4080e4fd152ea1c08，Baseline Registry v1.21。三份已审核历史合成数据库测试源码原始字节和独立远端恢复 SHA256 均 3/3 PASS_SCOPED；第四份 b4_3c2b_cli_r1.py 暂缓，涉及运行期数据库连接串传递。未执行脚本或改变数据库，不访问 F 盘。
- [Batch07 独立 checkpoint](https://github.com/ccczzzh/CoupleJudge/tree/checkpoint/2026-12-01-assets-batch07)：c0dadd631e0740e3179876c597bc4dd1bdee0d76。GitHub 独立核实分支 head 与三个新增路径。六个非累计 checkpoint 分支累计108/191份不同内容、114/237个原始路径实际验证可恢复（含6个已远端保存映射的重复路径）。
- 文档更新首次工具调用内部错误，CJ-LL-025 已先登记至 main（v3.4），确认原登记库未修改后限定重试并回读验证通过（v1.22，130 records）；Lessons Learned v3.5 RESOLVED_SCOPED，底层工具故障原因未确认。源码 checkpoint 及 owner 实测恢复不受影响。
- 剩余83份不同内容：25环境信息、34潜在敏感值、17此前及本轮暂缓、3数据、4归档/大文件；另40个重复路径待验证，2683个其他原始候选待分类。下一步 Batch08 集中处置：原样存档候选须内容审核、脱敏副本须单独记录原件及副本指纹、明确 LOCAL_ONLY 的资产保留原因及 E 盘物理故障风险。不得将脱敏副本计为原始字节保护。整体日终交接仍 INCOMPLETE；V1_NO_GO、原业务门禁及 A-R3-P2 离线准备限制不变。

### Batch08 阶段性追加（2026-12-01）

- Owner 实测：237/237原始优先资产本地 SHA256、六个远端 checkpoint head 6/6、剩余83份内容对账83/83均 PASS。191份不同内容中108份原始字节已远端保护；83份待处置分为25环境、34潜在敏感值、17此前暂缓、3数据、4归档或大文件。处置建议不等于批准上传或最终放弃远程保护。
- 重复路径实际独立远程恢复13/13 PASS_SCOPED（6项复测、7项新增）；累计121/237个原始路径实际验证可恢复，剩余33个重复路径待处理。此前6条映射已远端保存，本轮新增7条须审核实际映射清单后保存；不将本地报告指纹等同远端映射副本。
- Baseline Registry v1.23（133 records）登记处置台账、重复路径恢复证据及安全摘要的 owner-reported SHA256。Lessons Learned v3.5 不变，无本地新报错。未上传新源码、修改原始文件或数据库、执行历史脚本、删除文件或访问 F 盘。
- 下一步优先完成13条映射对账与新增7条远端索引，再对其他原始2683个候选集中进行只读分类；当前清单可能含今日新增证据，须与历史库存范围区分，不能强行匹配旧数量。83份待处置内容仍需最终决策，不能自动标记为已保护或最终 LOCAL_ONLY。日终交接 INCOMPLETE；V1_NO_GO、原业务门禁及 A-R3-P2 离线准备限制不变。

### Batch08 远端映射闭环（2026-12-01）

- 已读取 owner 上传的 Batch08 DUPLICATE_RESTORE_VERIFICATION.csv，SHA256 与登记库一致，13条记录均 PASS_SCOPED；旧6条映射一致，新7条均指向 Batch06 已存档源码。GitHub 独立核实 Batch02/03/06 三分支 head 及13个源文件路径；实际二进制恢复仍以 owner 本地实测为据。
- [Batch08 累计远端恢复索引](docs/recovery/DUPLICATE_RECOVERY_MAP_2026-12-01_BATCH08.json) 已保存并回读验证，含全部13条映射；历史 Batch06 六条索引保留，不重复上传源码。累计108/191份原始内容、121/237个原始路径实际验证可恢复，另33个重复路径尚待处理。
- Baseline Registry v1.24（134 records），Lessons Learned v3.5 不变。同步最新 main 后进入其他历史2683个候选资产的集中只读分类，区分历史候选与今日新增证据。83份优先内容最终处置仍待决定；整体日终交接 INCOMPLETE，V1_NO_GO、原业务门禁及 A-R3-P2 离线准备限制不变。

### Batch09 R2 集中盘点验收（2026-12-01）

- R1 因非普通文件断言失败，CJ-LL-026 已即时登记；D1 实测两个带 .git 标记的目录；R2 实际修复复测 PASS_SCOPED，D1 指纹及目录身份2/2通过，目录仅元数据暂缓，不递归读取。Lessons Learned v3.8 RESOLVED_SCOPED，保留原失败和诊断证据。
- Owner 实测2962个未追踪条目（2960普通文件、2目录），237优先路径全部在列；其他2725条目含41个已登记审核证据、2684个其他当前条目，历史2683路径集合未重建。2638路径已哈希、87条目仅元数据；862份不同已哈希内容、312个重复组、1776个额外重复路径。
- 其他条目中1898个匹配 main 原始 blob、52个匹配已有 checkpoint，共1950个内容匹配候选（71.56%）；尚未完成独立远程路径恢复或新映射审核，不与1776重复路径相加。其余775条目：439文档证据、148源码、56构建源码、45其他、43日志、41审核证据、2目录、1归档。分类不等于内容审核、可重建性验证或上传批准。
- Baseline Registry v1.25（138 records）登记 D1 及 R2 三份报告的 owner-reported SHA256。未执行历史源码、修改原始文件或数据库、删除文件、访问 F 盘或新增资产上传。优先范围仍108/191不同内容、121/237路径已验证恢复；83份优先内容与33个重复路径待处置。
- 下一步：先本地核验1950个匹配候选是否适合建立非敏感恢复映射，基于固定 commit 独立远程 fetch 及原始 blob 做批量隔离恢复（不执行文件）；按唯一内容对其余资产集中审核。日终交接 INCOMPLETE；V1_NO_GO、原业务门禁及 A-R3-P2 离线准备限制不变。

### Batch10 批量恢复验收（2026-12-01）

- Owner 实测：1950/1950原始文件及隔离恢复 SHA256 全部通过，独立获取6个远程源修订；1898个 main 路径、52个 checkpoint 路径恢复 PASS_SCOPED，341个不同内容、20920487字节。原始文件未覆盖，未执行脚本、修改数据库、遍历嵌套仓库、删除文件或访问 F 盘。无新增源码上传及本地新报错。
- 冻结 Batch09 的2962条目为统计基准，累计2071个原始路径实际验证可恢复（69.92%，含此前121个），剩余891条目。新增1950条路径映射仍仅本地存放，1934条需人工映射审核、16条涉及敏感名称需单独审核；不得将指纹登记或已有 blob 可取回等同映射远端持久保存。
- Baseline Registry v1.26（140 records）登记恢复清单及安全摘要 owner-reported SHA256；Lessons Learned v3.8 不变。下一步仅生成经本地保密审查的非敏感映射子集，保持16条敏感名称及其他疑似私人路径本地；逐项确认后再保存远端索引。剩余891条目集中按内容去重处置，不计今日新增证据为冻结库存；完整项目和数据库恢复未验收。
- 日终交接仍 INCOMPLETE；V1_NO_GO、原业务门禁及 A-R3-P2 离线准备限制不变。

### Batch10 映射审核（2026-12-01）

- Owner 实测分离1934条普通映射及16条敏感名称暂缓记录；已实际读取上传的普通映射 CSV 并核实 SHA256、1934条结构/状态/指纹一致性、路径唯一性及339个不同远程源文件。1882个 main 路径和52个 checkpoint 路径；独立核实固定 main 源修订为当前 main 祖先、5个相关 checkpoint 分支 head 一致、仓库为 private。
- 普通映射元数据路径审核未发现额外需排除的私人字段；批准仅限精确指纹固定的1934条映射元数据，提交前须本地复核与完整恢复清单的精确子集关系及339个原始远程 blob 的大小和 SHA256。不得上传源码、原始证据、敏感清单或运行脚本。16条敏感名称记录继续本地暂缓，未查看其内容。
- Baseline Registry v1.27（142 records）登记两份映射清单指纹，普通清单附件独立核实，敏感清单仅 owner-reported。远端映射尚未提交，完成后需独立获取并回读精确字节。累计2071/2962路径实际恢复结果不变；剩余891条目待处置。Lessons Learned v3.8 无新报错，日终交接 INCOMPLETE，业务门禁不变。

### Batch10 远端索引闭环（2026-12-01）

- Owner 实测1934/1934批准映射子集、339/339远端原始 blob、隔离暂存范围、远端发布及独立二进制回读均 PASS_SCOPED。提交829ec28c34b111ea6ca5ef267d9c228dfc4e5828仅新增 [Batch10 恢复索引](docs/recovery/RECOVERY_MAP_2026-12-01_BATCH10.csv)。GitHub 独立核实该提交、唯一新增路径及 blob 4965e3f42bde21e5c2665c88ae807cad86199024；原始 SHA256 回读为 owner 实测。
- 冻结2962条目中2071条实际验证恢复（69.92%），其中2055条具远端源路径或已保存映射（69.38%），16条敏感名称映射仅本地保留；无新增源码上传。剩余891条目待处置（116个优先路径及775个其他条目），不计入新增审核证据。
- Baseline Registry v1.28（143 records），Lessons Learned v3.8 无新报错。下一步 Batch11 以冻结清单与 Batch10 恢复清单对账，按唯一内容集中归类和匹配已有远端指纹；敏感、日志、归档、嵌套仓库保持本地暂缓，不递归读取目录，不自动删除或批准上传。日终交接 INCOMPLETE；V1_NO_GO、原业务门禁及 A-R3-P2 离线准备限制不变。

### Batch11 剩余资产对账验收（2026-12-01）

- Owner 实测冻结2962条目及剩余891条目全部对账 PASS_SCOPED；116优先路径、775其他条目；804个哈希路径重新核验通过，593份不同内容、211个额外重复路径，87个仅元数据条目。六个 checkpoint head 复核通过，未新增上传、恢复、文件删除、历史源码执行、数据库修改、嵌套仓库遍历或 F 盘访问。
- 按内容归类（不同内容/路径）：既有远端匹配但限制审核2/2、本地暂缓81/125、其他内容30/45、文档证据403/439、源码77/193；另87元数据条目不计入593份内容。分类不等于最终处置批准或可重建性证明。
- Baseline Registry v1.29（147 records）登记四份 owner-reported SHA256，Lessons Learned v3.8 不变。累计2071/2962实际恢复、2055远端索引、16本地敏感映射不变。剩余891条目未获得最终处置批准。
- 下一步优先对77份源码集中执行本地安全预筛及原件指纹核对，再审核合格候选的实际内容；其余403份文档证据及其他暂缓项继续保留。两条已有远端匹配仍受限制，不自动上传映射或计为新增恢复。日终交接 INCOMPLETE，允许记录未完成项后正常结束当日工作；V1_NO_GO、业务门禁、A-R3-P2 离线准备限制不变。

### Batch12 源码预筛（2026-12-01）

- Owner 实测77/77不同源码、193/193原始路径 SHA256 核验通过；40份通过关键词预筛进入实际内容审核，37份安全暂缓。审核 ZIP 完整性及候选字节核验通过，暂不批准任何源码上传。未修改原件、执行历史脚本、删除文件、修改数据库或访问 F 盘；无新报错。
- Baseline Registry v1.30（150 records）登记源码审核台账、候选清单及 ZIP 的 owner-reported SHA256；Lessons Learned v3.8 不变。40份候选须在 owner 本地确认适合分享后进行实际内容审核，再决定 checkpoint 范围；37份保留本地，关键词命中不等于已发现敏感值。
- 冻结库存2962条目、2071条实际恢复、2055条远端索引、16条本地敏感映射、891条剩余处置数量均不变。403份文档证据及其他暂缓项继续保留。日终交接 INCOMPLETE，可记录未完成项后正常结束工作；V1_NO_GO、业务门禁及 A-R3-P2 离线准备限制不变。

### Batch12 源码内容审核（2026-12-01）

- 已读取 owner 上传的 Batch12 ZIP，SHA256 299bd420a904700bd0da762fba8e62aed2c1e47075449d7e5a28c85f5f340a82，内含清单指纹与登记一致、40/40候选原始字节核验通过。静态审核源码文本、可疑字面量、环境配置及 Python AST；未执行源码、未进行完整业务安全或构建验收。
- 限定批准38份历史源码/构建证据原样存档，共对应113个冻结库存路径；排除 B12-016、B12-038（临时环境测试 bundle 含固定 loopback 地址，非已确认敏感凭据；保守暂缓）。此前37份预筛暂缓不变。批准仅针对固定 ZIP/manifest 中的38份代表文件，禁止上传 ZIP、其他原始内容或未审查重复路径索引。
- 下一步：核对本地清单与固定审核包、38份代表文件及113个成员的 SHA256；独立 checkpoint/2026-12-01-assets-batch12 仅添加38份代表文件，精确暂存范围，远端独立 fetch/raw blob 隔离恢复113条路径并复核；其余75条重复路径映射先本地保留待审核。不可据此运行历史测试或合并 main。现有2071实际恢复、2055远端索引及891待处置数量在实测前不变。
- Baseline Registry v1.30（150 records）已包含审核包指纹，Lessons Learned v3.8 不变；日终交接 INCOMPLETE，业务门禁及 A-R3-P2 离线准备限制不变。

### Batch12 源码存档验收（2026-12-01）

- Owner 实测38/38批准源码原始字节、113/113原始路径、隔离暂存、独立 fetch、38/38远端源码及113/113实际隔离恢复全部 PASS_SCOPED。GitHub 独立核实 [Batch12 checkpoint](https://github.com/ccczzzh/CoupleJudge/tree/checkpoint/2026-12-01-assets-batch12) head 435195a06beef949f7eeb180fc474d1bf504c182，相对批准 main 仅新增38个文件。保留此前六个非累计 checkpoint 分支。
- Baseline Registry v1.31（153 records）登记 branch、commit 和 owner-reported 恢复清单 SHA256；Lessons Learned v3.8 不变。未上传审核 ZIP 或暂缓源码、修改 main 源码或原件、执行历史脚本、删除文件、修改数据库或访问 F 盘。实际恢复结果依据 owner 本地实测。
- 冻结2962条目中累计2184路径实际验证恢复（73.73%），2093路径具远端索引或直接源路径（70.66%）；75条本轮重复路径映射待审核，16条此前敏感名称映射继续本地暂缓，778条目待处置。下一步审核75条映射的实际内容再决定远端保存；403份文档证据仍待审核，其他暂缓项保留，不自动批准上传或删除。
- 日终交接仍 INCOMPLETE，可明确记录未完成事项后正常结束工作；V1_NO_GO、业务门禁、A-R3-P2 离线准备限制不变。

### Batch12 远端索引闭环及阶段性交接（2026-12-01）

- 已实际读取上传的113条恢复 CSV，SHA256 与登记库一致；38条直接路径及75条重复映射的大小/指纹/源修订一致，75条映射指向19个远端源文件。GitHub 独立核实 Batch12 checkpoint head 及38个新增路径；未发现额外需要排除的私人路径字段。生成 [Batch12 远端索引](docs/recovery/DUPLICATE_RECOVERY_MAP_2026-12-01_BATCH12.json)，发布前 Git blob 与独立从附件生成的索引完全一致，发布后精确回读75条记录通过。
- Baseline Registry v1.32（154 records），Lessons Learned v3.8 不变。冻结2962条目中2184路径实际恢复验证（73.73%）、2168远端索引或直接源路径（73.19%）；16条早期敏感映射仅本地，778条目待处置。七个独立 checkpoint 共146代表文件，不能仅保留最后一分支。无新增业务代码合并、数据库操作或 F 盘访问。
- [2026-12-01 Daily Handover](docs/BTWN_V1_0_Daily_Handover_2026-12-01_EOD.md) 已提交并精确回读。四项日终记录：TODO/LL/registry、交接文档限定 PASS；源码整体审核与资产/数据库恢复 PENDING，DAILY_CLOSEOUT=INCOMPLETE。当前记录为阶段性交接，owner 是否结束当日工作未确认；若继续需追加记录。最终本地同步待 owner 实测。下一次先核验基线与待保护资产，优先403份文档证据；原业务门禁及 A-R3-P2 离线准备限制不变，未授权 Docker 或数据库操作。

### Batch13 剩余资产集中预审（2026-12-01）

- Owner 明确要求继续完成四项日终验收中的两项 PENDING，不以阶段性交接结束工作。Owner 实测778/778剩余冻结条目对账、691/691 SHA256 复核、7/7 checkpoint head、审核 ZIP 完整性通过；555份不同内容中226份/259路径进入实际内容审核，329份/432路径本地暂缓，87条目仅元数据登记（含2个不遍历的嵌套仓库）。未新增报错、上传、恢复、删除、执行历史脚本、修改原件/数据库或访问 F 盘。
- 新发现12个冻结库存之后新增条目（截至 Batch13 报告生成前），须单独核对；不得推定全部为审核报告或遗漏后续新增内容。Baseline Registry v1.33（160 records）登记六份 owner-reported SHA256，其中 metadata hold 与 Batch11 指纹相同；Lessons Learned v3.8 不变。
- 下一步：owner 本地确认226份候选无私人信息后提供审核包作实际内容审核；仅批准内容可进入独立 checkpoint、原始字节复核、实际隔离恢复和映射保存。432条暂缓路径与87条仅元数据条目需明确排除/保留理由及本地验收，另16条既有敏感映射仍本地。12条新增项与后续报告集中对账。不得把预筛结果视为最终批准或内容恢复证明。
- 当前冻结2962条目中2184条实际恢复、2168条远端索引、778条待处置，均未改变。日终仍 INCOMPLETE；前一阶段性交接保留，最终验收后另作补充；数据库保护和独立恢复须单独遵守已有授权及风险门禁，V1_NO_GO 和 A-R3-P2 未授权执行状态不变。

### Batch13 内容审核及 Batch14 批准范围（2026-12-01）

- 实际读取上传的 Batch13 ZIP 与 POST_INVENTORY_ADDITIONS.csv，两个附件及嵌入 manifest SHA256 与 v1.33 一致；226/226候选原始大小、SHA256、UTF-8文本检查通过，175 JSON/49 TXT/2 MD，共259条冻结路径。按结构、字段与内容检查，保守批准53份（79路径）历史文档、源码指纹表、依赖说明及无原始私密值的测试摘要。批准 ID：B13-002,027,032,053,056,082,084,089,104,107,120,126,136,166,167,180,182,184,209,212,213,222,226,235,253,258,277,295,299,305,316,321,327,338,347,352,367,377,383,389,404,410,418,437,452,473,487,497,502,515,541,543,553。仅允许原样历史存档，不升级为当前测试或工具验收。
- 其余173份/180路径保守暂缓原样远程存档，主要涉及运行环境/绝对路径、容器身份/网络、设备/业务关联、配置指纹或尚未充分审核的复杂台账；不是认定173份均含真实秘密。原329份/432路径预筛暂缓不变。Batch14 只允许固定审核包和 manifest 中53份代表文件，另26条重复路径在实际恢复后审核映射。不得上传 ZIP、执行历史脚本、修改数据库或合并 main 源码。
- 新增12个条目均为 Batch09–12 已登记本地审核证据，逐一匹配登记库 object；其本地字节仍须通过 SHA256 实测。其中16条敏感映射清单及原始台账、审核 ZIP 不直接上传。Batch14 同时验证12份证据；后续生成报告须纳入最终本地登记。
- 若53份/79条实际远端恢复成功，累计2263/2962，远端直接/索引2221（另26重复映射待审核）；最终剩余699冻结条目需明确本地保留/排除及内容完整性，16既有本地敏感映射仍保留。数据库及两个嵌套仓库风险另行验收，不将文件恢复认定为完整项目恢复。Baseline Registry v1.33（160 records）、LL v3.8 不变，日终两项仍 PENDING，V1_NO_GO 与 A-R3-P2 未授权执行状态不变。

### Batch14 集中存档及恢复验收（2026-12-01）

- Owner 实测53/53批准文件、12/12新增登记证据、79/79原始路径、53/53隔离暂存、独立 fetch、53/53远端原始字节及79/79实际隔离恢复均 PASS_SCOPED。GitHub 独立核实 [Batch14 checkpoint](https://github.com/ccczzzh/CoupleJudge/tree/checkpoint/2026-12-01-assets-batch14) head 5efeb14f52781f25005e8381908ec64f00462a8a，相对批准 main 仅新增53个文件。八个独立非累计分支共199份代表文件；均须保留。
- Baseline Registry v1.34（164 records）登记 branch、commit 及两份 owner-reported 验证清单 SHA256；Lessons Learned v3.8 不变，无新报错。未上传暂缓文件或审核 ZIP、修改原件、执行历史脚本、删除文件、修改数据库或访问 F 盘。
- 冻结2962条目中累计2263条实际恢复（76.40%），2221条具远端直接路径/索引（74.98%），26条本轮重复恢复映射待实际内容审核，16条此前敏感映射本地保留，699条待最终处置（612个已哈希文件、87个仅元数据条目）。12个冻结后新增证据已通过本地 SHA256，后续新增证据仍须对账。
- 下一步审核 Batch14 恢复 CSV 的26条映射，然后对剩余699条集中进行本地保留及排除验收，明确理由、内容完整性、独立恢复限制；两个嵌套仓库不未经审批遍历。两项日终检查仍 PENDING；数据库独立恢复及完整项目恢复未验收，不改变 V1_NO_GO 或 A-R3-P2 执行限制。

### Batch14 远端索引闭环（2026-12-01）

- 已实际读取 owner 上传的恢复 CSV 及新增证据验证 CSV，两个附件 SHA256 与登记库一致。79条恢复记录含53直接路径、26重复路径；重复映射对应15远端源文件，指纹/大小/固定修订一致，路径无新增需排除私人字段。另12条新增证据验证记录与登记库对应，原始本地文件核验仍为 owner 实测。
- 已发布 [Batch14 恢复索引](docs/recovery/DUPLICATE_RECOVERY_MAP_2026-12-01_BATCH14.json)，发布前独立生成 Git blob 一致、发布后26条精确回读通过。Baseline Registry v1.35（165 records），Lessons Learned v3.8 不变。累计2263实际恢复（76.40%）、2247远端索引或直接路径（75.86%）、16本地敏感映射、699剩余冻结条目。
- Batch15 下一步集中处理612个已哈希本地保留文件及85个仅元数据普通文件，生成本地保留及排除登记、实际 E 盘快照及隔离字节恢复证据；两个嵌套目录保持单独待核查，不擅自遍历。核对冻结后新增审核证据及16条敏感映射清单。快照和私密台账仅 E 盘，不上传 GitHub；本地同盘恢复不构成独立磁盘灾难保护。未审核内容的保守排除不等于完整内容审核。
- 日终第3/4项仍 PENDING，数据库一致性及独立恢复须单独核对前置门禁，不自动操作 Docker；V1_NO_GO、A-R3-P2 未授权执行不变。先前阶段性交接保留。

### Batch15 本地保留资产恢复验收（2026-12-01）

- Owner 实测8/8 checkpoint heads、4/4恢复索引、699/699剩余冻结条目对账；612/612既有 SHA256 复核、85/85普通文件新增 SHA256、697/697冻结普通文件本地快照与隔离字节恢复通过；18份已登记新增审核证据纳入快照，16条敏感映射台账保留本地，未登记新增项0。共715/715文件快照及恢复，131620400 bytes。无新报错、上传、删除、原件修改、历史脚本执行、F盘访问或数据库恢复。
- Baseline Registry v1.36（169 records）登记四份 owner-reported SHA256；LL v3.8 不变。冻结2962条目中2263条远端实际恢复（2247有远端直接路径/索引，16条敏感映射仅本地），697条普通文件 E 盘同盘实际恢复，两类合计2960/2960普通文件、2960/2962冻结条目；两个带 Git 标记的嵌套目录仅登记存在，内容尚未核查。E盘同盘快照不提供独立物理磁盘灾难保障，不等同 ACL、完整项目或数据库恢复。
- 下一步 Batch16 仅限本地对两个嵌套目录进行只读结构/容量/路径安全诊断，识别独立 Git 元数据或外部指针、依赖/数据库类文件及复制边界；不运行嵌套仓库代码、不上传、不访问其他盘、不跟随链接、不调用 Docker。根据实测结果决定单独本地快照/恢复范围。完整嵌套内容与数据库尚未验收，第3/4项维持 PENDING，日终 INCOMPLETE；业务 V1_NO_GO 与 A-R3-P2 未授权执行门禁不变。

### Batch16 嵌套仓库结构诊断（2026-12-01）

- Owner 实测2/2嵌套目录结构诊断 PASS_SCOPED，均为本地 .git 目录，分别465/637个普通文件、199/337个目录、6694837/7413659 bytes；合计1102文件、536目录、14108496 bytes。报告范围内无重解析点、数据库类文件、外部 Git 引用标记及其他阻断项；E盘容量足够两份副本。无新报错、嵌套 Git 命令、外部引用跟随、上传、原件修改、数据库操作或 F 盘访问。
- Baseline Registry v1.37（172 records）登记三份 owner-reported SHA256，LL v3.8 不变。Batch17 允许仅对固定清单两个目录进行 E 盘本地逐文件原始字节快照及独立目录恢复，保留 .git 和空目录；复核精确树结构、文件大小、SHA256、重解析点与外部引用边界。禁止执行嵌套 Git/项目代码、上传私密内容或复制活跃数据库。不宣称 Git 对象语义、外部依赖、ACL 或跨物理盘灾难恢复通过。
- 冻结普通文件2960/2960恢复通过，两个目录内容恢复尚未实测；日终3/4项待最终处置和验收。数据库恢复另按原门禁；V1_NO_GO、A-R3-P2 执行未授权保持不变。

### Batch17 嵌套仓库字节恢复（2026-12-01）

- Owner 实测2/2嵌套目录完整字节快照及隔离恢复，1102/1102文件、536/536目录、14108496 bytes、Git元数据字节一致 PASS_SCOPED。未执行嵌套 Git、跟随外部引用、上传、修改原件、删除、访问 F 盘或修改数据库；Git语义、ACL、运行功能与独立物理磁盘灾难恢复未验收。LL v3.8 无新报错；Baseline Registry v1.38（176 records）登记四份 owner-reported SHA256。
- 冻结库存2962/2962条目已实现指定范围实际字节恢复（2263远端源恢复、697同E盘普通文件、2同E盘嵌套目录）；2247条具远端独立索引/直接路径，16条已实测的敏感路径映射仍本地；18份冻结后登记审核证据另已通过同盘恢复。八个独立非累计 checkpoint 共199代表文件、四个恢复索引保留。100%仅冻结字节恢复覆盖，不代表全部内容允许上传、完整项目、Git对象语义或数据库恢复。
- 下一步 FINAL ASSET GATE：按固定登记指纹核对八分支/四索引、冻结清单及 Batch12/14/15/17覆盖，确认新增项、明确非批准内容作为本地保留排除范围（不声称已全面审查为安全），生成最终日终验收证据。§7.2 数据库一致性备份/隔离恢复是在相关风险操作前的独立门禁，不以文件恢复替代；按11-30交接仅允许本机 Docker 只读资源身份/状态诊断，禁止启动、创建、删除、安装/拉取、源卷内容读写或自动提升运行基线。若执行环境不可用或存在差异则报告，不强行操作。实际数据库恢复尚未执行；原 A-R3-P2 离线准备门禁及 V1_NO_GO 保持。
- 今日资产验收尚待最终排除范围与最终证据签核，历史 INCOMPLETE 交接保留；在最终日终签核前不追溯改为 COMPLETE。现行 E盘+GitHub 规范不要求将敏感资产上传，也不保证本地保留资产抵御 E盘损坏。

### FINAL ASSET GATE R1 失败及 D1 诊断（2026-12-01）

- R1 owner 实测：前四阶段完成，第五 DATABASE_METADATA_GATE 报 RuntimeError: Docker read-only query failed: inspect，Overall STOPPED；未产生最终验收报告。即时登记 CJ-LL-027 于 LL v3.9，并独立回读。原 wrapper 未保留精确调用、退出码及 stderr，原始根因未知。
- D1 owner 实测9/9单项只读查询 exit0；源容器及镜像身份、卷绑定及卷元数据通过，源 exited、活动消费者0。该时点 metadata gate SOURCE_STOPPED_NO_ACTIVE_CONSUMER；未读源卷内容、未修改 Docker/DB、未访问 F。原复合命令未完全同样重跑；CJ-LL-027 NOT_REPRODUCED（原因未明），LL v3.10；Registry v1.39（177 records）登记 D1 报告 owner-reported SHA256。
- 后续 R2 仅独立文件资产最终验收：全面核对既有恢复证据、清单、远端分支/索引、当前未跟踪范围及本地保留排除理由，另引用已登记 D1 观察，不重新执行 Docker。不得将原 R1 失败改成 PASS，不自动接受未审核内容为远程上传候选。R2 实测及最终日终签核待完成。
- 数据库一致性、独立实际恢复及历史运行风险未关闭，任何风险操作前仍适用原恢复门禁；现有数据库只读观察不证明持久卷内容或数据库可用性。A-R3-P2 离线准备及 V1_NO_GO 不变。

### 2026-12-01 最终日终签核（FINAL ASSET GATE R2）

- Owner 实测 R2 PASS_SCOPED：8/8 checkpoint、4/4恢复索引、10/10历史远端恢复清单指纹与行数、2263远端恢复路径证据、697普通文件同盘恢复、2嵌套目录同盘恢复、18新增审核证据、2962/2962冻结条目对账及恢复证据、未知新增项0。2247远端索引/直接路径；16敏感映射仅本地。R2 核对既有证据，不重新执行全部恢复；D1元数据证据通过但无实时Docker复查。未批准及未充分审阅内容明确排除于远端上传，按Batch15/17本地保留，历史源码仅存档。
- GitHub 再次独立核实8分支及4索引一致，199代表文件；LL v3.11 登记R2实际复测，027原inspect原因未知/NOT_REPRODUCED，工作流纠正限定通过；Registry v1.40（178 records）登记最终报告SHA256（owner-reported）。无新增错误、Docker命令、数据库变化、资产上传、删除或F盘访问报告。
- [12-01 FINAL Daily Handover](docs/BTWN_V1_0_Daily_Handover_2026-12-01_FINAL.md) 已创建并精确回读；保留阶段性交接及历史日终状态。四项日终资产验收均PASS（第3批准存档范围、第4冻结资产字节范围）；DAILY_CLOSEOUT=COMPLETE，最终文档本地同步仍待owner实测。不得把日终完成解释为独立物理盘灾难恢复、嵌套Git语义、完整项目运行或数据库恢复通过。
- 下一次只需增量资产验收，不重复整套冻结库存恢复。业务恢复返回 A-R3-P2 离线准备，先按E盘+GitHub政策修订旧A-R3方案F盘安排；Docker资源基线及全部原有门禁须重新核对。数据库一致性备份和独立恢复尚未执行，相关风险操作之前必须完成，不授权原库启动/源卷读写/容器创建删除/安装拉取；V1_NO_GO及其他历史P0风险不变。开发百分比不因资产保护上调。

### 2026-12-01 业务恢复 PRECHECK-01/02（新增，非历史日终改写）

- PRECHECK-01 owner 实测 PASS_SCOPED：main/local/origin/remote `77b2b5963fd98cb7bb138ace3d3b6d7da7561a18` 一致，tracked 0、untracked 2980、标准1.5、LL3.11、registry1.40、FINAL handover 存在。最终日终文档当时已同步；未逐文件重验2980项。
- PRECHECK-02 owner 实测 REVIEW_REQUIRED / NETWORK_IDENTITY_CHANGED，run `20261201_202119_ed218b73`，17容器/5镜像/10网络/1卷，镜像身份一致、网络ID集合不一致，具体差异及源状态未检查；无Docker写入、源卷内容访问、DB写入或F盘访问报告。报告 SHA256 登记见 registry key RESUME_PRECHECK_02_NETWORK_MISMATCH_REPORT。
- CJ-LL-015 追加复发（LL v3.12），Registry v1.41 暂停网络基线执行用途、保留原批准ID供诊断；新ID未获取且未批准，底层原因未知。下一步仅同步本次文档并只读核对网络双清单、ID增减、名称及配置/成员、最终稳定性；任何差异先记录审核，不启动/创建/删除容器、不访问源卷内容、不安装/拉取。A-R3-P2 正常实施暂停，V1_NO_GO，数据库恢复 NOT_TESTED。

- PRECHECK-02-D1 owner实测 DIAGNOSTIC_COMPLETE_REVIEW_REQUIRED，run `20261201_202458_c95fc152`，旧报告SHA及Git同步PASS，双清单10/10、第四代bridge移除1项、第五代候选增加1项、其余九ID不变、default flag true、所有成员0、末次ID稳定。历史配置hash NOT_TESTED，根因UNKNOWN，未授权新基线。LL3.13、registry1.42登记报告及候选ID；现有批准集合仅用于诊断。下一步找回D4-R3-R2原Canonical-Json函数与配置投影（不得运行历史runner），核验历史指纹并只读比较，另行owner审核。数据库恢复未执行，V1_NO_GO。

- PRECHECK-02-D2-PREP owner实测 DISCOVERY_COMPLETE_REVIEW_REQUIRED，run `20261201_202733_6ace122d`，Git及D1报告SHA PASS、9+3历史hash格式通过，2754目录/151 PS1/0候选/0扫描错误/1 reparse跳过。Registry1.43登记报告，LL3.14记录证据缺口；历史D4-R3-R2可能为11-30约22:40直接粘贴的PowerShell代码，尚未取得精确函数正文。下一步找回原Canonical-Json、Json-Hash、Network-View及依赖，静态审核并核对历史算法；不得执行旧runner或使用猜测算法声称历史指纹一致。候选bridge未批准，数据库恢复未测试，V1_NO_GO。

- HISTORICAL_SCRIPT_DISCOVERY owner报告 NOT_FOUND，当前PSReadLine历史0匹配、Error NONE、无Docker/DB/F操作。LL3.15追加015及指令示例误执行028，Registry1.44登记console-only观察（无新报告hash）。建议停止重复搜索，另行owner审核新独立算法、离线fixture、源码固化及只读重建基线方案；不声称旧配置指纹已验证，不批准第五代bridge或运行操作。历史算法如后续找到可补审，V1_NO_GO。

- Owner 2026-12-01批准停止重复搜索历史代码、独立网络核验工具离线开发及验收、CJ-STD-001 v1.6。标准§11源码先保存/完整运行证据/算法溯源/日终四项内追溯核验生效，旧政策保留。新候选 CJ-NET-VALIDATOR V1.0 / CJ-NET-CANON-1：独立Python标准库、合成数据30/30实际PASS两次（隔离Linux Python3.13.5），启动器保存源码hash、参数、stdout/stderr、退出码及报告，源未变化，ZIP完整性通过。LL3.16、registry1.45登记候选源码/包/报告指纹和方法；交付ZIP尚待owner保存至E及本机离线复验、独立checkpoint审核。历史配置hash NOT_TESTED，原bridge和候选状态不变，015/018 OPEN；028本机预防流程待验。下一步只允许本机离线复验，不授权Docker操作/源卷访问/新基线批准/真实备份恢复。后续真实只读采集及完整资源门禁另审；V1_NO_GO。

- D3.3 owner实测main fast-forward至 `f2af5246be526beb72e307c82dcebcd835e07e36`，三份候选Python文件Get-FileHash报PathNotFound；本机复验未执行。CJ-LL-029/LL3.17登记，原ZIP由助手在隔离环境重查16项及registry1.45压缩包SHA256一致，三份路径存在；本机下载/解压实际原因未知。先验证下载ZIP、E盘无覆盖解压、源码3/3 hash，再执行保存的离线启动器。仅离线；新基线、Docker/DB操作未授权。Registry1.45现有固定值不变。

- D3.3 owner实测 PASS_SCOPED_SYNTHETIC，run `20261201_221910_fe929d7d`，main `efc7c96352bd13a96c4415dcff065e9113a0a9fc`，Git同步、三源码SHA256匹配，Python3.13.15、child exit0、30/30 PASS、0失败/错误/跳过、源码未变。LL3.18关闭029限定范围；registry1.46登记两份报告指纹及源码实测记录，owner本地文件未由连接器独立读取。D3.3完成（合成范围），D3.4先准备并离线测试独立只读采集器及完整资源guard，实际Docker采集另审，新算法与旧hash未证明等价；候选bridge未批准，源码checkpoint与隔离恢复仍待审核，015/018 OPEN，数据库恢复未测试，V1_NO_GO。

- D3.4-PREP owner同意继续离线准备。独立CJ Docker Baseline Collector V1.0 replay-only（无live transport）复用原CJ-NET-CANON-1，隔离Linux run `20261201_222333_1c959bae` 实际30/30 PASS、source unchanged、exit0；正向66条模拟响应、严格17合成容器行/5镜像/10网/1卷、源挂载、无其他消费者及两端点稳定性；负向超时、退出码、格式、身份/状态/配置变化、未批准候选等。LL3.19及registry1.47登记10项源码/包/报告/fixture/审计指纹；ZIP 12项通过完整性。下一步将包放E盘、同步管理文档、核对源码hash后仅Windows离线复验，并对固定R1.1报告验证SHA、输出结构（不输出记录值）；真实历史17行适配器、CLI兼容、完整helper安全门禁、实际采集和新基线审批均待完成，禁止直接将合成结果当运行验收。原网络基线继续阻塞，015/018 OPEN；源码checkpoint及恢复待审核，V1_NO_GO。

- D3.4-PREP owner同步main至 `9e6b903d3a125b1b7b26cb6f0ec0fa60c792a283` 后，collector启动器Get-FileHash PathNotFound、Python Errno 2；本机测试未执行，CJ-LL-029复发OPEN（LL3.20），registry1.47不变。原ZIP独立复核12项、archive SHA与registry一致、启动器路径确实存在；本机下载或解压状态未知。先校验下载ZIP、无覆盖放置至E、核对源码及依赖hash，再同步当前记录并离线运行。建议后续审核源码checkpoint交付减少手动解压错误。无新网络基线或Docker/DB授权。

- D3.4-PREP第二次目录Get-ChildItem PathNotFound，LL3.21记录，未运行测试。纠正交付方式：原ZIP四份源码逐项审核并提交独立checkpoint `checkpoint/2026-12-01-docker-collector-v1-source`，commit `2151289ccf6b18702c0b0e2f3f5db7d9c1d79386`，4/4原始Git blob及远端回读一致；未合并main、未上传原始日志/备份/ZIP。LL3.22、registry1.48登记commit/branch/4 blobs，原SHA256不变。下一步从固定Git对象以原始字节无覆盖恢复E盘、核对Registry及依赖hash，再运行保存的离线启动器；029仍OPEN，本机复验、历史适配、真实采集及新基线审批未完成，V1_NO_GO。

- D3.4 checkpoint recovery owner run `20261201_223836_a2415adf` 第一关UNEXPECTED_ORIGIN停止，恢复0文件、未fetch/merge、未离线测试；LL3.23新增030，Registry1.49登记失败脚本及报告SHA。原脚本只允许不带.git的HTTPS字面值，实际地址未报告，不能认定根因；先脱敏分类核对仓库身份，不改变origin、不取消门禁，保留旧源码与证据；再用独立修订恢复固定checkpoint。029仍OPEN，Docker/DB/新基线未授权，V1_NO_GO。

- CJ-LL-030只读地址分类owner实测exit0、HTTPS_WITH_GIT_SUFFIX、origin未修改、Docker/DB无操作。LL3.24、registry1.50追加console-only诊断；确认旧字面匹配拒绝同一仓库.git后缀。R2仅对已登记SHA的旧恢复脚本精确修订地址allowlist及最新文档pins，保存独立版本、保留失败原件，继续验证远端main/checkpoint及源码SHA后离线验收。029/030仍OPEN，实际恢复待证据，不批准网络基线或运行操作，V1_NO_GO。

- D3.4-PREP R2 owner实测恢复4/4、依赖SHA PASS、exit0，run `20261201_224202_45b7eda8`；Windows collector run `20261201_224208_80221a3f` Python3.13.15、30/30 PASS、无错误/失败/跳过、源码未变。历史R1.1报告SHA PASS，结构CONTAINERS 14行/IMAGES 3行/FIELD_ERRORS 0，字段形状已取得，实际字段值未由连接器读取。LL3.25关闭029/030限定范围；Registry1.51新增4指纹，保留原失败证据。下一步D3.4-ADAPTER-PREP：严格适配已核验历史报告结构，另补3个已登记容器证据，缺字段不猜测；离线测试只读CLI传输和资源guard，真实Docker采集须另行审核/授权。历史配置指纹NOT_TESTED、015/018 OPEN、候选bridge未批准，V1_NO_GO。

- D3.4-ADAPTER-D1 owner实测run `20261201_224723_153c88f1`，Git及历史报告SHA PASS，14/14完整历史ID、3后续ID、0重叠、17唯一，历史镜像14/14在已登记5镜像集合。历史state为str，完整六字段对象0/14，后续三容器state/exit/oom 3/3、起止时间2/3。历史实际state值未报告，不猜测。LL3.26新增031证据/契约缺口，registry1.52新增脚本/报告2个SHA。旧collector v1.0仅合成验收、固定registry1.46；先限定查找既有状态证据、再区分已证实历史字段与新只读候选观察，若不足须owner另审基线/契约变更，不自动放宽门禁。015/018 OPEN，真实采集未授权，历史配置hash NOT_TESTED，V1_NO_GO。

- D3.4-ADAPTER-D2 owner实测run `20261201_225120_5325054f`，4/4指定报告SHA、4/4 fixture PASS，历史14容器running3/exited11，17预期ID；四报告完整状态字段集合0，额外候选1/1检查、命中0、解析错/跳过/冲突0、未截断。LL3.27、Registry1.53登记两指纹及限定发现；031 OPEN。助手首次写前Blob预检录入错误安全停止，无写入；回读确认远端未变，修正预检032限定解决。搜索非全量，同文件字段覆盖不代表单次观测。建议结束限定搜索，D3分层契约：历史身份及部分状态（UNKNOWN保留）、完整新只读候选、正式运行基线分开，owner另审契约调整，实际采集及运行基线审批分别授权；015/018 OPEN，历史配置hash NOT_TESTED，V1_NO_GO。

- D3 owner明确批准结束限定历史状态证据搜索及四层契约/Collector V1.1离线开发验收。正式契约 [CJ-DOCKER-LAYERED-1.0](docs/BTWN_Docker_Collector_V1_1_Layered_Baseline_Contract.md)，commit `26f8028fbc0572270e414a98b13b8b3bb62dd374`、blob `1e84db578908f5cbaee0cb9179a7b22b01a27e55`，远端回读PASS。LL3.28/Registry1.54登记设计与授权，不改变现有运行pins。L1历史身份、L2带来源/时间部分历史状态UNKNOWN、L3完整新只读候选、L4单独审批正式基线。严格17/5/10/1资源集合、源/helper隔离、双快照及不自动批准；历史哈希NOT_TESTED。D4独立版本适配器和replay比较器及D5实测回归待做；实际CLI传输及真实采集另审/授权。031/015/018 OPEN，V1_NO_GO。

- D4-A pure L1/L2 adapter独立源码与测试，隔离Linux run `20261201_225844_95bdf306` 24/24 PASS、exit0、source unchanged；四文件原Git blob与checkpoint `e67369c8d102f7879b80e3ff7af0780971a1cf03` 回读4/4一致。LL3.29/Registry1.55登记源码、ZIP、报告、fixture、执行证据、checkpoint指纹，不合并main。只验证合成14+3、5镜像、OBSERVED/UNKNOWN保留；实际历史原件逐行映射、较早preflight Running单独观测、D4-B L3比较器及helper完整隔离证据、V1.0回归、本机恢复及Windows启动器/离线验收待完成；隔离启动器明确拒绝Windows。031/015/018 OPEN，无真实Docker/DB/F操作、历史配置hash NOT_TESTED、新基线未批准，V1_NO_GO。

- D4-B独立候选元数据比较器，隔离Linux run `20261201_230507_6faea8bf` 45/45 PASS（D4-A回归24+新增21）、exit0、无失败/异常/跳过、源码未变；checkpoint `60cb329146c6a4953ff800b611e85e43d186a076` 原blob回读7/7。LL3.30/registry1.56登记源码、ZIP、报告、fixture、执行证据、checkpoint。17/5/10身份、源RW挂载及排他消费者、选定卷元数据、历史差异UNKNOWN、双端点状态/mount/network比较限定通过。四项明确未核验SOURCE_FULL_CONFIG、DEPENDENCY_HELPER_FULL_CONFIG、FAILED_HELPER_FULL_CONFIG、HISTORICAL_ATTRIBUTE_MAPPING；独立卷列表、时间戳顺序、完整配置投影/Cmd/隔离、preflight较早观测、真实历史映射、v1.0全套replay回归、Windows恢复/启动器及实际只读transport均待完成。下一步整合完整配置门禁及本机历史适配/离线验收准备；不重新开展全盘历史搜索，不自动放行。031/015/018 OPEN；Docker/DB/F未访问，V1_NO_GO。

- D4-C限定配置整合：隔离Linux run `20261201_231301_226ef6fc` 72/72 PASS（D4-A24+D4-B21回归+新增27）、exit0、source unchanged；checkpoint `1c1993f81c096a0dfaeba2efc909be48707d6a9c` 继承D4-B七文件+四新增、原blob回读11/11。LL3.31/Registry1.57登记源、包、测试报告及checkpoint。独立卷清单、17配置投影、时间戳纳秒顺序、源网络/tmpfs及选定宿主资源/Helper隔离、UTF8模拟script SHA、配置端点比较限定通过；完整源/两Helper配置、实际历史属性映射、实际投影传输、Helper CapAdd/tmpfs选项/Cmd参数提取溯源仍未核验。文档同步触及单次工具调用上限，LL3.32登记033；已回读确认前两份文档持久化，分批补齐TODO并回读PASS，LL3.33关闭033限定范围。下一步优先本机固定checkpoint恢复、真实历史报告离线映射诊断及综合回归（含V1.0独立全套），不扩大历史搜索、不假定配置值、不执行真实Docker。Windows启动器待独立审核，031/015/018 OPEN，历史hash NOT_TESTED、基线未批准，V1_NO_GO。

- D5-A owner实测run `20261201_232010_030a0fce`，Python3.13.15，runner/child exit0、管理blob5/5、checkpoint源码及本机恢复11/11、合成72/72、源码及原历史报告未变。真实R1.1报告SHA PASS、L1/L2适配17容器/5镜像参考；Status17/Running0/ExitCode3/OOMKilled3/StartedAt2/FinishedAt2已观测，剩余UNKNOWN；属性诊断listed_state相符14、network_count数字字符串14、configured/runtime port对象元素4/1、mysql_tmpfs true3、mount_types字符串14。LL3.34/Registry1.58登记runner/report/inner三SHA及owner本机证据（连接器未直接读取E盘字节）。六项未核验门禁不变，preflight较早Running单独映射、实际属性语义映射、V1.0独立全套replay回归待做。下一步D5-B限定原报告字段诊断/映射及旧版回归；不扩大历史搜索、不访问Docker/DB/F、不批准新基线。015/018/031 OPEN，V1_NO_GO。

- D5-B owner实测run `20261201_232528_bdce916f` Python3.13.15，runner/child exit0，V1.0源5/5、V1.1源11/11、D5-A证据3/3、管理blob5/5；本轮实际V1.0 replay30/30、此前V1.1 72/72证据复核非重跑；V1.0结果SHA与此前Windows报告相同。历史原报告及PREFLIGHT SHA均PASS；network_count 14/14转换，分布0:1/1:9/2:4；configured/runtime ports对象4/1，字段container_port:str,host_port:str,loopback_only:bool；tmpfs bool14；mount_types空7/未审核格式7。PREFLIGHT两ID两条独立Running观测（一true一false），不跨时间合并；源与输入未变。LL3.35/Registry1.59登记runner/report/inner三项，派生属性/观测文件独立SHA仍待核查；六项门禁不变。下一步只核查已知原报告内挂载字符串/端口值格式及派生证据指纹，随后设计并测试实际投影映射和replay-only传输，不扩大历史搜索，不访问Docker/DB/F，不批准新基线。015/018/031 OPEN，V1_NO_GO。

- D5-C owner实测run `20261201_232950_fe233e81`，Python3.13.15，exit0，管理blob5/5、历史报告2/2、D5-B证据3/3、格式fixtures7/7；三个派生文件内容按已固定历史报告重建对账3/3，现有SHA及大小登记（非生成时原始指纹），早期独立观测2/2，未跨时间合并。挂载字符串空7/未知7，识别token0；配置端口4/运行端口1均TCP且loopback_only true，宿主端口数字格式4/未知1；源及输入未变，既有102项回归未重跑。LL3.36/Registry1.60登记runner/report/三派生文件共5项。六项门禁不变，下一步仅针对已固定原报告中7条非空挂载字段、1条未知宿主端口字段进行有界、脱敏格式核查；若来源/语义仍无法确定，保留UNKNOWN并提交审核，不反复猜测解析器或扩大搜索范围。随后独立进行replay-only传输开发/验收，真实采集另行授权。015/018/031 OPEN，不访问Docker/DB/F，不批准新基线，V1_NO_GO。

## 1. 当前状态与最短恢复路径

**最近最终日终交接：[2026-12-01 FINAL Handover](docs/BTWN_V1_0_Daily_Handover_2026-12-01_FINAL.md)。** 当日阶段性交接及历史：[12-01 EOD](docs/BTWN_V1_0_Daily_Handover_2026-12-01_EOD.md)、[11-30 EOD](docs/BTWN_V1_0_Daily_Handover_2026-11-30_EOD.md)。 下次先核对main、最新准则/LL/registry、Docker资源身份及尚未解决的数据库保护风险；只做新增资产增量验收；继续 **RESUME-04A.2-A-R3-P2** 离线runner准备，[A-R3方案](docs/BTWN_Recovery_R1_Cold_TAR_Acceptance_Plan_v1.0.md)已完成，实际执行另批。禁止创建/启动/删除、源卷读写、安装/拉取。

| 指标 | 截止状态 |
|---|---|
| B4 unified U01–U13 | 13/13，限定整合闭环 |
| B5.1 baseline A/B/C | PASS |
| B5.2D1–D5C | 已有冻结/隔离 HTTPS 验收证据 |
| B5.2E1–E4C | 已有真实导入、账户、绑定、Case、会话限定证据；个别子步未恢复 |
| B5.2E5A-R2 / E5B-R2 | UI 10/10 / 正式 Pending Gate PASS |
| B5.2E5C / E5C-DB-R2 | UI 10/10 / DB core 29/29 PASS |
| E5C-ACCESS UI | 历史 4/8 已报告、两项旧入口详情 N/A；最终补充双端 UI 8/8 USER_REPORTED_PASS（非自动化测试） |
| E5C ACCESS API | 匿名 2/2 PASS；R5 核心 6/6 PASS；扩展真实 A/B 36/36 PASS（12 类 GET + 身份反向控制，客户端解码响应契约）；最终复核及证据冻结 PASS |
| DEVICE-PREP | 初次 FAIL；错误恢复 PASS；R2 FAIL；R3-DIAG PASS；R4 PASS；契约诊断 PASS；R5 PASS（协议修正准备） |
| E5C 正式 Gate | PASS_WITH_EXPLICIT_LIMITS；本地 Gate 已生成 |
| E5D.1 重绑前基线 | PASS；15 表、两次一致的只读逐行哈希取证 |
| E5D.2 重绑 UI | 10/10 USER_REPORTED_PASS；实际 B 手机发码、A 电脑接受（方向更正） |
| E5D.3 重绑数据库 | R2 27/27 PASS；首次 26/27 FAIL 保留 |
| E5D.4 GET 权限隔离 | A/B 42/42 recorded PASS，测试后27/27、证据冻结 PASS |
| E5D.5 异步及缓存 | PASS_WITH_EXPLICIT_LIMITS；mock14/14、静态6/6、UI16/16、storage2/2，固定输入9/9 |
| E5D.6A 新 Case 前基线 | BLOCKED：11-28实测FAIL，旧B5 tmpfs状态丢失，新epoch未验收 |
| E5D 子阶段 | 5/7（71.4%，等权限定验收计数），正式总 Gate 未创建 |
| BUG-001 / OBS-001 | OPEN，B5.2 未正式关闭 |
| 全局 V1 release | NO-GO，不能对外发布 |

历史 V1 工程约 86%、F01–F12 约 93%，仅保留旧估算；旧 B5 16%、B5.2 60%、B5.2D 80% 已滞后于今日实测，不作为当前量化。没有新的权重测算，也不能由通过次数推算发行日期。

**下一操作（P0）：**
- [x] DEVICE-PREP-R4 实际通过：两个旧 Case 哈希、冻结/设备 common.js、HTTPS origin、会话存储键全部匹配；生成本地 A/B GET 脚本。
- [x] R5 A（开发者工具）/ B（OnePlus 真机 AppService）已执行核心 GET；B 真机 log 未显示报告，改为 Promise 返回同一脱敏报告，结果已取得。
- [x] 已取得 A/B R5 脱敏 FINAL REPORT，各 current relation 204 + unbound + 空体、两条旧 Case 404 + 无 X-CJ 关系元数据；列表各 404 仅观察。两端 error null、GET_ONLY true、formalGate NOT_FINALIZED。
- [x] 冻结 GET registry、expected-user guard（非认证来源）、拒绝 body/header/status 契约已核对；真实 A/B 扩展 GET 各 18/18 PASS，列表正式 404，身份正反控制及客户端解码拒绝体符合契约。禁止输出 Token、旧 ID、原始私密响应。
- [x] 扩展测试后最终 DB/Session/环境复核及脱敏证据冻结 PASS。
- [x] 最终 UI 补充双端 8/8 用户报告 PASS：未绑定状态、Case/Love Bank 无旧私密数据、无异常加载/崩溃；OBS-001 暂未复现，仍待 E5E 回归。
- [x] E5C 正式 Gate PASS_WITH_EXPLICIT_LIMITS，6/6 冻结指纹复核通过；只读已有证据，无实时重验。
- [x] E5C 取证期间保持 A/B 已登录且 unlinked，未重绑。
- [x] E5D.2 用户报告 10/10（前两项方向已更正）：B 手机新邀请、A 电脑接受，双方已绑定且伴侣正确，旧 Case 未恢复、无异常加载/报错、未退出或切换账户。
- [x] E5D.4 真实认证 GET 隔离验收已完成并冻结；原阶段禁止重绑/新建 Case/退出/删除历史/重启容器的约束见历史记录。
- [ ] 2026-11-28 日终暂停：INCOMPLETE；不得停止/重启Docker、当前R1及历史tmpfs容器。先完成D6.1-A-R2及隔离恢复；E5D.6A BLOCKED、E5D.6B未授权；不新建Case/重绑/退出/删除历史/重置数据。

## 2. 今日已完成：B4 整合、Git 与归档

- [x] U01–U05：环境、依赖和源代码整合。
- [x] U06：前端隐私与运行时验证。
- [x] U07：后端 / 隔离 MySQL 回归（U07B-R3 PASS；U07C-R2 30/30 API routes、184/184 supervisor leases）。
- [x] U08：TypeScript noEmit，候选零诊断。
- [x] U09：冻结微信构建及私有 HTTPS 测试栈；U09B4 88/88 HTTP 契约；56 文件冻结 payload。
- [x] U10：业务流程验收（历史 U10/U11 89/89 用户报告检查，BUG-001 仍 OPEN）。
- [x] U11：双设备受控持久化验收；U11I-R11 14/14 completed-case、9/9 post-exit；关系 3 条保留、活跃 1→0、解绑 2→3、成员 2→0、decision 5→5、Love Bank 2→2；本次运行内推荐/理由摘要一致，不推断跨运行摘要一致。
- [x] U12A–F：清单、独立 worktree、内容验证、交接、授权 commit/push。B4 handover 记录 139 整合源文件 + 3 工具 + 1 Nginx = 143 候选资产，111 byte-exact、32 EOL-only；9 个继承额外文件保留，26 处空白已审查。
- [x] U13：可复用资产和开发规范归档；独立工具验收 NOT_EXECUTED，不把归档等同于工具验收。
- [x] B4 业务候选 `2629a28217bb3ff14bc64809ac3908a7afe1f718` 已 fast-forward main（以 main 原 TODO 为准，早期候选未合并描述已过时）。早期基线 `1dc533f86e8a5fd5a0bb6ab7ef500b8ad3227e77`。通用资产仓库 `ccczzzh/Reusable-tools-and-code-files` 的归档记录为 `8a5ea64a1056f31f7bc35fc1dfc5845dc7a44ffd`（跨对话记录，未在本轮独立核验）。
- [x] 四批 append-only 历史归档及本地 reconciliation；434/434 原文件哈希、361/361 引用文件用户报告核验；370 added archive/management files，262 exact originals、21 redacted refs、12 partial ZIP refs、139 local-only；20 outside-review entries、146 skipped subtrees 排除，非完整备份。
- [x] 本地 main 曾 fast-forward 至 `906f1381890eabad132d8f4bb9019f1788bc4d9c`（用户报告）；本次文档更新前远端 main 为 `d3de80d9e684aeca6fe9805a03956e08429f4029`。
- [ ] B5 业务变更仍在隔离本地 worktree/Stage，不因本 TODO 上传而合并、部署或关闭全局 P0。B5 后续合并时须协调本地与远端 TODO。

B4 证据及 R6–R11 的历史审计修正保留在 [11-27 Handover](archive/handover/BTWN_V1_0_Daily_Handover_2026-11-27.md) 和 [archive status](archive/development/ARCHIVE_STATUS_2026-11-27.md)。R6 不完整重绑、R7 条件捕获时序、R8 错字段、R9/R10 合法完成状态、R11 正确验证均属历史证据，不重复计入新进度。

## 3. 今日已完成：B5.1 与 B5.2A–D

- [x] B5.1A/B/C：发布准备基线。
- [x] B5.2A：U10-BUG-001（模拟器角色不一致）本地诊断，原始事件根因未证实。
- [x] B5.2B：Expected-user consistency guard，防止错误账户响应进入当前上下文；它不是独立身份认证。
- [x] B5.2C：OBS-001 未绑定状态响应契约及客户端处理；历史 404 问题须在真实双端闭环后正式关闭。
- [x] D1：冻结源代码 140/140。
- [x] D2：独立合成 MySQL/API/proxy runtime。
- [x] D3：真实 loopback HTTP 合成会话 105/105（原 TODO）；pause 6/6 历史通过，不强制真实账户进入 paused。
- [x] D4：TypeScript/Taro 编译及 56/56 冻结微信 payload。
- [x] D5A：私有 HTTPS 隔离测试栈（原计划 8444；本轮无完整端口/配置细节，不推定所有环境相同）。
- [x] D5B：受控测试微信凭证注入及环境 ownership；仅隔离测试，不上传凭证或访问生产。
- [x] D5C：HTTPS contract regression 109/109，后续重复核验 D1 140/140、payload 56/56、running backend 73/73；重复核验不是额外功能数。
- [ ] 在 B5 最终发布候选独立重验上述集成；此处 PASS 仅对冻结测试范围有效。

## 4. 今日已完成：B5.2E1–E4C（实机及会话）

| 阶段 | 已记录结果 | 边界 |
|---|---|---|
| E1 | PASS：真机项目导入 | 冻结 payload 与后端源完整性 |
| E2B | PASS：真实账户数据库验证 | E2A 独立报告待补核 |
| E3B-R4 | PASS：情侣绑定 | E3A、R1–R3、E3C/D 精确报告待补核，保留旧失败 |
| E3E | PASS：A/B 分别创建并接受 Case | 两条独立 accepted Case，无 proposals；不代表 F01–F12 全链重验 |
| E4A | PASS：会话撤销/重新登录/轮换证据 | 旧 Token 实际重放未在 E4C 执行 |
| E4B | 20/20 PASS：Mock 账户切换与旧响应隔离 | Mock 不代替真实微信账户切换 |
| E4C | PASS_WITH_EXPLICIT_LIMITS：会话证据闭环 | 真机账户切换、E4A 旧 Token 重放、三项 POST 观察仍未验证 |
| 历史拒绝与暴露凭证 | 9/9，R2 2/2 HTTP 与 HTTPS DENIED | 不等于对当前有效账户的解绑后授权测试 |

双方会话统计各 total 5、active 1、revoked 4、expired_unrevoked 0。在 E5B/E5C 各次查询中保持不变。

- [ ] 补齐 E2A/E3A/E3B-R1–R3/E3C/E3D 的准确结果、修订原因及证据路径（跨对话检索未返回完整原始报告，不将未恢复子步标为 FAIL 或 PASS）。
- [ ] 补实际微信账号切换，撤销后的旧 Token 对 HTTP/HTTPS 拒绝，三个 POST 观察的受控验收；禁止泄露或重复使用已暴露凭证；按原 E4C 证据限定逐项签核。

## 5. 今日已完成：E5A–E5B-R2（申请、撤销与正式 Pending）

- [x] E5A 原真机 10/10 UI PASS：A 发起，B 收到，微信复验，角色/接受拒绝可见，关系和两条 Case 可用。
- [!] E5B 初次 FAIL：Pending 10 项仅 4 项通过、Scope 22/24；并非已证实业务故障。原 gate 要求单条 Pending，实际申请已被用户主动撤销。
- [x] R1.1 inventory、R1.2 原 predicate、R1.3 query mechanics 通过；R1.4 首次诊断数据传递失败，R1.4-R2 在只读事务内修正诊断传递，数据库/容器/Serve 状态保持。
- [x] R1.5：用户确认主动点过撤销；第一次申请 20:20:15 创建、20:20:32 cancelled，version 1、slot NULL；历史事件 A unlink_requested/unlink_cancelled，历史幂等 create_request pending / cancel cancelled。原 E5B FAIL 保留，不补写/删除 DB。
- [x] R1.6：冻结历史 Cancelled 基线 PASS（仅诊断，E5B 未重验）；逐行哈希覆盖 scoped/global：request 1/1、lifecycle 2/3、idempotency 2/3。
- [x] E5A-R2：真机再次发起，10/10 用户报告；A 未撤销、B 未接受/拒绝。
- [x] E5B-R2：正式 Pending Gate PASS（3.83s, exit 0）；Pending 10/10、Scope 24/24、42 项 R2 检查全部 true。新申请 20:47:27 创建、11-30 20:47:27 到期、pending slot 1、version 0、responded_at NULL。新旧 request key 不同。相对 R1.6 全局仅 request/event/idempotency 各 +1；其他表指纹、Session、Case、关系及账户投影不变；旧逐行哈希保留。正式 B5_PENDING_UNLINK_GATE.json 已生成。
- [ ] 撤销操作存在正向实测证据，但拒绝、到期、终态幂等重放及其他写入路径仍需独立测试，不因本轮 Pending PASS 提前关闭。

## 6. 今日已完成与未完成：E5C 双方解绑

### 6.1 业务终态 / 数据库验收

- [x] E5C 真实 A/B：用户报告 10/10，B 接受且双方 UI 显示解除成功；未退出/重绑。
- [!] E5C-DB 初次 26/29，三项 lifecycle 检查 FAIL。原因：测试脚本误要求每条事件都有 Request Key，实际关系级 unlink_accepted 没有 request_id；不是已证实的业务缺陷。
- [x] 冻结 `backend/app/services/couple_unlink.py` _finalize_unlink 282–283 行与 respond_unlink_request 329–332 行支持实际行为；接受事件 B/unlink_accepted/NULL 与回应幂等 B/respond/unlinked/新 request id 分别验证。仅允许精确符合终态契约的 NULL，不放宽任意记录。
- [x] E5C-DB-R2：29/29 PASS，EXACT_TERMINAL_LEDGER_CONTRACT PASS，3.83s exit 0；状态 unlinked/mutual、解绑与回应时间 20:53:54、bound flags 0/0、成员 2→0，申请 pending→accepted、version 0→1、slot NULL。
- [x] 相对 E5B 全局生命周期 +1、幂等 +1、current memberships -2；其他表行数不变。旧 Cancelled 行、历史 ledger 逐行哈希、无关表指纹、Session、两条 Case 投影保存；查询前后稳定、容器/Serve 未改变。
- [x] E5C 正式 Gate 已生成，授权隔离、最终复核及补充 UI 已通过。部分合法变更表缺少完整解除前逐行快照，不声称所有未观测字段绝对不变。

### 6.2 权限隔离 / 当前阻塞

- [x] A/B 真机旧 Case 列表不可见（用户报告 4/8；两个不存在入口的详情项 N/A；其他未勾选项尚未确认）。
- [x] 匿名 HTTPS GET /api/v1/couples/me 与 /api/v1/decisions 各 401。
- [!] ACCESS-API-PRECHECK 初次 FAIL：Route inventory unavailable；原异常报告不足。
- [x] ACCESS-API-PRECHECK-R2 PASS（4.17s）：73 Python 文件无解析错误，前置 DB 29/29、匿名 2/2 及查询稳定；仅静态声明和客户端/D5C 线索，完整解析出的后端路由仅 /health，不能称所有有效路由/授权契约已解析。
- [!] ACCESS-DEVICE-PREP 初次 FAIL：INHERITED_READ_ONLY_PREFLIGHT_FAILED；脚本把内部失败详情隐藏。
- [x] DEVICE PREP ERROR RECOVERY：只读 PowerShell 恢复继承运行 `B5_2E5C_ACCESS_API_PRECHECK_R2_20261127_211119_1392bacd`，在 terminal DB witness → docker → cmd → need 失败；具体 DB error 已脱敏，原因尚未确认。
- [!] ACCESS-DEVICE-PREP-R2 实测 FAIL：继承 DB 与 API 预检 PASS、退出码 0；LOCAL_CASE_HASH_COLUMN_NOT_UNIQUE match_count 0，FROZEN_TEST_ORIGIN_NOT_CONFIRMED。两者为准备工具问题，非已证实业务缺陷。
- [x] R3-DIAG 实测 PASS：decisions 主键 case_id，两个原始 32 位无连字符 UUID 字符串，原契约 hashlib.sha256(str(case_id).encode()).hexdigest() 精确匹配 2/2；R2 格式限制错误。冻结 payload 及设备 dist 的 common.js 精确匹配预期 HTTPS origin（8444），冻结前端源无该完整地址；诊断前后稳定，仅诊断 PASS。
- [x] R4 实测 PASS：原始 32 HEX 用于 DB 哈希，36 位带连字符 UUID 用于 API；两份 common.js SHA256 一致、Auth Session 源哈希及存储键确认，前置 DB/预检 PASS，DB_WRITES NO，exit 0；A/B JS 本地生成，不提交 Git。完整 E5C 和真实 A/B API 尚未签核。
- [!] R4 A 首次 API 测试：本地身份匹配，/couples/me 404（预期 204），脚本 fail closed，其他 GET 未执行；历史失败保留。
- [x] ACCESS-CONTRACT-DIAG PASS：冻结客户端 api-client.ts 第 38 行发送 X-CJ-Relationship-Probe: 1；后端仅对符合条件的已认证 /me probe 返回 204 + X-CJ-Relationship-Status: unbound + 空响应体；不带 probe 的 404 不能当成新契约通过。R4 遗漏专用请求头。继承 DB/预检 PASS。
- [x] DEVICE-PREP-R5 实测 PASS，冻结契约哈希、两条旧 Case 哈希、origin、会话键一致，DB_WRITES NO，exit 0。R5 保留 204 标准，增加 unbound 回执/空体检查及旧 Case 响应头检查。
- [x] R5 A 真实开发者工具会话，B OnePlus 真实手机 AppService 会话，分别 3/3 核心 GET PASS（共 6/6）；当前关系 204、unboundReceipt/emptyBody true；两条旧 Case 各 404、noRelationMetadata true；列表各 404，pass null（观察，不计正式 PASS）。本地身份 LOCAL_STORED_ACCOUNT_MATCH；error null；GET_ONLY true。B 通过 PromiseResult 返回报告，未改变请求/断言。
- [ ] R5 仅覆盖上述四个 GET/账户；完整服务端身份核验、拒绝响应体无泄露、列表契约和其他私密 GET 尚未签核。
- [x] EXTENDED-CONTRACT 实测 PASS：冻结 12 类私密 GET；Bearer 解析为权威身份，单一 expected-user UUID 必须与 actor 一致；正确 hint + /me probe 返回 204 + unbound + 空体；错误 hint 401；通用拒绝 JSON 仅 detail=Unavailable；no-store，无 X-CJ 元数据，401 Bearer challenge。诊断无真实账户请求。
- [x] EXTENDED-PREP 实测 PASS：两条旧 Case、旧关系目标、冻结 origin/common.js、存储键和源契约已核对；每账户计划 18 GET，本地 JS 生成，DB_WRITES NO、exit 0。
- [x] A（Windows 开发者工具）与 B（OnePlus 真机）完整脱敏 PromiseResult：各 18/18、总 36/36 PASS；各 1 个 204、16 个 404、1 个 401；每账户覆盖当前关系、列表、两个 pending、两条旧 Case 各五路由、旧 Love Bank 三路由、错误 expected-user。36/36 no-store，34/34 通用拒绝体及无 X-CJ 元数据，2/2 204 unbound 空体、2/2 401 Bearer challenge；GET_ONLY true、error null、formalGate NOT_FINALIZED。身份一致性为 Bearer 与已冻结账号 hint 正反控制，不等于另行身份认证；仅客户端解码响应，非原始字节或时序侧信道审计。
- [ ] A 初次提交日志及截断报告不能单独签核；之后已收到完整 A 报告。仅保留脱敏证据，不上传原始 Console URL/ID/凭证。本次 36 项与 R5 核心测试重叠，不计为 42 个独立接口。
- [ ] 若 B 手机无法使用调试工具，设计受控可重复的设备测试方案；不擅自读取或导出 Token、不以假身份或模拟账户冒充真实测试。只记录状态码、结构/无泄露断言、身份匹配布尔及脱敏摘要；拒绝响应不得泄露旧 ID/标题/私人信息。
- [x] 扩展 GET 后最终 ACCESS-API-PRECHECK-R2 实测 PASS，29/29 DB、Session/Case projection、D1 140/140、frozen payload 56/56、D5C 109/109、running source 73/73、containers/Serve unchanged、exit 0；匿名 401 2/2；该脚本自身不执行真实 A/B GET，不否定独立 36/36 证据。E5B predecessor 为读取旧 PASS，不重新验收。
- [x] EVIDENCE-FREEZE 实测 PASS（21:54）：A/B 各 18/18；最终 preservation PASS_RECORDED_LOCAL_REPORT；3 个源报告与 3 个冻结文件 SHA256 记录；来源 USER_SUBMITTED_COMPLETE_PROMISE_RESULTS_TRANSCRIBED_NOT_RAW_CAPTURE；本地文件归档，无 DB 写入、网络请求或业务代码变更，exit 0。UI_SCOPE PARTIALLY_CONFIRMED_REMAINDER_OPEN，FORMAL_E5C_GATE_CREATED NO。
- [x] UI-FINAL 用户报告 8/8 PASS，A/B 各个人中心未绑定、Case 与 Love Bank 无旧数据、无异常加载/持续加载/崩溃。原检查中不存在的旧入口仍 N/A；不把补充检查当作原清单逐项重跑。异常备注未填写。
- [x] FINAL-GATE 实测 PASS：B5_2E5C_GATE PASS_WITH_EXPLICIT_LIMITS，FORMAL_E5C_GATE_CREATED YES，FROZEN_EVIDENCE_HASHES 6/6 PASS，UI_FINAL 8/8 USER_REPORTED_PASS，AUTHENTICATED_EXTENDED_GETS 36/36 RECORDED_PASS，FINAL_PRESERVATION RECORDED_PASS，LIVE_REVALIDATION NO；无 DB 写入、网络请求、业务代码改动，exit 0。BUG-001 OPEN_E5E，OBS-001 OPEN_E5E_REGRESSION，E5D NOT_STARTED，V1_NO_GO。

## 7. 本日关键证据定位（本地，不上传原始敏感日志）

以下均为本地 `Testing/Runs/` 相对目录。Git 文档只记录经审查的阶段信息及文件哈希，不含原始账号、Token、Case ID 或数据库内容。

| 阶段 | Run / evidence |
|---|---|
| E5B 初次 FAIL | B5_2E5B_20261127_202411_e75adb5c |
| R1.4-R2 | B5_2E5B_R1_4_R2_20261127_203649_7acad48a |
| R1.6 | B5_2E5B_R1_6_20261127_204325_8711ab10/B5_CANCELLED_HISTORY_BASELINE.json |
| E5B-R2 | B5_2E5B_R2_20261127_205104_0501b1ba/B5_PENDING_UNLINK_GATE.json |
| E5C-DB 初次 FAIL | B5_2E5C_DB_20261127_205707_212a6f1e |
| E5C-DB-R2 | B5_2E5C_DB_R2_20261127_210002_94691ecc |
| ACCESS-PRECHECK 初次 FAIL | B5_2E5C_ACCESS_API_PRECHECK_20261127_210539_b7e625e0 |
| ACCESS-PRECHECK-R2 | B5_2E5C_ACCESS_API_PRECHECK_R2_20261127_210749_8acf99b8 |
| DEVICE-PREP 继承失败 | B5_2E5C_ACCESS_API_PRECHECK_R2_20261127_211119_1392bacd |
| DEVICE-PREP-R3-DIAG PASS | B5_2E5C_ACCESS_DEVICE_PREP_R3_DIAG_20261127_212334_a2b2908d |
| DEVICE-PREP-R4 PASS | B5_2E5C_ACCESS_DEVICE_PREP_R4_20261127_212517_4c49fd01/RESULTS.json（同目录两份本地 JS，不上传） |
| ACCESS-CONTRACT-DIAG PASS | B5_2E5C_ACCESS_CONTRACT_DIAG_20261127_213157_1d0fa262 |
| DEVICE-PREP-R5 PASS | B5_2E5C_ACCESS_DEVICE_PREP_R5_20261127_213329_90b0c849/RESULTS.json（本地 JS，不上传） |
| EXTENDED-CONTRACT PASS | B5_2E5C_ACCESS_EXTENDED_CONTRACT_20261127_214117_7d3a760a/RESULTS.json |
| EXTENDED-PREP PASS | B5_2E5C_ACCESS_EXTENDED_PREP_20261127_214308_7d31c9c8/RESULTS.json（本地 JS，不上传） |
| EXTENDED A/B 36/36 PASS | 用户提交的两份完整脱敏 PromiseResult；已本地冻结转录 |
| 最终 preservation PASS | B5_2E5C_ACCESS_API_PRECHECK_R2_20261127_214952_5d57585a |
| EVIDENCE-FREEZE PASS | B5_2E5C_EVIDENCE_FREEZE_20261127_215401_19dcc4aa（本地证据，不上传） |
| E5C FINAL-GATE PASS_WITH_EXPLICIT_LIMITS | B5_2E5C_FINAL_GATE_20261127_215710_87f88d75（本地 Gate，不上传） |
| A/B R5 核心 GET | 11-27 用户提交脱敏 Console FINAL REPORT；B 真机 21:39 PromiseResult；尚需本地归档与最终复验 |

- R1.6 baseline SHA256: `72b0942a04ed8bd7d8e4e1fee4e5cf56d5ef0d9c3a5cea5f32e858cadd86b3fd`
- E5B-R2 gate SHA256: `a60a4ecfc0ea802b9136fb0b3a39132b788b574ffa16c35f585291d56bc7c377`
- E5C-DB-R2 predecessor report SHA256（后续预检记录）: `f0ca1caff05cf8414e1e4852f605f77f4238bd73ccb00c87541f20f503fbefb2`
- 原 E5B runner: Development/Patches/BTWN_B5_2E5B_20261127_202411_ec0a2a77.py；失败与修订各自保留。
- 核对以本地 RESULTS.json / FINAL_REPORT.txt / gate 文件及原始 runner 为准；本次文档提交未连接真实数据库、未执行脚本、未验证本地文件实际存在性。

## 8. 距离 V1.0 发行仍需做什么（既有阶段不重编号）

下列为可执行验收/开发设计拆解。P0 = 发布阻塞；P1 = 发布前质量/运维事项，未经风险签核不能擅自延期；V2+ 不纳入。部分任务已有候选或历史测试，不代表需要从零重写；先审查最终代码及证据，再决定修改范围。

### P0 — B5.2 剩余闭环：E5C → E5D → E5E

- [x] E5C-ACCESS-DEVICE-PREP-R4 真实运行通过（§6）。
- [x] R5 A/B 核心 GET 6/6（限定范围，列表观察不计数）。
- [x] 扩展私密 GET、列表正式断言、客户端解码拒绝响应无额外数据、服务端身份正反控制 A/B 36/36 PASS。
- [x] 最终 DB/Session/源/冻结构建/容器/Serve 复核与脱敏证据冻结 PASS（§6）。
- [x] 补充 UI 8/8 USER_REPORTED_PASS 及 E5C 正式 Gate PASS_WITH_EXPLICIT_LIMITS（§6）。
- [x] E5D.1 前置检查：E5C Gate SHA256 `4f19dc8a88b5a124d02f02b1ad108705c57af3a18c2d3e5d1d00fd9dc28132c8` 匹配；ACCESS-API-PRECHECK-R2 实测 PASS（`B5_2E5C_ACCESS_API_PRECHECK_R2_20261127_215916_87a18d3f`），DB 29/29，原关系 unlinked，Session/Case 保持，容器及 Serve unchanged。
- [x] E5D.1 PRE-REBIND-BASELINE 实测 PASS（`B5_2E5D_PRE_REBIND_BASELINE_20261127_220215_08356022/B5_2E5D_PRE_REBIND_BASELINE.json`），SHA256 `1b6e01407b751eab211fbc3420d343dbaba90bf5fd0e15a76ac3f820c7254041`；7/7 自测、2 次一致只读 witness、15 表 50 行哈希覆盖，原关系范围 PASS、旧 Case 2/2，REBINDED NO、FORMAL_E5D_GATE_CREATED NO、DB_WRITES NO、APP_CODE_CHANGES NO、exit 0。全局行数：auth_sessions 16、couple_invites 4、couple_lifecycle_events 5、couple_operation_idempotency 5、couple_unlink_requests 2、couples 4、current_couple_memberships 4、decisions 4、users 6、其余六表 0。本地证据不上传。
- [x] E5D.2 受控实际重绑：用户报告 10/10 UI PASS，备注未填写；尚不代表新关系数据库独立或服务端旧数据隔离已验收。
- [!] E5D.3 POST-REBIND-DB 首次实测 FAIL（`B5_2E5D_POST_REBIND_DB_20261127_220907_0e229cf8`），26/27，唯一 DB 失败 `ONE_NEW_ACCEPTED_INVITE_A_TO_B`；继承 host gate FAIL（Verifying read-only preservation / RuntimeError），但源/冻结/容器/Serve/DB projection 检查 PASS，2 次 witness 一致。全局 54 行、精确新增关系 1、成员 2、邀请 1；旧关系、Case、Session、历史记录及无关行通过比较。DB_WRITES NO、exit 1；不判定业务 BUG，保留失败证据。
- [x] E5D.3 DIAG 取证成功（`B5_2E5D_POST_REBIND_DB_DIAG_20261127_221054_0c03d427`）：13/13 自测，DIAGNOSTIC_CAPTURE PASS；一条 accepted 新邀请，冻结标签 B 发起、A 接受，原 A→B 断言 false。used_at=linked_date、创建早 27 秒、剩余有效期 1773 秒，时间列均 datetime(0)。原 DB 26/27 与 host gate FAIL、exit 1 保留；两次 witness 一致，冻结身份检查通过，其他 26 项继续 PASS。DIAG projection 文件增加诊断字段，整文件 SHA 不可直接与首次文件 SHA 比较判定 DB 漂移。
- [x] E5D.3 用户明确更正：实际操作为手机生成邀请码、电脑接受（B→A），与 DIAG 冻结身份方向一致；原 E5D.2 UI 报告前两项方向填反，其他八项原报告保留。原 26/27 FAIL 不覆盖。当前证据支持测试预期错误，不是已确认业务 BUG。
- [x] POST-REBIND-DB-R2 已交付并实测通过（见紧邻 R2 PASS 记录）：只将邀请组合断言改为明确 B→A，保留 27 项检查、时间契约、冻结身份及继承 host 门禁；新证据目录，报告标注方向更正及来源。Python 编译 PASS，18/18 本地模拟自测（含原10项与实际嵌入谓词8项）；反方向/错误接受人/pending/时间不符/过期/创建晚于接受/重复邀请均拒绝。脚本 SHA256 `571e1bec525825029cdc7e22f04d59362a498e5a3c21cbfb4316188412d79400`。Windows 后续实测 27/27 PASS；保留本条准备历史，不重复计数。
- [x] E5D.3 POST-REBIND-DB-R2 实测 PASS（`B5_2E5D_POST_REBIND_DB_R2_20261127_221342_68aa1b52`），18/18 自测、27/27 DB、2 次一致只读 witness；继承 host PASS（D1 140/140、frozen 56/56、D5C 109/109、running 73/73、DB stable、containers/Serve unchanged）；B→A 精确断言通过、54 行、旧关系与历史数据保留、新关系独立且无 Case。projection SHA256 `ee5bb6ad647e9bd843d3a59d0bf65bc1605083d9e1002e67f23772f0703135be`；原失败记录保留，DB_WRITES NO、APP_CODE_CHANGES NO、exit 0；AUTHENTICATED_ACCESS NOT_TESTED、FORMAL_E5D_GATE_CREATED NO、V1_NO_GO。
- [x] E5D.4 ACCESS-CONTRACT 实测 PASS（`B5_2E5D_ACCESS_CONTRACT_20261127_221553_568b90bc`），27/27 DB、两次稳定 witness、R2 projection SHA256 完全一致 `ee5bb6ad647e9bd843d3a59d0bf65bc1605083d9e1002e67f23772f0703135be`、frozen bound contract capture PASS、host PASS、exit 0；REAL_AUTHENTICATED_REQUESTS 0，AUTHENTICATED_ACCESS NOT_TESTED。冻结 header 契约 no-store/new couple ID/version 0/active，list/pending 按当前关系过滤；旧 Case 与旧 Love Bank 目标锁验证；正向 DTO 结构已提取。
- [x] E5D.4 ACCESS-DEVICE-PREP 已交付准备（脚本 SHA256 `ac178517572ff030b27349bf956a6b9857f539a7f9bbbe4e8c7c3722941a6fb7`）：复核原 R2 projection、冻结源哈希、common.js/origin/auth storage 与两次只读 local ID scope；生成双端本地 JS，不上传 ID 或凭证。每账户 21 GET（7 正向 200 + 13 旧对象 404 + 1 wrong expected user 401）；严格新关系 receipt、DTO 空/零值、generic denial、no-store。Python 编译与继承18/18 自测，local scope 2/2、Node mock 10/10（1 正向、9 负向拒绝）通过；真实 Windows 准备已实测 PASS；真实设备 GET 未执行。
- [x] E5D.4 ACCESS-DEVICE-PREP 实测 PASS（`B5_2E5D_ACCESS_DEVICE_PREP_20261127_221912_060ad66b`），27/27 DB、继承 host PASS、R2 projection match PASS、bound contract capture PASS、local scope/storage/origin PASS、2 次 local witness、PREP_ERROR null、exit 0；每账户计划21 GET，REAL_AUTHENTICATED_REQUESTS 0、AUTHENTICATED_ACCESS NOT_TESTED。两个本地 JS 已生成，不上传文件或原始 ID/凭证；A SHA256 `f2539a1325ce785c194975460a32fe40da2664165368f0e06a2aa4261aa79454`，B SHA256 `524cb3fedcf4e42b795dae04b1834ae34af8c79f79a34ace9592c7a9e912c8c5`。
- [x] E5D.4C/D：A 电脑 AppService 与 B 手机真机 AppService 分别提交完整脱敏 PromiseResult，各21/21 PASS，合计42/42；identity LOCAL_STORED_ACCOUNT_MATCH、error null、GET_ONLY true、formalGate NOT_FINALIZED。14/14 正向200、新关系 receipt 与 expectedBody true；26/26 旧对象404（20 Case + 6 Love Bank）；2/2 wrong expected user 401 Bearer challenge；42/42 no-store、28/28 拒绝响应 genericDenialBody/noRelationMetadata true。来源 USER_SUBMITTED_COMPLETE_PROMISE_RESULTS，非原始 wire capture；无独立时间戳、网络时序或生产验证，不宣称 E5D 正式完成。
- [x] E5D.4E 测试后数据库复核实测 PASS（`B5_2E5D_POST_REBIND_DB_R2_20261127_222708_d6d2d77f`），27/27、host PASS、2 次一致只读 witness、54 行、原 R2 projection SHA256 完全相同 `ee5bb6ad647e9bd843d3a59d0bf65bc1605083d9e1002e67f23772f0703135be`；DB_WRITES NO、APP_CODE_CHANGES NO、exit 0。此脚本 AUTHENTICATED_ACCESS NOT_TESTED 是自身范围，不否定独立双端42/42报告。
- [x] E5D.4E ACCESS-EVIDENCE-FREEZE 脚本准备完成（SHA256 `bcd7079250123d590768823417e6a592d23e78e41a0d1c5da3131e0af4344c7a`，编译 PASS、12/12 模拟自测）；核对4份本地报告、4份 projection、E5C Gate、pre-rebind baseline、两份本地 JS 的既有指纹（8 个固定输入哈希）及双端完整报告转录，冻结三份脱敏文件与 manifest；真实 Windows 文件校验已实测 PASS。无 DB/网络请求，不复制 JS/原始 ID/凭证，不声称原始抓包或 E5D 正式签核。
- [x] E5D.4 ACCESS-EVIDENCE-FREEZE 实测 PASS（`B5_2E5D_ACCESS_EVIDENCE_FREEZE_20261127_222909_f8ce937c`）：scope E5D_4_GET_ACCESS_AND_PRESERVATION_ONLY，12/12 自测，8/8 pinned input，42/42 recorded GET、27/27 recorded preservation、projection match PASS；Manifest SHA256 `12e3c07bce738766d7fd4670fb02b9b280f9c1f014fca6c4e99424087a49af32`；frozen A `404438373165e9d793093534cd5a64100a14b9aa4465a9ef78879d636dd1f4da`，B `bc8b781b3b95d47db0fedfa95333b96c58a405e5e681da44317e21197be97306`，preservation `70f856470a97727d25075ce856ef913ec3ec252451a07fbd799261c2849f9a82`。双端报告为用户提交完整 PromiseResult 转录，非原始抓包；无 live revalidation/DB write/network/app change，exit 0。E5D.5/6 NOT_STARTED、正式 E5D Gate NO、BUG-001/OBS-001 仍 OPEN、V1_NO_GO。
- [x] E5D.5 ASYNC-ISOLATION 离线模块测试准备：脚本 SHA256 `020e5bfd8d204962e6dc2fd2729e7447792b977f89f7b393211891d0c5df8124`；核验冻结 manifest 及3份文件、匹配已知 frozen api-client/auth-session SHA256 与主分支 relationship-privacy/page-privacy Git blob（允许明确记录 LF 换行归一化），排除工作树，使用本地 TypeScript/Node 和 mock Taro，不联网或触碰 DB/真实账户。计划14项，包括迟到旧响应、错误 relation/version/status、过时 probe、旧 terminal receipt、账户/令牌变化、页面 lease。Python 编译、辅助自测2/2、Node 语法通过；已运行匹配指纹的候选源码离线 mock；React 页面渲染/持久缓存/真机时序另行验证，不提前签核。
- [x] E5D.5A ASYNC-ISOLATION 实测 PASS（`B5_2E5D_ASYNC_ISOLATION_20261127_223227_efd873aa/RESULTS.json`，SHA256 `0ba6bd9c0f820a0558a5bf848e8089951863219ed5d369024f43727580b03280`）：14/14 mock，冻结证据4/4，四个模块 SHA256 已记录，两份 matching source copies，relationship-privacy/page-privacy Git blob exact，exit 0；迟到旧 GET、错 relation/version/status、旧401/200、失效 lease、旧 probe/terminal、同用户新 token 均按模拟契约拒绝，正向通过。scope E5D_5_PINNED_SERVICE_MODULES_OFFLINE_MOCK_ONLY，跨账户仅 synthetic mock，真实设备 async timing 与 React render/persisted cache NOT_TESTED；无 DB write/network/app changes，E5D.5 gate NOT_FINALIZED、V1_NO_GO。
- [x] E5D.5B PAGE-CACHE-AUDIT 静态清单准备（脚本 SHA256 `0f2b89fbd5a0af1d23e82d0ff4334549bbf583219cdd4910c4a6386408c17aa1`，Python 编译/辅助自测6/6 PASS）：核对5份历史证据指纹、4个模块 pin、冻结阶段九条页面路径、HOC Git blob、八业务页面 wrapper/guard、演示邀请页参考 blob、显式存储符号清单；记录各页 SHA256 和 main blob 差异（不声称全页独立 D1 pin）。只读源码，无 DB/网络/代码改动；实际 Windows 静态扫描已 PASS。后续真实双端前后台刷新 UI/存储键检查，真实网络时序与动态缓存仍须独立证据，不由静态扫描替代。
- [x] E5D.5B PAGE-CACHE-AUDIT 实测 PASS（`B5_2E5D_PAGE_CACHE_AUDIT_20261127_223710_50bb163b/RESULTS.json`，SHA256 `54c5be964f9144271342e983140a21ddd8dce9ded5f952766429d659fa3a9970`）：静态6/6、自测6/6、历史证据5/5、模块4/4、24个文件、9页路由、8业务页 wrapper/guard、225个调用位置（非独立测试数）、HOC exact、演示页 LF normalized；显式存储符号仅 auth-session 3处，非预期0。Profile SHA256 `59e9e22c7c3b14e46794fcd894c01ef59a36e180f84db39c88d26a614ebfdf87`，main blob `5b87d319872961b0b86c3ee093df16cb71349db2`，DIFFERENT_REVIEW；其余7页 exact，演示页 LF normalized。页面为扫描时哈希，非独立 D1 pin；真实 React render/storage/async NOT_TESTED，动态存储/native cache NOT_PROVEN。DB/网络/代码改动均无，exit 0。
- [x] E5D.5B 补充 PROFILE-DIFF 取证准备：实际差异需审阅，不计已确认 BUG；本地只读取证脚本 SHA256 `a4235af06323416293915e2c6d3c9335395efa0d30ad7647db68e736f0af1c0c`，Python 编译与5/5辅助自测 PASS，验证 audit 与候选 profile 指纹、本地 git cat-file 精确 main blob（不主动 fetch），仅本地保存完整 diff、输出脱敏变更范围/类别。Windows 实测 PASS；差异捕获不等于语义审阅或签核。
- [x] PROFILE-DIFF 实测 PASS（`B5_2E5D_PROFILE_DIFF_20261127_223910_21212bbc`），5/5 自测、audit hash PASS、candidate SHA256 `59e9e22c7c3b14e46794fcd894c01ef59a36e180f84db39c88d26a614ebfdf87`、reference blob `5b87d319872961b0b86c3ee093df16cb71349db2`、local diff SHA256 `f6eada34bca2154a126332bf7b65b073a9e01e68f6b9002db8b0622dcc0ab51c`。三组变更：candidate 156–157 插入、168/178 替换，均 auth_related；非纯空白或换行。main 对应退出确认、logout 请求 Authorization header、清除会话前身份判断；候选实际变更文本未审阅。SEMANTIC_REVIEW NOT_PERFORMED，DB/网络/代码改动均无、exit 0；E5D.5 gate NOT_FINALIZED。
- [x] PROFILE 前端静态语义审阅：用户提交经本地 SHA256 验证的完整三组 diff。退出确认后重新核对 confirmedSession.userId/accessToken；logout 请求增加 X-CJ-Expected-User-Id: session.userId；清本地会话前同时比较 current.userId/accessToken。三处为正向身份加固，无修改原 guard 的证据；不等于实际 logout/并发测试。main `backend/app/services/g01_account_invite_boundary_candidate.py` 的 `_forward` 按有效 Bearer digest 解析 actor、按 actor+digest 撤销当前会话，但该文件未见显式 expected-user 检查；不能以 main 代替冻结候选，也不能把 GET 的错身份401当作 POST logout 的证据。
- [x] E5D.5B 补充：冻结 D1 stage account/invite boundary 静态调用链核查 PASS，用户提交 PowerShell 源码节选与 SHA256 `d5507fccc3819496ec4edb53418dbeb4cc7f886e6e23be45ceb3640f42907f4a`（报告值，未独立比对 D1 单文件清单）。第15行导入 expected_user_header/expected_actor_matches；第57行 _forward expected 参数；第70–71行从有效 Bearer digest 解析 actor 并比较 expected，失败401，早于第72–76行 logout mutation，更新限定 actor+digest+未撤销+未过期；第116行 worker 传递 expected_user_header(scope)。前端三处加固与候选后端调用链匹配，不需回退。main 缺少此边界显式检查的差异仍需后续合并审阅；helper 完整实现未在本次节选重审，真实错误身份 POST/实际 logout/账户切换及并发时序未测试，E4C/E5E 未验收事项保留。无新增确认 BUG，不修改候选。
- [x] E5D.5C PAGE-UI 用户报告16/16 PASS（A 电脑8/8、B 手机8/8）：正确伴侣/已绑定、首页无旧关系数据、Case 列表为空、Love Bank 无旧数据、四 Tab 切换、前后台恢复、无持续加载/异常提示/崩溃、账户及情侣关系保持不变，全部两端 PASS；异常备注未填写。来源 USER_REPORTED_CHECKLIST，不是截图/原始时序取证，不声称实际延迟网络响应或账户切换已测。
- [x] E5D.5C 双端只读 wx.getStorageInfoSync 存储键数量检查：A 电脑、B 手机均提交完整 Console 输出，各 totalKeys=1、authSessionPresent=true、unexpectedKeyCount=0、status PASS、READ_ONLY true，2/2 USER_REPORTED_PASS；仅键数/存在性，非原始抓包，不读值、不证明动态存储/native cache/内存无残留。
- [x] E5D.5D ISOLATION-GATE 准备完成，脚本 SHA256 `cf5f3fd8b1542edf02fc05d687fd64de5405b0cd2481c1bdfc609bdc87dc9759`，Python 编译及辅助自测9/9 PASS；核验 E5D.4 manifest+3文件、async/audit 两份报告、Profile diff、候选 Profile 与 account boundary 共9个固定指纹，归档 UI16/16 和 storage2/2 用户报告转录、静态审阅摘要及限定 gate。实际 Windows 文件核验已实测 PASS。保留真实延迟网络时序、动态存储/native cache/内存残留、真机账户切换、错误身份 Logout POST、helper 未完整重审、候选与 main 合并审阅及 BUG-001/OBS-001 限制；无 live DB revalidation/network/app change。脚本不授权新 Case，不创建正式 E5D gate，V1_NO_GO。
- [x] E5D.5D ISOLATION-GATE 实测 PASS_WITH_EXPLICIT_LIMITS（`B5_2E5D_ISOLATION_GATE_20261127_224944_e79151ac/B5_2E5D_5_GATE.json`，SHA256 `0f8c227bb767ab68823eee7a668d03fa9c107f57a52130241f992ead4647e4aa`）：自测9/9、固定输入9/9、mock14/14、静态6/6、Profile/logout 静态审阅 PASS_WITH_LIMITS、UI16/16、storage2/2。frozen UI `0bdf7ad5bcae8088cf6d0e5c2bf0255c2320159146af41ef406d3912e4851bda`、storage `7d335cccdaf678d54e2d35c594d58c88ea35778a16def1e3146b1471975a29aa`、review `4938173e062dea5568a13680642e3459389ab21bcfebf6b17a092dc9297b7b89`。保留 gate 11 项限制：真实迟到网络、动态/原生缓存/内存、真机账户切换、错误身份 logout POST、UI 非 raw trace、storage 仅键、helper 未重审、candidate/main merge review、无 live DB revalidation、BUG001/OBS001 OPEN。无 DB/网络/业务代码改动，exit0；E5D.6 NOT_STARTED，NEW_CASE_AUTHORIZED_BY_SCRIPT NO，正式 E5D gate NO、V1_NO_GO。
- [ ] E5D.6A PRE-CASE-BASELINE 脚本准备完成，SHA256 `e85c3b8ad4533de2ab5cada0ba3f54ee9cb153573cd4b4dc2f2645ffb15bae26`，Python 编译及9/9辅助自测 PASS。核验 scoped gate+3冻结文件、上轮R2 report/projection、既有R2与PRECHECK脚本共8 pin；调用同一R2只读 harness 取得唯一新 run，严格27/27、host PASS、2 witness、54行、0新关系Case、投影字节及SHA与旧证据一致；保留新基线及报告指纹。继承隔离测试栈只读 host/HTTPS preflight，不执行认证业务请求或写入。真实 Windows 首次运行 FAIL（见下一条）；脚本不创建或授权 Case。基线 PASS 后另给 A 创建、B 接受的分步 UI 指令及后续数据归属核验。
- [!] E5D.6A 2026-11-28 首次实测 FAIL：原 DB/API-D5B/proxy 容器 ID 保留并启动，原 8444 Serve 配置仍存在，loopback /health 200，mysqladmin ping exit0；原基线脚本 Downloads 缺失后重新下载并运行。20% pin 阶段通过并进入50% inherited R2；外层返回 RuntimeError INHERITED_R2_FAILED、EXIT_CODE 1、NEW_CASE_AUTHORIZED_BY_SCRIPT NO、V1_NO_GO。检查原脚本 SHA256 与记录匹配，line 63 subprocess capture_output、line64 仅断言 returncode==0，底层报告未透出；不判定业务 BUG/数据丢失，不修改测试断言，不创建 Case。优先读取本日新 R2 RESULTS.json 的脱敏状态/host/DB checks；若没有报告，核对原 R2 指纹后单独执行取得脱敏失败详情。未取得新 DB witness，保留前日证据，不预先签核或重置/再次重绑/退出/访问生产。
- [x] E5D.6A 首次失败的 R2 报告已读取：`B5_2E5D_POST_REBIND_DB_R2_20261128_151156_f6dc8c63/RESULTS.json`，STATUS FAIL、self18/18、D1 140/140、payload56/56、D5C109/109 PASS，FAILED_STAGE `Checking current D5B ownership and private routes`、RuntimeError、E5D_DB_WITNESS_GATE FAIL、DB checks 0/0、READ_ONLY_WITNESSES 0、DB_WRITES NO、APP_CODE_CHANGES NO、exit1。失败投影 SHA256 `a739590627d1c1cca5802327ff71b661a3219ece50d1f156794b512d844adf37` 对应无实际 witness 的失败文件，不得视为数据库行变化；历史 E5D.5 不覆盖。
- [ ] E5D.6A D5B host 断言定位：本轮重新核对 R2 与 ACCESS_API_PRECHECK_R2 原脚本 SHA256 均与记录匹配；R2 只转录部分 inherited 输出，底层 `B5_2E5D_POST_REBIND_R2_INHERITED_20261128_*` run（备用 `B5_2E5C_ACCESS_API_PRECHECK_R2_20261128_*`）的 RESULTS.json 及原 E5B harness 的 progress(25) 到下一阶段检查语句需只读核对、脱敏。未确认是启动时间、网络、身份或其他条件，不绕过 ownership、不重写旧证据、不执行数据库写入。
- [x] 11-28 D5B 底层报告 `B5_2E5D_POST_REBIND_R2_INHERITED_20261128_151153_36ec3d41` 确认 ERROR `Ownership db`；D1 140/140、payload56/56、D5C109/109，running source 尚未检查。原 E5B harness SHA256 `f50e062598a5a02617ecf0c7665aee6066586bac632254b058d61ff820bdf95f` 匹配，line770 先调用 `own(o,k)` 再检查 network/DB isolation（其中要求 `/var/lib/mysql` in HostConfig.Tmpfs）。具体 own() 谓词尚未取得，不能认定 Ownership db 的精确原因。Docker tmpfs 官方契约：停止/重启清空（https://docs.docker.com/engine/storage/tmpfs/）。前次关机交接错误地假定存在持久卷，需纠正；同容器 ID/health200/ping0 不证明旧数据保留。
- [ ] P0 本地恢复阻塞：只读核对数据库真实 tmpfs 配置、当前启动周期是否发生 MySQL 初始化、own() 原始谓词，以及已有数据库备份/归档候选；不公开凭证/原始日志。未确认有可恢复备份，昨日54行哈希投影不等于数据备份。若确认 tmpfs 已清空，则按受控恢复或新测试 epoch 重建证据，不得伪造旧行/修改断言冒充恢复。禁止再次 stop/restart/remove、迁移、写入、新 Case、重绑、退出、清缓存、生产访问；当前 V1_NO_GO。后续独立加密备份规范须明确 volatile 数据库停止前一致性导出及恢复验证，不把历史交接当作已执行备份。
- [x] 11-28 15:17 用户提交 DATABASE RECOVERY DIAGNOSTIC：原 DB 容器运行，StartedAt 2026-11-28T15:08:24.22429624Z，MYSQL_DATA_IS_TMPFS True、MYSQL_INITIALIZATION_DETECTED True、MYSQL_INITIALIZATION_FINISHED True。原 11-27 tmpfs 数据状态不再保留于该运行实例；未进行当前数据库业务表计数，不声称所有外部备份均丢失。原 own() 745–746 行检查 ident(d,i,o) AND Running；本次 Running true，但 ident 完整谓词未核对，不能将精确 ownership 失败条件直接归为 tmpfs。初次文件名扫描 60 个候选，最新显示 11-25 B4 SQLite/SQL 等；未找到 11-27 B5 备份，非穷尽所有磁盘/压缩档案/其他备份。保留历史 54 行哈希证据，不用哈希伪造数据。
- [x] 恢复诊断已取得用户报告：只读核实当前非系统 schema/应用表数量（仅计数）、原 ident() 条件和 11-27 以来可能的 SQL/dump/压缩备份候选（包括项目根、Downloads、Temp 和用户确认的独立存储）；所有结果末尾汇总为单一 FINAL REPORT，不输出凭证/原始业务值。实际 SQL exit0，非系统 schema1、非系统表0、核心业务表0；原 ident() 仅核验 ID/name/image/label nonce，own() 另查 Running。原 harness 先 B5 后 B4，历史 B4 容器未启动亦为可能失败对象，不能认定启动时间是 Ownership db 的直接原因。近期候选9均为 B4 历史包/审查 ZIP，尚未检查 ZIP 内部，scan error1，外部盘/云未查，未找到可验证 B5 备份，不宣称穷尽。未来关机前必须验证存储类型及一致性备份恢复，禁止将 tmpfs 当持久卷；每日五项交接未完成项明确保留。
- [x] RECOVERY-R0.1 存储容量检查（11-28 用户报告）：项目根存在；Disk0 NVMe 931.51 GiB，C/D/E 同物理盘；Disk1 USB 931.51 GiB，F: 剩余256.38 GiB，具备独立物理盘备份候选条件，尚需用户确认目标。Development 8972文件/0.137 GiB，Testing 197279/1.833 GiB，Documentation 10/0.010 GiB，Tools 186/0.010 GiB；合计206447文件/约1.990 GiB（各目录显示值加总），已扫描目录错误0；Backups 不存在。未计正式源码/Git/Downloads，未执行备份。DB writes NO、file changes NO。
- [x] RECOVERY-R0.2A 归档预检（用户报告）：本地 main HEAD `d3de80d9e684aeca6fe9805a03956e08429f4029`，git status exit0、2条变更记录（路径/内容尚未审阅）；远端 main 在本轮更新前 `64a1a42b7c1b439e9b9fbfe6f8da7929bd9b4440` 相对本地 HEAD ahead35/behind0、39个变更文件，connector compare 已核验。Stage8565/115.75 MiB，Review221/18.79 MiB，Patches172/5.27 MiB，Testing/Scripts104/3.94 MiB，backend289/2.67 MiB，frontend48500/453.19 MiB，docs326/14.42 MiB；各目录扫描错误0。Downloads BTWN Python61份、其中B5 49份，尚未逐文件核对；常规7-Zip路径未检测到，F盘可用但用户尚未明确批准备份目标。没有修改文件/DB/上传/备份。
- [x] 11-28 用户明确确认：F: 独立 USB 物理硬盘作为备份目标，采用建议根目录 `F:\CoupleJudge_Backups`；同意安装 7-Zip；其他旧 B5 数据库备份是否存在仍不确定。拟用 7z AES-256 加密及文件名加密，用户独立保管密码（不得发至聊天、GitHub、日志或脚本）。安装工具与实际备份/解密恢复尚未执行，目标盘身份及可用空间须在执行前重新核验；保留旧备份搜索限制。不自动清理历史文件。
- [x] RECOVERY-R0.2B（11-28 用户报告）：本地 git status 仅 `?? Development/`、`?? Testing/`，无 staged 条目；未见已跟踪修改，不能据此判定未跟踪/忽略内容安全。扫描 Testing/Scripts、Development/Patches 的253个 Python，Downloads B5 49个中21个内容 SHA256 匹配、28个未匹配（仅限已扫描目录），hash errors0。用户报告28个文件名/大小/指纹，含 PRE_CASE_BASELINE `e85c3b8ad4533de2ab5cada0ba3f54ee9cb153573cd4b4dc2f2645ffb15bae26`、POST_REBIND_DB_R2 `571e1bec525825029cdc7e22f04d59362a498e5a3c21cbfb4316188412d79400`、ACCESS_API_PRECHECK_R2 `54ecb3a4d7e40cf1d56ae1f31e44123e5ffcf3abffdb09edd5d098ab8274bfc9`，与历史 pin 一致；不视为安全审核。7z 不在 PATH，winget 可用；文件修改/DB写入/上传/备份均 NO。
- [x] RECOVERY-R0.2C-1 脚本保全子项（11-28 用户报告）：61/61 源/副本 SHA256及大小核验 PASS，失败0，关键 pins 3/3。目录 `Testing/Scripts/Recovered_Downloads_20261128_152921_65c23cad`，MANIFEST.json SHA256 `87c0218a7e48c050bc34b85ab3cb467a91ffd6fc85ae696864e0d918ec2a8e20`；原文件未删除、未执行恢复脚本、未 stage/upload、DB writes NO、F backup NOT_EXECUTED。winget 安装退出0，但预设 Program Files 路径未发现 7z.exe；整体 REVIEW_REQUIRED，不能认定加密工具可用。
- [x] RECOVERY-R0.2C-1A 安装位置子项（用户报告）：winget list exit0，7zip.7zip 26.06 x64，注册表与文件路径 `D:\Program Files\7-Zip\7z.exe` 一致，574464 bytes，SHA256 `dc0493429fe28136fcb177a0e77c9875cbb3b0bff5f2f8eeba4df302e98cef76`（用户实测指纹，非独立官方签名认证）。安装路径已定位，无需重装，61/61脚本保全不重复执行。
- [x] RECOVERY-R0.2C-1B 首次实测记录（用户报告）：7z hash PASS、独立 USB disk PASS、合成加密 archive 创建 PASS；第4步错误密码测试提前中止，STATUS FAIL、ERROR 空、未输出错误密码退出码，正确密码测试/恢复均未执行。推定 Windows PowerShell 5.1 的 native stderr 在 ErrorActionPreference Stop 下提前触发 catch；尚未证实，不能据此签核加密。保留原失败证据，不删除测试产物；未使用正式密码/未备份真实数据、未写DB、未修改应用、未上传。
- [x] RECOVERY-R0.2C-1B-R2（用户报告）：STATUS PASS；7z hash、独立USB盘、archive create exit0、错误密码 exit2 且 password error true/filename visible false、正确密码 test exit0、AES/完整性、restore exit0、大小 true、源与恢复 SHA256 `9a440ef6eea3acfdf26620d0d8a11c6cad63da40095846258e91018a428f0fac` 一致；archive SHA256 `409a6c6ab5f079a2675d55e3e294144a37f33884c850bf442556dde96ea72d52`，运行 `RECOVERY_ENCRYPTION_R2_20261128_153343_a3218ca2`。合成测试密码不留存，非正式备份。首次 FAIL 保留。
- [x] RECOVERY-R0.4/5 首次实测记录（用户报告）：`FULL_SNAPSHOT_20261128_153638_130fc127`，独立 USB disk PASS；SOURCE_MANIFEST 阶段 Python scan 报 `REPARSE_POINT_REQUIRES_REVIEW`，外层 SOURCE_MANIFEST_FAILED，未进入归档创建/恢复；未删除原文件、未覆盖旧备份、未写DB、未上传、未改应用。保留失败运行目录。具体重解析点路径/类型/目标未输出，不判断可排除项。
- [x] RECOVERY-R0.4A（用户报告）：259377 普通文件、33426 普通目录、1 reparse point、扫描错误0、无截断、Python exit0，未遍历链接目标/未改文件或DB。唯一 `Development/Stage/B4_UNIFIED_INTEGRATION_R1_20261127_e25a9fd5/frontend/node_modules` 为目录 junction，tag `0xa0000003`，指向同项目内 `Testing/Runs/B4_9B6D_WEAPP_REAL_R1_20261126_191944_db0b1619/frontend/node_modules`。允许仅此精确路径/类型/内部目标的联接元数据保全，不允许忽略其他链接。
- [x] RECOVERY-R0.4/5-R3（11-28 用户 FINAL REPORT，CJ-STD-001 v1.2）：STATUS PASS，F: 独立 USB 无密码快照 `Daily/FULL_SNAPSHOT_R3_20261128_154327_67d7922b/CoupleJudge.7z`；259377 普通文件、33426 普通目录、2818509786 bytes；新建暂存，manifest SHA256 `dd3023bb6e421933aa7552feb6a15b8fdc4dc13065b956ad0e694ec45e06b060`；create/test/extract exit0，无加密核验 PASS，恢复文件259377/259377 missing0 extra0 changed0、目录一致，唯一 junction 在 D 恢复副本重建 PASS；原始源最终扫描亦259377/259377 missing0 extra0 changed0、目录及 junction 一致。archive 665524250 bytes SHA256 `455185bad19188b52cf17494893519017ca0c6d47fb4695833282b50a2a5e1b8`，SNAPSHOT_VERIFICATION.json 已保存。未删除原始文件或覆盖旧备份、无 DB 写入或 GitHub 上传。此 PASS 仅为项目普通文件/目录及指定 junction 的恢复；数据库未备份（旧 B5 已清空），ACL/ADS/项目外依赖和实际运行恢复不在本次验收范围。D 暂存/恢复副本保留，未获清理授权。
- [x] RECOVERY-R0.2C-2A（用户报告）：PREFILTER_COMPLETE，两个 manifest pin PASS；B5 frozen 140、恢复 Python61、清单1，合计202，R3 SHA256/大小匹配202/202、missing0 mismatch0；164无规则命中、38待重点审核，微信字段72次、敏感文件名2、非标准文本11、DB URL4。仅为规则初筛，未证明无秘密，未授权上传；本地报告 `Testing/Reports/RECOVERY_SECURITY_PREFILTER_20261128_190859_6505c0ec.json` SHA256 `99b57a9c63bd935db6af9274b99fdd4453ffd0291373bf6796f2202d9eae4313`，1.53s；无源码修改/脚本执行/DB写入/stage/upload。
- [x] RECOVERY-R0.2C-2B-1（用户报告）：COMPARISON_COMPLETE，远端基线 `46b73dfd9698d4daf81e7f8f5faa3431c4729993` fetch exit0，tree PASS，202/202本地指纹匹配；140候选中104原字节一致、29仅 CRLF 归一化一致、6实际修改、1新增。七差异为四个 backend/app/services/g01_* candidate（account_invite_boundary、business_write_safe_send、couple_me_safe_send、unlink_boundary）、deployment/nginx.conf 新增、frontend/src/pages/profile/index.tsx、frontend/src/services/api-client.ts。完整38项标记已报告，61恢复脚本待审；HEAD/status 不变、无 stage/upload/DB writes，4.0s。未批准 allowlist。
- [x] RECOVERY-R0.2C-2B-2A（用户报告）：REVIEW_PACKET_READY；基线可用，七文件 pin 7/7，+143/-28行（含新增 nginx 54行），0.52s；本地私密审阅包 `Development/Review/B5_PRIVATE_SOURCE_REVIEW_20261128_191825_3f977085.txt` SHA256 `cd6bd54cb2a0374de54eba0594db0de9dc28a2774bccd7296ee4f9002baa8774`。无源码修改/DB写入/stage/upload。仅准备完成，实际内容尚未审阅，allowlist 未批准。
- [x] RECOVERY-R0.2C-2B-2B（七核心源码实际静态审阅）：用户上传完整候选及 diff；外层 pasted text SHA256 `7fab640e5e1f4d93d375967bd10048d81139318f98d905ca1ad5f81f05f77b4a` 与原私密包 pin 不同，按各段边界及 LF/CRLF 恢复七个原始文件字节，7/7 原 SHA256 精确匹配。四后端边界统一 expected-user consistency hint，Bearer 为权威身份，缺省兼容、重复/不匹配拒绝；/me 显式 unbound 204 仅限 probe=1 且重查 user/credential/_eligible，冲突或暂停不冒充 unbound；api-client 当前会话发送检查、显式 unbound 证据、双404 fail closed；Profile 确认后再检查 userId+token、logout hint、仅同会话清除；nginx internal-only/no-store/no buffer/strip forwarding headers/no retry。核查基线 _eligible/F02 锁、MySQL read scope、relationship-privacy/auth-session/privacy-page/page-privacy。未见硬编码真实凭证或原始业务数据。七原始文件仅批准为候选 checkpoint allowlist（不批准上线、main 合并或运行），nginx 仅隔离候选配置；运行态 TLS/网络/锁协议/失败监督、实际账号切换与错误 hint logout、真实延迟响应及 E5D.6 后续业务需重验，历史 gate 限制不关闭。未上传源码/原私密包。
- [x] RECOVERY-R0.2C-2B-3A（用户报告）：COMPARISON_COMPLETE，固定 main `46b73dfd9698d4daf81e7f8f5faa3431c4729993` 的744个唯一普通文件 blob；61/61本地 SHA256/大小一致，原字节或 CRLF→LF 均无匹配，61待审。此结论仅覆盖该树及直接 blob，不证明其他分支、历史提交、ZIP内部或脱敏版本不存在。4个 DB URL 命中，另18个其他规则命中，39无规则命中；0.12s；无源码修改、旧脚本执行、DB写入/stage/upload。七核心源码 checkpoint-only 准入保持不变。
- [x] RECOVERY-R0.2C-2B-3B：按用户批准的方案A完成归档范围处置，9/61实际静态审核、52/61 NOT_CONTENT_REVIEWED / LOCAL_ONLY，非全量内容审核PASS；60原件仅本地/F盘，PROFILE_DIFF归档，全部61项已入远端索引。
- [x] RECOVERY-R0.2C-2B-3B-A-PREP（用户报告）：REVIEW_PACKET_READY，4/4 原始脚本 SHA256 核验，103159 bytes，0.02s。私密审阅包 `Development/Review/B5_PRIVATE_SCRIPT_REVIEW_BATCH_A_20261128_193632_db2298a2.txt`，SHA256 `986537431c08c045fc6d20cd2be4b4c6ed566aaaef9d813f469b77189708acde`；无原件修改/执行/DB写入/stage/upload。实际内容未审核，0/61脚本批准。
- [x] RECOVERY-R0.2C-2B-3B-A-CONTENT：上传审阅包与本地 pin `986537431c08c045fc6d20cd2be4b4c6ed566aaaef9d813f469b77189708acde` 精确一致，4/4恢复原始字节 SHA256、4/4 Python AST解析；四 DB URL 命中均为 selftest 人工构造或扫描器样例，未见硬编码真实凭证。D5B 原件 `027297a4eb68d6e8b4b4899512525b7fd2b9b15fed631a1b85cba6b1f9de3069` 涉及运行时凭证读取及 API/proxy 切换；D5C R1 `9df481e4629dfbc183fd164a1b92cd8a62be7dc4dc5ba2c4e6b2d1cf04600b50` 与 R2 `767903b9cdfd49df4bc81ea49ed22c51faaa333429af1b532969df39e4582ed0` 有实际临时用户/session 写入、删除，R2新增运输自测/TLS最低版本/网络与109项门槛；三者均绑定旧 tmpfs、旧 ownership 及旧基线，不得直接重跑。Archive Review `3dfb64213120fee5e83b514f2fbacf5239a1479d778bac9f2e0f95b9e471b1cf` 为旧B4固定基线的只读 Git/文件初筛与新证据写入工具，不能充当真实秘密清除。四原件保守处置建议 LOCAL_ONLY（R3已保全），Git仅记录索引，后续可另审通用/脱敏衍生版本；未批准原件上传、未执行任何脚本、未验证运行态；最终处置随allowlist确认。审阅4/61，原件上传批准0/61。
- [x] RECOVERY-R0.2C-2B-3B-B1：五项关键脚本实际静态审核已完成；其余13个B与39个C依方案A不再强制审核、明确仅本地保留，见下方处置与远端checkpoint验收。
- [x] RECOVERY-R0.2C-2B-3B-B1-PREP（用户报告）：REVIEW_PACKET_READY；prefilter pin PASS、5/5原始脚本 SHA256 一致，共121801 bytes，0.02s；私密审阅包 `Development/Review/B5_PRIVATE_SCRIPT_REVIEW_BATCH_B1_20261128_194013_af5d4d44.txt` SHA256 `0204bae35c30df16a932f8402640ca577e5802274f7e633ab3f7b4b6121dd0fa`。无脚本修改/执行/DB写入/stage/upload。实际内容未审，上传准入未批准；仍为4/61实际静态审核。
- [x] RECOVERY-R0.2C-2B-3B-B1-CONTENT：上传包 SHA256 `0204bae35c30df16a932f8402640ca577e5802274f7e633ab3f7b4b6121dd0fa` 与本地 pin 完全一致，5/5原始字节恢复 SHA256 匹配、5/5 Python AST解析通过；未执行脚本或 selftest、未访问服务器/DB。未发现硬编码真实凭证；ACCESS_DEVICE_PREP_R5 与 ACCESS_EXTENDED_PREP 包含实际私人测试网络地址，生成的设备 JS 携带原始用户/Case及（Extended）关系标识，原件和生成物应仅本地。R5仅初始会话检查，Extended每次 GET 前后核对 userId/token/expiry，18项含通用拒绝/no-store/错误身份；优先复用测试逻辑，不直接重跑。ACCESS_API_PRECHECK_R2 与 DB_R2 依赖固定旧 E5B 源码/证据及历史业务指纹，动态编译/执行继承代码，静态审查未覆盖该依赖的完整执行链；只建议 LOCAL_ONLY。PROFILE_DIFF 原件 SHA256 `a4235af06323416293915e2c6d3c9335395efa0d30ad7647db68e736f0af1c0c` 仅本地 Git blob/冻结源码 diff 及新证据写入，不含实际网络地址或硬编码真实凭证，建议进入 checkpoint-only allowlist（固定旧路径/证据，运行批准未给出，最终用户确认待定）。九个脚本实际审核完成，八个建议仅本地、一个候选归档，尚未上传。剩余52个未进行实际内容审核，不得记作通过。
- [x] RECOVERY-R0.2C-2B-3B-REMAINING（用户明确确认方案A）：最小必要归档。61原件全部保留；已静态审核9（8 LOCAL_ONLY、PROFILE_DIFF checkpoint-only），未读52标记 NOT_CONTENT_REVIEWED / LOCAL_ONLY，非安全PASS；不执行、不删除、不修改原件。仅七个已审核核心候选源文件与 PROFILE_DIFF 原件获 checkpoint-only 准入；61项名称/用途标签（未审项仅文件名推断）/SHA256/大小/处置索引允许归档。不得上传私密审核包、原始证据、DB、凭证或剩余60个脚本原件。七核心源码归档不等于上线或合并许可。
- [x] RECOVERY-R0.3A（用户报告）：CHECKPOINT_READY；base `371676e39352e175b669a7a30b5d20b6fce3d0a8`，本地独立分支 `checkpoint/recovery-r0-20261128_194755_6a1009c0`，commit `52d694849384cc740f868f6a16a3930a21b33e3e`，tree `e658fbee0793055cc5e7cb926e88b5a3b87e3020`。68/68原件前后指纹匹配，9/9 blob回读，7源码+1 PROFILE_DIFF+1索引，61脚本索引中9静态审核、52未读、60仅本地。索引 `Testing/Reports/RECOVERY_CHECKPOINT_INVENTORY_20261128_194755_6a1009c0.json` SHA256 `71fcbf7099364b5cca4472ff4bc9479536a7507bae185c0d550fe107ff9fe931`，5.59s；原HEAD/index/status不变，未push/merge/checkout/DB写入/运行旧脚本。远端尚未验收。
- [x] RECOVERY-R0.3B：PASS。用户本地报告 REMOTE_REF_VERIFIED，68/68原件及9/9 payload、push成功、原HEAD/index/status不变、main在push前后均为 `c24cb4eb6f1df8747b2f6bf155ffc04d79d83bfa`，10.58s。独立GitHub API核验分支 `checkpoint/recovery-r0-20261128_194755_6a1009c0` 与 `52d694849384cc740f868f6a16a3930a21b33e3e` ahead0/behind0，相对固定基线 `371676e39352e175b669a7a30b5d20b6fce3d0a8` ahead1/behind0、精确9路径；从远端逐项读取原字节并计算SHA256，8/8批准文件及索引SHA `71fcbf7099364b5cca4472ff4bc9479536a7507bae185c0d550fe107ff9fe931` 一致，61项索引唯一、52未读均LOCAL_ONLY、60仅本地、未批准发布或合并；API未独立暴露tree/parent字段，本地固定tree/parent检查与远端commit身份及比较结果相互印证。没有执行旧脚本或DB写入。
- [x] RECOVERY-R0.5-INCREMENTAL：五项已识别新增材料及两固定Git refs的完整可达历史已完成独立F盘不加密增量备份/实际恢复，详见R2实测。非全项目重新增量扫描，不含数据库；不覆盖R3。
- [x] RECOVERY-R0.5-INCREMENTAL-FIRST（用户报告）：FAIL，F独立USB PASS，ENVIRONMENT / 7ZIP_HASH_MISMATCH，0.51s；在创建备份目录、读R3 archive、复制及压缩之前停止，无DB写入、原件删除、覆盖旧备份或上传。根因已定位为助手提供的 ZIP_PIN 多写一个 `8`（65字符），不是已证明的本地7z文件变化；历史用户实测正确64字符为 `dc0493429fe28136fcb177a0e77c9875cbb3b0bff5f2f8eeba4df302e98cef76`。实际7z当前指纹仍需复核，禁止绕过或用未经验证的值替换。原R3、远端checkpoint既有PASS保持。
- [x] RECOVERY-R0.5-INCREMENTAL-R2（用户报告）：STATUS PASS，7z实测64位SHA256复核一致，独立USB及R3原包SHA PASS。`Daily/RECOVERY_INCREMENTAL_20261128_200618_f56b60a6/CoupleJudge_Incremental.7z` 15081911 bytes，SHA256 `e9bfa7b6cc259bb2278b834c9b96c4bc27e9e3f3815cb480a39f6fb3be5bf981`；manifest `ad7a453cf077f07f917ed1c5c016a1c666cb94c8cca236513d9622b696115e17`，payload6/18528895 bytes，五新增资产5/5，bundle18120873 bytes SHA256 `59cc676410a3763e2215670b18b8c8dceb2d6eb8ae07b84e0dd0c915d493849e`；archive create/test/no encryption PASS、恢复6/6及manifest PASS，missing0 extra0 changed0；隔离D bare repo离线恢复 main `4ab1206b51deddf98153f7590a97c14ad1437551` 与 checkpoint `52d694849384cc740f868f6a16a3930a21b33e3e`、git fsck、9/9 checkpoint原字节均PASS。原5/5再核验PASS，19.26s，INCREMENTAL_VERIFICATION.json已保存；无DB备份/写入/旧文件删除或覆盖/上传/merge/旧脚本执行。此次Git bundle固定到上述main，不含随后生成的本次交接文档；后者在GitHub保留并纳入下一次本地增量。
- [x] RECOVERY-R0.2C-2B-1：固定最新远端 main commit，以 git fetch 精确提交（只增 Git 对象、不 pull/merge/checkout、不改工作树或暂存区）或已存在对象为基线；复核202项初筛清单 pin 与文件 hash，对140候选按相对路径、原始字节/仅 CRLF 归一化、不同/新增分类。完整38项命中路径、差异路径及61脚本待审清单仅输出元数据，不公开代码片段、凭证值或原始证据。后续实际内容审阅、最小 allowlist 与冻结 pin 验证后才可 checkpoint；非标准文本/二进制及清单不自动上传。若 fetch/读取失败不猜测，不修改工作树。新增审核报告待增量备份。
- [x] RECOVERY-R0.2C-2A：对冻结 B5 候选与已保全61脚本先做本地只读指纹与内容安全预筛，输出相对路径、分类及命中计数，不输出秘密或原始业务数据；后续实际逐文件内容审阅、明确 allowlist、对比 main，才可 R0.3 独立 checkpoint。预筛不能替代人工/语义审阅；不 stage/upload 或执行恢复脚本。R0.4/5 文件快照已通过，不重复全量备份，后续新增资产另行增量保存。
- [ ] RECOVERY-R0.4/5-R2（历史方案，已被 R3 替代，不再执行）：以 D: 唯一受控本地暂存目录复制全部普通文件（含 .git）、目录及清单，验证源路径/唯一 junction/真实目标目录；不跟随联接打包，目标普通文件在 Testing 中保留一次。F: 7z AES/文件名加密，仅交互输入正式密码；错误密码拒绝、正确密码完整性测试、解压至独立 D: 目录，核验所有文件大小/SHA256、目录清单及加密 manifest hash，再在恢复副本中重建唯一 junction 并核验目标映射到 D:，重扫原项目确认未变化。D 暂存及恢复副本为明文本地数据，不是独立备份，需保护并保留待另行清理批准；不删除原项目或旧证据、不改 DB、不上传、不保证 ACL/ADS/外部依赖或旧数据库恢复。实际 Windows 待执行。
- [x] RECOVERY-R0.4A：只读枚举项目根内 reparse point，使用 lstat/不跟随目标、不递归进入链接，报告相对路径、标签、链接目标（仅本地脱敏）、扫描错误及截断情况，统一 FINAL REPORT。根据实际路径分类决定受控备份策略；禁止直接忽略所有链接、跟随外部目标、删除链接或将排除项冒充完整恢复。必要时保留链接元数据及可重建依赖说明，关键源码/证据不得无依据排除。
- [ ] RECOVERY-R0.4/5 历史加密方案（已被 R3 替代，不再执行）：在已批准 F: 独立盘创建唯一日期/版本的加密本地项目全量文件快照（含 .git、正式源、Development、Testing、Documentation、Tools、已保全61脚本等），源清单 SHA256/大小、7z AES/文件名加密，真实密码仅在 7z 交互输入，不入命令参数/日志/聊天；检查盘身份及空间、文件读取失败及 reparse point 失败即停，不覆盖/删除。验证错误密码拒绝、正确密码 archive test，并在独立 D: 目录解压比对全部文件清单及 SHA256（D 仍同物理主盘，仅用于恢复测试，非独立备份）；清单随加密包保护，归档外仅摘要和包指纹。保留恢复副本，后续清理由用户另批。当前旧B5业务表0，无旧DB可备份；不宣称数据库恢复或生产可恢复；项目外未保全的依赖/其他盘云备份另核对。R0.2C-2 内容安全审核及 R0.3 checkpoint 仍须执行，未审阅不得上传。
- [x] RECOVERY-R0.2C-1B-R2：仅重新执行合成测试，使用局部 ErrorActionPreference Continue 捕获 native stdout/stderr 及退出码，显式验证错误密码拒绝和文件名不可见、正确密码 integrity/AES、独立恢复 SHA256 与大小；唯一新目录，不复用或覆盖失败归档。报告失败阶段/退出码，不输出密码。正式备份密码不得通过命令行传参。此前61/61脚本保全、7z安装不重复。
- [ ] RECOVERY-R0.2C-1B：用无敏感内容的合成测试文件及一次性测试密码，在确认 F: 仍是独立 USB 物理盘后，执行 7z AES-256/文件名加密、错误密码拒绝、正确密码测试、独立恢复文件 SHA256 一致性验证；记录最终报告及测试路径，不使用真实备份密码、不上传、不删除历史文件。测试成功不等于正式备份成功。R0.2C-2 内容安全审核、checkpoint 与真实加密备份仍待执行。
- [x] RECOVERY-R0.2C-1A：只读核验 winget 注册及实际7z.exe路径（64/32位、用户目录、PATH、卸载注册表），核验版本及后续加密自测；不重复复制61个文件，不盲目重装，不执行未审阅恢复脚本。R0.2C-2 内容安全审核及 checkpoint allowlist、独立 F 加密备份和恢复测试仍未完成。
- [ ] RECOVERY-R0.2C-1：安装用户已同意的官方 7-Zip（winget exact package 7zip.7zip，验证实际 exe），将 Downloads 的全部 BTWN Python（预检61个、其中B5 49个）复制到唯一的 Testing/Scripts/Recovered_Downloads_* 目录，逐文件源与副本 SHA256/大小核对，保留原文件、同目录依赖和本地 manifest；不执行这些脚本、不 stage、不上传、不修改旧证据。复制范围包含重复脚本以保留下载目录依赖关系；源文件集合/关键 pin 变化须记录，失败不签核。R0.2C-2 另行内容安全审核及 checkpoint allowlist；未经审阅禁止上传。F 盘独立加密备份及恢复验证仍待执行。
- [x] RECOVERY-R0.2B：只读核对本地两条变更的路径和状态、Downloads B5 脚本与 Testing/Scripts/Development/Patches 的内容哈希重复/独有分类，检查 PATH 中7z及 winget 可用性；未完成实际内容安全审核，不 git pull/reset/clean、不自动安装软件、不覆盖工作树、不向F写入。F 盘及安装 7-Zip 已获用户同意，其他旧 B5 备份不确定；先完成 R0.2B 只读报告，再按工具可用性给出安装或验证步骤。实际备份尚未执行。
- [ ] RECOVERY-R0.2：只读增量归档预检及本地清单；核对本地 Git HEAD、正式工作树与 B5 候选资产、测试脚本和 Downloads 必要脚本；候选不等于审核通过，秘密检查后才可独立 checkpoint。确认 F: 是否可用作加密备份、是否另有旧 B5 备份；核对加密工具可用性、独立恢复路径及密钥保管，未批准前不向 F 写入、不上传。
- [x] RECOVERY-R0（限定开发资产保护签核）：PASS_WITH_EXPLICIT_LIMITS。R3完整文件恢复、批准范围静态审核/索引、R0.3远端独立checkpoint、R2指定新增资产及Git离线恢复、此次交接记录完成。用户批准方案A，52脚本未读而LOCAL_ONLY；未恢复旧DB，未验证项目外依赖/ACL/ADS/实际应用运行，不是V1发布许可。旧备份仍未穷尽搜索、旧B5数据未恢复；数据库事项转入下一阶段，不冒充PASS。
- [x] RECOVERY-R1-PREFLIGHT（限定范围扫描完成，用户报告）：PROJECT/Downloads/Temp/F专用备份四根均存在，54343文件/13606目录，6.49s。36 ZIP（按SHA去重13）目录元数据检查36/36，无直接DB成员/嵌套归档/ZIP检查错误；28个直接DB候选，25 SQLite（25独立指纹）+3 SQL（1独立指纹），三SQL均为B4 11-25历史 `mysql_0008_backup.sql` 24797 bytes，SHA256 `b4e76dc326ed9a5694d98b9d47eb6e14c666f7ecc1178a220bbfcbb73999d509`，最新直接候选为11-26本地SQLite，均未验证为旧B5 MySQL备份。不以文件名证明一致性；2个288-byte 7z对应此前合成加密测试运行目录，未读取内部。1 PermissionError（Temp/LiveUpdateAPI）及2 reparse跳过保留为未检查，不提权、不改权限；已验收R3/R2归档排除。未逐路径对照旧9项原始报告，不宣称全盘/云穷尽，旧备份来源仍可补充；有效B5备份0，兼容性NOT_VALIDATED、恢复NOT_PERFORMED。报告 `Testing/Reports/RECOVERY_R1_PREFLIGHT_20261128_201243_a4cffaae.json` SHA256 `c4449203b21670643f76158b35f00b95015e22f89f8e5cdad4578b4b63cb23e2`（用户报告），新增证据待下一增量保存。未解压/导入/DB写入/Docker变更/删除/执行旧脚本/上传。
- [x] RECOVERY-R1.0-DECISION（用户明确确认）：无其他已知B5备份位置，停止主动重复搜索，授权R1.1设计与预检；保留全部旧容器、卷、数据资产及历史证据。不是穷尽无备份证明，不授权新环境创建、导入、业务写入或删除。
- [x] RECOVERY-R1.1-DESIGN：设计/只读预检限定PASS，最终阶段设计 [v1.1](docs/BTWN_Recovery_R1_Persistent_MySQL_Design_v1.1.md)，保留v1.0初稿。140/140冻结pin、9/9线性迁移及8/8依赖（16 exact+1 EOL）、14/14历史容器及98/98字段、3/3历史镜像、独立F 255.75GiB及7z pin均已核验。新epoch采用 `btwn-r1-<nonce>` 资源族，独立internal bridge及local named volume、无宿主端口、仅DB bootstrap；具体nonce在实施时生成并检查无冲突，先确认Docker数据盘容量、只读检查旧资源指纹。不得伪造旧B4 marker、放宽历史守卫或直接运行旧脚本；R1.3仍需独立迁移入口及0009 helper适配、实际权限/版本核验。R1.1 PASS不等于新库存在/运行或生产许可。
- [x] RECOVERY-R1.2-AUTH：用户批准新epoch DB-only实施，禁止迁移、业务写入、修改旧资源。
- [ ] RECOVERY-R1.2：已创建独立DB，C 15/15 PASS、D4取证、D5限定PASS；凭据整改和备份恢复待验收，正式门禁BLOCKED。
  - [x] R1.2-A/D1/D2：A LIVE_PREFLIGHT FAIL；D1定位缺省Tmpfs字段（152/163 PASS、11组合FAIL、126单项PASS）；D2修正。无新资源。
  - [x] R1.2-B rev02：首次密码输入校验FAIL无创建；第二次新网络/卷/容器创建，TCP readiness FAIL；保留资源，15/1/10。
  - [x] R1.2-D3/C：Socket PASS，TCP1130；C15/15 PASS，MySQL8.0.46、utf8mb4/0900_bin、READ COMMITTED、strict mode、root localhost、0业务表；旧受检状态不变，重启/恢复未测。
  - [x] R1.2-D4：7/7取证、3/3 labels、FK 1/1、8 warnings/0 errors；C67.89GiB（位置用户报告）、虚拟952.04GiB；创建前容量未查；Docker Env凭据偏差。
  - [x] R1.2-D5：方案B用户确认；R1无密码负测FAIL，R2确认--no-login-paths不支持，修正后1045/using password NO PASS；F独立USB、Volume唯一引用；R3静态审查/bash -n通过，用户确认D5限定PASS；secret-free startup未实测。
  - [x] D6.1-AUTH：用户批准独立备份/隔离恢复，不修改或停止源/旧库、不替换/轮换/迁移/业务写入。
  - [x] D6.1.1–3：源身份/独占、F NTFS独立磁盘/容量/ACL实际写读、配置账户取证PASS。
  - [!] D6.1-A-R1：20261128_220459_7cf5e0c0 BUSINESS_DATABASE_BACKUP FAIL exit7；business_database.sql 0B；5取证文件保留；SQL最终复核未执行，Docker清单不变。
  - [x] D6.1-A-D1：DIAGNOSTIC_COMPLETE，mysqldump8.0.46，base help0、connect-timeout only7、original full7、corrected full0；根因确认，未连接DB/备份；36.69s，最后重复粘贴不计新执行。
  - [x] RESUME-01/02：11-30 恢复检查，15/15 容器身份、1卷/10网；全部 exited，R1 exit0，旧B5 DB exit137、OOM false；具体停止原因未证实；五个R2产物均无。
  - [x] RESUME-03-D1：原配置断言 FAIL；5/5 map fixture，PortBindings空对象布尔误报证实；修正PASS，卷存在/独占、内部网络、0成员；文件内容未检查。
  - [x] RESUME-04A.1-AUTH：用户批准停止状态物理冷备份设计与只读预检；不创建/启动容器、不修改Volume或历史资源。
  - [!] RESUME-04A.1 R1：20261130_210307_5e75c2d3，STORAGE_AND_CONFIGURATION 启动参数断言 FAIL；3/3历史pin、15/15身份、mount/volume/独占/network PASS；清单不变。
  - [x] RESUME-04A.1-D1 启动参数局部修复：6/6自测，原1个嵌套数组归一化为4个参数，全4项精确一致、无额外/重复参数；CJ-LL-012 RESOLVED_SCOPED。
  - [!] RESUME-04A.1-D1 整体 FAIL_STOPPED：STARTUP_OPTION_DIAGNOSIS，Docker read-only command failed: container；ownership labels 未验证，shutdown/image/disk未执行，20.76s，清单不变；CJ-LL-013 OPEN。
  - [x] RESUME-04A.1-D2 标签局部修复：原 template exit64/GO_TEMPLATE_ERROR 复现，JSON替代3/3 exit0/标签匹配；CJ-LL-013 RESOLVED_SCOPED，底层argv引号原因未证实。
  - [x] D2 其余取证：MySQL最后5分钟2行/关闭完成标记/0 ERROR；固定linux amd64镜像、唯一声明/var/lib/mysql、配置层受检变更0；F 255.75GiB、C65.85GiB、独立USB NTFS/旧ACL PASS；源文件一致性、TAR、实际大小及VHDX映射未验证。
  - [!] RESUME-04A.1-D2 整体 FAIL_STOPPED：FINAL_INVENTORY=CHANGED，复合断言未分项，37.96s；脚本报告无资源变更，外部变化或比较误判未排除；CJ-LL-014 OPEN。
  - [x] RESUME-04A.1-D3：DIAGNOSTIC_COMPLETE，7/7 fixtures、历史pin、初始/最终基线PASS；15/1/10/5四类资源各0增减、0运行；源停止状态及时间戳精确匹配；原JSON、语义集合、源状态均相等，3.54s。CJ-LL-014 NOT_REPRODUCED，D2原快照缺失、根因未知，历史FAIL保留。
  - [x] RESUME-04A.1-GATE：PASS_WITH_EXPLICIT_LIMITS，owner 2026-11-30确认接受D2历史FAIL根因未明限制；当前D3基线PASS。TAR运行、实际源尺寸、新ACL写入、物理归档与恢复尚未验证。
  - [x] RESUME-04A.2-AUTH：owner批准仅创建独立备份工具容器及F盘文件、以只读方式访问源Volume；禁止启动原MySQL/历史容器、修改源卷、迁移、轮换、业务写入。物理恢复另批。
  - [!] RESUME-04A.2-A R1：run 20261130_213035_f289dcc3，SOURCE_GUARD/HELPER_CREATED PASS，helper btwn-r1-c8be371179f1-cold-fixture-20261130_213035_f289dcc3 / 9fd9e6f48607e16f78f8b2b73434653896abdd941164889134f0e08c2b9e0ce8；HELPER_ISOLATION FAIL，最终NETWORKS_MATCH=false，其余分项true；16容器/1卷/10网/5镜像，源状态未变，未请求启动helper，TAR未执行；5.76s，CJ-LL-015 OPEN。
  - [!] RESUME-04A.2-A-D1：当前10个网络ID双查询一致，源状态初始一致，7条命令exit0无stderr；历史完整网络基线不可用；HELPER_HOST_CONFIG前guard拒绝合法含空格模板，EXISTING_HELPER_REVIEW FAIL_STOPPED，0.56s；最终快照、隔离及事件未执行。CJ-LL-015 OPEN、CJ-LL-016 DIAGNOSED。
  - [x] RESUME-04A.2-A-D2：DIAGNOSTIC_COMPLETE，7/7编码fixture、JSON实际查询exit0无stderr，16容器/10网络固定ID，helper21项metadata=true，fixture SHA256 3766da5f1345c62fde979b262cc6d3ba4256c5ff8c7c8e9f1c078f53aa1ad358 /3073 bytes，网络隔离PASS，6组资源比较MATCH=true、源状态不变，1.90s；CJ-LL-016 RESOLVED_SCOPED，CJ-LL-015 NOT_REPRODUCED且历史根因开放。
  - [!] RESUME-04A.2-A-R2：prestart基线/隔离/hash PASS，固定helper运行合成fixture，CJ_MISSING_TOOL=cmp，exit20，exited|20|false，TAR/restore未执行；final Network ID 10→10但旧2cfcba8079ff3ff454f68d5a3d6f878607f3d7a6f9d6562d34070ddfcbacb532移除、新4e5c965c3743f9388dd38de32867fda9fca1db4a8fcb29ac5c77293904fae713新增；其余资源比较及源状态不变，4.99s。CJ-LL-015 OPEN、CJ-LL-017 DIAGNOSED。
  - [x] RESUME-04A.2-A-D3：DIAGNOSTIC_COMPLETE / 限定取证PASS，6/6 comparator、3/3 encoder，16/16容器、1卷、5镜像、10网双查询，其他九网ID在，旧bridge exit1 NOT_FOUND、新ID确认bridge/local/noninternal/0成员，created 2026-11-30T21:50:31.264340546Z，R1内网身份/隔离PASS，全部当前网成员0，5组最终比较一致，源及helper状态未变。NETWORK_EVENTS timeout，历史证据不完整（CJ-LL-018）；17.29s，CJ-LL-015底层根因OPEN。基线V1.1补充证据，未批准候选。
  - [x] RESUME-04A.2-A-D3-GATE：owner 2026-11-30批准限定通过、接受底层触发原因未明/历史事件缺失；仅默认bridge pin替换，旧值保留；V1.2 active_keys固定10网，仍须实测核对，后续差异必须停止。
  - [!] RESUME-04A.2-A-D4首次运行：20261130_221150_8ca906ab，REGISTRY_VERIFICATION，Baseline registry file not found，FAIL_STOPPED，0s，COMMAND_RECORDS空、无创建/启动请求，资源清单未测，TAR未执行。CJ-LL-019 DIAGNOSED。
  - [x] RESUME-04A.2-A-D4-PREP：PREP_COMPLETE / COMPLETE，6.57s；固定Git commit fetch、blob提取与自测PASS，c8c6af0ec6e414f0517d003d233ce213c9e7bab7实际匹配；V1.2/86记录/10有效网，LOCAL_FILE_CREATED=true，0 Docker命令，无数据库读写；CJ-LL-019 RESOLVED_SCOPED，原FAIL保留；其他异常分支未实测。
  - [!] RESUME-04A.2-A-D4-R2：20261130_221911_a7561718，registry/历史pin/source/原10网/encoder PASS，CREATE_HELPER exit0，btwn-cold-dependency-20261130_221911_a7561718 / 4767e5ca16627ee208604f66f8ce2b61aaac5b9bd05761d9c2daa01f6676ca67，created未启动，probe SHA256 b71ceb10608c596f944928e450b63fa6db9cf0fe3b80ff8cc16c09330b7a96f5；创建与最终比较均Networks移除4e5c965c3743f9388dd38de32867fda9fca1db4a8fcb29ac5c77293904fae713、新增607e4e11c10b192455ad62ff58d5052f0e924dedd7408efa19757654f598ea8e，其余分项MATCH，5.87s，FAIL_STOPPED。工具未执行，CJ-LL-015 OPEN，CJ-LL-019文件复测PASS。
  - [!] RESUME-04A.2-A-D4-D1：第三代607e4e11...a8e确认bridge/local/noninternal/default_bridge=true/0成员，旧ID NOT_FOUND，其余9网及全部网络0成员，helper 19/20配置检查true，SCRIPT_HASH_MATCH=true，MOUNTS_SAFE=false，实际mount结构未输出；8组最终资源MATCH，4.04s，FAIL_STOPPED；CJ-LL-015/020 OPEN。
  - [x] RESUME-04A.2-A-D4-D2：DIAGNOSTIC_COMPLETE，10/10 mount fixture PASS，实际[]原解析1项/嵌套1项/false；修订及独立查询0项/true且一致，tmpfs配置及无host资源true，ARRAY_SHAPE_FALSE_POSITIVE_CONFIRMED；精确17容器/1卷/10候选网/5镜像，八组最终比较MATCH，3.49s；CJ-LL-020 RESOLVED_SCOPED，原FAIL保留。
  - [x] RESUME-04A.2-A-D4-GATE：owner 2026-11-30批准第三代bridge与D4-R3专用限定策略（registry V1.6）；仅现有合成helper start/attach，其他9网及所有受保护资源不变，默认bridge最多一次观测ID替换且配置/成员严格一致，保留差异、事后审核，不自动换pin。底层原因未明。
  - [!] RESUME-04A.2-A-D4-R3：registry V1.6 integrity PASS，REGISTRY_VERIFICATION Invalid registry record: HISTORICAL_API_IMAGE，1.77s，无Docker命令/快照，helper未请求启动；全合同核查两镜像历史状态不符合，CJ-LL-021 DIAGNOSED/FIX_PREPARED。
  - [x] RESUME-04A.2-A-D4-R3-R2：20261130_224406_4b708434，9.07s，DIAGNOSTIC_COMPLETE_WITH_NETWORK_TRANSITION，21/21合同、24/24 fixture、20/20隔离、23/23依赖取证、18/18核心工具及16/16核心能力PASS，GNU tar1.34，helper exited0。cmp替代hash正负向PASS，ACL/XATTR/SELinux未测试。017/021 RESOLVED_SCOPED；默认bridge 607e4e11c10b192455ad62ff58d5052f0e924dedd7408efa19757654f598ea8e -> 1ae167366f8caef9ebaa8464db306b749e138df07a79aed1caa91367e13db279，旧ID NOT_FOUND，三配置hash一致、其余9网及16保护容器状态不变、17容器/1卷/5镜像一致，最终限定审核。无源卷访问/备份/恢复。
  - [x] RESUME-04A.2-A-D4-RESULT-GATE：owner 2026-11-30接受D4核心能力限定结果与ACL/XATTR/SELinux未验证、bridge根因未明限制，批准第四代bridge为准备基线，第三代保留历史；D4单次授权消耗，实际操作另批。
  - [x] RESUME-04A.2-A-R3-P1：正式TAR/元数据验收方案V1.0已准备，复用D4证据、追加二进制传输/损坏拒绝/独立元数据覆盖；仅文档，无实际执行。
  - [ ] **RESUME-04A.2-A-R3-P2（当前）**：准备完整runner、离线fixture、核对全部registry消费合同及能力，固定候选脚本hash后另审；不创建/启动/删除容器、不访问源卷、不安装/拉取。
  - [ ] RESUME-04A.2-A-R3-GATE / RUN：owner另批新合成helper及精确create/start窗口、二进制合成输出与网络策略后才执行；现有两helper禁止启动；ACL/XATTR/SELinux按方案单独取证，不能自动视为PASS。
  - [ ] RESUME-04A.2-B：独立F盘受保护新目录、容量及写入回读。
  - [ ] RESUME-04A.2-C/D：只读源卷工具容器，启动前核验独占、RO/nocopy、无匿名卷和网络；测量源文件及容量。
  - [ ] RESUME-04A.2-E/F/G：文件级manifest、物理TAR归档、源保护及结果验收；保留全部失败文件/容器。
  - [ ] RESUME-04A.3：归档完整性签核，待实施证据。
  - [ ] RESUME-04A.4：独立物理恢复验证 NOT_AUTHORIZED；原库启动04B仍另批。
  - [ ] RESUME-04B / 05：原R1启动另批，之后核对数据库配置及账户基线；当前禁止启动源/旧容器。
  - [ ] D6.1-A-R2：PREPARED/NOT_VERIFIED，11-30 检查五项产物均不存在；源库已停止，等待 RESUME-04A 冷备份/恢复、04B 启动另批及 RESUME-05 基线后才运行。保留失败证据并验证 manifest/SHA。
  - [ ] D6.1-B：已授权，待R2通过；隔离新卷/网络/容器、同镜像，实际恢复配置/业务schema/账户；不直接覆盖mysql系统表。
  - [ ] D6.1-GATE：BLOCKED，实际独立恢复及源保护待通过。
  - [ ] D6.2–D6.8：NOT_AUTHORIZED；容器替换/密码轮换另批，不双实例共享卷、不停历史资源。
  - [ ] D7 / R1.2-GATE：BLOCKED；整改后安全回归及正式签核。
  - [ ] R1.3–R1.7：NOT_AUTHORIZED；迁移、持久性、备份恢复、安全回归、新业务基线。
  - [ ] 日终补齐：R1新增本机脚本/证据盘点和审核checkpoint、F增量备份及实际DB恢复；RA-001–036候选按RDC-STD-001/002/003核验/收录，禁止上传真实凭据/SQL。
- [x] RECOVERY-R1.1-PREFLIGHT-R1（用户报告，执行完成但验收有缺项）：PREFLIGHT_READY_FOR_DESIGN_REVIEW，140/140冻结源码、prefilter pin及checkpoint PASS，8关键文件存在、9迁移文件（未执行），本地Linux Docker 29.9.3；旧容器仅2/6核验（B5 DB running、B4 DB exited，均tmpfs，无发布端口），四API/proxy RuntimeError未核验，不能判定已删除；MySQL固定镜像本地可用，其他镜像未核验，volume0/network9；F独立USB NTFS 255.75GiB、7z pin PASS。5.17s，报告 `Testing/Reports/RECOVERY_R1_1_PREFLIGHT_20261128_203351_c3414c7d.json` SHA256 `2b5a267605412aea384cb02ba6457e33857b570db5a25064888965bf16360ee7`（用户报告），新增证据待增量。无容器/卷/网络变更、DB查询/写入、旧脚本执行或源码修改。
- [x] RECOVERY-R1.1-PREFLIGHT-DIAG（用户报告，诊断完成、容器详情缺项）：DIAGNOSTIC_COMPLETE，前报告及初筛pin PASS，14/14相关容器列举，6/6预期ID唯一匹配；B5三核心running，B4三核心exited，其他八保留。详细inspect仅3/14 PASS（三MySQL均tmpfs），11/14 RuntimeError未定位，不能判定容器丢失或镜像不存在；MySQL固定镜像可用，volume0/network9。9迁移原字节/AST/线性revision PASS，head 0009_g01_unlink_lifecycle；8依赖原pin PASS，7 exact + requirements-mysql仅EOL，合计16/17 exact、1 EOL、0内容差异；env及MySQL helper旧B4 guard存在。1.83s，报告 `Testing/Reports/RECOVERY_R1_1_DIAG_20261128_204125_9d8c48d1.json` SHA256 `83ca15e773d2415fcccfd86a45a457a014881716516aae9b905f4a3db9489799`（用户报告），待增量。无Docker变更/DB查询写入/迁移执行/源码修改。
- [x] RECOVERY-R1.1-INSPECT-FIELDS（用户报告）：FIELD_INSPECTION_COMPLETE，14/14旧容器ID/name，98/98字段、0错误；3/3引用历史镜像本地可用（MySQL `sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b`、API `sha256:902451100580c2614a487eaeac218ef0f84fec4f03b6f8dfef5ef325c0825dc0`、proxy `sha256:8eb04fe3b385090e9aa02961f77398ad09b6bf33ab07f6669a5bb7acce22c0d3`），本地镜像共5；B5 API/DB/proxy running，B4三核心及其他8 exited；B5 proxy loopback7141→8080，B4历史配置7140，另历史18069；3个MySQL均tmpfs。B5 API有bind /app/app，镜像可用不等于最新源码已部署。原容器/卷/网络清单unchanged，5.51s。报告 `Testing/Reports/RECOVERY_R1_1_INSPECT_FIELDS_20261128_205012_a8b75ff2.json` SHA256 `01a646e0caea61ea266261b3948e25f99e958cb1fc36e064f04ec4f618e784c8`（用户报告，待增量）。逐字段成功解决前组合查询失败，具体原始stderr未取得，根因未确定但非新DB-only实施阻塞。无Docker变更/exec/DB查询写入/镜像下载。
- [ ] E5D.6–E5D.7：新关系 ID/成员与原关系独立；按冻结契约及基线验证新旧 Case、邀请、Love Bank、旧异步响应及缓存隔离、新 Case 功能、逐行数据保护及正式签核；双方同账户重绑与跨账户隔离按契约覆盖。保留旧关系数据，不做物理删除。
- [ ] E5E 最终回归：未绑定/绑定/paused/解绑/重绑状态机、前后台刷新、设备切换、会话撤销、真实账户身份一致性、双方 Case 操作；完成 E4C 限定事项。审查 BUG-001 根因或有效防护范围，OBS-001 正常无绑定契约与 UI 处理；复现/负向证据和不能证明的事项分开，独立签核两问题。
- [ ] G01 其他终态：拒绝、取消、过期、安全退出、重复 accept/终态重放、冲突 idempotency key、并发申请/响应、身份复验过期/失效及恢复；明确 120 秒等时效以批准契约为准，不把单次接受成功当作全路径 PASS。
- [ ] 前端缓存/状态：真实双端解绑、登出、账户切换后立即清理本地私密 UI 和过期异步响应，后台恢复与刷新，提示不暴露私密标题；轮询不等同实时推送，已发送/复制的数据不可撤回。
- [ ] B5.2 正式闭环，生成精确证据索引；未执行测试保持 OPEN。

### P0 — B5.3 隐私传输、锁资源、弱网与写入幂等

- [ ] 统一 F02/G01 锁顺序、事务、授权、ASGI 响应生命周期与 supervisor；以最终精确候选审查 12 私密 GET、9 私密写（以原 TODO 计数为基线，最终路由矩阵需核对），覆盖 pause/unlink/rebind、旧 ID、私人反馈、不同会话/关系的竞态。
- [ ] 真传输层断连、慢客户端/发送超时、非合作取消、ASGI 等锁取消、worker/连接池耗尽、反向代理/TLS、操作系统退出和 supervisor 故障；验证取消任务与锁清理、无迟到私密响应、无事件循环阻塞；确定单 worker 容量及是否支持多 worker。不能声称网络字节送达和事务提交具有原子性。
- [ ] 原 18766 双 POST/ACK 丢失：真实弱网、断网/重连、重复点击、请求落库但响应丢失、重复 payload/不同 payload key；覆盖创建决策/提案/建议/结果/确认/异议/修订/反馈/解绑等适用写路径。确保无重复状态或 Love Bank 计数，UI 正确恢复，明确幂等键持久化、重试与冲突规则。
- [ ] 输入验证、错误状态、安全分流、限流、IDOR、异常恢复；针对私密响应不泄露信息的回归。
- [ ] 由独立审计正式签核 G02_S2_P0_OPEN / F5C2_READ_TIMING_RISK_OPEN；先前隔离候选测试不是最终安装及生产接受。

### P0 — B5.4 共同账户/数据生命周期设计（先设计再实现）

- [ ] 建立数据目录及所有权/可见性矩阵：用户身份、会话、关系、邀请、Case、双方提案/约束、推荐、结果、确认/异议/修订、私人反馈、爱情银行、审计/幂等记录、缓存及备份。
- [ ] 定义 active/paused/unlinked/rebound/deletion-requested/deleted 等实际产品状态下的本人权利、共享记录的保留/匿名化/删除/导出、伴侣权益、例外与错误行为；区分解绑、退出登录、注销。
- [ ] 明确关系终止后旧数据访问规则与重绑隔离；私人反馈仅本人可见、不计入推荐权重；定义冲突/并发、权限校验、迁移、审计与 UI 通知。明确用户数据权利与可实现的保留策略，先审批契约。

### P0 — B5.5 G02 账户注销（不是 G02-S2）

- [ ] 设计真实用户可发现的注销入口、近期身份复验、不可逆/可恢复边界、二次确认与防误触。
- [ ] 实现服务端授权、注销状态机、撤销所有适用会话、禁止旧 Bearer/旧账号上下文继续访问、与活跃关系/待处理申请/并发写入的终止策略。
- [ ] 设计伴侣通知与共享记录策略、异常/中断/重试及最小审计证据；不替用户删除其伴侣数据，具体以 B5.4 签核为准。
- [ ] 前后端 + schema migration + 隔离 MySQL 及双端实机验收，覆盖跨账号、旧令牌、幂等、并发、重新登录和恢复限制。

### P0 — B5.6 G03 本人数据导出

- [ ] 定义导出范围、字段格式（机器可读、适用时可读说明）、版本、近期认证及授权；只含本人有权取得的数据，不泄露伴侣私人满意度/反馈/身份秘密。
- [ ] 实现受控生成、下载、有效期、失败重试、访问控制和临时文件清除；明确离线/注销并发的行为。
- [ ] 验证空数据、历史关系、两次重绑、双方交叉导出、泄露扫描、备份与日志最小化，实机 UI 及正式流程。

### P0 — B5.7 G04 删除、匿名化、留存

- [ ] 依据 B5.4 设计记录级保留矩阵、触发条件、明确期限、共同数据例外及备份恢复后的再次执行；解绑不等于物理删除。
- [ ] 实现受控删除/匿名化任务或实际批准机制、最小权限、幂等、失败/重试、记录完整性和审计，不泄露被删除内容。
- [ ] 数据库约束、缓存/导出副本、审计记录、备份轮换及恢复防复活演练；检查无孤儿行、权限泄露、误删伴侣数据。正式 MySQL schema 和 migration 单独批准。

### P0 — B5.8 G05 隐私政策、协议及产品告知

- [ ] 中文用户协议、隐私政策、数据收集/用途/第三方/保留期限/权利/注销/导出/投诉渠道，按实际功能及目标平台核实；需要时专业合规审核。
- [ ] 微信登录授权、近期认证、解绑/安全退出、私密反馈、推荐与 safety_support 的限制；不把规则推荐描述为专业判断或 AI 裁定。
- [ ] 首次使用/设置/注销/导出入口的用户告知、授权撤回和政策版本管理；核对实际实现与声明一致、最小化收集、微信平台要求。已发送信息不可撤回边界明确。

### P0 — B5.9 最终功能集成与真实 E2E

- [ ] F01–F12 按正式原始需求/验收表逐项核对，不根据历史约 93% 推定通过。真实双微信双设备：登录/邀请/绑定、独立提案/理由/约束、随机建议与 safety_support、结果、双方确认/异议、修订、反馈保密、Love Bank、历史读取、退出/解绑/重绑、注销/导出/删除。
- [ ] 区分 completed 与 mutually_confirmed；仅当前双方确认结果计入 Love Bank 一次；修订 CAS/反馈归档/建议仅一次持久化；并发、弱网、越权、边界输入、无绑定、过期凭证、恢复及回归。
- [ ] 真机跨系统/前后台/低网速、错误/加载/空状态、无障碍与小屏体验，检查日志泄露、接口延迟/资源阈值、构建可复现、数据库一致性。测试失败须原样归档，修正后独立重验。
- [ ] 独立审查 B5 各证据的准确范围、签核条件与剩余风险；冻结 RC 源码、依赖、迁移和 payload 哈希。

### P0 — B5.10 Git、资产归档与候选版本发布准备

- [ ] B5 完成后独立审查 worktree/候选 diff、与 main 当前文档协调、秘密扫描、未追踪数据隔离、CI、授权 commit/push；分离业务源、文档、可复用工具、敏感本地证据。
- [ ] 按 CJ-STD-001 保存版本/脚本/日志/输入与哈希，附证据索引和受限说明；将批准的可复用工具归档到资产库，独立接受验证仍需执行。不得覆盖旧 R1/R2/失败运行。
- [ ] 仅在得到授权且最终候选/回归通过后合并业务代码；不以更新 TODO 当作代码合并、迁移或发行授权。

### P0 — 跨 B5 的生产基础设施、迁移与上线签核

以下为继承的全局发布门禁，和 B5 工作并行规划，但未恢复正式后续里程碑编号，不自行命名 B6 等。

- [ ] 确认生产架构（历史候选微信云托管 FastAPI + MySQL 8.0），域名/TLS、网络隔离、认证/密钥轮换、环境分离、最小权限、日志脱敏、CI/CD 权限和构建/依赖锁定；容量及成本，告警/监控/健康探针及应急手册。
- [ ] 最终 MySQL schema/约束、READ COMMITTED、Alembic/migration CLI、镜像及运行模式审查；0009 迁移启用必须单独批准，确认旧保护和正式 API 注册状态。真实数据迁移适用时 SQLite→MySQL，记录数/哈希/约束校验、停写及流量隔离、恢复/回滚计划、备份加密及实际灾备演练。
- [ ] 发行版本与候选环境一一对应，生产等价 staging 真实 HTTPS 全量回归；生产变更审批前不得接触正式数据库；发布后最小健康检查、故障回滚与数据不丢失演练。
- [ ] 微信平台资质/备案（适用时）、隐私及合规审查、合法测试账号、真实审核、内测/灰度、版本号与发布说明、客服/投诉及安全事件渠道；审批与运行手册。
- [ ] 最终 GO/NO-GO：全部 P0 关闭，精确 commit/build/migration/配置/测试清单、剩余 P1 风险明确签核、恢复与回滚可执行、发布责任人批准。未满足任何 P0 一律 NO-GO。

## 9. 发行范围与优先级

V1：低风险伴侣共同决策，独立表达、共同确认、隐私与安全优先。优先处理 P0 真实权限隔离 → E5D/E5E → B5.3 → B5.4–B5.8 → B5.9 → B5.10 / 生产及平台门禁；可并行准备设计，不提前改动当前冻结测试环境。P1 产品体验、文案、无障碍、运维和可维护性按最终风险签核安排。猫咪法庭、挑战、情侣空间、照片墙、订阅/买断均 V2+，不为 V1 追加范围。

## 10. 证据管理与同步

### 每日开发结束强制交接（CJ-STD-001 v1.2，2026-11-28 起）

项目负责人确认：每天开发结束执行下列五项，独立记录结果，不以文档提交替代备份。详见 [CJ-STD-001 §7](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md#7-mandatory-daily-closeout--每日开发结束强制交接)。

- [ ] 更新主 TODOLIST 并核验 main 回读。
- [ ] 生成 Daily Handover，记录实测证据、未完成事项和下一步恢复命令，并核验提交。
- [ ] 审核新增源码及脚本，保存至独立 GitHub checkpoint 分支，核验远端 commit 与文件清单；不合并 main。
- [ ] 对本地开发目录、测试证据及必要的一致性数据库备份进行独立不加密备份（F: USB，CJ-STD-001 v1.2）；不上传原始私密数据至 Git，保持磁盘物理安全。
- [ ] 核对文件清单、大小、SHA256、解密及隔离恢复结果；不能仅凭 hash 相同就声称数据库可恢复；不加密模式下无需解密，仍需实际恢复验证。

以上为每日重复验收模板，不是五项已经完成的历史记录；每份 Daily Handover 记录 PASS/PENDING/FAIL 或有依据的 NO_CHANGE/N/A。任何未完成项均列出原因和下一步。正常关机不等于交接 COMPLETE。

**首次补齐（2026-11-27 日终遗留，2026-11-28 执行）：**
- [x] 11-27 主 TODO、日终 Handover 已提交并回读通过（e372616）。
- [ ] B5 增量归档只读审计：检查本地 Development/Testing/Scripts/Downloads 必要成果和已有远端文件，列出待审核、已归档、仅本地及排除项。
- [ ] 建立经审核的 B5 独立 checkpoint 分支并核验；尚未确认本地实际文件清单，不提前签核。
- [x] F: 独立不加密项目文件快照及实际恢复验证 R3 PASS（11-28）；旧 B5 数据库已清空，数据库备份/恢复未执行，不计作数据库 PASS。

恢复顺序（11-28 R1预检后修订）：旧B5 tmpfs已重初始化、0业务表 → R0资产保护限定PASS → R1-PREFLIGHT限定范围未发现有效旧B5备份 → 用户确认其他来源及新epoch设计授权 → 独立持久库及备份/恢复验收 → 必要真实业务回归、新E5D.6A基线 → 另行安排E5D.6B写入。旧证据与发布阻塞不变。

- **最新交接**：[2026-11-28 EOD](docs/BTWN_V1_0_Daily_Handover_2026-11-28_EOD.md)；[历史交接归档](archive/handover/README.md)。DAILY_CLOSEOUT INCOMPLETE；R0文件/Git限定PASS，R1备份R1 FAIL，R2及实际恢复未验收。

- [原 TODO 逐字归档](archive/todolist/TODOLIST_2026-11-27_pre-E5C-access-update.md) / [归档索引](archive/todolist/README.md) / [11-27 早期交接](archive/handover/BTWN_V1_0_Daily_Handover_2026-11-27.md) / [11-26 交接](archive/handover/BTWN_V1_0_Daily_Handover_2026-11-26.md) / [CJ-STD-001](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)。
- README / 早期 handover 的日期与阶段为历史快照，最新状态以本主 TODO 为准；后续文档同步时统一日期与 gate。
- 保存脚本至 Development/Patches 或 Testing/Scripts，执行证据至 Testing/Runs、Reports、Evidence；Downloads/Temp 非最终存储。旧失败及原始文件不可覆盖，敏感本地证据不进入 Git。
- 日终本轮仅新增 EOD handover、更新主 TODO、旧版原文归档和索引；未修改应用代码、未合并 B5、未运行数据库/微信/API、未部署。跨对话部分证据未完全恢复，后续补录不能倒填 PASS。
- 下一次恢复入口：2026-11-30 EOD交接，先只读复核重启后资源及补齐日终保护事项，再RESUME-04A.2-A-R3-P2离线准备；实际执行尚未授权，D6.1-A-R2/E5D.6A BLOCKED。

**当前：R0_ASSET_PROTECTION_PASS_WITH_EXPLICIT_LIMITS | R1_1_DESIGN_PREFLIGHT_PASS_WITH_LIMITS | R1_2_C_15_OF_15_PASS | D4_EVIDENCE_COLLECTED | D5_PASS_WITH_EXPLICIT_LIMITS | D6_1_A_R1_FAIL | D6_1_A_D1_UNSUPPORTED_CONNECT_TIMEOUT_CONFIRMED | RESUME_03_D1_PASS | RESUME_04A_1_D1_STARTUP_OPTIONS_PASS | RESUME_04A_1_D1_LABEL_COMMAND_FAIL | RESUME_04A_1_D2_LABEL_PASS | RESUME_04A_1_D2_FINAL_INVENTORY_FAIL | RESUME_04A_1_D3_PASS | CJ_LL_014_NOT_REPRODUCED_ROOT_CAUSE_OPEN | RESUME_04A_1_GATE_PASS_WITH_EXPLICIT_LIMITS | RESUME_04A_2_AUTHORIZED | RESUME_04A_2_A_FAIL_NETWORK_SET | CJ_LL_015_OPEN | RESUME_04A_2_A_D1_NETWORK_QUERY_PASS_GUARD_FAIL | CJ_LL_016_DIAGNOSED | RESUME_04A_2_A_D2_PASS | CJ_LL_015_NOT_REPRODUCED_ROOT_CAUSE_OPEN | CJ_LL_016_RESOLVED_SCOPED | RESUME_04A_2_A_R2_FAIL_MISSING_CMP_AND_NETWORK_DELTA | CJ_LL_015_REOPENED | CJ_LL_017_RESOLVED_SCOPED | RESUME_04A_2_A_D3_DIAGNOSTIC_COMPLETE | CJ_LL_015_BRIDGE_DELTA_CONFIRMED_TRIGGER_OPEN | CJ_LL_018_EVENT_TIMEOUT_OPEN | RESUME_04A_2_A_D3_GATE_PASS_WITH_LIMITS | RESUME_04A_2_A_D4_REGISTRY_MISSING_FAIL | CJ_LL_019_RESOLVED_SCOPED | RESUME_04A_2_A_D4_PREP_PASS | RESUME_04A_2_A_D4_R2_FAIL_NETWORK_DELTA | RESUME_04A_2_A_D4_D1_FAIL_MOUNTS | CJ_LL_020_RESOLVED_SCOPED | RESUME_04A_2_A_D4_D2_PASS | RESUME_04A_2_A_D4_GATE_PASS_WITH_LIMITS | RESUME_04A_2_A_D4_R3_FAIL_REGISTRY_CONTRACT | CJ_LL_021_RESOLVED_SCOPED | RESUME_04A_2_A_D4_R3_R2_CORE_PASS_CONDITIONAL_NETWORK | RESUME_04A_2_A_D4_RESULT_GATE_PASS_WITH_LIMITS | RESUME_04A_2_A_R3_P1_DESIGN_PREPARED | RESUME_04A_2_A_R3_P2_PENDING | CJ_STD_001_V1_4_ACTIVE | BASELINE_V1_9_PREPARATION_ONLY | D6_1_A_R2_BLOCKED | D6_1_RESTORE_NOT_EXECUTED | DAILY_CLOSEOUT_INCOMPLETE | R1_2_FORMAL_GATE_BLOCKED | E5D_6A_BLOCKED | G02_S2_P0_OPEN | F5C2_READ_TIMING_RISK_OPEN | V1_NO_GO.**


## 日终工作流规则（2026-11-28 用户确认）
每日结束生成最新Handover，旧原文无损归档，保留跳转；先唯一主TODO再执行，逐步更新、新想法插入相应步骤、保留失败与验收范围；复用资产按RDC-STD-001/002/003收录，不降低CJ-STD-001 v1.2五项日终门禁。原主TODO：[本次前快照](archive/todolist/TODOLIST_2026-11-28_pre-R1-D6-1-EOD.md)。


## 报错及经验台账维护（2026-11-30 用户确认）
- [x] 建立唯一 [LESSONS_LEARNED.md](docs/LESSONS_LEARNED.md)，首次回填13条近期故障/风险；每次出错登记，修复后补根因、修改、实际复测、残余风险与预防规则；同一问题追加时间线，不覆盖历史。每日交接对齐台账，未验收不关闭；可复用候选按RDC-STD-001/002/003独立审核后收录。
- [x] CJ-LL-013 标签限定修复，原template exit64及JSON 3/3实测记录；底层引号原因未证实。
- [x] CJ-LL-014 D3当前基线与分项比较通过，NOT_REPRODUCED；D2历史根因开放，非修复关闭。RA-052/053项目范围实测通过，RA-037–053公共库独立审核/上传未完成。
- 本次更新前主TODO原文：[归档](archive/todolist/TODOLIST_2026-11-30_pre-lessons-learned.md)。

- [ ] CJ-LL-015：第二次默认bridge替换确认，owner批准第三代基线及D4专用限定策略；底层原因未知，其他任务不适用，禁止自动升格新值。

- [x] CJ-LL-016：受控参数编码修复，7/7 fixture及真实HostConfig JSON查询PASS，RA-060项目范围PASS；RA-054–057及通用资产独立验收仍待完成。

- [x] Owner 2026-11-30确认：CJ-STD-001 v1.3 §9.1 每次开发/脚本/测试/重试前读取最新main Lessons Learned及相关标准，记录版本commit、适用ID、预防措施及风险；§9.2 报错即时更新台账，修复后补根因、方案、实际复测及预防；同一ID复发追加，不覆盖原FAIL，远端回读核验；未同步阻塞正常重试。每日核对纳入原五项日终第1项。
- [ ] CJ-LL-017：cmp command -v 缺失，exit20，后续依赖未测；RA-061/062候选，完整工具能力与替代fixture待实际复测。

## 基线信息登记库（2026-11-30 owner确认）
- [x] 新建唯一 [BASELINE_REGISTRY.json](docs/BASELINE_REGISTRY.json) V1.0，首轮6份核心文档去重77个64位标识（61 SHA256、2容器ID、3镜像ID、11网络ID），加4个Git对象引用及5项其他引用共86条。非全历史/本地磁盘穷尽盘点；未重新实测本机对象。源文件和历史报告保留。
- [x] [CJ-STD-001 v1.4 §10](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md) 生效：每次使用固定值前读取最新登记库，按key/type/status/source核验并记录 BASELINE_PRECHECK；新值/变更/废弃即时更新、保留历史及批准依据、main回读，记录 BASELINE_UPDATE，不能静默换pin。日终第1项对账。与§9 Lessons Learned门禁共同执行。
- [x] 04A.2-A-D3限定通过；owner明确批准默认bridge候选，基线V1.2生效并保留V1.1及旧ID；新基线实施前必须重查，不代表根因已解决。

- [ ] CJ-LL-018：NETWORK_EVENTS超时、exit=null，事件历史不可用；根因与复测未完成，RA-063候选。D3不等于历史网络触发原因已定位。

- [x] CJ-LL-019：D4-PREP实测固定Git blob提取、本地缺失文件创建及完整性验证PASS，RA-064项目范围正向实测通过，异常分支与通用资产验收仍待完成；V1.2保持不变。

- [x] CJ-LL-020：实际空数组误判确认、修订及双查询PASS、10/10 fixture；RA-065项目范围通过，通用验收待做；D4运行前重新核验，CJ-LL-015/018仍OPEN。
- [x] CJ-LL-021：实际21/21合同及6/6正负向测试通过，RA-066项目范围实测；原FAIL保留。
- [x] CJ-LL-017：D4-R3-R2全23依赖、16核心能力、hash替代实测PASS；RA-061/062项目范围通过；ACL/XATTR/SELinux未验证，实际备份/恢复待做。

## 2026-11-30 EOD 日终对账
- [x] 1 主TODO、LL V2.8及registry V1.9在已记录范围对账；不重新计算整体开发百分比。
- [x] 2 日终交接、旧交接及旧TODO原blob归档，远端回读核验。
- [ ] 3 本日新增本地脚本/源码/证据盘点、审核、独立checkpoint，尚未核验。
- [ ] 4 F盘本日增量备份及实际R1数据库冷备份，尚未执行。
- [ ] 5 本日增量SHA256及实际恢复、R1 DB独立恢复，尚未执行。
- DAILY_CLOSEOUT=INCOMPLETE；最后实测17容器全exited，但关机前未实时核验；用户计划正常关机，不保证未验证资产可恢复。禁止手动启动、停止、删除或清理保护资源；后续重启只读复核，差异先登记。


## 2026-12-02 Windows + Docker 操作手册（文档更新）

- 新增 [Windows + Docker Daily Operating Procedure](docs/standards/WINDOWS_DOCKER_DAILY_OPERATING_PROCEDURE.md)，将 Windows 日常关机/重启习惯、Docker 启动前只读检查、容器/Volume 身份核验、运行期间操作边界、关机前停止条件及重启后核验整理为独立操作手册。
- 同步更新 [CJ-STD-001 v1.9](docs/standards/DEVELOPMENT_FILE_STORAGE_STANDARD.md)、[文档索引](docs/INDEX.md) 和 [README](README.md)，确保新文件与现有规范、入口文件之间均有相互导航链接。
- 本次仅修改 GitHub 文档；未执行 Docker 命令，未启动/停止/重启 Docker Desktop 或容器，未修改 MySQL，未创建或验证数据库备份/恢复。
- 当前数据库备份/恢复风险、V1_NO_GO 及最新 Handover 中的受保护资源限制保持不变。Windows 关机/重启如会停止仍受保护的运行中资源，必须先取得明确的资源级批准；不得以直接关闭 Windows 绕过限制。
