"""Verified 0006 -> 0007 SQLite backup and migration; no production DB URLs."""
# P1C-1: enforced at the ORIGINAL entrypoint before DB/FS/migration imports.
from p1c_gate import require_entrypoint as _p1c_require_entrypoint
_p1c_require_entrypoint("upgrade_step22_8")

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import os
import sqlite3
import sys
from alembic import command
from alembic.config import Config

BACKEND = Path(__file__).resolve().parents[1]
FROM = "0006_decision_constraints"
TO = "0007_decision_invitations"
BUSINESS_TABLES = {
    "users", "couples", "couple_invites", "decisions", "compromise_records",
    "notifications", "outcome_reviews", "outcome_revisions",
    "outcome_review_archives", "decision_constraints",
}
NEW_COLS = {"invitation_status", "invitation_responded_at"}


def db_path() -> Path:
    raw = os.environ.get("COUPLEJUDGE_MIGRATION_SQLITE_PATH", "").strip()
    target = Path(raw) if raw else BACKEND / "instance" / "couplejudge_dev.sqlite3"
    if target.suffix.lower() != ".sqlite3":
        raise ValueError("仅支持本地 .sqlite3 文件")
    return target.resolve()


def state(path: Path):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("数据库完整性检查失败")
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("数据库外键检查失败")
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if tables != BUSINESS_TABLES | {"alembic_version"}:
            raise ValueError(f"业务表与预期不符：{sorted(tables ^ (BUSINESS_TABLES | {'alembic_version'}))}")
        versions = db.execute("SELECT version_num FROM alembic_version").fetchall()
        if len(versions) != 1:
            raise ValueError("迁移版本标记异常")
        columns = {r[1] for r in db.execute("PRAGMA table_info(decisions)")}
        counts = {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in BUSINESS_TABLES}
        return versions[0][0], columns, counts


def run_upgrade(path: Path | None = None):
    target = (path or db_path()).resolve()
    if not target.is_file():
        raise ValueError(f"找不到本地数据库：{target}")
    version, columns, counts = state(target)
    if version != FROM or (columns & NEW_COLS):
        raise ValueError(f"只允许 {FROM} -> {TO}；当前版本 {version}，且必须尚无邀请字段")
    backups = target.parent / "backups"
    backups.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    backup = backups / f"{target.stem}_before_step22_8_{stamp}.sqlite3"
    with closing(sqlite3.connect(target.as_uri() + "?mode=ro", uri=True)) as source:
        with closing(sqlite3.connect(backup)) as dest:
            source.backup(dest)
    previous = os.environ.get("COUPLEJUDGE_MIGRATION_SQLITE_PATH")
    os.environ["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = str(target)
    try:
        command.upgrade(Config(str(BACKEND / "alembic.ini")), TO)
    finally:
        if previous is None:
            os.environ.pop("COUPLEJUDGE_MIGRATION_SQLITE_PATH", None)
        else:
            os.environ["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = previous
    version_after, columns_after, counts_after = state(target)
    if version_after != TO or not NEW_COLS.issubset(columns_after) or counts_after != counts:
        raise RuntimeError(f"升级核验未通过，请保留备份并联系我们：{backup}")
    # Migration must not retroactively pretend invitations were accepted.
    with closing(sqlite3.connect(target.as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("SELECT COUNT(*) FROM decisions WHERE invitation_status IS NOT NULL").fetchone()[0]:
            raise RuntimeError(f"历史决策被误标记邀请状态！备份：{backup}")
    return target, backup, counts


def main():
    try:
        target, backup, counts = run_upgrade()
        print(f"成功：{FROM} -> {TO}")
        print(f"数据库：{target}")
        print(f"升级前备份：{backup}")
        print(f"10 张旧业务表记录数不变：{counts}")
        print("旧决策 invitation_status=NULL，未假定旧邀请已被接受。")
        return 0
    except Exception as exc:
        print(f"升级未完成：{exc}", file=sys.stderr)
        print("不要删除数据库或再次执行旧升级脚本", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
