"""URL Extractor.

Purpose:
---------
Extracts URLs from a parsed document.

Author:
VeritasAI
"""

import re

from trust_pipeline.extractors.base_extractor import BaseExtractor
from trust_pipeline.models.extraction.url import URL
from trust_pipeline.models.parser.parsed_document import ParsedDocument


class URLExtractor(BaseExtractor):
    """Extracts URLs from a parsed document."""

    URL_PATTERN = re.compile(r"https?://[^\s<>()]+")

    def extract(self, document: ParsedDocument) -> list[URL]:
        """Extract unique URLs from all pages of the parsed document."""
        urls: list[URL] = []

        for page in document.pages:
            for match in self.URL_PATTERN.finditer(page.text):
                url = URL(
                    url=match.group(),
                    page_number=page.page_number,
                    start_char=match.start(),
                    end_char=match.end(),
                    scheme=match.group().split(":")[0],
                )

                urls.append(url)

        return urls
