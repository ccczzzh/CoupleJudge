# CoupleJudge R3 OWNER — checkpoint and E-drive recovery only

Reviewed main: `e82479f2b0298f49ba5b054118d0820c8bd8ddfe` (PR #32). CJ-STD-001 1.9, Lessons Learned 3.53, Registry 1.76 (541 records).

The exact executable is `CJ_P1F_R2_CHECKPOINT_R3_OWNER.py`, SHA256 `9b889ca3166dfa0a328068fe88b16a2b8478bedd2e56498248ee605c6f8b6025`, 58,369 bytes. Save the file first to the canonical path below. Do not overwrite existing versions, change Git config, reset/stash/clean/checkout the owner tree, or run a previous launcher.

```
E:\Code\Unity Hub\Code\CoupleJudge\Testing\Scripts\CJ_L3_P1F_R2_CHECKPOINT_TOOL_R3_OWNER\CJ_P1F_R2_CHECKPOINT_R3_OWNER.py
```

Required inputs in the current user's Downloads, with these exact filenames; retain originals and make a verified copy if the browser added `(1)` (do not overwrite existing files):

- `CJ_L3_P1F_R2_WINDOWS.zip`: SHA256 `82ee8930a57e001e9580e5979dd2b346cd26670d9e387e91788537a061bddcd9`, 38 entries.
- `CJ_L3_P1F_R2_ISOLATED_EVIDENCE.zip`: SHA256 `35b7e9c99b4a9ad01da6ea58ee32de762798485c39ba7a911d37b297a153ff9e`, 119 entries.
- Preserve the historical E-drive run `Testing/Runs/CJ_L3_P1F_R2_CHECKPOINT_20261204_094752_9e1b8e0a9207` and original `Testing/Scripts/CJ_L3_P1F_R2_CHECKPOINT_TOOL/CJ_P1F_R2_CHECKPOINT.py`; actual exact owner report SHA256 and streams are checked by the new tool, never replaced by the synthetic fixtures from this evidence package.

Read-only check of the saved executable in PowerShell:

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath 'E:\Code\Unity Hub\Code\CoupleJudge\Testing\Scripts\CJ_L3_P1F_R2_CHECKPOINT_TOOL_R3_OWNER\CJ_P1F_R2_CHECKPOINT_R3_OWNER.py'
```

Only if the hash exactly matches above, main has not moved, the original packages are available and all existing authorization/restrictions remain, execute the saved source once:

```powershell
python -I -B 'E:\Code\Unity Hub\Code\CoupleJudge\Testing\Scripts\CJ_L3_P1F_R2_CHECKPOINT_TOOL_R3_OWNER\CJ_P1F_R2_CHECKPOINT_R3_OWNER.py'
```

No additional PowerShell script is required; these are file fingerprint check and invocation of saved source, not a paste-and-run generated program. The tool prechecks Windows, Python >=3.11, exact E root, native clean main, allowed local head, origin, exact remote main, original prior failure report and original source/streams, then rechecks all assets. It copies local archives and evidence without overwrite, creates a unique isolated source-only checkpoint branch and fetches into a new independent E-drive repository for raw blob recovery. No main mutation/merge, force push, Docker, DB, F drive, old launcher or Windows joint acceptance. All actual outputs remain local; share only the compact final report and RESULTS_PATH, not raw private Git streams. If blocked, preserve report and stop; do not retry/modify/reset. Actual Windows 23+360 joint test requires separate reviewed adaptation after real checkpoint/recovery result. E-drive same-disk copies do not provide independent physical disk protection.

The 31/31 isolated tests in this archive are synthetic non-Windows tests, not proof of the real E-drive/remote/owner report. The final owner pin is a reviewed metadata-only rotation; no prior accepted core guards or prior failure pins changed. CJ-LL-039/040/041/042 OPEN, 043/044 RESOLVED_SCOPED. V1_NO_GO and existing runtime restrictions remain.
