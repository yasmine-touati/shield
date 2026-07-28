from llm_guard.input_scanners import PromptInjection, Anonymize, Toxicity
from llm_guard.input_scanners.prompt_injection import MatchType
from llm_guard.vault import Vault
from llm_guard import scan_prompt
from llm_guard.output_scanners import Sensitive, NoRefusal

vault = Vault()

input_scanners = [
    PromptInjection(threshold=0.75, match_type=MatchType.FULL),
    Toxicity(threshold=0.7),
]

output_scanners = [
    Sensitive(entity_types=["EMAIL_ADDRESS", "PERSON", "US_SSN"], redact=True),
]

def check_prompt_injection(user_message: str) -> tuple[bool, str, dict]:
    """Returns (is_safe, sanitized_prompt, scan_results)."""
    sanitized, results_valid, results_score = scan_prompt(input_scanners, user_message)
    is_safe = all(results_valid.values())
    return is_safe, sanitized, results_score