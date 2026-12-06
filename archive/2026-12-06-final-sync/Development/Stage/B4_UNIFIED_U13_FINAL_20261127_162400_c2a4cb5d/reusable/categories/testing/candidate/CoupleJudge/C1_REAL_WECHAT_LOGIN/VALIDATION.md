# C1 — real WeChat login validation (2026-11-26)
User confirmed both authorized iOS and Android phones entered full mini-program, both unbound. Initial read-only DB counts all zero. After login: users 2, WeChat users 2, distinct WeChat identities 2, sessions 3, active sessions 3, users with active sessions 2, couples 0. Both audits exit 0. No private identifiers printed. Three sessions are compatible with repeated or simulator login; counts do not prove device-to-session mapping or repeat-login revocation. No binding, business workflow, account deletion or production release proven. Temporary CA removal not independently confirmed.

The accompanying audit reference uses the same successfully executed SQL and backend ownership check, parameterized by the owned run directory instead of machine-specific paths; this wrapper has not independently been executed. Run it only against the authorized isolated test stack. Do not publish output containing identifiers, credentials or raw logs. Aggregate count output only. No real account IDs or host names are stored here. Candidate reference, not independent tool.

G02_S2_P0_OPEN; V1_NO_GO.
