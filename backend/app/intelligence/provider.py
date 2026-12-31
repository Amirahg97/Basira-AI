"""Optional OpenAI evidence-ranking adapter; no free-form generated claims."""
import json
import os

import httpx

from backend.app.config import public_demo_only


def rank_evidence(documents: list[dict], transport=None) -> tuple[list[dict], str]:
    key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("BASIRA_LLM_MODEL", "").strip()
    if (public_demo_only() or os.getenv("BASIRA_ENABLE_LLM") != "1"
            or not key or not model or not documents):
        return documents, "local_retrieval"
    # Only approved document excerpts and matched vocabulary leave the app.
    # No raw question, customer records, access tokens, or store financials.
    context = [{k: doc[k] for k in ("id", "title", "text", "matched_terms")}
               for doc in documents]
    schema = {
        "type": "object",
        "properties": {"ordered_ids": {"type": "array",
                                       "items": {"type": "string", "enum": [d["id"] for d in documents]}}},
        "required": ["ordered_ids"],
        "additionalProperties": False,
    }
    body = {
        "model": model,
        "store": False,
        "instructions": ("Rank the supplied guidance snippets by relevance to their matched terms. "
                         "Return every supplied ID exactly once. Never add new evidence or numbers."),
        "input": json.dumps(context, ensure_ascii=False),
        "text": {"format": {"type": "json_schema", "name": "evidence_ranking",
                            "strict": True, "schema": schema}},
        "max_output_tokens": 500,
    }
    try:
        with httpx.Client(timeout=8.0, transport=transport, trust_env=False) as client:
            response = client.post("https://api.openai.com/v1/responses",
                                   headers={"Authorization": f"Bearer {key}"}, json=body)
            response.raise_for_status()
        payload = response.json()
        if payload.get("status") != "completed":
            raise ValueError("Incomplete model response")
        output = [part["text"] for item in payload.get("output", [])
                  if item.get("type") == "message"
                  for part in item.get("content", []) if part.get("type") == "output_text"]
        decoded = json.loads("".join(output))
        if not isinstance(decoded, dict) or set(decoded) != {"ordered_ids"}:
            raise ValueError("Unexpected evidence-ranking fields")
        ids = decoded["ordered_ids"]
        by_id = {doc["id"]: doc for doc in documents}
        if not isinstance(ids, list) or len(ids) != len(by_id) or set(ids) != set(by_id):
            raise ValueError("Unverified evidence IDs")
        return [by_id[doc_id] for doc_id in ids], "llm_ranked"
    except (httpx.HTTPError, ValueError, TypeError, KeyError, AttributeError):
        # No raw provider responses or operational secrets in user output.
        return documents, "local_fallback"
