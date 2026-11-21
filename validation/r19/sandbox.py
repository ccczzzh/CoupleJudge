"""R19 synthetic SQLite sandbox boundaries; never point this at a real database."""
from __future__ import annotations
import os
from pathlib import Path
import stat
import tempfile

PREFIX = "BTWN_R19_"
REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)

class Refused(RuntimeError):
    """R19 fail-closed synthetic fixture refusal."""


def root_guard(path: Path) -> Path:
    path = Path(os.path.abspath(str(path)))
    try:
        info = path.lstat()
        resolved = path.resolve(strict=True)
        temp = Path(tempfile.gettempdir()).resolve(strict=True)
    except (OSError, ValueError, RuntimeError) as exc:
        raise Refused("R19_TEMP_ROOT_MISSING") from exc
    if (not path.name.startswith(PREFIX)
        or temp not in resolved.parents
        or not stat.S_ISDIR(info.st_mode)
        or path.is_symlink()
        or bool(getattr(info,"st_file_attributes",0)&REPARSE)):
        raise Refused("R19_TEMP_ONLY_ROOT_REQUIRED")
    return path


def guarded_path(root: Path, path: Path, *, allow_missing_leaf: bool=False) -> Path:
    root = root_guard(root)
    path = Path(os.path.abspath(str(path)))
    try:
        rel = path.relative_to(root)
    except ValueError as exc:
        raise Refused("R19_OUTSIDE_TEST_ROOT") from exc
    if len(rel.parts)==0:
        raise Refused("R19_ROOT_NOT_TARGET")
    component=root
    for index,part in enumerate(rel.parts):
        component=component/part
        is_last=index==len(rel.parts)-1
        try:
            info=component.lstat()
        except FileNotFoundError as exc:
            if is_last and allow_missing_leaf:
                return path
            raise Refused("R19_MISSING_PATH_COMPONENT") from exc
        except OSError as exc:
            raise Refused("R19_PATH_COMPONENT_UNSAFE") from exc
        if stat.S_ISLNK(info.st_mode) or bool(getattr(info,"st_file_attributes",0)&REPARSE):
            raise Refused("R19_REPARSE_OR_SYMLINK_DENIED")
        if not is_last and not stat.S_ISDIR(info.st_mode):
            raise Refused("R19_PARENT_NOT_DIRECTORY")
        if is_last and stat.S_ISREG(info.st_mode) and info.st_nlink!=1:
            raise Refused("R19_HARDLINK_ALIAS_DENIED")
    return path


def assert_synthetic_source(root: Path) -> Path:
    path = guarded_path(root,Path(root)/"active"/"synthetic_active.sqlite3")
    if not path.is_file():
        raise Refused("R19_SOURCE_MUST_BE_REGULAR")
    return path


def assert_backup_dir(root: Path) -> Path:
    path=guarded_path(root,Path(root)/"backups")
    if not path.is_dir():
        raise Refused("R19_BACKUP_DIR_MISSING")
    return path


def assert_restore_dir(root: Path) -> Path:
    path=guarded_path(root,Path(root)/"restores")
    if not path.is_dir():
        raise Refused("R19_RESTORE_DIR_MISSING")
    return path
