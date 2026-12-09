"""Деректер қабаты: PostgreSQL — негізгі сақтау, Redis — оқу кэші."""
import secrets
import string

from psycopg_pool import ConnectionPool

from .metrics import CACHE_REQUESTS

ALPHABET = string.ascii_letters + string.digits

SCHEMA = """
CREATE TABLE IF NOT EXISTS links (
    code        VARCHAR(16) PRIMARY KEY,
    url         TEXT        NOT NULL,
    clicks      BIGINT      NOT NULL DEFAULT 0,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
"""


def new_code(length: int = 7) -> str:
    return "".join(secrets.choice(ALPHABET) for _ in range(length))


class PgStore:
    def __init__(self, dsn: str):
        self.pool = ConnectionPool(dsn, min_size=1, max_size=10, open=False)

    def open(self):
        self.pool.open(wait=False)

    def close(self):
        self.pool.close()

    def migrate(self):
        with self.pool.connection() as c:
            c.execute(SCHEMA)

    def ping(self) -> bool:
        try:
            with self.pool.connection(timeout=2) as c:
                c.execute("SELECT 1")
            return True
        except Exception:
            return False

    def create(self, url: str) -> str:
        with self.pool.connection() as c:
            for _ in range(5):
                code = new_code()
                cur = c.execute(
                    "INSERT INTO links(code, url) VALUES (%s, %s) "
                    "ON CONFLICT DO NOTHING RETURNING code", (code, url))
                if cur.fetchone():
                    return code
        raise RuntimeError("could not allocate code")

    def get_url(self, code: str):
        with self.pool.connection() as c:
            row = c.execute("SELECT url FROM links WHERE code=%s", (code,)).fetchone()
            return row[0] if row else None

    def add_clicks(self, code: str, n: int = 1):
        with self.pool.connection() as c:
            c.execute("UPDATE links SET clicks = clicks + %s WHERE code=%s", (n, code))

    def stats(self, code: str):
        with self.pool.connection() as c:
            row = c.execute(
                "SELECT code, url, clicks, created_at FROM links WHERE code=%s",
                (code,)).fetchone()
        if not row:
            return None
        return {"code": row[0], "url": row[1], "clicks": row[2],
                "created_at": row[3].isoformat()}


class CachedResolver:
    """Cache-aside: алдымен Redis, табылмаса — PostgreSQL, нәтиже TTL-мен кэштеледі."""

    def __init__(self, store, redis_client, ttl: int):
        self.store, self.redis, self.ttl = store, redis_client, ttl

    def resolve(self, code: str):
        try:
            url = self.redis.get(f"link:{code}")
        except Exception:
            url = None  # кэш құласа да сервис жұмысын жалғастырады
        if url is not None:
            CACHE_REQUESTS.labels("hit").inc()
            return url.decode() if isinstance(url, bytes) else url
        CACHE_REQUESTS.labels("miss").inc()
        url = self.store.get_url(code)
        if url:
            try:
                self.redis.setex(f"link:{code}", self.ttl, url)
            except Exception:
                pass
        return url
