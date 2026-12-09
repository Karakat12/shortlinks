#!/usr/bin/env bash
# Образдарды сканерлеу (Trivy) және SBOM жасау (Syft, CycloneDX).
# Қолданылуы: TAG=1.0.0 ./scripts/scan.sh   → нәтижелер reports/ каталогында
set -euo pipefail
TAG="${TAG:-1.0.0}"
OUT="${OUT:-reports}"
mkdir -p "$OUT/sbom"
IMAGES=(
  "local/shortlinks-app:${TAG}"
  "local/shortlinks-nginx:${TAG}"
  "${POSTGRES_IMAGE:-postgres:16-alpine}"
  "${REDIS_IMAGE:-redis:7.4-alpine}"
)
{
  echo "| Образ | Көлемі | CRITICAL | HIGH |"
  echo "|---|---|---|---|"
} > "$OUT/summary.md"
for img in "${IMAGES[@]}"; do
  name=$(echo "$img" | tr '/:' '__')
  docker image inspect "$img" >/dev/null 2>&1 || docker pull "$img"
  trivy image --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed=false \
        --format table --output "$OUT/trivy_${name}.txt" "$img"
  trivy image --scanners vuln --format json --output "$OUT/trivy_${name}.json" "$img"
  syft "$img" -o "cyclonedx-json=$OUT/sbom/${name}.cdx.json"
  size=$(docker image inspect "$img" --format '{{.Size}}' | awk '{printf "%.1f MB", $1/1000/1000}')
  crit=$(jq '[.Results[]?.Vulnerabilities[]? | select(.Severity=="CRITICAL")] | length' "$OUT/trivy_${name}.json")
  high=$(jq '[.Results[]?.Vulnerabilities[]? | select(.Severity=="HIGH")] | length' "$OUT/trivy_${name}.json")
  echo "| \`$img\` | $size | $crit | $high |" >> "$OUT/summary.md"
done
# Dockerfile, Compose және K8s манифесттеріндегі қате конфигурацияларды тексеру
trivy config --severity MEDIUM,HIGH,CRITICAL --output "$OUT/trivy_config.txt" .
cat "$OUT/summary.md"
