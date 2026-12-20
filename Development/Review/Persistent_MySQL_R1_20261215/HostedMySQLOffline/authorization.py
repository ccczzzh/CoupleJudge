"""Non-activated hosted MySQL authorization delta. No API client, dispatch or secret writer.

The API reader and pins must be supplied by a separately reviewed runtime controller.
The historic marker workflow cannot authorize this scope. Only synthetic tests use this module.
"""
from __future__ import annotations
import base64
import datetime as dt
import hashlib
import json
import os
import re
import stat
import time
from pathlib import Path

REPO = "ccczzzh/CoupleJudge"
OWNER = "ccczzzh"
OWNER_ID = 28344912
REF = "refs/heads/main"
STAGE = "G02_SYNTHETIC_0009_RESTORE_0010"
SCOPE = "ONE_ISOLATED_SYNTHETIC_MYSQL_PAIR_NO_PRODUCTION_NO_R2E_RELEASE"
WORKFLOW_PATH = ".github/workflows/p026-hosted-mysql.yml"  # proposed; not installed
ENVIRONMENT = "p026-hosted-mysql-review"  # proposed; not configured
MAX_GRANT = 16384
# The whole approved stage must fit within the short grant; this is a candidate bound,
# not evidence of sufficiency. An actual controller must enforce its job deadline.
JOB_RESERVE = 900
IMAGE_CONFIG = "sha256:7dcddc01f13bab2f15cde676d44d01f61fc9f99fe7785e86196dfc07d358ae2b"

class Hold(RuntimeError):
    pass

def need(ok, reason):
    if not ok:
        raise Hold(reason)

def hex64(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None

def gitsha(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{40}", value) is not None

def digest_id(value):
    return type(value) is str and value.startswith("sha256:") and hex64(value[7:])

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("utf-8")

def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        need(key not in obj, "duplicate authorization field")
        obj[key] = value
    return obj

def json_object(raw):
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    need(type(value) is dict, "invalid authorization object")
    return value

def utc_epoch(value):
    return int(dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(
        tzinfo=dt.timezone.utc).timestamp())

def verify_run(run, run_id, execution_sha, statuses):
    need(type(run["id"]) is int and str(run["id"]) == run_id and
         type(run["run_attempt"]) is int and run["run_attempt"] == 1 and
         run["repository"]["full_name"] == REPO and run["head_repository"]["full_name"] == REPO and
         run["path"] == WORKFLOW_PATH and run["event"] == "workflow_dispatch" and
         run["head_branch"] == "main" and run["head_sha"] == execution_sha and
         run["actor"]["id"] == OWNER_ID and run["triggering_actor"]["id"] == OWNER_ID and
         run["status"] in statuses, "remote run identity mismatch")

def environment_id(row):
    need(type(row) is dict and row.get("name") == ENVIRONMENT and
         type(row.get("id")) is int and row["id"] > 0,
         "unexpected environment identity")
    return row["id"]

def pending_environment(rows):
    # Exactly one pending Environment and one expected required reviewer.
    # Anonymous GET cannot establish current_user_can_approve for the Owner.
    need(type(rows) is list and len(rows) == 1 and type(rows[0]) is dict,
         "expected exactly one pending deployment")
    row = rows[0]
    eid = environment_id(row.get("environment"))
    reviewers = row.get("reviewers")
    need(type(reviewers) is list and len(reviewers) == 1 and type(reviewers[0]) is dict
         and reviewers[0].get("type") == "User", "unexpected pending reviewers")
    reviewer = reviewers[0].get("reviewer")
    need(type(reviewer) is dict and type(reviewer.get("id")) is int and reviewer["id"] == OWNER_ID
         and reviewer.get("login") == OWNER, "unexpected pending reviewer identity")
    return eid

def verify_pending_evidence(evidence, run_id, execution_sha, created, issued):
    # Binding and revalidation of the captured API response, NOT a platform-signed
    # historical snapshot. The Owner must actually perform the read before granting.
    need(type(evidence) is dict and set(evidence) == {"run_id", "run_attempt", "execution_sha",
         "observed_at", "deployments"} and evidence["run_id"] == run_id and
         type(evidence["run_attempt"]) is int and evidence["run_attempt"] == 1 and
         evidence["execution_sha"] == execution_sha and type(evidence["observed_at"]) is int
         and created <= evidence["observed_at"] <= issued <= evidence["observed_at"] + 300,
         "pending evidence identity or chronology mismatch")
    return pending_environment(evidence["deployments"])

def verify_approval(rows, eid, grant_id, grant_hash):
    # GitHub approval history is run-scoped, but has no documented approval timestamp.
    # Bind its public comment to the exact prior Grant receipt ID and payload digest.
    # No raw Grant or nonce in the normal UI approval comment.
    need(type(rows) is list and len(rows) == 1 and type(rows[0]) is dict,
         "expected exactly one deployment approval")
    row = rows[0]
    environments, user = row.get("environments"), row.get("user")
    need(row.get("state") == "approved" and type(environments) is list and
         len(environments) == 1 and environment_id(environments[0]) == eid
         and type(user) is dict and type(user.get("id")) is int and user["id"] == OWNER_ID
         and user.get("login") == OWNER and
         row.get("comment") == f"CJ_P026_APPROVE_GRANT {grant_id} {grant_hash}",
         "deployment approval identity or Grant binding mismatch")

def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

def consume_once(record, root=Path("/run")):
    # R2E exclusive directory + exclusive file + durable commit. Keep failed/partial marker;
    # no cleanup/retry. The job-local marker is not cross-VM durable; Run ID + attempt fence remains.
    need(type(record["run_id"]) is str and re.fullmatch(r"[1-9][0-9]{0,18}", record["run_id"]) and
         record["attempt"] == 1, "invalid consume identity")
    st = root.lstat()
    need(stat.S_ISDIR(st.st_mode) and st.st_uid == os.geteuid() and not st.st_mode & 0o022,
         "unsafe consume root")
    path = root / ("cj-p026-consumed-" + record["run_id"])
    try:
        path.mkdir(mode=0o700, exist_ok=False)
        sync_dir(root)
        fd = os.open(path / "consumed.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as out:
            out.write(canonical(record))
            out.flush()
            os.fsync(out.fileno())
        sync_dir(path)
    except OSError:
        raise Hold("grant consumption failed or already consumed; UNKNOWN_NO_RETRY; preserve") from None

# The functions above are verbatim from the previously reviewed marker workflow
# (except their global policy constants are this distinct proposed scope).
# Only the binding delta below is new. No real GitHub calls are implemented here.
PINS = {"repository","workflow_path","workflow_ref","workflow_sha","workflow_file_sha256",
        "execution_ref","execution_sha","source_sha","image_manifest","image_config",
        "helper_manifest","helper_config","dependency_lock_sha256","plan_sha256","target",
        "stage","scope","environment","actor","triggering_actor"}

def runtime_pins(env, *, api, business_sha, image_manifest, image_config,
                 helper_manifest, helper_config, dependency_lock_sha256, plan_sha256, mutation_recipe_sha256=None):
    """Bind separately observed checkout/workflow and pre-reviewed immutable image identities.
    The trusted read-only API callback resolves workflow by workflow_sha, not execution_sha.
    Caller must independently verify checkout, dependency lock, platform manifest/config.
    Image pull or resource creation is not performed here.
    """
    need(env.get("GITHUB_REPOSITORY")==REPO and env.get("GITHUB_EVENT_NAME")=="workflow_dispatch"
         and env.get("GITHUB_ACTOR")==OWNER and env.get("GITHUB_TRIGGERING_ACTOR")==OWNER
         and env.get("GITHUB_REF")==REF and env.get("GITHUB_RUN_ATTEMPT")=="1"
         and env.get("GITHUB_WORKFLOW_REF")==f"{REPO}/{WORKFLOW_PATH}@{REF}", "runtime context")
    w,e=env.get("GITHUB_WORKFLOW_SHA"),env.get("GITHUB_SHA")
    need(all(gitsha(x) for x in (w,e,business_sha)), "source identity")
    row=api("/contents/"+WORKFLOW_PATH+"?ref="+w)
    need(row["type"]=="file" and row["path"]==WORKFLOW_PATH and row["encoding"]=="base64"
         and type(row["size"]) is int and 0<row["size"]<=262144 and type(row["content"]) is str
         and len(row["content"])<=400000,"workflow file response")
    workflow_bytes=base64.b64decode("".join(row["content"].split()),validate=True)
    need(len(workflow_bytes)==row["size"] and row["sha"]==hashlib.sha1(
         b"blob "+str(len(workflow_bytes)).encode("ascii")+b"\0"+workflow_bytes).hexdigest(),"workflow file blob")
    need(all(digest_id(x) for x in (image_manifest,image_config,helper_manifest,helper_config))
         and image_config==IMAGE_CONFIG and hex64(dependency_lock_sha256) and hex64(plan_sha256),
         "image or plan pin")
    result = {"repository":REPO,"workflow_path":WORKFLOW_PATH,"workflow_ref":env["GITHUB_WORKFLOW_REF"],
            "workflow_sha":w,"workflow_file_sha256":digest(workflow_bytes),"execution_ref":REF,
            "execution_sha":e,"source_sha":business_sha,"image_manifest":image_manifest,
            "image_config":image_config,"helper_manifest":helper_manifest,"helper_config":helper_config,
            "dependency_lock_sha256":dependency_lock_sha256,"plan_sha256":plan_sha256,
            "target":"DISPOSABLE_PRIVATE_DAEMON_DISTINCT_S_T_SYNTHETIC_ONLY",
            "stage":STAGE,"scope":SCOPE,"environment":ENVIRONMENT,"actor":OWNER,"triggering_actor":OWNER}
    if mutation_recipe_sha256 is not None:
        need(hex64(mutation_recipe_sha256),"mutation recipe pin")
        result["mutation_recipe_sha256"]=mutation_recipe_sha256
    return result

def exact_comment(api, comment_id, review_pr):
    need(type(comment_id) is int and 0<comment_id<2**63 and type(review_pr) is int and review_pr>0,
         "invalid review identity")
    row=api("/issues/comments/"+str(comment_id))
    need(row["id"]==comment_id and row["created_at"]==row["updated_at"]
         and row["issue_url"]==f"https://api.github.com/repos/{REPO}/issues/{review_pr}"
         and row["author_association"]=="OWNER" and row["user"]["id"]==OWNER_ID
         and row["user"]["login"]==OWNER and type(row["body"]) is str, "comment identity")
    return row,utc_epoch(row["created_at"])

def authorize(raw, env, *, observed_pins, review_pr, api, now, monotonic_ns):
    """Pure binding verifier against caller-supplied read-only evidence. No live entry.
    The API callback is trusted infrastructure, never an input controlled by the grant.
    """
    try:
        need(type(raw) is bytes and 0<len(raw)<=MAX_GRANT,"grant size")
        grant=json_object(raw)
        need(set(grant)=={"grant_id","payload"} and type(grant["payload"]) is dict,"grant envelope")
        p=grant["payload"]
        need(set(p)=={"pins","run_id","run_attempt","review_id","review_hash","review_time",
             "pending_run_url","pending_file_url","pending_attestation","pending_evidence","nonce","expires"},
             "grant fields")
        need(type(observed_pins) is dict and set(observed_pins) in (PINS,PINS|{"mutation_recipe_sha256"}),"observed pins")
        pins=runtime_pins(env,api=api,business_sha=observed_pins["source_sha"],image_manifest=observed_pins["image_manifest"],
             image_config=observed_pins["image_config"],helper_manifest=observed_pins["helper_manifest"],
             helper_config=observed_pins["helper_config"],dependency_lock_sha256=observed_pins["dependency_lock_sha256"],
             plan_sha256=observed_pins["plan_sha256"],mutation_recipe_sha256=observed_pins.get("mutation_recipe_sha256"))
        need(canonical(pins)==canonical(observed_pins),"observed workflow identity")
        need(type(pins) is dict and set(pins)==set(observed_pins) and pins["scope"]==SCOPE and pins["stage"]==STAGE
             and pins["repository"]==REPO and pins["workflow_path"]==WORKFLOW_PATH and pins["environment"]==ENVIRONMENT
             and pins["workflow_sha"]==env.get("GITHUB_WORKFLOW_SHA") and pins["execution_sha"]==env.get("GITHUB_SHA")
             and env.get("GITHUB_RUN_ATTEMPT")=="1" and canonical(p["pins"])==canonical(pins),"pin mismatch")
        rid=env.get("GITHUB_RUN_ID","")
        need(re.fullmatch(r"[1-9][0-9]{0,18}",rid) and p["run_id"]==rid
             and type(p["run_attempt"]) is int and p["run_attempt"]==1 and hex64(p["nonce"])
             and hex64(p["review_hash"]) and type(p["review_time"]) is int and type(p["expires"]) is int,
             "grant run, attempt, time or nonce")
        need(p["pending_run_url"]==f"https://github.com/{REPO}/actions/runs/{rid}/workflow"
             and p["pending_file_url"]==f"https://github.com/{REPO}/blob/{pins['workflow_sha']}/{WORKFLOW_PATH}"
             and p["pending_attestation"]=="OWNER_VERIFIED_WAITING_WORKFLOW_IDENTITY_PROTECTION_AND_ZERO_COST",
             "pending workflow identity")
        endpoint="/actions/runs/"+rid
        run=api(endpoint)
        verify_run(run,rid,pins["execution_sha"],("in_progress",))
        review,reviewed=exact_comment(api,p["review_id"],review_pr)
        first=("PASS_SCOPED CJ_P026_HOSTED_MYSQL INDEPENDENT_SESSION_CONFIRMED "
               "SAME_ACCOUNT_REVIEW_NO_DEVELOPMENT_ATTESTED "+canonical(pins).decode("ascii"))
        need(review["body"].splitlines()[0]==first and digest(review["body"].encode())==p["review_hash"]
             and reviewed==p["review_time"],"review identity")
        receipt,issued=exact_comment(api,grant["grant_id"],review_pr)
        gh=digest(canonical(p))
        created=utc_epoch(run["created_at"])
        need(grant["grant_id"]>p["review_id"] and reviewed<created<=issued
             and receipt["body"]=="AUTHORIZE_CJ_P026_HOSTED_MYSQL ONCE "+gh,"receipt binding")
        eid=verify_pending_evidence(p["pending_evidence"],rid,pins["execution_sha"],created,issued)
        verify_approval(api(endpoint+"/approvals"),eid,grant["grant_id"],gh)
        need(issued<=now and now+JOB_RESERVE<p["expires"]<=issued+1800,"grant activity window")
        result = {"run_id":rid,"attempt":1,"review_id":p["review_id"],"review_hash":p["review_hash"],
                "grant_id":grant["grant_id"],"grant_hash":gh,"nonce_hash":digest(p["nonce"].encode()),
                "issued":issued,"expires":p["expires"],"deadline_ns":monotonic_ns+int((p["expires"]-now)*1e9),
                "workflow_sha":pins["workflow_sha"],"execution_sha":pins["execution_sha"],
                "pins_hash":digest(canonical(pins)),"plan_sha256":pins["plan_sha256"],"stage":STAGE}
        if "mutation_recipe_sha256" in pins:
            result["mutation_recipe_sha256"]=pins["mutation_recipe_sha256"]
        return result
    except (KeyError,TypeError,ValueError,IndexError,AttributeError,OverflowError):
        raise Hold("malformed scope or evidence") from None

def activate_live(*args, **kwargs):
    raise Hold("OFFLINE CANDIDATE ONLY; no live controller, resource creation, grant issuance or runtime release")

def consume_verified(record,root,*,now,monotonic_ns):
    """Only after successful job-local exclusive commit return a consumed lease.
    Tests use private temporary root and fabricated records. No real grant is consumed here.
    """
    need(type(record) is dict and record.get("stage")==STAGE and record.get("attempt")==1
         and record.get("issued",0)<=now<record.get("expires",0)
         and monotonic_ns<record.get("deadline_ns",0)
         and all(hex64(record.get(k)) for k in ("grant_hash","pins_hash","plan_sha256")),
         "invalid or expired consumption")
    need("consumed" not in record,"already consumed record")
    consume_once(record,root)
    return {**record,"consumed":True,"deadline":record["deadline_ns"]/1e9}
