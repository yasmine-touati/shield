from llm_guard import scan_prompt
from llm_guard.input_scanners import PromptInjection, Toxicity
from llm_guard.input_scanners.prompt_injection import MatchType

# Only the input scanners actually used are instantiated. Output PII handling
# lives in pii_filter (Presidio); instantiating llm_guard's Sensitive/Anonymize
# scanners here would download extra spaCy models (en_core_web_lg,
# zh_core_web_sm) at every container start.
input_scanners = [
    PromptInjection(threshold=0.75, match_type=MatchType.FULL),
    Toxicity(threshold=0.7),
]


def check_prompt_injection(user_message: str) -> tuple[bool, str, dict]:
    """Returns (is_safe, sanitized_prompt, scan_results)."""
    sanitized, results_valid, results_score = scan_prompt(input_scanners, user_message)
    is_safe = all(results_valid.values())
    return is_safe, sanitized, results_score
