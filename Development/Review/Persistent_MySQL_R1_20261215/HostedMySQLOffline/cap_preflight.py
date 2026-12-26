"""P0-26 S3-A private identity comparison and fixed request material, OFFLINE ONLY.

No AWS client, credentials, shell execution or resource creation. Generated
request descriptions are for independent review, not a live authorization.
The private account pin and exact request-time T0 are external, not guessed.
"""
import argparse
import os
import stat
import re
from authorization import Hold, canonical, digest, hex64, json_object, need

SOURCE_IDENTITY = "cj-p026-s3cap-20261226-owner"
BUCKET = "cj-p026-s3cap-20261226-7d83b6a1"
REGION = "eu-west-2"
NAMES = dict(coordinator="cj-p026-s3cap-coordinator-20261226",
             supervisor="cj-p026-s3cap-supervisor-20261226",
             exit="cj-p026-s3cap-exit-20261226")
PATH = "/cj-p026-s3cap/"
INLINE = "P026S3CapabilityOnly"
FIXED_PARENT = "c027d8b47b834f7a9e5cae0ffe6bb058a9fdbf78"
MAX_RAW = 128 * 1024

def _raw(raw, pin):
    need(type(raw) is bytes and len(raw) <= MAX_RAW and hex64(pin)
         and digest(raw) == pin, "private original length/hash mismatch")
    try:
        return json_object(raw)
    except (UnicodeError, ValueError, TypeError, RecursionError):
        raise Hold("malformed private original") from None

def _account(account):
    need(type(account) is str and re.fullmatch(r"[0-9]{12}", account)
         is not None, "external account pin required")
    return account

def compare_management(*, account, role_raw, role_sha256, caller_raw,
                       caller_sha256, event_raw=None, event_sha256=None,
                       request_id=None):
    """Compare originals only, never authenticate caller or issue permission.

    Role projection matches the requested private CloudShell readback.
    Optional event is an exact same-request CloudTrail GetCallerIdentity
    management event, not an arbitrary event with a matching session name.
    An unreported SourceIdentity is NOT an independently verified absence.
    """
    account = _account(account)
    role = _raw(role_raw, role_sha256)
    caller = _raw(caller_raw, caller_sha256)
    expected_arn = f"arn:aws:iam::{account}:role/managed/AccountFullAccessRole"
    expected_sts = f"arn:aws:sts::{account}:assumed-role/AccountFullAccessRole/"
    need(set(role) == {"Arn", "RoleId", "Boundary"} and role["Arn"] == expected_arn,
         "management role/path mismatch or incomplete Boundary projection")
    need(type(role["RoleId"]) is str and re.fullmatch(r"AROA[A-Z0-9]{17}", role["RoleId"]),
         "invalid role ID")
    need(role["Boundary"] is None or type(role["Boundary"]) is dict,
         "boundary shape")
    need({"Account", "Arn", "UserId"} <= set(caller)
         and caller["Account"] == account and type(caller["Arn"]) is str
         and caller["Arn"].startswith(expected_sts) and type(caller["UserId"]) is str,
         "caller mismatch")
    session_name = caller["Arn"][len(expected_sts):]
    need(re.fullmatch(r"[A-Za-z0-9_+=,.@-]{2,64}", session_name)
         and caller["UserId"] == role["RoleId"] + ":" + session_name,
         "caller RoleId/session mismatch")
    source = "UNVERIFIED"
    if event_raw is not None:
        ev = _raw(event_raw, event_sha256)
        need(type(request_id) is str and bool(request_id)
             and ev.get("requestID") == request_id
             and ev.get("eventSource") == "sts.amazonaws.com"
             and ev.get("eventName") == "GetCallerIdentity"
             and not ev.get("errorCode"),
             "not the exact successful STS event")
        identity = ev.get("userIdentity")
        need(type(identity) is dict and identity.get("type") == "AssumedRole"
             and identity.get("accountId") == account
             and identity.get("arn") == caller["Arn"]
             and identity.get("principalId") == caller["UserId"], "STS event identity")
        ctx = identity.get("sessionContext")
        need(type(ctx) is dict and type(ctx.get("sessionIssuer")) is dict,
             "STS event session issuer missing")
        need(ctx["sessionIssuer"].get("arn") == expected_arn and
             ctx["sessionIssuer"].get("principalId") == role["RoleId"],
             "STS event wrong issuer")
        observed = ctx.get("sourceIdentity")
        need(observed is None or type(observed) is str, "source identity malformed")
        if observed is None:
            source = "NOT_REPORTED_NOT_PROOF_OF_ABSENCE"
        elif observed == SOURCE_IDENTITY:
            source = "PIN_MATCH_BYTES_ONLY"
        else:
            raise Hold("existing SourceIdentity differs; do not change or retry")
    else:
        need(event_sha256 is None and request_id is None, "incomplete event reference")
    # The input and independent digest must originate outside this candidate;
    # comparison is not proof of a trusted external acquisition.
    return {"schema": "CJ_P026_CAP_MANAGEMENT_COMPARISON_V1",
            "role_sha256": role_sha256, "caller_sha256": caller_sha256,
            "source_identity_status": source, "boundary_supplied": True,
            "runtime_authorization": "HOLD", "actual_identity_verified": False,
            "grant_consumed": False}

def request_material(*, account):
    """Read-only API descriptions; no command execution."""
    account = _account(account)
    roles = [f"arn:aws:iam::{account}:role{PATH}{n}" for n in NAMES.values()]
    administrator = f"arn:aws:iam::{account}:role/managed/AccountFullAccessRole"
    requests = [
        ("sts", "GetCallerIdentity", {}),
        ("iam", "GetRole", {"RoleName": "AccountFullAccessRole"}),
        ("iam", "ListAttachedRolePolicies", {"RoleName": "AccountFullAccessRole"}),
        ("iam", "ListRolePolicies", {"RoleName": "AccountFullAccessRole"}),
        ("freetier", "GetAccountPlanState", {}),
        ("s3", "HeadBucket", {"Bucket": BUCKET, "ExpectedBucketOwner": account}),
    ]
    # HeadBucket 400/403/404 may be ambiguous; no recreate/retry on conflict.
    requests.extend(("iam", "GetRole", {"RoleName": n}) for n in NAMES.values())
    for arn in roles:
        requests.append(("iam", "SimulatePrincipalPolicy", {
            "PolicySourceArn": administrator, "ResourceArns": [arn],
            "ActionNames": ["sts:AssumeRole", "sts:SetSourceIdentity"],
            "ContextEntries": [
                {"ContextKeyName": "aws:RequestedRegion",
                 "ContextKeyValues": [REGION], "ContextKeyType": "string"},
                {"ContextKeyName": "sts:SourceIdentity",
                 "ContextKeyValues": [SOURCE_IDENTITY], "ContextKeyType": "string"}]}))
    # Requires a separate bounded complete policy/approvals/source-identity readback.
    # Discover policy versions by actual returned IDs, never presume simulator success.
    return {"schema": "CJ_P026_CAP_PREFLIGHT_REQUESTS_V1",
            "requests": [{"service": service, "operation": operation, "params": params,
                          "region": "us-east-1" if service == "freetier" else REGION}
                         for service,operation,params in requests],
            "max_attempts": 1, "runtime_authorization": "HOLD"}

def duration_seconds(*, now_epoch, stage_deadline, exit_deadline, reserve_seconds=30):
    """Pure upper bound; require trusted clock and actual returned expiry later."""
    need(all(type(x) is int for x in (now_epoch, stage_deadline, exit_deadline, reserve_seconds))
         and now_epoch > 0 and reserve_seconds > 0 and stage_deadline <= exit_deadline,
         "invalid UTC inputs")
    remaining = min(3600, stage_deadline - now_epoch - reserve_seconds,
                    exit_deadline - now_epoch - reserve_seconds)
    need(remaining >= 900, "insufficient duration; no assume")
    return remaining

def assume_role_material(bundle, *, actor, now_epoch, source_expiry, source_identity_state):
    need(actor in NAMES and type(now_epoch) is int, "unapproved actor")
    from cap_policy import render_bundle
    need(render_bundle(**{k:bundle[k] for k in ("account","management_role_arn",
        "management_role_id","exercise_id","authority_epoch_sha256","t0_epoch")}) == bundle, "bundle drift")
    need(source_identity_state in ("ATTESTED_UNSET", "ATTESTED_SAME")
         and type(source_expiry) is int and source_expiry > now_epoch,
         "external source identity/expiry evidence absent")
    account = _account(bundle["account"])
    need(bundle["source_identity"] == SOURCE_IDENTITY and
         bundle["role_arns"][actor] == f"arn:aws:iam::{account}:role{PATH}{NAMES[actor]}",
         "role/source pin")
    expected_names = {"coordinator": "cj-p026-cap-coordinator",
                      "supervisor": "cj-p026-cap-supervisor", "exit": "cj-p026-cap-exit"}
    need(bundle["role_session_names"] == expected_names, "session name pin")
    if actor == "exit":
        need(bundle["retention_cutoff"] <= now_epoch < bundle["exit_cutoff"],
             "outside exit window")
        cutoff = bundle["exit_cutoff"]
        # Exact-version restrictive session policy depends on verified exit inventory.
        # Do not emit an unbound request for Exit.
        raise Hold("exit assumed-role request requires independently approved exact-version session policy")
    else:
        need(bundle["t0_epoch"] <= now_epoch < bundle["active_cutoff"], "outside activity window")
        cutoff = bundle["active_cutoff"]
    params = {"RoleArn": bundle["role_arns"][actor], "RoleSessionName": expected_names[actor],
              "DurationSeconds": duration_seconds(now_epoch=now_epoch,
                  stage_deadline=min(cutoff, source_expiry),
                  exit_deadline=bundle["exit_cutoff"], reserve_seconds=120)}
    if source_identity_state == "ATTESTED_UNSET":
        params["SourceIdentity"] = SOURCE_IDENTITY
    return {"runtime_authorization":"HOLD", "service":"sts","operation":"AssumeRole","params":params}

def setup_request_material(bundle):
    """Ordered desired S3/IAM operations, no driver. All writes HOLD."""
    from cap_policy import render_bundle
    exact = render_bundle(**{k: bundle[k] for k in ("account","management_role_arn",
                 "management_role_id","exercise_id","authority_epoch_sha256","t0_epoch")})
    need(exact == bundle, "policy bundle drift")
    account = _account(bundle["account"])
    need(bundle["bucket"] == BUCKET and bundle["region"] == REGION and
         bundle["role_arns"] == {a:f"arn:aws:iam::{account}:role{PATH}{n}" for a,n in NAMES.items()},
         "fixed resources mismatch")
    for field in ("role_policies", "trust_policies"):
        need(type(bundle[field]) is dict and set(bundle[field]) == set(NAMES),
             "policy set mismatch")
    b = {"Bucket": BUCKET, "ExpectedBucketOwner": account}
    calls = [
        ("s3", "CreateBucket", {"Bucket": BUCKET,
                               "CreateBucketConfiguration": {"LocationConstraint": REGION},
                               "ObjectLockEnabledForBucket": True,
                               "ObjectOwnership": "BucketOwnerEnforced"}),
        ("s3", "PutPublicAccessBlock", {**b, "PublicAccessBlockConfiguration": {
            "BlockPublicAcls": True, "IgnorePublicAcls": True,
            "BlockPublicPolicy": True, "RestrictPublicBuckets": True}}),
        ("s3", "PutBucketEncryption", {**b, "ServerSideEncryptionConfiguration": {
            "Rules": [{"ApplyServerSideEncryptionByDefault": {"SSEAlgorithm": "AES256"}}]}}),
    ]
    for a,n in NAMES.items():
        calls.extend([("iam","CreateRole", {"RoleName": n, "Path": PATH,
            "MaxSessionDuration": 3600,
            "AssumeRolePolicyDocument": canonical(bundle["trust_policies"][a]).decode()}),
            ("iam", "PutRolePolicy", {"RoleName": n, "PolicyName": INLINE,
              "PolicyDocument": canonical(bundle["role_policies"][a]).decode()})])
    calls.append(("s3", "PutBucketPolicy", {**b,
                  "Policy": canonical(bundle["bucket_policy"]).decode()}))
    # A future reviewed adapter must prove every change, role ID and private
    # identity, exact configuration, 15-minute propagation, and external
    # anchor before admitting the first object operation. No retry/fallback.
    return {"schema":"CJ_P026_S3CAP_SETUP_MATERIAL_V1","requests":calls,
            "next_checks":["actual created bucket ownership/region", "versioning enabled",
                "object lock enabled/no default retention", "bucket owner enforced",
                "block public access", "SSE-S3", "exact trust and role policy originals",
                "actual role ID", "fixed external anchor", "wait 900s after enable",
                "actual private source identity evidence", "new independent approval"],
            "max_attempts":1,"runtime_authorization":"HOLD"}

def prepare_offline_material(private_raw, expected_sha256):
    """Exact parameterized material rendering; input pin independently supplied.

    T0 field is a proposed timestamp until Owner approves and actual first
    resource request fixes it. No result is executable authorization.
    """
    from cap_policy import render_bundle
    row = _raw(private_raw, expected_sha256)
    fields = {"account", "management_role_arn", "management_role_id",
              "exercise_id", "authority_epoch_sha256", "t0_epoch"}
    need(set(row) == fields, "private input exact fields")
    bundle = render_bundle(**row)
    return {"schema": "CJ_P026_CAP_PRIVATE_MATERIAL_V1", "input_sha256": expected_sha256,
            "proposed_t0_not_actual": True, "policy_bundle": bundle,
            "policy_bundle_sha256": digest(canonical(bundle)),
            "readonly_plan": request_material(account=row["account"]),
            "setup_plan": setup_request_material(bundle),
            "actual_role_ids": "PENDING_PRIVATE_READBACK",
            "runtime_authorization": "HOLD", "grant_consumed": False}

def activate_live(*args, **kwargs):
    raise Hold("S3 capability preflight/setup is offline material; no AWS authorization")

def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline private material renderer, no AWS calls")
    parser.add_argument("--render-offline", action="store_true")
    parser.add_argument("--input")
    parser.add_argument("--sha256")
    parser.add_argument("--output")
    args = parser.parse_args(argv)
    if not args.render_offline or not all((args.input, args.sha256, args.output)):
        print("HOLD: offline material only; no AWS requests dispatched.")
        return 1
    try:
        fd = os.open(args.input, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as src:
            need(stat.S_ISREG(os.fstat(src.fileno()).st_mode), "private input not regular file")
            raw = src.read(MAX_RAW + 1)
        material = canonical(prepare_offline_material(raw,args.sha256)) + b"\n"
        out = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(out, "wb") as dst:
            dst.write(material)
            dst.flush()
            os.fsync(dst.fileno())
        print("OFFLINE_MATERIAL_SHA256=" + digest(material) + " RUNTIME_AUTHORIZATION=HOLD")
        return 0
    except (Hold, OSError, ValueError, TypeError, KeyError):
        print("HOLD: offline material not confirmed; no AWS requests dispatched.")
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
