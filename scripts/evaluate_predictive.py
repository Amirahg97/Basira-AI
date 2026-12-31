"""Reproduce the synthetic evaluation; optionally export daily SKU history."""
import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.predictive.dataset import PRODUCTS, day_iso, generate_history
from backend.app.predictive.models import build_overview


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="Optional output path for synthetic daily SKU sales")
    args = parser.parse_args()
    if args.csv:
        history = generate_history()
        with args.csv.open("w", encoding="utf-8", newline="") as output:
            writer = csv.writer(output)
            writer.writerow(["date", "sku", "units", "catalog_price_sar", "gross_catalog_sales_sar"])
            for day in history.days:
                for index, product in enumerate(PRODUCTS):
                    units = int(history.units[day, index])
                    writer.writerow([day_iso(day), product.sku, units, product.price, units * product.price])
    report = build_overview()
    forecast = report["forecast"]
    print(json.dumps({
        "dataset": report["dataset"], "split": report["split"],
        "model": forecast["model"], "validation": forecast["validation_metrics"],
        "test": forecast["test_metrics"], "baseline_test": forecast["baseline_test_metrics"],
        "interval_test_coverage_pct": forecast["interval_test_coverage_pct"],
        "anomaly_test": report["anomalies"]["test_metrics"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
