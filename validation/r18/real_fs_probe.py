"""Cross-OS real filesystem primitive probe, TEMP fixtures only.

Windows must CREATE and actually observe symlink (file+directory), junction
(reparse), and hardlink objects. An unavailable privilege is FAIL_CLOSED,
not a proof that the original R2/R3 gate can be closed.
"""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import stat
import subprocess
import tempfile

from temp_path_probe import MAGIC, Refused, TempOnlyProbe, _is_link_or_reparse

TESTS = []


def check(label: str, condition: bool):
    if condition is not True:
        raise RuntimeError("R18_CI_FAIL_CLOSED:" + label)
    TESTS.append(label)
    print("R18_REAL_" + label + ": PASS", flush=True)


def reject(label: str, action, code: str):
    try:
        action()
    except Refused as exc:
        check(label, str(exc) == code)
    else:
        check(label, False)


def create_symlink(target: Path, link: Path, is_dir: bool):
    try:
        os.symlink(target, link, target_is_directory=is_dir)
    except (OSError, NotImplementedError) as exc:
        print("R18_WINDOWS_SYMLINK_GATE=SKIP_UNVERIFIED", flush=True)
        raise RuntimeError("R18_REQUIRED_REAL_SYMLINK_NOT_CREATED") from exc


def create_junction(target: Path, link: Path):
    if os.name != "nt":
        return
    cp = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=12, check=False
    )
    if cp.returncode != 0 or not link.is_dir():
        print("R18_WINDOWS_JUNCTION_GATE=SKIP_UNVERIFIED", flush=True)
        raise RuntimeError("R18_REQUIRED_REAL_JUNCTION_NOT_CREATED")


def main():
    with tempfile.TemporaryDirectory(prefix="BTWN_R18_") as t:
        root = Path(t)
        normal = root / "real_dir"
        normal.mkdir()
        file = normal / "safe.txt"
        file.write_bytes(MAGIC + b"source")
        gate = TempOnlyProbe(root)
        check("REAL_FILE_BASELINE", gate.read_inert(file) == MAGIC + b"source")

        leaf = root / "file-symlink.txt"
        create_symlink(file, leaf, False)
        check("REAL_FILE_SYMLINK_IS_OBSERVED",
              _is_link_or_reparse(leaf, leaf.lstat()))
        reject("REAL_FILE_SYMLINK_REFUSED",
               lambda: gate.read_inert(leaf), "R18_SYMLINK_OR_REPARSE_DENIED")

        alias = root / "directory-symlink"
        create_symlink(normal, alias, True)
        check("REAL_DIR_SYMLINK_IS_OBSERVED",
              _is_link_or_reparse(alias, alias.lstat()))
        reject("REAL_DIR_SYMLINK_REFUSED",
               lambda: gate.read_inert(alias / "safe.txt"),
               "R18_SYMLINK_OR_REPARSE_DENIED")

        if os.name == "nt":
            target = root / "real_junction_target"
            target.mkdir()
            (target / "safe.txt").write_bytes(MAGIC + b"junction_target")
            junction = root / "directory-junction"
            create_junction(target, junction)
            try:
                check("WIN_JUNCTION_REPARSE_FLAG_OBSERVED",
                      bool(getattr(junction.lstat(), "st_file_attributes", 0)
                           & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)))
                reject("WIN_JUNCTION_ANCESTOR_REFUSED",
                       lambda: gate.read_inert(junction / "safe.txt"),
                       "R18_SYMLINK_OR_REPARSE_DENIED")
            finally:
                # os.rmdir unlinks a Windows junction WITHOUT walking its target.
                os.rmdir(junction)
            check("WIN_JUNCTION_TARGET_UNCHANGED",
                  (target / "safe.txt").read_bytes() == MAGIC + b"junction_target")

        hard = root / "hardlink.txt"
        os.link(file, hard)
        check("HARDLINK_COUNT_OBSERVED", hard.stat().st_nlink >= 2)
        reject("HARDLINK_ALIAS_REFUSED", lambda: gate.read_inert(hard),
               "R18_HARDLINK_ALIAS_DENIED")
        hard.unlink()
        check("HARDLINK_REMOVED_WITHOUT_TOUCHING_SOURCE",
              gate.read_inert(file) == MAGIC + b"source")

        replacement = root / "race-replacement.txt"
        replacement.write_bytes(MAGIC + b"replacement")
        reject(
            "PREOPEN_ATOMIC_FILE_REPLACEMENT_REFUSED",
            lambda: gate.read_inert(file, before_open=lambda: os.replace(replacement, file)),
            "R18_PREOPEN_IDENTITY_CHANGED"
        )

        file.write_bytes(MAGIC + b"source")
        def metadata_change():
            s = file.stat()
            os.utime(file, ns=(s.st_atime_ns, s.st_mtime_ns + 9_000_000_000))
        reject(
            "POSTOPEN_FILE_HANDLE_IDENTITY_DRIFT_REFUSED",
            lambda: gate.read_inert(file, after_open=metadata_change),
            "R18_OPEN_HANDLE_IDENTITY_DRIFT"
        )

        # Deterministic substitution of an entire parent directory by a real
        # symlink, between the inspection and the attempted file open.
        old = root / "real_dir_moved"
        decoy = root / "decoy"
        decoy.mkdir()
        (decoy / "safe.txt").write_bytes(MAGIC + b"not-the-original")
        def swap_parent_to_symlink():
            os.rename(normal, old)
            os.symlink(decoy, normal, target_is_directory=True)
        reject(
            "PREOPEN_PARENT_SYMLINK_SWAP_REFUSED",
            lambda: gate.read_inert(normal / "safe.txt", before_open=swap_parent_to_symlink),
            "R18_SYMLINK_OR_REPARSE_DENIED"
        )
        normal.unlink()       # unlink only synthetic test symlink
        os.rename(old, normal)
        check("PARENT_SWAP_RESTORED_CLEANLY", normal.is_dir() and
              not normal.is_symlink())

        outside = root.parent / ("R18_OUTSIDE_" + root.name)
        reject("PATH_ESCAPE_REFUSED",
               lambda: gate.read_inert(outside),
               "R18_OUTSIDE_TEMP_SANDBOX")
        check("NO_REAL_DB_OPERATION",
              all(p.suffix != ".sqlite3" for p in root.rglob("*") if p.is_file()))

    check("TEMP_FIXTURES_CLEANED", not Path(t).exists())
    print("R18_REAL_FS_CHECKS=" + str(len(TESTS)) + "/" + str(len(TESTS)) + " PASS")
    print("R18_WINDOWS_SYMLINK_AND_JUNCTION_REPRODUCED=" +
          ("TRUE" if os.name == "nt" else "NOT_APPLICABLE"))
    print("R18_R2_R3_ORIGINAL_WORKTREE_SYMLINK_GATE_CLOSED=FALSE")
    print("R18_PRODUCTION_TOCTOU_PROTECTION_PROVEN=FALSE")
    print("R18_OPEN_GATES=9")
    print("R18_V1_0=NO-GO")


if __name__ == "__main__":
    main()
