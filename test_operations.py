import json
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from backend.app.main import create_app
from backend.app.operations import Metrics

TOKEN = "synthetic-operator-token-not-real-123456"


def test_metrics_access_and_public_requests(monkeypatch):
    monkeypatch.setenv("BASIRA_PUBLIC_DEMO_ONLY", "1")
    monkeypatch.delenv("BASIRA_OPS_TOKEN", raising=False)
    app = create_app()
    client = TestClient(app)
    assert client.get("/ops/metrics").status_code == 404
    monkeypatch.setenv("BASIRA_OPS_TOKEN", TOKEN)
    assert client.get("/ops/metrics").status_code == 401
    assert client.get("/ops/metrics", headers={"Authorization": "Bearer incorrect"}).status_code == 401
    assert client.get("/healthz").status_code == 200
    assert client.post("/demo/intelligence/ask", json={"question": "المبيعات"}).status_code == 200
    assert client.post("/demo/intelligence/ask", json={"question": ""}).status_code == 422
    assert client.get("/demo/predictive/overview").status_code == 200
    assert client.get("/private/reports/private-customer-id?token=private-query").status_code == 403
    response = client.get("/ops/metrics", headers={"Authorization": "Bearer " + TOKEN})
    assert response.status_code == 200 and response.headers["Cache-Control"] == "no-store"
    assert all(value not in response.text for value in (TOKEN, "private-customer-id", "private-query", "المبيعات"))
    rows = {(r["operation"], r["method"]): r for r in response.json()["operations"]}
    assert rows[("/demo/intelligence/ask", "POST")]["status_counts"] == {"2xx": 1, "4xx": 1}
    assert rows[("/private/reports/{id}", "GET")]["client_errors"] == 1
    assert rows[("/demo/predictive/overview", "GET")]["requests"] == 1


def test_bounded_histograms_and_concurrency():
    metrics = Metrics()
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(lambda i: metrics.record(f"/secret/{i}", f"METHOD-{i}", 200, 6), range(600)))
    metrics.record("/unknown", "OTHER", 503, 31000)
    rows = metrics.snapshot()["operations"]
    assert len(rows) == 1
    row = rows[0]
    assert row["requests"] == 601 and row["server_errors"] == 1
    assert row["p95_upper_bound_ms"] == 10
    assert sum(row["latency_bucket_counts"]) == 601
    metrics.record("/healthz", "GET", 200, 32000)
    assert next(r for r in metrics.snapshot()["operations"] if r["operation"] == "/healthz")["p95_upper_bound_ms"] is None


def test_failure_log_redaction(tmp_path, caplog):
    app = create_app(frontend_directory=tmp_path)
    @app.get("/unexpected/{value}")
    def fail(value):
        raise RuntimeError("sensitive-error-text")
    client = TestClient(app, raise_server_exceptions=False)
    assert client.get("/unexpected/sensitive-path?private=sensitive-query").status_code == 500
    event = json.loads(next(r.message for r in caplog.records if r.name == "basira.operations"))
    assert event["operation"] == "other" and event["status_class"] == "5xx"
    assert "sensitive" not in json.dumps(event)
    assert any(r["server_errors"] == 1 for r in app.state.metrics.snapshot()["operations"])
