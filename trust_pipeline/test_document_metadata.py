"""Test script for document metadata parsing."""

from trust_pipeline.models.parser.document_metadata import DocumentMetadata

metadata = DocumentMetadata(title="GCC Report 2025", author="VeritasAI", creator="Aarushi")

print(metadata)
