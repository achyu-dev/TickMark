"""Pipeline Context.

Stores all shared objects used by every evaluator.

Everything expensive is computed once inside the
Trustworthiness Engine and shared through this object.

Author
------
VeritasAI
"""


class PipelineContext:
    """Shared context object passed to every evaluator in the trust pipeline."""

    def __init__(
        self,
        document: object,
        claims: list,
        chunks: list,
        retrieval_service: object,
        references: list | None = None,
        urls: list | None = None,
        embeddings: list | None = None,
    ) -> None:
        """Initialize the pipeline context with extracted document components."""
        # Original parsed document
        self.document = document

        # Extracted claims
        self.claims = claims

        # Semantic chunks
        self.chunks = chunks

        # FAISS retrieval service
        self.retrieval_service = retrieval_service

        # Shared extracted references
        self.references = references or []

        # Shared extracted URLs
        self.urls = urls or []

        # Precomputed chunk embeddings
        self.embeddings = embeddings

    @property
    def chunk_count(self) -> int:
        """Return number of semantic chunks."""
        return len(self.chunks)

    @property
    def claim_count(self) -> int:
        """Return number of extracted claims."""
        return len(self.claims)

    @property
    def reference_count(self) -> int:
        """Return number of extracted references."""
        return len(self.references)

    @property
    def url_count(self) -> int:
        """Return number of extracted URLs."""
        return len(self.urls)
