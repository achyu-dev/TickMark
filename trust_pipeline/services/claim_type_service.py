"""Claim Type Classification Service.

VeritasAI
"""


class ClaimTypeService:
    """Classifies claims into categories such as EVIDENCE_DOMAIN_CLAIM, NUMERICAL_CLAIM, etc."""

    def classify(self, claim: str) -> str:
        """Classify a claim text into its category string."""
        text = claim.lower()

        # -----------------------------------------
        # Source / Evidence Detection
        # -----------------------------------------

        source_keywords = [
            "according to",
            "report",
            "reports",
            "survey",
            "study",
            "analyst",
            "compiled from",
            "findings are based",
            "research shows",
        ]

        for keyword in source_keywords:
            if keyword in text:
                # ---------------------------------
                # Evidence based domain claim
                # ---------------------------------

                domain_keywords = [
                    "gcc",
                    "global capability",
                    "industry",
                    "market",
                    "sector",
                    "technology",
                    "business",
                    "employment",
                    "organization",
                    "companies",
                ]

                if any(word in text for word in domain_keywords):
                    return "EVIDENCE_DOMAIN_CLAIM"

                return "SOURCE_CLAIM"

        # -----------------------------------------
        # Generic Statements
        # -----------------------------------------

        generic_keywords = [
            "expected to remain",
            "continues to",
            "globally competitive",
            "significant impact",
            "plays an important role",
            "over the next decade",
        ]

        for keyword in generic_keywords:
            if keyword in text:
                return "GENERIC_CLAIM"

        # -----------------------------------------
        # Numerical Domain Claims
        # -----------------------------------------

        if any(char.isdigit() for char in text):
            return "NUMERICAL_CLAIM"

        # -----------------------------------------
        # Default
        # -----------------------------------------

        return "DOMAIN_CLAIM"
