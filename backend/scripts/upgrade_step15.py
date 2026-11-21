"""Backup and upgrade the local Step14 SQLite database to Step15.

Never touches a cloud URL; never backfills historical compromises as verified.
"""
# P1C-1: enforced at the ORIGINAL entrypoint before DB/FS/migration imports.
from p1c_gate import require_entrypoint as _p1c_require_entrypoint
_p1c_require_entrypoint("upgrade_step15")

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import os
import sqlite3
import sys
from alembic import command
from alembic.config import Config

BACKEND = Path(__file__).resolve().parents[1]
FROM = "0004_outcome_revisions"
TO = "0005_love_bank"
BUSINESS_TABLES = {
    "users", "couples", "couple_invites", "decisions", "compromise_records",
    "notifications", "outcome_reviews", "outcome_revisions", "outcome_review_archives",
}


def db_path() -> Path:
    raw = os.getenv("COUPLEJUDGE_MIGRATION_SQLITE_PATH", "").strip()
    path = Path(raw) if raw else BACKEND / "instance" / "couplejudge_dev.sqlite3"
    if path.suffix.lower() != ".sqlite3":
        raise ValueError("仅允许迁移本地 *.sqlite3 数据库")
    return path.resolve()


def state(path: Path, *, new: bool = False):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as conn:
        if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("SQLite 完整性检查未通过")
        if conn.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("数据库存在外键错误")
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        expected = BUSINESS_TABLES | {"alembic_version"}
        if tables != expected:
            raise ValueError(f"数据库表与 0004 不匹配：{sorted(tables ^ expected)}")
        marker = conn.execute("SELECT version_num FROM alembic_version").fetchone()
        revision = marker[0] if marker else None
        cols = {r[1] for r in conn.execute("PRAGMA table_info(compromise_records)")}
        if new and "confirmed_revision" not in cols:
            raise ValueError("迁移后没有找到 confirmed_revision")
        if not new and "confirmed_revision" in cols:
            raise ValueError("现有数据表已经含有 Step15 字段，但 Alembic 版本不一致")
        duplicate = conn.execute("SELECT case_id FROM compromise_records GROUP BY case_id HAVING COUNT(*)>1 LIMIT 1").fetchone()
        if duplicate:
            raise ValueError("历史 compromise_records 有重复 case_id，请人工核实后再升级")
        counts = {t: conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in BUSINESS_TABLES}
        return revision, counts


def run_upgrade(path: Path | None = None):
    target = (path or db_path()).resolve()
    if not target.is_file():
        raise ValueError(f"本地数据库不存在：{target}")
    rev, counts = state(target)
    if rev != FROM:
        raise ValueError(f"当前数据库版本为 {rev}，只支持 {FROM} → {TO}；不能重复升级")
    backup_dir = target.parent / "backups"
    backup_dir.mkdir(exist_ok=True, parents=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    backup = backup_dir / f"{target.stem}_before_step15_{stamp}.sqlite3"
    with closing(sqlite3.connect(target.as_uri() + "?mode=ro", uri=True)) as src:
        with closing(sqlite3.connect(backup)) as out:
            src.backup(out)
    previous = os.getenv("COUPLEJUDGE_MIGRATION_SQLITE_PATH")
    os.environ["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = str(target)
    try:
        command.upgrade(Config(str(BACKEND / "alembic.ini")), TO)
    finally:
        if previous is None:
            os.environ.pop("COUPLEJUDGE_MIGRATION_SQLITE_PATH", None)
        else:
            os.environ["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = previous
    updated, after = state(target, new=True)
    if updated != TO or after != counts:
        raise RuntimeError(f"迁移后版本或旧记录数量异常，请检查备份：{backup}")
    return target, backup, counts


def main():
    try:
        target, backup, counts = run_upgrade()
        print(f"成功：{FROM} -> {TO}")
        print(f"数据库：{target}")
        print(f"升级前备份：{backup}")
        print(f"原有九张业务表记录数量保留：{counts}")
        print("旧 compromise_records 仍未验证，不会自动计入爱情银行。")
        return 0
    except Exception as exc:
        print(f"升级未完成：{exc}", file=sys.stderr)
        print("请不要删除数据库、手动改 alembic_version 或重复运行历史登记命令。", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
