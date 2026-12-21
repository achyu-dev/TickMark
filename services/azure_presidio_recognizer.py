"""azure_presidio_recognizer.py — Azure Text Analytics PII recognizer for Presidio.

Bridges Microsoft Azure Text Analytics Language API into Presidio's
EntityRecognizer interface. When AZURE_TEXT_ANALYTICS_KEY and
AZURE_TEXT_ANALYTICS_ENDPOINT are set in .env, presidio_service.py registers
this recognizer alongside the default spaCy-backed recognizers — enhancing
detection quality with Azure's cloud NLP.

Required env vars (optional feature):
  AZURE_TEXT_ANALYTICS_KEY       — Azure Language / Text Analytics API key
  AZURE_TEXT_ANALYTICS_ENDPOINT  — Azure Language / Text Analytics endpoint URL
"""

from __future__ import annotations

import logging
import os
from typing import TYPE_CHECKING

from dotenv import load_dotenv
from presidio_analyzer import AnalysisExplanation, EntityRecognizer, RecognizerResult

if TYPE_CHECKING:
    from presidio_analyzer.nlp_engine import NlpArtifacts

load_dotenv(override=True)

logger = logging.getLogger("tickmark.presidio")


class AzureTextAnalyticsRecognizer(EntityRecognizer):
    """Presidio recognizer backed by Azure Text Analytics PII detection."""

    def __init__(
        self,
        supported_entities: list[str] | None = None,
        supported_language: str = "en",
        ta_key: str | None = None,
        ta_endpoint: str | None = None,
    ) -> None:
        """Initialize the recognizer with Azure credentials and supported PII entity types."""
        try:
            from azure.ai.textanalytics._models import PiiEntityCategory

            _ta_entities = [r.value for r in PiiEntityCategory]
        except ImportError:
            _ta_entities = []

        if not supported_entities:
            supported_entities = _ta_entities or ["PERSON", "PHONE_NUMBER", "EMAIL_ADDRESS", "LOCATION"]

        super().__init__(
            supported_entities=supported_entities,
            supported_language=supported_language,
            name="Azure AI Language PII",
        )

        self._ta_key = ta_key or os.getenv("AZURE_TEXT_ANALYTICS_KEY")
        self._ta_endpoint = ta_endpoint or os.getenv("AZURE_TEXT_ANALYTICS_ENDPOINT")
        self._client = self._build_client()

    def _build_client(self) -> object:
        """Build and return the Azure TextAnalyticsClient, or None if credentials are missing."""
        if not (self._ta_key and self._ta_endpoint):
            return None
        try:
            from azure.ai.textanalytics import TextAnalyticsClient
            from azure.core.credentials import AzureKeyCredential

            return TextAnalyticsClient(
                endpoint=self._ta_endpoint,
                credential=AzureKeyCredential(self._ta_key),
            )
        except ImportError:
            logger.warning("azure-ai-textanalytics not installed; Azure recognizer disabled.")
            return None

    def load(self) -> None:
        """No-op load method required by the Presidio EntityRecognizer interface."""

    def analyze(
        self,
        text: str,
        entities: list[str] = None,
        nlp_artifacts: NlpArtifacts = None,
    ) -> list[RecognizerResult]:
        """Run Azure Text Analytics PII detection and return Presidio RecognizerResult objects."""
        if self._client is None:
            return []

        try:
            response = self._client.recognize_pii_entities([text], language=self.supported_language)
        except Exception as exc:
            logger.warning("Azure Text Analytics call failed: %s", exc)
            return []

        results = []
        for doc in response:
            if doc.is_error:
                continue
            for entity in doc.entities:
                if entity.category not in self.supported_entities:
                    continue
                results.append(
                    RecognizerResult(
                        entity_type=entity.category,
                        start=entity.offset,
                        end=entity.offset + len(entity.text),
                        score=entity.confidence_score,
                        analysis_explanation=AnalysisExplanation(
                            recognizer=self.__class__.__name__,
                            original_score=entity.confidence_score,
                            textual_explanation=f"Identified as {entity.category} by Azure Text Analytics",
                        ),
                    )
                )
        return results


def build_recognizer() -> AzureTextAnalyticsRecognizer | None:
    """Return an AzureTextAnalyticsRecognizer instance when credentials are available.

    Returns None otherwise. Safe to call unconditionally.
    """
    key = os.getenv("AZURE_TEXT_ANALYTICS_KEY")
    endpoint = os.getenv("AZURE_TEXT_ANALYTICS_ENDPOINT")
    if not (key and endpoint):
        return None
    recognizer = AzureTextAnalyticsRecognizer(ta_key=key, ta_endpoint=endpoint)
    if recognizer._client is None:
        return None
    logger.info("Azure Text Analytics PII recognizer registered.")
    return recognizer
