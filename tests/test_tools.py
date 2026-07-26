import json
from pathlib import Path

import pytest

from tools.list_dir import get_files_info
from tools.read_file import get_file_content
from tools.run_python import run_python_file
from tools.write_file import write_file
from tools.dispatch import call_function, tool_cache
from tools.cache import make_key


@pytest.fixture
def sandbox(tmp_path: Path):
    (tmp_path / "hello.txt").write_text("hi", encoding="utf-8")
    (tmp_path / "app.py").write_text("print('ok')\n", encoding="utf-8")
    return str(tmp_path)


def test_list_ok(sandbox):
    r = get_files_info(sandbox, ".")
    assert r["status"] == "ok"
    names = {e["name"] for e in r["artifacts"]["entries"]}
    assert "hello.txt" in names


def test_list_escape(sandbox):
    r = get_files_info(sandbox, "..")
    assert r["status"] == "error"
    assert "outside" in r["details"]


def test_read_ok(sandbox):
    r = get_file_content(sandbox, "hello.txt")
    assert r["status"] == "ok"
    assert r["artifacts"]["content"] == "hi"
    assert r["artifacts"]["truncated"] is False


def test_read_escape(sandbox):
    r = get_file_content(sandbox, "../secret")
    assert r["status"] == "error"


def test_write_and_noop(sandbox):
    r = write_file(sandbox, "new.txt", "abc")
    assert r["status"] == "ok"
    r2 = write_file(sandbox, "new.txt", "abc")
    assert r2["status"] == "noop"


def test_write_escape(sandbox):
    r = write_file(sandbox, "../out.txt", "nope")
    assert r["status"] == "error"


def test_run_ok(sandbox):
    r = run_python_file(sandbox, "app.py")
    assert r["kind"] == "run"
    assert r["artifacts"]["returncode"] == 0
    assert "ok" in r["artifacts"]["stdout"]


def test_run_escape(sandbox):
    r = run_python_file(sandbox, "../app.py")
    assert r["status"] == "error"


def test_cache_invalidates_on_write(sandbox):
    tool_cache.clear()
    p1 = call_function(
        "get_file_content",
        {"file_path": "hello.txt"},
        working_directory=sandbox,
    )
    assert p1["artifacts"]["content"] == "hi"

    # mutate file out of band then write via tool should clear cache
    Path(sandbox, "hello.txt").write_text("changed", encoding="utf-8")
    # still cached until write
    p2 = call_function(
        "get_file_content",
        {"file_path": "hello.txt"},
        working_directory=sandbox,
    )
    assert p2["artifacts"]["content"] == "hi"

    call_function(
        "write_file",
        {"file_path": "hello.txt", "content": "changed"},
        working_directory=sandbox,
    )
    p3 = call_function(
        "get_file_content",
        {"file_path": "hello.txt"},
        working_directory=sandbox,
    )
    assert p3["artifacts"]["content"] == "changed"


def test_make_key_stable():
    assert make_key("a", {"z": 1, "a": 2}) == make_key("a", {"a": 2, "z": 1})


def test_tool_payload_json_serializable(sandbox):
    r = get_files_info(sandbox, ".")
    json.dumps(r)
