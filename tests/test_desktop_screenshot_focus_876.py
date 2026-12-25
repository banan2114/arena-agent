"""#876: screenshot_window does not return another window's pixels, and gives the foreground back."""
from __future__ import annotations

import arena.mcp.tool_desktop_app as app

WINDOW = {"id": "W1", "internal_id": "W1", "title": "Cheat Engine", "x": 20, "y": 20, "width": 1000, "height": 700}


def _run(monkeypatch, active_before, active_after, focus_args):
    calls = []
    actives = iter([active_before, active_after])

    def fake_get(ctx, path, params=None):
        calls.append(("GET", path))
        if path == "/v1/desktop/active_window":
            return {"ok": True, "id": next(actives, active_after)}
        if path == "/v1/desktop/windows":
            return {"ok": True, "windows": [WINDOW]}
        return {"ok": True, "format": "base64", "encoding": "png", "data": "abc"}

    def fake_call(ctx, path, payload):
        calls.append(("POST", path, payload))
        return {"ok": True}

    monkeypatch.setattr(app, "_bridge_get", fake_get)
    monkeypatch.setattr(app, "_bridge_call", fake_call)
    monkeypatch.setattr(app, "_refocus_and_reresolve", lambda ctx, args, target: ({"ok": True}, None))
    monkeypatch.setattr(app, "_resolve", lambda ctx, args: {"target": WINDOW})
    monkeypatch.setattr(app, "_geom", lambda target: {"x": 20, "y": 20, "width": 1000, "height": 700})
    monkeypatch.setattr(app, "_shot_format", lambda args: "base64")
    res = app._screenshot_window(object(), {"title": "Cheat Engine", **focus_args})
    return res, calls


def test_covered_window_without_focus_is_refused_not_photographed(monkeypatch):
    res, calls = _run(monkeypatch, active_before="OTHER", active_after="OTHER", focus_args={"focus": False})
    assert res["ok"] is False and res["error"] == "window_not_frontmost"
    assert not any(c[1] == "/v1/desktop/screenshot" for c in calls)


def test_frontmost_window_without_focus_is_photographed(monkeypatch):
    res, calls = _run(monkeypatch, active_before="W1", active_after="W1", focus_args={"focus": False})
    assert res["ok"] is True
    assert any(c[1] == "/v1/desktop/screenshot" for c in calls)


def test_focus_is_given_back_after_the_screenshot(monkeypatch):
    res, calls = _run(monkeypatch, active_before="EDITOR", active_after="W1", focus_args={})
    restores = [c for c in calls if c[0] == "POST" and c[1] == "/v1/desktop/focus" and c[2].get("id") == "EDITOR"]
    assert restores, calls
    assert res["focus_restored"] is True
