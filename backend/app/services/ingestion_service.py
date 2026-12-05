"""Knowledge document ingestion: upload, extract, chunk, embed, index, verify, delete (RAG).

Does: `submit_upload` validates a file, stores the original, records the document and an ingestion
job and queues the work; `process_job` runs the stages and marks the document `indexed` only after
the vectors are read back from the vector store; `delete_document` removes vectors, chunks, the
stored file and the rows; `reprocess` and `retry_job` run it again. Every query and every vector is
scoped to the tenant bound to the task (set from the signed token, or from the queued job).
Must NOT: talk HTTP, accept a tenant from a caller, or report success for a stage that did not run.
"""

import asyncio
import hashlib
import logging
from datetime import UTC, datetime, timedelta
from pathlib import PurePath

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import current_tenant, get_sessionmaker
from app.core.injection_guard import drop_injected_chunks
from app.models.entities import KnowledgeDocument
from app.repositories.documents import (
    DocumentChunkRepository,
    IngestionJobRepository,
    KnowledgeDocumentRepository,
)
from app.schemas.common import Category
from app.services import job_queue
from app.services.document_storage import get_storage, storage_key
from app.services.knowledge_service import build_embeddings
from app.services.retrieval_cache import RedisRetrievalCache
from rag.chunking import chunk_article
from rag.extract import ExtractionError, detect_type, extract_text, to_article
from rag.ingest import get_vector_store
from rag.retriever import Document, documents_from_chunks

logger = logging.getLogger(__name__)

STAGES = ("queued", "extracting", "chunking", "embedding", "indexing", "verifying", "done")
STALE_AFTER = timedelta(minutes=15)


class UploadRejected(ValueError):
    """The upload is refused; the message is safe to show."""

    status_code = 400


class TooLarge(UploadRejected):
    status_code = 413


class DuplicateDocument(UploadRejected):
    status_code = 409

    def __init__(self, existing_id: str) -> None:
        super().__init__("This file has already been uploaded.")
        self.existing_id = existing_id


class NotFound(LookupError):
    pass


class NotRetryable(ValueError):
    pass


def _title(filename: str) -> str:
    stem = PurePath(filename).stem.replace("_", " ").replace("-", " ").strip()
    return (stem or "Untitled document")[:300]


async def submit_upload(
    session: AsyncSession, *, filename: str, data: bytes, category: str | None, actor: str
) -> tuple[KnowledgeDocument, str]:
    """Validate and accept a file. Returns the document and job id; the caller queues the job."""
    settings = get_settings()
    safe_name = PurePath((filename or "").replace("\\", "/")).name[:300]
    if not safe_name:
        raise UploadRejected("The file needs a name.")
    if not data:
        raise UploadRejected("The file is empty.")
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise TooLarge(f"The file is larger than {settings.max_upload_mb} MB.")
    category = category or "other"
    if category not in {c.value for c in Category}:
        raise UploadRejected("Unknown category.")
    try:
        file_type = detect_type(safe_name, data[:16])
    except ExtractionError as exc:
        raise UploadRejected(str(exc)) from None

    docs = KnowledgeDocumentRepository(session)
    digest = hashlib.sha256(data).hexdigest()
    existing = await docs.by_hash(digest)
    if existing is not None:
        raise DuplicateDocument(existing.id)
    previous = await docs.latest_by_filename(safe_name)
    version = previous.version + 1 if previous else 1

    doc = await docs.add(
        title=_title(safe_name),
        filename=safe_name,
        file_type=file_type,
        size_bytes=len(data),
        content_hash=digest,
        storage_key="pending",
        category=category,
        status="queued",
        version=version,
        uploaded_by=actor[:200],
    )
    doc.storage_key = storage_key(current_tenant.get(), doc.id, version, file_type)
    await get_storage().put(doc.storage_key, data)
    job = await IngestionJobRepository(session).add(document_id=doc.id)
    await session.commit()
    await session.refresh(doc)  # load the database-set timestamps
    return doc, job.id


async def enqueue(job_id: str) -> bool:
    return await job_queue.enqueue_ingest(job_id, current_tenant.get())


async def _fail(job_id: str, doc_id: str, stage: str, message: str) -> None:
    async with get_sessionmaker()() as session:
        now = datetime.now(UTC)
        await IngestionJobRepository(session).update(
            job_id, status="failed", stage=stage, error=message[:500], finished_at=now
        )
        await KnowledgeDocumentRepository(session).update(
            doc_id, status="failed", error=message[:500]
        )
        await session.commit()


async def _stage(job_id: str, stage: str) -> None:
    async with get_sessionmaker()() as session:
        await IngestionJobRepository(session).update(job_id, stage=stage)
        await session.commit()


async def process_job(job_id: str, tenant: str | None = None) -> None:
    """Run one ingestion job to `done` or `failed`. Safe to run again; it rebuilds from the file."""
    if tenant:
        current_tenant.set(tenant)
    tenant = current_tenant.get()
    settings = get_settings()
    async with get_sessionmaker()() as session:
        job = await IngestionJobRepository(session).get(job_id)
        if job is None or job.status in ("succeeded", "running"):
            return
        doc = await KnowledgeDocumentRepository(session).get(job.document_id)
        if doc is None:
            return
        doc_id, key, file_type, title, category = (
            doc.id,
            doc.storage_key,
            doc.file_type,
            doc.title,
            doc.category,
        )
        await IngestionJobRepository(session).update(
            job_id, status="running", stage="extracting", attempts=job.attempts + 1,
            started_at=datetime.now(UTC), finished_at=None, error="",
        )  # fmt: skip
        await KnowledgeDocumentRepository(session).update(doc_id, status="processing", error="")
        await session.commit()

    stage = "extracting"
    try:
        data = await get_storage().get(key)
        text = extract_text(file_type, data)
        stage = "chunking"
        await _stage(job_id, stage)
        chunks = chunk_article(to_article(doc_id, title, category, text))
        if not chunks:
            raise ExtractionError("The file produced no chunks.")
        stage = "embedding"
        await _stage(job_id, stage)
        embeddings = build_embeddings(settings)
        documents = await asyncio.to_thread(documents_from_chunks, chunks, embeddings, tenant)
        documents = [d for d in documents if drop_injected_chunks(d)]
        if not documents:
            raise ExtractionError("Every chunk was rejected by the safety filter.")
        for d in documents:
            d.metadata["url"] = f"/knowledge/documents/{doc_id}"
        stage = "indexing"
        await _stage(job_id, stage)
        store = get_vector_store(settings)
        old_ids = await _old_chunk_ids(doc_id)
        await store.add_documents(documents)
        stage = "verifying"
        await _stage(job_id, stage)
        await _verify(store, documents, tenant, doc_id)
        keep = {d.id for d in documents}
        stale = [i for i in old_ids if i not in keep]
        if stale:
            await store.delete(stale, tenant)
        async with get_sessionmaker()() as session:
            await DocumentChunkRepository(session).replace(
                doc_id,
                [
                    {"ordinal": c.index, "heading": c.heading[:300], "text": c.body}
                    for c in chunks
                    if f"{doc_id}#{c.index}" in keep
                ],
            )
            await KnowledgeDocumentRepository(session).update(
                doc_id,
                status="indexed",
                chunk_count=len(documents),
                extracted_text=text[:200_000],
                error="",
            )
            await IngestionJobRepository(session).update(
                job_id, status="succeeded", stage="done", finished_at=datetime.now(UTC)
            )
            await session.commit()
        await RedisRetrievalCache().invalidate(tenant)
        logger.info("document indexed", extra={"document_id": doc_id, "chunks": len(documents)})
    except ExtractionError as exc:
        await _fail(job_id, doc_id, stage, str(exc))
    except Exception as exc:  # noqa: BLE001 - one bad document must not stop the worker
        logger.error("ingestion failed", extra={"stage": stage, "error_type": type(exc).__name__})
        await _fail(
            job_id, doc_id, stage, f"The {stage} stage failed ({type(exc).__name__}). Retry it."
        )


async def _old_chunk_ids(doc_id: str) -> list[str]:
    async with get_sessionmaker()() as session:
        rows = await DocumentChunkRepository(session).for_document(doc_id)
    return [f"{doc_id}#{r.ordinal}" for r in rows]


async def _verify(store, documents: list[Document], tenant: str, doc_id: str) -> None:
    """Read the vectors back: a document is only `indexed` if the store returns its own chunk."""
    probe = documents[0]
    hits = await store.search(
        probe.vector, top_k=5, filters={"tenant": tenant, "article_id": doc_id}
    )
    if probe.id not in {h.document.id for h in hits}:
        raise RuntimeError("the vector store did not return the indexed chunk")


async def delete_document(session: AsyncSession, doc_id: str) -> None:
    tenant = current_tenant.get()
    docs = KnowledgeDocumentRepository(session)
    doc = await docs.get(doc_id)
    if doc is None:
        raise NotFound(doc_id)
    chunks = DocumentChunkRepository(session)
    ids = [f"{doc.id}#{c.ordinal}" for c in await chunks.for_document(doc.id)]
    if ids:
        await get_vector_store(get_settings()).delete(ids, tenant)
    key = doc.storage_key
    await chunks.delete_for_document(doc.id)
    await IngestionJobRepository(session).delete_for_document(doc.id)
    await docs.delete(doc.id)
    await session.commit()
    await get_storage().delete(key)
    await RedisRetrievalCache().invalidate(tenant)


async def reprocess(session: AsyncSession, doc_id: str) -> str:
    doc = await KnowledgeDocumentRepository(session).get(doc_id)
    if doc is None:
        raise NotFound(doc_id)
    if doc.status == "processing":
        raise NotRetryable("The document is being processed.")
    await KnowledgeDocumentRepository(session).update(doc_id, status="queued", error="")
    job = await IngestionJobRepository(session).add(document_id=doc_id)
    await session.commit()
    return job.id


async def retry_job(session: AsyncSession, job_id: str) -> str:
    job = await IngestionJobRepository(session).get(job_id)
    if job is None:
        raise NotFound(job_id)
    if job.status != "failed":
        raise NotRetryable("Only a failed job can be retried.")
    return await reprocess(session, job.document_id)


async def recover_stale_jobs(session: AsyncSession) -> int:
    """A job left `running` after a crash is marked failed so it can be retried."""
    stale = await IngestionJobRepository(session).stale_running(datetime.now(UTC) - STALE_AFTER)
    for job in stale:
        await IngestionJobRepository(session).update(
            job.id, status="failed", error="The worker stopped before this job finished. Retry it.",
            finished_at=datetime.now(UTC),
        )  # fmt: skip
        await KnowledgeDocumentRepository(session).update(job.document_id, status="failed")
    await session.commit()
    return len(stale)
