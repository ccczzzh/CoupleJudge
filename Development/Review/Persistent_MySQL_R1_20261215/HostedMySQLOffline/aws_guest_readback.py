"""Bounded read-only Debian Guest capture candidate for P0-26.

Not invoked by an installer, no SSH/network/IMDS/AWS requests, no sudo, shell,
service changes or package installation. Owner must approve the fresh Guest
and exact collection window separately. The captured snapshot does NOT establish
trusted identity, complete closure, exclusive supervision or a continuous trace.
"""
import base64
import binascii
import os
import selectors
import stat
import subprocess
import time

from authorization import Hold, canonical, digest, hex64, need
import aws_install_no_start as n

CAPTURE_DOMAIN = "CJ_P026_AWS_GUEST_RAW_READBACK_V1"
MAX_RAW = 4 * 1024 * 1024
ENV = {"PATH":"/usr/sbin:/usr/bin:/sbin:/bin", "LANG":"C", "LC_ALL":"C"}
COMMANDS = (
    ("inventory", ("/usr/bin/dpkg-query", "-W", "-f=${Package}\t${Architecture}\t${Version}\t${Status}\n")),
    ("audit", ("/usr/bin/dpkg", "--audit")),
    ("jobs", ("/usr/bin/systemctl", "list-jobs", "--no-pager", "--no-legend")),
    *((u, ("/usr/bin/systemctl", "show", "--no-pager",
           "--property=LoadState,ActiveState,SubState,UnitFileState,MainPID,FragmentPath,DropInPaths", u))
      for u in n.UNITS),
)


def _stat_key(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid, s.st_nlink,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns)


def _fixed_file(path, cap=MAX_RAW):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and before.st_uid == 0
             and before.st_mode & 0o022 == 0 and before.st_size <= cap, "unsafe readback file")
        data = bytearray()
        while len(data) <= cap:
            chunk = os.read(fd, min(65536, cap+1-len(data)))
            if not chunk:
                break
            data.extend(chunk)
        need(len(data) <= cap and _stat_key(before) == _stat_key(os.fstat(fd))
             == _stat_key(os.lstat(path)), "readback file changed")
        return bytes(data), before
    finally:
        os.close(fd)


def _boot_id():
    # procfs reports nominal size zero; use a bounded read, not file size.
    raw, _ = _fixed_file("/proc/sys/kernel/random/boot_id", 128)
    need(len(raw) == 37 and raw.endswith(b"\n"), "unexpected boot identity")
    return digest(raw)


def _identity_guard(expected_boot_sha256):
    need(os.geteuid() == 0 and hex64(expected_boot_sha256), "Owner root and explicit boot pin required")
    # /etc/os-release can legitimately be an immutable distro symlink;
    # read well-known canonical usr/lib origin, not an arbitrary symlink.
    raw, _ = _fixed_file("/usr/lib/os-release", 8192)
    lines = raw.splitlines()
    need(b"ID=debian" in lines and (b'VERSION_ID="13"' in lines or b"VERSION_ID=13" in lines)
         and os.uname().sysname == "Linux" and os.uname().machine == "x86_64",
         "not the reviewed Debian 13 amd64 platform")
    pid1, _ = _fixed_file("/proc/1/comm", 128)
    need(pid1.strip() == b"systemd" and _boot_id() == expected_boot_sha256,
         "not the expected systemd Guest generation")


def _inventory(raw):
    try:
        rows = [line.split("\t") for line in raw.decode("utf-8", "strict").splitlines()]
        need(rows and all(len(row) == 4 for row in rows), "unexpected inventory format")
        rows.sort(key=lambda row: row[0])
        n._inventory(rows)  # reuse exact preflight pin/conflict/inventory checks
        return rows
    except (TypeError, ValueError, UnicodeError):
        raise Hold("invalid full dpkg inventory") from None


def _path_observation(path, *, hash_file=False):
    try:
        s = os.lstat(path)
    except FileNotFoundError:
        return {"kind":"absent-lstat"}
    result = {"mode":stat.S_IMODE(s.st_mode), "uid":s.st_uid, "gid":s.st_gid,
              "nlink":s.st_nlink,
              "kind":"regular" if stat.S_ISREG(s.st_mode) else
                     "directory" if stat.S_ISDIR(s.st_mode) else
                     "symlink" if stat.S_ISLNK(s.st_mode) else "other"}
    if hash_file:
        need(result["kind"] == "regular", "fixed helper or trigger not regular")
        data, after = _fixed_file(path)
        need(_stat_key(s) == _stat_key(after), "fixed helper or trigger changed")
        result["sha256"] = digest(data)
    return result


class CaptureHalted(Hold):
    """Partial original bytes only, never a valid command result."""
    def __init__(self, receipt):
        super().__init__("Guest capture UNKNOWN_NO_RETRY")
        self.receipt = receipt


def _receipt(label, argv, started, ended, code, buf, status):
    return {"label":label, "argv":list(argv), "started_ns":started, "ended_ns":ended,
            "exit":code, "status":status,
            **{name:base64.b64encode(raw).decode("ascii") for name,raw in buf.items()}}


def _collect_fixed(label, argv, deadline_ns):
    """Fixed read-only commands; no caller command, shell or fallback."""
    need((label, argv) in COMMANDS, "unknown readback command")
    executable = os.lstat(argv[0])
    need(stat.S_ISREG(executable.st_mode) and executable.st_uid == 0
         and executable.st_mode & 0o022 == 0, "readback executable not protected")
    started = time.monotonic_ns()
    end = min(deadline_ns, started+15_000_000_000)
    need(started < end, "readback window expired")
    # No privileged mutation command is present. Cap bytes while reading.
    buf = {"stdout":bytearray(), "stderr":bytearray()}
    proc = None
    try:
        proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, env=ENV, cwd="/", close_fds=True)
        with selectors.DefaultSelector() as sel:
            for stream, name in ((proc.stdout,"stdout"),(proc.stderr,"stderr")):
                sel.register(stream, selectors.EVENT_READ, name)
            while sel.get_map():
                remain = (end-time.monotonic_ns())/1e9
                need(remain > 0, "readback command timeout")
                events = sel.select(remain)
                need(events, "readback command timeout")
                for key, _ in events:
                    data = os.read(key.fileobj.fileno(), 65536)
                    if not data:
                        sel.unregister(key.fileobj)
                    else:
                        available = MAX_RAW - sum(map(len,buf.values()))
                        buf[key.data].extend(data[:available])
                        need(len(data) <= available, "readback output cap; prefix only")
        remaining = (end-time.monotonic_ns())/1e9
        need(remaining > 0, "readback command timeout")
        code = proc.wait(timeout=remaining)
        ended = time.monotonic_ns()
        need(ended <= end and _stat_key(executable) == _stat_key(os.lstat(argv[0])),
             "readback deadline or executable drift")
        return _receipt(label, argv, started, ended, code, buf, "COMPLETE_READBACK")
    except (Hold, OSError, subprocess.SubprocessError):
        # Preserve the bounded original prefix; never call it complete.
        raise CaptureHalted(_receipt(label, argv, started, time.monotonic_ns(),
                                    None, buf, "UNKNOWN_NO_RETRY_PREFIX_ONLY")) from None
    finally:
        if proc is not None:
            try:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait(timeout=2)
            finally:
                proc.stdout.close()
                proc.stderr.close()


def decode_receipt_output(row):
    """Decode only canonical, bounded Base64; retain the original row unchanged."""
    decoded = []
    for name in ("stdout", "stderr"):
        raw = row[name]
        need(type(raw) is str and len(raw) <= 4*((MAX_RAW+2)//3), "bounded Base64")
        try:
            value = base64.b64decode(raw, validate=True)
        except (ValueError, binascii.Error):
            raise Hold("invalid command Base64") from None
        need(base64.b64encode(value).decode("ascii") == raw, "noncanonical Base64")
        decoded.append(value)
    need(sum(map(len, decoded)) <= MAX_RAW, "bounded receipt")
    return tuple(decoded)


def collect_guest_preflight(*, expected_boot_sha256, window_binding_sha256, deadline_ns):
    """After separate Owner approval. A failed observation preserves prior originals."""
    started = time.monotonic_ns()
    need(hex64(window_binding_sha256) and type(deadline_ns) is int
         and started < deadline_ns, "approved original readback window")
    _identity_guard(expected_boot_sha256)
    captures = []
    paths, files = {}, {}
    def result(status, inventory=None):
        return canonical({"schema":CAPTURE_DOMAIN,"guest":["debian","13","amd64"],
                          "boot_id_sha256":expected_boot_sha256,
                          "window_binding_sha256":window_binding_sha256,"deadline_ns":deadline_ns,
                          "capture_started_ns":started,"capture_ended_ns":time.monotonic_ns(),
                          "command_results":captures,"inventory":inventory,"paths":paths,
                          "helpers_and_triggers":files,"status":status,
                          "runtime_authorization":"HOLD",
                          "complete_dependency_closure":"NOT_ESTABLISHED",
                          "trusted_supervisor":"NOT_ESTABLISHED"})
    try:
        inventory = None
        for label, argv in COMMANDS:
            try:
                row = _collect_fixed(label, argv, deadline_ns)
            except CaptureHalted as stopped:
                captures.append(stopped.receipt)
                return result("UNKNOWN_NO_RETRY_PREFIX_ONLY")
            captures.append(row)
            stdout, stderr = decode_receipt_output(row)
            need(row["status"] == "COMPLETE_READBACK" and type(row["exit"]) is int
                 and row["exit"] == 0 and not stderr, "unsuccessful command observation")
            if label == "inventory":
                inventory = _inventory(stdout)
        need(inventory is not None, "inventory missing")
        for path in n.ABSENT_PATHS:
            paths[path] = _path_observation(path)
        for path,_ in (*n.HELPERS, *n.TRIGGER_PINS):
            files[path] = _path_observation(path, hash_file=True)
        _identity_guard(expected_boot_sha256)
        need(time.monotonic_ns() < deadline_ns, "readback window ended")
        return result("COMPLETE_READBACK", inventory)
    except (Hold, OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError, OverflowError):
        return result("UNKNOWN_NO_RETRY")


def activate_live(*args, **kwargs):
    raise Hold("trusted same-Guest capture and actual install supervisor remain HOLD")
