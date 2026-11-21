"""Back up and upgrade an existing local 0003_outcome_reviews database to 0004.

Run inside backend/: python -m scripts.upgrade_step14
Never deletes business data or connects to a cloud database.
"""
# P1C-1: enforced at the ORIGINAL entrypoint before DB/FS/migration imports.
from p1c_gate import require_entrypoint as _p1c_require_entrypoint
_p1c_require_entrypoint("upgrade_step14")

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import os
import sqlite3
import sys

from alembic import command
from alembic.config import Config

BACKEND = Path(__file__).resolve().parents[1]
FROM = "0003_outcome_reviews"
TO = "0004_outcome_revisions"
OLD_TABLES = ("users", "couples", "couple_invites", "decisions", "compromise_records", "notifications", "outcome_reviews")


def db_path():
    raw = os.environ.get("COUPLEJUDGE_MIGRATION_SQLITE_PATH", "").strip()
    path = Path(raw) if raw else BACKEND / "instance" / "couplejudge_dev.sqlite3"
    if path.suffix.lower() != ".sqlite3":
        raise ValueError("本阶段仅支持本地 *.sqlite3 数据库")
    return path.resolve()


def state(path: Path, *, tables: set[str]):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as conn:
        if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("SQLite 完整性检查未通过")
        if conn.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("数据库存在外键异常")
        actual = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if actual != (tables | {"alembic_version"}):
            raise ValueError(f"数据库表结构不匹配：{sorted(actual ^ (tables | {'alembic_version'}))}")
        row = conn.execute("SELECT version_num FROM alembic_version").fetchone()
        revision = row[0] if row else None
        counts = {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in OLD_TABLES}
        return revision, counts


def run_upgrade(path: Path | None = None):
    path = (path or db_path()).resolve()
    if not path.is_file():
        raise ValueError(f"找不到数据库：{path}")
    rev, counts = state(path, tables=set(OLD_TABLES))
    if rev != FROM:
        raise ValueError(f"当前版本 {rev}；仅允许从 {FROM} 升级，勿重复执行")
    target_dir = path.parent / "backups"
    target_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    backup = target_dir / f"{path.stem}_before_step14_{stamp}.sqlite3"
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as old:
        with closing(sqlite3.connect(backup)) as saved:
            old.backup(saved)
    # Set only a local SQLite file target, preserve user environment for other commands.
    previous = os.environ.get("COUPLEJUDGE_MIGRATION_SQLITE_PATH")
    os.environ["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = str(path)
    try:
        command.upgrade(Config(str(BACKEND / "alembic.ini")), TO)
    finally:
        if previous is None:
            os.environ.pop("COUPLEJUDGE_MIGRATION_SQLITE_PATH", None)
        else:
            os.environ["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = previous
    new_rev, after = state(path, tables=set(OLD_TABLES) | {"outcome_revisions", "outcome_review_archives"})
    if new_rev != TO or after != counts:
        raise RuntimeError(f"升级后版本或业务记录数量异常，检查备份：{backup}")
    return path, backup, counts


def main():
    try:
        path, backup, counts = run_upgrade()
        print(f"成功：{FROM} -> {TO}")
        print(f"本地数据库：{path}")
        print(f"迁移前备份：{backup}")
        print(f"原有七张业务表记录数保留：{counts}")
        print("新增 outcome_revisions、outcome_review_archives 表和结果版本字段；微信登录仍未启用")
        return 0
    except Exception as exc:
        print(f"升级未完成：{exc}", file=sys.stderr)
        print("请保留原数据库及备份，不要重建或删除数据库。", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
