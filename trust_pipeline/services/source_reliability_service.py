"""Source Reliability Service.

Author:
VeritasAI
"""

import re
from datetime import datetime
from difflib import SequenceMatcher
from functools import lru_cache
from urllib.parse import urlparse

import whois

from trust_pipeline.core.source_constants import KNOWN_ORGANIZATIONS
from trust_pipeline.evaluators.evaluation_result import (
    EvaluationResult,
)


class SourceReliabilityService:
    """Scores the reliability of references and URLs using domain, HTTPS, age, and org signals."""

    ENABLE_WHOIS = False

    GOV_KEYWORDS = (
        "government",
        "ministry",
        "department",
        "authority",
        "commission",
        "reserve bank",
    )

    UNIVERSITY_KEYWORDS = (
        "university",
        "college",
        "iit",
        "iisc",
        "academy",
    )

    RESEARCH_KEYWORDS = (
        "research",
        "research council",
        "research institute",
        "institute",
        "laboratory",
        "lab",
        "centre",
        "center",
    )

    COMPANY_KEYWORDS = (
        "private",
        "limited",
        "ltd",
        "llp",
        "inc",
        "corp",
        "corporation",
        "company",
        "technologies",
        "solutions",
        "systems",
        "consulting",
        "services",
    )

    TLD_SCORES = {
        ".gov": 1.00,
        ".gov.in": 1.00,
        ".edu": 0.95,
        ".edu.in": 0.95,
        ".ac.in": 0.95,
        ".mil": 1.00,
        ".int": 1.00,
        ".org.in": 0.90,
        ".org": 0.85,
        ".com": 0.70,
        ".net": 0.65,
        ".io": 0.60,
        ".ai": 0.60,
        ".xyz": 0.30,
    }

    _whois_cache = {}

    def __init__(self) -> None:
        """Initialize the source reliability service."""
        pass

    @staticmethod
    @lru_cache(maxsize=2048)
    def clean_name(text: str) -> str:
        """Lowercase and strip non-alphanumeric characters from an organization name."""
        text = text.lower()

        text = re.sub(
            r"[^a-z0-9 ]",
            " ",
            text,
        )

        text = re.sub(
            r"\s+",
            " ",
            text,
        )

        return text.strip()

    @classmethod
    @lru_cache(maxsize=2048)
    def score_domain(cls, url: str) -> float:
        """Score URL reliability based on TLD trust tiers."""
        host = urlparse(str(url)).netloc.lower()

        if host.startswith("www."):
            host = host[4:]

        for suffix, score in sorted(
            cls.TLD_SCORES.items(),
            key=lambda x: len(x[0]),
            reverse=True,
        ):
            if host.endswith(suffix):
                return score

        return 0.50

    @staticmethod
    @lru_cache(maxsize=4096)
    def score_https(url: str) -> float:
        """Return 1.0 if URL uses HTTPS, else 0.0."""
        return 1.0 if str(url).startswith("https://") else 0.0

    @classmethod
    def score_domain_age(cls, url: str) -> float:
        """Score domain age using WHOIS; returns 0.80 when WHOIS is disabled."""
        if not cls.ENABLE_WHOIS:
            return 0.80

        domain = urlparse(str(url)).netloc.lower()

        if domain in cls._whois_cache:
            return cls._whois_cache[domain]

        try:
            info = whois.whois(domain)

            creation = info.creation_date

            if isinstance(creation, list):
                creation = creation[0]

            if creation is None:
                score = 0.50

            else:
                years = (datetime.now() - creation).days / 365

                if years >= 10:
                    score = 1.0

                elif years >= 5:
                    score = 0.8

                elif years >= 2:
                    score = 0.6

                else:
                    score = 0.4

        except Exception:
            score = 0.50

        cls._whois_cache[domain] = score

        return score

    @classmethod
    @lru_cache(maxsize=4096)
    def _organization_score(cls, cleaned_name: str) -> dict:  # noqa: C901
        """Score organization credibility by name matching against known organizations."""
        if cleaned_name in KNOWN_ORGANIZATIONS:
            return {
                "score": KNOWN_ORGANIZATIONS[cleaned_name],
                "reason": "known organization",
                "type": "organization",
            }

        for org, score in KNOWN_ORGANIZATIONS.items():
            if re.search(rf"\b{re.escape(org)}\b", cleaned_name):
                return {
                    "score": score,
                    "reason": "contains trusted organization",
                    "type": "organization",
                }

        best_score = 0

        best_org = None

        for org in KNOWN_ORGANIZATIONS:
            similarity = SequenceMatcher(
                None,
                cleaned_name,
                org,
            ).ratio()

            if similarity > best_score:
                best_score = similarity

                best_org = org

        if best_org and len(cleaned_name) >= 8 and best_score >= 0.93:
            return {
                "score": KNOWN_ORGANIZATIONS[best_org],
                "reason": f"similar to {best_org}",
                "type": "organization",
            }

        if any(keyword in cleaned_name for keyword in cls.GOV_KEYWORDS):
            return {
                "score": 1.0,
                "reason": "government organization",
                "type": "organization",
            }

        if any(keyword in cleaned_name for keyword in cls.UNIVERSITY_KEYWORDS):
            return {
                "score": 0.95,
                "reason": "university",
                "type": "organization",
            }

        if any(keyword in cleaned_name for keyword in cls.RESEARCH_KEYWORDS):
            return {
                "score": 0.85,
                "reason": "research institute",
                "type": "organization",
            }

        if any(keyword in cleaned_name for keyword in cls.COMPANY_KEYWORDS):
            return {
                "score": 0.70,
                "reason": "company",
                "type": "organization",
            }

        return {
            "score": 0.40,
            "reason": "unknown organization",
            "type": "organization",
        }

    def score_organization(
        self,
        reference: object,
    ) -> dict:
        """Score an organization reference by its name."""
        cleaned = self.clean_name(reference.name)

        return self._organization_score(cleaned)

    def score_url(
        self,
        url: object,
        existence_result: dict | None = None,
    ) -> dict:
        """Score a URL's reliability from domain, HTTPS, and age signals."""
        url = str(url)

        if existence_result is not None and not existence_result.get("exists", False):
            return {
                "score": 0.0,
                "exists": False,
                "reason": "source_not_found",
            }

        domain_score = self.score_domain(url)

        https_score = self.score_https(url)

        age_score = self.score_domain_age(url)

        final_score = domain_score * 0.50 + https_score * 0.20 + age_score * 0.30

        return {
            "score": round(final_score, 3),
            "domain_score": round(domain_score, 3),
            "https_score": round(https_score, 3),
            "age_score": round(age_score, 3),
            "exists": True,
            "reason": "reliability_computed",
        }

    def score_references(
        self,
        references: list,
    ) -> list:
        """Score a list of reference objects."""
        results = []

        for reference in references:
            result = self.score_organization(reference)

            result["reference"] = reference.name

            results.append(result)

        return results

    def score_urls(
        self,
        urls: list,
        existence_results: list | None = None,
    ) -> list:
        """Score a list of URL objects."""
        results = []

        if existence_results is None:
            existence_results = [None for _ in urls]

        for url, existence in zip(
            urls,
            existence_results,
        ):
            result = self.score_url(
                url.url if hasattr(url, "url") else url,
                existence,
            )

            result["url"] = url.url if hasattr(url, "url") else url

            results.append(result)

        return results

    def evaluate(
        self,
        references: list,
        urls: list,
        existence_results: list | None = None,
    ) -> object:
        """Evaluate overall source reliability from references and URLs."""
        reference_results = self.score_references(references)

        url_results = self.score_urls(
            urls,
            existence_results,
        )

        reference_score = self.average_score(reference_results)

        url_score = self.average_score(url_results)

        final_score = round((reference_score + url_score) / 2, 3)

        return EvaluationResult(
            score=final_score,
            details={
                "reference_score": reference_score,
                "url_score": url_score,
                "references_checked": len(reference_results),
                "urls_checked": len(url_results),
            },
            metadata={
                "reference_results": reference_results,
                "url_results": url_results,
            },
        )

    @staticmethod
    def average_score(
        results: list,
    ) -> float:
        """Compute the mean score from a list of result dicts."""
        if not results:
            return 1.0

        return round(sum(r["score"] for r in results) / len(results), 3)
