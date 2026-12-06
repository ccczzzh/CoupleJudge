param([Parameter(Mandatory=$true)][string]$RunDirectory)
$ErrorActionPreference = "Stop"
$plan = Get-Content -LiteralPath (Join-Path $RunDirectory "owned_environment.json") -Raw | ConvertFrom-Json
$id = docker inspect --type container --format "{{.Id}}" $plan.backend_name
if ($LASTEXITCODE -ne 0 -or $id -ne $plan.backend_id) { throw "STOP: Backend ownership mismatch" }
$code = @'
import os, sys
import sqlalchemy as sa
try:
    url = sa.engine.make_url(os.environ["COUPLEJUDGE_DATABASE_URL"])
    assert url.host == "cj-test-db" and url.database == "btwn_b4_synthetic" and url.drivername == "mysql+pymysql"
    engine = sa.create_engine(url, hide_parameters=True)
    try:
        with engine.connect() as conn:
            assert conn.exec_driver_sql("SELECT DATABASE()").scalar_one() == "btwn_b4_synthetic"
            queries = {
                "TOTAL_USERS": "SELECT COUNT(*) FROM users",
                "WECHAT_USERS": "SELECT COUNT(*) FROM users WHERE wechat_openid IS NOT NULL",
                "DISTINCT_WECHAT_IDENTITIES": "SELECT COUNT(DISTINCT wechat_openid) FROM users",
                "TOTAL_SESSIONS": "SELECT COUNT(*) FROM auth_sessions",
                "ACTIVE_SESSIONS": "SELECT COUNT(*) FROM auth_sessions WHERE revoked_at IS NULL AND expires_at > UTC_TIMESTAMP()",
                "USERS_WITH_ACTIVE_SESSIONS": "SELECT COUNT(DISTINCT user_id) FROM auth_sessions WHERE revoked_at IS NULL AND expires_at > UTC_TIMESTAMP()",
                "TOTAL_COUPLES": "SELECT COUNT(*) FROM couples"
            }
            print("===== BTWN LOGIN AUDIT =====")
            for name, sql in queries.items():
                print(f"{name}: {conn.exec_driver_sql(sql).scalar_one()}")
            print("PASS: READ_ONLY_DATABASE_AUDIT")
            print("PASS: NO_PRIVATE_IDENTIFIERS_PRINTED")
    finally:
        engine.dispose()
except Exception as exc:
    print("STOP:", type(exc).__name__)
    sys.exit(2)
'@
$code | docker exec -i $id python -B -
$exitCode = $LASTEXITCODE
Write-Host "LOGIN_AUDIT_EXIT_CODE: $exitCode"
if ($exitCode -ne 0) { throw "STOP: Login audit failed" }
