#!/usr/bin/env bash
# Build both images tagged with the git SHA and push them to ECR:
#   NEXT_PUBLIC_API_URL=https://api.example.com build_and_push.sh aws <dev|staging|prod> <registry-host>
# <registry-host> is <account>.dkr.ecr.<region>.amazonaws.com. The repository names match deployment/aws.
# The tag is always the full commit, so the artifact that was tested is the artifact that ships.
set -euo pipefail

usage="usage: build_and_push.sh aws <dev|staging|prod> <registry-host>"
cloud="${1:?$usage}"
env="${2:?$usage}"
registry="${3:?$usage}"
api_url="${NEXT_PUBLIC_API_URL:?set NEXT_PUBLIC_API_URL, it is built into the frontend image}"

case "$cloud" in aws) ;; *) echo "unknown cloud: $cloud" >&2; exit 2 ;; esac
case "$env" in dev | staging | prod) ;; *) echo "unknown environment: $env" >&2; exit 2 ;; esac

if [ -n "$(git status --porcelain)" ]; then
  echo "refused: the working tree has uncommitted changes, so the SHA would not describe the image" >&2
  exit 3
fi
sha="$(git rev-parse HEAD)"
region="$(echo "$registry" | cut -d. -f4)"
backend="$registry/cognidesk-$env-backend:$sha"
frontend="$registry/cognidesk-$env-frontend:$sha"

caller="$(aws sts get-caller-identity --query Account --output text)"
[ "$caller" = "$(echo "$registry" | cut -d. -f1)" ] \
  || { echo "refused: signed in to account $caller, but the registry belongs to $(echo "$registry" | cut -d. -f1)" >&2; exit 5; }

aws ecr get-login-password --region "$region" | docker login --username AWS --password-stdin "$registry"
docker build --platform linux/amd64 -f backend/Dockerfile -t "$backend" .
docker build --platform linux/amd64 -f frontend/Dockerfile --build-arg "NEXT_PUBLIC_API_URL=$api_url" -t "$frontend" frontend
docker push "$backend"
docker push "$frontend"
echo "pushed $env images tagged $sha"
