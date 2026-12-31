"""Reproducible synthetic daily store history, separate from demo_store.json."""
from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np

DATASET_ID = "basira-synthetic-daily-v1"
SEED = 42
START = date(2026, 1, 1)
DAYS = 280
TRAIN_END = 196
VALID_END = 217
CAL_END = 238
HORIZON = 14


@dataclass(frozen=True)
class Product:
    sku: str
    name: str
    price: int
    demand: float
    stock: int
    lead_days: int


PRODUCTS = (
    Product("SKU-01", "قهوة مختصة", 85, 16, 42, 5),
    Product("SKU-02", "كوب حراري", 65, 9, 60, 4),
    Product("SKU-03", "مطحنة القهوة", 220, 3.8, 10, 7),
    Product("SKU-04", "إبريق التقطير", 115, 6, 65, 5),
    Product("SKU-05", "فلاتر الترشيح", 28, 18, 160, 4),
    Product("SKU-06", "حقيبة القهوة", 90, 5.5, 56, 6),
    Product("SKU-07", "ميزان التحضير", 135, 4.5, 80, 7),
)


def day_iso(index):
    return (START + timedelta(days=int(index))).isoformat()


def is_promotion(indices):
    return np.asarray(indices) % 28 >= 25


def calendar_features(indices):
    """Features known at forecast creation, with no observed future values."""
    indices = np.asarray(indices, dtype=float)
    weekday = 2 * np.pi * indices / 7
    month_cycle = 2 * np.pi * indices / 28
    return np.column_stack((
        indices / DAYS, np.sin(weekday), np.cos(weekday),
        np.sin(month_cycle), np.cos(month_cycle), is_promotion(indices).astype(float),
    ))


@dataclass
class History:
    days: np.ndarray
    units: np.ndarray       # fulfilled synthetic units [days, SKUs]
    sales: np.ndarray       # ordinary daily gross catalog sales [days]
    observed_sales: np.ndarray  # monitoring stream, with injected events
    returns: np.ndarray     # observed daily returned units (synthetic)
    anomaly_labels: np.ndarray  # held-out monitoring events only
    anomaly_type: dict


def generate_history(seed=SEED):
    rng = np.random.default_rng(seed)
    days = np.arange(DAYS)
    base = np.asarray([p.demand for p in PRODUCTS])
    growth = 1 + 0.0021 * days
    weekly = 1 + .23 * np.sin(2 * np.pi * days / 7) + .08 * np.cos(2 * np.pi * days / 7)
    cycle = 1 + .10 * np.sin(2 * np.pi * days / 28)
    promotion = 1 + .32 * is_promotion(days)
    means = (growth * weekly * cycle * promotion)[:, None] * base[None, :]
    units = rng.poisson(means)
    prices = np.asarray([p.price for p in PRODUCTS])
    sales = units @ prices
    observed_sales = sales.copy()
    returns = rng.binomial(units.sum(axis=1), .035)
    anomaly_labels = np.zeros(DAYS, dtype=bool)
    # Deliberately isolated synthetic monitoring incidents. They do not alter
    # the demand targets or training/calibration rows.
    anomaly_type = {}
    for day, kind in ((242, "sales_spike"), (249, "return_spike"),
                      (257, "sales_drop"), (265, "return_spike"),
                      (274, "sales_spike"), (278, "return_spike")):
        anomaly_labels[day] = True
        anomaly_type[day] = kind
        if kind == "sales_spike":
            observed_sales[day] = round(sales[day] * 2.4)
        elif kind == "sales_drop":
            observed_sales[day] = round(sales[day] * .25)
        else:
            returns[day] += int(units[day].sum() * .28)
    return History(days, units, sales, observed_sales, returns, anomaly_labels, anomaly_type)
