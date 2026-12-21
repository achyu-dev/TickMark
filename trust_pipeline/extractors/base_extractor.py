"""Base Extractor.

Purpose:
---------
Defines the interface for every information extractor.

Author:
VeritasAI
"""

from abc import ABC, abstractmethod

from trust_pipeline.models.parser.parsed_document import ParsedDocument


class BaseExtractor(ABC):
    """Abstract base class for all extractors."""

    @abstractmethod
    def extract(self, document: ParsedDocument) -> list:
        """Extract structured information from a parsed document.

        Parameters
        ----------
        document : ParsedDocument
            Parsed document produced by the parser.

        Returns:
        -------
        Any
            Extracted information.
        """
        pass
