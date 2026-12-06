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
                "DISTINCT_WECHAT_IDENTITIES": "SELECT COUNT(DISTINCT wechat_openid) FROM users",
                "LINKED_USERS": "SELECT COUNT(*) FROM users WHERE is_couple_linked = 1",
                "TOTAL_COUPLES": "SELECT COUNT(*) FROM couples",
                "ACTIVE_COUPLES": "SELECT COUNT(*) FROM couples WHERE status = 'active'",
                "CURRENT_MEMBERSHIPS": "SELECT COUNT(*) FROM current_couple_memberships",
                "TOTAL_INVITES": "SELECT COUNT(*) FROM couple_invites",
                "ACCEPTED_INVITES": "SELECT COUNT(*) FROM couple_invites WHERE status = 'accepted'",
                "PENDING_VALID_INVITES": "SELECT COUNT(*) FROM couple_invites WHERE status = 'pending' AND expires_at > UTC_TIMESTAMP()",
                "SELF_LINKED_COUPLES": "SELECT COUNT(*) FROM couples WHERE partner_a_id = partner_b_id",
                "VALID_WECHAT_COUPLES": "SELECT COUNT(*) FROM couples c JOIN users a ON a.user_id = c.partner_a_id JOIN users b ON b.user_id = c.partner_b_id WHERE c.status = 'active' AND a.wechat_openid IS NOT NULL AND b.wechat_openid IS NOT NULL AND a.wechat_openid <> b.wechat_openid AND a.is_couple_linked = 1 AND b.is_couple_linked = 1"
            }
            print("===== BTWN COUPLE AUDIT =====")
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
Write-Host "COUPLE_AUDIT_EXIT_CODE: $exitCode"
if ($exitCode -ne 0) { throw "STOP: Couple audit failed" }
