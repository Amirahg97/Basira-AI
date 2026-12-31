from fastapi import APIRouter

router = APIRouter(prefix="/demo/predictive", tags=["Basira 2.0"])


@router.get("/overview")
def predictive_overview():
    # Lazy startup keeps the established demo independent of model training.
    from backend.app.predictive.models import get_overview
    return get_overview()
