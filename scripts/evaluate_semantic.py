"""Reproduce the scoped lexical-versus-hybrid retrieval benchmark."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.intelligence.evaluation import evaluate

if __name__ == "__main__":
    print(json.dumps(evaluate(), ensure_ascii=False, indent=2))
