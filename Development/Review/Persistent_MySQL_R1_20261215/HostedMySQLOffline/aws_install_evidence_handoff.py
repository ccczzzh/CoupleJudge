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
import aws_guest_readback as guest

DOMAIN = "CJ_P026_NO_START_ORIGINAL_EVIDENCE_V1"
# A bounded manifest with 65 commands is intentionally larger than MAX_GRANT.
MAX_MANIFEST = 128 * 1024
MAX_TRACE = 16 * 1024 * 1024
TRACE_NAMES = ("dpkg_trigger_original", "systemd_journal_original", "process_socket_trace_original",
               "guard_path_trace_original", "network_rules_route_original", "supervisor_original")
HEADER_FIELDS = {"schema","plan_sha256","window_binding_sha256","boot_id_sha256",
                 "supervisor_sha256","window_start_ns","deadline_ns","interval_start_ns",
                 "interval_end_ns","preflight_sha256","guard_sha256","post_sha256",
                 "trace_sha256","commands","guest_capture_sha256"}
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


# Exact #203 receipt schema, including failure status and original window times.
CAPTURE_FIELDS = {"schema","guest","boot_id_sha256","window_binding_sha256","deadline_ns",
                  "capture_started_ns","capture_ended_ns","command_results","inventory","paths",
                  "helpers_and_triggers","status","runtime_authorization",
                  "complete_dependency_closure","trusted_supervisor"}
RECEIPT_FIELDS = {"label","argv","started_ns","ended_ns","exit","status","stdout","stderr"}
MAX_CAPTURE = len(guest.COMMANDS)*(4*((guest.MAX_RAW+2)//3)+4096)+MAX_MANIFEST*8


def _bind_guest_capture(raw, expected_sha, pre, m, plan):
    """Verify one exact #203 original, never synthesize missing observations."""
    from authorization import json_object
    need(type(raw) is bytes and 0 < len(raw) <= MAX_CAPTURE and hex64(expected_sha)
         and digest(raw) == expected_sha == pre["capture_sha256"] == m["guest_capture_sha256"],
         "independently pinned Guest capture mismatch")
    cap = json_object(raw)
    need(set(cap) == CAPTURE_FIELDS and canonical(cap) == raw
         and cap["schema"] == guest.CAPTURE_DOMAIN and cap["status"] == "COMPLETE_READBACK"
         and cap["runtime_authorization"] == "HOLD"
         and cap["trusted_supervisor"] == cap["complete_dependency_closure"] == "NOT_ESTABLISHED"
         and cap["guest"] == pre["guest"]
         and cap["boot_id_sha256"] == m["boot_id_sha256"]
         and cap["window_binding_sha256"] == pre["window_binding_sha256"] == plan.window_binding_sha256
         and type(cap["deadline_ns"]) is int and cap["deadline_ns"] == m["deadline_ns"],
         "capture schema/status/Guest/window drift")
    start, end = cap["capture_started_ns"], cap["capture_ended_ns"]
    need(type(start) is int and type(end) is int
         and m["window_start_ns"] <= start <= end <= m["interval_start_ns"]
         and end < cap["deadline_ns"], "capture outside original pre-install window")
    rows = cap["command_results"]
    need(type(rows) is list and len(rows) == len(guest.COMMANDS), "capture command coverage")
    previous = start
    observed = {}
    for row,(label,argv) in zip(rows,guest.COMMANDS):
        need(type(row) is dict and set(row) == RECEIPT_FIELDS and row["label"] == label
             and row["argv"] == list(argv) and row["status"] == "COMPLETE_READBACK"
             and type(row["exit"]) is int and row["exit"] == 0
             and type(row["started_ns"]) is int and type(row["ended_ns"]) is int
             and previous <= row["started_ns"] <= row["ended_ns"] <= end
             and row["ended_ns"]-row["started_ns"] <= 15_000_000_000,
             "invalid or incomplete Guest command receipt")
        stdout, stderr = guest.decode_receipt_output(row)
        need(not stderr, "Guest command stderr")
        observed[label] = stdout
        previous = row["ended_ns"]
    need(guest._inventory(observed["inventory"]) == cap["inventory"] == pre["inventory"],
         "inventory not derived from original command")
    need(not observed["audit"].strip() and not observed["jobs"].strip(),
         "audit or jobs not empty")
    for unit in n.UNITS:
        lines = observed[unit].decode("utf-8","strict").splitlines()
        pairs = [line.split("=",1) for line in lines]
        need(all(len(pair) == 2 for pair in pairs) and len({pair[0] for pair in pairs}) == len(pairs),
             "invalid unit observation")
        values = dict(pairs)
        need(values.get("LoadState") == pre["units"][unit]["load"]
             and values.get("ActiveState") == pre["units"][unit]["active"]
             and pre["units"][unit]["pending_jobs"] == 0,
             "unit observation not derived from capture")
    need(type(cap["paths"]) is dict and set(cap["paths"]) == set(pre["paths"])
         and all(cap["paths"][p] == {"kind":"absent-lstat"} and pre["paths"][p] == "ABSENT_LSTAT"
                 for p in pre["paths"]), "path observation not derived from capture")
    files = cap["helpers_and_triggers"]
    need(type(files) is dict and set(files) == set(pre["helpers"]) | set(pre["trigger_hashes"]),
         "helper/trigger coverage mismatch")
    for path,row in files.items():
        need(type(row) is dict and set(row) == {"kind","uid","gid","mode","nlink","sha256"}
             and row["kind"] == "regular" and type(row["uid"]) is int and row["uid"] == 0
             and type(row["gid"]) is int and type(row["mode"]) is int and row["mode"] & 0o022 == 0
             and type(row["nlink"]) is int and row["nlink"] > 0 and hex64(row["sha256"]),
             "unsafe captured helper/trigger")
        if path in pre["helpers"]:
            need({k:row[k] for k in pre["helpers"][path]} == pre["helpers"][path],
                 "helper observation not derived from capture")
        else:
            need(row["sha256"] == pre["trigger_hashes"][path],
                 "trigger observation not derived from capture")


def verify_originals(*, plan, manifest_raw, expected_manifest_sha256,
                     expected_window_start_ns, expected_deadline_ns, expected_boot_sha256,
                     expected_supervisor_sha256, guest_capture_raw, expected_guest_capture_sha256,
                     preflight_raw, guard_raw, post_raw,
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
        pre = json_object(preflight_raw)
        need(n.prepare_installation(pre) == plan, "preflight plan drift")
        _bind_guest_capture(guest_capture_raw, expected_guest_capture_sha256, pre, m, plan)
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
                          "guest_capture_sha256":expected_guest_capture_sha256,
                          "plan_sha256":plan.plan_sha256,"command_count":len(expected),
                          "runtime_authorization":"HOLD","installation_acceptance":"HOLD",
                          "continuous_no_start":"NOT_ESTABLISHED",
                          "grant_consumed":False})
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
        raise Hold("malformed installation evidence; preserve originals; no retry") from None


def activate_live(*args, **kwargs):
    raise Hold("real trusted supervisor and no-start acceptance unavailable")
