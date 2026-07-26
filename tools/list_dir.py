# list_dir.py — get_files_info tool implementation.
#
# Payload convention used by all tools in this project:
#   {"status": "ok"|"error", "kind": "<short tag>", "details"?, "artifacts"?}
# main.py dumps this dict as JSON into the OpenAI tool message content.

from __future__ import annotations

import os
from tools.paths import realpath_pair


def get_files_info(working_directory: str, directory: str = ".") -> dict:
    abs_working_dir, target_dir = realpath_pair(working_directory, directory)

    # Containment: refuse ".." and absolute paths that escape the sandbox.
    if os.path.commonpath([abs_working_dir, target_dir]) != abs_working_dir:
        return {"status": "error", "kind": "list", "details": "outside working dir"}

    if not os.path.isdir(target_dir):
        return {
            "status": "error",
            "kind": "list",
            "details": f'not a directory: "{directory}"',
        }

    entries = []
    for name in sorted(os.listdir(target_dir)):
        p = os.path.join(target_dir, name)
        entries.append(
            {
                "name": name,
                "is_dir": os.path.isdir(p),
                # size only for files; dirs would need a recursive walk
                "size": os.path.getsize(p) if os.path.isfile(p) else None,
            }
        )

    return {
        "status": "ok",
        "kind": "list",
        "artifacts": {"directory": directory, "entries": entries},
    }
