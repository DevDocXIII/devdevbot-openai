# Shared path containment helpers for the tool sandbox.
from __future__ import annotations

import os
from pathlib import Path


def resolve_in_sandbox(working_directory: str, relative: str) -> tuple[Path, Path] | tuple[None, str]:
    """
    Resolve relative path under working_directory.

    Returns (sandbox, target) on success, or (None, error_detail) on containment failure.
    """
    sandbox = Path(working_directory).resolve()
    target = (sandbox / relative).resolve()
    try:
        target.relative_to(sandbox)
    except ValueError:
        return None, "outside working dir"
    return sandbox, target


def is_within(sandbox: Path, target: Path) -> bool:
    try:
        target.relative_to(sandbox)
        return True
    except ValueError:
        return False


def realpath_pair(working_directory: str, relative: str) -> tuple[str, str]:
    """Absolute real paths for os.path.commonpath-style checks."""
    base = os.path.realpath(working_directory)
    target = os.path.realpath(os.path.join(base, relative))
    return base, target
