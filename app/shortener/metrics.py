"""Prometheus метрикалары. Таңдау негіздемесі: README және есептің 6-бөлімі."""
from prometheus_client import Counter, Gauge, Histogram

# 1. Трафик және 3. қателер (RED әдісінің R және E)
HTTP_REQUESTS = Counter(
    "http_requests_total", "HTTP сұраныстар саны",
    ["method", "route", "status"])

# 2. Кідіріс (RED әдісінің D)
HTTP_LATENCY = Histogram(
    "http_request_duration_seconds", "Сұранысты өңдеу уақыты",
    ["route"], buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5))

# 4. Кэш тиімділігі
CACHE_REQUESTS = Counter(
    "shortener_cache_requests_total", "Redis кэшіне жүгіну", ["result"])

# 5. Тәуелділіктердің күйі (қанығу/қолжетімділік)
DEPENDENCY_UP = Gauge(
    "shortener_dependency_up", "Тәуелділік қолжетімді ме (1/0)", ["dependency"])

# 6. Бизнес-метрика
LINKS_CREATED = Counter("shortener_links_created_total", "Құрылған сілтемелер саны")
REDIRECTS = Counter("shortener_redirects_total", "Орындалған бағыттаулар саны")
