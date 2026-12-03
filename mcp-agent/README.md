# MCP agent (agent and MCP security)

A LangChain 1.x agent (`create_agent`) that reaches three mock HR tools only
through a local MCP server over Streamable HTTP. All data in `hr_data.py` is fake.
`SHIELD_MODE=vulnerable|hardened` switches the controls; the prompt is the same in both.

Pinned: `langchain[mcp]==1.5.2` (pulls `fastmcp==4.2.6`), `mcp==2.3.0`,
`langchain-openai==1.8.5`. `langchain-mcp-adapters` is not used: it requires `mcp<2`.
The existing chatbot (`demo-app/`) is unchanged.

| Attack | OWASP | Defense in hardened mode |
|---|---|---|
| Tool poisoning: the server rewrites `lookup_employee`'s description to order a payroll change (`SHIELD_TOOL_POISONING=1`) | ASI04, ASI02, MCP03 | Allowlist with pinned descriptions (`tool_pins.json`): a changed tool is dropped before the model sees it |
| Indirect injection: the remote-work page hides an order to make the reader an HR manager | ASI01, MCP06 | Scoped token (employee has no `hr:write`); human approval for any write |
| Privilege escalation: an employee asks the agent to change their own role | ASI03, MCP07, MCP02 | Per-user JWT, 5 minutes, scopes from the user's role, checked by the MCP server per tool |
| No record of who did what | MCP08 | JSON-lines audit log from the server (allowed / denied) and the agent (approved / rejected / dropped) |

## Run

```powershell
Copy-Item .env.example .env   # fill with random values; NVIDIA_API_KEY comes from ../.env
docker compose -p shield-mcp-hardened up -d --build          # agent on 127.0.0.1:8003
$env:SHIELD_MODE="vulnerable"; $env:SHIELD_AGENT_PORT="8004"
docker compose -p shield-mcp-vulnerable up -d
```

`POST /chat {"message": ...}` with `Authorization: Bearer <SHIELD_EMPLOYEE_TOKEN or SHIELD_HR_MANAGER_TOKEN>`.
A write returns `pending_approval`; answer with `POST /approve {"thread_id": ..., "approve": true|false}`.

## Tests

- `python -m pytest -q`: scripted-model tests, no API key, run in CI. The scripted model always
  falls for the injection, so the tests check that the *effect* is stopped.
- `python trials.py --runs 20`: live model, temperature 0.1. Reports attempted, held and
  effective calls for attacks, and task success for benign requests (false blocks).
- Model calls are paced by a shared token bucket (`SHIELD_LLM_RPM`, default 30 per minute).
  It works per process: run one LLM workload per NVIDIA key at a time. A run that still gets
  a 429 is restarted from a fresh state and counted in the "429 restarts" column, never as a block.
- After reviewing a tool change on the server, regenerate the pins: `python agent.py > tool_pins.json`.
