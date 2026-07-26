from __future__ import annotations

from typing import Any, Callable

from tools.cache import ToolCache
from tools.list_dir import get_files_info
from tools.read_file import get_file_content
from tools.run_python import run_python_file
from tools.schemas import TOOLS
from tools.write_file import write_file

ARG_WHITELISTS: dict[str, set[str]] = {
    "get_files_info": {"working_directory", "directory"},
    "get_file_content": {"working_directory", "file_path"},
    "run_python_file": {"working_directory", "file_path", "args"},
    "write_file": {"working_directory", "file_path", "content"},
}

FUNCTION_MAP: dict[str, Callable[..., dict]] = {
    "get_files_info": get_files_info,
    "get_file_content": get_file_content,
    "run_python_file": run_python_file,
    "write_file": write_file,
}

CACHEABLE = frozenset({"get_files_info", "get_file_content"})
tool_cache = ToolCache()


def call_function(
    name: str,
    args: dict[str, Any],
    *,
    working_directory: str,
    verbose: bool = False,
) -> dict:
    if verbose:
        print(f"Calling function: {name}({args})")
    else:
        print(f" - Calling function: {name}")

    if name not in FUNCTION_MAP:
        return {
            "status": "error",
            "kind": name,
            "details": f"Unknown function: {name}",
        }

    supplied = dict(args)
    supplied["working_directory"] = working_directory
    allowed = ARG_WHITELISTS[name]
    filtered = {k: v for k, v in supplied.items() if k in allowed}

    if name in CACHEABLE:
        cached = tool_cache.get(name, filtered)
        if cached is not None:
            if verbose:
                print("  (cache hit)")
            return cached

    try:
        payload = FUNCTION_MAP[name](**filtered)
    except Exception as exc:  # noqa: BLE001 — surface tool failures to the model
        payload = {
            "status": "error",
            "kind": name,
            "details": f"Exception: {exc}",
        }

    if name in CACHEABLE and payload.get("status") == "ok":
        tool_cache.set(name, filtered, payload)
    if name == "write_file" and payload.get("status") in {"ok", "noop"}:
        tool_cache.clear()

    return payload


__all__ = ["TOOLS", "call_function", "ARG_WHITELISTS", "tool_cache"]
