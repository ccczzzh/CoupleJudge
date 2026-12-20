"""Targeted STEP-01 proof: no Docker/socket connection or fixture activation."""
import os
import select
import stat
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import engine_identity as identity
from authorization import Hold
from transport import Generation
from trusted_helper import process_start


class LinuxEndpointPreflightTests(unittest.TestCase):
    @unittest.skipUnless(hasattr(os, "pidfd_open"), "Linux pidfd API unavailable")
    def test_kernel_handle_own_process_only(self):
        pid = os.getpid()
        start = process_start(pid)
        opened = []
        real_open = os.pidfd_open

        def capture(*args):
            fd = real_open(*args)
            opened.append(fd)
            return fd

        with patch.object(identity.os, "pidfd_open", side_effect=capture):
            with identity._pinned_linux_process(pid, start) as ensure_live:
                ensure_live()
                self.assertFalse(os.get_inheritable(opened[0]))
        self.assertEqual(len(opened), 1)
        with self.assertRaises(OSError):
            os.fstat(opened[0])

    def test_endpoint_remains_bound_to_reviewed_pid(self):
        pid = os.getpid()
        pin = Generation("/run/cj-p026/example.sock", 1, 3, pid, process_start(pid))
        directory = SimpleNamespace(st_mode=stat.S_IFDIR | 0o700, st_uid=0, st_dev=1, st_ino=2)
        endpoint = SimpleNamespace(st_mode=stat.S_IFSOCK | 0o600, st_uid=0, st_dev=1, st_ino=3)
        with patch.object(identity.os, "lstat", side_effect=[directory, endpoint] * 2) as lstat:
            self.assertEqual(identity.observe_linux_endpoint(pin), pin)
        self.assertEqual(lstat.call_count, 4)

    def test_rejects_pre_open_generation_mismatch(self):
        with patch.object(identity, "process_start", return_value=21), \
             patch.object(identity.os, "pidfd_open") as opener:
            with self.assertRaisesRegex(Hold, "drift before pidfd"):
                with identity._pinned_linux_process(17, 20):
                    self.fail("unverified handle")
            opener.assert_not_called()

    def test_exit_after_read_invalidates_observation_and_closes_handle(self):
        poller = Mock()
        poller.poll.side_effect = [[], [], [(8, select.POLLIN)]]
        with patch.object(identity, "process_start", return_value=20), \
             patch.object(identity.os, "pidfd_open", return_value=8), \
             patch.object(identity.os, "get_inheritable", return_value=False), \
             patch.object(identity.Path, "read_text", return_value="Pid:\t17\n"), \
             patch.object(identity.select, "poll", return_value=poller), \
             patch.object(identity.os, "close") as close:
            with self.assertRaisesRegex(Hold, "exited"):
                with identity._pinned_linux_process(17, 20):
                    pass
            close.assert_called_once_with(8)

    def test_rejects_pidfd_with_different_procfs_pid(self):
        with patch.object(identity, "process_start", return_value=20), \
             patch.object(identity.os, "pidfd_open", return_value=8), \
             patch.object(identity.os, "get_inheritable", return_value=False), \
             patch.object(identity.Path, "read_text", return_value="Pid:\t99\n"), \
             patch.object(identity.os, "close") as close:
            with self.assertRaisesRegex(Hold, "procfs PID"):
                with identity._pinned_linux_process(17, 20):
                    self.fail("unverified handle")
            close.assert_called_once_with(8)

    def test_absent_pidfd_does_not_fall_back(self):
        with patch.object(identity.os, "pidfd_open", None), \
             patch.object(identity, "process_start") as read_start:
            with self.assertRaisesRegex(Hold, "unavailable"):
                with identity._pinned_linux_process(17, 20):
                    self.fail("unverified handle")
            read_start.assert_not_called()
