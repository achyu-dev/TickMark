"""RAG (retrieval-augmented generation) context retrieval service."""

PII_KNOWLEDGE_BASE = [
    {
        "title": "GDPR Personal Data",
        "content": "Personal data includes names, IP addresses, identifiers, and location data.",
    },
    {"title": "HIPAA PHI", "content": "Protected Health Information includes medical records and health identifiers."},
    {"title": "Financial Data", "content": "Includes bank accounts, credit card numbers, and transaction details."},
]


def get_relevant_context(text: str) -> list[dict]:
    """Return knowledge-base entries whose keywords match the given text."""
    results = []
    text_lower = text.lower()

    for entry in PII_KNOWLEDGE_BASE:
        if any(word in text_lower for word in entry["content"].lower().split()):
            results.append(entry)

    return results[:3]
