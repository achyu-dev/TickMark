"""Claim Extractor.

Purpose:
---------
Extracts factual claims from a parsed document.

Author:
VeritasAI
"""

from trust_pipeline.extractors.base_extractor import BaseExtractor
from trust_pipeline.models.extraction.claim import Claim
from trust_pipeline.models.parser.parsed_document import ParsedDocument
from trust_pipeline.services.nlp_service import NLPService
from trust_pipeline.services.text_service import TextService


class ClaimExtractor(BaseExtractor):
    """Extract factual claims from a parsed document."""

    def __init__(self) -> None:
        """Initialize the claim extractor with the spaCy NLP model."""
        self.nlp = NLPService.get_model()

    # def extract(
    #     self,
    #     document: ParsedDocument
    # ) -> List[Claim]:

    #     claims: List[Claim] = []

    #     for page in document.pages:

    #         clean_text = TextService.clean_page(page.text)
    #         sentences = TextService.sentences(
    #             clean_text,
    #             self.nlp
    #         )

    #         for sentence in sentences:

    #             sentence = TextService.normalize(sentence)

    #             if not TextService.is_sentence(sentence):
    #                 continue

    #             if TextService.is_heading(sentence):
    #                 continue

    #             if not TextService.has_subject_and_verb(
    #                 sentence,
    #                 self.nlp
    #             ):
    #                 continue

    #             start = page.text.find(sentence)

    #             if start == -1:
    #                 start = None
    #                 end = None
    #             else:
    #                 end = start + len(sentence)

    #             claims.append(
    #                 Claim(
    #                     text=sentence,
    #                     page_number=page.page_number,
    #                     section=None,
    #                     start_char=start,
    #                     end_char=end,
    #                     confidence=1.0
    #                 )
    #             )

    #     return claims
    def extract(self, document: ParsedDocument) -> list[Claim]:  # noqa: C901
        """Extract factual claims from all pages of the parsed document."""
        import re

        claims: list[Claim] = []

        heading_keywords = {
            "executive summary",
            "table of contents",
            "contents",
            "references",
            "appendix",
            "publication date",
            "industry statistics",
            "overview",
            "introduction",
            "conclusion",
            "acknowledgement",
            "acknowledgment",
        }

        verbs = {
            "is",
            "are",
            "was",
            "were",
            "has",
            "have",
            "had",
            "contains",
            "contain",
            "employs",
            "employed",
            "hosts",
            "hosted",
            "indicates",
            "indicate",
            "reported",
            "reports",
            "estimates",
            "estimate",
            "projects",
            "project",
            "expects",
            "expected",
            "reached",
            "reach",
            "grew",
            "grow",
            "increased",
            "increase",
            "decreased",
            "decrease",
            "accounts",
            "account",
            "represents",
            "represent",
            "generated",
            "generate",
            "contributes",
            "contribute",
            "supports",
            "support",
        }

        for page in document.pages:
            clean_text = TextService.clean_page(page.text)

            sentences = TextService.sentences(clean_text, self.nlp)

            for sentence in sentences:
                sentence = TextService.normalize(sentence)

                def is_good_claim(text: str) -> bool:
                    import re

                    lower = text.lower()

                    # Too short
                    if len(text.split()) < 6:
                        return False

                    # Looks like title
                    if len(text.split()) <= 10 and not text.endswith("."):
                        return False

                    # Starts with numbering
                    if re.match(r"^\d+(\.\d+)*", text):
                        return False

                    # Report metadata
                    blacklist = [
                        "prepared by",
                        "publication date",
                        "table of contents",
                        "executive summary",
                        "future outlook",
                        "introduction",
                        "industry statistics",
                        "references",
                        "appendix",
                    ]

                    if any(x in lower for x in blacklist):
                        return False

                    # Colon-heavy headings
                    if text.count(":") >= 2:
                        return False

                    # Too many title-case words
                    words = text.split()

                    title_words = sum(w[:1].isupper() for w in words)

                    if title_words / max(len(words), 1) > 0.8:
                        return False

                    return True

                if not is_good_claim(sentence):
                    continue

                # ------------------------------------
                # Existing filters
                # ------------------------------------

                if not TextService.is_sentence(sentence):
                    continue

                if TextService.is_heading(sentence):
                    continue

                if not TextService.has_subject_and_verb(sentence, self.nlp):
                    continue

                # ------------------------------------
                # NEW FILTERS
                # ------------------------------------

                text = sentence.strip()

                # Ignore very short sentences
                if len(text.split()) < 6:
                    continue

                lower = text.lower()

                # Ignore common headings
                if any(k in lower for k in heading_keywords):
                    continue

                # Ignore numbered headings
                if re.match(r"^\d+(\.\d+)*\s", text):
                    continue

                # Ignore mostly uppercase headings
                alpha = [c for c in text if c.isalpha()]
                if alpha:
                    upper_ratio = sum(c.isupper() for c in alpha) / len(alpha)
                    if upper_ratio > 0.7:
                        continue

                # Must contain a meaningful verb
                if not any(v in lower for v in verbs):
                    continue

                # Ignore sentences ending with only ':'
                if text.endswith(":"):
                    continue

                # Ignore bullet points
                if text.startswith(("•", "-", "*")):
                    continue

                # ------------------------------------

                start = page.text.find(sentence)

                if start == -1:
                    start = None
                    end = None
                else:
                    end = start + len(sentence)

                claims.append(
                    Claim(
                        text=text,
                        page_number=page.page_number,
                        section=None,
                        start_char=start,
                        end_char=end,
                        confidence=1.0,
                    )
                )

        return claims
