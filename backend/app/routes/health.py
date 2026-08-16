"""Health check endpoints for the API, database connection, LLM, and jobs engine."""
from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.config import settings
from app.database.mongodb import is_connected
from app.services.job_service import job_service
from app.services.llm_service import llm_service

router = APIRouter(tags=["Health"])


@router.get("/api/health", summary="API overall health check")
def health_check():
    return {
        "status": "ok",
        "service": "Skill Bridge API",
        "version": "1.0.0",
    }


@router.get("/api/health/database", summary="Database health check")
def database_health():
    connected = is_connected()
    payload = {
        "status": "connected" if connected else "disconnected",
        "database": settings.DATABASE_NAME,
    }
    status_code = status.HTTP_200_OK if connected else status.HTTP_503_SERVICE_UNAVAILABLE
    return JSONResponse(status_code=status_code, content=payload)


@router.get("/api/health/llm", summary="LLM service connectivity & provider status")
async def llm_health():
    health_data = await llm_service.check_health()
    return health_data


@router.get("/api/health/jobs", summary="Job search and caching engine status")
async def jobs_health():
    return await job_service.check_health()
