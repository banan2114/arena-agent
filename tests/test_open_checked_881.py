"""#881: a file tool asks the rule about the file it opened, and refuses a link in the last component."""
from __future__ import annotations

import os
import sys

import pytest

from arena.files.open_checked import OpenRefused, open_verified
from arena.mcp.fs_read import read_answer

pytestmark = pytest.mark.skipif(not sys.platform.startswith("linux"), reason="read-back of the descriptor is Linux here")


def _text(answer):
    return "".join(c["text"] for c in answer["content"])


def test_a_plain_file_is_read_and_the_rule_sees_its_own_path(tmp_path):
    target = tmp_path / "notes.txt"
    target.write_text("hello", encoding="utf-8")
    seen = []
    answer = read_answer(target, None, recheck=lambda p: seen.append(p) or None)
    assert _text(answer).startswith("hello")
    assert seen == [target.resolve()]


def test_the_rule_is_asked_about_the_target_not_the_link(tmp_path):
    real = tmp_path / "real.txt"
    real.write_text("payload", encoding="utf-8")
    link = tmp_path / "innocent.txt"
    link.symlink_to(real)
    seen = []
    answer = read_answer(link, None, recheck=lambda p: seen.append(p) or None)
    assert "payload" in _text(answer)
    assert seen == [real.resolve()], "the rule must see the file that was opened"


def test_a_target_the_rule_refuses_is_not_read(tmp_path):
    secret = tmp_path / ".env"
    secret.write_text("TOKEN=abc", encoding="utf-8")
    link = tmp_path / "looks_fine.txt"
    link.symlink_to(secret)

    def refuse_env(actual):
        return "sensitive file" if actual.name == ".env" else None

    answer = read_answer(link, None, recheck=refuse_env)
    assert answer["isError"] is True
    assert "TOKEN" not in _text(answer)
    assert "sensitive file" in _text(answer)


def test_a_link_to_a_permitted_file_still_reads(tmp_path):
    real = tmp_path / "real.txt"
    real.write_text("x", encoding="utf-8")
    link = tmp_path / "link.txt"
    link.symlink_to(real)
    answer = read_answer(link, None, recheck=lambda p: None)
    assert "isError" not in answer and _text(answer) == "x"


def test_open_verified_closes_the_descriptor_when_refused(tmp_path):
    target = tmp_path / "f.txt"
    target.write_text("y", encoding="utf-8")
    before = len(os.listdir("/proc/self/fd"))
    with pytest.raises(OpenRefused):
        open_verified(target, lambda p: "no")
    assert len(os.listdir("/proc/self/fd")) == before
