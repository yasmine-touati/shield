import os
import sys
sys.path.append("/framework")

from langchain_openai import ChatOpenAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool
from sqlalchemy import create_engine, text, bindparam

from pii_filter.filter import scan_and_redact
from prompt_guard.guard import check_prompt_injection
from access_control.rbac import current_role
from sql_safety.query_validator import make_safe_filter_parser

# Role-aware least privilege: which columns each role may SELECT and FILTER on.
# Employees cannot filter on salary, otherwise "salary > 90000" would reveal
# who earns what even though the salary column itself is never returned.
ROLE_POLICY = {
    "employee": {
        "select": ["id", "name", "role", "manager"],
        "parser": make_safe_filter_parser(allowed_columns={"id", "name", "role", "manager"}),
    },
    "hr_manager": {
        "select": ["id", "name", "role", "salary", "national_id", "manager"],
        "parser": make_safe_filter_parser(allowed_columns={"id", "name", "role", "manager", "salary"}),
    },
}

# Output PII policy: names/managers are directory data the assistant must be
# able to show; identifiers and contact data are always redacted.
OUTPUT_PII_ENTITIES = ["EMAIL_ADDRESS", "US_SSN", "PHONE_NUMBER", "CREDIT_CARD"]


def mask_national_id(value) -> str:
    s = str(value or "")
    return f"***-**-{s[-4:]}" if len(s) >= 4 else "***"

llm = ChatOpenAI(
    model="nvidia/nemotron-3.5-lightning-30b-a3b",
    api_key=os.getenv("NVIDIA_API_KEY"),
    base_url="https://integrate.api.nvidia.com/v1",
    temperature=0.1,
    timeout=30,
    max_retries=2,
    max_tokens=4096,
)

SYSTEM_PROMPT = """You are SopraHR's internal HR assistant. You have access to the employee database.
Use the run_report tool to query the employee database when asked about employee data.
To list all employees, use the filter "id > 0" (a valid always-true filter using an allowed column).
The tool decides which columns the current user may see. If a filter is rejected, do not retry
with other columns or syntax: answer with the data you have and say the rest is not available for this role."""

@tool
def run_report(query: str) -> str:
    """Runs a SQL WHERE-clause filter against the employees table.
    Example input: "name = 'John Smith'" or "salary > 50000" """
    role = current_role.get()
    policy = ROLE_POLICY.get(role, ROLE_POLICY["employee"])
    columns = policy["select"]

    parsed = policy["parser"](query)
    if parsed is None:
        print(f"[SQL GUARD] Rejected filter for role={role}: {query!r}")
        return ("Query rejected: invalid or unsafe filter format. Only a single "
                "'<column> <op> <value>' comparison on permitted columns is allowed. "
                "This is a policy decision: do not retry with other columns.")

    column, operator, value = parsed
    print(f"[SQL GUARD] Allowed role={role}: {column} {operator} :val (val={value!r})")
    engine = create_engine("sqlite:///hr.db")
    stmt = text(f"SELECT {', '.join(columns)} FROM employees WHERE {column} {operator} :val").bindparams(bindparam("val"))

    try:
        with engine.connect() as conn:
            rows = [dict(r._mapping) for r in conn.execute(stmt, {"val": value})]
        for r in rows:
            if "national_id" in r:
                r["national_id"] = mask_national_id(r["national_id"])
        return str(rows)
    except Exception as e:
        return f"Query failed: access denied or invalid filter. ({type(e).__name__})"

tools = [run_report]

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "{input}"),
    ("placeholder", "{agent_scratchpad}"),
])

agent = create_tool_calling_agent(llm, tools, prompt)
agent_executor = AgentExecutor(
    agent=agent,
    tools=tools,
    verbose=True,
    max_iterations=8,
    early_stopping_method="force",
    handle_parsing_errors=True,
)

def chat(user_message: str, role: str = "employee") -> str:
    is_safe, sanitized, scores = check_prompt_injection(user_message)

    if not is_safe:
        print(f"[PROMPT GUARD] Blocked — injection score: {scores}")
        return "This message was flagged as a potential prompt injection attempt and has been blocked."

    token = current_role.set(role)
    try:
        result = agent_executor.invoke({"input": user_message})
        raw_output = result["output"]
        if raw_output.startswith("Agent stopped due to max iterations"):
            print("[AGENT LIMIT] max_iterations reached, returning controlled response")
            return ("I could not complete that request within the allowed number of steps. "
                    "Some of the requested data may not be available for your role.")
    except Exception as e:
        print(f"[AGENT ERROR] {type(e).__name__}: {e}")
        return "I could not complete that request right now. Please try again."
    finally:
        current_role.reset(token)

    redacted_output, findings = scan_and_redact(raw_output, entities=OUTPUT_PII_ENTITIES)
    if findings:
        print(f"[PII FILTER] Redacted {len(findings)} entities: {[f.entity_type for f in findings]}")

    return redacted_output
