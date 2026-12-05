"""Knowledge routes (docs/design/06_API_CONTRACT.md, Knowledge base). HTTP only."""

from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
    status,
)
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import current_tenant, get_session
from app.core.security import Principal, get_current_user, require_role
from app.repositories.documents import (
    DocumentChunkRepository,
    IngestionJobRepository,
    KnowledgeDocumentRepository,
)
from app.schemas.knowledge import (
    Article,
    ArticleDetail,
    ChunkOut,
    DocumentCounts,
    DocumentDetail,
    DocumentOut,
    JobOut,
    KnowledgeConfig,
    KnowledgeOverview,
    Page,
    ReindexResponse,
    RetrievalHealth,
    RetryResponse,
    SearchRequest,
    SearchResponse,
    UploadResponse,
)
from app.services import ingestion_service, knowledge_service
from rag import chunking
from rag.extract import SUPPORTED
from rag.ingest import get_vector_store
from rag.retriever import CACHE_TTL_SECONDS

Session = Annotated[AsyncSession, Depends(get_session)]

router = APIRouter(
    prefix="/knowledge", tags=["knowledge"], dependencies=[Depends(get_current_user)]
)


@router.get("/articles", response_model=list[Article])
async def list_articles(search: str | None = None, category: str | None = None) -> list[Article]:
    return await knowledge_service.list_articles(search=search, category=category)


@router.get("/articles/{article_id}", response_model=ArticleDetail)
async def get_article(article_id: str) -> ArticleDetail:
    try:
        return await knowledge_service.get_article(article_id)
    except knowledge_service.ArticleNotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Article not found") from None


@router.post("/search", response_model=SearchResponse)
async def search(body: SearchRequest) -> SearchResponse:
    return await knowledge_service.search(body)


@router.post(
    "/reindex", response_model=ReindexResponse, dependencies=[Depends(require_role("admin"))]
)
async def reindex() -> ReindexResponse:
    return await knowledge_service.reindex()


def _doc_out(d) -> DocumentOut:
    return DocumentOut.model_validate(d, from_attributes=True)


def _job_out(j, title: str = "") -> JobOut:
    out = JobOut.model_validate(j, from_attributes=True)
    out.document_title = title
    return out


async def _titles(session: AsyncSession, ids: set[str]) -> dict[str, str]:
    repo = KnowledgeDocumentRepository(session)
    found = {i: await repo.get(i) for i in ids}
    return {i: d.title for i, d in found.items() if d is not None}


@router.get("/overview", response_model=KnowledgeOverview)
async def overview(session: Session) -> KnowledgeOverview:
    settings = get_settings()
    counts = await KnowledgeDocumentRepository(session).counts()
    docs, _ = await KnowledgeDocumentRepository(session).list_page(
        status="indexed", search=None, page=1, page_size=100
    )
    jobs, _ = await IngestionJobRepository(session).list_page(
        status=None, document_id=None, page=1, page_size=5
    )
    titles = await _titles(session, {j.document_id for j in jobs})
    articles = await knowledge_service.list_articles(search=None, category=None)
    store = get_vector_store(settings)
    return KnowledgeOverview(
        documents=DocumentCounts(
            total=sum(counts.values()),
            indexed=counts.get("indexed", 0),
            processing=counts.get("processing", 0),
            queued=counts.get("queued", 0),
            failed=counts.get("failed", 0),
        ),
        built_in_articles=len(articles),
        chunks_indexed=sum(d.chunk_count for d in docs),
        recent_jobs=[_job_out(j, titles.get(j.document_id, "")) for j in jobs],
        retrieval=RetrievalHealth(
            vector_store=settings.vector_store,
            vector_store_ok=await store.health(),
            embedding_provider=settings.embedding_provider,
            embedding_model=settings.embedding_model,
            embedding_dimensions=settings.embedding_dimensions,
        ),
    )


@router.get("/config", response_model=KnowledgeConfig)
async def config() -> KnowledgeConfig:
    s = get_settings()
    return KnowledgeConfig(
        embedding_provider=s.embedding_provider,
        embedding_model=s.embedding_model,
        embedding_dimensions=s.embedding_dimensions,
        vector_store=s.vector_store,
        collection=s.qdrant_collection,
        chunk_window=chunking.WINDOW,
        chunk_overlap=chunking.OVERLAP,
        max_upload_mb=s.max_upload_mb,
        supported_formats=list(SUPPORTED),
        worker_mode=s.worker_mode,
        cache_ttl_seconds=CACHE_TTL_SECONDS,
    )


@router.post(
    "/documents",
    response_model=UploadResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def upload_document(
    background: BackgroundTasks,
    session: Session,
    user: Annotated[Principal, Depends(require_role("agent"))],
    response: Response,
    file: Annotated[UploadFile, File()],
    category: Annotated[str | None, Form()] = None,
) -> UploadResponse:
    limit = get_settings().max_upload_mb * 1024 * 1024
    data = await file.read(limit + 1)  # never read more than the limit allows
    try:
        doc, job_id = await ingestion_service.submit_upload(
            session,
            filename=file.filename or "",
            data=data,
            category=category,
            actor=user.email or user.sub,
        )
    except ingestion_service.DuplicateDocument as exc:
        raise HTTPException(
            exc.status_code, detail=str(exc), headers={"X-Existing-Document": exc.existing_id}
        ) from None
    except ingestion_service.UploadRejected as exc:
        raise HTTPException(exc.status_code, detail=str(exc)) from None
    if not await ingestion_service.enqueue(job_id):
        background.add_task(ingestion_service.process_job, job_id, current_tenant.get())
    return UploadResponse(document=_doc_out(doc), job_id=job_id)


@router.get("/documents", response_model=Page[DocumentOut])
async def list_documents(
    session: Session,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    search: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Page[DocumentOut]:
    rows, total = await KnowledgeDocumentRepository(session).list_page(
        status=status_filter, search=search, page=page, page_size=page_size
    )
    return Page(items=[_doc_out(r) for r in rows], total=total, page=page, page_size=page_size)


@router.get("/documents/{document_id}", response_model=DocumentDetail)
async def get_document(document_id: str, session: Session) -> DocumentDetail:
    doc = await KnowledgeDocumentRepository(session).get(document_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Document not found")
    job = await IngestionJobRepository(session).latest_for(document_id)
    out = DocumentDetail.model_validate(doc, from_attributes=True)
    out.latest_job = _job_out(job, doc.title) if job else None
    return out


@router.get("/documents/{document_id}/chunks", response_model=list[ChunkOut])
async def document_chunks(document_id: str, session: Session) -> list[ChunkOut]:
    if await KnowledgeDocumentRepository(session).get(document_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Document not found")
    rows = await DocumentChunkRepository(session).for_document(document_id)
    return [ChunkOut.model_validate(r, from_attributes=True) for r in rows]


@router.delete(
    "/documents/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_role("admin"))],
)
async def delete_document(document_id: str, session: Session) -> Response:
    try:
        await ingestion_service.delete_document(session, document_id)
    except ingestion_service.NotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Document not found") from None
    return Response(status_code=status.HTTP_204_NO_CONTENT)


async def _requeue(job_id: str, background: BackgroundTasks) -> RetryResponse:
    if not await ingestion_service.enqueue(job_id):
        background.add_task(ingestion_service.process_job, job_id, current_tenant.get())
    return RetryResponse(job_id=job_id)


@router.post(
    "/documents/{document_id}/reprocess",
    response_model=RetryResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_role("agent"))],
)
async def reprocess_document(
    document_id: str, background: BackgroundTasks, session: Session
) -> RetryResponse:
    try:
        job_id = await ingestion_service.reprocess(session, document_id)
    except ingestion_service.NotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Document not found") from None
    except ingestion_service.NotRetryable as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from None
    return await _requeue(job_id, background)


@router.get("/jobs", response_model=Page[JobOut])
async def list_jobs(
    session: Session,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    document_id: str | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> Page[JobOut]:
    rows, total = await IngestionJobRepository(session).list_page(
        status=status_filter, document_id=document_id, page=page, page_size=page_size
    )
    titles = await _titles(session, {r.document_id for r in rows})
    return Page(
        items=[_job_out(r, titles.get(r.document_id, "")) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/jobs/{job_id}", response_model=JobOut)
async def get_job(job_id: str, session: Session) -> JobOut:
    job = await IngestionJobRepository(session).get(job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Job not found")
    titles = await _titles(session, {job.document_id})
    return _job_out(job, titles.get(job.document_id, ""))


@router.post(
    "/jobs/{job_id}/retry",
    response_model=RetryResponse,
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(require_role("agent"))],
)
async def retry_job(job_id: str, background: BackgroundTasks, session: Session) -> RetryResponse:
    try:
        new_id = await ingestion_service.retry_job(session, job_id)
    except ingestion_service.NotFound:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Job not found") from None
    except ingestion_service.NotRetryable as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc)) from None
    return await _requeue(new_id, background)
