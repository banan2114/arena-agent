"""#550: startup reports installed packages that are below requirements.txt floors; it never installs."""
from __future__ import annotations

from arena.deps_floor import below_floor


def test_reports_package_below_floor(tmp_path):
    req = tmp_path / "requirements.txt"
    req.write_text("# comment\npytest>=999.0\n", encoding="utf-8")
    problems = below_floor(req)
    assert len(problems) == 1 and problems[0].startswith("pytest ")
    assert "below the required" in problems[0]


def test_satisfied_floor_is_silent(tmp_path):
    req = tmp_path / "requirements.txt"
    req.write_text("pytest>=0.1\n", encoding="utf-8")
    assert below_floor(req) == []


def test_missing_package_is_reported(tmp_path):
    req = tmp_path / "requirements.txt"
    req.write_text("no-such-package-xyz>=1\n", encoding="utf-8")
    assert below_floor(req) == ["no-such-package-xyz is not installed (required >=1)"]


def test_missing_file_is_silent(tmp_path):
    assert below_floor(tmp_path / "absent.txt") == []


def test_exec_endpoint_has_a_default_limit():
    from arena import rate_limit
    assert rate_limit._rl_v2_config["per_endpoint_limits"]["/v1/exec"] == 120
