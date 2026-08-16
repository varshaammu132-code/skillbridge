"""
Unified LLM Service supporting Ollama, Google Gemini API, and intelligent deterministic fallback.

Provides structured parsing, response sanitization, role fit explanations,
roadmap phase enrichment, resume skill extraction, and conversational career assistant responses.
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional

import httpx

from app.config import settings
from app.utils.skill_synonyms import canonicalize_skills

logger = logging.getLogger(__name__)


def _clean_json_markdown(raw_text: str) -> str:
    """Strip markdown code blocks or outer markers from LLM output."""
    if not raw_text:
        return ""
    text = raw_text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if match:
        return match.group(1).strip()
    first_brace = text.find("{")
    last_brace = text.rfind("}")
    if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
        return text[first_brace : last_brace + 1]
    return text


class LLMService:
    def __init__(self):
        self.ollama_url = settings.OLLAMA_BASE_URL.rstrip("/")
        self.ollama_model = settings.OLLAMA_MODEL
        self.gemini_key = settings.GEMINI_API_KEY
        self.gemini_model = settings.GEMINI_MODEL

    async def check_health(self) -> Dict[str, Any]:
        """Check availability of configured LLM backends."""
        status_info = {
            "provider": "fallback",
            "ollama_available": False,
            "gemini_available": False,
            "active_model": "rule-based-fallback",
        }

        # Check Ollama
        try:
            async with httpx.AsyncClient(timeout=1.0) as client:
                res = await client.get(f"{self.ollama_url}/api/tags")
                if res.status_code == 200:
                    status_info["ollama_available"] = True
                    status_info["provider"] = "ollama"
                    status_info["active_model"] = self.ollama_model
        except Exception:
            pass

        # Check Gemini if key present
        if self.gemini_key:
            status_info["gemini_available"] = True
            if not status_info["ollama_available"]:
                status_info["provider"] = "gemini"
                status_info["active_model"] = self.gemini_model

        return status_info

    async def _query_ollama(self, prompt: str, system: Optional[str] = None) -> Optional[str]:
        """Call Ollama /api/generate endpoint with fast failover."""
        try:
            payload = {
                "model": self.ollama_model,
                "prompt": prompt,
                "stream": False,
            }
            if system:
                payload["system"] = system

            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.post(f"{self.ollama_url}/api/generate", json=payload)
                if resp.status_code == 200:
                    data = resp.json()
                    return data.get("response", "").strip()
        except Exception:
            pass
        return None

    async def _query_gemini(self, prompt: str, system: Optional[str] = None) -> Optional[str]:
        """Call Google Gemini REST API."""
        if not self.gemini_key:
            return None
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.gemini_model}:generateContent?key={self.gemini_key}"
            full_prompt = f"{system}\n\n{prompt}" if system else prompt
            payload = {
                "contents": [{"parts": [{"text": full_prompt}]}],
                "generationConfig": {"temperature": 0.3, "maxOutputTokens": 1024},
            }
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.post(url, json=payload)
                if resp.status_code == 200:
                    result = resp.json()
                    candidates = result.get("candidates", [])
                    if candidates:
                        parts = candidates[0].get("content", {}).get("parts", [])
                        if parts:
                            return parts[0].get("text", "").strip()
        except Exception:
            pass
        return None

    async def generate_text(self, prompt: str, system: Optional[str] = None) -> Optional[str]:
        """Attempt generation with Ollama -> Gemini -> None."""
        res = await self._query_ollama(prompt, system)
        if res:
            return res
        res = await self._query_gemini(prompt, system)
        if res:
            return res
        return None

    async def generate_role_fit_explanation(
        self, role: str, matching_skills: List[str], missing_skills: List[str], score: float
    ) -> str:
        """Provide a concise explanation of why the user matches this role."""
        match_pct = int(score * 100)
        prompt = (
            f"Role: {role}\n"
            f"Match Score: {match_pct}%\n"
            f"User Matched Skills: {', '.join(matching_skills) if matching_skills else 'None'}\n"
            f"Missing Required Skills: {', '.join(missing_skills) if missing_skills else 'None'}\n\n"
            "Write a concise 2-3 sentence personalized career advisor assessment explaining why this role is a fit, "
            "highlighting core strengths and mentioning key gap skills to focus on next."
        )
        system = "You are an expert AI Career Coach. Keep responses motivating, concise, and professional."

        ai_response = await self.generate_text(prompt, system)
        if ai_response:
            return ai_response

        # Fallback explanation
        if match_pct >= 70:
            return (
                f"Strong match ({match_pct}%). Your proficiency in {', '.join(matching_skills[:3])} provides a solid foundation for {role}. "
                f"Closing the gap in {', '.join(missing_skills[:2]) if missing_skills else 'advanced topics'} will make you an exceptional candidate."
            )
        elif match_pct >= 40:
            return (
                f"Moderate match ({match_pct}%). You possess valuable foundational skills like {', '.join(matching_skills[:2]) if matching_skills else 'general technical aptitude'}. "
                f"Focusing on mastering {', '.join(missing_skills[:3])} will rapidly qualify you for {role} opportunities."
            )
        else:
            return (
                f"Emerging pathway ({match_pct}%). While you need to acquire key skills such as {', '.join(missing_skills[:3])}, "
                f"building on {', '.join(matching_skills) if matching_skills else 'core fundamentals'} offers a clear, achievable learning journey."
            )

    async def generate_roadmap_phase_details(
        self, role: str, phase_title: str, skills: List[str]
    ) -> Dict[str, Any]:
        """Generate personalized phase description and project milestone."""
        skills_str = ", ".join(skills)
        prompt = (
            f"Role: {role}\n"
            f"Phase Title: {phase_title}\n"
            f"Skills to Learn: {skills_str}\n\n"
            "Respond in strictly valid JSON format with this structure:\n"
            "{\n"
            '  "description": "2 sentence explanation of why this phase is vital and what the learner will master.",\n'
            '  "project_idea": "A realistic hands-on portfolio project demonstrating these skills."\n'
            "}"
        )
        system = "You are an expert technical curriculum designer. Output ONLY valid JSON."

        ai_response = await self.generate_text(prompt, system)
        if ai_response:
            try:
                cleaned = _clean_json_markdown(ai_response)
                parsed = json.loads(cleaned)
                if "description" in parsed and "project_idea" in parsed:
                    return parsed
            except Exception:
                pass

        return {
            "description": f"Master core competencies in {phase_title} by focusing on {skills_str}, establishing practical hands-on capabilities required for {role}.",
            "project_idea": f"Build a practical {phase_title.lower()} project applying {skills_str} to solve real-world problems and enhance your portfolio.",
        }

    async def parse_resume_text(self, resume_text: str) -> Dict[str, Any]:
        """Extract structured resume information from raw text."""
        prompt = (
            "Analyze the following resume text and extract structured information.\n"
            "Respond in strictly valid JSON format with this exact structure:\n"
            "{\n"
            '  "skills": ["Skill1", "Skill2"],\n'
            '  "education": [{"degree": "...", "branch": "...", "college": "...", "year": 2024}],\n'
            '  "experience": [{"title": "...", "company": "...", "duration": "...", "description": "..."}],\n'
            '  "projects": [{"title": "...", "description": "...", "technologies": ["..."]}],\n'
            '  "certifications": ["Cert1", "Cert2"]\n'
            "}\n\n"
            f"Resume Text:\n{resume_text[:4000]}"
        )
        system = "You are an automated ATS Resume Parsing Assistant. Extract all skills accurately. Output ONLY valid JSON."

        ai_response = await self.generate_text(prompt, system)
        if ai_response:
            try:
                cleaned = _clean_json_markdown(ai_response)
                parsed = json.loads(cleaned)
                skills = canonicalize_skills(parsed.get("skills", []))
                return {
                    "skills": skills,
                    "education": parsed.get("education", []),
                    "experience": parsed.get("experience", []),
                    "projects": parsed.get("projects", []),
                    "certifications": canonicalize_skills(parsed.get("certifications", [])),
                }
            except Exception:
                pass

        # Fallback keyword extraction
        from app.utils.skill_synonyms import SKILL_SYNONYMS

        text_lower = resume_text.lower()
        extracted_skills = set()
        for key, canonical in SKILL_SYNONYMS.items():
            if re.search(r"\b" + re.escape(key) + r"\b", text_lower):
                extracted_skills.add(canonical)

        return {
            "skills": canonicalize_skills(list(extracted_skills)),
            "education": [],
            "experience": [],
            "projects": [],
            "certifications": [],
        }

    async def explain_job_match(
        self,
        role: str,
        job_title: str,
        matched_skills: List[str],
        missing_skills: List[str],
        match_percentage: float,
    ) -> str:
        """Generate tailored AI guidance for a specific job opening."""
        prompt = (
            f"Target Role: {role}\n"
            f"Job Opening: {job_title}\n"
            f"Match Percentage: {match_percentage}%\n"
            f"Matched Skills: {', '.join(matched_skills) if matched_skills else 'None'}\n"
            f"Missing Skills: {', '.join(missing_skills) if missing_skills else 'None'}\n\n"
            "Provide 2-3 actionable sentences advising the candidate on their readiness, how to emphasize their strengths, "
            "and what gap to address before interviewing."
        )
        system = "You are a career recruitment advisor. Be constructive and specific."

        ai_response = await self.generate_text(prompt, system)
        if ai_response:
            return ai_response

        if match_percentage >= 75:
            return f"You are a strong fit ({match_percentage}%) for this {job_title} role. Highlight your experience in {', '.join(matched_skills[:3])} in your application."
        else:
            return f"You meet {match_percentage}% of the requirements. Leveraging your {', '.join(matched_skills[:2]) if matched_skills else 'existing skills'} while brushing up on {', '.join(missing_skills[:2]) if missing_skills else 'key requirements'} will position you well."

    async def chat_career_assistant(
        self,
        user_context: Dict[str, Any],
        conversation_history: List[Dict[str, str]],
        user_message: str,
    ) -> str:
        """Context-aware multi-turn conversational AI Career Assistant."""
        profile_skills = ", ".join(user_context.get("skills", [])) or "None specified"
        target_roles = ", ".join(user_context.get("predicted_roles", [])) or "Undecided"
        progress_summary = user_context.get("progress_summary", "No active roadmaps")

        system = (
            "You are the Skill Bridge AI Career Navigator — a warm, insightful, and expert career mentor. "
            "You help users analyze their skills, plan career transitions, prepare for interviews, "
            "and stay motivated. Give structured, actionable answers using clear markdown bullets and bold text."
        )

        context_header = (
            f"User Profile Context:\n"
            f"- Current Skills: {profile_skills}\n"
            f"- Target Roles: {target_roles}\n"
            f"- Learning Progress: {progress_summary}\n\n"
        )

        history_lines = []
        for msg in conversation_history[-6:]:
            sender = "User" if msg.get("role") == "user" else "Assistant"
            history_lines.append(f"{sender}: {msg.get('content', '')}")

        history_text = "\n".join(history_lines)
        prompt = f"{context_header}{history_text}\nUser: {user_message}\nAssistant:"

        ai_response = await self.generate_text(prompt, system)
        if ai_response:
            return ai_response

        msg_lower = user_message.lower()
        if "interview" in msg_lower:
            return (
                f"### 🎯 Interview Preparation Strategy for {target_roles or 'Your Target Role'}\n\n"
                f"1. **Core Technical Review**: Practice coding challenges and architectural concepts relating to **{profile_skills}**.\n"
                f"2. **Behavioral STAR Stories**: Prepare 3 stories showcasing leadership, debugging complex issues, and cross-team collaboration.\n"
                f"3. **Role-Specific Scenarios**: Be ready to explain how you bridge current gaps and adapt quickly to new tech stacks.\n\n"
                f"*Tip: Would you like to do a mock interview question for one of your skills?*"
            )
        elif "resume" in msg_lower or "cv" in msg_lower:
            return (
                f"### 📄 Resume Enhancement Tips\n\n"
                f"- **Quantify Achievements**: Instead of 'Built API endpoints', write 'Developed 12+ RESTful FastAPI endpoints handling 5k+ daily requests with <80ms latency'.\n"
                f"- **Skill Grouping**: Group your skills cleanly into *Languages*, *Frameworks*, *Databases*, and *Tools* ({profile_skills}).\n"
                f"- **Project Highlights**: Showcase full-stack deployments and GitHub links prominently."
            )
        elif "roadmap" in msg_lower or "learn" in msg_lower or "skill" in msg_lower:
            return (
                f"### 🚀 Accelerating Your Learning Path\n\n"
                f"- **Current Foundation**: You already have strong footing with **{profile_skills}**.\n"
                f"- **Next Best Step**: Dedicate 45 minutes daily to your active roadmap topics.\n"
                f"- **Hands-On Application**: Build small end-to-end features rather than just watching tutorials."
            )
        else:
            return (
                f"Hello! As your **Skill Bridge Career Navigator**, I'm here to support your journey towards **{target_roles}**.\n\n"
                f"Based on your profile with skills in **{profile_skills}**, here are key areas I can help with:\n"
                f"- 📊 **Skill Gap & Roadmap Planning**: Prioritize what to learn next.\n"
                f"- 💼 **Job Matching & Resume Tailoring**: Target high-fit opportunities.\n"
                f"- 🎤 **Technical & Mock Interview Practice**: Test your skills.\n\n"
                f"What would you like to focus on right now?"
            )


llm_service = LLMService()
