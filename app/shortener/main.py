"""Қысқа сілтемелер сервисі (FastAPI)."""
import logging
import time
from contextlib import asynccontextmanager
from urllib.parse import urlparse

import redis
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel

from .config import Settings
from .metrics import DEPENDENCY_UP, HTTP_LATENCY, HTTP_REQUESTS, LINKS_CREATED, REDIRECTS
from .store import CachedResolver, PgStore

logging.basicConfig(level=logging.INFO,
                    format='{"ts":"%(asctime)s","level":"%(levelname)s","msg":"%(message)s"}')
log = logging.getLogger("shortener")


def build_app(store=None, redis_client=None, settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    managed = store is None

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if managed:
            app.state.store.open()
            for attempt in range(30):  # дерекқор кеш дайындалуы мүмкін
                if app.state.store.ping():
                    app.state.store.migrate()
                    break
                log.info("waiting for database (attempt %d)", attempt + 1)
                time.sleep(1)
        yield
        if managed:
            app.state.store.close()

    app = FastAPI(title="shortlinks", version="1.0.0", lifespan=lifespan)
    app.state.store = store or PgStore(settings.dsn)
    app.state.redis = redis_client or redis.Redis.from_url(
        settings.redis_url, socket_timeout=1, socket_connect_timeout=1)
    app.state.resolver = CachedResolver(app.state.store, app.state.redis, settings.cache_ttl)

    @app.middleware("http")
    async def observe(request: Request, call_next):
        start = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            route = request.scope.get("route")
            path = route.path if route else "unmatched"
            if path != "/metrics":
                HTTP_REQUESTS.labels(request.method, path, str(status)).inc()
                HTTP_LATENCY.labels(path).observe(time.perf_counter() - start)

    class LinkIn(BaseModel):
        url: str

    @app.post("/api/links", status_code=201)
    def create_link(body: LinkIn):
        parsed = urlparse(body.url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc or len(body.url) > 2048:
            raise HTTPException(422, "url must be an absolute http(s) URL")
        code = app.state.store.create(body.url)
        LINKS_CREATED.inc()
        log.info("link created code=%s", code)
        return {"code": code, "short_url": f"{settings.public_base_url}/r/{code}"}

    @app.get("/r/{code}")
    def follow(code: str):
        url = app.state.resolver.resolve(code)
        if not url:
            raise HTTPException(404, "not found")
        app.state.store.add_clicks(code)
        REDIRECTS.inc()
        return RedirectResponse(url, status_code=302)

    @app.get("/api/links/{code}")
    def stats(code: str):
        data = app.state.store.stats(code)
        if not data:
            raise HTTPException(404, "not found")
        return data

    @app.get("/healthz")
    def healthz():
        """Liveness: процесс тірі ме. Тәуелділіктерді әдейі тексермейді."""
        return {"status": "ok"}

    @app.get("/readyz")
    def readyz():
        """Readiness: трафик қабылдауға дайын ба (PostgreSQL + Redis)."""
        db_ok = app.state.store.ping()
        try:
            cache_ok = bool(app.state.redis.ping())
        except Exception:
            cache_ok = False
        DEPENDENCY_UP.labels("postgres").set(int(db_ok))
        DEPENDENCY_UP.labels("redis").set(int(cache_ok))
        body = {"postgres": db_ok, "redis": cache_ok}
        # Redis құласа, сервис кэшсіз жұмыс істей алады — сондықтан тек БД міндетті
        return JSONResponse(body, status_code=200 if db_ok else 503)

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    return app


app = build_app()
