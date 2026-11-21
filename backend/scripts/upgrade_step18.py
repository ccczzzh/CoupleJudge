"""Safe offline backup + upgrade of a Step17 local SQLite database.

Refuses wrong versions, unknown table layouts and cloud targets. Does not alter
any existing A/B proposals or recommendation content.
"""
# P1C-1: enforced at the ORIGINAL entrypoint before DB/FS/migration imports.
from p1c_gate import require_entrypoint as _p1c_require_entrypoint
_p1c_require_entrypoint("upgrade_step18")

from contextlib import closing
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
import sys
from alembic import command
from alembic.config import Config

BACKEND = Path(__file__).resolve().parents[1]
FROM = "0005_love_bank"
TO = "0006_decision_constraints"
BUSINESS_TABLES = {
    "users", "couples", "couple_invites", "decisions", "compromise_records",
    "notifications", "outcome_reviews", "outcome_revisions", "outcome_review_archives",
}
NEW_TABLE = "decision_constraints"
NEW_COLS = {"recommendation_rule_version", "recommendation_strategy", "recommendation_category"}


def db_path() -> Path:
    raw = os.environ.get("COUPLEJUDGE_MIGRATION_SQLITE_PATH", "").strip()
    target = Path(raw) if raw else BACKEND / "instance" / "couplejudge_dev.sqlite3"
    if target.suffix.lower() != ".sqlite3":
        raise ValueError("仅允许本地 *.sqlite3 数据库")
    return target.resolve()


def state(path: Path, *, upgraded: bool = False):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("数据库完整性检查失败")
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("数据库外键检查失败")
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        expected = BUSINESS_TABLES | {"alembic_version"} | ({NEW_TABLE} if upgraded else set())
        if tables != expected:
            raise ValueError(f"数据库表与预期不符：{sorted(tables ^ expected)}")
        row = db.execute("SELECT version_num FROM alembic_version").fetchone()
        rev = row[0] if row else None
        cols = {r[1] for r in db.execute("PRAGMA table_info(decisions)")}
        if upgraded and not NEW_COLS.issubset(cols):
            raise ValueError("升级后缺少推荐元数据字段")
        if not upgraded and NEW_COLS.intersection(cols):
            raise ValueError("旧版本标记与实际字段不一致，拒绝升级")
        counts = {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in BUSINESS_TABLES}
        return rev, counts


def run_upgrade(path: Path | None = None):
    target = (path or db_path()).resolve()
    if not target.is_file():
        raise ValueError(f"本地数据库不存在：{target}")
    rev, counts = state(target)
    if rev != FROM:
        raise ValueError(f"当前版本 {rev}，只支持 {FROM} → {TO}，不可重复升级")
    folder = target.parent / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    backup = folder / f"{target.stem}_before_step18_{stamp}.sqlite3"
    with closing(sqlite3.connect(target.as_uri() + "?mode=ro", uri=True)) as source:
        with closing(sqlite3.connect(backup)) as dest:
            source.backup(dest)
    original = os.environ.get("COUPLEJUDGE_MIGRATION_SQLITE_PATH")
    os.environ["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = str(target)
    try:
        command.upgrade(Config(str(BACKEND / "alembic.ini")), TO)
    finally:
        if original is None:
            os.environ.pop("COUPLEJUDGE_MIGRATION_SQLITE_PATH", None)
        else:
            os.environ["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = original
    after_revision, after_counts = state(target, upgraded=True)
    if after_revision != TO or after_counts != counts:
        raise RuntimeError(f"迁移后版本或旧记录异常，请保留备份：{backup}")
    return target, backup, counts


def main():
    try:
        target, backup, counts = run_upgrade()
        print(f"成功：{FROM} -> {TO}")
        print(f"数据库：{target}")
        print(f"升级前备份：{backup}")
        print(f"原有九张业务表记录数保持不变：{counts}")
        print("旧推荐文本不会覆盖；旧推荐版本字段保持为空，查询时按 V1 显示")
        return 0
    except Exception as exc:
        print(f"升级未完成：{exc}", file=sys.stderr)
        print("请不要删除数据库或重复运行历史登记脚本", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
