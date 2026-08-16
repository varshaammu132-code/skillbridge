"""Job search and AI matching routes."""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pymongo.database import Database

from app.database.mongodb import get_db
from app.schemas.job import JobSearchResponse, RecommendedJobsResponse
from app.services.auth_service import get_current_user
from app.services.job_service import job_service
from app.services.matching_service import match_jobs_for_user

router = APIRouter(prefix="/api/jobs", tags=["Jobs & Matching"])


def _require_db(db: Database) -> Database:
    if db is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database unavailable")
    return db


@router.get("/search", response_model=JobSearchResponse, summary="Search available job openings")
async def search_jobs(
    q: str = Query(default="Software Engineer", description="Job title, keywords, or skills"),
    location: str = Query(default="Bangalore", description="Location (e.g. Bangalore, Remote, India)"),
    limit: int = Query(default=15, ge=1, le=50),
    db: Database = Depends(get_db),
):
    db = _require_db(db)
    jobs = await job_service.search_jobs(db, query=q, location=location, limit=limit)
    return {
        "query": q,
        "location": location,
        "total_found": len(jobs),
        "jobs": jobs,
    }


@router.get(
    "/recommended",
    response_model=RecommendedJobsResponse,
    summary="Get personalized job recommendations ranked by skill match score",
)
async def get_recommended_jobs(
    role: Optional[str] = Query(default=None, description="Target career role"),
    resume_id: Optional[str] = Query(default=None, description="Resume ID to base match on"),
    location: str = Query(default="Bangalore", description="Target job location"),
    limit: int = Query(default=10, ge=1, le=25),
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    db = _require_db(db)
    return await match_jobs_for_user(
        db=db,
        user_id=current_user["id"],
        target_role=role,
        resume_id=resume_id,
        location=location,
        limit=limit,
    )
