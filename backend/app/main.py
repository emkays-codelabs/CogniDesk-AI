import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.agents import router as agents_router
from app.api.analytics import router as analytics_router
from app.api.approvals import router as approvals_router
from app.api.audit import router as audit_router
from app.api.auth import router as auth_router
from app.api.customers import router as customers_router
from app.api.dashboard import router as dashboard_router
from app.api.health import router as health_router
from app.api.knowledge import router as knowledge_router
from app.api.mcp import router as mcp_router
from app.api.policies import router as policies_router
from app.api.settings import router as settings_router
from app.api.tickets import router as tickets_router
from app.api.workflow import router as workflow_router
from app.core.config import get_settings, redact_url
from app.core.database import SchemaNotCurrent, dispose_engine, ensure_schema, get_sessionmaker
from app.core.logging import setup_logging
from app.middleware.audit import AuditMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.request_id import HEADER as REQUEST_ID_HEADER
from app.middleware.request_id import RequestIdMiddleware
from app.services import approval_service
from app.services.knowledge_service import index_knowledge_base
from app.services.seed_service import bootstrap_demo_data
from rag.ingest import get_vector_store

logger = logging.getLogger(__name__)

APPROVAL_SWEEP_SECONDS = 60


async def _sweep_expired_approvals(interval: float = APPROVAL_SWEEP_SECONDS) -> None:
    """FR-24: look for approvals nobody decided; each one expires and its run escalates."""
    while True:
        await asyncio.sleep(interval)
        try:
            async with get_sessionmaker()() as session:
                expired = await approval_service.expire_overdue(session)
            if expired:
                logger.info("approvals expired", extra={"count": expired})
        except Exception as exc:  # noqa: BLE001 - the sweep must outlive one bad pass
            logger.error("approval sweep failed", extra={"error_type": type(exc).__name__})


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    try:
        await ensure_schema()
        await bootstrap_demo_data()
    except SchemaNotCurrent:
        raise  # a build that cannot use the schema must not start: ECS then rolls the release back
    except Exception as exc:
        # Log the class and a redacted URL only: SQLAlchemy messages can echo the URL, and a bad
        # database must still let /health/ready report `degraded` instead of failing startup.
        logger.error(
            "database startup failed",
            extra={
                "error_type": type(exc).__name__,
                "database_url": redact_url(get_settings().database_url),
            },
        )
    await _index_knowledge()
    sweeper = asyncio.create_task(_sweep_expired_approvals())
    yield
    sweeper.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await sweeper
    await dispose_engine()


async def _index_knowledge() -> None:
    """Index the articles so search works at once; in-memory store only, never fatal."""
    settings = get_settings()
    try:
        # A persistent store keeps its vectors across restarts: fill it only when it is empty.
        if settings.vector_store != "memory" and await get_vector_store(settings).count() > 0:
            return
        result = await index_knowledge_base()
        logger.info(
            "knowledge indexed", extra={"articles": result.articles, "chunks": result.chunks}
        )
    except Exception as exc:
        logger.error("knowledge indexing failed", extra={"error_type": type(exc).__name__})


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging()

    app = FastAPI(title="CogniDesk AI API", version=__version__, lifespan=lifespan)
    app.include_router(health_router)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(tickets_router, prefix="/api/v1")
    app.include_router(workflow_router, prefix="/api/v1")
    app.include_router(approvals_router, prefix="/api/v1")
    app.include_router(analytics_router, prefix="/api/v1")
    app.include_router(agents_router, prefix="/api/v1")
    app.include_router(customers_router, prefix="/api/v1")
    app.include_router(dashboard_router, prefix="/api/v1")
    app.include_router(audit_router, prefix="/api/v1")
    app.include_router(settings_router, prefix="/api/v1")
    app.include_router(knowledge_router, prefix="/api/v1")
    app.include_router(mcp_router, prefix="/api/v1")
    app.include_router(policies_router, prefix="/api/v1")

    # add_middleware wraps outward, so the last one added is outermost. Target order, outermost
    # first, is CORS -> RequestId -> RateLimit -> Audit (N6). A 429 therefore still carries the
    # request id and CORS headers, and the audit row sees the id RequestId already bound.
    app.add_middleware(AuditMiddleware)
    app.add_middleware(
        RateLimitMiddleware,
        limit=settings.rate_limit_per_minute,
        trusted_proxy_hops=settings.trusted_proxy_hops,
    )
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[REQUEST_ID_HEADER, "X-Existing-Document"],
    )
    return app


app = create_app()
