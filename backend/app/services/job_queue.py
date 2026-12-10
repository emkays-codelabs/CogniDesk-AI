"""A small Redis job queue that separates the API from the process that runs workflows.

Does: `enqueue_start` and `enqueue_resume` push a job when `WORKER_MODE=queue` and return True; in
the default `inprocess` mode they push nothing and return False, so the caller runs the job itself
(the offline tests and the single-container demo). `dequeue` is the worker's blocking pop.
Must NOT: run a workflow (the worker does, through `workflow_service`) or hold any agent rule.
A queued job is lost if Redis loses it; a run left `running` is treated as dead after
`RUN_STALE_AFTER`, so the ticket can be run again.
"""

import json
import logging
from typing import Any

from redis.exceptions import TimeoutError as RedisTimeout

from app.core.config import get_settings
from app.core.database import current_tenant
from app.core.redis import get_redis

logger = logging.getLogger(__name__)

QUEUE_KEY = "cognidesk:jobs"


def queue_mode() -> bool:
    return get_settings().worker_mode == "queue"


async def _push(job: dict[str, Any]) -> bool:
    if not queue_mode():
        return False
    # Every job names the tenant it runs for, so the worker never falls back to a default one.
    job = {"tenant": current_tenant.get(), **job}
    await get_redis().lpush(QUEUE_KEY, json.dumps(job))
    logger.info("job queued", extra={"kind": job["kind"], "run_id": job.get("run_id")})
    return True


async def enqueue_start(run_id: str) -> bool:
    return await _push({"kind": "start", "run_id": run_id})


async def enqueue_resume(run_id: str, decision: str, note: str | None) -> bool:
    return await _push({"kind": "resume", "run_id": run_id, "decision": decision, "note": note})


async def enqueue_ingest(job_id: str, tenant: str) -> bool:
    return await _push({"kind": "ingest", "job_id": job_id, "tenant": tenant})


async def dequeue(timeout: float = 5) -> dict[str, Any] | None:
    """Wait up to `timeout` seconds for the oldest job; None when the queue stayed empty."""
    try:
        item = await get_redis().brpop([QUEUE_KEY], timeout=timeout)
    except RedisTimeout:
        # redis-py 8 can raise at the same moment the server's block ends: that is an empty queue.
        return None
    if item is None:
        return None
    return json.loads(item[1])
