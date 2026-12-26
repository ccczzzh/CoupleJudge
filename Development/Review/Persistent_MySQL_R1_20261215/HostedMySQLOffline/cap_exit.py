"""Inert, review-only exit request material for the dedicated S3-A capability witness.

Raw receipts are retained by an external trusted recorder, never fabricated here.
A caller's matching digest is not an authenticated Owner decision or AWS response.
No API client, network, credential access, command executor, or live activation.
"""
import base64
import hashlib
import json
import re
from authorization import canonical, digest as sha
from datetime import datetime, timezone


class Hold(ValueError):
    pass


def need(ok, reason):
    if not ok:
        raise Hold(reason)


def original(raw, expected):
    need(type(raw) is bytes and re.fullmatch(r"[0-9a-f]{64}", expected or "") is not None
         and sha(raw) == expected, "original digest mismatch")
    def unique(items):
        out = {}
        for k, v in items:
            need(k not in out, "duplicate field")
            out[k] = v
        return out
    try:
        value = json.loads(raw, object_pairs_hook=unique,
                           parse_constant=lambda _: (_ for _ in ()).throw(Hold("invalid JSON")))
    except (ValueError, UnicodeError, TypeError) as exc:
        raise Hold("invalid JSON original") from exc
    need(canonical(value) == raw, "noncanonical envelope")
    return value


def exact(obj, keys):
    need(type(obj) is dict and set(obj) == set(keys), "unexpected/missing fields")


def integer(x):
    return type(x) is int


def epoch(x):
    if integer(x):
        return x
    need(type(x) is str and x.endswith("Z"), "UTC required")
    try:
        d = datetime.fromisoformat(x[:-1] + "+00:00")
        need(d.microsecond == 0, "whole-second timestamp required")
        return int(d.timestamp())
    except (ValueError, OverflowError) as exc:
        raise Hold("invalid UTC timestamp") from exc


def iso(x):
    return datetime.fromtimestamp(x, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


ROLES = ("coordinator", "supervisor", "exit")
SCHEMA = "CJ_P026_S3_CAPABILITY_EXIT_V1"
RESERVE = {"s3": 60, "iam_sts": 50}


def request(actor, service, action, **params):
    return {"actor": actor, "service": service, "action": action, "params": params,
            "total_max_attempts": 1}


def exit_session_policy(bundle, versions):
    """Restrict the Exit session itself to observed exact version IDs/keys.

    STS inline session policy size is limited to 2048 characters. If exact
    binding cannot fit, HOLD rather than loosen restrictions or renew sessions.
    """
    from cap_policy import render_bundle
    need(render_bundle(**{k:bundle[k] for k in ("account","management_role_arn",
          "management_role_id","exercise_id","authority_epoch_sha256","t0_epoch")}) == bundle,
         "policy bundle drift")
    b = "arn:aws:s3:::" + bundle["bucket"]
    keys = {v for slot in bundle["slots"].values() for v in slot.values()}
    groups = {}
    for v in versions:
        need(v["key"] in keys and type(v["version_id"]) is str and v["version_id"]
             and v["version_id"] != "null", "unapproved version")
        groups.setdefault(v["key"], []).append(v["version_id"])
    # Compact the session's read scope under the *existing* role's exact
    # action/key allowlist and explicit Deny: session policy only intersects;
    # it cannot grant anything absent from the role. Bucket policy has denies
    # only. The broader session read patterns save the STS plaintext limit,
    # not a widening of effective access. DeleteObjectVersion is deliberately
    # absent from this combined statement.
    stmts = [{"Effect": "Allow", "Action": ["s3:Get*", "s3:List*", "s3:DeleteBucket"],
              "Resource": [b, b + "/*"]}]
    # GetObjectRetention/GetObjectLegalHold may lack a supported VersionId
    # condition key; request material separately pins VersionId.
    for k, ids in sorted(groups.items()):
        need(len(ids) == len(set(ids)), "duplicate exact version")
        stmts.append({"Effect": "Allow", "Action": "s3:DeleteObjectVersion", "Resource": b + "/" + k,
                      "Condition": {"StringEquals": {"s3:VersionId": sorted(ids)}}})
    policy = canonical({"Version": "2012-10-17", "Statement": stmts}).decode("ascii")
    need(len(policy) <= 2048, "exact STS session policy does not fit; HOLD")
    return policy


def exit_session_request(bundle, now, stage_deadline, source_expiry, reserve=120,
                         source_identity_state=None, approved_versions=None):
    """Returns only an STS request *description*, never obtains a session."""
    start, end = bundle["retention_cutoff"], bundle["exit_cutoff"]
    need(start <= now < end and now < stage_deadline <= end
         and integer(reserve) and reserve >= 120, "exit timing")
    need(source_identity_state in ("ATTESTED_UNSET", "ATTESTED_SAME"), "source identity unknown")
    duration = min(3600, stage_deadline - now - reserve, source_expiry - now - reserve)
    need(integer(duration) and duration >= 900, "insufficient STS duration")
    need(type(approved_versions) is list, "exact approved VersionIds required")
    params = {"Policy": exit_session_policy(bundle, approved_versions),
              "RoleArn": bundle["role_arns"]["exit"],
              "RoleSessionName": bundle["role_session_names"]["exit"], "DurationSeconds": duration}
    if source_identity_state == "ATTESTED_UNSET":
        params["SourceIdentity"] = bundle["source_identity"]
    return {"runtime_authorization": "HOLD", "request": request("management", "sts", "AssumeRole", **params)}


def _manifest(bundle, a, now):
    exact(a, ("schema", "bundle_sha256", "owner_exit_decision_sha256", "role_ids",
              "policy_names", "versions", "exit_session", "management_session",
              "exit_usage_before", "activation_usage"))
    need(a["schema"] == SCHEMA and a["bundle_sha256"] == sha(canonical(bundle)), "wrong bundle")
    need(re.fullmatch(r"[0-9a-f]{64}", a["owner_exit_decision_sha256"] or ""), "approval original missing")
    need(bundle["region"] == "eu-west-2" and re.fullmatch(r"[0-9]{12}", bundle["account"])
         and bundle["bucket"] == "cj-p026-s3cap-20261226-7d83b6a1", "unexpected scope")
    t0, r, end = bundle["t0_epoch"], bundle["retention_cutoff"], bundle["exit_cutoff"]
    need(integer(t0) and bundle["active_cutoff"] == t0 + 36*3600 and r == t0+40*3600
         and end == t0+48*3600 and integer(now) and r <= now < end, "exit window mismatch")
    exact(bundle["role_arns"], ROLES)
    exact(a["role_ids"], ROLES)
    exact(a["policy_names"], ROLES)
    need(len(set(a["role_ids"].values())) == 3, "duplicate RoleId")
    for rname in ROLES:
        need(bundle["role_arns"][rname] == f'arn:aws:iam::{bundle["account"]}:role/cj-p026-s3cap/cj-p026-s3cap-{rname}-20261226'
             and re.fullmatch(r"[A-Z0-9]{12,32}", a["role_ids"][rname] or "")
             and a["policy_names"][rname] == "P026S3CapabilityOnly", "role identity")
    exact(bundle["slots"], ("A", "B", "C", "P"))
    for s in bundle["slots"].values():
        exact(s, ("reservation", "consumption"))
    keys = {v for s in bundle["slots"].values() for v in s.values()}
    need(len(keys) == 8 and all(re.fullmatch(r"capability/[^/]+/(reservation|consumption)/[0-9a-f]{64}", k) for k in keys),
         "fixed eight keys missing")
    expect = {}
    need(type(a["versions"]) is list and len(a["versions"]) <= 21, "version inventory bound")
    for v in a["versions"]:
        exact(v, ("key", "version_id", "kind", "retention_epoch"))
        key = (v["key"], v["version_id"])
        need(v["key"] in keys and type(v["version_id"]) is str and 0 < len(v["version_id"]) <= 1024
             and v["version_id"] != "null" and v["kind"] in ("version", "marker") and key not in expect,
             "unexpected version identity")
        need(v["kind"] != "marker" or v["key"] == bundle["slots"]["P"]["reservation"], "unexpected marker")
        if v["kind"] == "version":
            need(integer(v["retention_epoch"]) and (v["retention_epoch"] == r or
                 (v["key"] in bundle["slots"]["P"].values() and t0 <= v["retention_epoch"] < r)),
                 "retention must match approved fixed date or earlier P anomaly")
        else:
            need(v["retention_epoch"] is None, "marker has no retention")
        expect[key] = v["kind"]
    need(list(expect.values()).count("version") <= 20 and list(expect.values()).count("marker") <= 1,
         "version or marker limit")
    need(list(expect) == sorted(expect), "approval order must be deterministic")
    session_policy_sha = sha(exit_session_policy(bundle, a["versions"]).encode("ascii"))
    for label in ("activation_usage", "exit_usage_before"):
        exact(a[label], ("s3", "iam_sts"))
        need(all(integer(x) and x >= 0 for x in a[label].values()), "request usage")
    need(a["activation_usage"]["s3"] <= 140 and a["activation_usage"]["iam_sts"] <= 50, "activation reserve exceeded")
    worst_s3 = 7 + 4 + 4 + 2 * list(expect.values()).count("version") + len(expect) + 2
    need(a["exit_usage_before"]["s3"] + worst_s3 <= RESERVE["s3"]
         and 1 <= a["exit_usage_before"]["iam_sts"] <= RESERVE["iam_sts"] - 33,
         "insufficient full-exit request reserve")
    for label, actor in (("exit_session", "exit"), ("management_session", "management")):
        s = a[label]
        exact(s, ("arn", "user_id", "issued_at", "expiration", "identity_original_sha256", "session_policy_sha256"))
        need(re.fullmatch(r"[0-9a-f]{64}", s["identity_original_sha256"] or "")
             and integer(s["issued_at"]) and integer(s["expiration"]) and s["issued_at"] <= now
             and s["issued_at"] < s["expiration"],
             "unverified/expired session")
        if actor == "exit":
            name = bundle["role_arns"]["exit"].rsplit("/", 1)[1]
            session = bundle["role_session_names"]["exit"]
            need(s["session_policy_sha256"] == session_policy_sha
                 and s["arn"] == f'arn:aws:sts::{bundle["account"]}:assumed-role/{name}/{session}'
                 and s["user_id"] == a["role_ids"]["exit"] + ":" + session
                 and bundle["retention_cutoff"] <= s["issued_at"]
                 and s["expiration"] - s["issued_at"] <= 3600 and s["expiration"] <= end,
                 "exit role session drift")
        else:
            need(s["arn"].startswith(f'arn:aws:sts::{bundle["account"]}:assumed-role/AccountFullAccessRole/')
                 and s["user_id"].startswith(bundle["management_role_id"] + ":")
                 and (s["session_policy_sha256"] == "ATTESTED_NONE" or
                      re.fullmatch(r"[0-9a-f]{64}", s["session_policy_sha256"] or ""))
                 and s["expiration"] <= end, "management identity drift")
    return expect


def next_material(bundle, approved_raw, approved_sha256, receipts_raw, receipts_sha256, now):
    """Replay immutable originals, expose only the next review request (or complete HOLD).

    The external recorder pins the *entire* canonical receipt prefix and actual
    HTTP-attempt counters. Each normalized response JSON original is bound to
    its parsed body. Recording original AWS wire bytes and authenticating the
    provider/normalization still require a separate trusted adapter. Unknown/missing/failed receipts must remain on that
    recording; replacing them with a shorter prefix is not authorized.
    """
    a = original(approved_raw, approved_sha256)
    expected = _manifest(bundle, a, now)
    records = original(receipts_raw, receipts_sha256)
    need(type(records) is list, "receipt list")
    account, bucket = bundle["account"], bundle["bucket"]
    counts = dict(a["exit_usage_before"])
    i = 0
    last_at = bundle["retention_cutoff"]
    next_req = None

    class Pending(Exception):
        pass

    def call(actor, service, action, statuses=(200,), **params):
        nonlocal i, last_at, next_req
        r = request(actor, service, action, **params)
        category = "s3" if service == "s3" else "iam_sts"
        counts[category] += 1
        need(counts[category] <= RESERVE[category], "exit request reserve exceeded")
        session = a[actor + "_session"]
        if i == len(records):
            need(now < min(session["expiration"], bundle["exit_cutoff"]) - 120, "no request time reserve")
            next_req = r
            raise Pending()
        receipt = records[i]
        i += 1
        exact(receipt, ("request", "at", "status", "request_id", "body", "body_original_b64", "body_original_sha256",
                        "actor_arn", "attempts"))
        need(receipt["request"] == r and receipt["actor_arn"] == session["arn"]
             and integer(receipt["attempts"]) and receipt["attempts"] == 1
             and integer(receipt["at"]) and max(last_at, session["issued_at"]) <= receipt["at"] <= now
             and receipt["at"] < min(session["expiration"], bundle["exit_cutoff"])
             and integer(receipt["status"]) and receipt["status"] in statuses
             and type(receipt["request_id"]) is str and receipt["request_id"]
             and type(receipt["body"]) is dict, "unknown/mismatched receipt; NO_RETRY")
        try:
            source = base64.b64decode(receipt["body_original_b64"], validate=True)
            need(base64.b64encode(source).decode("ascii") == receipt["body_original_b64"]
                 and original(source, receipt["body_original_sha256"]) == receipt["body"],
                 "response byte/parsed body mismatch")
        except (ValueError, TypeError) as exc:
            raise Hold("invalid normalized response original") from exc
        last_at = receipt["at"]
        return receipt["body"]

    def s3(action, **params):
        return call("exit", "s3", action, Bucket=bucket, ExpectedBucketOwner=account, **params)

    def caller(actor):
        body = call(actor, "sts", "GetCallerIdentity")
        s = a[actor + "_session"]
        need(body.get("Arn") == s["arn"] and body.get("Account") == account
             and body.get("UserId") == s["user_id"], "caller identity drift")

    def history():
        seen = {}
        tokens = set()
        params = {}
        for _ in range(2):
            body = s3("ListObjectVersions", MaxKeys=1000, **params)
            need(body.get("Name") == bucket and body.get("KeyMarker", "") == params.get("KeyMarker", "")
                 and body.get("VersionIdMarker", "") == params.get("VersionIdMarker", "")
                 and not body.get("CommonPrefixes") and type(body.get("IsTruncated")) is bool, "list scope/marker drift")
            for group, kind in (("Versions", "version"), ("DeleteMarkers", "marker")):
                items = body.get(group, [])
                need(type(items) is list, "invalid history")
                for v in items:
                    key = (v.get("Key"), v.get("VersionId"))
                    need(key in expected and expected[key] == kind and key not in seen, "unapproved or duplicate history")
                    seen[key] = kind
            if not body["IsTruncated"]:
                need(not body.get("NextKeyMarker") and not body.get("NextVersionIdMarker"), "ambiguous final page")
                return seen
            token = (body.get("NextKeyMarker"), body.get("NextVersionIdMarker"))
            need(all(type(x) is str and x for x in token) and token not in tokens, "invalid list continuation")
            tokens.add(token)
            params = dict(KeyMarker=token[0], VersionIdMarker=token[1])
        raise Hold("incomplete pagination")

    def role_name(r):
        return bundle["role_arns"][r].rsplit("/", 1)[1]

    def role_read(r):
        b = call("management", "iam", "GetRole", RoleName=role_name(r)).get("Role", {})
        need(b.get("Arn") == bundle["role_arns"][r] and b.get("RoleId") == a["role_ids"][r]
             and b.get("Path") == "/cj-p026-s3cap/" and not b.get("PermissionsBoundary")
             and b.get("MaxSessionDuration") == 3600
             and b.get("AssumeRolePolicyDocument") == bundle["trust_policies"][r], "role drift")
    def list_role(action, field, r):
        b = call("management", "iam", action, RoleName=role_name(r))
        need(b.get("IsTruncated") is False and type(b.get(field)) is list, "incomplete role readback")
        return b[field]

    try:
        caller("exit")
        need(s3("GetBucketLocation").get("LocationConstraint") == bundle["region"], "wrong bucket region")
        need(s3("GetBucketVersioning").get("Status") == "Enabled", "versioning drift")
        lock = s3("GetObjectLockConfiguration").get("ObjectLockConfiguration", {})
        need(lock.get("ObjectLockEnabled") == "Enabled" and not lock.get("Rule"), "bucket lock drift")
        p = s3("GetBucketPolicy").get("Policy")
        try:
            need(type(p) is str and json.loads(p) == bundle["bucket_policy"], "bucket policy drift")
        except (ValueError, TypeError) as exc:
            raise Hold("invalid bucket policy") from exc
        need(s3("GetBucketOwnershipControls").get("OwnershipControls", {}).get("Rules") ==
             [{"ObjectOwnership": "BucketOwnerEnforced"}], "bucket ownership drift")
        need(s3("GetPublicAccessBlock").get("PublicAccessBlockConfiguration") ==
             {k: True for k in ("BlockPublicAcls", "IgnorePublicAcls", "BlockPublicPolicy", "RestrictPublicBuckets")},
             "public access block drift")
        mp = s3("ListMultipartUploads", MaxUploads=1000)
        need(mp.get("Bucket") == bucket and mp.get("IsTruncated") is False and not mp.get("Uploads")
             and not mp.get("CommonPrefixes"), "unexpected multipart uploads")
        start_history = history()
        need(start_history == expected, "approval does not match complete history")
        for v in a["versions"]:
            key, vid, kind = v["key"], v["version_id"], v["kind"]
            if kind == "version":
                h = s3("HeadObject", Key=key, VersionId=vid)
                need(h.get("VersionId") == vid and h.get("ObjectLockMode") == "COMPLIANCE"
                     and epoch(h.get("ObjectLockRetainUntilDate")) == v["retention_epoch"]
                     and h.get("ObjectLockLegalHoldStatus") in ("OFF", None)
                     and integer(h.get("ContentLength")) and 0 <= h["ContentLength"] <= 4096,
                     "unknown or unexpired lock/legal hold")
                if h.get("ObjectLockLegalHoldStatus") is None:
                    # HeadObject can omit this field. An explicit read, not
                    # retry of a failed write, must prove OFF; missing/error HOLD.
                    lh = s3("GetObjectLegalHold", Key=key, VersionId=vid)
                    need(lh.get("LegalHold") == {"Status":"OFF"}, "legal hold not proved OFF")
        for (key, vid), kind in expected.items():
            b = s3("DeleteObject", Key=key, VersionId=vid, statuses=(204,))
            need(b.get("VersionId") == vid and bool(b.get("DeleteMarker", False)) == (kind == "marker"),
                 "delete acknowledgment mismatch")
        need(not history(), "bucket history not empty")
        s3("DeleteBucket", statuses=(204,))
        # A 404 alone is not considered proof. Require direct DeleteBucket ACK too.
        s3("HeadBucket", statuses=(404,))
        caller("management")
        m = call("management", "iam", "GetRole", RoleName="AccountFullAccessRole").get("Role", {})
        need(m.get("Arn") == bundle["management_role_arn"] and m.get("RoleId") == bundle["management_role_id"],
             "management role identity drift")
        # Management direct account listing provides independent owner-scope readback.
        params = {"MaxBuckets": 1000}
        seen_tokens = set()
        for _ in range(4):
            b = call("management", "s3", "ListBuckets", **params)
            need(b.get("Owner", {}).get("ID") and type(b.get("Buckets")) is list
                 and all(x.get("Name") != bucket for x in b["Buckets"]), "bucket may remain")
            token = b.get("ContinuationToken")
            if not token:
                break
            need(type(token) is str and token not in seen_tokens, "incomplete bucket inventory")
            seen_tokens.add(token)
            params = {"MaxBuckets": 1000, "ContinuationToken": token}
        else:
            raise Hold("incomplete bucket inventory")
        for r in ROLES:
            role_read(r)
            need(list_role("ListRolePolicies", "PolicyNames", r) == [a["policy_names"][r]]
                 and not list_role("ListAttachedRolePolicies", "AttachedPolicies", r)
                 and not list_role("ListInstanceProfilesForRole", "InstanceProfiles", r), "unexpected role dependency")
            policy = call("management", "iam", "GetRolePolicy", RoleName=role_name(r), PolicyName=a["policy_names"][r])
            need(policy.get("RoleName") == role_name(r) and policy.get("PolicyName") == a["policy_names"][r]
                 and policy.get("PolicyDocument") == bundle["role_policies"][r], "inline policy drift")
            call("management", "iam", "DeleteRolePolicy", RoleName=role_name(r), PolicyName=a["policy_names"][r])
            need(not list_role("ListRolePolicies", "PolicyNames", r), "inline policy remains")
            role_read(r)
            call("management", "iam", "DeleteRole", RoleName=role_name(r))
            b = call("management", "iam", "GetRole", RoleName=role_name(r), statuses=(404,))
            need(b.get("Code") == "NoSuchEntity", "role absence not proven")
        need(i == len(records), "unexpected supplemental receipt")
    except Pending:
        pass
    return {"runtime_authorization": "HOLD", "execution": "NOT_AUTHORIZED",
            "review_status": "OFFLINE_PREFIX_ONLY" if next_req else "OFFLINE_EXIT_READBACK_MATCH_ONLY",
            "next_request": next_req, "counts_including_next": counts,
            "approved_sha256": approved_sha256, "receipts_sha256": receipts_sha256}


def activate_live(*args, **kwargs):
    raise Hold("HOLD: exit material only; no live entry")
