"""P1B-4 native IPC peer negative tests; freshly-created TEMP only.

Windows actually exercises AF_PIPE / GetNamedPipeClientProcessId.
Linux actually exercises AF_UNIX / SO_PEERCRED. No TCP/pickle for this IPC.
Never opens real project DB, executes migrations, or runs a production server.
"""
from __future__ import annotations

import multiprocessing as mp
import os
from pathlib import Path
import secrets
import sys
import tempfile
import unittest

from native_ipc import NativeClient, NativeRefused, server_main, temp_root


def real_worker(pipe):
    try:
        endpoint,family=pipe.recv()
        native=NativeClient(endpoint,family,"worker-p1b4")
        native.register()
        pipe.send({"ready":True,"pid":os.getpid()})
        while True:
            action=pipe.recv()
            if action=="good":
                lease=native.request("acquire","api")
                verified=native.request("verify",lease)
                native.request("release",lease)
                pipe.send({"verified":verified is True,
                           "pid":os.getpid()})
            elif action=="claimed_other":
                try:native.request("snapshot",owner="another-worker")
                except NativeRefused:pipe.send({"denied":True})
                else:pipe.send({"denied":False})
            elif action=="fake_pid":
                try:native.request("snapshot",pid=os.getpid()+999)
                except NativeRefused:pipe.send({"denied":True})
                else:pipe.send({"denied":False})
            elif action=="unprivileged_fence":
                try:native.request("fence")
                except NativeRefused:pipe.send({"denied":True})
                else:pipe.send({"denied":False})
            elif action=="hold":
                lease=native.request("acquire","api")
                connection_id=secrets.token_hex(24)
                proof=native.request("physical_open",lease,connection_id)
                native.request("checkout",lease,connection_id)
                pipe.send({"held":True,"proof":len(proof),"pid":os.getpid()})
            elif action=="ack":
                pipe.send({"mode":native.ack()})
            elif action=="stop":
                pipe.send({"stopped":True})
                break
            else:
                raise RuntimeError("UNKNOWN_TEST_ACTION")
    except BaseException as exc:
        try:pipe.send({"error":type(exc).__name__,"message":str(exc)[:150]})
        except Exception:pass
        raise
    finally:pipe.close()


class TestNativeKernelPeer(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="BTWN_P1B4_")
        self.root=Path(self.tmp.name)
        self.ctx=mp.get_context("spawn")
        parent,child=self.ctx.Pipe()
        self.worker_pipe=parent
        self.worker=self.ctx.Process(target=real_worker,args=(child,),daemon=False)
        self.worker.start();child.close()
        self.supervisor,self._server_child=self.ctx.Pipe()
        self.server=self.ctx.Process(target=server_main,
                                    args=(str(self.root),{"worker-p1b4":self.worker.pid},
                                          self._server_child),daemon=False)
        self.server.start()
        self._server_child.close()
        if not self.supervisor.poll(15):
            raise RuntimeError("P1B4_NATIVE_SERVER_START_TIMEOUT")
        status=self.supervisor.recv()
        if not status.get("ready"):
            raise RuntimeError("P1B4_NATIVE_SERVER_START_FAILED")
        self.address=status["address"];self.family=status["family"]
        self.worker_pipe.send((self.address,self.family))
        if not self.worker_pipe.poll(15):
            raise RuntimeError("P1B4_NATIVE_CLIENT_READY_TIMEOUT")
        hello=self.worker_pipe.recv()
        if hello.get("ready") is not True or hello.get("pid")!=self.worker.pid:
            raise RuntimeError("P1B4_NATIVE_CLIENT_NOT_READY:"+str(hello))

    def send(self,action):
        self.assertTrue(self.worker.is_alive())
        self.worker_pipe.send(action)
        self.assertTrue(self.worker_pipe.poll(15),"worker call timed out")
        message=self.worker_pipe.recv()
        self.assertNotIn("error",message)
        return message

    def supervisor_cmd(self,op):
        self.supervisor.send({"op":op})
        self.assertTrue(self.supervisor.poll(15),"supervisor timed out")
        result=self.supervisor.recv()
        self.assertTrue(result.get("ok"),str(result))
        return result["value"]

    def tearDown(self):
        try:
            if self.worker.is_alive():
                try:self.worker_pipe.send("stop")
                except (OSError,EOFError):pass
                self.worker.join(timeout=4)
            if self.worker.is_alive():self.worker.kill()
            self.worker.join(timeout=4)
            if self.server.is_alive():
                try:
                    self.supervisor_cmd("stop")
                    # wake the server's native accept() so it can exit
                    from multiprocessing.connection import Client
                    with Client(self.address,family=self.family):pass
                except (OSError,EOFError,RuntimeError):
                    pass
                self.server.join(timeout=4)
            if self.server.is_alive():self.server.kill()
            self.server.join(timeout=4)
            self.supervisor.close()
            self.worker_pipe.close()
        finally:
            self.tmp.cleanup()

    def test_01_normal_kernel_peer_and_private_supervisor_fence(self):
        good=self.send("good")
        self.assertTrue(good["verified"])
        self.assertEqual(good["pid"],self.worker.pid)
        snap=self.supervisor_cmd("snapshot")
        self.assertTrue(snap["kernel_peer_os_identity_attested"])
        self.assertGreaterEqual(snap["native_peer_checked_calls"],4)
        self.assertEqual(snap["registered"],["worker-p1b4"])
        self.assertFalse(snap["production_approved"])
        self.assertTrue(self.supervisor_cmd("fence"))
        self.assertEqual(self.send("ack")["mode"],"LOCKOUT")
        self.assertEqual(self.supervisor_cmd("snapshot")["mode"],"LOCKOUT")

    def test_02_os_identity_not_client_pid_or_owner(self):
        self.assertTrue(self.send("fake_pid")["denied"])
        self.assertTrue(self.send("claimed_other")["denied"])
        self.assertTrue(self.send("unprivileged_fence")["denied"])
        # Parent supervisor does not have the worker's native peer PID.
        with self.assertRaises(NativeRefused):
            NativeClient(self.address,self.family,"worker-p1b4").request("snapshot")
        snap=self.supervisor_cmd("snapshot")
        self.assertGreaterEqual(snap["native_peer_rejections"],4)
        self.assertEqual(snap["mode"],"OPEN")
        self.assertTrue(self.supervisor_cmd("fence"))
        self.assertEqual(self.send("ack")["mode"],"LOCKOUT")

    def test_03_worker_force_kill_preserves_orphan(self):
        hold=self.send("hold")
        self.assertEqual(hold["proof"],48)
        before=self.supervisor_cmd("snapshot")
        self.assertEqual(before["leases"],1)
        self.assertEqual(before["checkedout"],1)
        self.assertEqual(before["physical_open"],1)
        self.worker.kill()
        self.worker.join(timeout=8)
        self.assertIsNotNone(self.worker.exitcode)
        after=self.supervisor_cmd("snapshot")
        self.assertEqual(after["mode"],"LOCKOUT")
        self.assertEqual(after["lost_os_generation"],["worker-p1b4"])
        self.assertEqual(after["leases"],1)
        self.assertEqual(after["checkedout"],1)
        self.assertEqual(after["physical_open"],1)
        self.assertFalse(after["release_enabled"])

    def test_04_temp_root_cannot_escape(self):
        self.assertEqual(temp_root(self.root),self.root)
        with self.assertRaises(NativeRefused):
            temp_root(Path(tempfile.gettempdir()))


if __name__=="__main__":unittest.main()
