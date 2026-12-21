# """
# Text Service

# Purpose:
# ---------
# Provides reusable text processing utilities
# for all extractors.

# Author:
# VeritasAI
# """

# import re

# from spacy.language import Language


# class TextService:
#     """
#     Common text processing utilities.
#     """

#     @staticmethod
#     def normalize(text: str) -> str:
#         """
#         Normalize extracted text.
#         """

#         text = text.replace("\u200b", "")
#         text = text.replace("\ufeff", "")
#         text = text.replace("\u2060", "")

#         text = re.sub(r"\s+", " ", text)

#         return text.strip()

#     @staticmethod
#     def sentences(
#         text: str,
#         nlp: Language,
#     ) -> list[str]:
#         """
#         Split text into sentences.
#         """

#         doc = nlp(text)

#         return [
#             sentence.text.strip()
#             for sentence in doc.sents
#             if sentence.text.strip()
#         ]

#     @staticmethod
#     def is_heading(text: str) -> bool:
#         """
#         Determine whether a piece of text is likely a heading.
#         """

#         text = text.strip()

#         if not text:
#             return True

#         # Very short text
#         if len(text) < 5:
#             return True

#         # Headings usually do not end with sentence punctuation
#         if text.endswith((".", "!", "?")):
#             return False

#         # Numbered headings
#         if re.match(r"^\d+(\.\d+)*\s+", text):
#             return True

#         # Lettered headings
#         if re.match(r"^[A-Z]\.", text):
#             return True

#         # Roman numeral headings
#         if re.match(r"^(I|II|III|IV|V|VI|VII|VIII|IX|X)\b", text):
#             return True

#         words = text.split()

#         # Short title-like text without punctuation
#         if len(words) <= 8:
#             alphabetic_words = [
#                 word for word in words
#                 if any(ch.isalpha() for ch in word)
#             ]

#             if alphabetic_words:
#                 title_case_count = sum(
#                     word[0].isupper()
#                     for word in alphabetic_words
#                     if word
#                 )

#                 if title_case_count >= max(1, len(alphabetic_words) // 2):
#                     return True

#         return False

#     @staticmethod
#     def has_subject_and_verb(
#         text: str,
#         nlp: Language,
#     ) -> bool:
#         """
#         Check whether a sentence contains
#         at least one noun and one verb.
#         """

#         doc = nlp(text)

#         has_noun = any(
#             token.pos_ in {"NOUN", "PROPN", "PRON"}
#             for token in doc
#         )

#         has_verb = any(
#             token.pos_ in {"VERB", "AUX"}
#             for token in doc
#         )

#         return has_noun and has_verb
#     @staticmethod
#     def is_sentence(text: str) -> bool:
#         """
#         Determine whether the text is likely
#         to be a complete sentence.
#         """

#         text = text.strip()

#         if not text:
#             return False

#         # Too short
#         if len(text) < 15:
#             return False

#         # Should end like a sentence
#         if text[-1] not in {".", "!", "?"}:
#             return False

#         # Must contain alphabetic characters
#         if not any(char.isalpha() for char in text):
#             return False

#         return True
#     @staticmethod
#     def clean_page(text: str) -> str:
#         """
#         Clean page text extracted from PDFs.

#         - Removes PDF line breaks
#         - Removes bullet symbols
#         - Removes extra whitespace
#         """

#         import re

#         text = TextService.normalize(text)

#         # Remove common bullet characters
#         text = re.sub(r"[•●▪◦]", " ", text)

#         # Join wrapped lines
#         text = re.sub(r"\n(?=[a-z0-9])", " ", text, flags=re.IGNORECASE)

#         # Collapse multiple newlines
#         text = re.sub(r"\n{2,}", "\n", text)

#         # Collapse repeated spaces
#         text = re.sub(r"\s+", " ", text)

#         return text.strip()
"""Text Service.

Purpose:
---------
Provides reusable text processing utilities
for all extractors.

Author:
VeritasAI
"""

import re

from spacy.language import Language


class TextService:
    """Common text processing utilities."""

    @staticmethod
    def normalize(text: str) -> str:
        """Remove invisible unicode characters while preserving the original line structure."""
        if not text:
            return ""

        text = text.replace("\u200b", "").replace("\ufeff", "").replace("\u2060", "").replace("​", "")

        return text.strip()

    @staticmethod
    # def clean_page(text: str) -> str:
    #     """
    #     Clean text extracted from a PDF page.

    #     - Remove bullet symbols
    #     - Join wrapped lines
    #     - Collapse excessive whitespace
    #     """

    #     text = TextService.normalize(text)

    #     # Remove common bullet characters
    #     text = re.sub(r"[•●▪◦]", " ", text)

    #     # Join wrapped lines that continue a sentence
    #     text = re.sub(
    #         r"(?<![.!?:])\n(?!\n)",
    #         " ",
    #         text
    #     )

    #     # Collapse multiple blank lines
    #     text = re.sub(
    #         r"\n{2,}",
    #         "\n",
    #         text
    #     )

    #     # Collapse repeated spaces
    #     text = re.sub(
    #         r"[ \t]+",
    #         " ",
    #         text
    #     )

    # return text.strip()
    @staticmethod
    def clean_page(text: str) -> str:
        """Clean PDF text while preserving sentence boundaries."""
        text = TextService.normalize(text)

        # Remove bullets
        text = re.sub(r"[•●▪◦]", " ", text)

        # Remove page numbers
        text = re.sub(r"^\s*\d+\s*$", "", text, flags=re.MULTILINE)

        # Join wrapped lines ONLY if previous line is not finished
        text = re.sub(
            r"(?<=[a-z0-9,])\n(?=[a-z])",
            " ",
            text,
            flags=re.IGNORECASE,
        )

        # Preserve paragraph breaks
        text = re.sub(r"\n{2,}", ".\n", text)

        # Remove repeated spaces
        text = re.sub(r"[ \t]+", " ", text)

        return text.strip()

    # @staticmethod
    # def sentences(
    #     text: str,
    #     nlp: Language,
    # ) -> list[str]:
    #     """
    #     Split text into sentences.
    #     """

    #     doc = nlp(text)

    #     return [
    #         sentence.text.strip()
    #         for sentence in doc.sents
    #         if sentence.text.strip()
    #     ]
    @staticmethod
    def sentences(
        text: str,
        nlp: Language,
    ) -> list[str]:
        """Split text into sentences using the spaCy language model."""
        doc = nlp(text)

        sentences = []

        for sent in doc.sents:
            s = sent.text.strip()

            if not s:
                continue

            # Remove extra spaces
            s = re.sub(r"\s+", " ", s)

            # Ignore garbage
            if len(s) < 20:
                continue

            sentences.append(s)

        return sentences

    # @staticmethod
    # def is_heading(text: str) -> bool:
    #     """
    #     Determine whether text is likely a heading.
    #     """

    #     text = text.strip()

    #     if not text:
    #         return True

    #     # Very short text
    #     if len(text) < 5:
    #         return True

    #     # Normal sentences end with punctuation
    #     if text.endswith((".", "!", "?")):
    #         return False

    #     # Numbered headings
    #     if re.match(
    #         r"^\d+(\.\d+)*\s+",
    #         text
    #     ):
    #         return True

    #     # Letter headings
    #     if re.match(
    #         r"^[A-Z]\.",
    #         text
    #     ):
    #         return True

    #     # Roman numeral headings
    #     if re.match(
    #         r"^(I|II|III|IV|V|VI|VII|VIII|IX|X)\b",
    #         text
    #     ):
    #         return True

    #     words = text.split()

    #     # Short title-like text
    #     if len(words) <= 8:

    #         title_case = sum(
    #             word[:1].isupper()
    #             for word in words
    #             if word
    #         )

    #         if title_case >= max(
    #             1,
    #             len(words) // 2
    #         ):
    #             return True

    #     return False
    @staticmethod
    def is_heading(text: str) -> bool:
        """Return True if the text looks like a section heading."""
        text = text.strip()

        if not text:
            return True

        lower = text.lower()

        heading_words = {
            "executive summary",
            "introduction",
            "overview",
            "references",
            "appendix",
            "publication date",
            "industry statistics",
            "table of contents",
            "contents",
            "acknowledgement",
            "conclusion",
        }

        if any(word in lower for word in heading_words):
            return True

        if re.match(r"^\d+(\.\d+)*\s", text):
            return True

        if re.match(r"^[IVX]+\.", text):
            return True

        if len(text.split()) <= 6 and not text.endswith((".", "!", "?")):
            return True

        return False

    # @staticmethod
    # def is_sentence(text: str) -> bool:
    #     """
    #     Determine whether text is likely
    #     to be a complete sentence.
    #     """

    #     text = text.strip()

    #     if not text:
    #         return False

    #     if len(text) < 15:
    #         return False

    #     if text[-1] not in {
    #         ".",
    #         "!",
    #         "?"
    #     }:
    #         return False

    #     if not any(
    #         character.isalpha()
    #         for character in text
    #     ):
    #         return False

    #     return True
    @staticmethod
    def is_sentence(text: str) -> bool:
        """Return True if the text meets minimum criteria to be a sentence."""
        text = text.strip()

        if len(text.split()) < 6:
            return False

        if not any(c.isalpha() for c in text):
            return False

        if text.endswith(":"):
            return False

        return True

    @staticmethod
    def has_subject_and_verb(
        text: str,
        nlp: Language,
    ) -> bool:
        """Check whether a sentence contains at least one noun/pronoun and one verb."""
        doc = nlp(text)

        has_noun = any(token.pos_ in {"NOUN", "PROPN", "PRON"} for token in doc)

        has_verb = any(token.pos_ in {"VERB", "AUX"} for token in doc)

        return has_noun and has_verb
