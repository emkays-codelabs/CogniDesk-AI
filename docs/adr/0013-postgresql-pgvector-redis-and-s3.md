# ADR-0013: PostgreSQL with pgvector, Redis and S3

## Status

Accepted (built 2026-12-08). Supersedes 0006 and the store choice in 0005. The cloud database part is changed by [0015](0015-supabase-postgresql-as-the-cloud-database.md).

## Context

The demo ran on SQLite, an in-process Redis imitation and Qdrant, so what was tested was not what would ship.
The owner chose one database and one deployment target, AWS.

## Decision

Data, vectors (pgvector) and workflow checkpoints live in PostgreSQL; cache and queue in Redis. Alembic builds
the schema, and row-level security is enforced for application sessions. Locally these run in Docker. On AWS they
are RDS and ElastiCache, uploaded originals go to S3, and the services run on ECS Fargate.

## Consequences

- One fewer service to run, and tests use the same engines as production.
- Tests now need Docker (`make test-services`).
- Vector search is exact, which suits a small knowledge base; a large one needs an index.
- The vector and checkpoint tables have no row-level security policy.
- The AWS resources and the S3 adapter have not been run against a real account.
