"""#454: the dashboard token leaves the address bar after one visit.

A valid ``?token=`` is exchanged for a cookie (302, no token in the Location). The cookie is
not the bridge token and stops working when the token rotates. The request log masks the token.
"""
from __future__ import annotations

import re

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from arena.app_keys import APP_CFG
from arena.gui import session_exchange
from arena.gui.handlers import make_gui_handlers
from arena.observability.redact import redact_string

TOKEN = "t" * 43


class _Ctx:
    version = "test"
    bridge_dir = None
    cors_json_response = staticmethod(lambda body, status=200: web.json_response(body, status=status))


@pytest.fixture()
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(_Ctx, "bridge_dir", tmp_path)
    (tmp_path / "dashboard").mkdir()
    (tmp_path / "dashboard" / "index.html").write_text("<script>window.ARENA_TOKEN=\"{{TOKEN}}\";</script>")
    handlers = make_gui_handlers(_Ctx())
    application = web.Application()
    application[APP_CFG] = {"token": TOKEN}
    application.router.add_get("/gui", handlers.gui)
    application.router.add_get("/gui/v2", handlers.gui_v2)
    return application


async def _client(app):
    server = TestServer(app)
    client = TestClient(server)
    await client.start_server()
    return client


@pytest.mark.asyncio
async def test_valid_url_token_is_exchanged_and_removed_from_location(app):
    client = await _client(app)
    try:
        resp = await client.get(f"/gui?token={TOKEN}", allow_redirects=False)
        assert resp.status == 302
        assert TOKEN not in resp.headers["Location"]
        assert "token=" not in resp.headers["Location"]
        cookie = resp.headers["Set-Cookie"]
        assert "HttpOnly" in cookie and "SameSite=Strict" in cookie and "Path=/gui" in cookie
        assert TOKEN not in cookie
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_cookie_opens_the_dashboard_without_the_token_in_the_url(app):
    client = await _client(app)
    try:
        resp = await client.get(f"/gui?token={TOKEN}", allow_redirects=False)
        sid = re.search(r"arena_gui_session=([^;]+)", resp.headers["Set-Cookie"]).group(1)
        page = await client.get("/gui", cookies={session_exchange.COOKIE: sid})
        assert page.status == 200
        assert TOKEN in await page.text()
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_no_token_and_no_cookie_shows_login(app):
    client = await _client(app)
    try:
        page = await client.get("/gui")
        text = await page.text()
        assert page.status == 200
        assert TOKEN not in text
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_rotating_the_token_signs_the_session_out(app):
    client = await _client(app)
    try:
        resp = await client.get(f"/gui?token={TOKEN}", allow_redirects=False)
        sid = re.search(r"arena_gui_session=([^;]+)", resp.headers["Set-Cookie"]).group(1)
        app[APP_CFG]["token"] = "r" * 43  # the bridge rotated its token
        page = await client.get("/gui", cookies={session_exchange.COOKIE: sid})
        assert TOKEN not in await page.text()
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_a_wrong_token_in_the_url_gets_no_cookie(app):
    client = await _client(app)
    try:
        resp = await client.get("/gui?token=wrong", allow_redirects=False)
        assert resp.status == 200
        assert "Set-Cookie" not in resp.headers
    finally:
        await client.close()


@pytest.mark.parametrize("line", [
    f"GET /gui?token={TOKEN} HTTP/1.1",
    "GET /v1/info?foo=1&token=ZZZ999QQQzzzz HTTP/1.1",
    "Referer: https://x.test/gui?token=ab%20cdefghijkl",
])
def test_the_request_log_masks_the_query_token(line):
    masked = redact_string(line)
    assert "token=" not in masked or "<redacted" in masked
    assert TOKEN not in masked and "ZZZ999QQQzzzz" not in masked and "ab%20cdefghijkl" not in masked
