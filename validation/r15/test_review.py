"""Offline-only R15 result contract regression tests (not the 34-process laboratory)."""
from __future__ import annotations
import copy
import json
import sys
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from review import (EvidenceRefused, assert_branch_delta_is_validation_only,
                    read_evidence, validate_synthetic_evidence)

class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good=read_evidence(HERE/"R15_LOCAL_EVIDENCE.json")
    def reject(self,key,bad):
        evidence=copy.deepcopy(self.good)
        evidence[key]=bad
        with self.assertRaises(EvidenceRefused):
            validate_synthetic_evidence(evidence)
    def test_evidence_accepts_only_lab_scope(self):
        result=validate_synthetic_evidence(self.good)
        self.assertTrue(result["r15_offline_evidence_consistent"])
        self.assertEqual(result["production_release"],"NO-GO")
    def test_protected_source_diff(self):
        assert_branch_delta_is_validation_only(HERE.parents[1])
    def test_release_enabled_must_be_false(self):
        self.reject("release_enabled",True)
    def test_real_database_access_must_be_false(self):
        self.reject("real_database_access",True)
    def test_production_owners_cannot_be_marked_verified(self):
        self.reject("real_production_owners_verified",True)
    def test_os_attestation_cannot_be_marked_verified(self):
        self.reject("real_os_identity_attestation",True)
    def test_windows_main_cannot_be_marked_checked(self):
        self.reject("main_g01_windows_pin_checked",True)
    def test_open_gates_remain_nine(self):
        self.reject("open_release_gates",8)
    def test_unit_count_is_pinned(self):
        self.reject("unit_tests_passed",17)
    def test_process_check_count_is_pinned(self):
        self.reject("scenario_checks_passed",33)
    def test_all_scenarios_cleaned(self):
        self.reject("phases_cleaned",3)
    def test_temp_fixture_is_cleaned(self):
        self.reject("temp_fixture_cleaned",False)
    def test_fake_pid_is_reported(self):
        evidence=copy.deepcopy(self.good)
        evidence["negative_identity_proof"]["fake_pid_accepted"]=False
        with self.assertRaises(EvidenceRefused):validate_synthetic_evidence(evidence)
    def test_multi_instance_gap_is_reported(self):
        evidence=copy.deepcopy(self.good)
        evidence["negative_identity_proof"]["multi_instance_per_role_supported"]=True
        with self.assertRaises(EvidenceRefused):validate_synthetic_evidence(evidence)
    def test_migration_remains_unauthorized(self):
        self.reject("migration_authorized",True)
    def test_downgraded_mode_rejected(self):
        self.reject("mode","real-deployment")
    def test_missing_result_rejected(self):
        self.reject("result","PASS")
    def test_no_truthy_bool_int_coercion(self):
        self.reject("unit_tests_passed",True)

if __name__=="__main__":unittest.main()
