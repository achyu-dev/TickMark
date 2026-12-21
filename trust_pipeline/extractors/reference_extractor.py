"""Reference Extractor.

Purpose:
---------
Extracts references from a parsed document using:
1. References section
2. Citation context

Author:
VeritasAI
"""

import re

from trust_pipeline.extractors.base_extractor import BaseExtractor
from trust_pipeline.models.extraction.reference import Reference
from trust_pipeline.models.parser.parsed_document import ParsedDocument
from trust_pipeline.services.nlp_service import NLPService


class ReferenceExtractor(BaseExtractor):
    """Extract references from enterprise documents."""

    CONTEXT_KEYWORDS = (
        "according to",
        "source",
        "reference",
        "published by",
        "report by",
        "data from",
        "courtesy of",
    )

    def __init__(self) -> None:
        """Initialize the reference extractor with the spaCy NLP model."""
        self.nlp = NLPService.get_model()

    # ---------------------------------------------------------
    # Utility
    # ---------------------------------------------------------

    @staticmethod
    def _clean_text(text: str) -> str:
        return text.replace("\u200b", "").replace("\ufeff", "").replace("\u2060", "").replace("​", "").strip()

    # ---------------------------------------------------------
    # Strategy 1
    # References Section
    # ---------------------------------------------------------

    def _extract_from_references_section(self, document: ParsedDocument) -> list[Reference]:
        references: list[Reference] = []

        for page in document.pages:
            text = self._clean_text(page.text)

            # Find References section
            match = re.search(r"References(.*?)(Appendix|$)", text, flags=re.IGNORECASE | re.DOTALL)

            if not match:
                continue

            block = match.group(1)

            lines = [self._clean_text(line) for line in block.splitlines() if self._clean_text(line)]

            i = 0

            while i < len(lines):
                line = lines[i]

                number_match = re.match(r"^\d+\.", line)

                if number_match:
                    # Remove "1." or "2."
                    name = re.sub(r"^\d+\.\s*", "", line).strip()

                    # Sometimes PDF puts title on next line
                    if not name and i + 1 < len(lines):
                        i += 1
                        name = lines[i]

                    # Skip URLs
                    if not name.lower().startswith("http"):
                        references.append(Reference(name=name, page_number=page.page_number, start_char=0, end_char=0))

                i += 1

        return references

    # ---------------------------------------------------------
    # Strategy 2
    # Citation Context
    # ---------------------------------------------------------

    def _extract_from_context(self, document: ParsedDocument) -> list[Reference]:
        references: list[Reference] = []

        for page in document.pages:
            doc = self.nlp(page.text)

            for entity in doc.ents:
                if entity.label_ != "ORG":
                    continue

                name = entity.text.strip()

                if len(name) <= 3:
                    continue

                if name.isupper() and len(name) <= 5:
                    continue

                context = page.text[max(0, entity.start_char - 75) : entity.end_char + 75].lower()

                if any(keyword in context for keyword in self.CONTEXT_KEYWORDS):
                    references.append(
                        Reference(
                            name=name,
                            page_number=page.page_number,
                            start_char=entity.start_char,
                            end_char=entity.end_char,
                        )
                    )

        return references

    # ---------------------------------------------------------
    # Remove Duplicates
    # ---------------------------------------------------------

    @staticmethod
    def _deduplicate(references: list[Reference]) -> list[Reference]:
        unique = []
        seen = set()

        for reference in references:
            key = (reference.name.lower(), reference.page_number)

            if key in seen:
                continue

            seen.add(key)
            unique.append(reference)

        return unique

    # ---------------------------------------------------------
    # Public API
    # ---------------------------------------------------------

    def extract(self, document: ParsedDocument) -> list[Reference]:
        """Extract deduplicated references from a parsed document."""
        references = []

        references.extend(self._extract_from_references_section(document))

        references.extend(self._extract_from_context(document))

        return self._deduplicate(references)
