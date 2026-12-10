#!/usr/bin/env bash
# Migrate the database once, from the image about to be released: migrate.sh <aws> <dev|staging|prod> <registry-host>
# Needs DATABASE_URL and JWT_SECRET in the environment (the same values the services get). The services run
# with RUN_MIGRATIONS=false and refuse to start on a database that is behind, so this runs before they change.
# Migrations are additive (CLAUDE.md 18, rule 12), so an older image still runs against the migrated schema.
set -euo pipefail

usage="usage: migrate.sh aws <dev|staging|prod> <registry-host>"
cloud="${1:?$usage}"
env="${2:?$usage}"
registry="${3:?$usage}"

case "$cloud" in aws) ;; *) echo "unknown cloud: $cloud" >&2; exit 2 ;; esac
case "$env" in dev | staging | prod) ;; *) echo "unknown environment: $env" >&2; exit 2 ;; esac
for name in DATABASE_URL JWT_SECRET; do
  [ -n "${!name:-}" ] || { echo "refused: set $name first" >&2; exit 4; }
done
case "$DATABASE_URL" in *:6543*) echo "refused: use the session pooler (port 5432), not 6543" >&2; exit 4 ;; esac

root="$(cd "$(dirname "$0")/../.." && pwd)"
tag="${IMAGE_TAG:-$(git -C "$root" rev-parse HEAD)}"
image="$registry/cognidesk-$env-backend:$tag"
region="$(echo "$registry" | cut -d. -f4)"

aws ecr get-login-password --region "$region" | docker login --username AWS --password-stdin "$registry"
# -e NAME without a value copies it from this shell, so the secrets never appear on a command line.
docker run --rm -e DATABASE_URL -e JWT_SECRET -e ENVIRONMENT="$env" -e DEMO_MODE=false -e RUN_MIGRATIONS=true \
  "$image" python -m app.migrate
