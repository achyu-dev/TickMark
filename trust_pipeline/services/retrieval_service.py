"""Retrieval Service.

Purpose
---------
Retrieves the most relevant evidence chunks
using semantic search.

Author:
VeritasAI
"""

from trust_pipeline.models.extraction.claim import Claim
from trust_pipeline.models.retrieval.chunk import Chunk
from trust_pipeline.services.embedding_service import EmbeddingService
from trust_pipeline.services.faiss_service import FAISSService


class RetrievalService:
    """Retrieves evidence chunks using semantic search."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        faiss_service: FAISSService,
    ) -> None:
        """Initialize with shared EmbeddingService and FAISSService instances."""
        self.embedding_service = embedding_service
        self.faiss_service = faiss_service

    def retrieve(
        self,
        claim: Claim,
        chunks: list[Chunk],
        top_k: int = 5,
    ) -> list[Chunk]:
        """Retrieve top-k evidence chunks."""
        query_embedding = self.embedding_service.embed_text(claim.text)

        _, indices = self.faiss_service.search(
            query_embedding=query_embedding,
            top_k=min(top_k, len(chunks)),
        )

        results = []

        for idx in indices[0]:
            if idx == -1:
                continue

            if idx >= len(chunks):
                continue

            results.append(chunks[idx])

        return results
