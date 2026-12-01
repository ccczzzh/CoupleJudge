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
    "B4_UNIFIED_U11I_R10_"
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
    progress(10,"Checking existing R7 decision")

    base = snapshot()

    results["RESUMED_FROM_R7"] = True
    results["WARNING_FIELD_CORRECTED"] = True
    results["HISTORICAL_WARNING_CHECK"] = (
        base.get("warning_audit",[])
    )
    results["HISTORICAL_LEGACY_FLAGS_RETAINED_ONLY_FOR_COMPARISON"] = True
    results["REUSED_EXISTING_CASE"] = True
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
        "Unexpected resumed database state"
    )

    new_key = active[0]["key"]
    new_case = matched[0]["key"]

    need(
        matched[0]["relation"] == new_key
        and active[0]["decisions"] == 1
        and active[0]["bank"] == 0
        and len(set(active[0]["members"])) == 2
        and all(
            r["members"] == active[0]["members"]
            for r in historical
        ),
        "New relationship isolation mismatch"
    )

    old_relations = {
        r["key"]:r
        for r in historical
    }

    old_cases = {
        d["key"]:d
        for d in base["decisions"]
        if d["key"] != new_case
    }

    def metadata(d):
        return {
            k:v for k,v in d.items()
            if k not in (
                "key","relation","marker"
            )
        }

    def history_unchanged(state):
        relations = {
            r["key"]:r
            for r in state["relationships"]
        }

        cases = {
            d["key"]:d
            for d in state["decisions"]
        }

        return (
            all(
                relations.get(k) == v
                for k,v in old_relations.items()
            )
            and all(
                cases.get(k) == v
                for k,v in old_cases.items()
            )
        )

    progress(30,"Checking R7 historical evidence")

    evidence = ROOT / (
        "Testing/Runs/"
        "B4_UNIFIED_U11I_R7_"
        "20261127_154602_0e7a7964/"
        "FINAL_REPORT.txt"
    )

    lines = evidence.read_text(
        encoding="utf-8-sig"
    ).splitlines()

    prefix = "HISTORICAL_CASE_METADATA: "

    rows = [
        json.loads(line[len(prefix):])
        for line in lines
        if line.startswith(prefix)
    ]

    need(
        len(rows) == 1,
        "R7 historical evidence missing"
    )

    def canonical(items):
        return sorted(
            json.dumps(
                item,
                sort_keys=True,
                ensure_ascii=True
            )
            for item in items
        )

    need(
        len(old_cases) == 4
        and canonical([
            metadata(d)
            for d in old_cases.values()
        ]) == canonical(rows[0]),
        "Historical case metadata differs from R7"
    )

    results["R7_HISTORICAL_METADATA_MATCH"] = True
    results["NEW_RELATION_ISOLATED"] = True
    results["INVITATION_PERSISTED"] = True

    progress(50,"Verifying saved positive recommendation")

    saved = matched[0]

    results["NEW_RECOMMENDATION_METADATA"] = (
        metadata(saved)
    )

    previous_report = ROOT / (
        "Testing/Runs/"
        "B4_UNIFIED_U11I_R9_"
        "20261127_155322_90187936/"
        "FINAL_REPORT.txt"
    )

    prefix = "NEW_RECOMMENDATION_METADATA: "

    previous_rows = [
        json.loads(line[len(prefix):])
        for line in previous_report.read_text(
            encoding="utf-8-sig"
        ).splitlines()
        if line.startswith(prefix)
    ]

    need(
        len(previous_rows) == 1,
        "Previous R9 metadata missing"
    )

    def changed_fields(before,after,excluded=()):
        return sorted(
            k for k in set(before)|set(after)
            if k not in excluded
            and before.get(k) != after.get(k)
        )

    previous_changes = changed_fields(
        previous_rows[0],
        metadata(saved),
        (
            "recommendation_digest",
            "reason_digest"
        )
    )

    results["R9_BASELINE_METADATA_DIFFERENCES"] = (
        previous_changes
    )

    results["R9_BASELINE_METADATA_MATCH"] = (
        not previous_changes
    )

    need(
        not previous_changes,
        "Current metadata differs from R9 baseline"
    )

    expected_conditions = sorted([
        ("GBP",5000,2000,180,120),
        ("GBP",5000,1000,180,60)
    ])

    actual_conditions = [
        (
            row["currency"],
            row["budget_max_minor"],
            row["option_cost_minor"],
            row["available_minutes"],
            row["option_minutes"]
        )
        for row in saved["constraint_rows"]
    ]

    results["NUMERIC_INPUTS_MATCH"] = (
        len(actual_conditions) == 2
        and all(
            all(value is not None for value in row)
            for row in actual_conditions
        )
        and sorted(actual_conditions)
            == expected_conditions
    )

    results["NO_EXTRA_REQUIRED_FEATURES"] = all(
        not row["required_features"]
        for row in saved["constraint_rows"]
    )

    results["BOTH_OPTIONS_FEASIBLE"] = (
        saved["strategy"] == "both_feasible"
    )

    need(
        results["NUMERIC_INPUTS_MATCH"],
        "Saved numeric conditions differ from test plan"
    )

    need(
        results["NO_EXTRA_REQUIRED_FEATURES"],
        "Unexpected additional required features"
    )

    need(
        results["BOTH_OPTIONS_FEASIBLE"],
        "Saved feasibility strategy is not both_feasible"
    )

    need(
        saved["invitation"] == "accepted"
        and saved["status"] == "recommended"
        and saved["recommendation_saved"]
        and saved["rule_version"] == "rules-v2.1-random"
        and saved["constraint_count"] == 2
        and saved["positive_reminder"]
        and not saved["conflict_reminder"]
        and saved["final_choice"] is None
        and saved["confirmed_count"] == 0
        and saved["bank_count"] == 0,
        "Positive recommendation persistence mismatch"
    )

    results["ACCEPTANCE_PERSISTED"] = True
    results["POSITIVE_REMINDER_PERSISTED"] = True

    progress(65,"Checking local service health")

    import urllib.request

    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({})
    )

    with opener.open(
        "http://127.0.0.1:7140/health",
        timeout=5
    ) as response:
        health = json.loads(response.read())
        status = response.status

    need(
        status == 200
        and health.get("release_ready") is False,
        "Unexpected local service health"
    )

    results["LOCAL_HEALTH_HTTP"] = status
    results["RELEASE_READY_FALSE"] = True


    def transition_report(state):
        current = marker_rows(state)

        current_fields = (
            changed_fields(saved,current[0])
            if len(current) == 1
            else ["MARKER_COUNT_CHANGED"]
        )

        current_relations = {
            r["key"]:r
            for r in state["relationships"]
        }

        current_cases = {
            d["key"]:d
            for d in state["decisions"]
        }

        relation_changes = []

        for k,old in old_relations.items():
            now = current_relations.get(k)

            if now is None:
                relation_changes.append(
                    ["RELATION_MISSING"]
                )
            else:
                fields = changed_fields(old,now)

                if fields:
                    relation_changes.append(fields)

        case_changes = []

        for k,old in old_cases.items():
            now = current_cases.get(k)

            if now is None:
                case_changes.append(
                    ["CASE_MISSING"]
                )
            else:
                fields = changed_fields(old,now)

                if fields:
                    case_changes.append(fields)

        return {
            "current_case_count":len(current),
            "current_case_changed_fields":
                current_fields,
            "historical_relationship_changes":
                relation_changes,
            "historical_decision_changes":
                case_changes,
            "recommendation_content_unchanged":(
                len(current) == 1
                and current[0].get(
                    "recommendation_digest"
                ) == saved.get(
                    "recommendation_digest"
                )
            ),
            "recommendation_reason_unchanged":(
                len(current) == 1
                and current[0].get(
                    "reason_digest"
                ) == saved.get(
                    "reason_digest"
                )
            ),
            "database_summary":
                public_snapshot(state)
        }

    progress(70,"Waiting for iPhone reopen only")

    wait_for_user(
        "STEP 3C-1: On iPhone ONLY, reopen "
        "U11I-R7-0E7A7964.\n"
        "Verify the existing recommendation "
        "and positive reminder.\n"
        "Do not generate again, edit proposals, "
        "or confirm the outcome.\n"
        "Leave Android untouched."
    )

    after_iphone = snapshot()

    results["IPHONE_REOPEN_DIFF"] = (
        transition_report(after_iphone)
    )

    need(
        marker_rows(after_iphone) == [saved]
        and history_unchanged(after_iphone),
        "Database difference after iPhone reopen"
    )

    results["IPHONE_REOPEN_PERSISTENCE"] = True

    progress(75,"Waiting for Android reopen only")

    wait_for_user(
        "STEP 3C-2: On Android ONLY, reopen "
        "the same existing recommendation.\n"
        "Verify it matches iPhone.\n"
        "Do not generate again, edit proposals, "
        "or confirm the outcome.\n"
        "Leave iPhone untouched."
    )

    verified = snapshot()

    results["ANDROID_REOPEN_DIFF"] = (
        transition_report(verified)
    )

    need(
        marker_rows(verified) == [saved]
        and history_unchanged(verified),
        "Database difference after Android reopen"
    )

    results["ANDROID_REOPEN_PERSISTENCE"] = True
    results["REOPEN_PERSISTENCE_VERIFIED"] = True
    results["TWO_DEVICE_UI_REPORTED_PASS"] = True

    progress(80,"Waiting for final safety exit")

    wait_for_user(
        "STEP 4: Android performs immediate "
        "safety exit from this TEST relationship.\n"
        "Verify both devices show unlinked."
    )

    final = snapshot()

    results["POST_EXIT_DIFF"] = (
        transition_report(final)
    )

    results["AFTER_SAFETY_EXIT"] = (
        public_snapshot(final)
    )

    matched = marker_rows(final)

    relations = [
        r for r in final["relationships"]
        if r["key"] == new_key
    ]

    need(
        len(relations) == 1
        and relations[0]["status"] == "unlinked"
        and relations[0]["method"] == "safety"
        and relations[0]["bank"] == 0
        and relations[0]["decisions"] == 1
        and len(matched) == 1
        and matched[0]["key"] == new_case
        and matched[0]["relation"] == new_key
        and final["memberships"] == 0
        and all(
            r["status"] == "unlinked"
            for r in final["relationships"]
        )
        and history_unchanged(final),
        "Post-exit persistence mismatch"
    )

    need(
        matched[0] == saved
        and len(final["decisions"]) == 5,
        "Saved decision metadata changed after exit"
    )

    results["POST_EXIT_RECOMMENDATION_RETAINED"] = True

    results["POST_EXIT_DECISION_RETAINED"] = True
    results["OLD_DATA_UNCHANGED"] = True
    results["NEW_BANK_EMPTY"] = True
    results["MEMBERSHIPS_CLEARED"] = True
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
    results["USER_UI_ACTIONS"] = (
        "MANUAL_TEST_OPERATIONS_ONLY"
    )
    results["BUSINESS_SOURCE_MODIFIED"] = "NO"
    results["CONTAINERS_MODIFIED"] = "NO"
    results["GIT_COMMIT_OR_PUSH"] = "NO"
    results["RAW_IDS_OR_TOKENS_EXPORTED"] = "NO"

    results["STATUS"] = (
        "PASS" if exit_code == 0 else "FAIL"
    )

    results["RELEASE_GATE"] = "V1_NO_GO"

    results["ELAPSED_SECONDS"] = round(
        time.monotonic()-START,2
    )

    results["EVIDENCE_PATH"] = str(RUN)
    results["EXIT_CODE"] = exit_code

    lines = [
        "===== B4 UNIFIED U11I R10 FINAL REPORT ====="
    ]

    for k,v in results.items():
        lines.append(
            k+": "+json.dumps(
                v,ensure_ascii=True
            )
        )

    lines.append("===== END FINAL REPORT =====")

    report = "\n".join(lines)

    (RUN/"FINAL_REPORT.txt").write_text(
        report,encoding="utf-8"
    )

    progress(100,"Controlled audit finished")
    print("\n"+report)

raise SystemExit(exit_code)

