"""Section Extractor.

Purpose:
---------
Extracts document section headings from a parsed document.

Author:
VeritasAI
"""

from trust_pipeline.extractors.base_extractor import BaseExtractor
from trust_pipeline.models.extraction.section import Section
from trust_pipeline.models.parser.parsed_document import ParsedDocument


class SectionExtractor(BaseExtractor):
    """Extracts sections from a parsed document."""

    def extract(self, document: ParsedDocument) -> list[Section]:
        """Extract sections from a parsed document."""
        sections: list[Section] = []

        # Extraction logic will be added next.

        return sections
