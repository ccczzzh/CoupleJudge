"""Inert, review-only exit request material for the dedicated S3-A capability witness.

Raw receipts are retained by an external trusted recorder, never fabricated here.
A caller's matching digest is not an authenticated Owner decision or AWS response.
No API client, network, credential access, command executor, or live activation.
"""
import base64
import hashlib
import json
import re
from authorization import canonical, digest as sha, Hold as AuthorizationHold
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


VERSION_ID_UTF8_MAX = 1024
STS_POLICY_MAX = 2048
MAX_VERSIONS = 20
MAX_MARKERS = 1
EXIT_SESSION_MAX = 3600
EXIT_SESSION_MIN = 900
ISSUANCE_RESERVE = 120


def _bundle_exact(bundle):
    from cap_policy import render_bundle
    need(render_bundle(**{k:bundle[k] for k in ("account","management_role_arn",
          "management_role_id","exercise_id","authority_epoch_sha256","t0_epoch")}) == bundle,
         "policy bundle drift")


def valid_version_id(value):
    """AWS S3 IDs are opaque UTF-8; the contract bounds bytes, not code points."""
    if type(value) is not str or not value or value == "null":
        return False
    try:
        return len(value.encode("utf-8", errors="strict")) <= VERSION_ID_UTF8_MAX
    except UnicodeError:
        return False


def _policy_text(bundle, versions):
    b = "arn:aws:s3:::" + bundle["bucket"]
    keys = {v for slot in bundle["slots"].values() for v in slot.values()}
    groups = {}
    for v in versions:
        need(v["key"] in keys and valid_version_id(v["version_id"]) and "${" not in v["version_id"],
             "unapproved version or IAM policy variable syntax")
        groups.setdefault(v["key"], []).append(v["version_id"])
    stmts = [{"Effect": "Allow", "Action": ["s3:Get*", "s3:List*", "s3:DeleteBucket"],
              "Resource": [b, b + "/*"]}]
    for k, ids in sorted(groups.items()):
        need(len(ids) == len(set(ids)), "duplicate exact version")
        stmts.append({"Effect": "Allow", "Action": "s3:DeleteObjectVersion", "Resource": b + "/" + k,
                      "Condition": {"StringEquals": {"s3:VersionId": sorted(ids)}}})
    return canonical({"Version": "2012-10-17", "Statement": stmts}).decode("ascii")


def assess_exit_feasibility(bundle):
    """Pre-write assessment of the full *fixed* #208/209/210 outcome space.

    No shorter provider alphabet is established. The Unicode example is
    hypothetical serialization stress, not an observed/guaranteed S3 ID.
    Even if all real IDs fit, the independently impossible request budget
    prevents an approved full exit. No activation, session, or write material.
    """
    _bundle_exact(bundle)
    longest_key = max((v for pair in bundle["slots"].values() for v in pair.values()), key=len)
    ascii_one = len(_policy_text(bundle, [{"key":longest_key,"version_id":"x"*1024}]))
    unicode_example = "Ā" * 512  # 1024 UTF-8 bytes, ASCII JSON escapes become 3072 characters.
    unicode_one = len(_policy_text(bundle, [{"key":longest_key,"version_id":unicode_example}]))
    one_overhead = len(_policy_text(bundle, [{"key":longest_key,"version_id":"x"}])) - 1
    conservative_one = one_overhead + VERSION_ID_UTF8_MAX*6
    # Existing mandatory reads: 7 config/guard + 2 pages each pre/post history
    # + 4 account list pages + 2 reads per ordinary version in worst case
    # (HEAD missing legal-hold header) + one delete per version/marker +
    # bucket delete ACK and HeadBucket. No scope/budget changes or retries.
    s3_base = 7 + 4 + 4 + 2
    version_reads = 2*MAX_VERSIONS
    version_deletes = MAX_VERSIONS + MAX_MARKERS
    s3_total = s3_base + version_reads + version_deletes
    # One separate session per VersionId is the most fine-grained partition;
    # it may fail to fit even a single opaque ID. Each needs at least one
    # AssumeRole and one GetCallerIdentity; management GetCallerIdentity,
    # GetRole and 10 calls per dedicated role remain. Excludes source-proof
    # acquisition, already consumed budget and all other real extra requests.
    partitions = MAX_VERSIONS + MAX_MARKERS
    iam_management = 2 + 3*10
    iam_single = iam_management + 2
    iam_partitioned = iam_management + 2*partitions
    return {
        "status":"HOLD", "prewrite_feasible":False, "runtime_authorization":"HOLD",
        "schema":"CJ_P026_S3_EXIT_FEASIBILITY_V1", "bundle_sha256":sha(canonical(bundle)),
        "fixed_max":{"ordinary_versions":MAX_VERSIONS,"markers":MAX_MARKERS,
                     "s3_exit_requests":RESERVE["s3"],"iam_sts_exit_requests":RESERVE["iam_sts"]},
        "version_policy":{"max_utf8_bytes":VERSION_ID_UTF8_MAX,"sts_max_plaintext_chars":STS_POLICY_MAX,
           "ascii_stress_full_single_chars":ascii_one,
           "hypothetical_unicode_stress_utf8_bytes":len(unicode_example.encode("utf-8")),
           "hypothetical_unicode_stress_full_single_chars":unicode_one,
           "conservative_single_serialized_upper_chars":conservative_one,
           "single_version_partition_guaranteed":False,"provider_alphabet_verified":False,
           "policy_variable_literal_semantics_guaranteed":False,
           "packed_policy_size_guaranteed":False,
           "basis":"opaque UTF-8 VersionId; 6-char/octet conservative ASCII JSON expansion, hypothetical only"},
        "s3_worst":{"config_reads":7,"pre_post_list_pages":4,"account_list_pages":4,
           "version_read_requests":version_reads,"exact_version_deletes":version_deletes,
           "bucket_delete_and_head":2,"total":s3_total,"reserve":RESERVE["s3"],"over_by":s3_total-RESERVE["s3"],
           "preused_exit_requests_included":False},
        "per_version_split":{"candidate_partitions":partitions,"management_iam_sts":iam_management,
           "single_session_iam_sts_floor":iam_single,"per_version_partition_iam_sts_floor":iam_partitioned,
           "reserve":RESERVE["iam_sts"],"over_by_at_partition_ceiling":iam_partitioned-RESERVE["iam_sts"],
           "source_evidence_requests_included":False,"allowed_by_original_contract":False,
           "no_retry":True,"session_min_seconds":EXIT_SESSION_MIN,"session_max_seconds":EXIT_SESSION_MAX,
           "issuance_reserve_seconds_each":ISSUANCE_RESERVE,
           "aggregate_issuance_reserve_seconds":partitions*ISSUANCE_RESERVE,
           "exit_window_seconds":bundle["exit_cutoff"]-bundle["retention_cutoff"],
           "session_lifetimes_not_elapsed_wallclock":True,"time_feasibility_guaranteed":False},
        "blockers":["EXIT_S3_REQUEST_BUDGET_EXCEEDED_78_GT_60",
                    "OPAQUE_VERSION_ID_EXACT_STS_POLICY_FIT_NOT_GUARANTEED",
                    "PER_VERSION_SPLIT_IAM_STS_FLOOR_EXCEEDS_RESERVE_AT_CEILING",
                    "PACKED_POLICY_AND_SESSION_TIME_BOUNDS_UNESTABLISHED"],
        "authority":"no actual provider calls or identity proof; no new resource, lock, role, budget or permission",
    }


def require_prewrite_exit_feasible(bundle):
    report = assess_exit_feasibility(bundle)
    need(report["prewrite_feasible"] is True, "HOLD BEFORE ANY WRITE: original full exit feasibility not established")
    return report


def exit_session_policy(bundle, versions):
    """Restrict the Exit session itself to observed exact version IDs/keys.

    STS inline session policy size is limited to 2048 characters. If exact
    binding cannot fit, HOLD rather than loosen restrictions or renew sessions.
    """
    _bundle_exact(bundle)
    need(type(versions) is list and len(versions) <= MAX_VERSIONS+MAX_MARKERS, "version set bound")
    policy = _policy_text(bundle, versions)
    need(len(policy) <= STS_POLICY_MAX, "exact STS session policy does not fit; HOLD")
    return policy


def _source_original(bundle, now, evidence_raw, evidence_sha256):
    """Reuse one bounded management source verifier; convert its HOLD type."""
    from cap_preflight import verify_source_evidence
    try:
        src = verify_source_evidence(bundle, now_epoch=now,
                 evidence_raw=evidence_raw, evidence_sha256=evidence_sha256)
    except (AuthorizationHold, ValueError, TypeError, KeyError) as exc:
        raise Hold("management source original not verified") from exc
    need(src.get("source_evidence_sha256") == evidence_sha256
         and src.get("runtime_authorization") == "HOLD"
         and src.get("source_identity_status") in ("ATTESTED_UNSET_BYTES_ONLY","ATTESTED_SAME_BYTES_ONLY")
         and integer(src.get("source_issued_at")) and integer(src.get("source_expiry"))
         and src["source_issued_at"] <= now < src["source_expiry"]
         and type(src.get("management_arn")) is str and type(src.get("management_user_id")) is str,
         "management source evidence incomplete")
    return src


def _exit_session_candidate(bundle, *, now, stage_deadline, source_evidence_raw,
                            source_evidence_sha256, reserve=ISSUANCE_RESERVE, approved_versions):
    """Private comparison of request bytes; this is not an issuance entry."""
    src = _source_original(bundle, now, source_evidence_raw, source_evidence_sha256)
    start, end = bundle["retention_cutoff"], bundle["exit_cutoff"]
    need(start <= now < end and now < stage_deadline <= end
         and integer(reserve) and reserve >= ISSUANCE_RESERVE, "exit timing")
    duration = min(EXIT_SESSION_MAX, stage_deadline - now - reserve, src["source_expiry"] - now - reserve)
    need(integer(duration) and duration >= EXIT_SESSION_MIN, "insufficient STS duration")
    need(type(approved_versions) is list, "exact approved VersionIds required")
    params = {"Policy": exit_session_policy(bundle, approved_versions),
              "RoleArn": bundle["role_arns"]["exit"],
              "RoleSessionName": bundle["role_session_names"]["exit"], "DurationSeconds": duration}
    if src["source_identity_status"] == "ATTESTED_UNSET_BYTES_ONLY":
        params["SourceIdentity"] = bundle["source_identity"]
    return request("management", "sts", "AssumeRole", **params)


def _management_chain_original(bundle, now, source_evidence_raw, source_evidence_sha256,
                               authorization_evidence_raw, authorization_evidence_sha256):
    from cap_preflight import compare_authorization_chain
    try:
        check=compare_authorization_chain(bundle,now_epoch=now,
             source_evidence_raw=source_evidence_raw,source_evidence_sha256=source_evidence_sha256,
             evidence_raw=authorization_evidence_raw,evidence_sha256=authorization_evidence_sha256)
    except (AuthorizationHold,ValueError,TypeError,KeyError) as exc:
        raise Hold("management authorization chain originals missing/mismatched") from exc
    need(check.get("source_evidence_sha256")==source_evidence_sha256
         and check.get("authorization_evidence_sha256")==authorization_evidence_sha256
         and check.get("runtime_authorization")=="HOLD"
         and check.get("actual_permissions_verified") is False,"authorization chain comparison incomplete")
    return check


def exit_session_request(bundle, *, now, stage_deadline, source_evidence_raw,
                         source_evidence_sha256, authorization_evidence_raw, authorization_evidence_sha256,
                         reserve=ISSUANCE_RESERVE, approved_versions):
    """Public path: compare sources, then stop before emitting request material."""
    _exit_session_candidate(bundle, now=now, stage_deadline=stage_deadline,
        source_evidence_raw=source_evidence_raw, source_evidence_sha256=source_evidence_sha256,
        reserve=reserve, approved_versions=approved_versions)
    _management_chain_original(bundle,now,source_evidence_raw,source_evidence_sha256,
         authorization_evidence_raw,authorization_evidence_sha256)
    require_prewrite_exit_feasible(bundle)
    raise Hold("live issuance entry absent")


def _component(envelope,label):
    from cap_preflight import _original as compare_projection
    try:
        raw,p=compare_projection(envelope[label])
        need(len(raw)<=128*1024 and canonical(p)==raw,"noncanonical projection")
        return p
    except (AuthorizationHold,ValueError,TypeError,KeyError) as exc:
        raise Hold("invalid credential-free projection and custody original reference") from exc


def verify_exit_session_evidence(bundle, *, versions, expected_role_id, now,
                                 source_evidence_raw, source_evidence_sha256,
                                 session_evidence_raw, session_evidence_sha256):
    """Compare pinned originals, not provider authentication.

    Components are credential-free canonical projections of exact request,
    direct successful response, CloudTrail issuance event and GCI request/event,
    and target GetRole original. If AWS cannot provide these fields (including
    exact requested policy and request IDs), HOLD rather than infer them.
    Raw provider projection/transport and external independent pins still need
    separate real acceptance. No credential value is admitted into this schema.
    """
    need(type(session_evidence_raw) is bytes and len(session_evidence_raw)<=512*1024, "session evidence bound")
    e=original(session_evidence_raw, session_evidence_sha256)
    exact(e, ("schema","source_evidence_sha256","request_epoch","stage_deadline","reserve",
              "assume_request","assume_response","assume_cloudtrail","caller","caller_cloudtrail","role"))
    need(e["schema"]=="CJ_P026_EXIT_SESSION_ORIGINALS_V1"
         and e["source_evidence_sha256"]==source_evidence_sha256
         and integer(e["request_epoch"]) and e["request_epoch"]<=now
         and integer(e["stage_deadline"]) and integer(e["reserve"]), "session evidence binding")
    src=_source_original(bundle,e["request_epoch"],source_evidence_raw,source_evidence_sha256)
    req=_component(e,"assume_request")
    need(req==_exit_session_candidate(bundle,now=e["request_epoch"],stage_deadline=e["stage_deadline"],
        source_evidence_raw=source_evidence_raw,source_evidence_sha256=source_evidence_sha256,
        reserve=e["reserve"],approved_versions=versions),"AssumeRole request original mismatch")
    reqsha=sha(canonical(req))
    res=_component(e,"assume_response")
    exact(res,("request_sha256","request_id","status","issued_at","expiration","assumed_role_arn",
               "assumed_role_id","source_identity","packed_policy_size","attempts","access_key_id_sha256"))
    arn=bundle["role_arns"]["exit"]
    name=arn.rsplit("/",1)[1]
    session=bundle["role_session_names"]["exit"]
    target_arn=f'arn:aws:sts::{bundle["account"]}:assumed-role/{name}/{session}'
    target_id=expected_role_id+":"+session
    need(res["request_sha256"]==reqsha and type(res["request_id"]) is str and res["request_id"]
         and integer(res["status"]) and res["status"]==200 and integer(res["attempts"]) and res["attempts"]==1
         and integer(res["issued_at"]) and e["request_epoch"]<=res["issued_at"]<=min(now,e["request_epoch"]+e["reserve"])
         and integer(res["expiration"]) and res["issued_at"]<res["expiration"]<=min(
             res["issued_at"]+req["params"]["DurationSeconds"], e["stage_deadline"],
             bundle["exit_cutoff"],src["source_expiry"])
         and res["assumed_role_arn"]==target_arn and res["assumed_role_id"]==target_id
         and res["source_identity"]==bundle["source_identity"]
         and re.fullmatch(r"[0-9a-f]{64}",res["access_key_id_sha256"] or "")
         and integer(res["packed_policy_size"]) and 0<=res["packed_policy_size"]<=100,
         "AssumeRole issuance receipt mismatch")
    event=_component(e,"assume_cloudtrail")
    exact(event,("event_id","request_id","event_epoch","event_source","event_name","region","recipient_account",
          "actor_arn","actor_user_id","issuer_role_arn","request_params","response_arn","response_id",
          "response_expiration","response_source_identity","response_access_key_id_sha256","error"))
    need(type(event["event_id"]) is str and event["event_id"]
         and event["request_id"]==res["request_id"] and event["event_source"]=="sts.amazonaws.com"
         and event["event_name"]=="AssumeRole" and event["region"]==bundle["region"]
         and event["recipient_account"]==bundle["account"] and event["error"] is None
         and integer(event["event_epoch"]) and e["request_epoch"]<=event["event_epoch"]<=res["issued_at"]
         and event["actor_arn"]==src["management_arn"] and event["actor_user_id"]==src["management_user_id"]
         and event["issuer_role_arn"]==bundle["management_role_arn"]
         and event["request_params"]==req["params"] and event["response_arn"]==target_arn
         and event["response_id"]==target_id and event["response_expiration"]==res["expiration"]
         and event["response_source_identity"]==bundle["source_identity"]
         and event["response_access_key_id_sha256"]==res["access_key_id_sha256"],
         "CloudTrail issuance/request/source mismatch")
    role=_component(e,"role")
    exact(role,("Arn","RoleId","Path","MaxSessionDuration","AssumeRolePolicyDocument"))
    need(role=={"Arn":arn,"RoleId":expected_role_id,"Path":"/cj-p026-s3cap/",
               "MaxSessionDuration":EXIT_SESSION_MAX,"AssumeRolePolicyDocument":bundle["trust_policies"]["exit"]},
         "target actual role original mismatch")
    caller=_component(e,"caller")
    exact(caller,("request_id","status","at","Account","Arn","UserId","attempts"))
    need(type(caller["request_id"]) is str and caller["request_id"] and caller["request_id"]!=res["request_id"]
         and integer(caller["status"]) and caller["status"]==200 and integer(caller["attempts"]) and caller["attempts"]==1
         and caller["Account"]==bundle["account"] and caller["Arn"]==target_arn and caller["UserId"]==target_id
         and integer(caller["at"]) and res["issued_at"]<=caller["at"]<=now and caller["at"]<res["expiration"],
         "target caller original mismatch")
    ce=_component(e,"caller_cloudtrail")
    exact(ce,("event_id","request_id","event_epoch","event_source","event_name","region","recipient_account",
              "actor_arn","actor_user_id","issuer_role_arn","source_identity","issued_at","access_key_id_sha256","error"))
    need(type(ce["event_id"]) is str and ce["event_id"] and ce["event_id"]!=event["event_id"]
         and ce["request_id"]==caller["request_id"] and ce["event_source"]=="sts.amazonaws.com"
         and ce["event_name"]=="GetCallerIdentity" and ce["region"]==bundle["region"]
         and ce["recipient_account"]==bundle["account"] and ce["error"] is None
         and integer(ce["event_epoch"]) and res["issued_at"]<=ce["event_epoch"]<=caller["at"]
         and ce["actor_arn"]==target_arn and ce["actor_user_id"]==target_id and ce["issuer_role_arn"]==arn
         and ce["source_identity"]==bundle["source_identity"] and ce["issued_at"]==res["issued_at"]
         and ce["access_key_id_sha256"]==res["access_key_id_sha256"],
         "target caller CloudTrail identity mismatch")
    return {"runtime_authorization":"HOLD","actual_identity_verified":False,
            "source":src,"source_evidence_sha256":source_evidence_sha256,
            "actual_management_authorization_chain_verified":False,
            "provider_original_authenticity_verified":False,
            "session":{"arn":target_arn,"user_id":target_id,"issued_at":res["issued_at"],
                       "expiration":res["expiration"],"identity_original_sha256":session_evidence_sha256,
                       "session_policy_sha256":sha(req["params"]["Policy"].encode("ascii"))}}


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
        need(v["key"] in keys and valid_version_id(v["version_id"]) and v["kind"] in ("version", "marker") and key not in expect,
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
         and 5 <= a["exit_usage_before"]["iam_sts"] <= RESERVE["iam_sts"] - 33,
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
                 and re.fullmatch(r"[0-9a-f]{64}", s["session_policy_sha256"] or "")
                 and s["expiration"] <= end, "management identity drift")
    return expect


def _compare_exit_prefix_only(bundle, approved_raw, approved_sha256, receipts_raw, receipts_sha256, now, *,
                              source_evidence_raw, source_evidence_sha256,
                              session_evidence_raw, session_evidence_sha256):
    """Replay immutable originals, expose only the next review request (or complete HOLD).

    The external recorder pins the *entire* canonical receipt prefix and actual
    HTTP-attempt counters. Each normalized response JSON original is bound to
    its parsed body. Recording original AWS wire bytes and authenticating the
    provider/normalization still require a separate trusted adapter. Unknown/missing/failed receipts must remain on that
    recording; replacing them with a shorter prefix is not authorized.
    """
    a = original(approved_raw, approved_sha256)
    expected = _manifest(bundle, a, now)
    verified=verify_exit_session_evidence(bundle,versions=a["versions"],
         expected_role_id=a["role_ids"]["exit"],now=now,source_evidence_raw=source_evidence_raw,
         source_evidence_sha256=source_evidence_sha256,session_evidence_raw=session_evidence_raw,
         session_evidence_sha256=session_evidence_sha256)
    need(a["exit_session"]==verified["session"],"approved exit session/issuance originals mismatch")
    src=verified["source"]
    ms=a["management_session"]
    need(ms["arn"]==src["management_arn"] and ms["user_id"]==src["management_user_id"]
         and ms["issued_at"]==src["source_issued_at"] and ms["expiration"]==src["source_expiry"]
         and ms["identity_original_sha256"]==source_evidence_sha256
         and ms["session_policy_sha256"]==src.get("source_session_policy_sha256"),
         "approved management session/source originals mismatch")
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
                        "actor_arn", "actor_user_id", "actor_session_original_sha256", "attempts"))
        need(receipt["request"] == r and receipt["actor_arn"] == session["arn"]
             and receipt["actor_user_id"] == session["user_id"]
             and receipt["actor_session_original_sha256"] == session["identity_original_sha256"]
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


def next_material(bundle, approved_raw, approved_sha256, receipts_raw, receipts_sha256, now, *,
                  source_evidence_raw, source_evidence_sha256, session_evidence_raw, session_evidence_sha256,
                  authorization_evidence_raw, authorization_evidence_sha256):
    """Public request path remains hard HOLD; private comparison is offline only."""
    _compare_exit_prefix_only(bundle,approved_raw,approved_sha256,receipts_raw,receipts_sha256,now,
        source_evidence_raw=source_evidence_raw,source_evidence_sha256=source_evidence_sha256,
        session_evidence_raw=session_evidence_raw,session_evidence_sha256=session_evidence_sha256)
    issuance=original(session_evidence_raw,session_evidence_sha256)
    _management_chain_original(bundle,issuance["request_epoch"],source_evidence_raw,source_evidence_sha256,
         authorization_evidence_raw,authorization_evidence_sha256)
    require_prewrite_exit_feasible(bundle)
    raise Hold("live exit ingress absent")


def activate_live(*args, **kwargs):
    raise Hold("HOLD: exit material only; no live entry")
