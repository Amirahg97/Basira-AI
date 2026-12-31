import json

import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.predictive.dataset import (
    CAL_END, DAYS, HORIZON, PRODUCTS, TRAIN_END, VALID_END, generate_history,
)
from backend.app.predictive.models import (
    build_overview, error_metrics, fit_forecast, get_overview,
    inventory_scenarios, predict, seasonal_naive, select_forecast,
)

client = TestClient(app)


def test_synthetic_history_is_reproducible_and_isolated():
    first, second = generate_history(), generate_history()
    assert np.array_equal(first.units, second.units)
    assert first.units.shape == (280, 7)
    assert np.array_equal(first.days, np.arange(DAYS))
    assert len(first.anomaly_labels) == DAYS
    assert not first.anomaly_labels[:CAL_END].any()
    assert first.anomaly_labels.sum() == 6
    assert np.array_equal(first.sales[:CAL_END], first.observed_sales[:CAL_END])
    assert not np.array_equal(first.sales[CAL_END:], first.observed_sales[CAL_END:])


def test_chronological_partitions_and_no_test_target_leakage():
    history = generate_history()
    model = fit_forecast(history)
    original = predict(model, np.arange(DAYS, DAYS + HORIZON))
    selected, metrics = select_forecast(history, model)
    history.units[VALID_END:] *= 20
    changed_model = fit_forecast(history)
    assert np.allclose(predict(changed_model, np.arange(DAYS, DAYS + HORIZON)), original)
    assert select_forecast(history, changed_model) == (selected, metrics)
    assert 0 < TRAIN_END < VALID_END < CAL_END < DAYS


def test_rejects_gaps_and_insufficient_history():
    history = generate_history()
    history.days[10] = 9
    with pytest.raises(ValueError, match="invalid"):
        fit_forecast(history)
    history = generate_history()
    history.units = history.units[:-1]
    with pytest.raises(ValueError, match="invalid"):
        fit_forecast(history)


def test_baseline_repeats_only_observed_week():
    history = generate_history()
    indices = np.arange(CAL_END, CAL_END + 14)
    baseline = seasonal_naive(history.units, CAL_END, indices)
    assert np.array_equal(baseline[:7], history.units[CAL_END-7:CAL_END])
    assert np.array_equal(baseline[:7], baseline[7:])
    history.units[CAL_END:] = 0
    assert np.array_equal(baseline, seasonal_naive(history.units, CAL_END, indices))


def test_metrics_are_defined_and_zero_denominator_handled():
    assert error_metrics([0, 0], [1, 0]) == {"mae": .5, "wape_pct": None}
    assert error_metrics([20, 30], [15, 35]) == {"mae": 5.0, "wape_pct": 20.0}


@pytest.fixture(scope="module")
def overview():
    return build_overview()


def test_forecast_forecasts_actual_future_and_valid_intervals(overview):
    forecast = overview["forecast"]
    assert len(forecast["daily"]) == 14
    assert overview["split"]["train"]["days"] == 196
    assert overview["split"]["validation"]["days"] == 21
    assert overview["split"]["calibration"]["days"] == 21
    assert overview["split"]["test"]["days"] == 42
    assert forecast["daily"][0]["date"] > overview["dataset"]["end"]
    assert len({day["date"] for day in forecast["daily"]}) == 14
    assert all(0 <= d["lower"] <= d["forecast"] <= d["upper"] for d in forecast["daily"])
    assert forecast["projected_total"] == round(sum(d["forecast"] for d in forecast["daily"]), 2)
    assert 0 <= forecast["interval_test_coverage_pct"] <= 100
    assert forecast["test_metrics"]["wape_pct"] < forecast["baseline_test_metrics"]["wape_pct"]
    assert forecast["model"] == min(forecast["validation_metrics"], key=lambda k: forecast["validation_metrics"][k]["mae"])


def test_inventory_scenarios_bounded_and_demand_sensitive(overview):
    products = overview["inventory"]["products"]
    assert len(products) == len(PRODUCTS)
    assert all(0 <= p["stockout_probability_pct"] <= 100 for p in products)
    assert all(p["suggested_reorder_units"] >= 0 for p in products)
    assert set(p["risk"] for p in products) == {"high", "medium", "low"}
    low = inventory_scenarios(np.zeros((HORIZON, len(PRODUCTS))), np.zeros((21, len(PRODUCTS))))
    high = inventory_scenarios(np.full((HORIZON, len(PRODUCTS)), 1000), np.zeros((21, len(PRODUCTS))))
    assert all(p["stockout_probability_pct"] == 0 and p["suggested_reorder_units"] == 0 for p in low)
    assert all(p["stockout_probability_pct"] == 100 and p["suggested_reorder_units"] > 0 for p in high)


def test_anomaly_confusion_counts_and_heldout_labels(overview):
    anomalies = overview["anomalies"]
    metrics = anomalies["test_metrics"]
    assert metrics["tp"] + metrics["fp"] + metrics["fn"] + metrics["tn"] == DAYS - CAL_END
    assert metrics["tp"] + metrics["fn"] == metrics["injected_events"] == 6
    assert len(anomalies["alerts"]) == metrics["tp"] + metrics["fp"]
    assert metrics["recall_pct"] == round(100 * metrics["tp"] / 6, 2)
    assert metrics["precision_pct"] == round(100 * metrics["tp"] / len(anomalies["alerts"]), 2)
    assert all(a["date"] >= overview["split"]["test"]["start"] for a in anomalies["alerts"])


def test_public_endpoint_cached_and_synthetic_only(monkeypatch):
    monkeypatch.setenv("BASIRA_PUBLIC_DEMO_ONLY", "1")
    response = client.get("/demo/predictive/overview")
    assert response.status_code == 200
    payload = response.json()
    assert payload["dataset"]["synthetic"] is True
    assert "customer" not in json.dumps(payload)
    assert payload == client.get("/demo/predictive/overview").json()
    assert get_overview() is get_overview()
    assert client.post("/demo/predictive/overview", json={"question": "private"}).status_code == 405
