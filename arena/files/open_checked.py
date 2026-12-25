"""Open a file, then check what was opened (#881).

A file tool that checks a path and then opens that path by name leaves a window: a
symlink put in place between the two steps is followed to a file the check never saw.
Here the order is reversed. The file is opened (links are followed, as they always were), the path the descriptor
really refers to is read back from the kernel, and the caller's rule is asked about that
path. A link is therefore judged by its target, which is what gets read. The read then goes through the
descriptor the rule was asked about.

Linux reads the path from ``/proc/self/fd``. macOS asks ``F_GETPATH``. Elsewhere the
read-back is not available, so the result is no stronger than the check before the open.
"""
from __future__ import annotations

import os
import sys
from collections.abc import Callable
from pathlib import Path
from typing import IO

_BINARY = getattr(os, "O_BINARY", 0)


class OpenRefused(PermissionError):
    """The file the descriptor refers to is not one the rule allows."""


def _opened_path(fd: int) -> Path | None:
    if sys.platform.startswith("linux"):
        try:
            return Path(os.readlink(f"/proc/self/fd/{fd}"))
        except OSError:
            return None
    if sys.platform == "darwin":
        try:
            import ctypes  # noqa: PLC0415
            import fcntl  # noqa: PLC0415
            buf = ctypes.create_string_buffer(1024)
            fcntl.fcntl(fd, getattr(fcntl, "F_GETPATH", 50), buf)
            return Path(buf.value.decode("utf-8", "replace"))
        except (OSError, ValueError):
            return None
    return None


def open_verified(path: str | os.PathLike[str], recheck: Callable[[Path], str | None],
                  mode: str = "rb") -> IO:
    """Open ``path`` for reading and refuse it when ``recheck`` says so about the file opened.

    ``recheck`` gets the path the descriptor refers to and returns a refusal reason or None.
    Raises ``OpenRefused`` with that reason, before anything is read.
    """
    fd = os.open(os.fspath(path), os.O_RDONLY | _BINARY)
    try:
        actual = _opened_path(fd)
        if actual is not None:
            reason = recheck(actual)
            if reason is not None:
                raise OpenRefused(reason)
        return os.fdopen(fd, mode)
    except BaseException:
        os.close(fd)
        raise
