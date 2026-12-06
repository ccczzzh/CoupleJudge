# Internal disposable MySQL — B4.9B6D-B6.2 validation
2026-11-26. User reported isolated E-drive evidence, owned internal Docker network, no database host port, authenticated application account, fresh empty DB (0 tables), exit 0. DB deliberately left running for subsequent migration. No production DB or historical container modified according to runner and user output. Migration and cleanup not yet validated.

## Reusable procedure
- Refuse ambient DSNs and remote Docker contexts; require local Windows named pipe and Linux engine, verify immutable approved MySQL image ID. Reject residual project test containers. Generate unique ownership nonce, names, and ownership plan before mutation; save non-secret evidence in a new Git-excluded directory.
- Create an internal bridge with ownership label. Create a new MySQL container on that bridge only, no published ports, no external volume, /var/lib/mysql tmpfs, --rm and resource limits. Generate distinct random root/app passwords, pass via process-scoped Docker environment variable names, not command-line values or reports. Docker administrators can inspect container environment; this is a local test boundary, not a production secret store.
- Verify actual image/name/ID/label, internal network attachment and no port bindings. Poll using the application's credentials from inside the DB container; SELECT DATABASE() and count information_schema.tables for that database; require expected database and zero tables. Do not print environment or credentials.
- On failure remove only verified owned resources; on success preserve container for migration, record ownership and zero-table evidence. Never restart or reuse partially migrated disposable DB blindly. Stop and delete verified resources when tests complete. tmpfs is not a certified secure erase mechanism.
- Before any real login or private data, independently review access policy and ownership, confirm no public routing. No real data validated in this gate.

This is a redacted method reference from the successful run, not an independently tested reusable package. G02_S2_P0_OPEN; V1_NO_GO.
