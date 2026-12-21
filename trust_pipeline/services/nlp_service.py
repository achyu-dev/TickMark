"""NLP Service.

Purpose:
---------
Loads and provides access to the spaCy NLP model.

Author:
VeritasAI
"""

import spacy


class NLPService:
    """Singleton-like service for loading spaCy once."""

    _nlp = None

    @classmethod
    def get_model(cls) -> object:
        """Return the loaded spaCy model, loading it on first call."""
        if cls._nlp is None:
            cls._nlp = spacy.load("en_core_web_sm")

        return cls._nlp
