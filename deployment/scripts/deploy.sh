#!/usr/bin/env bash
# Plan and apply one cloud and environment: deploy.sh <aws> <dev|staging|prod> [--auto-approve]
# --auto-approve is refused for staging and prod. Secrets come from TF_VAR_* variables only.
# Deploys the image tagged IMAGE_TAG, by default the current commit.
set -euo pipefail

cloud="${1:?usage: deploy.sh <aws> <dev|staging|prod> [--auto-approve]}"
env="${2:?usage: deploy.sh <aws> <dev|staging|prod> [--auto-approve]}"
flag="${3:-}"

case "$cloud" in aws) ;; *) echo "unknown cloud: $cloud" >&2; exit 2 ;; esac
case "$env" in dev | staging | prod) ;; *) echo "unknown environment: $env" >&2; exit 2 ;; esac

if [ "$flag" = "--auto-approve" ] && [ "$env" != "dev" ]; then
  echo "refused: --auto-approve is only allowed for dev, not $env" >&2
  exit 3
fi

for name in TF_VAR_llm_api_key TF_VAR_jwt_secret TF_VAR_database_url TF_VAR_certificate_arn TF_VAR_public_url; do
  [ -n "${!name:-}" ] || { echo "refused: set $name in your terminal first (see deployment/README.md)" >&2; exit 4; }
done
case "$TF_VAR_database_url" in *:6543*) echo "refused: use the Supabase session pooler (port 5432), not the transaction pooler" >&2; exit 4 ;; esac
# Show which account and region this will touch, and stop if it is not the expected one.
account="$(aws sts get-caller-identity --query Account --output text)"
echo "AWS account $account, region ${AWS_REGION:-${AWS_DEFAULT_REGION:-from the var-file}}"
if [ -n "${EXPECTED_AWS_ACCOUNT_ID:-}" ] && [ "$account" != "$EXPECTED_AWS_ACCOUNT_ID" ]; then
  echo "refused: signed in to account $account, expected $EXPECTED_AWS_ACCOUNT_ID" >&2
  exit 5
fi
"$(dirname "$0")/preflight.sh"
root="$(cd "$(dirname "$0")/.." && pwd)"
tag="${IMAGE_TAG:-$(git -C "$root" rev-parse HEAD)}"
# Refuse to plan a release whose images were never pushed (ECS would loop on a missing image).
for repo in backend frontend; do
  aws ecr describe-images --repository-name "cognidesk-$env-$repo" --image-ids "imageTag=$tag" \
    --region "${AWS_REGION:-${AWS_DEFAULT_REGION:-ap-south-1}}" >/dev/null 2>&1 \
    || { echo "refused: image cognidesk-$env-$repo:$tag is not in ECR; run build_and_push.sh first" >&2; exit 6; }
done
cd "$root/$cloud"
terraform init -input=false -backend-config=backend.hcl
terraform plan -input=false -var-file="../environments/$env.tfvars" -var "image_tag=$tag" -out=tfplan

# Migrate once, from the image being released, before the services change (they only verify the schema).
migrate() {
  local region registry
  region="${AWS_REGION:-${AWS_DEFAULT_REGION:-ap-south-1}}"
  registry="$account.dkr.ecr.$region.amazonaws.com"
  DATABASE_URL="$TF_VAR_database_url" JWT_SECRET="$TF_VAR_jwt_secret" IMAGE_TAG="$tag" \
    "$root/scripts/migrate.sh" "$cloud" "$env" "$registry"
}

if [ "$flag" = "--auto-approve" ]; then
  migrate
  terraform apply -input=false tfplan
else
  read -r -p "Apply this plan to $cloud/$env? Type yes: " answer
  [ "$answer" = "yes" ] || { echo "not applied"; exit 1; }
  migrate
  terraform apply -input=false tfplan
fi
