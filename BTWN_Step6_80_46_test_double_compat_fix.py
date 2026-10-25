# -*- coding: utf-8 -*-
r"""BTWN Step 6.80.46: update legacy unit-test doubles for CAS writes.

Only changes two files under backend/tests/, NOT production services/DB.
Refuses if exact historical anchors do not match. Makes backups outside repo.
Usage, from project root:
  & .\.venv\Scripts\python.exe .\BTWN_Step6_80_46_test_double_compat_fix.py --check
  & .\.venv\Scripts\python.exe .\BTWN_Step6_80_46_test_double_compat_fix.py --apply
"""

import argparse
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import sys

OUTCOME_PATH = "backend/tests/test_decision_outcomes_safety_guard.py"
REC_PATH = "backend/tests/test_decision_recommendations_safety.py"

OUTCOME_OLD_HELPER = '''    db.get.side_effect = lambda model, key: (
        decision if model is Decision and key == case_id else
        couple if model is Couple and key == couple_id else None
    )
    return db, decision, actor, case_id'''

OUTCOME_NEW_HELPER = '''    db.get.side_effect = lambda model, key: (
        decision if model is Decision and key == case_id else
        couple if model is Couple and key == couple_id else None
    )

    # Unit-test substitute for SQLAlchemy's atomic UPDATE. Apply the values
    # represented by the actual SQL statement so these historical safety tests
    # still verify the resulting state. Real SQLite CAS/races are tested in the
    # separate HTTP/in-memory concurrency tests; do NOT bypass CAS in services.
    def execute_atomic_update(statement):
        compiled = statement.compile()
        sql = str(compiled).lower()
        values = compiled.params
        if ("update decisions" not in sql or " where " not in sql
                or "outcome_submitted" not in sql
                or not {"final_choice", "status", "outcome_submitted"}.issubset(values)):
            raise AssertionError("Expected a guarded atomic decision-outcome UPDATE")
        for field in (
            "final_choice", "final_decision", "outcome_reported_by",
            "outcome_submitted", "satisfaction_score", "would_repeat",
            "resolved", "completed_at", "status",
        ):
            if field in values:
                setattr(decision, field, values[field])
        return SimpleNamespace(rowcount=1)

    db.execute.side_effect = execute_atomic_update
    return db, decision, actor, case_id'''

REC_OLD_DB = '''        db = SimpleNamespace(flush=Mock())
        with (
            patch.object(service, "require_recommendable_decision", return_value=case),'''

REC_NEW_DB = '''        db = Mock()

        # This older routing test uses a synthetic case. Simulate the values
        # written by the real CAS statement without weakening the production
        # database guard; real atomicity is covered by the HTTP concurrency probe.
        def execute_atomic_update(statement):
            compiled = statement.compile()
            sql = str(compiled).lower()
            values = compiled.params
            if ("update decisions" not in sql or " where " not in sql
                    or "outcome_submitted" not in sql
                    or not {"recommendation_strategy", "status"}.issubset(values)):
                raise AssertionError("Expected a guarded recommendation UPDATE")
            for field in (
                "recommendation_rule_version", "recommendation_strategy",
                "recommendation_category", "recommendation",
                "recommendation_reason", "status",
            ):
                if field in values:
                    setattr(case, field, values[field])
            return SimpleNamespace(rowcount=1)

        db.execute.side_effect = execute_atomic_update
        with (
            patch.object(service, "require_recommendable_decision", return_value=case),'''


def replace_once(value: str, before: str, after: str, name: str) -> str:
    count = value.count(before)
    if count != 1:
        raise ValueError(f"{name}: expected exactly 1 match, saw {count}; no files changed")
    return value.replace(before, after, 1)


def transform_outcome(text: str) -> str:
    text = replace_once(text, OUTCOME_OLD_HELPER, OUTCOME_NEW_HELPER, "outcome mock helper")
    if text.count("db.flush.assert_not_called()") != 4:
        raise ValueError("outcome negative-test assertions differ; no files changed")
    if text.count("db.flush.assert_called_once()") != 2:
        raise ValueError("outcome positive-test assertions differ; no files changed")
    text = text.replace(
        "        db.flush.assert_not_called()",
        "        db.execute.assert_not_called()\n        db.flush.assert_not_called()",
    )
    text = text.replace(
        "        db.flush.assert_called_once()",
        "        db.execute.assert_called_once()\n        db.refresh.assert_called_once_with(decision)",
    )
    return text


def transform_rec(text: str) -> str:
    text = replace_once(text, REC_OLD_DB, REC_NEW_DB, "recommendation mock helper")
    text = replace_once(
        text, "        db.flush.assert_called_once()",
        "        db.execute.assert_called_once()\n        db.refresh.assert_called_once_with(case)",
        "recommendation write assertion",
    )
    return text

TARGETS = ((OUTCOME_PATH, transform_outcome), (REC_PATH, transform_rec))


def digest(value):
    return sha256(value).hexdigest()[:16]


def main():
    parser = argparse.ArgumentParser(description="Update only two legacy test doubles for atomic CAS writes")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--apply", action="store_true")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    root = args.root.resolve()
    if not (root / "backend" / "tests").is_dir():
        parser.error(f"Not a valid CoupleJudge root: {root}")

    prepared = []
    for rel, transform in TARGETS:
        path = root / rel
        if not path.is_file():
            parser.error(f"Missing {path}")
        raw = path.read_bytes()
        eol = "\r\n" if b"\r\n" in raw else "\n"
        original = raw.decode("utf-8-sig")
        normalized = original.replace("\r\n", "\n")
        changed = transform(normalized).replace("\n", eol)
        compiled = changed.encode("utf-8")
        compile(changed, str(path), "exec")
        prepared.append((rel, path, raw, compiled))
        print(f"CHECK OK: {rel} sha256:{digest(raw)} -> {digest(compiled)}")
    if args.check:
        print("PASS: only checked tests; no production source/DB/files altered")
        return

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = root.parent / f"{root.name}_local_archive" / "patch_backups" / f"step6_80_46_{stamp}"
    backup_dir.mkdir(parents=True, exist_ok=False)
    for rel, path, before, after in prepared:
        backup = backup_dir / rel
        backup.parent.mkdir(parents=True, exist_ok=True)
        backup.write_bytes(before)
        if backup.read_bytes() != before:
            raise OSError(f"Backup verification failed: {backup}")
    modified = []
    try:
        for rel, path, before, after in prepared:
            if path.read_bytes() != before:
                raise OSError(f"File changed since check: {path}")
            temp = path.with_suffix(path.suffix + ".btwn_tmp")
            try:
                temp.write_bytes(after)
                compile(temp.read_text(encoding="utf-8"), str(path), "exec")
                temp.replace(path)
            finally:
                if temp.exists():
                    temp.unlink()
            modified.append((path, before))
            print(f"PATCHED: {rel}")
    except Exception:
        for path, before in reversed(modified):
            path.write_bytes(before)
        print("Patch aborted and modified files restored", file=sys.stderr)
        raise

    print(f"SUCCESS: updated 2 legacy TEST files only. External backups: {backup_dir}")
    print("Production CAS logic unchanged; no SQLite files read, written or migrated.")
    print("Next: rerun both isolated safety modules, then the complete 213 tests.")


if __name__ == "__main__":
    main()
