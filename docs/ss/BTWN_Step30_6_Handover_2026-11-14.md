# BTWN / CoupleJudge — Step 30.6 Backup & Project Handover
**As of:** 2026-11-14 (Europe/London), before first scheduled F-sync execution  
**Status:** Step 30.6A–30.6E-4B verified within stated scope; Step 30.6E-4C PENDING; Step 30.6F NOT STARTED.  
**Repository:** `ccczzzh/CoupleJudge` private, `main`.  
**Scope:** This document records user-supplied Windows PowerShell output and current GitHub evidence; it does **not** assert live access to the user's PC, production DB, task scheduler or future 20:00/20:30 executions.

> **Handover rule:** PASS only means the specified test actually passed. TASK REGISTERED ≠ TASK RAN; SQLite integrity test ≠ full application restore; historical development checks ≠ release approval.

## 1. Executive snapshot / 当前状态

- **Product:** 之间 · BTWN, internal code name CoupleJudge. Mission: 让理解比输赢更重要。
- **V1 core functionality:** 90%–92% subjective work estimate carried forward from the 2026-11-14 revC TODO; **V1.0 release engineering overall ~80%–83%** (82% working midpoint), **external release readiness ~75%**. These are planning estimates, **not** recalculated based on backup checks.
- **Remaining V1.0 release engineering:** historical plan 102–175 h (130 h baseline), excluding external review/approval time. Must be re-estimated after P0 checks, not treated as a delivery promise.
- **Current public release:** **NO-GO / NOT APPROVED**. Development/isolated tests do not establish production readiness.
- **GitHub evidence at handover start:** remote `main` commit `b1db9e5947d1621def49adc901ff340c88e27404` (2026-11-14 14:51:22 UTC), message `chore(backend): add verified scheduled SQLite backup scripts`; local Git baseline `main`, clean working tree was **reported** in Step 30.6A. Local PC HEAD after this GitHub documentation update must be checked again.
- **Safety rule:** no changes to live SQLite, MySQL migration locks, production deployment, existing 20:00 task or existing historical backups. Do not push tokens/AppSecret, private configuration, user data or backup databases into Git.

## 2. Completed development milestones carried forward

| Milestone | Evidence / limitation |
|---|---|
| Core backend and mini-program | FastAPI + SQLAlchemy; Taro/React/TypeScript 微信小程序; invitations/binding, two-user proposals and weighted recommendations, V1/V2 outcomes, independent feedback, 爱情银行; implemented and historically tested at defined scope |
| API version contract, Step 28D | `expected_revision` sent by frontend and checked for stale requests, HTTP 409; scoped backend HTTP tests/frontend contract tests passed; **old clients omitting this field still need migration strategy** |
| Step 29 dev validation | Isolated FastAPI health 200, Tailscale Serve private development proxy, Taro 4.3.0 build success, 56-file verified candidate, Android/iPhone read-only UI checks |
| Step 29 security | 9/9 isolated backend HTTP tests; 4/4 live unauthenticated GET → 401; independent account private-feedback UI observation; **authenticated cross-account live IDOR remains open** |
| Step 6.80.64 Route A | PASS WITH KNOWN RISK; 18766 intermittent double POST root cause open; mitigate via server-side conflicts and GET-after-ambiguous-write |
| GitHub historical | Historical workspace preserved in archive branch; selected PR #3 (future PRDs), #4 (privacy/IDOR fix), #5 (9 mock test sources) merged; not proof of release-ready behaviour |

Primary sources: `BTWN_Complete_Development_TODO_2026-11-14_revC.md`, `docs/BTWN_Step28D_Handover_2026-11-12.md`, `docs/BTWN_Step29_Handover_2026-11-13.md`.

## 3. Step 30.6 detailed evidence / 已完成与未完成

| Step | Status | Verified evidence |
|---|---|---|
| 30.6A read-only preflight | **PASS** | Git `main` / clean reported; 3 E backups + 3 logs, no partial; C/D/E on NVMe disk 0, F USB disk 1; original task ready/enabled, prior result 0; zero writes/copies/deletes |
| 30.6B F-drive preflight | **PASS** | F: NTFS, Healthy/OK; disk 1 WD Elements 1048, USB, Healthy/Online; `F:\Code` exists. Existing historical `F:\工作\Code\Unity Hub\Code` preserved, not treated as fresh SQLite backup |
| 30.6C directories | **PASS** | Created `F:\Code\BTWN_Backups\Daily`, `Logs`, `Restore_Tests` (and root); all four existence checks true |
| 30.6D original task/source | **PASS (inspection)** | `BTWN-Daily-SQLite-Backup`, 20:00 daily, account `Cui`, Interactive/Limited; launcher `backend\run-scheduled-backup.ps1 -Run`. Engine SHA256 matched pinned `1e6f23c7e5a3f35847c372a34811a2d15d0dd081eaf734418cc53af121809947` |
| 30.6D logs | **REVIEWED** | 3 original E backup files (163840 bytes each); 2 successful scheduled-run log pairs, 1 failed attempt at ~12:18 due exclusive lock. One 11:48 backup without a verified scheduled-run success log deliberately excluded; **do not delete** |
| 30.6E-1 first F copy | **PASS** | Source and F copy SHA256 both `cb3bc4fa15af6c5eb1f43eb2b10d277c8d50a4fdbb820cbfa9a0db5227b3438d`; matching log hash; 2 files copied |
| 30.6E-2 initial restore attempt | **FAIL (test harness only)** | PowerShell 5.1 Python `-c` quoting caused SyntaxError; last `Write-Host PASS` did **not** make the failed test pass |
| 30.6E-2R retry | **PASS** | Separate restored copy hash correct; SQLite `PRAGMA integrity_check = ok`; 11 tables; `foreign_key_check` found 0 issues; read-only validation, no DB write. **Application-level full restore still pending** |
| 30.6E-3 `-CheckOnly` | **PASS** | 2 verified source/log pairs, one unpaired legacy backup; F pending 1 backup + 1 log; zero writes |
| 30.6E-3S `-Sync` + post-check | **PASS** | 2 files created; both verified pairs present on F; post-check `F_BACKUPS_PENDING: 0`, `F_LOGS_PENDING: 0`, zero changes |
| 30.6E-4A scheduler/security preflight | **PASS** | Original task `Cui` / Interactive / Limited, daily 20:00; proposed new task name absent; SHA256 of sync script matched; download security mark detected |
| 30.6E-4B runner CheckOnly / task registration | **PASS (setup only)** | Two script hashes verified; zone marks cleared; runner `-CheckOnly` PASS; `BTWN-F-Verified-Sync` registered, state Ready, next run **2026-11-14 20:30**; original task unchanged |
| 30.6E-4C first unattended scheduled execution | **PENDING — NOT PASSED** | Await actual Task Scheduler `LastRunTime`, `LastTaskResult`, audit log markers and F post-check after 20:30. Log directory may not exist before first `-Run` |
| 30.6F retention / disaster recovery policy | **NOT STARTED** | Policy, RPO/RTO, backup encryption, lifecycle/deletion and application-level restore runbook yet to design and approve |

**Backup SHA caveat:** the two verified 12:15 and 14:45 scheduled snapshots were identical by SHA256. That confirms identical bytes, **not** whether the current live database has changed afterward. No fresh 20:00 success may be asserted before its actual run.

## 4. Current paths and operational boundaries

```text
PROJECT / GIT (Windows):
  E:\Code\Unity Hub\Code\CoupleJudge
ORIGINAL SCHEDULED RUNNER (versioned in repo backend):
  E:\Code\Unity Hub\Code\CoupleJudge\backend\run-scheduled-backup.ps1
LOCAL ARCHIVE (outside Git repo):
  E:\Code\Unity Hub\Code\CoupleJudge_local_archive
  ├── database_scheduled_backups\     # btwn_auto_*.sqlite3
  ├── database_backup_logs\           # btwn_backup_run_*.log
  ├── btwn-sync-to-f.ps1               # local operational script
  ├── btwn-f-daily-sync-runner.ps1     # local operational script
  └── f_drive_sync_logs\              # CREATED ONLY on runner -Run
INDEPENDENT PHYSICAL USB DISK:
  F:\Code\BTWN_Backups
  ├── Daily\
  ├── Logs\
  └── Restore_Tests\
HISTORICAL F ARCHIVE — PRESERVE:
  F:\工作\Code\Unity Hub\Code
```

**Local operational script checksums:** `btwn-sync-to-f.ps1` SHA256 `56E17E79FAA9C9CB3025CED04AF385C0C2D1064FAA88FF397BB630BD45406C23`; `btwn-f-daily-sync-runner.ps1` SHA256 `2E7922F94E20B6D76A30760457E267641B5CFC86BD1A4AFAA3974BB8ABD305B8`. Local scripts currently execute from an **archive outside the Git project**; this handover documents them but does not claim they are already committed as production code. Keep byte identity when archiving scripts elsewhere; the runner pins the sync script hash.

**Daily schedule:** E source at **20:00**; F verified sync at **20:30**, separate Windows Task Scheduler entry `BTWN-F-Verified-Sync`, account `Cui`, Interactive/Limited. Requires Windows on, the account logged in and F connected. F failure is intended to be isolated from E. The runner attempts to require a verified successful E backup in the latest 20:00 window and performs a post-sync `-CheckOnly`; this check is **not yet verified in unattended execution**, and time-window logic needs daylight saving/delayed-run review before production assurance.

## 5. Outstanding / TODO — next safe actions

### Immediate, safe, independent of Step 30.6F

- [ ] **30.6E-4C:** after an actual 20:30 run, inspect BOTH Task Scheduler tasks, `LastTaskResult`, E and F audit logs; confirm `FRESH_E_BACKUP_CONFIRMED`, `F_SYNC_POST_CHECK: PASS`, `RUN_STATUS: SUCCESS`; repeat `-CheckOnly` and ensure F pending counts remain 0.
- [ ] Verify the new scheduled runner's fail-closed behaviour when F disconnected, when source backup fails or is delayed, and in missed-job/clock-change conditions — **without modifying the live DB**. Do not simulate failure on the real 20:00 task.
- [ ] Check local Git HEAD/working tree vs remote main after documentation updates; fast-forward pull only if clean and appropriate.
- [ ] Archive the two external operational sync scripts in a deliberate version-control/recovery process after review; never blindly replace active copies or cause checksum drift.

### Step 30.6F — next design and acceptance work (NOT IMPLEMENTED)

- [ ] Retention and disk-quota policy for E and F, with manual approval before ANY deletion; account for backup growth and USB offline periods.
- [ ] Recovery runbook: validate file/log hash → copy into isolated test location → SQLite integrity/FK checks → application boot with isolated restored DB → read-only functional smoke → rollback and operator sign-off.
- [ ] Define RPO/RTO targets, encryption/key recovery, access restrictions, offline/off-site copy, periodic restore drill and alerting.
- [ ] Align data deletion, account closure and privacy lifecycle with backup retention; ensure test copies are managed separately.
- [ ] Document concrete escalation for disk offline, source .partial, destination .partial, lock conflict, hash mismatch, missing 20:00 fresh backup or failed task result.

### V1.0 release blockers (P0, not solved by backup setup)

- [ ] **P0-A** authenticated live cross-account IDOR matrix, 2-device full E2E, weak network/double POST and stale-client behaviour.
- [ ] **P0-B** logout/revocation, unbind, account deletion/export, shared/private-data governance, privacy text and logging.
- [ ] **P0-C** SQLite → MySQL 8.0 migration mapping/transactions/constraints/rollback and isolated full tests. No real migration approved.
- [ ] **P0-D** production hosting, stable HTTPS, secrets, operational monitoring, backup encryption/RPO/RTO/recovery, alerting/rollbacks.
- [ ] **P0-E** WeChat official domain, identity/registration/compliance and submission review.
- [ ] **P0-F** controlled real-user trial, Android/iPhone device matrix, P0 defect closure.
- [ ] **P0-G** release candidate freeze, build/commit traceability, final release and rollback approval.
- [ ] V1.1–V2.1: couple space, shared goals, photos, payments, cat-court, AI assistant; drawing/quick-care future PRD — **planned, not V1 delivered**.

## 6. Safe read-only commands for next operator

```powershell
# 1. Local repo inspection; do not reset or force-push
git -C "E:\Code\Unity Hub\Code\CoupleJudge" status --short --branch --untracked-files=all
git -C "E:\Code\Unity Hub\Code\CoupleJudge" rev-parse HEAD

# 2. Inspect both tasks (never Start-ScheduledTask during status inspection)
Get-ScheduledTaskInfo -TaskName "BTWN-Daily-SQLite-Backup" -TaskPath "\"
Get-ScheduledTaskInfo -TaskName "BTWN-F-Verified-Sync" -TaskPath "\"

# 3. Check existence of F sync audit log only after a -Run attempt
Test-Path -LiteralPath "E:\Code\Unity Hub\Code\CoupleJudge_local_archive\f_drive_sync_logs" -PathType Container

# 4. Verified F pair inventory: read-only check, not the write-enabled -Sync
& "E:\Code\Unity Hub\Code\CoupleJudge_local_archive\btwn-sync-to-f.ps1" -CheckOnly
```

**Never** treat `Write-Host "PASS"` alone as proof; check actual tool exit status and log markers. **Never** run scripts against live user data without authorization.

## 7. Handover decisions

1. Original 20:00 E backup **must remain unchanged**.
2. Existing F historical archive is separate from new F SQLite copies; preserve both.
3. GitHub documentation updates are source-control changes, not proof of PC working-tree cleanliness, backup execution, application restore or successful production deployment.
4. **Next checkpoint:** 30.6E-4C scheduled run audit can occur independently of 30.6F; no need to block other development until then.
5. Continue with Step 30.6F design after this handover; production GO remains blocked by P0-A–G.

**Prepared from:** Step 30.6A–E-4B console outputs supplied by user, verified local script copies, GitHub `main` revC and Step 29 files as of 2026-11-14.  
**Document status:** Handover snapshot; no claim of future unattended-run PASS.
