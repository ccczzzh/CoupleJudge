import hashlib
import json
import os
import subprocess
import threading
import time

from pathlib import Path
from datetime import datetime
from uuid import uuid4

from collections import Counter

ROOT = Path.cwd()

STACK = ROOT / (
    "Testing/Runs/"
    "B4_UNIFIED_U9B3B_R2_20261127_134741_f5595212"
)

nonce = uuid4().hex

RUN = ROOT / "Testing/Runs" / (
    "B4_UNIFIED_U11I_R11_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + nonce[:8]
)

RUN.mkdir(parents=True, exist_ok=False)

TITLE = "U11I-R7-0E7A7964"

START = time.monotonic()
STOP = threading.Event()
WAITING = threading.Event()

stage = {"p":0,"message":"Starting"}
results = {}
exit_code = 1

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def progress(p, message):
    stage.update(p=p,message=message)

    n = int(p*30/100)
    bar = "#"*n + "-"*(30-n)

    print(
        f"[{bar}] {p}% | {message} | "
        f"{time.monotonic()-START:.1f}s",
        flush=True
    )

def heartbeat():
    while not STOP.wait(5):
        if not WAITING.is_set():
            progress(stage["p"],stage["message"])

threading.Thread(
    target=heartbeat,daemon=True
).start()

def cmd(*args, data=None, timeout=30):
    p = subprocess.run(
        list(args),
        input=data,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout
    )

    need(
        p.returncode == 0,
        "Docker command or read-only probe failed"
    )

    return p.stdout.strip()

def wait_for_user(message):
    WAITING.set()

    try:
        print("\n"+message)
        answer = input(
            "Type DONE when completed, or STOP: "
        ).strip().upper()

        need(
            answer == "DONE",
            "Operator stopped the test"
        )
    finally:
        WAITING.clear()

PROBE = r"""
import os
import sys
import json
import hmac
import hashlib

from collections import Counter
from sqlalchemy import create_engine, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

try:
    params = json.load(sys.stdin)

    marker = params["title"]
    salt = params["salt"].encode()

    def key(value):
        return hmac.new(
            salt,
            str(value).encode(),
            hashlib.sha256
        ).hexdigest()

    url = make_url(
        os.environ["COUPLEJUDGE_DATABASE_URL"]
    )

    assert url.drivername == "mysql+pymysql"
    assert url.host == "cj-test-db"
    assert url.port == 3306
    assert url.database == "btwn_b4_synthetic"
    assert url.username == "btwn_b4_test"

    from app.models import (
        Couple,
        Decision,
        CurrentCoupleMembership
    )

    from app.models.compromise_record import (
        CompromiseRecord
    )

    from app.models.decision_constraints import (
        DecisionConstraint
    )

    from app.models.outcome_review import (
        OutcomeReview
    )

    engine = create_engine(
        url,echo=False,hide_parameters=True
    )

    with engine.connect() as conn:
        conn.exec_driver_sql(
            "START TRANSACTION READ ONLY"
        )

        db = Session(
            bind=conn,autoflush=False
        )

        try:
            couples = db.scalars(
                select(Couple)
            ).all()

            decisions = db.scalars(
                select(Decision)
            ).all()

            bank = db.scalars(
                select(CompromiseRecord)
            ).all()

            memberships = db.scalars(
                select(CurrentCoupleMembership)
            ).all()

            constraints = db.scalars(
                select(DecisionConstraint)
            ).all()

            reviews = db.scalars(
                select(OutcomeReview)
            ).all()

            report = {
                "memberships":len(memberships),
                "relationships":[],
                "decisions":[]
            }

            for c in couples:
                cases = [
                    d for d in decisions
                    if d.couple_id == c.couple_id
                ]

                ids = {
                    d.case_id for d in cases
                }

                report["relationships"].append({
                    "key":key(c.couple_id),
                    "status":c.status,
                    "method":c.unlink_method,
                    "members":sorted([
                        key(c.partner_a_id),
                        key(c.partner_b_id)
                    ]),
                    "decisions":len(cases),
                    "bank":sum(
                        r.case_id in ids
                        for r in bank
                    )
                })

            for d in decisions:
                recommendation_text = (
                    d.recommendation or ""
                )

                positive_warning = (
                    "\u6309\u76ee\u524d\u586b\u5199\u7684\u4fe1\u606f"
                    in recommendation_text
                )

                conflict_warning = (
                    "\u672a\u6ee1\u8db3\u7684\u6761\u4ef6"
                    in recommendation_text
                )

                report.setdefault(
                    "warning_audit",[]
                ).append({
                    "marker":d.title == marker,
                    "rule_version":
                        d.recommendation_rule_version,
                    "strategy":
                        d.recommendation_strategy,
                    "positive_reminder":positive_warning,
                    "conflict_reminder":conflict_warning
                })

                text = (
                    recommendation_text
                    if d.title == marker
                    else (d.recommendation_reason or "")
                )

                report["decisions"].append({
                    "key":key(d.case_id),
                    "relation":key(d.couple_id),
                    "marker":d.title == marker,
                    "status":d.status,
                    "invitation":d.invitation_status,
                    "recommendation_saved":bool(
                        d.recommendation
                    ),
                    "rule_version":
                        d.recommendation_rule_version,
                    "constraint_count":sum(
                        r.case_id == d.case_id
                        for r in constraints
                    ),
                    "positive_reminder":(
                        "\u6309\u76ee\u524d\u586b\u5199\u7684\u4fe1\u606f"
                        in text
                    ),
                    "conflict_reminder":(
                        "\u672a\u6ee1\u8db3\u7684\u6761\u4ef6"
                        in text
                    ),
                    "final_choice":d.final_choice,
                    "confirmed_count":sum(
                        r.case_id == d.case_id
                        and r.confirmation == "confirmed"
                        for r in reviews
                    ),
                    "bank_count":sum(
                        r.case_id == d.case_id
                        for r in bank
                    ),
                    **({
                        "warning_source":
                            "recommendation",
                        "strategy":
                            d.recommendation_strategy,
                        "recommendation_digest":
                            key(d.recommendation or ""),
                        "reason_digest":
                            key(d.recommendation_reason or ""),
                        "constraint_rows":[
                            {
                                "side":r.side,
                                "currency":r.currency,
                                "budget_max_minor":
                                    r.budget_max_minor,
                                "option_cost_minor":
                                    r.option_cost_minor,
                                "available_minutes":
                                    r.available_minutes,
                                "option_minutes":
                                    r.option_minutes,
                                "required_features":
                                    sorted(r.required_features or []),
                                "offered_features":
                                    sorted(r.offered_features or [])
                            }
                            for r in sorted(
                                constraints,
                                key=lambda x:x.side
                            )
                            if r.case_id == d.case_id
                        ]
                    } if d.title == marker else {})
                })

        finally:
            db.close()
            conn.rollback()

    engine.dispose()

    print(json.dumps(report))

except Exception as error:
    print(json.dumps({
        "error_type":type(error).__name__
    }))
    raise SystemExit(1)
"""

def verify_ownership():
    need(
        not any(os.environ.get(k) for k in (
            "DOCKER_HOST","DOCKER_CONTEXT"
        )),
        "Docker environment override detected"
    )

    context = cmd(
        "docker","context","show"
    )

    host = cmd(
        "docker","context","inspect",
        context,
        "--format",
        "{{.Endpoints.docker.Host}}"
    )

    need(
        host.lower().startswith("npipe:"),
        "Docker engine is not local"
    )

    owned = json.loads(
        (STACK/"OWNERSHIP.json").read_text(
            encoding="utf-8-sig"
        )
    )

    for role in ("api","db","proxy"):
        item = owned["containers"][role]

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
            owned["nonce"]
        ])

        need(
            actual == expected,
            "Container ownership mismatch: "+role
        )

    net = owned["networks"]["dbnet"]

    actual = cmd(
        "docker","network","inspect",
        "--format",
        '{{.Id}}|{{.Internal}}|'
        '{{index .Labels "btwn.u9.nonce"}}',
        net["id"]
    )

    need(
        actual == "|".join([
            net["id"],
            "true",
            owned["nonce"]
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
            owned["containers"]["db"]["id"],
            owned["containers"]["api"]["id"]
        },
        "Unexpected database network members"
    )

    return owned

def snapshot():
    owned = verify_ownership()

    raw = cmd(
        "docker","exec","-i",
        owned["containers"]["api"]["id"],
        "python","-B","-c",PROBE,
        data=json.dumps({
            "title":TITLE,
            "salt":nonce
        })
    )

    return json.loads(raw)

def marker_rows(state):
    return [
        d for d in state["decisions"]
        if d["marker"]
    ]

def public_snapshot(state):
    return {
        "relationships":len(
            state["relationships"]
        ),
        "statuses":dict(Counter(
            r["status"]
            for r in state["relationships"]
        )),
        "decisions":len(state["decisions"]),
        "bank_records":sum(
            r["bank"]
            for r in state["relationships"]
        ),
        "memberships":state["memberships"],
        "marker_count":len(marker_rows(state)),
        "marker_invitation_statuses":[
            d["invitation"]
            for d in marker_rows(state)
        ]
    }



try:
    progress(10,"Checking completed decision")

    base = snapshot()
    results["BASELINE"] = public_snapshot(base)

    active = [
        r for r in base["relationships"]
        if r["status"] == "active"
    ]

    historical = [
        r for r in base["relationships"]
        if r["status"] == "unlinked"
    ]

    matched = marker_rows(base)

    need(
        len(base["relationships"]) == 3
        and len(active) == 1
        and len(historical) == 2
        and base["memberships"] == 2
        and len(base["decisions"]) == 5
        and len(matched) == 1,
        "Unexpected completed-case baseline"
    )

    saved = matched[0]
    relation = active[0]
    new_key = relation["key"]
    new_case = saved["key"]

    def metadata(d):
        return {
            k:v for k,v in d.items()
            if k not in ("key","relation","marker")
        }

    results["COMPLETED_CASE_METADATA"] = metadata(saved)

    results["ACTIVE_RELATION_SUMMARY"] = {
        "decisions":relation["decisions"],
        "bank_records":relation["bank"],
        "member_count":len(relation["members"])
    }

    checks = {
        "CASE_BELONGS_TO_NEW_RELATION":
            saved["relation"] == new_key,

        "ONE_NEW_DECISION":
            relation["decisions"] == 1,

        "SAME_TWO_TEST_MEMBERS":
            len(set(relation["members"])) == 2
            and all(
                r["members"] == relation["members"]
                for r in historical
            ),

        "OUTCOME_COMPLETED":
            saved["status"] == "completed",

        "VALID_FINAL_CHOICE":
            saved["final_choice"] in (
                "option_a","option_b"
            ),

        "BOTH_PARTNERS_CONFIRMED":
            saved["confirmed_count"] == 2,

        "ONE_BANK_RECORD_FOR_CASE":
            saved["bank_count"] == 1,

        "ONE_BANK_RECORD_FOR_NEW_RELATION":
            relation["bank"] == 1,

        "TOTAL_BANK_RECORDS_TWO":
            sum(
                r["bank"]
                for r in base["relationships"]
            ) == 2,

        "INVITATION_ACCEPTED":
            saved["invitation"] == "accepted",

        "RECOMMENDATION_SAVED":
            saved["recommendation_saved"] is True,

        "POSITIVE_WARNING_CORRECT":
            saved["positive_reminder"] is True
            and saved["conflict_reminder"] is False,

        "BOTH_OPTIONS_FEASIBLE":
            saved["strategy"] == "both_feasible",

        "RULE_VERSION_CORRECT":
            saved["rule_version"] == "rules-v2.1-random"
    }

    results["COMPLETED_CASE_CHECKS"] = checks

    failed = [
        k for k,v in checks.items()
        if not v
    ]

    need(
        not failed,
        "Completed-case checks failed: "
        + ",".join(failed)
    )

    progress(30,"Checking earlier evidence")

    def read_report_row(path,prefix):
        rows = [
            json.loads(line[len(prefix):])
            for line in path.read_text(
                encoding="utf-8-sig"
            ).splitlines()
            if line.startswith(prefix)
        ]

        need(
            len(rows) == 1,
            "Missing expected evidence row"
        )

        return rows[0]

    r9 = read_report_row(
        ROOT / (
            "Testing/Runs/"
            "B4_UNIFIED_U11I_R9_"
            "20261127_155322_90187936/"
            "FINAL_REPORT.txt"
        ),
        "NEW_RECOMMENDATION_METADATA: "
    )

    # These fields should remain stable after outcome
    # confirmation. Digests from different runs have
    # different salts and are not compared here.

    stable_fields = [
        "invitation",
        "recommendation_saved",
        "rule_version",
        "constraint_count",
        "positive_reminder",
        "conflict_reminder",
        "warning_source",
        "strategy",
        "constraint_rows"
    ]

    differences = [
        k for k in stable_fields
        if saved.get(k) != r9.get(k)
    ]

    results["R9_STABLE_FIELD_DIFFERENCES"] = differences

    need(
        not differences,
        "Recommendation metadata mismatch: "
        + ",".join(differences)
    )

    old_cases = [
        metadata(d)
        for d in base["decisions"]
        if d["key"] != new_case
    ]

    r7 = read_report_row(
        ROOT / (
            "Testing/Runs/"
            "B4_UNIFIED_U11I_R7_"
            "20261127_154602_0e7a7964/"
            "FINAL_REPORT.txt"
        ),
        "HISTORICAL_CASE_METADATA: "
    )

    def canonical(rows):
        return sorted(
            json.dumps(
                r,sort_keys=True,ensure_ascii=True
            )
            for r in rows
        )

    results["HISTORICAL_METADATA_MATCH"] = (
        len(old_cases) == 4
        and canonical(old_cases) == canonical(r7)
    )

    need(
        results["HISTORICAL_METADATA_MATCH"],
        "Historical decision metadata changed"
    )

    results["NEW_BANK_RECORD_VERIFIED"] = True
    results["COMPLETED_OUTCOME_VERIFIED"] = True
    results["POSITIVE_RECOMMENDATION_VERIFIED"] = True

    progress(50,"Waiting for final safety exit")

    wait_for_user(
        "FINAL STEP: Android performs immediate "
        "safety exit from the current TEST relationship.\n"
        "Refresh iPhone relationship status.\n"
        "Verify BOTH devices are unlinked.\n"
        "Verify the old shared decision and Love Bank "
        "are no longer accessible.\n"
        "Do not rebind or create any new decision.\n"
        "Type DONE only after all checks are complete."
    )

    progress(75,"Checking post-exit persistence")

    final = snapshot()
    results["AFTER_SAFETY_EXIT"] = (
        public_snapshot(final)
    )

    before_cases = {
        d["key"]:d
        for d in base["decisions"]
    }

    after_cases = {
        d["key"]:d
        for d in final["decisions"]
    }

    case_differences = []

    for key,old in before_cases.items():
        now = after_cases.get(key)

        if now is None:
            case_differences.append(
                ["CASE_MISSING"]
            )
        else:
            changed = sorted(
                k for k in set(old)|set(now)
                if old.get(k) != now.get(k)
            )

            if changed:
                case_differences.append(changed)

    results["POST_EXIT_CASE_DIFFERENCES"] = (
        case_differences
    )

    results["ALL_DECISION_METADATA_UNCHANGED"] = (
        before_cases == after_cases
    )

    current = marker_rows(final)

    results["RECOMMENDATION_CONTENT_UNCHANGED"] = (
        len(current) == 1
        and current[0]["recommendation_digest"]
            == saved["recommendation_digest"]
    )

    results["RECOMMENDATION_REASON_UNCHANGED"] = (
        len(current) == 1
        and current[0]["reason_digest"]
            == saved["reason_digest"]
    )

    expected_relations = {
        r["key"]:dict(r)
        for r in base["relationships"]
    }

    expected_relations[new_key]["status"] = "unlinked"
    expected_relations[new_key]["method"] = "safety"

    actual_relations = {
        r["key"]:r
        for r in final["relationships"]
    }

    final_checks = {
        "ALL_THREE_RELATIONSHIPS_UNLINKED":
            len(final["relationships"]) == 3
            and all(
                r["status"] == "unlinked"
                for r in final["relationships"]
            ),

        "CURRENT_MEMBERSHIPS_CLEARED":
            final["memberships"] == 0,

        "RELATIONSHIP_TRANSITION_CORRECT":
            expected_relations == actual_relations,

        "ALL_FIVE_DECISIONS_RETAINED":
            len(final["decisions"]) == 5
            and before_cases.keys() == after_cases.keys(),

        "DECISION_METADATA_UNCHANGED":
            results["ALL_DECISION_METADATA_UNCHANGED"],

        "RECOMMENDATION_CONTENT_RETAINED":
            results["RECOMMENDATION_CONTENT_UNCHANGED"],

        "RECOMMENDATION_REASON_RETAINED":
            results["RECOMMENDATION_REASON_UNCHANGED"],

        "LOVE_BANK_RECORDS_RETAINED":
            sum(
                r["bank"]
                for r in final["relationships"]
            ) == 2,

        "NEW_DECISION_REMAINS_IN_OLD_RELATION":
            len(current) == 1
            and current[0]["relation"] == new_key
            and current[0]["bank_count"] == 1
    }

    results["FINAL_PERSISTENCE_CHECKS"] = final_checks

    failed = [
        k for k,v in final_checks.items()
        if not v
    ]

    need(
        not failed,
        "Post-exit checks failed: "
        + ",".join(failed)
    )

    progress(95,"Checking local service health")

    import urllib.request

    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({})
    )

    with opener.open(
        "http://127.0.0.1:7140/health",
        timeout=5
    ) as response:
        health = json.loads(response.read())
        results["LOCAL_HEALTH_HTTP"] = response.status

    need(
        results["LOCAL_HEALTH_HTTP"] == 200
        and health.get("release_ready") is False,
        "Unexpected local health state"
    )

    results["TWO_DEVICE_EXIT_UI_REPORTED_PASS"] = True
    results["CONTROLLED_PERSISTENCE_GATE"] = "PASS"

    exit_code = 0

except Exception as error:
    results["ERROR_TYPE"] = type(error).__name__
    results["ERROR"] = (
        str(error)
        if isinstance(error,RuntimeError)
        else "Unexpected diagnostic error"
    )

finally:
    STOP.set()

    results["SCRIPT_DATABASE_WRITES"] = "NO"
    results["BUSINESS_SOURCE_MODIFIED"] = "NO"
    results["CONTAINERS_MODIFIED"] = "NO"
    results["GIT_COMMIT_OR_PUSH"] = "NO"
    results["RAW_IDS_OR_TOKENS_EXPORTED"] = "NO"
    results["SIMULATOR_BUG001"] = "OPEN"
    results["G02_S2_P0"] = "OPEN"
    results["F5C2_READ_TIMING_RISK"] = "OPEN"
    results["RELEASE_GATE"] = "V1_NO_GO"

    results["STATUS"] = (
        "PASS" if exit_code == 0 else "FAIL"
    )

    results["ELAPSED_SECONDS"] = round(
        time.monotonic()-START,2
    )

    results["EVIDENCE_PATH"] = str(RUN)
    results["EXIT_CODE"] = exit_code

    lines = [
        "===== B4 UNIFIED U11I R11 FINAL REPORT ====="
    ]

    for k,v in results.items():
        lines.append(
            k+": "+json.dumps(v,ensure_ascii=True)
        )

    lines.append("===== END FINAL REPORT =====")

    report = "\n".join(lines)

    (RUN/"FINAL_REPORT.txt").write_text(
        report,encoding="utf-8"
    )

    (RUN/"RESULTS.json").write_text(
        json.dumps(
            results,ensure_ascii=True,indent=2
        ),
        encoding="utf-8"
    )

    progress(100,"Final audit finished")
    print("\n"+report)

raise SystemExit(exit_code)
