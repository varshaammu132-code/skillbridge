"""
Career roadmap generation business logic.

Generates phased learning pathways with topic groupings, duration estimates,
curated learning resources, hands-on projects, and personalized AI phase overviews.
"""
from typing import Dict, List, Optional
from urllib.parse import quote_plus

from bson import ObjectId
from fastapi import HTTPException, status
from pymongo.database import Database

from app.services.llm_service import llm_service
from app.services.prediction_service import ROLE_SKILL_MAP, normalize_skills
from app.utils.helpers import is_valid_object_id, serialize_doc, to_object_id
from app.utils.skill_synonyms import canonicalize_skills

# Configurable grouping of individual skills into learning phases/topics.
SKILL_TOPIC_MAP: Dict[str, str] = {
    "Python": "Programming Foundations",
    "Pandas": "Programming Foundations",
    "NumPy": "Programming Foundations",
    "SQL": "Databases & SQL",
    "PostgreSQL": "Databases & SQL",
    "MySQL": "Databases & SQL",
    "MongoDB": "Databases & SQL",
    "Power BI": "Data Visualization & BI",
    "Excel": "Data Visualization & BI",
    "Tableau": "Data Visualization & BI",
    "Statistics": "Statistical Foundations & Analytics",
    "FastAPI": "Backend Development & APIs",
    "REST APIs": "Backend Development & APIs",
    "Node.js": "Backend Development & APIs",
    "Express.js": "Backend Development & APIs",
    "Docker": "DevOps & Cloud Infrastructure",
    "Kubernetes": "DevOps & Cloud Infrastructure",
    "CI/CD": "DevOps & Cloud Infrastructure",
    "Cloud": "DevOps & Cloud Infrastructure",
    "AWS": "DevOps & Cloud Infrastructure",
    "Linux": "DevOps & Cloud Infrastructure",
    "Git": "Version Control & Collaboration",
    "JavaScript": "Frontend Web Development",
    "TypeScript": "Frontend Web Development",
    "React": "Frontend Web Development",
    "HTML": "Frontend Web Development",
    "CSS": "Frontend Web Development",
    "Machine Learning": "Machine Learning & AI Modeling",
    "TensorFlow": "Machine Learning & AI Modeling",
    "PyTorch": "Machine Learning & AI Modeling",
    "Scikit-Learn": "Machine Learning & AI Modeling",
    "Communication": "Professional & Collaboration Skills",
    "Teamwork": "Professional & Collaboration Skills",
    "Agile": "Professional & Collaboration Skills",
}

TOPIC_RESOURCES = {
    "Programming Foundations": [
        {"title": "Python for Everybody Specialization", "platform": "Coursera", "url": "https://www.coursera.org/specializations/python", "type": "Course"},
        {"title": "Complete Python Roadmap", "platform": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn", "type": "Tutorial"},
        {"title": "Official Python Documentation", "platform": "Python.org", "url": "https://docs.python.org/3/", "type": "Documentation"},
    ],
    "Databases & SQL": [
        {"title": "SQL for Data Science", "platform": "Coursera", "url": "https://www.coursera.org/learn/sql-for-data-science", "type": "Course"},
        {"title": "Interactive SQL Tutorial", "platform": "Mode Analytics", "url": "https://mode.com/sql-tutorial/", "type": "Tutorial"},
        {"title": "PostgreSQL Official Docs", "platform": "PostgreSQL.org", "url": "https://www.postgresql.org/docs/", "type": "Documentation"},
    ],
    "Data Visualization & BI": [
        {"title": "Microsoft Power BI Data Analyst Certification", "platform": "Coursera", "url": "https://www.coursera.org/learn/microsoft-power-bi-data-analyst", "type": "Course"},
        {"title": "Tableau for Beginners", "platform": "freeCodeCamp", "url": "https://www.freecodecamp.org/news/tableau-for-beginners/", "type": "Tutorial"},
    ],
    "Backend Development & APIs": [
        {"title": "FastAPI Full Course - Building Modern APIs", "platform": "freeCodeCamp", "url": "https://www.freecodecamp.org/news/fastapi-quickstart/", "type": "Course"},
        {"title": "FastAPI Official Interactive Tutorial", "platform": "FastAPI Tiangolo", "url": "https://fastapi.tiangolo.com/tutorial/", "type": "Documentation"},
        {"title": "Node.js & Express Handbook", "platform": "freeCodeCamp", "url": "https://www.freecodecamp.org/news/the-express-handbook/", "type": "Tutorial"},
    ],
    "Frontend Web Development": [
        {"title": "React - The Complete Guide", "platform": "freeCodeCamp", "url": "https://www.freecodecamp.org/learn/front-end-development-libraries/", "type": "Course"},
        {"title": "React Official Documentation (Learn React)", "platform": "React.dev", "url": "https://react.dev/learn", "type": "Documentation"},
        {"title": "Modern JavaScript Tutorial", "platform": "JavaScript.info", "url": "https://javascript.info/", "type": "Tutorial"},
    ],
    "DevOps & Cloud Infrastructure": [
        {"title": "Docker & Kubernetes Mastery", "platform": "freeCodeCamp", "url": "https://www.freecodecamp.org/news/learn-docker-containers/", "type": "Course"},
        {"title": "AWS Cloud Practitioner Essentials", "platform": "AWS Skill Builder", "url": "https://aws.amazon.com/training/digital/aws-cloud-practitioner-essentials/", "type": "Course"},
        {"title": "Kubernetes Official Basics", "platform": "Kubernetes.io", "url": "https://kubernetes.io/docs/tutorials/kubernetes-basics/", "type": "Documentation"},
    ],
    "Machine Learning & AI Modeling": [
        {"title": "Machine Learning Specialization by Andrew Ng", "platform": "Coursera / DeepLearning.AI", "url": "https://www.coursera.org/specializations/machine-learning-introduction", "type": "Course"},
        {"title": "PyTorch for Deep Learning Bootcamp", "platform": "freeCodeCamp", "url": "https://www.freecodecamp.org/news/pytorch-deep-learning-course-freecodecamp/", "type": "Course"},
        {"title": "Scikit-Learn User Guide", "platform": "Scikit-Learn.org", "url": "https://scikit-learn.org/stable/user_guide.html", "type": "Documentation"},
    ],
    "Version Control & Collaboration": [
        {"title": "Git and GitHub for Beginners - Crash Course", "platform": "freeCodeCamp", "url": "https://www.freecodecamp.org/news/git-and-github-crash-course/", "type": "Tutorial"},
    ],
}

DEFAULT_PHASE_DURATION_WEEKS = 2


def _resolve_missing_skills(
    db: Database, user_id: str, role: str, resume_id: Optional[str], missing_skills: Optional[List[str]]
) -> List[str]:
    if missing_skills:
        return canonicalize_skills(missing_skills)

    if role not in ROLE_SKILL_MAP:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Unknown role '{role}'")

    required_skills = ROLE_SKILL_MAP[role]
    user_skills: List[str] = []

    if resume_id:
        if not is_valid_object_id(resume_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
        resume = db.resumes.find_one({"_id": to_object_id(resume_id)})
        if not resume:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")
        if str(resume["user_id"]) != str(user_id):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to access this resume")
        user_skills = canonicalize_skills(resume.get("skills", []))

    user_skills_lower = {s.lower() for s in user_skills}
    return [s for s in required_skills if s.lower() not in user_skills_lower]


async def _build_phases(role: str, missing_skills: List[str]) -> List[dict]:
    topic_order: List[str] = []
    topic_skills: Dict[str, List[str]] = {}

    for skill in missing_skills:
        topic = SKILL_TOPIC_MAP.get(skill, "Specialized Domain Skills")
        if topic not in topic_skills:
            topic_skills[topic] = []
            topic_order.append(topic)
        topic_skills[topic].append(skill)

    phases = []
    for idx, topic in enumerate(topic_order, start=1):
        skills = topic_skills[topic]
        duration = max(DEFAULT_PHASE_DURATION_WEEKS, len(skills))

        # Get AI details (or fallback)
        ai_details = await llm_service.generate_roadmap_phase_details(role, topic, skills)

        # Get courses
        resources = TOPIC_RESOURCES.get(
            topic,
            [
                {
                    "title": f"Learn {skills[0]} Tutorials & Projects",
                    "platform": "freeCodeCamp / Web",
                    "url": f"https://www.google.com/search?q=learn+{quote_plus(skills[0])}+tutorial",
                    "type": "Tutorial",
                }
            ],
        )

        phases.append(
            {
                "phase": idx,
                "title": topic,
                "skills": skills,
                "duration_weeks": duration,
                "description": ai_details.get("description", ""),
                "project_idea": ai_details.get("project_idea", ""),
                "recommended_courses": resources,
            }
        )
    return phases


async def generate_roadmap(
    db: Database, user_id: str, role: str, resume_id: Optional[str], missing_skills: Optional[List[str]]
) -> dict:
    resolved_missing = _resolve_missing_skills(db, user_id, role, resume_id, missing_skills)
    phases = await _build_phases(role, resolved_missing)

    doc = {"user_id": ObjectId(user_id), "role": role, "roadmap": phases}
    result = db.roadmaps.insert_one(doc)
    saved = db.roadmaps.find_one({"_id": result.inserted_id})
    return serialize_doc(saved)


def list_roadmaps(db: Database, user_id: str) -> List[dict]:
    docs = db.roadmaps.find({"user_id": ObjectId(user_id)}).sort("_id", -1)
    return [serialize_doc(d) for d in docs]


def get_roadmap(db: Database, user_id: str, roadmap_id: str) -> dict:
    if not is_valid_object_id(roadmap_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found")
    doc = db.roadmaps.find_one({"_id": to_object_id(roadmap_id)})
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Roadmap not found")
    if str(doc["user_id"]) != str(user_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to access this roadmap")
    return serialize_doc(doc)


def delete_roadmap(db: Database, user_id: str, roadmap_id: str) -> None:
    get_roadmap(db, user_id, roadmap_id)  # raises 404/403 if not found or not owned
    db.roadmaps.delete_one({"_id": to_object_id(roadmap_id)})
