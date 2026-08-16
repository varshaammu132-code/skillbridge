"""Pydantic schemas for learning progress endpoints."""
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class SkillStatusItem(BaseModel):
    status: str = Field(..., description="'not_started', 'in_progress', or 'completed'")
    updated_at: Optional[str] = None
    notes: Optional[str] = ""


class UpdateSkillProgressRequest(BaseModel):
    skill: str
    status: str = Field(..., pattern="^(not_started|in_progress|completed)$")
    notes: Optional[str] = ""


class RoadmapProgressResponse(BaseModel):
    id: str
    user_id: str
    roadmap_id: str
    role: str
    skill_statuses: Dict[str, SkillStatusItem]
    completed_count: int
    total_count: int
    completion_percentage: float
    updated_at: Optional[str] = None


class ProgressSummaryResponse(BaseModel):
    total_active_roadmaps: int
    overall_skills_completed: int
    overall_skills_in_progress: int
    overall_skills_total: int
    overall_completion_percentage: float
    roadmaps: List[RoadmapProgressResponse]
