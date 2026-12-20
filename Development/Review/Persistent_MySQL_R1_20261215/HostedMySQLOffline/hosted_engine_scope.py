"""Review-only hosted writer boundary; no calls from any runtime entry point.

Threat boundary: a dedicated hosted VM with trusted host root, kernel and
one reviewed supervisor. A mount namespace and root-only socket exclude
ordinary processes; they cannot exclude malicious host root or prove Engine
transactions atomic. Reuse authorization.consume_verified's durable marker.
No automatic recovery/cleanup after uncertain mount or Engine results.
"""
from contextlib import contextmanager
import os
import hashlib
import json
from pathlib import Path
import re
import socket
import stat
import subprocess
import time
from threading import Lock, current_thread

from authorization import Hold, PINS, STAGE, canonical, digest, gitsha, hex64, need, unique_object
from engine_identity import _bind_launched_peer, _pinned_linux_process, observe_endpoint
from trusted_helper import process_start
from transport import (BoundTransport, Generation, _generation_shape, open_peer,
                       _observation_wire, _permitted, plan_hash)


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


_DIRECT_TOOLS = ("/usr/bin/dockerd", "/usr/bin/mount")
_TRANSITIVE_TOOLS = ("/usr/bin/containerd", "/usr/bin/containerd-shim-runc-v2", "/usr/bin/runc")
_RUNNER_TOOLS = _DIRECT_TOOLS + _TRANSITIVE_TOOLS
_TOOL_LOCK_SCHEMA = "CJ_P026_HOSTED_RUNNER_INPUTS_V2"


def _bound_runner_lock(record, pins, dependency_lock):
    """Reuse consumed authorization pins, not a new grant or tool discovery.
    
    Proposed exact executable layout, plus reviewed backend payload identity.
    This is not discovery or proof of actual child exec selection, host image,
    dynamic loader or library identity. Incompatible runner layouts hold.
    """
    try:
        need(type(pins) is dict and set(pins) in (PINS, PINS | {"mutation_recipe_sha256"})
             and all(type(v) is str for v in pins.values())
             and digest(canonical(pins)) == record["pins_hash"], "hosted pins mismatch")
        for key in ("workflow_sha", "execution_sha", "plan_sha256", "stage", "mutation_recipe_sha256"):
            need(pins.get(key) == record.get(key), "hosted receipt pin mismatch")
        need(type(dependency_lock) is bytes and 0 < len(dependency_lock) <= 4096
             and digest(dependency_lock) == pins["dependency_lock_sha256"], "hosted dependency lock mismatch")
        lock = json.loads(dependency_lock, object_pairs_hook=unique_object)
        need(type(lock) is dict and set(lock) == {"schema", "tools", "source"}
             and lock["schema"] == _TOOL_LOCK_SCHEMA and type(lock["tools"]) is dict
             and set(lock["tools"]) == set(_RUNNER_TOOLS)
             and all(hex64(v) for v in lock["tools"].values())
             and type(lock["source"]) is dict and set(lock["source"]) == {"commit", "sha256"}
             and gitsha(lock["source"]["commit"]) and lock["source"]["commit"] == pins["source_sha"]
             and hex64(lock["source"]["sha256"])
             and canonical(lock) == dependency_lock, "hosted runner input lock shape")
        return lock
    except (ValueError, TypeError, KeyError, RecursionError) as exc:
        raise Hold("invalid hosted runner input lock") from exc


def _bound_runner_tools(record, pins, dependency_lock, backend_bytes):
    from source_staging import MAX_SOURCE_BYTES
    lock = _bound_runner_lock(record, pins, dependency_lock)
    need(type(backend_bytes) is bytes and 0 < len(backend_bytes) <= MAX_SOURCE_BYTES
         and digest(backend_bytes) == lock["source"]["sha256"], "hosted source payload drift")
    return lock["tools"]


@contextmanager
def _prepare_private_endpoint(lease, *, pins, dependency_lock, backend_bytes):
    """Internal future supervisor setup; never invoked by current workflow.

    Requires root in a *previously created private mount namespace* and the
    actual unmodified job-local consume_verified receipt. Mounts only a new
    run-specific socket directory. Leaves it intact on any result; reviewed
    external disposable-runner cleanup, not this method, owns retirement.
    No daemon launch, socket dial, API request, or grant consumption here.
    """
    need(os.geteuid() == 0, "requires trusted root supervisor")
    record = _lease_record(lease)
    tools = _bound_runner_tools(record, pins, dependency_lock, backend_bytes)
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
            mount_id = _root_executable_identity("/usr/bin/mount", tools["/usr/bin/mount"])
            target.mkdir(mode=0o700, exist_ok=False)
            original = _root_dir(target, 0o700)
            need(_root_dir(outside, 0o700) == original and not any(target.iterdir()), "outer anchor mismatch")
            valid()
            need(_root_executable_identity("/usr/bin/mount", tools["/usr/bin/mount"]) == mount_id,
                 "mount executable drift")
            # Fixed argv only; never execute in development or on a shared host.
            subprocess.run(["/usr/bin/mount", "-t", "tmpfs", "-o",
                            "mode=0700,uid=0,gid=0,nosuid,nodev,noexec,size=64k", source, str(target)],
                           check=True, timeout=5, stdin=subprocess.DEVNULL, env={})
            need(_root_executable_identity("/usr/bin/mount", tools["/usr/bin/mount"]) == mount_id,
                 "mount executable drift after mount")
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


class _CheckedObservationPeer:
    """One GET byte emission on the held peer; boot proof emits no API bytes.

    No generic socket interface, no second send, no fallback connection. This
    is a client-side check boundary, not an Engine compare-and-mutate primitive.
    """
    def __init__(self, con, check, deadline, request_check):
        self._con, self._check = con, check
        self._deadline, self._request_check = deadline, request_check
        self._active, self._sent, self._failed = True, False, False

    def settimeout(self, remaining):
        need(self._active and not self._failed and remaining > 0, "peer unavailable")
        self._con.settimeout(remaining)

    def sendall(self, wire):
        try:
            need(self._active and not self._sent and not self._failed
                 and callable(self._request_check) and type(wire) is bytes, "peer send unavailable")
            self._sent = True  # consume even when a subsequent check fails
            self._check()
            self._request_check(wire)
            remaining = self._deadline - time.monotonic()
            need(remaining > 0, "lease expired before emission")
            self._con.settimeout(remaining)
            self._con.sendall(wire)
        except BaseException:
            self._failed = True
            raise

    def recv(self, count):
        need(self._active and self._sent and not self._failed, "peer read unavailable")
        try:
            return self._con.recv(count)
        except BaseException:
            self._failed = True
            raise

    def finish(self):
        need(not self._failed, "peer operation failed; no result or retry")
        need(self._sent == (self._request_check is not None), "peer emission count mismatch")

    def retire(self):
        self._active = False


@contextmanager
def _connect_hosted_peer(pin, child, deadline, scope_check, *, request_check=None):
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
            def validate():
                scope_check()
                check()
                live()
            validate()
            peer = _CheckedObservationPeer(con, validate, deadline, request_check)
            try:
                yield peer
                peer.finish()
                validate()
            finally:
                peer.retire()


class _HostedWriter:
    """Single controller / single outstanding API connection per launched child.

    Cooperative enforcement inside the reviewed, trusted root supervisor. The
    private mount and socket restrict other unprivileged processes; this guard
    does not stop unrelated host root or turn multiple Engine calls into a
    server-side transaction. No grant or write allowlist is created here.
    """
    def __init__(self, pin, child, lease, check):
        need(_generation_shape(pin) and callable(check), "invalid writer scope")
        self._pin, self._child, self._lease = pin, child, canonical(lease)
        self._check = check
        self._pid, self._owner = os.getpid(), current_thread()
        self._lock = Lock()
        self._claimed = self._busy = self._terminal = False
        self._allocation_recipe = None
        self._allocation_binding = None
        self._allocation_session = None
        self._allocation_completed = False

    def _owner_state(self):
        # Inherited mutex state after fork must never be accessed by the child.
        need(os.getpid() == self._pid, "writer belongs to original supervisor process")
        with self._lock:
            if current_thread() is not self._owner:
                self._terminal = True
                raise Hold("writer belongs to original supervisor thread")
            need(not self._terminal, "writer terminal; no retry")

    def _fail(self):
        if os.getpid() == self._pid:
            with self._lock:
                self._terminal = True

    def __call__(self):
        self._owner_state()
        try:
            self._check()
            self._owner_state()
        except BaseException:
            self._fail()
            raise

    def claim(self, pin, child, lease):
        self()
        try:
            with self._lock:
                need(not self._terminal and not self._claimed
                     and pin == self._pin and child is self._child
                     and canonical(lease) == self._lease
                     and self._allocation_recipe == lease.get("mutation_recipe_sha256")
                     and (self._allocation_recipe is None or self._allocation_completed),
                     "writer already claimed or identity/recipe drift")
                self._claimed = True
        except BaseException:
            self._fail()
            raise

    def _bind_allocation_recipe(self, recipe, pin, lease, binding):
        """One planning-only pre-run recipe binding before observation claim."""
        from mutation_recipe import HostedAllocationRecipe, HostedAllocationBinding
        self()
        try:
            need(type(recipe) is HostedAllocationRecipe and type(binding) is HostedAllocationBinding
                 and binding.recipe_sha256 == recipe.sha256 and binding.generation == pin
                 and binding.run_id == lease.get("run_id")
                 and binding.grant_hash == lease.get("grant_hash")
                 and binding.pins_hash == lease.get("pins_hash")
                 and binding.operations == recipe._render_run(binding.run_id),"hosted allocation template required")
            recipe_sha256=recipe.sha256
            with self._lock:
                need(not self._terminal and not self._claimed and not self._busy
                     and self._allocation_recipe is None and hex64(recipe_sha256)
                     and recipe_sha256 == lease.get("mutation_recipe_sha256")
                     and self._pin == pin and self._lease == canonical(lease),
                     "allocation recipe already bound or launch identity drift")
                self._allocation_recipe = recipe_sha256
                self._allocation_binding = binding
        except BaseException:
            self._fail()
            raise

    def _claim_allocation(self, binding, session, child, lease):
        from engine_lifecycle import _HostedAllocationIO
        self()
        try:
            with self._lock:
                need(not self._terminal and not self._claimed and not self._busy
                     and binding is self._allocation_binding and binding is not None
                     and self._allocation_session is None and type(session) is _HostedAllocationIO
                     and child is self._child and canonical(lease) == self._lease, "allocation session or launch drift")
                self._allocation_session = session
        except BaseException:
            self._fail()
            raise

    def _complete_allocation(self, session):
        from controller_helper import SLOTS
        from engine_lifecycle import _HostedAllocationIO
        self()
        try:
            with self._lock:
                need(not self._terminal and not self._busy and not self._claimed
                     and self._allocation_session is session and not self._allocation_completed
                     and type(session) is _HostedAllocationIO and not session.closed
                     and session.binding is self._allocation_binding
                     and session.pos == len(session.binding.operations)
                     and tuple(session.receipts._ids) == SLOTS
                     and session._receipt_state_intact(),
                     "allocation completion scope")
                self._allocation_completed = True
        except BaseException:
            self._fail()
            raise

    @contextmanager
    def connection(self, *, allocation=None):
        self()
        try:
            with self._lock:
                need(not self._terminal and not self._busy and
                     ((allocation is None and self._claimed) or
                      (allocation is not None and allocation is self._allocation_session
                       and not self._claimed and not self._allocation_completed)),
                     "unclaimed or overlapping API connection")
                self._busy = True
            yield
            self()
        except BaseException:
            self._fail()
            raise
        # A nested/competing attempt never clears the original busy flag or
        # recovers the terminal state; only a successful owner exit releases it.
        with self._lock:
            need(not self._terminal and self._busy, "writer terminal after connection")
            self._busy = False

    def retire(self):
        self._fail()


def _hosted_observations(pin, child, lease, operations, slots, scope_check):
    """Claim the launch's only API controller; unchanged GET allowlist.

    The writer guard spans connection, request, response and final peer close.
    A second controller or overlapping request fails terminally. The actual
    mutation recipe, runtime grant and Engine-side atomicity remain HOLD.
    """
    need(os.geteuid() == 0 and type(scope_check) is _HostedWriter, "trusted launch writer required")
    try:
        record = _lease_record(lease)
        need(_generation_shape(pin) and pin.path == f"/run/cj-p026-{record['run_id']}/e.sock",
             "scope/Engine endpoint mismatch")
        _marker_check(record)
        scope_check.claim(pin, child, lease)
        lease_deadline = lease["deadline"]
        sealed_lease = canonical(lease)
        sealed_ops = tuple(operations)
        tx = None
        sealed_slots = None

        @contextmanager
        def connection_scope(generation, deadline):
            with scope_check.connection():
                need(generation == pin and deadline == lease_deadline, "observation lease or generation drift")
                _marker_check(record)
                cursor = tx.pos

                def resolve():
                    need(not tx.closed and tx.g == pin and tx.ops == sealed_ops
                         and canonical(tx.lease) == sealed_lease and tx.slots is sealed_slots
                         and tx.pos == cursor and 0 <= cursor < len(sealed_ops)
                         and sealed_slots.generation == pin
                         and sealed_slots.run_id == record["run_id"]
                         and sealed_slots.plan_sha256 == record["plan_sha256"]
                         and plan_hash(sealed_ops) == record["plan_sha256"], "operation definition or slot drift")
                    op = sealed_slots.resolve(sealed_ops[cursor])
                    need(_permitted(op), "operation not permitted")
                    return op

                expected = resolve()

                def request_check(wire):
                    # Inside the original peer scope, after the final peer check.
                    _marker_check(record)
                    need(resolve() == expected and wire == _observation_wire(expected),
                         "resolved operation or wire drift before emission")

                with _connect_hosted_peer(pin, child, deadline, scope_check,
                                          request_check=request_check) as con:
                    yield con
                    need(resolve() == expected, "operation drift after response")
                # Peer scope exit/close can itself observe drift or fail.
                need(resolve() == expected, "operation drift after peer close")

        tx = BoundTransport(pin, sealed_ops, lease, None, time.monotonic, slots,
                            connection_scope=connection_scope)
        sealed_slots = tx.slots
        return tx
    except BaseException:
        scope_check.retire()
        raise


def _file_signature(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_uid,
            st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def _root_executable_identity(path, expected_sha256):
    """Check future independently reviewed runner pin; never discover/approve one."""
    need(path in _RUNNER_TOOLS and hex64(expected_sha256), "reviewed direct tool SHA256 required")
    for directory in ("/usr", "/usr/bin"):
        _root_dir(directory)
    with open(path, "rb", opener=lambda path, flags: os.open(
            path, flags | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)) as stream:
        before = os.fstat(stream.fileno())
        need(stat.S_ISREG(before.st_mode) and before.st_uid == 0
             and not before.st_mode & 0o022 and before.st_mode & 0o100,
             "untrusted direct tool executable")
        need(hashlib.file_digest(stream, "sha256").hexdigest() == expected_sha256,
             "direct tool digest mismatch")
        after = os.fstat(stream.fileno())
        node = os.lstat(path)
        need(_file_signature(before) == _file_signature(after) == _file_signature(node), "direct tool drift")
        return _file_signature(before)


def _dockerd_identity(expected_sha256):
    return _root_executable_identity("/usr/bin/dockerd", expected_sha256)


def _no_existing_daemon():
    # Reuse the reviewed hosted fixture's procfs scan; never stop system units.
    for path in Path("/proc").glob("[0-9]*/comm"):
        try:
            need(path.read_text().strip() != "dockerd", "existing daemon; hold")
        except FileNotFoundError:
            continue
    for path in ("/run/docker.sock", "/var/run/docker.sock"):
        need(not os.path.lexists(path), "default endpoint exists; hold")


@contextmanager
def _launch_hosted_child(lease, endpoint, scope_check, *, pins, dependency_lock, backend_bytes):
    """Non-activated launch adapter; same reviewed fixture flags, no API writes.

    The exact dockerd digest is bound to the consumed authorization; this
    function does not establish transitive runner qualification or extend the grant. Requires one trusted root supervisor and private scope.
    No automatic process termination, resource reuse, or retry: the reviewed
    disposable runner owns cleanup even after an unknown startup outcome.
    """
    need(os.geteuid() == 0 and callable(scope_check), "trusted supervisor required")
    record = _lease_record(lease)
    tools = _bound_runner_tools(record, pins, dependency_lock, backend_bytes)
    dockerd_sha256 = tools["/usr/bin/dockerd"]
    run = record["run_id"]
    need(endpoint == f"/run/cj-p026-{run}/e.sock", "launch endpoint mismatch")
    sock = Path(endpoint)
    work = Path("/run") / ("cj-p026-engine-" + run)
    active = False
    try:
        scope_check()
        _marker_check(record)
        _no_existing_daemon()
        initial = _dockerd_identity(dockerd_sha256)
        transitive = {path: _root_executable_identity(path, tools[path]) for path in _TRANSITIVE_TOOLS}
        need(not os.path.lexists(sock), "launch endpoint already exists")
        # Exclusive directory is a second persistent one-attempt fence, not a grant.
        work.mkdir(mode=0o700, exist_ok=False)
        work_id = _root_dir(work, 0o700)
        with (work / "daemon.json").open("xb") as config:
            config.write(b"{}")
        scope_check()
        _marker_check(record)
        _no_existing_daemon()
        need(_dockerd_identity(dockerd_sha256) == initial
             and all(_root_executable_identity(path, tools[path]) == sig for path, sig in transitive.items())
             and _root_dir(work, 0o700) == work_id and not os.path.lexists(sock)
             and time.monotonic() < lease["deadline"], "launch prerequisites drift")
        # Reuse exact reviewed independent Engine flags, not a new daemon design.
        with (work / "daemon.log").open("xb") as log:
            child = subprocess.Popen([
                "/usr/bin/dockerd", "--config-file", str(work / "daemon.json"),
                "--host", "unix://" + endpoint, "--pidfile", str(work / "engine.pid"),
                "--data-root", str(work / "data"), "--exec-root", str(work / "run"),
                "--storage-driver", "vfs", "--bridge", "none", "--iptables=false",
                "--ip6tables=false", "--ip-forward=false", "--ip-masq=false",
                "--userland-proxy=false", "--group", "root",
            ], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                env={"PATH": "/usr/bin:/bin", "HOME": str(work)}, cwd=work, umask=0o077)
        start = process_start(child.pid)
        with _pinned_linux_process(child.pid, start) as live:
            active = True

            def check():
                need(active and child.poll() is None and time.monotonic() < lease["deadline"],
                     "launch scope unavailable")
                scope_check()
                _marker_check(record)
                live()
                need(_root_dir(work, 0o700) == work_id
                     and _file_signature(os.lstat("/usr/bin/dockerd")) == initial
                     and _file_signature(os.stat(f"/proc/{child.pid}/exe")) == initial
                     and all(_file_signature(os.lstat(path)) == sig for path, sig in transitive.items())
                     and _cookie(f"/proc/{child.pid}/ns/mnt") == _cookie("/proc/self/ns/mnt"),
                     "launched executable or namespace mismatch")
                need(time.monotonic() < lease["deadline"], "launch scope expired")

            end = min(lease["deadline"], time.monotonic() + 30)
            while True:
                check()
                need(time.monotonic() < end, "launch endpoint deadline")
                try:
                    st = os.lstat(sock)
                except FileNotFoundError:
                    time.sleep(0.1)
                    continue
                break
            need(stat.S_ISSOCK(st.st_mode) and st.st_uid == 0, "invalid launched socket")
            # Private root-only directory established before Popen. No unrelated chmod.
            os.chmod(sock, 0o600)
            final = os.lstat(sock)
            need((final.st_dev, final.st_ino) == (st.st_dev, st.st_ino)
                 and stat.S_ISSOCK(final.st_mode) and final.st_uid == 0
                 and stat.S_IMODE(final.st_mode) == 0o600, "launch socket drift")
            pin = Generation(endpoint, final.st_dev, final.st_ino, child.pid, start)
            check()
            # One peer-proof connection, no API bytes and no connect retry.
            with _connect_hosted_peer(pin, child, lease["deadline"], check):
                pass
            check()
            writer = _HostedWriter(pin, child, lease, check)
            try:
                yield pin, child, writer
                writer()
            finally:
                writer.retire()
    except (OSError, ValueError, LookupError, subprocess.SubprocessError) as exc:
        raise Hold("hosted launch uncertain; preserve; no retry") from exc
    finally:
        active = False


@contextmanager
def _hosted_launch_observations(lease, operations, slots, *, pins, dependency_lock, backend_bytes):
    """Internal composition for the future reviewed supervisor; not an entrypoint.

    The caller still owns prior runtime pin verification, namespace creation,
    allocation evidence, the real grant, and disposable runner retirement.
    """
    with _prepare_private_endpoint(lease, pins=pins, dependency_lock=dependency_lock, backend_bytes=backend_bytes) as (endpoint, scope_check):
        with _launch_hosted_child(lease, endpoint, scope_check, pins=pins, dependency_lock=dependency_lock, backend_bytes=backend_bytes) as (
                pin, child, launch_check):
            yield _hosted_observations(pin, child, lease, operations, slots, launch_check)
