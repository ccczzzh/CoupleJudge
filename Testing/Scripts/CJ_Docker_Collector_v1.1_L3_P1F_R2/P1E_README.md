# CJ L3-P1-E R1 — synthetic only / Windows joint acceptance pending
Exact PR24 main 4ebdda461cd15930499596226ef5b7c3d44726b2; registry 1.68 / LL 3.45 / CJ-STD-001 1.9. All original P1-D package files and both original ZIPs preserved byte-for-byte. Old README.md, run_p1d.py, sync_pr23.py and embedded archives are historical only: DO NOT execute or extract historical launchers.

Windows: extract the new Windows ZIP into `E:\Code\Unity Hub\Code\CoupleJudge\Testing\Scripts` as a new directory, no overwrite, no additional files inside it. Verify the ZIP SHA256 supplied with the delivery before extraction. Run only:

`python -I -B "E:\Code\Unity Hub\Code\CoupleJudge\Testing\Scripts\CJ_Docker_Collector_v1.1_L3_P1E_R1\run_p1e.py"`

The new helper allows local PR23 or exact PR24 HEAD, tracked clean main, exact origin/remote, governance-only fast-forward, no overwrite ignored files, 10 governance blobs, 37 reference rows, 7/8/10/13 prior package pins. No automatic retries, Docker, DB, F access, live transport, Layer4, baseline promotion, business merge or release. If blocked, retain all output and report it; do not retry or run an old launcher. Local sync is not performed in the isolated environment.

Isolated non-Windows: `python -I -B run_p1e.py --isolated-synthetic`. Expected 88 AB + 89 C + 65 D + 46 E + 31 helper = 319 checks; no expected skips. Evidence store accepts synthetic data only, hashes bounded partial bytes but not oversized bytes; records contain fixed metadata, no raw output. A parsed evidence record remains pending until exclusive write, file fsync and exact readback; any evidence error blocks returned success. Original error and secondary evidence error distinct; partial files retained. Owner-controlled directory assumed; no claim of hostile concurrent path replacement protection, Windows ACLs or crash durability. Reparse behavior injected deterministically; actual Windows tests pending. Six historical gates OPEN, historical semantics 0/8, V1_NO_GO.
