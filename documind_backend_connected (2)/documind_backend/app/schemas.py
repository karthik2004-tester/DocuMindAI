from pydantic import BaseModel, Field
from typing import Any


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=4000)
    top_k: int = Field(default=5, ge=1, le=15)
    document_ids: list[int] | None = None


class CompareRequest(BaseModel):
    document_ids: list[int] = Field(min_length=2, max_length=2)
    question: str = Field(
        default="Compare key requirements, rules, obligations, timelines, and notable differences.",
        max_length=2000,
    )


class InsightCreate(BaseModel):
    title: str = Field(default="Saved insight", max_length=255)
    question: str
    answer: str
    sources: list[dict[str, Any]] = Field(default_factory=list)
    actions: list[str] = Field(default_factory=list)
    missing_info: str = ""
    evidence_status: str = "sufficient"
