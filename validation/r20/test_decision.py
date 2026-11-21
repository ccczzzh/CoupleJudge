"""R20 fail-closed release review regression tests (stdlib, no real service).

Each gate is individually tested against attempted removal, status promotion,
and fake production proof; GitHub-hosted synthetic success never permits GO.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path
import re
import unittest

from decision import (
    GATES, STAGES, FALSE_KEYS, Refused,
    check_git, read_manifest, validate_manifest,
)
from remote_verify import validate_run_and_jobs, verify_online_runs


HERE = Path(__file__).resolve().parent


def good_remote(stage, run_id, sha, branch):
    return {
        "id": run_id,
        "head_sha": sha,
        "head_branch": branch,
        "status": "completed",
        "conclusion": "success",
        "event": "push",
        "path": f".github/workflows/{stage.lower()}-isolated.yml",
        "repository": {"full_name": "ccczzzh/CoupleJudge"},
    }


def good_jobs(run_id):
    return {
        "total_count": 2,
        "jobs": [
            {
                "run_id": run_id, "name": f"R20 evidence ( {os_name} )",
                "status": "completed", "conclusion": "success",
                "steps": [
                    {"conclusion": "success"},
                    {"conclusion": "success"},
                    {"conclusion": "skipped"},
                ],
            }
            for os_name in ("windows-latest", "ubuntu-latest")
        ],
    }


class R20DecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.good = read_manifest(HERE / "evidence_manifest.json")

    def fails(self, mutate):
        doc = copy.deepcopy(self.good)
        mutate(doc)
        with self.assertRaises(Refused):
            validate_manifest(doc)

    def test_no_go_is_valid_and_release_false(self):
        result = validate_manifest(self.good)
        self.assertEqual(result["decision"], "NO-GO")
        self.assertFalse(result["release_enabled"])

    def test_nine_gates_are_open(self):
        result = validate_manifest(self.good)
        self.assertEqual(result["gates_open"], 9)
        self.assertEqual(result["gates_closed"], 0)

    def test_no_migration_permission(self):
        result = validate_manifest(self.good)
        self.assertFalse(result["migration_authorized"])

    def test_no_g01_local_worktree_proof(self):
        self.assertFalse(validate_manifest(self.good)["real_g01_uncommitted_worktree_reviewed"])

    def test_all_prior_stages_are_only_evidence(self):
        self.assertEqual(validate_manifest(self.good)["completed_prior_ci_runs"],5)

    def test_all_os_jobs_are_historical_success_only(self):
        self.assertEqual(validate_manifest(self.good)["github_windows_linux_jobs"],10)

    def test_82_percent_cannot_become_readiness(self):
        self.assertEqual(validate_manifest(self.good)["overall_planning_estimate_pct"],82)
        self.fails(lambda x:x.update({"planning_estimate_not_release_readiness":False}))

    def test_promoted_release_refused(self):
        self.fails(lambda x:x.update({"release_decision":"GO"}))

    def test_fake_migration_approval_refused(self):
        self.fails(lambda x:x.update({"migration_authorized":True}))

    def test_deleted_gate_list_refused(self):
        self.fails(lambda x:x.update({"gates":[]}))

    def test_deleted_prior_runs_refused(self):
        self.fails(lambda x:x.update({"r15_r19_verified_github_actions":[]}))

    def test_wrong_main_pin_refused(self):
        self.fails(lambda x:x.update({"pinned_main":"0"*40}))

    def test_wrong_g01_base_refused(self):
        self.fails(lambda x:x.update({"g01_detached_base":"0"*40}))

    def test_forged_r14_live_attestation_refused(self):
        self.fails(lambda x:x["r14_last_user_windows_log"].update({"source":"LIVE_PROOF"}))

    def test_r1_r14_not_independently_attested(self):
        self.fails(lambda x:x.update({"r1_r14_historical":"Independently verified production"}))

    def test_main_public_0009_is_not_present(self):
        self.assertIs(self.good["pinned_main_public_0009_present"],False)

    def test_no_unreviewed_g01(self):
        self.assertIs(self.good["unreviewed_g01_approved_for_execution"],False)

    def test_missing_manifest_refused(self):
        with self.assertRaises(Refused):
            read_manifest(HERE/"definitely_missing.json")

    def test_non_mapping_refused(self):
        with self.assertRaises(Refused):
            validate_manifest([])

    def test_git_pin_and_branch_delta(self):
        result = check_git(HERE.parents[1])
        self.assertTrue(result["origin_main_pinned"])
        self.assertEqual(result["pinned_main_migration_versions"],8)
        self.assertFalse(result["pinned_main_0009_present"])
        self.assertEqual(result["prior_stages_isolated_from_production"],5)

    def test_immutable_source_anchors(self):
        self.assertEqual(check_git(HERE.parents[1])["source_anchors_verified"],6)

    def test_prior_run_branch_replaced_refused(self):
        self.fails(lambda x:x["r15_r19_verified_github_actions"][4].update({"branch":"main"}))

    def test_prior_run_wrong_sha_refused(self):
        self.fails(lambda x:x["r15_r19_verified_github_actions"][0].update({"head_sha":"f"*40}))

    def test_prior_run_wrong_id_refused(self):
        self.fails(lambda x:x["r15_r19_verified_github_actions"][1].update({"run_id":123}))

    def test_prior_run_wrong_workflow_refused(self):
        self.fails(lambda x:x["r15_r19_verified_github_actions"][2].update({"workflow":"deploy.yml"}))

    def test_prior_run_not_made_by_main_refused(self):
        self.fails(lambda x:x["r15_r19_verified_github_actions"][3].update({"stage":"PRODUCTION"}))

    def test_0009_as_main_history_refused(self):
        self.fails(lambda x:x["pinned_main_migrations"].append("0009"))

    def test_wrong_open_gate_count_refused(self):
        self.fails(lambda x:x.update({"remaining_open_gates":8}))

    def test_a_gate_cannot_be_silently_omitted(self):
        self.fails(lambda x:x["gates"].pop())

    def test_a_gate_cannot_claim_production_approval(self):
        self.fails(lambda x:x["gates"][4].update({"production_proof_supplied":True}))

    def test_a_gate_must_have_required_evidence(self):
        self.fails(lambda x:x["gates"][1].update({"required_proof":""}))

    def test_gate_reordering_refused(self):
        self.fails(lambda x:x["gates"].reverse())

    def test_no_production_go_fields_on_success(self):
        result=validate_manifest(self.good)
        self.assertIs(result["physical_power_loss_proven"],False)
        self.assertIs(result["real_production_interlock_deployed"],False)


def _make_gate_regression(index):
    def gate_closed(self):
        self.fails(lambda d: d["gates"][index].update({"status":"CLOSED"}))
    gate_closed.__name__ = "test_gate_" + str(index+1).zfill(2) + "_cannot_close_from_synthetic"
    return gate_closed


def _make_gate_removal_regression(index):
    def gate_missing(self):
        self.fails(lambda d: d["gates"][index].update({"id":"UNVERIFIED_RELEASE_GO"}))
    gate_missing.__name__ = "test_gate_" + str(index+1).zfill(2) + "_id_immutable"
    return gate_missing


def _make_production_flag_regression(name):
    def fake_status(self):
        self.fails(lambda d:d.update({name:True}))
    fake_status.__name__ = "test_flag_" + name + "_cannot_claim_live_authority"
    return fake_status


for i in range(len(GATES)):
    setattr(R20DecisionTests, "test_gate_closed_" + str(i),
            _make_gate_regression(i))
    setattr(R20DecisionTests, "test_gate_id_" + str(i),
            _make_gate_removal_regression(i))
for key in FALSE_KEYS:
    setattr(R20DecisionTests,"test_false_" + key,
            _make_production_flag_regression(key))


class R20RemoteVerifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = read_manifest(HERE / "evidence_manifest.json")

    def mock(self,path):
        m=re.search(r"/runs/(\d+)",path)
        if not m:raise AssertionError("unexpected path")
        rid=int(m.group(1))
        matches=[stage for stage in STAGES if stage[1]==rid]
        if len(matches)!=1:raise AssertionError("wrong run ID")
        stage,_,sha,branch=matches[0]
        return good_jobs(rid) if "/jobs?" in path else good_remote(stage,rid,sha,branch)

    def test_five_exact_remote_successes(self):
        runs=verify_online_runs(self.doc,self.mock)
        self.assertEqual(len(runs),5)
        self.assertTrue(all(z["windows"]=="SUCCESS" and z["ubuntu"]=="SUCCESS"
                            and z["release_authority"] is False for z in runs))

    def test_wrong_remote_head_sha_refused(self):
        stage,id,sha,branch=STAGES[0]
        bad=good_remote(stage,id,"0"*40,branch)
        with self.assertRaises(Refused):
            validate_run_and_jobs(stage,id,sha,branch,bad,good_jobs(id))

    def test_wrong_remote_branch_refused(self):
        stage,id,sha,branch=STAGES[0]
        bad=good_remote(stage,id,sha,"main")
        with self.assertRaises(Refused):
            validate_run_and_jobs(stage,id,sha,branch,bad,good_jobs(id))

    def test_remote_success_requires_completed_run(self):
        stage,id,sha,branch=STAGES[0]
        bad=good_remote(stage,id,sha,branch)
        bad["status"]="in_progress"
        with self.assertRaises(Refused):
            validate_run_and_jobs(stage,id,sha,branch,bad,good_jobs(id))

    def test_remote_success_requires_both_os_jobs(self):
        stage,id,sha,branch=STAGES[0]
        bad=good_jobs(id)
        bad["jobs"][1]["name"]="R20 evidence ( ubuntu-repeat )"
        with self.assertRaises(Refused):
            validate_run_and_jobs(stage,id,sha,branch,good_remote(stage,id,sha,branch),bad)

    def test_remote_failed_job_refused(self):
        stage,id,sha,branch=STAGES[0]
        bad=good_jobs(id)
        bad["jobs"][1]["conclusion"]="failure"
        with self.assertRaises(Refused):
            validate_run_and_jobs(stage,id,sha,branch,good_remote(stage,id,sha,branch),bad)

    def test_remote_failed_step_refused(self):
        stage,id,sha,branch=STAGES[0]
        bad=good_jobs(id)
        bad["jobs"][0]["steps"][1]["conclusion"]="failure"
        with self.assertRaises(Refused):
            validate_run_and_jobs(stage,id,sha,branch,good_remote(stage,id,sha,branch),bad)

    def test_wrong_workflow_file_refused(self):
        stage,id,sha,branch=STAGES[0]
        bad=good_remote(stage,id,sha,branch)
        bad["path"]=".github/workflows/release.yml"
        with self.assertRaises(Refused):
            validate_run_and_jobs(stage,id,sha,branch,bad,good_jobs(id))

    def test_wrong_repository_refused(self):
        stage,id,sha,branch=STAGES[0]
        bad=good_remote(stage,id,sha,branch)
        bad["repository"]["full_name"]="third-party/fork"
        with self.assertRaises(Refused):
            validate_run_and_jobs(stage,id,sha,branch,bad,good_jobs(id))

    def test_job_list_truncation_refused(self):
        stage,id,sha,branch=STAGES[0]
        bad=good_jobs(id)
        bad["total_count"]=3
        with self.assertRaises(Refused):
            validate_run_and_jobs(stage,id,sha,branch,good_remote(stage,id,sha,branch),bad)


if __name__=="__main__":
    unittest.main()
