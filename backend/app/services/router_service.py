from backend.app.router.query_router import QueryRouter


class RouterService:
    def __init__(self):
        self.query_router = QueryRouter()

    def select_agent(self, question: str) -> str:
        return self.query_router.select_agent(question)