"""
Career role prediction and resume analysis business logic.

Uses canonical skill normalization, deterministic role scoring,
and integrates AI-generated role fit rationale and recommended next skills.
"""
import asyncio
from typing import Dict, List, Optional

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.database import Database

from app.services.llm_service import llm_service
from app.utils.helpers import is_valid_object_id, serialize_doc, to_object_id
from app.utils.skill_synonyms import canonicalize_skill, canonicalize_skills

# Configurable role -> required skills mapping.
ROLE_SKILL_MAP: Dict[str, List[str]] = {
    "Data Analyst": ["Python", "SQL", "Pandas", "Power BI", "Excel", "Statistics"],
    "Backend Developer": ["Python", "FastAPI", "SQL", "Docker", "Git", "REST APIs"],
    "Frontend Developer": ["JavaScript", "React", "HTML", "CSS", "Git", "TypeScript"],
    "Data Scientist": ["Python", "Pandas", "NumPy", "Machine Learning", "Statistics", "SQL"],
    "Machine Learning Engineer": ["Python", "Machine Learning", "TensorFlow", "SQL", "Docker", "Statistics", "PyTorch"],
    "Full Stack Developer": ["JavaScript", "React", "Node.js", "SQL", "Git", "REST APIs", "TypeScript"],
    "DevOps Engineer": ["Docker", "Kubernetes", "Linux", "CI/CD", "Git", "Cloud", "AWS"],
    "Business Analyst": ["Excel", "SQL", "Power BI", "Communication", "Statistics", "Tableau"],
}

SKILL_DIFFICULTY_MAP = {
    "Excel": ("Beginner", "Immediate reporting & business visibility"),
    "HTML": ("Beginner", "Core foundation for all web interfaces"),
    "CSS": ("Beginner", "Essential for responsive modern UI layouts"),
    "Git": ("Beginner", "Universal standard for team version control"),
    "SQL": ("Intermediate", "Required for querying structured databases"),
    "Python": ("Intermediate", "Core general-purpose and data language"),
    "JavaScript": ("Intermediate", "Essential for modern frontend and web logic"),
    "Pandas": ("Intermediate", "Primary data manipulation and aggregation library"),
    "Power BI": ("Intermediate", "High-demand dashboarding and KPI visualization"),
    "Tableau": ("Intermediate", "Enterprise analytics and visual intelligence"),
    "FastAPI": ("Intermediate", "High-performance modern Python backend framework"),
    "React": ("Intermediate", "Industry-dominant component-based UI framework"),
    "TypeScript": ("Intermediate", "Type-safe JavaScript for scalable web apps"),
    "Docker": ("Intermediate", "Containerization for consistent deployment"),
    "Node.js": ("Intermediate", "Asynchronous server-side JavaScript runtime"),
    "Statistics": ("Intermediate", "Underpins reliable data interpretation & ML"),
    "Machine Learning": ("Advanced", "Core predictive modeling and feature engineering"),
    "TensorFlow": ("Advanced", "Deep learning and neural network deployment"),
    "PyTorch": ("Advanced", "State-of-the-art deep learning research and production"),
    "Kubernetes": ("Advanced", "Enterprise container orchestration and scaling"),
    "CI/CD": ("Advanced", "Automated test and deployment pipelines"),
    "Cloud": ("Advanced", "Cloud infrastructure and scalable distributed services"),
    "AWS": ("Advanced", "Dominant enterprise cloud infrastructure platform"),
}


def normalize_skills(skills: List[str]) -> List[str]:
    """Canonicalize, trim, and deduplicate skills."""
    return canonicalize_skills(skills or [])


def analyze_profile(
    skills: Optional[List[str]] = None,
    education: Optional[List[dict]] = None,
    projects: Optional[List[dict]] = None,
    experience: Optional[List[dict]] = None,
    certifications: Optional[List[str]] = None,
) -> dict:
    """Normalize resume data into a clean, structured shape."""
    return {
        "skills": normalize_skills(skills or []),
        "education": education or [],
        "experience": experience or [],
        "projects": projects or [],
        "certifications": normalize_skills(certifications or []),
    }


def _resolve_skills(
    db: Database, user_id: str, resume_id: Optional[str], skills: Optional[List[str]]
) -> List[str]:
    if skills:
        return normalize_skills(skills)
    if resume_id:
        if not is_valid_object_id(resume_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
        resume = db.resumes.find_one({"_id": to_object_id(resume_id)})
        if not resume:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
        if str(resume["user_id"]) != str(user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to access this resume")
        return normalize_skills(resume.get("skills", []))
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Provide either 'skills' or 'resume_id'")


async def predict_roles(
    db: Database, user_id: str, resume_id: Optional[str], skills: Optional[List[str]]
) -> dict:
    """Score every configured role against the user's skills and attach AI explanations."""
    user_skills = _resolve_skills(db, user_id, resume_id, skills)
    user_skills_lower = {s.lower() for s in user_skills}

    scored_roles = []
    for role, required_skills in ROLE_SKILL_MAP.items():
        matching = [s for s in required_skills if s.lower() in user_skills_lower]
        missing = [s for s in required_skills if s.lower() not in user_skills_lower]
        score = round(len(matching) / len(required_skills), 2) if required_skills else 0.0
        scored_roles.append(
            {"role": role, "score": score, "matching_skills": matching, "missing_skills": missing}
        )

    scored_roles.sort(key=lambda r: r["score"], reverse=True)
    top_predictions = scored_roles[:5]

    # Generate AI explanations for top predicted roles
    for pred in top_predictions:
        try:
            explanation = await llm_service.generate_role_fit_explanation(
                pred["role"], pred["matching_skills"], pred["missing_skills"], pred["score"]
            )
            pred["reason"] = explanation
        except Exception:
            pred["reason"] = f"Matches {int(pred['score']*100)}% of required competencies for {pred['role']}."

    doc = {
        "user_id": ObjectId(user_id),
        "resume_id": resume_id,
        "predictions": top_predictions,
    }
    result = db.predictions.insert_one(doc)
    saved = db.predictions.find_one({"_id": result.inserted_id})
    return serialize_doc(saved)


async def calculate_skill_gap(
    db: Database, user_id: str, role: str, resume_id: Optional[str], skills: Optional[List[str]]
) -> dict:
    """Compute matching/missing skills, gap percentage, and prioritized next skills."""
    if role not in ROLE_SKILL_MAP:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Unknown role '{role}'")

    user_skills = _resolve_skills(db, user_id, resume_id, skills)
    user_skills_lower = {s.lower() for s in user_skills}
    required_skills = ROLE_SKILL_MAP[role]

    matching = [s for s in required_skills if s.lower() in user_skills_lower]
    missing = [s for s in required_skills if s.lower() not in user_skills_lower]
    gap_percentage = round((len(missing) / len(required_skills)) * 100, 2) if required_skills else 0.0

    recommended_next = []
    for idx, missing_skill in enumerate(missing):
        diff, reason = SKILL_DIFFICULTY_MAP.get(
            missing_skill, ("Intermediate", f"Core requirement for {role}")
        )
        priority = "High" if idx < 2 else ("Medium" if idx < 4 else "Low")
        recommended_next.append(
            {
                "skill": missing_skill,
                "priority": priority,
                "difficulty": diff,
                "impact_reason": reason,
            }
        )

    return {
        "role": role,
        "current_skills": user_skills,
        "required_skills": required_skills,
        "matching_skills": matching,
        "missing_skills": missing,
        "skill_gap_percentage": gap_percentage,
        "recommended_next_skills": recommended_next,
    }


def list_predictions(db: Database, user_id: str) -> List[dict]:
    docs = db.predictions.find({"user_id": ObjectId(user_id)}).sort("_id", -1)
    return [serialize_doc(d) for d in docs]


def get_prediction(db: Database, user_id: str, prediction_id: str) -> dict:
    if not is_valid_object_id(prediction_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prediction not found")
    doc = db.predictions.find_one({"_id": to_object_id(prediction_id)})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prediction not found")
    if str(doc["user_id"]) != str(user_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to access this prediction")
    return serialize_doc(doc)
