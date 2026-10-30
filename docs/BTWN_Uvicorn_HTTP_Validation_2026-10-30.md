# BTWN Uvicorn HTTP Validation — 2026-10-30

Project: CoupleJudge / BTWN
Stage: Step 6.80.60
Status: Basic isolated HTTP smoke tests passed.

## Environment

- Image: couplejudge-backend:local
- Image SHA256: ad2c9a4318cc9e6f1bc3645bee1e1dc1125a3c238cdd04d746f11787f2935413
- Runtime user: appuser
- Network: none
- Filesystem: read-only, with isolated /tmp
- Database URL: explicitly empty
- No host ports published

## Verified Results

- Uvicorn startup on default port 8000: PASS
- HTTP GET /health on port 8000: 200 OK
- HTTP GET /openapi.json: 200 OK
- Registered API paths: 22
- Unauthenticated GET /api/v1/couples/me: HTTP 401
- Missing database URL: dependency raises HTTPException 503
- Missing database URL via real HTTP POST: /api/v1/auth/wechat/login returned 503.
- HTTP 503 response detail: database connection not configured.
- Uvicorn access log recorded POST /api/v1/auth/wechat/login with 503 Service Unavailable.
- HTTP 503 temporary container removed; btwn-mysql-test remained running.
- Custom PORT=8765: HTTP GET /health returned 200
- Invalid PORT=invalid-port: rejected with a clear Uvicorn error.
- Invalid PORT process exit code: 2 (non-zero).
- Failed test container used --rm; btwn-mysql-test remained running.
- Uvicorn startup and HTTP access logs: observed
- Both temporary Uvicorn containers: stopped and removed
- Existing btwn-mysql-test container: still running

## Scope and Limitations

The missing database URL was verified both at dependency level
and through a real HTTP POST returning 503.
This does not establish full WeChat login behavior or prove
whether the external exchange function was invoked.

Invalid PORT startup failure was validated (exit code 2).
Other failure scenarios, business endpoint functionality,
comprehensive authorization, multi-worker reliability,
database migrations and cloud deployment remain unvalidated.

Historical full backend regression: 223/223 passed on
2026-10-28; not rerun in this round.

## Safety

Real SQLite was not mounted into these test containers.
The MySQL Alembic safety lock remains unchanged.
No database migration or production deployment was executed.
The development stage remains Step 6.80.60.