"""Review-only composition of existing AWS offline candidates and a local ledger.

The only write is the separately pinned coordinator review marker after exact
signature/evidence verification and existing installation, Engine and MySQL
planning checks. No installed/activated services, actual Grant, live Engine,
AWS, database, credential or runtime operation is implemented. Test callers
use synthetic trust policies, keys and private temporary ledger directories.
"""
from authorization import Hold, canonical, digest, json_object, hex64, need
from aws_signature_verifier import verify_candidate
from aws_offline_integration import assemble_review
from aws_once_ledger import reserve_candidate, OfflineOnceReceipt, RECORD_DOMAIN


def _snapshot(verification):
    # Keep the same immutable document/evidence bytes and exact supplied clock
    # inputs for preflight, integration and the signature recheck before reserve.
    need(type(verification) is dict, "AWS signed composition input shape")
    v = dict(verification)
    need(type(v["signatures"]) is dict and type(v["host_evidence"]) is dict
         and all(type(row) is dict for row in v["host_evidence"].values()),
         "AWS signed evidence shape")
    v["signatures"] = dict(v["signatures"])
    v["host_evidence"] = {k:dict(row) for k,row in v["host_evidence"].items()}
    return v


def prepare_and_reserve(*, verification, ledger_anchor_raw, source_generation, recovery_generation,
                        backend_bytes, manifest_raw, config_raw, source_install_evidence,
                        recovery_install_evidence):
    """Review the entire pinned bundle BEFORE writing one offline attempt marker.

    The existing #196 integration is reused unchanged. A signature comparison,
    reviewed plan, and durable marker remain separate evidence layers. No
    callable live action or executable lease is returned; a failed post-marker
    identity comparison is UNKNOWN_NO_RETRY, not permission to repeat.
    """
    attempted = False
    try:
        v = _snapshot(verification)
        s = verify_candidate(**v)
        c = s.candidate
        need(s.runtime_authorization == "HOLD" and s.consumed is False and c.consumed is False,
             "AWS signed comparison is not a lease")
        need(type(ledger_anchor_raw) is bytes and digest(ledger_anchor_raw) == s.ledger_anchor_sha256,
             "AWS signed ledger anchor mismatch")
        assembled = assemble_review(
            request_raw=v["request_raw"], expected_pins_raw=v["expected_pins_raw"],
            review_raw=v["review_raw"], owner_raw=v["owner_raw"], now=v["now"],
            monotonic_ns=v["monotonic_ns"], source_generation=source_generation,
            recovery_generation=recovery_generation, backend_bytes=backend_bytes,
            manifest_raw=manifest_raw, config_raw=config_raw,
            source_install_evidence=source_install_evidence,
            recovery_install_evidence=recovery_install_evidence)
        p = json_object(assembled)
        need(p["kind"] == "CJ_P026_AWS_OFFLINE_INTEGRATION_ONLY_V1"
             and p["request_sha256"] == c.request_sha256 and p["once_key"] == c.once_key
             and p["runtime_authorization"] == "HOLD" and p["installation_status"] == "HOLD"
             and p["allocation_provenance"] == "NOT_ESTABLISHED"
             and p["migration_execution"] == p["phase"] == "NOT_EXECUTED",
             "AWS existing integration must remain offline")
        context = digest(assembled)
        attempted = True
        receipt = reserve_candidate(verification=v,ledger_anchor_raw=ledger_anchor_raw,
                                    review_context_sha256=context)
        need(type(receipt) is OfflineOnceReceipt and receipt.kind == RECORD_DOMAIN
             and receipt.runtime_authorization == "HOLD" and receipt.consumed is False
             and receipt.reservation == "OFFLINE_MARKER_DURABLY_WRITTEN"
             and receipt.request_sha256 == c.request_sha256 and receipt.once_key == c.once_key
             and receipt.ledger_anchor_sha256 == s.ledger_anchor_sha256
             and receipt.signature_binding_sha256 == s.signature_binding_sha256
             and receipt.review_context_sha256 == context and hex64(receipt.record_sha256),
             "AWS offline attempt record drift")
        return canonical({"kind":"CJ_P026_AWS_SIGNED_OFFLINE_COMPOSITION_ONLY_V1",
            "request_sha256":c.request_sha256,"once_key":c.once_key,
            "policy_sha256":s.policy_sha256,"signature_binding_sha256":s.signature_binding_sha256,
            "ledger_anchor_sha256":s.ledger_anchor_sha256,"integration_sha256":context,
            "offline_record_sha256":receipt.record_sha256,"reservation":receipt.reservation,
            "runtime_authorization":"HOLD","installation_status":"HOLD",
            "allocation_provenance":"NOT_ESTABLISHED","migration_execution":"NOT_EXECUTED",
            "phase":"NOT_EXECUTED","grant_consumed":False})
    except Hold:
        if attempted:
            raise Hold("AWS offline reservation failed or uncertain; UNKNOWN_NO_RETRY; preserve and quarantine") from None
        raise
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError, RecursionError):
        if attempted:
            raise Hold("AWS post-reservation result unavailable; UNKNOWN_NO_RETRY; preserve and quarantine") from None
        raise Hold("malformed AWS signed offline composition") from None


def activate_live(*_args, **_kwargs):
    raise Hold("AWS signed offline composition cannot activate a Grant, Engine, install or migration")
