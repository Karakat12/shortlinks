# syntax=docker/dockerfile:1
# Базалық образ бір жерде бекітіледі. Өндірісте digest-пен бекіту: scripts/pin-digests.sh
ARG PYTHON_IMAGE=python:3.12-slim-bookworm

# ---------- 1. builder: тәуелділіктерді бөлек venv-ке орнату ----------
FROM ${PYTHON_IMAGE} AS builder
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH
WORKDIR /build
# requirements бөлек көшіріледі: код өзгергенде тәуелділіктер қабаты кэштен алынады
COPY requirements.txt .
RUN pip install -r requirements.txt

# ---------- 2. test: тесттер жинау кезінде орындалады (CI: --target test) ----------
FROM builder AS test
COPY requirements-dev.txt pytest.ini ./
RUN pip install -r requirements-dev.txt
COPY shortener ./shortener
COPY tests ./tests
RUN python -m pytest -q

# ---------- 3. prod-venv: орындау ортасынан pip/setuptools алып тастау ----------
FROM builder AS prod-venv
RUN pip uninstall -y pip setuptools 2>/dev/null || true

# ---------- 4. runtime: тек venv + қолданба коды ----------
FROM ${PYTHON_IMAGE} AS runtime
LABEL org.opencontainers.image.title="shortlinks-app" \
      org.opencontainers.image.source="https://github.com/Karakat12/shortlinks"
ENV PATH=/opt/venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app
COPY --from=prod-venv /opt/venv /opt/venv
WORKDIR /app
# Код root иелігінде: бұзылған процесс (UID 10001) оны өзгерте алмайды
COPY shortener ./shortener
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --start-period=20s --retries=3 \
  CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2).status == 200 else 1)"]
CMD ["uvicorn", "shortener.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
