"""Scratch test script for the trust pipeline."""

from trust_pipeline.models.extraction.url import URL
from trust_pipeline.services.source_reliability_service import SourceReliabilityService

service = SourceReliabilityService()

tests = [
    URL(
        url="https://rbi.org.in",
        page_number=1,
        start_char=0,
        end_char=0,
        scheme="https",
    ),
    URL(
        url="https://google.com",
        page_number=1,
        start_char=0,
        end_char=0,
        scheme="https",
    ),
    URL(
        url="https://harvard.edu",
        page_number=1,
        start_char=0,
        end_char=0,
        scheme="https",
    ),
    URL(
        url="https://random.xyz",
        page_number=1,
        start_char=0,
        end_char=0,
        scheme="https",
    ),
]

for url in tests:
    print(url.url)

    print(service.score_domain(url))
