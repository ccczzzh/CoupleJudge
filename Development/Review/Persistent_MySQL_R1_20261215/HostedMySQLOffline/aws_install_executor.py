"""P0-26 bounded six-deb local installer candidate, with no live ingress.

Read-only bundle verification hashes actual bytes. The transaction implements
the ordered guarded write/command path against a private host interface. A
trusted same-Guest supervisor, installation-specific independent approval,
locked environment, current dependency/trigger/process/journal capture and
original deadline service are not implemented; the public install entry
unconditionally HOLDs before any write or command, even given valid data.
No CLI or activation flag. No subprocess or arbitrary host callback accepted
by the public API. Tests patch the private ingress with an entirely fake host.
"""
from dataclasses import dataclass
import os
import stat

from authorization import Hold, need, digest
import aws_install_no_start as n

STAGE = "/run/cj-p026-six-deb"
ENVIRONMENT = (("PATH", "/usr/sbin:/usr/bin:/sbin:/bin"), ("LANG", "C"),
               ("LC_ALL", "C"), ("DEBIAN_FRONTEND", "noninteractive"))
MAX_OUTPUT_BYTES = 1024 * 1024
MAX_COMMAND_SECONDS = 60  # per command cap, not permission or a new deadline


@dataclass(frozen=True, slots=True)
class Bundle:
    contents: tuple[bytes, ...]


def _verify_bytes(bundle):
    need(type(bundle) is Bundle and type(bundle.contents) is tuple
         and len(bundle.contents) == len(n.PACKAGES), "bundle shape")
    for data, pin in zip(bundle.contents, n.PACKAGES):
        need(type(data) is bytes and len(data) == pin.size
             and digest(data) == pin.sha256, "package bytes mismatch")


def _stat_identity(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def _read_package(fd, pin, uid):
    f = os.open(pin.filename, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
                | os.O_CLOEXEC, dir_fd=fd)
    try:
        before = os.fstat(f)
        need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
             and before.st_uid == uid and before.st_mode & 0o222 == 0
             and before.st_size == pin.size, "unsafe package file")
        result = bytearray()
        while len(result) <= pin.size:
            block = os.read(f, min(1024 * 1024, pin.size + 1 - len(result)))
            if not block:
                break
            result.extend(block)
        need(len(result) == pin.size and digest(result) == pin.sha256
             and _stat_identity(before) == _stat_identity(os.fstat(f)),
             "package changed or digest mismatch")
        need(_stat_identity(before) == _stat_identity(
            os.stat(pin.filename, dir_fd=fd, follow_symlinks=False)),
             "package path replaced")
        return bytes(result)
    finally:
        os.close(f)


def verify_bundle(directory):
    """Read original six fixed package byte strings using one directory FD.

    Local candidate verification only, not a trusted Guest staging result.
    Exact names, no extra files, symlink/hardlink/owner/write protection,
    fixed size and digest, and before/after FD/path identity.
    """
    try:
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
                     | os.O_CLOEXEC)
    except OSError as exc:
        raise Hold("bundle directory open failed; no installation") from exc
    try:
        initial = os.fstat(fd)
        need(initial.st_uid == os.geteuid() and initial.st_mode & 0o222 == 0,
             "bundle directory ownership or write permissions")
        expected = sorted(pin.filename for pin in n.PACKAGES)
        need(sorted(os.listdir(fd)) == expected, "bundle directory coverage")
        result = Bundle(tuple(_read_package(fd, pin, initial.st_uid)
                              for pin in n.PACKAGES))
        need(sorted(os.listdir(fd)) == expected and
             _stat_identity(initial) == _stat_identity(os.fstat(fd)) and
             _stat_identity(initial) == _stat_identity(
                 os.stat(directory, follow_symlinks=False)), "bundle directory drift")
        _verify_bytes(result)
        return result
    except OSError as exc:
        raise Hold("bundle read failed; no installation") from exc
    finally:
        os.close(fd)


@dataclass(frozen=True, slots=True)
class Command:
    argv: tuple[str, ...]
    expected_exit: int
    environment: tuple = ENVIRONMENT
    timeout_seconds: int = MAX_COMMAND_SECONDS
    output_limit: int = MAX_OUTPUT_BYTES


@dataclass(frozen=True, slots=True)
class CommandResult:
    exit_code: int
    original_stdout: bytes
    original_stderr: bytes


def _fixed_commands():
    paths = tuple(STAGE + "/" + p.filename for p in n.PACKAGES)
    return (
        Command(("/usr/bin/systemctl", "daemon-reload"), 0),
        *(Command((n.POLICY_PATH, *args), 101) for args in n.policy_matrix_args()),
        Command(("/usr/bin/dpkg", "--simulate", "--install", *paths), 0),
        Command(("/usr/bin/dpkg", "--install", *paths), 0),
        Command(("/usr/bin/systemctl", "disable", *n.UNITS), 0),
        Command(("/usr/bin/systemctl", "daemon-reload"), 0),
    )


def _trusted_ingress():
    # No tokens, booleans, environment variables, caller-supplied host or
    # fixture can satisfy this. A later reviewed change must implement
    # real trusted installation ingress, not weaken this stop.
    raise Hold("trusted actual installer ingress not implemented")



def _require_trusted_filesystem_ingress():
    # Must be replaced only by a reviewed integration with the same trusted
    # supervisor as _trusted_ingress. It deliberately cannot be supplied by
    # the caller or inferred from uid=0.
    raise Hold("trusted root filesystem ingress not implemented")


def _open_root_parent(path):
    """Anchor every parent component without following any symlink."""
    need(path.startswith("/") and all(part not in ("", ".", "..")
         for part in path[1:].split("/")), "invalid absolute path")
    components = path[1:].split("/")
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        for component in ("", *components[:-1]):
            if component:
                nxt = os.open(component, os.O_RDONLY | os.O_DIRECTORY
                              | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
                os.close(fd)
                fd = nxt
            st = os.fstat(fd)
            need(st.st_uid == st.st_gid == 0 and st.st_mode & 0o022 == 0,
                 "non-root-controlled ancestry")
        return fd, components[-1]
    except BaseException:
        os.close(fd)
        raise


def _write_exclusive(parent, name, data, mode):
    # Caller may be an internal future supervisor only, not runtime user.
    _require_trusted_filesystem_ingress()
    f = os.open(name, os.O_WRONLY | os.O_NOFOLLOW | os.O_CREAT | os.O_EXCL
                | os.O_CLOEXEC, 0o600, dir_fd=parent)
    try:
        with memoryview(data) as remaining:
            offset = 0
            while offset < len(remaining):
                count = os.write(f, remaining[offset:])
                need(count > 0, "partial write")
                offset += count
        os.fchmod(f, mode)
        os.fsync(f)
        st = os.fstat(f)
        need(stat.S_ISREG(st.st_mode) and st.st_uid == st.st_gid == 0
             and st.st_nlink == 1 and stat.S_IMODE(st.st_mode) == mode
             and st.st_size == len(data), "created file not as expected")
        need(_stat_identity(st) == _stat_identity(
            os.stat(name, dir_fd=parent, follow_symlinks=False)),
             "created file identity drift")
    finally:
        os.close(f)


class _FixedRootFiles:
    """Concrete exclusive creation for future trusted root host composition.

    Every method independently denies until filesystem ingress is integrated;
    no fixture, data flag or effective UID alone enables writes. The actual
    trusted supervisor must additionally exclude privileged concurrent writers
    and capture the exact path/command interval; these FD checks do not prove
    isolation from another root or provide rollback/cleanup authority.
    """

    def __init__(self):
        _require_trusted_filesystem_ingress()

    def create_regular_exclusive(self, path, data, mode):
        _require_trusted_filesystem_ingress()
        allow = {n.POLICY_PATH: (n.POLICY_BYTES, 0o755),
                 n.MARKER_PATH: (b"", 0o644)}
        allow.update({n.condition_path(u): (n.CONDITION_BYTES, 0o644)
                      for u in n.UNITS})
        need(path in allow and (data, mode) == allow[path], "unknown guard file")
        fd, name = _open_root_parent(path)
        try:
            _write_exclusive(fd, name, data, mode)
        finally:
            os.close(fd)

    def create_directory_exclusive(self, path, mode):
        _require_trusted_filesystem_ingress()
        need(path in {f"/etc/systemd/system/{u}.d" for u in n.UNITS}
             and mode == 0o755, "unknown guard directory")
        fd, name = _open_root_parent(path)
        try:
            os.mkdir(name, mode=mode, dir_fd=fd)
            child = os.open(name, os.O_RDONLY | os.O_DIRECTORY
                            | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
            try:
                os.fchmod(child, mode)
                st = os.fstat(child)
                need(st.st_uid == st.st_gid == 0
                     and stat.S_IMODE(st.st_mode) == mode, "guard directory drift")
            finally:
                os.close(child)
        finally:
            os.close(fd)

    def create_symlink_exclusive(self, path, target):
        _require_trusted_filesystem_ingress()
        need(path in n.MASK_PATHS and target == "/dev/null", "unknown mask")
        fd, name = _open_root_parent(path)
        try:
            os.symlink(target, name, dir_fd=fd)
            self._verify_mask(fd, name)
        finally:
            os.close(fd)

    @staticmethod
    def _verify_mask(fd, name):
        s = os.stat(name, dir_fd=fd, follow_symlinks=False)
        need(stat.S_ISLNK(s.st_mode) and s.st_uid == s.st_gid == 0
             and os.readlink(name, dir_fd=fd) == "/dev/null", "mask conflict")

    def reassert_owned_mask_or_create_absent(self, path, target):
        _require_trusted_filesystem_ingress()
        need(path in n.MASK_PATHS and target == "/dev/null", "unknown mask")
        fd, name = _open_root_parent(path)
        try:
            try:
                self._verify_mask(fd, name)
            except FileNotFoundError:
                # Caller must have reviewed interval: only known absent exact
                # masks are candidates; no delete, overwrite or stop.
                os.symlink(target, name, dir_fd=fd)
                self._verify_mask(fd, name)
        finally:
            os.close(fd)

    def create_stage_exclusive(self, path, bundle):
        _require_trusted_filesystem_ingress()
        need(path == STAGE, "unexpected staging directory")
        _verify_bytes(bundle)
        parent, name = _open_root_parent(path)
        try:
            os.mkdir(name, mode=0o700, dir_fd=parent)
            fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY
                         | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=parent)
            try:
                for pin, data in zip(n.PACKAGES, bundle.contents):
                    _write_exclusive(fd, pin.filename, data, 0o400)
                os.fchmod(fd, 0o500)
                st = os.fstat(fd)
                need(st.st_uid == st.st_gid == 0
                     and stat.S_IMODE(st.st_mode) == 0o500 and
                     _stat_identity(st) == _stat_identity(
                         os.stat(name, dir_fd=parent, follow_symlinks=False)),
                     "staging directory identity drift")
            finally:
                os.close(fd)
        finally:
            os.close(parent)

    def read_stage(self, path):
        _require_trusted_filesystem_ingress()
        need(path == STAGE and os.geteuid() == 0, "unknown staging directory")
        return verify_bundle(path)

def execute_installation(preflight, bundle_directory):
    """Reserved live entry. Stops before reading caller input or touching host."""
    host = _trusted_ingress()
    return _execute(host, preflight, bundle_directory)


def _command(host, command, phase):
    """Dispatch only fixed commands; supervisor must retain original output.

    Command transport must be bounded by the original external deadline,
    enforce byte cap while streaming immutable receipts, provide pinned
    executable/loader/config and process-tree ownership, and make no retry.
    Timeout/unknown status is terminal. A local subprocess fallback would
    bypass this boundary, so it does not exist.
    """
    need(command in _fixed_commands(), "unknown command")
    host.before_command(phase, command)
    result = host.run_fixed(command)
    need(type(result) is CommandResult and type(result.exit_code) is int
         and type(result.original_stdout) is bytes and
         type(result.original_stderr) is bytes, "unknown command outcome")
    # Original output preserved privately before classification (even failure).
    host.preserve(phase, command, result)
    need(len(result.original_stdout) + len(result.original_stderr) <= command.output_limit,
         "command evidence exceeds bounded output")
    need(result.exit_code == command.expected_exit, "unexpected command exit")
    host.after_command(phase, command)
    return result


def _execute(host, supplied_preflight, directory):
    """Actual ordered orchestration, exercised exclusively by fake host.

    No public adapter injection. The private host implementation remains
    unavailable. It must bind every action to same deadline/lease, guard
    preconditions and root-only filesystem ancestry, pin staged bytes and
    command identities, and hold independent read/capture provenance.
    """
    plan = n.prepare_installation(supplied_preflight)
    bundle = verify_bundle(directory)
    # Host must actually recapture current inventory, deps, helper/trigger
    # hashes, paths and all preconditions; caller's snapshot alone insufficient.
    current = host.capture_preflight(plan)
    need(n.prepare_installation(current) == plan, "fresh preflight mismatch")
    host.require_original_window(plan)
    host.create_stage_exclusive(STAGE, bundle)  # root:root/0500 dir, 0400 files
    _verify_bytes(host.read_stage(STAGE))
    # No overwrite, no unlink, no behavior on an unexpected existing object.
    host.create_regular_exclusive(n.POLICY_PATH, n.POLICY_BYTES, 0o755)
    host.create_regular_exclusive(n.MARKER_PATH, b"", 0o644)
    for unit in n.UNITS:
        host.create_directory_exclusive(f"/etc/systemd/system/{unit}.d", 0o755)
        host.create_regular_exclusive(n.condition_path(unit), n.CONDITION_BYTES, 0o644)
    for path in n.MASK_PATHS:
        host.create_symlink_exclusive(path, "/dev/null")
    commands = _fixed_commands()
    _command(host, commands[0], "guard-reload")
    for command in commands[1:-4]:
        _command(host, command, "policy")
    n.review_guard(plan, host.capture_guard(plan))
    _verify_bytes(host.read_stage(STAGE))
    sim = _command(host, commands[-4], "simulation")
    # Independent comparator must prove exact change-set and dependency
    # closure from captured package manager output; exit=0 is not sufficient.
    host.require_exact_simulation(plan, sim)
    host.require_original_window(plan)
    n.review_guard(plan, host.capture_guard(plan))
    _verify_bytes(host.read_stage(STAGE))
    # Separate one-time INSTALL authority, not runtime Grant nor simulation.
    host.consume_install_approval(plan)
    host.begin_interval_capture(plan)
    _command(host, commands[-3], "install")
    # Before cleanup/remask, require complete interval originals and verify
    # no startup, jobs, socket, process, nft ruleset or package drift. Unknown
    # outcome is HOLD; do not mask/destroy evidence or automatically repair.
    host.require_interval_no_start(plan)
    host.require_same_guard_protection(plan)
    _command(host, commands[-2], "disable-exact")
    # Reassert only if original owned target remains or is absent as a
    # known package-created change. Never overwrite an unexpected path;
    # never stop/restart/reload nftables (ExecStop would flush ruleset).
    for path in n.MASK_PATHS:
        host.reassert_owned_mask_or_create_absent(path, "/dev/null")
    _command(host, commands[-1], "post-reload")
    post = n.review_post_install(plan, host.capture_post(plan))
    host.preserve_final(plan, post)
    raise Hold("independent actual installation acceptance remains pending")
