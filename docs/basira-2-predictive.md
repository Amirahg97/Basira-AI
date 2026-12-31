# Basira 2.0 — predictive analytics

## Reproduction

```bash
python -m pip install -r requirements.txt
python scripts/evaluate_predictive.py
# Optional, synthetic CSV only:
python scripts/evaluate_predictive.py --csv synthetic_daily_sales.csv
python -m pytest -q test_predictive.py
```

The public demo's **عرض التوقعات** button requests
`GET /demo/predictive/overview`. No files, user data, API keys, external model
services, or network access are needed. Models are lazily trained once per
process and the deterministic dashboard payload is cached.

## Dataset and scope

The generator (`backend/app/predictive/dataset.py`, seed 42) creates 280
consecutive days (2026-01-01 through 2026-10-07), 7 synthetic SKUs and
1,960 daily SKU records. Demand is generated from a trend, weekly
seasonality, a 28-day cycle, predetermined promotions and Poisson noise.
Catalog prices are fixed, and gross synthetic catalog sales are units
multiplied by price. These are not net revenue, profit, actual transactions or
an extension of the original 24-order demo. The independent scenario assumes
historic demand is fulfilled; the inventory snapshot and lead times are
synthetic scenario inputs. No private customer names or records exist.

| Split | Days | Dates |
|---|---:|---|
| Training | 196 | 2026-01-01 to 2026-07-15 |
| Validation / model choice | 21 | 2026-07-16 to 2026-08-05 |
| Interval calibration | 21 | 2026-08-06 to 2026-08-26 |
| Untouched test | 42 | 2026-08-27 to 2026-10-07 |

## Sales and demand forecast

Multi-output **Ridge Regression** predicts daily SKU units using calendar
features known in advance: elapsed time, weekly sine/cosine, a 28-day cycle and
the planned promotion flag. The fixed model is trained on the training split
only, with nonnegative predictions. The seasonal-naive alternative repeats
the last observed seven days available at the forecast origin. Model choice
is based solely on validation MAE. For the held-out test, both methods
forecast from the same fixed origin, without seeing test targets.

| Model | Test MAE (SAR/day) | Test WAPE |
|---|---:|---:|
| Ridge (selected) | 845.90 | 10.70% |
| Seasonal naive | 1,562.48 | 19.76% |

WAPE is total absolute error divided by total absolute actual sales.
This comparison is a single synthetic benchmark, not evidence of production
accuracy. Numeric results are reproducible with the pinned dependencies.
The model does not use live forecasts or invent future promotions.

A nominal 90% daily interval uses the finite-sample absolute aggregate error
quantile on the **separate** calibration split. Observed test coverage is
100% (42 of 42 daily points); it is an empirical result, not a guarantee.
Time-series dependence and distribution shift violate general exchangeability
assumptions, so interval coverage must be independently validated on real
data. The 14-day forecast begins on 2026-10-08, the day after the synthetic
history ends, not today. The model remains the same fitted model used in test.

## Inventory scenario model

For each SKU, the model predicts demand over its fixed replenishment lead
time. With 1,000 reproducible bootstrap simulations, it samples whole daily
SKU residual vectors from calibration (retaining cross-SKU dependence on
each sampled day). The share of scenarios where cumulative demand exceeds
on-hand stock is the reported stockout risk. This is a modeled scenario
frequency, not a calibrated real-world probability. It assumes no inbound
orders, stable lead times and no serial residual dependence across days.
Risk tiers are high (≥70%), medium (≥30% and <70%) and low (<30%).
Suggested additional units are the nonnegative gap between stock and the
90th percentile of scenario lead-time demand. It is a review recommendation,
not an order, EOQ or supplier commitment.

## Anomaly detection

**Isolation Forest** learns two features: the relative observed gross-sales
deviation from the fixed Ridge prediction and the observed returned-unit
rate. It fits only on training days with normal synthetic observations.
The alert score threshold is the 95th percentile of normal validation and
calibration scores; test labels are used only for evaluation. Sales recording
spikes/drops and return-rate spikes are injected into six test days, separately
from demand targets, to provide known test labels. Scores describe unusual
patterns and are not fraud probabilities.

| Metric | Test result |
|---|---:|
| True positives | 6 |
| False positives | 1 |
| False negatives | 0 |
| True negatives | 35 |
| Precision | 85.71% |
| Recall | 100.00% |
| F1 | 92.31% |

The alert signal is descriptive (sales or returns), not a root-cause
classification. The small hand-designed benchmark is insufficient to
demonstrate generalization. Review every alert and validate on representative
real historical data before making any financial or inventory decision.

## Architecture

```mermaid
flowchart LR
    G[Seeded synthetic history] --> T[Chronological splits]
    T --> M[Ridge plus seasonal baseline]
    T --> I[Isolation Forest]
    M --> V[Validation choice and interval calibration]
    V --> H[Holdout evaluation]
    V --> F[14-day SKU forecast]
    F --> S[Inventory residual scenarios]
    I --> A[Held-out alert evaluation]
    H --> API[FastAPI cached overview]
    F --> API
    S --> API
    A --> API
    API --> UI[Arabic predictive dashboard]
```
