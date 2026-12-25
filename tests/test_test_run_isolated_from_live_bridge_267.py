"""The suite must not reach the token of the bridge running on this machine (#267, #209).

Before the fix a test that rotated the token, or wrote state without naming a path, used the
developer's own agent home, so the bridge running there was logged out mid-run.
"""
from __future__ import annotations

import os
from pathlib import Path

from arena import home


def _real_default_home() -> Path:
    # What agent_home() picks with no environment at all: the developer's home, not this run's.
    return Path.home() / "arena-bridge"


def test_agent_home_is_private_to_this_run():
    assert Path(os.environ["ARENA_AGENT_HOME"]).resolve() != _real_default_home().resolve()
    assert Path(home.agent_home()).resolve() != _real_default_home().resolve()


def test_token_path_is_inside_the_private_home():
    token = Path(home.token_path()).resolve()
    private = Path(os.environ["ARENA_AGENT_HOME"]).resolve()
    assert private in token.parents
    assert token != (_real_default_home() / "token.txt").resolve()


def test_private_home_exists_for_the_run():
    # The directory is removed at exit by atexit; it exists while the run uses it.
    assert Path(os.environ["ARENA_AGENT_HOME"]).is_dir()
