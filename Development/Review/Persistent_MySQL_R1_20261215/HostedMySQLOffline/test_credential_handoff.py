import os
import unittest
from unittest.mock import patch
from authorization import Hold
from credential_handoff import OfflineCredentialHandoff

class CredentialHandoffTests(unittest.TestCase):
    def test_read_end_non_inheritable_eof_and_disposal(self):
        handoff = OfflineCredentialHandoff(verify_binding=lambda value: value == "fixture")
        with handoff.deliver("fixture") as fd:
            self.assertFalse(os.get_inheritable(fd))
            self.assertRegex(os.read(fd, 128), b"^[A-Za-z0-9]{48}$")
            self.assertEqual(os.read(fd, 1), b"")
        with self.assertRaises(OSError):
            os.fstat(fd)
        with self.assertRaises(Hold):
            with handoff.deliver("fixture"):
                self.fail("must be one-shot")

    def test_wrong_binding_precedes_credential_generation(self):
        handoff = OfflineCredentialHandoff(verify_binding=lambda value: False)
        with patch("credential_handoff.secrets.randbelow") as random:
            with self.assertRaises(Hold):
                with handoff.deliver("wrong"):
                    self.fail("must reject")
            random.assert_not_called()

    def test_consumer_failure_disposes_read_end(self):
        handoff = OfflineCredentialHandoff(verify_binding=lambda value: True)
        with self.assertRaisesRegex(ValueError, "fixture"):
            with handoff.deliver(None) as fd:
                raise ValueError("fixture")
        with self.assertRaises(OSError):
            os.fstat(fd)

    def test_live_entry_stops(self):
        with self.assertRaises(Hold):
            OfflineCredentialHandoff(verify_binding=lambda _: True).activate_live()
