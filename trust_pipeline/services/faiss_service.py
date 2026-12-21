"""FAISS Service.

Purpose:
---------
Builds and searches a FAISS vector index.

Author:
VeritasAI
"""

from pathlib import Path

import faiss
import numpy as np


class FAISSService:
    """Manages a FAISS vector index."""

    def __init__(self) -> None:
        """Initialize the FAISS service with an empty index."""
        self.index = None

    def build(
        self,
        embeddings: np.ndarray,
    ) -> None:
        """Build a FAISS index from embeddings."""
        dimension = embeddings.shape[1]

        self.index = faiss.IndexFlatIP(dimension)

        self.index.add(embeddings)

    def search(
        self,
        query_embedding: np.ndarray,
        top_k: int = 5,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Search the FAISS index."""
        if self.index is None:
            raise ValueError("Index has not been built.")

        if query_embedding.ndim == 1:
            query_embedding = query_embedding.reshape(1, -1)

        scores, indices = self.index.search(
            query_embedding.astype(np.float32),
            top_k,
        )

        return scores, indices

    def save(
        self,
        file_path: Path,
    ) -> None:
        """Save FAISS index."""
        if self.index is None:
            raise ValueError("No index available.")

        faiss.write_index(
            self.index,
            str(file_path),
        )

    def load(
        self,
        file_path: Path,
    ) -> None:
        """Load FAISS index."""
        self.index = faiss.read_index(
            str(file_path),
        )
