# paths.py — sandbox path math (the security heart of every file tool).
#
# Threat model (simple): the LLM supplies relative paths like "pkg/foo.py" or
# "../../.ssh/id_rsa". We must refuse anything that resolves *outside*
# WORKING_DIRECTORY after normalization (symlinks, "..", absolute paths).
#
# Two common techniques:
#   1) Path.resolve() + relative_to(sandbox)  → raises ValueError if outside
#   2) realpath + commonpath([base, target]) == base
#
# Both appear in this codebase so you can compare styles (write uses 1;
# list/read/run use 2 via realpath_pair).

from __future__ import annotations

import os
from pathlib import Path


def resolve_in_sandbox(
    working_directory: str, relative: str
) -> tuple[Path, Path] | tuple[None, str]:
    """
    Resolve relative path under working_directory.

    Returns (sandbox, target) on success, or (None, error_detail) on failure.
    `.resolve()` expands ".." and follows symlinks — do this *before* comparing.
    """
    sandbox = Path(working_directory).resolve()
    target = (sandbox / relative).resolve()
    try:
        # relative_to succeeds only if target is sandbox or a descendant.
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
    """
    Absolute real paths for os.path.commonpath-style checks.

    After this, a safe target satisfies:
        os.path.commonpath([base, target]) == base
    If the user passes "..", target will share a *parent* of base, so
    commonpath != base and the tool returns an error.
    """
    base = os.path.realpath(working_directory)
    target = os.path.realpath(os.path.join(base, relative))
    return base, target
