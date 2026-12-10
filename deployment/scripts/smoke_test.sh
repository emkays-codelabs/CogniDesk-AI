#!/usr/bin/env bash
# Smoke test against a running stack: BASE_URL=http://localhost:8000 smoke_test.sh
# Checks liveness, readiness, the OpenAPI document and a demo login. Exits non-zero on the first failure.
# EXPECT_DEMO_LOGIN=refused (the cloud) turns a working demo login into a failure.
set -euo pipefail

base="${BASE_URL:-http://localhost:8000}"
CURL=(curl -fsS --retry 5 --retry-delay 5 --retry-all-errors --max-time 20)
# Before DNS points at the load balancer, ALB_DNS=<load balancer address> sends the requests there while
# keeping the real host name, so the certificate is still checked against it.
if [ -n "${ALB_DNS:-}" ]; then
  host="${base#https://}"; host="${host%%/*}"
  CURL+=(--connect-to "$host:443:$ALB_DNS:443")
fi
fail() { echo "FAIL: $1" >&2; exit 1; }

"${CURL[@]}" "$base/health/live" >/dev/null || fail "$base/health/live"
echo "ok  /health/live"

ready="$("${CURL[@]}" "$base/health/ready")" || fail "$base/health/ready"
echo "ok  /health/ready  $ready"

"${CURL[@]}" "$base/openapi.json" | grep -q '"/api/v1/tickets"' || fail "openapi lacks /api/v1/tickets"
echo "ok  /openapi.json lists the ticket routes"

if curl -fsS --max-time 20 -X POST "$base/api/v1/auth/demo-login" -H 'content-type: application/json' \
  -d '{"email":"sam.agent@cognidesk.demo"}' | grep -q access_token; then
  [ "${EXPECT_DEMO_LOGIN:-}" = "refused" ] && fail "demo login works but must be refused here"
  echo "ok  demo login"
else
  echo "ok  demo login is refused (DEMO_MODE is off)"
fi
# With SMOKE_EMAIL and SMOKE_PASSWORD set, sign in and read through the database and the vector store.
if [ -n "${SMOKE_EMAIL:-}" ] && [ -n "${SMOKE_PASSWORD:-}" ]; then
  body="$(python3 -c 'import json,os;print(json.dumps({"email":os.environ["SMOKE_EMAIL"],"password":os.environ["SMOKE_PASSWORD"]}))')"
  token="$("${CURL[@]}" -X POST "$base/api/v1/auth/login" -H 'content-type: application/json' -d "$body" \
    | python3 -c 'import json,sys;print(json.load(sys.stdin)["access_token"])')" || fail "password login"
  echo "ok  password login"
  "${CURL[@]}" "$base/api/v1/dashboard/summary" -H "authorization: Bearer $token" >/dev/null || fail "dashboard (database)"
  echo "ok  dashboard summary (database reachable)"
  "${CURL[@]}" -X POST "$base/api/v1/knowledge/search" -H "authorization: Bearer $token" -H 'content-type: application/json' \
    -d '{"query":"reset password","top_k":3}' >/dev/null || fail "knowledge search (vector store)"
  echo "ok  knowledge search (vector store reachable)"
fi
echo "smoke test passed against $base"
