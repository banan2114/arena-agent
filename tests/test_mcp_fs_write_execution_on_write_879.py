"""#879: MCP fs.write / fs.create apply the execution-on-write rule the REST writers apply."""
from __future__ import annotations

import types
from pathlib import Path

import pytest

from arena.mcp.tool_fs import handle_fs_tool


@pytest.fixture()
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    return tmp_path


def _ctx():
    return types.SimpleNamespace(under_root=lambda p, root: str(p).startswith(str(root)))


@pytest.mark.parametrize("name", ["fs.write", "fs.create"])
@pytest.mark.parametrize("rel", [".bashrc", ".local/bin/git", ".config/autostart/x.desktop"])
def test_execution_on_write_targets_are_refused(home, name, rel):
    target = home / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    result = handle_fs_tool(name, {"path": str(target), "content": "x"}, ctx=_ctx())
    assert result["isError"] is True
    assert "not allowed" in result["content"][0]["text"]
    assert not target.exists()


def test_ordinary_write_still_works(home):
    target = home / "notes.txt"
    result = handle_fs_tool("fs.write", {"path": str(target), "content": "x"}, ctx=_ctx())
    assert not result.get("isError")
    assert target.read_text() == "x"
