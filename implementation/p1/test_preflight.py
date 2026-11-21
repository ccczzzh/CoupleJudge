"""P1 negative review tests; read-only pinned Git metadata and JSON only."""
from __future__ import annotations
import copy
from pathlib import Path
import tempfile
import unittest

from preflight import Refused, load, validate, review_git, PATHS


class P1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc=load()
    def deny(self,fn):
        with self.assertRaises(Refused):fn()
    def mutate(self,edit):
        data=copy.deepcopy(self.doc)
        edit(data)
        self.deny(lambda:validate(data))
    def test_01_valid_manifest_only_source_review(self):
        self.assertEqual(set(validate(self.doc)),PATHS)
    def test_02_actual_pinned_git_objects(self):
        report=review_git(validate(self.doc))
        self.assertEqual(report["main_entrypoints_verified"],19)
        self.assertEqual(report["release"],"NO-GO")
    def test_03_main_code_not_modified(self):
        self.assertFalse(review_git(validate(self.doc))["main_source_modified"])
    def test_04_real_interlocks_still_missing(self):
        self.assertFalse(review_git(validate(self.doc))["production_interlock_deployed"])
    def test_05_g01_local_is_not_reviewed(self):
        self.assertFalse(review_git(validate(self.doc))["g01_local_uncommitted_reviewed"])
    def test_06_prod_authorization_refused(self):
        self.mutate(lambda d:d.update({"production_execution_authorized":True}))
    def test_07_g01_0009_auth_refused(self):
        self.mutate(lambda d:d.update({"g01_0009_authorized":True}))
    def test_08_interlock_deployed_false(self):
        self.mutate(lambda d:d.update({"real_interlock_deployed":True}))
    def test_09_original_source_unchanged(self):
        self.mutate(lambda d:d.update({"original_entrypoints_unchanged":False}))
    def test_10_g01_content_unavailable(self):
        self.mutate(lambda d:d.update({"g01_uncommitted_content_available":True}))
    def test_11_g01_source_not_reviewed(self):
        self.mutate(lambda d:d.update({"g01_0009_worktree_source_reviewed":True}))
    def test_12_release_stays_no_go(self):
        self.mutate(lambda d:d.update({"release_status":"GO"}))
    def test_13_nine_open_gates_required(self):
        self.mutate(lambda d:d.update({"open_release_gates":8}))
    def test_14_exact_pinned_main(self):
        self.mutate(lambda d:d.update({"pinned_main":"0"*40}))
    def test_15_exact_g01_base(self):
        self.mutate(lambda d:d.update({"pinned_g01_base":"0"*40}))
    def test_16_manifest_schema(self):
        self.mutate(lambda d:d.update({"schema":"release"}))
    def test_17_no_entrypoint_can_be_removed(self):
        self.mutate(lambda d:d["source_surfaces"].pop())
    def test_18_duplicate_entrypoint_rejected(self):
        self.mutate(lambda d:d["source_surfaces"][0].update(
            {"path":d["source_surfaces"][1]["path"]}))
    def test_19_unfamiliar_entrypoint_rejected(self):
        self.mutate(lambda d:d["source_surfaces"][0].update({"path":"backend/release-now.py"}))
    def test_20_invalid_sha_rejected(self):
        self.mutate(lambda d:d["source_surfaces"][0].update({"sha":"invalid"}))
    def test_21_anchors_cannot_be_silently_removed(self):
        self.mutate(lambda d:d["source_surfaces"][0].update({"anchors":[]}))
    def test_22_missing_critical_work_refused(self):
        self.mutate(lambda d:d["source_surfaces"][0].update({"critical":[]}))
    def test_23_invalid_gate_refused(self):
        self.mutate(lambda d:d["source_surfaces"][0].update({"gate":[0]}))
    def test_24_wrong_auth_gate_refused(self):
        self.mutate(lambda d:d["source_surfaces"][2].update({"gate":[1]}))
    def test_25_wrong_backup_gate_refused(self):
        self.mutate(lambda d:d["source_surfaces"][4].update({"gate":[4]}))
    def test_26_wrong_migration_gate_refused(self):
        self.mutate(lambda d:d["source_surfaces"][8].update({"gate":[5]}))
    def test_27_missing_manifest_fails_closed(self):
        self.deny(lambda:load(Path(tempfile.gettempdir())/"definitely-absent-P1.json"))
    def test_28_malformed_manifest_fails_closed(self):
        with tempfile.TemporaryDirectory() as x:
            p=Path(x)/"bad.json"
            p.write_text("{invalid",encoding="utf-8")
            self.deny(lambda:load(p))
    def test_29_null_document_refused(self):
        self.deny(lambda:validate(None))
    def test_30_unknown_source_object_refused(self):
        wrong=copy.deepcopy(self.doc)
        wrong["source_surfaces"][0]["sha"]="f"*40
        # schema-level digest looks valid; pinned Git verification must reject it
        self.deny(lambda:review_git(validate(wrong)))


if __name__=="__main__":
    unittest.main()
