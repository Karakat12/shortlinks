# Қауіпсіздік чек-парағы (7 тармақ)

> Ескерту: тармақтар 11-дәрістегі чек-параққа сәйкестендірілуі керек. Төмендегі тізім —
> контейнер қауіпсіздігінің жалпы қабылданған тармақтары (NIST SP 800-190, CIS Docker Benchmark).

| № | Тармақ | Қалай орындалған | Дәлел |
|---|---|---|---|
| 1 | Процесс root емес пайдаланушыдан іске қосылады | app: `USER 10001`, nginx: `USER 101`, postgres: `user: 70`, redis: `user: 999`; K8s: `runAsNonRoot: true` + PSA `restricted` | `docker run --rm --entrypoint id local/shortlinks-app:1.0.0` → `uid=10001` |
| 2 | Минималды базалық образ, артық құрал жоқ | slim/alpine негіздері, көп кезеңді жинау, runtime-та pip/компилятор жоқ | `reports/image-sizes.txt`, `docker history` |
| 3 | Тегтер бекітілген, `latest` жоқ | нұсқа тегтері + `scripts/pin-digests.sh` | `grep -rn latest compose.yaml k8s/` → бос |
| 4 | Образда құпия жоқ | құпиялар файл ретінде: Compose `secrets`, K8s `Secret` → `/run/secrets` (`*_FILE`); `secrets/` .gitignore-да | `docker history --no-trunc`, `docker inspect … .Config.Env` |
| 5 | Образдар сканерленеді, SBOM бар | Trivy HIGH/CRITICAL, Syft CycloneDX, CI-да әр push | `reports/summary.md`, `reports/sbom/*.cdx.json` |
| 6 | Орындау кезіндегі шектеулер | `read_only`, `cap_drop: ALL`, `no-new-privileges`, seccomp RuntimeDefault, ресурс лимиттері | `docker inspect`, `kubectl get pod -o yaml` |
| 7 | Желілік оқшаулау | Compose: `backend`/`monitoring` — `internal`; K8s: default-deny + 6 рұқсат саясаты; дерекқорға тек app | `kubectl -n shortlinks exec deploy/nginx -- nc -zv postgres 5432` → тайм-аут |
