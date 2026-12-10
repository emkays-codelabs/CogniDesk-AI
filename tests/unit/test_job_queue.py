"""The worker split: runs are queued in Redis and a separate process executes them.

In-process mode (the default and the offline test mode) must queue nothing at all.
"""

import pytest

from app import worker
from app.core.config import get_settings
from app.core.redis import get_redis
from app.models.entities import DEMO_TENANT_ID
from app.services import job_queue


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    get_settings.cache_clear()
    get_redis.cache_clear()
    yield
    get_settings.cache_clear()
    get_redis.cache_clear()


def _queue_mode(monkeypatch):
    monkeypatch.setenv("WORKER_MODE", "queue")
    get_settings.cache_clear()


async def test_in_process_mode_queues_nothing():
    assert await job_queue.enqueue_start("run-1") is False
    assert await job_queue.enqueue_resume("run-1", "approved", None) is False
    assert await get_redis().llen(job_queue.QUEUE_KEY) == 0


async def test_queue_mode_round_trips_a_start_and_a_resume_in_order(monkeypatch):
    _queue_mode(monkeypatch)

    assert await job_queue.enqueue_start("run-1") is True
    assert await job_queue.enqueue_resume("run-1", "rejected", "timeout") is True

    assert await job_queue.dequeue(timeout=1) == {
        "tenant": DEMO_TENANT_ID,
        "kind": "start",
        "run_id": "run-1",
    }
    assert await job_queue.dequeue(timeout=1) == {
        "tenant": DEMO_TENANT_ID,
        "kind": "resume",
        "run_id": "run-1",
        "decision": "rejected",
        "note": "timeout",
    }
    assert await job_queue.dequeue(timeout=1) is None


async def test_the_worker_dispatches_each_kind_to_the_workflow_service(monkeypatch):
    _queue_mode(monkeypatch)
    calls = []

    async def fake_start(run_id):
        calls.append(("start", run_id))

    async def fake_resume(run_id, decision, note=None):
        calls.append(("resume", run_id, decision, note))

    monkeypatch.setattr("app.services.workflow_service.start_workflow", fake_start)
    monkeypatch.setattr("app.services.workflow_service.resume_workflow", fake_resume)
    await job_queue.enqueue_start("r1")
    await job_queue.enqueue_resume("r1", "approved", "ok")

    assert await worker.process_next(timeout=1) is True
    assert await worker.process_next(timeout=1) is True
    assert await worker.process_next(timeout=1) is False  # nothing left

    assert calls == [("start", "r1"), ("resume", "r1", "approved", "ok")]


async def test_a_job_that_raises_does_not_stop_the_worker(monkeypatch):
    _queue_mode(monkeypatch)

    async def boom(run_id):
        raise RuntimeError("boom")

    monkeypatch.setattr("app.services.workflow_service.start_workflow", boom)
    await job_queue.enqueue_start("r1")

    assert await worker.process_next(timeout=1) is True


async def test_an_unknown_job_kind_is_dropped_not_executed(monkeypatch):
    _queue_mode(monkeypatch)
    await get_redis().lpush(
        job_queue.QUEUE_KEY, f'{{"kind": "format_disk", "tenant": "{DEMO_TENANT_ID}"}}'
    )

    assert await worker.process_next(timeout=1) is True


async def test_a_redis_read_timeout_while_waiting_means_an_empty_queue(monkeypatch):
    from redis.exceptions import TimeoutError as RedisTimeout

    class Stub:
        async def brpop(self, *_a, **_k):
            raise RedisTimeout("Timeout reading from redis:6379")

    monkeypatch.setattr(job_queue, "get_redis", lambda: Stub())
    assert await job_queue.dequeue(timeout=0.01) is None


OTHER_TENANT = "11111111-1111-4111-8111-111111111111"


async def test_a_job_runs_as_the_tenant_that_queued_it_and_the_next_job_does_not_inherit_it(
    monkeypatch,
):
    from app.core.database import current_tenant

    _queue_mode(monkeypatch)
    seen = []

    async def fake_start(run_id):
        seen.append((run_id, current_tenant.get()))

    monkeypatch.setattr("app.services.workflow_service.start_workflow", fake_start)
    token = current_tenant.set(OTHER_TENANT)
    try:
        await job_queue.enqueue_start("r-other")
    finally:
        current_tenant.reset(token)
    await job_queue.enqueue_start("r-demo")

    await worker.process_next(timeout=1)
    await worker.process_next(timeout=1)

    assert seen == [("r-other", OTHER_TENANT), ("r-demo", DEMO_TENANT_ID)]
    assert current_tenant.get() == DEMO_TENANT_ID


@pytest.mark.parametrize("tenant", ['"not-a-uuid"', "null", '""'])
async def test_a_job_without_a_valid_tenant_is_dropped_not_run_as_a_default_tenant(
    monkeypatch, tenant
):
    _queue_mode(monkeypatch)
    ran = []

    async def fake_start(run_id):
        ran.append(run_id)

    monkeypatch.setattr("app.services.workflow_service.start_workflow", fake_start)
    await get_redis().lpush(
        job_queue.QUEUE_KEY, f'{{"kind": "start", "run_id": "r1", "tenant": {tenant}}}'
    )
    await get_redis().lpush(job_queue.QUEUE_KEY, '{"kind": "start", "run_id": "r2"}')

    assert await worker.process_next(timeout=1) is True
    assert await worker.process_next(timeout=1) is True

    assert ran == []
