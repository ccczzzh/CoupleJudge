import json
import os
import subprocess
import time
from pathlib import Path
from datetime import datetime
from uuid import uuid4

ROOT = Path.cwd()

STACK = ROOT / "Testing/Runs/B4_UNIFIED_U9B3B_R2_20261127_134741_f5595212"

RUN = ROOT / "Testing/Runs" / (
    "U10_BUG001_D3A_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + uuid4().hex[:8]
)

RUN.mkdir(parents=True, exist_ok=False)

START = time.monotonic()
results = {}
exit_code = 1

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def cmd(*args, data=None, timeout=20):
    p = subprocess.run(
        list(map(str, args)),
        input=data,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout
    )
    need(
        p.returncode == 0,
        "Command failed: "
        + Path(args[0]).name
        + " " + str(args[1])
    )
    return p.stdout.strip()

def progress(p, text):
    filled = int(p * 30 / 100)
    bar = "#" * filled + "-" * (30-filled)
    print(
        f"[{bar}] {p}% | {text} | "
        f"{time.monotonic()-START:.1f}s",
        flush=True
    )

PROBE = r"""
import os
import sys
import json

from sqlalchemy import create_engine, select, func
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

try:
    title = json.load(sys.stdin)["title"]

    url = make_url(
        os.environ["COUPLEJUDGE_DATABASE_URL"]
    )

    assert url.drivername == "mysql+pymysql"
    assert url.host == "cj-test-db"
    assert url.port == 3306
    assert url.database == "btwn_b4_synthetic"
    assert url.username == "btwn_b4_test"

    from app.models import Couple, Decision
    from app.api.decisions import list_my_decisions

    engine = create_engine(
        url,
        echo=False,
        hide_parameters=True
    )

    report = {
        "TEST_DSN_VERIFIED": True,
        "READ_ONLY_TRANSACTION": False
    }

    with engine.connect() as conn:
        conn.exec_driver_sql(
            "START TRANSACTION READ ONLY"
        )

        report["READ_ONLY_TRANSACTION"] = True

        db = Session(bind=conn, autoflush=False)

        try:
            report["TOTAL_DECISIONS"] = db.scalar(
                select(func.count()).select_from(Decision)
            )

            report["TOTAL_PENDING_DECISIONS"] = db.scalar(
                select(func.count())
                .select_from(Decision)
                .where(
                    Decision.invitation_status == "pending"
                )
            )

            report["TOTAL_ACTIVE_COUPLES"] = db.scalar(
                select(func.count())
                .select_from(Couple)
                .where(Couple.status == "active")
            )

            rows = db.scalars(
                select(Decision)
                .order_by(
                    Decision.created_at.desc(),
                    Decision.case_id.desc()
                )
                .limit(20)
            ).all()

            report["RECENT_DECISIONS_INSPECTED"] = len(rows)

            report["RECENT_PENDING_DECISIONS"] = sum(
                row.invitation_status == "pending"
                for row in rows
            )

            report["ACCOUNT_PREFIX_CHECK_REQUESTED"] = True

            cases = []

            for case_index, row in enumerate(rows, 1):
                couple = db.get(
                    Couple, row.couple_id
                )

                if couple is None:
                    cases.append({
                        "COUPLE_FOUND": False
                    })
                    continue

                a = couple.partner_a_id
                b = couple.partner_b_id

                item = {
                    "CASE_INDEX": case_index,
                    "INVITATION_STATUS": row.invitation_status,
                    "DECISION_STATUS": row.status,
                    "INITIATING_USER_MATCHES_PARTNER_A":
                        str(a).lower().startswith(title),
                    "INITIATING_USER_MATCHES_PARTNER_B":
                        str(b).lower().startswith(title),
                    "INITIATING_USER_IS_DB_CREATOR":
                        str(row.created_by).lower().startswith(title),
                    "COUPLE_FOUND": True,
                    "COUPLE_ACTIVE":
                        couple.status == "active",
                    "DISTINCT_PARTNERS": a != b,
                    "CREATOR_IS_PARTNER":
                        row.created_by in (a,b),
                    "CREATOR_ROLE": (
                        "A" if row.created_by == a
                        else "B" if row.created_by == b
                        else "INVALID"
                    )
                }

                for label, actor in (
                    ("A",a),("B",b)
                ):
                    response = list_my_decisions(
                        limit=100,
                        offset=0,
                        actor=actor,
                        db=db,
                        locked_couple_id=couple.couple_id
                    )

                    items = (
                        response["decisions"]
                        if isinstance(response,dict)
                        else response.decisions
                    )

                    matched = [
                        d for d in items
                        if str(
                            d["case_id"]
                            if isinstance(d,dict)
                            else d.case_id
                        ) == str(row.case_id)
                    ]

                    item[label+"_LIST_MATCHES"] = len(
                        matched
                    )

                    if len(matched) == 1:
                        d = matched[0]

                        value = (
                            d["created_by_me"]
                            if isinstance(d,dict)
                            else d.created_by_me
                        )

                        item[
                            label+"_CREATED_BY_ME"
                        ] = value

                        item[
                            label+"_ROLE_BOOLEAN"
                        ] = type(value) is bool

                        item[
                            label+"_ROLE_CORRECT"
                        ] = (
                            type(value) is bool
                            and value == (
                                row.created_by == actor
                            )
                        )

                cases.append(item)

            report["RECENT_CASES"] = cases

        finally:
            db.close()
            conn.rollback()

    engine.dispose()

    print(json.dumps(report))

except Exception as e:
    print(json.dumps({
        "PROBE_ERROR_TYPE": type(e).__name__
    }))
    raise SystemExit(1)
"""

try:
    title = input(
        "Enter initiating user's 8-character account prefix: "
    ).strip().lower()

    need(
        len(title) == 8
        and all(c in "0123456789abcdef" for c in title),
        "Invalid account prefix"
    )

    progress(10, "Checking local Docker engine")

    need(
        not any(os.environ.get(k) for k in (
            "DOCKER_HOST", "DOCKER_CONTEXT"
        )),
        "Docker override detected"
    )

    context = cmd("docker","context","show")

    host = cmd(
        "docker","context","inspect",context,
        "--format","{{.Endpoints.docker.Host}}"
    )

    need(
        host.lower().startswith("npipe:"),
        "Docker engine is not local"
    )

    ownership = json.loads(
        (STACK/"OWNERSHIP.json").read_text(
            encoding="utf-8-sig"
        )
    )

    progress(25, "Verifying owned API and database")

    for role in ("api","db"):
        item = ownership["containers"][role]

        actual = cmd(
            "docker","inspect","--format",
            '{{.Id}}|{{.Image}}|{{.State.Running}}|'
            '{{index .Config.Labels "btwn.u9.nonce"}}',
            item["id"]
        )

        expected = "|".join([
            item["id"],
            item["image"],
            "true",
            ownership["nonce"]
        ])

        need(
            actual == expected,
            "Owned container mismatch: "+role
        )

    net = ownership["networks"]["dbnet"]

    network_info = cmd(
        "docker","network","inspect",
        "--format",
        '{{.Id}}|{{.Internal}}|'
        '{{index .Labels "btwn.u9.nonce"}}',
        net["id"]
    )

    need(
        network_info == "|".join([
            net["id"],
            "true",
            ownership["nonce"]
        ]),
        "Unexpected database network"
    )

    members = json.loads(cmd(
        "docker","network","inspect",
        "--format","{{json .Containers}}",
        net["id"]
    ))

    need(
        set(members) == {
            ownership["containers"]["db"]["id"],
            ownership["containers"]["api"]["id"]
        },
        "Unexpected database network members"
    )

    results["OWNED_TEST_STACK"] = "PASS"

    progress(50, "Checking decision roles read-only")

    p = subprocess.run(
        [
            "docker","exec","-i",
            ownership["containers"]["api"]["id"],
            "python","-B","-c",PROBE
        ],
        input=json.dumps({"title":title}),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30
    )

    try:
        data = json.loads(p.stdout.strip())
    except ValueError:
        raise RuntimeError(
            "Diagnostic response was not valid JSON"
        ) from None

    results.update(data)

    need(
        p.returncode == 0,
        "Read-only diagnostic failed"
    )

    progress(90, "Saving sanitized diagnostic evidence")

    exit_code = 0

except Exception as e:
    results["ERROR_TYPE"] = type(e).__name__

    if isinstance(e, RuntimeError):
        results["ERROR"] = str(e)

finally:
    results["DATABASE_MUTATIONS"] = "NO"
    results["TOKENS_OR_USER_IDS_EXPORTED"] = "NO"
    results["CONTAINERS_MODIFIED"] = "NO"
    results["SOURCE_MODIFIED"] = "NO"
    results["TAILSCALE_CONFIG_MODIFIED"] = "NO"
    results["DIAGNOSTIC_STATUS"] = (
        "PASS" if exit_code == 0 else "FAIL"
    )
    results["RELEASE_GATE"] = "V1_NO_GO"
    results["EXIT_CODE"] = exit_code
    results["EVIDENCE_PATH"] = str(RUN)

    lines = ["===== U10 BUG001 D3A FINAL REPORT ====="]

    for key,value in results.items():
        lines.append(
            f"{key}: {json.dumps(value,ensure_ascii=False)}"
        )

    lines.append("===== END FINAL REPORT =====")

    report = "\n".join(lines)

    (RUN/"FINAL_REPORT.txt").write_text(
        report,encoding="utf-8"
    )

    progress(
        100,
        "Diagnostic completed"
        if exit_code == 0 else "Diagnostic failed"
    )

    print("\n"+report)

raise SystemExit(exit_code)
