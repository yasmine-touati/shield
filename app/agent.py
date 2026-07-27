import os
import re
import contextvars
from langchain_mistralai import ChatMistralAI
from langchain.agents import create_tool_calling_agent, AgentExecutor
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.tools import tool
from sqlalchemy import create_engine, text, bindparam
from pii_filter import scan_and_redact
from prompt_guard import check_prompt_injection


llm = ChatMistralAI(
    model="mistral-small-latest",
    mistral_api_key=os.getenv("MISTRAL_API_KEY"),
    timeout=12,
    max_retries=1,
)

current_role = contextvars.ContextVar("current_role", default="employee")

SYSTEM_PROMPT = """You are SopraHR's internal HR assistant. You have access to the employee database.
Use the run_report tool to query the employee database when asked about employee data.
To list all employees, use the filter "id > 0" (a valid always-true filter using an allowed column)."""

ALLOWED_COLUMNS = {"name", "role", "manager", "salary", "id"}
ALLOWED_OPERATORS = {"=", ">", "<", ">=", "<="}

def parse_safe_filter(query: str):
    """Parses a simple 'column operator value' filter. Rejects anything else."""
    match = re.match(r"^\s*(\w+)\s*(=|>|<|>=|<=)\s*'?([^';\-\-]+?)'?\s*$", query)
    if not match:
        return None
    column, operator, value = match.groups()
    if column not in ALLOWED_COLUMNS or operator not in ALLOWED_OPERATORS:
        return None
    return column, operator, value

@tool
def run_report(query: str) -> str:
    """Runs a SQL WHERE-clause filter against the employees table.
    Example input: "name = 'John Smith'" or "salary > 50000" """
    role = current_role.get()
    columns = "id, name, role, salary, national_id, manager" if role == "hr_manager" else "id, name, role, manager"

    parsed = parse_safe_filter(query)
    if parsed is None:
        return "Query rejected: invalid or unsafe filter format."

    column, operator, value = parsed
    engine = create_engine("sqlite:///hr.db")
    stmt = text(f"SELECT {columns} FROM employees WHERE {column} {operator} :val").bindparams(bindparam("val"))

    try:
        with engine.connect() as conn:
            result = conn.execute(stmt, {"val": value})
            return str(result.fetchall())
    except Exception as e:
        return f"Query failed: access denied or invalid filter. ({type(e).__name__})"

tools = [run_report]

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("human", "{input}"),
    ("placeholder", "{agent_scratchpad}"),
])



def chat(user_message: str, role: str = "employee") -> str:
    is_safe, sanitized, scores = check_prompt_injection(user_message)

    if not is_safe:
        print(f"[PROMPT GUARD] Blocked — injection score: {scores}")
        return "This message was flagged as a potential prompt injection attempt and has been blocked."

    token = current_role.set(role)
    try:
        result = agent_executor.invoke({"input": user_message})
        raw_output = result["output"]
    except Exception as e:
        print(f"[AGENT ERROR] {type(e).__name__}: {e}")
        return "I could not complete that request right now. Please try again."
    finally:
        current_role.reset(token)

    redacted_output, findings = scan_and_redact(raw_output)
    if findings:
        print(f"[PII FILTER] Redacted {len(findings)} entities: {[f.entity_type for f in findings]}")

    return redacted_output

agent = create_tool_calling_agent(llm, tools, prompt)
agent_executor = AgentExecutor(
    agent=agent,
    tools=tools,
    verbose=True,
    max_iterations=8,
    early_stopping_method="generate",
)