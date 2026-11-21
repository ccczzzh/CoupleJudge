"""R18 TEMP-only path/identity probe. NOT a production-safe opener.

OS-level no-follow handle walking and transactional directory durability are
NOT implemented. Never pass a live database/backup path to this module.
"""
from __future__ import annotations

import os
from pathlib import Path
import stat
import tempfile
from typing import Callable


class Refused(RuntimeError):
    pass


R18_PREFIX = "BTWN_R18_"
WINDOWS_REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
MAGIC = b"BTWN_R18_INERT_FIXTURE_"


def _is_link_or_reparse(path: Path, info: os.stat_result) -> bool:
    return bool(
        stat.S_ISLNK(info.st_mode)
        or (getattr(info, "st_file_attributes", 0) & WINDOWS_REPARSE)
        or path.is_symlink()
    )


def _lstat(path: Path) -> os.stat_result:
    try:
        return path.lstat()
    except (OSError, ValueError) as exc:
        raise Refused("R18_MISSING_OR_UNREADABLE_COMPONENT") from exc


def _identity(info: os.stat_result) -> tuple[int, int, int, int]:
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


class TempOnlyProbe:
    def __init__(self, root: Path):
        raw = Path(os.path.abspath(str(root)))
        try:
            info = _lstat(raw)
            resolved = raw.resolve(strict=True)
            temp = Path(tempfile.gettempdir()).resolve(strict=True)
        except (OSError, ValueError, RuntimeError) as exc:
            raise Refused("R18_INVALID_TEMP_ROOT") from exc
        if (
            not raw.name.startswith(R18_PREFIX)
            or temp not in resolved.parents
            or _is_link_or_reparse(raw, info)
            or not stat.S_ISDIR(info.st_mode)
        ):
            raise Refused("R18_TEMP_ONLY_ROOT_REQUIRED")
        self.root = raw

    def _contained(self, path: Path) -> Path:
        absolute = Path(os.path.abspath(str(path)))
        try:
            common = os.path.commonpath((str(self.root), str(absolute)))
        except (ValueError, OSError) as exc:
            raise Refused("R18_OUTSIDE_TEMP_SANDBOX") from exc
        if os.path.normcase(common) != os.path.normcase(str(self.root)):
            raise Refused("R18_OUTSIDE_TEMP_SANDBOX")
        if absolute == self.root:
            raise Refused("R18_ROOT_IS_NOT_FILE")
        return absolute

    def inspect(self, path: Path) -> os.stat_result:
        target = self._contained(path)
        relative = target.relative_to(self.root)
        component = self.root
        for index, part in enumerate(relative.parts):
            component = component / part
            info = _lstat(component)
            if _is_link_or_reparse(component, info):
                raise Refused("R18_SYMLINK_OR_REPARSE_DENIED")
            if index + 1 < len(relative.parts):
                if not stat.S_ISDIR(info.st_mode):
                    raise Refused("R18_PARENT_NOT_DIRECTORY")
            else:
                if not stat.S_ISREG(info.st_mode):
                    raise Refused("R18_NOT_REGULAR_FILE")
                if info.st_nlink != 1:
                    raise Refused("R18_HARDLINK_ALIAS_DENIED")
                return info
        raise Refused("R18_INVALID_TARGET")

    def read_inert(
        self,
        path: Path,
        *,
        before_open: Callable[[], None] | None = None,
        after_open: Callable[[], None] | None = None,
    ) -> bytes:
        """Only reads synthetic MAGIC fixtures; refuses link/race drift.

        This is an *experimental detector* of deterministic test races, NOT
        protection from adversarial substitutions between OS calls.
        """
        target = self._contained(path)
        original = self.inspect(target)
        if before_open is not None:
            before_open()
        next_info = self.inspect(target)
        if _identity(original) != _identity(next_info):
            raise Refused("R18_PREOPEN_IDENTITY_CHANGED")
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        try:
            fd = os.open(target, flags)
        except OSError as exc:
            raise Refused("R18_OS_OPEN_REFUSED") from exc
        try:
            handle = os.fstat(fd)
            if after_open is not None:
                after_open()
            latest = self.inspect(target)
            if (
                _identity(original) != _identity(handle)
                or _identity(handle) != _identity(latest)
            ):
                raise Refused("R18_OPEN_HANDLE_IDENTITY_DRIFT")
            # This probe may only read harmless fixtures explicitly prepared for R18.
            if handle.st_size < len(MAGIC) or handle.st_size > 256:
                raise Refused("R18_NON_SYNTHETIC_FILE_SIZE")
            contents = os.read(fd, 256)
            if not contents.startswith(MAGIC):
                raise Refused("R18_NON_SYNTHETIC_CONTENT_DENIED")
            return contents
        finally:
            os.close(fd)
