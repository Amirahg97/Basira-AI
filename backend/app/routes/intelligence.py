from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.app.intelligence.workflow import answer_demo
from backend.app.intelligence.quality import load_report

router = APIRouter(prefix="/demo/intelligence", tags=["Basira 2.0"])


class DemoQuestion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=500)

    @field_validator("question")
    @classmethod
    def nonblank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Question cannot be blank")
        return value.strip()


@router.post("/ask")
def ask_intelligence(payload: DemoQuestion):
    return answer_demo(payload.question)


@router.get("/evaluation")
def evaluation_report():
    return load_report()
