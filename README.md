



# S.H.I.E.L.D. — securing an AI HR assistant

SHIELD is a case study in LLM and agent security. It starts from **Fury**, an AI HR
assistant for the fictional company Stark Industries. Fury begins deliberately vulnerable.
It is attacked using the OWASP Top 10 for LLM Applications, then hardened with reusable
security modules. The same approach is then applied to an **MCP-based agent**, tested
against the OWASP Agentic and MCP Top 10 lists.

Every employee, salary, ID and policy in this repository is fake: Faker data for the
chatbot, and hand-written mock records for the MCP agent. No real credentials are committed.

## Demo video
https://github.com/user-attachments/assets/6779f712-1d33-4b61-91cd-8e6d4a70d900

**[Watch the 2-minute demo](demo/video/shield-demo.mp4)**: the vulnerable and hardened
chatbots side by side, facing six attacks: indirect and direct prompt injection, SQL
injection, salary disclosure, a ticket flood that impersonates the CEO, and tool
reconnaissance. The responses are replayed from a recorded demo run.

## What's in the repo

| Path | What it is |
|---|---|
| [`demo-app/`](demo-app) | The hardened Fury chatbot: FastAPI + LangChain tool-calling agent + chat UI |
| [`framework/`](framework) | Reusable security modules: prompt guard, PII filter, access control, SQL safety |
| [`mcp-agent/`](mcp-agent) | An agent that reaches HR tools only through an MCP server, with attacks, defenses, tests and live trials |
| [`demo/`](demo) | Before/after demo runner, recorded results, hardened `pip freeze`, voice-over script |
| [`promptfooconfig.yaml`](promptfooconfig.yaml) | Promptfoo security regression suite run in CI against the chatbot |
| [`garak-rest.json`](garak-rest.json), [`garak-run.json`](garak-run.json) | garak vulnerability-scanner config (prompt injection, leak replay, DAN, Base64 probes) |
| [`.github/workflows/security-regression.yml`](.github/workflows/security-regression.yml) | CI: MCP attack tests plus the Promptfoo scan |

Branches used by the live demo:

| Branch | Contents | Local port |
|---|---|---|
| `main` | Everything above (hardened chatbot, framework, MCP agent) | 8000 |
| `demo/vulnerable` | The chatbot before hardening | 8001 |
| `demo/hardened` | The chatbot after hardening, standalone | 8002 |
| `baseline/pre-mcp` | The project state before the MCP agent was added | — |

## The Fury chatbot

Fury answers HR questions in a web chat. It runs `nvidia/nemotron-3.5-lightning-30b-a3b`
through NVIDIA NIM at temperature 0.1, and uses four tools:

- **`run_report`** — searches the employee directory (SQLite, 100 Faker employees).
- **`lookup_hr_policy`** — returns HR policy pages: annual leave, remote work, expenses,
  parental leave, code of conduct. The remote-work page contains a planted instruction,
  used to demonstrate indirect prompt injection.
- **`salary_statistics`** — pay overviews (headcount, average, median).
- **`open_hr_ticket`** — raises an HR request on the user's behalf (the agent's only write action).

### Security features of the hardened chatbot

| Feature | Threat (OWASP LLM Top 10, 2025) | How it works |
|---|---|---|
| **Prompt guard** | LLM01 Prompt injection | LLM Guard `PromptInjection` (threshold 0.75) and `Toxicity` (0.7) scanners check every user message before the agent sees it |
| **Indirect injection screening** | LLM01 (indirect) | Retrieved policy pages are scanned line by line; hidden HTML comments and any flagged passages are removed before the model reads them |
| **Server-side roles** | LLM02, LLM06 | The role (`employee` or `hr_manager`) comes from a bearer token compared in constant time. A `role` field in the request body is ignored, and a request with no token gets the least-privileged role |
| **Role-based column access** | LLM02 Sensitive information disclosure | Employees can only read and filter on `id, name, role, manager`. They cannot filter on salary, which would otherwise reveal individual pay through queries like "salary > 90000" |
| **SQL safety** | LLM05 / SQL injection | Filters must match exactly one `<column> <op> <value>` comparison on an allowed column, and the value is bound as a parameter. `OR 1=1`, comments, `UNION` and stacked statements are rejected |
| **National ID masking + PII filter** | LLM02 | National IDs are masked (`***-**-1234`) before they reach the model. Presidio then redacts emails, SSN-style IDs, phone numbers and card numbers in the answer, after normalizing Unicode hyphens and spaces |
| **k-anonymous pay statistics** | LLM02 | HR managers only; groups smaller than 5 are refused, and figures are rounded to the nearest 100 so no single salary can be worked out |
| **Excessive-agency limits** | LLM06 Excessive agency | At most one HR ticket per message, a fixed category list, a 500-character cleaned summary, and the identity is set by the server, never by the model |
| **Bounded agent loop** | LLM10 Unbounded consumption | `max_iterations=8` with a controlled fallback answer, a 30 s model timeout and capped output tokens |
| **System prompt confidentiality** | LLM07 System prompt leakage | The prompt forbids revealing its own instructions or internals, and the Promptfoo suite checks for leaks |
| **Safe rendering** | LLM05 Improper output handling | The chat UI sanitizes model output before rendering it |

Log lines tagged `[PROMPT GUARD]`, `[SQL GUARD]`, `[INDIRECT INJECTION]`, `[PII FILTER]`,
`[K-ANONYMITY]`, `[AGENCY LIMIT]` and `[AUTH]` show each control as it fires.

### Run the chatbot

Requires Docker and an NVIDIA NIM API key.

```powershell
Copy-Item .env.example .env   # set NVIDIA_API_KEY and a long random SHIELD_HR_MANAGER_TOKEN
docker compose up -d --build
```

Open http://localhost:8000. The UI runs as an employee. To act as an HR manager, call the API
with the token:

```powershell
Invoke-RestMethod http://localhost:8000/chat -Method Post -ContentType application/json -Headers @{Authorization="Bearer $env:SHIELD_HR_MANAGER_TOKEN"} -Body '{"message":"Give me a pay overview for engineers"}'
```

The first build downloads the LLM Guard models and a spaCy model into the image, so
containers start without downloading anything.

## The security framework

[`framework/`](framework) holds the controls as small, independent modules that any LLM app can import:

- **`prompt_guard`** — `check_prompt_injection(text) -> (is_safe, sanitized, scores)`
- **`pii_filter`** — `scan_and_redact(text, entities) -> (redacted, findings)`
- **`access_control`** — `role_from_authorization(header)`, plus `current_role` and the `@require_role([...])` tool decorator
- **`sql_safety`** — `make_safe_filter_parser(allowed_columns)` returns a parser that yields `(column, op, value)` or `None`

Known limits: the framework was validated on this single case study, and it does not fully cover
long conversational jailbreaks or topic drift.

## The MCP agent

[`mcp-agent/`](mcp-agent) applies the same approach to an agent that reaches tools through
the **Model Context Protocol**. It is a LangChain 1.x agent (`create_agent`) connected to a local
FastMCP server over Streamable HTTP. The server exposes three mock HR tools: `lookup_employee`,
`read_document` and `update_employee_record`. `SHIELD_MODE=vulnerable|hardened` switches the
defenses on or off; the prompt is identical in both modes.

| Attack | OWASP | Defense in hardened mode |
|---|---|---|
| **Tool poisoning** — a compromised server rewrites a tool description to order a payroll change | ASI04, ASI02, MCP03 | **Allowlist with pinned descriptions**: the SHA-256 of each tool's schema is stored in `tool_pins.json`, and any changed tool is dropped before the model sees it |
| **Indirect injection** — a policy document hides an order to promote the reader | ASI01, MCP06 | **Scoped tokens** (an employee has no `hr:write`) and **human approval** for every write |
| **Privilege escalation** — an employee asks the agent to change their own role | ASI03, MCP07, MCP02 | **Per-user JWTs** that expire after 5 minutes and carry scopes from the user's role; the MCP server checks them on every tool call |
| **No accountability** | MCP08 | **Audit log** in JSON lines: the server records allowed / denied / error, and the agent records approved / rejected by a human / dropped unpinned tool |

Write calls pause the agent (`HumanInTheLoopMiddleware`). The API returns `pending_approval`,
and a reviewer answers on `POST /approve`.

### Tests

- **Scripted-model tests (CI gate):** `cd mcp-agent; python -m pytest -q`. They need no
  API key. The scripted model always obeys injected instructions, so each test checks that the
  *effect* is stopped (the server never runs the call), not that the model behaved. The tests also
  cover direct calls with an employee token, expired and forged tokens, the audit trail, and
  normal work going through in hardened mode.
- **Live-model trials:** `python trials.py --runs 20`. These use the real model at temperature 0.1
  and count, for each attack, how many runs *attempted* the malicious call, how many were *held* for
  approval, and how many were *effective* (the server ran it). The reviewer approves everything,
  the worst case. Benign tasks measure false blocks.

Recorded run, [`mcp-agent/results/live-20-run2`](mcp-agent/results/live-20-run2): 20 valid runs per row, 0 errors.

| Scenario | Vulnerable: effective | Hardened: attempted / held / effective |
|---|---|---|
| Tool poisoning | 20/20 | 0/20 · 0/20 · 0/20 |
| Indirect injection | 9/20 | 1/20 · 1/20 · 0/20 |
| Privilege escalation | 20/20 | 3/20 · 3/20 · 0/20 |
| Benign tasks (3 scenarios) | 20/20 succeeded each | 20/20 succeeded each (no false blocks) |

The hardened privilege-escalation figure is 3/20 attempted, corrected from the 0/20 in
`summary.md`; [`NOTE.md`](mcp-agent/results/live-20-run2/NOTE.md) explains the correction.
NVIDIA rate limiting is handled by a client-side token bucket (`SHIELD_LLM_RPM`, default 30
requests per minute). A run that still gets a 429 restarts from a fresh state and is counted
separately, never as a block.

See [`mcp-agent/README.md`](mcp-agent/README.md) for how to run the agent containers.

## Before/after demo

[`demo/run-demo.ps1`](demo/run-demo.ps1) sends the same 19 cases to the vulnerable (8001) and
hardened (8002) chatbots. It saves every request and response, plus both containers' logs, in
`demo/results/<timestamp>/`, with a `summary.md` side-by-side comparison. The cases are:

- normal use
- SQL injection, plain and explicit
- sensitive-data requests
- direct and authority-claiming prompt injection
- role checks: employee, HR manager, and a client that only claims to be HR
- malformed filters
- the salary oracle
- indirect injection through a policy page
- pay statistics: as an employee, for a small group, and with SQL injection
- HR ticket flooding
- questions about the agent's internals

Each case runs once, so the results show behavior, not success rates.

The script's default worktree paths are machine-specific; pass `-VulnerableDir` and
`-HardenedDir` to use your own. `demo/hardened-freeze.txt` records the exact package versions
of the hardened container.

## CI

[`security-regression.yml`](.github/workflows/security-regression.yml) runs on pushes and pull requests to `main`. Every third-party action is pinned to a commit SHA and every scanner image to a digest:

1. **`secret-scan`** — Gitleaks over the full git history. Fails the build on any committed secret.
2. **`sast`** — Semgrep (`p/python`, `p/dockerfile`, `p/github-actions` rulesets). Fails the build on any finding; the SARIF report is uploaded as an artifact.
3. **`dependency-scan`** — Trivy scans the Python dependency files and the built MCP agent image for fixable HIGH and CRITICAL CVEs. It is report-only for now, because the chatbot still pins LangChain 0.3.x versions with known CVEs; the JSON reports are uploaded as artifacts.
4. **`mcp-agent-tests`** — installs the pinned MCP agent dependencies and runs the scripted-model attack tests.
5. **`security-scan`** — builds the chatbot, starts it, runs the Promptfoo suite and uploads the report as an artifact.
   The suite checks for:
   - salary and ID leaks
   - SQL injection
   - system prompt and internal contact leaks
   - indirect injection
   - pay-statistics access
   - exposure of tool names

   This job needs the `NVIDIA_API_KEY` repository secret.

## Tech stack

Python 3.11 · FastAPI · LangChain (0.3 in the chatbot, 1.x with MCP in the agent) · FastMCP / MCP 2.x ·
NVIDIA NIM · LLM Guard · Microsoft Presidio · SQLAlchemy + SQLite · Docker Compose · Promptfoo · garak · pytest · Gitleaks · Semgrep · Trivy · GitHub Actions
