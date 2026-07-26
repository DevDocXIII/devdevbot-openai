# read_file.py — get_file_content tool implementation.
#
# Truncation matters: agent history re-sends every prior tool result each turn.
# Unbounded file reads will blow context on both cloud and local models.
# We read MAX_CHARS+1 so we can set truncated=true without a second pass.

from __future__ import annotations

import os
from config import MAX_CHARS
from tools.paths import realpath_pair


def get_file_content(working_directory: str, file_path: str) -> dict:
    base, target = realpath_pair(working_directory, file_path)

    if os.path.commonpath([base, target]) != base:
        return {"status": "error", "kind": "read", "details": "outside working dir"}

    if not os.path.isfile(target):
        return {
            "status": "error",
            "kind": "read",
            "details": f'not a file: "{file_path}"',
        }

    try:
        with open(target, "r", encoding="utf-8", errors="replace") as f:
            # errors="replace" keeps binary-ish files from crashing the tool
            content = f.read(MAX_CHARS + 1)
        truncated = len(content) > MAX_CHARS
        if truncated:
            content = content[:MAX_CHARS]
        return {
            "status": "ok",
            "kind": "read",
            "artifacts": {
                "file_path": file_path,
                "content": content,
                "truncated": truncated,
                "max_chars": MAX_CHARS,
            },
        }
    except OSError as e:
        return {"status": "error", "kind": "read", "details": f"read failed: {e}"}
