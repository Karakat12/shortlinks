# shortlinks — контейнерленген қысқа сілтемелер сервисі

СӨЖ №2, «Виртуализация және контейнерлеу жүйелері». Төрт компонентті сервис:

| Компонент | Рөлі | Образ |
|---|---|---|
| **nginx** | кері прокси, жалғыз сыртқы кіру нүктесі, rate limit | `local/shortlinks-nginx` (`nginxinc/nginx-unprivileged:1.27-alpine` негізінде) |
| **app** | FastAPI қолданбасы: сілтеме құру, бағыттау, статистика, `/metrics` | `local/shortlinks-app` (`python:3.12-slim-bookworm`, 4 кезеңді жинау) |
| **postgres** | негізгі сақтау | `postgres:16-alpine` (ресми, UID 70) |
| **redis** | оқу кэші (cache-aside, TTL 300 с) | `redis:7.4-alpine` (ресми, UID 999) |

Қосымша: Prometheus + Grafana (Compose `monitoring` профилі), Prometheus (K8s).

```
клиент ──► nginx:8080 ──► app:8000 ──► postgres:5432
                              └──────► redis:6379
           prometheus ──► app:8000/metrics
```

## API

| Әдіс | Жол | Сипаттама |
|---|---|---|
| POST | `/api/links` `{"url": "https://…"}` | қысқа сілтеме жасау (201) |
| GET | `/r/{code}` | 302 бағыттау, кликті санау |
| GET | `/api/links/{code}` | статистика |
| GET | `/healthz` | liveness — процесс тірі |
| GET | `/readyz` | readiness — PostgreSQL қолжетімді (Redis — тек ақпарат) |
| GET | `/metrics` | Prometheus (nginx арқылы сыртқа жабық) |

## Жинау және жергілікті іске қосу (Docker Compose)

Талап: Docker Engine 24+ / Docker Desktop, Compose v2.

```bash
make secrets           # secrets/*.txt жасайды (репозиторийге түспейді)
make test              # тесттер образ ішінде (Dockerfile test кезеңі)
make up                # docker compose up -d --build --wait
make smoke             # POST → 3×GET → статистика → /metrics 404
make logs              # журналдар
make up-mon            # + Prometheus http://localhost:9090, Grafana http://localhost:3000
make down
```

## macOS (Apple Silicon) дайындығы

```bash
make mac-setup        # Docker Desktop, minikube, kubectl, trivy, syft, jq (Homebrew)
open -a Docker        # Docker Desktop іске қосу; Settings → Resources: Memory ≥ 8 GB
```

* Барлық образдардың `linux/arm64` нұсқасы бар (python, nginx-unprivileged, postgres, redis, prometheus, grafana),
  сондықтан M-сериялы Mac-та эмуляциясыз жиналады және жұмыс істейді.
* Mac-та жиналған образдар `arm64`; CI (GitHub Actions) `amd64` жинайды. Екеуін бір тегке:
  `docker buildx build --platform linux/amd64,linux/arm64 …` (реестрге push қажет).
* minikube `docker` драйверінде NodePort (30080) macOS хостынан тікелей ашылмайды — `make k8s-smoke`
  `kubectl port-forward` пайдаланады.

## Kubernetes (minikube)

```bash
make minikube-start                  # --driver=docker --cni=calico (NetworkPolicy үшін Calico қажет)
make secrets build k8s-load          # құпиялар, образдарды жинау, minikube-ке жүктеу
make k8s-up                          # namespace, secret, kubectl apply -k k8s/, rollout status
make k8s-smoke                       # port-forward арқылы тексеру
make k8s-netpol-test                 # nginx → postgres: тайм-аут, nginx → app: сәтті
kubectl -n shortlinks logs deploy/app -f
kubectl -n shortlinks port-forward svc/prometheus 9090
make k8s-down
```

Манифесттер (`k8s/`): Namespace (PSA `restricted`), ConfigMap, Secret үлгісі, PostgreSQL StatefulSet+PVC,
Redis/App/Nginx/Prometheus Deployment + Service, 7 NetworkPolicy (default-deny + рұқсат етілген ағындар).
Әр контейнерде: `requests/limits`, `readiness/liveness` (app-та `startupProbe` да), `runAsNonRoot`,
`readOnlyRootFilesystem`, `capabilities.drop: [ALL]`, `allowPrivilegeEscalation: false`, `seccompProfile: RuntimeDefault`.

## Қауіпсіздік

```bash
make scan          # Trivy (HIGH/CRITICAL) + Syft SBOM (CycloneDX) → reports/
./scripts/pin-digests.sh   # базалық образдарды digest-пен бекіту → .env
```

GitHub Actions (`.github/workflows/ci.yml`) әр push-та: тесттер → образдар → Trivy → SBOM →
kubeconform → Compose e2e → kind кластерінде K8s e2e. Нәтижелер `reports` артефактында.

Чек-парақ: [docs/security-checklist.md](docs/security-checklist.md).

## Тег саясаты

* `latest` қолданылмайды. Өз образдары: семантикалық нұсқа (`1.0.0`) + CI-да git commit SHA.
* Сыртқы образдар: нұсқа тегі (`postgres:16-alpine`), өндірісте `scripts/pin-digests.sh` арқылы `@sha256:` digest.
* Базалық образдарды жаңарту — Dependabot/Renovate PR арқылы, CI сканерлеуінен өткеннен кейін.

## Бақылану

Grafana дашборды `monitoring/grafana/dashboards/shortlinks.json` — 6 панель:
сұраныстар/сек, 5xx үлесі, p95 кідіріс (RED әдісі), кэш hit ratio, тәуелділіктер күйі, жады (RSS).
Негіздемесі — есептің 6-бөлімінде.

## Құрылым

```
app/            FastAPI коды, тесттер, Dockerfile, .dockerignore
nginx/          default.conf, Dockerfile (lint + runtime), .dockerignore
compose.yaml    жергілікті орналастыру
k8s/            Kubernetes манифесттері + kustomization.yaml
monitoring/     Prometheus конфигурациясы, Grafana provisioning және дашборд
scripts/        scan.sh, smoke.sh, pin-digests.sh
docs/           чек-парақ, тексеру нәтижелері (evidence/)
```

## ЖИ-көмекшілерін пайдалану

Код, манифесттер және құжаттаманың алғашқы нұсқасы Claude (Anthropic) ЖИ-көмекшісімен жасалды;
автор оларды іске қосып тексерді және әр шешімді түсіндіре алады. Толығырақ — есепте.
