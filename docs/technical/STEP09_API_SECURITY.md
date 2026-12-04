# Step 09 API & Security Status

- New `GET /health` is public and responds with a simple status, not database readiness.
- Authenticated routes: `POST /api/v1/couples/invites`, `POST /api/v1/couples/invites/accept`, `POST /api/v1/couples/invites/revoke`, `GET /api/v1/couples/me`, `POST /api/v1/decisions`, `GET /api/v1/decisions/{case_id}`, `PATCH /api/v1/decisions/{case_id}/proposal`.
- The API derives the actor ID from a **server-verified principal** (`get_current_user_id`); it **never trusts a user_id submitted in the JSON body**.
- **Important:** verified WeChat login / session issuance is NOT yet implemented. Protected routes return 401 by default and integration tests safely override the authentication dependency. **Do not deploy as a usable public service at this stage.**
- Database URL (`COUPLEJUDGE_DATABASE_URL`) is required, not inferred. No production schema creation, migration, or cloud database activity is performed by the app.
- Protected decision access is limited to members of the decision's couple; an outsider receives HTTP 404.
- Partner A has exclusive rights to `option_a/reason_a`, partner B to `option_b/reason_b`. Existing business service checks still apply.
- Invite generation and acceptance use existing Step 08 logic. As previously documented, the inviter/acceptor sex-based mapping from the legacy mockup is provisional and should be confirmed before release.

## Deferred for later steps

- WeChat `wx.login` code exchange on the server, secure session issuance, rate limiting and abuse controls, audit logging.
- Database migrations with Alembic and production PostgreSQL integration.
- Concurrency testing in PostgreSQL and privacy/security review.
- Actual recommendation, outcome tracking, Love Bank, and feedback APIs.

The endpoint integration tests are designed to catch mistakes in auth and access control, not as proof of production-level security.

## Related security development policy

Implementation priority and required engineering controls are governed by the [Secure Development & Privacy Engineering Priority Policy](../security-privacy/SECURE_DEVELOPMENT_AND_PRIVACY_PRIORITY_POLICY.md): P0 work first, P1 implementation only after explicit Owner approval, and P2 not developed. This link does not change the implementation status stated above; check the [Main TODO](../../TODOLIST.md) and current code/test evidence.
