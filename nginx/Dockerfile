# syntax=docker/dockerfile:1
# nginx-unprivileged: ресми nginx, бірақ 101 UID атынан 8080-портта жұмыс істейді
ARG NGINX_IMAGE=nginxinc/nginx-unprivileged:1.27-alpine

# ---------- 1. lint: конфигурацияны жинау кезінде тексеру (nginx -t) ----------
FROM ${NGINX_IMAGE} AS lint
COPY default.conf /etc/nginx/conf.d/default.conf
# Жинау кезінде "app" хосты жоқ, сондықтан тек тексеру көшірмесінде 127.0.0.1-ге ауыстырамыз
RUN sed 's/server app:8000;/server 127.0.0.1:8000;/' /etc/nginx/conf.d/default.conf > /tmp/check.conf \
 && cp /tmp/check.conf /etc/nginx/conf.d/default.conf \
 && nginx -t

# ---------- 2. runtime: тексерілген түпнұсқа конфигурация ----------
FROM ${NGINX_IMAGE} AS runtime
# lint кезеңінен көшіру BuildKit-ті сол кезеңді (nginx -t) міндетті орындауға мәжбүрлейді
COPY --from=lint /etc/nginx/nginx.conf /etc/nginx/nginx.conf
COPY default.conf /etc/nginx/conf.d/default.conf
# Базалық образдағы Alpine пакеттерінің қауіпсіздік түзетулерін алу (Trivy: 78 түзетілетін HIGH/CRITICAL)
USER root
RUN apk upgrade --no-cache
USER 101:101
EXPOSE 8080
HEALTHCHECK --interval=15s --timeout=3s CMD wget -qO- http://127.0.0.1:8080/nginx-health || exit 1
