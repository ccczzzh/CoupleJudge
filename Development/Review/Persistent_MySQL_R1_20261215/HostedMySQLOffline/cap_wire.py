"""Candidate S3-A SDK transport material; live ingress deliberately closed.

The concrete adapter below is supplied for source review, not execution.
A before-send hook is only a local attempt guard, not independent proof of a
network send. Actual externally authenticated credential custody, direct
response/HTTP capture and byte metering must be verified before opening ingress.
No default credential chain, no live entry and no credentials in evidence.
"""
import re
from urllib.parse import urlsplit
from cap_witness import Reply, Halt, request_digest, BODY_MAX, TRANSFER_MAX
from cap_policy import render_bundle

REGION = "eu-west-2"
ENDPOINT = "https://s3.eu-west-2.amazonaws.com"
OPS = {"PutObject": ("put_object", "PUT"),
       "ListObjectVersions": ("list_object_versions", "GET"),
       "GetObject": ("get_object", "GET"),
       "GetObjectRetention": ("get_object_retention", "GET"),
       "DeleteObject": ("delete_object", "DELETE")}
# Exactly the witness operations; setup/exit are handled under separate
# approved management/exit paths and not by this data-plane adapter.

def _trusted_live_ingress():
    raise Halt("HOLD: actual authenticated wire transport and execution approval absent")

def sdk_config_material():
    return {"region_name": REGION, "signature_version": "s3v4",
            "retries": {"mode": "standard", "total_max_attempts": 1},
            "connect_timeout": 5, "read_timeout": 10,
            "s3": {"addressing_style": "path"}}

def validate_request(bundle, actor, service, operation, params):
    exact = render_bundle(**{k:bundle[k] for k in (
        "account", "management_role_arn", "management_role_id", "exercise_id",
        "authority_epoch_sha256", "t0_epoch")})
    if exact != bundle or actor not in ("coordinator", "supervisor") or service != "s3":
        raise Halt("invalid bundle/actor/service")
    if operation not in OPS or type(params) is not dict:
        raise Halt("unsupported capability operation")
    common = {"Bucket","ExpectedBucketOwner"}
    keys = {k for pair in bundle["slots"].values() for k in pair.values()}
    if params.get("Bucket") != bundle["bucket"] or params.get("ExpectedBucketOwner") != bundle["account"]:
        raise Halt("bucket owner mismatch")
    if operation == "ListObjectVersions":
        if (not common | {"Prefix","MaxKeys"} <= set(params)
                or set(params) - (common | {"Prefix","MaxKeys","KeyMarker","VersionIdMarker"})
                or params["Prefix"] not in keys or params["MaxKeys"] != 1000):
            raise Halt("history request scope")
    else:
        if not common | {"Key"} <= set(params) or params["Key"] not in keys:
            raise Halt("object key outside manifest")
        if operation == "PutObject":
            allowed = common | {"Key","Body","IfNoneMatch","ObjectLockMode","ObjectLockRetainUntilDate",
                                "ChecksumAlgorithm","ChecksumSHA256","StorageClass","ServerSideEncryption"}
            if set(params) - allowed or type(params.get("Body")) is not bytes or len(params["Body"]) > BODY_MAX:
                raise Halt("PUT request shape/bound")
            # Negative request probes may omit or alter headers, but cannot
            # request later lock dates, legal hold, copying or arbitrary data.
            date = params.get("ObjectLockRetainUntilDate")
            if date is not None and int(date.timestamp()) > bundle["retention_cutoff"]:
                raise Halt("retention exceeds fixed cutoff")
            if params.get("ObjectLockMode") not in (None,"COMPLIANCE","GOVERNANCE"):
                raise Halt("lock mode invalid")
        elif operation == "DeleteObject":
            if set(params) - (common | {"Key","VersionId"}) or params["Key"] != bundle["slots"]["P"]["reservation"]:
                raise Halt("only P deletion probe")
        else:
            allowed = common | {"Key","VersionId"} | ({"ChecksumMode"} if operation == "GetObject" else set())
            if set(params) != allowed or not params.get("VersionId"):
                raise Halt("exact-version read required")
    return request_digest(service,operation,params)

def validate_origin(url, verb, bucket, operation):
    q = urlsplit(url)
    if (q.scheme != "https" or q.hostname != "s3.eu-west-2.amazonaws.com" or q.port is not None
            or q.username is not None or q.password is not None or verb != OPS[operation][1]
            or not (q.path == "/" + bucket or q.path.startswith("/" + bucket + "/"))):
        raise Halt("endpoint/path/verb drift")

def _response_projection(op, response):
    # Only allowed fields, not SDK raw logs/URL/headers.
    if op == "PutObject":
        return {k:response[k] for k in ("VersionId","ChecksumSHA256") if k in response}
    if op == "GetObject":
        if type(response.get("ContentLength")) is not int or not 0 <= response["ContentLength"] <= BODY_MAX:
            raise Halt("response size exceeds cap")
        stream = response["Body"]
        try:
            raw = stream.read(BODY_MAX + 1)
        finally:
            stream.close()
        if type(raw) is not bytes or len(raw) != response["ContentLength"]:
            raise Halt("short or excess response")
        return {**{k:response[k] for k in ("VersionId","ChecksumSHA256","ContentLength","ServerSideEncryption")},
                "Body":raw}
    if op == "GetObjectRetention":
        ret = response["Retention"]
        return {"Retention":{"Mode":ret["Mode"],"RetainUntilDate":ret["RetainUntilDate"]}}
    if op == "ListObjectVersions":
        result = {"IsTruncated":response["IsTruncated"]}
        for name in ("Versions","DeleteMarkers"):
            result[name] = [{k:item[k] for k in ("Key","VersionId","IsLatest")}
                            for item in response.get(name,[])]
        for name in ("NextKeyMarker","NextVersionIdMarker"):
            if name in response: result[name]=response[name]
        return result
    if op == "DeleteObject":
        return {k:response[k] for k in ("VersionId","DeleteMarker") if k in response}
    raise Halt("unsupported projection")

class S3WireCandidate:
    """Future explicit-credential driver. All ingress currently raises HOLD.

    observer must provide independent actual HTTP send and transferred-byte
    evidence for this exact request, including direct ACK. No synthetic fallback.
    """
    def __init__(self, bundle, credential_supplier, check_actor, observer):
        _trusted_live_ingress()
        self.bundle = bundle
        self.credential_supplier = credential_supplier
        self.check_actor = check_actor
        self.observer = observer

    def __call__(self, actor, service, operation, params):
        _trusted_live_ingress()
        pin = validate_request(self.bundle, actor, service, operation, params)
        actor_evidence = self.check_actor(actor)
        if not isinstance(actor_evidence,str) or not re.fullmatch(r"[a-f0-9]{64}",actor_evidence):
            raise Halt("identity pin absent")
        # Import only after the real guard; actual SDK version and provider must
        # separately be pinned and checked. Absent dependency is a hard stop.
        import boto3
        from botocore.config import Config
        from botocore.exceptions import ClientError
        creds = self.credential_supplier(actor)
        if type(creds) is not dict or set(creds) != {"AccessKeyId","SecretAccessKey","SessionToken"} or any(
                type(v) is not str or not v for v in creds.values()):
            raise Halt("explicit temporary credentials absent")
        session = boto3.session.Session(aws_access_key_id=creds["AccessKeyId"],
            aws_secret_access_key=creds["SecretAccessKey"], aws_session_token=creds["SessionToken"],
            region_name=REGION)
        client = session.client("s3", region_name=REGION, endpoint_url=ENDPOINT,
                                config=Config(**sdk_config_material()))
        if client.meta.config.retries.get("total_max_attempts") != 1:
            raise Halt("SDK retry config drift")
        observed_sends = 0
        def before_send(request, **_):
            nonlocal observed_sends
            observed_sends += 1
            if observed_sends != 1:
                raise Halt("second SDK send blocked")
            validate_origin(request.url, request.method, self.bundle["bucket"], operation)
        client.meta.events.register("before-send.s3." + operation, before_send)
        try:
            try:
                response = getattr(client, OPS[operation][0])(**params)
                rd = _response_projection(operation,response)
            except ClientError as exc:
                response = exc.response
                rd = {}  # no error-message or credential output
            except Exception:
                raise Halt("provider outcome unknown; no retry") from None
            meta = response["ResponseMetadata"]
            if observed_sends != 1 or meta.get("RetryAttempts") != 0:
                raise Halt("SDK attempt count not one")
            e = self.observer(actor, operation, pin, meta["RequestId"])
            if (type(e) is not dict or set(e) != {"request_sha256","actual_http_sends","transfer_bytes","direct_ack","response_original_sha256"}
                    or e["request_sha256"] != pin or not isinstance(e["response_original_sha256"],str)
                    or not re.fullmatch(r"[a-f0-9]{64}",e["response_original_sha256"])
                    or type(e["actual_http_sends"]) is not int
                    or e["actual_http_sends"] != 1 or type(e["transfer_bytes"]) is not int
                    or not 0 <= e["transfer_bytes"] <= TRANSFER_MAX or e["direct_ack"] is not True):
                raise Halt("independent wire original evidence missing")
            if self.check_actor(actor) != actor_evidence:
                raise Halt("actor changed")
            return Reply(meta["HTTPStatusCode"],meta["RequestId"],e["actual_http_sends"],
                         pin,actor_evidence,e["transfer_bytes"],rd,True,e["response_original_sha256"])
        finally:
            client.close()

def activate_live(*args, **kwargs):
    _trusted_live_ingress()

if __name__ == "__main__":
    print("HOLD: live adapter not activated.")
    raise SystemExit(1)
