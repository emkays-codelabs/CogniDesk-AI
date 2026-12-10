"""The workflow worker: `python -m app.worker`. Runs the jobs the API queued in Redis.

Does: pop one job at a time and call `workflow_service.start_workflow` or `resume_workflow`, which
already catch their own failures and record them on the run. A job that still raises, or one of an
unknown kind, is logged and dropped so one bad job never stops the worker.
Must NOT: be imported by the API's request path, or run anything but the two known job kinds.
"""

import asyncio
import logging
import uuid

from app.core.config import get_settings
from app.core.database import current_tenant, dispose_engine, ensure_schema, get_sessionmaker
from app.core.logging import setup_logging
from app.services import ingestion_service, job_queue, workflow_service

logger = logging.getLogger(__name__)


async def process_next(timeout: float = 5) -> bool:
    """Run one queued job. False when the queue was empty."""
    job = await job_queue.dequeue(timeout=timeout)
    if job is None:
        return False
    kind = job.get("kind")
    try:
        # Fail closed: a job with no valid tenant is dropped, never run as some default tenant.
        tenant = str(uuid.UUID(str(job.get("tenant"))))
    except ValueError:
        logger.error("job without a valid tenant dropped", extra={"kind": str(kind)[:40]})
        return True
    # Bound to this job only, so one job's tenant never carries into the next one the worker pops.
    token = current_tenant.set(tenant)
    try:
        if kind == "ingest":
            await ingestion_service.process_job(job["job_id"], job.get("tenant"))
        elif kind == "start":
            await workflow_service.start_workflow(job["run_id"])
        elif kind == "resume":
            await workflow_service.resume_workflow(job["run_id"], job["decision"], job.get("note"))
        else:
            logger.error("unknown job dropped", extra={"kind": str(kind)[:40]})
    except Exception as exc:  # noqa: BLE001 - one bad job must not stop the worker
        logger.error("job failed", extra={"kind": str(kind)[:40], "error_type": type(exc).__name__})
    finally:
        current_tenant.reset(token)
    return True


async def main() -> None:
    setup_logging()
    settings = get_settings()
    if settings.worker_mode != "queue":
        logger.warning("WORKER_MODE is not 'queue': the API runs workflows itself; nothing to do")
    await ensure_schema()
    try:
        async with get_sessionmaker()() as session:
            recovered = await ingestion_service.recover_stale_jobs(session)
        if recovered:
            logger.warning(
                "ingestion jobs left running were marked failed", extra={"count": recovered}
            )
    except Exception as exc:  # noqa: BLE001 - recovery must not stop the worker from starting
        logger.error("stale job recovery failed", extra={"error_type": type(exc).__name__})
    logger.info("worker started")
    try:
        while True:
            await process_next()
    finally:
        await dispose_engine()


if __name__ == "__main__":
    asyncio.run(main())
