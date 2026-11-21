"""R18 pinned Main read-only path-safety inventory, no source execution."""
from __future__ import annotations

from pathlib import Path
import subprocess

PIN = "527eb915b20258047a8a9d4bfec2f2ef3599db8d"
SOURCES = {
    "backend/backup-local-persistent.ps1": (
        "9fe7064b10b4fa5da85769f3b7ea58abf62adb8a",
        ("[System.IO.FileAttributes]::ReparsePoint", "source_input.resolve(strict=True)",
         "source.is_symlink()", "src.backup(dst, pages=0)", "os.rename(partial, final)"),
    ),
    "backend/run-scheduled-backup.ps1": (
        "fae2662319b85d89dc32f64d88936cc3260fa2fb",
        ("Assert-NotReparsePoint", "Get-FileHash", "& $backupScript -Backup", "FileShare]::None"),
    ),
    "backend/start-local-persistent.ps1": (
        "3b9d2d7acced13b340ad8fb9e1aebc0fead46d8a",
        ("[System.IO.FileAttributes]::ReparsePoint", "Path(sys.argv[1]).resolve(strict=True)",
         "sqlite3.connect(uri, uri=True, timeout=10)", "-m uvicorn"),
    ),
    "backend/scripts/init_local_db.py": (
        "98f62eaeb5ced74055ef4a892cd3e70256636d13",
        ("Path(db_path).resolve()", "path.parent.mkdir(", "Base.metadata.create_all(engine)"),
    ),
    "backend/migrations/env.py": (
        "1af2bcd60f25571cb9d56c7f7e4c5015e1cc3cf5",
        ("db_path.resolve()", "db_path.parent.mkdir(", "context.run_migrations()"),
    ),
    "backend/migrations_mysql/env.py": (
        "1733c6a29a68cf0bf12ce71eb07945162c7f055a",
        ("raise RuntimeError(", "Database connections and migrations are not permitted."),
    ),
}
ALLOWED_FILE = ".github/workflows/r18-isolated.yml"
ALLOWED_DIR = "validation/r18/"


class PinRefused(RuntimeError):
    pass


def git(root: Path, *args: str) -> bytes:
    p = subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                       timeout=25, check=False)
    if p.returncode != 0:
        raise PinRefused("R18_PINNED_GIT_QUERY_FAILED")
    return p.stdout


def audit(root: Path) -> dict:
    checked = []
    for path, (expected, anchors) in SOURCES.items():
        actual = git(root, "rev-parse", PIN + ":" + path).decode("ascii").strip()
        if actual != expected:
            raise PinRefused("R18_PINNED_BLOB_MISMATCH:" + path)
        content = git(root, "show", PIN + ":" + path).decode("utf-8-sig")
        if any(fragment not in content for fragment in anchors):
            raise PinRefused("R18_SOURCE_ANCHOR_MISMATCH:" + path)
        checked.append(path)

    delta = git(root, "diff", "--name-only", PIN, "HEAD").decode("utf-8").splitlines()
    if not delta or any(not (p.startswith(ALLOWED_DIR) or p == ALLOWED_FILE)
                        for p in delta):
        raise PinRefused("R18_BRANCH_NOT_VALIDATION_ONLY")

    return {
        "source_anchors": len(checked),
        "pinned_main_commit": PIN,
        "production_script_executed": False,
        "production_symlink_guard_proven": False,
        "full_parent_reparse_chain_proven": False,
        "native_handle_anchored_windows_open_proven": False,
        "r2_r3_original_local_scenarios_replayed": False,
        "g01_uncommitted_worktree_accessed": False,
        "r18_branch_only_validation_changes": True,
        "v1_release": "NO-GO",
        "open_production_gates": 9,
    }


if __name__ == "__main__":
    result = audit(Path(__file__).resolve().parents[2])
    print(f"R18_PINNED_MAIN_SOURCE_ANCHORS={result['source_anchors']} PASS")
    print("R18_BRANCH_DELTA=VALIDATION_ONLY")
    print("R18_ORIGINAL_BACKUP_OR_MIGRATION_EXECUTED=FALSE")
    print("R18_PRODUCTION_SYMLINK_GATE_CLOSED=FALSE")
    print("R18_V1_0=NO-GO")
