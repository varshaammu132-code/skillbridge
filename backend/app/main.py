"""
Skill Bridge — Complete AI Career Guidance, Learning Roadmap & Job Matching Platform
FastAPI application entrypoint.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.database.mongodb import close_mongo_connection, connect_to_mongo
from app.routes import (
    ai_chat,
    auth,
    health,
    jobs,
    learning_progress,
    predictions,
    resumes,
    roadmaps,
)


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Attempt to connect on startup.
    # connect_to_mongo() never raises - the app must keep running
    # even if MongoDB is temporarily unreachable.
    connect_to_mongo()
    yield
    close_mongo_connection()


app = FastAPI(
    title="Skill Bridge API",
    description=(
        "Complete AI Career Guidance, Learning Roadmap & Job Matching Platform. "
        "Provides authentication, resume management, AI-enhanced role prediction, "
        "phased roadmaps, learning progress tracking, live job matching, and AI career coaching."
    ),
    version="2.0.0",
    lifespan=lifespan,
)


# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    """Return clean 422 responses for request validation errors."""
    errors = []
    for error in exc.errors():
        errors.append(
            {
                "loc": error.get("loc"),
                "msg": error.get("msg"),
                "type": error.get("type"),
            }
        )

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detail": errors},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
):
    """Catch-all handler: never leak stack traces or internals to clients."""
    logger.exception(
        "Unhandled error while processing %s %s",
        request.method,
        request.url,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


@app.get(
    "/",
    tags=["Health"],
    summary="Root health check",
)
def root():
    return {
        "message": "Skill Bridge AI Career Platform API is running",
        "version": "2.0.0",
        "docs": "/docs",
    }


# Register all API routers
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(resumes.router)
app.include_router(resumes.analyze_router)
app.include_router(predictions.router)
app.include_router(roadmaps.router)
app.include_router(learning_progress.router)
app.include_router(jobs.router)
app.include_router(ai_chat.router)