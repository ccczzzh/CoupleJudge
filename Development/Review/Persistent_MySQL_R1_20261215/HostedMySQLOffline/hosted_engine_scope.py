"""Review-only hosted writer boundary; no calls from any runtime entry point.

Threat boundary: a dedicated hosted VM with trusted host root, kernel and
one reviewed supervisor. A mount namespace and root-only socket exclude
ordinary processes; they cannot exclude malicious host root or prove Engine
transactions atomic. Reuse authorization.consume_verified's durable marker.
No automatic recovery/cleanup after uncertain mount or Engine results.
"""
from contextlib import contextmanager
import os
from pathlib import Path
import re
import socket
import stat
import subprocess
import time

from authorization import Hold, STAGE, canonical, hex64, need
from engine_identity import _bind_launched_peer, _pinned_linux_process, observe_endpoint
from trusted_helper import process_start
from transport import BoundTransport, _generation_shape, open_peer


def _mounts(text):
    rows = []
    for line in text.splitlines():
        fields = line.split()
        sep = fields.index("-")
        need(sep >= 6 and len(fields) == sep + 4, "mountinfo shape")
        rows.append((fields[3], fields[4], set(fields[5].split(",")),
                     fields[6:sep], fields[sep + 1], fields[sep + 2]))
    return rows


def _private_cover(rows, target):
    covers = [r for r in rows if target == r[1] or target.startswith(r[1].rstrip("/") + "/")]
    need(bool(covers), "mount ancestor unavailable")
    longest = max(len(r[1]) for r in covers)
    matches = [r for r in covers if len(r[1]) == longest]
    need(len(matches) == 1 and not matches[0][3], "mount propagation not private or ambiguous")
    return matches[0]


def _verify_mount(rows, target, source):
    m = _private_cover(rows, target)
    need(m[0] == "/" and m[1] == target and m[4:] == ("tmpfs", source)
         and {"rw", "nosuid", "nodev", "noexec"} <= m[2], "private endpoint mount mismatch")


def _mountinfo():
    return _mounts(Path("/proc/self/mountinfo").read_text())


def _cookie(path):
    s = os.stat(path)
    return s.st_dev, s.st_ino


def _root_dir(path, mode=None):
    s = os.lstat(path)
    need(stat.S_ISDIR(s.st_mode) and s.st_uid == 0 and not s.st_mode & 0o022
         and (mode is None or stat.S_IMODE(s.st_mode) == mode), "unsafe root directory")
    return s.st_dev, s.st_ino


def _lease_record(lease):
    need(type(lease) is dict and lease.get("consumed") is True
         and lease.get("stage") == STAGE
         and type(lease.get("attempt")) is int and lease["attempt"] == 1
         and type(lease.get("run_id")) is str and re.fullmatch(r"[1-9][0-9]{0,18}", lease["run_id"])
         and type(lease.get("deadline_ns")) is int
         and type(lease.get("issued")) is int and type(lease.get("expires")) is int
         and all(hex64(lease.get(k)) for k in ("grant_hash", "pins_hash", "plan_sha256"))
         and lease.get("deadline") == lease["deadline_ns"] / 1e9, "invalid consumed lease")
    return {k: v for k, v in lease.items() if k not in ("consumed", "deadline")}


def _marker_check(record):
    marker = Path("/run") / ("cj-p026-consumed-" + record["run_id"])
    _root_dir(marker, 0o700)
    fd = os.open(marker / "consumed.json", os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as f:
        s = os.fstat(f.fileno())
        need(stat.S_ISREG(s.st_mode) and s.st_uid == 0 and stat.S_IMODE(s.st_mode) == 0o600
             and s.st_nlink == 1 and 0 < s.st_size <= 65536, "invalid consumed marker")
        need(f.read(65537) == canonical(record), "consumed marker mismatch")


@contextmanager
def _prepare_private_endpoint(lease):
    """Internal future supervisor setup; never invoked by current workflow.

    Requires root in a *previously created private mount namespace* and the
    actual unmodified job-local consume_verified receipt. Mounts only a new
    run-specific socket directory. Leaves it intact on any result; reviewed
    external disposable-runner cleanup, not this method, owns retirement.
    No daemon launch, socket dial, API request, or grant consumption here.
    """
    need(os.geteuid() == 0, "requires trusted root supervisor")
    record = _lease_record(lease)
    run = record["run_id"]
    target = Path("/run") / ("cj-p026-" + run)
    source = "cj-p026-" + run
    socket_path = target / "e.sock"
    outer = os.getppid()
    active = True
    try:
        _root_dir("/run")
        with _pinned_linux_process(outer, process_start(outer)) as outer_live:
            inner_ns = _cookie("/proc/self/ns/mnt")
            outer_ns = _cookie(f"/proc/{outer}/ns/mnt")
            need(inner_ns != outer_ns and inner_ns != _cookie("/proc/1/ns/mnt"),
                 "private mount namespace required")
            outside = Path(f"/proc/{outer}/root") / str(target).lstrip("/")

            def valid():
                need(active and os.getppid() == outer and _cookie("/proc/self/ns/mnt") == inner_ns
                     and _cookie(f"/proc/{outer}/ns/mnt") == outer_ns
                     and record["issued"] <= time.time() < record["expires"]
                     and time.monotonic_ns() < record["deadline_ns"], "writer scope disappeared or expired")
                outer_live()
                _marker_check(record)

            valid()
            rows = _mountinfo()
            _private_cover(rows, str(target))
            need(not any(r[1] == str(target) for r in rows), "endpoint mount already present")
            target.mkdir(mode=0o700, exist_ok=False)
            original = _root_dir(target, 0o700)
            need(_root_dir(outside, 0o700) == original and not any(target.iterdir()), "outer anchor mismatch")
            valid()
            # Fixed argv only; never execute in development or on a shared host.
            subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o",
                            "mode=0700,uid=0,gid=0,nosuid,nodev,noexec,size=64k", source, str(target)],
                           check=True, timeout=5, stdin=subprocess.DEVNULL, env={})
            mounted = _root_dir(target, 0o700)
            need(mounted != original and not any(target.iterdir()), "mount or empty endpoint not established")

            def check():
                valid()
                _verify_mount(_mountinfo(), str(target), source)
                need(_root_dir(target, 0o700) == mounted and _root_dir(outside, 0o700) == original
                     and not any(outside.iterdir()), "endpoint namespace or outside anchor drift")

            check()
            yield str(socket_path), check
            check()
    except (OSError, ValueError, LookupError, subprocess.SubprocessError) as exc:
        raise Hold("private endpoint setup/observation failed; preserve; no retry") from exc
    finally:
        active = False


def activate_live(*_args, **_kwargs):
    raise Hold("REVIEW ONLY: hosted namespace launcher and real writer acceptance not authorized")


@contextmanager
def _connect_hosted_peer(pin, child, deadline, scope_check):
    """Internal fixed-path candidate, using the old transport's peer checker.

    Scope/check and child are from the reviewed root supervisor; neither this
    adapter nor the scope supplies a runtime grant. No alternate connection.
    Keep pidfd across connect and the entire observation; check on exit.
    """
    need(type(child) is subprocess.Popen and _generation_shape(pin)
         and child.pid == pin.pid and os.geteuid() == 0, "trusted launcher child required")
    with _pinned_linux_process(pin.pid, pin.start) as live:
        scope_check()
        live()
        need(child.poll() is None and time.monotonic() < deadline, "child or deadline unavailable")
        _root_dir(Path(pin.path).parent, 0o700)
        st = os.lstat(pin.path)
        need(stat.S_ISSOCK(st.st_mode) and st.st_uid == 0 and stat.S_IMODE(st.st_mode) == 0o600,
             "root-only Engine socket required")
        observe_endpoint(pin, lstat=os.lstat, process_start=process_start)
        con = open_peer(pin, lstat=os.lstat, process_start=process_start, socket_factory=socket.socket,
                        deadline=deadline, clock=time.monotonic)
        # From here the peer context owns/closes exactly this socket.
        with _bind_launched_peer(pin, child, con, deadline=deadline) as check:
            scope_check()
            check()
            live()
            yield con
            scope_check()
            check()
            live()


def _hosted_observations(pin, child, lease, operations, slots, scope_check):
    """Future trusted supervisor composition; no dispatch/activation here.

    Reuses BoundTransport's unchanged GET allowlist and identity slots.
    Caller must already have an independently authorized, real consumed lease,
    private scope and allocation evidence. No real allocator or Helper wired.
    """
    need(os.geteuid() == 0 and callable(scope_check), "trusted supervisor required")
    record = _lease_record(lease)
    need(_generation_shape(pin) and pin.path == f"/run/cj-p026-{record['run_id']}/e.sock",
         "scope/Engine endpoint mismatch")
    _marker_check(record)
    scope_check()

    @contextmanager
    def connection_scope(generation, deadline):
        need(generation == pin and deadline == lease["deadline"], "observation lease or generation drift")
        _marker_check(record)
        with _connect_hosted_peer(pin, child, deadline, scope_check) as con:
            yield con

    return BoundTransport(pin, operations, lease, None, time.monotonic, slots,
                          connection_scope=connection_scope)
