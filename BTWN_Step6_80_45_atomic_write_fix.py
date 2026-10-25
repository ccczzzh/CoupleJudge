# -*- coding: utf-8 -*-
"""BTWN Step 6.80.45 race fix, for the local verified CoupleJudge source.

Atomic conditional UPDATE (compare-and-swap) of recommendations and outcomes.
No migrations, no real database access, no regeneration of saved recommendations.
Changes exactly two Python service files, only if original code blocks match.
Backup copies are stored OUTSIDE the Git repository.

Usage from E:\\Code\\Unity Hub\\Code\\CoupleJudge:
  & .\\.venv\\Scripts\\python.exe .\\BTWN_Step6_80_45_atomic_write_fix.py --check
  & .\\.venv\\Scripts\\python.exe .\\BTWN_Step6_80_45_atomic_write_fix.py --apply
"""

import argparse
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import shutil
import sys

REC_OLD = '''    decision.recommendation_rule_version = draft.rule_version
    decision.recommendation_strategy = draft.strategy
    decision.recommendation_category = draft.category
    decision.recommendation = draft.recommendation
    decision.recommendation_reason = draft.recommendation_reason
    decision.status = "recommended"
    db.flush()
    return draft'''

REC_NEW = '''    # Step 6.80.45: atomic compare-and-swap. A second concurrent request
    # must not overwrite a recommendation or return another successful draw.
    claim = db.execute(
        update(Decision)
        .where(
            Decision.case_id == case_id,
            Decision.status == "created",
            Decision.outcome_submitted.is_(False),
        )
        .values(
            recommendation_rule_version=draft.rule_version,
            recommendation_strategy=draft.strategy,
            recommendation_category=draft.category,
            recommendation=draft.recommendation,
            recommendation_reason=draft.recommendation_reason,
            status="recommended",
        )
        .execution_options(synchronize_session=False)
    )
    if claim.rowcount != 1:
        raise ValueError("当前决策已生成建议或已经提交结果，不允许重复推荐")
    db.refresh(decision)  # The identity map still holds the pre-update object.
    return draft'''

OUTCOME_OLD = '''    decision.final_choice = choice
    decision.final_decision = details[choice]
    decision.outcome_reported_by = actor
    decision.outcome_submitted = True
    decision.satisfaction_score = data.satisfaction_score
    decision.would_repeat = data.would_repeat
    decision.resolved = data.resolved
    decision.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    decision.status = "completed"
    db.flush()
    return decision'''

OUTCOME_NEW = '''    # Step 6.80.45: enforce single-winner outcome submission in the DB.
    # Checking the ORM object above is not sufficient under concurrency.
    claim = db.execute(
        update(Decision)
        .where(
            Decision.case_id == case_id,
            Decision.outcome_submitted.is_(False),
            Decision.status.in_(("created", "recommended", "awaiting_outcome")),
        )
        .values(
            final_choice=choice,
            final_decision=details[choice],
            outcome_reported_by=actor,
            outcome_submitted=True,
            satisfaction_score=data.satisfaction_score,
            would_repeat=data.would_repeat,
            resolved=data.resolved,
            completed_at=datetime.now(timezone.utc).replace(tzinfo=None),
            status="completed",
        )
        .execution_options(synchronize_session=False)
    )
    if claim.rowcount != 1:
        raise ValueError("本次决策结果已提交，不允许重复覆盖")
    db.refresh(decision)
    return decision'''

TARGETS = (
    ("backend/app/services/decision_recommendations.py", REC_OLD, REC_NEW),
    ("backend/app/services/decision_outcomes.py", OUTCOME_OLD, OUTCOME_NEW),
)


def sha(data: bytes) -> str:
    return sha256(data).hexdigest()[:16]


def transformed(path: Path, old: str, new: str):
    raw = path.read_bytes()
    original = raw.decode("utf-8")
    # Preserve the original line ending. This patch modifies only matched
    # source snippets and the one SQLAlchemy import per file.
    eol = "\r\n" if b"\r\n" in raw else "\n"
    expected = old.replace("\n", eol)
    replacement = new.replace("\n", eol)
    if expected not in original or original.count(expected) != 1:
        raise ValueError(
            f"{path}: 找不到唯一的旧版写入代码块。文件可能已经更新；"
            "为保护本地源码，拒绝自动修改。请提供该文件供核对。"
        )
    if "from sqlalchemy import update" in original:
        raise ValueError(f"{path}: 已有 update 导入，请检查是否部分修复；拒绝重复改动")
    needle = "from sqlalchemy.orm import Session" + eol
    if original.count(needle) != 1:
        raise ValueError(f"{path}: SQLAlchemy 导入位置不符合预期，拒绝修改")
    changed = original.replace(needle, "from sqlalchemy import update" + eol + needle, 1)
    changed = changed.replace(expected, replacement, 1)
    compile(changed, str(path), "exec")
    if changed.count("Step 6.80.45: ") != 1:
        raise AssertionError("原子更新代码锚点异常")
    return raw, changed.encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description="BTWN Step 6.80.45 atomic write race fix")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="仅检查，不修改")
    group.add_argument("--apply", action="store_true", help="备份后应用补丁")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent,
                        help="项目目录，默认脚本所在目录")
    args = parser.parse_args()
    root = args.root.resolve()
    if not (root / "backend" / "app" / "services").is_dir():
        parser.error(f"不是有效的 CoupleJudge 项目根目录：{root}")

    prepared = []
    for relative, old, new in TARGETS:
        target = root / relative
        if not target.is_file():
            parser.error(f"缺少必要文件：{target}")
        old_bytes, new_bytes = transformed(target, old, new)
        prepared.append((relative, target, old_bytes, new_bytes))
        print(f"CHECK OK: {relative}  sha256:{sha(old_bytes)} -> {sha(new_bytes)}")
    if args.check:
        print("PASS: 两个文件都符合预期；仅检查，未写入、未修改数据库。")
        return

    label = datetime.now().strftime("%Y%m%d_%H%M%S")
    archive = root.parent / f"{root.name}_local_archive" / "patch_backups" / f"step6_80_45_{label}"
    archive.mkdir(parents=True, exist_ok=False)
    # All source backups complete BEFORE changing either original.
    for relative, target, before, after in prepared:
        backup = archive / relative
        backup.parent.mkdir(parents=True, exist_ok=True)
        backup.write_bytes(before)
        if backup.read_bytes() != before:
            raise IOError(f"备份校验失败：{backup}")
    modified = []
    try:
        for relative, target, before, after in prepared:
            if target.read_bytes() != before:
                raise IOError(f"文件检查后发生变化，放弃修改：{target}")
            # Write in same directory and atomically swap only on success.
            tmp = target.with_suffix(target.suffix + ".btwn_temp")
            try:
                tmp.write_bytes(after)
                compile(tmp.read_text(encoding="utf-8"), str(target), "exec")
                tmp.replace(target)
            finally:
                if tmp.exists():
                    tmp.unlink()
            modified.append((target, before))
            print(f"PATCHED: {relative}")
    except Exception:
        # In case of a disk or permission failure, recover modified files.
        for target, before in reversed(modified):
            target.write_bytes(before)
        print("错误：修改未完成，已尝试恢复已改文件；备份仍保留", file=sys.stderr)
        raise
    print(f"SUCCESS: 修改了两个业务服务文件；外部备份：{archive}")
    print("未读取/写入开发 SQLite；未修改 DB schema；未重新抽签。")
    print("请先重新运行原有 BTWN_Step6_80_45_concurrency_probe.py。")


if __name__ == "__main__":
    main()
