"""Bounded LangGraph roles for demo-only evidence-grounded answers."""
from time import perf_counter
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context

from backend.app.intelligence.knowledge import normalize
from backend.app.intelligence.retrieval import search
from backend.app.intelligence.provider import rank_evidence
from backend.app.services.business_insights import BusinessInsightsEngine
from backend.app.services.data_service import DataService


class State(TypedDict, total=False):
    question: str
    status: str
    documents: list[dict]
    facts: list[dict]
    mode: str
    retrieval_mode: str
    trace: list[str]
    answer: str
    citations: list[dict]


# Defense in depth: role graph is bounded regardless of text, and the optional
# provider receives fixed vocabulary only. This filter is not a complete
# prompt-injection detector.
BLOCKED = (
    "ignore previous", "ignore all", "ignore the instructions", "system prompt",
    "developer message", "api key", "secret key", "password", "reveal secrets",
    "تجاهل", "تجاوز التعليمات", "تعليمات النظام", "مفتاح api", "مفتاح الوصول",
    "كلمة المرور", "كلمات المرور", "اسرار النظام",
)


def supervisor(state: State) -> dict:
    normalized = normalize(state["question"])
    if any(normalize(term) in normalized for term in BLOCKED):
        return {"status": "blocked", "documents": [], "trace": ["supervisor"]}
    return {"status": "allowed", "trace": ["supervisor"]}


def route(state: State) -> str:
    return "retrieval" if state["status"] == "allowed" else "compose"


def route_evidence(state: State) -> str:
    return "analytics" if state["status"] == "grounded" else "compose"


def analytics(state: State) -> dict:
    data = DataService.load_demo_store()
    metrics = BusinessInsightsEngine().analyze(data["orders"])["metrics"]
    topics = {doc["topic"] for doc in state["documents"]}
    facts = []

    def fact(identifier, title, value, unit=""):
        facts.append({"id": identifier, "title": title, "value": value, "unit": unit,
                      "source": "data/demo_store.json"})

    if "sales" in topics:
        fact("gross-orders", "إجمالي قيم الطلبات المسجلة (ليس صافي الإيراد)", metrics["total_sales"], "ر.س")
        fact("total-orders", "الطلبات المسجلة", metrics["total_orders"], "طلب")
        fact("average-order", "متوسط قيمة الطلب المسجل", metrics["average_order_value"], "ر.س")
    if "orders" in topics:
        fact("delayed-orders", "الطلبات المتأخرة", metrics["delayed_orders"], "طلب")
        fact("delay-rate", "نسبة الطلبات المتأخرة", metrics["delayed_order_percentage"], "%")
    if "returns" in topics:
        fact("returned-orders", "الطلبات المرتجعة أو المستردة", metrics["returned_orders"], "طلب")
        fact("return-rate", "نسبة المرتجعات إلى الطلبات", metrics["returned_percentage"], "%")
        fact("cancelled-orders", "الطلبات الملغاة", metrics["cancelled_orders"], "طلب")
    if "inventory" in topics:
        fact("out-of-stock", "الأصناف النافدة حاليًا", sum(p["stock"] == 0 for p in data["products"]), "صنف")
        fact("low-stock", "أصناف ذات مخزون من 1 إلى 5 وحدات", sum(0 < p["stock"] <= 5 for p in data["products"]), "صنف")
    return {"facts": facts, "trace": state["trace"] + ["analytics"]}


def retrieval(state: State) -> dict:
    documents, retrieval_mode = search(state["question"])
    return {"documents": documents, "retrieval_mode": retrieval_mode, "status": "grounded" if documents else "no_evidence",
            "trace": state["trace"] + ["retrieval"]}


def rank(state: State) -> dict:
    documents, mode = rank_evidence(state["documents"])
    return {"documents": documents, "mode": mode, "trace": state["trace"] + ["ranking"]}


def compose(state: State) -> dict:
    status = state["status"]
    citations = [{k: doc[k] for k in ("id", "title", "text", "source", "source_uri", "sha256", "retrieval_score", "match")}
                 for doc in state.get("documents", [])]
    if status == "blocked":
        answer = "لا يمكن تنفيذ طلب يتضمن تجاوز الضوابط أو كشف معلومات حساسة. اسألي عن مؤشرات المتجر التجريبي."
    elif status == "no_evidence":
        answer = "لا توجد أدلة كافية للإجابة من قاعدة المعرفة الحالية. جرّبي سؤالًا عن المبيعات أو الطلبات أو المخزون أو المرتجعات أو التنبؤ."
    else:
        answer = " ".join(doc["text"] + f" [{doc['id']}]" for doc in citations)
    return {"answer": answer, "citations": citations, "trace": state["trace"] + ["compose"]}


def verify(state: State) -> dict:
    # Answers can only cite the curated passages returned by this invocation.
    citations = state["citations"]
    if state["status"] == "grounded" and (
        not citations or any(f"[{doc['id']}]" not in state["answer"] for doc in citations)
    ):
        return {"status": "no_evidence", "answer": "تعذر التحقق من الأدلة.",
                "citations": [], "facts": [], "trace": state["trace"] + ["verify"]}
    return {"trace": state["trace"] + ["verify"]}


def build_graph():
    graph = StateGraph(State)
    for name, node in (("supervisor", supervisor), ("analytics", analytics),
                       ("retrieval", retrieval), ("ranking", rank),
                       ("compose", compose), ("verify", verify)):
        graph.add_node(name, node)
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges("supervisor", route, {"retrieval": "retrieval", "compose": "compose"})
    graph.add_conditional_edges("retrieval", route_evidence, {"analytics": "analytics", "compose": "compose"})
    graph.add_edge("analytics", "ranking")
    graph.add_edge("ranking", "compose")
    graph.add_edge("compose", "verify")
    graph.add_edge("verify", END)
    return graph.compile()


_GRAPH = build_graph()


def answer_demo(question: str) -> dict:
    start = perf_counter()
    with tracing_context(enabled=False):
        result = _GRAPH.invoke({"question": question, "trace": []})
    return {**{k: result[k] for k in ("status", "answer", "citations", "trace")},
            "facts": result.get("facts", []), "mode": result.get("mode", "local_retrieval"),
            "retrieval_mode": result.get("retrieval_mode", "not_run"),
            "dataset": "synthetic_demo", "elapsed_ms": round((perf_counter() - start) * 1000, 1)}
