"""P0-26 S3-A private identity comparison and fixed request material, OFFLINE ONLY.

No AWS client, credentials, shell execution or resource creation. Generated
request descriptions are for independent review, not a live authorization.
The private account pin and exact request-time T0 are external, not guessed.
"""
import argparse
from base64 import b64decode, b64encode
from datetime import datetime, timezone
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

def _shape(obj, fields, reason):
    need(type(obj) is dict and set(obj) == set(fields), reason)
    return obj

def _original(receipt):
    """Strict safe projection reference with original digest/custody pin.

    This verifies delivered projection bytes, not provenance or an original
    CloudTrail export. No credential-bearing event may be embedded. The
    complete external original stays privately with the independent custodian;
    the outer pin covers each safe projection and custody reference.
    """
    _shape(receipt, ("raw_b64", "sha256", "origin_sha256", "custody"), "invalid projection/reference")
    need(hex64(receipt["origin_sha256"]) and type(receipt["custody"]) is str and
         0 < len(receipt["custody"]) <= 256 and not any(ord(c)<32 for c in receipt["custody"]),
         "private origin digest/custody reference missing")
    try:
        raw = b64decode(receipt["raw_b64"], validate=True)
    except (ValueError, TypeError):
        raise Hold("invalid original base64") from None
    need(b64encode(raw).decode("ascii") == receipt["raw_b64"], "noncanonical original base64")
    obj=_raw(raw, receipt["sha256"])
    _no_credentials(obj)
    return raw, obj

def _canonical_original(raw, pin):
    obj = _raw(raw, pin)
    try:
        need(canonical(obj) == raw, "noncanonical evidence envelope")
    except (ValueError, TypeError):
        raise Hold("noncanonical evidence envelope") from None
    return obj

def _event_time(value):
    try:
        need(type(value) is str, "missing event time")
        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        need(parsed.strftime("%Y-%m-%dT%H:%M:%SZ") == value, "noncanonical event time")
        return int(parsed.timestamp())
    except (ValueError, OverflowError, TypeError):
        raise Hold("invalid event time") from None

def _event(event, request_id, name):
    need(type(request_id) is str and bool(request_id) and
         event.get("requestID") == request_id and type(event.get("eventID")) is str
         and bool(event["eventID"]) and event.get("eventSource") == "sts.amazonaws.com"
         and event.get("eventName") == name and not event.get("errorCode"),
         "missing or wrong successful event/request identity")
    return _event_time(event.get("eventTime"))

def _no_credentials(value):
    # CloudTrail exports may contain tokens/access keys. The private receipt must
    # preserve sufficient non-secret fields without carrying actual credentials.
    if type(value) is dict:
        for k,v in value.items():
            need(k.lower() not in {"secretaccesskey","sessiontoken","accesstoken","password",
                                    "privatekey","authorization","accesskeyid"},
                 "credential material in evidence is prohibited")
            _no_credentials(v)
    elif type(value) is list:
        for v in value:
            _no_credentials(v)

def verify_source_evidence(bundle, *, now_epoch, evidence_raw, evidence_sha256):
    """Re-derive only from pinned evidence; no caller-provided ATTESTED state.

    Supported issuance shape is the safe projection of STS AssumeRole plus
    independently preserved upstream assertion and exact GCI event projection.
    Actual CloudTrail can contain accessKeyId or credential fields; retain
    originals with the approved private custodian, hash identifiers in the
    projections and bind original digest/custody. Do not submit raw secrets. If source issuance is another API,
    CloudTrail unavailable, identity ambiguous, or absence not independently
    attested, HOLD. Raw-digest equality is not source authentication.
    """
    need(type(now_epoch) is int and now_epoch > 0, "invalid comparison clock")
    from cap_policy import render_bundle
    need(render_bundle(**{k:bundle[k] for k in ("account","management_role_arn",
        "management_role_id","exercise_id","authority_epoch_sha256","t0_epoch")}) == bundle, "bundle drift")
    outer = _canonical_original(evidence_raw, evidence_sha256)
    _shape(outer, ("schema","role","caller","caller_event","caller_request_id",
                   "issuance_event","issuance_request_id","upstream_assertion"), "source evidence fields")
    need(outer["schema"] == "CJ_P026_CAP_SOURCE_EVIDENCE_V2", "source evidence schema")
    role_raw, role = _original(outer["role"])
    caller_raw, caller = _original(outer["caller"])
    event_raw, event = _original(outer["caller_event"])
    issuance_raw, issuance = _original(outer["issuance_event"])
    assertion_raw, assertion = _original(outer["upstream_assertion"])
    for original in (role,caller,event,issuance,assertion):
        _no_credentials(original)
    compared = compare_management(account=bundle["account"], role_raw=role_raw,
        role_sha256=digest(role_raw), caller_raw=caller_raw, caller_sha256=digest(caller_raw),
        event_raw=event_raw,event_sha256=digest(event_raw),request_id=outer["caller_request_id"])
    need(role["Arn"] == bundle["management_role_arn"] and
         role["RoleId"] == bundle["management_role_id"], "source role pin mismatch")
    observed_at = _event(event, outer["caller_request_id"], "GetCallerIdentity")
    issued_at = _event(issuance, outer["issuance_request_id"], "AssumeRole")
    need(issuance["eventID"] != event["eventID"] and
         outer["issuance_request_id"] != outer["caller_request_id"] and issued_at <= observed_at <= now_epoch,
         "issuance/readback chronology or identifier conflict")
    params = issuance.get("requestParameters")
    response = issuance.get("responseElements")
    need(type(params) is dict and params.get("roleArn") == role["Arn"] and
         params.get("roleSessionName") == caller["Arn"].rsplit("/",1)[1] and
         type(response) is dict, "issuance target mismatch")
    assumed = response.get("assumedRoleUser")
    creds = response.get("credentials")
    need(type(assumed) is dict and assumed.get("arn") == caller["Arn"] and
         assumed.get("assumedRoleId") == caller["UserId"] and type(creds) is dict,
         "issuance identity or expiration absent")
    # Role session names can be reused. The custodian must hash the temporary
    # access-key identifier in both projections and retain the exact original
    # outside this tool. No raw accessKeyId or credentials are accepted.
    access_id=creds.get("accessKeyIdSha256")
    need(hex64(access_id) and event["userIdentity"].get("accessKeyIdSha256")==access_id,
         "issuance and caller must be the same temporary session")
    expiry = _event_time(creds.get("expiration"))
    need(issued_at <= observed_at <= now_epoch < expiry, "source session expired")
    # Require independently pinned upstream confirmation, including explicit
    # complete inheritance/issuance visibility, even for a present pin.
    _shape(assertion, ("schema","account","management_role_arn","management_role_id",
        "caller_arn","caller_user_id","caller_request_id","caller_event_sha256",
        "issuance_request_id","issuance_event_sha256","authority_epoch_sha256",
        "source_identity_present","source_identity","issued_at","expiration",
        "source_identity_chain_complete"), "upstream assertion fields")
    need(assertion == {
        "schema":"CJ_P026_CAP_UPSTREAM_ISSUANCE_V2","account":bundle["account"],
        "management_role_arn":role["Arn"],"management_role_id":role["RoleId"],
        "caller_arn":caller["Arn"],"caller_user_id":caller["UserId"],
        "caller_request_id":outer["caller_request_id"],"caller_event_sha256":digest(event_raw),
        "issuance_request_id":outer["issuance_request_id"],"issuance_event_sha256":digest(issuance_raw),
        "authority_epoch_sha256":bundle["authority_epoch_sha256"],
        "source_identity_present":assertion["source_identity_present"],
        "source_identity":assertion["source_identity"],"issued_at":issued_at,
        "expiration":expiry,"source_identity_chain_complete":True} and
        type(assertion["source_identity_chain_complete"]) is bool and
        type(assertion["source_identity_present"]) is bool, "upstream assertion not bound or incomplete")
    context = event["userIdentity"]["sessionContext"]
    parent = issuance.get("userIdentity")
    need(type(parent) is dict, "upstream actual principal absent")
    parent_context = parent.get("sessionContext", {})
    need(type(parent_context) is dict, "malformed upstream principal context")
    if assertion["source_identity_present"]:
        need(assertion["source_identity"] == SOURCE_IDENTITY and
             context.get("sourceIdentity") == SOURCE_IDENTITY and
             compared["source_identity_status"] == "PIN_MATCH_BYTES_ONLY" and
             all(v in (None,SOURCE_IDENTITY) for v in (parent_context.get("sourceIdentity"),
                 params.get("sourceIdentity"),response.get("sourceIdentity"))) and
             SOURCE_IDENTITY in (parent_context.get("sourceIdentity"),params.get("sourceIdentity"),
                                  response.get("sourceIdentity")),
             "inherited/specified source identity not exactly pinned")
        state = "ATTESTED_SAME_BYTES_ONLY"
    else:
        # Absence in events alone is never sufficient. Only the explicit
        # externally pinned complete upstream assertion above can supply it.
        need(assertion["source_identity"] is None and
             compared["source_identity_status"] == "NOT_REPORTED_NOT_PROOF_OF_ABSENCE" and
             "sourceIdentity" not in context and "sourceIdentity" not in parent_context and
             "sourceIdentity" not in params and "sourceIdentity" not in response,
             "source absence contradicted by event")
        state = "ATTESTED_UNSET_BYTES_ONLY"
    return {"source_identity_status":state,"source_expiry":expiry,
            "source_evidence_sha256":evidence_sha256,
            "caller_arn":caller["Arn"],"caller_user_id":caller["UserId"],
            "role_arn":role["Arn"],"role_id":role["RoleId"],"boundary":role["Boundary"],
            "management_arn":caller["Arn"],"management_user_id":caller["UserId"],"source_issued_at":issued_at,
            "source_session_policy_sha256":digest(canonical({"inline_policy":params.get("policy"),
                                                            "managed_policy_arns":params.get("policyArns",[])})),
            "issuance_request_id":outer["issuance_request_id"],
            "caller_request_id":outer["caller_request_id"],
            "runtime_authorization":"HOLD","actual_identity_verified":False,
            "external_upstream_authenticity_verified":False,"original_cloudtrail_bytes_verified":False}

def _inventory(pages, field, fixed_request):
    """Recheck all pinned API pages, continuity, no duplicate marker/entries."""
    need(type(pages) is list and 0 < len(pages) <= 50, "incomplete/unbounded policy inventory")
    out=[]; marker=None; seen=set()
    for idx, page in enumerate(pages):
        _shape(page, ("request","response"), "inventory page fields")
        req = {**fixed_request, **({"Marker":marker} if marker is not None else {})}
        need(page["request"] == req, "inventory request/marker mismatch")
        _, response = _original(page["response"])
        rows = response.get(field)
        truncated = response.get("IsTruncated")
        need(type(rows) is list and type(truncated) is bool, "inventory response shape")
        out.extend(rows)
        if truncated:
            marker = response.get("Marker")
            need(type(marker) is str and bool(marker) and marker not in seen and idx < len(pages)-1,
                 "incomplete/repeated inventory marker")
            seen.add(marker)
        else:
            need(idx == len(pages)-1 and response.get("Marker") is None, "extra page after complete inventory")
    return out

def _doc(value):
    need(type(value) is dict and type(value.get("Statement")) in (dict,list) and "Version" in value,
         "policy document missing or encoded")
    return value

def _managed(entries, expected):
    need(type(entries) is list and len(entries) == len(expected), "managed policy originals incomplete")
    actual=set()
    for e in entries:
        _shape(e, ("arn","policy","version_pages","versions"), "managed policy fields")
        arn=e["arn"]
        need(type(arn) is str and arn in expected and arn not in actual, "managed policy ARN mismatch")
        actual.add(arn)
        _, raw_policy = _original(e["policy"])
        policy=raw_policy.get("Policy")
        need(type(policy) is dict and policy.get("Arn")==arn and
             type(policy.get("PolicyId")) is str and bool(policy["PolicyId"]), "GetPolicy identity")
        default=policy.get("DefaultVersionId")
        listed=_inventory(e["version_pages"],"Versions",{"PolicyArn":arn})
        need(all(type(v) is dict and type(v.get("VersionId")) is str and
                 type(v.get("IsDefaultVersion")) is bool for v in listed), "managed version inventory")
        ids={v["VersionId"] for v in listed}
        need(len(ids)==len(listed) and {v["VersionId"] for v in listed if v["IsDefaultVersion"]}=={default},
             "managed default version mismatch")
        need(type(e["versions"]) is list and len(e["versions"])==len(ids), "missing managed version documents")
        seen=set()
        for record in e["versions"]:
            _shape(record, ("request","response"), "GetPolicyVersion receipt fields")
            req=record["request"]
            need(type(req) is dict and set(req)=={"PolicyArn","VersionId"} and req["PolicyArn"]==arn and
                 type(req["VersionId"]) is str and req["VersionId"] in ids-seen,"managed version request")
            _, rawv=_original(record["response"])
            v=rawv.get("PolicyVersion")
            need(type(v) is dict and v.get("VersionId")==req["VersionId"] and
                 type(v.get("IsDefaultVersion")) is bool and v["IsDefaultVersion"]==(req["VersionId"]==default),
                 "GetPolicyVersion identity/default mismatch")
            _doc(v.get("Document"))
            seen.add(req["VersionId"])
    need(actual==expected, "managed policy inventory mismatch")

def _org_inventory(pages, field, fixed_request):
    # Organizations uses NextToken rather than IAM Marker/IsTruncated.
    need(type(pages) is list and 0 < len(pages) <= 50,"org inventory pages incomplete")
    rows=[]; token=None; seen=set()
    for i,page in enumerate(pages):
        _shape(page, ("request","response"),"org page fields")
        req={**fixed_request,**({"NextToken":token} if token is not None else {})}
        need(page["request"]==req,"org page token/request mismatch")
        _, response=_original(page["response"])
        need(type(response.get(field)) is list,"org inventory malformed")
        rows.extend(response[field])
        token=response.get("NextToken")
        if token is not None:
            need(type(token) is str and bool(token) and token not in seen and i<len(pages)-1,
                 "org inventory not complete or repeated token")
            seen.add(token)
        else:
            need(i==len(pages)-1,"extra org page")
    return rows

def _org_chain(receipt, account, role_arn):
    _, org = _original(receipt)
    _shape(org, ("schema","account","role_arn","complete","targets","hierarchy_pages","scp","rcp"),
           "org applicability receipt")
    need(org["schema"]=="CJ_P026_CAP_ORG_APPLICABILITY_V2" and org["account"]==account and
         org["role_arn"]==role_arn and org["complete"] is True and type(org["targets"]) is list and
         len(org["targets"])>=2 and all(type(x) is str and bool(x) for x in org["targets"]) and
         len(org["targets"])==len(set(org["targets"])) and org["targets"][0]==account and
         org["targets"][-1].startswith("r-") and all(x.startswith("ou-") for x in org["targets"][1:-1]),
         "SCP/RCP applicability not complete")
    hierarchy=org["hierarchy_pages"]
    need(type(hierarchy) is list and len(hierarchy)==len(org["targets"])-1,"org parent chain incomplete")
    for child,parent,record in zip(org["targets"],org["targets"][1:],hierarchy):
        _shape(record, ("child","pages"),"org parent record")
        need(record["child"]==child,"org parent record wrong child")
        actual=_org_inventory(record["pages"],"Parents",{"ChildId":child})
        need(actual==[{"Id":parent,"Type":"ROOT" if parent.startswith("r-") else "ORGANIZATIONAL_UNIT"}],
             "org parent chain mismatch")
    for key,kind in (("scp","SERVICE_CONTROL_POLICY"),("rcp","RESOURCE_CONTROL_POLICY")):
        group=org[key]
        _shape(group, ("status","per_target"),"org policy type evidence")
        need(group["status"]=="EVIDENCE_SUPPLIED" and type(group["per_target"]) is list and
             len(group["per_target"])==len(org["targets"]), "SCP/RCP context unknown")
        for target, record in zip(org["targets"],group["per_target"]):
            _shape(record, ("target","policy_pages","originals"), "org policy target")
            need(record["target"]==target and type(record["originals"]) is list, "org target/chain mismatch")
            listed=_org_inventory(record["policy_pages"],"Policies",{"TargetId":target,"Filter":kind})
            need(all(type(x) is dict and type(x.get("Id")) is str and bool(x["Id"]) and
                     x.get("Type")==kind for x in listed),"org policy summary mismatch")
            expected={x["Id"] for x in listed}; actual=set()
            need(len(expected)==len(listed) and len(record["originals"])==len(expected),"missing/duplicate org policies")
            for original_record in record["originals"]:
                _shape(original_record, ("request","response"),"DescribePolicy original")
                r=original_record["request"]; _, original=_original(original_record["response"])
                need(type(r) is dict and set(r)=={"PolicyId"} and type(r["PolicyId"]) is str and
                     r["PolicyId"] in expected-actual and original.get("PolicyId")==r["PolicyId"] and
                     original.get("Type")==kind,"org policy ID/type mismatch")
                _doc(original.get("Document")); actual.add(r["PolicyId"])

def compare_authorization_chain(bundle, *, now_epoch, source_evidence_raw, source_evidence_sha256,
                                evidence_raw, evidence_sha256):
    """Structure/bytes-only comparison. Never evaluates effective AWS permissions."""
    source=verify_source_evidence(bundle,now_epoch=now_epoch,evidence_raw=source_evidence_raw,
                                  evidence_sha256=source_evidence_sha256)
    e=_canonical_original(evidence_raw,evidence_sha256)
    _shape(e, ("schema","source_evidence_sha256","inline_pages","attached_pages",
               "inline_documents","managed","session","organization","simulations"),
           "authorization-chain evidence schema")
    need(e["schema"]=="CJ_P026_CAP_AUTHORIZATION_CHAIN_V2" and
         e["source_evidence_sha256"]==source_evidence_sha256, "authorization evidence wrong source")
    req={"RoleName":"AccountFullAccessRole"}
    inline=_inventory(e["inline_pages"],"PolicyNames",req)
    attached=_inventory(e["attached_pages"],"AttachedPolicies",req)
    need(all(type(x) is str and bool(x) for x in inline) and len(set(inline))==len(inline),
         "inline policy list malformed/duplicate")
    need(all(type(x) is dict and type(x.get("PolicyArn")) is str and bool(x["PolicyArn"]) for x in attached),
         "attached policy list malformed")
    expected={x["PolicyArn"] for x in attached}
    need(len(expected)==len(attached),"duplicate attached policy")
    need(type(e["inline_documents"]) is list and len(e["inline_documents"])==len(inline),"missing inline docs")
    seen=set()
    for doc in e["inline_documents"]:
        _shape(doc, ("request","response"),"inline policy original")
        r=doc["request"]
        need(type(r) is dict and set(r)=={"RoleName","PolicyName"} and r["RoleName"]==req["RoleName"] and
             type(r["PolicyName"]) is str and r["PolicyName"] in set(inline)-seen,"wrong inline request")
        _, original=_original(doc["response"])
        need(original.get("RoleName")==r["RoleName"] and original.get("PolicyName")==r["PolicyName"],
             "inline response identity")
        _doc(original.get("PolicyDocument")); seen.add(r["PolicyName"])
    boundary=source["boundary"]
    if boundary is not None:
        need(type(boundary.get("PermissionsBoundaryArn")) is str and bool(boundary["PermissionsBoundaryArn"]) and
             boundary.get("PermissionsBoundaryType")=="Policy","boundary missing policy identity")
        expected.add(boundary["PermissionsBoundaryArn"])
    _, session=_original(e["session"])
    _shape(session, ("schema","caller_arn","caller_user_id","source_evidence_sha256",
        "issuance_request_id","complete","inline_policy","managed_policy_arns"),"session policy evidence")
    need(session["schema"]=="CJ_P026_CAP_SESSION_POLICY_V2" and session["caller_arn"]==source["caller_arn"] and
         session["caller_user_id"]==source["caller_user_id"] and
         session["source_evidence_sha256"]==source_evidence_sha256 and
         session["issuance_request_id"]==source["issuance_request_id"] and session["complete"] is True and
         type(session["managed_policy_arns"]) is list and all(type(a) is str and bool(a) for a in session["managed_policy_arns"])
         and len(session["managed_policy_arns"])==len(set(session["managed_policy_arns"])),"session binding/incomplete policies")
    source_outer = _canonical_original(source_evidence_raw,source_evidence_sha256)
    _, issuance = _original(source_outer["issuance_event"])
    issue_params=issuance["requestParameters"]
    need("policy" in issue_params or session["inline_policy"] is None,
         "session policy assertion differs from issuance")
    if session["inline_policy"] is not None:
        _doc(session["inline_policy"])
    need(issue_params.get("policy")==session["inline_policy"] and
         issue_params.get("policyArns",[])==[{"arn":a} for a in session["managed_policy_arns"]],
         "session policy originals conflict with issuance; unsupported encoding HOLD")
    expected.update(session["managed_policy_arns"])
    _managed(e["managed"],expected)
    _org_chain(e["organization"],bundle["account"],source["role_arn"])
    # Simulator originals are supplemental only, and cover the exact actions,
    # resources and context entries for each of the three intended target roles.
    need(type(e["simulations"]) is list and len(e["simulations"])==3,"simulation originals incomplete")
    targets=set()
    planned=[q["params"] for q in request_material(account=bundle["account"],
             verified_source=source, now_epoch=now_epoch)["requests"]
             if q["operation"]=="SimulatePrincipalPolicy"]
    for item in e["simulations"]:
        _shape(item, ("request","response"), "simulation receipt fields")
        req=item["request"]
        need(req in planned, "simulation request not fixed exact scope/context")
        target=req["ResourceArns"][0]
        need(target not in targets,"duplicate simulation"); targets.add(target)
        _, out=_original(item["response"])
        results=out.get("EvaluationResults")
        need(type(results) is list and len(results)==2 and out.get("IsTruncated") is False and
             all(type(r) is dict and r.get("EvalResourceName")==target and
                 r.get("EvalDecision")=="allowed" and r.get("MissingContextValues")==[] for r in results) and
             {r.get("EvalActionName") for r in results}=={"sts:AssumeRole","sts:SetSourceIdentity"},
             "simulation incomplete, denied, missing context or wrong target")
    return {"schema":"CJ_P026_CAP_AUTHORIZATION_COMPARISON_V2",
            "source_evidence_sha256":source_evidence_sha256,"authorization_evidence_sha256":evidence_sha256,
            "runtime_authorization":"HOLD","actual_permissions_verified":False,
            "external_evidence_authenticity_verified":False,"original_cloudtrail_bytes_verified":False,
            "static_policy_evaluation_performed":False,"simulation_scope":"BOTH_STS_ACTIONS_EXACT_TARGETS_ONLY"}

def request_material(*, account, verified_source=None, now_epoch=None):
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
    # Without the source originals, these are only initial illustrative
    # requests; actual comparison below demands complete bound context.
    extra=[{"ContextKeyName":"aws:PrincipalArn","ContextKeyValues":[administrator],"ContextKeyType":"string"}]
    if verified_source is not None:
        need(type(verified_source) is dict and verified_source.get("role_arn")==administrator and
             type(verified_source.get("caller_user_id")) is str and type(now_epoch) is int,
             "complete source context required")
        extra += [{"ContextKeyName":"aws:userid","ContextKeyValues":[verified_source["caller_user_id"]],"ContextKeyType":"string"},
                  {"ContextKeyName":"aws:CurrentTime","ContextKeyValues":[datetime.fromtimestamp(now_epoch,timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")],"ContextKeyType":"date"}]
        if verified_source["source_identity_status"]=="ATTESTED_SAME_BYTES_ONLY":
            extra.append({"ContextKeyName":"aws:SourceIdentity","ContextKeyValues":[SOURCE_IDENTITY],"ContextKeyType":"string"})
    for name, arn in zip(NAMES, roles):
        requests.append(("iam", "SimulatePrincipalPolicy", {
            "PolicySourceArn": administrator, "ResourceArns": [arn],
            "ActionNames": ["sts:AssumeRole", "sts:SetSourceIdentity"],
            "ContextEntries": [
                {"ContextKeyName": "aws:RequestedRegion",
                 "ContextKeyValues": [REGION], "ContextKeyType": "string"},
                {"ContextKeyName": "sts:SourceIdentity",
                 "ContextKeyValues": [SOURCE_IDENTITY], "ContextKeyType": "string"},
                {"ContextKeyName":"sts:RoleSessionName", "ContextKeyValues":["cj-p026-cap-"+name], "ContextKeyType":"string"},
                *extra]}))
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

def assume_role_material(bundle, *, actor, now_epoch, source_evidence_raw, source_evidence_sha256,
                         authorization_evidence_raw, authorization_evidence_sha256):
    need(actor in NAMES and type(now_epoch) is int, "unapproved actor")
    from cap_policy import render_bundle
    need(render_bundle(**{k:bundle[k] for k in ("account","management_role_arn",
        "management_role_id","exercise_id","authority_epoch_sha256","t0_epoch")}) == bundle, "bundle drift")
    source=verify_source_evidence(bundle, now_epoch=now_epoch, evidence_raw=source_evidence_raw,
                                  evidence_sha256=source_evidence_sha256)
    compare_authorization_chain(bundle, now_epoch=now_epoch, source_evidence_raw=source_evidence_raw,
        source_evidence_sha256=source_evidence_sha256, evidence_raw=authorization_evidence_raw,
        evidence_sha256=authorization_evidence_sha256)
    from cap_exit import assess_exit_feasibility
    need(assess_exit_feasibility(bundle).get("prewrite_feasible") is True,
         "S3-A exit feasibility HOLD; no AssumeRole descriptor")
    source_identity_state=source["source_identity_status"]
    source_expiry=source["source_expiry"]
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
    if source_identity_state == "ATTESTED_UNSET_BYTES_ONLY":
        params["SourceIdentity"] = SOURCE_IDENTITY
    return {"runtime_authorization":"HOLD", "service":"sts","operation":"AssumeRole","params":params,
            "source_evidence_sha256":source_evidence_sha256,"authorization_evidence_sha256":authorization_evidence_sha256,
            "actual_identity_verified":False,"actual_permissions_verified":False}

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
    from cap_exit import assess_exit_feasibility
    return {"schema":"CJ_P026_S3CAP_SETUP_MATERIAL_V2","proposed_requests":calls,
            "prewrite_feasibility":assess_exit_feasibility(bundle),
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
