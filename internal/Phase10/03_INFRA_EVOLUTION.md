# Phase 10: infrastructure design evolution

> **Status:** implemented. Phase 10 adds no container. It adds a checkpoint store and a background-execution model to the backend.

## A. Overview

The workflow runs inside the backend process. Its state lives in `workflow_runs` (SQLite or Postgres) and its checkpoints in a separate SQLite file.

## B. Initial design

The containers from earlier phases (a Postgres container joined on 2026-11-27), with `backend-data` mounted at `/app/data` for the checkpoint file.

## C. Evolution

`CHECKPOINT_DB_PATH` selects the checkpointer: `:memory:` uses `InMemorySaver` (tests), a file path uses `AsyncSqliteSaver`. The default `./data/checkpoints.db` sits on the existing `backend-data` volume, so paused runs survive a container restart.

## D. Docker

The backend image already contains `agents/`. No new COPY line or package.

## E. Networking

None added. The user interface (UI) polls the backend over the same Representational State Transfer (REST) port.

## F. Wiring

`BackgroundTasks` start a run after the 202 response. Resume goes through `workflow_service.resume_workflow` from the approval route.

**Updated 2026-12-05.** That is still the default (`WORKER_MODE=inprocess`: the tests and the offline demo). With `WORKER_MODE=queue` the API instead pushes a start or resume job onto a Redis list (`backend/app/services/job_queue.py`) and returns at once, and a separate process (`python -m app.worker`, a `worker` service in `docker-compose.yml`) pops the jobs and calls the same two service functions. The two processes share the workflow checkpoints through the `backend-data` volume. A queued job is lost if Redis loses it; a run still marked `running` after 15 minutes is treated as dead. Run in the Docker stack on 2026-12-05: queued by the API, paused for approval by the worker, resumed by the worker after an approval, one refund executed.

## G. Lifecycle commands

`BACKEND_PORT=18000 docker compose up --build -d backend`, then `POST /api/v1/tickets/{id}/run` and `GET /api/v1/tickets/{id}/workflow`.

## H. Environment variables

`CHECKPOINT_DB_PATH` only; it was already in the list.

## I. Persistent storage

`backend-data` holds the application database and the checkpoint file. Deleting the volume loses paused runs.

## J. Health and resilience

Because state is saved after every node, a restart leaves a visible `running` run that must be re-run by a person. This is a known gap.

## K. Observability

`GET /tickets/{id}/events` returns node, tool and model events with duration and tokens; JavaScript Object Notation (JSON) logs carry `workflow_id`.

## L. Final architecture

Unchanged container set; one more file on the data volume.

## M. Verification

Run: the workflow tests offline, and a real run in Docker on the Euron model. Not run: a restart mid-run, Postgres.
