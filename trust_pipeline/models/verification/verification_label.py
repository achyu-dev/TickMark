"""Verification Label.

Purpose:
---------
Defines the possible outcomes of claim verification.

Author:
VeritasAI
"""

from enum import StrEnum


class VerificationLabel(StrEnum):
    """Possible verification outcomes."""

    SUPPORTED = "Supported"
    CONTRADICTED = "Contradicted"
    NOT_ENOUGH_INFO = "Not Enough Info"
