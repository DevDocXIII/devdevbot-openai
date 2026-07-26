from __future__ import annotations

import os
import subprocess
import sys
from tools.paths import realpath_pair


def run_python_file(
    working_directory: str,
    file_path: str,
    args: list[str] | None = None,
) -> dict:
    if args is None:
        args = []

    abs_work_dir, full_path = realpath_pair(working_directory, file_path)

    if os.path.commonpath([abs_work_dir, full_path]) != abs_work_dir:
        return {
            "status": "error",
            "kind": "run",
            "details": f'Cannot execute "{file_path}" outside the working directory',
        }

    if not os.path.exists(full_path):
        return {
            "status": "error",
            "kind": "run",
            "details": f'File "{file_path}" not found.',
        }

    if not file_path.endswith(".py"):
        return {
            "status": "error",
            "kind": "run",
            "details": f'File "{file_path}" is not a Python file.',
        }

    cmd = [sys.executable, full_path, *list(args)]

    try:
        result = subprocess.run(
            args=cmd,
            cwd=abs_work_dir,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except subprocess.TimeoutExpired as e:
        return {
            "status": "error",
            "kind": "run",
            "details": f"timed out after {e.timeout}s",
        }
    except OSError as e:
        return {"status": "error", "kind": "run", "details": f"execute failed: {e}"}

    return {
        "status": "ok" if result.returncode == 0 else "error",
        "kind": "run",
        "details": f"exit {result.returncode}",
        "artifacts": {
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "file_path": file_path,
        },
    }
