"""MongoDB document schema helpers for learning progress tracking."""
from datetime import datetime, timezone
from typing import Dict, List, Optional
from bson import ObjectId


def create_progress_doc(user_id: str, roadmap_id: str, role: str, phases: List[dict]) -> dict:
    """Initialize a progress tracking document for a roadmap."""
    skill_statuses = {}
    for phase in phases:
        for skill in phase.get("skills", []):
            skill_statuses[skill] = {
                "status": "not_started",  # not_started | in_progress | completed
                "updated_at": datetime.now(timezone.utc).isoformat(),
                "notes": "",
            }

    return {
        "user_id": ObjectId(user_id),
        "roadmap_id": ObjectId(roadmap_id),
        "role": role,
        "skill_statuses": skill_statuses,
        "completed_count": 0,
        "total_count": len(skill_statuses),
        "completion_percentage": 0.0,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
