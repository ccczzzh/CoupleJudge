# CoupleJudge — Windows + Docker Daily Operating Procedure
# Windows 与 Docker 日常操作手册

**Document ID:** CJ-OPS-WIN-DOCKER-001  
**Version:** 1.0  
**Effective date:** 2026-12-02 (Europe/London)  
**Status:** Active — operational companion to CJ-STD-001  
**Applies to:** CoupleJudge / BTWN development on Windows with Docker Desktop  
**Owner operating pattern:** The owner normally shuts down or restarts Windows directly rather than manually stopping individual containers.

> **CRITICAL — CURRENT PROJECT RESTRICTION**
>
> The latest available handover (2026-12-01) records unresolved MySQL backup/recovery risks and says the current Docker state was not independently rechecked. It also prohibits stopping/restarting Docker Desktop or historical database containers under the active recovery restriction. This document is a routine, not an override or permission.
>
> **Before any Windows shutdown/restart, first establish from the latest handover and live read-only inventory whether a protected Docker/MySQL resource is running. If the active restriction remains and a protected resource is running, do not initiate Windows shutdown/restart merely as a routine; stop and obtain an explicitly approved recovery/stop instruction.** Windows shutdown normally stops Docker Desktop and running containers. Do not assume that closing Windows is harmless to a volatile database.

## 1. Document hierarchy and quick links

- [Development File Storage Standard — CJ-STD-001](DEVELOPMENT_FILE_STORAGE_STANDARD.md) — controlling standard, including §§7–12.
- [Master TODO](../../TODOLIST.md) — only current development task and release status.
- [Latest handover directory](../) — select the newest committed Daily Handover; the last known snapshot is [2026-12-01 EOD Handover](../BTWN_V1_0_Daily_Handover_2026-12-01_EOD.md).
- [Lessons Learned & Error Register](../LESSONS_LEARNED.md) — mandatory precheck and error lifecycle.
- [Baseline Registry](../BASELINE_REGISTRY.json) — approved technical reference identities; a registry entry is not fresh runtime verification.
- [Documentation Index](../INDEX.md) · [Repository README](../../README.md).

When documents conflict, follow the most restrictive current instruction. Current live state and the latest approved handover take precedence over this general routine. Historical handovers are not current authorization.

## 2. What Docker does — and what it does not do

- Docker Desktop provides the Windows-hosted Docker Engine used to run containerized services such as MySQL and API dependencies.
- An image is a template; a container is a created/running instance; a Docker volume is a separately managed storage resource that may hold persistent data when correctly mounted.
- Closing or restarting Windows normally stops Docker Desktop and running containers. It does not automatically mean that images, containers or named volumes have been deleted.
- A container stopping is not the same as deleting its volume. Conversely, a volume existing does not prove that the database data is mounted there, consistent, backed up or recoverable.
- Data in a container writable layer, tmpfs, or an unverified mount may be lost on recreation or may not survive the intended lifecycle.
- Never infer database persistence from a container name, ID, running/healthy state, successful restart, Compose file, or volume existence alone.

## 3. Before starting a development session

### 3.1 Read the current project instructions first

1. Open the repository and confirm the current branch and commit.
2. Read the latest main [TODO](../../TODOLIST.md), latest Daily Handover, active [CJ-STD-001](DEVELOPMENT_FILE_STORAGE_STANDARD.md), [Lessons Learned](../LESSONS_LEARNED.md), and [Baseline Registry](../BASELINE_REGISTRY.json).
3. Record the reviewed document revisions/commit and applicable open restrictions before any state-changing action.
4. Confirm the task actually needs Docker. Editing files, reviewing code and ordinary Git work do not inherently require Docker Engine.

**Owner-reported Windows shell environment (2026-12-05):** PowerShell (`pwsh`) `CURRENT_VERSION=7.6.10`. This records the owner's current Windows development machine, consistent with the PowerShell 7.6.10 owner-run evidence in the [2026-12-04 EOD handover](../BTWN_V1_0_Daily_Handover_2026-12-04_EOD.md) and [master TODO](../../TODOLIST.md). Prepare scripts for this reported environment rather than assuming Windows PowerShell 5.1. Before dependent execution, check the actual `$PSVersionTable.PSVersion.ToString()` and all applicable executable identity, approved baseline and project preflight requirements. No new independent runtime verification, global version pin, upgrade, retry, source checkpoint, Docker/database action or release authority is established by this note. Existing operational restrictions and historical evidence are unchanged.

### 3.2 Start Docker Desktop only when needed

1. If Docker is required and the latest handover authorizes its use, open Docker Desktop.
2. Wait for Docker Engine to report that it is running. If startup fails, preserve the actual error and stop; do not reset Docker Desktop, reinstall it, or repeatedly retry as a first response.
3. Start with read-only inventory. Examples:

```powershell
docker info
docker ps -a
docker volume ls
```

These commands inspect the Engine, containers and volumes. They do not start or stop containers.

4. Compare the exact container, image, network and volume identities with the approved baseline and latest handover. Record missing resources, changed IDs, unexpected mounts, ambiguous states or other discrepancies.
5. Do not guess replacement resource names or IDs. Do not start historical, retired, recovery, helper or protected database containers just because they appear in the inventory.
6. Start only the specifically authorized service(s) needed for the task, using the established project-specific startup procedure. Do not run a broad `docker compose up` or start every stopped container.
7. Verify actual service readiness. A container showing Running/Healthy does not prove MySQL contains the expected schema/data or that the data is persistent.

**If the latest handover does not authorize startup, do not start anything.** A read-only inventory is not permission to change lifecycle state.

## 4. During development

- Keep Docker Desktop running only while the task depends on containerized services.
- Do not perform unrelated database writes, migrations, backup/restore, schema changes and container lifecycle actions concurrently.
- Before any database write, migration, restore, container replacement, volume change or credential change, verify the exact target identity, current authorization and required backup/recovery gate.
- Do not remove containers, images, networks or volumes as routine cleanup.
- Never run the following on the CoupleJudge development environment:

```text
docker system prune -a --volumes
docker volume prune
docker compose down -v
Docker Desktop Factory Reset
```

- Also do not run `docker container prune`, `docker image prune`, or any equivalent resource-removal command without a separately approved, resource-specific procedure.
- If a service exits unexpectedly, preserve the exact error and relevant evidence; update the [Lessons Learned register](../LESSONS_LEARNED.md) under CJ-STD-001 §9 before a normal retry. Do not repeatedly restart it or change settings speculatively.
- Do not place passwords, tokens, connection strings, private logs, private proposals or raw user data in terminal transcripts, screenshots, Git commits or shared reports.

## 5. Before closing Docker or shutting down/restarting Windows

This is the most important section for the owner's normal Windows shutdown/restart habit.

### 5.1 Pre-shutdown checks

1. Save source files and required test evidence to their designated project directories.
2. Confirm no test, database write, import/export, migration, backup, restore or other state-changing operation is running. Do not interrupt an operation.
3. Read the latest handover again if the environment or task state has changed during the session.
4. Perform only authorized read-only checks to establish which containers are running and which volumes are attached. Do not inspect or expose secrets.
5. Identify whether a MySQL instance contains data that must survive shutdown. Verify its actual data mount against the approved baseline; do not infer persistence from names or templates.
6. Determine whether the current instruction explicitly permits stopping Docker Desktop / the relevant database container. A routine in this file is not that permission.

### 5.2 Mandatory stop conditions

**Do not initiate Windows Shut down or Restart as a routine if all of the following apply:**
- a protected CoupleJudge Docker/MySQL resource is currently running;
- the latest handover still restricts stopping/restarting Docker Desktop or that database resource; and
- no approved recovery/stop instruction explicitly covers this shutdown.

Instead, stop the workflow and obtain an explicit, resource-specific instruction. Do not try to work around the restriction by closing Windows, killing Docker processes, forcing power-off, or using another stop command.

Also stop and seek an approved recovery procedure if:
- the database is volatile or its persistence is unknown;
- the required consistent backup and isolated restore gate has not passed;
- a backup, restore, migration, import/export or write is still running; or
- container/volume identity or mount state differs from the approved baseline.

A Windows shutdown normally stops Docker Desktop and running containers. Therefore, it must be treated as a container lifecycle event, not as an unrelated harmless PC action.

### 5.3 When shutdown/restart is explicitly permitted

Only after the latest handover or task authorization explicitly permits the relevant lifecycle transition, and the applicable database protection gate is satisfied:

1. Confirm no state-changing operation remains active.
2. Save the required source and evidence.
3. Follow the approved resource-specific stop procedure if one is required. Do not improvise a container stop command.
4. Close Docker Desktop normally or use Windows Shut down/Restart normally, as directed by the approved procedure.
5. Do not remove containers or volumes first. There is no routine need to delete resources before shutting down Windows.
6. Record any incomplete daily closeout as PENDING/FAIL; never mark an unverified backup, restore or shutdown condition PASS.

If the shutdown permission or database-protection state is unclear, treat it as NOT AUTHORIZED.

## 6. After Windows starts again

1. Open Docker Desktop only if the next task requires Docker and the latest handover permits startup.
2. Wait for Docker Engine readiness.
3. Before starting anything, repeat read-only inventory:

```powershell
docker info
docker ps -a
docker volume ls
```

4. Compare the current container, image, network, volume and mount identities with the approved registry and latest handover.
5. Do not assume containers auto-started; do not start every stopped container. Start only the exact services authorized for the next task.
6. Verify MySQL readiness and the expected database/schema using approved non-destructive checks. Verify API readiness before continuing.
7. If any resource identity, mount, database/schema, network, image or data state differs from the recorded baseline, stop dependent work. Preserve evidence and record the discrepancy before any repair or retry.
8. Do not reset Docker Desktop, prune resources, recreate volumes, restore over the current database, or switch to a historical container as an improvised fix.
9. Resume development only after the relevant environment and data-protection gates have been verified. Successful Docker startup is not proof of database recoverability.

## 7. Current CoupleJudge restriction — status at publication

The latest available [2026-12-01 EOD handover](../BTWN_V1_0_Daily_Handover_2026-12-01_EOD.md) states:

- the old B5 tmpfs database had been reinitialized and no verified old backup had been found in the scanned scope;
- R1 source-volume consistency and independent backup/restore remained unresolved;
- no Docker/database operation or current Docker-state verification was reported for that handover;
- a volatile database requires a consistent backup and verified recovery before stopping it; and
- the active recovery restriction prohibits assuming that historical containers or helpers may be started.

This is a dated snapshot, not a claim about the live machine today. Recheck the latest main TODO, newest handover, Lessons Learned and Baseline Registry before acting. **Until a newer approved handover explicitly lifts the restriction, do not stop/restart Docker Desktop or protected database containers merely to follow this routine.**

## 8. Safe-command boundary

The commands shown above are read-only inventory examples only. Any command that starts/stops/restarts containers, runs Compose lifecycle actions, changes configuration, executes SQL writes, migrates/restores a database, removes resources or changes Docker Desktop settings is state-changing and requires the existing task authorization, baseline precheck and applicable recovery gate.

Do not copy illustrative commands into a terminal without first confirming the exact project, target resource and approved procedure. Save executable scripts before execution as required by CJ-STD-001 §11.

## 9. Session closeout checklist

- [ ] Latest TODO, handover, CJ-STD-001, Lessons Learned and Baseline Registry reviewed.
- [ ] Docker use was necessary and explicitly authorized.
- [ ] Read-only inventory and exact resource identity checks completed before lifecycle changes.
- [ ] No unapproved start/stop/restart, prune, reset, migration, volume change or database mutation occurred.
- [ ] Database protection/recovery status is accurately recorded; no backup or restore is claimed without evidence.
- [ ] Source, test evidence, errors and applicable TODO/handover updates are saved.
- [ ] Daily closeout items are individually marked PASS, PENDING, FAIL or justified NO_CHANGE/N/A under CJ-STD-001 §7.

A checked item requires actual evidence. This checklist is not an automatic test and does not authorize any operation.

---

**Change history**

| Version | Date | Change |
|---|---|---|
| 1.0 | 2026-12-02 | Initial Windows + Docker daily operating procedure; formalizes startup, routine development, Windows shutdown/restart stop conditions, post-reboot checks and current recovery restrictions. |
