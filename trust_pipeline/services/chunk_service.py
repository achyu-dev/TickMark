"""Chunk Service.

Purpose:
---------
Splits a parsed document into semantic chunks
for retrieval.

Author:
VeritasAI
"""

from trust_pipeline.models.parser.parsed_document import ParsedDocument
from trust_pipeline.models.retrieval.chunk import Chunk
from trust_pipeline.services.nlp_service import NLPService
from trust_pipeline.services.text_service import TextService


class ChunkService:
    """Creates semantic chunks from a parsed document."""

    def __init__(
        self,
        chunk_size: int = 3,
        overlap: int = 1,
    ) -> None:
        """Initialize the chunk service with sentence window size and overlap."""
        if chunk_size <= 0:
            raise ValueError("chunk_size must be greater than zero.")

        if overlap < 0:
            raise ValueError("overlap cannot be negative.")

        if overlap >= chunk_size:
            raise ValueError("overlap must be smaller than chunk_size.")

        self.chunk_size = chunk_size
        self.overlap = overlap
        self.nlp = NLPService.get_model()

    def chunk(
        self,
        document: ParsedDocument,
    ) -> list[Chunk]:
        """Split a parsed document into semantic chunks."""
        chunks: list[Chunk] = []
        chunk_index = 0

        step = self.chunk_size - self.overlap

        for page in document.pages:
            clean_text = TextService.clean_page(page.text)

            sentences = TextService.sentences(
                clean_text,
                self.nlp,
            )

            if not sentences:
                continue

            for i in range(
                0,
                len(sentences),
                step,
            ):
                current = sentences[i : i + self.chunk_size]

                if not current:
                    continue

                chunk_text = " ".join(current).strip()

                start = clean_text.find(current[0])

                if start == -1:
                    start = None
                    end = None
                else:
                    end = start + len(chunk_text)

                chunks.append(
                    Chunk(
                        text=chunk_text,
                        page_number=page.page_number,
                        chunk_index=chunk_index,
                        start_char=start,
                        end_char=end,
                    )
                )

                chunk_index += 1

        return chunks
