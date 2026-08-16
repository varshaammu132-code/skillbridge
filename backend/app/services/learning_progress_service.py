"""
Learning Progress Tracking business logic.

Tracks skill mastery statuses ('not_started', 'in_progress', 'completed')
and computes completion percentages per roadmap and across the user's profile.
"""
from datetime import datetime, timezone
from typing import Dict, List, Optional

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.database import Database

from app.models.learning_progress import create_progress_doc
from app.services.roadmap_service import get_roadmap
from app.utils.helpers import is_valid_object_id, serialize_doc, to_object_id
from app.utils.skill_synonyms import canonicalize_skill


def get_or_create_progress(db: Database, user_id: str, roadmap_id: str) -> dict:
    """Retrieve existing progress or auto-initialize from roadmap document."""
    if not is_valid_object_id(roadmap_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found")

    roadmap = get_roadmap(db, user_id, roadmap_id)  # verifies ownership
    r_id = to_object_id(roadmap_id)
    u_id = ObjectId(user_id)

    doc = db.learning_progress.find_one({"user_id": u_id, "roadmap_id": r_id})
    if doc:
        return serialize_doc(doc)

    # Initialize new progress tracking doc
    phases = roadmap.get("roadmap", [])
    new_doc = create_progress_doc(user_id, roadmap_id, roadmap.get("role", "Target Role"), phases)
    result = db.learning_progress.insert_one(new_doc)
    created = db.learning_progress.find_one({"_id": result.inserted_id})
    return serialize_doc(created)


def update_skill_status(
    db: Database,
    user_id: str,
    roadmap_id: str,
    skill: str,
    new_status: str,
    notes: Optional[str] = "",
) -> dict:
    """Update status of a skill within a roadmap and recalculate stats."""
    progress = get_or_create_progress(db, user_id, roadmap_id)
    doc_id = to_object_id(progress["id"])

    canonical = canonicalize_skill(skill)
    skill_statuses = progress.get("skill_statuses", {})

    # Match existing key or canonical key
    target_key = None
    for k in skill_statuses.keys():
        if k.lower() == skill.lower() or k.lower() == canonical.lower():
            target_key = k
            break

    if not target_key:
        target_key = canonical

    skill_statuses[target_key] = {
        "status": new_status,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "notes": notes or "",
    }

    # Recalculate metrics
    total = len(skill_statuses)
    completed = sum(1 for v in skill_statuses.values() if v.get("status") == "completed")
    pct = round((completed / total) * 100, 1) if total > 0 else 0.0

    db.learning_progress.update_one(
        {"_id": doc_id},
        {
            "$set": {
                "skill_statuses": skill_statuses,
                "completed_count": completed,
                "total_count": total,
                "completion_percentage": pct,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        },
    )

    updated = db.learning_progress.find_one({"_id": doc_id})
    return serialize_doc(updated)


def get_progress_summary(db: Database, user_id: str) -> dict:
    """Compute aggregate progress across all user roadmaps."""
    u_id = ObjectId(user_id)
    docs = list(db.learning_progress.find({"user_id": u_id}))

    roadmaps_data = [serialize_doc(d) for d in docs]
    total_roadmaps = len(roadmaps_data)

    completed_total = sum(d.get("completed_count", 0) for d in roadmaps_data)
    skills_total = sum(d.get("total_count", 0) for d in roadmaps_data)
    
    in_prog_total = 0
    for d in roadmaps_data:
        statuses = d.get("skill_statuses", {})
        in_prog_total += sum(1 for v in statuses.values() if v.get("status") == "in_progress")

    overall_pct = round((completed_total / skills_total) * 100, 1) if skills_total > 0 else 0.0

    return {
        "total_active_roadmaps": total_roadmaps,
        "overall_skills_completed": completed_total,
        "overall_skills_in_progress": in_prog_total,
        "overall_skills_total": skills_total,
        "overall_completion_percentage": overall_pct,
        "roadmaps": roadmaps_data,
    }
