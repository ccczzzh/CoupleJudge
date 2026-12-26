"""Offline-only #208/209 S3-A policy material renderer. Never creates resources.

The output is a review candidate, not a live authorization. Render with
privately verified Recovery account, management ARN/RoleId and sealed epoch.
No AWS client, credentials, wall clock, process or disk interaction.
"""
from datetime import datetime, timezone
from hashlib import sha256
import json
import re
from authorization import canonical as _canonical

BUCKET = "cj-p026-s3cap-20261226-7d83b6a1"
REGION = "eu-west-2"
DOMAIN = "CJ_P026_S3_CAPABILITY_WITNESS_V1"
STAGE = "S3-A"
SOURCE = "cj-p026-s3cap-20261226-owner"
ROLES = ("coordinator", "supervisor", "exit")
STSACTIONS = ["sts:AssumeRole", "sts:SetSourceIdentity"]
READ = ["s3:GetObjectVersion", "s3:GetObjectRetention", "s3:GetObjectLegalHold"]
WRITE = ["s3:PutObject", "s3:PutObjectRetention"]
DELETE = ["s3:DeleteObject", "s3:DeleteObjectVersion"]
CONFIG_READ = ["s3:GetBucketLocation", "s3:GetBucketVersioning",
               "s3:GetBucketObjectLockConfiguration", "s3:GetBucketPolicy",
               "s3:GetBucketPublicAccessBlock", "s3:GetBucketOwnershipControls",
               "s3:GetEncryptionConfiguration", "s3:ListBucketMultipartUploads", "s3:ListBucket"]


def _utc(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _statement(sid, effect, action, resource=None, cond=None, principal=None, **extra):
    result = {"Sid": sid, "Effect": effect}
    if action is not None:
        result["Action"] = action
    if resource is not None:
        result["Resource"] = resource
    if cond is not None:
        result["Condition"] = cond
    if principal is not None:
        result["Principal"] = principal
    result.update(extra)
    return result


def _policy(stmts):
    return {"Version": "2012-10-17", "Statement": stmts}


def _interval(start, end):
    return {"DateGreaterThanEquals": {"aws:CurrentTime": _utc(start)},
            "DateLessThan": {"aws:CurrentTime": _utc(end)}}


def _deny(sid, action, resource, cond=None, *, bucket=False, **extra):
    return _statement(sid, "Deny", action, resource, cond, "*" if bucket else None, **extra)


def _corresponding_role(arn):
    return {"ArnEquals": {"aws:PrincipalArn": arn}}


def _actor_deny(arn, start, end, resource, *, bucket=False):
    """Independent explicit denials (OR across statements, not an AND hole)."""
    # Bucket guard limits the selected actor; identity guard additionally rejects
    # absent and wrong principals. AWS PrincipalArn is the IAM role ARN for STS.
    actor = _corresponding_role(arn) if bucket else {}
    action = "s3:*"
    result = [
        _deny("WrongSource", action, resource,
              {**actor, "StringNotEqualsIfExists": {"aws:SourceIdentity": SOURCE}}, bucket=bucket),
        _deny("BeforeWindow", action, resource,
              {**actor, "DateLessThan": {"aws:CurrentTime": _utc(start)}}, bucket=bucket),
        _deny("AtOrAfterWindow", action, resource,
              {**actor, "DateGreaterThanEquals": {"aws:CurrentTime": _utc(end)}}, bucket=bucket),
        _deny("MissingTime", action, resource,
              {**actor, "Null": {"aws:CurrentTime": "true"}}, bucket=bucket),
        _deny("WrongRegion", action, resource,
              {**actor, "StringNotEqualsIfExists": {"aws:RequestedRegion": REGION}}, bucket=bucket),
    ]
    if not bucket:
        result.append(_deny("WrongPrincipal", action, resource,
                            {"ArnNotEqualsIfExists": {"aws:PrincipalArn": arn}}))
    return result


def _write_denials(resources, retain_until, *, bucket=False):
    # No ObjectCreationOperation exemption: the mandatory condition header also
    # rejects the multipart initiation/part APIs which do not accept the header.
    # Both actions need the same retention mode/date. PutObjectRetention is
    # not asserted to be distinguishable from an inline retention requirement.
    checks = [
        ("WrongIfNoneMatch", ["s3:PutObject"], {"StringNotEqualsIfExists": {"s3:if-none-match": "*"}}),
        ("ForbiddenIfMatch", ["s3:PutObject"], {"Null": {"s3:if-match": "false"}}),
        ("WrongLockMode", WRITE, {"StringNotEqualsIfExists": {"s3:object-lock-mode": "COMPLIANCE"}}),
        ("WrongLockDate", WRITE, {"DateNotEqualsIfExists": {"s3:object-lock-retain-until-date": retain_until}}),
        ("WrongEncryption", ["s3:PutObject"], {"StringNotEqualsIfExists": {"s3:x-amz-server-side-encryption": "AES256"}}),
        ("WrongSignature", ["s3:PutObject"], {"StringNotEqualsIfExists": {"s3:signatureversion": "AWS4-HMAC-SHA256"}}),
        ("ForbiddenCopy", ["s3:PutObject"], {"Null": {"s3:x-amz-copy-source": "false"}}),
        ("ForbiddenACL", ["s3:PutObject"], {"Null": {"s3:x-amz-acl": "false"}}),
        ("ForbiddenLegalHold", ["s3:PutObject"], {"Null": {"s3:object-lock-legal-hold": "false"}}),
        ("ForbiddenEventHold", WRITE, {"Null": {"s3:object-lock-event-hold": "false"}}),
        ("ForbiddenEventHoldDuration", WRITE, {"Null": {"s3:object-lock-event-hold-duration-days": "false"}}),
        ("WrongStorageClass", ["s3:PutObject"], {"StringNotEquals": {"s3:x-amz-storage-class": "STANDARD"}, "Null": {"s3:x-amz-storage-class": "false"}}),
        ("ForbiddenSSECustomer", ["s3:PutObject"], {"Null": {"s3:x-amz-server-side-encryption-customer-algorithm": "false"}}),
        ("ForbiddenKMSKey", ["s3:PutObject"], {"Null": {"s3:x-amz-server-side-encryption-aws-kms-key-id": "false"}}),
        ("ForbiddenObjectTags", ["s3:PutObject"], {"Null": {"s3:RequestObjectTagKeys": "false"}}),
    ]
    return [_deny(sid, acts, resources, cond, bucket=bucket) for sid, acts, cond in checks]


def render_bundle(*, account: str, management_role_arn: str, management_role_id: str,
                  exercise_id: str, authority_epoch_sha256: str, t0_epoch: int) -> dict:
    if type(account) is not str or not re.fullmatch(r"[0-9]{12}", account):
        raise ValueError("private verified AWS account required")
    if management_role_arn != f"arn:aws:iam::{account}:role/managed/AccountFullAccessRole":
        raise ValueError("exact existing management role ARN required")
    if type(management_role_id) is not str or not re.fullmatch(r"AROA[A-Z0-9]{17}", management_role_id):
        raise ValueError("exact existing management RoleId required")
    if type(exercise_id) is not str or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,31}", exercise_id):
        raise ValueError("fixed exercise identifier required")
    if type(authority_epoch_sha256) is not str or not re.fullmatch(r"[0-9a-f]{64}", authority_epoch_sha256):
        raise ValueError("fixed lowercase epoch SHA256 required")
    if type(t0_epoch) is not int or not (0 < t0_epoch <= 253402127999 - 48 * 3600):
        raise ValueError("fixed whole-second UTC exercise start required")

    review, active, retention, exit_time = [t0_epoch + h * 3600 for h in (24, 36, 40, 48)]
    lock_date = _utc(retention)
    role_arns = {r: f"arn:aws:iam::{account}:role/cj-p026-s3cap/cj-p026-s3cap-{r}-20261226" for r in ROLES}
    role_sessions = {r: "cj-p026-cap-" + r for r in ROLES}
    slots = {}
    for slot in ("A", "B", "C", "P"):
        digest = sha256(_canonical({"domain": DOMAIN, "exercise": exercise_id,
                                    "authority_epoch": authority_epoch_sha256,
                                    "stage": STAGE, "synthetic_target": slot})).hexdigest()
        slots[slot] = {k: f"capability/{exercise_id}/{k}/{digest}" for k in ("reservation", "consumption")}

    b = f"arn:aws:s3:::{BUCKET}"
    obj = b + "/*"
    rk = [s["reservation"] for s in slots.values()]
    ck = [s["consumption"] for s in slots.values()]
    ra = [b + "/" + key for key in rk]
    ca = [b + "/" + key for key in ck]
    all_keys, all_arns = rk + ck, ra + ca
    role_policies, trust_policies, management_requirements = {}, {}, []
    bucket_stmts = [
        _deny("TlsOnly", "s3:*", [b, obj], {"BoolIfExists": {"aws:SecureTransport": "false"}}, bucket=True),
        _deny("OnlyFixedActors", "s3:*", [b, obj],
              {"ArnNotEqualsIfExists": {"aws:PrincipalArn": [management_role_arn, *role_arns.values()]}}, bucket=True),
        _deny("OnlyDedicatedReservationWriter", WRITE, ra,
              {"ArnNotEqualsIfExists": {"aws:PrincipalArn": role_arns["coordinator"]}}, bucket=True),
        _deny("OnlyDedicatedConsumptionWriter", WRITE, ca,
              {"ArnNotEqualsIfExists": {"aws:PrincipalArn": role_arns["supervisor"]}}, bucket=True),
        # All actors, including management, are denied object writes beyond the
        # fixed keys by explicit role and bucket guards. The management plane
        # remains trusted to maintain the policy (not tamper-proof).
        _deny("ManagementCannotWriteOrDeleteRecords", WRITE + DELETE, obj,
              {"ArnEquals": {"aws:PrincipalArn": management_role_arn}}, bucket=True),
        _deny("ActiveActorsCannotDelete", DELETE, obj,
              {"ArnEquals": {"aws:PrincipalArn": [role_arns["coordinator"], role_arns["supervisor"]]}}, bucket=True),
        _deny("NoMarkerCreation", ["s3:DeleteObject"], obj, bucket=True),
        * _write_denials(obj, lock_date, bucket=True),
    ]

    # Resource policies have denies only; legitimate access comes from checked
    # identity + session policies. No wildcard-principal ALLOW.
    for role, arn in role_arns.items():
        start, end = (retention, exit_time) if role == "exit" else (t0_epoch, active)
        who = {"ArnEquals": {"aws:PrincipalArn": arn}}
        # Explicit deny statements enforce source/identity/window/TLS/region
        # independently, including any later resource-based allow.
        guard = {"StringEquals": {}}
        trust_conditions = {
            **_interval(start, end),
            "StringEquals": {"sts:SourceIdentity": SOURCE, "sts:RoleSessionName": role_sessions[role]},
            "StringLike": {"aws:userid": management_role_id + ":*"},
            "ArnEquals": {"aws:PrincipalArn": management_role_arn},
        }
        trust_policies[role] = _policy([_statement(
            "SingleVerifiedManagementHop", "Allow", STSACTIONS, cond=trust_conditions,
            principal={"AWS": management_role_arn})])
        management_requirements.append(_statement(
            "RequiredAlreadyPresent" + role.title(), "Allow", STSACTIONS, arn, trust_conditions))

        can_write = role != "exit"
        own_write = ra if role == "coordinator" else ca
        read_keys = rk if role == "coordinator" else all_keys
        read_arns = ra if role == "coordinator" else all_arns
        bucket_read = ["s3:ListBucketVersions", *CONFIG_READ] if role == "exit" else ["s3:ListBucketVersions"]
        exact_actions = READ + bucket_read + (WRITE if can_write else ["s3:DeleteObjectVersion", "s3:DeleteBucket"])
        stmts = [
            _statement("ReadIdentity", "Allow", "sts:GetCallerIdentity", "*"),
            _deny("NoChainOrIAM", ["sts:AssumeRole", "sts:AssumeRoleWithSAML",
                                   "sts:AssumeRoleWithWebIdentity", "sts:SetSourceIdentity",
                                   "sts:TagSession", "iam:*"], "*"),
            _deny("NoOtherActions", None, "*", NotAction=[*exact_actions, "sts:GetCallerIdentity"]),
            _deny("NoOutsideBucket", "s3:*", None, NotResource=[b, obj]),
            *_actor_deny(arn, start, end, "*"),
            _deny("RequireTLS", "s3:*", "*", {"BoolIfExists": {"aws:SecureTransport": "false"}}),
            _deny("NoObjectReadOutsideKeys", READ, None, NotResource=read_arns),
            _statement("ExactReadback", "Allow", READ, read_arns),
        ]
        # ListBucketVersions permits precisely scoped histories for activity;
        # exit requires FULL listing (with pagination, never just current versions).
        list_guard = None if role == "exit" else {"StringEquals": {"s3:prefix": read_keys}}
        stmts.append(_statement("ExactHistories", "Allow", "s3:ListBucketVersions", b, list_guard))
        if can_write:
            stmts.extend([
                _deny("NoDeleteAnyResource", DELETE, "*"),
                _deny("NoWriteOutsideKeys", WRITE, None, NotResource=own_write),
                
                _statement("CreateOnly", "Allow", "s3:PutObject", own_write,
                           {**guard, "StringEquals": {
                               **guard["StringEquals"], "s3:if-none-match": "*",
                               "s3:object-lock-mode": "COMPLIANCE",
                               "s3:x-amz-server-side-encryption": "AES256",
                               "s3:signatureversion": "AWS4-HMAC-SHA256"},
                            "DateEquals": {"s3:object-lock-retain-until-date": lock_date}}),
                _statement("SameFixedRetentionOnly", "Allow", "s3:PutObjectRetention", own_write,
                           {**guard, "StringEquals": {**guard["StringEquals"], "s3:object-lock-mode": "COMPLIANCE"},
                            "DateEquals": {"s3:object-lock-retain-until-date": lock_date}}),
            ])
            # Identity allowlist, no broad resource-based grant. Explicit
            # denies for outside-key writes/reads also apply if policies drift.
            bucket_stmts.extend([
                _deny(role.title() + "NoOtherBucketActions", None, [b, obj], who,
                      bucket=True, NotAction=exact_actions),
                _deny(role.title() + "NoUnapprovedHistory", "s3:ListBucketVersions", b,
                      {**who, "StringNotEqualsIfExists": {"s3:prefix": read_keys}}, bucket=True),
            ])
        else:
            stmts.extend([
                _deny("NoSimpleDelete", ["s3:DeleteObject"], "*"),
                _deny("NoUnapprovedVersionKey", ["s3:DeleteObjectVersion"], None, NotResource=all_arns),
                _deny("RequireVersionId", ["s3:DeleteObjectVersion"], all_arns, {"Null": {"s3:versionid": "true"}}),
                _statement("ReadExitConfiguration", "Allow", CONFIG_READ, b),
                _statement("DeleteKnownVersionAfterExpiry", "Allow", "s3:DeleteObjectVersion", all_arns,
                           {"Null": {"s3:versionid": "false"}}),
                _statement("DeleteOnlyDedicatedBucketAfterExpiry", "Allow", "s3:DeleteBucket", b),
            ])
            bucket_stmts.extend([
                _deny("ExitNoOtherBucketActions", None, [b, obj], who, bucket=True, NotAction=exact_actions),
                _deny("ExitRequiresVersionId", ["s3:DeleteObjectVersion"], obj,
                      {**who, "Null": {"s3:versionid": "true"}}, bucket=True),
            ])
        bucket_stmts.extend({**s, "Sid": role.title() + s["Sid"]}
                            for s in _actor_deny(arn, start, end, [b, obj], bucket=True))
        role_policies[role] = _policy(stmts)

    # The ordinary role policy cannot know future VersionIds. An exact-version
    # Exit session restriction/manifest and actual policy-chain evidence remain HOLD.
    result = {
        "status": "HOLD", "scope": "OFFLINE_POLICY_CANDIDATE_ONLY", "account": account,
        "bucket": BUCKET, "region": REGION, "management_role_arn": management_role_arn,
        "management_role_id": management_role_id, "exercise_id": exercise_id,
        "authority_epoch_sha256": authority_epoch_sha256, "t0_epoch": t0_epoch,
        "review_cutoff": review, "active_cutoff": active, "retention_cutoff": retention,
        "exit_cutoff": exit_time, "retain_until": lock_date, "source_identity": SOURCE,
        "role_arns": role_arns, "role_session_names": role_sessions, "max_session_duration": 3600,
        "slots": slots, "role_policies": role_policies, "trust_policies": trust_policies,
        "bucket_policy": _policy(bucket_stmts),
        "required_existing_management_permissions_not_to_attach": _policy(management_requirements),
        "unverified": [
            "Private actual Management ARN/RoleId/SourceIdentity enrollment and actual dedicated role IDs; render does not verify account belongs to Recovery.",
            "Management identity/boundary/session policies and SCP/RCP; exact trust/condition behavior including source identity chaining.",
            "Provider exact condition keys (including NotAction in bucket policy), actual IAM policy acceptance/quotas, SSE-S3/conditional writes, fixed timestamp, and inline retention authorization evaluated with actual requests.",
            "Exact-key and out-of-bucket denies are in dedicated role identity policies; the bucket policy adds actor/key-class crossing denies, not a substitute for the complete effective identity policy chain.",
            "ExpectedBucketOwner must be supplied by future harness where supported, with actual identity readback where unsupported. Management plane remains trusted and can alter policies.",
            "Standalone PutObjectRetention cannot be distinguished from inline permission by this renderer; only same mode/date allowed pending independent review.",
            "No multipart exceptions; fresh-empty bucket and absence of incomplete uploads must be affirmed before any writes; actual data-plane rejection still unverified.",
            "Exact GetObjectRetention VersionId and checksum/bytes/size enforced by future approved harness; IAM has no demonstrated checksum algorithm or byte-budget condition.",
            "Exit actual key/version/marker manifest and exact version-id session-policy binding required before issuing any session; base policy alone is not that restriction.",
            "IAM/S3 limits, actual effective policy/readback, role identity, independent request budget, real witness and actual external trust not established.",
            "No AWS service call, runtime authorization, Grant, true supervisor/guest proof, or installation performed.",
        ],
    }
    # Compare compact policy forms to published byte/character quotas before any
    # future approval. Use conservative ASCII byte counts (all generated ASCII).
    if any(len(_canonical(p)) > 10240 for p in role_policies.values()):
        raise ValueError("role inline identity policy exceeds AWS aggregate quota")
    if any(len(_canonical(p)) > 2048 for p in trust_policies.values()):
        raise ValueError("trust policy exceeds AWS default quota")
    if len(_canonical(result["bucket_policy"])) > 20480:
        raise ValueError("bucket policy exceeds AWS quota")
    return result
