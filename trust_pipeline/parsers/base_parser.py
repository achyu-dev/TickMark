"""Base Parser.

Purpose:
---------
Defines the common interface that every document parser
must implement.

Author:
VeritasAI
"""

from abc import ABC, abstractmethod
from pathlib import Path

from trust_pipeline.models.parser.parsed_document import ParsedDocument


class BaseParser(ABC):
    """Abstract base class for all document parsers."""

    @abstractmethod
    def parse(self, file_path: Path) -> ParsedDocument:
        """Parse a document and return a ParsedDocument.

        Args:
            file_path:
                Path to the input document.

        Returns:
            ParsedDocument containing extracted metadata and pages.
        """
        pass
