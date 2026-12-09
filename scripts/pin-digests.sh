#!/usr/bin/env bash
# Тег саясаты: тегті digest-пен бекіту. Нәтиже .env файлына жазылады (Compose оқиды).
set -euo pipefail
pin() { local ref="$1"; local d
  d=$(docker buildx imagetools inspect "$ref" --format '{{json .Manifest}}' | jq -r .digest)
  echo "${ref}@${d}"; }
{
  echo "POSTGRES_IMAGE=$(pin postgres:16-alpine)"
  echo "REDIS_IMAGE=$(pin redis:7.4-alpine)"
  echo "PROMETHEUS_IMAGE=$(pin prom/prometheus:v3.1.0)"
  echo "GRAFANA_IMAGE=$(pin grafana/grafana:11.4.0)"
} | tee .env
echo "Dockerfile ARG үшін: --build-arg PYTHON_IMAGE=$(pin python:3.12-slim-bookworm)"
