from __future__ import annotations

import json
from typing import Any


def make_key(name: str, args: dict[str, Any]) -> str:
    try:
        args_str = json.dumps(args, sort_keys=True, separators=(",", ":"))
    except TypeError:
        safe = {
            k: (
                v
                if isinstance(v, (str, int, float, bool, list, dict, type(None)))
                else str(v)
            )
            for k, v in args.items()
        }
        args_str = json.dumps(safe, sort_keys=True, separators=(",", ":"))
    return f"{name}|{args_str}"


class ToolCache:
    """In-process cache for read/list tools. Cleared on write."""

    def __init__(self) -> None:
        self._payloads: dict[str, dict] = {}

    def get(self, name: str, args: dict[str, Any]) -> dict | None:
        return self._payloads.get(make_key(name, args))

    def set(self, name: str, args: dict[str, Any], payload: dict) -> None:
        self._payloads[make_key(name, args)] = payload

    def clear(self) -> None:
        self._payloads.clear()
