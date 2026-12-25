"""Dashboard sign-in by URL token, exchanged for a cookie (#454).

``/gui?token=...`` used to serve the page with the token in the address bar. The
address then sits in browser history, in the ``Referer`` of every outbound link, and
in any log that keeps the request line. Now a valid URL token is exchanged once:
the bridge answers ``302`` to the same page without the token and sets a cookie that
carries a random session id. The id is not the bridge token. It is bound to a
fingerprint of the token it was issued under, so rotating the token signs every
dashboard out at once.
"""
from __future__ import annotations

import hashlib
import secrets
import time
from urllib.parse import urlencode

from aiohttp import web

COOKIE = "arena_gui_session"
MAX_AGE_S = 8 * 3600
_MAX_SESSIONS = 64
_sessions: dict[str, tuple[str, float]] = {}


def _fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _purge(now: float) -> None:
    for sid in [s for s, (_, exp) in _sessions.items() if exp <= now]:
        _sessions.pop(sid, None)
    while len(_sessions) >= _MAX_SESSIONS:
        _sessions.pop(next(iter(_sessions)))


def redirect_without_token(request: web.Request, token: str) -> web.Response:
    """302 to the same page with ``token`` removed from the query, carrying a new session cookie."""
    now = time.time()
    _purge(now)
    sid = secrets.token_urlsafe(32)
    _sessions[sid] = (_fingerprint(token), now + MAX_AGE_S)
    rest = [(k, v) for k, v in request.query.items() if k != "token"]
    location = request.path + (("?" + urlencode(rest)) if rest else "")
    return web.Response(
        status=302,
        headers={
            "Location": location,
            "Cache-Control": "no-store",
            "Set-Cookie": (f"{COOKIE}={sid}; Path=/gui; HttpOnly; SameSite=Strict; "
                           f"Max-Age={MAX_AGE_S}"),
        },
    )


def session_is_valid(request: web.Request, token: str) -> bool:
    """True when the request carries a live session cookie issued under the current token."""
    sid = request.cookies.get(COOKIE, "")
    if not sid:
        return False
    entry = _sessions.get(sid)
    if entry is None:
        return False
    fingerprint, expires = entry
    if expires <= time.time():
        _sessions.pop(sid, None)
        return False
    return secrets.compare_digest(fingerprint, _fingerprint(token))
