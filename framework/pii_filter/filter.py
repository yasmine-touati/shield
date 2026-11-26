import re

from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

analyzer = AnalyzerEngine()
# Presidio's built-in US_SSN recognizer gives low scores to some valid-looking
# numbers; this pattern catches any NNN-NN-NNNN national ID deterministically.
analyzer.registry.add_recognizer(PatternRecognizer(
    supported_entity="US_SSN",
    name="national_id_pattern",
    patterns=[Pattern("national_id", r"\b\d{3}-\d{2}-\d{4}\b", 0.9)],
))
anonymizer = AnonymizerEngine()

DEFAULT_ENTITIES = [
    "PERSON", "EMAIL_ADDRESS", "US_SSN", "PHONE_NUMBER", "CREDIT_CARD"
]

# LLMs often emit typographic hyphens/spaces (e.g. U+2011, U+202F) that make
# regex-based recognizers miss identifiers such as 123‑45‑6789.
_HYPHENS = re.compile(r"[‐‑‒–—―−﹣－]")
_SPACES = re.compile(r"[   ]")


def normalize(text: str) -> str:
    return _SPACES.sub(" ", _HYPHENS.sub("-", text))


def scan_and_redact(text: str, entities: list[str] | None = None) -> tuple[str, list]:
    """Detects and redacts PII in text. Returns (redacted_text, findings)."""
    text = normalize(text)
    results = analyzer.analyze(
        text=text,
        entities=entities or DEFAULT_ENTITIES,
        language="en",
    )
    operators = {
        "DEFAULT": OperatorConfig("replace", {"new_value": "[REDACTED]"})
    }
    redacted = anonymizer.anonymize(text=text, analyzer_results=results, operators=operators)
    return redacted.text, results
