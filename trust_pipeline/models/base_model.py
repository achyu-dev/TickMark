"""Common Base Model.

Purpose:
---------
Provides a common base class for all Pydantic models
used throughout VeritasAI.

Author:
VeritasAI
"""

from pydantic import BaseModel, ConfigDict


class VeritasBaseModel(BaseModel):
    """Base class for all VeritasAI models."""

    model_config = ConfigDict(
        extra="forbid",
        validate_assignment=True,
        frozen=False,
        arbitrary_types_allowed=False,
        str_strip_whitespace=True,
        use_enum_values=True,
    )
