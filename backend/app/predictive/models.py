"""Temporal holdout, forecast calibration, scenario inventory and anomaly model."""
from functools import lru_cache
from threading import Lock

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits

from backend.app.predictive.decisions import build_action_plan
from backend.app.predictive.dataset import (
    CAL_END, DATASET_ID, DAYS, HORIZON, PRODUCTS, SEED, TRAIN_END, VALID_END,
    calendar_features, day_iso, generate_history,
)

PRICES = np.array([p.price for p in PRODUCTS])
SCENARIOS = 1000
_LOCK = Lock()


def error_metrics(actual, prediction):
    actual, prediction = np.asarray(actual), np.asarray(prediction)
    errors = np.abs(actual - prediction)
    denominator = np.abs(actual).sum()
    return {
        "mae": round(float(errors.mean()), 2),
        "wape_pct": round(float(100 * errors.sum() / denominator), 2) if denominator else None,
    }


def seasonal_naive(units, origin, indices):
    """Repeat the last fully observed week, including horizons over 7 days."""
    return units[origin - 7 + (np.asarray(indices) - origin) % 7]


def validate_history(history):
    """Reject incomplete/irregular histories instead of silently forecasting."""
    if (len(history.days) != DAYS or history.units.shape != (DAYS, len(PRODUCTS))
            or not np.array_equal(history.days, np.arange(DAYS))
            or not np.isfinite(history.units).all() or np.any(history.units < 0)
            or np.any(history.anomaly_labels[:CAL_END])):
        raise ValueError("Insufficient or invalid synthetic daily history")


def fit_forecast(history):
    validate_history(history)
    # Fixed hyperparameter, trained on the first chronological split only.
    model = Ridge(alpha=1.0)
    model.fit(calendar_features(history.days[:TRAIN_END]), history.units[:TRAIN_END])
    return model


def predict(model, indices):
    return np.maximum(0, model.predict(calendar_features(indices)))


def select_forecast(history, model):
    valid_days = history.days[TRAIN_END:VALID_END]
    actual = history.units[TRAIN_END:VALID_END] @ PRICES
    ridge = predict(model, valid_days) @ PRICES
    naive = seasonal_naive(history.units, TRAIN_END, valid_days) @ PRICES
    ridge_eval, naive_eval = error_metrics(actual, ridge), error_metrics(actual, naive)
    selected = "ridge" if ridge_eval["mae"] <= naive_eval["mae"] else "seasonal_naive"
    return selected, {"ridge": ridge_eval, "seasonal_naive": naive_eval}


def forecast_at(history, model, selected, origin, indices):
    if selected == "ridge":
        return predict(model, indices)
    return seasonal_naive(history.units, origin, indices).astype(float)


def conformal_radius(residuals, coverage=.90):
    """Finite-sample absolute-error quantile; temporal independence is not assumed."""
    n = len(residuals)
    rank = min(n, int(np.ceil((n + 1) * coverage)))
    return float(np.sort(np.abs(residuals))[rank - 1])


def inventory_scenarios(future_units, residuals):
    """Bootstrap SKU residuals to estimate stockout before replenishment.

    Assumes stable lead times, current stock and no inbound purchase orders.
    Probability is simulated, not a calibrated real-world probability.
    """
    rng = np.random.default_rng(SEED + 1)
    rows = []
    # Sample whole residual vectors to retain cross-SKU dependence per day.
    sample_indices = rng.integers(0, len(residuals), size=(SCENARIOS, HORIZON))
    simulations = np.maximum(0, future_units[None, :, :] + residuals[sample_indices])
    for index, product in enumerate(PRODUCTS):
        lead = product.lead_days
        lead_demand = simulations[:, :lead, index].sum(axis=1)
        risk = float(np.mean(lead_demand > product.stock))
        target = int(np.ceil(np.quantile(lead_demand, .90)))
        rows.append({
            "sku": product.sku, "name": product.name, "stock": product.stock,
            "lead_days": lead,
            "expected_lead_demand": round(float(future_units[:lead, index].sum()), 1),
            "stockout_probability_pct": round(100 * risk, 1),
            "risk": "high" if risk >= .7 else "medium" if risk >= .3 else "low",
            "suggested_reorder_units": max(0, target - product.stock),
        })
    return sorted(rows, key=lambda row: (-row["stockout_probability_pct"], row["sku"]))


def anomaly_features(history, forecast_units):
    expected_sales = np.maximum(1, forecast_units @ PRICES)
    observed_units = np.maximum(1, history.units.sum(axis=1))
    return np.column_stack((
        (history.observed_sales - expected_sales) / expected_sales,
        history.returns / observed_units,
    ))


def anomaly_monitor(history, forecast_model):
    expected = predict(forecast_model, history.days)
    features = anomaly_features(history, expected)
    model = IsolationForest(n_estimators=100, random_state=SEED, n_jobs=1)
    model.fit(features[:TRAIN_END])
    scores = -model.score_samples(features)
    # Threshold defined on exclusively normal calibration rows, before test.
    threshold = float(np.quantile(scores[TRAIN_END:CAL_END], .95))
    labels = history.anomaly_labels[CAL_END:]
    flags = scores[CAL_END:] > threshold
    tp = int(np.sum(flags & labels))
    fp = int(np.sum(flags & ~labels))
    fn = int(np.sum(~flags & labels))
    tn = int(np.sum(~flags & ~labels))
    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    alerts = []
    for idx in history.days[CAL_END:][flags]:
        sales_deviation, return_rate = features[idx]
        # A descriptive signal, not a root-cause or fraud prediction.
        signal = "returns" if return_rate > .12 else "sales_high" if sales_deviation >= 0 else "sales_low"
        alerts.append({"date": day_iso(idx), "signal": signal,
                       "observed_sales": int(history.observed_sales[idx]),
                       "return_rate_pct": round(float(return_rate * 100), 1),
                       "score": round(float(scores[idx]), 4)})
    return {
        "model": "Isolation Forest",
        "threshold": round(threshold, 4),
        "test_metrics": {"precision_pct": round(precision * 100, 2),
                         "recall_pct": round(recall * 100, 2),
                         "f1_pct": round(200 * precision * recall / (precision + recall), 2) if precision + recall else 0,
                         "tp": tp, "fp": fp, "fn": fn, "tn": tn,
                         "injected_events": int(labels.sum())},
        "alerts": list(reversed(alerts)),
    }


def build_overview():
    with threadpool_limits(limits=1):
        history = generate_history()
        model = fit_forecast(history)
        selected, validation = select_forecast(history, model)
        cal_days = history.days[VALID_END:CAL_END]
        test_days = history.days[CAL_END:]
        future_days = np.arange(DAYS, DAYS + HORIZON)
        cal_units = forecast_at(history, model, selected, VALID_END, cal_days)
        residuals = history.units[VALID_END:CAL_END] - cal_units
        radius = conformal_radius(residuals @ PRICES)
        actual_test = history.sales[CAL_END:]
        test_pred = forecast_at(history, model, selected, CAL_END, test_days) @ PRICES
        test_baseline = seasonal_naive(history.units, CAL_END, test_days) @ PRICES
        test_ridge = predict(model, test_days) @ PRICES
        coverage = float(np.mean(np.abs(actual_test - test_pred) <= radius))
        future_units = forecast_at(history, model, selected, DAYS, future_days)
        future_sales = future_units @ PRICES
        projected = [
            {"date": day_iso(day), "forecast": round(float(value), 2),
             "lower": round(max(0, float(value) - radius), 2),
             "upper": round(float(value) + radius, 2)}
            for day, value in zip(future_days, future_sales)
        ]
        # Historical anchor points (last 14 days), not fed back into Ridge.
        recent = [{"date": day_iso(day), "actual": int(history.sales[day])}
                  for day in history.days[-14:]]
        overview = {
            "dataset": {"id": DATASET_ID, "synthetic": True, "seed": SEED,
                        "days": DAYS, "sku_count": len(PRODUCTS),
                        "rows": DAYS * len(PRODUCTS), "start": day_iso(0), "end": day_iso(DAYS - 1)},
            "split": {"train": {"start": day_iso(0), "end": day_iso(TRAIN_END-1), "days": TRAIN_END},
                      "validation": {"start": day_iso(TRAIN_END), "end": day_iso(VALID_END-1), "days": VALID_END-TRAIN_END},
                      "calibration": {"start": day_iso(VALID_END), "end": day_iso(CAL_END-1), "days": CAL_END-VALID_END},
                      "test": {"start": day_iso(CAL_END), "end": day_iso(DAYS-1), "days": DAYS-CAL_END}},
            "forecast": {
                "model": selected, "horizon_days": HORIZON,
                "value_definition": "synthetic_gross_catalog_sales",
                "projected_total": round(sum(row["forecast"] for row in projected), 2),
                "validation_metrics": validation,
                "test_metrics": error_metrics(actual_test, test_pred),
                "baseline_test_metrics": error_metrics(actual_test, test_baseline),
                "ridge_test_metrics": error_metrics(actual_test, test_ridge),
                "interval_target_pct": 90, "interval_test_coverage_pct": round(100 * coverage, 2),
                "recent": recent, "daily": projected,
            },
            "inventory": {"method": "calibration_residual_bootstrap", "scenarios": SCENARIOS,
                          "stock_snapshot_date": day_iso(DAYS - 1),
                          "products": inventory_scenarios(future_units, residuals)},
            "anomalies": anomaly_monitor(history, model),
        }
        overview["action_plan"] = build_action_plan(overview)
        return overview


@lru_cache(maxsize=1)
def _cached_overview():
    return build_overview()


def get_overview():
    # Serialize the first cold-start training; subsequent calls are cached.
    with _LOCK:
        return _cached_overview()
