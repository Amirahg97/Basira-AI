import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.app.config import public_demo_only

from backend.app.routes.orders import router as orders_router
from backend.app.routes.dashboard import router as dashboard_router
from backend.app.routes.insights import router as insights_router
from backend.app.routes.chat import router as chat_router
from backend.app.routes.upload import router as upload_router
from backend.app.routes.intelligence import router as intelligence_router
from backend.app.routes.predictive import router as predictive_router


PROJECT_DIRECTORY = Path(__file__).resolve().parents[2]
DEFAULT_FRONTEND_DIRECTORY = PROJECT_DIRECTORY / "frontend" / "dist"


def create_app(frontend_directory=None):
    application = FastAPI(
        title="بصيرة | Basira",
        description="Arabic merchant intelligence and store analytics",
        version="1.0.0",
    )

    allowed_origins = [
        origin.strip().rstrip("/")
        for origin in os.getenv("BASIRA_ALLOWED_ORIGINS", "").split(",")
        if origin.strip()
    ]

    application.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_origin_regex=(
            r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"
        ),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.middleware("http")
    async def restrict_public_demo(request, call_next):
        # Block access before FastAPI parses an uploaded workbook.
        path = request.scope["path"].rstrip("/")
        if public_demo_only() and (path == "/upload" or path.startswith("/upload/")):
            return JSONResponse(
                status_code=403,
                content={
                    "detail": "رفع الملفات غير متاح في النسخة التجريبية العامة."
                },
            )
        return await call_next(request)

    application.include_router(orders_router)
    application.include_router(dashboard_router)
    application.include_router(insights_router)
    application.include_router(chat_router)
    application.include_router(upload_router)
    application.include_router(intelligence_router)
    application.include_router(predictive_router)

    @application.get("/healthz")
    def health_check():
        return {
            "status": "ok",
            "service": "StorePilot AI",
            "version": application.version,
        }

    frontend = Path(
        frontend_directory
        if frontend_directory is not None
        else DEFAULT_FRONTEND_DIRECTORY
    )

    if (frontend / "index.html").is_file():
        application.mount(
            "/",
            StaticFiles(directory=str(frontend), html=True),
            name="frontend",
        )
    else:

        @application.get("/")
        def home():
            return {
                "message": "🚀 Welcome to StorePilot AI",
                "status": "Running",
                "version": application.version,
            }

    return application


app = create_app()
