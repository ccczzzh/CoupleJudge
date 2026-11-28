# CoupleJudge / BTWN — 2026-11-28 Recovery R0 closeout

Date: 2026-11-28 (Europe/London). Scope: recovery asset protection, not release or database recovery.

## Status

**R0 ASSET PROTECTION: PASS_WITH_EXPLICIT_LIMITS. DAILY CLOSEOUT: INCOMPLETE. V1_NO_GO.**

The old B5 MySQL data directory was tmpfs, reinitialized on restart. User-reported read-only SQL confirmed 1 non-system schema, 0 non-system tables and 0 core business tables. No validated B5 database backup in the scanned scope; the earlier nine ZIP candidates were identified as B4/review packages by name, interiors not yet inspected, one scan error, other sources not exhausted. The previous ownership error does not itself establish which container failed. Preserve all old containers and historical evidence. The 2026-11-27 EOD handover remains historical; any assumption that the original database could survive a normal restart is superseded.

## Evidence

| Asset | Verified result |
| --- | --- |
| R3 full file snapshot | 259377 files, 33426 directories, one approved internal junction; restored and original SHA256/size/path match, 0 missing/extra/changed |
| R3 archive | F: Daily/FULL_SNAPSHOT_R3_20261128_154327_67d7922b/CoupleJudge.7z, 665524250 bytes, SHA256 455185bad19188b52cf17494893519017ca0c6d47fb4695833282b50a2a5e1b8 |
| R3 manifest | dd3023bb6e421933aa7552feb6a15b8fdc4dc13065b956ad0e694ec45e06b060 |
| Recovered scripts | 61/61 original files protected; nine static-reviewed, 52 not content-reviewed; 60 local-only, one approved archive |
| Frozen candidate | 140 compared; 104 exact, 29 line-ending only, seven substantive/new, all seven statically reviewed for checkpoint only |
| Checkpoint | checkpoint/recovery-r0-20261128_194755_6a1009c0 at 52d694849384cc740f868f6a16a3930a21b33e3e; nine exact changes (seven sources, one script, one 61-entry inventory); independent remote bytes SHA256 9/9 |
| Inventory | 71fcbf7099364b5cca4472ff4bc9479536a7507bae185c0d550fe107ff9fe931 |
| Incremental R2 | F: Daily/RECOVERY_INCREMENTAL_20261128_200618_f56b60a6/CoupleJudge_Incremental.7z, 15081911 bytes, SHA256 e9bfa7b6cc259bb2278b834c9b96c4bc27e9e3f3815cb480a39f6fb3be5bf981 |
| Incremental manifest | ad7a453cf077f07f917ed1c5c016a1c666cb94c8cca236513d9622b696115e17; six payload files/18528895 bytes; restore 6/6 and manifest PASS, missing/extra/changed 0 |
| Git bundle | 18120873 bytes, SHA256 59cc676410a3763e2215670b18b8c8dceb2d6eb8ae07b84e0dd0c915d493849e; restored independently from F archive in D bare repo; git fsck and nine checkpoint files PASS |
| Bundle main | 4ab1206b51deddf98153f7590a97c14ad1437551; checkpoint as above; this later handover is not in that pinned bundle |
| Incremental verification | INCREMENTAL_VERIFICATION.json saved on F; 19.26s; original five assets rechecked; no old backups overwritten, no DB writes |

User-reported local results versus independent GitHub remote readback are distinguished in TODO. Original incremental attempt failed due to assistant's 65-character SHA256 typo; corrected pin verified on user PC, R2 passed. No production access, no deployment, no B5 merge to main.

## CJ-STD-001 v1.2 five-item handover

| Item | Status | Scope / outstanding |
| --- | --- | --- |
| 1 Main TODO | PASS subject to commit readback | This atomic documentation update |
| 2 Daily handover | PASS subject to commit readback | This document; previous handover retained |
| 3 Reviewed checkpoint | PASS | Approved Plan A, exact remote nine files; no upload of 60 originals |
| 4 Independent backup | PENDING (file/Git PASS) | R3 + R2 verified; necessary old DB backup not available/verified; no DB backup performed |
| 5 Restore verification | PENDING (file/Git PASS) | Actual file/Git restores passed; DB restore, application runtime, ACL/ADS and external dependencies not verified |

File/Git protection is complete for the approved scope; daily overall remains INCOMPLETE. F disk unencrypted by explicit owner choice; protect physical access and disconnect when not in use. D staging and restore directories are not independent backups, retained pending separate cleanup permission. The incremental is limited to five identified files and the two refs, not an exhaustive change scan. Final documentation created after bundle is remote and should be included in the next local increment; no further full snapshot implied.

## Next session

Read main TODOLIST and this handover first. Next task RECOVERY-R1-PREFLIGHT: read-only inspect prior nine ZIP central-directory listings for SQL/dump/database candidates, reconcile earlier scan error and any other known backup storage. Report metadata only; no execution, extraction/import or raw rows/credentials. No verified old backup implies a separately approved new persistent MySQL epoch design, not automatic permission to create one. Pin new ownership, volume, network/permissions/migrations; verify consistent database backup and restore BEFORE business mutations. Revalidate minimum real regression evidence; E5D.6A blocked, E5D.6B not authorized. Historical E5D.1–5 limits preserved. V1_NO_GO, G02_S2_P0_OPEN and F5C2_READ_TIMING_RISK_OPEN remain. No recalculation of V1 readiness.

Resume with the main TODO and read-only preflight command supplied in the next task; do not execute any historical recovered script or repeat full snapshot.
