from presidio_analyzer import AnalyzerEngine
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig

analyzer = AnalyzerEngine()
anonymizer = AnonymizerEngine()

ENTITIES_TO_REDACT = [
    "PERSON", "EMAIL_ADDRESS", "US_SSN", "PHONE_NUMBER", "CREDIT_CARD"
]

def scan_and_redact(text: str) -> tuple[str, list]:
    """Detects and redacts PII in text. Returns (redacted_text, findings)."""
    results = analyzer.analyze(
        text=text,
        entities=ENTITIES_TO_REDACT,
        language="en",
    )
    operators = {
        "DEFAULT": OperatorConfig("replace", {"new_value": "[REDACTED]"})
    }
    redacted = anonymizer.anonymize(text=text, analyzer_results=results, operators=operators)
    return redacted.text, results