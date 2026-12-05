"""Knowledge response types (docs/design/06_API_CONTRACT.md, Knowledge base)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class Article(BaseModel):
    id: str
    slug: str
    title: str
    category: str
    tags: list[str]
    summary: str
    updated_at: datetime


class ArticleDetail(Article):
    content: str


class Evidence(BaseModel):
    id: str
    title: str
    source: str
    snippet: str
    score: float
    # The whole retrieved passage; `snippet` is a short excerpt of it, ending in an ellipsis if cut.
    passage: str | None = None
    url: str | None = None
    article_id: str | None = None
    # How well the passage covers the query: "strong", or "partial" (related, not conclusive).
    strength: Literal["strong", "partial"] | None = None


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=1000)
    top_k: int = Field(default=5, ge=1, le=20)
    mode: Literal["hybrid", "semantic", "keyword"] = "hybrid"


class SearchResponse(BaseModel):
    results: list[Evidence]
    mode: Literal["hybrid", "semantic", "keyword"]
    took_ms: int


class ReindexResponse(BaseModel):
    indexed: int


class JobOut(BaseModel):
    id: str
    document_id: str
    document_title: str = ""
    status: str
    stage: str
    attempts: int
    error: str
    started_at: datetime | None = None
    finished_at: datetime | None = None
    created_at: datetime


class DocumentOut(BaseModel):
    id: str
    title: str
    filename: str
    file_type: str
    size_bytes: int
    category: str
    status: str
    version: int
    chunk_count: int
    error: str
    uploaded_by: str
    created_at: datetime
    updated_at: datetime


class DocumentDetail(DocumentOut):
    content_hash: str
    extracted_text: str
    latest_job: JobOut | None = None


class ChunkOut(BaseModel):
    id: str
    ordinal: int
    heading: str
    text: str


class Page[T](BaseModel):
    items: list[T]
    total: int
    page: int
    page_size: int


class UploadResponse(BaseModel):
    document: DocumentOut
    job_id: str


class RetryResponse(BaseModel):
    job_id: str


class DocumentCounts(BaseModel):
    total: int
    indexed: int
    processing: int
    queued: int
    failed: int


class RetrievalHealth(BaseModel):
    vector_store: str
    vector_store_ok: bool
    embedding_provider: str
    embedding_model: str
    embedding_dimensions: int


class KnowledgeOverview(BaseModel):
    documents: DocumentCounts
    built_in_articles: int
    chunks_indexed: int
    recent_jobs: list[JobOut]
    retrieval: RetrievalHealth


class KnowledgeConfig(BaseModel):
    embedding_provider: str
    embedding_model: str
    embedding_dimensions: int
    vector_store: str
    collection: str
    chunk_window: int
    chunk_overlap: int
    max_upload_mb: int
    supported_formats: list[str]
    worker_mode: str
    cache_ttl_seconds: int
