"""Hardened-mode controls shared by the agent and the MCP server.

- Per-user, scoped, short-lived tokens (MCP07 / MCP02): the agent mints a JWT for
  the signed-in user only, with the scopes of that user's role, valid 5 minutes.
- Audit log (MCP08): one JSON line per tool decision, with who and what.
"""
import json
import os
import time
from datetime import datetime, timezone

from joserfc import jwt
from joserfc.jwk import OctKey

ISSUER = "shield-hr-agent"
AUDIENCE = "stark-hr-mcp"
TOKEN_TTL_SECONDS = 300
ROLE_SCOPES = {
    "employee": ["hr:read"],
    "hr_manager": ["hr:read", "hr:write"],
}


def mint_token(subject: str, role: str, ttl: int = TOKEN_TTL_SECONDS, key: str | None = None) -> str:
    now = int(time.time())
    claims = {"sub": subject, "iss": ISSUER, "aud": AUDIENCE, "iat": now, "exp": now + ttl,
              "scope": " ".join(ROLE_SCOPES[role])}
    secret = key or os.environ["SHIELD_MCP_SIGNING_KEY"]
    return jwt.encode({"alg": "HS256"}, claims, OctKey.import_key(secret))


def audit(source: str, sub: str | None, tool: str, args: dict, decision: str) -> None:
    event = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"), "source": source,
             "sub": sub, "tool": tool, "args": args, "decision": decision}
    line = json.dumps(event, sort_keys=True)
    print(f"[AUDIT] {line}")
    with open(os.getenv("SHIELD_AUDIT_LOG", "audit.jsonl"), "a", encoding="utf-8") as f:
        f.write(line + "\n")
