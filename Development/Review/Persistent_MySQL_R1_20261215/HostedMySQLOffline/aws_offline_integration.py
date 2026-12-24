"""Non-activating AWS P0-26 cross-candidate bindings.

No live authorization is implemented. The input records are supplied bytes or
synthetic observations, not independently authenticated AWS/Owner evidence.
This module joins the exact reviewed installation, artifact, source and
per-host observation plan identities. It provides no resource executor.
"""
from authorization import Hold, canonical, digest, json_object, need
from aws_authorization import evaluate_candidate
from aws_engine_adapter import bind_candidate
from aws_install_no_start import prepare_installation
from aws_mysql_identity import plan_aws_mysql_branch


def assemble_review(*, request_raw, expected_pins_raw, review_raw, owner_raw,
                    source_generation, recovery_generation, backend_bytes,
                    manifest_raw, config_raw, source_install_evidence,
                    recovery_install_evidence, now, monotonic_ns):
    """Compare the plans from the same pinned request, never activate them.

    Installation evidence describes two future preflight plans, not executed
    installs or authenticated host observations. The request must pin both
    plans separately and their shared installation manifest. The Engine
    adapter checks the immutable backend bytes; the migration plan checks its
    historical branch pin without invoking either existing migration entry.
    """
    try:
        candidate = evaluate_candidate(
            request_raw, expected_pins_raw=expected_pins_raw,
            review_raw=review_raw, owner_raw=owner_raw,
            now=now, monotonic_ns=monotonic_ns)
        p = candidate.pins
        source_install = prepare_installation(source_install_evidence)
        recovery_install = prepare_installation(recovery_install_evidence)
        need(source_install.window_binding_sha256 != recovery_install.window_binding_sha256
             and source_install.preflight_sha256 != recovery_install.preflight_sha256
             and source_install.plan_sha256 != recovery_install.plan_sha256,
             "AWS install preflight pair aliases")
        need(source_install_evidence["capture_sha256"] != recovery_install_evidence["capture_sha256"],
             "AWS install capture aliases")
        for role, install in (("source", source_install), ("recovery", recovery_install)):
            need(install.installation_manifest_sha256 == p["installation_manifest_sha256"]
                 and install.plan_sha256 == p[role+"_install_plan_sha256"]
                 and install.installation_status == "HOLD"
                 and install.runtime_authorization == "HOLD"
                 and install.execution_status == "NOT_EXECUTED", "AWS install plan binding")
        engine = bind_candidate(candidate, source_generation=source_generation,
                                recovery_generation=recovery_generation,
                                backend_bytes=backend_bytes, now=now,
                                monotonic_ns=monotonic_ns)
        need(engine.runtime_authorization == "HOLD" and engine.phase == "NOT_EXECUTED"
             and engine.allocation_provenance == "NOT_ESTABLISHED"
             and engine.request_sha256 == candidate.request_sha256
             and engine.once_key == candidate.once_key
             and engine.backend_sha256 == p["backend_sha256"]
             and engine.deadline_ns <= candidate.deadline_ns,
             "AWS engine plan binding")
        branches = []
        for role, phase, host in (("S", "0009", engine.source), ("T", "0010", engine.recovery)):
            raw = plan_aws_mysql_branch(
                manifest_raw, config_raw, image_archive_sha256=p["mysql_archive_sha256"],
                source_sha=p["source_sha"], backend_sha256=p["backend_sha256"],
                role=role, phase=phase)
            plan = json_object(raw)
            artifact = plan["artifact"]
            need(all(artifact[k] == p[k] for k in ("image_manifest", "image_config", "mysql_archive_sha256"))
                 and plan["source_sha"] == p["source_sha"]
                 and plan["backend_sha256"] == engine.backend_sha256
                 and plan["expected_after_revision"] == host.phase_revision
                 and plan["role"] == role and plan["phase"] == phase
                 and plan["runtime_authorization"] == "HOLD"
                 and plan["migration_execution"] == "NOT_EXECUTED", "AWS MySQL plan binding")
            branches.append(digest(raw))
        return canonical({
            "kind": "CJ_P026_AWS_OFFLINE_INTEGRATION_ONLY_V1",
            "request_sha256": candidate.request_sha256,
            "once_key": candidate.once_key,
            "engine_binding_sha256": engine.binding_sha256,
            "installation_manifest_sha256": p["installation_manifest_sha256"],
            "source_install_plan_sha256": source_install.plan_sha256,
            "recovery_install_plan_sha256": recovery_install.plan_sha256,
            "source_mysql_plan_sha256": branches[0],
            "recovery_mysql_plan_sha256": branches[1],
            "backend_sha256": engine.backend_sha256,
            "runtime_authorization": "HOLD",
            "installation_status": "HOLD",
            "allocation_provenance": "NOT_ESTABLISHED",
            "migration_execution": "NOT_EXECUTED",
            "phase": "NOT_EXECUTED",
        })
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError, RecursionError):
        raise Hold("malformed AWS offline integration evidence") from None


def activate_live(*args, **kwargs):
    raise Hold("AWS offline integration only; no live install, authorization, Engine or migration")
