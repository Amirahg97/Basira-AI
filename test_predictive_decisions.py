"""Test the planning policy independently from the model and through the API."""
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.predictive.decisions import build_action_plan
from backend.app.predictive.models import get_overview


@pytest.fixture(scope="module")
def overview():
    return get_overview()


def test_action_plan_is_exactly_tied_to_its_synthetic_evidence(overview):
    plan = overview["action_plan"]
    assert plan == build_action_plan(overview)
    assert plan["synthetic"] and plan["dataset_id"] == overview["dataset"]["id"]
    assert plan["as_of"] == overview["dataset"]["end"]
    assert len({row["id"] for row in plan["items"]}) == len(plan["items"])
    ranked = {"high": 0, "medium": 1, "routine": 2}
    assert [ranked[item["priority"]] for item in plan["items"]] == sorted(ranked[item["priority"]] for item in plan["items"])
    assert all(item["steps"] and item["limitation"] and item["owner"] for item in plan["items"])
    source = {p["sku"]: p for p in overview["inventory"]["products"]}
    inventory = [i for i in plan["items"] if i["category"] == "inventory"]
    assert {i["evidence"]["sku"] for i in inventory} == {p["sku"] for p in source.values() if p["risk"] != "low"}
    for i in inventory:
        e, p = i["evidence"], source[i["evidence"]["sku"]]
        assert (e["risk_pct"], e["gap_units"], e["stock"], e["lead_days"]) == (
            p["stockout_probability_pct"], p["suggested_reorder_units"], p["stock"], p["lead_days"])
        assert i["priority"] == p["risk"]
    alerts = [a for i in plan["items"] if i["category"] == "anomaly" for a in i["evidence"]["alerts"]]
    assert {(a["date"], a["observed_sales"], a["return_rate_pct"]) for a in alerts} == {
        (a["date"], a["observed_sales"], a["return_rate_pct"]) for a in overview["anomalies"]["alerts"]}
    f = next(i["evidence"] for i in plan["items"] if i["category"] == "forecast")
    assert f["projected_total"] == overview["forecast"]["projected_total"]
    assert f["previous_total"] == sum(d["actual"] for d in overview["forecast"]["recent"])


def test_weak_forecast_does_not_drive_directional_advice(overview):
    modified = deepcopy(overview)
    modified["forecast"]["interval_test_coverage_pct"] = 50
    modified["forecast"]["projected_total"] = 10**9
    item = next(i for i in build_action_plan(modified)["items"] if i["category"] == "forecast")
    assert item["evidence"]["quality_ok"] is False
    assert "جودة التوقع" in item["title"]


@pytest.mark.parametrize("factor,word", [(1.2, "زيادة"), (.8, "انخفاض"), (1, "راجعي خطة الطلب")])
def test_directional_policy_on_equal_horizon(overview, factor, word):
    modified = deepcopy(overview)
    f = modified["forecast"]
    f["projected_total"] = round(sum(row["actual"] for row in f["recent"]) * factor, 2)
    f["interval_test_coverage_pct"] = f["interval_target_pct"]
    f["test_metrics"]["wape_pct"] = 5
    f["baseline_test_metrics"]["wape_pct"] = 10
    item = next(i for i in build_action_plan(modified)["items"] if i["category"] == "forecast")
    assert word in item["title"] and item["evidence"]["quality_ok"]


def test_no_false_direction_when_comparison_is_unavailable(overview):
    modified = deepcopy(overview)
    modified["forecast"]["recent"] = []
    item = next(i for i in build_action_plan(modified)["items"] if i["category"] == "forecast")
    assert item["evidence"]["previous_total"] is None and item["evidence"]["change_pct"] is None


def test_action_plan_accepts_only_synthetic_scope_and_has_no_false_alerts(overview):
    modified = deepcopy(overview)
    modified["anomalies"]["alerts"] = []
    for item in modified["inventory"]["products"]:
        item["risk"] = "low"
    plan = build_action_plan(modified)
    assert [i["category"] for i in plan["items"]] == ["forecast"]
    modified["dataset"]["synthetic"] = False
    with pytest.raises(ValueError, match="synthetic"):
        build_action_plan(modified)


def test_public_api_plan_matches_cached_overview(monkeypatch, overview):
    monkeypatch.setenv("BASIRA_PUBLIC_DEMO_ONLY", "1")
    result = TestClient(app).get("/demo/predictive/overview")
    assert result.status_code == 200
    assert result.json()["action_plan"] == overview["action_plan"]
