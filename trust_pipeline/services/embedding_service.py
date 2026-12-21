"""Embedding service using sentence-transformers."""

import numpy as np

from trust_pipeline.models.retrieval.chunk import Chunk
from trust_pipeline.services.model_manager import ModelManager


class EmbeddingService:
    """Computes normalized float32 embeddings using the shared SentenceTransformer model."""

    def __init__(self) -> None:
        """Initialize the embedding service with the shared embedding model."""
        self.model = ModelManager.get_embedding_model()

    def embed_text(
        self,
        text: str,
    ) -> np.ndarray:
        """Encode a single text string into a normalized float32 embedding vector."""
        embedding = self.model.encode(
            text,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        return embedding.astype(np.float32)

    def embed_chunks(
        self,
        chunks: list[Chunk],
    ) -> np.ndarray:
        """Encode a list of Chunk objects into a float32 embedding matrix."""
        texts = [chunk.text for chunk in chunks]

        embeddings = self.model.encode(
            texts,
            batch_size=64,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )

        return embeddings.astype(np.float32)
