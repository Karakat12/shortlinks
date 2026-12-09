#!/usr/bin/env bash
# Іске қосылған сервисті тексеру: BASE=http://localhost:8080 ./scripts/smoke.sh
set -euo pipefail
BASE="${BASE:-http://localhost:8080}"
echo "== POST /api/links"
resp=$(curl -fsS -X POST "$BASE/api/links" -H 'content-type: application/json' \
       -d '{"url":"https://satbayev.university"}')
echo "$resp"
code=$(echo "$resp" | sed -E 's/.*"code":"([^"]+)".*/\1/')
echo "== GET /r/$code (3 рет)"
for i in 1 2 3; do curl -s -o /dev/null -w "%{http_code} -> %{redirect_url}\n" "$BASE/r/$code"; done
echo "== GET /api/links/$code"
curl -fsS "$BASE/api/links/$code"; echo
echo "== /metrics сыртқа жабық болуы тиіс (404 күтіледі)"
curl -s -o /dev/null -w "%{http_code}\n" "$BASE/metrics"
