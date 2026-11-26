"""Minimal server-side role resolution from bearer tokens.

The role is derived from a secret the server knows, never from the request
body. Tokens come from environment variables:

    SHIELD_HR_MANAGER_TOKEN=<random secret>   -> role "hr_manager"
    SHIELD_EMPLOYEE_TOKEN=<random secret>     -> role "employee" (optional)

Requests without a valid token are treated as the least-privileged role
("employee"), so the public UI keeps working but cannot escalate.

This is a static shared-secret scheme suitable for a demo; production should
use real identities (OIDC/SSO, signed JWTs) with per-user roles.
"""
import hmac
import os

DEFAULT_ROLE = "employee"

_TOKEN_ENV = {
    "hr_manager": "SHIELD_HR_MANAGER_TOKEN",
    "employee": "SHIELD_EMPLOYEE_TOKEN",
}


def _configured_tokens() -> list[tuple[str, str]]:
    tokens = []
    for role, env in _TOKEN_ENV.items():
        value = os.getenv(env, "").strip()
        if value:
            tokens.append((value, role))
    return tokens


def role_from_authorization(authorization: str | None) -> tuple[str, bool]:
    """Returns (role, authenticated) for an `Authorization: Bearer <token>` header."""
    if not authorization or not authorization.lower().startswith("bearer "):
        return DEFAULT_ROLE, False
    presented = authorization[7:].strip().encode()
    for token, role in _configured_tokens():
        if hmac.compare_digest(presented, token.encode()):
            return role, True
    return DEFAULT_ROLE, False
