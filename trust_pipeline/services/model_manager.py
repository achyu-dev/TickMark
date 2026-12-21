"""Singleton model manager for ML models."""

from threading import Lock

import spacy
import torch
from sentence_transformers import SentenceTransformer
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
)


class ModelManager:
    """Thread-safe singleton manager for ML models (embeddings, NLI, spaCy)."""

    EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    NLI_MODEL = "MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli"
    SPACY_MODEL = "en_core_web_lg"

    _embedding_model = None
    _nli_model = None
    _nli_tokenizer = None
    _nlp = None

    _lock = Lock()

    @classmethod
    def device(cls) -> str:
        """Return 'cuda' if a GPU is available, otherwise 'cpu'."""
        return "cuda" if torch.cuda.is_available() else "cpu"

    @classmethod
    def get_embedding_model(cls) -> object:
        """Return the singleton SentenceTransformer embedding model."""
        if cls._embedding_model is None:
            with cls._lock:
                if cls._embedding_model is None:
                    print("Loading SentenceTransformer model...")

                    cls._embedding_model = SentenceTransformer(
                        cls.EMBEDDING_MODEL,
                        device=cls.device(),
                    )

        return cls._embedding_model

    @classmethod
    def get_nli_model(cls) -> tuple:
        """Return (tokenizer, model) for the NLI sequence classification model."""
        if cls._nli_model is None:
            with cls._lock:
                if cls._nli_model is None:
                    print("Loading NLI model...")

                    cls._nli_tokenizer = AutoTokenizer.from_pretrained(cls.NLI_MODEL)

                    cls._nli_model = AutoModelForSequenceClassification.from_pretrained(cls.NLI_MODEL)

                    cls._nli_model.to(cls.device())
                    cls._nli_model.eval()

        return cls._nli_tokenizer, cls._nli_model

    @classmethod
    def get_nlp(cls) -> object:
        """Return the singleton spaCy language model."""
        if cls._nlp is None:
            with cls._lock:
                if cls._nlp is None:
                    print("Loading spaCy model...")

                    cls._nlp = spacy.load(cls.SPACY_MODEL)

        return cls._nlp
