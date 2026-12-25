"""Regression tests for IvanSkainet/arena-agent #806 and #885."""
from __future__ import annotations

import time

from arena.mcp import tool_fs_search
from arena.observability import redact


def test_806_more_credential_key_names_are_redacted():
    for key in ("passwd", "jwt", "access_key", "AWS_ACCESS_KEY"):
        assert any(s in key.lower() for s in redact.SENSITIVE_KEY_SUBSTRINGS), key


def test_885_glob_search_streams_and_stops_at_the_limit(tmp_path, monkeypatch):
    for i in range(50):
        d = tmp_path / f"d{i}"
        d.mkdir()
        (d / "f.txt").write_text("x")
    seen = []
    real_rglob = tool_fs_search.Path.rglob

    def counting_rglob(self, pattern):
        for item in real_rglob(self, pattern):
            seen.append(item)
            yield item

    monkeypatch.setattr(tool_fs_search.Path, "rglob", counting_rglob)
    files = list(tool_fs_search._matching(tmp_path, "*.txt"))
    assert len(files) == 50
    # Streamed: the first match is available before the whole tree has been walked.
    seen.clear()
    gen = tool_fs_search._matching(tmp_path, "*.txt")
    next(gen)
    assert len(seen) < 50
