"""Regression tests for IvanSkainet/arena-agent issues #800, #801, #878 (checked in code)."""
from __future__ import annotations

from arena.files import sandbox
from arena.mcp import tool_net
from arena.observability.audit_enhanced import score_risk


def test_800_refused_net_http_is_an_error_result():
    result = tool_net.handle_net_tool("net.http", {"url": "http://127.0.0.1:9/"}, ctx=None, run_sd=None)
    assert result is not None and result.get("isError") is True


def test_801_privileged_runners_are_rated():
    assert score_risk("sudo.run") == "critical"
    assert score_risk("admin.run") == "critical"
    assert score_risk("secrets.get") == "high"
    assert score_risk("exec.exec") == "high"


def test_878_bridge_source_autonomy_is_not_sensitive(tmp_path):
    # The bridge's own arena/autonomy/ sources are code, not the operator's posture.
    own_source = sandbox._BRIDGE_SOURCE_ROOT / "autonomy" / "posture.py"
    assert sandbox._path_hits_sensitive_prefix(own_source, tmp_path) is None


def test_878_the_agent_posture_file_stays_sensitive(tmp_path, monkeypatch):
    agent = tmp_path / "agent"
    monkeypatch.setenv("ARENA_AGENT_HOME", str(agent))
    (agent / "autonomy").mkdir(parents=True)
    posture = agent / "autonomy" / "posture.json"
    posture.write_text("{}")
    assert sandbox._path_hits_sensitive_prefix(posture, tmp_path / "home") == "autonomy"


def test_704_call_without_a_required_argument_is_refused():
    from arena.mcp import tools as mcp_tools

    assert mcp_tools._missing_required_args("fs.write", {"path": "x", "data": "y"}) == ["content"]
    assert mcp_tools._missing_required_args("fs.write", {"path": "x", "content": "y"}) == []
    assert mcp_tools._missing_required_args("no.such.tool", {}) == []
