"""Read-only original transcript intake for the existing #200 installer.

Verifies actual supplied byte strings and bounded original chronology against
the reviewed fixed command order. It does not execute those commands, grant
authority, assert that recorder coverage was continuous, or infer NO-START from
final state. Independent trusted recorder identity and continuous evidence
review remain HOLD; caller-supplied attestations do not activate the executor.
"""
from authorization import Hold, canonical, digest, hex64, need
from aws_authorization import _object
from aws_install_executor import _fixed_commands
import aws_install_no_start as n

DOMAIN = "CJ_P026_NO_START_ORIGINAL_EVIDENCE_V1"
# A bounded manifest with 65 commands is intentionally larger than MAX_GRANT.
MAX_MANIFEST = 128 * 1024
MAX_TRACE = 16 * 1024 * 1024
TRACE_NAMES = ("dpkg_trigger_original", "systemd_journal_original", "process_socket_trace_original",
               "guard_path_trace_original", "network_rules_route_original", "supervisor_original")
HEADER_FIELDS = {"schema","plan_sha256","window_binding_sha256","boot_id_sha256",
                 "supervisor_sha256","window_start_ns","deadline_ns","interval_start_ns",
                 "interval_end_ns","preflight_sha256","guard_sha256","post_sha256",
                 "trace_sha256","commands"}
COMMAND_FIELDS = {"seq","phase","argv","environment","started_ns","ended_ns","exit",
                  "stdout_sha256","stderr_sha256","stdout_bytes","stderr_bytes"}


def _expected():
    commands = _fixed_commands()
    return tuple(zip(("guard-reload",*("policy" for _ in commands[1:-4]),
                      "simulation","install","disable-exact","post-reload"),commands))


def _canonical_manifest(raw):
    from authorization import json_object
    need(type(raw) is bytes and 0 < len(raw) <= MAX_MANIFEST, "bounded transcript manifest")
    obj = json_object(raw)
    need(set(obj) == HEADER_FIELDS and canonical(obj) == raw, "transcript manifest fields")
    return obj


def verify_originals(*, plan, manifest_raw, expected_manifest_sha256,
                     expected_window_start_ns, expected_deadline_ns, expected_boot_sha256,
                     expected_supervisor_sha256, preflight_raw, guard_raw, post_raw,
                     stdout_stderr, trace_originals):
    """Match actual supplied originals, leave runtime and NO-START acceptance HOLD.

    Expected identity/deadline and manifest digest MUST be received from the
    separately authenticated reviewer/Owner, never a Guest or the transcript.
    No artifact is considered installation authority. Unknown or partial result
    is not acceptable; original evidence is not deleted or rewritten.
    """
    try:
        need(hex64(expected_manifest_sha256) and type(manifest_raw) is bytes
             and digest(manifest_raw) == expected_manifest_sha256, "external transcript pin")
        m = _canonical_manifest(manifest_raw)
        need(type(plan) is n.InstallationPlan and m["schema"] == DOMAIN
             and m["plan_sha256"] == plan.plan_sha256 and m["window_binding_sha256"] == plan.window_binding_sha256
             and hex64(expected_boot_sha256) and m["boot_id_sha256"] == expected_boot_sha256
             and hex64(expected_supervisor_sha256) and m["supervisor_sha256"] == expected_supervisor_sha256,
             "transcript plan/Guest/supervisor drift")
        clocks = (expected_window_start_ns,expected_deadline_ns,m["window_start_ns"],
                  m["deadline_ns"],m["interval_start_ns"],m["interval_end_ns"])
        need(all(type(t) is int for t in clocks) and 0 <= expected_window_start_ns
             == m["window_start_ns"] <= m["interval_start_ns"] < m["interval_end_ns"]
             <= m["deadline_ns"] == expected_deadline_ns, "original interval or deadline drift")
        from authorization import json_object
        for name,raw in (("preflight",preflight_raw),("guard",guard_raw),("post",post_raw)):
            need(type(raw) is bytes and 0 < len(raw) <= MAX_MANIFEST*8
                 and digest(raw) == m[name+"_sha256"] and canonical(json_object(raw)) == raw,
                 "observation original mismatch")
        need(n.prepare_installation(json_object(preflight_raw)) == plan, "preflight plan drift")
        n.review_guard(plan,json_object(guard_raw))
        n.review_post_install(plan,json_object(post_raw))
        need(type(trace_originals) is dict and set(trace_originals) == set(TRACE_NAMES)
             and type(m["trace_sha256"]) is dict and set(m["trace_sha256"]) == set(TRACE_NAMES),
             "continuous evidence source coverage")
        for k in TRACE_NAMES:
            raw = trace_originals[k]
            need(type(raw) is bytes and 0 < len(raw) <= MAX_TRACE
                 and digest(raw) == m["trace_sha256"][k], "trace original missing or mismatched")
        expected = _expected()
        rows = m["commands"]
        need(type(rows) is list and type(stdout_stderr) is tuple
             and len(rows) == len(stdout_stderr) == len(expected), "command coverage")
        end = m["interval_start_ns"]
        for i,(row,(phase,command), pair) in enumerate(zip(rows,expected,stdout_stderr)):
            need(type(row) is dict and set(row) == COMMAND_FIELDS
                 and type(row["seq"]) is int and row["seq"] == i
                 and row["phase"] == phase and row["argv"] == list(command.argv)
                 and row["environment"] == [list(p) for p in command.environment],
                 "command or sequence drift")
            start, finish = row["started_ns"], row["ended_ns"]
            need(type(start) is int and type(finish) is int and end <= start <= finish <= m["interval_end_ns"]
                 and finish-start <= command.timeout_seconds*10**9
                 and type(row["exit"]) is int and row["exit"] == command.expected_exit,
                 "command timeout, overlap or unexpected outcome")
            need(type(pair) is tuple and len(pair) == 2 and all(type(a) is bytes for a in pair)
                 and len(pair[0])+len(pair[1]) <= command.output_limit, "bounded original command bytes")
            for label,raw in zip(("stdout","stderr"),pair):
                need(type(row[label+"_bytes"]) is int and row[label+"_bytes"] == len(raw)
                     and row[label+"_sha256"] == digest(raw), "command original length/hash mismatch")
            end = finish
        return canonical({"schema":"CJ_P026_NO_START_EVIDENCE_BYTES_ONLY_V1",
                          "manifest_sha256":expected_manifest_sha256,
                          "plan_sha256":plan.plan_sha256,"command_count":len(expected),
                          "runtime_authorization":"HOLD","installation_acceptance":"HOLD",
                          "continuous_no_start":"NOT_ESTABLISHED",
                          "grant_consumed":False})
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
        raise Hold("malformed installation evidence; preserve originals; no retry") from None


def activate_live(*args, **kwargs):
    raise Hold("real trusted supervisor and no-start acceptance unavailable")
