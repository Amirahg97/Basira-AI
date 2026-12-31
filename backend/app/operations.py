"""Bounded, process-local telemetry; no request contents or tenant identifiers."""
import json
import logging
import os
import re
import secrets
from collections import defaultdict
from threading import Lock
from time import perf_counter

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

LOGGER = logging.getLogger("basira.operations")
BUCKETS = (5, 10, 25, 50, 100, 250, 500, 1000, 2000, 5000, 10000, 30000)
METHODS = frozenset(("GET", "POST", "OPTIONS", "HEAD", "PUT", "PATCH", "DELETE"))
STATIC = frozenset(("/", "/healthz", "/orders", "/orders/delayed",
    "/dashboard/summary", "/insights", "/ask", "/demo/ask",
    "/demo/intelligence/ask", "/demo/intelligence/evaluation",
    "/demo/predictive/overview", "/upload/ask", "/upload/insights",
    "/auth/login", "/auth/me", "/auth/logout", "/private/store",
    "/private/reports", "/private/snapshots", "/private/audit", "/ops/metrics"))
DYNAMIC = (("/private/reports/{id}", re.compile(r"/private/reports/[^/]+")),
           ("/private/conversations/{id}", re.compile(r"/private/conversations/[^/]+")))


def operation(path):
    path = path.rstrip("/") or "/"
    if path in STATIC:
        return path
    for label, pattern in DYNAMIC:
        if pattern.fullmatch(path):
            return label
    return "other"


def status_class(status):
    return f"{status // 100}xx" if 100 <= status < 600 else "other"


class Metrics:
    def __init__(self):
        self._lock = Lock()
        self._rows = defaultdict(lambda: {
            "requests": 0, "status_counts": defaultdict(int),
            "duration_ms_sum": 0.0, "duration_ms_max": 0.0,
            "histogram": [0] * (len(BUCKETS) + 1),
        })

    def record(self, path, method, status, duration_ms):
        # Canonicalize here as well as in middleware. Keys cannot be user-defined.
        label = operation(path)
        method = method if method in METHODS else "OTHER"
        group = status_class(status)
        duration = max(0.0, duration_ms)
        index = next((i for i, limit in enumerate(BUCKETS) if duration <= limit), len(BUCKETS))
        with self._lock:
            row = self._rows[(label, method)]
            row["requests"] += 1
            row["status_counts"][group] += 1
            row["duration_ms_sum"] += duration
            row["duration_ms_max"] = max(duration, row["duration_ms_max"])
            row["histogram"][index] += 1

    def snapshot(self):
        with self._lock:
            rows = []
            for (label, method), row in sorted(self._rows.items()):
                counts = dict(row["status_counts"])
                count = row["requests"]
                cumulative = 0
                p95 = None
                for limit, n in zip(BUCKETS, row["histogram"]):
                    cumulative += n
                    if cumulative * 100 >= count * 95:
                        p95 = limit
                        break
                rows.append({
                    "operation": label, "method": method, "requests": count,
                    "status_counts": counts, "client_errors": counts.get("4xx", 0),
                    "server_errors": counts.get("5xx", 0),
                    "mean_ms": round(row["duration_ms_sum"] / count, 2),
                    "max_ms": round(row["duration_ms_max"], 2),
                    "p95_upper_bound_ms": p95,
                    "latency_bucket_counts": list(row["histogram"]),
                })
        return {"scope": "single_process_since_start", "latency": "response_start_ms",
                "bucket_upper_bounds_ms": [*BUCKETS, None], "operations": rows}


class TelemetryMiddleware:
    """Measure request receipt to response start, including early security denial."""
    def __init__(self, app, metrics):
        self.app = app
        self.metrics = metrics

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        start = perf_counter()
        recorded = False

        def record(status):
            nonlocal recorded
            if recorded:
                return
            recorded = True
            duration = (perf_counter() - start) * 1000
            label = operation(scope["path"])
            method = scope["method"] if scope["method"] in METHODS else "OTHER"
            self.metrics.record(scope["path"], method, status, duration)
            if status >= 500 or duration >= 2000:
                LOGGER.warning(json.dumps({"event": "http_request",
                    "operation": label, "method": method, "status_class": status_class(status),
                    "duration_ms": round(duration, 2)}, sort_keys=True))

        async def observed_send(message):
            if message["type"] == "http.response.start":
                record(message["status"])
            await send(message)

        try:
            await self.app(scope, receive, observed_send)
        finally:
            # Unhandled error before headers: count it without logging the exception text.
            if not recorded:
                record(500)


router = APIRouter(tags=["Operations"])


@router.get("/ops/metrics", include_in_schema=False)
def metrics_endpoint(request: Request):
    secret = os.getenv("BASIRA_OPS_TOKEN", "")
    provided = request.headers.get("authorization", "")
    headers = {"Cache-Control": "no-store"}
    if len(secret) < 32:
        return JSONResponse({"detail": "Not found"}, 404, headers=headers)
    if not secrets.compare_digest(provided.encode(), ("Bearer " + secret).encode()):
        return JSONResponse({"detail": "Unauthorized"}, 401, headers=headers)
    return JSONResponse(request.app.state.metrics.snapshot(), headers=headers)
