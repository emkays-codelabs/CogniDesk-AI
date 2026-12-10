# ADR-0015: Supabase PostgreSQL as the cloud database

## Status

Accepted (2026-12-10). Changes the cloud database in 0013 from RDS to Supabase. Written, validated and not yet deployed.

## Context

The owner chose Supabase for the cloud database. Compute, cache and files stay on AWS.

## Decision

The cloud database is Supabase PostgreSQL with pgvector. Terraform no longer creates RDS; it takes the connection string as
`TF_VAR_database_url` and stores it in Secrets Manager. The string uses `?sslmode=require`, which the application translates for its
asyncpg driver. The **session pooler** (port 5432) is used: it works over IPv4, while Supabase's direct connection is IPv6 only and the Fargate tasks have no IPv6. The transaction pooler (port 6543) is refused, because the checkpointer and
vector store use psycopg. Sign-in stays the app's own (0014), documents stay on S3, and Redis stays on ElastiCache.

## Consequences

- No database to size, back up or patch in AWS, and one fewer security group.
- The database sits outside the AWS network and is reached over the internet with TLS, so the Supabase project's network restrictions matter.
- Running tasks have no database firewall rule; the secret is the only gate.
- The tenant-isolation role (`cognidesk_rls`) is created by migration 0002, which needs a role that may create roles; the default `postgres` user can.
- Supabase's Data API publishes the `public` schema to the `anon` and `authenticated` roles. Migration `0004` revokes those grants (a no-op where the roles do not exist), and the Data API should also be switched off for the project.
- Session mode has a connection cap set by the Supabase plan; keep `desired_count` and pool sizes within it.
- `scripts/check_database.py` runs the privileged steps (extension, role creation and grant, `SET LOCAL ROLE`) in a rolled-back transaction. It passed against a local Postgres 16 as a non-superuser that can create roles; the extension must be enabled once in the Supabase dashboard, because a non-superuser cannot create it on a stock server.
- Not run against a real Supabase project: the extension, migrations and row-level security there are untested.
