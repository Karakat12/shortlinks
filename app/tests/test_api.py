import fakeredis
from fastapi.testclient import TestClient

from shortener.main import build_app
from shortener.config import Settings


class MemStore:
    def __init__(self):
        self.links, self.clicks, self.db_calls, self.up = {}, {}, 0, True

    def ping(self): return self.up
    def create(self, url):
        code = f"c{len(self.links)}"; self.links[code] = url; self.clicks[code] = 0; return code
    def get_url(self, code):
        self.db_calls += 1; return self.links.get(code)
    def add_clicks(self, code, n=1): self.clicks[code] += n
    def stats(self, code):
        if code not in self.links: return None
        return {"code": code, "url": self.links[code], "clicks": self.clicks[code], "created_at": "x"}


def make():
    store = MemStore()
    client = TestClient(build_app(store, fakeredis.FakeRedis(), Settings()))
    return store, client


def test_create_and_redirect_uses_cache():
    store, c = make()
    r = c.post("/api/links", json={"url": "https://satbayev.university"})
    assert r.status_code == 201
    code = r.json()["code"]
    for _ in range(3):
        r = c.get(f"/r/{code}", follow_redirects=False)
        assert r.status_code == 302 and r.headers["location"] == "https://satbayev.university"
    assert store.db_calls == 1            # 2-ші және 3-ші сұраныс Redis-тен
    assert c.get(f"/api/links/{code}").json()["clicks"] == 3


def test_rejects_bad_url():
    _, c = make()
    assert c.post("/api/links", json={"url": "javascript:alert(1)"}).status_code == 422


def test_unknown_code_404():
    _, c = make()
    assert c.get("/r/nope", follow_redirects=False).status_code == 404


def test_probes():
    store, c = make()
    assert c.get("/healthz").status_code == 200
    assert c.get("/readyz").status_code == 200
    store.up = False
    assert c.get("/readyz").status_code == 503
    assert c.get("/healthz").status_code == 200   # liveness БД-ға тәуелді емес


def test_metrics_exposed():
    _, c = make()
    c.get("/healthz")
    body = c.get("/metrics").text
    for m in ["http_requests_total", "http_request_duration_seconds_bucket",
              "shortener_cache_requests_total", "shortener_dependency_up"]:
        assert m in body
