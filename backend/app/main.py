from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request

from app.api.routes.chat import router as chat_router
from app.api.routes.llm import router as llm_router
from app.api.routes.documents import router as documents_router
from app.database.postgres.connection import check_postgres_connection
from app.database.qdrant.connection import check_qdrant_connection

BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="RAG Platform API",
    description="API para una plataforma de generación aumentada por recuperación",
    version="1.0.0"
)

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

templates = Jinja2Templates(directory=BASE_DIR / "templates")

app.include_router(documents_router)
app.include_router(llm_router)
app.include_router(chat_router)


@app.get("/")
def root(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={}
    )


@app.get("/health")
def health():
    return {
        "status": "ok",
        "message": "RAG Platform API is running"
    }


@app.get("/health/ready")
def readiness():
    services = {}

    try:
        services["postgres"] = check_postgres_connection()
    except Exception:
        services["postgres"] = False

    try:
        services["qdrant"] = check_qdrant_connection()
    except Exception:
        services["qdrant"] = False

    if not all(services.values()):
        raise HTTPException(
            status_code=503,
            detail={
                "status": "unavailable",
                "services": services
            }
        )

    return {
        "status": "ready",
        "services": services
    }