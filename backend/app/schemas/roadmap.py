"""Request/response schemas for roadmap endpoints."""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class RoadmapGenerateRequest(BaseModel):
    role: str
    missing_skills: Optional[List[str]] = None
    resume_id: Optional[str] = None


class CourseResource(BaseModel):
    title: str
    platform: str
    url: str
    type: str  # Course, Documentation, Tutorial, Project


class RoadmapPhase(BaseModel):
    phase: int
    title: str
    skills: List[str]
    duration_weeks: int
    description: Optional[str] = Field(None, description="Personalized learning guidance for this phase")
    project_idea: Optional[str] = Field(None, description="Hands-on portfolio project recommendation")
    recommended_courses: Optional[List[CourseResource]] = None


class RoadmapResponse(BaseModel):
    id: str
    role: str
    roadmap: List[RoadmapPhase]
