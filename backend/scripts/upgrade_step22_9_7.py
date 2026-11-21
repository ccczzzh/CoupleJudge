"""Safe 0007 -> 0008 SQLite migration, preserving old data and taking a backup."""
# P1C-1: enforced at ORIGINAL entrypoint before DB/FS/migration imports.
from p1c_gate import require_entrypoint as _p1c_require_entrypoint
_p1c_require_entrypoint("upgrade_step22_9_7")

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
import os
import sqlite3
import sys

from alembic import command
from alembic.config import Config

BACKEND = Path(__file__).resolve().parents[1]
FROM = "0007_decision_invitations"
TO = "0008_wechat_auth_sessions"
BUSINESS_TABLES = {
    "users", "couples", "couple_invites", "decisions", "compromise_records",
    "notifications", "outcome_reviews", "outcome_revisions",
    "outcome_review_archives", "decision_constraints",
}
NEW_TABLE = "auth_sessions"
REQUIRED_COLUMNS = {"session_id", "user_id", "token_hash", "created_at", "expires_at", "revoked_at"}


def db_path() -> Path:
    raw = os.environ.get("COUPLEJUDGE_MIGRATION_SQLITE_PATH", "").strip()
    target = Path(raw) if raw else BACKEND / "instance" / "couplejudge_dev.sqlite3"
    if target.suffix.lower() != ".sqlite3":
        raise ValueError("只允许本地 .sqlite3 SQLite 数据库")
    return target.resolve()


def state(path: Path, upgraded: bool = False):
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ValueError("数据库完整性检查失败")
        if db.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("外键检查失败")
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        expected = BUSINESS_TABLES | {"alembic_version"} | ({NEW_TABLE} if upgraded else set())
        if tables != expected:
            raise ValueError(f"数据库表与预期不符：{sorted(tables ^ expected)}")
        versions = db.execute("SELECT version_num FROM alembic_version").fetchall()
        if len(versions) != 1:
            raise ValueError("数据库迁移版本异常")
        if upgraded:
            columns = {r[1] for r in db.execute("PRAGMA table_info(auth_sessions)")}
            if not REQUIRED_COLUMNS.issubset(columns):
                raise ValueError("登录会话表字段不完整")
            if db.execute("SELECT COUNT(*) FROM auth_sessions").fetchone()[0] != 0:
                raise ValueError("迁移不应创建真实用户登录会话")
        counts = {table: db.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
                  for table in BUSINESS_TABLES}
        return versions[0][0], counts


def run_upgrade(path: Path | None = None):
    target = (path or db_path()).resolve()
    if not target.is_file():
        raise ValueError(f"找不到本地 SQLite 数据库：{target}")
    version, old_counts = state(target)
    if version != FROM:
        raise ValueError(f"只允许 {FROM} -> {TO}；当前版本是 {version}")
    folder = target.parent / "backups"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    backup = folder / f"{target.stem}_before_step22_9_7_{stamp}.sqlite3"
    with closing(sqlite3.connect(target.as_uri() + "?mode=ro", uri=True)) as source:
        with closing(sqlite3.connect(backup)) as destination:
            source.backup(destination)
    original = os.environ.get("COUPLEJUDGE_MIGRATION_SQLITE_PATH")
    os.environ["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = str(target)
    try:
        command.upgrade(Config(str(BACKEND / "alembic.ini")), TO)
    finally:
        if original is None:
            os.environ.pop("COUPLEJUDGE_MIGRATION_SQLITE_PATH", None)
        else:
            os.environ["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = original
    after_version, after_counts = state(target, upgraded=True)
    if after_version != TO or after_counts != old_counts:
        raise RuntimeError(f"升级后的历史数据核验未通过，请保留备份：{backup}")
    return target, backup, old_counts


def main() -> int:
    try:
        target, backup, counts = run_upgrade()
        print(f"成功：{FROM} -> {TO}")
        print(f"数据库：{target}")
        print(f"升级前备份：{backup}")
        print(f"原有 {len(BUSINESS_TABLES)} 张业务表记录数不变：{counts}")
        print("新增 auth_sessions 表；旧用户、情侣和决策未修改。")
        return 0
    except Exception as exc:
        print(f"升级未完成：{exc}", file=sys.stderr)
        print("请不要重复运行迁移命令；如发生异常请保留备份。", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
