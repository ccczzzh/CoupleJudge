"""R16 synthetic coordinator unit regressions. No original app source is imported."""
from __future__ import annotations
import json
import os
from pathlib import Path
import tempfile
import unittest

from guard import Coordinator, Refused, ROLES, DENIED, owner_id, assert_lab_root

class GateTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix="BTWN_R16_")
        self.root=Path(self.temp.name)
        self.roster=["online_backup:a","readonly_cli:b","dev_startup:c"]
        self.gate=Coordinator.create(self.root,self.roster)
    def tearDown(self):
        self.temp.cleanup()
    def reg_all(self):
        self.gate.register("online_backup","a")
        self.gate.register("readonly_cli","b")
        self.gate.register("dev_startup","c")
    def denied(self, fn, text=None):
        with self.assertRaises(Refused) as context:
            fn()
        if text:
            self.assertEqual(str(context.exception),text)
    def test_temp_only_root(self):
        self.assertEqual(assert_lab_root(self.root),self.root.resolve())
    def test_global_temp_root_denied(self):
        self.denied(lambda: Coordinator(Path(tempfile.gettempdir())))
    def test_missing_root_denied(self):
        self.denied(lambda: Coordinator(self.root/"missing"))
    def test_new_state_open(self):
        s=self.gate.snapshot()
        self.assertEqual(s["mode"],"OPEN")
        self.assertEqual(s["expected"],sorted(self.roster))
    def test_false_authority(self):
        s=self.gate.snapshot()
        for field in ("real_os_attestation","production_interlock","migration_authorized","release_enabled"):
            self.assertIs(s[field],False)
    def test_duplicate_state_creation_denied(self):
        self.denied(lambda: Coordinator.create(self.root,self.roster),
                    "R16_STATE_EXISTS")
    def test_duplicate_roster_denied(self):
        self.denied(lambda: Coordinator.create(self.root,["online_backup:a"]*2),
                    "R16_OWNER_ROSTER_INVALID")
    def test_empty_roster_denied(self):
        self.denied(lambda: Coordinator.create(self.root,[]),
                    "R16_OWNER_ROSTER_INVALID")
    def test_invalid_roster_denied(self):
        self.denied(lambda: Coordinator.create(self.root,["unexpected:a"]),
                    "R16_OWNER_ROSTER_INVALID")
    def test_unknown_role_denied(self):
        self.denied(lambda: owner_id("migration","bad"))
    def test_bad_instance_colon_denied(self):
        self.denied(lambda: owner_id("online_backup","xx:yy"))
    def test_bad_instance_long_denied(self):
        self.denied(lambda: owner_id("online_backup","a"*33))
    def test_pid_self_registered(self):
        self.assertEqual(self.gate.register("online_backup","a"),"online_backup:a")
        self.assertEqual(self.gate.snapshot()["owners"]["online_backup:a"]["pid"],os.getpid())
    def test_duplicate_register_denied(self):
        self.gate.register("online_backup","a")
        self.denied(lambda: self.gate.register("online_backup","a"),
                    "R16_OWNER_REGISTER_DUPLICATE")
    def test_unknown_records_uncertainty(self):
        self.denied(lambda: self.gate.register("online_backup","rogue"),
                    "R16_OWNER_REGISTER_UNKNOWN")
        self.assertIn("online_backup:rogue",self.gate.snapshot()["unknown"])
    def test_unknown_prevents_fence(self):
        self.reg_all()
        self.denied(lambda:self.gate.register("online_backup","rogue"))
        self.denied(self.gate.fence,"R16_ROSTER_UNKNOWN_OR_INCOMPLETE")
    def test_incomplete_roster_denies_fence(self):
        self.gate.register("online_backup","a")
        self.denied(self.gate.fence,"R16_ROSTER_UNKNOWN_OR_INCOMPLETE")
    def test_initial_lease_before_fence(self):
        self.reg_all()
        token=self.gate.admit("online_backup:a","online_backup")
        self.assertTrue(self.gate.snapshot()["leases"][token]["handle_held"])
    def test_backup_handle_blocks_finish(self):
        self.reg_all()
        token=self.gate.admit("online_backup:a","online_backup")
        self.denied(lambda:self.gate.finish("online_backup:a",token),
                    "R16_HANDLE_NOT_RELEASED")
    def test_backup_handle_release_then_finish(self):
        self.reg_all()
        token=self.gate.admit("online_backup:a","online_backup")
        self.assertTrue(self.gate.release_handle("online_backup:a",token))
        self.assertTrue(self.gate.finish("online_backup:a",token))
    def test_finished_lease_cannot_finish_twice(self):
        self.reg_all()
        token=self.gate.admit("readonly_cli:b","readonly_cli")
        self.gate.finish("readonly_cli:b",token)
        self.denied(lambda:self.gate.finish("readonly_cli:b",token),
                    "R16_LEASE_NOT_OWNED")
    def test_foreign_lease_cannot_release(self):
        self.reg_all()
        token=self.gate.admit("online_backup:a","online_backup")
        self.denied(lambda:self.gate.release_handle("readonly_cli:b",token),
                    "R16_LEASE_NOT_OWNED")
    def test_unregistered_admission_denied(self):
        self.denied(lambda:self.gate.admit("online_backup:a","online_backup"),
                    "R16_OWNER_PROCESS_MISMATCH")
    def test_role_action_mismatch_denied(self):
        self.reg_all()
        self.denied(lambda:self.gate.admit("online_backup:a","readonly_cli"),
                    "R16_ROLE_ACTION_MISMATCH")
    def test_all_migration_actions_always_denied(self):
        self.reg_all()
        for action in DENIED:
            self.denied(lambda a=action:self.gate.admit("online_backup:a",a),
                        "R16_MIGRATION_OR_UNKNOWN_ENTRYPOINT_DENIED")
    def test_unknown_action_denied(self):
        self.reg_all()
        self.denied(lambda:self.gate.admit("online_backup:a","arbitrary"),
                    "R16_MIGRATION_OR_UNKNOWN_ENTRYPOINT_DENIED")
    def test_ack_before_fence_denied(self):
        self.reg_all()
        self.denied(lambda:self.gate.ack("online_backup:a"),"R16_ACK_REQUIRES_FENCE")
    def test_fence_written_to_disk(self):
        self.reg_all()
        self.gate.fence()
        self.assertIs(Coordinator(self.root).snapshot()["fence_written"],True)
    def test_new_admissions_denied_after_fence(self):
        self.reg_all()
        self.gate.fence()
        self.denied(lambda:self.gate.admit("readonly_cli:b","readonly_cli"),
                    "R16_FENCED_NEW_ENTRYPOINT_DENIED")
    def test_new_registration_denied_after_fence(self):
        self.reg_all()
        self.gate.fence()
        self.denied(lambda:self.gate.register("online_backup","a"),
                    "R16_OWNER_REGISTER_LOCKED")
    def test_active_lease_blocks_ack(self):
        self.reg_all()
        self.gate.admit("readonly_cli:b","readonly_cli")
        self.gate.fence()
        self.denied(lambda:self.gate.ack("readonly_cli:b"),
                    "R16_ACTIVE_LEASE_BLOCKS_ACK")
    def test_all_acks_required_for_lockout(self):
        self.reg_all()
        self.gate.fence()
        self.assertEqual(self.gate.ack("online_backup:a"),"FENCED")
        self.assertEqual(self.gate.ack("readonly_cli:b"),"FENCED")
        self.assertEqual(self.gate.ack("dev_startup:c"),"LOCKOUT")
        self.assertEqual(Coordinator(self.root).snapshot()["mode"],"LOCKOUT")
    def test_lockout_rejects_future_admit(self):
        self.reg_all()
        self.gate.fence()
        for name in self.roster:self.gate.ack(name)
        self.denied(lambda:self.gate.admit("readonly_cli:b","readonly_cli"),
                    "R16_FENCED_NEW_ENTRYPOINT_DENIED")
    def test_lockout_no_re_registration(self):
        self.reg_all()
        self.gate.fence()
        for name in self.roster:self.gate.ack(name)
        self.denied(lambda:self.gate.register("online_backup","a"),
                    "R16_OWNER_REGISTER_LOCKED")
    def test_forge_pid_refused(self):
        self.reg_all()
        self.gate._mutate(lambda s:s["owners"]["online_backup:a"].update(
            {"pid":os.getpid()+99}))
        self.denied(lambda:self.gate.admit("online_backup:a","online_backup"),
                    "R16_OWNER_PROCESS_MISMATCH")
    def test_corrupt_state_fails_closed(self):
        self.gate.path.write_text("{corrupted",encoding="utf-8")
        self.denied(self.gate.snapshot,"R16_STATE_MISSING_OR_CORRUPT")
    def test_missing_state_fails_closed(self):
        self.gate.path.unlink()
        self.denied(self.gate.snapshot,"R16_STATE_MISSING_OR_CORRUPT")
    def test_forged_release_authority_rejected(self):
        self.gate._mutate(lambda s:s.update({"release_enabled":True}))
        self.denied(self.gate.snapshot,"R16_STATE_SCHEMA_OR_AUTHORITY_DENIED")
    def test_multi_instance_names_supported_but_not_attested(self):
        tmp=Path(tempfile.mkdtemp(prefix="BTWN_R16_"))
        try:
            c=Coordinator.create(tmp,["online_backup:a","online_backup:b"])
            c.register("online_backup","a")
            c.register("online_backup","b")
            self.assertEqual(len(c.snapshot()["owners"]),2)
            self.assertIs(c.snapshot()["real_os_attestation"],False)
        finally:
            import shutil
            shutil.rmtree(tmp)

if __name__=="__main__":unittest.main()
