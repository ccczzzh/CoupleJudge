"""R15 predeployment evidence gate. Static review only; NEVER a release gate opener."""
from __future__ import annotations
import json
import subprocess
from pathlib import Path

PINNED_MAIN = "527eb915b20258047a8a9d4bfec2f2ef3599db8d"
LAB_RESULT = "PASS_SYNTHETIC_WORKER_LIFECYCLE_ONLY_WITH_OPEN_GATES"
ALLOWED_PREFIXES = ("validation/r15/", ".github/workflows/r15-isolated.yml")

class EvidenceRefused(ValueError):
    pass

def read_evidence(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if type(data) is not dict:
        raise EvidenceRefused("invalid report type")
    return data

def validate_synthetic_evidence(data: dict) -> dict:
    # Deliberately never returns a production GO or owner-attestation approval.
    requirements = {
        "result": LAB_RESULT,
        "mode": "local-synthetic-fixture-only",
        "unit_tests_passed": 18,
        "scenario_checks_passed": 34,
        "phases_cleaned": 4,
        "temp_fixture_cleaned": True,
        "open_release_gates": 9,
        "real_main_source_verified": False,
        "main_g01_windows_pin_checked": False,
        "real_database_access": False,
        "real_production_owners_verified": False,
        "real_os_identity_attestation": False,
        "migration_authorized": False,
        "release_enabled": False,
    }
    for key, value in requirements.items():
        if type(data.get(key)) is not type(value) or data.get(key) != value:
            raise EvidenceRefused("R15 evidence field refused: " + key)
    gaps = data.get("negative_identity_proof")
    if not isinstance(gaps, dict) or gaps.get("fake_pid_accepted") is not True or gaps.get("os_pid_authentication_proven") is not False or gaps.get("multi_instance_per_role_supported") is not False:
        raise EvidenceRefused("missing negative OS PID / multi-worker limitation")
    return {
        "r15_offline_evidence_consistent": True,
        "os_process_identity_verified": False,
        "g01_local_worktree_reviewed_in_this_ci": False,
        "real_database_access": False,
        "production_release": "NO-GO",
        "open_gates": 9,
    }

def assert_branch_delta_is_validation_only(repo_root: Path) -> None:
    p = subprocess.run(
        ["git", "-C", str(repo_root), "diff", "--name-only", PINNED_MAIN, "HEAD"],
        capture_output=True, text=True, timeout=15, check=False,
    )
    if p.returncode:
        raise EvidenceRefused("pinned baseline not available or git diff failed")
    names = [line.strip() for line in p.stdout.splitlines() if line.strip()]
    if not names:
        raise EvidenceRefused("R15 isolated branch has no evidence changes")
    if any(not name.startswith(ALLOWED_PREFIXES) for name in names):
        raise EvidenceRefused("protected source modification relative to pinned Main")
    if not any(name.startswith("validation/r15/") for name in names):
        raise EvidenceRefused("R15 evidence folder absent")

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[2]
    assert_branch_delta_is_validation_only(root)
    print(json.dumps(validate_synthetic_evidence(read_evidence(Path(__file__).with_name("R15_LOCAL_EVIDENCE.json"))), indent=2))
