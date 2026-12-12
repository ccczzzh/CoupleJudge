"""F06 isolated synthetic boundary. No native scope or runtime entry point.

Issuer owns the policy, private directory FD and spawned observer handle.
Only a trusted observer may supply the launch channel and watchdog result.
Same-UID fixtures cannot establish a protected host or distinct OS accounts.
"""
import array
import hashlib
import json
import os
import select
import socket
import stat
import struct
import time
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, utils

SCOPE = "B53/F06/R33/synthetic"
CREDENTIALS = struct.Struct("iII")
SUCCESS = dict(reason="child_exit", exitcode=0, worker_dead=True, armed=1, completed=1)


def require(ok):
    if not ok:
        raise PermissionError("F06 boundary denied")


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(data):
    return hashlib.sha256(data).hexdigest().upper()


def verify(key, message, signature):
    # PR75 ECDsa.VerifyData uses P1363 r||s.
    require(isinstance(key, ec.EllipticCurvePublicKey)
            and isinstance(key.curve, ec.SECP256R1) and len(signature) == 64)
    r, s = (int.from_bytes(part, "big") for part in (signature[:32], signature[32:]))
    key.verify(utils.encode_dss_signature(r, s), message, ec.ECDSA(hashes.SHA256()))


@dataclass(frozen=True)
class Approval:
    ident: UUID
    owner: str
    scope: str
    manifest: str
    start: int
    end: int

    def payload(self):
        # GrantIssuer.cs BinaryWriter format, restricted to short strings.
        def field(value):
            raw = value.encode()
            require(0 < len(raw) < 128)
            return bytes([len(raw)]) + raw
        return (field("BTWN/B53/F06/R33/approval/v1") + self.ident.bytes_le
                + field(self.owner) + field(self.scope) + field(self.manifest)
                + struct.pack("<qq", self.start, self.end))


@dataclass(frozen=True)
class Policy:
    owner: str
    owner_key: object
    builder_key: object
    observer_key: object
    observer_uid: int
    worker_uid: int
    manifest: str

    def check(self, approval, signature, build_signature, snapshot):
        # snapshot is issuer-measured, never parsed from the requesting peer.
        keys = (self.owner_key, self.builder_key, self.observer_key)
        require(len({k.public_numbers() for k in keys}) == 3)
        require(approval.ident.int and approval.owner == self.owner and approval.scope == SCOPE)
        require(approval.start <= time.time() < approval.end)
        verify(self.builder_key, snapshot, build_signature)
        require(self.manifest == approval.manifest == digest(snapshot))
        verify(self.owner_key, approval.payload(), signature)


def measure(candidate, governance, inputs):
    """Trusted, immutable fixture bytes only. No Linux production build policy."""
    require(set(inputs) == {"source", "recipe", "toolchain", "registry", "governance",
                            "issuer", "controller", "observer", "report_schema"})
    require(all(type(v) is bytes and v for v in inputs.values()))
    for commit in (candidate, governance):
        require(len(commit) == 40 and bytes.fromhex(commit).hex() == commit)
    return encode([SCOPE, candidate, governance, {k: digest(v) for k, v in inputs.items()}])


def record(directory, approval, phase, data):
    info = os.fstat(directory)
    require(os.geteuid() != 0 and stat.S_ISDIR(info.st_mode)
            and info.st_uid == os.geteuid() and stat.S_IMODE(info.st_mode) == 0o700)
    name = approval.ident.hex + "." + phase
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW
    # Never roll back an incomplete reservation, even after a crash.
    with os.fdopen(os.open(name, flags, 0o600, dir_fd=directory), "wb") as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    os.fsync(directory)


def generation(pid):
    fields = Path(f"/proc/{pid}/stat").read_bytes().rsplit(b") ", 1)[1].split()
    return int(fields[1]), int(fields[19])


@contextmanager
def held(pid, parent, uid):
    fd = os.pidfd_open(pid)
    try:
        ppid, start = generation(pid)
        require(pid > 0 and ppid == parent and start > 0
                and os.stat(f"/proc/{pid}").st_uid == uid)
        yield fd, start
    finally:
        os.close(fd)


def remaining(deadline):
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError
    return left


def redeem(conn, worker, uid, handles, deadline, challenge):
    require(conn.family == socket.AF_UNIX and conn.type == socket.SOCK_SEQPACKET)
    raw = conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, CREDENTIALS.size)
    require(CREDENTIALS.unpack(raw)[:2] == (worker, uid))
    conn.setsockopt(socket.SOL_SOCKET, socket.SO_PASSCRED, 1)
    conn.settimeout(remaining(deadline))
    conn.sendall(challenge)
    conn.settimeout(remaining(deadline))
    data, ancillary, flags, _ = conn.recvmsg(
        32, socket.CMSG_SPACE(CREDENTIALS.size), socket.MSG_CMSG_CLOEXEC)
    # Reject descriptor passing, including truncated control messages.
    for level, kind, payload in ancillary:
        if (level, kind) == (socket.SOL_SOCKET, socket.SCM_RIGHTS):
            for fd in array.array("i", payload):
                os.close(fd)
    flags &= ~socket.MSG_CMSG_CLOEXEC
    require(not flags and data == challenge and len(ancillary) == 1)
    level, kind, creds = ancillary[0]
    require((level, kind) == (socket.SOL_SOCKET, socket.SCM_CREDENTIALS)
            and CREDENTIALS.unpack(creds)[:2] == (worker, uid))
    require(not select.select(handles, [], [], 0)[0])


@contextmanager
def reap(observer):
    try:
        yield
    finally:
        if observer.is_alive():
            observer.kill()
        observer.join(2)
        require(not observer.is_alive())


def issue(policy, approval, signature, build_signature, read_snapshot, directory,
          observer, channel, listener, timeout=5):
    """Called by the trusted launcher with its own child Process and private pipe."""
    def check():
        policy.check(approval, signature, build_signature, read_snapshot())
        remaining(deadline)

    def receive():
        channel.settimeout(remaining(deadline))
        packet = channel.recv(1025)
        require(0 < len(packet) <= 1024)
        return packet

    with reap(observer), held(observer.pid, os.getpid(), policy.observer_uid) as (obs_fd, obs_start):
        require(0 < timeout <= 10 and observer.is_alive())
        deadline = time.monotonic() + timeout
        check()
        worker = int(receive())
        with held(worker, observer.pid, policy.worker_uid) as (child_fd, child_start):
            launch = [digest(approval.payload()), observer.pid, obs_start, worker, child_start,
                      os.urandom(32).hex()]
            channel.settimeout(remaining(deadline))
            channel.sendall(encode(launch))
            attestation = receive()
            verify(policy.observer_key, encode(["launch", launch]), attestation)
            check()
            record(directory, approval, "issued", encode([launch, attestation.hex()]))
            listener.settimeout(remaining(deadline))
            with listener.accept()[0] as conn:
                handles = [obs_fd, child_fd]
                redeem(conn, worker, policy.worker_uid, handles, deadline, os.urandom(32))
                check()
                record(directory, approval, "consumed", encode(launch))
                check()
                require(not select.select(handles, [], [], 0)[0])
                conn.settimeout(remaining(deadline))
                conn.sendall(b"ok")
            proof = receive()
            require(select.select([child_fd], [], [], 0)[0])
        observer.join(remaining(deadline))
        require(observer.exitcode == 0)
        report = encode([launch, SUCCESS])
        verify(policy.observer_key, report, proof)
        check()
        record(directory, approval, "audit", encode([report.hex(), proof.hex(),
                                                    signature.hex(), build_signature.hex()]))
        remaining(deadline)
        return report


def observe(supervise, target, args, channel, sign):
    """Observer process only. Supervisor owns and reaps the single worker."""
    launch = None

    def started(pid):
        nonlocal launch
        worker_fd = os.pidfd_open(pid)
        stack.callback(os.close, worker_fd)
        channel.settimeout(5)
        channel.sendall(str(pid).encode())
        packet = channel.recv(1024)
        if not packet:
            return
        launch = json.loads(packet)
        require(launch[1:5] == [os.getpid(), generation(os.getpid())[1], pid, generation(pid)[1]])
        require(not select.select([worker_fd], [], [], 0)[0])
        channel.sendall(sign(encode(["launch", launch])))

    with ExitStack() as stack:
        result = supervise(target, args, on_start=started, lifetime=6)
    if launch is not None:
        channel.sendall(sign(encode([launch, result])))
