"""P1C-9A disposable OS-native one-use write-grant service.

Trusted CI supervisor (its *real kernel peer identity*) authorizes a pending
worker intent. The separate DB service generates 256-bit opaque capabilities;
only an enrolled real app PID + OS process generation may redeem a grant.
No app-generated bearer digest can issue a grant. No production activation.

The in-memory grant registry is deliberately NOT crash-durable: crash moves
the existing P1C6 service into LOCKOUT. Durable replay/result recovery is
explicitly reserved for P1C-9B.
"""
from __future__ import annotations

from contextlib import closing
import os
import secrets
import sqlite3
import sys
import time

from p1c8_base_server import (
    AtomicInviteService, Refused, _authenticated_actor, _sha, _sha256_digest
)
from native_transport import PeerError

ENROLL_SECONDS = 12.0
GRANT_SECONDS = 8.0
SHORT_SECONDS = 0.20
MAX_PENDING = 8
MAX_GRANTS = 12

class WorkerBoundGrantService(AtomicInviteService):
    def __init__(self, root, app, supervisor, service):
        self._pending = {}
        self._grants = {}
        self._consumed = set()
        super().__init__(root, app, supervisor, service)

    def _app_peer(self, identity, pid, generation):
        if (identity != self.app_id or type(pid) is not int or pid <= 0
                or type(generation) is not int or generation <= 0):
            raise Refused("P1C9A_KERNEL_APP_PID_GENERATION_REQUIRED")
        if self.mode != "OPEN":
            raise Refused("P1C9A_FENCED_OR_LOCKOUT")

    def _supervisor_peer(self, identity, pid, generation):
        if (identity != self.supervisor_id or type(pid) is not int or pid <= 0
                or type(generation) is not int or generation <= 0):
            raise Refused("P1C9A_ONLY_NATIVE_TRUSTED_SUPERVISOR")
        if self.mode != "OPEN":
            raise Refused("P1C9A_FENCED_OR_LOCKOUT")

    @staticmethod
    def _strict(packet, keys):
        if set(packet) != keys:
            raise Refused("P1C9A_UNEXPECTED_IPC_FIELDS")

    def dispatch(self, identity, pid, packet, generation):
        op = packet["op"]
        # Only the kernel-verified native supervisor may see the actual
        # disposable service PID for crash-test liveness attestation.
        if op == "status":
            value = super().dispatch(identity, pid, packet, generation)
            if identity == self.supervisor_id and value.get("ok") is True:
                value["value"]["test_service_pid"] = os.getpid()
            return value
        # P1C-8C's bearer-hash write is deliberately prohibited in
        # this new isolated service, even when the app knows the hash.
        if op == "revoke_invite_atomic":
            raise Refused("P1C9A_NO_LEGACY_BEARER_ONLY_WRITE")
        if op not in ("p1c9a_enroll", "p1c9a_issue",
                      "p1c9a_issue_short", "p1c9a_redeem",
                      "p1c9a_grant_status"):
            return super().dispatch(identity, pid, packet, generation)

        if op == "p1c9a_grant_status":
            self._supervisor_peer(identity, pid, generation)
            self._strict(packet, {"op"})
            return {"ok": True, "value": {
                "pending": len(self._pending),
                "issued": len(self._grants),
                "used": len(self._consumed),
                "open": self.mode == "OPEN",
            }}

        if op == "p1c9a_enroll":
            self._app_peer(identity, pid, generation)
            self._strict(packet, {"op", "digest"})
            digest = _sha256_digest(packet["digest"], "P1C9A_BAD_INVITE_DIGEST")
            key = (pid, generation, digest)
            now = time.monotonic()
            if len(self._pending) >= MAX_PENDING or key in self._pending:
                raise Refused("P1C9A_ENROLL_REPLAY_OR_LIMIT")
            self._pending[key] = now + ENROLL_SECONDS
            return {"ok": True, "value": "ENROLLED"}

        if op in ("p1c9a_issue", "p1c9a_issue_short"):
            self._supervisor_peer(identity, pid, generation)
            self._strict(packet, {"op", "digest", "auth_digest"})
            digest = _sha256_digest(packet["digest"], "P1C9A_BAD_INVITE_DIGEST")
            auth = _sha256_digest(packet["auth_digest"],
                                  "P1C9A_BAD_TRUSTED_SESSION")
            now = time.monotonic()
            eligible = [(key, until) for key, until in self._pending.items()
                        if key[2] == digest and until > now]
            if len(eligible) != 1 or len(self._grants) >= MAX_GRANTS:
                raise Refused("P1C9A_NO_UNAMBIGUOUS_LIVE_WORKER_INTENT")
            key, _ = eligible[0]
            with closing(sqlite3.connect(
                    self.db.as_uri() + "?mode=rw", uri=True, timeout=4)) as db:
                actor = _authenticated_actor(db, auth)
                invite = db.execute(
                    "SELECT inviter_user_id,status FROM couple_invites "
                    "WHERE code_hash=?", (digest,)).fetchone()
                if invite is None or invite[0] != actor or invite[1] != "pending":
                    raise Refused("P1C9A_TRUSTED_USER_NOT_PENDING_INVITER")
            token = secrets.token_hex(32)
            token_hash = _sha(token)
            if token_hash in self._grants:
                raise Refused("P1C9A_CAPABILITY_COLLISION")
            # Enrollment was an observed OS-native peer, never an
            # app-provided claim of a PID or generation.
            self._pending.pop(key)
            self._grants[token_hash] = {
                "pid": key[0], "generation": key[1],
                "digest": digest, "actor": actor, "auth_digest": auth,
                "op": "couple.invite.revoke",
                "expires": now + (SHORT_SECONDS if op.endswith("_short")
                                  else GRANT_SECONDS),
                "used": False,
            }
            # Secret travels only to the trusted supervisor; the app
            # receives it in a separate ephemeral test-only handoff.
            return {"ok": True, "value": token}

        self._app_peer(identity, pid, generation)
        self._strict(packet, {"op", "digest", "auth_digest"})
        digest = _sha256_digest(packet["digest"], "P1C9A_BAD_INVITE_DIGEST")
        # For this operation only, the legacy IPC wire field auth_digest
        # carries the opaque 256-bit capability, NOT an auth-session hash.
        # It is strictly validated and NOT used as the service user ID.
        secret = _sha256_digest(packet["auth_digest"], "P1C9A_BAD_CAPABILITY")
        token_hash = _sha(secret)
        grant = self._grants.get(token_hash)
        if grant is None or grant["used"]:
            raise Refused("P1C9A_UNKNOWN_OR_USED_CAPABILITY")
        # Do not consume a legitimate grant for a cross-target probe.
        if (grant["pid"] != pid or grant["generation"] != generation
                or grant["digest"] != digest
                or grant["op"] != "couple.invite.revoke"):
            raise Refused("P1C9A_WORKER_OR_TARGET_BINDING_MISMATCH")
        if time.monotonic() >= grant["expires"]:
            grant["used"] = True
            self._consumed.add(token_hash)
            raise Refused("P1C9A_CAPABILITY_EXPIRED")
        # Consume before the conditional DB update so failures cannot
        # revive authority. Service process handles native IPC serially.
        grant["used"] = True
        self._consumed.add(token_hash)
        return super().dispatch(identity, pid, {
            "op": "revoke_invite_atomic", "digest": digest,
            "auth_digest": grant["auth_digest"],
        }, generation)


def run(argv):
    if len(argv) != 5:
        raise Refused("P1C9A_EXACT_DISPOSABLE_LAB_ARGUMENTS")
    root, app, supervisor, service = argv[1:]
    if sys.platform.startswith("linux"):
        app, supervisor, service = int(app), int(supervisor), None
    elif sys.platform != "win32":
        raise Refused("P1C9A_UNSUPPORTED_OS")
    WorkerBoundGrantService(root, app, supervisor, service).serve()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(run(sys.argv))
    except (Refused, PeerError, sqlite3.Error, OSError, ValueError) as exc:
        print("P1C9A_SERVICE_FAIL=" + str(exc)[:125],
              file=sys.stderr, flush=True)
        raise SystemExit(92)
