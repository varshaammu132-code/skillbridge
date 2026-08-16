"""Learning Progress tracking routes."""
from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.database import Database

from app.database.mongodb import get_db
from app.schemas.learning_progress import (
    ProgressSummaryResponse,
    RoadmapProgressResponse,
    UpdateSkillProgressRequest,
)
from app.services import learning_progress_service
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/api/learning-progress", tags=["Learning Progress"])


def _require_db(db: Database) -> Database:
    if db is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Database unavailable")
    return db


@router.get(
    "/summary",
    response_model=ProgressSummaryResponse,
    summary="Get overall learning progress summary across all roadmaps",
)
def get_progress_summary(
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    db = _require_db(db)
    return learning_progress_service.get_progress_summary(db, current_user["id"])


@router.get(
    "/{roadmap_id}",
    response_model=RoadmapProgressResponse,
    summary="Get or initialize learning progress for a specific roadmap",
)
def get_roadmap_progress(
    roadmap_id: str,
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    db = _require_db(db)
    return learning_progress_service.get_or_create_progress(db, current_user["id"], roadmap_id)


@router.put(
    "/{roadmap_id}/skill",
    response_model=RoadmapProgressResponse,
    summary="Update progress status for a specific skill in a roadmap",
)
def update_skill_progress(
    roadmap_id: str,
    payload: UpdateSkillProgressRequest,
    current_user: dict = Depends(get_current_user),
    db: Database = Depends(get_db),
):
    db = _require_db(db)
    return learning_progress_service.update_skill_status(
        db, current_user["id"], roadmap_id, payload.skill, payload.status, payload.notes
    )
