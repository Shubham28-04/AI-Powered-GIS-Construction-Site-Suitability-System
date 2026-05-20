from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class AssistantRequest(BaseModel):
    message: str = Field(..., min_length=2, max_length=1200)
    project_id: int | None = None


class AssistantResponse(BaseModel):
    answer: str
    intent: str
    actions: list[str] = Field(default_factory=list)
    references: dict[str, Any] = Field(default_factory=dict)
