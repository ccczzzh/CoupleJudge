"""Offline acquisition contract for fixed read-only Helper queries."""
from authorization import Hold, canonical, digest, hex64, need
from trusted_helper import bound_session, phase_command, SESSION_QUERY, REVISION_QUERY

class ReadOnlySessionCapture:
    """Single-coordinator fixture adapter; no connection or live authority."""
    def __init__(self):
        self._used = False

    def capture(self, target, phase, command, position, ipc, query):
        need(not self._used, "SQL capture already used")
        self._used = True
        try:
            need(position in ("before", "after") and command == phase_command(target, phase),
                 "SQL capture command or phase")
            keys = ("helper_pid", "helper_start", "helper_namespace", "proof_sha256", "command_sha256")
            witness = {k: ipc[k] for k in keys}
            need(type(witness["helper_pid"]) is int and witness["helper_pid"] > 0
                 and type(witness["helper_start"]) is int and witness["helper_start"] > 0
                 and type(witness["helper_namespace"]) is str and witness["helper_namespace"]
                 and ipc.get("kind") == "LOCAL_IPC_PROOF_ONLY"
                 and all(hex64(witness[k]) for k in keys[3:]), "missing Helper evidence")
            need(witness["command_sha256"] == digest(canonical(command)), "Helper command drift")
            expected = command[position + "_revision"]

            def one_row(statement):
                rows = query(statement)
                need(type(rows) in (tuple,list) and len(rows)==1 and type(rows[0]) in (tuple,list),
                     "SQL row cardinality")
                return tuple(rows[0])

            def observe():
                raw = {k: witness[k] for k in keys[:3]}
                raw.update(values=one_row(SESSION_QUERY), revision=expected,
                           container_id=target.container_id, helper_id=target.helper_id,
                           namespace=target.namespace)
                return bound_session(target, raw, witness)

            first = observe()
            if expected is None:
                rows = query(REVISION_QUERY)
                need(type(rows) in (tuple,list) and len(rows)==0, "expected empty revision")
            else:
                need(one_row(REVISION_QUERY)==(expected,), "revision drift")
            need(observe()==first, "session replaced")
            return first
        except Exception:
            raise Hold("offline SQL capture rejected") from None

def activate_live(*args, **kwargs):
    raise Hold("live SQL capture requires separate review and authorization")
