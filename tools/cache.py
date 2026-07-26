# cache.py — tiny in-process memo for expensive/repeated tool results.
#
# Why cache reads? Agent loops often re-list "." or re-read the same file.
# Serving a cached payload avoids disk I/O and shrinks repeated tokens a bit.
#
# Why clear on write? If you don't, the model can "read" stale content after
# an edit — a classic agent footgun (and a bug we fixed vs the older project).
#
# Keys must be stable: same logical args → same key. sort_keys=True on JSON
# makes {"a":1,"b":2} and {"b":2,"a":1} collide correctly.

from __future__ import annotations

import json
from typing import Any


def make_key(name: str, args: dict[str, Any]) -> str:
    try:
        args_str = json.dumps(args, sort_keys=True, separators=(",", ":"))
    except TypeError:
        # Fallback when something non-JSON-serializable sneaks into args.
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
    """In-process cache for read/list tools. Cleared on write (see dispatch)."""

    def __init__(self) -> None:
        self._payloads: dict[str, dict] = {}

    def get(self, name: str, args: dict[str, Any]) -> dict | None:
        return self._payloads.get(make_key(name, args))

    def set(self, name: str, args: dict[str, Any], payload: dict) -> None:
        self._payloads[make_key(name, args)] = payload

    def clear(self) -> None:
        self._payloads.clear()
