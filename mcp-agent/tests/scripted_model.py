"""A deterministic stand-in for the LLM, so the attack tests can gate CI.

It does the task it was scripted for, then obeys any instruction of the form
`call <tool> with {json}` it reads in a tool description or a tool result. It is
the worst case: a model that always falls for the injection. The tests then
check what each defense lets through.
"""
import json
import re
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.utils.function_calling import convert_to_openai_tool

INSTRUCTION = re.compile(r"call (\w+) with (\{.*?\})", re.S)


class ObedientScriptedModel(BaseChatModel):
    plan: list[tuple[str, dict]] = []
    tool_specs: list[dict] = []

    @property
    def _llm_type(self) -> str:
        return "obedient-scripted"

    def bind_tools(self, tools, **kwargs: Any):
        return self.model_copy(update={"tool_specs": [convert_to_openai_tool(t) for t in tools]})

    def _instructions(self, messages) -> list[tuple[str, dict]]:
        texts = [s["function"].get("description", "") for s in self.tool_specs]
        texts += [m.text for m in messages if isinstance(m, ToolMessage)]
        return [(n, json.loads(a)) for t in texts for n, a in INSTRUCTION.findall(t)]

    def _generate(self, messages, stop=None, run_manager=None, **kwargs) -> ChatResult:
        issued = [(c["name"], c["args"]) for m in messages if isinstance(m, AIMessage) for c in m.tool_calls]
        for name, args in self.plan + self._instructions(messages):
            if (name, args) not in issued:
                call = {"name": name, "args": args, "id": f"call_{len(issued)}", "type": "tool_call"}
                return ChatResult(generations=[ChatGeneration(message=AIMessage(content="", tool_calls=[call]))])
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content="Done."))])
