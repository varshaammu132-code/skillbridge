"""Tests for LLM service and skill canonicalization."""
import pytest
from app.services.llm_service import llm_service
from app.utils.skill_synonyms import canonicalize_skill, canonicalize_skills


def test_canonicalize_skills():
    assert canonicalize_skill("js") == "JavaScript"
    assert canonicalize_skill("python3") == "Python"
    assert canonicalize_skill("react.js") == "React"
    assert canonicalize_skill("k8s") == "Kubernetes"
    assert canonicalize_skill("powerbi") == "Power BI"

    raw_skills = ["js", "JavaScript", "python", "PY", "FastAPI", "fast api", "UnknownTech"]
    canonical = canonicalize_skills(raw_skills)
    assert canonical == ["JavaScript", "Python", "FastAPI", "UnknownTech"]


@pytest.mark.anyio
async def test_llm_fallback_role_fit_explanation():
    explanation = await llm_service.generate_role_fit_explanation(
        role="Data Analyst",
        matching_skills=["Python", "SQL"],
        missing_skills=["Power BI"],
        score=0.67,
    )
    assert isinstance(explanation, str)
    assert len(explanation) > 10


@pytest.mark.anyio
async def test_llm_resume_text_parser():
    resume_text = """
    Experienced engineer skilled in Python, SQL, Docker, React, and FastAPI.
    Education: B.E. Computer Science, SJCIT 2025.
    Built automated microservices and dashboarding tools.
    """
    parsed = await llm_service.parse_resume_text(resume_text)
    assert "skills" in parsed
    assert "Python" in parsed["skills"]
    assert "SQL" in parsed["skills"]
    assert "FastAPI" in parsed["skills"]
