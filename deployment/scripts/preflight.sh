#!/usr/bin/env bash
# Check the certificate and the public address before anything is built or planned: preflight.sh
# Needs TF_VAR_certificate_arn and TF_VAR_public_url, and AWS credentials that may call acm:DescribeCertificate.
# The certificate must be in the load balancer's region, issued (DNS validation finished) and cover the host name.
set -euo pipefail

arn="${TF_VAR_certificate_arn:?set TF_VAR_certificate_arn}"
url="${TF_VAR_public_url:?set TF_VAR_public_url}"
case "$url" in https://*) ;; *) echo "refused: TF_VAR_public_url must start with https://" >&2; exit 4 ;; esac
host="${url#https://}"
host="${host%%/*}"
host="${host%%:*}"

# arn:aws:acm:<region>:<account>:certificate/<id>
IFS=: read -r _ _ service region _ <<<"$arn"
[ "$service" = "acm" ] || { echo "refused: $arn is not an ACM certificate" >&2; exit 4; }
if [ -n "${AWS_REGION:-}" ] && [ "$AWS_REGION" != "$region" ]; then
  echo "refused: the certificate is in $region but the deployment region is $AWS_REGION" >&2
  exit 4
fi

status="$(aws acm describe-certificate --certificate-arn "$arn" --region "$region" --query Certificate.Status --output text)"
if [ "$status" != "ISSUED" ]; then
  echo "refused: the certificate is $status, not ISSUED. Add the DNS validation record ACM shows for it, wait until it is issued, then retry." >&2
  exit 4
fi

names="$(aws acm describe-certificate --certificate-arn "$arn" --region "$region" --query Certificate.SubjectAlternativeNames --output text)"
covered=no
for name in $names; do
  case "$name" in
    "$host") covered=yes ;;
    \*.*) # a wildcard covers exactly one more label
      suffix="${name#\*.}"
      [ "${host#*.}" = "$suffix" ] && [ "${host%%.*}" != "" ] && covered=yes ;;
  esac
done
if [ "$covered" != yes ]; then
  echo "refused: the certificate covers [$names] but not $host" >&2
  exit 4
fi
echo "ok  certificate is issued in $region and covers $host"
