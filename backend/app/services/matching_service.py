"""
Smart Job Matching Engine.

Computes skill match percentage between candidate profile and real job openings,
identifying matched strengths, missing requirements, and generating AI application advice.
"""
import asyncio
from typing import Any, Dict, List, Optional
from pymongo.database import Database

from app.services.job_service import job_service
from app.services.llm_service import llm_service
from app.services.prediction_service import _resolve_skills
from app.utils.skill_synonyms import canonicalize_skills


async def match_jobs_for_user(
    db: Database,
    user_id: str,
    target_role: Optional[str] = None,
    resume_id: Optional[str] = None,
    skills: Optional[List[str]] = None,
    location: str = "Bangalore",
    limit: int = 10,
) -> Dict[str, Any]:
    """Recommend and rank jobs for the user based on skill overlap and target role."""
    user_skills: List[str] = []

    # 1. Resolve user skills
    if skills or resume_id:
        user_skills = _resolve_skills(db, user_id, resume_id, skills)
    else:
        # Check latest user resume
        latest_resume = db.resumes.find_one({"user_id": _resolve_user_oid(user_id)}, sort=[("_id", -1)])
        if latest_resume:
            user_skills = canonicalize_skills(latest_resume.get("skills", []))
        else:
            # Check latest prediction
            latest_pred = db.predictions.find_one({"user_id": _resolve_user_oid(user_id)}, sort=[("_id", -1)])
            if latest_pred and latest_pred.get("predictions"):
                user_skills = latest_pred["predictions"][0].get("matching_skills", [])
                if not target_role:
                    target_role = latest_pred["predictions"][0].get("role")

    user_skills_lower = {s.lower() for s in user_skills}
    search_query = target_role or (user_skills[0] if user_skills else "Developer")

    # 2. Fetch jobs from search service
    jobs = await job_service.search_jobs(db, query=search_query, location=location, limit=limit * 2)

    # 3. Match calculation for each job
    matched_jobs: List[Dict[str, Any]] = []

    for job in jobs:
        req_skills = job.get("required_skills", [])
        if not req_skills:
            req_skills = ["Python", "SQL", "Git"]  # sensible baseline if none extracted

        matching = [s for s in req_skills if s.lower() in user_skills_lower]
        missing = [s for s in req_skills if s.lower() not in user_skills_lower]

        score = round((len(matching) / len(req_skills)) * 100, 1) if req_skills else 50.0

        matched_item = {
            **job,
            "match_percentage": score,
            "matched_skills": matching,
            "missing_skills": missing,
        }
        matched_jobs.append(matched_item)

    # Sort descending by match percentage
    matched_jobs.sort(key=lambda j: j["match_percentage"], reverse=True)
    top_matches = matched_jobs[:limit]

    # 4. Generate AI advice for top matches (bounded concurrency)
    for item in top_matches[:5]:
        try:
            explanation = await llm_service.explain_job_match(
                role=target_role or item["title"],
                job_title=item["title"],
                matched_skills=item["matched_skills"],
                missing_skills=item["missing_skills"],
                match_percentage=item["match_percentage"],
            )
            item["ai_recommendation"] = explanation
        except Exception:
            item["ai_recommendation"] = f"Match score {item['match_percentage']}%. Focus on {', '.join(item['missing_skills'][:2]) if item['missing_skills'] else 'core strengths'}."

    return {
        "target_role": target_role or "Recommended Opportunities",
        "user_skills": user_skills,
        "total_recommended": len(top_matches),
        "jobs": top_matches,
    }


def _resolve_user_oid(user_id: str):
    from bson import ObjectId
    try:
        return ObjectId(user_id)
    except Exception:
        return user_id
