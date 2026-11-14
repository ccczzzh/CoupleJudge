# BTWN / CoupleJudge — Step 30.6F Backup, Restore & Security Handover
**Recorded:** 2026-11-14 (Europe/London), after 20:39 automatic-backup validation and subsequent ACL hardening tests  
**Source:** User-supplied Windows PowerShell console output; GitHub main source reviewed. This document is evidence-based, NOT a live connection to the user's PC.  
**Primary master TODO:** `BTWN_Complete_Development_TODO_2026-11-14_revE.md`  
**Historic snapshot (preserve):** `docs/BTWN_Step30_6_Handover_2026-11-14.md` (written *before* unattended run).  
**Status:** Step 30.6E-4C **PASS** (first scheduled E→F cycle); Step 30.6F scoped recovery, monitoring and local ACL hardening **PASS**; next unattended run **after ACL change PENDING**; encryption/offline/retention implementation **NOT DONE**.

> A test PASS is bounded by its actual procedure. TestClient with injected user ≠ real WeChat authentication; current SQLite+HTTP isolated checks ≠ complete production failover; normal-user temp file access ≠ next-day unattended scheduler validation. No production GO.

## 1. Operational layout and protect-at-all-costs boundaries

| Asset | Windows path / scope |
|---|---|
| Git project | `E:\Code\Unity Hub\Code\CoupleJudge` (private GitHub `ccczzzh/CoupleJudge`, main) |
| Active SQLite | `E:\Code\Unity Hub\Code\CoupleJudge_local_archive\database_active\btwn_e2e.sqlite3` |
| E scheduled backups | `E:\Code\Unity Hub\Code\CoupleJudge_local_archive\database_scheduled_backups` |
| E scheduled logs | `E:\Code\Unity Hub\Code\CoupleJudge_local_archive\database_backup_logs` |
| Local scripts (outside Git) | `...\CoupleJudge_local_archive\btwn-sync-to-f.ps1`, `btwn-f-daily-sync-runner.ps1`, `btwn-backup-health-check.ps1` |
| F USB backup root | `F:\Code\BTWN_Backups` with `Daily`, `Logs`, `Restore_Tests` |
| F sync runner audit | `E:\Code\Unity Hub\Code\CoupleJudge_local_archive\f_drive_sync_logs` |
| Previous ACL baseline | `...\CoupleJudge_local_archive\btwn_f_acl_baseline_20261114T174057_cdbbb12d.txt` |
| Pre-hardening ACL baseline | `...\CoupleJudge_local_archive\btwn_f_acl_pre_hardening_20261114T204351_157dc96a.txt` |

E is NVMe physical disk 0 and F is WD Elements 1048 USB physical disk 1; the two are physically distinct but F is **online, not offline or offsite**. Preserve historical F:\工作\Code\Unity Hub\Code separately. Never put SQLite copies, user data, AppSecret, bearer tokens or credentials into Git. No direct edits to the active database, original E 20:00 schedule, production locks, or historical backups.

## 2. Completed evidence / 已验收

| Step | Status | User-reported evidence and limitation |
|---|---|---|
| 30.6A–D | **PASS** | Read-only disk/source preflight; E scheduled task `BTWN-Daily-SQLite-Backup` (Cui, Interactive, Limited, daily 20:00); F separate USB, backup directories prepared. |
| 30.6E-1 to E-3 | **PASS** | Matching E→F copy hashes, 11-table SQLite file-level isolated restore, successful log+SHA256-paired incremental sync; unmatched 11:48 historic E backup preserved and excluded. |
| 30.6E-4B | **PASS (setup)** | Independent scheduled `BTWN-F-Verified-Sync`, 20:30 (Cui, Interactive, Limited); original E task unchanged. |
| **30.6E-4C** | **PASS — first actual unattended cycle** | 2026-11-14 E task last run 20:00:00 result 0; F task 20:30:00 result 0; F success log recorded 20:30:02; health monitor current-cycle E PASS, F PASS; paired E backups 3, matching F 3, pending backups/logs 0, partial files 0. |
| 30.6F-1A | **PASS** | E ~96.16 GB free, F ~238.65 GB free; E initially 3 backups/F initially 2, 0 partial; size estimate 0.156 MiB per snapshot is NOT a growth forecast. |
| 30.6F-1B | **PROPOSAL ONLY** | E target 30 days and F 90 days; NO automatic deletion; manual approval and verifiable recovery copies before any cleanup. Neither retention nor alert thresholds formally implemented. |
| 30.6F-2A | **PASS** | Persistent SQLite, backend, Python venv, F backups, isolated restore directory and clean Git main all existed at inspection time. |
| 30.6F-2B.1 | **PASS (isolated ORM)** | F latest verified scheduled copy SHA256 `CB3BC4FA15AF6C5EB1F43EB2B10D277C8D50A4FDBB820CBFA9A0DB5227B3438D`; independent restored copy; `integrity_check=ok`, 0 FK issues, 11 tables, 0 ORM tables missing, 11/11 read-only ORM sample queries. F original unchanged; no E live database touch. |
| 30.6F-2B.2 | **PASS (TestClient only)** | Five HTTP checks: `/health` 200; unauthenticated decisions 401; injected-test-actor couples/me 200, decisions list 200, decision detail 200. Read-only F restored copy; no network FastAPI server; NOT real WeChat login, full cross-account IDOR, production restore, or complete E2E. StarletteDeprecationWarning did not fail the test. |
| 30.6F-2C | **DRAFT CREATED** | `BTWN_Step30_6F_2C_Disaster_Recovery_Runbook_2026-11-14.md` generated in the conversation for user to save in local `docs`; not verified committed to GitHub, and no full failover/reverse-cutover drill. |
| 30.6F-3A–3C | **PASS (inspection + monitor)** | First F scheduler result 267011 represented not-yet-run and was correctly shown as PENDING, not failed. Local read-only `btwn-backup-health-check.ps1 -CheckOnly`, pinned SHA256 `B275EAC56E3966E5C20D4EC2D1112B1DCF32AA7B735AAC78C7013C9830C8A105`. |
| 30.6F-3D | **PASS** | At 20:39:40 monitor: `CURRENT_CYCLE_E_BACKUP: PASS`; `CURRENT_CYCLE_F_SYNC: PASS`; `F_SUCCESSFUL_LOG_FOUND: True`; `BACKUP_HEALTH: PASS`. This validates only the pre-hardening cycle. |
| 30.6F-4A–4C | **PASS (security diagnosis)** | F root inherited Everyone FullControl (risk). Elevated BitLocker query: E and F Fully Decrypted, 0.0% encrypted, Protection Off; Windows 11 Home. |
| 30.6F-4D/4D.1 | **PASS (ACL inspection + baseline)** | Task identity Cui/Interactive/Limited, F backup root owned by Cui; initial `icacls /save` baseline 10 objects, hash `7ADBE1A9289A8418EEEAAE6373EB61D4C8B7A27819B79F839932175A2B0AA804`. |
| 30.6F-4D.2A | **PASS (refreshed ACL baseline)** | Post-auto-sync snapshot `btwn_f_acl_pre_hardening_20261114T204351_157dc96a.txt`, 12 objects, 0 failed, SHA256 `41369D7102F144EAB209FB4AFC6E5C8F3120AA55C1D418933878FF094AEBC3AC`. Includes backups/logs added at 20:00/20:30. |
| 30.6F-4D.2B | **PASS (ACL changed)** | Elevated run: `F:\Code\BTWN_Backups` root disables inherited permissions; explicit FullControl grants to Cui, SYSTEM and BUILTIN\Administrators; Everyone absent on checked descendants; 8/8 file hashes unchanged, no scheduler/DB edits. Root ACL rollback attempted by script if verification failed; no rollback was required. |
| 30.6F-4D.2C | **PASS (non-admin functional probe)** | Non-elevated Cui: F paths accessible, Everyone absent, sync `-CheckOnly` PASS, 3 verified E→F pairs and 0 pending, temporary create/write/delete in F Daily and Logs 2/2 PASS, no temp files left. This is NOT proof of subsequent unattended writing. |
| 30.6F-4E.1 | **PASS (inventory)** | Windows 11 Home; exactly 2 online disks (NVMe, USB). No third independent USB disk. |
| 30.6F-4E.2 | **DESIGN ONLY** | Suggested third encrypted, disconnected weekly copy after SHA256/SQLite checks; not bought, configured, encrypted, verified or disconnected. |

**Integrity caveat:** 30.6E-4C PASS based on the monitor's paired-file and log evidence, not an operator's line-by-line inspection of every raw runner log marker. This remains a valid scoped first-run acceptance, not a disaster-recovery guarantee. 1 earlier E-only unpaired historical file remains preserved.

## 3. Current risks / do not overclaim

- **NEXT unattended run after ACL hardening is PENDING.** Need new E 20:00 and F 20:30 successful runs, success-log pair, `BACKUP_HEALTH: PASS` plus no pending/partial; the 2026-11-14 20:30 pass was *before* ACL changed.
- F remains online and fully unencrypted. Neither an encrypted removable drive nor truly offline/offsite third copy exists. E is also unencrypted.
- No automatic failure notification service, retention deletion policy implementation, verified full production switch-over, formal RPO/RTO signoff, or tested DST/missed-run/USB-detach scenarios.
- Task Scheduler jobs are configured Interactive/Limited for Cui. User not logged in, machine powered down, F disconnected, backup locks, clock changes or other environmental failures can prevent success.
- Root `F:\` still has Everyone FullControl and contains other historic files. Only the BTWN subtree was hardened; do NOT change F root without separate full-disk review.
- Real WeChat auth, production authenticated cross-account IDOR, fully authenticated two-user phone E2E, duplicate POST root cause, full privacy lifecycle, MySQL migration/rollback, compliant production hosting and WeChat release all remain P0.

## 4. Next safe actions / 后续工作

1. **After next normal 20:00/20:30 cycle:** run as non-admin Cui:
   ```powershell
   & "E:\Code\Unity Hub\Code\CoupleJudge_local_archive\btwn-backup-health-check.ps1" -CheckOnly
   & "E:\Code\Unity Hub\Code\CoupleJudge_local_archive\btwn-sync-to-f.ps1" -CheckOnly
   ```
   Check E/F scheduler LastTaskResult/LastRunTime, new paired file+log, `BACKUP_HEALTH: PASS`, pending 0, partial 0. Never trigger or overwrite existing jobs just to obtain PASS. For expected first post-hardening cycle, 2026-11-15 evening if the computer is on and Cui signed in.
2. **Retention/alerts:** approve actual 30/90d policy (or alternatives), low-space thresholds and privacy retention; keep deletion disabled. Define non-destructive notification mechanism and test failure recognition without disrupting live tasks.
3. **Encrypted offline copy:** choose third physical device and encryption/key custody strategy compatible with Windows 11 Home, verify restore, then disconnect; no attempt to encrypt live F before evaluating scheduled unlock workflow.
4. **ACL future drift checks:** new child files must inherit protected root; verify as ordinary Cui after automated sync. Existing baseline `icacls /save` is a DACL snapshot, NOT full content backup or guarantee of complete rollback.
5. **GitHub sync:** repository documentation updates change remote main only. On Windows inspect branch and clean worktree, then `git fetch` + `git pull --ff-only`; never reset/force push or discard local hand-edited runbook.
6. **Return to P0 release work:** authenticated live IDOR and real two-device E2E before release engineering; backup hardening alone does not make V1.0 production ready.

## 5. Source of truth, limits, script hashes

- `btwn-sync-to-f.ps1`: SHA256 `56E17E79FAA9C9CB3025CED04AF385C0C2D1064FAA88FF397BB630BD45406C23`.
- `btwn-f-daily-sync-runner.ps1`: SHA256 `2E7922F94E20B6D76A30760457E267641B5CFC86BD1A4AFAA3974BB8ABD305B8`.
- `btwn-backup-health-check.ps1`: SHA256 `B275EAC56E3966E5C20D4EC2D1112B1DCF32AA7B735AAC78C7013C9830C8A105`.
- These operational scripts are **outside** the Git working tree. Only hashes/status are documented here. The local recovery handbook and ACL snapshots are not asserted to be committed.
- All checks represented here rely on user's pasted terminal outputs, not direct remote execution on their Windows device. GitHub file commits do NOT verify new Windows runtime state.
- This document supersedes outdated 'PENDING / NOT STARTED' statuses in the 30.6 **pre-run historical handover**, but preserves that older handover as a dated historical snapshot.

**Release gate:** STILL NO-GO. The broad V1 historical estimate (core 90–92%, all-in V1.0 80–83%, release readiness approx 75%, 102–175 h engineering) is unchanged by these infrastructure-only tests.
