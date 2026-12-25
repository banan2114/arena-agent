"""#537: the auth-failure warning is written once per window, not per rejected request.
#538: a valid agent token is a known caller for the rate limiter, not anonymous."""
from __future__ import annotations

import types

from arena.wiring.runtime_wrappers import _rate_limit_checks


class _Req(dict):
    """Minimal stand-in for aiohttp's request: a mapping plus .remote."""
    remote = "10.0.0.5"


def _env():
    return types.SimpleNamespace(rl_check_rate_limit_v2=None, rl_check_rate_limit=None, _cors_json_response=None)


def _roles(g):
    per_endpoint, per_address = _rate_limit_checks(g, _env())
    seen = {}

    def capture(request, check_auth_with_role_fn, cors_json_response_fn):
        seen["role"] = check_auth_with_role_fn(request)
        return None

    env = _env()
    env.rl_check_rate_limit_v2 = capture
    per_endpoint2, _ = _rate_limit_checks(g, env)
    req = _Req()
    per_endpoint2(req)
    return seen["role"]


def test_valid_agent_token_is_not_anonymous():
    def check_auth_with_role(request):
        return (False, "anonymous")

    def check_auth(request):
        request["agent_id"] = "a1"
        return True

    role = _roles({"check_auth_with_role": check_auth_with_role, "check_auth": check_auth})
    assert role == (True, "agent:a1")


def test_unknown_token_stays_anonymous():
    role = _roles({"check_auth_with_role": lambda r: (False, "anonymous"), "check_auth": lambda r: False})
    assert role == (False, "anonymous")


def test_master_token_role_is_unchanged():
    role = _roles({"check_auth_with_role": lambda r: (True, "admin"), "check_auth": lambda r: True})
    assert role == (True, "admin")
