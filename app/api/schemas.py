"""HTTP request/response shapes.

Pydantic lives only here — this is the one place untrusted JSON enters.
Everything inward of this module speaks dataclasses.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Mode = Literal["naive", "tiered"]


class ChatRequest(BaseModel):
    # Accepted for wire compatibility, but ignored: the credential chooses the tenant.
    user_id: str = Field(min_length=1, max_length=128)
    session_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=4000)
    mode: Mode = "tiered"


class InspectRequest(BaseModel):
    user_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=4000)
    session_id: str = Field(default="inspect", min_length=1, max_length=128)

