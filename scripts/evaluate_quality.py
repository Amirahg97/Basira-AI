"""Offline, reproducible benchmark; never contacts a paid model or database."""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["BASIRA_PUBLIC_DEMO_ONLY"] = "1"

from backend.app.intelligence.quality import passes_gate, run_evaluation

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    report = run_evaluation()
    output = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    print(output, end="")
    sys.exit(0 if not args.check or passes_gate(report) else 1)
