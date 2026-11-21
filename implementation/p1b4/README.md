# P1B-4 — Native OS IPC peer identity, and an explicit unguarded-writer counterexample

**Status:** ISOLATED_IMPLEMENTATION_ONLY. Protected Main `527eb915b20258047a8a9d4bfec2f2ef3599db8d` and G01 remain unchanged. Branch derives from P1B-3 at `35fafcf16656aff6bbb732b03793937cde882855`. Never merge or deploy these test services without separate security approval.

## What was actually implemented

- Native IPC is **not** the inherited `BaseManager` network RPC. `implementation/p1b4/native_ipc.py` uses Linux `AF_UNIX` sockets with `SO_PEERCRED` kernel PID+UID, or Windows `AF_PIPE` named pipes and `GetNamedPipeClientProcessId`. For each native connection, the server verifies the kernel-reported PID against the supervisor-supplied roster and the target's OS process-creation generation. The client cannot self-authorize by choosing a PID string, owner label, or shared secret.
- The worker control RPC accepts only a small allowlist of operations over **bounded JSON byte frames**, without pickle deserialization on the untrusted native IPC channel. Only a separate inherited supervisor-private pipe can request FENCE; clients cannot invoke arbitrary broker methods or issue FENCE/LOCKOUT directly.
- The new Server wraps the P1B-3 ledger: separate auth/API/background leases, actual SQLAlchemy Pool physical-open/close, checkout/checkin, idle pool blocking ACK, lost target-generation LOCKOUT and conservative restart behavior. The existing production app admission functions remain *default-denying* unless explicitly replaced inside the isolated test worker process.
- A P1B-4 test runner uses three independent OS worker processes, *actual staged CoupleJudge FastAPI/SQLAlchemy code*, and only an auto-created `BTWN_P1B4_*` temporary SQLite file. It proves authenticated native requests work, forged owner/PID and unauthorized maintenance commands fail, and an idle physical pool prevents maintenance ACK until disposal.
- Separate native peer negative tests actually kill a registered process with a live lease, checkout, and physical handle; the coordinator must enter LOCKOUT and retain the uncertain handles. Windows and Ubuntu CI run the real platform-specific native API paths.

## Crucial negative finding — original DBAPI bypass remains possible

Even while the coordinated app has entered LOCKOUT, a separate trusted Python process can call `sqlite3.connect` **directly** on the temporary SQLite file without passing the application SQLAlchemy hooks or native IPC. The test intentionally demonstrates this unmanaged connection is invisible to the coordinator. It is a **remaining production release blocker**, not a passing proof that all Writers have been enrolled.

Production must enforce allow/deny on **every real connection origin** (original persistent/dev/Docker startup, backup, scheduled jobs, raw SQLite/SQLAlchemy Engines, independent auth, background jobs, CLI, Alembic and legacy upgrade), or ensure OS-level access controls make direct bypass impossible. A broker prototype alone is not mandatory enforcement.

## Limits, distinct from evidence

- The **connected native peer PID** is OS-derived in this lab, but **Windows named-pipe DACLs, token/SID access policy, impersonation controls, inherited handle leakage, process sandboxing, and caller integrity levels** have not been hardened or reviewed for production. The Linux UDS path is under a temporary 0700 directory and socket permissions are 0600; cross-user threat models and OS hardening have not been independently assessed.
- The isolated broker still relies on P1B-3's temporary JSON ledger and process model, not a hardened persistent transactional control plane. Windows power-loss durability and root path TOCTOU are not proven.
- The Python supervisor uses a private multiprocessing Pipe for test orchestration; that is not an application-wide OS process admission policy. The native JSON IPC endpoint is test-only. The original real server has NOT been deployed with this endpoint.
- This stage DOES NOT inspect 46 local G01 uncommitted files, run public `0009`, modify protected Main, execute original backup or Alembic, or access any real user database.

**Result meaning:** A successful CI run establishes an *isolated native IPC peer identity mechanism* and a *demonstrated unmanaged DBAPI bypass*. It does not close any of the nine real release gates. V1.0 **NO-GO**, historic development estimate still ~82% (planning only).

## Test entrypoints

`python -m unittest discover -s implementation/p1b -p test_admission.py -v`
`python -m unittest discover -s implementation/p1b2 -p test_broker.py -v`
`python -m unittest discover -s implementation/p1b3 -p test_supervised.py -v`
`python -m unittest discover -s implementation/p1b4 -p test_native_peer.py -v`
`python -B implementation/p1b4/run_lab.py`
`python -B implementation/p1b4/audit.py`

GitHub Actions runs all of them on Windows and Ubuntu. On failure, result is NOT a passed stage; no automatic release is possible.
