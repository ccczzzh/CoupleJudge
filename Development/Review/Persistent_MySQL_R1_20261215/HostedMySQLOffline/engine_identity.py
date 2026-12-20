"""Non-activating Engine trust preflight. No Engine requests or runtime defaults."""
from contextlib import contextmanager
import math
import os
from pathlib import Path
import select
import socket
import stat
import struct
import subprocess
import sys
import time

from authorization import Hold, need
from transport import Generation, _generation_shape, open_peer
from trusted_helper import process_start


def observe_endpoint(pin, *, lstat, process_start):
    """Validate an independently acquired pin; never TOFU from a path alone."""
    need(_generation_shape(pin), "invalid Engine pin")
    parent, _, _ = pin.path.rpartition("/")
    try:
        def sample():
            directory = lstat(parent)
            endpoint = lstat(pin.path)
            started = process_start(pin.pid)
            need(stat.S_ISDIR(directory.st_mode) and directory.st_uid == pin.uid
                 and directory.st_mode & 0o022 == 0, "untrusted Engine directory")
            need(stat.S_ISSOCK(endpoint.st_mode) and endpoint.st_uid == pin.uid
                 and endpoint.st_mode & 0o022 == 0,
                 "untrusted Engine endpoint")
            observed = Generation(pin.path, endpoint.st_dev, endpoint.st_ino,
                                  pin.pid, started, endpoint.st_uid)
            need(observed == pin, "Engine generation drift")
            return directory.st_dev, directory.st_ino, directory.st_mode
        first = sample()
        need(first == sample(), "Engine parent generation drift")
    except OSError as exc:
        raise Hold("Engine observation unavailable") from exc
    return pin


@contextmanager
def _pinned_linux_process(pid, start):
    """Hold a kernel process handle across read-only observations (no signaling)."""
    need(type(pid) is int and pid > 0 and type(start) is int and start > 0,
         "invalid process generation")
    need(sys.platform == "linux" and callable(getattr(os, "pidfd_open", None))
         and callable(getattr(select, "poll", None)), "Linux process handle unavailable")
    fd = None
    try:
        need(process_start(pid) == start, "process generation drift before pidfd")
        fd = os.pidfd_open(pid, 0)
        need(not os.get_inheritable(fd), "inheritable process handle")
        identity = Path(f"/proc/self/fdinfo/{fd}").read_text().splitlines()
        need([row.split()[1:] for row in identity if row.startswith("Pid:")] == [[str(pid)]],
             "process handle does not name the procfs PID")
        poller = select.poll()
        poller.register(fd, select.POLLIN)

        def ensure_live():
            need(not poller.poll(0) and process_start(pid) == start
                 and not poller.poll(0), "process generation unavailable or exited")

        ensure_live()
        yield ensure_live
        ensure_live()
    except (OSError, ValueError, IndexError, OverflowError) as exc:
        raise Hold("Linux process identity observation unavailable") from exc
    finally:
        if fd is not None:
            os.close(fd)


def observe_linux_endpoint(pin):
    """Check a prior reviewed generation locally; never connect or derive trust."""
    need(_generation_shape(pin), "invalid Engine pin")
    with _pinned_linux_process(pin.pid, pin.start) as ensure_live:
        def checked_process_start(pid):
            need(pid == pin.pid, "unexpected Engine PID")
            ensure_live()
            return pin.start

        return observe_endpoint(pin, lstat=os.lstat, process_start=checked_process_start)


def bind_fixture(pin, *, lstat, process_start, socket_factory, deadline, clock):
    observation = dict(lstat=lstat, process_start=process_start)
    observe_endpoint(pin, **observation)
    connection = open_peer(pin, **observation, socket_factory=socket_factory,
                           deadline=deadline, clock=clock)
    try:
        observe_endpoint(pin, **observation)
    except BaseException:
        connection.close()
        raise
    return connection


@contextmanager
def _bind_launched_peer(pin, child, connection, *, deadline):
    """Review-only handoff from a trusted launcher; never creates/connects a socket.

    The launcher supplies its original child and pre-connect Generation, not
    a pin inferred from the received connection. This owns the handed-off
    connection for one scope, holding pidfd through the final check. It does
    not establish exclusive writer authority or authorize any Engine request.
    """
    need(type(connection) is socket.socket, "actual connected socket required")
    try:
        need(type(child) is subprocess.Popen and _generation_shape(pin)
             and child.pid == pin.pid and os.geteuid() == 0,
             "trusted root launcher child required")
        need(type(deadline) in (int, float) and math.isfinite(deadline), "invalid deadline")
        fd = connection.fileno()
        initial = os.fstat(fd)
        need(fd >= 0 and stat.S_ISSOCK(initial.st_mode) and not os.get_inheritable(fd)
             and connection.family == socket.AF_UNIX
             and connection.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_STREAM,
             "invalid handed-off socket")
        with _pinned_linux_process(pin.pid, pin.start) as ensure_live:
            active = True

            def check():
                need(active and time.monotonic() < deadline and child.poll() is None,
                     "launcher scope unavailable or expired")
                ensure_live()
                root = os.lstat("/run")
                parent = os.lstat(pin.path.rpartition("/")[0])
                endpoint = os.lstat(pin.path)
                need(stat.S_ISDIR(root.st_mode) and root.st_uid == 0 and root.st_mode & 0o022 == 0
                     and stat.S_ISDIR(parent.st_mode) and parent.st_uid == 0
                     and stat.S_IMODE(parent.st_mode) == 0o700
                     and stat.S_ISSOCK(endpoint.st_mode) and endpoint.st_uid == 0
                     and stat.S_IMODE(endpoint.st_mode) == 0o600,
                     "private launcher endpoint required")
                observe_endpoint(pin, lstat=os.lstat, process_start=process_start)
                need(connection.fileno() == fd and not os.get_inheritable(fd), "socket handle drift")
                current = os.fstat(fd)
                need((current.st_dev, current.st_ino) == (initial.st_dev, initial.st_ino)
                     and connection.getpeername() == pin.path, "connected socket identity drift")
                pid, uid, _ = struct.unpack("3i", connection.getsockopt(
                    socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")))
                need((pid, uid) == (pin.pid, pin.uid), "launcher peer identity drift")
                ensure_live()
                need(time.monotonic() < deadline, "launcher scope expired")

            try:
                check()
                yield check
                check()
            finally:
                active = False
    except (OSError, ValueError, OverflowError, struct.error) as exc:
        raise Hold("launcher peer observation unavailable") from exc
    finally:
        connection.close()


def activate_live(*_args, **_kwargs):
    raise Hold("Engine live activation remains unauthorized")
