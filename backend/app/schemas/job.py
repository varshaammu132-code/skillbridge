"""Pydantic schemas for Job search and matching endpoints."""
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class JobItem(BaseModel):
    id: str
    title: str
    company: str
    location: str
    description: str
    url: str
    salary_min: Optional[float] = None
    salary_max: Optional[float] = None
    contract_time: Optional[str] = None
    created_at: Optional[str] = None
    required_skills: List[str] = []


class MatchedJobItem(JobItem):
    match_percentage: float
    matched_skills: List[str]
    missing_skills: List[str]
    ai_recommendation: Optional[str] = Field(None, description="AI advisor guidance for this opportunity")


class JobSearchResponse(BaseModel):
    query: str
    location: str
    total_found: int
    jobs: List[JobItem]


class RecommendedJobsResponse(BaseModel):
    target_role: str
    user_skills: List[str]
    total_recommended: int
    jobs: List[MatchedJobItem]
