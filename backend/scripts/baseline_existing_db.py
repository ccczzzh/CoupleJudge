"""Safely baseline an already-created Step 10 SQLite database in Alembic.

Run from backend/: python -m scripts.baseline_existing_db
This NEVER drops or rebuilds tables. Checks exact current schema, makes an
online SQLite backup, then records the Alembic revision marker.
"""
from __future__ import annotations


# P1C-1: enforced at the ORIGINAL entrypoint before DB/FS/migration imports.
from p1c_gate import require_entrypoint as _p1c_require_entrypoint
_p1c_require_entrypoint("baseline_existing_db")
from datetime import datetime, timezone
from contextlib import closing
from pathlib import Path
import os
import sqlite3
import sys

from alembic import command
from alembic.config import Config
from sqlalchemy import CheckConstraint, UniqueConstraint, create_engine, inspect
from sqlalchemy.dialects import sqlite

from app.models import Base

BACKEND = Path(__file__).resolve().parents[1]
DEFAULT_LOCAL_DB = BACKEND / "instance" / "couplejudge_dev.sqlite3"
REVISION = "0001_initial"


def get_local_db_path() -> Path:
    override = os.environ.get("COUPLEJUDGE_MIGRATION_SQLITE_PATH", "").strip()
    path = Path(override) if override else DEFAULT_LOCAL_DB
    if path.suffix.lower() != ".sqlite3":
        raise ValueError("只支持 SQLite .sqlite3 文件")
    return path.resolve()


def _compact(value) -> str:
    return "".join(str(value).lower().split()).strip("()")


def _table_fks_from_metadata(table):
    return {(
        tuple(fk.column_keys), fk.referred_table.name,
        tuple(element.column.name for element in fk.elements)
    ) for fk in table.foreign_key_constraints}


def _table_fks_from_db(inspector, tablename):
    return {(
        tuple(fk["constrained_columns"]), fk["referred_table"], tuple(fk["referred_columns"])
    ) for fk in inspector.get_foreign_keys(tablename)}


def check_current_schema(connection) -> list[str]:
    """Refuse to stamp a schema that differs from our six-table v1 baseline."""
    inspector = inspect(connection)
    existing = set(inspector.get_table_names())
    required = set(Base.metadata.tables) - {"outcome_reviews", "outcome_revisions", "outcome_review_archives", "decision_constraints", "auth_sessions"}
    # Freeze the comparison to the Step 11 v1 schema. The current ORM now
    # contains the Step 12 additions, which are NOT part of revision 0001.
    added_later_columns = {"final_choice", "outcome_reported_by", "outcome_revision",
                           "recommendation_rule_version", "recommendation_strategy", "recommendation_category",
                           "invitation_status", "invitation_responded_at"}
    if "alembic_version" in existing:
        raise ValueError("已存在 alembic_version；请使用 alembic current 检查，不要重复 baseline")
    if existing != required:
        raise ValueError(f"数据表不匹配：缺少 {sorted(required-existing)}；多余 {sorted(existing-required)}")

    integrity = connection.exec_driver_sql("PRAGMA integrity_check").scalar()
    if integrity != "ok":
        raise ValueError(f"SQLite 完整性检查失败：{integrity}")

    for name in sorted(required):
        table = Base.metadata.tables[name]
        db_cols = {col["name"]: col for col in inspector.get_columns(name)}
        expected_cols = {col.name: col for col in table.columns
                         if not ((name == "decisions" and col.name in added_later_columns)
                                 or (name == "compromise_records" and col.name == "confirmed_revision"))}
        if set(db_cols) != set(expected_cols):
            raise ValueError(f"{name} 列不一致：模型 {sorted(expected_cols)}；数据库 {sorted(db_cols)}")
        for colname, expected in expected_cols.items():
            real = db_cols[colname]
            expected_type = str(expected.type.compile(dialect=sqlite.dialect())).upper()
            actual_type = str(real["type"].compile(dialect=sqlite.dialect())).upper()
            if expected_type != actual_type:
                raise ValueError(f"{name}.{colname} 类型不一致：{actual_type} ≠ {expected_type}")
            if bool(real["nullable"]) != bool(expected.nullable) and not expected.primary_key:
                raise ValueError(f"{name}.{colname} 是否允许 NULL 不一致")
            if bool(real["primary_key"]) != bool(expected.primary_key):
                raise ValueError(f"{name}.{colname} 主键定义不一致")

        expected_fks = _table_fks_from_metadata(table)
        if name == "decisions":
            expected_fks = {item for item in expected_fks if item[0] != ("outcome_reported_by",)}
        if _table_fks_from_db(inspector, name) != expected_fks:
            raise ValueError(f"{name} 外键结构不一致")

        actual_indexes = {(tuple(idx["column_names"]), bool(idx["unique"])) for idx in inspector.get_indexes(name)}
        expected_indexes = {(tuple(col.name for col in idx.columns), bool(idx.unique)) for idx in table.indexes}
        if actual_indexes != expected_indexes:
            raise ValueError(f"{name} 索引不一致")

        actual_uniques = {tuple(item["column_names"]) for item in inspector.get_unique_constraints(name)}
        expected_uniques = {
            tuple(col.name for col in constraint.columns)
            for constraint in table.constraints if isinstance(constraint, UniqueConstraint)
        }
        if name == "compromise_records":
            expected_uniques.discard(("case_id",))  # added at Step 15, not present in 0001
        if actual_uniques != expected_uniques:
            raise ValueError(f"{name} 唯一约束不一致")

        actual_checks = {_compact(item["sqltext"]) for item in inspector.get_check_constraints(name)}
        expected_checks = {
            _compact(constraint.sqltext)
            for constraint in table.constraints if isinstance(constraint, CheckConstraint)
        }
        if name == "decisions":
            expected_checks.discard(_compact("final_choice IN ('option_a','option_b','other','undecided')"))
        if actual_checks != expected_checks:
            raise ValueError(f"{name} 检查约束不一致")

    return sorted(required)


def online_backup(source: Path) -> Path:
    dest_dir = source.parent / "backups"
    dest_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    destination = dest_dir / f"{source.stem}_before_alembic_{timestamp}.sqlite3"
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as input_db:
        with closing(sqlite3.connect(destination)) as backup_db:
            input_db.backup(backup_db)
    return destination


def baseline(path: Path | None = None) -> tuple[Path, Path, list[str]]:
    db_path = (path or get_local_db_path()).resolve()
    if not db_path.is_file():
        raise FileNotFoundError(f"本地数据库不存在：{db_path}。请先运行第 10 步初始化。")
    engine = create_engine(f"sqlite+pysqlite:///{db_path.as_posix()}")
    try:
        with engine.connect() as conn:
            tables = check_current_schema(conn)
    finally:
        engine.dispose()

    backup_path = online_backup(db_path)
    config = Config(str(BACKEND / "alembic.ini"))
    # Migration env.py deliberately uses this override only for SQLite.
    previous = os.environ.get("COUPLEJUDGE_MIGRATION_SQLITE_PATH")
    os.environ["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = str(db_path)
    try:
        command.stamp(config, REVISION)
    finally:
        if previous is None:
            os.environ.pop("COUPLEJUDGE_MIGRATION_SQLITE_PATH", None)
        else:
            os.environ["COUPLEJUDGE_MIGRATION_SQLITE_PATH"] = previous
    return db_path, backup_path, tables


def main() -> int:
    try:
        path, backup, names = baseline()
    except Exception as exc:
        print(f"初始版本登记失败（未主动删改业务表）：{exc}", file=sys.stderr)
        return 1
    print("成功：现有数据库登记为 Alembic 版本 0001_initial")
    print(f"数据库：{path}")
    print(f"原数据备份：{backup}")
    print(f"业务表（{len(names)}）：{', '.join(names)}")
    print("注意：仅新增迁移版本记录，不会清空已有记录。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
