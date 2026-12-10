#!/usr/bin/env bash
# Roll an environment back to an earlier image: rollback.sh <aws> <dev|staging|prod> <git-sha>
# It re-applies the saved var-file with image_tag set to a SHA that was already built and pushed.
set -euo pipefail

cloud="${1:?usage: rollback.sh <aws> <dev|staging|prod> <git-sha>}"
env="${2:?usage: rollback.sh <aws> <dev|staging|prod> <git-sha>}"
sha="${3:?usage: rollback.sh <aws> <dev|staging|prod> <git-sha>}"

case "$cloud" in aws) ;; *) echo "unknown cloud: $cloud" >&2; exit 2 ;; esac
case "$env" in dev | staging | prod) ;; *) echo "unknown environment: $env" >&2; exit 2 ;; esac

for name in TF_VAR_llm_api_key TF_VAR_jwt_secret TF_VAR_database_url TF_VAR_certificate_arn TF_VAR_public_url; do
  [ -n "${!name:-}" ] || { echo "refused: set $name in your terminal first (see deployment/README.md)" >&2; exit 4; }
done
# Show which account and region this will touch, and stop if it is not the expected one.
account="$(aws sts get-caller-identity --query Account --output text)"
echo "AWS account $account, region ${AWS_REGION:-${AWS_DEFAULT_REGION:-from the var-file}}"
if [ -n "${EXPECTED_AWS_ACCOUNT_ID:-}" ] && [ "$account" != "$EXPECTED_AWS_ACCOUNT_ID" ]; then
  echo "refused: signed in to account $account, expected $EXPECTED_AWS_ACCOUNT_ID" >&2
  exit 5
fi
root="$(cd "$(dirname "$0")/.." && pwd)"
tag="$sha"
# Refuse to plan a release whose images were never pushed (ECS would loop on a missing image).
for repo in backend frontend; do
  aws ecr describe-images --repository-name "cognidesk-$env-$repo" --image-ids "imageTag=$tag" \
    --region "${AWS_REGION:-${AWS_DEFAULT_REGION:-ap-south-1}}" >/dev/null 2>&1 \
    || { echo "refused: image cognidesk-$env-$repo:$tag is not in ECR; run build_and_push.sh first" >&2; exit 6; }
done
cd "$root/$cloud"
terraform init -input=false -backend-config=backend.hcl
terraform plan -input=false -var-file="../environments/$env.tfvars" -var "image_tag=$sha" -out=tfplan
read -r -p "Roll $cloud/$env back to $sha? Type yes: " answer
[ "$answer" = "yes" ] || { echo "not applied"; exit 1; }
terraform apply -input=false tfplan
