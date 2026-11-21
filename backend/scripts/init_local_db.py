"""Explicitly create/check the *local-only* CoupleJudge SQLite dev database.

Usage from backend/: python -m scripts.init_local_db
This script never connects to Supabase/PostgreSQL or creates test users.
"""
# P1C-1: enforced at the ORIGINAL entrypoint before DB/FS/migration imports.
from p1c_gate import require_entrypoint as _p1c_require_entrypoint
_p1c_require_entrypoint("init_local_db")

from pathlib import Path
from sqlalchemy import create_engine, event, inspect
from app.models import Base  # Imports all model metadata.

BACKEND_DIR = Path(__file__).resolve().parents[1]
LOCAL_DB = BACKEND_DIR / "instance" / "couplejudge_dev.sqlite3"


def initialize_local_database(db_path: Path) -> tuple[bool, list[str]]:
    """Create schema only for a *new* file; verify existing files read-only-ish.

    Returns (created, sorted_table_names). An existing database with an
    incomplete/unknown schema is rejected; never silently migrate or reset it.
    """
    path = Path(db_path).resolve()
    if path.exists() and not path.is_file():
        raise ValueError(f"数据库路径不是文件：{path}")

    existed = path.exists()
    if not existed:
        path.parent.mkdir(parents=True, exist_ok=True)

    engine = create_engine(f"sqlite+pysqlite:///{path.as_posix()}")
    @event.listens_for(engine, "connect")
    def _foreign_keys(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute("PRAGMA foreign_keys=ON")
        finally:
            cursor.close()

    try:
        expected = set(Base.metadata.tables)
        if not existed:
            Base.metadata.create_all(engine)
        with engine.connect() as connection:
            actual = set(inspect(connection).get_table_names())
            if actual != expected:
                raise RuntimeError(
                    f"现有数据库结构与当前模型不同；不会自动修改。"
                    f" 缺少：{sorted(expected - actual)}；额外：{sorted(actual - expected)}"
                )
        return (not existed), sorted(actual)
    finally:
        engine.dispose()


def main() -> int:
    try:
        created, tables = initialize_local_database(LOCAL_DB)
    except Exception as exc:
        print(f"失败：{exc}")
        return 1
    print("本地开发数据库已创建。" if created else "发现已有本地开发数据库；只检查结构，没有重建或删除数据。")
    print(f"文件：{LOCAL_DB}")
    print(f"数据表（{len(tables)}）：{', '.join(tables)}")
    print("提示：这是本地 SQLite，不是 PostgreSQL；微信登录尚未启用。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
