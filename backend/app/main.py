from fastapi import FastAPI, HTTPException

from app.api.routes.documents import router as documents_router
from app.database.postgres.connection import check_postgres_connection
from app.database.qdrant.connection import check_qdrant_connection

app = FastAPI(
    title="RAG Platform API",
    description="API para una plataforma de generación aumentada por recuperación",
    version="1.0.0"
)

app.include_router(documents_router)


@app.get("/")
def root():
    return {
        "message": "Welcome to RAG Platform API",
        "status": "running"
    }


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