"""#134: a negative or zero timeout must not reach asyncio.wait_for or the process."""
from __future__ import annotations

import pytest

from arena.exec.request_shape import _positive_or, limits_and_env


class _Cfg(dict):
    pass


class _Ctx:
    default_max_output = 1000


@pytest.mark.parametrize("raw", [-5, -1])
def test_negative_timeout_takes_the_default(raw):
    cfg = _Cfg(timeout=30, max_timeout=120, max_output=5000)
    timeout, _max_output, _env = limits_and_env({"timeout": raw}, cfg, _Ctx())
    assert timeout == 30


def test_zero_timeout_still_takes_the_default():
    cfg = _Cfg(timeout=30, max_timeout=120, max_output=5000)
    timeout, _, _ = limits_and_env({"timeout": 0}, cfg, _Ctx())
    assert timeout == 30


def test_positive_timeout_is_kept_and_clamped():
    cfg = _Cfg(timeout=30, max_timeout=120, max_output=5000)
    assert limits_and_env({"timeout": 45}, cfg, _Ctx())[0] == 45
    assert limits_and_env({"timeout": 999}, cfg, _Ctx())[0] == 120


def test_positive_or_helper():
    assert _positive_or(-3, 9) == 9
    assert _positive_or(0, 9) == 9
    assert _positive_or(4, 9) == 4
