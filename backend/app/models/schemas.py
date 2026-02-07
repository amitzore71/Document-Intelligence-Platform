from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator


class IngestRequest(BaseModel):
    source_uri: str = Field(..., description="gs:// or local path")
    doc_type: Literal["auto", "pdf", "docx", "csv"] = "auto"
    metadata: dict[str, Any] = Field(default_factory=dict)
    rbac_tags: list[str] = Field(default_factory=list)


class IngestResponse(BaseModel):
    job_id: str
    document_id: str
    status: Literal["queued", "processing", "completed", "failed"]
    vector_upsert_status: str


class IngestStatusResponse(BaseModel):
    job_id: str
    document_id: str
    status: Literal["queued", "processing", "completed", "failed"]
    stage: str
    processed_chunks: int = 0
    error: str | None = None


class Citation(BaseModel):
    chunk_id: str
    document_id: str
    source_uri: str
    snippet: str
    page: int | None = None
    section: str | None = None


class RagQueryRequest(BaseModel):
    question: str
    user_id: str
    role: str
    filters: dict[str, Any] = Field(default_factory=dict)
    session_id: str | None = None


class RagQueryResponse(BaseModel):
    query_id: str = Field(default_factory=lambda: str(uuid4()))
    answer: str
    citations: list[Citation]
    confidence: float
    groundedness: float
    latency_ms: int
    cache_hit: bool


class ExtractRequest(BaseModel):
    document_id: str | None = None
    source_uri: str | None = None
    schema_id: str
    strict: bool = True

    @model_validator(mode="after")
    def validate_source(self) -> "ExtractRequest":
        if not self.document_id and not self.source_uri:
            raise ValueError("Either document_id or source_uri is required")
        return self


class FieldCitation(BaseModel):
    field: str
    citation: Citation


class ExtractResponse(BaseModel):
    extraction_id: str = Field(default_factory=lambda: str(uuid4()))
    json_payload: dict[str, Any]
    validation_status: Literal["valid", "repaired", "failed"]
    field_citations: list[FieldCitation]
    retries: int


class FeedbackRequest(BaseModel):
    query_id: str
    user_id: str
    rating: Literal["positive", "negative"]
    failure_reason: str | None = None
    comments: str | None = None


class FeedbackResponse(BaseModel):
    feedback_id: str = Field(default_factory=lambda: str(uuid4()))
    queued_for_eval: bool = True


class EvalMetricsResponse(BaseModel):
    start_date: date
    end_date: date
    retrieval_precision_at_k: float
    groundedness: float
    p95_latency_ms: float
    cost_per_100_queries_usd: float
    sample_size: int


class DocumentChunk(BaseModel):
    chunk_id: str
    document_id: str
    source_uri: str
    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)
    rbac_tags: list[str] = Field(default_factory=list)
    embedding: list[float] | None = None


class DocumentRecord(BaseModel):
    document_id: str
    source_uri: str
    doc_type: str
    owner: str = "system"
    metadata: dict[str, Any] = Field(default_factory=dict)
    rbac_tags: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = ConfigDict(extra="ignore")


class QueryLogRecord(BaseModel):
    query_id: str
    user_id: str
    role: str
    question: str
    answer: str
    citations: list[dict[str, Any]]
    confidence: float
    groundedness: float
    latency_ms: int
    cache_hit: bool
    estimated_cost_usd: float
    created_at: datetime = Field(default_factory=datetime.utcnow)