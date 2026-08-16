"""
Job search and ingestion service with Adzuna API support and persistent MongoDB caching.

Extracts canonical required skills from job titles/descriptions and provides realistic
curated listings for local development and offline environments.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import logging
import re
from typing import Any, Dict, List, Optional
import httpx
from pymongo.database import Database

from app.config import settings
from app.utils.skill_synonyms import SKILL_SYNONYMS, canonicalize_skills

logger = logging.getLogger(__name__)

# Curated fallback job catalog with Bangalore / India / Remote jobs across technical domains
FALLBACK_JOBS: List[Dict[str, Any]] = [
    {
        "id": "job-da-001",
        "title": "Junior Data Analyst",
        "company": "Infosys",
        "location": "Bangalore, India",
        "description": "Looking for a Data Analyst proficient in Python, SQL, Excel, and Power BI. Experience in Pandas and exploratory data analysis is preferred. Will build executive dashboards and generate weekly insight reports.",
        "url": "https://www.linkedin.com/jobs/view/data-analyst-bangalore",
        "salary_min": 500000,
        "salary_max": 850000,
        "contract_time": "full_time",
        "created_at": "2026-08-10T10:00:00Z",
    },
    {
        "id": "job-be-002",
        "title": "Backend Python Developer",
        "company": "Swiggy",
        "location": "Bangalore, India",
        "description": "Join our platform core team. Required skills: Python, FastAPI or Django, REST APIs, SQL, Docker, and Git. Experience building high-concurrency microservices is a plus.",
        "url": "https://careers.swiggy.com/jobs/backend-engineer",
        "salary_min": 1200000,
        "salary_max": 2000000,
        "contract_time": "full_time",
        "created_at": "2026-08-12T14:30:00Z",
    },
    {
        "id": "job-fe-003",
        "title": "Frontend React Engineer",
        "company": "Razorpay",
        "location": "Bangalore, India",
        "description": "Seeking a frontend specialist skilled in JavaScript, TypeScript, React, HTML, CSS, and modern UI tooling. You will develop responsive payment flow interfaces and dashboards.",
        "url": "https://razorpay.com/jobs/frontend-engineer",
        "salary_min": 1000000,
        "salary_max": 1800000,
        "contract_time": "full_time",
        "created_at": "2026-08-14T09:15:00Z",
    },
    {
        "id": "job-ds-004",
        "title": "Data Scientist",
        "company": "Fractal Analytics",
        "location": "Bangalore / Remote",
        "description": "Exciting role for data science practitioners. Required competencies: Python, Machine Learning, Pandas, NumPy, Statistics, SQL, and data visualization.",
        "url": "https://fractal.ai/careers/data-scientist",
        "salary_min": 1400000,
        "salary_max": 2400000,
        "contract_time": "full_time",
        "created_at": "2026-08-15T11:20:00Z",
    },
    {
        "id": "job-fs-005",
        "title": "Full Stack Developer",
        "company": "Zomato",
        "location": "Gurgaon / Bangalore",
        "description": "We are looking for full stack engineers proficient in JavaScript, React, Node.js, REST APIs, SQL, and Git. You will own end-to-end features from UI to database.",
        "url": "https://www.zomato.com/careers",
        "salary_min": 1300000,
        "salary_max": 2200000,
        "contract_time": "full_time",
        "created_at": "2026-08-11T16:00:00Z",
    },
    {
        "id": "job-ml-006",
        "title": "Machine Learning Engineer",
        "company": "Ola Electric",
        "location": "Bangalore, India",
        "description": "Design and deploy intelligent predictive models for telemetry and battery systems. Requires Python, Machine Learning, TensorFlow, PyTorch, SQL, and Docker.",
        "url": "https://olaelectric.com/careers",
        "salary_min": 1500000,
        "salary_max": 2600000,
        "contract_time": "full_time",
        "created_at": "2026-08-13T10:45:00Z",
    },
    {
        "id": "job-devops-007",
        "title": "DevOps & Cloud Engineer",
        "company": "Flipkart",
        "location": "Bangalore, India",
        "description": "Scale e-commerce infrastructure with Docker, Kubernetes, Linux, CI/CD, Git, and AWS/Cloud platforms. Strong automation and monitoring mindset required.",
        "url": "https://flipkartcareers.com",
        "salary_min": 1400000,
        "salary_max": 2500000,
        "contract_time": "full_time",
        "created_at": "2026-08-09T08:00:00Z",
    },
    {
        "id": "job-ba-008",
        "title": "Business Analyst - Product Growth",
        "company": "PhonePe",
        "location": "Bangalore, India",
        "description": "Translate business questions into analytical models. Must know Excel, SQL, Power BI, Tableau, Statistics, and possess outstanding Communication skills.",
        "url": "https://phonepe.com/careers",
        "salary_min": 900000,
        "salary_max": 1600000,
        "contract_time": "full_time",
        "created_at": "2026-08-14T12:00:00Z",
    },
]


def extract_skills_from_text(text: str) -> List[str]:
    """Extract and canonicalize technical skills from job title and description."""
    if not text:
        return []
    text_lower = text.lower()
    found_skills = set()
    for alias, canonical in SKILL_SYNONYMS.items():
        # Match whole words to avoid sub-word false positives
        if re.search(r"\b" + re.escape(alias) + r"\b", text_lower):
            found_skills.add(canonical)
    return canonicalize_skills(list(found_skills))


class JobService:
    def __init__(self):
        self.app_id = settings.ADZUNA_APP_ID
        self.app_key = settings.ADZUNA_APP_KEY
        self.country = settings.ADZUNA_COUNTRY
        self.cache_ttl = timedelta(hours=settings.JOB_CACHE_TTL_HOURS)

    def _generate_cache_key(self, query: str, location: str) -> str:
        raw = f"{query.strip().lower()}:{location.strip().lower()}"
        return hashlib.md5(raw.encode("utf-8")).hexdigest()

    async def search_jobs(
        self,
        db: Database,
        query: str = "",
        location: str = "",
        limit: int = 15,
    ) -> List[Dict[str, Any]]:
        """Search jobs from Cache -> Adzuna API -> Fallback Catalog."""
        cache_key = self._generate_cache_key(query, location)
        now = datetime.now(timezone.utc)

        # 1. Check MongoDB Cache
        if db is not None:
            cached = db.job_cache.find_one({"cache_key": cache_key})
            if cached and cached.get("expires_at") and cached["expires_at"] > now:
                return cached.get("jobs", [])[:limit]

        jobs_result: List[Dict[str, Any]] = []

        # 2. Try Adzuna API if keys provided
        if self.app_id and self.app_key:
            try:
                url = f"https://api.adzuna.com/v1/api/jobs/{self.country}/search/1"
                params = {
                    "app_id": self.app_id,
                    "app_key": self.app_key,
                    "results_per_page": limit,
                    "what": query or "software",
                    "where": location or "Bangalore",
                    "content-type": "application/json",
                }
                async with httpx.AsyncClient(timeout=8.0) as client:
                    res = await client.get(url, params=params)
                    if res.status_code == 200:
                        data = res.json()
                        results = data.get("results", [])
                        for item in results:
                            desc = item.get("description", "")
                            title = item.get("title", "")
                            extracted = extract_skills_from_text(f"{title} {desc}")
                            jobs_result.append(
                                {
                                    "id": str(item.get("id", f"adz-{len(jobs_result)}")),
                                    "title": title,
                                    "company": item.get("company", {}).get("display_name", "Tech Company"),
                                    "location": item.get("location", {}).get("display_name", location or "Bangalore"),
                                    "description": desc,
                                    "url": item.get("redirect_url", "https://adzuna.com"),
                                    "salary_min": item.get("salary_min"),
                                    "salary_max": item.get("salary_max"),
                                    "contract_time": item.get("contract_time"),
                                    "created_at": item.get("created"),
                                    "required_skills": extracted,
                                }
                            )
            except Exception as e:
                logger.warning(f"Adzuna API query error: {e}")

        # 3. Use curated catalog if no API results
        if not jobs_result:
            q_lower = query.lower().strip()
            loc_lower = location.lower().strip()

            filtered = []
            for j in FALLBACK_JOBS:
                title_match = not q_lower or q_lower in j["title"].lower() or q_lower in j["description"].lower()
                loc_match = not loc_lower or loc_lower in j["location"].lower()
                if title_match and loc_match:
                    item_copy = dict(j)
                    item_copy["required_skills"] = extract_skills_from_text(
                        f"{item_copy['title']} {item_copy['description']}"
                    )
                    filtered.append(item_copy)

            if not filtered:
                # Return all fallback jobs enriched if strict filter has no match
                filtered = [
                    {
                        **j,
                        "required_skills": extract_skills_from_text(f"{j['title']} {j['description']}"),
                    }
                    for j in FALLBACK_JOBS
                ]
            jobs_result = filtered[:limit]

        # 4. Save to Cache
        if db is not None and jobs_result:
            db.job_cache.update_one(
                {"cache_key": cache_key},
                {
                    "$set": {
                        "cache_key": cache_key,
                        "query": query,
                        "location": location,
                        "jobs": jobs_result,
                        "cached_at": now,
                        "expires_at": now + self.cache_ttl,
                    }
                },
                upsert=True,
            )

        return jobs_result

    async def check_health(self) -> Dict[str, Any]:
        has_creds = bool(self.app_id and self.app_key)
        return {
            "service": "Job Search & Cache Engine",
            "api_provider": "Adzuna (live)" if has_creds else "Curated Local/Global Catalog",
            "country": self.country,
            "status": "healthy",
            "cache_ttl_hours": settings.JOB_CACHE_TTL_HOURS,
        }


job_service = JobService()
