"""Regression tests for IvanSkainet/arena-agent #758, #840, #846 (checked in code first)."""
from __future__ import annotations

import asyncio
import types

import pytest

from arena.admin import tailscale
from arena.mcp import catalogue, sdk_server


# ---- #840: a call's own timeout is honoured by the transport
def test_840_budget_follows_the_calls_own_timeout():
    assert sdk_server._call_budget({}) == sdk_server.TOOL_CALL_S
    assert sdk_server._call_budget({"timeout": 600}) == 615.0
    assert sdk_server._call_budget({"timeout": 99999}) == sdk_server.TOOL_CALL_MAX_S
    assert sdk_server._call_budget({"timeout": -5}) == sdk_server.TOOL_CALL_S
    assert sdk_server._call_budget({"timeout_ms": 300000}) == 315.0


# ---- #758: a second bridge does not take the funnel silently
class _Run:
    def __init__(self, stdout=""):
        self.stdout = stdout
        self.stderr = ""
        self.returncode = 0


def _fake_run(status_text, calls):
    def run(cmd, **_kw):
        calls.append(cmd)
        if cmd[1:3] == ["funnel", "status"]:
            return _Run(status_text)
        return _Run("")
    return run


@pytest.fixture()
def ts_binary(monkeypatch):
    monkeypatch.setattr(tailscale, "which_windows_or_path", lambda *_a, **_k: "/usr/bin/tailscale")


def test_758_refuses_when_another_port_holds_the_funnel(ts_binary, monkeypatch):
    calls = []
    monkeypatch.setattr(tailscale.subprocess, "run", _fake_run("https://x.ts.net (Funnel on)\n|-- / proxy http://127.0.0.1:8765", calls))
    res = tailscale.tailscale_funnel_action("start", 8800)
    assert res["ok"] is False and res["funnel_port"] == 8765
    assert not any(c[1:3] == ["funnel", "--bg"] for c in calls)


def test_758_same_port_or_explicit_takeover_starts(ts_binary, monkeypatch):
    calls = []
    monkeypatch.setattr(tailscale.subprocess, "run", _fake_run("proxy http://127.0.0.1:8765", calls))
    tailscale.tailscale_funnel_action("start", 8765)
    assert any(c[1:3] == ["funnel", "--bg"] for c in calls)
    calls.clear()
    tailscale.tailscale_funnel_action("start", 8800, takeover=True)
    assert any(c[1:3] == ["funnel", "--bg"] for c in calls)


# ---- #846: the call honours the selection the endpoint serves
def _ctx(tools):
    def handle_rpc(msg):
        if msg["method"] == "tools/list":
            return {"jsonrpc": "2.0", "id": 0, "result": {"tools": tools}}
        return {"jsonrpc": "2.0", "id": msg["id"], "result": {"content": [{"type": "text", "text": "ran"}]}}
    return types.SimpleNamespace(handle_rpc=handle_rpc, executor=None)


def _call(name, selection):
    from concurrent.futures import ThreadPoolExecutor
    tools = [{"name": "fs.read", "description": "", "inputSchema": {"type": "object"}},
             {"name": "exec.exec", "description": "", "inputSchema": {"type": "object"}}]
    ctx = _ctx(tools)
    ctx.executor = ThreadPoolExecutor(max_workers=1)
    mcp = sdk_server.SdkMcp(ctx)
    token = sdk_server._SELECTION.set(selection)
    try:
        params = types.SimpleNamespace(name=name, arguments={})
        rc = types.SimpleNamespace(request_id=1)
        return asyncio.run(mcp._call_tool(rc, params))
    finally:
        sdk_server._SELECTION.reset(token)
        ctx.executor.shutdown(wait=False)


def test_846_a_tool_outside_the_selection_is_refused():
    selection = catalogue.parse("fs") if hasattr(catalogue, "parse") else None
    if selection is None:
        pytest.skip("catalogue has no parse() in this build")
    with pytest.raises(sdk_server.MCPError) as err:
        _call("exec.exec", selection)
    assert err.value.code == -32602
