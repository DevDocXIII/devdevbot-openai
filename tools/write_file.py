# write_file.py — create/overwrite text files inside the sandbox only.
#
# Extra ideas beyond path containment:
#   • noop if content unchanged → model can "write" safely without churn
#   • .bak backups before overwrite → easy undo while learning/agents experiment
#   • Path.relative_to for containment (same idea as realpath+commonpath)

from __future__ import annotations

from pathlib import Path


def write_file(working_directory: str, file_path: str, content: str) -> dict:
    sandbox = Path(working_directory).resolve()
    # join then resolve so "../outside" is caught after normalization
    full_path = (sandbox / file_path).resolve()

    try:
        full_path.relative_to(sandbox)
    except ValueError:
        return {
            "status": "error",
            "kind": "write",
            "details": f'Cannot write outside working dir: "{file_path}"',
        }

    # Idempotent write: identical content → status "noop" (no new .bak).
    existing = None
    if full_path.exists():
        try:
            existing = full_path.read_text(encoding="utf-8")
        except OSError:
            existing = None

    if existing is not None and existing == content:
        return {"status": "noop", "kind": "write", "details": "already up to date"}

    # Rotate backups: file.py.bak, file.py.bak.1, file.py.bak.2, …
    if full_path.exists():
        backup_path = full_path.with_suffix(full_path.suffix + ".bak")
        counter = 1
        while backup_path.exists():
            backup_path = full_path.with_suffix(f"{full_path.suffix}.bak.{counter}")
            counter += 1
        full_path.rename(backup_path)

    try:
        full_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return {"status": "error", "kind": "write", "details": f"mkdir failed: {e}"}

    try:
        full_path.write_text(content, encoding="utf-8")
    except OSError as e:
        return {"status": "error", "kind": "write", "details": f"write failed: {e}"}

    return {
        "status": "ok",
        "kind": "write",
        "details": f'wrote "{file_path}"',
        "artifacts": {"filepath": str(full_path), "bytes": len(content)},
    }
