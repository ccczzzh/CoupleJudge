"""Safely upgrade an existing *local* 0001 SQLite DB to 0002_outcomes.

Run from backend/: python -m scripts.upgrade_step12
Checks baseline, creates online backup, upgrades via Alembic, verifies records.
Does not touch cloud/production databases, and does not delete data.
"""
# P1C-1: enforced at the ORIGINAL entrypoint before DB/FS/migration imports.
from p1c_gate import require_entrypoint as _p1c_require_entrypoint
_p1c_require_entrypoint("upgrade_step12")

from contextlib import closing
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
import sys

from alembic import command
from alembic.config import Config

BACKEND = Path(__file__).resolve().parents[1]
TARGET_REVISION = "0002_outcomes"
SOURCE_REVISION = "0001_initial"
TABLES = ("users", "couples", "couple_invites", "decisions", "compromise_records", "notifications")


def local_db_path() -> Path:
    raw = os.environ.get("COUPLEJUDGE_MIGRATION_SQLITE_PATH", "").strip()
    p = Path(raw) if raw else BACKEND / "instance" / "couplejudge_dev.sqlite3"
    if p.suffix.lower() != ".sqlite3":
        raise ValueError("只能升级本地 SQLite *.sqlite3 数据库")
    return p.resolve()


def _state(db_file: Path):
    with closing(sqlite3.connect(db_file.as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("数据库完整性检查未通过")
        if db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("数据库存在无效外键")
        found = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        expected = set(TABLES) | {"alembic_version"}
        if found != expected:
            raise ValueError(f"数据库表不匹配：{sorted(found ^ expected)}")
        rev = db.execute("SELECT version_num FROM alembic_version").fetchone()
        if not rev:
            raise ValueError("未找到 Alembic 版本；请先完成第 11 步")
        counts = {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLES}
        return rev[0], counts


def upgrade_local(db_file: Path | None = None):
    p = (db_file or local_db_path()).resolve()
    if not p.is_file():
        raise ValueError(f"数据库文件不存在：{p}")
    rev, before = _state(p)
    if rev != SOURCE_REVISION:
        raise ValueError(f"当前版本 {rev}，仅允许从 {SOURCE_REVISION} 升级；请不要重复执行")
    with closing(sqlite3.connect(p.as_uri() + "?mode=ro", uri=True)) as source:
        dest_dir = p.parent / "backups"
        dest_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
        backup = dest_dir / f"{p.stem}_before_step12_{stamp}.sqlite3"
        with closing(sqlite3.connect(backup)) as target:
            source.backup(target)
    config = Config(str(BACKEND / "alembic.ini"))
    old = os.environ.get("COUPLEJUDGE_MIGRATION_SQLITE_PATH")
    os.environ["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = str(p)
    try:
        command.upgrade(config, TARGET_REVISION)
    finally:
        if old is None:
            os.environ.pop("COUPLEJUDGE_MIGRATION_SQLITE_PATH", None)
        else:
            os.environ["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = old
    new_rev, after = _state(p)
    if new_rev != TARGET_REVISION or before != after:
        raise RuntimeError(f"升级后校验异常：版本 {new_rev}，业务记录数量是否相同：{before == after}；备份：{backup}")
    return p, backup, after


def main():
    try:
        p, backup, counts = upgrade_local()
        print(f"成功：{SOURCE_REVISION} -> {TARGET_REVISION}")
        print(f"数据库：{p}")
        print(f"升级前备份：{backup}")
        print(f"六张业务表记录数未变化：{counts}")
        print("提醒：目前仍未开放真实微信登录。")
        return 0
    except Exception as exc:
        print(f"升级未完成：{exc}", file=sys.stderr)
        print("请保留原数据库和备份；不要删除或重新初始化。", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
