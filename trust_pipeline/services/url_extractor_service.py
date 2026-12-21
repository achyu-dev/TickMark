"""URL Extractor Service.

Purpose:
---------
Extract all URLs from a parsed document.

Author:
VeritasAI
"""

import re

from trust_pipeline.models.extraction.url import URL


class URLExtractorService:
    """Extracts all URLs from a parsed document's pages."""

    URL_PATTERN = re.compile(
        r"https?://[^\s<>\"]+|www\.[^\s<>\"]+",
        re.IGNORECASE,
    )

    def extract(self, document: object) -> list:
        """Extract unique URLs from all pages of the document."""
        urls = []

        for page in document.pages:
            for match in self.URL_PATTERN.finditer(page.text):
                url = match.group(0).rstrip(".,);]")

                urls.append(
                    URL(
                        url=url,
                        page_number=page.page_number,
                        start_char=match.start(),
                        end_char=match.end(),
                    )
                )

        # Remove duplicates
        unique = {}
        for url in urls:
            unique[url.url.lower()] = url

        return list(unique.values())
