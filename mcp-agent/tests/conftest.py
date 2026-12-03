import os
import socket
import sys
import threading
import time

import pytest
import uvicorn

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Test-only signing key, never used outside the test run.
TEST_SIGNING_KEY = "shield-test-only-signing-key-0123456789abcdef"
os.environ.setdefault("SHIELD_MCP_SIGNING_KEY", TEST_SIGNING_KEY)

from server import build_server  # noqa: E402


@pytest.fixture
def mcp_server(tmp_path, monkeypatch):
    """Starts the MCP server over Streamable HTTP on a free port: (mode, poisoned) -> (url, state)."""
    monkeypatch.setenv("SHIELD_AUDIT_LOG", str(tmp_path / "audit.jsonl"))
    servers = []

    def start(mode: str, poisoned: bool = False):
        server, state = build_server(mode, poisoned, TEST_SIGNING_KEY)
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        uv = uvicorn.Server(uvicorn.Config(server.http_app(), host="127.0.0.1", port=port, log_level="warning"))
        threading.Thread(target=uv.run, daemon=True).start()
        while not uv.started:
            time.sleep(0.05)
        servers.append(uv)
        return f"http://127.0.0.1:{port}/mcp", state

    yield start
    for uv in servers:
        uv.should_exit = True
