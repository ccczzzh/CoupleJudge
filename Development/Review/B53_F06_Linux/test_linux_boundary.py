"""Disposable ext4 fixtures only. Never use real role keys or business inputs."""
import concurrent.futures
from dataclasses import replace
import multiprocessing as mp
import os
import select
from pathlib import Path
import socket
import sys
import tempfile
import time
import unittest
import uuid

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, utils

import g01_send_supervisor_candidate as watchdog
import linux_boundary as f


def sign(key, data):
    pair = utils.decode_dss_signature(key.sign(data, ec.ECDSA(hashes.SHA256())))
    return b"".join(i.to_bytes(32, "big") for i in pair)


def worker(path, mode):
    with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as conn:
        conn.settimeout(4)
        conn.connect(path)
        nonce = conn.recv(32)
        if mode == "timeout":
            time.sleep(10)
        if not nonce:
            return
        conn.sendall(nonce)
        if conn.recv(2) != b"ok":
            return
        if mode == "crash":
            os._exit(17)
        if mode != "no_lease":
            lease = watchdog.arm(1.0)
            if mode != "incomplete":
                watchdog.disarm(lease)
        if mode == "descendant":
            # Exec closes the watchdog descriptors. Leave the original
            # session too, so process-group cleanup would be insufficient.
            os.posix_spawn(sys.executable, [sys.executable, "-B", __file__, "--linger"],
                           os.environ, setsid=True)


def observer(channel, path, mode, fixture_scalar):
    key = ec.derive_private_key(fixture_scalar, ec.SECP256R1())
    if mode == "impostor":
        key = ec.generate_private_key(ec.SECP256R1())

    def attest(data):
        launch = data.startswith(b'["launch",')
        if mode == "no_audit" and not launch:
            os._exit(0)
        if mode == "old_report" and not launch:
            import json
            data = f.encode(json.loads(data)[:2])
        return sign(key, data + (b"!" if mode == "tamper" and not launch else b""))

    def supervise(*args, **kwargs):
        result = watchdog.supervise(*args, **kwargs)
        if mode == "descendant" and result == f.SUCCESS:
            child, = Path("/proc/thread-self/children").read_text().split()
            state = Path(f"/proc/{child}/stat").read_bytes().rsplit(b") ", 1)[1].split()[0]
            if state in (b"R", b"S"):
                (Path(path).parent / "survivor").write_text(child)
        return result

    if mode == "no_namespace":
        # The old topology (ordinary observer and worker) has no PID 1.
        channel.sendall(f"{os.getpid()} {os.getpid()}".encode())
        channel.settimeout(3)
        channel.recv(1)
        return
    try:
        f.observe(supervise, worker, (path, mode), channel, attest)
    except PermissionError:
        os._exit(74)
    if mode == "cleanup_failed":
        os._exit(19)


def parked(channel):
    channel.send_bytes(str(os.getpid()).encode())
    time.sleep(10)


def parent(channel):
    watchdog.supervise(parked, (channel,), lifetime=6)


class Boundary(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory(dir="/tmp")
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)
        self.fd = os.open(root.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        self.addCleanup(os.close, self.fd)
        self.owner, self.builder, audit = [ec.generate_private_key(ec.SECP256R1()) for _ in range(3)]
        self.fixture_scalar = audit.private_numbers().private_value
        self.inputs = {k: k.encode() for k in ("source", "recipe", "toolchain", "registry",
                      "governance", "issuer", "controller", "observer", "report_schema")}
        self.inputs["source"] = Path(f.__file__).read_bytes()
        self.inputs["observer"] = Path(watchdog.__file__).read_bytes()
        snapshot = self.snapshot()
        self.policy = f.Policy("fixture", self.owner.public_key(), self.builder.public_key(),
                               audit.public_key(), os.getuid(), os.getuid(), f.digest(snapshot))
        now = int(time.time())
        self.approval = f.Approval(uuid.uuid4(), "fixture", f.SCOPE, f.digest(snapshot), now, now+60)
        self.signature = sign(self.owner, self.approval.payload())
        self.build = sign(self.builder, snapshot)

    def snapshot(self):
        return f.measure("a"*40, "b"*40, self.inputs)

    def run_case(self, mode="normal"):
        path = str(self.root / uuid.uuid4().hex)
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener:
            listener.bind(path)
            listener.listen(1)
            left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
            with left, right:
                proc = mp.get_context("spawn").Process(
                    target=observer, args=(right, path, mode, self.fixture_scalar))
                proc.start()
                self.addCleanup(proc.close)
                right.close()
                return f.issue(self.policy, self.approval, self.signature, self.build, self.snapshot,
                               self.fd, proc, left, listener, 0.7 if mode == "timeout" else 5)

    def test_success_then_replay(self):
        report = self.run_case()
        self.assertIn(report.hex().encode(), next(self.root.glob("*.audit")).read_bytes())
        with self.assertRaises(FileExistsError):
            self.run_case()

    def test_concurrent_exclusive_reservation(self):
        def reserve(_):
            try:
                f.record(self.fd, self.approval, "issued", b"test")
                return 1
            except FileExistsError:
                return 0
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            self.assertEqual(sum(pool.map(reserve, range(32))), 1)

    def test_invalid_signers_and_inputs(self):
        p, a = self.policy, self.approval
        for name in self.inputs:
            self.inputs[name] += b"!"
            with self.assertRaises(InvalidSignature):
                p.check(a, self.signature, self.build, self.snapshot())
            self.inputs[name] = self.inputs[name][:-1]
        with self.assertRaises(InvalidSignature):
            p.check(a, sign(self.builder, a.payload()), self.build, self.snapshot())
        with self.assertRaises(PermissionError):
            replace(p, builder_key=p.owner_key).check(a, self.signature, self.build, self.snapshot())

    def test_scope_expiry_and_owner(self):
        for change in (dict(scope="B53/F06/R33/native-only"), dict(owner="other"),
                       dict(end=int(time.time())), dict(start=int(time.time())+30),
                       dict(ident=uuid.UUID(int=0))):
            a = replace(self.approval, **change)
            with self.assertRaises(PermissionError):
                self.policy.check(a, sign(self.owner, a.payload()), self.build, self.snapshot())

    def test_wrong_parent_and_peer(self):
        with self.assertRaises(PermissionError), f.held(os.getpid(), 0, os.getuid()):
            self.fail()
        left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        with left, right, self.assertRaises(PermissionError):
            f.redeem(left, os.getpid()+1, os.getuid(), [], time.monotonic()+1, b"x"*32)

    def test_timeout(self):
        with self.assertRaises(TimeoutError):
            self.run_case("timeout")
        self.assertFalse(list(self.root.glob("*.consumed")))

    def test_no_namespace_no_issue(self):
        with self.assertRaises(PermissionError):
            self.run_case("no_namespace")
        self.assertFalse(list(self.root.glob("*.issued")))
        self.assertFalse(list(self.root.glob("*.audit")))

    def test_worker_exited_live_descendant(self):
        with self.assertRaises(PermissionError):
            self.run_case("descendant")
        self.assertTrue(list(self.root.glob("*.consumed")))
        self.assertFalse(list(self.root.glob("*.audit")))
        pid = int((self.root / "survivor").read_text())
        for _ in range(100):
            if not Path(f"/proc/{pid}").exists():
                break
            time.sleep(.01)
        self.assertFalse(Path(f"/proc/{pid}").exists())

    def test_parent_death(self):
        ctx = mp.get_context("spawn")
        reader, writer = ctx.Pipe(False)
        with reader, writer:
            proc = ctx.Process(target=parent, args=(writer,))
            proc.start()
            try:
                self.assertTrue(reader.poll(4))
                fd = os.pidfd_open(int(reader.recv_bytes(32)))
                self.addCleanup(os.close, fd)
                self.assertFalse(select.select([fd], [], [], 0)[0])
            finally:
                proc.kill()
                proc.join(2)
                proc.close()
            self.assertTrue(select.select([fd], [], [], 2)[0])

    def test_untrusted_observer(self):
        with self.assertRaises(InvalidSignature):
            self.run_case("impostor")
        self.assertFalse(list(self.root.glob("*.issued")))

    def test_changed_snapshot_before_consume(self):
        original = self.snapshot
        calls = 0

        def changed():
            nonlocal calls
            calls += 1
            if calls == 3:
                self.inputs["controller"] += b"!"
            return original()

        self.snapshot = changed
        with self.assertRaises(InvalidSignature):
            self.run_case()
        self.assertTrue(list(self.root.glob("*.issued")))
        self.assertFalse(list(self.root.glob("*.consumed")))

    def test_failed_cleanup_after_signed_report(self):
        with self.assertRaises(PermissionError):
            self.run_case("cleanup_failed")
        self.assertTrue(list(self.root.glob("*.consumed")))
        self.assertFalse(list(self.root.glob("*.audit")))

    def test_store_mode_and_symlink(self):
        with tempfile.TemporaryDirectory(dir=self.root) as child:
            os.symlink(child, self.root / (self.approval.ident.hex + ".issued"))
            with self.assertRaises(FileExistsError):
                f.record(self.fd, self.approval, "issued", b"test")
        fd = os.open("/tmp", os.O_DIRECTORY | os.O_RDONLY)
        self.addCleanup(os.close, fd)
        with self.assertRaises(PermissionError):
            f.record(fd, self.approval, "issued", b"test")

    def test_failed_observation(self):
        for mode in ("tamper", "crash", "no_lease", "incomplete", "no_audit", "old_report"):
            with self.subTest(mode=mode):
                self.approval = replace(self.approval, ident=uuid.uuid4())
                self.signature = sign(self.owner, self.approval.payload())
                with self.assertRaises(PermissionError if mode == "no_audit" else InvalidSignature):
                    self.run_case(mode)
                self.assertFalse(list(self.root.glob("*.audit")))
                self.assertTrue((self.root / (self.approval.ident.hex+".consumed")).exists())


if __name__ == "__main__":
    if sys.argv[1:] == ["--linger"]:
        time.sleep(8)
        sys.exit(0)
    unittest.main()
