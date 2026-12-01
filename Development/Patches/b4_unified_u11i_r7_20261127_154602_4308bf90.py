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
    "B4_UNIFIED_U11I_R7_"
    + datetime.now().strftime("%Y%m%d_%H%M%S")
    + "_" + nonce[:8]
)

RUN.mkdir(parents=True, exist_ok=False)

TITLE = "U11I-R7-" + nonce[:8].upper()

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
                text = (
                    d.recommendation_reason or ""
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
                    )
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
    progress(5,"Capturing baseline")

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

    need(
        len(base["relationships"]) == 3
        and len(active) == 1
        and len(historical) == 2
        and len(base["decisions"]) == 4
        and base["memberships"] == 2
        and active[0]["decisions"] == 0
        and active[0]["bank"] == 0
        and len(set(active[0]["members"])) == 2
        and all(
            r["members"] == active[0]["members"]
            for r in historical
        )
        and not marker_rows(base),
        "Unexpected already-bound baseline"
    )

    old_relations = {
        r["key"]:r
        for r in historical
    }

    old_cases = {
        d["key"]:d
        for d in base["decisions"]
    }

    results["HISTORICAL_CASE_METADATA"] = [
        {
            k:v for k,v in d.items()
            if k not in (
                "key","relation","marker"
            )
        }
        for d in base["decisions"]
    ]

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

    progress(20,"Verifying existing new relationship")

    bound = base

    results["AFTER_REBIND"] = public_snapshot(bound)
    results["REUSED_EXISTING_BINDING"] = True

    need(
        history_unchanged(bound),
        "Historical data mismatch"
    )

    new_key = active[0]["key"]

    results["NEW_RELATION_ISOLATED"] = True

    progress(40,"Waiting for one new decision")

    wait_for_user(
        "STEP 2: On iPhone create exactly one "
        "decision with this exact title:\n"
        + TITLE +
        "\nDo not accept it yet."
    )

    created = snapshot()

    results["AFTER_CREATE"] = (
        public_snapshot(created)
    )

    matched = marker_rows(created)

    need(
        len(matched) == 1
        and matched[0]["relation"] == new_key
        and matched[0]["invitation"] == "pending"
        and len(created["decisions"]) == 5
        and history_unchanged(created),
        "New decision not persisted as expected"
    )

    new_case = matched[0]["key"]

    results["INVITATION_PERSISTED"] = True

    progress(60,"Waiting for invitation acceptance")

    wait_for_user(
        "STEP 3: On Android accept the new "
        "invitation. Do not submit proposals."
    )

    accepted = snapshot()

    results["AFTER_ACCEPT"] = (
        public_snapshot(accepted)
    )

    matched = marker_rows(accepted)

    need(
        len(matched) == 1
        and matched[0]["key"] == new_case
        and matched[0]["relation"] == new_key
        and matched[0]["invitation"] == "accepted"
        and history_unchanged(accepted),
        "Acceptance persistence mismatch"
    )

    results["ACCEPTANCE_PERSISTED"] = True

    progress(70,"Waiting for positive recommendation")

    wait_for_user(
        "STEP 3B: Complete structured proposals.\n"
        "iPhone: Museum, budget GBP 50, cost GBP 20, "
        "available 180 min, duration 120 min.\n"
        "Android: Park walk, budget GBP 50, cost GBP 10, "
        "available 180 min, duration 60 min.\n"
        "Add a short reason on each device.\n"
        "Do not select extra required features.\n"
        "Generate the recommendation once.\n"
        "Verify both devices show the same positive reminder.\n"
        "Do not confirm the final outcome."
    )

    recommended = snapshot()
    matched = marker_rows(recommended)

    results["AFTER_RECOMMENDATION"] = (
        public_snapshot(recommended)
    )

    need(
        len(matched) == 1
        and matched[0]["key"] == new_case
        and matched[0]["relation"] == new_key,
        "Recommendation case identity mismatch"
    )

    saved = matched[0]

    results["NEW_RECOMMENDATION_METADATA"] = {
        k:v for k,v in saved.items()
        if k not in ("key","relation","marker")
    }

    need(
        saved["invitation"] == "accepted"
        and saved["recommendation_saved"]
        and saved["constraint_count"] == 2
        and saved["positive_reminder"]
        and not saved["conflict_reminder"]
        and saved["bank_count"] == 0
        and history_unchanged(recommended),
        "Positive recommendation persistence mismatch"
    )

    results["POSITIVE_REMINDER_PERSISTED"] = True

    progress(80,"Waiting for final safety exit")

    wait_for_user(
        "STEP 4: Android performs immediate "
        "safety exit from this TEST relationship.\n"
        "Verify both devices show unlinked."
    )

    final = snapshot()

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
        "===== B4 UNIFIED U11I R7 FINAL REPORT ====="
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

