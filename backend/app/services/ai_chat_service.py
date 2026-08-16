"""
AI Career Assistant Chat Service.

Gathers user-specific context (skills, predictions, roadmap milestones)
and provides personalized career coaching, interview guidance, and learning strategies.
"""
from typing import Any, Dict, List, Optional
from bson import ObjectId
from pymongo.database import Database

from app.services.llm_service import llm_service
from app.utils.skill_synonyms import canonicalize_skills


async def handle_user_chat(
    db: Database,
    user_id: str,
    message: str,
    conversation_history: List[Dict[str, str]],
    context_role: Optional[str] = None,
) -> Dict[str, Any]:
    """Assemble user context and generate AI career coaching answer."""
    u_id = ObjectId(user_id) if ObjectId.is_valid(user_id) else user_id

    # Gather user context
    skills: List[str] = []
    latest_resume = db.resumes.find_one({"user_id": u_id}, sort=[("_id", -1)])
    if latest_resume:
        skills = canonicalize_skills(latest_resume.get("skills", []))

    predicted_roles: List[str] = []
    latest_pred = db.predictions.find_one({"user_id": u_id}, sort=[("_id", -1)])
    if latest_pred and latest_pred.get("predictions"):
        predicted_roles = [p.get("role") for p in latest_pred["predictions"][:3]]

    progress_summary_text = "No active roadmap"
    progress_doc = db.learning_progress.find_one({"user_id": u_id}, sort=[("_id", -1)])
    if progress_doc:
        progress_summary_text = f"Roadmap for {progress_doc.get('role')}: {progress_doc.get('completion_percentage', 0)}% complete ({progress_doc.get('completed_count', 0)}/{progress_doc.get('total_count', 0)} skills)"

    user_context = {
        "skills": skills,
        "predicted_roles": ([context_role] if context_role else predicted_roles),
        "progress_summary": progress_summary_text,
    }

    ai_reply = await llm_service.chat_career_assistant(
        user_context=user_context,
        conversation_history=conversation_history,
        user_message=message,
    )

    # Dynamic suggested followups
    top_role = context_role or (predicted_roles[0] if predicted_roles else "Tech Roles")
    suggested_followups = [
        f"What portfolio project should I build for {top_role}?",
        f"What are the top 5 technical interview questions for {skills[0] if skills else 'Python'}?",
        "How can I tailor my resume for senior opportunities?",
    ]

    return {
        "response": ai_reply,
        "suggested_followups": suggested_followups,
        "user_context_used": {
            "target_role": top_role,
            "skills_count": str(len(skills)),
            "progress": progress_summary_text,
        },
    }
