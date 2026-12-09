TAG ?= 1.0.0
export TAG

.PHONY: secrets test build up up-mon smoke logs down scan k8s-load k8s-up k8s-smoke k8s-netpol-test k8s-down mac-setup minikube-start

secrets:            ## құпия файлдарды жасау
	@test -f secrets/db_password.txt || openssl rand -base64 24 > secrets/db_password.txt
	@test -f secrets/grafana_admin_password.txt || openssl rand -base64 24 > secrets/grafana_admin_password.txt
	@chmod 0444 secrets/*.txt

test:               ## тесттер образ ішінде (test кезеңі)
	docker build --target test -t local/shortlinks-app:test ./app

build:              ## образдарды жинау
	docker compose build

up: secrets         ## Compose арқылы іске қосу
	docker compose up -d --build --wait

up-mon: secrets     ## + Prometheus/Grafana
	docker compose --profile monitoring up -d --build --wait

smoke:
	./scripts/smoke.sh

logs:
	docker compose logs --tail=50 app nginx

down:
	docker compose --profile monitoring down

scan:               ## Trivy + SBOM → reports/
	./scripts/scan.sh

k8s-load:           ## образдарды minikube-ке жүктеу
	minikube image load local/shortlinks-app:$(TAG)
	minikube image load local/shortlinks-nginx:$(TAG)

k8s-up:
	kubectl apply -f k8s/00-namespace.yaml
	kubectl -n shortlinks get secret db-credentials >/dev/null 2>&1 || \
	  kubectl -n shortlinks create secret generic db-credentials --from-file=password=secrets/db_password.txt
	kubectl apply -k k8s/
	kubectl -n shortlinks rollout status statefulset/postgres --timeout=180s
	kubectl -n shortlinks rollout status deployment/app --timeout=180s
	kubectl -n shortlinks get pods -o wide

k8s-smoke:          ## macOS docker драйверінде NodePort хосттан көрінбейді → port-forward
	@kubectl -n shortlinks port-forward svc/nginx 8081:80 >/tmp/pf.log 2>&1 & echo $$! > /tmp/pf.pid; sleep 3
	-BASE=http://localhost:8081 ./scripts/smoke.sh
	@kill $$(cat /tmp/pf.pid) 2>/dev/null || true

k8s-netpol-test:    ## nginx-тен дерекқорға жол жоқ екенін көрсету (тайм-аут күтіледі)
	-kubectl -n shortlinks exec deploy/nginx -- nc -zv -w 3 postgres 5432
	kubectl -n shortlinks exec deploy/nginx -- nc -zv -w 3 app 8000

mac-setup:          ## macOS (Apple Silicon): қажетті құралдар
	brew install --cask docker
	brew install minikube kubectl trivy syft jq

minikube-start:     ## Calico — NetworkPolicy орындалуы үшін
	minikube start --driver=docker --cni=calico --cpus=4 --memory=6g

k8s-down:
	kubectl delete namespace shortlinks
