"""#765: every MCP tool has a risk class, and the halt gate lets read-only tools through."""
from __future__ import annotations

from arena.extension_bridge.policy import classify_tool_risk
from arena.mcp.tool_registry import MCP_TOOLS

# scenario.run is unknown on purpose: its risk is derived per invocation from the tools it wraps.
DERIVED_PER_CALL = {"scenario.run"}


def test_no_catalogue_tool_is_unknown():
    unknown = sorted(t["name"] for t in MCP_TOOLS if classify_tool_risk(t["name"]) == "unknown")
    assert set(unknown) <= DERIVED_PER_CALL, unknown


def test_acting_tools_are_dangerous_and_read_only_ones_safe():
    assert classify_tool_risk("fs.write_base64") == "dangerous"
    assert classify_tool_risk("mission.autopilot_start") == "dangerous"
    assert classify_tool_risk("input_helper.click") == "dangerous"
    assert classify_tool_risk("audit.digest") == "safe"
    assert classify_tool_risk("exec.ping") == "safe"
    assert classify_tool_risk("desktop_app.screenshot_window") == "medium"


def test_halt_gate_blocks_actuation_but_not_reading(monkeypatch):
    import arena.control as control

    monkeypatch.setattr(control, "_agent_halt_reason", lambda: {"halted": True, "reason": "test"})
    assert control._agent_halt_block_for_tool("audit.digest") is None
    blocked = control._agent_halt_block_for_tool("fs.write_base64")
    assert blocked is not None and blocked["risk"] == "dangerous"
